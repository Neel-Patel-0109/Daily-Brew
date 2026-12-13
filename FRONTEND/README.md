# Daily Brew Storefront (`FRONTEND/`)

Plain HTML5, CSS3, and vanilla ES-module JavaScript storefront served statically by the repository's FastAPI application (`server.py`) with **no React and no Node/Vite build step**.

## Folder Layout

```text
FRONTEND/
├── assets/
│   ├── auth-panel.webp          # 46 KB WebP coffee image for auth panel
│   ├── hero-poster.webp         # 72 KB preloaded poster image
│   └── hero.webm                # 2.38 MB muted hero coffee loop
├── data/
│   ├── config/
│   │   └── offer.json           # Active offer banner configuration (IST +05:30)
│   └── products/
│       ├── index.json           # Display ordering for catalog & API
│       ├── classic-cold-brew.json
│       ├── hazelnut-cold-brew.json
│       ├── berry-cold-brew.json
│       ├── original-roast-beans.json
│       ├── dark-roast-beans.json
│       └── classic-instant-coffee.json
├── static/
│   ├── css/
│   │   ├── tokens.css           # Palette variables, clamp() scales, 8px spacing
│   │   ├── base.css             # Reset, focus states, buttons, grain, reduced-motion
│   │   ├── components.css       # Banner, navbar, SVG stage, cart, chat widget, footer
│   │   └── pages.css            # Sliced intro, hero, Brew-to-Bottle story, masonry, auth
│   └── js/
│       ├── auth.js              # Demo-only localStorage customer sign-in/sign-up
│       ├── banner.js            # JSON offer banner + IST + ?today=YYYY-MM-DD test override
│       ├── cart.js              # Cart drawer, ₹499 free delivery bar, fly-to-cart clone
│       ├── chat.js              # Bottom-left Brew Buddy widget -> POST /api/chat
│       ├── motion.js            # Pinned Lenis + GSAP ScrollTrigger choreography
│       ├── packs.js             # Inline SVG bottles, tins & sachets colored by product JSON
│       └── render.js            # Shared shell + data-driven page renderers
├── index.html
├── shop.html
├── product.html
├── brew-guide.html
├── about.html
├── contact.html
├── auth.html
├── cart.html
├── checkout.html
└── README.md
```

## How to Run

From the repository root (`Daily Brew/`):

```powershell
python server.py
```

Or via Uvicorn directly:

```powershell
uvicorn server:app --host 127.0.0.1 --port 8000
```

Then open `http://127.0.0.1:8000/`. Ensure `.env` has a valid `GROQ_API_KEY` for live Brew Buddy responses in `POST /api/chat`.

## How to Add a New Product (Zero HTML/JS Edits Needed)

1. Create a new JSON file inside `FRONTEND/data/products/<your-id>.json` with `id`, `name`, `shortName`, `subtitle`, `category`, `packType` (`"bottle"`, `"tin"`, or `"sachet"`), `accent`, `price`, `mrp`, `packColors`, `3` benefits, `ingredients`, `howToServe`, `4` FAQs, and `reviews`.
2. Append `"<your-id>"` to `FRONTEND/data/products/index.json`.
3. Refresh `/shop.html` or open `/product.html?product=<your-id>`—the reusable template renders the pack SVG, savings %, benefits, FAQs, and Brew Buddy prompt automatically.

## How Offer Banner Dates & `?today=` Work

- Edit `FRONTEND/data/config/offer.json` using ISO 8601 India Standard Time (`+05:30`) timestamps for `startDate` and `endDate`, plus `"enabled": true`.
- `banner.js` hides the banner cleanly whenever `enabled !== true`, `now < startDate`, `now >= endDate`, or the config fails to load.
- Test date boundaries without waiting:
  - Active date check: `http://127.0.0.1:8000/?today=2026-12-15`
  - Expired/outside-window check: `http://127.0.0.1:8000/?today=2024-11-15` or `?today=2027-02-15`

## Safe Release Plan (Live Storefront Bonus)

1. **Preview & Staging**: Deploy changes first to an isolated staging preview URL. Verify `?today=YYYY-MM-DD` date transitions for `offer.json`, confirm both `classic-cold-brew` (`₹540` / `₹600`) and `hazelnut-cold-brew` render from JSON, and verify `POST /api/chat` in Baseline and Improved modes.
2. **Pre-Release Testing**: Check responsive layout at `375px` and `1280px` with zero horizontal scroll (`scrollWidth <= innerWidth`), zero console/network errors, and confirm `pytest -v` passes for Part B.
3. **Instant Rollback**:
   - **Offer Banner Emergency Off**: Set `"enabled": false` in `FRONTEND/data/config/offer.json` (takes effect immediately on page load with zero code redeploy).
   - **Code Rollback**: Revert the single isolated `FRONTEND/` commit (`git revert <sha>`) or repoint static hosting back to the previous immutable asset tag without disturbing backend APIs.

## How to Test Mobile (`375px`)

1. Open Chrome/Edge DevTools (`F12`) and toggle Device Toolbar (`Ctrl+Shift+M`).
2. Set width to `375px` (also check `360px`, `414px`, `768px`, `1024px`, `1280px`).
3. Verify:
   - Zero horizontal overflow (`document.documentElement.scrollWidth <= window.innerWidth`).
   - Mobile hamburger drawer opens full-screen, touch targets are `>= 44px`, and Shop switches to the horizontal snap carousel.
   - On `product.html`, the bottom-left Brew Buddy FAB sits cleanly above the sticky mobile `Add to Bag` bar and opens as a full-width bottom sheet.
