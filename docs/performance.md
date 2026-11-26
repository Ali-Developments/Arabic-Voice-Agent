# Performance & Benchmarks

All final-configuration numbers below were measured on the standalone `Arabic-Voice-Agent` repository on **Windows** with an **NVIDIA RTX 4060 Laptop GPU (8 GB VRAM, CUDA 12.4, PyTorch 2.6.0+cu124)**.

![Performance Comparison](assets/performance-comparison.svg)

---

## Final Production Configuration (32-Step Quality-Restored)

- **STT:** Groq `whisper-large-v3-turbo` (`16 kHz` mono PCM16 WAV)
- **LLM:** Groq `openai/gpt-oss-20b` (`reasoning_effort=low`, `temperature=0.35`)
- **TTS:** Local `masterofaudio2077/voicetut-egyptian-tashkeel` (`num_step=32`, cached `VoiceClonePrompt`, speaker `Abdelrahman`, `torch.inference_mode()`)
- **Segmentation:** `ArabicEnglishSentenceTokenizer(min_sentence_len=24)` (natural sentence boundaries only)

### Standalone Self-Test (`voice_agent_test.py --self-test`)

| Metric | Measured Value |
|---|---|
| TTS Cold Model Load | `7.450s` |
| TTS Single-Utterance Synthesis (`4.89s` audio) | `2.235s` (`RTF = 0.457`) |
| Peak GPU VRAM | `2197.1 MB` |
| Sample Rate | `24000 Hz` |
| Groq Whisper STT (`Test B`) | `2.801s` (cold client init) |

### 5-Turn End-to-End Benchmark (STT -> LLM Stream -> First Sentence TTS)

| Turn | STT (s) | LLM TTFT (s) | E2E First Audio (s) | Segments |
|---|---|---|---|---|
| Turn 1 | `0.637` | `0.427` | `2.282` | 2 |
| Turn 2 | `0.509` | `0.326` | `2.781` | 3 |
| Turn 3 | `0.631` | `0.440` | `2.467` | 5 |
| Turn 4 | `0.700` | `0.542` | `2.944` | 28 |
| Turn 5 | `0.540` | `0.408` | `4.209` | 1 |
| **Summary** | **`0.631s` p50 (`0.603s` mean)** | **`0.427s` p50 (`0.429s` mean)** | **`2.781s` p50 (`2.937s` mean)** | — |

---

## Optimization History (Historical Comparison)

| Stage | E2E Mean | E2E p50 | Notes |
|---|---|---|---|
| Initial Baseline (Historical) | `7.781s` | — | Subprocess reload & unstreamed synthesis |
| Phase 1 Refactor (Historical) | `5.954s` | `4.477s` | Persistent worker, cached `VoiceClonePrompt`, `LLMAdapter` |
| Phase 2 Experimental (Not Retained) | `2.735s` | `2.465s` | `num_step=24` + comma splitting (degraded Egyptian prosody) |
| **Final Production Config (32-step)** | **`2.937s`** | **`2.781s`** | **Restores full 32-step Egyptian Arabic quality while retaining ~62% latency reduction vs. baseline** |
