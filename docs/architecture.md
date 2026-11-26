# Architecture — Arabic-Voice-Agent

`Arabic-Voice-Agent` is a real-time, low-latency Egyptian Arabic (Masri) conversational voice agent. It connects browser WebRTC audio to a streaming speech-to-speech pipeline powered by **LiveKit Agents**, **Silero VAD**, **Groq Whisper STT**, **LangGraph + ChatGroq**, and a **locally accelerated VoiceTut Egyptian Tashkeel TTS** worker.

---

## System Overview

![System Architecture](assets/architecture.svg)

### Core Components

1. **Browser Client (`livekit_browser_client.py`)**
   - Serves a lightweight local web UI (`http://127.0.0.1:8088`) and mints LiveKit room access tokens.
   - Publishes the user's microphone stream over WebRTC and plays the agent's 24 kHz audio track with barge-in / interruption support.

2. **LiveKit Agent Orchestrator (`voice_agent_test.py`)**
   - Uses `livekit.agents.AgentSession` with **Silero VAD** (`min_silence_duration=0.25s`, `min_speech_duration=0.08s`, `prefix_padding_duration=0.20s`), `preemptive_generation=True`, and false-interruption recovery (`false_interruption_timeout=0.45s`).
   - Dispatches user audio to `GroqWhisperSTT` (`voice_agent/stt_adapter.py`) and passes the authoritative `ChatContext` to `LLMAdapter(graph=create_egyptian_graph(), stream_mode="messages")`.

3. **Speech-to-Text (`voice_agent/stt_adapter.py`)**
   - Resamples incoming LiveKit audio frames to **16 kHz mono PCM16** WAV in memory and calls Groq's `whisper-large-v3-turbo` (`language="ar"`).
   - Filters empty/whitespace transcripts cleanly without blocking the event loop.

4. **Conversational Reasoning (`voice_agent/conversation.py`)**
   - Defines a single-node **LangGraph** `StateGraph` (`egyptian_assistant`) backed by `ChatGroq(model="openai/gpt-oss-20b", reasoning_effort="low", temperature=0.35, streaming=True)`.
   - `SYSTEM_PROMPT` instructs the model to respond concisely in natural everyday Egyptian Arabic (Masri) with clean pronunciation-friendly phrasing and no markdown/emojis.
   - Conversation history is owned authoritatively by LiveKit's `ChatContext` (eliminating duplicate system messages or stale graph checkpoints).

5. **Local Egyptian TTS Worker (`voice_agent/tts_worker.py` & `models/voicetut_egyptian_tashkeel/inference.py`)**
   - Runs in an isolated Python 3.11 + PyTorch CUDA environment (`models/voicetut_egyptian_tashkeel/.venv`) so `torch`, `transformers`, `omnivoice`, and `voicetut-tts` dependencies never conflict with LiveKit Agents.
   - Communicates over a persistent length-prefixed/JSON-line stdin/stdout IPC channel (`VoiceTutWorkerClient`).
   - Pre-warms on startup and caches `VoiceClonePrompt` for speaker **`Abdelrahman`** (`Abdelrahman_clean.wav`), using `num_step=32` flow-matching steps inside `torch.inference_mode()`.

6. **Sentence-Level Streaming & Barge-In (`voice_agent/tts_adapter.py` & `voice_agent/telemetry.py`)**
   - `ArabicEnglishSentenceTokenizer(min_sentence_len=24)` splits LLM tokens strictly on natural sentence boundaries (`. ! ? ؟`) so Egyptian prosody and phrasing remain intact without premature comma chopping.
   - `TurnTracker` assigns a monotonic `generation_id` per turn; if the user interrupts mid-response, in-flight TTS streams detect the mismatch (`_is_stale()`) and abort immediately.

---

## Conversation & Streaming Flow

![Conversation Flow](assets/conversation-flow.svg)

![Streaming Pipeline](assets/streaming-pipeline.svg)

