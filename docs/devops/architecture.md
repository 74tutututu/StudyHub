# Architecture

## Deployment topology

```mermaid
flowchart LR
    subgraph GitHub["GitHub services"]
        Main["Protected main"] --> Publish["Publish workflow"]
        Publish --> GHCR["GHCR: web, Learning, Review"]
        Publish --> Manifest["Release manifest artifact"]
    end
    subgraph Host["Windows workstation · Ubuntu WSL and Docker Desktop"]
        Operator["Operator"] -->|explicit Apply| Controller["WSL deployment controller"]
        Timer["Windows Preview task · Disabled"] -.-> Controller
        Controller --> Journal["Private Journal and locks"]
        Controller -->|switch application images| Web
        Controller --> Learning
        Controller --> Review
        Web["Nginx and Vue"] -->|/api/| Learning["Learning"]
        Web -->|/review/| Review["Review"]
        Learning --> LearningDB[("Learning PostgreSQL")]
        Learning --> Broker[("Embedded broker volume")]
        Review --> ReviewDB[("Review PostgreSQL")]
        Review -->|authorization and sources| Learning
        Prom["Prometheus"] -->|scrape| Learning
        Prom -->|scrape| Review
        Grafana -->|query| Prom
    end
    Controller -->|verify over outbound API| Manifest
    Controller -->|pull by digest| GHCR
    Browser -->|loopback| Web
```

The five named volumes store two databases, the broker, Prometheus data and Grafana state. Phase 5.2 and Phase 5.3 used separate Compose projects and state. [Compose](../../docker-compose.yml) · [Nginx](../../infrastructure/nginx/default.conf)

## CI/CD flow

```mermaid
flowchart TD
    PR["Pull request"] --> CI["Frontend lint/build; Learning and Review verify"]
    CI --> Reports["Archive test logs and reports"]
    CI --> Gate{"Required checks and review satisfied?"}
    Gate -->|No| Block["Merge blocked"]
    Gate -->|Yes, human merge| Release["Main publish verifies all three modules"]
    Release --> Build["Build and publish three GHCR images"]
    Build --> Manifest["Verify artifacts and produce release manifest"]
    Manifest --> Stage["WSL verifies release, digest and image revision"]
    Stage --> Preview["Preview checks configuration and protected baseline"]
    Preview -->|Explicit authorization| Apply["Apply switches application containers"]
    Apply --> Health{"Five health checks pass?"}
    Health -->|Yes| Success["Journal success"]
    Health -->|No, verified baseline| Restore["Restore previous application images"]
    Health -->|No safe baseline or recovery fails| Manual["Journal manual"]
    Restore --> Restored["Journal restored; reject the same failed candidate"]
```

Phase 7.2 identified a separate data-compatibility condition. A rollback target must preserve authorization and worker behavior with the existing database. [Workflow](../../.github/workflows/ci.yml) · [Deployment guide](../deployment.md)
