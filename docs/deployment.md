# StudyHub deployment

Run the controller in WSL using Python 3.10 or newer. Use Windows Git for the linked development worktree. The release reader and controller both pin the Docker default context and the explicitly named studyhub Compose project under /mnt/d/Desktop/Java/StudyHub. Its Compose file and .env belong to that directory. The development worktree supplies the controller code. Docker subprocesses inherit only PATH, HOME and LANG. Both tools resolve Docker configuration under the same WSL home. Changing the target requires reviewing the controller constants.

## Preview and activation

    python3 -B scripts/deploy_release.py

Preview checks project labels, container identity, health of the databases and persistent mounts. With the monitor profile enabled, Prometheus and Grafana must both be running. Their named writable data volumes must be mounted at /prometheus and /var/lib/grafana. A missing service, wrong project label, foreign working directory or incorrect mount blocks deployment. The current image IDs are available even before the first managed release. The controller calls the Phase 4.1 reader, which verifies the latest main publish run, attempt, artifact and all three digest references. Exit 3 means the current main has no publish run.

With a verified deployment baseline, Preview and Apply both compare the protected database and monitoring resources with the journal. Container or persistent mount changes block both modes. Preview remains available before the first managed deployment.

The reader accepts both legacy and attempt-aware manifests. Both formats use the
same deployment journal and digest-pinned Compose configuration. Upgrade the
reader before consuming the producer's attempt-aware format. See [manifest attempt compatibility](release-staging.md#manifest-attempt-compatibility).

When a candidate exists, all three immutable images must already be in the local cache. Inspect their RepoDigests and OCI commit labels, compare current Compose service hashes with the running containers and compare the full merged configuration with the trusted base after replacing exactly three image values. Preview reports the release SHA, services, Compose operation, health checks and recovery target. Local overrides are generated from verified records. An operator-supplied override is never an input. Preview can create the private lock directory. Effective configuration is held in memory.

For a future authorized maintenance window, first verify database compatibility, stop incoming writes using the site's maintenance procedure, finish outstanding tasks, establish a tested database backup and stage the verified images. Then run:

    python3 -B scripts/deploy_release.py --apply

The controller rechecks the GitHub target, then compares configuration with the initially validated snapshot. It checks the running stack and revalidates configuration again immediately before activation. A matching healthy recorded release is skipped. The controller requests all three application services together under the explicit project and working directory. It forces recreation of all three during a switch so Nginx reloads its upstream addresses after a partial update. Compose uses no dependencies, no builds and pull policy never. Database and monitoring services receive no update command. Keep other Compose writers out of the maintenance window. The local lock coordinates controller instances under one WSL user only.

## Configuration drift protection

The controller resolves the trusted Compose file and .env, checks the running
service config hashes and prepares the full candidate model in memory. Compose
reparses that candidate to verify the round trip preserves everything except the
three allowed image changes relative to the trusted base. The controller
retains a SHA-256 fingerprint of the base and candidate models and the expected
Compose service hashes. It compares freshly resolved inputs after the second
GitHub check and at the final gate. Up receives the exact approved JSON on
standard input with -f - and --env-file /dev/null. A file edit after the final gate
cannot supply a different model to that command. Managed applications therefore
have the Compose config-files label "-", while the protected services retain the
trusted file label. After activation, every inspected container must match its
expected Compose config hash.

The journal persists the rollback fingerprint and service hashes. Rendered
configuration and environment values are excluded. During recovery, the
controller reconstructs the prior release configuration from the trusted inputs
and checks it against the journal and the protected container snapshot. A
pre-4.3 interrupted journal without a rollback fingerprint requires manual
reconciliation. A second drift check runs immediately before rollback uses the
same approved-document mechanism. Failed verification or a bad post-rollback hash
places the deployment in manual. Keep the deployment directory and local Docker
configuration under trusted ownership. Configuration comparison covers the
Compose model, including bind mount declarations. Contents of bind-mounted files
can change independently.

## Journal and recovery

The private directory ~/.local/state/studyhub/deployment contains lock and deployment.json. A single document records current, previous and candidate releases, UTC transition time, phase, a sanitized reason code, protected container identities and Compose rollback hashes. Each release contains the full commit SHA, workflow ID, run ID, attempt and three name@digest references. Journal writes use a temporary file, fsync, atomic replacement and directory fsync. Keep this directory under trusted local ownership. Do not edit state to manufacture a successful baseline.

Before updating, the controller records updating with the last successful release intact. After five HTTP checks and running-image checks pass, a single journal replacement promotes the candidate and moves the former current release into previous. The HTTP checks require a StudyHub HTML page on 8096, both proxied health responses and the two direct actuator responses on 18081 and 18082. Each health response must be HTTP 200 with status UP. The shared polling budget is 90 seconds. Prometheus scrape readiness and P95 are independent of application acceptance.

On activation failure, the controller checks protected identities, trusted configuration hashes and cached images before restoring the last successful current release. It verifies the restored stack before recording restored. The failed deployment still exits with an error. An interrupted updating or recovering phase blocks new activation. Preview reports recovery required. An authorized --apply performs recovery only, then exits with status 1 so the operator can review the result. After verified restoration, a subsequent invocation can start a new decision.
A manual journal blocks both preview and ordinary --apply and requires an
operator to reconcile the stack outside the controller. On the first managed
deployment, pre-existing local images can lack verified provenance. If the
first update fails without a verified baseline, the controller records manual
and reports that restoration could not be performed. Preserve the journal,
inspect services individually and follow the site's recovery procedure.

## Operational limits and troubleshooting

- Missing release or API access. Check the target main SHA and the Phase 4.1 read permissions. A stale local file cannot authorize activation.
- Missing image, wrong revision or digest. Recheck the staged candidate and cache before opening the maintenance window.
- Configuration drift or wrong project. Inspect project labels, trusted directory, profile and environment on the intended host. The two worktrees may share the same Compose project name.
- Incomplete or corrupt state. Preserve the file and compare the actual containers, previous release evidence and backups before manual reconciliation.
- Failed health check. Inspect the five addresses, backend startup and Nginx upstream resolution. Keep diagnostics local. CLI command output and raw exception strings from Docker are excluded from the journal.
- Image rollback only restores application code. It cannot reverse database schema changes, writes, or broker messages. Compatibility across both versions requires separate release review. This controller does not perform migrations, drain traffic, coordinate other WSL users, or provide transactional replacement across three containers.

## Offline verification

    python3 -B scripts/test_stage_release.py -b
    python3 -B scripts/test_deploy_release.py -b

The deployment tests use simulated Compose and image inspection, temporary private journals and HTTP response fixtures. Real release activation and real image rollback require a separate authorized environment.

## Scheduled preview

The Windows Task Scheduler and WSL entry point performs release verification,
image caching and deployment Preview. The original controller handles the first
authorized manual deployment. The scheduler permits unattended Apply only after
that baseline has been recorded and verified. See [scheduled deployment](scheduled-deployment.md)
for installation, logging and the conditions for enabling Apply.
