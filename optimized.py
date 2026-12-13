"""
Purpose & Role: Retrieval-augmented and version-aware cached Brew Buddy (Part B, Steps 2 & 4).
Reuses the shared Groq client and KB YAML files, adds TF-IDF + cosine similarity
retrieval (top-K entries) and local JSON caching guarded by KB SHA-256 hash, TTL,
prompt version, model identifier, and dynamic-question bypass.
"""

import argparse
from dataclasses import dataclass
from datetime import datetime
import glob
import hashlib
import json
import os
import time
from typing import Any, Dict, List, Optional, Tuple

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import yaml

import cache
import config
import llm_client


SYSTEM_PROMPT = """You are Brew Buddy, the friendly assistant for Daily Brew coffee.
Answer ONLY using the retrieved knowledge base entries below. If the answer is not in them, say you are not sure and offer to connect the customer to the support team.
Never give medical advice.

KNOWLEDGE BASE:
{kb}
"""


@dataclass(frozen=True)
class KBEntry:
    """Single parsed knowledge-base document."""

    id: str
    topic: str
    title: str
    text: str
    searchable_text: str


def _build_searchable_text(data: Dict[str, Any]) -> str:
    """Combine meaningful customer-facing fields for TF-IDF (excluding ID metadata)."""
    topic = str(data.get("topic", "")).replace("-", " ").strip()
    title = str(data.get("title", "")).strip()
    text = str(data.get("text", "")).strip()

    keywords = data.get("keywords") or []
    if isinstance(keywords, list):
        keywords_str = " ".join(str(k).strip() for k in keywords if str(k).strip())
    else:
        keywords_str = str(keywords).strip()

    examples = data.get("example_questions") or []
    if isinstance(examples, list):
        examples_str = " ".join(str(q).strip() for q in examples if str(q).strip())
    else:
        examples_str = str(examples).strip()

    parts = [p for p in (title, topic, text, keywords_str, examples_str) if p]
    return " ".join(parts)


def load_kb_entries(kb_glob: str = config.KB_GLOB) -> List[KBEntry]:
    """Load and parse all non-empty YAML knowledge-base entries deterministically."""
    paths = sorted(glob.glob(kb_glob))
    if not paths:
        raise FileNotFoundError(
            f"No knowledge base files found matching '{kb_glob}'."
        )

    entries: List[KBEntry] = []
    for path in paths:
        with open(path, "r", encoding="utf-8") as fh:
            raw = fh.read().strip()
        if not raw:
            continue

        data = yaml.safe_load(raw)
        if not isinstance(data, dict):
            continue

        kb_id = str(data.get("id", "")).strip()
        topic = str(data.get("topic", "")).strip()
        title = str(data.get("title", "")).strip()
        text = str(data.get("text", "")).strip()
        if not kb_id or not text:
            continue

        searchable = _build_searchable_text(data)
        if not searchable:
            continue

        entries.append(
            KBEntry(
                id=kb_id,
                topic=topic,
                title=title,
                text=text,
                searchable_text=searchable,
            )
        )

    if not entries:
        raise ValueError(f"No valid knowledge base entries loaded from '{kb_glob}'.")

    return entries


def _hash_entries(entries: List[KBEntry]) -> str:
    """Fallback deterministic SHA-256 hash when custom in-memory KBEntry objects are passed."""
    hasher = hashlib.sha256()
    for entry in entries:
        payload = f"{entry.id}|{entry.topic}|{entry.title}|{entry.text}"
        hasher.update(payload.encode("utf-8"))
        hasher.update(b"\x00")
    return hasher.hexdigest()


