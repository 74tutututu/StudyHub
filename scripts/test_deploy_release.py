"""Offline tests for deployment decisions, Docker operations and recovery."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from copy import deepcopy
from unittest.mock import patch

import deploy_release as d


def release(i):
    return dict(sha=str(i)*40,run_id=i,workflow_id=7,attempt=1,
                images={n:f'ghcr.io/74tutututu/studyhub/{n}@sha256:'+str(i)*64 for n in d.APPS})


class Deployment(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder=Path(tmp.name)
        self.old,self.new=release(1),release(2)
        self.live={n:dict(id=n,image='local-'+n,running=True,start='start',volumes={},config='hash')
                   for n in d.APPS|d.DB|d.MON}
        self.actions=[]
        self.web_environment={}
        self.on_update=None
        self.failures=[]
        self.stack=contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        self.api=self.mock(d.stage,'verified_release',return_value=self.new)
        self.mock(d,'snapshot',side_effect=lambda:deepcopy(self.live))
        self.cmd=self.mock(d,'command',side_effect=self.inspect)
        self.dc=self.mock(d,'compose',side_effect=self.compose)
        self.health=self.mock(d,'healthy')
        self.output=io.StringIO()
        self.stack.enter_context(contextlib.redirect_stdout(self.output))

    def mock(self,obj,key,**kwargs):
        return self.stack.enter_context(patch.object(obj,key,**kwargs))

    def inspect(self,*args):
        self.assertEqual(args[:2],('image','inspect'))
        ref=args[2]
        return json.dumps([dict(Id=ref,RepoDigests=[ref],Config={
            'Labels':{'org.opencontainers.image.revision':ref[-1]*40}})])

    def compose(self,*args,document=None):
        config = {'name': d.PROJECT, 'services': {
            n: {'image': 'local-'+n} for n in self.live}}
        config['services']['web']['environment'] = self.web_environment
        if document is not None:
            config = json.loads(document)
        if args[:2]==('config','--hash'):
            return '\n'.join(n+' hash' for n in d.APPS|d.MON|d.DB)
        if args[0]=='config':
            return json.dumps(config)
        self.assertEqual(args,(*d.UP,*d.stage.SERVICES))
        self.assertIsNotNone(document)
        images = {n: config['services'][n] for n in d.APPS}
        self.actions.append(images)
        if self.on_update:
            self.on_update(images)
        failure=self.failures.pop(0) if self.failures else None
        for n,v in images.items():
            self.live[n]['image']=v['image']
            if failure:
                raise failure
        return ''

    def run_deploy(self,apply=True):
        return d.deploy(self.folder,apply)

    def seed(self):
        self.api.return_value=self.old
        self.assertEqual(self.run_deploy(),0)
        self.api.return_value=self.new
        self.actions.clear()

    def journal(self):
        return d.load(self.folder)

    def test_success(self):
        self.seed()
        self.assertEqual(self.run_deploy(),0)
        self.assertEqual(self.journal()['current'],self.new)
        self.assertEqual(self.journal()['previous'],self.old)
        self.assertEqual(len(self.actions),1)

    def test_skip(self):
        self.run_deploy()
        self.run_deploy()
        self.assertEqual(len(self.actions),1)

    def test_dry(self):
        self.run_deploy(False)
        self.assertFalse(self.actions)
        self.assertFalse((self.folder/'deployment.json').exists())

    def test_unverified(self):
        self.api.return_value=None
        self.assertEqual(self.run_deploy(),3)
        self.assertFalse(self.actions)

    def test_missing(self):
        self.cmd.side_effect=FileNotFoundError()
        with self.assertRaises(FileNotFoundError):
            self.run_deploy()
        self.assertFalse(self.actions)

    def test_digest(self):
        self.new['images']['web']='ghcr.io/74tutututu/studyhub/web:latest'
        with self.assertRaises(d.stage.Invalid):
            self.run_deploy()

    def test_mixed_revision(self):
        self.cmd.side_effect=lambda *a:self.inspect(*a).replace('2'*40+'"','1'*40+'"')
        with self.assertRaises(d.stage.Invalid):
            self.run_deploy()

    def test_scope(self):
        base={'services':{n:{} for n in d.APPS}}
        for key in ('command','volumes','privileged','networks','environment'):
            merged={'services':{n:{'image':v} for n,v in self.new['images'].items()}}
            merged['services']['web'][key]=True
            with self.subTest(key=key), self.assertRaises(d.stage.Invalid):
                d.guarded(base,merged,self.new)

    def test_db_unhealthy(self):
        with patch.object(d,'snapshot',side_effect=d.stage.Invalid('Database unhealthy')):
            with self.assertRaises(d.stage.Invalid):
                self.run_deploy()
        self.assertFalse(self.actions)

    def test_partial_and_restore(self):
        self.seed()
        self.failures=[RuntimeError('private-message')]
        with self.assertRaisesRegex(d.stage.Invalid,'restored'):
            self.run_deploy()
        self.assertEqual(d.identities(self.live),self.old['images'])
        self.assertEqual(self.journal()['current'],self.old)
        self.assertNotIn('private-message',self.output.getvalue()+(self.folder/'deployment.json').read_text())

    def test_health_rollback(self):
        self.seed()
        self.health.side_effect=[None,d.stage.Invalid('Application health timeout'),None]
        with self.assertRaisesRegex(d.stage.Invalid,'restored'):
            self.run_deploy()
        self.assertEqual(self.journal()['reason'],'health_timeout')

    def test_identity_after_update(self):
        self.seed()
        def mismatch():
            if len(self.actions)==1:
                self.live['web']['image']='unexpected'
        self.health.side_effect=mismatch
        with self.assertRaisesRegex(d.stage.Invalid,'restored'):
            self.run_deploy()

    def test_failed_recovery(self):
        self.seed()
        self.failures=[RuntimeError(),RuntimeError()]
        with self.assertRaisesRegex(d.stage.Invalid,'Rollback failed'):
            self.run_deploy()
        self.assertEqual(self.journal()['phase'],'manual')
        self.assertEqual(self.journal()['current'],self.old)

    def test_first_failure(self):
        self.failures=[RuntimeError()]
        with self.assertRaisesRegex(d.stage.Invalid,'no verified baseline'):
            self.run_deploy()
        self.assertIsNone(self.journal()['current'])

    def test_lock(self):
        with d.locked(self.folder),self.assertRaisesRegex(d.stage.Invalid,'Concurrent'):
            self.run_deploy()

    def test_race(self):
        self.api.side_effect=[self.old,self.new]
        with self.assertRaisesRegex(d.stage.Invalid,'changed'):
            self.run_deploy()
        self.assertFalse(self.actions)

    def test_corruption(self):
        (self.folder/'deployment.json').write_text('{')
        with self.assertRaises(ValueError):
            self.run_deploy()
        self.assertFalse(self.actions)

    def test_interrupt(self):
        self.seed()
        self.failures=[KeyboardInterrupt()]
        with self.assertRaises(KeyboardInterrupt):
            self.run_deploy()
        self.assertEqual(self.journal()['phase'],'updating')
        self.assertEqual(self.run_deploy(False),1)
        self.assertEqual(len(self.actions),1)
        self.assertEqual(self.run_deploy(),1)
        self.assertEqual(self.journal()['phase'],'restored')

    def test_protected_drift(self):
        self.seed()
        self.failures=[KeyboardInterrupt()]
        with self.assertRaises(KeyboardInterrupt):
            self.run_deploy()
        self.live['learning-db']['id']='replacement'
        with self.assertRaisesRegex(d.stage.Invalid,'protected resources'):
            self.run_deploy()
        self.assertEqual(len(self.actions),1)


    def test_drift_during_github_recheck(self):
        def release_with_drift():
            if self.api.call_count == 2:
                self.web_environment['APP_CONFIG'] = 'changed'
            return self.new
        self.api.side_effect = release_with_drift
        with self.assertRaisesRegex(d.ConfigDrift, 'drift'):
            self.run_deploy()
        self.assertEqual(self.actions, [])
        self.assertEqual(self.journal()['phase'], 'idle')

    def test_drift_at_final_gate(self):
        save = d.save

        def edit_after_journal(folder, data, phase, reason=None):
            save(folder, data, phase, reason)
            if phase == 'updating':
                self.web_environment['APP_CONFIG'] = 'changed'
        with patch.object(d, 'save', side_effect=edit_after_journal):
            with self.assertRaisesRegex(d.ConfigDrift, 'drift'):
                self.run_deploy()
        self.assertEqual(self.actions, [])
        self.assertEqual(self.journal()['phase'], 'idle')

    def test_frozen_input_survives_later_source_edit(self):
        def edit_on_invocation(images):
            self.web_environment['APP_CONFIG'] = 'late change'
            self.assertEqual(images['web']['environment'], {})
        self.on_update = edit_on_invocation
        self.assertEqual(self.run_deploy(), 0)

    def test_actual_container_hash_mismatch(self):
        self.seed()
        def change_hash():
            self.live['web']['config'] = 'bad' if len(self.actions) == 1 else 'hash'
        self.health.side_effect = change_hash
        with self.assertRaisesRegex(d.stage.Invalid, 'restored'):
            self.run_deploy()
        self.assertEqual(len(self.actions), 2)
        self.assertEqual(self.journal()['phase'], 'restored')
        self.assertEqual(self.journal()['current'], self.old)

    def test_drift_before_rollback(self):
        self.seed()
        self.failures = [RuntimeError('update failed')]
        self.on_update = lambda images: self.web_environment.update(NEW_SETTING='unexpected')
        with self.assertRaisesRegex(d.stage.Invalid, 'Manual recovery'):
            self.run_deploy()
        self.assertEqual(len(self.actions), 1)
        self.assertEqual(self.journal()['phase'], 'manual')
        self.assertEqual(self.journal()['reason'], 'rollback_configuration_unconfirmed')
        self.assertEqual(self.journal()['current'], self.old)

    def test_drift_at_rollback_final_gate(self):
        self.seed()
        self.failures = [RuntimeError('update failed')]
        save = d.save

        def edit_after_journal(folder, data, phase, reason=None):
            save(folder, data, phase, reason)
            if phase == 'recovering':
                self.web_environment['APP_CONFIG'] = 'drift'
        with patch.object(d, 'save', side_effect=edit_after_journal):
            with self.assertRaisesRegex(d.stage.Invalid, 'rollback configuration changed'):
                self.run_deploy()
        self.assertEqual(len(self.actions), 1)
        self.assertEqual(self.journal()['phase'], 'manual')

    def test_manual_apply_is_blocked(self):
        self.seed()
        d.save(self.folder, self.journal(), 'manual', 'operator_required')
        self.api.reset_mock()
        self.dc.reset_mock()
        d.snapshot.reset_mock()
        self.assertEqual(self.run_deploy(), 1)
        self.assertIn('Manual intervention required', self.output.getvalue())
        self.assertEqual(self.journal()['phase'], 'manual')
        self.api.assert_not_called()
        self.dc.assert_not_called()
        d.snapshot.assert_not_called()
        self.assertFalse(self.actions)

    def test_journal_excludes_effective_environment(self):
        self.web_environment['KEY'] = 'fixture-sensitive-value'
        self.run_deploy()
        self.assertNotIn('fixture-sensitive-value', (self.folder/'deployment.json').read_text())
        self.assertNotIn('fixture-sensitive-value', self.output.getvalue())
        self.assertRegex(self.journal()['rollback_fingerprint'], '^[a-f0-9]{64}$')


class Inspection(unittest.TestCase):
    def setUp(self):
        self.containers = {n: self.container(n) for n in d.APPS | d.DB | d.MON}

    def container(self, name):
        return {
            'Id': 'id-'+name, 'Image': 'image-'+name,
            'State': {'Running': True, 'StartedAt': 'start', 'Health': {'Status': 'healthy'}},
            'Config': {'Labels': {
                'com.docker.compose.project': d.PROJECT,
                'com.docker.compose.project.working_dir': str(d.ROOT),
                'com.docker.compose.project.config_files': str(d.BASE),
                'com.docker.compose.service': name, 'com.docker.compose.config-hash': 'hash',
            }},
            'Mounts': [{'Type': 'volume', 'Destination': target, 'Name': volume, 'RW': True}
                       for target, volume in d.MOUNTS.get(name, {}).items()],
        }

    def docker(self, *args, document=None):
        if args == ('version',) or args[0] == 'compose':
            return 'version'
        if args[0] == 'ps':
            return '\n'.join(c['Id'] for c in self.containers.values())
        self.assertEqual(args[0], 'inspect')
        return json.dumps(list(self.containers.values()))

    def check(self):
        with patch.object(d, 'command', side_effect=self.docker):
            return d.snapshot()

    def test_valid_project_and_mounts(self):
        self.containers['web']['Config']['Labels']['com.docker.compose.project.config_files'] = '-'
        self.assertEqual(set(self.check()), d.APPS | d.DB | d.MON)

    def test_wrong_project(self):
        self.containers['learning']['Config']['Labels']['com.docker.compose.project'] = 'other'
        with self.assertRaisesRegex(d.stage.Invalid, 'project name'):
            self.check()

    def test_wrong_working_directory(self):
        self.containers['learning']['Config']['Labels']['com.docker.compose.project.working_dir'] = str(d.ROOT)+'-Deployment'
        with self.assertRaisesRegex(d.stage.Invalid, 'working directory'):
            self.check()

    def test_bad_database_mount(self):
        self.containers['learning-db']['Mounts'][0]['Destination'] = '/unexpected'
        with self.assertRaisesRegex(d.stage.Invalid, 'mount for learning-db'):
            self.check()

    def test_missing_monitor(self):
        for name in d.MON:
            with self.subTest(name=name):
                self.containers.pop(name)
                with self.assertRaisesRegex(d.stage.Invalid, 'Prometheus and Grafana'):
                    self.check()
                self.containers[name] = self.container(name)

    def test_bad_monitor_mounts(self):
        for name in d.MON:
            for changes in (None, {'Name': 'unexpected'}, {'Destination': '/unexpected'}, {'RW': False}):
                with self.subTest(name=name, changes=changes):
                    self.containers[name] = self.container(name)
                    mounts = self.containers[name]['Mounts']
                    if changes is None:
                        mounts.clear()
                    else:
                        mounts[0].update(changes)
                    with self.assertRaisesRegex(d.stage.Invalid, 'mount for '+name):
                        self.check()
            self.containers[name] = self.container(name)

    def test_shared_docker_context_and_pinned_compose_stdin(self):
        ref = release(1)['images']['web']
        metadata = [{'RepoDigests': [ref], 'Config': {'Labels': {
            'org.opencontainers.image.revision': '1'*40}}}]
        with patch.dict(d.os.environ, {'DOCKER_HOST': 'tcp://other:123', 'DOCKER_CONTEXT': 'other'}):
            with patch.object(subprocess, 'run') as docker:
                docker.return_value.stdout = json.dumps(metadata)
                d.stage.cache(ref, '1'*40)
                d.compose('config', document='fixture')
        for call in docker.call_args_list:
            self.assertEqual(call.args[0][:3], ['docker', '--context', d.stage.DOCKER_CONTEXT])
            self.assertNotIn('DOCKER_HOST', call.kwargs['env'])
            self.assertNotIn('DOCKER_CONTEXT', call.kwargs['env'])
        compose = docker.call_args_list[-1]
        self.assertEqual(compose.kwargs['input'], 'fixture')
        self.assertIn('/dev/null', compose.args[0])
        self.assertNotIn(str(d.ENV), compose.args[0])
        self.assertEqual(compose.args[0][-3:], ['-f', '-', 'config'])


class Health(unittest.TestCase):
    def check(self,bodies):
        now=[0]
        def response(*args,**kwargs):
            value=io.BytesIO(next(bodies))
            value.status=200
            return value
        with patch.object(d.HTTP,'open',side_effect=response),patch.object(d.time,'monotonic',side_effect=lambda:now[0]), \
                patch.object(d.time,'sleep',side_effect=lambda seconds:now.__setitem__(0,now[0]+seconds)):
            d.healthy(2)

    def test_correct_content(self):
        self.check(iter([b'<html>StudyHub', *[b'{"status":"UP"}']*4]))

    def test_bad_home(self):
        with self.assertRaisesRegex(d.stage.Invalid,'timeout'):
            self.check(iter([b'login']))

    def test_down_with_200(self):
        with self.assertRaisesRegex(d.stage.Invalid,'timeout'):
            self.check(iter([b'<html>StudyHub',b'{"status":"DOWN"}']))


if __name__=='__main__':
    unittest.main()
