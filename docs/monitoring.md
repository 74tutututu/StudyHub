# StudyHub monitoring · D

## Architecture and configuration

Browser → Grafana (127.0.0.1:13000) → Prometheus (prometheus:9090) → Spring Boot Actuator on learning:8081 and review:8082. Prometheus pulls /actuator/prometheus over the Compose network every 10 seconds with a 5 second timeout. The optional monitor profile keeps the default five services independent. Grafana reads the provisioned data source and dashboard from the repository. Prometheus has no published host port.

StudyHub deploys one Learning instance and one Review instance under the team's four-person delivery plan. Multiple users can access the same instances concurrently. Replicating a service is a separate deployment choice. Strict acceptance with `check-monitor.py --probe --require-p95` targets this single-instance architecture. The checker raises `Multiple samples per job` when a query returns more than one sample for a job. Multi-replica monitoring is a future extension that will require reviewing per-target checks and aggregation against the intended deployment.

| Setting | Purpose |
| --- | --- |
| GRAFANA_PASSWORD | Initializes GF_SECURITY_ADMIN_PASSWORD on first use. The checker reads the local environment first, then the generated .env. Never commit either credential. |
| SPRING_APPLICATION_JSON | Compose enables management.metrics.distribution.percentiles-histogram.http.server.requests on both backends. Preserve any other Spring settings when editing this JSON. |
| GF_AUTH_ANONYMOUS_ENABLED, GF_USERS_ALLOW_SIGN_UP, GF_ANALYTICS_REPORTING_ENABLED | All disabled in Compose. |
| REGISTRY, TAG | Select the backend and web images for the core stack. Keep the existing values when adding monitoring. |

## Local verification in WSL

Start in the repository root with the usual five containers already running. This setup uses the repository's default ports, Docker Desktop, Bash, Python 3 and the existing local password from `sh init.sh`. Keep the existing `.env`. Do not paste it into a terminal log, issue or screenshot. The check accepts the generated hex password or a locally provided GRAFANA_PASSWORD environment value. It expects the initial Grafana account name `admin`.

```bash
docker compose ps -a
bash scripts/start-monitor.sh
docker compose --profile monitor ps -a
```

The script checks both Compose configurations. Before starting Prometheus and Grafana, it runs `/bin/promtool check config` in an automatically removed container using the Prometheus image resolved from Compose. The container mounts `infrastructure/prometheus/config.yml` read-only at the same path as the Prometheus service. It runs with networking disabled and has no access to the named Prometheus data volume. A failed check exits before `docker compose up`. When the check passes, the script starts only the two monitors without rebuilding or recreating containers. It compares core container IDs, start times, restart counts and mounts on exit, including when a check fails.

The startup script requires all ten panels, including P95. It verifies the provisioned data source, dashboard, panel units and PromQL through Grafana. The check evaluates all panels at the same timestamp and requires at least two distinct HTTP bucket bounds per service. It initially sends four read-only GET requests per service to `/v3/api-docs`, waits for a scrape after the first request and verifies an increase of at least four successful requests per service. These requests measure diagnostic traffic. Run the real course and review flows separately to demonstrate business traffic.

Grafana mounts the entire provisioning directory read-only. Keep the empty `plugins/` and `alerting/` directories so Grafana can scan them at startup. This configuration does not install plugins or alert rules.

Open http://127.0.0.1:13000/d/studyhub-overview or browse Dashboards → StudyHub → StudyHub | Service overview. The Prometheus service is reachable inside Compose at http://prometheus:9090. It has no published host port. Grafana binds to the local machine only. In Explore use the StudyHub Prometheus data source and run `up{job=~"learning|review"}`. Two values of 1 mean that both metrics endpoints were scraped successfully. Separately check the application health endpoints. An UP scrape alone does not verify the application workflow.

```bash
curl -fsS http://127.0.0.1:8096/health/learning
curl -fsS http://127.0.0.1:8096/health/review
```

## HTTP histograms and P95

