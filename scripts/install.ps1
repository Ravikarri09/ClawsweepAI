param([string]$PythonExecutable = 'py', [string]$ConfigPath, [switch]$SkipModels, [switch]$SkipStartup)
. "$PSScriptRoot\common.ps1"
if (-not (Test-Path -LiteralPath $Python)) {
    if ($PythonExecutable -eq 'py') { & py -3.11 -m venv (Join-Path $ProjectRoot '.venv') }
    else { & $PythonExecutable -m venv (Join-Path $ProjectRoot '.venv') }
    if ($LASTEXITCODE -ne 0) { throw 'Install 64-bit Python 3.11 or specify -PythonExecutable.' }
}
& $Python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw 'pip upgrade failed.' }
# Install CPU builds explicitly; runtime never selects GPU inference.
& $Python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
if ($LASTEXITCODE -ne 0) { throw 'CPU PyTorch installation failed.' }
& $Python -m pip install -r (Join-Path $ProjectRoot 'requirements-dev.txt')
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
if (-not $SkipModels) { Invoke-ClawSweep -Arguments @('--download-models') }
Invoke-ClawSweep -Arguments @('--register-windows')
if (-not $SkipStartup) { & "$PSScriptRoot\register_startup.ps1" -ConfigPath $ConfigPath }
Write-Output 'Installed with dry-run defaults. Review config.local.yaml before enabling file moves.'
