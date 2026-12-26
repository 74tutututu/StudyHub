"""Offline publisher/consumer contract and run-scoped artifact selection tests."""

import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import release_manifest as publisher

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import stage_release as reader


class ManifestTests(unittest.TestCase):
    sha = "a" * 40
    run_id = "123"
    attempt = "2"

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.records = {
            name: {"name": f"{publisher.REGISTRY}/{name}", "sha": self.sha,
                   "digest": f"sha256:{i:064x}", "run_id": self.run_id, "run_attempt": self.attempt}
            for i, name in enumerate(publisher.SERVICES, 1)
        }
        self.expected = {name: f"{r['name']}@{r['digest']}" for name, r in self.records.items()}
        self.listing = {"total_count": 3, "artifacts": [
            {"name": f"image-digest-{name}", "id": i, "expired": False,
             "digest": "sha256:" + "c" * 64, "workflow_run": {
                 "id": int(self.run_id), "head_sha": self.sha, "head_branch": "main"}}
            for i, name in enumerate(publisher.SERVICES, 11)
        ]}

    def select(self):
        return publisher.select_artifacts(self.listing, self.run_id, self.sha, "main")

    def publish(self):
        for name, record in self.records.items():
            folder = self.root / "digests" / f"image-digest-{name}"
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "image.json").write_text(json.dumps(record), encoding="utf-8")
        env = {"RUNNER_TEMP": str(self.root), "GITHUB_SHA": self.sha,
               "GITHUB_RUN_ID": self.run_id, "GITHUB_RUN_ATTEMPT": self.attempt}
        with patch.dict(os.environ, env), patch.object(sys, "argv", ["release_manifest.py"]):
            publisher.main()
        return json.loads((self.root / "release-manifest.json").read_text(encoding="utf-8"))

    def consume(self, doc):
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w") as z:
            z.writestr("release-manifest.json", json.dumps(doc))
        data = archive.getvalue()
        return reader.decode(data, reader.digest(data), self.sha, int(self.run_id), int(self.attempt))

    def rejected_publication(self):
        with self.assertRaises(ValueError):
            self.publish()
        self.assertFalse((self.root / "release-manifest.json").exists())

    def test_same_attempt(self):
        self.assertEqual(self.select(), [11, 12, 13])
        doc = self.publish()
        self.assertEqual({r["run_attempt"] for r in doc["images"].values()}, {"2"})
        self.assertEqual(self.consume(doc), self.expected)

    def test_failed_job_retry_uses_two_older_artifacts(self):
        self.records["web"]["run_attempt"] = "1"
        self.records["review"]["run_attempt"] = "1"
        learning_artifact = self.listing["artifacts"].pop(1)
        learning_record = self.records.pop("learning")
        self.listing["total_count"] = 2
        self.attempt = "1"
        with self.assertRaisesRegex(ValueError, "three unique"):
            self.select()
        self.rejected_publication()

        self.attempt = "2"
        self.records["learning"] = learning_record
        self.listing["artifacts"].append(learning_artifact)
        self.listing["total_count"] = 3
        self.assertEqual(self.select(), [11, 12, 13])
        doc = self.publish()
        self.assertEqual({n: r["run_attempt"] for n, r in doc["images"].items()},
                         {"web": "1", "learning": "2", "review": "1"})
        self.assertEqual(doc["run_id"], self.run_id)
        self.assertEqual({r["sha"] for r in doc["images"].values()}, {self.sha})
        self.assertEqual(self.consume(doc), self.expected)

    def test_bad_image_attempt_in_producer(self):
        for value in ("0", "-1", "01", "3", "9" * 100, 1, True, None):
            with self.subTest(value=value):
                self.records["web"]["run_attempt"] = value
                self.rejected_publication()

    def test_wrong_run_id_and_sha_in_producer(self):
        self.records["web"]["run_id"] = "999"
        self.rejected_publication()
        self.records["web"]["run_id"] = self.run_id
        self.records["web"]["sha"] = "b" * 40
        self.rejected_publication()

    def test_missing_attempt_in_producer(self):
        del self.records["learning"]["run_attempt"]
        self.rejected_publication()

    def test_missing_artifact(self):
        self.listing["artifacts"].pop()
        self.listing["total_count"] -= 1
        with self.assertRaises(ValueError):
            self.select()
        del self.records["review"]
        self.rejected_publication()

    def test_duplicate_artifact(self):
        self.listing["artifacts"].append(dict(self.listing["artifacts"][0], id=99))
        self.listing["total_count"] += 1
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.select()

    def test_duplicate_artifact_id(self):
        self.listing["artifacts"][1]["id"] = self.listing["artifacts"][0]["id"]
        with self.assertRaisesRegex(ValueError, "unique"):
            self.select()

    def test_expired_artifact(self):
        self.listing["artifacts"][0]["expired"] = True
        with self.assertRaisesRegex(ValueError, "expired"):
            self.select()

    def test_artifact_identity_mismatch(self):
        identity = self.listing["artifacts"][0]["workflow_run"]
        for key, wrong in (("id", 999), ("head_sha", "b" * 40), ("head_branch", "other")):
            with self.subTest(key=key), patch.dict(identity, {key: wrong}):
                with self.assertRaisesRegex(ValueError, "identity"):
                    self.select()

    def test_incomplete_artifact_listing(self):
        self.listing["total_count"] += 1
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            self.select()

    def test_next_generation_and_legacy_derive_identical_digests(self):
        doc = self.publish()
        self.assertEqual(self.consume(doc), self.expected)
        for record in doc["images"].values():
            del record["run_attempt"]
        self.assertEqual(self.consume(doc), self.expected)

    def test_consumer_rejects_partial_provenance(self):
        doc = self.publish()
        del doc["images"]["web"]["run_attempt"]
        with self.assertRaisesRegex(reader.Invalid, "Mixed legacy"):
            self.consume(doc)

    def test_consumer_rejects_invalid_attempt(self):
        doc = self.publish()
        for value in ("0", "02", "3", "-1", 1, None):
            with self.subTest(value=value):
                doc["images"]["web"]["run_attempt"] = value
                with self.assertRaisesRegex(reader.Invalid, "Invalid image run attempt"):
                    self.consume(doc)


if __name__ == "__main__":
    unittest.main()
