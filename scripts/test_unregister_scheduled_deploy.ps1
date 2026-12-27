# Synthetic task definitions. All task mutations are intercepted by this script.
[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'scheduled_deploy_task.ps1')
$uninstall = Join-Path $PSScriptRoot 'unregister_scheduled_deploy.ps1'
$id = [guid]::NewGuid()
$formalName = 'StudyHub Deployment Preview'
$testName = "$formalName Test $id"
$newDescription = 'StudyHub Phase 4.6 WSL Preview scheduler'
$legacyDescription = 'StudyHub Phase 4.4 WSL Preview scheduler'
$sid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$uninstallFixture = @{ Task = $null; Definition = $null; Deletions = 0 }
$normal = Get-StudyHubPreviewAction -ScriptDirectory $PSScriptRoot -ForRemoval
$legacy = Get-StudyHubPreviewAction -ScriptDirectory $PSScriptRoot -ForRemoval -Legacy -UseGitCredentialManager

function New-StudyHubTaskFixture {
    param([string]$Name, [string]$Description, $Action)
    $command = [Security.SecurityElement]::Escape($Action.Execute)
    $arguments = [Security.SecurityElement]::Escape($Action.Argument)
    $directory = [Security.SecurityElement]::Escape($Action.WorkingDirectory)
    [xml]@"
<Task xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo><Description>$Description</Description><URI>\$Name</URI></RegistrationInfo>
  <Principals><Principal id="Author"><UserId>$sid</UserId><LogonType>InteractiveToken</LogonType><RunLevel>LeastPrivilege</RunLevel></Principal></Principals>
  <Settings><Enabled>false</Enabled></Settings>
  <Actions Context="Author"><Exec><Command>$command</Command><Arguments>$arguments</Arguments><WorkingDirectory>$directory</WorkingDirectory></Exec></Actions>
</Task>
"@
}

