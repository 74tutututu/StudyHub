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

## Phase 4.4 scheduled deployment

The maintainer selected Windows Task Scheduler, Ubuntu WSL2 and Python. The
assistant kept the verified release reader and deployment state machine, exposed
their existing lock boundaries to the scheduler, and added an independent lock
across each cycle. A candidate verified before caching must match the release
seen by the controller. A `manual` journal blocks both modes and an interrupted
cycle can only use the controller's recovery path.

The assistant added a Preview-only task installer and removal script. The
Python action requires the full explicit `--apply` flag for real deployment.
Tests simulate unavailable Docker and GitHub, failed releases and images,
duplicate SHAs, lock contention, manual and interrupted states, candidate
changes and output containing dummy secrets. All 72 existing deployment and
compatibility cases and 16 new scheduler cases passed. The isolated combined
run also passed 14 Phase 3.4 publisher and reader contract tests, for 102 total.
Windows accepted one five-minute registration and retained its definition
across repeated installation. Actual deployment and rollback remain outside
the recorded acceptance scope.

The 15:16 and 15:21 Windows triggers on 2026-12-23 both finished with exit 0
and `preview_ok` for main `08e935b331d74a72cba1645ec690d8d0a5f491a2`.
The earlier trigger rejected the still-unverified publication. The overlapping
manual preview and timer exercised the cycle lock. Seven running containers
and five named volumes matched the pre-acceptance snapshot. The Preview task
remains enabled and there is no Apply task. [Verified publication](https://github.com/74tutututu/StudyHub/actions/runs/51272469346)

## Phase 4.5 final safety review

The maintainer requested targeted changes to the scheduler and Windows
duplicate-registration check. The assistant paired the release SHA with all
three digest references and used the existing controller checks to validate
the live stack before reporting `already_deployed`. In `restored`, the same
rolled-back candidate is blocked even if it was published again. The
scheduler rejects unattended Apply without a verified journal baseline. The
controller still owns an authorized first manual deployment.

The Windows validator uses the exported task definition. It compares the
authorized Preview command and directory, user and principal, trigger and
overlap policy. Regression tests exercise changed task definitions in memory
and verify that repeating installation leaves the real one intact. Runtime
drift, rollback suppression and Apply gating are tested with simulated inputs.

The isolated suite passed all 110 cases, including the 102 retained cases.
Windows rejected 12 kinds of altered task definitions evaluated in memory.
The existing task completed both the 15:36 and 15:41 Preview cycles with
exit 0. Before and after, the task definition, seven container records and
five named volume records matched. The verification used Preview only.
