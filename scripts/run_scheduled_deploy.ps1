[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidatePattern('^/[^"\r\n]+/scheduled_deploy\.py\z')][string]$SchedulerPath,
    [string]$GitPath
)

$ErrorActionPreference = 'Stop'

function Invoke-StudyHubPreviewChild {
    param([Diagnostics.ProcessStartInfo]$StartInfo, [string]$InputText)

    $StartInfo.UseShellExecute = $false
    $StartInfo.CreateNoWindow = $true
    $StartInfo.RedirectStandardInput = $true
    $StartInfo.RedirectStandardOutput = $true
    $StartInfo.RedirectStandardError = $true
    $process = [Diagnostics.Process]::Start($StartInfo)
    try {
        $output = $process.StandardOutput.ReadToEndAsync()
        $errors = $process.StandardError.BaseStream.CopyToAsync([IO.Stream]::Null)
        if ($InputText) { $process.StandardInput.Write($InputText) }
        $process.StandardInput.Close()
        $process.WaitForExit()
        $errors.GetAwaiter().GetResult() | Out-Null
        [pscustomobject]@{ Code = $process.ExitCode; Output = $output.GetAwaiter().GetResult() }
    } finally {
        $process.Dispose()
    }
}

function Write-StudyHubLauncherFailure {
    param([string]$Event, [int]$Code)

    # Log only fixed event names and exit codes. Child stderr may contain credentials.
    $line = '{0:o} {1} exit={2}' -f [DateTime]::UtcNow, $Event, $Code
    try {
        $folder = Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'StudyHub'
        [void][IO.Directory]::CreateDirectory($folder)
        $log = Join-Path $folder 'preview-launcher.log'
        if ([IO.File]::Exists($log) -and ([IO.FileInfo]$log).Length -ge 262144) {
            Move-Item -LiteralPath $log -Destination "$log.1" -Force
        }
        [IO.File]::AppendAllText($log, $line + [Environment]::NewLine)
    } catch {
        Write-Warning $line
    }
}

$token = $env:STUDYHUB_ACTIONS_TOKEN
if ($GitPath) {
    try {
        $git = New-Object Diagnostics.ProcessStartInfo -ArgumentList $GitPath, 'credential fill'
        $git.EnvironmentVariables['GIT_TERMINAL_PROMPT'] = '0'
        $git.EnvironmentVariables['GCM_INTERACTIVE'] = 'Never'
        $target = [Uri]'https://github.com/74tutututu/StudyHub.git'
        $proxy = [Net.WebRequest]::GetSystemWebProxy().GetProxy($target)
        if ($proxy -ne $target) { $git.EnvironmentVariables['HTTPS_PROXY'] = $proxy.AbsoluteUri }
        $request = @('protocol=https', 'host=github.com', 'path=74tutututu/StudyHub.git', '', '') -join [char]10
        $credential = Invoke-StudyHubPreviewChild -StartInfo $git -InputText $request
        if ($credential.Code -eq 0) {
            $entry = @($credential.Output -split '\r?\n' | Where-Object { $_.StartsWith('password=') })
            if ($entry.Count -eq 1) { $token = $entry[0].Substring(9) }
        }
    } catch {
        Write-StudyHubLauncherFailure 'credential_helper_failed' 1
    }
}

$wslPath = Join-Path $env:SystemRoot 'System32/wsl.exe'
$arguments = '--distribution Ubuntu --exec /usr/bin/python3 -B "{0}"' -f $SchedulerPath
try {
    $wsl = New-Object Diagnostics.ProcessStartInfo -ArgumentList $wslPath, $arguments
    if ($token) {
        $entries = $env:WSLENV -split ':' | Where-Object { $_ -and $_ -notmatch '^STUDYHUB_ACTIONS_TOKEN(/|$)' }
        $wsl.EnvironmentVariables['WSLENV'] = (@($entries) + 'STUDYHUB_ACTIONS_TOKEN/u') -join ':'
        $wsl.EnvironmentVariables['STUDYHUB_ACTIONS_TOKEN'] = $token
    }
    $result = Invoke-StudyHubPreviewChild -StartInfo $wsl
} catch {
    Write-StudyHubLauncherFailure 'wsl_launch_failed' 1
    exit 1
}

# Accept the JSON shape emitted by scheduled_deploy.record and only its Preview event codes.
$successEvents = @('no_release', 'already_deployed', 'preview_ok')
$failureEvents = @(
    'docker_unavailable', 'journal_unavailable', 'manual_required', 'recovery_required',
    'recovery_failed', 'credential_unavailable', 'staging_lock_unavailable', 'release_unverified',
    'rolled_back_candidate', 'baseline_drift', 'image_cache_failed', 'controller_failed',
    'network_unavailable', 'log_unavailable', 'scheduler_lock_unavailable'
)
$events = @(
    foreach ($line in ($result.Output -split '\r?\n')) {
        if ($line -cmatch '^\{"utc": "(?<utc>[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\+00:00)", "mode": "preview", "event": "(?<event>[a-z_]+)", "sha": (null|"[0-9a-f]{40}")\}$') {
            $utc = [DateTimeOffset]::MinValue
            if ($Matches.event -cin ($successEvents + $failureEvents) -and
                [DateTimeOffset]::TryParseExact($Matches.utc, 'yyyy-MM-ddTHH:mm:sszzz',
                    [Globalization.CultureInfo]::InvariantCulture, [Globalization.DateTimeStyles]::None, [ref]$utc)) {
                [pscustomobject]@{ Line = $line; Event = $Matches.event }
            }
        }
    }
)
$uniqueLines = @($events | Select-Object -ExpandProperty Line -Unique)
$exitCode = $result.Code
$failure = if ($uniqueLines.Count -eq 0) { 'preview_result_missing' }
elseif ($uniqueLines.Count -gt 1) { 'preview_result_conflict' }
elseif ($exitCode -eq 0 -and $events[0].Event -cnotin $successEvents) { 'preview_result_exit_mismatch' }

if ($failure) {
    if ($exitCode -eq 0) { $exitCode = 1 }
    Write-StudyHubLauncherFailure $failure $exitCode
} else {
    Write-Output $uniqueLines[0]
}
exit $exitCode
