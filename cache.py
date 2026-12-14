"""
Purpose & Role: Version-aware local JSON caching layer for Brew Buddy (Part B, Step 4).
Computes a startup SHA-256 fingerprint of all KB YAML files, normalizes questions for
exact-match caching, bypasses dynamic customer-specific queries, enforces UTC TTL,
prompt version, and model validation, and handles JSON read/write errors safely.
"""

from datetime import datetime, timedelta, timezone
import glob
import hashlib
import json
import os
import re
from typing import Any, Dict, List, Optional

import config


# Patterns for queries that depend on live, time-sensitive, or customer-specific state
# and must NEVER return a generic cached answer.
_DYNAMIC_PATTERNS = (
    r"\bmy order\b",
    r"\border status\b",
    r"\border number\b",
    r"\border id\b",
    r"\bwhere is my\b",
    r"\btrack(?:ing)?\b",
    r"\bawb\b",
    r"\bhasn'?t arrived\b",
    r"\bhaven'?t received\b",
    r"\bnot arrived\b",
    r"\bnot received\b",
    r"\babhi tak deliver\b",
    r"\bmera order\b",
    r"\bmera upi\b",
    r"\bmy upi\b",
    r"\bpayment fail\b",
    r"\bpaise kat\b",
    r"\bdebited\b",
    r"\bcharged twice\b",
    r"\butr\b",
    r"\bmy parcel\b",
    r"\bmy package\b",
    r"\bmy refund\b",
    r"\bmy account\b",
    r"\bmy tracking\b",
    r"\bleaked\b",
    r"\bbroken\b",
    r"\bdamaged\b",
    r"\bwrong item\b",
    r"\bmissing item\b",
    r"\bplaced an order\b",
    r"\bmy first order\b",
    r"\bin stock\b",
    r"\bstock\b",
    r"\bright now\b",
    r"\btoday\b",
    r"\bcurrent offer\b",
    r"\boffers?\s+(?:are\s+)?currently\b",
    r"\bcurrently\s+available\b",
    r"\bavailable\s+offers?\b",
    r"\bflash\b",
    r"\braise a complaint\b",
    r"\bcomplaint\b",
    r"\bdb\d+\b",
)
_DYNAMIC_REGEX = re.compile("|".join(_DYNAMIC_PATTERNS), re.IGNORECASE)


def normalize_question(question: str) -> str:
    """Lowercase and collapse whitespace for strict exact-match cache keys."""
    if not isinstance(question, str):
        return ""
    return " ".join(question.lower().split())


def is_dynamic_question(question: str) -> bool:
    """Return True if the question involves live order/payment/stock/time-sensitive info."""
    normalized = normalize_question(question)
    if not normalized:
        return False
    return bool(_DYNAMIC_REGEX.search(normalized))


def compute_kb_hash(kb_glob: str = config.KB_GLOB) -> str:
    """
    Calculate a deterministic SHA-256 fingerprint across all KB file paths and contents.
    Called once at startup/reload rather than on every customer question.
    """
    paths = sorted(glob.glob(kb_glob))
    if not paths:
        raise FileNotFoundError(
            f"No knowledge base files found matching '{kb_glob}' for KB hashing."
        )

    hasher = hashlib.sha256()
    for path in paths:
        # Normalize path separators so the hash is consistent across OS platforms
        norm_path = os.path.normpath(path).replace("\\", "/")
        hasher.update(norm_path.encode("utf-8"))
        hasher.update(b"\x00")
        with open(path, "rb") as fh:
            hasher.update(fh.read())
        hasher.update(b"\x00")

    return hasher.hexdigest()


def _utc_now(now: Optional[datetime] = None) -> datetime:
    """Return a timezone-aware UTC datetime."""
    if now is None:
        return datetime.now(timezone.utc)
    if now.tzinfo is None:
        return now.replace(tzinfo=timezone.utc)
    return now.astimezone(timezone.utc)


def _parse_utc(iso_str: str) -> datetime:
    """Parse an ISO-8601 timestamp string into a timezone-aware UTC datetime."""
    dt = datetime.fromisoformat(iso_str)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


