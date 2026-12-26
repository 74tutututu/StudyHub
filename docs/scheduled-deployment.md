# StudyHub scheduled deployment · Phase 4.6

Windows Task Scheduler invokes a Windows GUI-subsystem executable every five minutes.
The executable starts Windows PowerShell without a console. PowerShell launches Git and WSL with no console allocation. The WSL Python scheduler runs in the current user's Ubuntu
distribution. The registered action always selects Preview. It uses absolute
paths and requires neither an IDE nor an inbound deployment endpoint.

## What a cycle does

1. The scheduler acquires its own WSL lock and probes the Docker server in the
   existing `default` context. The probe has an eight-second timeout.
2. Under the existing deployment lock, it reads the deployment journal. A
   `manual` journal blocks the cycle. For `updating` or `recovering`, Preview
   reports the need for recovery. Explicit Apply delegates recovery to the core
   controller only when the journal contains a verified deployment baseline.
   Recovery finishes that cycle before another candidate can be considered.
3. Under the existing staging lock, the reader verifies the publication for the
   current `main` SHA, including run, attempt, artifact, manifest and image
   references. If `main` has no eligible release or its latest run has failed or
   is incomplete, the running version stays in place. Each new tick checks
   `main` again.
4. The scheduler identifies a release by its commit SHA and the digest-pinned
   references for all three images. A `restored` journal blocks that same failed
   candidate, including a publication retry with identical content. A verified
   publication with different content returns to normal checks. When the
   release matches the current journal entry, the scheduler checks running
   image IDs against the verified cache, trusted Compose configuration and
   service hashes, protected resources against the journal, and application
   health. It reports `already_deployed` only after all checks pass. Drift
   ends the cycle before any pull or deployment. A different digest is handled
   as a new candidate even when the commit SHA matches.
5. For a new candidate, the scheduler verifies cached digests and OCI revisions
   or pulls and verifies all three immutable references if the cache is
   incomplete. The deployment controller checks the same candidate again before using the
   cache. A changed release blocks the cycle. The controller retains its
   Compose, protected-resource, health, journal and recovery rules. Preview
   performs the checks. Apply grants the existing controller permission to
   change the running stack under those rules.

The Windows `IgnoreNew` policy skips triggers while the task is running. The
Python lock also covers manual invocations, and the shared controller locks
coordinate with the standalone staging and deployment scripts. Locks are
local to one WSL user. When Windows is off the task cannot run. When the user
returns to a logged-in session, the next invocation checks the current
release. An unavailable Docker server, failed network request or failed image
verification ends the cycle without touching the running containers.

## Install, inspect and remove Preview

Keep the checkout and script paths stable. The Windows account must own its
Ubuntu WSL2 distribution and be logged in for the interactive task to run.
Enable Docker Desktop's integration with that distribution and check that its
`default` context reaches the intended engine. The trusted Compose project and
the five loopback health endpoints are the ones described in [Deployment](deployment.md).

Set up repository Actions and Contents read access for the release artifact and
GHCR read access if the packages require it. For an unattended Preview, provision
a scoped Actions token in `~/.config/studyhub/actions-token` on the Ubuntu
filesystem, owned by the WSL user with mode `0600`. Keep it out of the checkout
and rotate it before expiry. A directly invoked scheduler also accepts the
existing `STUDYHUB_ACTIONS_TOKEN` environment variable.

Use Windows PowerShell 5.1 and the scripts below. The installer compiles
SilentPreview.cs with the Windows .NET Framework compiler into
scripts/.silent-preview/. Keep this folder and the checkout under trusted
ownership. The task runs as the current interactive user at limited
privilege. The launcher passes RemoteSigned to its own PowerShell process.

The installer rejects an existing Phase 4.4/4.5 action. For an authorized
migration, export its task definition, wait for it to stop, then uninstall
before registering the silent task. When the legacy task points to a different
checkout, pass -LegacyScriptDirectory with that checkout's trusted scripts
directory. Legacy migration applies only to the formal task. Before removing
either task, the uninstaller verifies the task name and path, the current user
SID and interactive limited principal, and the exact Preview executable,
arguments and working directory. A matching disabled task can be removed.
For a Phase 4.6 launcher update in the same checkout, record the SHA-256 of
the old SilentPreview.cs with Get-FileHash before updating the source. Pass
that digest to the uninstaller with -PreviousLauncherSourceHash, using the
same -TestId for a temporary task. The uninstaller checks the specific old
EXE path inside scripts/.silent-preview, along with the usual SID and Preview
arguments. This works for a disabled task or a missing old EXE. Register
again after removal to build the launcher for the current source. A duplicate
registration with a missing EXE reports an error and leaves the task intact.

