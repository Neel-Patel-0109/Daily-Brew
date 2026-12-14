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

DEFAULT_PRODUCTS_DIR = os.path.join("FRONTEND", "data", "products")
DEFAULT_OFFER_PATH = os.path.join("FRONTEND", "data", "config", "offer.json")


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


def _load_sorted_product_dicts(products_dir: str = DEFAULT_PRODUCTS_DIR) -> List[Dict[str, Any]]:
    """Load product JSON dictionaries from storefront data matching /api/products order."""
    if not os.path.isdir(products_dir):
        return []

    order_path = os.path.join(products_dir, "index.json")
    preferred_order: List[str] = []
    if os.path.exists(order_path):
        try:
            with open(order_path, "r", encoding="utf-8") as fh:
                loaded_order = json.load(fh)
                if isinstance(loaded_order, list):
                    preferred_order = [str(x) for x in loaded_order]
        except Exception:
            preferred_order = []

    items: List[Dict[str, Any]] = []
    for path in sorted(glob.glob(os.path.join(products_dir, "*.json"))):
        if os.path.basename(path) == "index.json":
            continue
        try:
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except Exception:
            continue
        if isinstance(data, dict) and data.get("id") and data.get("name"):
            items.append(data)

    if preferred_order:
        items.sort(
            key=lambda p: (
                preferred_order.index(p["id"]) if p["id"] in preferred_order else 999,
                str(p.get("name", "")),
            )
        )
    return items


