"""Assemble a release from the three Buildx results of one workflow run."""

import argparse
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen


SERVICES = ("web", "learning", "review")
REGISTRY = "ghcr.io/74tutututu/studyhub"
ARTIFACTS = {f"image-digest-{service}" for service in SERVICES}


def valid_attempt(value, maximum):
    return (isinstance(value, str) and re.fullmatch(r"[1-9][0-9]*", value)
            and (len(value), value) <= (len(maximum), maximum))


def unique_keys(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return obj


def select_artifacts(listing, run_id, sha, branch):
    """Validate run-scoped metadata before download-artifact can resolve duplicate names."""
    rows = listing["artifacts"]
    if listing["total_count"] != len(rows):
        raise ValueError("Incomplete artifact listing")
    by_name = {}
    for row in rows:
        name = row["name"]
        if not name.startswith("image-digest-"):
            continue
        if name not in ARTIFACTS or name in by_name:
            raise ValueError("Unexpected or duplicate image-digest artifact")
        identity = row.get("workflow_run") or {}
        if (str(identity.get("id")) != run_id or identity.get("head_sha") != sha
                or identity.get("head_branch") != branch):
            raise ValueError(f"Unexpected artifact identity for {name}")
        if row.get("expired") is not False:
            raise ValueError(f"Artifact expired or expiry is unknown for {name}")
        digest = row.get("digest")
        if (type(row.get("id")) is not int or row["id"] <= 0
                or not isinstance(digest, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", digest)):
            raise ValueError(f"Invalid artifact ID or digest for {name}")
        by_name[name] = row["id"]
    if by_name.keys() != ARTIFACTS or len(set(by_name.values())) != len(ARTIFACTS):
        raise ValueError("Expected three unique image-digest artifacts")
    return [by_name[f"image-digest-{service}"] for service in SERVICES]


def list_run_artifacts(repo, run_id):
    if not re.fullmatch(r"[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+", repo):
        raise ValueError("Invalid GitHub repository")
    url = f"https://api.github.com/repos/{repo}/actions/runs/{run_id}/artifacts?per_page=100"
    request = Request(url, headers={"Accept": "application/vnd.github+json"})
    request.add_unredirected_header("Authorization", "Bearer " + os.environ["GH_TOKEN"])
    with urlopen(request, timeout=30) as response:
        payload = response.read(1024 * 1024 + 1)
    if len(payload) > 1024 * 1024:
        raise ValueError("Artifact listing exceeds size limit")
    return json.loads(payload, object_pairs_hook=unique_keys)


def collect_images(root, sha, run_id, attempt):
    if {p.name for p in root.iterdir()} != ARTIFACTS:
        raise ValueError("Expected exactly the web, learning and review artifacts")

    images = {}
    for service in SERVICES:
        folder = root / f"image-digest-{service}"
        path = folder / "image.json"
        if folder.is_symlink() or list(folder.iterdir()) != [path] or path.is_symlink() or not path.is_file():
            raise ValueError(f"Expected one image.json for {service}")
        record = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
        if not isinstance(record, dict) or set(record) != {"name", "sha", "digest", "run_id", "run_attempt"}:
            raise ValueError(f"Invalid record for {service}")
        if record["name"] != f"{REGISTRY}/{service}":
            raise ValueError(f"Unexpected image name for {service}")
        if record["sha"] != sha or record["run_id"] != run_id:
            raise ValueError(f"Commit or workflow run mismatch for {service}")
        if not valid_attempt(record["run_attempt"], attempt):
            raise ValueError(f"Invalid image run attempt for {service}")
        digest = record["digest"]
        if not isinstance(digest, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
            raise ValueError(f"Invalid Buildx digest for {service}")
        images[service] = {
            "name": record["name"], "sha": sha, "digest": digest,
            "run_attempt": record["run_attempt"],
        }
    return images


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--select-artifacts", action="store_true")
    options = parser.parse_args()
    sha = os.environ["GITHUB_SHA"]
    run_id = os.environ["GITHUB_RUN_ID"]
    attempt = os.environ["GITHUB_RUN_ATTEMPT"]
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise ValueError("Expected a full Git SHA")
    if not all(re.fullmatch(r"[1-9][0-9]*", v) for v in (run_id, attempt)):
        raise ValueError("Invalid workflow run ID or attempt")

    if options.select_artifacts:
        listing = list_run_artifacts(os.environ["GITHUB_REPOSITORY"], run_id)
        selected = select_artifacts(listing, run_id, sha, os.environ["GITHUB_REF_NAME"])
        print(",".join(map(str, selected)))
        return

    temp = Path(os.environ["RUNNER_TEMP"])
    images = collect_images(temp / "digests", sha, run_id, attempt)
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
