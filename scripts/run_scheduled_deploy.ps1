[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$SchedulerPath,
    [string]$GitPath
)

$ErrorActionPreference = 'Stop'
$wsl = Join-Path $env:SystemRoot 'System32/wsl.exe'
$savedToken = $env:STUDYHUB_ACTIONS_TOKEN
$savedWslEnv = $env:WSLENV
try {
    if ($GitPath) {
        $env:GIT_TERMINAL_PROMPT = '0'
        $env:GCM_INTERACTIVE = 'Never'
        $target = [Uri]'https://github.com/74tutututu/StudyHub.git'
        $proxy = [Net.WebRequest]::GetSystemWebProxy().GetProxy($target)
        if ($proxy -ne $target) { $env:HTTPS_PROXY = $proxy.AbsoluteUri }
        $request = @('protocol=https', 'host=github.com', 'path=74tutututu/StudyHub.git', '', '') -join "`n"
        $credential = $request | & $GitPath credential fill 2>$null
        if ($LASTEXITCODE -eq 0) {
            $entry = @($credential | Where-Object { $_.StartsWith('password=') })
            if ($entry.Count -eq 1) { $env:STUDYHUB_ACTIONS_TOKEN = $entry[0].Substring(9) }
        }
    }
    if ($env:STUDYHUB_ACTIONS_TOKEN) {
        $entries = $savedWslEnv -split ':' | Where-Object { $_ -and $_ -notmatch '^STUDYHUB_ACTIONS_TOKEN(/|$)' }
        $env:WSLENV = (@($entries | Where-Object { $_ }) + 'STUDYHUB_ACTIONS_TOKEN/u') -join ':'
    }
    & $wsl --distribution Ubuntu --exec /usr/bin/python3 -B $SchedulerPath
    exit $LASTEXITCODE
} finally {
    $env:STUDYHUB_ACTIONS_TOKEN = $savedToken
    $env:WSLENV = $savedWslEnv
}
