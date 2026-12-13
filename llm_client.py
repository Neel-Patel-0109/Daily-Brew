"""Shared Groq LLM client for baseline and optimized Brew Buddy."""

import os
from typing import Tuple

from dotenv import load_dotenv
from groq import (
    APIConnectionError,
    APIStatusError,
    AuthenticationError,
    Groq,
    RateLimitError,
)

import config


def get_groq_api_key() -> str:
    """Load GROQ_API_KEY from environment or .env without exposing secrets."""
    load_dotenv()
    api_key = os.getenv(config.GROQ_API_KEY_ENV, "").strip()
    if not api_key or api_key == "your_api_key_here":
        raise RuntimeError(
            "Missing GROQ_API_KEY. Set it in your environment or copy .env.example to .env "
            "and add your Groq API key."
        )
    return api_key


def verify_connection(model: str = config.GROQ_MODEL) -> str:
    """Verify Groq API authentication and confirm the configured model is accessible."""
    api_key = get_groq_api_key()
    client = Groq(api_key=api_key, timeout=config.REQUEST_TIMEOUT_S)
    try:
        # Use models.list() instead of models.retrieve(model) because model IDs
        # containing '/' (e.g. 'openai/gpt-oss-120b') get URL-encoded to '%2F'
        # in the path template and trigger a false 404.
        models_page = client.models.list()
        available_ids = [m.id for m in getattr(models_page, "data", [])]
        if model in available_ids:
            return model
        raise RuntimeError(
            f"Configured model '{model}' was not found in available Groq models: {available_ids}"
        )
    except AuthenticationError as exc:
        raise RuntimeError(f"Groq authentication failed: {exc}") from exc
    except APIStatusError as exc:
        raise RuntimeError(
            f"Groq model '{model}' check failed (HTTP {exc.status_code}): {exc.message}"
        ) from exc
    except APIConnectionError as exc:
        raise RuntimeError(f"Could not connect to Groq API: {exc}") from exc


def call_llm(
    system: str,
    user: str,
    model: str = config.GROQ_MODEL,
    temperature: float = config.TEMPERATURE,
    max_tokens: int = config.MAX_TOKENS,
) -> Tuple[str, int, int]:
    """Call Groq chat completions and return (answer_text, input_tokens, output_tokens)."""
    if not isinstance(user, str) or not user.strip():
        raise ValueError("Customer question must be a non-empty string.")

    api_key = get_groq_api_key()
    client = Groq(api_key=api_key, timeout=config.REQUEST_TIMEOUT_S)

    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )
    except AuthenticationError as exc:
        raise RuntimeError(f"Groq authentication failed: {exc}") from exc
    except RateLimitError as exc:
        raise RuntimeError(f"Groq rate limit exceeded: {exc}") from exc
    except APIConnectionError as exc:
        raise RuntimeError(f"Groq connection error: {exc}") from exc
    except APIStatusError as exc:
        raise RuntimeError(
            f"Groq API error (HTTP {exc.status_code}): {exc.message}"
        ) from exc

    if not response.choices or response.choices[0].message is None:
        raise RuntimeError("Groq API returned no completion choices.")

    usage = getattr(response, "usage", None)
    if usage is None or usage.prompt_tokens is None or usage.completion_tokens is None:
        raise RuntimeError("Groq API response did not include token usage.")

    answer_text = (response.choices[0].message.content or "").strip()
    return answer_text, int(usage.prompt_tokens), int(usage.completion_tokens)
