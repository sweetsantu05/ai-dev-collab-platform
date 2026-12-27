param(
    [ValidateSet('Native', 'Docker')][string]$Mode = 'Native',
    [switch]$Json,
    [int]$BackendPort = 0,
    [int]$FrontendPort = 0
)

$scriptPath = Join-Path $PSScriptRoot 'doctor.py'
$arguments = @($scriptPath, '--mode', $Mode.ToLowerInvariant())
if ($Json) { $arguments += '--json' }
if ($BackendPort -gt 0) { $arguments += @('--backend-port', "$BackendPort") }
if ($FrontendPort -gt 0) { $arguments += @('--frontend-port', "$FrontendPort") }

if (Get-Command py.exe -ErrorAction SilentlyContinue) {
    & py.exe -3 @arguments
} elseif (Get-Command python.exe -ErrorAction SilentlyContinue) {
    & python.exe @arguments
} else {
    Write-Error 'Python 3.12–3.14 is required to run the environment doctor.'
    exit 2
}
exit $LASTEXITCODE
