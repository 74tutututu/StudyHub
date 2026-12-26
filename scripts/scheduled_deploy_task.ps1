function Get-StudyHubPreviewAction {
    param([string]$ScriptDirectory, [switch]$UseGitCredentialManager)

    $wsl = Join-Path $env:SystemRoot 'System32/wsl.exe'
    $windowsScript = Join-Path $ScriptDirectory 'scheduled_deploy.py'
    $wslScript = & $wsl --distribution Ubuntu --exec /usr/bin/wslpath -a -u ($windowsScript -replace '\\', '/')
    if ($LASTEXITCODE -ne 0 -or !$wslScript -or $wslScript -notmatch '^/[^"\r\n]+$') {
        throw 'The scheduler path could not be resolved in the current user Ubuntu distribution.'
    }
    & $wsl --distribution Ubuntu --exec /usr/bin/test -r $wslScript
    if ($LASTEXITCODE -ne 0) { throw 'Ubuntu cannot read the scheduler script.' }

    $runner = Join-Path $ScriptDirectory 'run_scheduled_deploy.ps1'
    $arguments = '-NoLogo -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File "{0}" -SchedulerPath "{1}"' -f $runner, $wslScript
    if ($UseGitCredentialManager) {
        $git = (Get-Command git.exe -CommandType Application).Source
        $arguments += ' -GitPath "{0}"' -f $git
    }
    [pscustomobject]@{
        Execute = Join-Path $env:SystemRoot 'System32/WindowsPowerShell/v1.0/powershell.exe'
        Argument = $arguments
        WorkingDirectory = Split-Path $ScriptDirectory
    }
}

function Assert-StudyHubPreviewTask {
    param([xml]$Definition, $ExpectedAction, [string]$UserSid)

    $task = $Definition.Task
    $actions = $task.SelectNodes('*[local-name()="Actions"]/*')
    if ($actions.Count -ne 1 -or $actions[0].LocalName -ne 'Exec' -or
        $actions[0].Command -ine $ExpectedAction.Execute -or
        $actions[0].Arguments -cne $ExpectedAction.Argument -or
        $actions[0].WorkingDirectory -ine $ExpectedAction.WorkingDirectory) {
        throw 'Existing task action differs from the expected Preview command. Registration refused.'
    }

    $principals = $task.SelectNodes('*[local-name()="Principals"]/*')
    if ($principals.Count -ne 1 -or $principals[0].UserId -cne $UserSid -or $principals[0].GroupId -or
        $principals[0].LogonType -ne 'InteractiveToken' -or
        ($principals[0].RunLevel -and $principals[0].RunLevel -ne 'LeastPrivilege') -or
        $task.Actions.GetAttribute('Context') -cne $principals[0].GetAttribute('id')) {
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
