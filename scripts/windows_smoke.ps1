param([string]$ConfigPath)
. "$PSScriptRoot\common.ps1"
Assert-Python
Invoke-ClawSweep -Arguments @('--register-windows')
Invoke-ClawSweep -Arguments @('--smoke-toast')
