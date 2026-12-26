"""Run one StudyHub release check. Preview is the default."""

import argparse
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timezone
import json
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import stat
import subprocess
from urllib.error import URLError

import deploy_release as deploy
import stage_release as stage


STATE = Path.home() / '.local/state/studyhub/scheduler'
TOKEN_FILE = Path.home() / '.config/studyhub/actions-token'
SUCCESS = {'no_release', 'already_deployed', 'preview_ok', 'apply_ok'}


def docker_ready():
    result = subprocess.run(
        ['docker', '--context', stage.DOCKER_CONTEXT, 'version', '--format', '{{.Server.Version}}'],
        env=stage.docker_environment(), stdin=subprocess.DEVNULL, capture_output=True,
        timeout=8, check=True,
    )
    stage.require(result.stdout.strip(), 'Missing Docker server version')


def load_token():
    if os.getenv('STUDYHUB_ACTIONS_TOKEN'):
        return
    try:
        fd = os.open(TOKEN_FILE, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return
    with os.fdopen(fd, 'rb') as source:
        info = os.fstat(source.fileno())
        stage.require(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_size <= 4096
                      and not info.st_mode & 0o077, 'Private Actions token file required')
        token = source.read(4097).strip()
        stage.require(0 < len(token) <= 4096 and not any(byte <= 32 or byte >= 127 for byte in token),
                      'Invalid Actions token file')
        os.environ['STUDYHUB_ACTIONS_TOKEN'] = token.decode('ascii')


def same_release(record, release):
    return record is not None and record['sha'] == release['sha'] and record['images'] == release['images']


def run_cycle(apply):
    failure = 'docker_unavailable'
    sha = None
    try:
        docker_ready()
        failure = 'journal_unavailable'
        # Lock order: scheduler, deployment, staging. The standalone commands
        # only acquire their own lock and cannot interleave a deployment here.
        with deploy.locked(deploy.STATE):
            journal = deploy.load(deploy.STATE)
            if journal['phase'] == 'manual':
                return 'manual_required', None
            if apply and not deploy.has_baseline(journal):
                return 'baseline_required', None
            if journal['phase'] in ('updating', 'recovering'):
                failure = 'recovery_failed'
                deploy.deploy_locked(deploy.STATE, journal, apply)
                return ('recovered' if apply else 'recovery_required'), None

            failure = 'credential_unavailable'
            load_token()
            failure = 'staging_lock_unavailable'
            with stage.locked(stage.state_directory()):
                failure = 'release_unverified'
                release = stage.verified_release()
                if release is None:
                    return 'no_release', None
                deploy.validate(release)
                sha = release['sha']
                if journal['phase'] == 'restored' and same_release(journal['candidate'], release):
                    return 'rolled_back_candidate', sha
                if same_release(journal['current'], release):
                    failure = 'baseline_drift'
                    deploy.verify_running_baseline(journal)
                    return 'already_deployed', sha

                failure = 'image_cache_failed'
                try:
                    deploy.image_ids(release)
                except subprocess.CalledProcessError:
                    # A cache miss may be resolved by the existing pull and
                    # verification path. A present but mismatched image fails.
                    for ref in release['images'].values():
                        stage.cache(ref, sha)

            failure = 'controller_failed'
            if deploy.deploy_locked(deploy.STATE, journal, apply, expected=release) == 0:
                return ('apply_ok' if apply else 'preview_ok'), sha
    except (URLError, TimeoutError):
        if failure in ('release_unverified', 'controller_failed'):
            return 'network_unavailable', sha
    except Exception:
        # Exception arguments can include command output or signed URLs.
        pass
    return failure, sha


def record(event, apply, sha=None, handler=None):
    message = json.dumps({
        'utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'mode': 'apply' if apply else 'preview',
        'event': event,
        'sha': sha,
    })
    if handler:
        with open(os.devnull, 'w') as sink, redirect_stderr(sink):
            handler.handle(logging.makeLogRecord({'msg': message}))
    print(message, flush=True)
    return 0 if event in SUCCESS else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--apply', action='store_true', help='explicitly allow real deployment and recovery')
    apply = parser.parse_args(argv).apply
    try:
        with deploy.locked(STATE):
            try:
                handler = RotatingFileHandler(STATE / 'scheduler.log', maxBytes=256 * 1024,
                                              backupCount=3, encoding='utf-8')
            except OSError:
                return record('log_unavailable', apply)
            try:
                with open(os.devnull, 'w') as sink, redirect_stdout(sink), redirect_stderr(sink):
                    event, sha = run_cycle(apply)
                return record(event, apply, sha, handler)
            finally:
                handler.close()
    except (OSError, stage.Invalid):
        return record('scheduler_lock_unavailable', apply)


if __name__ == '__main__':
    raise SystemExit(main())