class VersionAwareCache:
    """
    Local JSON cache protected by KB SHA-256 hash, TTL, prompt_version, and model ID.
    """

    def __init__(
        self,
        cache_path: str = config.CACHE_PATH,
        ttl_hours: float = config.CACHE_TTL_HOURS,
    ) -> None:
        self.cache_path = cache_path
        self.ttl_hours = ttl_hours
        self._entries: Dict[str, Dict[str, Any]] = self._load_safe()

    def _load_safe(self) -> Dict[str, Dict[str, Any]]:
        """Load JSON cache safely; fall back to empty dict if missing or corrupted."""
        if not os.path.exists(self.cache_path):
            return {}
        try:
            with open(self.cache_path, "r", encoding="utf-8") as fh:
                raw = fh.read().strip()
            if not raw:
                return {}
            data = json.loads(raw)
            if isinstance(data, dict) and isinstance(data.get("entries"), dict):
                return data["entries"]
            return {}
        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            return {}

    def _save_safe(self) -> bool:
        """Persist cache entries to JSON safely without crashing on write errors."""
        try:
            parent = os.path.dirname(self.cache_path)
            if parent:
                os.makedirs(parent, exist_ok=True)
            payload = {"entries": self._entries}
            with open(self.cache_path, "w", encoding="utf-8") as fh:
                json.dump(payload, fh, indent=2, ensure_ascii=False)
            return True
        except OSError:
            return False

    def get(
        self,
        question: str,
        *,
        kb_hash: str,
        prompt_version: str = config.PROMPT_VERSION,
        model: str = config.GROQ_MODEL,
        now: Optional[datetime] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        Return a cached entry if valid across KB hash, TTL, prompt_version, and model.
        Returns None on miss, dynamic question bypass, or stale/invalidated entry.
        """
        if is_dynamic_question(question):
            return None

        key = normalize_question(question)
        if not key:
            return None

        entry = self._entries.get(key)
        if not isinstance(entry, dict):
            return None

        # Validate version metadata: reject immediately if KB, prompt, or model changed
        if (
            entry.get("kb_hash") != kb_hash
            or entry.get("prompt_version") != prompt_version
            or entry.get("model") != model
        ):
            self._entries.pop(key, None)
            self._save_safe()
            return None

        # Validate answer integrity and timezone-aware UTC expiration
        answer_text = entry.get("answer")
        expires_raw = entry.get("expires_at")
        if not isinstance(answer_text, str) or not answer_text.strip() or not expires_raw:
            self._entries.pop(key, None)
            self._save_safe()
            return None

        try:
            expires_at = _parse_utc(str(expires_raw))
        except ValueError:
            self._entries.pop(key, None)
            self._save_safe()
            return None

        if _utc_now(now) >= expires_at:
            self._entries.pop(key, None)
            self._save_safe()
            return None

        return dict(entry)

    def set(
        self,
        question: str,
        *,
        answer: str,
        kb_hash: str,
        prompt_version: str = config.PROMPT_VERSION,
        model: str = config.GROQ_MODEL,
        retrieved_ids: Optional[List[str]] = None,
        similarity_scores: Optional[List[Dict[str, Any]]] = None,
        num_retrieved: int = 0,
        now: Optional[datetime] = None,
    ) -> bool:
        """
        Store a valid, non-empty answer in the cache unless the question is dynamic.
        Returns True if saved, False if skipped or write failed.
        """
        if is_dynamic_question(question):
            return False

        key = normalize_question(question)
        if not key or not isinstance(answer, str) or not answer.strip():
            return False

        if self.ttl_hours <= 0:
            return False

        created_dt = _utc_now(now)
        expires_dt = created_dt + timedelta(hours=self.ttl_hours)

        self._entries[key] = {
            "normalized_question": key,
            "answer": answer.strip(),
            "kb_hash": kb_hash,
            "prompt_version": prompt_version,
            "model": model,
            "created_at": created_dt.isoformat(),
            "expires_at": expires_dt.isoformat(),
            "retrieved_ids": list(retrieved_ids or []),
            "similarity_scores": list(similarity_scores or []),
            "num_retrieved": int(num_retrieved),
        }
        return self._save_safe()
