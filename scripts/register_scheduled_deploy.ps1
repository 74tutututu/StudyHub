[CmdletBinding()]
param([switch]$UseGitCredentialManager)

$ErrorActionPreference = 'Stop'
$taskName = 'StudyHub Deployment Preview'
$description = 'StudyHub Phase 4.4 WSL Preview scheduler'
. (Join-Path $PSScriptRoot 'scheduled_deploy_task.ps1')
$userSid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$expected = Get-StudyHubPreviewAction -ScriptDirectory $PSScriptRoot -UseGitCredentialManager:$UseGitCredentialManager
$existing = Get-ScheduledTask -TaskName $taskName -TaskPath '\' -ErrorAction SilentlyContinue
if ($existing) {
    if ($existing.Description -ne $description) { throw 'Another task already uses the StudyHub task name.' }
    $definition = [xml](Export-ScheduledTask -TaskName $taskName -TaskPath '\')
    Assert-StudyHubPreviewTask -Definition $definition -ExpectedAction $expected -UserSid $userSid
    Write-Output 'StudyHub Preview task is already registered.'
    return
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
