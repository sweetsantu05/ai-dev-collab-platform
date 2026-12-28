param(
    [ValidateSet('Native', 'Docker')][string]$Mode = 'Native',
    [int]$FrontendPort = 0,
    [int]$BackendPort = 8000,
    [switch]$Install,
    [switch]$SeedDemo
)
$scriptPath = Join-Path $PSScriptRoot 'dev.py'
$arguments = @($scriptPath, '--mode', $Mode.ToLowerInvariant(), '--action', 'restart', '--backend-port', "$BackendPort")
if ($FrontendPort -gt 0) { $arguments += @('--frontend-port', "$FrontendPort") }
if ($Install) { $arguments += '--install' }
if ($SeedDemo) { $arguments += '--seed-demo' }
if (Get-Command py.exe -ErrorAction SilentlyContinue) {
    & py.exe -3 @arguments
} elseif (Get-Command python.exe -ErrorAction SilentlyContinue) {
    & python.exe @arguments
} else {
    Write-Error 'Python 3.12–3.14 is required.'
    exit 2
}
exit $LASTEXITCODE
