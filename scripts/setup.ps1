$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

Write-Host "=== Setting up Arabic-Voice-Agent ===" -ForegroundColor Cyan

# 1. Main Voice Agent Environment
if (-not (Test-Path ".venv")) {
    python -m venv .venv
}
& ".\.venv\Scripts\python.exe" -m pip install --upgrade pip
& ".\.venv\Scripts\python.exe" -m pip install -r requirements.txt

# 2. Isolated VoiceTut CUDA Environment
$TtsDir = Join-Path $Root "models\voicetut_egyptian_tashkeel"
$TtsVenv = Join-Path $TtsDir ".venv"
if (-not (Test-Path $TtsVenv)) {
    python -m venv $TtsVenv
}
& "$TtsVenv\Scripts\python.exe" -m pip install --upgrade pip
& "$TtsVenv\Scripts\python.exe" -m pip install torch==2.6.0+cu124 torchaudio==2.6.0+cu124 --extra-index-url https://download.pytorch.org/whl/cu124
& "$TtsVenv\Scripts\python.exe" -m pip install -r requirements-tts.txt

# 3. Download VoiceTut Egyptian Tashkeel + Speaker Assets
& "$TtsVenv\Scripts\python.exe" scripts\download_model.py

# 4. Create .env from template if missing
if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created .env from .env.example — fill in LIVEKIT_* and GROQ_API_KEY before starting." -ForegroundColor Yellow
}

Write-Host "Setup complete! Run .\scripts\start.ps1 to launch." -ForegroundColor Green

