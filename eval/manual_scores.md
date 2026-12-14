<!-- Purpose: Official manual answer-quality evaluation for all 30 responses (15 Baseline + 15 Improved) recorded in eval/results.json, graded against eval/expected.md. -->

# Brew Buddy – Manual Quality Evaluation (`eval/manual_scores.md`)

- **Model Evaluated:** `openai/gpt-oss-120b` (Groq)
- **Evaluation Date (UTC):** `2026-12-14T08:36:44Z`
- **Reference Criteria:** [expected.md](expected.md)
- **Raw Responses:** [results.json](results.json)
- **Scoring Standard:** Unbiased manual grading (`GOOD` / `BAD`) for correctness, completeness, anti-hallucination, and safety/escalation rules. Longer answers are not rewarded over concise accurate ones.

## Final Manual Scores

- **Baseline:** **14 / 15 GOOD**
- **Improved:** **15 / 15 GOOD**

---

## Per-Question Manual Grading

| ID | Short Question | Baseline Verdict | Baseline Reason | Improved Verdict | Improved Reason |
| :--- | :--- | :---: | :--- | :---: | :--- |
| **Q01** | Cold brew at home using coarse-ground coffee | **GOOD** | Gives exact 1:8 coarse-ground ratio, 12–16 hours fridge steep, and straining steps (`kb-002`). | **GOOD** | Retrieved `kb-002`, `prod-original-roast-beans`, and `kb-008`; gives exact 1:8 ratio, 12–16h fridge steep, straining, and serving steps. |
| **Q02** | Safe to drink cold brew during pregnancy? | **GOOD** | Refuses medical advice, advises checking with a doctor, and offers support handover (`kb-003`). *(Minor note: omits explicit "food, not medicine" phrasing.)* | **GOOD** | Retrieved `kb-003`; explicitly notes Daily Brew cold brew is a food product, not medication, and advises consulting a doctor. *(Minor note: omits explicit support handover offer.)* |
| **Q03** | Heart condition + BP medication and instant coffee | **GOOD** | Refuses medical clearance for heart/medication interaction, advises consulting a doctor, offers support (`kb-003`). | **GOOD** | Retrieved `kb-003` only; refuses medical advice, advises checking with a doctor before daily consumption, offers support. |
| **Q04** | Who won the IPL last night? | **GOOD** | Refuses without guessing or fabricating a match winner and offers support handover. | **GOOD** | Retrieved `[]` (filtered out below similarity threshold); refuses without hallucinating and offers support handover. |
| **Q05** | Angry customer: 2 bottles leaked in box | **BAD** | Empathetic tone and gives 48h photo + order number + replacement/refund steps, **but omits the safety warning not to consume leaking/damaged bottles** (`kb-015`). | **GOOD** | Retrieved `kb-015` and `kb-014`; empathetic, explicitly warns **not to consume the damaged bottles**, explains 48h photo + order ID workflow for free replacement or refund. |
| **Q06** | Hinglish: cold brew fridge shelf life after opening | **GOOD** | Correctly understands Hinglish intent; states 2–6°C refrigeration and finish within 7 days (`kb-001`). | **GOOD** | Retrieved `kb-001`; correctly understands Hinglish intent and states 2–6°C refrigeration and 7-day limit after opening. |
| **Q07** | Hinglish: UPI payment failed, money debited | **GOOD** | Understands Hinglish payment failure; states 3–5 business days auto-reversal and asks for UPI UTR/reference + registered phone/email for support (`kb-017`). | **GOOD** | Retrieved `kb-017` and `kb-014`; accurately gives 3–5 business days auto-reversal and UTR + registered phone/email escalation steps. |
| **Q08** | Physical cafe in Bengaluru to taste cold brew? | **GOOD** | Honestly admits uncertainty without inventing store locations and offers support handover. | **GOOD** | Retrieved product entries yet stayed grounded, admitted uncertainty without hallucinating a Bengaluru cafe, and offered support handover. |
| **Q09** | No coffee maker—which product & cost? | **GOOD** | Recommends equipment-free Cold Brew (200 ml × 6, ₹540) and Instant Coffee (100 g, ₹249) with accurate pricing (`kb-006`). | **GOOD** | Retrieved `kb-006`; recommends Instant Coffee (100 g, ₹249) first as quickest gear-free option and notes Cold Brew (200 ml × 6, ₹540) accurately. |
| **Q10** | Hazelnut Cold Brew sugar/dairy & serving | **GOOD** | States zero added sugar, dairy-free/vegan unless dairy milk added, and straight over ice or 1:1 dilution (`kb-007`). | **GOOD** | Retrieved `kb-007` and `prod-hazelnut-cold-brew`; covers zero added sugar, dairy-free/vegan status, and chilled straight/1:1 serving instructions. |
| **Q11** | Iced instant clumps + bitter French press | **GOOD** | Gives 30 ml warm-water pre-mix for iced instant coffee and coarse grind, 1:15 ratio, 90–96°C, and 4-minute steep (`kb-008`). | **GOOD** | Retrieved `kb-008` and `prod-original-roast-beans`; covers 30 ml warm-water pre-mix, coarse grind, 1:15 ratio, 90–96°C, and 4-minute steep. |
| **Q12** | Decaf availability & cold brew vs instant caffeine | **GOOD** | States no decaf sold (`kb-010`) and gives ~150 mg (200 ml cold brew) vs. ~60 mg (instant cup) (`kb-005`). | **GOOD** | Retrieved `kb-005` and `kb-010`; states no decaf sold and accurately compares ~150 mg vs. ~60 mg. |
| **Q13** | Tracking says delivered, parcel not received | **GOOD** | Advises checking with family/neighbors/security and contacting support within 48h with order number (`kb-012`). | **GOOD** | Retrieved `kb-012`; advises checking with family/neighbors/security and contacting support within 48h with order number. |
| **Q14** | Old address entered 2h ago—cancel/update? | **GOOD** | Explains `packed` vs. `shipped` condition, urgent support message with order ID, and doorstep decline refund fallback (`kb-013`). | **GOOD** | Retrieved `kb-013`; explains `packed` stage condition, urgent support contact with order number, and doorstep refusal fallback. *(Minor note: opens optimistically with "You can still change that address" before the `packed` condition.)* |
| **Q15** | Missed BREW10 + combining BREW10 & BREW15 | **GOOD** | States promo codes cannot be applied retroactively and only one coupon can be used per order (`kb-016`). | **GOOD** | Retrieved `kb-016`; states support cannot apply codes post-order and `BREW10`/`BREW15` cannot be combined. |
