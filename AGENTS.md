# AGENTS.md — AI Engineering Instructions for Daily Brew

This file defines the project architecture, coding rules, and verification commands used with AI coding tools throughout the **Daily Brew** assignment (Part B: Brew Buddy AI Optimization + Part A: Storefront & Live Integration).

---

## 1. Repository Structure

- **Part B (Mandatory AI Optimization)**
  - `kb/` — `17` YAML knowledge-base entries (`kb-001` to `kb-017`), `KB_ASSUMPTIONS.md`, `KB_COVERAGE.md`
  - `baseline.py` — Preserved naive full-KB implementation (reference comparison)
  - `optimized.py` — Improved TF-IDF + cosine similarity retriever (`top_k=3`) + cache orchestrator
  - `cache.py` — Version-aware local JSON cache (`KB SHA-256` hash, `24h` UTC TTL, `prompt_version`, `model`, exact normalized key, dynamic-query bypass)
  - `llm_client.py` & `config.py` — Shared Groq client (`openai/gpt-oss-120b`, `GROQ_API_KEY` from `.env`)
  - `eval/` — `questions.txt` (15 questions), `expected.md`, `results.json`, `manual_scores.md`, `cache_experiment_results.json`
  - `evaluate.py` & `verify_results.py` — 15-question runner and 4-pass mathematical + README audit script
  - `tests/` — Offline pytest suite (`test_step2.py`, `test_step4_cache.py`, `test_enhancements.py`)
- **Part A + Integration (Storefront & Live API)**
  - `server.py` — Lightweight FastAPI app serving `FRONTEND/`, exposing `GET /api/products`, and routing `POST /api/chat` (customer UI uses `optimized.py` exclusively while keeping `baseline.py` intact for internal evaluation)
  - `FRONTEND/` — Plain HTML5, CSS3, and vanilla ES-module JS storefront (no React, no Node/Vite build step)
    - `FRONTEND/data/products/*.json` — 6 JSON-driven coffee products + `index.json`
    - `FRONTEND/data/config/offer.json` — IST (`+05:30`) date-gated offer banner with live countdown (`BREW15`, ending `2026-12-26`)
    - `FRONTEND/assets/` — Compressed studio `.webp` imagery and `<3 MB` hero `.webm`

---

## 2. Rules & Guardrails ("What Not To Do")

1. **Preserve `baseline.py`:** Never delete, skip, or weaken `baseline.py` to make `optimized.py` appear faster or cheaper. Both must run the exact same Groq model (`openai/gpt-oss-120b`) and temperature (`0.2`).
2. **Keep Secrets Out of Git:** Never hardcode `GROQ_API_KEY` or commit `.env` or runtime `cache/` files. Use `.env.example` as the template.
3. **Strict Grounding & Medical Safety:** Brew Buddy must answer strictly from `kb/*.yaml` and live storefront catalog/care entries. Never hallucinate unsupported policies or invent token counts. Always refer pregnancy, heart-condition, and medication queries to a healthcare professional.
4. **Honest Evaluation:** Never alter `eval/questions.txt` after observing results, never fabricate metrics, and keep cold-cache evaluation (`0` cache hits) separate from repeat-query cache experiments.
5. **Data-Driven Frontend:** Keep all product catalog details inside `FRONTEND/data/products/*.json` and offer schedules inside `FRONTEND/data/config/offer.json`. Never hardcode product details in HTML or JS components.
6. **Zero Extra Infrastructure:** Do not add external databases, Redis, Docker services, or a Node build step. Everything runs cleanly inside one Python `venv`.
7. **Mobile-First Discipline:** Test layout changes at `375px` mobile, `768px` tablet, and `1280px` desktop with zero horizontal scroll.

---

## 3. Standard Run & Verification Commands

- **Offline Part B + enhancement unit tests:** `pytest -v`
- **4-pass benchmark & README integrity audit:** `python verify_results.py --check-readme`
- **Start full storefront + chatbot server:** `uvicorn server:app --host 127.0.0.1 --port 8000`
- **Test Offer Banner dates in browser:** `http://127.0.0.1:8000/?today=2024-11-15` or `?today=2026-12-28` (hidden) vs `http://127.0.0.1:8000/?today=2026-12-15` (visible)
