# StudyHub release staging · Phase 4.1

Run in WSL Ubuntu, Python 3.10+, at the repository root. No pip packages required.
This command checks a single main revision. It does not deploy or edit a working tree.

    python3 -B scripts/test_stage_release.py -b
    python3 -B scripts/stage_release.py

Exit 3 means no main publish run was found. A failed or incomplete run, invalid artifact,
concurrent staging operation or unavailable API returns nonzero. Keep the running stack.
Exit 0 means verification succeeded. Preview never calls Docker. A local lock is used in
~/.local/state/studyhub/releases. Configure a short-lived read-only GitHub App installation
token in STUDYHUB_ACTIONS_TOKEN for private API access and downloading run artifacts.
Use Actions: read and Contents: read for this repository only. Keep it out of Git,
command history, chat, logs and the Compose .env file. A workflow's GITHUB_TOKEN stays in CI.

After the first successful main publish and after confirming GHCR read permissions, run

    python3 -B scripts/stage_release.py --pull

Use existing WSL Docker credentials for private images. Pull and image inspection both pin the Docker default context, shared with the deployment controller. The subprocess environment is limited to PATH, HOME and LANG, so Docker uses the standard configuration under the WSL home. Only the three fixed GHCR images
at the manifest digests are pulled. Each local RepoDigest and OCI revision must match.
A failed run can leave image cache entries, never a new partial override. The source GitHub
run attempt and main SHA are rechecked before writing a versioned Compose override under
~/.local/state/studyhub/releases. Only the image keys are included. An old override can
remain after a failure. Never select releases by file timestamps or fall back to latest.

This phase deliberately excludes scheduling and container changes. Before activation,
recheck main and the successful run, verify compatibility with the approved local Compose
configuration, use --no-build, preserve database volumes and prepare recovery. Avoid
running repository code from a remote release automatically. Never use staging as the
sole proof of runtime health. Tests use synthetic API and Docker responses.

## Discovery and safety boundaries

Use Windows Git (or git.exe from WSL) for a linked worktree created by Windows Git.
Run the Python scripts directly in WSL. The Windows-format .git pointer may be
unreadable by Linux Git. Keep local release state on the WSL Linux filesystem so
flock, private permissions and same-filesystem hard links work.

The reader uses [repository runs](https://docs.github.com/en/rest/actions/workflow-runs#list-workflow-runs-for-a-repository)
filtered by main, push and exact head SHA. This works even before publish.yml exists
on main. A missing candidate yields WAIT only after confirming the same main head.
An incomplete page (over 100 matching runs) fails closed. The most recent publish
run number must match the workflow ID resolved by filename, the repository, workflow
path, branch, event, SHA, successful conclusion and current positive attempt.
No fallback to an earlier successful run is allowed.

The [run artifact](https://docs.github.com/en/rest/actions/artifacts#list-workflow-run-artifacts)
must match release-manifest-{run_id}-{run_attempt}, be unexpired and belong to the
same main run. Downloads accept a direct response or one HTTPS redirect under
blob.core.windows.net or actions.githubusercontent.com without Authorization.
If GitHub changes its storage hosts, review the new destination before extending
the allowlist. The archive must match its advertised size and SHA-256. Responses
are bounded to 1 MiB. The ZIP must contain exactly one regular release-manifest.json
at its root, stored or deflated, unencrypted and at most 32 KiB. Parsing occurs in
memory. Duplicate JSON keys, unexpected fields, non-UTC timestamps, incorrect
decimal string IDs, mixed commits and unexpected GHCR references are rejected.
These checks trust the repository workflow and GitHub metadata. They do not
independently attest to the provenance of a built image.

The reader repeats discovery, run and main checks before caching and again before
publishing an override. Its lock covers one WSL user and state directory. Identical
overrides are reusable. Conflicting files are never replaced. API failures including
rate limits and 5xx responses are errors, not WAIT. Retry later with a fresh check.
No background retries or scheduler are installed. Activation must perform another
check because main can advance immediately after the final API response.

## Acceptance evidence

On 2026-12-22 the original 14 tests passed before integration changes. The expanded
suite passed 32 tests in WSL, including simulated API failure, access denial, run
changes, malformed archives and a real local lock contention check. A separate
offline experiment used the producer at ed62f54 with synthetic digest records,
mocked Docker cache operations and Compose config with placeholder environment
values. All three merged image references matched. The actual anonymous API
preview returned WAIT (3) for main d4d5a51. A real successful run, signed artifact
download, GHCR authorization, local image inspection and deployment remain untested.

The deployment controller verifies the release again and rehearses the trusted
Compose configuration before activation. A staged override alone cannot authorize
a deployment or prove that a previous deployment succeeded. See [deployment](deployment.md)
for configuration drift checks and manual recovery.

## Manifest attempt compatibility

The top-level `run_attempt` identifies the attempt that published the archive.
The reader accepts legacy manifests whose three image records all omit
`run_attempt`. Their individual build attempts are unknown. An attempt-aware
manifest must include `run_attempt` for every image. Each value is a positive
decimal string at most equal to the top-level attempt. Earlier image attempts
can appear alongside the publishing attempt for the same verified run and commit.
Partly annotated manifests and invalid attempts fail validation.

Both formats yield the same digest-pinned image references and verified release
structure. Existing Compose overrides and deployment journals use that structure.
Update the deployment reader before publishing attempt-aware manifests. The
offline reader tests exercise both formats, mixed records and invalid attempts.