def load_catalog_kb_entries(
    products_dir: str = DEFAULT_PRODUCTS_DIR,
    offer_path: str = DEFAULT_OFFER_PATH,
) -> List[KBEntry]:
    """
    Build retrieval-ready KB entries straight from live storefront product JSONs and
    offer configuration so chatbot answers always match product pages.
    """
    products = _load_sorted_product_dicts(products_dir=products_dir)
    if not products:
        return []

    entries: List[KBEntry] = []
    catalog_lines: List[str] = []
    product_names: List[str] = []

    for prod in products:
        pid = str(prod.get("id", "")).strip()
        name = str(prod.get("name", "")).strip()
        short_name = str(prod.get("shortName", "")).strip()
        subtitle = str(prod.get("subtitle", "")).strip()
        category = str(prod.get("category", "")).strip()
        price = prod.get("price")
        mrp = prod.get("mrp")
        rating = prod.get("rating")
        tagline = str(prod.get("tagline", "")).strip()
        description = str(prod.get("description", "")).strip()

        benefits = [str(b).strip() for b in (prod.get("benefits") or []) if str(b).strip()]
        ingredients = [str(i).strip() for i in (prod.get("ingredients") or []) if str(i).strip()]
        serve_steps = [str(s).strip() for s in (prod.get("howToServe") or []) if str(s).strip()]
        faqs = [
            f"Q: {f.get('q', '').strip()} A: {f.get('a', '').strip()}"
            for f in (prod.get("faqs") or [])
            if isinstance(f, dict) and f.get("q") and f.get("a")
        ]

        savings = ""
        if isinstance(price, (int, float)) and isinstance(mrp, (int, float)) and mrp > price:
            savings = f" (Save ₹{int(mrp - price)})"

        price_line = f"Selling Price: ₹{price}, MRP: ₹{mrp}{savings}."
        summary_line = f"- {name} ({category}, {subtitle}): Price ₹{price}, MRP ₹{mrp}. {tagline}"
        catalog_lines.append(summary_line)
        product_names.append(name)

        text_parts = [
            f"{name} ({short_name}, Category: {category}, Pack: {subtitle}).",
            price_line,
        ]
        if rating is not None:
            text_parts.append(f"Customer Rating: {rating}/5.")
        if tagline:
            text_parts.append(f"Summary: {tagline}")
        if description:
            text_parts.append(f"Description: {description}")
        if benefits:
            text_parts.append("Benefits: " + " | ".join(benefits))
        if ingredients:
            text_parts.append("Ingredients: " + ", ".join(ingredients) + ".")
        if serve_steps:
            text_parts.append("How to serve: " + " ".join(serve_steps))
        if faqs:
            text_parts.append("Product FAQs: " + " ".join(faqs))

        text_body = " ".join(text_parts)
        searchable = _build_searchable_text(
            {
                "topic": f"product {category}",
                "title": f"{name} — Price, MRP, Ingredients, Benefits, Serving & Comparison",
                "text": text_body,
                "keywords": [
                    name,
                    short_name,
                    category,
                    subtitle,
                    "price",
                    "MRP",
                    "cost",
                    "ingredients",
                    "benefits",
                    "how to serve",
                    "serving instructions",
                    "difference between",
                    "compare",
                ],
                "example_questions": [
                    f"What is the price of {short_name or name}?",
                    f"What is the MRP of {name}?",
                    f"What are the ingredients and benefits of {short_name or name}?",
                    f"How should I serve {short_name or name}?",
                ],
            }
        )
        entries.append(
            KBEntry(
                id=f"prod-{pid}",
                topic="product-catalog",
                title=f"{name} Details, Pricing & Serving",
                text=text_body,
                searchable_text=searchable,
            )
        )

    # Read current offer configuration dynamically from offer.json
    offer_summary = "No promotional offer configuration found."
    if os.path.exists(offer_path):
        try:
            with open(offer_path, "r", encoding="utf-8") as fh:
                offer = json.load(fh)
            if isinstance(offer, dict):
                if offer.get("enabled") is True:
                    offer_summary = (
                        f"Active Promotional Offer ({offer.get('title', 'Offer')}): "
                        f"{offer.get('text', '')}. Promo code: {offer.get('code', 'N/A')} "
                        f"({offer.get('discountPercent', '')}% discount). "
                        f"Valid from {offer.get('startDate', '')} to {offer.get('endDate', '')}."
                    )
                else:
                    offer_summary = (
                        f"Configured offer '{offer.get('title', 'Offer')}' is currently disabled."
                    )
        except Exception:
            offer_summary = "Promotional offer information is currently unavailable."

    overview_text = (
        f"Daily Brew currently has {len(products)} products available across Cold Brew, Coffee Beans, "
        f"and Instant Coffee: " + " ".join(catalog_lines) + f" Current Offers: {offer_summary}"
    )
    overview_searchable = _build_searchable_text(
        {
            "topic": "catalog products prices offers",
            "title": "Available Daily Brew Products, Prices, MRPs & Current Offers",
            "text": overview_text,
            "keywords": product_names
            + [
                "available products",
                "what products are available",
                "all products",
                "menu",
                "catalog",
                "price list",
                "MRP",
                "current offers",
                "offers available",
                "discount",
                "promo code",
            ],
            "example_questions": [
                "What products are available?",
                "What offers are currently available?",
                "Show me all Daily Brew coffees and their prices.",
                "Which coffee packs does Daily Brew sell?",
            ],
        }
    )
    entries.append(
        KBEntry(
            id="prod-catalog-overview",
            topic="catalog-overview",
            title="All Available Products, Prices & Active Offers",
            text=overview_text,
            searchable_text=overview_searchable,
        )
    )
    return entries


def build_customer_care_entries() -> List[KBEntry]:
    """
    Build dedicated order-status & Customer Care contact entry so order-tracking
    and complaint questions always provide clear Daily Brew care contact details.
    """
    care_text = (
        "Brew Buddy cannot look up live personal order records directly. For order status checks "
        "('Where is my order?', 'My order hasn't arrived', 'Can you check my order status?'), "
        "delayed shipments, or raising a complaint, please contact Daily Brew Customer Care directly "
        "with your order number (for example, DB10231) or registered email/mobile number using these "
        "contact details: Email: support@dailybrew.example | Customer Care Helpline: +91 80 4123 7890 "
        "| Support Hours: Monday to Saturday, 9:00 AM - 7:00 PM IST | Support Page: /contact. "
        "Standard orders dispatch in 1-2 business days and deliver in 3-7 business days depending "
        "on pin code; check your SMS/email AWB tracking link first if your parcel has shipped."
    )
    care_searchable = _build_searchable_text(
        {
            "topic": "order support customer care complaints",
            "title": "Order Status, Missing Delivery, Complaints & Customer Care Contact Details",
            "text": care_text,
            "keywords": [
                "where is my order",
                "order hasn't arrived",
                "order not arrived",
                "check order status",
                "order status",
                "contact customer care",
                "customer care",
                "customer support",
                "helpline",
                "phone number",
                "support email",
                "raise a complaint",
                "complaint",
                "issue with order",
            ],
            "example_questions": [
                "Where is my order?",
                "My order hasn't arrived.",
                "Can you check my order status?",
                "How can I contact customer care?",
                "I want to raise a complaint.",
            ],
        }
    )
    return [
        KBEntry(
            id="care-order-support",
            topic="customer-care",
            title="Order Queries & Customer Care Contact Details",
            text=care_text,
            searchable_text=care_searchable,
        )
    ]


