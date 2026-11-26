import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from voice_agent import config
from voice_agent.conversation import SYSTEM_PROMPT
from voice_agent.telemetry import TurnTracker, summarize_latencies
from voice_agent.tts_adapter import ArabicEnglishSentenceTokenizer, clean_speakable_text


def test_paths_are_project_relative():
    assert config.LAB_ROOT.name == "Arabic-Voice-Agent"
    assert str(config.VOICETUT_DIR).startswith(str(config.LAB_ROOT))
    assert str(config.VOICETUT_SCRIPT).endswith("inference.py")


def test_default_quality_first_settings():
    assert config.TTS_SPEAKER == "Abdelrahman"
    assert config.TTS_NUM_STEPS == 32
    assert config.LLM_MODEL == "openai/gpt-oss-20b"
    assert config.LLM_REASONING_EFFORT == "low"
    assert config.MIN_ENDPOINTING_DELAY == 0.85
    assert "Egyptian Arabic" in SYSTEM_PROMPT


def test_sentence_tokenizer_natural_boundaries():
    tok = ArabicEnglishSentenceTokenizer(min_sentence_len=24)
    st = tok.stream()
    # Must NOT split on Arabic comma
    st.push_text("تمام يا باشا، الجو النهاردة حلو أوي، ")
    st.push_text("وده كلام مكمل من غير نقطة في الآخر")
    st.end_input()
    out = []
    while True:
        try:
            out.append(st._event_ch.recv_nowait().token)
        except Exception:
            break
    assert len(out) == 1, f"Should keep natural clause intact without comma split, got {out}"


def test_clean_speakable_text_preserves_tashkeel():
    raw = "**أَهْلاً** يا باشا! `docker` شغال تمام."
    cleaned = clean_speakable_text(raw)
    assert "أَهْلاً" in cleaned
    assert "*" not in cleaned and "`" not in cleaned


def test_telemetry_summary():
    res = summarize_latencies([1.0, 2.0, 3.0, 4.0, 5.0])
    assert res["p50"] == 3.0 and res["mean"] == 3.0


def test_turn_tracker_generation_id():
    t = TurnTracker("test-room")
    t.start_turn("t1")
    g1 = t.generation_id
    t.start_turn("t2")
    assert t.generation_id == g1 + 1


if __name__ == "__main__":
    test_paths_are_project_relative()
    test_default_quality_first_settings()
    test_sentence_tokenizer_natural_boundaries()
    test_clean_speakable_text_preserves_tashkeel()
    test_telemetry_summary()
    test_turn_tracker_generation_id()
    print("ALL STANDALONE CONFIGURATION & UNIT TESTS PASSED")

