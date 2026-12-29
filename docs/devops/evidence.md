# Evidence index

The four images below come from the reviewed Phase 7.1/7.2 archive. Grafana is the archived dashboard screenshot. The other three are Chromium captures of evidence summaries rendered from the archived JSON or logs. Their annotations identify the underlying record and verification scope.

## Continuous integration

- The CI implementation and intentionally failed gate exercise are traceable to PR #1 and PR #30. The captured API state shows a required Learning failure, `BLOCKED`, and outstanding review. The independent exercise report recorded one intentional failure in five Learning tests. [PR #1](https://github.com/74tutututu/StudyHub/pull/1) · [PR #30](https://github.com/74tutututu/StudyHub/pull/30) · [Learning job](https://github.com/74tutututu/StudyHub/actions/runs/52123869513/job/161174746947) · [CI capture](evidence/ci-gate.png)

## Release and formal deployment

- Run 52087161778 at `0951279`, attempt 1, published three GHCR images. Phase 5.1's archived release verification recorded artifact 17967181409 and the digests shown in the capture. [Publish run](https://github.com/74tutututu/StudyHub/actions/runs/52087161778) · [Manifest job](https://github.com/74tutututu/StudyHub/actions/runs/52087161778/job/161057754785) · [Release capture](evidence/ghcr-release.png)
- Phase 3.5 used a separate GitHub repository and synthetic digest records in a real Actions rerun. Same Run and SHA, with web and Review from attempt 1 and Learning from attempt 2. The one-day artifacts are historical. [PR #26](https://github.com/74tutututu/StudyHub/pull/26) · [Isolated Actions run](https://github.com/Anthology-92304/test/actions/runs/51893558566)
- Phase 5.1 formal Apply took place on 27 December 2026 at 17:53:21 UTC+8 after two isolated database restore checks. Application containers switched to `0951279`, five HTTP checks passed, and the Journal recorded success. Its local archive contains the before/after evidence and restore summary. [Controller PR #24](https://github.com/74tutututu/StudyHub/pull/24) · [Deployment procedure](../deployment.md)

## Isolated recovery and scheduling

- Phase 5.2 candidate `0951279` returned real HTTP 503 at 18:12:03.825 UTC+8, and recovery to baseline `475f69d` was confirmed at 18:13:43.729 UTC+8. Both display times use millisecond truncation, matching the UTC labels in the rollback capture. The original log timestamps were 18:12:03.825577 and 18:13:43.729994 UTC+8, yielding 99.904417 seconds (about 99.9 seconds). The archived Journal recorded `restored / health_timeout`, and repeat Preview and Apply refused the failed candidate. [Rollback capture](evidence/rollback.png) · [Baseline publish](https://github.com/74tutututu/StudyHub/actions/runs/52086923977)
- Phase 5.3 used an independent WSL user timer. On 27 December the first tick completed `apply_ok` at 18:26:51 UTC+8, and the second returned `already_deployed` at 18:27:27. The engine already held image layers. The formal Windows Preview task was observed Disabled. [Scheduler PR #28](https://github.com/74tutututu/StudyHub/pull/28) · [Scheduler procedure](../scheduled-deployment.md)

## Observability

- Both targets were UP in the 21 December low-load window. The ten panels include 4xx and 5xx, mean and P95, uptime, heap and threads. The screenshot shows 0% 4xx/5xx and mean 4.128 / 3.842 ms and P95 5.453 / 8.109 ms for Learning / Review. [Monitoring PR #23](https://github.com/74tutututu/StudyHub/pull/23) · [Monitoring configuration and checks](../monitoring.md) · [Original capture](evidence/grafana.png)

## Independent review

- Phase 7.2 fixed PR #11 at `f19e00a` and main at `0951279`. Two CI-equivalent Learning runs passed 18 tests each. The joined copy passed 21 Learning and 30 Review tests. An independent offline test kept one PostgreSQL database across an application version switch. For three synthetic accounts, access and sources changed from 403 after soft deletion to 200 on the old version. Each account retrieved two sources, and a PENDING note became READY despite the retained deletion marker. [Issue #9](https://github.com/74tutututu/StudyHub/issues/9) · [PR #11](https://github.com/74tutututu/StudyHub/pull/11) · [CI run](https://github.com/74tutututu/StudyHub/actions/runs/52250554876)
- The Phase 7.2 write-up advises a compatible rollback baseline before soft-delete writes are enabled. The final integration and freeze require team sign-off. The rollback evidence applies to the tested image pair and database state.
- AI4SE traceability covers [requirements](../ai4se/01-requirements.md), [design](../ai4se/02-design.md), [manifest implementation](https://github.com/74tutututu/StudyHub/commit/e64cd53), [baseline check review](https://github.com/74tutututu/StudyHub/commit/cf30b68) and [delivery](https://github.com/74tutututu/StudyHub/commit/475f69d).
