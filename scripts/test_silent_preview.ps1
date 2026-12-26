# Exercise the Windows-to-WSL launcher using a synthetic Preview script.
[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
$folder = Join-Path ([IO.Path]::GetTempPath()) "StudyHub Silent Test $([guid]::NewGuid())"
$scripts = Join-Path $folder 'scripts'
$bin = Join-Path $scripts '.silent-preview'
[void][IO.Directory]::CreateDirectory($bin)
$launcher = Join-Path $bin 'preview.exe'
$compiler = Join-Path ([Runtime.InteropServices.RuntimeEnvironment]::GetRuntimeDirectory()) 'csc.exe'
$runner = Join-Path $scripts 'run_scheduled_deploy.ps1'
$marker = 'phase46-test-redaction-marker'

function Invoke-StudyHubTestProcess {
    param([string]$File, [string]$Arguments)

    $start = New-Object Diagnostics.ProcessStartInfo -ArgumentList $File, $Arguments
    $start.UseShellExecute = $false
    $start.CreateNoWindow = $true
    $start.RedirectStandardOutput = $true
    $start.RedirectStandardError = $true
    $start.EnvironmentVariables['STUDYHUB_ACTIONS_TOKEN'] = $marker
    $start.EnvironmentVariables.Remove('WSLENV')
    $proc = [Diagnostics.Process]::Start($start)
    try {
        $output = $proc.StandardOutput.ReadToEndAsync()
        $errors = $proc.StandardError.ReadToEndAsync()
        $proc.WaitForExit()
        [pscustomobject]@{ Code = $proc.ExitCode; Output = $output.GetAwaiter().GetResult(); Errors = $errors.GetAwaiter().GetResult() }
    } finally { $proc.Dispose() }
}

try {
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'run_scheduled_deploy.ps1') -Destination $runner
    & $compiler /nologo /target:winexe "/out:$launcher" (Join-Path $PSScriptRoot 'SilentPreview.cs')
    if ($LASTEXITCODE -ne 0) { throw 'Launcher compilation failed' }
    $reader = New-Object IO.BinaryReader ([IO.File]::OpenRead($launcher))
    try {
        $reader.BaseStream.Position = 60
        $reader.BaseStream.Position = $reader.ReadInt32()
        if ($reader.ReadUInt32() -ne 0x4550) { throw 'Expected PE image' }
        $reader.BaseStream.Position += 20 + 68
        if ($reader.ReadUInt16() -ne 2) { throw 'Expected Windows GUI subsystem' }
    } finally { $reader.Dispose() }
    Write-Output 'PASS GUI executable subsystem'

    $fixture = Join-Path $scripts 'scheduled_deploy.py'
    @"
import json
import os
import sys
if sys.argv[1:] or os.getenv("STUDYHUB_ACTIONS_TOKEN") != "$marker":
    raise SystemExit(8)
print("$marker")
print("$marker", file=sys.stderr)
print(json.dumps({"utc": "2026-12-26T00:00:00+00:00", "mode": "preview", "event": "docker_unavailable", "sha": None}))
raise SystemExit(23)
"@ | Set-Content -LiteralPath $fixture -Encoding ascii
    $wsl = Join-Path $env:SystemRoot 'System32/wsl.exe'
    $linuxPath = & $wsl --distribution Ubuntu --exec /usr/bin/wslpath -a -u ($fixture -replace '\\','/')
    if ($LASTEXITCODE -ne 0 -or $linuxPath -notmatch 'Silent Test ') { throw 'Expected WSL path with spaces' }

    $result = Invoke-StudyHubTestProcess $launcher ('"{0}"' -f $linuxPath)
    if ($result.Code -ne 23) { throw "GUI launcher did not propagate exit 23. Got $($result.Code)." }
    Write-Output 'PASS spaced paths, credential environment forwarding and WSL child exit 23'

    $powershell = Join-Path ([Environment]::SystemDirectory) 'WindowsPowerShell/v1.0/powershell.exe'
    $runArgs = '-NoLogo -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File "{0}" -SchedulerPath "{1}"' -f $runner,$linuxPath
    $result = Invoke-StudyHubTestProcess $powershell $runArgs
    if ($result.Code -ne 23 -or $result.Output -notmatch '"event": "docker_unavailable"' -or
        ($result.Output + $result.Errors) -match [regex]::Escape($marker)) { throw 'Unexpected runner output or redaction failure' }
    Write-Output 'PASS scheduler JSON forwarded and synthetic secrets omitted'

    $result = Invoke-StudyHubTestProcess $launcher ('"{0}" --apply' -f $linuxPath)
    if ($result.Code -ne 2) { throw 'Launcher accepted an Apply argument' }
    Write-Output 'PASS explicit Apply argument rejected by Windows launcher'

    $missingCases = @(
        @{ Name = 'empty'; Lines = @(); Code = 0; Expected = 1; Log = 'preview_result_missing exit=1' }
        @{ Name = 'unstructured'; Lines = @("print('$marker')"); Code = 0; Expected = 1; Log = 'preview_result_missing exit=1' }
        @{ Name = 'nonzero missing'; Lines = @("print('$marker')"); Code = 23; Expected = 23; Log = 'preview_result_missing exit=23' }
        @{ Name = 'unknown event'; Lines = @('print(json.dumps(dict(record, event="private_marker")))'); Code = 0; Expected = 1; Log = 'preview_result_missing exit=1' }
        @{ Name = 'conflict'; Lines = @('print(json.dumps(record))', 'print(json.dumps(dict(record, event="no_release")))'); Code = 0; Expected = 1; Log = 'preview_result_conflict exit=1' }
        @{ Name = 'nonzero conflict'; Lines = @('print(json.dumps(record))', 'print(json.dumps(dict(record, event="no_release")))'); Code = 23; Expected = 23; Log = 'preview_result_conflict exit=23' }
        @{ Name = 'invalid UTC'; Lines = @('print(json.dumps(dict(record, utc="2026-02-30T00:00:00+00:00")))'); Code = 0; Expected = 1; Log = 'preview_result_missing exit=1' }
        @{ Name = 'failure event with exit 0'; Lines = @('print(json.dumps(dict(record, event="docker_unavailable")))'); Code = 0; Expected = 1; Log = 'preview_result_exit_mismatch exit=1' }
        @{ Name = 'success'; Lines = @('print(json.dumps(record))'); Code = 0; Expected = 0; Log = '' }
    )
    $log = Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'StudyHub\preview-launcher.log'
    $preamble = 'import json', 'record = dict(utc="2026-12-26T00:00:00+00:00", mode="preview", event="preview_ok", sha=None)'
    foreach ($case in $missingCases) {
        $preamble + $case.Lines + ("raise SystemExit(" + $case.Code + ")") |
            Set-Content -LiteralPath $fixture -Encoding ascii
        $result = Invoke-StudyHubTestProcess $powershell $runArgs
        if ($result.Code -ne $case.Expected) {
            throw "Unexpected exit for $($case.Name). Expected $($case.Expected), got $($result.Code)."
        }
        if ($case.Log) {
            if ($result.Output.Trim() -or $result.Errors.Trim() -or
                (Get-Content -LiteralPath $log -Tail 1) -notmatch ([regex]::Escape($case.Log) + '$')) {
                throw "Expected a fixed log and no child output for $($case.Name)."
            }
        } elseif ($result.Output -notmatch '"event": "preview_ok"') {
            throw 'Expected the valid Preview result'
        }
        Write-Output "PASS result contract: $($case.Name)"
    }

    $missingRoot = (Join-Path $folder 'Missing Windows Root').Replace("'", "''")
    $probe = '$env:SystemRoot = ''{0}''; & ''{1}'' -SchedulerPath ''{2}''; exit $LASTEXITCODE' -f (
        $missingRoot, $runner.Replace("'", "''"), $linuxPath.Replace("'", "''"))
    $encoded = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($probe))
    $result = Invoke-StudyHubTestProcess $powershell "-NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -EncodedCommand $encoded"
    $log = Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'StudyHub\preview-launcher.log'
    if ($result.Code -ne 1 -or (Get-Content -LiteralPath $log -Tail 1) -notmatch 'wsl_launch_failed exit=1$') {
        throw "Missing wsl.exe did not produce the expected sanitized error and exit code. Got $($result.Code)."
    }
    Write-Output 'PASS unavailable wsl.exe returns 1 and records a fixed error'
} finally {
    $resolved = (Resolve-Path -LiteralPath $folder).ProviderPath
    $tempRoot = (Resolve-Path -LiteralPath ([IO.Path]::GetTempPath())).ProviderPath.TrimEnd('\')
    if ($resolved.StartsWith($tempRoot + '\StudyHub Silent Test ', [StringComparison]::OrdinalIgnoreCase)) {
        Remove-Item -LiteralPath $resolved -Recurse
    }
}
