"""Deploy a verified StudyHub release from the local image cache."""
import argparse
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from urllib.request import ProxyHandler, build_opener

import stage_release as stage

ROOT = Path('/mnt/d/Desktop/Java/StudyHub')
BASE = ROOT / 'docker-compose.yml'
ENV = ROOT / '.env'
PROJECT = 'studyhub'
APPS = set(stage.SERVICES)
DB = {'learning-db', 'review-db'}
MON = {'prometheus', 'grafana'}
STATE = Path.home() / '.local/state/studyhub/deployment'
URLS = ('8096/', '8096/health/learning', '8096/health/review',
        '18081/actuator/health', '18082/actuator/health')
HTTP = build_opener(ProxyHandler({}), stage.NoRedirect())
UP = ['up', '-d', '--no-deps', '--no-build', '--pull', 'never', '--force-recreate']
PHASES = {'idle', 'updating', 'recovering', 'success', 'restored', 'manual'}
MOUNTS = {
    'learning-db': {'/var/lib/postgresql/data': 'studyhub_learning-db'},
    'review-db': {'/var/lib/postgresql/data': 'studyhub_review-db'},
    'learning': {'/app/state': 'studyhub_broker'},
    'prometheus': {'/prometheus': 'studyhub_prometheus-data'},
    'grafana': {'/var/lib/grafana': 'studyhub_grafana-data'},
}


class ConfigDrift(stage.Invalid):
    pass


@dataclass(frozen=True, repr=False)
class Configuration:
    # Compose config JSON already escapes literal dollars for another Compose read.
    document: str
    fingerprint: str
    hashes: dict


def ensure(ok, message):
    if not ok:
        raise stage.Invalid(message)


def validate(r):
    ensure(isinstance(r, dict) and set(r) == {'sha','run_id','workflow_id','attempt','images'}
           and re.fullmatch('[0-9a-f]{40}', r['sha'])
           and all(type(r[k]) is int and r[k] > 0 for k in ('run_id','attempt','workflow_id'))
           and set(r['images']) == APPS, 'Invalid release identity')
    for n, ref in r['images'].items():
        ensure(re.fullmatch('ghcr[.]io/74tutututu/studyhub/' + n + '@sha256:[0-9a-f]{64}', ref),
               'Invalid release image reference')


def guarded(base, merged, release):
    expected = deepcopy(base)
    for n, ref in release['images'].items():
        expected['services'][n]['image'] = ref
    ensure(expected == merged, 'Compose changes exceed image scope')


def command(*args, document=None):
    env = stage.docker_environment()
    # subprocess.run uses a pipe for input and disallows an explicit stdin then.
    input_options = {'input': document} if document is not None else {'stdin': subprocess.DEVNULL}
    return subprocess.run(['docker', '--context', stage.DOCKER_CONTEXT, *args], cwd=ROOT, env=env,
                          capture_output=True, text=True, timeout=120, check=True,
                          **input_options).stdout.strip()


def compose(*args, document=None):
    env, source = (ENV, BASE) if document is None else ('/dev/null', '-')
    return command('compose', '--project-name', PROJECT, '--project-directory', str(ROOT),
                   '--env-file', str(env), '--profile', 'monitor', '-f', str(source), *args,
                   document=document)


