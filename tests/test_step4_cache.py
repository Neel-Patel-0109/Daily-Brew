"""
Purpose & Role: Offline tests for Step 4 (TF-IDF top-3 retrieval + version-aware JSON caching).
Verifies cache hits/misses, skipped retrieval & LLM on hits, SHA-256 KB invalidation,
UTC TTL expiry, prompt_version/model checks, dynamic-query bypass, error resilience,
and baseline compatibility using mocked LLM responses and controlled timestamps.
"""

from datetime import datetime, timedelta, timezone
import json
import os
import shutil
import sys
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import baseline
import cache
import config
import optimized


def test_top_3_retrieval_caps_at_three_entries():
    retriever = optimized.KBRetriever()
    entries, scores, _ = retriever.retrieve(
        "Daily Brew cold brew coffee beans instant coffee order", top_k=3, threshold=0.01
    )
    assert len(entries) == 3
    assert len(scores) == 3
    assert scores[0]["score"] >= scores[1]["score"] >= scores[2]["score"]


def test_cache_miss_then_hit_skips_retrieval_and_llm(tmp_path):
    cache_file = tmp_path / "cache.json"
    store = cache.VersionAwareCache(cache_path=str(cache_file), ttl_hours=24)
    retriever = optimized.KBRetriever()

    with patch("llm_client.call_llm", return_value=("Steep 1:8 for 12-16 hours.", 180, 30)) as mock_llm:
        with patch.object(retriever, "retrieve", wraps=retriever.retrieve) as spy_retrieve:
            # First request: cache miss -> calls retrieve and LLM
            first = optimized.answer(
                "How do I make cold brew at home?",
                retriever=retriever,
                cache_store=store,
            )
            assert first["cache_hit"] is False
            assert first["cache_status"] == "miss"
            assert first["input_tokens"] == 180
            assert spy_retrieve.call_count == 1
            assert mock_llm.call_count == 1

            # Repeated request with different casing & whitespace -> exact normalized hit
            second = optimized.answer(
                "  how   do I make COLD brew at home? ",
                retriever=retriever,
                cache_store=store,
            )
            assert second["cache_hit"] is True
            assert second["cache_status"] == "hit"
            assert second["answer"] == first["answer"]
            assert second["input_tokens"] == 0
            assert second["output_tokens"] == 0
            assert second["retrieval_latency_s"] == 0.0
            assert second["llm_latency_s"] == 0.0
            # Confirm neither retrieval nor LLM was invoked on the cache hit
            assert spy_retrieve.call_count == 1
            assert mock_llm.call_count == 1


def test_kb_modification_invalidates_old_cache(tmp_path):
    kb_dir = tmp_path / "kb"
    shutil.copytree("kb", kb_dir)
    kb_glob = str(kb_dir / "*.yaml")

    cache_file = tmp_path / "cache.json"
    store = cache.VersionAwareCache(cache_path=str(cache_file), ttl_hours=24)
    retriever_v1 = optimized.KBRetriever(kb_glob=kb_glob)

    with patch("llm_client.call_llm", return_value=("Old KB reply.", 150, 20)) as mock_llm:
        res1 = optimized.answer(
            "How do I make cold brew at home?",
            retriever=retriever_v1,
            cache_store=store,
        )
        assert res1["cache_hit"] is False
        assert mock_llm.call_count == 1

    # Modify kb-002.yaml and reload retriever -> SHA-256 fingerprint must change
    kb2_path = kb_dir / "kb-002.yaml"
    kb2_path.write_text(
        kb2_path.read_text(encoding="utf-8") + "\n# updated note\n",
        encoding="utf-8",
    )
    retriever_v2 = optimized.KBRetriever(kb_glob=kb_glob)
    assert retriever_v2.kb_hash != retriever_v1.kb_hash

    with patch("llm_client.call_llm", return_value=("New KB reply.", 155, 22)) as mock_llm:
        res2 = optimized.answer(
            "How do I make cold brew at home?",
            retriever=retriever_v2,
            cache_store=store,
        )
        assert res2["cache_hit"] is False
        assert res2["cache_status"] == "miss"
        assert res2["answer"] == "New KB reply."
        assert mock_llm.call_count == 1


def test_ttl_expiry_with_controlled_timestamps(tmp_path):
    cache_file = tmp_path / "cache.json"
    store = cache.VersionAwareCache(cache_path=str(cache_file), ttl_hours=24)
    retriever = optimized.KBRetriever()
    t0 = datetime(2026, 12, 13, 10, 0, 0, tzinfo=timezone.utc)

    with patch("llm_client.call_llm", return_value=("Valid for 24h.", 160, 20)) as mock_llm:
        optimized.answer(
            "Does Hazelnut Cold Brew have sugar?",
            retriever=retriever,
            cache_store=store,
            now=t0,
        )
        # 23h 59m later -> still valid hit
        res_valid = optimized.answer(
            "Does Hazelnut Cold Brew have sugar?",
            retriever=retriever,
            cache_store=store,
            now=t0 + timedelta(hours=23, minutes=59),
        )
        assert res_valid["cache_hit"] is True
        assert mock_llm.call_count == 1

        # 24h 01m later -> expired, must re-query LLM
        res_expired = optimized.answer(
            "Does Hazelnut Cold Brew have sugar?",
            retriever=retriever,
            cache_store=store,
            now=t0 + timedelta(hours=24, minutes=1),
        )
        assert res_expired["cache_hit"] is False
        assert mock_llm.call_count == 2