class KBRetriever:
    """TF-IDF + cosine similarity retriever over Daily Brew KB entries."""

    def __init__(
        self,
        entries: Optional[List[KBEntry]] = None,
        kb_glob: str = config.KB_GLOB,
        kb_hash: Optional[str] = None,
    ) -> None:
        if entries is None:
            self.entries = load_kb_entries(kb_glob=kb_glob)
            # Compute KB fingerprint once at startup/reload rather than per question
            self.kb_hash = kb_hash or cache.compute_kb_hash(kb_glob=kb_glob)
        else:
            self.entries = entries
            self.kb_hash = kb_hash or _hash_entries(self.entries)

        if not self.entries:
            raise ValueError("Cannot initialize KBRetriever with zero KB entries.")

        self.vectorizer = TfidfVectorizer(
            lowercase=True,
            stop_words="english",
            ngram_range=(1, 2),
            sublinear_tf=True,
        )
        corpus = [entry.searchable_text for entry in self.entries]
        self.kb_matrix = self.vectorizer.fit_transform(corpus)

    def retrieve(
        self,
        question: str,
        top_k: int = config.TOP_K,
        threshold: float = config.SIMILARITY_THRESHOLD,
    ) -> Tuple[List[KBEntry], List[Dict[str, Any]], float]:
        """Return (retrieved_entries, score_records, retrieval_latency_s)."""
        if not isinstance(question, str) or not question.strip():
            raise ValueError("Question must be a non-empty string.")
        if top_k <= 0:
            return [], [], 0.0

        start = time.perf_counter()
        query_vec = self.vectorizer.transform([question.strip()])
        scores = cosine_similarity(query_vec, self.kb_matrix).flatten()

        ranked_indices = scores.argsort()[::-1]
        selected_entries: List[KBEntry] = []
        selected_scores: List[Dict[str, Any]] = []

        for idx in ranked_indices:
            score = float(scores[idx])
            if score < threshold:
                break
            entry = self.entries[idx]
            selected_entries.append(entry)
            selected_scores.append({"id": entry.id, "score": round(score, 4)})
            if len(selected_entries) >= top_k:
                break

        retrieval_latency_s = round(time.perf_counter() - start, 4)
        return selected_entries, selected_scores, retrieval_latency_s


def format_retrieved_context(entries: List[KBEntry]) -> str:
    """Format only the retrieved KB entries cleanly for the LLM prompt."""
    if not entries:
        return "No relevant knowledge base entries were found for this question."

    blocks: List[str] = []
    for entry in entries:
        header = f"- id: {entry.id} | topic: {entry.topic}"
        if entry.title:
            header += f" | title: {entry.title}"
        blocks.append(f"{header}\n  text: {entry.text}")
    return "\n\n".join(blocks)


_DEFAULT_RETRIEVER: Optional[KBRetriever] = None
_DEFAULT_CACHE: Optional[cache.VersionAwareCache] = None


def _get_retriever() -> KBRetriever:
    global _DEFAULT_RETRIEVER
    if _DEFAULT_RETRIEVER is None:
        _DEFAULT_RETRIEVER = KBRetriever()
    return _DEFAULT_RETRIEVER


def _get_cache() -> cache.VersionAwareCache:
    global _DEFAULT_CACHE
    if _DEFAULT_CACHE is None:
        _DEFAULT_CACHE = cache.VersionAwareCache()
    return _DEFAULT_CACHE


def call_llm(system: str, user: str) -> Tuple[str, int, int]:
    """Reuse the same Groq LLM integration and parameters as baseline.py."""
    return llm_client.call_llm(system=system, user=user)


