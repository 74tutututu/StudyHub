function Get-StudyHubPreviewLinuxPath {
    param([string]$ScriptDirectory, [switch]$RequireReadable)

    $wsl = Join-Path $env:SystemRoot 'System32/wsl.exe'
    $windowsScript = Join-Path $ScriptDirectory 'scheduled_deploy.py'
    $wslScript = & $wsl --distribution Ubuntu --exec /usr/bin/wslpath -a -u ($windowsScript -replace '\\', '/')
    if ($LASTEXITCODE -ne 0 -or @($wslScript).Count -ne 1 -or $wslScript -notmatch '^/[^"\r\n]+$') {
        throw 'The scheduler path could not be resolved in the current user Ubuntu distribution.'
    }
    if ($RequireReadable) {
        & $wsl --distribution Ubuntu --exec /usr/bin/test -r $wslScript
        if ($LASTEXITCODE -ne 0) { throw 'Ubuntu cannot read the scheduler script.' }
    }
    return $wslScript
}

function Get-StudyHubPreviewAction {
    param([string]$ScriptDirectory, [switch]$UseGitCredentialManager, [switch]$ForRemoval, [switch]$Legacy)

    $wslScript = Get-StudyHubPreviewLinuxPath -ScriptDirectory $ScriptDirectory -RequireReadable:(!$ForRemoval)
    if ($Legacy) {
        $launcher = Join-Path $env:SystemRoot 'System32/WindowsPowerShell/v1.0/powershell.exe'
        $runner = Join-Path $ScriptDirectory 'run_scheduled_deploy.ps1'
        $arguments = '-NoLogo -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File "{0}" -SchedulerPath "{1}"' -f $runner, $wslScript
    } else {
        $launcherFolder = Join-Path $ScriptDirectory '.silent-preview'
        $hash = (Get-FileHash -LiteralPath (Join-Path $ScriptDirectory 'SilentPreview.cs')).Hash
        $launcher = Join-Path $launcherFolder ("StudyHubPreview-$hash.exe")
        $arguments = '"{0}"' -f $wslScript
    }
    if ($UseGitCredentialManager) {
        $git = (Get-Command git.exe -CommandType Application).Source
        if ($Legacy) { $arguments += ' -GitPath' }
        $arguments += ' "{0}"' -f $git
    }
    [pscustomobject]@{
        Execute = $launcher
        Argument = $arguments
        WorkingDirectory = Split-Path $ScriptDirectory
    }
}

function Test-StudyHubPreviewAction {
    param($Task, $ExpectedAction)

    $actions = $Task.SelectNodes('*[local-name()="Actions"]/*')
    return ($actions.Count -eq 1 -and $actions[0].LocalName -eq 'Exec' -and
        $actions[0].Command -ieq $ExpectedAction.Execute -and
        $actions[0].Arguments -ceq $ExpectedAction.Argument -and
        $actions[0].WorkingDirectory -ieq $ExpectedAction.WorkingDirectory)
}

function Test-StudyHubPreviewPrincipal {
    param($Task, [string]$UserSid)

    $principals = $Task.SelectNodes('*[local-name()="Principals"]/*')
    return ($principals.Count -eq 1 -and $principals[0].LocalName -eq 'Principal' -and
        $principals[0].UserId -ceq $UserSid -and !$principals[0].GroupId -and
        $principals[0].LogonType -ceq 'InteractiveToken' -and
        (!$principals[0].RunLevel -or $principals[0].RunLevel -ceq 'LeastPrivilege') -and
        $Task.Actions.GetAttribute('Context') -ceq $principals[0].GetAttribute('id'))
}

function Assert-StudyHubPreviewTask {
    param([xml]$Definition, $ExpectedAction, [string]$UserSid)

    $task = $Definition.Task
    if (!(Test-StudyHubPreviewAction -Task $task -ExpectedAction $ExpectedAction)) {
        throw 'Existing task action differs from the expected Preview command. Registration refused.'
    }
    if (!(Test-StudyHubPreviewPrincipal -Task $task -UserSid $UserSid)) {
        throw 'Existing task principal differs from the expected Windows user. Registration refused.'
    }


    $triggers = $task.SelectNodes('*[local-name()="Triggers"]/*')
    if ($triggers.Count -ne 1 -or $triggers[0].LocalName -ne 'TimeTrigger' -or
        $triggers[0].Enabled -in ('false', '0') -or $triggers[0].EndBoundary -or
        ($triggers[0].RandomDelay -and $triggers[0].RandomDelay -ne 'PT0S') -or
        $triggers[0].Repetition.Interval -ne 'PT5M' -or $triggers[0].Repetition.Duration -or
        $task.Settings.Enabled -in ('false', '0') -or $task.Settings.MultipleInstancesPolicy -ne 'IgnoreNew') {
        throw 'Existing task schedule differs from the expected five-minute Preview task. Registration refused.'
    }
}
