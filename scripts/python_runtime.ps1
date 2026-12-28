# Resolve an approved Python without letting py.exe -3 select an unsupported newer release.
function Get-DevCollabPython {
    $python = Get-Command python.exe -ErrorAction SilentlyContinue
    if ($python) {
        $supported = & $python.Source -c 'import sys; print(int((3, 12) <= sys.version_info[:2] < (3, 15)))' 2>$null
        if ($LASTEXITCODE -eq 0 -and $supported -eq '1') {
            return @{ Executable = $python.Source; Prefix = @() }
        }
    }
    $launcher = Get-Command py.exe -ErrorAction SilentlyContinue
    if ($launcher) {
        foreach ($version in @('-3.12', '-3.13', '-3.14')) {
            $supported = & $launcher.Source $version -c 'import sys; print(int((3, 12) <= sys.version_info[:2] < (3, 15)))' 2>$null
            if ($LASTEXITCODE -eq 0 -and $supported -eq '1') {
                return @{ Executable = $launcher.Source; Prefix = @($version) }
            }
        }
    }
    return $null
}
