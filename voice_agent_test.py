r"""
Real-Time Egyptian Arabic Voice Agent Integration
=================================================
Modular Pipeline:
  Microphone -> LiveKit -> Silero VAD -> EgyptianWhisperSTT (Groq / local)
  -> Authoritative LiveKit ChatContext -> LangGraph + LangChain LLM
  -> ArabicEnglishSentenceTokenizer (StreamAdapter) -> Persistent VoiceTut GPU
  -> LiveKit Audio Output

Usage:
  1) Automated self-tests:
     ..\.venv\Scripts\python.exe voice_agent_test.py --self-test

  2) LiveKit Room Server Mode:
     ..\.venv\Scripts\python.exe voice_agent_test.py dev
"""

from __future__ import annotations

import asyncio
import json
import logging
import sys
import uuid
from typing import Optional

import soundfile as sf
from livekit import agents
from livekit.agents import Agent, AgentServer, AgentSession
from livekit.plugins import langchain, silero

from voice_agent.config import (
    AGENT_GREETING,
    FALSE_INTERRUPTION_TIMEOUT,
    MAX_ENDPOINTING_DELAY,
    MIN_ENDPOINTING_DELAY,
    MIN_INTERRUPTION_DURATION,
    TTS_SPEAKER,
    VOICETUT_DIR,
)
from voice_agent.conversation import SYSTEM_PROMPT, create_egyptian_graph
from voice_agent.stt_adapter import EgyptianWhisperSTT
from voice_agent.telemetry import TurnTracker, log_metrics, log_trace
from voice_agent.tts_adapter import create_streaming_voicetut_tts
from voice_agent.tts_worker import VoiceTutWorkerClient

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("egyptian-voice-agent")

server = AgentServer()
_SHARED_TTS_WORKER: Optional[VoiceTutWorkerClient] = None
_SHARED_STT: Optional[EgyptianWhisperSTT] = None


def _get_shared_components() -> tuple[VoiceTutWorkerClient, EgyptianWhisperSTT]:
    global _SHARED_TTS_WORKER, _SHARED_STT
    if _SHARED_TTS_WORKER is None:
        _SHARED_TTS_WORKER = VoiceTutWorkerClient(speaker=TTS_SPEAKER)
        _SHARED_TTS_WORKER.start_and_load()
    if _SHARED_STT is None:
        _SHARED_STT = EgyptianWhisperSTT()
    return _SHARED_TTS_WORKER, _SHARED_STT


@server.rtc_session()
async def entrypoint(ctx: agents.JobContext) -> None:
    worker, stt_engine = await asyncio.to_thread(_get_shared_components)
    graph = create_egyptian_graph()
    tracker = TurnTracker(session_id=ctx.room.name)
    _base_tts, streaming_tts = create_streaming_voicetut_tts(worker=worker, tracker=tracker)

    def _on_stt(text: str, latency: float) -> None:
        if not tracker.turn_id:
            tracker.start_turn(f"turn_{uuid.uuid4().hex[:8]}")
        tracker.mark("T_stt_done")
        log_metrics({
            "event": "stt_turn",
            "turn_id": tracker.turn_id,
            "provider": stt_engine._stt_provider,
            "stt_latency_s": latency,
            "transcript": text,
        })

    stt_engine.on_turn_transcribed = _on_stt

    session = AgentSession(
        vad=silero.VAD.load(),
        stt=stt_engine,
        llm=langchain.LLMAdapter(graph=graph, stream_mode="messages"),
        tts=streaming_tts,
        allow_interruptions=True,
        min_interruption_duration=MIN_INTERRUPTION_DURATION,
        false_interruption_timeout=FALSE_INTERRUPTION_TIMEOUT,
        resume_false_interruption=True,
        min_endpointing_delay=MIN_ENDPOINTING_DELAY,
        max_endpointing_delay=MAX_ENDPOINTING_DELAY,
        preemptive_generation=True,
    )

    @session.on("user_state_changed")
    def on_user_state(ev) -> None:
        if str(ev.new_state) == "speaking":
            tracker.start_turn(f"turn_{uuid.uuid4().hex[:8]}")
            log_trace({"event": "vad_speech_start", "turn_id": tracker.turn_id, "gen_id": tracker.generation_id})
        elif str(ev.new_state) == "listening":
            tracker.mark("T_vad_end")
            log_trace({"event": "vad_speech_end", "turn_id": tracker.turn_id, "gen_id": tracker.generation_id})

    @session.on("agent_state_changed")
    def on_agent_state(ev) -> None:
        log_trace({"event": "agent_state", "turn_id": tracker.turn_id, "old": str(ev.old_state), "new": str(ev.new_state)})

    @session.on("metrics_collected")
    def on_metrics(ev) -> None:
        m = ev.metrics
        if type(m).__name__ == "VADMetrics":
            return
        log_metrics({
            "event": "livekit_metrics",
            "turn_id": tracker.turn_id,
            "type": type(m).__name__,
            "ttft": getattr(m, "ttft", None),
            "duration": getattr(m, "duration", None),
        })

    await session.start(
        room=ctx.room,
        agent=Agent(instructions=SYSTEM_PROMPT),
    )

    if AGENT_GREETING:
        greeting = session.say("أهلاً بيك يا باشا! تحب نبدأ بإيه النهارده؟")
        await greeting.wait_for_playout()


