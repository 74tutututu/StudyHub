[CmdletBinding()]
param(
    [guid]$TestId = [guid]::Empty,
    [string]$LegacyScriptDirectory,
    [ValidatePattern('\A[0-9a-fA-F]{64}\z')][string]$PreviousLauncherSourceHash
)

$ErrorActionPreference = 'Stop'
$taskName = 'StudyHub Deployment Preview'
$isTest = $TestId -ne [guid]::Empty
if ($isTest) { $taskName += " Test $TestId" }
$task = Get-ScheduledTask -TaskName $taskName -TaskPath '\' -ErrorAction SilentlyContinue
if (!$task) {
    Write-Output 'StudyHub Preview task is already absent.'
    return
}

$description = 'StudyHub Phase 4.6 WSL Preview scheduler'
$legacyDescription = 'StudyHub Phase 4.4 WSL Preview scheduler'
$isLegacy = !$isTest -and $task.Description -ceq $legacyDescription
if (!$isLegacy -and $task.Description -cne $description) {
    throw 'Existing task has an unexpected description. Uninstallation refused.'
}
if ($LegacyScriptDirectory -and !$isLegacy) {
    throw 'LegacyScriptDirectory applies only to the legacy formal task. Uninstallation refused.'
}
if ($task.State -eq 'Running') { throw 'Wait for the current Preview invocation to finish before uninstalling.' }

. (Join-Path $PSScriptRoot 'scheduled_deploy_task.ps1')
$definition = [xml](Export-ScheduledTask -TaskName $taskName -TaskPath '\')
$xmlTask = $definition.Task
if ($task.TaskName -cne $taskName -or $task.TaskPath -cne '\' -or
    $xmlTask.RegistrationInfo.URI -cne ("\$taskName") -or
    $xmlTask.RegistrationInfo.Description -cne $task.Description) {
    throw 'Existing task identity differs from the requested task. Uninstallation refused.'
}
$scriptDirectory = $PSScriptRoot
if ($LegacyScriptDirectory) { $scriptDirectory = (Resolve-Path -LiteralPath $LegacyScriptDirectory).ProviderPath }
$expected = Get-StudyHubPreviewAction -ScriptDirectory $scriptDirectory -ForRemoval -Legacy:$isLegacy
if ($PreviousLauncherSourceHash) {
    if ($isLegacy) {
        throw 'PreviousLauncherSourceHash applies only to the silent launcher. Uninstallation refused.'
    }
    $expected.Execute = Join-Path (Split-Path $expected.Execute) "StudyHubPreview-$PreviousLauncherSourceHash.exe"
}
if (!(Test-StudyHubPreviewAction -Task $xmlTask -ExpectedAction $expected)) {
    $git = Get-Command git.exe -CommandType Application -ErrorAction SilentlyContinue
    if ($git) {
        if ($isLegacy) { $expected.Argument += ' -GitPath' }
        $expected.Argument += ' "{0}"' -f $git.Source
    }
    if (!$git -or !(Test-StudyHubPreviewAction -Task $xmlTask -ExpectedAction $expected)) {
        throw 'Existing action differs from the expected Preview command. Uninstallation refused.'
    }
}
$userSid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
if (!(Test-StudyHubPreviewPrincipal -Task $xmlTask -UserSid $userSid)) {
    throw 'Existing task principal differs from the expected Windows user. Uninstallation refused.'
}

# Disabled registrations may still be ours. Removal checks identity independently of scheduling.
Unregister-ScheduledTask -TaskName $taskName -TaskPath '\' -Confirm:$false
Write-Output 'Unregistered StudyHub Deployment Preview.'
