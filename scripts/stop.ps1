param([string]$ConfigPath)
. "$PSScriptRoot\common.ps1"
Assert-Python
Invoke-ClawSweep -Arguments @('--stop')
Write-Output 'Graceful stop requested. Active inference and moves finish before exit.'
