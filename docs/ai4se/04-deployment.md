# Deployment engineering record

Phase 4.1 verified the release reader against the proposed publisher contract. Its 32 offline cases cover discovery, artifact checks, immutable image references, attempts, races and caching. The live API returned WAIT for main d4d5a51.

For Phase 4.2, the assistant extracted verified_release from the reader so preview and activation can consume the same validated record. The controller binds Docker Compose to the trusted runtime directory and compares normalized Compose documents before switching the applications. The journal distinguishes interrupted activation, verified restoration and manual intervention. The proposed first-run policy accepts an unrecorded initial stack but can only automatically restore a previously verified managed release.

WSL tests simulated success, partial application replacement, timeout, invalid image identity, rollback failure and interruption between journal transitions. Mocked HTTP responses included HTTP 200 with invalid application content. The local environment was used for read-only inspection and WAIT preview. No human approval of deployment behavior or end-to-end release activation has been recorded for this phase.


## Phase 4.3 review fixes

The review identified a gap between validation and the Compose update, and a
manual state that could still enter automatic recovery. The assistant added a
retained in-memory effective configuration, repeated comparisons after release
revalidation and at the final update gate, and passed the approved document
directly to Compose. The review fixes also require runtime config hashes after
switch or rollback, a journal fingerprint for recovery, a manual state that blocks normal invocations, strict monitoring mounts and one Docker context.

In WSL, all 54 existing tests and 15 new regressions passed. The cases include
changes during GitHub revalidation and immediately before update or rollback,
post-update hash mismatch and blocked manual state. Docker inspect fixtures test
the actual project and mount validation. Compose 5.8.1 round-trip and preview
checks ran against the local trusted configuration. GitHub returned WAIT for
main d4d5a51. Actual application activation and rollback remain unverified.

## Phase 4.3 integration and PR preparation

The maintainer confirmed independent approval of Phase 4.3 and Phase 3.4. The
assistant imported the approved Phase 3.4 manifest reader into the deployment
branch and added deployment-side regressions for legacy and attempt-aware
manifests, incomplete attempt metadata and invalid attempt values. The publishing
workflow and manifest producer are outside this change.

WSL ran 69 original deployment tests and three new reader tests. An isolated
copy ran the 83 reviewed cases, including 14 producer and consumer contract
tests. All passed. The four Python files in the deployment module passed syntax
compilation. The reader verified the official legacy manifest for main
`6a21bc24fe91a503a0452ac15858e849a39d2b8c`, run `51056633236`, attempt 1.

The default deployment preview exited successfully after checking cached
images, trusted Compose inputs and five HTTP endpoints. It reported manual
recovery for a first managed deployment because the running stack had no
recorded verified baseline. Before and after snapshots matched for seven
containers and five named volumes. Actual activation and rollback still
require a separate authorized test.
