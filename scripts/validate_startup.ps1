param([string]$ConfigPath)
. "$PSScriptRoot\common.ps1"
Assert-Python
$ValidationTask = 'ClawSweep AI validation ' + [Guid]::NewGuid().ToString('N')
try {
    & "$PSScriptRoot\register_startup.ps1" -ConfigPath $ConfigPath -TaskName $ValidationTask
    $Registered = Get-ScheduledTask -TaskName $ValidationTask -ErrorAction Stop
    if ($Registered.Principal.LogonType -ne 'Interactive') { throw 'Task is not in the interactive user session.' }
    if ($Registered.Principal.RunLevel -ne 'Limited') { throw 'Unexpected privilege level.' }
    if ($Registered.Actions.Execute -ne $PythonW) { throw 'Unexpected background interpreter.' }
    if ($Registered.Settings.ExecutionTimeLimit -ne 'PT0S') { throw 'Task has an execution time limit.' }
    Write-Output 'PASS: real Task Scheduler registration, interactive limited principal, pythonw action and unlimited run duration.'
} finally {
    & "$PSScriptRoot\remove_startup.ps1" -ConfigPath $ConfigPath -TaskName $ValidationTask
}
