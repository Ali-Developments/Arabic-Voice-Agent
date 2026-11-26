$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

$Py = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Py)) {
    Write-Error "Virtual environment not found. Run .\scripts\setup.ps1 first."
    exit 1
}

Write-Host "Starting Arabic-Voice-Agent..." -ForegroundColor Cyan

$AgentJob = Start-Process -FilePath $Py -ArgumentList "-u", "voice_agent_test.py", "dev" -WorkingDirectory $Root -PassThru
$WebJob = Start-Process -FilePath $Py -ArgumentList "livekit_browser_client.py" -WorkingDirectory $Root -PassThru

Write-Host "LiveKit Agent Worker PID: $($AgentJob.Id)" -ForegroundColor Green
Write-Host "Browser Client URL: http://127.0.0.1:8088 (PID: $($WebJob.Id))" -ForegroundColor Green

try {
    Wait-Process -Id $AgentJob.Id, $WebJob.Id
} finally {
    if (-not $AgentJob.HasExited) { Stop-Process -Id $AgentJob.Id -Force }
    if (-not $WebJob.HasExited) { Stop-Process -Id $WebJob.Id -Force }
}

