param([string]$ConfigPath)
. "$PSScriptRoot\common.ps1"
Assert-Python
Invoke-ClawSweep -Arguments @('--status')
