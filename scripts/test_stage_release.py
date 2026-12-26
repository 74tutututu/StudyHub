import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import zipfile
import stage_release as s


class Release(unittest.TestCase):
    def setUp(self):
        self.sha = 'a'*40
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = Path(self.folder.name)
        self.run = dict(id=7, workflow_id=4, run_number=2, repository={'full_name':s.REPO}, path=s.WORKFLOW, event='push',
                        head_branch='main', head_sha=self.sha, status='completed',
                        conclusion='success', run_attempt=2)
        self.item = dict(id=88, name='release-manifest-7-2', expired=False,
                         workflow_run=dict(id=7, head_sha=self.sha, head_branch='main'))
        self.doc = dict(release_sha=self.sha, run_id='7', run_attempt='2',
                        published_at='2026-12-22T01:02:03+00:00',
                        images={k:dict(name='ghcr.io/74tutututu/studyhub/'+k, sha=self.sha,
                                       digest='sha256:'+str(i)*64) for i,k in enumerate(s.SERVICES)})
        self.runs = [self.run]
        self.heads = [self.sha]*3
        self.bad_checksum = False
        self.extra = False
        self.prepare()

    def api(self, path, archive=False):
        if path == '/branches/main':
            return {'commit':{'sha':self.heads.pop(0)}}
        if path.startswith('/actions/runs?'):
            return {'workflow_runs': self.runs, 'total_count': len(self.runs)}
        if path == '/actions/workflows/publish.yml':
            return {'path': s.WORKFLOW, 'id': 4}
        if path == '/actions/runs/6':
            return self.runs[-1]
        if path == '/actions/runs/7':
            return self.run
        if path.startswith('/actions/runs/7/artifacts?'):
            return {'total_count':1,'artifacts':[self.item]}
        self.assertEqual(path, '/actions/artifacts/88/zip')
        self.assertTrue(archive)
        return self.archive

    def prepare(self):
        stream = io.BytesIO()
        with zipfile.ZipFile(stream,'w') as z:
            z.writestr('release-manifest.json',json.dumps(self.doc))
            if self.extra:
                z.writestr('../other','extra')
        raw = stream.getvalue()
        self.item['digest'] = 'bad' if self.bad_checksum else s.digest(raw)
        self.archive = raw
        self.item["size_in_bytes"] = len(raw)

    def stage(self,pull=True):
        self.prepare()
        with patch.object(s,'read',self.api), patch.object(s,'cache') as cache:
            self.cache = cache
            return s.stage(self.path,pull)

    def rejected(self):
        with self.assertRaises(s.Invalid):
            self.stage()
        self.assertFalse(list(self.path.iterdir()))

    def test_wait(self):
        self.runs=[]
        self.assertEqual(self.stage(),3)
        self.cache.assert_not_called()

    def test_preview(self):
        self.assertEqual(self.stage(False),0)
        self.cache.assert_not_called()
        self.assertFalse(list(self.path.iterdir()))

    def test_valid(self):
        self.assertEqual(self.stage(),0)
        self.assertEqual(self.cache.call_count,3)
        services=json.loads(next(self.path.iterdir()).read_text())['services']
        self.assertEqual(set(services),set(s.SERVICES))
        for record in services.values():
            self.assertIn('@sha256:',record['image'])

    def test_expired(self):
        self.item['expired']=True
        self.rejected()

    def test_failed(self):
        self.run['conclusion']='failure'
        self.rejected()

    def test_sha_changed(self):
        self.heads[1]='b'*40
        self.rejected()
        self.cache.assert_not_called()

    def test_wrong_run_attempt(self):
        self.doc['run_attempt']='1'
        self.rejected()

    def decode_manifest(self):
        self.prepare()
        return s.decode(self.archive, self.item['digest'], self.sha, 7, 2)

    def test_attempt_aware_and_legacy_use_the_same_digest_refs(self):
        legacy = self.decode_manifest()
        self.assertEqual(legacy, {
            name: record['name'] + '@' + record['digest']
            for name, record in self.doc['images'].items()
        })
        for name, record in self.doc['images'].items():
            record['run_attempt'] = '2' if name == 'learning' else '1'
        self.assertEqual(self.decode_manifest(), legacy)

    def test_reject_partly_annotated_manifest(self):
        for record in self.doc['images'].values():
            record['run_attempt'] = '2'
        del self.doc['images']['web']['run_attempt']
        with self.assertRaisesRegex(s.Invalid, 'Mixed legacy'):
            self.decode_manifest()

    def test_reject_invalid_image_attempt(self):
        for record in self.doc['images'].values():
            record['run_attempt'] = '2'
        for value in ('0', '02', '3', '-1', '9' * 100, 1, True, None):
            with self.subTest(value=value):
                self.doc['images']['web']['run_attempt'] = value
                with self.assertRaisesRegex(s.Invalid, 'Invalid image run attempt'):
                    self.decode_manifest()

    def test_partial(self):
        del self.doc['images']['review']
        self.rejected()

    def test_registry(self):
        self.doc['images']['web']['name']='unknown/web'
        self.rejected()

    def test_digest(self):
        self.doc['images']['web']['digest']='sha256:bad'
        self.rejected()

    def test_revision(self):
        self.doc['images']['learning']['sha']='b'*40
        self.rejected()

    def test_bad_zip_digest(self):
        self.bad_checksum=True
        self.rejected()

    def test_extra_zip(self):
        self.extra=True
        self.rejected()

    def test_docker_revision(self):
        ref='example@sha256:'+'a'*64
        data=[{'RepoDigests':[ref],'Config':{'Labels':{'org.opencontainers.image.revision':'old'}}}]
        with patch.object(s.subprocess,'run') as mock:
            mock.return_value.stdout=json.dumps(data)
            with self.assertRaises(s.Invalid):
                s.cache(ref,self.sha)


    def test_wrong_workflow_id(self):
        self.run['workflow_id'] = 9
        self.rejected()

    def test_different_artifact_source(self):
        self.item['workflow_run']['id'] = 9
        self.rejected()

    def test_attempt_changed(self):
        with patch.object(s, 'check_run', side_effect=[2, 3]):
            self.rejected()
        self.cache.assert_not_called()

    def test_newer_failed_run(self):
        self.runs.append(dict(self.run, id=6, run_number=3, conclusion='failure'))
        self.rejected()
        self.cache.assert_not_called()

    def test_main_changes_after_cache(self):
        self.heads[-1] = 'b'*40
        self.rejected()
        self.assertEqual(self.cache.call_count, 3)

    def test_busy_lock(self):
        folder = self.path / '.local/state/studyhub/releases'
        folder.mkdir(parents=True, mode=0o700)
        with (folder / 'stage.lock').open('a') as lock, patch.object(s.Path, 'home', return_value=self.path), \
                patch.object(s.sys, 'argv', ['stage_release.py']), patch.object(s, 'read') as api:
            s.fcntl.flock(lock, s.fcntl.LOCK_EX)
            with self.assertRaisesRegex(s.Invalid, 'already in progress'):
                s.main()
            api.assert_not_called()

    def test_github_unavailable(self):
        with patch.object(s, 'read', side_effect=s.HTTPError(s.API, 503, 'busy', {}, None)), \
                patch.object(s, 'cache') as cache, self.assertRaises(s.HTTPError):
            s.stage(self.path, True)
        cache.assert_not_called()
        self.assertFalse(list(self.path.iterdir()))

    def test_private_image_denied(self):
        with patch.object(s, 'read', self.api), patch.object(s.subprocess, 'run') as docker, \
                patch.dict(s.os.environ, {'STUDYHUB_ACTIONS_TOKEN': 'fixture'}):
            docker.side_effect = s.subprocess.CalledProcessError(1, 'docker', stderr='denied')
            with self.assertRaisesRegex(s.Invalid, 'GHCR read access'):
                s.stage(self.path, True)
            self.assertNotIn('STUDYHUB_ACTIONS_TOKEN', docker.call_args.kwargs['env'])
        self.assertFalse(list(self.path.iterdir()))

    def test_wrong_repo_digest(self):
        data = [{'RepoDigests': [], 'Config': {'Labels': {'org.opencontainers.image.revision': self.sha}}}]
        with patch.object(s.subprocess, 'run') as docker, self.assertRaises(s.Invalid):
            docker.return_value.stdout = json.dumps(data)
            s.cache('example@sha256:'+'a'*64, self.sha)

    def test_partial_cache(self):
        with patch.object(s, 'read', self.api), patch.object(s, 'cache', side_effect=[None, s.Invalid('stop')]):
            with self.assertRaises(s.Invalid):
                s.stage(self.path, True)
        self.assertFalse(list(self.path.iterdir()))

    def test_download_drops_auth(self):
        with patch.object(s, 'build_opener') as opener, patch.dict(s.os.environ, {'STUDYHUB_ACTIONS_TOKEN': 'fixture'}):
            request = opener.return_value.open
            redirect = {'Location': 'https://example.blob.core.windows.net/file'}
            request.side_effect = [s.HTTPError(s.API, 302, '', redirect, None), io.BytesIO(b'zip')]
            self.assertEqual(s.read('/test', archive=True), b'zip')
            self.assertTrue(request.call_args_list[0].args[0].has_header('Authorization'))
            self.assertFalse(request.call_args_list[1].args[0].has_header('Authorization'))

    def test_untrusted_redirect(self):
        with patch.object(s, 'build_opener') as opener, self.assertRaises(s.Invalid):
            opener.return_value.open.side_effect = s.HTTPError(
                s.API, 302, '', {'Location': 'https://example.org/download'}, None)
            s.read('/test', archive=True)

    def test_symbolic_link_zip(self):
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, 'w') as z:
            info = zipfile.ZipInfo('release-manifest.json')
            info.external_attr = (s.stat.S_IFLNK | 0o777) << 16
            z.writestr(info, json.dumps(self.doc))
        raw = stream.getvalue()
        with self.assertRaises(s.Invalid):
            s.decode(raw, s.digest(raw), self.sha, 7, 2)

    def test_duplicate_key(self):
        with self.assertRaises(s.Invalid):
            json.loads('{"run_id":"7","run_id":"8"}', object_pairs_hook=s.unique)

    def test_truncated_download(self):
        self.archive = self.archive[:-1]
        with patch.object(s, 'read', self.api), self.assertRaisesRegex(s.Invalid, 'Truncated'):
            s.stage(self.path, False)


    def test_conflicting_override(self):
        dest = self.path / 'release-manifest-7-2.compose.json'
        dest.write_text('existing')
        with self.assertRaisesRegex(s.Invalid, 'Conflicting'):
            self.stage()
        self.assertEqual(dest.read_text(), 'existing')
        self.assertEqual(list(self.path.iterdir()), [dest])

    def test_repeat(self):
        self.heads = [self.sha] * 6
        self.assertEqual(self.stage(), 0)
        self.assertEqual(self.stage(), 0)
        self.assertEqual(len(list(self.path.iterdir())), 1)

    def test_old_artifact_attempt(self):
        self.item['name'] = 'release-manifest-7-1'
        self.rejected()


if __name__ == '__main__':
    unittest.main()