def _hash_entries(entries: List[KBEntry]) -> str:
    """Fallback deterministic SHA-256 hash when custom in-memory KBEntry objects are passed."""
    hasher = hashlib.sha256()
    for entry in entries:
        payload = f"{entry.id}|{entry.topic}|{entry.title}|{entry.text}"
        hasher.update(payload.encode("utf-8"))
        hasher.update(b"\x00")
    return hasher.hexdigest()


def _compute_runtime_kb_hash(
    kb_glob: str,
    products_dir: str,
    offer_path: str,
    extra_entries: List[KBEntry],
) -> str:
    """Compute SHA-256 across KB YAMLs plus live product JSONs, offer.json, and care info."""
    hasher = hashlib.sha256()
    hasher.update(cache.compute_kb_hash(kb_glob=kb_glob).encode("utf-8"))
    hasher.update(b"\x00")

    extra_paths: List[str] = []
    if os.path.isdir(products_dir):
        extra_paths.extend(sorted(glob.glob(os.path.join(products_dir, "*.json"))))
    if os.path.exists(offer_path):
        extra_paths.append(offer_path)

    for path in extra_paths:
        norm_path = os.path.normpath(path).replace("\\", "/")
        hasher.update(norm_path.encode("utf-8"))
        hasher.update(b"\x00")
        with open(path, "rb") as fh:
            hasher.update(fh.read())
        hasher.update(b"\x00")

    if extra_entries:
        hasher.update(_hash_entries(extra_entries).encode("utf-8"))

    return hasher.hexdigest()


class KBRetriever:
    """TF-IDF + cosine similarity retriever over Daily Brew KB and storefront catalog entries."""

    def __init__(
        self,
        entries: Optional[List[KBEntry]] = None,
        kb_glob: str = config.KB_GLOB,
        kb_hash: Optional[str] = None,
        include_storefront: Optional[bool] = None,
        products_dir: str = DEFAULT_PRODUCTS_DIR,
        offer_path: str = DEFAULT_OFFER_PATH,
    ) -> None:
        if entries is None:
            yaml_entries = load_kb_entries(kb_glob=kb_glob)
            should_include_storefront = (
                include_storefront
                if include_storefront is not None
                else (kb_glob == config.KB_GLOB and os.path.isdir(products_dir))
            )
            if should_include_storefront:
                catalog_entries = load_catalog_kb_entries(
                    products_dir=products_dir, offer_path=offer_path
                )
                care_entries = build_customer_care_entries()
                self.entries = yaml_entries + catalog_entries + care_entries
                self.kb_hash = kb_hash or _compute_runtime_kb_hash(
                    kb_glob=kb_glob,
                    products_dir=products_dir,
                    offer_path=offer_path,
                    extra_entries=care_entries,
                )
            else:
                self.entries = yaml_entries
                # Preserve exact YAML-only hash when testing custom kb_glob folders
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
    care_entries = build_customer_care_entries()
    if os.path.isdir(DEFAULT_PRODUCTS_DIR):
        current_hash = _compute_runtime_kb_hash(
            kb_glob=config.KB_GLOB,
            products_dir=DEFAULT_PRODUCTS_DIR,
            offer_path=DEFAULT_OFFER_PATH,
            extra_entries=care_entries,
        )
    else:
        current_hash = cache.compute_kb_hash(kb_glob=config.KB_GLOB)

    if _DEFAULT_RETRIEVER is None or _DEFAULT_RETRIEVER.kb_hash != current_hash:
        _DEFAULT_RETRIEVER = KBRetriever(kb_hash=current_hash)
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
