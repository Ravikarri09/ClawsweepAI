param([string]$ConfigPath)
. "$PSScriptRoot\common.ps1"
Assert-Python
Invoke-ClawSweep -Arguments @('--register-windows')
Start-Process -FilePath $PythonW -ArgumentList @("`"$Main`"", '--config', "`"$ConfigPath`"") -WorkingDirectory $ProjectRoot -WindowStyle Hidden
Write-Output 'Background start requested. Use scripts\status.ps1 to check.'