def snapshot():
    command('version')
    compose('version')
    ids = command('ps', '-aq', '--filter', 'label=com.docker.compose.project='+PROJECT).split()
    ensure(ids, 'StudyHub containers missing')
    result = {}
    for c in json.loads(command('inspect', *ids)):
        labels = c['Config']['Labels']
        n = labels['com.docker.compose.service']
        source = labels.get('com.docker.compose.project.config_files')
        # Managed application containers use the frozen configuration from stdin.
        sources = {str(BASE), '-'} if n in APPS else {str(BASE)}
        ensure(labels.get('com.docker.compose.project') == PROJECT, 'Unexpected Compose project name')
        ensure(labels.get('com.docker.compose.project.working_dir') == str(ROOT),
               'Unexpected Compose working directory')
        ensure(n not in result and n in APPS | DB | MON and source in sources,
               'Unexpected Compose source or replica')
        if n in DB:
            ensure(c['State'].get('Health', {}).get('Status') == 'healthy', 'Database unhealthy')
        if n in DB | MON:
            ensure(c['State']['Running'], 'Protected service is stopped')
        mounts = c['Mounts']
        volumes = {m['Destination']: m['Name'] for m in mounts if m['Type'] == 'volume'}
        ensure(volumes == MOUNTS.get(n, {})
               and all(m['RW'] for m in mounts if m['Type'] == 'volume'),
               'Unexpected persistent mount for '+n)
        result[n] = dict(id=c['Id'], image=c['Image'], running=c['State']['Running'],
                         start=c['State']['StartedAt'], volumes=volumes,
                         config=labels['com.docker.compose.config-hash'])
    ensure(DB <= result.keys(), 'Incomplete database stack')
    ensure(MON <= result.keys(), 'Prometheus and Grafana are required')
    return result


def image_ids(release):
    validate(release)
    result = {}
    for n, ref in release['images'].items():
        info, = json.loads(command('image','inspect',ref))
        ensure(ref in (info.get('RepoDigests') or []) and
               (info['Config'].get('Labels') or {}).get('org.opencontainers.image.revision') == release['sha'],
               'Local digest or revision mismatch')
        result[n] = info['Id']
    return result


def healthy(seconds=90):
    end = time.monotonic()+seconds
    while time.monotonic() < end:
        try:
            for path in URLS:
                remaining = end-time.monotonic()
                if remaining <= 0:
                    break
                with HTTP.open('http://127.0.0.1:'+path, timeout=min(3,remaining)) as response:
                    body = response.read(65537)
                    ensure(response.status == 200 and len(body)<=65536, 'Invalid HTTP response')
                    if path == URLS[0]:
                        ensure(b'<html' in body.lower() and b'StudyHub' in body, 'Unexpected home page')
                    else:
                        ensure(json.loads(body).get('status')=='UP', 'Application unavailable')
            else:
                return
        except (OSError, ValueError, AttributeError, stage.Invalid):
            pass
        time.sleep(min(2,max(0,end-time.monotonic())))
    raise stage.Invalid('Application health timeout')


@contextmanager
def locked(folder):
    folder.mkdir(parents=True,mode=0o700,exist_ok=True)
    ensure(not folder.is_symlink() and folder.stat().st_uid==os.getuid()
           and not folder.stat().st_mode & 0o077, 'Private state directory required')
    with os.fdopen(os.open(folder/'lock',os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600),'r+') as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            raise stage.Invalid('Concurrent deployment') from None
        yield


def load(folder):
    path = folder/'deployment.json'
    if not path.exists():
        return dict(phase='idle',current=None,previous=None,candidate=None,reason=None,time=None,protected=None,rollback_hashes=None,rollback_fingerprint=None)
    data = json.loads(path.read_text(), object_pairs_hook=stage.unique)
    # A pre-4.3 journal lacks a fingerprint and cannot authorize automatic recovery.
    data.setdefault('rollback_fingerprint', None)
    ensure(set(data)=={'phase','current','previous','candidate','reason','time','protected','rollback_hashes','rollback_fingerprint'}
           and data['phase'] in PHASES, 'Invalid state')
    for k in ('current','previous','candidate'):
        if data[k] is not None:
            validate(data[k])
    ensure(data['phase'] not in ('success','restored') or data['current'] is not None,
           'Missing successful release record')
    ensure(data['phase']=='idle' or data['candidate'] is not None, 'Missing candidate record')
    return data


