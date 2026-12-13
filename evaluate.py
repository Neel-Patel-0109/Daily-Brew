"""
Purpose & Role: Fair evaluation runner for Daily Brew (Part B, Step 5).
Runs the exact same 15 questions from eval/questions.txt through both baseline.py
and optimized.py (starting from an empty cache), collects actual Groq API token
usage and latency, and saves complete per-question raw records to eval/results.json
(plus results_baseline.json and results_optimized.json).
"""

import argparse
from datetime import datetime, timezone
import json
import os
import re
import time
from typing import Any, Dict, List

import baseline
import cache
import config
import optimized


# Verified official Groq pricing for openai/gpt-oss-120b (checked 2026-12-13)
INPUT_PRICE_PER_M_USD = 0.33
OUTPUT_PRICE_PER_M_USD = 0.71
USD_TO_INR_RATE = 92.50  # Mid-market reference rate (Dec 12-13, 2026)


def _load_questions(path: str = config.EVAL_QUESTIONS_PATH) -> List[str]:
    if not os.path.exists(path):
        raise FileNotFoundError(f"Evaluation questions file not found: {path}")
    with open(path, "r", encoding="utf-8") as fh:
        questions = [line.strip() for line in fh if line.strip()]
    if len(questions) != 15:
        raise ValueError(f"Expected exactly 15 questions in {path}, found {len(questions)}.")
    return questions


def _clear_cache_file(cache_path: str = config.CACHE_PATH) -> None:
    """Ensure the official improved evaluation starts with a completely empty cache."""
    if os.path.exists(cache_path):
        os.remove(cache_path)


def _run_with_rate_limit_retry(fn, question: str, max_retries: int = 4) -> Dict[str, Any]:
    """
    Execute answer(question) with bounded retry ONLY on transient Groq 429 rate limits.
    Every retry runs the full answer() call cleanly so per-question latency remains accurate.
    """
    last_exc: Exception | None = None
    for attempt in range(max_retries + 1):
        try:
            return fn(question)
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
            msg = str(exc)
            low = msg.lower()
            if ("rate limit" in low or "429" in low) and attempt < max_retries:
                match = re.search(r"try again in\s+([0-9]+(?:\.[0-9]+)?)s", low)
                wait_s = float(match.group(1)) + 1.5 if match else 20.0 * (attempt + 1)
                print(
                    f"  [rate-limit] waiting {wait_s:.1f}s before retry {attempt + 1}...",
                    flush=True,
                )
                time.sleep(wait_s)
                continue
            raise
    assert last_exc is not None
    raise last_exc


