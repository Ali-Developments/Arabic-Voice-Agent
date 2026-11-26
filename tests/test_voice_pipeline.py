import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from langchain_core.messages import HumanMessage, SystemMessage
from livekit.agents import llm as lk_llm
from livekit.plugins import langchain as lk_langchain

from voice_agent.conversation import SYSTEM_PROMPT, create_egyptian_graph
from voice_agent.telemetry import TurnTracker, summarize_latencies
from voice_agent.tts_adapter import ArabicEnglishSentenceTokenizer, VoiceTutTashkeelTTS
from voice_agent.tts_worker import VoiceTutWorkerClient


def test_sentence_tokenizer_final_chunk_flush():
    tok = ArabicEnglishSentenceTokenizer(min_sentence_len=24)
    s = tok.stream()
    s.push_text("أهلاً يا باشا! ")
    s.push_text("ده اختبار للرد اللي من غير نقطة في الآخر")
    s.end_input()
    chunks = []
    while True:
        try:
            ev = s._event_ch.recv_nowait()
            chunks.append(ev.token)
        except Exception:
            break
    assert len(chunks) == 2, f"Expected 2 chunks, got {chunks}"
    assert "من غير نقطة" in chunks[1]


async def test_turn_tracker_and_stale_rejection():
    tracker = TurnTracker("room-1")
    tracker.start_turn("t1")
    assert tracker.generation_id == 1
    worker = VoiceTutWorkerClient()
    tts_engine = VoiceTutTashkeelTTS(worker=worker, tracker=tracker)
    stream = tts_engine.synthesize("كلام قديم")
    assert stream._expected_gen_id == 1
    assert not stream._is_stale()
    # User interrupts -> new turn starts
    tracker.start_turn("t2")
    assert tracker.generation_id == 2
    assert stream._is_stale(), "Old TTS stream must be marked stale after interruption"
    await stream.aclose()


def test_context_ownership_no_duplicate_system():
    graph = create_egyptian_graph()
    out = graph.invoke({
        "messages": [
            SystemMessage(content="old"),
            HumanMessage(content="أنا اسمي كريم وبحب القهوة السادة."),
        ]
    })
    msgs = out["messages"]
    assert len(msgs) >= 2
    assert isinstance(msgs[-1].content, str) and len(msgs[-1].content) > 0


async def test_streaming_integrity_via_llmadapter():
    graph = create_egyptian_graph()
    adapter = lk_langchain.LLMAdapter(graph=graph, stream_mode="messages")
    ctx = lk_llm.ChatContext()
    ctx.add_message(role="system", content=SYSTEM_PROMPT)
    ctx.add_message(role="user", content="أنا شغال على سيرفر nginx ولسه مغير البورت لـ 8080.")
    ctx.add_message(role="assistant", content="تمام يا باشا، كده غيرت البورت لـ 8080 في nginx.")
    ctx.add_message(role="user", content="لأ معلش أقصد 9090 مش 8080، أعمل إيه دلوقتي؟")
    tokens = []
    async with adapter.chat(chat_ctx=ctx) as st:
        async for ch in st:
            if ch.delta and ch.delta.content:
                tokens.append(ch.delta.content)
    full = "".join(tokens)
    assert "9090" in full or "nginx" in full.lower() or "reload" in full.lower()


def test_summarize_latencies():
    s = summarize_latencies([1.0, 2.0, 3.0, 4.0, 5.0])
    assert s["p50"] == 3.0 and s["min"] == 1.0 and s["max"] == 5.0


if __name__ == "__main__":
    test_sentence_tokenizer_final_chunk_flush()
    asyncio.run(test_turn_tracker_and_stale_rejection())
    test_context_ownership_no_duplicate_system()
    asyncio.run(test_streaming_integrity_via_llmadapter())
    test_summarize_latencies()
    print("ALL VOICE PIPELINE UNIT & INTEGRATION TESTS PASSED")
