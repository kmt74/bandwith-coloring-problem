param(
    [switch]$Apply,
    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'
$repositoryPath = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$imageName = 'bcp-minisat22:1.9.dev21'

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    throw 'Docker Desktop is required for this Linux MiniSat22 runner.'
}
$previousPowerState = 0
if ($env:OS -eq 'Windows_NT') {
    if (-not ('BcpMinisat22PowerState' -as [type])) {
        Add-Type -TypeDefinition @'
using System.Runtime.InteropServices;
public static class BcpMinisat22PowerState {
    [DllImport("kernel32.dll")]
    public static extern uint SetThreadExecutionState(uint flags);
}
'@
    }
    $previousPowerState = [BcpMinisat22PowerState]::SetThreadExecutionState([uint32]2147483649)
    if ($previousPowerState -eq 0) { throw 'Could not prevent system sleep during retries.' }
}

try {
    & docker info --format '{{.ServerVersion}}'
    if ($LASTEXITCODE -ne 0) { throw 'Start Docker Desktop with Linux containers first.' }

    & docker build --tag $imageName (Join-Path $repositoryPath 'docker/minisat22')
    if ($LASTEXITCODE -ne 0) { throw 'Could not build the pinned MiniSat22 environment.' }

    $runnerArguments = @('run', '--rm', '--init', '--mount', "type=bind,source=$repositoryPath,target=/workspace", $imageName)
    if ($Apply) { $runnerArguments += '--apply' }
    if ($DryRun) { $runnerArguments += '--dry-run' }
    & docker @runnerArguments
    exit $LASTEXITCODE
}
finally {
    if ($previousPowerState -ne 0) {
        [void][BcpMinisat22PowerState]::SetThreadExecutionState($previousPowerState)
    }
}