def run_official_comparison(
    inter_request_sleep_s: float = 3.0,
    output_path: str = "eval/results.json",
) -> Dict[str, Any]:
    """Run all 15 questions through baseline.py and cold-cache optimized.py."""
    questions = _load_questions()

    # Reset singleton retriever/cache so cold cache and startup KB hash are clean
    _clear_cache_file(config.CACHE_PATH)
    optimized._DEFAULT_RETRIEVER = None
    optimized._DEFAULT_CACHE = None

    baseline_records: List[Dict[str, Any]] = []
    baseline_raw_list: List[Dict[str, Any]] = []

    print(f"Running Baseline ({config.GROQ_MODEL}) on {len(questions)} questions...", flush=True)
    for idx, q in enumerate(questions, start=1):
        qid = f"Q{idx:02d}"
        try:
            res = _run_with_rate_limit_retry(baseline.answer, q)
            baseline_raw_list.append(res)
            baseline_records.append(
                {
                    "question_id": qid,
                    "question": q,
                    "version": "Baseline",
                    "model": config.GROQ_MODEL,
                    "input_tokens": res["input_tokens"],
                    "output_tokens": res["output_tokens"],
                    "latency_s": res["latency_s"],
                    "success": True,
                    "error": None,
                    "answer": res["answer"],
                }
            )
            print(
                f"  [Baseline {qid}] in={res['input_tokens']} out={res['output_tokens']} lat={res['latency_s']}s",
                flush=True,
            )
        except Exception as exc:  # noqa: BLE001
            baseline_records.append(
                {
                    "question_id": qid,
                    "question": q,
                    "version": "Baseline",
                    "model": config.GROQ_MODEL,
                    "input_tokens": None,
                    "output_tokens": None,
                    "latency_s": None,
                    "success": False,
                    "error": str(exc),
                    "answer": None,
                }
            )
            print(f"  [Baseline {qid}] FAILED: {exc}", flush=True)

        if idx < len(questions) and inter_request_sleep_s > 0:
            time.sleep(inter_request_sleep_s)

    with open(config.BASELINE_RESULTS_PATH, "w", encoding="utf-8") as fh:
        json.dump(baseline_raw_list, fh, indent=2, ensure_ascii=False)

    # Confirm empty cache right before Improved run
    _clear_cache_file(config.CACHE_PATH)
    retriever = optimized.KBRetriever()
    cold_cache = cache.VersionAwareCache(cache_path=config.CACHE_PATH, ttl_hours=config.CACHE_TTL_HOURS)

    improved_records: List[Dict[str, Any]] = []
    improved_raw_list: List[Dict[str, Any]] = []

    print(f"\nRunning Improved ({config.GROQ_MODEL}, cold cache) on {len(questions)} questions...", flush=True)
    for idx, q in enumerate(questions, start=1):
        qid = f"Q{idx:02d}"
        try:
            res = _run_with_rate_limit_retry(
                lambda query: optimized.answer(
                    query,
                    retriever=retriever,
                    cache_store=cold_cache,
                    use_cache=True,
                ),
                q,
            )
            improved_raw_list.append(res)
            improved_records.append(
                {
                    "question_id": qid,
                    "question": q,
                    "version": "Improved",
                    "model": config.GROQ_MODEL,
                    "input_tokens": res["input_tokens"],
                    "output_tokens": res["output_tokens"],
                    "latency_s": res["latency_s"],
                    "retrieval_latency_s": res["retrieval_latency_s"],
                    "llm_latency_s": res["llm_latency_s"],
                    "retrieved_ids": res["retrieved_ids"],
                    "similarity_scores": res["similarity_scores"],
                    "num_retrieved": res["num_retrieved"],
                    "cache_hit": res["cache_hit"],
                    "cache_status": res["cache_status"],
                    "success": True,
                    "error": None,
                    "answer": res["answer"],
                }
            )
            print(
                f"  [Improved {qid}] in={res['input_tokens']} out={res['output_tokens']} "
                f"lat={res['latency_s']}s retrieved={res['retrieved_ids']} cache={res['cache_status']}",
                flush=True,
            )
        except Exception as exc:  # noqa: BLE001
            improved_records.append(
                {
                    "question_id": qid,
                    "question": q,
                    "version": "Improved",
                    "model": config.GROQ_MODEL,
                    "input_tokens": None,
                    "output_tokens": None,
                    "latency_s": None,
                    "retrieval_latency_s": None,
                    "llm_latency_s": None,
                    "retrieved_ids": [],
                    "similarity_scores": [],
                    "num_retrieved": 0,
                    "cache_hit": False,
                    "cache_status": "error",
                    "success": False,
                    "error": str(exc),
                    "answer": None,
                }
            )
            print(f"  [Improved {qid}] FAILED: {exc}", flush=True)

        if idx < len(questions) and inter_request_sleep_s > 0:
            time.sleep(inter_request_sleep_s)

    with open(config.OPTIMIZED_RESULTS_PATH, "w", encoding="utf-8") as fh:
        json.dump(improved_raw_list, fh, indent=2, ensure_ascii=False)

    payload = {
        "metadata": {
            "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
            "model": config.GROQ_MODEL,
            "temperature": config.TEMPERATURE,
            "max_tokens": config.MAX_TOKENS,
            "top_k": config.TOP_K,
            "similarity_threshold": config.SIMILARITY_THRESHOLD,
            "prompt_version": config.PROMPT_VERSION,
            "kb_hash": retriever.kb_hash,
            "pricing": {
                "input_usd_per_1m": INPUT_PRICE_PER_M_USD,
                "output_usd_per_1m": OUTPUT_PRICE_PER_M_USD,
                "usd_to_inr": USD_TO_INR_RATE,
                "pricing_source": "https://groq.com/pricing (checked 2026-12-13)",
                "fx_source": "Mid-market USD/INR reference (Dec 12-13, 2026)",
            },
            "timing_boundary_note": (
                "Baseline latency_s measures Groq call_llm duration after load_kb(); "
                "Improved latency_s measures end-to-end answer() duration (cache check + "
                "TF-IDF retrieval + Groq call_llm + cache save) with pre-loaded retriever."
            ),
        },
        "baseline": baseline_records,
        "improved": improved_records,
    }

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)

    print(f"\nSaved official raw comparison to {output_path}")
    return payload


