param([ValidateSet('Native', 'Docker')][string]$Mode = 'Native')
$scriptPath = Join-Path $PSScriptRoot 'dev.py'
if (Get-Command py.exe -ErrorAction SilentlyContinue) {
    & py.exe -3 $scriptPath --mode $Mode.ToLowerInvariant() --action status
} elseif (Get-Command python.exe -ErrorAction SilentlyContinue) {
    & python.exe $scriptPath --mode $Mode.ToLowerInvariant() --action status
} else {
    Write-Error 'Python 3.12–3.14 is required.'
    exit 2
}
exit $LASTEXITCODE
