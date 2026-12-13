# Daily Brew — Brew Buddy AI Optimization (Part B) & D2C Storefront (Part A)

> Engineering take-home submission for **Daily Brew** — a fictional D2C coffee brand selling cold brew packs, roasted whole beans, and instant coffee. Combines **Part B** (token, cost & latency optimization for the *Brew Buddy* AI assistant) with **Part A** (a responsive JSON-driven D2C storefront served seamlessly via FastAPI).

![Python](https://img.shields.io/badge/Python-3.11%20%E2%80%93%203.14-3E2723?style=flat-square)
![Model](https://img.shields.io/badge/Groq-openai%2Fgpt--oss--120b-C8793A?style=flat-square)
![Tests](https://img.shields.io/badge/Offline%20Tests-23%20Passed-2F5D50?style=flat-square)
![Frontend](https://img.shields.io/badge/Frontend-HTML5%20%2F%20CSS3%20%2F%20Vanilla%20JS-B8794A?style=flat-square)

---

## Table of Contents

1. [Run Everything in Under 5 Minutes (`venv`)](#run-everything-in-under-5-minutes-venv)
2. [Repository Structure](#repository-structure)
3. [Part B: Brew Buddy AI Optimization (Mandatory)](#part-b-brew-buddy-ai-optimization-mandatory)
   - [Architecture: Baseline vs. Improved](#architecture-baseline-vs-improved)
   - [Official Efficiency Comparison](#official-efficiency-comparison)
   - [Cost Formula & Pricing Disclosure](#cost-formula--pricing-disclosure)
   - [Honest Comparison & Manual Quality Summary](#honest-comparison--manual-quality-summary)
   - [Separate Repeat-Query Cache Experiment](#separate-repeat-query-cache-experiment)
   - [Bonus: Supporting Daily Brew's Dubai Launch](#bonus-supporting-daily-brews-dubai-launch)
4. [Part A: JSON-Driven Storefront & Live Integration](#part-a-json-driven-storefront--live-integration)
   - [Implemented Storefront Features](#implemented-storefront-features)
   - [Bonus: Safe Release Plan on a Live Store](#bonus-safe-release-plan-on-a-live-store)
5. [AI Workflow & Submission Artifacts](#ai-workflow--submission-artifacts)
6. [Limitations & Next Steps (With Another Week)](#limitations--next-steps-with-another-week)

---

## Run Everything in Under 5 Minutes (`venv`)

Tested on **Python `3.14.3`** (`.python-version`) and compatible with **Python `3.11+`**. Always use an isolated virtual environment (`.venv`) so global machine packages never conflict.

### Step 1: Create `.venv` & Install Dependencies

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

**macOS / Linux (Bash/Zsh):**
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```
*(To install the exact bit-for-bit snapshot verified on Python `3.14.3`, use `pip install -r requirements-lock.txt` instead.)*

### Step 2: Configure Your Groq API Key (Keep `.env` Local)

```powershell
# Windows PowerShell (use `cp .env.example .env` on macOS/Linux)
Copy-Item .env.example .env
```
Edit `.env` and add your key (`GROQ_API_KEY=...`). Never commit `.env`.

### Step 3: Verify Offline Unit Tests & 4-Pass Benchmark Audit (~15 sec)

```bash
pytest -v
python verify_results.py --check-readme
```

### Step 4: Launch the Live Storefront (Part A) + Integrated Brew Buddy (Part B)

```bash
uvicorn server:app --host 127.0.0.1 --port 8000
```
Open **`http://127.0.0.1:8000`** in your browser:
- **Home & Editorial Shop:** `/` and `/shop`
- **Reusable JSON Product Template:** `/product?product=classic-cold-brew` (`₹540` / MRP `₹600`) and `/product?product=hazelnut-cold-brew`
- **Offer Banner Date Testing (`BREW15`):** `/?today=2026-12-15` (visible) vs. `/?today=2024-11-15` or `/?today=2027-02-15` (auto-hidden)
- **Live AI Chatbot:** Click **Brew Buddy** at the bottom-left on any page (`Improved` vs. `Baseline` toggle, responsive expand/minimize)

### Optional CLI Smoke Tests & Full Re-Benchmark

```bash
python baseline.py --question "How do I make cold brew at home?"
python optimized.py --question "How do I make cold brew at home?"
python -u evaluate.py --sleep 4.0
```

---

## Repository Structure

```text
Daily Brew/
├── AGENTS.md                   # AI coding guidelines, architecture boundaries & guardrails
├── AI_NOTES.md                 # 3 real AI mistakes caught/fixed + 1 independent decision
├── ai-logs/                    # Sanitized AI session transcripts (JSONL + readable summary)
├── README.md                   # Setup (<5 min), benchmarks, Part A/B docs & roadmaps
│
├── kb/                         # Part B Step 1: 17 YAML entries (kb-001..kb-017) + KB docs
├── eval/                       # Part B Steps 3 & 5: 15 questions, expected.md, results & scores
├── tests/                      # 23 offline pytest cases (retrieval, cache invalidation & errors)
├── baseline.py                 # Preserved naive full-KB reference chatbot
├── optimized.py                # TF-IDF cosine retrieval (top_k=3) + cache orchestrator
├── cache.py                    # Local JSON cache (KB SHA-256 hash, 24h UTC TTL, dynamic bypass)
├── llm_client.py & config.py   # Shared Groq API integration (openai/gpt-oss-120b, temp=0.2)
├── evaluate.py                 # 15-question apples-to-apples evaluation runner
├── verify_results.py           # 4-pass mathematical + README integrity audit
│
├── server.py                   # FastAPI server serving FRONTEND/, /api/products & /api/chat
├── FRONTEND/                   # Part A zero-build HTML5/CSS3/vanilla ES-module storefront
│   ├── data/products/*.json    # 6 JSON products (Classic, Hazelnut, Mocha, Beans, Instant)
│   ├── data/config/offer.json  # IST (+05:30) date-gated promotional banner config
│   ├── assets/                 # Compressed WebP product/hero imagery + <3 MB hero.webm
│   └── static/                 # Modular CSS tokens/layouts & vanilla JS components
│
├── requirements.txt            # Compatible package bounds for Part A & Part B
├── requirements-lock.txt       # Exact frozen versions verified inside .venv
├── .python-version             # Tested Python version (3.14.3)
├── .env.example                # Safe API key template (no secrets)
└── .gitignore                  # Excludes .env, .venv/, cache/, __pycache__/
```

---

## Part B: Brew Buddy AI Optimization (Mandatory)

### Architecture: Baseline vs. Improved

| Component | Baseline (`baseline.py`) | Improved (`optimized.py` + `cache.py`) |
| :--- | :--- | :--- |
| **Context sent to LLM** | All 17 KB YAML files (`16,187` chars) on every call | Top `k=3` KB entries above `0.08` cosine threshold (`0` if off-topic) |
| **Retriever** | None | `TfidfVectorizer` (`ngram_range=(1,2)`, English stop words) + `cosine_similarity` |
| **Cache** | None | Local JSON (`cache/brew_buddy_cache.json`) with exact normalized key lookup |
| **Cache Protections** | N/A | Startup KB `SHA-256` fingerprint, `24h` UTC TTL, `prompt_version`, `model`, dynamic-query bypass |
| **LLM & Generation** | Groq `openai/gpt-oss-120b`, `temp=0.2`, `max_tokens=1024` | Identical Groq `openai/gpt-oss-120b`, `temp=0.2`, `max_tokens=1024` |

### Official Efficiency Comparison

All 15 questions from [eval/questions.txt](eval/questions.txt) (including 2 medical, 1 off-topic, 1 angry customer, 2 Hinglish, and 1 unanswerable question) were run on **`2026-12-12T22:57:07Z`** (`2026-12-13` IST) against [eval/expected.md](eval/expected.md). Before running the Improved pass, `cache/brew_buddy_cache.json` was cleared so **all 15 official runs were cold-cache misses (`0` cache hits)**, isolating retrieval savings cleanly from caching.

| Version | Avg input tokens | Avg output tokens | Estimated cost / 1,000 questions (₹) | Avg latency (s) | Good answers / 15 |
|---|---:|---:|---:|---:|---:|
| Baseline | 3,984 | 254 | 138.30 | 13.10 | 15 / 15 |
| Improved | 406 | 221 | 26.91 | 2.04 | 14 / 15 |

*(Independently verified across 4 audit passes by `python verify_results.py --check-readme` from raw API usage stored in [eval/results.json](eval/results.json).)*

### Cost Formula & Pricing Disclosure

- **Model:** `openai/gpt-oss-120b` via Groq
- **Published Groq Pricing** ([groq.com/pricing](https://groq.com/pricing), checked `2026-12-13`):
  - Input tokens: **\$0.33 / 1,000,000 tokens**
  - Output tokens: **\$0.71 / 1,000,000 tokens**
- **Exchange Rate:** **1 USD = ₹92.50** (Dec 12–13, 2026 reference)
- **Billing Note:** Development stayed within Groq's free tier (`₹0` billed); costs above reflect **estimated paid-equivalent production cost** calculated from unrounded totals:

$$\text{Total Cost (USD)} = \frac{(\text{Total Input Tokens} \times 0.33) + (\text{Total Output Tokens} \times 0.71)}{1{,}000{,}000}$$

$$\text{Cost per 1,000 Questions (₹)} = \left(\frac{\text{Total Cost (USD)}}{15} \times 1{,}000\right) \times 92.50$$

- **Baseline Totals (`15` calls):** `59,761` input, `3,810` output, `196.47 s` total → `\$0.02242623` total → **`₹138.30` / 1,000 Qs**
- **Improved Totals (`15` cold-cache calls):** `6,087` input, `3,316` output, `30.67 s` total → `\$0.00436307` total → **`₹26.91` / 1,000 Qs**

### Honest Comparison & Manual Quality Summary

1. **Input Tokens (`−89.8%`):** `3,984 → 406` avg tokens. Off-topic **Q04** (`"Who won the IPL last night?"`) dropped from `3,969` tokens to `150` tokens by retrieving `0` KB files.
2. **Output Tokens (`−13.0%`):** `254 → 221` avg tokens (includes `openai/gpt-oss-120b` internal reasoning tokens).
3. **Estimated Cost (`−80.5%`):** `₹138.30 → ₹26.91` per 1,000 questions **before any cache hits**.
4. **Latency (`−84.4%`):** `13.10 s → 2.04 s`. Sending ~4K tokens per prompt in Baseline triggered Groq free-tier rate-limit backoff (`21.49 s–29.89 s` on 7 of 15 calls), whereas Improved stayed between `1.54 s–2.96 s` with only `~0.002–0.006 s` TF-IDF overhead.
5. **Manual Scoring (`15/15` vs. `14/15`):** Detailed per-question reasoning lives in [eval/manual_scores.md](eval/manual_scores.md). Improved handled multi-KB synthesis (**Q12**), medical doctor referrals (**Q02/Q03**), Hinglish (**Q06/Q07**), and unanswerable boundaries (**Q08**), but missed `kb-015`'s *"do not consume damaged bottles"* safety line on angry **Q05** and was graded `BAD` honestly.

### Separate Repeat-Query Cache Experiment

Measured separately in [eval/cache_experiment_results.json](eval/cache_experiment_results.json) (excluded from the cold-cache comparison table):

| Test Case | Cache Status | LLM Called? | Input / Output Tokens | Latency (s) |
| :--- | :--- | :---: | :---: | :---: |
| **1. Static FAQ (1st call)** — *"How do I make cold brew at home..."* | `miss` | Yes | `507` / `150` | `2.27` |
| **2. Same Static FAQ (2nd call)** | `hit` | **No** | **`0` / `0`** | **`0.0003`** |
| **3. Dynamic Query (Call 1 & Call 2)** — *"My tracking link says delivered..."* | `bypass_dynamic` | Yes (both) | `287` / `205`, `287` / `194` | `2.18`, `2.15` |
| **4. KB File Modified (`kb-002.yaml`)** | `miss` (invalidated) | Yes | `507` (re-retrieved) | — |

### Bonus: Supporting Daily Brew's Dubai Launch

To support **Dubai** (`AED` pricing, UAE delivery timelines, English/Arabic queries) without duplicating the application:
1. **Shared Core Engine:** Keep `optimized.py`, `cache.py`, `llm_client.py`, and medical/safety rules shared; accept a `market` parameter (`"in"` or `"ae"`).
2. **Regional Config (`config/markets/{in,ae}.json`):** Store currency (`INR`/`AED`), shipping thresholds, SLAs, support channels, and language codes (`en`/`hi-en` vs. `en`/`ar`).
3. **Layered Knowledge Base:** Share universal product/health science (`kb/shared/*.yaml`) while isolating regional SKUs, `AED` pricing, and delivery windows in `kb/markets/ae/*.yaml` (`en` + `ar`).
4. **Scoped Retrieval & Caching:** Index `KBRetriever` and isolate `cache.py` keys by `(market, language, kb_hash)` so AED and INR policies never cross-contaminate.
5. **RTL UI Support:** Toggle `dir="rtl"` when serving Arabic chat replies while keeping mixed LTR SKUs/prices (`AED 45`) readable.

---

## Part A: JSON-Driven Storefront & Live Integration

Built inside [FRONTEND/](FRONTEND/) with **zero React/Node build step** and served directly by [server.py](server.py):

### Implemented Storefront Features
- **100% JSON Product Catalog (`FRONTEND/data/products/*.json`):** Six products across Cold Brew, Coffee Beans, and Instant Coffee (`classic-cold-brew`, `hazelnut-cold-brew`, `mocha-cold-brew`, `original-roast-beans`, `dark-roast-beans`, `classic-instant-coffee`), all rendered via one reusable template ([product.html](FRONTEND/product.html)`?product=<id>`):
  - **Product 1 (`classic-cold-brew`):** *Daily Brew Classic Cold Brew, 200 ml × 6 pack* — **`₹540`** (MRP `₹600`, `10% OFF · Save ₹60`), `3` benefits, ingredients, serving instructions, `4` FAQs, and customer reviews.
  - **Product 2 (`hazelnut-cold-brew`):** *Daily Brew Hazelnut Cold Brew* — **`₹580`** (MRP `₹650`, `11% OFF · Save ₹70`), loaded dynamically from its own JSON via the exact same template.
- **IST Date-Gated Offer Banner ([offer.json](FRONTEND/data/config/offer.json) + [banner.js](FRONTEND/static/js/banner.js)):** Renders `"Flat 15% off with code BREW15"` inside the `+05:30` IST start/end window, auto-hides cleanly when disabled/invalid/expired, and supports `?today=YYYY-MM-DD` for instant QA.
- **Mobile-First Responsive UX:** Verified with `0` horizontal overflow at `375px` mobile, `768px` tablet, and `1280px` desktop, clean extensionless routes (`/`, `/shop`, `/product`, `/auth`, `/cart`, `/checkout`, `/contact`), sliding single-viewport Sign-In/Sign-Up with customer Mobile Number capture, Cart Drawer (`₹499` free delivery bar), and live **Brew Buddy** chat integration.

### Bonus: Safe Release Plan on a Live Store

1. **Preview & Staging:** Deploy new product/offer JSONs and `FRONTEND/` updates to an isolated staging preview URL first; verify `?today=YYYY-MM-DD` boundary dates (before start, active, after end) and test `product?product=...` rendering before pointing production traffic.
2. **Pre-Release Automated & Responsive Checks:** Run `pytest -v`, `python verify_results.py --check-readme`, and browser checks at `375px` mobile + `1280px` desktop confirming zero horizontal scroll, `0` console/network errors, and live `/api/chat` responses.
3. **Instant Rollback:**
   - *Offer Emergency Off:* Set `"enabled": false` in [offer.json](FRONTEND/data/config/offer.json) — hides the banner immediately on next load without touching server or JS code.
   - *Code Rollback:* Run `git revert <commit>` or switch the static asset pointer back to the previous release tag; `server.py` and Part B chatbot routes remain unaffected.

---

## AI Workflow & Submission Artifacts

- **[AGENTS.md](AGENTS.md):** Engineering conventions, safety guardrails, and standard verification commands used with AI tools.
- **[AI_NOTES.md](AI_NOTES.md):** Three real AI mistakes caught during development (auth `[hidden]` bug + banner start date, SVG wave notch + GSAP pin collision + marquee gap, unformatted chat Markdown + missing server deps + Q05/Q14 misses) and the independent decision to drop React/Vite for build-free HTML/CSS/JS under FastAPI.
- **[ai-logs/](ai-logs/README.md):** Secret-sanitized transcripts (`101` records across `37` user prompts) exported in [ai-logs/session_summary.md](ai-logs/session_summary.md) and [ai-logs/session_transcript_sanitized.jsonl](ai-logs/session_transcript_sanitized.jsonl).

---

## Limitations & Next Steps (With Another Week)

### Current Limitations
- **Reasoning-token overhead:** `openai/gpt-oss-120b` includes reasoning tokens in `output_tokens` (`102–500` even for short answers).
- **Lexical retrieval & regex bypass gaps:** Pure Romanized Hinglish without English anchors can miss TF-IDF matches, and Q14 (`"placing an order"`) slipped past regex dynamic-bypass checks during the eval run.

### With Another Week
1. Add safety-bullet enforcement in prompt formatting so non-consumption warnings (`kb-015` / Q05) are never omitted.
2. Expand dynamic-bypass intent detection (`"placing an order"`, `"old address"`, order-status classification) and tune `reasoning_effort`.
3. Add **Part C** customer support tooling (`orders.csv`, `tickets.csv`, SQLite phone/order lookup & suggested agent replies) building on the Mobile Number already captured at Sign-In/Checkout.
4. Optionally add simple-FAQ model routing (`llama-3.1-8b-instant`) alongside existing `openai/gpt-oss-120b` handling.
