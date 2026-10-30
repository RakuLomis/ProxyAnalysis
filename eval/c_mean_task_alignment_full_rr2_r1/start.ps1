$ErrorActionPreference = 'Stop'
$env:PYTHONIOENCODING = 'utf-8'
$taskRoot = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$taskOutput = Join-Path $taskRoot 'outputs/c-mean-task-alignment-20261020/full-rr2-r1-01'
if (Test-Path -LiteralPath (Join-Path $taskOutput 'cost-ledger.json')) {
    throw 'Preserve existing full run; implicit restart is forbidden.'
}
$taskLogs = Join-Path $taskOutput 'logs'
New-Item -ItemType Directory -Path $taskLogs -Force | Out-Null
$taskProcess = Start-Process -FilePath 'D:/Tools/Anaconda/envs/Pytorch312/python.exe' `
    -ArgumentList @('-B', 'eval/c_mean_task_alignment_full_rr2_r1/supervisor.py') `
    -WorkingDirectory $taskRoot -WindowStyle Hidden -PassThru `
    -RedirectStandardOutput (Join-Path $taskLogs 'coordinator.stdout.log') `
    -RedirectStandardError (Join-Path $taskLogs 'coordinator.stderr.log')
Write-Output ('Full coordinator PID: ' + $taskProcess.Id)
Write-Output ('State directory: ' + $taskOutput)
Write-Output 'Use current run_id control/stop-request.json; do not use terminal Ctrl+C.'
Wait-Process -Id $taskProcess.Id
