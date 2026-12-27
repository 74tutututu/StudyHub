# Check an existing Preview registration without replacing or triggering it.
[CmdletBinding()]
param([switch]$UseGitCredentialManager, [guid]$TestId = [guid]::Empty)

$ErrorActionPreference = 'Stop'
foreach ($name in 'register_scheduled_deploy.ps1', 'run_scheduled_deploy.ps1', 'unregister_scheduled_deploy.ps1', 'scheduled_deploy_task.ps1') {
    $tokens = $null
    $errors = $null
    [void][System.Management.Automation.Language.Parser]::ParseFile(
        (Join-Path $PSScriptRoot $name), [ref]$tokens, [ref]$errors)
    if ($errors) { throw "PowerShell parse failed for $name" }
}
Write-Output 'PASS PowerShell syntax for registration, runner and removal'

$name = 'StudyHub Deployment Preview'
if ($TestId -ne [guid]::Empty) { $name += " Test $TestId" }
$task = Get-ScheduledTask -TaskName $name -TaskPath '\'
if ($task.Description -ne 'StudyHub Phase 4.6 WSL Preview scheduler') {
    throw 'Expected an existing StudyHub Preview task.'
}
$before = Export-ScheduledTask -TaskName $name -TaskPath '\'
$registration = Join-Path $PSScriptRoot 'register_scheduled_deploy.ps1'
if ((& $registration -UseGitCredentialManager:$UseGitCredentialManager -TestId $TestId) -ne 'StudyHub Preview task is already registered.') {
    throw 'Duplicate registration did not take the existing-task path.'
}
$after = Export-ScheduledTask -TaskName $name -TaskPath '\'
if ($before -cne $after -or @(Get-ScheduledTask -TaskName $name -TaskPath '\').Count -ne 1) {
    throw 'Duplicate registration changed the task or created another entry.'
}
Write-Output 'PASS duplicate installation retains one unchanged task'

. (Join-Path $PSScriptRoot 'scheduled_deploy_task.ps1')
$expected = Get-StudyHubPreviewAction -ScriptDirectory $PSScriptRoot -UseGitCredentialManager:$UseGitCredentialManager
$userSid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
Assert-StudyHubPreviewTask -Definition ([xml]$after) -ExpectedAction $expected -UserSid $userSid
Write-Output 'PASS five-minute Preview registration and overlap policy'

# Mutate copies in memory only. Never register a modified definition.
$cases = [ordered]@{
    executable = { param($t) $t.Actions.Exec.Command = 'C:\Other\powershell.exe' }
    extra_arg = { param($t) $t.Actions.Exec.Arguments += ' other.ps1' }
    scheduler = { param($t) $t.Actions.Exec.Arguments = $t.Actions.Exec.Arguments.Replace('/scheduled_deploy.py', '/other.py') }
    apply = { param($t) $t.Actions.Exec.Arguments += ' --apply' }
    extra_action = { param($t) [void]$t.Actions.AppendChild($t.Actions.Exec.CloneNode($true)) }
    working_directory = { param($t) $t.Actions.Exec.WorkingDirectory = 'C:\Other' }
    user = { param($t) $t.Principals.Principal.UserId = 'S-1-5-18' }
    logon = { param($t) $t.Principals.Principal.LogonType = 'Password' }
    elevated = { param($t) $n = $t.OwnerDocument.CreateElement('RunLevel', $t.NamespaceURI); $n.InnerText = 'HighestAvailable'; [void]$t.Principals.Principal.AppendChild($n) }
    repetition = { param($t) $t.Triggers.TimeTrigger.Repetition.Interval = 'PT10M' }
    extra_trigger = { param($t) [void]$t.Triggers.AppendChild($t.Triggers.TimeTrigger.CloneNode($true)) }
    overlap = { param($t) $t.Settings.MultipleInstancesPolicy = 'Parallel' }
}
foreach ($case in $cases.GetEnumerator()) {
    $altered = [xml]$before
    & $case.Value $altered.Task
    try {
        Assert-StudyHubPreviewTask -Definition $altered -ExpectedAction $expected -UserSid $userSid
        throw "Unexpected acceptance of the $($case.Key) change."
    } catch {
        if ($_.Exception.Message -notlike '*Registration refused.') { throw }
    }
    Write-Output "PASS rejects changed $($case.Key)"
}
