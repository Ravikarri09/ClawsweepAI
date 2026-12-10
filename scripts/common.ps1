$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $ProjectRoot '.venv\Scripts\python.exe'
$PythonW = Join-Path $ProjectRoot '.venv\Scripts\pythonw.exe'
$Main = Join-Path $ProjectRoot 'main.py'
if (-not $ConfigPath) {
    $ConfigPath = Join-Path $ProjectRoot 'config.local.yaml'
    if (-not (Test-Path -LiteralPath $ConfigPath)) { $ConfigPath = Join-Path $ProjectRoot 'config.yaml' }
}
$ConfigPath = [IO.Path]::GetFullPath($ConfigPath)
if (-not $TaskName) { $TaskName = 'ClawSweep AI - ' + [Environment]::UserName }

function Assert-Python {
    if (-not (Test-Path -LiteralPath $Python)) { throw 'Run scripts\install.ps1 first.' }
}

function Invoke-ClawSweep {
    param([string[]]$Arguments)
    & $Python $Main --config $ConfigPath @Arguments
    if ($LASTEXITCODE -ne 0) { throw "ClawSweep command failed with exit code $LASTEXITCODE" }
}
