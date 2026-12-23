# Monitoring development record · D · 2026-12-21

## Review trail

D requested a separate monitoring branch, limited initial rollout to monitoring, then authorized one backend refresh to enable histograms and finally a restart of only Prometheus and Grafana. The AI assistant reviewed the supplied patch, ran local checks and proposed changes. D reported functional acceptance of phases 6.1 and 6.2. The measurements below were collected by tools. Independent human review of the 6.3 code and results remains pending.

- Phase 6.1 established read-only provisioning and checks for the two targets. The existing Java containers had no histogram buckets. The checker allowed a pending P95 during that stage.
- Phase 6.2 recreated the two backends with unchanged images. Each exposed 69 distinct bounds. One rate estimate reached about 250 ms for four requests totaling about 24 ms. The assistant proposed a guarded observed delta and made P95 mandatory in the startup check. D requested controlled comparison before accepting this choice.
- Phase 6.3 tested both algorithms against identical synthetic counters using promtool 3.5.0. Initial exact comparisons exposed floating-point noise and NaN equality issues. Assertions now use rounded microseconds or explicit NaN checks. The cold follow-up fixture places the increment at the final in-window scrape.

## Synthetic cases

These are histogram estimates in ms for 10 ms, 300 ms and +Inf bounds. All 18 assertions passed. Missing means an empty vector.

| Scenario | Standard rate | Guarded observed change |
| --- | ---: | ---: |
| Steady traffic | 155 | 155 |
| Four fast requests after older slow traffic | 126 | 9.5 |
| Idle | NaN | NaN |
| Only one cold scrape | Missing | NaN |
| 20% slow tail | 227.5 | 227.5 |
| Visible reset | 9.5 | Missing |
| Three missed scrapes with usable endpoints | 9.5 | 9.5 |
| Two replicas with unequal traffic | 155 | 155 |
| First fast completion after cold baseline | 126 | 9.5 |

For the low-volume case the lower bucket starts at zero. Its extrapolated share is 11/12 instead of 1. Interpolating the remaining mass gives 10 + (0.95 - 11/12) / (1 - 11/12) × 290 = 126 ms. The observed increments are 4, 4, 4. Interpolation in the first bucket gives 9.5 ms. The test criterion is consistency with observed bucket counts. We retain the guarded query for this single-instance demo and accept a missing point on a detected reset. The gap case has matching sample coverage and cannot establish accuracy during unequal outages. See [operating limits](../monitoring.md).

## Live checks in WSL

At 21:30 Beijing time only the two monitors restarted. Seven container IDs and five named volume creation times were unchanged. Historical queries at Unix time 1797857320 returned identical values across 12 samples from seven panels, including Learning 5.452595 ms and Review 8.108987 ms P95. The same Grafana SQLite file and pre-existing account creation timestamp were observed. Both provisioning and data source health passed separately. This covered a restart only.

Running start-monitor.sh followed by the strict checker produced 9 → 13 → 17 successful OpenAPI requests per backend. All ten panels passed twice. The second P95 estimates were 31.3175 and 42.5023 ms. These requests exercise monitoring and cannot characterize application performance. No business service restarted during phase 6.3.

For independent review, rerun the [documented checks](../monitoring.md), inspect panel 6 alongside the fixtures and compare historical values at a fixed time within the retention period. Do not include credentials or private request data in evidence.

## Phase 6.4 · 2026-12-22

D reported completion of independent review and identified a 60-second timeout shorter than the 120-second reset guard. The assistant retained panel 6, introduced a strict 180-second polling deadline, kept 60 seconds for ordinary checks and limited refresh traffic to one extra GET per backend with explicit probing. A falling OpenAPI counter can invalidate the initial baseline. Target failure during polling has a separate error.

The first live run found a scope error in final reporting after the query checks passed. The helper is now shared and a CLI regression case covers this path. Eight offline tests passed, including recovery at simulated seconds 85 and 145, expiry at 60 and 180, passive mode, immediate success and target failure. No live reset was induced.

Both Compose configurations and nine PromQL cases passed. After the fix, startup and strict verification each passed ten panels. Successful OpenAPI counts progressed from 4 to 8 to 12 per service. Final P95 estimates were 3.076 ms and 3.355 ms for Learning and Review. Seven container snapshots and five volume records matched. These are diagnostic requests only. The earlier persistence experiment was not repeated.

## Phase 6.4 PR #23 review follow-up · 2026-12-23

- **Single-instance acceptance.** D confirmed one Learning instance and one Review instance for the four-person delivery plan. The assistant documented how concurrent users share those instances and why strict acceptance retains `Multiple samples per job`. Multi-replica monitoring remains future work. The dashboard PromQL and observed-delta P95 calculation were preserved.
- **Active histogram configuration.** The assistant checked the histogram flag on both running backends and confirmed bucket series at each Actuator endpoint. After four read-only OpenAPI requests per backend, Grafana returned 69 distinct non-Actuator bucket bounds per service and all ten panels passed at the same query time. Panel 6 returned 9.577 ms for Learning and 5.383 ms for Review. These values characterize the diagnostic sample. The running containers already had the required settings.
- **Validation before startup.** The assistant moved `promtool check config` ahead of Compose startup. The command uses the Prometheus image resolved from Compose and `/bin/promtool` in a disposable container. It uses a read-only mount of the actual configuration and excludes the named Prometheus data volume. The core-container guard and strict panel check remain in the startup flow. The new regression test exercises real promtool with valid and invalid configurations and simulates Compose startup to verify that a rejected configuration blocks `up`.

Verification passed for eight Python offline tests, nine promtool rule scenarios with 18 assertions, the new startup regression, Bash syntax and both Compose configurations. All five HTTP checks returned 200 before and after. The seven container snapshots and five named volume records matched across the review run. The delivered review package contains the commands, logs and snapshots. Independent review of this follow-up is pending. [PR #23 review](https://github.com/74tutututu/StudyHub/pull/23#pullrequestreview-6460030667)