def save(folder, data, phase, reason=None):
    data.update(phase=phase,time=datetime.now(timezone.utc).isoformat(),reason=reason)
    with tempfile.NamedTemporaryFile(mode='w',dir=folder,delete=False) as tmp:
        json.dump(data,tmp)
        tmp.flush()
        os.fsync(tmp.fileno())
    os.replace(tmp.name,folder/'deployment.json')
    fd = os.open(folder,os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def read_base():
    return json.loads(compose('config', '--format', 'json'))


def configuration(base, release):
    expected = deepcopy(base)
    if release:
        validate(release)
        for name, image in release['images'].items():
            expected['services'][name]['image'] = image
    ensure(expected['name'] == PROJECT and set(expected['services']) == APPS | DB | MON,
           'Unexpected services or Compose project name')
    # A second parse must not fetch additional configuration sources at activation.
    ensure('include' not in expected and all(
        not {'env_file', 'label_file', 'extends', 'provider'} & service.keys()
        for service in expected['services'].values()), 'Unsupported external configuration inputs')
    document = json.dumps(expected, sort_keys=True, separators=(',', ':'))
    resolved = json.loads(compose('config', '--format', 'json', document=document))
    if release:
        guarded(base, resolved, release)
    else:
        ensure(resolved == expected, 'Effective configuration changed on replay')
    hashes = dict(line.split() for line in compose('config', '--hash', '*', document=document).splitlines())
    ensure(set(hashes) == APPS | DB | MON, 'Incomplete Compose config hashes')
    approved = json.dumps([base, expected], sort_keys=True, separators=(',', ':'))
    return Configuration(document, hashlib.sha256(approved.encode()).hexdigest(), hashes)


def confirm_configuration(approved, release):
    try:
        current = configuration(read_base(), release)
    except Exception:
        raise ConfigDrift('Cannot confirm approved Compose configuration') from None
    if current != approved:
        raise ConfigDrift('Compose configuration drift detected')


def identities(snap):
    return {n:snap[n]['image'] for n in APPS if n in snap}


def protected(snap):
    return {n:v for n,v in snap.items() if n not in APPS}


def has_baseline(data):
    return (data['phase'] in ('success', 'restored', 'updating', 'recovering')
            and data['current'] is not None and isinstance(data['protected'], dict)
            and set(data['protected']) == DB | MON)


def running_configuration(current):
    snap = snapshot()
    ensure(APPS <= snap.keys() and all(v['running'] for v in snap.values()), 'Existing stack unavailable')
    base = read_base()
    approved = configuration(base, current)
    ensure(all(approved.hashes[n] == v['config'] for n, v in snap.items()), 'Running configuration drift')
    return snap, base, approved


def confirm_protected_baseline(data, snap, approved):
    ensure(has_baseline(data) and protected(snap) == data['protected'], 'Protected resources differ from journal')
    if data['phase'] == 'restored':
        ensure(approved.fingerprint == data['rollback_fingerprint'] and approved.hashes == data['rollback_hashes'],
               'Restored configuration differs from journal')


def verify_running_baseline(data):
    current = data['current']
    snap, _, approved = running_configuration(current)
    confirm_protected_baseline(data, snap, approved)
    ensure(identities(snap) == image_ids(current), 'Running version differs from journal')
    healthy()
    ensure(snapshot() == snap, 'Stack changed during baseline verification')
    confirm_configuration(approved, current)


def prepare_switch(release, baseline, approved, before=None):
    ids = image_ids(release)
    snapshot_before_update = snapshot()
    ensure(protected(snapshot_before_update) == baseline, 'Protected service changed')
    if before is not None:
        ensure(snapshot_before_update == before, 'Stack changed before apply')
    confirm_configuration(approved, release)
    return ids


def switch(ids, baseline, approved):
    # Use the exact verified document even if a source file changes after the last check.
    compose(*UP, *stage.SERVICES, document=approved.document)
    healthy()
    after = snapshot()
    ensure(identities(after) == ids and protected(after) == baseline
           and all(after[n]['running'] for n in APPS), 'Post-update identity mismatch')
    ensure(all(after[n]['config'] == approved.hashes[n] for n in after),
           'Post-update Compose config hash mismatch')


def recover(folder, data):
    if not data['current']:
        save(folder, data, 'manual', 'no_verified_baseline')
        raise stage.Invalid('Manual recovery required: no verified baseline')
    try:
        approved = configuration(read_base(), data['current'])
        ensure(approved.fingerprint == data['rollback_fingerprint']
               and approved.hashes == data['rollback_hashes'], 'Rollback configuration drift')
        ensure(protected(snapshot()) == data['protected'], 'Protected resources differ from journal')
    except Exception:
        save(folder, data, 'manual', 'rollback_configuration_unconfirmed')
        raise stage.Invalid('Manual recovery required: cannot confirm rollback configuration or protected resources') from None
    save(folder, data, 'recovering', data['reason'] or 'interrupted')
    try:
        ids = prepare_switch(data['current'], data['protected'], approved)
        switch(ids, data['protected'], approved)
    except ConfigDrift:
        save(folder, data, 'manual', 'rollback_configuration_unconfirmed')
        raise stage.Invalid('Manual recovery required: rollback configuration changed') from None
    except Exception:
        save(folder, data, 'manual', 'rollback_failed')
        raise stage.Invalid('Rollback failed; manual recovery required') from None
    save(folder, data, 'restored', data['reason'])


def deploy(folder, apply):
    with locked(folder):
        return deploy_locked(folder, load(folder), apply)


def deploy_locked(folder, data, apply, *, expected=None):
    """Run the controller while the caller holds the deployment state lock."""
    if data['phase'] == 'manual':
        print('Manual intervention required. Review the deployment journal and reconcile the stack.')
        return 1
    if data['phase'] in ('updating', 'recovering'):
        print('Recovery required', data['phase'])
        if apply:
            recover(folder, data)
        return 1

    current = data['current']
    snap, base, rollback = running_configuration(current)
    baseline = protected(snap)
    print('Current', current['sha'] if current else 'unrecorded', identities(snap))
    if has_baseline(data) or (expected is not None and apply):
        confirm_protected_baseline(data, snap, rollback)
    candidate = stage.verified_release()
    if expected is not None:
        ensure(candidate == expected, 'Release changed after scheduler caching')
    if candidate is None:
        return 3
    ids = image_ids(candidate)
    if current:
        ensure(identities(snap) == image_ids(current), 'Running version differs from journal')
    approved = configuration(base, candidate)
    healthy()
    print('Candidate', candidate['sha'], 'services', *stage.SERVICES, 'protected', *sorted(baseline))
    print('Compose', *UP, *stage.SERVICES)
    print('Check five HTTP endpoints and local image IDs. Recovery:',
          current['sha'] if current else 'manual (first deployment)')
    if current == candidate and identities(snap) == ids:
        print('Already deployed')
        return 0
    if not apply:
        return 0

    ensure(stage.verified_release() == candidate, 'Candidate changed before apply')
    confirm_configuration(approved, candidate)
    prior = data.copy()
    data.update(candidate=candidate, protected=baseline, rollback_hashes=rollback.hashes,
                rollback_fingerprint=rollback.fingerprint)
    save(folder, data, 'updating')
    try:
        ids = prepare_switch(candidate, baseline, approved, before=snap)
    except Exception:
        # The final gate failed before Compose received any mutation command.
        save(folder, prior, prior['phase'], prior['reason'])
        raise
    try:
        switch(ids, baseline, approved)
    except Exception as exc:
        data['reason'] = ('health_timeout' if isinstance(exc, stage.Invalid)
                          and str(exc) == 'Application health timeout' else 'activation_failed')
        recover(folder, data)
        raise stage.Invalid('Deployment failed; previous release restored') from None
    data.update(previous=current, current=candidate)
    save(folder, data, 'success')
    return 0


def main():
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument('--apply',action='store_true')
    return deploy(STATE,parser.parse_args().apply)


if __name__=='__main__':
    try:
        sys.exit(main())
    except stage.Invalid as exc:
        sys.exit(str(exc))
    except Exception as exc:
        sys.exit('Deployment stopped: '+type(exc).__name__)
