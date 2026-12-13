# AI_NOTES.md — Engineering Review, Caught AI Mistakes & Independent Decisions

This note documents real issues introduced by AI assistance during development of **Daily Brew** (Part B + Part A + FastAPI integration), how each was caught and resolved, plus independent architectural decisions made against AI suggestions.

---

## 1. Three AI Mistakes Caught and Fixed

### Mistake 1: Stacked Auth Forms & Stale Future Offer Date (`auth.html`, `offer.json`)
- **What the AI got wrong:**
  1. In `FRONTEND/auth.html`, the AI added inline `style="display:flex"` onto `#signUpPane`, which overrode the browser's `[hidden]` attribute (`display: none`) and caused both **Sign In** and **Sign Up** forms to stack vertically on top of each other, overflowing an `800px` laptop screen.
  2. In `FRONTEND/data/config/offer.json`, the AI set `startDate` to `2026-12-01T00:00:00+05:30` matching a simulated harness timestamp—which caused the offer banner to hide completely on real local machine clocks earlier than December 2026.
  3. On `auth.html`, floating labels inside empty fields and browser autocomplete looked like prefilled values before typing.
- **How it was caught:** Live visual inspection across `1280×800` desktop and local browser checks (`BREW15` banner missing on load, Sign Up visible beneath Sign In).
- **How it was fixed:** Added global `[hidden] { display: none !important; }` in `base.css`, rebuilt the Auth UI with a fixed-height horizontal sliding track (`translateX(-50%)`) and clean top-labeled un-prefilled inputs (`autocomplete="off"`, form `.reset()`), hid the footer cleanly on `/auth`, and updated `offer.json` dates (`2025-01-01` → `2027-01-31` `+05:30`) while keeping `?today=YYYY-MM-DD` date hiding verified.

### Mistake 2: Hero Wave Right-Edge Notch, Pin Collision & Marquee Seam (`base.css`, `pages.css`, `motion.js`)
- **What the AI got wrong:**
  1. The AI applied `svg { max-width: 100%; }` globally in `base.css` while translating `.wave-divider svg` horizontally (`-6%`)—forcing a visible brown rectangular cutout along the right viewport edge.
  2. Combining `html { scroll-behavior: smooth; }` with `Lenis`, `body { overflow-x: hidden; }`, and GSAP `ScrollTrigger.create({ pin: true })` caused `#brewStoryBand` to pin at `top: 72px` right underneath the `129px` fixed header+banner and cut off Stage 04 off the bottom of an `800px` screen.
  3. `#marqueeTrack` had `gap: 32px` between 2 spans while animating `xPercent: -50`, creating a spacing jump after `"CHILLED DELIVERY •"`.
- **How it was caught:** Live DOM bounding-box and scroll testing at `1280×800` and `375×812`.
- **How it was fixed:** Replaced `overflow-x: hidden` with `overflow-x: clip`, removed conflicting native `scroll-behavior: smooth`, replaced the GSAP pin lock with native CSS `position: sticky` on `.brew-morph-stage`, built a `200%` `max-width: none` 2-cycle SVG wave, and switched `#marqueeTrack` to 4 uniformly padded spans with `gap: 0`.

### Mistake 3: Unformatted Markdown Asterisks in Chat, Missing Dependencies & Honest Quality Catch (`chat.js`, `requirements.txt`, `optimized.py`)
- **What the AI got wrong:**
  1. Early `requirements.txt` omitted `fastapi`, `uvicorn`, and `pydantic` even though `server.py` imported them, which would fail a judge running `uvicorn server:app` in a fresh `venv`.
  2. `chat.js` rendered raw `textContent`, displaying literal `**bold**` asterisks and dense developer telemetry (`cost`, `route`, `kb_ids`) inside customer chat bubbles.
  3. During Part B evaluation, `optimized.py` retrieved `kb-015` on **Q05** (*angry leaking bottle complaint*) and gave an empathetic refund answer—but omitted `kb-015`'s safety warning not to consume damaged bottles, and `cache.py`'s regex missed `"placing an order"` in **Q14**.
- **How it was caught:** Manual 30-answer grading against `eval/expected.md`, live chat testing, and environment audit prior to final packaging.
- **How it was fixed:** Added complete bounded dependencies to `requirements.txt` + `requirements-lock.txt`, implemented HTML-escaped Markdown formatting (`formatChatMarkdown`) with a collapsible responsive expand button and clean `Response time` display in `chat.js`, and honestly graded **Q05 as `BAD` (`14/15` vs Baseline `15/15`)** in `eval/manual_scores.md` instead of inflating scores or mutating evaluation data after seeing results.

---

## 2. Independent Decision Made Against the AI's Suggestion

### Decision: Switching From Vite + React (`part-a-frontend/`) to Build-Free Vanilla HTML/CSS/JS Mounted in `server.py`
- **What the AI initially built:** Following standard SPA habits, the AI first scaffolded a standalone React + Vite + Node project (`part-a-frontend/`) with separate dev ports (`5173`), separate npm dependency trees, and cartoon vector placeholders.
- **Why I overruled it:**
  1. Requiring judges to install a specific Node.js/npm version and run two separate servers (`npm run dev` + Python) creates cross-machine version friction and slows down the `<5`-minute evaluation requirement.
  2. Serving `FRONTEND/` directly from FastAPI (`server.py`) inside a single Python virtual environment (`.venv`) gives judges **one command** to launch both the Part A storefront and live Part B Brew Buddy API on `http://127.0.0.1:8000`.
  3. Replacing vector placeholders with lightweight WebP studio product photography (`14–24 KB`), adding a **Mobile Number** field in Sign-In/Sign-Up for realistic D2C checkout, and switching to clean extensionless URLs (`/shop`, `/product`, `/auth`) produced a cleaner storefront that is easier to inspect and explain in a live interview.
