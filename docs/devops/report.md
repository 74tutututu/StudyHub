# DevOps and engineering verification

## Containerized runtime

Docker Compose runs seven containers and provisions five named volumes under the monitoring profile. Nginx serves the Vue frontend and routes `/api/` to Learning and `/review/` to Review. Each Java service has its own PostgreSQL database. The Learning broker, Prometheus and Grafana have persistent storage. The Windows workstation runs Docker Desktop, and Ubuntu WSL retrieves release metadata and images over outbound connections. Nginx, direct health endpoints and Grafana use loopback bindings in the assessed configuration. [Deployment architecture](architecture.md)

## Quality gate and image delivery

A pull request triggers frontend lint and build, plus Maven verify for Learning and Review. Backend verification logs and available reports are uploaded after verification, including failed runs. In the PR #30 exercise, one intentional Learning test failed. GitHub recorded the check as required and the PR as `BLOCKED`. A required approval was also outstanding. The exercise PR was closed without merging. [CI evidence](evidence.md#continuous-integration)

On main, the publish workflow first verifies the three modules, then publishes SHA-tagged web, Learning and Review images to GHCR. The manifest job checks artifact identity, run and revision provenance, expiry and archive checksums. The WSL reader independently checks the successful release, manifest and immutable image digests. An isolated Actions exercise reran only failed jobs within the same run and SHA, retaining successful web and Review artifacts from attempt 1 and using the Learning artifact from attempt 2. That exercise used synthetic digest records. [Release evidence](evidence.md#release-and-formal-deployment)

## Deployment, recovery and automation

The controller defaults to Preview and requires explicit Apply. It verifies the effective configuration, protected resources, image digests and revision labels. It switches the three application containers, checks five HTTP endpoints and records the outcome in a private Journal. The first formal Apply deployed `0951279` after an authorized writes pause, Preview and isolated restore validation of both PostgreSQL backups. Four protected containers and five named volumes matched the pre-deployment snapshot. [Formal deployment evidence](evidence.md#release-and-formal-deployment)

In an isolated stack, a real HTTP 503 affected candidate `0951279`. The controller restored baseline `475f69d` in approximately **99.9 seconds** from the first recorded candidate 503 to confirmed recovery. The Journal recorded `restored / health_timeout`, and the scheduler rejected repeat attempts for that candidate. An independent WSL user timer later deployed the candidate in a separate stack and recorded `apply_ok` and then `already_deployed`. That run reused existing image layers. The formal Windows task supports Preview and was observed Disabled. [Recovery and scheduling evidence](evidence.md#isolated-recovery-and-scheduling)

## Monitoring

Prometheus scrapes both JVMs through Micrometer and Actuator. Grafana provides ten panels for target health, uptime, request rate, 4xx and 5xx ratios, mean and P95 latency, heap and threads. In one low-load diagnostic window both targets were UP and each served about 0.036 requests per second. Mean latency was 4.128 ms for Learning and 3.842 ms for Review, and P95 was 5.453 ms and 8.109 ms respectively. Use these figures to demonstrate instrumentation and diagnosis. [Monitoring evidence](evidence.md#observability)

## Independent review and data compatibility

Phase 7.2 ran two clean Learning builds at PR #11 HEAD, each passing 18 tests, and reconciled 21 Learning and 30 Review tests in a temporary integration with main. An independent PostgreSQL run confirmed a release risk. After soft deletion, three synthetic accounts received HTTP 403 for access and sources. With the same database and the older application, all three received HTTP 200, each saw two sources, and a PENDING note became READY. The deletion marker persisted and health checks still passed. The affected upgrade needs a compatible rollback target and team approval before release. A compatibility bridge would let the team establish a verified baseline before enabling the new writes. The final team integration and release freeze remain pending. [Review evidence](evidence.md#independent-review)

## AI4SE practice

| Stage | Recorded decision or check |
|---|---|
| Requirements | Defined independent services, delivery responsibilities and CI/CD priorities. [Requirements record](../ai4se/01-requirements.md) |
| Design & Planning | Selected GitHub-hosted CI with an outbound WSL release reader. The deployment-host choice is a retrospective summary. [Design record](../ai4se/02-design.md) · [WSL release staging](../release-staging.md) · [Deployment controller PR #24](https://github.com/74tutututu/StudyHub/pull/24) |
| Implementation | Split PR checks from publishing and validated manifest provenance and image digests. [Publish workflow](../../.github/workflows/publish.yml) |
| Testing & Review | Reproduced baseline drift before unifying Preview and Apply checks. Reproduced the soft-delete rollback risk with independent accounts and a persistent lab database. [Deployment record](../ai4se/04-deployment.md) |
| Delivery | Archived the formal Apply, isolated rollback, timer and monitoring records with explicit scope. [Evidence index](evidence.md) |

AI assisted design, test generation and evidence review. Humans made the authorization and release decisions. The evidence index links implementation and review milestones.
