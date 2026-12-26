"""StudyHub: verify the main release and optionally cache immutable images in WSL."""
import argparse
from contextlib import contextmanager
from datetime import datetime
import fcntl
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request
import zipfile

DOCKER_CONTEXT = 'default'
REPO = '74tutututu/StudyHub'
API = 'https://api.github.com/repos/' + REPO
SERVICES = ('web', 'learning', 'review')
WORKFLOW = '.github/workflows/publish.yml'
LIMIT = 1024 * 1024


class Invalid(Exception):
    pass


def require(ok, message):
    if not ok:
        raise Invalid(message)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), 'Duplicate JSON key')
    return obj


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def read(path, archive=False):
    token = os.getenv('STUDYHUB_ACTIONS_TOKEN')
    headers = {'Accept': 'application/vnd.github+json', 'User-Agent': 'StudyHub-D'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    opener = build_opener(NoRedirect)
    try:
        response = opener.open(Request(API + path, headers=headers), timeout=20)
    except HTTPError as error:
        if not archive or error.code != 302:
            raise
        url = error.headers.get('Location', '')
        error.close()
        parts = urlsplit(url)
        require(parts.scheme == 'https' and parts.hostname and parts.username is None
                and parts.port in (None, 443) and not parts.fragment
                and parts.hostname.endswith(('.blob.core.windows.net', '.actions.githubusercontent.com')),
                'Invalid download redirect')
        # Use a fresh request without the GitHub credential. Never log the signed URL.
        response = opener.open(Request(url), timeout=30)
    with response:
        payload = response.read(LIMIT + 1)
    require(len(payload) <= LIMIT, 'Response exceeds limit')
    return payload if archive else json.loads(payload, object_pairs_hook=unique)


def digest(data):
    return 'sha256:' + hashlib.sha256(data).hexdigest()


def decode(raw, checksum, sha, rid, attempt):
    require(digest(raw) == checksum, 'Archive SHA-256 mismatch')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        require(z.namelist() == ['release-manifest.json'], 'Unexpected archive entries')
        entry = z.infolist()[0]
        require(entry.orig_filename == entry.filename and
                stat.S_IFMT(entry.external_attr >> 16) in (0, stat.S_IFREG)
                and entry.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                and 0 < entry.file_size <= 32768 and not entry.flag_bits & 1, 'Invalid manifest size or encryption')
        doc = json.loads(z.read(entry), object_pairs_hook=unique)
    require(isinstance(doc, dict) and set(doc) == {'release_sha','run_id','run_attempt','published_at','images'},
            'Unexpected manifest schema')
    require((doc['release_sha'], doc['run_id'], doc['run_attempt']) ==
            (sha, str(rid), str(attempt)), 'Manifest identity mismatch')
    stamp = doc['published_at']
    require(re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(Z|\+00:00)', stamp),
            'Expected UTC publication time')
    datetime.fromisoformat(stamp.replace('Z', '+00:00'))
    require(isinstance(doc['images'], dict) and set(doc['images']) == set(SERVICES), 'Incomplete or extra services')
    refs = {}
    # Accept the published legacy format or uniform attempt-aware records.
    provenance_fields = set()
    for name in SERVICES:
        image = doc['images'][name]
        expected = 'ghcr.io/' + REPO.lower() + '/' + name
        fields = {'name', 'sha', 'digest'}
        require(isinstance(image, dict) and set(image) in (fields, fields | {'run_attempt'})
                and image['name'] == expected
                and image['sha'] == sha and isinstance(image['digest'], str)
                and re.fullmatch('sha256:[0-9a-f]{64}', image['digest']),
                'Invalid image record: ' + name)
        has_attempt = 'run_attempt' in image
        provenance_fields.add(has_attempt)
        if has_attempt:
            value = image['run_attempt']
            maximum = str(attempt)
            require(isinstance(value, str) and re.fullmatch(r'[1-9][0-9]*', value)
                    and (len(value), value) <= (len(maximum), maximum),
                    'Invalid image run attempt: ' + name)
        refs[name] = expected + '@' + image['digest']
    require(len(provenance_fields) == 1, 'Mixed legacy and attempt-aware image records')
    return refs


def head():
    value = read('/branches/main')['commit']['sha']
    require(re.fullmatch('[0-9a-f]{40}', value), 'Invalid main SHA')
    return value


def discover(sha):
    # The workflow endpoint can be absent before publish.yml reaches main.
    result = read('/actions/runs?branch=main&event=push&head_sha=' + sha + '&per_page=100')
    rows = result['workflow_runs']
    require(isinstance(rows, list) and result['total_count'] == len(rows),
            'Incomplete run list, refusing ambiguous selection')
    candidates = [r for r in rows if r['path'] == WORKFLOW]
    if not candidates:
        return None
    workflow = read('/actions/workflows/publish.yml')
    wid = workflow['id']
    require(type(wid) is int and wid > 0 and workflow['path'] == WORKFLOW,
            'Unexpected workflow identity')
    for row in candidates:
        require(row['workflow_id'] == wid and type(row['id']) is int and row['id'] > 0
                and type(row['run_number']) is int and row['run_number'] > 0,
                'Unexpected publish run')
    latest = max(candidates, key=lambda r: r['run_number'])
    return latest['id'], wid


def check_run(rid, sha, wid):
    run = read('/actions/runs/' + str(rid))
    require(type(run['id']) is int and run['id'] == rid and run['workflow_id'] == wid and run['repository']['full_name'] == REPO
            and run['path'] == WORKFLOW and run['event'] == 'push'
            and run['head_branch'] == 'main' and run['head_sha'] == sha
            and run['status'] == 'completed' and run['conclusion'] == 'success',
            'Run is not a successful main publish')
    attempt = run['run_attempt']
    require(type(attempt) is int and attempt > 0, 'Invalid run attempt')
    return attempt


def docker_environment():
    return {key: os.environ[key] for key in ('PATH', 'HOME', 'LANG') if key in os.environ}


def cache(ref, sha):
    env = docker_environment()

    def docker(*args):
        return subprocess.run(['docker', '--context', DOCKER_CONTEXT, *args], check=True, capture_output=True,
                              timeout=300, env=env, text=True).stdout
    try:
        docker('pull', ref)
    except subprocess.CalledProcessError:
        raise Invalid('Docker pull failed. Check GHCR read access and connectivity.') from None
    info = json.loads(docker('image','inspect',ref))[0]
    digests = info.get('RepoDigests')
    labels = (info.get('Config') or {}).get('Labels') or {}
    require(isinstance(digests, list) and ref in digests
            and labels.get('org.opencontainers.image.revision') == sha,
            'Local image digest or revision mismatch')


def verified_release():
    sha = head()
    selected = discover(sha)
    if selected is None:
        require(head() == sha, 'Main changed during discovery')
        print('WAIT: no publish run for main', sha)
        return None
    rid, wid = selected
    attempt = check_run(rid, sha, wid)
    name = f'release-manifest-{rid}-{attempt}'
    items = read(f'/actions/runs/{rid}/artifacts?name={name}&per_page=100')
    require(items['total_count'] == len(items['artifacts']) == 1, 'Expected one release artifact')
    item = items['artifacts'][0]
    aid = item['id']
    require(type(aid) is int and aid > 0 and item['name'] == name and item['expired'] is False,
            'Wrong or expired artifact')
    source = item['workflow_run']
    require(source['id'] == rid and source['head_sha'] == sha and source['head_branch'] == 'main',
            'Artifact belongs to a different run')
    require(0 < item['size_in_bytes'] <= LIMIT, 'Invalid archive size')
    raw = read(f'/actions/artifacts/{aid}/zip', archive=True)
    require(len(raw) == item['size_in_bytes'], 'Truncated archive')
    refs = decode(raw, item['digest'], sha, rid, attempt)

    recheck_release(sha, rid, wid, attempt)
    return dict(sha=sha, run_id=rid, workflow_id=wid, attempt=attempt, images=refs)


def recheck_release(sha, rid, wid, attempt):
    require(discover(sha) == (rid, wid) and check_run(rid, sha, wid) == attempt
            and head() == sha, 'Release changed during staging')


def stage(folder, pull):
    release = verified_release()
    if release is None:
        return 3
    sha, rid, attempt = release['sha'], release['run_id'], release['attempt']
    refs = release['images']
    name = f'release-manifest-{rid}-{attempt}'
    if pull:
        for ref in refs.values():
            cache(ref, sha)
        recheck_release(sha, rid, release['workflow_id'], attempt)
    print('Verified', sha, 'run', rid, 'attempt', attempt)
    for ref in refs.values():
        print(ref)
    if pull:
        result = {'services': {key: {'image': ref} for key,ref in refs.items()}}
        dest = folder / (name + '.compose.json')
        with tempfile.TemporaryDirectory(dir=folder) as scratch:
            tmp = Path(scratch) / 'override.json'
            tmp.write_text(json.dumps(result, indent=2), encoding='utf-8')
            # Publish atomically, without clobbering a previous run's local file.
            try:
                os.link(tmp, dest)
            except FileExistsError:
                require(not dest.is_symlink() and dest.is_file() and dest.read_bytes() == tmp.read_bytes(),
                        'Conflicting local override, refusing to overwrite')
        print('Cached only. Compose override:', dest)
    return 0


def state_directory():
    return Path.home() / '.local/state/studyhub/releases'


@contextmanager
def locked(folder):
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    info = folder.lstat()
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid()
            and not info.st_mode & 0o077, 'Expected private release directory (0700)')
    fd = os.open(folder / 'stage.lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'r+') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Invalid('Staging already in progress') from None
        yield


def main():
    args = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    args.add_argument('--pull', action='store_true', help='cache images and write an override only')
    opts = args.parse_args()
    folder = state_directory()
    with locked(folder):
        return stage(folder, opts.pull)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Invalid as exc:
        sys.exit(str(exc))
    except HTTPError as exc:
        sys.exit(f'GitHub/download HTTP {exc.code}. Check Actions read access and artifact validity.')
    except Exception as exc:
        sys.exit('Staging stopped: ' + type(exc).__name__)
