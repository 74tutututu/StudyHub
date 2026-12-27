[CmdletBinding()]
param([switch]$UseGitCredentialManager, [guid]$TestId = [guid]::Empty)

$ErrorActionPreference = 'Stop'
$taskName = 'StudyHub Deployment Preview'
$description = 'StudyHub Phase 4.6 WSL Preview scheduler'
if ($TestId -ne [guid]::Empty) { $taskName += " Test $TestId" }
. (Join-Path $PSScriptRoot 'scheduled_deploy_task.ps1')
$userSid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$expected = Get-StudyHubPreviewAction -ScriptDirectory $PSScriptRoot -UseGitCredentialManager:$UseGitCredentialManager
$existing = Get-ScheduledTask -TaskName $taskName -TaskPath '\' -ErrorAction SilentlyContinue
if ($existing) {
    if ($existing.Description -ne $description) { throw 'Another task already uses the StudyHub task name.' }
    $definition = [xml](Export-ScheduledTask -TaskName $taskName -TaskPath '\')
    Assert-StudyHubPreviewTask -Definition $definition -ExpectedAction $expected -UserSid $userSid
    if (!(Test-Path -LiteralPath $expected.Execute -PathType Leaf)) {
        throw 'The registered Preview launcher is missing. Uninstall the verified task and register it again from the trusted checkout.'
    }
    Write-Output 'StudyHub Preview task is already registered.'
    return
}

if (!(Test-Path -LiteralPath $expected.Execute -PathType Leaf)) {
    $compiler = Join-Path ([Runtime.InteropServices.RuntimeEnvironment]::GetRuntimeDirectory()) 'csc.exe'
    [void][IO.Directory]::CreateDirectory((Split-Path $expected.Execute))
    $output = "$($expected.Execute).$([guid]::NewGuid()).exe"
    try {
        & $compiler /nologo /target:winexe /optimize+ "/out:$output" (Join-Path $PSScriptRoot 'SilentPreview.cs')
        if ($LASTEXITCODE -ne 0) { throw 'Could not compile the Windows Preview launcher.' }
        [IO.File]::Move($output, $expected.Execute)
    } finally {
        if ([IO.File]::Exists($output)) { [IO.File]::Delete($output) }
    }
}

$principal = New-ScheduledTaskPrincipal -UserId $userSid `
    -LogonType Interactive -RunLevel Limited
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) `
    -RepetitionInterval (New-TimeSpan -Minutes 5)
$settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -StartWhenAvailable `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 25)
$action = New-ScheduledTaskAction -Execute $expected.Execute -Argument $expected.Argument -WorkingDirectory $expected.WorkingDirectory
Register-ScheduledTask -TaskName $taskName -TaskPath '\' -Description $description -Action $action `
    -Trigger $trigger -Principal $principal -Settings $settings | Out-Null
Write-Output 'Registered StudyHub Deployment Preview at five-minute intervals.'
