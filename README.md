<p align="center">
  <img src="docs/assets/banner.svg" alt="Arabic-Voice-Agent Banner" width="100%"/>
</p>

<h1 align="center">Arabic-Voice-Agent</h1>

<p align="center">
  <strong>A real-time Egyptian Arabic (Masri) conversational voice agent powered by LiveKit, LangGraph, Groq, and locally accelerated VoiceTut TTS.</strong>
</p>

<p align="center">
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white" alt="Python 3.11+"/></a>
  <a href="https://github.com/livekit/agents"><img src="https://img.shields.io/badge/LiveKit_Agents-1.9.0-00B4D8" alt="LiveKit Agents 1.9.0"/></a>
  <a href="https://github.com/langchain-ai/langgraph"><img src="https://img.shields.io/badge/LangGraph-1.2.24-1C3C3C" alt="LangGraph 1.2.24"/></a>
  <a href="https://huggingface.co/masterofaudio2077/voicetut-egyptian-tashkeel"><img src="https://img.shields.io/badge/TTS-VoiceTut_Egyptian_Tashkeel-10B981" alt="VoiceTut Egyptian Tashkeel"/></a>
  <a href="https://groq.com"><img src="https://img.shields.io/badge/Groq-Whisper_%2B_gpt--oss--20b-F55036" alt="Groq"/></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache_2.0-blue.svg" alt="License"/></a>
</p>

---

## Overview

**Arabic-Voice-Agent** is a production-structured, real-time Egyptian Arabic (**Masri**) voice assistant built for low-latency, natural two-way WebRTC conversations in a browser.

Instead of relying on generic Modern Standard Arabic (MSA) cloud voices, it runs **`masterofaudio2077/voicetut-egyptian-tashkeel`** locally on GPU (`num_step=32`, cached `VoiceClonePrompt`, speaker `Abdelrahman`) while streaming speech-to-text and LLM reasoning through **LiveKit Agents**, **Silero VAD**, **Groq Whisper (`whisper-large-v3-turbo`)**, and **LangGraph + `ChatGroq` (`openai/gpt-oss-20b`)**.

- **Synthetic Demo Audio:** Listen to a generated 24 kHz Egyptian Arabic sample in [`docs/assets/demo_egyptian.wav`](docs/assets/demo_egyptian.wav) (`5.76s` audio synthesized in `2.255s`, `RTF = 0.391`, `2197.1 MB` peak VRAM).
- **Interactive Browser UI:** Included via [`livekit_browser_client.py`](livekit_browser_client.py) (`http://127.0.0.1:8088`).

---

## System Architecture

<p align="center">
  <img src="docs/assets/architecture.svg" alt="System Architecture" width="100%"/>
</p>

### End-to-End Stack

