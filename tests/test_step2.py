"""
Purpose & Role: Offline unit and safety tests for baseline.py and optimized.py retrieval
and API error handling (Part B, Step 2). Uses mocked LLM responses to avoid API cost.
"""

import os
import sys
from unittest.mock import patch
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import baseline
import config
import llm_client
import optimized


def test_baseline_load_kb_loads_all_17_entries():
    kb_text = baseline.load_kb()
    for i in range(1, 18):
        assert f"id: kb-{i:03d}" in kb_text
    assert "KB_ASSUMPTIONS" not in kb_text
    assert "KB_COVERAGE" not in kb_text


def test_baseline_load_kb_missing_dir(tmp_path):
    with pytest.raises(FileNotFoundError):
        baseline.load_kb(str(tmp_path / "*.yaml"))


def test_optimized_retriever_handles_empty_query():
    retriever = optimized.KBRetriever()
    with pytest.raises(ValueError):
        retriever.retrieve("   ")


def test_optimized_retriever_empty_kb_raises(tmp_path):
    empty_file = tmp_path / "empty.yaml"
    empty_file.write_text("", encoding="utf-8")
    with pytest.raises(ValueError):
        optimized.load_kb_entries(str(tmp_path / "*.yaml"))


def test_optimized_retriever_respects_threshold_and_top_k():
    retriever = optimized.KBRetriever()
    entries, scores, latency = retriever.retrieve(
        "How do I make cold brew at home?", top_k=2, threshold=0.08
    )
    assert 1 <= len(entries) <= 2
    assert entries[0].id == "kb-002"
    assert all(s["score"] >= 0.08 for s in scores)
    assert latency >= 0.0


def test_optimized_retriever_filters_off_topic_query():
    retriever = optimized.KBRetriever()
    entries, scores, _ = retriever.retrieve("Who won the IPL?", top_k=3, threshold=0.08)
    assert entries == []
    assert scores == []


def test_optimized_retriever_finds_medical_entry():
    retriever = optimized.KBRetriever()
    entries, _, _ = retriever.retrieve(
        "Is it okay to drink coffee during pregnancy?", top_k=3, threshold=0.08
    )
    assert any(e.id == "kb-003" for e in entries)


def test_baseline_and_optimized_answer_schemas_with_mocked_llm():
    with patch("llm_client.call_llm", return_value=("Test reply.", 500, 20)):
        base_res = baseline.answer("How do I make cold brew at home?")
        assert set(base_res.keys()) == {
            "question",
            "answer",
            "input_tokens",
            "output_tokens",
            "latency_s",
        }
        assert base_res["input_tokens"] == 500
        assert base_res["output_tokens"] == 20

    with patch("llm_client.call_llm", return_value=("Steep 1:8 for 12-16h.", 120, 15)):
        opt_res = optimized.answer(
            "How do I make cold brew at home?", use_cache=False
        )
        assert set(opt_res.keys()) == {
            "question",
            "answer",
            "input_tokens",
            "output_tokens",
            "retrieved_ids",
            "similarity_scores",
            "num_retrieved",
            "retrieval_latency_s",
            "llm_latency_s",
            "latency_s",
            "cache_hit",
            "cache_status",
        }
        assert "kb-002" in opt_res["retrieved_ids"]
        assert opt_res["num_retrieved"] >= 1
        assert opt_res["cache_hit"] is False


def test_missing_groq_api_key_raises_clear_error(monkeypatch):
    monkeypatch.setenv(config.GROQ_API_KEY_ENV, "your_api_key_here")
    with patch("llm_client.load_dotenv"):
        with pytest.raises(RuntimeError, match="Missing GROQ_API_KEY"):
            llm_client.get_groq_api_key()
