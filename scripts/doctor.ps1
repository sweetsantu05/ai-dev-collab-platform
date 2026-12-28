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

. (Join-Path $PSScriptRoot 'python_runtime.ps1')
$runtime = Get-DevCollabPython
if (-not $runtime) {
    Write-Error 'Python 3.12–3.14 is required to run DevCollab.'
    exit 2
}
$pythonArguments = @($runtime.Prefix) + $arguments
& $runtime.Executable @pythonArguments
exit $LASTEXITCODE