Compose enables a Spring HTTP histogram for both Java processes through `SPRING_APPLICATION_JSON`. Check whether each running container has `management.metrics.distribution.percentiles-histogram.http.server.requests` enabled without printing its full environment. Confirm that each backend exposes bucket series after traffic and that Grafana panel 6 returns data. When both containers have loaded the setting and the checks pass, keep the running containers. A container created before the setting was added retains its original environment even after a restart. If either container still has the old environment, schedule a maintenance window for recreation, finish uploads and verify image and database compatibility. From the repository root, with the usual local image settings and no deployment in progress, run the following only during that window.

```bash
docker compose up -d --no-deps --no-build --pull never --force-recreate learning review
# Wait for both health endpoints above to report UP, then run
python3 scripts/check-monitor.py --probe --require-p95
```

Compose can recreate the two Java containers. A simple restart does not load changed environment variables. The command leaves the databases, broker volume and web container in place. If the strict check fails, verify the metrics before reporting P95.

```bash
for port in 18081 18082; do
  curl -fsS "http://127.0.0.1:$port/actuator/prometheus" | grep -c '^http_server_requests_seconds_bucket{'
done
```

Both counts should be positive after traffic. These counts include one series per bucket and label combination, including Actuator requests. The strict check counts distinct upper bounds across non-Actuator routes. P95 and mean are in seconds. Multiply by 1000 for milliseconds. After a quiet period, run the strict probe again and allow at least two successful scrapes. Keep separate records for a real benchmark. The short OpenAPI sample verifies ingestion and queries only. It cannot support a performance comparison.

## Panel reference

| Panel | Interpretation |
| --- | --- |
| 1 Learning metrics endpoint | Last scrape of Learning succeeded (1) or failed (0). A missing series needs investigation. |
| 2 Review metrics endpoint | Same scrape signal for Review. |
| 3 HTTP throughput | Completed requests per second by service. |
| 4 HTTP 5xx | Fraction of completed requests with server errors, shown as a percentage. |
| 5 Mean response time | Rate of accumulated request seconds divided by request rate. |
| 6 P95 response time | Estimated 95th percentile of observed durations in seconds, normally displayed in ms. |
| 7 HTTP 4xx | Client error fraction, including authentication and validation failures. |
| 8 Process uptime | Longest running JVM per service in seconds. Check individual targets if scaling out. |
| 9 JVM heap | Used heap bytes summed across pools and instances, displayed in binary units. |
| 10 JVM threads | Live threads summed by service, including daemon threads. |

## P95 decision and reproducible tests

