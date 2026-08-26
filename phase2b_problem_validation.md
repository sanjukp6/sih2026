# Phase 2b — Problem Validation: WHY this PS exists, WHY it repeats, WHERE violations happen
**Status:** Complete ✅ | Evidence-based answers for judges' toughest questions

---

## Q1. "SIH 2025 already had this problem (SIH25057). Why again in 2026?"

**Answer: The problem GREW, the law CHANGED, and prior solutions didn't reach deployment grade.**

1. **The enforcement backlog exploded:** The Legal Metrology Department issued **997 notices to e-commerce platforms since 2020** (Union Minister Pralhad Joshi, Lok Sabha reply, March 2026). Escalating yearly: 38 notices (Oct–Dec 2020) → 232 (2021) → 178 (Jan–Jul 2022 alone). Manual checking cannot keep pace with crores of listings.
2. **The law itself changed AFTER SIH 2025:** Unit Sale Price rule 6(11) operative from 01.10.2022; **LMPC Amendment Rules 2026** added Rule 6(10A) — searchable country-of-origin filter on e-commerce, **w.e.f. 01.07.2026** (weeks before the hackathon). A 2025-built checker is already legally outdated. Our engine is versioned by scan date — built for exactly this churn.
3. **Prior attempts were prototype-grade:** CompliAI-class solutions do *presence checking* ("is MRP text somewhere in the image?") via cloud APIs. They miss the violations officers actually book people for: wrong font height (Rule 7 mm tables), blocked/crowded quantity zones (Rule 8 margins), illegal MRP-raising stickers (Rule 6(3)), wrong unit-price arithmetic (Rule 6(11)). None produce court-ready evidence files. None work offline in a warehouse.
4. **Govt uses SIH as its R&D pipeline:** repeating a PS means "we still haven't got a deployable solution — try again, better." That's an invitation, not a red flag.

## Q2. "Why hasn't the government built this itself?"

1. **Federal split:** Legal Metrology is administered by STATES (each has its own LMD, Controller, enforcement staff); Centre only coordinates via Dept. of Consumer Affairs. One central build can't simply roll out across 28+ state departments.
2. **Officer economics:** A handful of LMOs face millions of SKUs across kiranas, supermarkets, warehouses and platforms. Raids like Goa LMD's Patanjali drive (Nov 2024, goods seized, hotline for complaints) show the model is complaint-driven firefighting — sampling coverage is statistically tiny (32–80 packs per lot per Fifth Schedule).
3. **It's a genuinely hard CV problem:** measuring glyph heights in millimetres from arbitrary phone photos (curved bottles, glare, crumpled pouches) needs calibration R&D — not a typical govt IT procurement scope. Presence-checking was the easy 80%; geometry is where everyone stopped.
4. **Market proof the govt wants this:** Amazon India and Flipkart have begun deploying automated tools to flag listings with missing MRP/importer/origin (2026 seller advisories) — platforms themselves are now buyers of this capability. The Centre mandated origin-filters by July 2026. Demand-side is pulling; nobody owns the full-rulebook checker yet.

## Q3. "WHERE exactly are these rules violated?" (documented cases)

| Violation type | Rule | Real documented case |
|---|---|---|
| Missing/false **country of origin** on e-commerce | R6(1)(aa), R6(10) | DoCA notices to Amazon & Flipkart (Oct 2020); CCPA suo-motu action off National Consumer Helpline complaints; 997 cumulative notices |
| **Missing size declaration** on garments | R14 | **Vedant Fashions (Manyavar) paid ₹50,000 compounding fee** (settlement Mar 2026, violation found Dec 2025 at Varanasi outlet) — a live example of the exact Rule 32A flow our report generator automates |
| Non-compliant packaging at retail | Act §36 | Goa LMD raids on Patanjali outlets, Nov 2024 — seizures, ongoing drives "until violations eradicated" |
| Missing MRP / importer / origin on listings | R6(10) | 232 notices in 2021 alone (PIB); platforms now auto-suppressing non-compliant listings |
| Net-quantity shortfalls | §36(2) | Classic raid finding; Fifth/Sixth Schedule sample-test procedure exists precisely because this is endemic |

## Q2b. "Why hasn't the government implemented this itself?" (COMPLETE ANSWER)

1. **Technology timeline:** reliable OCR on real-world labels matured ~2020+, layout-understanding VLMs 2023+, on-device field-grade AI 2022–24. The enforcement backlog (997 notices) predates buildable technology.
2. **Federal structure:** Centre legislates, STATES enforce — no single owner can roll out nationally; needs 36 state adoptions.
3. **Govt IT competency boundary:** lm.doca.gov.in / eMaap are form-based registry systems; deep computer-vision products are outside standard govt IT procurement, and no commercial vendor product exists to procure (chicken-and-egg).
4. **SIH is the designated R&D channel:** problem statement repetition = deliberate open-innovation call until someone delivers deployment-grade quality.
5. **Interim strategy = burden-shifting:** CCPA notices + marketplace safe-harbour rules pushed checking onto platforms; Amazon/Flipkart now run their own partial flagging tools while field officers remain fully manual.
6. **VERIFIED Aug 2026:** zero tenders / pilots / EoIs exist anywhere in India for automated LM label verification. The lane is empty.
7. **Rising pressure:** Jan Vishwas Act 2023 decriminalization → compounding-route cases ↑ → paperwork per case ↑ → automation need grows yearly.

## Pitch-deck one-liner (use verbatim)

> "**997 enforcement notices, a brand-new 2026 amendment, and zero automated compliance tooling anywhere in the government stack.** Prior AI attempts only check if text EXISTS — we check whether declarations are present, correct, legible AND legally sized, offline, with court-ready evidence reports."

## Sources
- newsonair.gov.in — CCPA/Lok Sabha reply, 18 Mar 2026 (997 notices figure)
- pib.gov.in PRID 1843147 — yearly notice counts 2020–2022
- hindustantimes.com / businesstoday.in — Amazon-Flipkart notices Oct 2020
- consumeraffairs.gov.in CCPA press release — origin violations via NCH complaints
- scanx.trade — Vedant Fashions ₹50k compounding settlement
- heraldgoa.in — Patanjali raid Nov 2024
- medianama.com / harro.com — July 2026 origin-filter mandate
- launchrocket.in — Amazon/Flipkart automated LM-flagging of listings
