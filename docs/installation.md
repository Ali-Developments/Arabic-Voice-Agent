# Installation & Setup Guide

## Prerequisites

- **OS:** Windows 10/11 (PowerShell) or Linux
- **GPU:** NVIDIA GPU with >= 6 GB VRAM (tested on NVIDIA RTX 4060 Laptop GPU, 8 GB VRAM, CUDA 12.4)
- **Python:** Python 3.11+ (used for both the LiveKit agent environment and the isolated TTS environment)
- **Git & Hugging Face access:** Required for downloading model weights via `huggingface-hub`
- **API Keys:**
  - [LiveKit Cloud](https://cloud.livekit.io/) project (`LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`)
  - [Groq Cloud](https://console.groq.com/) API key (`GROQ_API_KEY`)

---

## Automated Setup (Windows PowerShell)

```powershell
# 1. Clone the repository
git clone https://github.com/Ali-Developments/Arabic-Voice-Agent.git
cd Arabic-Voice-Agent

# 2. Run the setup script (creates both virtual environments and installs dependencies)
.\scripts\setup.ps1

# 3. Configure environment variables
Copy-Item .env.example .env
# Edit .env and add your LIVEKIT_* and GROQ_API_KEY values

# 4. Download pinned model weights (~2.5 GB) and Abdelrahman speaker reference
.\models\voicetut_egyptian_tashkeel\.venv\Scripts\python.exe scripts\download_model.py
```

---

## Manual Setup

### 1. Agent Virtual Environment (`.venv`)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
```

### 2. Isolated VoiceTut TTS Virtual Environment (`models/voicetut_egyptian_tashkeel/.venv`)

VoiceTut Egyptian Tashkeel uses `torch==2.6.0+cu124`, `omnivoice==0.2.1`, and `voicetut-tts==0.1.1`. Keeping it in an isolated environment prevents dependency conflicts with `livekit-agents`:

```powershell
python -m venv models\voicetut_egyptian_tashkeel\.venv
.\models\voicetut_egyptian_tashkeel\.venv\Scripts\python.exe -m pip install --upgrade pip
.\models\voicetut_egyptian_tashkeel\.venv\Scripts\python.exe -m pip install torch==2.6.0 torchaudio==2.6.0 --index-url https://download.pytorch.org/whl/cu124
.\models\voicetut_egyptian_tashkeel\.venv\Scripts\python.exe -m pip install -r requirements-tts.txt
```

### 3. Download Model Weights

```powershell
.\models\voicetut_egyptian_tashkeel\.venv\Scripts\python.exe scripts\download_model.py
```

This downloads pinned revisions from Hugging Face into `models/voicetut_egyptian_tashkeel/weights/`:
- `masterofaudio2077/voicetut-egyptian-tashkeel` (`model.safetensors`, `config.json`, `tokenizer.json`, etc.)
- `k2-fsa/OmniVoice` (`audio_tokenizer` & tokenizer assets)
- `niobures/VoiceTut-TTS` (`reference_speakers/Abdelrahman_clean.wav` and `references.json`)

---

## Verification

Run the standalone configuration tests and end-to-end self-test:

```powershell
.\.venv\Scripts\python.exe tests\test_configuration.py
.\.venv\Scripts\python.exe tests\test_voice_pipeline.py
.\.venv\Scripts\python.exe voice_agent_test.py --self-test
```

---

## Running the Live Voice Agent

```powershell
.\scripts\start.ps1
```

Or launch both processes manually in separate terminals:

```powershell
# Terminal 1 — LiveKit Agent Worker
.\.venv\Scripts\python.exe -u voice_agent_test.py dev

# Terminal 2 — Local Browser Client (http://127.0.0.1:8088)
.\.venv\Scripts\python.exe livekit_browser_client.py
```

