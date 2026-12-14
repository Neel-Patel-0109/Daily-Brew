# AI_NOTES.md — Engineering Review, Caught AI Mistakes & Independent Decisions

This note documents real issues introduced by AI assistance during development of **Daily Brew** (Part B + Part A + FastAPI integration), how each was caught and resolved, plus an independent architectural decision made against the AI's suggestion.

---

## 1. Three AI Mistakes Caught and Fixed

### Mistake 1: Stacked Auth Forms, Stale Offer Window & Drift-Prone Banner Logic (`auth.html`, `offer.json`, `banner.js`)
- **What the AI got wrong:**
  1. In `FRONTEND/auth.html`, the AI added inline `style="display:flex"` onto `#signUpPane`, overriding HTML `[hidden]` (`display: none`) and causing **Sign In** and **Sign Up** to stack vertically and overflow an `800px` viewport.
  2. In `FRONTEND/data/config/offer.json`, the AI initially hardcoded a simulated future `startDate` (`2026-12-01+05:30`) that hid the promotional banner on current local clocks, and kept a manual dismiss `×` button instead of a live countdown synchronized to `endDate`.
- **How it was caught:** Live visual inspection at `1280×800` and browser testing across local machine clocks and page reloads.
- **How it was fixed:** Added `[hidden] { display: none !important; }` in `base.css`, rebuilt the auth card with a horizontal sliding track (`translateX(-50%)`) and clean blank fields (`autocomplete="off"`), removed the banner `×` button in `render.js`, configured `offer.json` for `2025-01-01T00:00:00+05:30` → `2026-12-26T23:59:59+05:30` (`12`-day remaining window), and computed `endMs - currentTimeMs` every second in `banner.js` so the `DDd HHh MMm SSs` timer never drifts across page reloads and auto-hides cleanly when reaching `0` (verified via `?today=` and `?now=` overrides).

### Mistake 2: Hero Wave Notch, Pin Collision, Marquee Seam & Mismatched Chat Alignment (`base.css`, `pages.css`, `components.css`, `motion.js`)
- **What the AI got wrong:**
  1. Applying `svg { max-width: 100%; }` globally in `base.css` while shifting `.wave-divider svg` horizontally created a visible cutout along the right viewport edge.
  2. Combining `html { scroll-behavior: smooth; }`, `Lenis`, `body { overflow-x: hidden; }`, and GSAP `ScrollTrigger.create({ pin: true })` caused `#brewStoryBand` to collide under the fixed header and clip Stage 04 off the bottom of the screen.
  3. `#marqueeTrack` had `gap: 32px` on a `-50%` loop, leaving a visual jump every cycle.
  4. When moving the floating Brew Buddy launcher to the right corner, moving `.chat-fab` independently left `#chatPanel` opening on the opposite (left) side, and initial customer UI exposed internal `Baseline` / `Improved` switching controls.
- **How it was caught:** Live headless Chrome bounding-box checks and screenshot reviews at `1280×800` desktop and `375×812` mobile.
- **How it was fixed:** Switched to `overflow-x: clip`, replaced GSAP pinning with native CSS `position: sticky`, built a `200%` 2-cycle SVG wave and 4-span seamless marquee, aligned `.chat-anchor` to `right: var(--space-2)` / `right: var(--space-3)` with `align-items: flex-end` so `#chatPanel` opens flush above `#chatFab`, and removed customer-facing `Baseline`/`Improved` controls in `render.js` and `chat.js` so storefront chat runs strictly in `Improved` mode.

### Mistake 3: Missing Server Dependencies, Unformatted Markdown, Stale Catalog/Order Context & Honest Grading (`requirements.txt`, `chat.js`, `optimized.py`, `eval/manual_scores.md`)
- **What the AI got wrong:**
  1. Initial `requirements.txt` omitted `fastapi`, `uvicorn`, and `pydantic` needed by `server.py`.
  2. `chat.js` rendered raw `textContent`, displaying literal `**` Markdown asterisks and developer token/route telemetry to shoppers.
  3. Earlier `optimized.py` indexed only static `kb/*.yaml` files, leaving Brew Buddy unaware of exact storefront product prices/MRPs, active `offer.json` details, and explicit Customer Care contact channels, and on the initial `2026-12-13` evaluation pass **Improved** omitted `kb-015`'s *"do not consume leaking bottles"* safety warning on angry **Q05**.
- **How it was caught:** Clean `.venv` dependency audit, live `/api/chat` browser checks, and manual 30-answer grading against `eval/expected.md`.
- **How it was fixed:**
  - Pinned complete runtime dependencies in `requirements.txt` and `requirements-lock.txt`.
  - Added XSS-safe Markdown rendering (`formatChatMarkdown`) with a responsive expand toggle and clean `Response time` footer in `chat.js`.
  - Extended `optimized.py` (while leaving `baseline.py` and `kb/*.yaml` untouched) to dynamically load `FRONTEND/data/products/*.json`, `offer.json`, and Customer Care details (`support@dailybrew.example`, `+91 80 4123 7890`, `/contact`) with combined SHA-256 cache invalidation (`_compute_runtime_kb_hash`) and expanded dynamic bypass patterns (`cache.py`).
  - Graded honestly in `eval/manual_scores.md`: `14/15` vs `15/15` in the initial `2026-12-13` pass without altering questions/metrics, and **`15/15` (Improved) vs `14/15` (Baseline)** in the final `2026-12-14` evaluation where Baseline missed the **Q05** non-consumption warning.

---

## 2. Independent Decision Made Against the AI's Suggestion

### Decision: Replacing Vite + React (`part-a-frontend/`) With Build-Free Vanilla HTML/CSS/JS Mounted in `server.py`
- **What the AI initially built:** The AI first scaffolded a separate React + Vite + Node project (`part-a-frontend/`) requiring Node.js, `npm install`, and a second dev port (`5173`), paired with cartoon vector placeholders and mixed single/multipack product images.
- **Why I overruled it:**
  1. Asking reviewers to match Node/npm versions and run two servers slows down the assignment's `<5`-minute single-setup workflow.
  2. Serving `FRONTEND/` directly from FastAPI (`server.py`) inside a single Python `.venv` launches both the Part A storefront and live Part B Brew Buddy API in one command (`uvicorn server:app --host 127.0.0.1 --port 8000`).
  3. Replacing vector placeholders with lightweight compressed studio `.webp` photography across all `6` products (including a cohesive 6-pack carrier photo for **Mocha Cold Brew** matching **Classic** and **Hazelnut** 6-packs), capturing Mobile Number during Sign-In/Sign-Up, and keeping internal **Baseline** evaluations strictly server/CLI-side produced a cleaner customer-facing D2C storefront that is simpler to audit and defend in a live interview.
