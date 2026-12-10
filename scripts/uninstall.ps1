param([string]$ConfigPath)
. "$PSScriptRoot\common.ps1"
& "$PSScriptRoot\remove_startup.ps1" -ConfigPath $ConfigPath
if (Test-Path -LiteralPath $Python) {
    Invoke-ClawSweep -Arguments @('--stop')
    Invoke-ClawSweep -Arguments @('--unregister-windows')
}
Write-Output 'Startup and notification registration removed. Screenshots, Garbage, metadata, models and source files are retained.'
