$ErrorActionPreference = 'Stop'
$taskRoot = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$taskRunName = if ($env:IT1_RR1_OUTPUT_NAME) { $env:IT1_RR1_OUTPUT_NAME } else { 'it1-rr1-01' }
if ($taskRunName -notin @('it1-rr1-01','it1-rr1-02','it1-rr1-03','it1-rr1-04','it1-rr1-05')) { throw 'Unregistered output name.' }
$taskOutput = Join-Path $taskRoot ('outputs/c-mean-task-alignment-20261020/' + $taskRunName)
if (Test-Path -LiteralPath (Join-Path $taskOutput 'cost-ledger.json')) {
    throw 'Existing run must be preserved; implicit restart is prohibited.'
}
$taskLogs = Join-Path $taskOutput 'logs'
New-Item -ItemType Directory -Path $taskLogs -Force | Out-Null
$taskProcess = Start-Process -FilePath 'D:/Tools/Anaconda/envs/Pytorch312/python.exe' `
    -ArgumentList @('-B', 'eval/c_mean_task_alignment_it1_rr1/supervisor.py') `
    -WorkingDirectory $taskRoot -WindowStyle Hidden -PassThru `
    -RedirectStandardOutput (Join-Path $taskLogs 'coordinator.stdout.log') `
    -RedirectStandardError (Join-Path $taskLogs 'coordinator.stderr.log')
Write-Output ('Coordinator PID: ' + $taskProcess.Id)
Write-Output ('State directory: ' + $taskOutput)
Write-Output 'Cooperative stop: control/stop-request.json with current run_id, request_id, reason.'
# Keep the tool-host job alive without attaching Python to the terminal's
# control group. No terminal Ctrl+C is used; the coordinator owns stopping.
Wait-Process -Id $taskProcess.Id