def run_cache_experiment(
    output_path: str = "eval/cache_experiment_results.json",
) -> Dict[str, Any]:
    """
    Separate caching demonstration (not mixed into main 15-question comparison):
    1. Cold miss -> Warm hit (skips LLM)
    2. Dynamic question bypass (never cached)
    3. KB modification invalidates stale cache entry
    """
    import shutil
    import tempfile

    exp_cache_path = "cache/experiment_cache.json"
    _clear_cache_file(exp_cache_path)

    retriever = optimized.KBRetriever()
    exp_cache = cache.VersionAwareCache(cache_path=exp_cache_path, ttl_hours=config.CACHE_TTL_HOURS)

    static_q = "How do I make cold brew at home using coarse-ground coffee?"
    dynamic_q = "My tracking link says delivered this morning, but I haven't received my coffee parcel—what should I do?"

    miss_res = optimized.answer(static_q, retriever=retriever, cache_store=exp_cache, use_cache=True)
    hit_res = optimized.answer(static_q, retriever=retriever, cache_store=exp_cache, use_cache=True)

    dyn_1 = optimized.answer(dynamic_q, retriever=retriever, cache_store=exp_cache, use_cache=True)
    dyn_2 = optimized.answer(dynamic_q, retriever=retriever, cache_store=exp_cache, use_cache=True)

    # KB invalidation check on an isolated temporary KB copy
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_kb = os.path.join(tmpdir, "kb")
        shutil.copytree("kb", tmp_kb)
        tmp_glob = os.path.join(tmp_kb, "*.yaml")
        tmp_cache_file = os.path.join(tmpdir, "tmp_cache.json")

        ret_v1 = optimized.KBRetriever(kb_glob=tmp_glob)
        store_tmp = cache.VersionAwareCache(cache_path=tmp_cache_file, ttl_hours=24)
        inv_miss_1 = optimized.answer(static_q, retriever=ret_v1, cache_store=store_tmp, use_cache=True)
        inv_hit = optimized.answer(static_q, retriever=ret_v1, cache_store=store_tmp, use_cache=True)

        kb2_file = os.path.join(tmp_kb, "kb-002.yaml")
        with open(kb2_file, "a", encoding="utf-8") as fh:
            fh.write("\n# minor edit to verify SHA-256 invalidation\n")

        ret_v2 = optimized.KBRetriever(kb_glob=tmp_glob)
        inv_after_edit = optimized.answer(static_q, retriever=ret_v2, cache_store=store_tmp, use_cache=True)

    experiment = {
        "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
        "model": config.GROQ_MODEL,
        "static_question": static_q,
        "first_call_miss": {
            "cache_hit": miss_res["cache_hit"],
            "cache_status": miss_res["cache_status"],
            "input_tokens": miss_res["input_tokens"],
            "output_tokens": miss_res["output_tokens"],
            "latency_s": miss_res["latency_s"],
            "llm_latency_s": miss_res["llm_latency_s"],
        },
        "second_call_hit": {
            "cache_hit": hit_res["cache_hit"],
            "cache_status": hit_res["cache_status"],
            "input_tokens": hit_res["input_tokens"],
            "output_tokens": hit_res["output_tokens"],
            "latency_s": hit_res["latency_s"],
            "llm_latency_s": hit_res["llm_latency_s"],
        },
        "dynamic_bypass_question": dynamic_q,
        "dynamic_call_1": {
            "cache_hit": dyn_1["cache_hit"],
            "cache_status": dyn_1["cache_status"],
            "input_tokens": dyn_1["input_tokens"],
            "output_tokens": dyn_1["output_tokens"],
            "latency_s": dyn_1["latency_s"],
        },
        "dynamic_call_2": {
            "cache_hit": dyn_2["cache_hit"],
            "cache_status": dyn_2["cache_status"],
            "input_tokens": dyn_2["input_tokens"],
            "output_tokens": dyn_2["output_tokens"],
            "latency_s": dyn_2["latency_s"],
        },
        "kb_invalidation_check": {
            "kb_hash_before": ret_v1.kb_hash,
            "kb_hash_after": ret_v2.kb_hash,
            "before_edit_second_call_hit": inv_hit["cache_hit"],
            "after_edit_call_hit": inv_after_edit["cache_hit"],
            "after_edit_call_status": inv_after_edit["cache_status"],
            "after_edit_input_tokens": inv_after_edit["input_tokens"],
        },
    }

    with open(output_path, "w", encoding="utf-8") as fh:
        json.dump(experiment, fh, indent=2, ensure_ascii=False)
    print(f"Saved separate cache experiment to {output_path}")
    return experiment


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Step 5 Daily Brew evaluation.")
    parser.add_argument("--sleep", type=float, default=3.0, help="Seconds between API calls.")
    parser.add_argument(
        "--cache-experiment-only",
        action="store_true",
        help="Run only the separate cache experiment.",
    )
    args = parser.parse_args()

    if args.cache_experiment_only:
        run_cache_experiment()
    else:
        run_official_comparison(inter_request_sleep_s=args.sleep)
        run_cache_experiment()
