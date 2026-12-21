# Tell Windows Task Scheduler to run fill_log.py every Saturday at 9 PM.
# Run once from this folder:  .\schedule_saturday.ps1     (running it again just updates the task)

$ErrorActionPreference = "Stop"

if (-not (Test-Path "$PSScriptRoot\.venv\Scripts\python.exe")) {
    throw "No virtual environment found in $PSScriptRoot. Follow Setup in the README first."
}

# cmd is used because it can send the script's output to a file (>> adds to the end, 2>&1 includes errors)
$action = New-ScheduledTaskAction -Execute "cmd.exe" -WorkingDirectory $PSScriptRoot `
    -Argument '/c ".venv\Scripts\python.exe -X utf8 fill_log.py --auto >> auto_log.txt 2>&1"'

$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Saturday -At 9pm

# StartWhenAvailable: if the computer was off at 9 PM, run as soon as possible afterwards
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -RunOnlyIfNetworkAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 15)

Register-ScheduledTask -TaskName "Fill training log" -Action $action -Trigger $trigger -Settings $settings -Force | Out-Null
Write-Host "Done: fill_log.py will run every Saturday at 9 PM. Results go to auto_log.txt"