def test_prompt_version_and_model_changes_invalidate_cache(tmp_path):
    cache_file = tmp_path / "cache.json"
    store = cache.VersionAwareCache(cache_path=str(cache_file), ttl_hours=24)
    retriever = optimized.KBRetriever()

    with patch("llm_client.call_llm", return_value=("Reply v1.", 140, 18)) as mock_llm:
        r1 = optimized.answer(
            "Do you sell decaf coffee?",
            retriever=retriever,
            cache_store=store,
            prompt_version="v1",
            model=config.GROQ_MODEL,
        )
        assert r1["cache_hit"] is False
        assert mock_llm.call_count == 1

        # Changing prompt_version invalidates cache
        r2 = optimized.answer(
            "Do you sell decaf coffee?",
            retriever=retriever,
            cache_store=store,
            prompt_version="v2",
            model=config.GROQ_MODEL,
        )
        assert r2["cache_hit"] is False
        assert mock_llm.call_count == 2

        # Changing model invalidates cache
        r3 = optimized.answer(
            "Do you sell decaf coffee?",
            retriever=retriever,
            cache_store=store,
            prompt_version="v2",
            model="different/test-model",
        )
        assert r3["cache_hit"] is False
        assert mock_llm.call_count == 3


def test_different_questions_do_not_share_cache_entries(tmp_path):
    cache_file = tmp_path / "cache.json"
    store = cache.VersionAwareCache(cache_path=str(cache_file), ttl_hours=24)
    retriever = optimized.KBRetriever()

    with patch("llm_client.call_llm", side_effect=[("Answer A", 140, 15), ("Answer B", 145, 16)]) as mock_llm:
        r1 = optimized.answer(
            "Do you sell decaf coffee?",
            retriever=retriever,
            cache_store=store,
        )
        # Slightly different phrasing -> must NOT fuzzy-match cached entry
        r2 = optimized.answer(
            "Do you sell decaf?",
            retriever=retriever,
            cache_store=store,
        )
        assert r1["cache_hit"] is False
        assert r2["cache_hit"] is False
        assert r1["answer"] == "Answer A"
        assert r2["answer"] == "Answer B"
        assert mock_llm.call_count == 2


@pytest.mark.parametrize(
    "dynamic_query",
    [
        "Where is my order DB10231?",
        "My tracking link says delivered this morning, what should I do?",
        "Mera UPI payment fail ho gaya par account se paise kat gaye, kya karu?",
        "Is Hazelnut Cold Brew in stock right now?",
        "Any current offer valid today?",
    ],
)
def test_dynamic_questions_bypass_cache(tmp_path, dynamic_query):
    cache_file = tmp_path / "cache.json"
    store = cache.VersionAwareCache(cache_path=str(cache_file), ttl_hours=24)
    retriever = optimized.KBRetriever()

    with patch("llm_client.call_llm", return_value=("Dynamic reply.", 170, 25)) as mock_llm:
        first = optimized.answer(dynamic_query, retriever=retriever, cache_store=store)
        second = optimized.answer(dynamic_query, retriever=retriever, cache_store=store)

        assert first["cache_hit"] is False
        assert first["cache_status"] == "bypass_dynamic"
        assert second["cache_hit"] is False
        assert second["cache_status"] == "bypass_dynamic"
        assert mock_llm.call_count == 2
        assert not cache_file.exists()


def test_failed_and_empty_llm_responses_are_not_cached(tmp_path):
    cache_file = tmp_path / "cache.json"
    store = cache.VersionAwareCache(cache_path=str(cache_file), ttl_hours=24)
    retriever = optimized.KBRetriever()

    with patch("llm_client.call_llm", side_effect=RuntimeError("Groq timeout")):
        with pytest.raises(RuntimeError, match="Groq timeout"):
            optimized.answer(
                "How do I make cold brew at home?",
                retriever=retriever,
                cache_store=store,
            )

    with patch("llm_client.call_llm", return_value=("   ", 120, 0)):
        with pytest.raises(RuntimeError, match="empty response"):
            optimized.answer(
                "How do I make cold brew at home?",
                retriever=retriever,
                cache_store=store,
            )

    # Cache must still be empty
    assert store.get(
        "How do I make cold brew at home?",
        kb_hash=retriever.kb_hash,
    ) is None


def test_missing_corrupted_json_and_write_failures_are_handled_safely(tmp_path):
    # 1. Corrupted JSON file falls back cleanly
    bad_file = tmp_path / "corrupt.json"
    bad_file.write_text("{not valid json!!", encoding="utf-8")
    store = cache.VersionAwareCache(cache_path=str(bad_file), ttl_hours=24)
    retriever = optimized.KBRetriever()

    with patch("llm_client.call_llm", return_value=("Recovered answer.", 150, 20)):
        res = optimized.answer(
            "How do I make cold brew at home?",
            retriever=retriever,
            cache_store=store,
        )
        assert res["answer"] == "Recovered answer."
        assert res["cache_hit"] is False

    # Valid JSON should now exist
    loaded = json.loads(bad_file.read_text(encoding="utf-8"))
    assert "entries" in loaded

    # 2. File write error (OSError) does not crash answer()
    ro_store = cache.VersionAwareCache(cache_path=str(tmp_path / "ro.json"), ttl_hours=24)
    with patch("builtins.open", side_effect=OSError("Permission denied")):
        saved = ro_store.set(
            "How do I make cold brew at home?",
            answer="Valid text.",
            kb_hash=retriever.kb_hash,
        )
        assert saved is False


def test_baseline_remains_intact():
    with patch("llm_client.call_llm", return_value=("Baseline answer.", 3900, 50)) as mock_llm:
        res = baseline.answer("How do I make cold brew at home?")
        assert res["answer"] == "Baseline answer."
        assert res["input_tokens"] == 3900
        assert res["output_tokens"] == 50
        assert mock_llm.call_count == 1
