"""Assemble a release from the three Buildx results of one workflow run."""

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path


SERVICES = ("web", "learning", "review")
REGISTRY = "ghcr.io/74tutututu/studyhub"


def collect_images(root, sha, run_id):
    if {p.name for p in root.iterdir()} != {f"image-digest-{s}" for s in SERVICES}:
        raise ValueError("Expected exactly the web, learning and review artifacts")

    images = {}
    for service in SERVICES:
        folder = root / f"image-digest-{service}"
        path = folder / "image.json"
        if list(folder.iterdir()) != [path] or not path.is_file():
            raise ValueError(f"Expected one image.json for {service}")
        record = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(record, dict) or set(record) != {"name", "sha", "digest", "run_id"}:
            raise ValueError(f"Invalid record for {service}")
        if record["name"] != f"{REGISTRY}/{service}":
            raise ValueError(f"Unexpected image name for {service}")
        if record["sha"] != sha or record["run_id"] != run_id:
            raise ValueError(f"Commit or workflow run mismatch for {service}")
        digest = record["digest"]
        if not isinstance(digest, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
            raise ValueError(f"Invalid Buildx digest for {service}")
        images[service] = {"name": record["name"], "sha": sha, "digest": digest}
    return images


def main():
    temp = Path(os.environ["RUNNER_TEMP"])
    sha = os.environ["GITHUB_SHA"]
    run_id = os.environ["GITHUB_RUN_ID"]
    attempt = os.environ["GITHUB_RUN_ATTEMPT"]
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise ValueError("Expected a full Git SHA")
    if not all(re.fullmatch(r"[1-9][0-9]*", v) for v in (run_id, attempt)):
        raise ValueError("Invalid workflow run ID or attempt")

    images = collect_images(temp / "digests", sha, run_id)
    manifest = {
        "run_id": run_id,
        "run_attempt": attempt,
        "release_sha": sha,
        "published_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "images": images,
    }
    # A failed validation must never leave a partially written release manifest.
    temporary = temp / "release-manifest.json.tmp"
    temporary.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    temporary.replace(temp / "release-manifest.json")


if __name__ == "__main__":
    main()
