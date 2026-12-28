param([ValidateSet('Native', 'Docker')][string]$Mode = 'Native')
$scriptPath = Join-Path $PSScriptRoot 'dev.py'
. (Join-Path $PSScriptRoot 'python_runtime.ps1')
$runtime = Get-DevCollabPython
if (-not $runtime) {
    Write-Error 'Python 3.12–3.14 is required to run DevCollab.'
    exit 2
}
$pythonArguments = @($runtime.Prefix) + @($scriptPath, '--mode', $Mode.ToLowerInvariant(), '--action', 'status')
& $runtime.Executable @pythonArguments
exit $LASTEXITCODE
