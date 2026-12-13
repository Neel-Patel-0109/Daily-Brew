# Daily Brew – Knowledge Base Policy & Catalog Assumptions

This document separates **facts given in the assignment PDF** from **proposed fictional policies** introduced in `kb-006.yaml` through `kb-017.yaml` to give Brew Buddy realistic, internally consistent D2C coverage.

> **Important Baseline Compatibility Note (`glob.glob("kb/*")`):**
> The starter `baseline.py` loads `sorted(glob.glob("kb/*"))`, which matches *all* files inside `kb/` (not just `.yaml` files). Keeping `KB_ASSUMPTIONS.md` and `KB_COVERAGE.md` inside `kb/` satisfies the Step 1 deliverables path, but when implementing Step 2 (`baseline.py`), we should either exclude `.md` documentation files from `load_kb()` or relocate these two docs outside `kb/` so the baseline prompt is not artificially inflated by internal documentation.

---

## 1. Facts Directly Grounded in the Assignment PDF

- **Core KB rules (`kb-001` to `kb-005`):**
  - Cold brew refrigeration at `2–6°C`; finish within `7 days` once opened; store beans in an airtight container away from sunlight and use within `4 weeks` of opening (`kb-001`).
  - Home cold brew recipe: `1 part` coarse-ground coffee to `8 parts` cold water, fridge steep `12–16 hours`, then strain (`kb-002`).
  - Health safety: Daily Brew products are food, not medicine; refer pregnancy, heart conditions, or medication questions to a doctor; never give medical advice (`kb-003`).
  - Orders: ship in `1–2 business days`, delivery in `3–7 business days` by pin code; ask for order number and hand over to support for order status (`kb-004`).
  - Caffeine: `200 ml` cold brew bottle ≈ `150 mg` caffeine; `1 cup` instant coffee ≈ `60 mg` caffeine (`kb-005`).
- **Brand, SKU, Courier, and Promo Cues Referenced Elsewhere in the PDF (Parts A & C):**
  - Product formats: Cold Brew (`200 ml x 6 pack`, ₹540 sale price / ₹600 MRP; Classic & Hazelnut flavors), Coffee Beans (`250g` at ₹399 based on `Beans 250g x2 = 798`), Instant Coffee (₹249 based on `Instant Coffee x3 = 747`).
  - Couriers & Order IDs: `Delhivery` and `BlueDart`; order ID format like `DB10231`; statuses `packed`, `shipped`, `delivered`, `returned`.
  - Promo code example: `BREW15` (15% off).

---

## 2. Proposed Fictional Policies (Assumed for Consistency)

These policies are **fictional assumptions** created solely for this simulated D2C brand and require confirmation before any real-world use:

| Entry | Assumed Policy / Detail | Rationale |
| :--- | :--- | :--- |
| `kb-006` | Instant coffee sold as `100g` jar at ₹249; Cold Brew 6-pack highlighted as ready-to-drink low-acidity choice | Matches PDF ₹249 unit price and gives clear beginner selection guidance |
| `kb-007` | Classic & Hazelnut cold brew use 100% roasted Arabica, zero added sugar, dairy-free/vegan; Instant Coffee is 100% freeze-dried coffee with no chicory; Beans are medium-dark roast 100% Arabica | Common customer pre-purchase questions (sugar, milk, chicory, flavor) |
| `kb-008` | Instant coffee serving: `1 tsp (~2 g)` in `150–180 ml` liquid; Beans hot brew ratio `1:15` at `90–96°C` | Standard specialty coffee brewing guidance complementing `kb-002` |
| `kb-009` | Unopened chilled cold brew shelf life `60 days` from manufacture; insulated ambient shipping for short transit; Instant Coffee shelf life `12 months` unopened / `3 months` opened | Covers shelf-life and spoilage questions without repeating `kb-001` |
| `kb-010` | Brewed bean cup (`200 ml`) ≈ `95–120 mg` caffeine; no decaf SKU currently sold; dilution option (`100 ml` cold brew ≈ `75 mg`) | Prevents hallucination on decaf requests and complements `kb-005` |
| `kb-011` | Free shipping at `₹499+`; flat `₹49` shipping fee below `₹499`; pan-India serviceable pin codes via Delhivery/BlueDart | Standard Indian D2C shipping fee structure aligned with ₹540 6-pack pricing |
| `kb-012` | SMS/email AWB tracking sent upon dispatch; 48-hour window to report "marked delivered but not received" | Actionable self-service tracking steps before support handover |
| `kb-013` | Cancellation/address edit allowed while order is `packed` (typically within `12 hours`), not after `shipped`; customer may decline doorstep delivery if already dispatched | Aligns directly with Part C order statuses (`packed` / `shipped`) |
| `kb-014` | Perishable food/beverage items cannot be returned for taste/change of mind; refunds take `5–7 business days` to original payment method (or store credit); COD refunds via UPI/bank details | Standard Indian D2C food hygiene and refund SLA |
| `kb-015` | `48-hour` window to submit photos of outer box, label, and damaged/leaking/wrong/missing items for free replacement or full refund without returning broken bottles | Practical cold-brew bottle breakage/leakage resolution |
| `kb-016` | `BREW10` (10% off first order) and `BREW15` (15% off carts `₹799+`), 1 code per order, no stacking or retroactive application | Makes promo troubleshooting consistent with PDF's `BREW15` cue |
| `kb-017` | UPI, cards, net banking, wallets + COD up to `₹3,000` (`₹30` COD fee); failed debit auto-reversal in `3–5 business days`; UTR/reference needed for escalation | Standard Indian e-commerce payment & failed-UPI handling |
