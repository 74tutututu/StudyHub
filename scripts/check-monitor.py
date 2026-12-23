"""Verify the provisioned StudyHub dashboard via Grafana. No third-party dependencies."""
import argparse
import base64
import json
import math
import os
from pathlib import Path
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import build_opener, HTTPRedirectHandler, ProxyHandler, Request

ROOT = Path(__file__).resolve().parents[1]
BOARD = ROOT / 'infrastructure/grafana/boards/studyhub.json'
JOBS = {'learning', 'review'}
GRAFANA = 'http://127.0.0.1:13000'
SOURCE = 'studyhub-prometheus'
UNITS = {1: 'short', 2: 'short', 3: 'reqps', 4: 'percentunit', 5: 's', 6: 's',
         7: 'percentunit', 8: 's', 9: 'bytes', 10: 'short'}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


# Do not forward local credentials to a proxy or a redirect target.
HTTP = build_opener(ProxyHandler({}), NoRedirect())


def authorization():
    secret = os.environ.get('GRAFANA_PASSWORD')
    if secret is None:
        lines = (ROOT / '.env').read_text(encoding='utf-8').splitlines()
        values = [line.partition('=')[2] for line in lines if line.startswith('GRAFANA_PASSWORD=')]
        secret = values[0] if len(values) == 1 else ''
        if not re.fullmatch('[0-9a-fA-F]{64}', secret):
            raise ValueError('Expected one init.sh-generated GRAFANA_PASSWORD or a local environment override.')
    if not secret.strip():
        raise ValueError('Empty GRAFANA_PASSWORD')
    return 'Basic ' + base64.b64encode(('admin:' + secret).encode()).decode()


def get(url, auth=None, deadline=None):
    timeout = 5 if deadline is None else min(5, deadline - time.monotonic())
    if timeout <= 0:
        raise TimeoutError('Snapshot deadline reached')
    request = Request(url)
    if auth:
        request.add_header('Authorization', auth)
    with HTTP.open(request, timeout=timeout) as response:
        return json.load(response)


def query(expr, auth, timestamp=None, deadline=None):
    endpoint = GRAFANA + '/api/datasources/proxy/uid/' + SOURCE + '/api/v1/query?'
    params = {'query': expr}
    if timestamp is not None:
        params['time'] = timestamp
    result = get(endpoint + urlencode(params), auth, deadline)
    if result.get('status') != 'success' or result['data']['resultType'] != 'vector':
        raise ValueError('Unexpected Prometheus query result')
    samples = {}
    for row in result['data']['result']:
        job = row['metric']['job']
        if job in samples:
            raise ValueError('Multiple samples per job')
        samples[job] = float(row['value'][1])
    return samples


def wait_for(check, label, seconds=90):
    end = time.monotonic() + seconds
    while True:
        try:
            if check():
                print('PASS', label, flush=True)
                return
        except HTTPError as exc:
            if exc.code not in (404, 502, 503, 504):
                raise
        except (URLError, TimeoutError, ConnectionError):
            pass
        if time.monotonic() >= end:
            raise ValueError('Timeout waiting for ' + label)
        time.sleep(3)


def ping_docs(deadline=None):
    for port in (18081, 18082):
        if not get(f'http://127.0.0.1:{port}/v3/api-docs', deadline=deadline).get('openapi'):
            raise ValueError('OpenAPI response missing on port ' + str(port))


def probe_traffic(auth):
    counter = ('sum by (job) (http_server_requests_seconds_count{job=~"learning|review",'
               'method="GET",uri="/v3/api-docs",status="200"})')
    before = query(counter, auth)
    ping_docs()

    def increased(count):
        current = query(counter, auth)
        # An older pre-restart counter may still be visible at probe start.
        for job in JOBS:
            if current.get(job, 0) < before.get(job, 0):
                before[job] = 0
        return all(current.get(job, 0) >= before.get(job, 0) + count for job in JOBS)

    # Wait for a real sample before the burst, even on a fresh metrics series.
    wait_for(lambda: increased(1), 'first OpenAPI sample from both services')
    for _ in range(3):
        ping_docs()
    wait_for(lambda: increased(4), 'four new OpenAPI requests per service')
    after = query(counter, auth)
    for job in sorted(JOBS):
        print(f'{job} GET /v3/api-docs: {before.get(job, 0):g} -> {after[job]:g}')


def expressions(board):
    panels = board['panels']
    if (board['uid'] != 'studyhub-overview' or len(panels) != 10
            or {p['id'] for p in panels} != set(range(1, 11))):
        raise ValueError('Unexpected dashboard layout')
    for panel in panels:
        if panel['fieldConfig']['defaults']['unit'] != UNITS[panel['id']]:
            raise ValueError('Unexpected unit on panel ' + str(panel['id']))
        if (len(panel['targets']) != 1 or panel['datasource']['uid'] != SOURCE
                or panel['targets'][0]['datasource']['uid'] != SOURCE):
            raise ValueError('Unexpected dashboard data source or target count')
    return {p['id']: p['targets'][0]['expr'] for p in panels}


