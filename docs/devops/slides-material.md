# Three English slides · 5:00 total

## Slide 1 · A verified path from pull request to deployment · 1:35

- Required frontend and two Maven jobs guard main.
- GHCR publishes three images. WSL verifies the release manifest and pins the three digests.
- Compose runs seven containers with five named volumes. Nginx serves Vue and routes both Java APIs.

Place a cropped CI/CD diagram on the left. Stack the CI gate and GHCR evidence on the right. Label the gate exercise “Required Learning failure · PR #30 · BLOCKED”. Keep the full digests in the backup material. [Flow diagram](architecture.md#cicd-flow) · [CI capture](evidence/ci-gate.png) · [Release capture](evidence/ghcr-release.png)

## Slide 2 · Formal deployment and isolated recovery · 1:55

- Formal Apply of `0951279` followed Preview, a writes pause and recovery validation for both databases.
- An isolated candidate returned HTTP 503. Recovery to `475f69d` took **99.9 s**.
- The isolated WSL timer returned `apply_ok` then `already_deployed`. Formal Windows Preview was **Disabled**.
- A separate database test showed why image health cannot validate soft-delete semantics.

Place the rollback timeline across the upper half. Put the three environment labels next to their respective results. Give the database case one callout reading “403 on candidate → 200 after image rollback with the same database”. [Rollback capture](evidence/rollback.png)

## Slide 3 · Operational visibility and independent review · 1:30

- Two Prometheus targets UP. Ten Grafana panels diagnose availability, traffic, latency and JVM state.
- P95 Learning **5.453 ms** / Review **8.109 ms** at about **0.036 req/s per service**. Label the figures “low-load diagnostic window”.
- AI4SE followed requirements, design, implementation, testing and review, and delivery. Final integration and freeze remain open.

Place the original Grafana capture on the right, with a readable panel crop for the spoken example. Use the left half for the three quantitative points and the AI4SE progression. [Grafana capture](evidence/grafana.png) · [Speaking script](defence.md)