The [Prometheus classic histogram example](https://prometheus.io/docs/prometheus/latest/querying/functions/#histogram_quantile) applies rate to each counter before summing by job and le. It handles observed counter resets and estimates activity at the window edges. Prefer this approach for sustained traffic where continuous reporting across resets matters.

For this low-volume local demonstration, panel 6 measures the distribution of completions between observed scrapes. It sums per-series changes before interpolating the quantile. Small buckets starting at zero can receive less rate extrapolation than previously populated large buckets. In the low-volume fixture, all four new observations are at most 10 ms. The rate baseline estimates 126 ms, outside that bound. The observed estimator stays within it. See [the experiment record](ai4se/03-monitoring.md).

The decision assumes cumulative monotonic counters and matching bucket boundaries. The observed method omits time before the first and after the last sample. Unequal scrape coverage can underweight a replica. A reset hidden between scrapes can go undetected. A visible reset on one series suppresses the entire job for that window. Idle windows return NaN and single samples cannot establish a distribution. Never interpret gaps as zero latency. Reassess before using this panel for multi-replica SLOs.

Run the fixtures from the repository root with promtool 3.5.0. With the monitor running, use its bundled binary without adding test data to the live database.

```bash
docker compose --profile monitor exec -T prometheus promtool test rules /dev/stdin < infrastructure/prometheus/p95.test.yml
```

The tests compare both expressions at two minutes. Assertions round to microseconds to avoid floating-point noise. Self-inequality detects NaN. Keep the observed expression in sync with panel 6 when editing queries.

## Restart and persistence

The prometheus-data volume holds the TSDB and write-ahead log under /prometheus. The grafana-data volume holds the SQLite database under /var/lib/grafana. The read-only provisioning mount supplies dashboard and data source definitions independently of that database.

1. Record all container IDs, StartedAt values, restart counts, volume names, creation times and mounts. In Grafana Explore use an absolute end time with traffic and record instant queries for both targets, heap, throughput and P95. Record the Grafana account creation time and database file identity.
2. During an approved monitoring interruption run `docker compose --profile monitor restart prometheus grafana`. Wait for Prometheus /-/ready, Grafana /api/health and two fresh UP scrapes.
3. Repeat the queries at exactly the same historical time. Compare values and verify the database identity and account creation time, volume metadata and core container snapshots. Check provisioning separately. A successful restart does not establish backup recovery or survival after volume loss.

## Demonstration and evidence

- The first row shows scrape availability. The charts distinguish Learning in blue and Review in orange.
- HTTP panels use a two-minute window and exclude Actuator URIs. Throughput, error ratios and mean latency use rates. Requests include OpenAPI, other diagnostics and normal application calls. When no request completes, the error fractions and latency can be empty. P95 uses the observed change in each cumulative bucket (maximum minus minimum) grouped by service and upper bound. This avoids different rate extrapolations for buckets starting at zero during light traffic. A detected bucket reset suppresses that service until it leaves the window. A new series needs at least two scrapes and a request between them. P95 is interpolated within a bucket and small samples can fluctuate.
- For presentation, wait two minutes after the check traffic, run an authenticated course operation and a review operation, and record the time. Capture both target states, request rate, error percentages, mean and P95 with the selected time range visible. Do not capture passwords, headers or private notes.
- Record the actual Git revision, timestamps, mode (offline/live), test conditions and the two application health results. Save a screenshot with real data and note any missing metrics. JVM heap, threads and uptime help explain resets during a later deployment.
- The dashboard is provisioned from infrastructure/grafana/boards/studyhub.json. Change the tracked JSON to update it. Allow 30 seconds for file polling. Prometheus scrapes every 10 seconds and retains seven days of samples. Named volumes preserve stored metrics and Grafana state. After the first Grafana startup, editing the initialization password does not reset a persisted admin account.

## Panel deadlines and recovery

A restart can leave a counter decrease inside the two-minute P95 window. A 60-second panel timeout could expire while the dashboard was correctly suppressing that point. The ordinary panel check retains 60 seconds. With `--require-p95`, polling has a 180-second monotonic budget, including any refresh. Provisioning, initial scrape readiness and the initial traffic check have separate waits.

After 120 seconds of panel polling, if buckets exist, no reset remains and P95 is still missing, `--probe --require-p95` sends at most one extra OpenAPI GET per backend. Without `--probe` the checker never generates traffic. A target that goes down during polling fails immediately. A sample timeout identifies a reset, missing buckets or incomplete panels. Check both direct health endpoints and the scrape targets before retrying.

Run `python3 -B scripts/test_check_monitor.py -v` for offline deadline and reporting tests. These use a simulated clock and mocked queries. No service restart is required.

Run `bash scripts/test_start_monitor.sh` in WSL with Docker and the existing local Compose settings. The regression test runs real promtool against valid and invalid temporary fixtures. It simulates Compose startup and verifies that a rejected configuration never reaches `up`.

## Stop and troubleshoot

```bash
docker compose --profile monitor stop grafana prometheus
```

Keep the data volumes. If logs are needed, inspect them locally and redact credentials before sharing. For Grafana 401, check the stored admin login. For missing graphs, check the data source, scrape status, request traffic and histogram counts. If editing Prometheus configuration on an already running monitor, run promtool first and restart only Prometheus to load the change. To refresh an existing monitoring container after a Compose change, apply the change to those two services explicitly after reviewing the diff. The startup script deliberately uses --no-recreate.
