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
. (Join-Path $PSScriptRoot 'python_runtime.ps1')
$runtime = Get-DevCollabPython
if (-not $runtime) {
    Write-Error 'Python 3.12–3.14 is required to run DevCollab.'
    exit 2
}
$pythonArguments = @($runtime.Prefix) + $arguments
& $runtime.Executable @pythonArguments
exit $LASTEXITCODE