def answer(
    question: str,
    top_k: int = config.TOP_K,
    threshold: float = config.SIMILARITY_THRESHOLD,
    retriever: Optional[KBRetriever] = None,
    cache_store: Optional[cache.VersionAwareCache] = None,
    use_cache: bool = True,
    prompt_version: str = config.PROMPT_VERSION,
    model: str = config.GROQ_MODEL,
    now: Optional[datetime] = None,
) -> Dict[str, Any]:
    """
    Run version-aware cached + retrieval-augmented Brew Buddy for a single question.
    Flow: Normalize -> Cache validation -> (Hit: return) | (Miss: Retrieve -> LLM -> Save).
    """
    if not isinstance(question, str) or not question.strip():
        raise ValueError("Question must be a non-empty string.")

    clean_question = question.strip()
    active_retriever = retriever or _get_retriever()
    total_start = time.perf_counter()

    dynamic_bypass = cache.is_dynamic_question(clean_question)
    active_cache: Optional[cache.VersionAwareCache] = None

    if use_cache and not dynamic_bypass:
        active_cache = cache_store or _get_cache()
        cached_entry = active_cache.get(
            clean_question,
            kb_hash=active_retriever.kb_hash,
            prompt_version=prompt_version,
            model=model,
            now=now,
        )
        if cached_entry is not None:
            total_latency_s = round(time.perf_counter() - total_start, 4)
            return {
                "question": clean_question,
                "answer": cached_entry["answer"],
                "input_tokens": 0,
                "output_tokens": 0,
                "retrieved_ids": cached_entry.get("retrieved_ids", []),
                "similarity_scores": cached_entry.get("similarity_scores", []),
                "num_retrieved": cached_entry.get("num_retrieved", 0),
                "retrieval_latency_s": 0.0,
                "llm_latency_s": 0.0,
                "latency_s": total_latency_s,
                "cache_hit": True,
                "cache_status": "hit",
            }

    # Cache miss or bypass: run TF-IDF retrieval then call the shared Groq model
    retrieved_entries, score_records, retrieval_latency_s = active_retriever.retrieve(
        clean_question, top_k=top_k, threshold=threshold
    )
    kb_context = format_retrieved_context(retrieved_entries)
    retrieved_ids = [entry.id for entry in retrieved_entries]

    llm_start = time.perf_counter()
    if model == config.GROQ_MODEL:
        text, tok_in, tok_out = call_llm(
            SYSTEM_PROMPT.format(kb=kb_context), clean_question
        )
    else:
        text, tok_in, tok_out = llm_client.call_llm(
            system=SYSTEM_PROMPT.format(kb=kb_context),
            user=clean_question,
            model=model,
        )
    llm_latency_s = round(time.perf_counter() - llm_start, 2)
    total_latency_s = round(time.perf_counter() - total_start, 2)

    if not isinstance(text, str) or not text.strip():
        raise RuntimeError("LLM returned an empty response; refusing to cache.")

    clean_answer = text.strip()

    if use_cache and not dynamic_bypass and active_cache is not None:
        active_cache.set(
            clean_question,
            answer=clean_answer,
            kb_hash=active_retriever.kb_hash,
            prompt_version=prompt_version,
            model=model,
            retrieved_ids=retrieved_ids,
            similarity_scores=score_records,
            num_retrieved=len(retrieved_entries),
            now=now,
        )
        cache_status = "miss"
    elif dynamic_bypass:
        cache_status = "bypass_dynamic"
    else:
        cache_status = "disabled"

    return {
        "question": clean_question,
        "answer": clean_answer,
        "input_tokens": tok_in,
        "output_tokens": tok_out,
        "retrieved_ids": retrieved_ids,
        "similarity_scores": score_records,
        "num_retrieved": len(retrieved_entries),
        "retrieval_latency_s": retrieval_latency_s,
        "llm_latency_s": llm_latency_s,
        "latency_s": total_latency_s,
        "cache_hit": False,
        "cache_status": cache_status,
    }


def run_evaluation(
    questions_path: str = config.EVAL_QUESTIONS_PATH,
    output_path: str = config.OPTIMIZED_RESULTS_PATH,
    top_k: int = config.TOP_K,
    threshold: float = config.SIMILARITY_THRESHOLD,
    use_cache: bool = True,
) -> List[Dict[str, Any]]:
    """Run optimized Brew Buddy against eval/questions.txt and save results_optimized.json."""
    if not os.path.exists(questions_path):
        raise FileNotFoundError(
            f"Questions file not found at '{questions_path}'. "
            "Create eval/questions.txt before running full evaluation, or pass --question for a single query."
        )

    with open(questions_path, "r", encoding="utf-8") as fh:
        questions = [line.strip() for line in fh if line.strip()]

    if not questions:
        raise ValueError(f"Questions file '{questions_path}' contains no questions.")

    retriever = KBRetriever()
    cache_store = cache.VersionAwareCache() if use_cache else None
    results = [
        answer(
            q,
            top_k=top_k,
            threshold=threshold,
            retriever=retriever,
            cache_store=cache_store,
            use_cache=use_cache,
        )
        for q in questions
    ]
    with open(output_path, "w", encoding="utf-8") as fh:
        json.dump(results, fh, indent=2, ensure_ascii=False)

    print("done:", len(results), "questions")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Daily Brew optimized Brew Buddy.")
    parser.add_argument(
        "--question",
        type=str,
        default=None,
        help="Run a single question instead of eval/questions.txt.",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=config.TOP_K,
        help="Maximum number of KB entries to retrieve.",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=config.SIMILARITY_THRESHOLD,
        help="Minimum cosine similarity threshold.",
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="Disable JSON caching for this run.",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=config.OPTIMIZED_RESULTS_PATH,
        help="Path to save JSON output.",
    )
    args = parser.parse_args()

    use_cache = not args.no_cache

    if args.question is not None:
        result = answer(
            args.question,
            top_k=args.top_k,
            threshold=args.threshold,
            use_cache=use_cache,
        )
        with open(args.output, "w", encoding="utf-8") as fh:
            json.dump([result], fh, indent=2, ensure_ascii=False)
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        run_evaluation(
            output_path=args.output,
            top_k=args.top_k,
            threshold=args.threshold,
            use_cache=use_cache,
        )