def run_self_tests() -> None:
    print("\n=== Running Automated Integration Self-Tests ===")
    results = {}
    worker = VoiceTutWorkerClient(speaker=TTS_SPEAKER)
    out_dir = VOICETUT_DIR / "outputs"
    out_dir.mkdir(parents=True, exist_ok=True)

    try:
        test_a_text = "إزيك يا باشا، عامل إيه النهارده؟ أنا مساعد ذكي بتكلم باللهجة المصرية."
        test_a_wav = out_dir / "agent_test_a.wav"
        tts_res = worker.synthesize_to_wav(test_a_text, test_a_wav)
        audio_a, sr_a = sf.read(str(test_a_wav), dtype="float32")
        assert test_a_wav.exists() and test_a_wav.stat().st_size > 0 and len(audio_a) > 0
        results["test_a_tts"] = {
            "status": "PASS",
            "wav_path": str(test_a_wav),
            "bytes": test_a_wav.stat().st_size,
            "sample_rate": sr_a,
            "num_step": worker.num_step,
            "cold_load_time_s": tts_res.get("cold_load_time_s"),
            "tts_inference_s": tts_res.get("inference_time_s"),
            "audio_duration_s": tts_res.get("audio_duration_s"),
            "rtf": tts_res.get("rtf"),
            "peak_vram_mb": tts_res.get("peak_vram_mb"),
        }
        print("Test A (TTS):", json.dumps(results["test_a_tts"], ensure_ascii=False))

        stt_engine = EgyptianWhisperSTT()
        transcript_b, stt_lat_b = stt_engine.transcribe_array(audio_a, sr_a)
        assert len(transcript_b.strip()) > 0
        results["test_b_stt"] = {
            "status": "PASS",
            "provider": stt_engine._stt_provider,
            "stt_latency_s": stt_lat_b,
            "transcript": transcript_b,
        }
        print("Test B (STT):", json.dumps(results["test_b_stt"], ensure_ascii=False))

        graph = create_egyptian_graph()
        out_state = graph.invoke({"messages": [{"role": "user", "content": "إزيك يا معلم، ممكن تعرفني إنت بتعمل إيه؟"}]})
        reply_c = out_state["messages"][-1].content
        results["test_c_langgraph"] = {"status": "PASS", "reply": reply_c}
        print("Test C (LangGraph):", json.dumps(results["test_c_langgraph"], ensure_ascii=False))
        log_metrics({"event": "self_test_summary", "results": results})
    finally:
        worker.close()


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        run_self_tests()
    else:
        agents.cli.run_app(server)
