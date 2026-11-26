# Troubleshooting

## 1. `GROQ_API_KEY` or `LIVEKIT_*` Authentication Errors

- **Symptom:** `groq.AuthenticationError: Error code: 401 - Invalid API Key` or LiveKit connection failure.
- **Fix:**
  - Verify `.env` exists in the repository root (`Arabic-Voice-Agent/.env`).
  - Ensure values do not have accidental stray quotes or trailing spaces.
  - Confirm `GROQ_API_KEY`, `LIVEKIT_URL`, `LIVEKIT_API_KEY`, and `LIVEKIT_API_SECRET` are all populated.

## 2. TTS Worker Fails to Start or Reports Missing Model Files

- **Symptom:** `FileNotFoundError` for `model.safetensors` or `Abdelrahman_clean.wav`, or `TTS_PYTHON_EXE` not found.
- **Fix:**
  1. Run `python scripts/download_model.py` to download the pinned Hugging Face weights into `models/voicetut_egyptian_tashkeel/weights/`.
  2. Verify `models/voicetut_egyptian_tashkeel/.venv/Scripts/python.exe` exists (created by `scripts/setup.ps1`), or set `TTS_PYTHON_EXE` in `.env` to your TTS Python interpreter.

## 3. CUDA Out of Memory (VRAM)

- **Symptom:** `torch.cuda.OutOfMemoryError` during TTS synthesis.
- **Fix:**
  - VoiceTut Egyptian Tashkeel (`bfloat16`/`float16`) requires ~2.2 GB VRAM during inference. Close other GPU-heavy processes (local LLMs, other TTS servers, games).
  - Verify PyTorch CUDA is available: `models/voicetut_egyptian_tashkeel/.venv/Scripts/python.exe -c "import torch; print(torch.cuda.is_available(), torch.cuda.get_device_name(0))"`.

## 4. Browser Connects but Shows "Waiting for agent..."

- **Symptom:** `livekit_browser_client.py` connects to the room, but no agent joins.
- **Fix:**
  - Make sure `python voice_agent_test.py dev` is running in a separate terminal (or launched via `scripts/start.ps1`) using the **same** `LIVEKIT_URL`, `LIVEKIT_API_KEY`, and `LIVEKIT_API_SECRET` as the browser client.
  - Check `logs/voice_agent_traces.jsonl` for startup errors.

## 5. Agent Interrupts Itself or Cuts Off Too Early

- **Symptom:** Playback stops unexpectedly or VAD triggers on background noise.
- **Fix:**
  - Use headphones to prevent speaker audio from feeding back into the microphone.
  - In `voice_agent_test.py`, `Silero VAD` (`min_silence_duration=0.25`, `min_speech_duration=0.08`) and `false_interruption_timeout=0.45` are tuned for interactive speech; increase `min_speech_duration` slightly (e.g., `0.12`) in noisy environments.