function Get-ScheduledTask {
    [CmdletBinding()]
    param([string]$TaskName, [string]$TaskPath)
    if ($TaskPath -cne '\' -or $TaskName -cne $uninstallFixture.Task.TaskName) { throw 'Unexpected task query' }
    $uninstallFixture.Task
}
function Export-ScheduledTask {
    param([string]$TaskName, [string]$TaskPath)
    if ($TaskPath -cne '\' -or $TaskName -cne $uninstallFixture.Task.TaskName) { throw 'Unexpected task export' }
    $uninstallFixture.Definition.OuterXml
}
function Unregister-ScheduledTask {
    param([string]$TaskName, [string]$TaskPath, [switch]$Confirm)
    if ($TaskPath -cne '\' -or $TaskName -cne $uninstallFixture.Task.TaskName) { throw 'Unexpected task deletion' }
    $uninstallFixture.Deletions++
}

$mutations = [ordered]@{
    sid = { param($xml) $xml.Task.Principals.Principal.UserId = 'S-1-5-18' }
    action = { param($xml) $xml.Task.Actions.Exec.Command = 'C:\Other\Preview.exe' }
    arguments = { param($xml) $xml.Task.Actions.Exec.Arguments += ' --apply' }
    directory = { param($xml) $xml.Task.Actions.Exec.WorkingDirectory = 'C:\Other' }
    extra_action = { param($xml) [void]$xml.Task.Actions.AppendChild($xml.Task.Actions.Exec.CloneNode($true)) }
    uri = { param($xml) $xml.Task.RegistrationInfo.URI = "\$formalName" }
    logon = { param($xml) $xml.Task.Principals.Principal.LogonType = 'Password' }
    elevated = { param($xml) $xml.Task.Principals.Principal.RunLevel = 'HighestAvailable' }
}
$uninstallFixture.Task = [pscustomobject]@{TaskName=$testName; TaskPath='\'; Description=$newDescription; State='Disabled'}
foreach ($case in $mutations.GetEnumerator()) {
    $uninstallFixture.Definition = New-StudyHubTaskFixture $testName $newDescription $normal
    & $case.Value $uninstallFixture.Definition
    $uninstallFixture.Deletions = 0
    $refused = $false
    try { & $uninstall -TestId $id | Out-Null }
    catch {
        if ($_.Exception.Message -notlike '*Uninstallation refused.') { throw }
        $refused = $true
    }
    if (!$refused -or $uninstallFixture.Deletions -ne 0) { throw "Unexpected deletion for $($case.Key)" }
    Write-Output "PASS removal rejects $($case.Key)"
}

$uninstallFixture.Task.Description = $legacyDescription
$uninstallFixture.Definition = New-StudyHubTaskFixture $testName $legacyDescription $legacy
$uninstallFixture.Deletions = 0
$refused = $false
try { & $uninstall -TestId $id | Out-Null }
catch {
    if ($_.Exception.Message -notlike '*Uninstallation refused.') { throw }
    $refused = $true
}
if (!$refused -or $uninstallFixture.Deletions -ne 0) { throw 'Legacy action must not identify a test registration' }
Write-Output 'PASS removal rejects legacy temporary task'

$uninstallFixture.Task.Description = $newDescription
$uninstallFixture.Definition = New-StudyHubTaskFixture $testName $newDescription $normal
& $uninstall -TestId $id | Out-Null
if ($uninstallFixture.Deletions -ne 1) { throw 'Disabled test task should be removable' }
Write-Output 'PASS removal accepts validated Disabled temporary task'

$uninstallFixture.Task.TaskName = $formalName
$uninstallFixture.Task.Description = $legacyDescription
$uninstallFixture.Definition = New-StudyHubTaskFixture $formalName $legacyDescription $legacy
& $uninstall -LegacyScriptDirectory $PSScriptRoot | Out-Null
if ($uninstallFixture.Deletions -ne 2) { throw 'Disabled legacy task should be removable' }
Write-Output 'PASS legacy migration accepts validated Disabled formal task with GCM'

$regressionErrors = @()
$registration = Join-Path $PSScriptRoot 'register_scheduled_deploy.ps1'
function Test-Path {
    [CmdletBinding(DefaultParameterSetName = 'Path')]
    param(
        [Parameter(ParameterSetName = 'LiteralPath')][string[]]$LiteralPath,
        [Parameter(ParameterSetName = 'Path', Position = 0)][string[]]$Path,
        [Microsoft.PowerShell.Commands.TestPathType]$PathType
    )
    if ($LiteralPath.Count -eq 1 -and $LiteralPath[0] -ieq $normal.Execute -and $PathType -eq 'Leaf') {
        return $false
    }
    Microsoft.PowerShell.Management\Test-Path @PSBoundParameters
}
function Register-ScheduledTask {
    throw 'Duplicate installation attempted to modify a task'
}

$uninstallFixture.Task = [pscustomobject]@{TaskName=$testName; TaskPath='\'; Description=$newDescription; State='Ready'}
$uninstallFixture.Definition = New-StudyHubTaskFixture $testName $newDescription $normal
$uninstallFixture.Definition.Task.Settings.Enabled = 'true'
$uninstallFixture.Definition.Task.Settings.InnerXml += '<MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>'
$triggers = $uninstallFixture.Definition.CreateElement('Triggers', $uninstallFixture.Definition.Task.NamespaceURI)
$triggers.InnerXml = '<TimeTrigger><Repetition><Interval>PT5M</Interval></Repetition></TimeTrigger>'
[void]$uninstallFixture.Definition.Task.AppendChild($triggers)
try {
    & $registration -TestId $id | Out-Null
    $regressionErrors += 'Duplicate registration reported success with a missing EXE'
} catch {
    if ($_.Exception.Message -notlike '*Preview launcher is missing*') { throw }
    Write-Output 'PASS duplicate registration rejects missing launcher without modifying the task'
}

$previousHash = 'B' * 64
$previous = Get-StudyHubPreviewAction -ScriptDirectory $PSScriptRoot -ForRemoval -UseGitCredentialManager
$previous.Execute = Join-Path (Split-Path $previous.Execute) "StudyHubPreview-$previousHash.exe"
$uninstallFixture.Task.State = 'Disabled'
$uninstallFixture.Definition = New-StudyHubTaskFixture $testName $newDescription $previous
$uninstallFixture.Deletions = 0
try {
    & $uninstall -TestId $id -PreviousLauncherSourceHash $previousHash | Out-Null
    if ($uninstallFixture.Deletions -ne 1) { throw 'Expected matching previous launcher to be removed' }
    Write-Output 'PASS removal accepts the explicitly identified previous launcher with GCM'
} catch {
    $regressionErrors += "Previous launcher migration failed: $($_.Exception.Message)"
}
if ($regressionErrors.Count) { throw ($regressionErrors -join [Environment]::NewLine) }

$previousMutations = [ordered]@{
    directory = { param($xml) $xml.Task.Actions.Exec.Command = 'C:\Other\StudyHubPreview-' + $previousHash + '.exe' }
    sid = $mutations.sid
    arguments = $mutations.arguments
    hash = { param($xml) $xml.Task.Actions.Exec.Command = $xml.Task.Actions.Exec.Command.Replace($previousHash, ('C' * 64)) }
}
foreach ($case in $previousMutations.GetEnumerator()) {
    $uninstallFixture.Definition = New-StudyHubTaskFixture $testName $newDescription $previous
    & $case.Value $uninstallFixture.Definition
    $uninstallFixture.Deletions = 0
    $refused = $false
    try { & $uninstall -TestId $id -PreviousLauncherSourceHash $previousHash | Out-Null }
    catch {
        if ($_.Exception.Message -notlike '*Uninstallation refused.') { throw }
        $refused = $true
    }
    if (!$refused -or $uninstallFixture.Deletions -ne 0) { throw "Previous launcher identity check failed: $($case.Key)" }
    Write-Output "PASS previous launcher removal rejects mismatched $($case.Key)"
}
