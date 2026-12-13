"""
Purpose & Role: Central configuration module for Daily Brew's Brew Buddy assistant.
Stores shared Groq model settings, file paths, TF-IDF retrieval parameters, and
version-aware JSON cache settings used across baseline and optimized modules.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# Provider & model (identical for baseline and optimized for a fair comparison)
GROQ_API_KEY_ENV = "GROQ_API_KEY"
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.2"))
MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "1024"))
REQUEST_TIMEOUT_S = float(os.getenv("LLM_TIMEOUT_S", "30.0"))

# Paths
KB_DIR = "kb"
KB_GLOB = "kb/*.yaml"
EVAL_QUESTIONS_PATH = "eval/questions.txt"
BASELINE_RESULTS_PATH = "results_baseline.json"
OPTIMIZED_RESULTS_PATH = "results_optimized.json"

# Retrieval settings (optimized Brew Buddy)
TOP_K = int(os.getenv("RETRIEVAL_TOP_K", "3"))
SIMILARITY_THRESHOLD = float(os.getenv("RETRIEVAL_THRESHOLD", "0.08"))

# Version-aware cache settings (Step 4)
PROMPT_VERSION = os.getenv("PROMPT_VERSION", "v1")
CACHE_PATH = os.getenv("CACHE_PATH", "cache/brew_buddy_cache.json")
CACHE_TTL_HOURS = float(os.getenv("CACHE_TTL_HOURS", "24"))
