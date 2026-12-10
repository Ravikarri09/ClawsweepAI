param([string]$ConfigPath, [string]$TaskName)
. "$PSScriptRoot\common.ps1"
Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue
Write-Output 'Removed automatic startup.'
