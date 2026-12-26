"""Offline scheduler tests. All Docker and GitHub operations are simulated."""

from contextlib import ExitStack, redirect_stderr, redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import URLError

import deploy_release as deploy
import scheduled_deploy as scheduler
import stage_release as stage


class SchedulerTests(unittest.TestCase):
    def setUp(self):
        self.patches = ExitStack()
        self.addCleanup(self.patches.close)
        self.root = Path(self.patches.enter_context(tempfile.TemporaryDirectory()))
        self.patches.enter_context(patch.object(scheduler, 'STATE', self.root / 'scheduler'))
        self.patches.enter_context(patch.object(deploy, 'STATE', self.root / 'deployment'))
        self.patches.enter_context(patch.object(stage, 'state_directory', return_value=self.root / 'releases'))
        self.mock(scheduler, 'load_token')
        self.engine = self.mock(scheduler, 'docker_ready')
        self.release = dict(sha='a' * 40, run_id=7, workflow_id=4, attempt=2, images={
            name: f'ghcr.io/74tutututu/studyhub/{name}@sha256:{i:064x}'
            for i, name in enumerate(stage.SERVICES, 1)
        })
        self.publish = self.mock(stage, 'verified_release', return_value=self.release)
        self.cache = self.mock(stage, 'cache')
        self.images = self.mock(deploy, 'image_ids', return_value=dict.fromkeys(deploy.APPS, 'image-id'))
        self.switch = self.mock(deploy, 'switch')
        self.hashes = dict.fromkeys(deploy.APPS | deploy.DB | deploy.MON, 'config-hash')
        self.live = {name: {'id': name, 'running': True, 'image': 'image-id', 'config': 'config-hash'}
                     for name in self.hashes}

    def mock(self, module, name, **kwargs):
        return self.patches.enter_context(patch.object(module, name, **kwargs))

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            status = scheduler.main(list(args))
        self.assertEqual(err.getvalue(), '')
        return status, json.loads(out.getvalue())

    def journal(self, phase, current=None, *, candidate=None, with_protected=True):
        with deploy.locked(deploy.STATE):
            data = deploy.load(deploy.STATE)
            data.update(current=current, candidate=candidate or self.release,
                        protected=deepcopy(deploy.protected(self.live)) if with_protected else None,
                        rollback_fingerprint='hash', rollback_hashes=self.hashes)
            deploy.save(deploy.STATE, data, phase)

    def simulated_stack(self):
        self.mock(deploy, 'snapshot', side_effect=lambda: deepcopy(self.live))
        self.mock(deploy, 'read_base', return_value={})
        self.config = self.mock(deploy, 'configuration',
                                return_value=deploy.Configuration('{}', 'hash', self.hashes))
        self.health = self.mock(deploy, 'healthy')

    def test_default_preview_runs_controller_without_switch_or_journal_write(self):
        self.simulated_stack()
        save = self.mock(deploy, 'save')
        code, event = self.run_cli()
        self.assertEqual((code, event['mode'], event['event']), (0, 'preview', 'preview_ok'))
        self.switch.assert_not_called()
        save.assert_not_called()
        self.cache.assert_not_called()
        self.assertEqual(self.publish.call_count, 2)

    def test_docker_unavailable(self):
        self.engine.side_effect = subprocess.TimeoutExpired('docker', 8)
        self.assertEqual(self.run_cli()[1]['event'], 'docker_unavailable')
        self.publish.assert_not_called()

    def test_github_network_error(self):
        self.publish.side_effect = URLError('unreachable')
        self.assertEqual(self.run_cli()[1]['event'], 'network_unavailable')
        self.cache.assert_not_called()

    def test_no_published_release(self):
        self.publish.return_value = None
        code, event = self.run_cli()
        self.assertEqual((code, event['event']), (0, 'no_release'))
        self.cache.assert_not_called()

    def test_unsuccessful_release_cannot_cache_or_deploy(self):
        self.publish.side_effect = stage.Invalid('Run is not a successful main publish')
        controller = self.mock(deploy, 'deploy_locked')
        self.assertEqual(self.run_cli()[1]['event'], 'release_unverified')
        self.cache.assert_not_called()
        controller.assert_not_called()

    def test_current_sha_and_digests_skip_only_after_runtime_verification(self):
        self.simulated_stack()
        self.journal('success', dict(self.release, attempt=1))
        controller = self.mock(deploy, 'deploy_locked')
        self.assertEqual(self.run_cli()[1]['event'], 'already_deployed')
        self.images.assert_called_once_with(dict(self.release, attempt=1))
        self.health.assert_called_once()
        self.assertEqual(self.config.call_count, 2)
        self.cache.assert_not_called()
        controller.assert_not_called()

    def test_same_sha_with_changed_digest_is_checked_as_new(self):
        previous = deepcopy(self.release)
        previous['images']['web'] = previous['images']['web'][:-1] + '9'
        self.journal('success', previous)
        controller = self.mock(deploy, 'deploy_locked', return_value=0)
        self.assertEqual(self.run_cli()[1]['event'], 'preview_ok')
        self.assertEqual(controller.call_args.kwargs['expected'], self.release)

    def test_same_release_with_image_config_or_protected_drift_does_not_deploy(self):
        self.simulated_stack()
        self.journal('success', self.release)
        before = deepcopy(self.live)
        controller = self.mock(deploy, 'deploy_locked')
        for service, field in (('web', 'image'), ('learning', 'config'), ('grafana', 'id')):
            with self.subTest(service=service, field=field):
                self.live[service][field] = 'drifted'
                code, event = self.run_cli('--apply')
                self.assertEqual((code, event['event']), (1, 'baseline_drift'))
                self.live = deepcopy(before)
        self.cache.assert_not_called()
        controller.assert_not_called()

    def test_same_release_with_failed_health_or_change_during_health_is_blocked(self):
        self.simulated_stack()
        self.journal('success', self.release)
        self.health.side_effect = stage.Invalid('Application health timeout')
        self.assertEqual(self.run_cli()[1]['event'], 'baseline_drift')

        def change_stack():
            self.live['review']['id'] = 'different-container'

        self.health.side_effect = change_stack
        self.assertEqual(self.run_cli()[1]['event'], 'baseline_drift')
        self.switch.assert_not_called()

    def test_rolled_back_candidate_is_blocked_even_when_publication_is_retried(self):
        self.journal('restored', dict(self.release, sha='b' * 40), candidate=dict(self.release, attempt=1))
        controller = self.mock(deploy, 'deploy_locked')
        for flags in ([], ['--apply']):
            code, event = self.run_cli(*flags)
            self.assertEqual((code, event['event']), (1, 'rolled_back_candidate'))
        self.images.assert_not_called()
        self.cache.assert_not_called()
        controller.assert_not_called()

    def test_running_restored_release_is_skipped_only_with_the_rollback_fingerprint(self):
        self.simulated_stack()
        self.journal('restored', self.release, candidate=dict(self.release, sha='b' * 40))
        self.assertEqual(self.run_cli()[1]['event'], 'already_deployed')
        self.config.return_value = deploy.Configuration('{}', 'changed-fingerprint', self.hashes)
        self.assertEqual(self.run_cli()[1]['event'], 'baseline_drift')
        self.cache.assert_not_called()
        self.switch.assert_not_called()

    def test_new_publication_after_rollback_returns_to_normal_checks(self):
        for changes in ('sha', 'digest'):
            candidate = deepcopy(self.release)
            if changes == 'sha':
                candidate['sha'] = 'b' * 40
            else:
                candidate['images']['learning'] = candidate['images']['learning'][:-1] + '9'
            with self.subTest(changes=changes), patch.object(deploy, 'deploy_locked', return_value=0) as controller:
                self.journal('restored', dict(self.release, sha='c' * 40))
                self.publish.return_value = candidate
                self.assertEqual(self.run_cli()[1]['event'], 'preview_ok')
                self.assertEqual(controller.call_args.kwargs['expected'], candidate)

    def test_apply_requires_verified_baseline_even_for_interrupted_first_release(self):
        controller = self.mock(deploy, 'deploy_locked')
        self.assertEqual(self.run_cli('--apply')[1]['event'], 'baseline_required')
        self.journal('updating')
        self.assertEqual(self.run_cli('--apply')[1]['event'], 'baseline_required')
        self.journal('success', self.release, with_protected=False)
        self.assertEqual(self.run_cli('--apply')[1]['event'], 'baseline_required')
        self.publish.assert_not_called()
        self.cache.assert_not_called()
        controller.assert_not_called()

    def test_new_apply_with_protected_drift_cannot_switch(self):
        self.simulated_stack()
        self.journal('success', dict(self.release, sha='b' * 40))
        self.live['prometheus']['id'] = 'different-container'
        original = (deploy.STATE / 'deployment.json').read_bytes()
        self.assertEqual(self.run_cli('--apply')[1]['event'], 'controller_failed')
        self.switch.assert_not_called()
        self.assertEqual((deploy.STATE / 'deployment.json').read_bytes(), original)

    def assert_new_candidate_rejects_protected_drift(self, service, field, value):
        self.simulated_stack()
        self.journal('success', dict(self.release, sha='b' * 40))
        original = (deploy.STATE / 'deployment.json').read_bytes()
        self.live[service][field] = value

        for flags in (['--apply'], []):
            with self.subTest(flags=flags):
                code, event = self.run_cli(*flags)
                self.assertEqual((code, event['event']), (1, 'controller_failed'))
        self.switch.assert_not_called()
        self.health.assert_not_called()
        self.assertEqual((deploy.STATE / 'deployment.json').read_bytes(), original)

    def test_new_candidate_rejects_database_container_replacement_in_both_modes(self):
        self.assert_new_candidate_rejects_protected_drift(
            'learning-db', 'id', 'replaced-database')

    def test_new_candidate_rejects_monitor_container_replacement_in_both_modes(self):
        self.assert_new_candidate_rejects_protected_drift(
            'prometheus', 'id', 'replaced-monitor')

    def test_new_candidate_rejects_persistent_mount_drift_in_both_modes(self):
        self.live['review-db']['volumes'] = {'/var/lib/postgresql/data': 'original-volume'}
        self.assert_new_candidate_rejects_protected_drift(
            'review-db', 'volumes', {'/var/lib/postgresql/data': 'different-volume'})

    def test_new_candidate_passes_preview_and_apply_with_unchanged_baseline(self):
        self.simulated_stack()
        self.journal('success', dict(self.release, sha='b' * 40))
        original = (deploy.STATE / 'deployment.json').read_bytes()

        code, event = self.run_cli()
        self.assertEqual((code, event['event']), (0, 'preview_ok'))
        self.switch.assert_not_called()
        self.assertEqual((deploy.STATE / 'deployment.json').read_bytes(), original)

        code, event = self.run_cli('--apply')
        self.assertEqual((code, event['event']), (0, 'apply_ok'))
        self.switch.assert_called_once()

    def test_release_cache_miss_verifies_all_three_before_controller(self):
        self.images.side_effect = subprocess.CalledProcessError(1, 'docker image inspect')
        controller = self.mock(deploy, 'deploy_locked', return_value=0)
        self.assertEqual(self.run_cli()[1]['sha'], self.release['sha'])
        self.assertEqual([call.args for call in self.cache.call_args_list],
                         [(ref, self.release['sha']) for ref in self.release['images'].values()])
        self.assertEqual(controller.call_args.kwargs['expected'], self.release)

    def test_image_verification_failure_stops(self):
        self.images.side_effect = subprocess.CalledProcessError(1, 'docker image inspect')
        self.cache.side_effect = stage.Invalid('digest mismatch')
        controller = self.mock(deploy, 'deploy_locked')
        self.assertEqual(self.run_cli()[1]['event'], 'image_cache_failed')
        self.cache.assert_called_once()
        controller.assert_not_called()

    def test_cached_digest_mismatch_is_not_pulled_over(self):
        self.images.side_effect = stage.Invalid('digest mismatch')
        self.assertEqual(self.run_cli()[1]['event'], 'image_cache_failed')
        self.cache.assert_not_called()

    def test_concurrent_cycle_is_rejected(self):
        with deploy.locked(scheduler.STATE):
            self.assertEqual(self.run_cli()[1]['event'], 'scheduler_lock_unavailable')
        self.engine.assert_not_called()

    def test_existing_deployment_and_staging_locks_are_honored(self):
        with deploy.locked(deploy.STATE):
            self.assertEqual(self.run_cli()[1]['event'], 'journal_unavailable')
        with stage.locked(stage.state_directory()):
            self.assertEqual(self.run_cli()[1]['event'], 'staging_lock_unavailable')
        self.publish.assert_not_called()

    def test_manual_never_recovers_even_with_apply(self):
        self.journal('manual')
        recover = self.mock(deploy, 'recover')
        self.assertEqual(self.run_cli('--apply')[1]['event'], 'manual_required')
        recover.assert_not_called()
        self.publish.assert_not_called()

    def test_interrupted_journal_only_recovers_when_explicit(self):
        recover = self.mock(deploy, 'recover')
        for phase in ('updating', 'recovering'):
            with self.subTest(phase=phase):
                self.journal(phase, dict(self.release, sha='b' * 40))
                recover.reset_mock()
                self.assertEqual(self.run_cli()[1]['event'], 'recovery_required')
                recover.assert_not_called()
                self.assertEqual(self.run_cli('--apply')[1]['event'], 'recovered')
                recover.assert_called_once()
        self.publish.assert_not_called()
        self.cache.assert_not_called()

    def test_refuse_different_release_between_cache_and_controller(self):
        self.simulated_stack()
        self.journal('success', dict(self.release, sha='b' * 40))
        original = (deploy.STATE / 'deployment.json').read_bytes()
        other = deepcopy(self.release)
        other['attempt'] += 1
        self.publish.side_effect = [self.release, other]
        self.assertEqual(self.run_cli('--apply')[1]['event'], 'controller_failed')
        self.switch.assert_not_called()
        self.assertEqual((deploy.STATE / 'deployment.json').read_bytes(), original)

    def test_apply_is_exact_opt_in(self):
        controller = self.mock(deploy, 'deploy_locked', return_value=0)
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            scheduler.main(['--app'])
        controller.assert_not_called()
        self.assertEqual(self.run_cli()[1]['event'], 'preview_ok')
        self.assertIs(controller.call_args.args[2], False)
        self.journal('success', dict(self.release, sha='b' * 40))
        self.assertEqual(self.run_cli('--apply')[1]['event'], 'apply_ok')
        self.assertIs(controller.call_args.args[2], True)

    def test_log_does_not_retain_core_output_or_exception_arguments(self):
        secret = 'DEV_PASSWORD=example-secret Authorization=Bearer sample-token'

        def fail():
            print(secret)
            print(secret, file=sys.stderr)
            raise URLError(secret)

        self.publish.side_effect = fail
        code, record = self.run_cli()
        log = (scheduler.STATE / 'scheduler.log').read_text()
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(log), record)
        self.assertNotIn(secret, log)
        self.assertEqual(record['event'], 'network_unavailable')


if __name__ == '__main__':
    unittest.main()
