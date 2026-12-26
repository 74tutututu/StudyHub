[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
$taskName = 'StudyHub Deployment Preview'
$task = Get-ScheduledTask -TaskName $taskName -TaskPath '\' -ErrorAction SilentlyContinue
if (!$task) {
    Write-Output 'StudyHub Preview task is already absent.'
    return
}
if ($task.Description -ne 'StudyHub Phase 4.4 WSL Preview scheduler') {
    throw 'The existing task does not belong to the StudyHub scheduler.'
}
if ($task.State -eq 'Running') { throw 'Wait for the current Preview invocation to finish before uninstalling.' }
Unregister-ScheduledTask -TaskName $taskName -TaskPath '\' -Confirm:$false
Write-Output 'Unregistered StudyHub Deployment Preview.'
