# Daily Brew – Knowledge Base Coverage Summary

Overview of all **17 KB entries** (`kb-001` to `kb-017`), the customer intent each entry resolves, key lexical terms for TF-IDF + cosine similarity retrieval, and why each entry is included.

| ID | Topic | Customer Problem Solved | Key Search Terms | Inclusion Rationale |
| :--- | :--- | :--- | :--- | :--- |
| `kb-001` | `storage` | How to store opened cold brew and opened coffee beans | `refrigerated`, `2-6°C`, `7 days`, `airtight`, `4 weeks` | **Original PDF entry** (preserved verbatim) |
| `kb-002` | `brewing` | How to make cold brew coffee at home | `coarse-ground`, `1 part`, `8 parts`, `12-16 hours`, `strain` | **Original PDF entry** (preserved verbatim) |
| `kb-003` | `health-safety` | Medical, pregnancy, heart, and medication safety queries | `pregnancy`, `heart conditions`, `medication`, `doctor` | **Original PDF entry** (preserved verbatim) |
| `kb-004` | `orders` | Standard dispatch/delivery window and order status handover | `1-2 business days`, `3-7 business days`, `pin code`, `order number` | **Original PDF entry** (preserved verbatim) |
| `kb-005` | `caffeine` | Exact caffeine in 200 ml cold brew vs. 1 cup instant coffee | `150 mg`, `60 mg`, `200 ml`, `instant coffee` | **Original PDF entry** (preserved verbatim) |
| `kb-006` | `product-selection` | Deciding between cold brew, coffee beans, and instant coffee | `product comparison`, `no coffee maker`, `ready to drink`, `beginner` | Reduces pre-purchase hesitation for new buyers |
| `kb-007` | `product-details` | Flavors, added sugar, vegan/dairy-free, chicory, roast, serving | `classic`, `hazelnut`, `sugar`, `vegan`, `arabica`, `chicory free` | Answers ingredient and dietary questions before checkout |
| `kb-008` | `brewing-guidance` | Making instant coffee (hot/iced) and brewing beans (French press, pour-over, moka) | `instant coffee`, `iced`, `french press`, `pour over`, `1:15`, `bitter` | Covers non-cold-brew preparation omitted by `kb-002` |
| `kb-009` | `storage-shelf-life` | Unopened bottle shelf life, ambient transit, clumping, spoilage | `unopened`, `expiry`, `60 days`, `clumping`, `broken seal`, `spoiled` | Complements `kb-001` without repeating opened-item rules |
| `kb-010` | `caffeine-details` | Bean-brewed caffeine, decaf availability, lowering cup strength | `decaf`, `beans caffeine`, `95-120 mg`, `dilute`, `mild` | Prevents LLM guessing on decaf and bean caffeine |
| `kb-011` | `shipping-delivery` | Shipping cost, free-delivery threshold, couriers, late parcels | `shipping fee`, `₹499`, `Delhivery`, `BlueDart`, `courier delay` | Answers pre-checkout fee questions and delay escalations |
| `kb-012` | `order-tracking` | Tracking links, AWB status, and missing/"delivered" parcels | `where is my order`, `hasn't arrived`, `delivery status`, `AWB`, `track` | High-frequency WISMO intent with distinct tracking keywords |
| `kb-013` | `order-cancellation` | Cancelling an order or changing address before/after dispatch | `cancel order`, `change address`, `modify`, `packed`, `refuse delivery` | Separates pre-dispatch edits from post-dispatch rules |
| `kb-014` | `returns-refunds` | Perishable return eligibility, refund rules, payout timelines | `return policy`, `refund timeline`, `5-7 business days`, `COD refund` | Sets clear expectations on food hygiene and refund SLAs |
| `kb-015` | `damaged-incorrect-orders` | Leaking bottles, broken seals, wrong flavor, missing items | `leaking`, `damaged`, `wrong item`, `missing product`, `replacement` | Gives clear 48-hour photo-evidence workflow for defects |
| `kb-016` | `offers-discounts` | Active promo codes, bundle savings, checkout code issues | `coupon`, `promo code`, `BREW10`, `BREW15`, `bundle`, `combine` | Prevents wrong coupon promises or stacking claims |
| `kb-017` | `payment-support` | Payment modes, COD limits/fee, failed debits, double charges | `payment failed`, `debited`, `charged twice`, `UPI`, `COD`, `UTR` | Resolves anxious billing/UPI failures quickly |
