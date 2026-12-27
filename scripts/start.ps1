param(
    [ValidateSet('Native', 'Docker')][string]$Mode = 'Native',
    [int]$FrontendPort = 5173,
    [int]$BackendPort = 8000,
    [switch]$Install
)

$scriptPath = Join-Path $PSScriptRoot 'dev.py'
$arguments = @($scriptPath, '--mode', $Mode.ToLowerInvariant(), '--frontend-port', "$FrontendPort", '--backend-port', "$BackendPort")
if ($Install) { $arguments += '--install' }

if (Get-Command py.exe -ErrorAction SilentlyContinue) {
    & py.exe -3 @arguments
} elseif (Get-Command python.exe -ErrorAction SilentlyContinue) {
    & python.exe @arguments
} else {
    Write-Error 'Python 3.12–3.14 is required to start DevCollab.'
    exit 2
}
exit $LASTEXITCODE