HISTOGRAM = 'http_server_requests_seconds_bucket{job=~"learning|review",uri!~"/actuator.*"}'


def complete(panel, data):
    if panel in (1, 2):
        return data == {1: {'learning': 1}, 2: {'review': 1}}[panel]
    return (set(data) == JOBS and all(math.isfinite(x) and x >= 0 for x in data.values())
            and (panel not in (3, 5, 6, 8, 9, 10) or min(data.values()) > 0)
            and (panel not in (4, 7) or max(data.values()) <= 1))


def wait_panels(expected, auth, strict, probe):
    required = [1, 2, 8, 9, 10]
    if probe:
        required += [3, 4, 5, 7]
    if strict:
        required.append(6)
    # Evaluate all panels at the same instant and report the exact samples checked.
    samples = {}
    buckets = {}

    start = time.monotonic()
    budget = 180 if strict else 60
    deadline = start + budget
    refreshed = False
    reason = 'waiting for samples'
    while time.monotonic() < deadline:
        timestamp = int(time.time())
        try:
            def read(expr):
                return query(expr, auth, timestamp, deadline)

            if read('up{job=~"learning|review"}') != {'learning': 1, 'review': 1}:
                raise ValueError('Scrape target down or missing during panel checks')
            if strict:
                buckets = read('count by (job) (count by (job, le) (' + HISTOGRAM + '))')
                resetting = read('sum by (job) (resets(' + HISTOGRAM + '[2m])) > 0')
            if strict and resetting:
                reason = 'counter reset within 2m for ' + ', '.join(sorted(resetting))
            elif strict and (set(buckets) != JOBS or min(buckets.values()) < 2):
                reason = 'missing HTTP histogram buckets'
            else:
                samples = {i: read(expr) for i, expr in expected.items()}
                missing = [i for i in required if not complete(i, samples[i])]
                if not missing and time.monotonic() <= deadline:
                    print('PASS required panels', sorted(required))
                    return samples, buckets
                reason = 'insufficient or invalid samples for panels ' + str(sorted(missing))
                # Initial probes may have aged out while a reset suppressed P95.
                if (probe and strict and 6 in missing and not refreshed
                        and time.monotonic() - start >= 120):
                    refreshed = True
                    print('Refreshing OpenAPI samples once after the two-minute window')
                    ping_docs(deadline)
        except HTTPError:
            raise
        except (URLError, TimeoutError, ConnectionError) as exc:
            if time.monotonic() < deadline:
                raise ValueError('Monitoring or probe endpoint unavailable') from exc
            break
        remaining = deadline - time.monotonic()
        if remaining > 0:
            time.sleep(min(5, remaining))
    raise ValueError(f'Panel timeout after {budget}s: {reason}')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--preflight', action='store_true', help='local files and password presence only')
    parser.add_argument('--probe', action='store_true', help='make read-only OpenAPI requests and require HTTP data')
    parser.add_argument('--require-p95', action='store_true', help='also require both P95 values')
    args = parser.parse_args()
    auth = authorization()
    board = json.loads(BOARD.read_text(encoding='utf-8'))
    expected = expressions(board)
    if args.preflight:
        print('Local credentials present and dashboard parsed')
        return

    def provisioned():
        source = get(GRAFANA + '/api/datasources/uid/' + SOURCE, auth)
        active = get(GRAFANA + '/api/dashboards/uid/studyhub-overview', auth)
        return (source['type'] == 'prometheus' and source['url'] == 'http://prometheus:9090'
                and source['readOnly'] and active['meta']['provisioned']
                and expressions(active['dashboard']) == expected)

    def up():
        return query('up{job=~"learning|review"}', auth) == {'learning': 1, 'review': 1}

    wait_for(provisioned, 'Grafana dashboard and data source references')
    wait_for(up, 'Prometheus scrapes both backends')
    if args.probe:
        probe_traffic(auth)

    samples, buckets = wait_panels(expected, auth, args.require_p95, args.probe)
    for job in sorted(buckets):
        print(f'{job} distinct HTTP bucket bounds: {buckets[job]:g}')
    for panel, rows in samples.items():
        values = ' '.join(f'{job}={rows[job]:.6g}' for job in sorted(rows))
        print('Panel', panel, UNITS[panel], values or 'NO DATA')
    if not complete(6, samples[6]):
        print('P95 PENDING: check histogram settings and generate non-Actuator traffic.')
    if not up():
        raise ValueError('A scrape target stopped responding')


if __name__ == '__main__':
    try:
        main()
    except HTTPError as exc:
        sys.exit(f'HTTP {exc.code}. Check Grafana login, provisioning, PromQL and backend paths.')
    except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
        sys.exit('Monitor check failed: ' + str(exc))