| Layer | Technology | Configuration |
|---|---|---|
| **WebRTC & Turn Orchestration** | [LiveKit Agents](https://github.com/livekit/agents) (`1.9.0`) | `AgentSession`, `preemptive_generation=True`, `false_interruption_timeout=0.45s` |
| **Voice Activity Detection** | [Silero VAD](https://github.com/livekit/agents) (`1.9.0`) | Local CPU VAD (`min_silence_duration=0.25s`, `min_speech_duration=0.08s`) |
| **Speech-to-Text (STT)** | [Groq Whisper](https://groq.com) (`whisper-large-v3-turbo`) | `16 kHz` mono PCM16 WAV upload, `language="ar"` |
| **Conversational Graph & LLM** | [LangGraph](https://github.com/langchain-ai/langgraph) + [ChatGroq](https://github.com/langchain-ai/langchain) | `openai/gpt-oss-20b`, `reasoning_effort="low"`, `LLMAdapter(stream_mode="messages")` |
| **Text-to-Speech (TTS)** | [VoiceTut Egyptian Tashkeel](https://huggingface.co/masterofaudio2077/voicetut-egyptian-tashkeel) | Local GPU (`torch 2.6.0+cu124`), `num_step=32`, cached `VoiceClonePrompt`, speaker `Abdelrahman`, `24 kHz` mono |
| **Sentence Streaming & Barge-In** | Custom `ArabicEnglishSentenceTokenizer` + `TurnTracker` | Natural sentence boundaries only (`min_sentence_len=24`), monotonic `generation_id` stale-stream abort |

---

## Conversation & Streaming Pipeline

<p align="center">
  <img src="docs/assets/conversation-flow.svg" alt="Conversation Flow" width="100%"/>
</p>

<p align="center">
  <img src="docs/assets/streaming-pipeline.svg" alt="Streaming Pipeline" width="100%"/>
</p>

### Key Engineering Decisions

1. **Authoritative `ChatContext` Ownership:** LiveKit's `AgentSession` owns conversation history and passes it to `LLMAdapter(graph=create_egyptian_graph(), stream_mode="messages")`, preventing duplicate system prompts or desynchronized state.
2. **Isolated Persistent TTS Worker:** `models/voicetut_egyptian_tashkeel/inference.py --worker` runs in its own Python virtual environment (`models/voicetut_egyptian_tashkeel/.venv`) over stdin/stdout IPC, keeping `torch`/`omnivoice`/`voicetut-tts` isolated from `livekit-agents` while eliminating per-turn model reloads.
3. **Quality-First 32-Step Flow Matching + Cached `VoiceClonePrompt`:** Pre-computes and caches the `Abdelrahman` speaker prompt on startup, preserving authentic Egyptian Arabic pronunciation and prosody at `num_step=32` (`RTF ~ 0.39–0.46`).
4. **Natural Sentence-Only Segmentation:** `ArabicEnglishSentenceTokenizer(min_sentence_len=24)` splits on `. ! ? ؟` without comma-chopping, avoiding robotic intonation.

---

## Performance & Latency

<p align="center">
  <img src="docs/assets/performance-comparison.svg" alt="Performance Comparison" width="100%"/>
</p>

Measured on **Windows** with an **NVIDIA RTX 4060 Laptop GPU (8 GB VRAM, CUDA 12.4)** using the final 32-step configuration:

| Metric | Value |
|---|---|
| **5-Turn End-to-First-Audio (Median / p50)** | **`2.781s`** |
| **5-Turn End-to-First-Audio (Mean / Min / Max)** | **`2.937s`** (`2.282s` min, `4.209s` max) |
| **Groq Whisper STT (`whisper-large-v3-turbo`)** | `0.631s` p50 (`0.603s` mean) |
| **Groq LLM TTFT (`openai/gpt-oss-20b`)** | `0.427s` p50 (`0.429s` mean) |
| **VoiceTut 32-Step TTS (`--self-test`)** | `2.235s` for `4.89s` audio (`RTF = 0.457`, `2197.1 MB` VRAM) |
| **TTS Cold Model Load** | `6.89s – 7.45s` (once at worker startup) |

See [`docs/performance.md`](docs/performance.md) for the full per-turn breakdown and historical optimization timeline.

---

## Quick Start

### 1. Clone & Install

```powershell
git clone https://github.com/Ali-Developments/Arabic-Voice-Agent.git
cd Arabic-Voice-Agent

# Creates .venv (agent) and models/voicetut_egyptian_tashkeel/.venv (CUDA PyTorch + VoiceTut)
.\scripts\setup.ps1
```

### 2. Configure Environment Variables

```powershell
Copy-Item .env.example .env
```

Edit `.env` and fill in your credentials:
- `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`
- `GROQ_API_KEY`

### 3. Download Pinned Model Weights (~2.5 GB)

```powershell
.\models\voicetut_egyptian_tashkeel\.venv\Scripts\python.exe scripts\download_model.py
```

### 4. Verify & Run

```powershell
# Run standalone unit & integration tests
.\.venv\Scripts\python.exe tests\test_configuration.py
.\.venv\Scripts\python.exe tests\test_voice_pipeline.py
.\.venv\Scripts\python.exe voice_agent_test.py --self-test

# Launch the LiveKit agent worker + browser client (http://127.0.0.1:8088)
.\scripts\start.ps1
```

---

## Repository Structure

```text
Arabic-Voice-Agent/
├── voice_agent/                    # Modular voice agent package
│   ├── config.py                   # Environment & model/API configuration
│   ├── conversation.py             # LangGraph StateGraph + ChatGroq (Masri prompt)
│   ├── stt_adapter.py              # Groq Whisper 16 kHz mono PCM16 STT adapter
│   ├── tts_adapter.py              # LiveKit TTS adapter & sentence tokenizer
│   ├── tts_worker.py               # Persistent IPC client with crash recovery
│   └── telemetry.py                # TurnTracker, generation_id, latency metrics
├── models/voicetut_egyptian_tashkeel/
│   ├── inference.py                # Persistent VoiceTut worker (num_step=32, cached prompt)
│   └── README.md                   # Model & speaker reference details
├── scripts/
│   ├── setup.ps1                   # Dual-venv automated setup
│   ├── download_model.py           # Pinned Hugging Face weight downloader
│   └── start.ps1                   # Launches worker + browser client
├── tests/
│   ├── test_configuration.py       # Offline unit & configuration tests (CI-ready)
│   └── test_voice_pipeline.py      # Pipeline & LangGraph streaming integration tests
├── docs/
│   ├── architecture.md             # Detailed architecture guide
│   ├── installation.md             # Manual & automated setup guide
│   ├── performance.md              # Benchmark methodology & results
│   ├── troubleshooting.md          # Common issues & fixes
│   └── assets/                     # SVGs & synthetic Egyptian Arabic demo WAV
├── voice_agent_test.py             # LiveKit AgentSession entrypoint & --self-test
├── livekit_browser_client.py       # Local WebRTC browser client (port 8088)
├── THIRD_PARTY_NOTICES.md          # Upstream acknowledgments & licenses
└── .env.example                    # Environment variable template
```

---

## Documentation

- [Architecture Guide](docs/architecture.md)
- [Installation & Setup](docs/installation.md)
- [Performance & Benchmarks](docs/performance.md)
- [Troubleshooting](docs/troubleshooting.md)
- [Third-Party Notices](THIRD_PARTY_NOTICES.md)

---

## Author & Acknowledgments

**Author:** **Ali Mostafa** — [GitHub](https://github.com/Ali-Developments) · [LinkedIn](https://www.linkedin.com/in/ali-developments/)

Built with gratitude on top of open-source work from:
- [LiveKit Agents](https://github.com/livekit/agents) (`livekit/agents`, `livekit-plugins-langchain`, `livekit-plugins-silero`)
- [LangGraph](https://github.com/langchain-ai/langgraph), [LangChain](https://github.com/langchain-ai/langchain), and [langchain-ai/voice-demo](https://github.com/langchain-ai/voice-demo)
- [Pipecat](https://github.com/pipecat-ai/pipecat)
- [OmniVoice](https://github.com/k2-fsa/OmniVoice) (`k2-fsa/OmniVoice`)
- [VoiceTut-TTS](https://github.com/MohammedAly22/VoiceTuT-TTS) (`MohammedAly22/VoiceTuT-TTS` / `niobures/VoiceTut-TTS`)
- [VoiceTut Egyptian Tashkeel](https://huggingface.co/masterofaudio2077/voicetut-egyptian-tashkeel) (`masterofaudio2077/voicetut-egyptian-tashkeel`)
- [Groq](https://groq.com) (`whisper-large-v3-turbo` & `openai/gpt-oss-20b`)

---

## License

Licensed under the [Apache License 2.0](LICENSE).

