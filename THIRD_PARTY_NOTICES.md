# Third-Party Notices and Attribution

This project builds on and integrates the following open-source frameworks, libraries, and pretrained models. We gratefully acknowledge their authors and maintainers.

| Component | Repository / Source | License | Role in `Arabic-Voice-Agent` |
|---|---|---|---|
| **LiveKit Agents** | [livekit/agents](https://github.com/livekit/agents) | Apache-2.0 | Real-time WebRTC room orchestration, `AgentSession`, preemptive generation, and audio streaming |
| **LiveKit LangChain Plugin** | [livekit/agents (`livekit-plugins-langchain`)](https://github.com/livekit/agents) | Apache-2.0 | `LLMAdapter` bridging LiveKit `ChatContext` to LangGraph token streaming |
| **LiveKit Silero Plugin** | [livekit/agents (`livekit-plugins-silero`)](https://github.com/livekit/agents) | Apache-2.0 | Local Silero VAD for low-latency speech start/end detection |
| **LangGraph** | [langchain-ai/langgraph](https://github.com/langchain-ai/langgraph) | MIT | Stateful conversational graph execution (`StateGraph`) |
| **LangChain Core & Groq** | [langchain-ai/langchain](https://github.com/langchain-ai/langchain) | MIT | `ChatGroq` LLM integration and message abstractions |
| **LangChain Voice Demo** | [langchain-ai/voice-demo](https://github.com/langchain-ai/voice-demo) | MIT | Architectural reference for streaming LangGraph voice agents |
| **Pipecat** | [pipecat-ai/pipecat](https://github.com/pipecat-ai/pipecat) | BSD-2-Clause | Architectural reference for sentence-level streaming & turn-taking patterns |
| **VoiceTut Egyptian Tashkeel** | [masterofaudio2077/voicetut-egyptian-tashkeel](https://huggingface.co/masterofaudio2077/voicetut-egyptian-tashkeel) | Apache-2.0 (model card / OmniVoice base) | Fine-tuned Egyptian Arabic (Masri) diacritized TTS checkpoint |
| **VoiceTut-TTS** | [MohammedAly22/VoiceTuT-TTS](https://github.com/MohammedAly22/VoiceTuT-TTS) / [niobures/VoiceTut-TTS](https://huggingface.co/niobures/VoiceTut-TTS) | Apache-2.0 | Egyptian Arabic TTS pipeline, speaker reference `Abdelrahman`, and `voicetut-tts` package |
| **OmniVoice** | [k2-fsa/OmniVoice](https://github.com/k2-fsa/OmniVoice) | Apache-2.0 | Zero-shot voice cloning & flow-matching TTS backbone (`OmniVoice`, `VoiceClonePrompt`) |
| **Groq Cloud API** | [groq.com](https://groq.com) | Commercial API | `whisper-large-v3-turbo` STT and `openai/gpt-oss-20b` LLM inference |

## Notes

- Model weights (`model.safetensors`, `audio_tokenizer`, `tokenizer.json`, and reference speaker audio) are **not** bundled in this Git repository. Run `python scripts/download_model.py` to fetch them from their official Hugging Face repositories at pinned commit revisions.
- Users are responsible for complying with the respective licenses and terms of service of each third-party model and API provider (including Groq API terms).