To restore the previous registration,
uninstall the silent task and import the saved definition with its original
enabled state from Task Scheduler.

The optional
`-UseGitCredentialManager` switch uses the account's existing GitHub credential
non-interactively. It passes the credential in the child process environment for
that invocation. The task definition, scheduler log and Compose environment do
not store it. The Phase 4.4 workstation acceptance used this option.

```powershell
$scripts = 'D:\Desktop\Java\StudyHub-Deployment\scripts'
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File "$scripts\register_scheduled_deploy.ps1"

Get-ScheduledTaskInfo -TaskName 'StudyHub Deployment Preview' -TaskPath '\'
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File "$scripts\test_scheduled_deploy.ps1"
```

For the Git Credential Manager option, add `-UseGitCredentialManager` to the
registration and test commands. Repeat registration with the same option. The
registrar checks the executable, full Preview arguments, working directory,
current user, interactive limited principal, five-minute trigger and `IgnoreNew`
before accepting the existing task. Configurations that differ are rejected.
To change paths or registration options, wait for the current invocation to
finish, uninstall and register again. A GUID passed with -TestId creates an independent task. Use the same GUID for
installation, validation and removal. The task starts in about one minute and
repeats at five-minute intervals.
To run a separate read-only Preview from Ubuntu, omit all mode flags.

```bash
python3 -B /mnt/d/Desktop/Java/StudyHub-Deployment/scripts/scheduled_deploy.py
```

Uninstall from PowerShell after the current invocation finishes. The script
removes only the Preview task. Logs, journals, cached images and volumes are
preserved.

```powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File "$scripts\unregister_scheduled_deploy.ps1"
```

## Logs and exits

The launcher propagates nonzero Windows or WSL exit codes to Task Scheduler.
A zero WSL exit requires a valid structured Preview success result. Missing
or conflicting results return a nonzero code and log a fixed event. The runner
forwards only a validated scheduler record and discards raw child diagnostics.
When WSL cannot start or the runner receives no structured Preview output, it
records a fixed event and exit code in %LOCALAPPDATA%\StudyHub\preview-launcher.log.
The launcher log rotates at 256 KiB with one backup.

Ubuntu stores the log at `~/.local/state/studyhub/scheduler/scheduler.log`.
It rotates at 256 KiB and keeps three backups. Entries contain UTC time,
mode, a fixed result code and the verified commit SHA when available. Lower-level
output, exception arguments, signed URLs, tokens and rendered Compose inputs
are excluded. A rejected scheduler lock reports to standard output without
opening the active run's log. Windows also records the task result.

Exit `0` covers a successful preview or apply, no publication run for current
main, and a matching deployed version. Exit `1` covers a blocked cycle, a
failure, or an interruption handled through the controller's recovery rules.
An incomplete publish is reported as `release_unverified`. A confirmed
recovery is reported as `recovered` with exit `1`, so the operator can review
the restored state before the next deployment decision.

`baseline_drift` reports that the installed release matches the published SHA
and digests but failed a runtime check. `rolled_back_candidate` blocks retrying
the failed release recorded in a `restored` journal. `baseline_required` means
unattended Apply was requested without a recorded deployment baseline. Inspect
these conditions before authorizing further changes.

## Conditions for future automatic Apply

- Complete independent review and obtain explicit authorization for unattended
  changes. The scheduler accepts only the exact `--apply` flag for this mode.
  The Windows installer creates a Preview task only.
- Prove a real activation, health-check failure and rollback in an isolated
  environment. Test interrupted recovery and the operator's `manual` procedure.
- Establish a verified initial managed release through an authorized manual
  deployment with the original controller. The scheduler requires the
  verified current release and protected-resource snapshot in its journal.
  Verify backed-up persistent data and restore procedures, database compatibility
  across versions and the maintenance window policy.
- Establish scoped credential renewal, restricted checkout ownership, alerts on
  failure or manual state, and ownership of Docker/WSL availability and recovery.
  A Windows account must be logged in and Docker available for this task model.

For platform settings, see [scheduled task triggers](https://learn.microsoft.com/en-us/powershell/module/scheduledtasks/new-scheduledtasktrigger) and [task instance policy](https://learn.microsoft.com/en-us/windows/win32/taskschd/tasksettings-multipleinstances).
