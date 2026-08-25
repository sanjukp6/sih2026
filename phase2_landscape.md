# Phase 2 — Landscape & Gap Analysis (PS 26034)
**Status:** Complete ✅ | Research date: Aug 2026

---

## 1. GOVERNMENT ECOSYSTEM (current state of enforcement)

| System | What it does | What it does NOT do |
|---|---|---|
| **lm.doca.gov.in** (Dept. of Consumer Affairs, LM Division) | Rule 27 registrations of manufacturers/packers/importers; model approvals u/s 22 | No label compliance checking whatsoever |
| **emaap.gov.in** ("e-Maap" centralized LM system) | Certification, verification, compliance monitoring of weights & measures | Focus is instruments, not packaged commodity declarations |
| **State portals** (e.g., emapan.karnataka.gov.in) | State LMD services | Same — registration/verification only |
| **Field enforcement** (Rules 19–21 workflow) | Manual sampling by Legal Metrology Officers: 32/80 packages per lot (Fifth Schedule), Seventh-Schedule data sheets, weighment tests | Fully manual, paper forms, complaint-driven, tiny officer-to-market ratio |

**Key insight:** The government stack handles *registration and instruments*. ZERO automated declaration-compliance capability exists anywhere in it. This is exactly the gap PS 26034 targets — our product slots in beside lm.doca.gov.in, not against it.

## 2. DIRECT COMPETITORS (prior art we must beat)

### 2.1 `legal-metrology-ocr-pipeline` (GitHub, yaswanthsetty)
- Stack: Surya OCR + Google Flan-T5 + YOLOv8 + Streamlit webcam capture
- Claims 20+ validation rules; honest metrics: **75% field-extraction success**, 85–95% OCR on clear labels
- **Missing:** font-size verification (mm), placement/margin checks (R8), contrast (R9), exemption gates, e-commerce mode, penalty mapping, rule versioning. No PDP area computation at all.

### 2.2 ⚠ SIH25057 (SIH 2025) — THE PRECEDENT: Team Code Nirvana WON
**Verified via LinkedIn posts (Dec 2025):** Team "Code Nirvana" (Heritage Institute of Technology; members Sourjya Saha, Srinjoy Roy, Aritra Dhar, Shinjan Paul, Shresth) were declared **WINNERS of SIH 2025** at the IIT Kharagpur Nodal Centre Grand Finale (12 Dec 2025) for SIH25057 — *"Legal Metrology Compliance Detector for E-Commerce"* issued by Ministry of Consumer Affairs.

**⚠ CRITICAL FINDING — SIH25057 was a HARDWARE-edition PS** (verified against official SIH 2025 PS list: category = Hardware). That is why the winning team's photos show physical devices/scanning rigs. **PS 26034 (ours) is SOFTWARE edition** — confirmed in SIH2026_Problem_Statements.pdf ("Soft").

**Hardware→Software pivot analysis (ministry learning between years):**
- 2025: MoCA asked for a device → teams spent effort on rig-building; deployment of physical units doesn't scale nationally
- 2026: PS reframed as pure "Software System ... by scanning products, images and labels" → phone/web-deployable, integrable with lm.doca.gov.in & platform APIs
- Pitch implication: "Last year proved the concept; this year delivers it as scalable software."

**What their win tells us:**
1. **Their scope = e-commerce listings detector** (+ required hardware rig). Our PS 26034 is BROADER: physical packs, labels AND listings + enforcement-official workflow. The physical-pack/geometry space was NOT deeply covered — it's open.
2. **Their battle scars (from their own post):** "hallucinations" (LLM extraction unreliability), "extraction faults", "logical bugs", system failures during 5-day finale. Confirms the #1 judging criterion: **extraction RELIABILITY beats feature count.**
3. **Winning pattern:** resilience narrative + working end-to-end demo + evaluator engagement ("evaluator-turned-mentor pushed us to think deeper"). Judges reward depth of understanding + polish under pressure.
4. `Ujjwal212004/CompliAI` below is a separate public repo from the same 2025 PS wave — representative of that year's typical approach (cloud VLM presence-checking), NOT necessarily the winner's build.
5. **Demo tactic worth stealing (no electronics needed):** phone stand + controlled lighting + printed ArUco calibration card = tangible "device feel" while staying pure software.

### 2.2a CompliAI (GitHub, Ujjwal212004) — representative SIH-2025 approach
- Stack: Gemini 2.5 Flash API (cloud), cascading rule-based → ML → LLM, Streamlit, feedback-loop ML training
- Validates ~7 mandatory fields (presence-based)
- **Missing:** everything geometric (fonts/placement), works only online (API dependency), no scope/exemption gates (false-positive prone), no inspector workflow, no offline mode

**⚠ Strategic implication:** A previous SIH problem statement (SIH25057) already produced CompliAI. Judges may have seen this class of solution before. We MUST differentiate beyond "upload image → Gemini says missing MRP" — that bar is now table stakes.

### 2.3 More open-source attempts (Sep 2025 wave)
- `Subhash-777/E-Commerce-Legal-Metrology-Compliance` — crawls Amazon/Flipkart pages, OCRs packaging images, rule-engine validation + dashboard
- `vanshsa1234-hub/Legal-Metrology-AI-Compliance-System` — full platform claim-set mirroring ours (officer dashboard, RBAC, evidence highlighting, e-commerce mode); README claims "Font & Readability Analysis" but **no benchmark numbers, no calibration methodology published** — appears to be pixel heuristics at best
- **Takeaway:** this is now a crowded idea space. Differentiation MUST be *verified* accuracy + mm-calibration rigor + rule-versioning depth, not feature lists.

## 2.4 PLATFORM-NATIVE ENFORCEMENT — how Amazon & Flipkart actually flag LM issues

**Method (as documented for sellers, Feb 2026):**
1. **Structured attribute gating:** Sellers must fill mandatory listing fields (country_of_origin, manufacturer/importer details, MRP, net quantity). Missing field = listing blocked at creation.
2. **Image-level automated checks:** CV/OCR pipelines scan product images at ASIN level to detect whether mandatory declarations APPEAR in imagery (MRP, importer name, origin). Flagged listings get suppressed without prior notice.
3. **Cross-validation:** declared attributes vs. what OCR finds in images — mismatches trigger review.
4. **Scope limits (our wedge):**
   - Presence-only: no font-size mm verification (Rule 7), no placement/margin math (Rule 8), no sticker legality (Rule 6(3)), no unit-price arithmetic (6(11))
   - Listing-mode only (R6(10)) — nothing for physical packs in a kirana/warehouse
   - Binary suppress/no-suppress: no graded severity, no evidence file, no compounding-sum mapping, no appeal-grade documentation
   - Black-box: sellers get flags, not rule-cited explanations
5. **Strategic implication:** platforms validate the market AND leave the deep-compliance space open. We complement them (and could one day BE their checking layer); we don't compete head-on with catalogue moderation.

### 2.5 Commercial & adjacent players

| Player | Scope | Why they don't solve PS 26034 |
|---|---|---|
| **LabelVeda** | AI FSSAI label compliance (food only), pre-print review for manufacturers | Different law (FSSAI ≠ LMPCR), single role (manufacturer), no enforcement/consumer angle |
| **Krono Labs readiness tool** | Static checklist Q&A for LM readiness | No image/vision analysis at all |
| **Bizerba / Travancore / Maharshi / Midori / Intelgic / Jidoka / CORPEX** | Production-line machine vision: OCV/OCR print inspection, label position, barcode grade — fixed cameras + industrial hardware, enterprise pricing | Factory conveyor context only; not LMPCR-rule-aware; useless for field officers, consumers, or e-commerce listings |

### 2.6 GLOBAL SCAN — has any country built this?

**Short answer: NO government anywhere has deployed automated field-enforcement vision checking of package declarations.** Verified across FDA (US), FSA/Trading Standards (UK), EU frameworks.

**What DOES exist globally (adjacent, validates the category):**
| Tool | Model | Key difference from ours |
|---|---|---|
| LabelGuard, Labelaize, ClearanceLab, Reglyr (US/EU) | B2B SaaS: AI check of label ARTWORK FILES vs FDA/EU/UK/CA/AU rules pre-print | Checks digital artwork (font sizes read from file metadata — trivial); we measure PHYSICAL packs from photos (the hard CV problem) |
| GlobalVision Verify CheckAI | Enterprise label artwork proofing | Same — pre-print, artwork-based |
| ArtworkFlow / GoVisually | Artwork approval workflow + compliance checks | Workflow tools, not field enforcement |
| FDALabel (US FDA) | Search database of drug labels | Search, not compliance verification; no enforcement scanning |
| Yuka / Open Food Facts / SnapCalorie | Consumer nutrition scanning | Health scoring, not legal compliance |

**Why India is the natural FIRST MOVER:**
1. **LMPCR is the world's most automatable labeling law** — exact mm font tables, exact MRP format strings, exact rounding rules → crisply codable rule engine. EU FIC / FDA regs are comparatively principle-based (harder to automate into PASS/FAIL).
2. **MRP itself is uniquely Indian** — most countries don't mandate a printed maximum retail price at all, so no one built this check.
3. **Scale pressure:** 1.4B consumers + e-commerce explosion + 997 notices — enforcement pain is highest here.
4. **Export path:** engine + rulepack architecture ports to Gulf (GSO standards), ASEAN markets with similar declaration regimes → "built in India, exported to emerging markets" narrative.

**Pitch line:** *"Globally, AI label compliance exists only as pre-print artwork review for big brands. Nobody — no government, no company — can point a phone at a physical product on a shelf and get a rule-cited legality verdict. India's rulebook is the world's most automatable, and we're first."*

## 3. GAP ANALYSIS → OUR DIFFERENTIATORS

| Capability | ocr-pipeline | CompliAI | Commercial vision | **OURS** |
|---|---|---|---|---|
| Declaration presence checks | ✅ (75%) | ✅ | ❌ | ✅ target ≥90% |
| **Font-size in mm (Rule 7 tables)** | ❌ | ❌ | partial (fixed rig) | ✅ **calibrated px→mm** |
| **Placement & clear-space (R8)** | ❌ | ❌ | partial | ✅ bbox margin math |
| Contrast/manner (R9) | ❌ | ❌ | ❌ | ✅ ΔL threshold |
| Scope gates + exemptions (R3, R26) | ❌ | ❌ | n/a | ✅ false-positive killer |
| Rule versioning by scan date | ❌ | ❌ | n/a | ✅ 2011→2026 amendments |
| Unit-price consistency (R6(11)) | ❌ | ❌ | n/a | ✅ arithmetic validator |
| E-commerce listing mode (R6(10)/(10A)) | ❌ | partial | n/a | ✅ incl. 2026 origin-filter rule |
| Offline / on-device capable | ✅ | ❌ (cloud API) | hardware-bound | ✅ design goal |
| Inspector case-file (Seventh Schedule forms + Rule 32A penalties) | ❌ | ❌ | n/a | ✅ PDF evidence report |
| Multi-role (officer / mfr / consumer) | dev tool | mfr-ish | factory | ✅ all three |

## 4. POSITIONING STATEMENT (for pitch deck)

> "Prior attempts stop at 'is the text present?' — using cloud APIs. We verify HOW the declaration is printed: correct height per Rule 7 area-slabs, clear space per Rule 8, legal stickers per Rule 6(3), unit-price arithmetic per Rule 6(11) — through a versioned rule engine covering every amendment from G.S.R. 202(E)/2011 to the 2026 Rules, with exemption gates so compliant products are never falsely flagged."

## 5. RISKS IDENTIFIED

1. **"Another SIH did this" risk** → mitigated by geometry checks + rule-engine depth demo (side-by-side live comparison beats CompliAI-style presence checking).
2. **Font-size measurement accuracy** → needs calibration strategy (reference object / ArUco card / known-DPI); confidence gate → MANUAL_REVIEW fallback (already in rules.md).
3. **Cloud API dependency** (CompliAI weakness) → hybrid local-first architecture.
4. **No public benchmark dataset** → we create one (Phase 4) — becomes a talking point, not just a need.

---
*Sources: github.com/yaswanthsetty/legal-metrology-ocr-pipeline · github.com/Ujjwal212004/CompliAI · lm.doca.gov.in · emaap.gov.in · consumeraffairs.gov.in · labelveda.com · vendor sites (Bizerba, Travancore, Maharshi, Midori, Intelgic)*

---

## ✅ STRATEGY DECISIONS (locked after team discussion)

| Decision | Choice | Rationale |
|---|---|---|
| **Primary user** | Enforcement officer | Best alignment with PS wording; case-file + penalty output = strongest judge demo |
| **Architecture** | Hybrid local-first | Offline field capability = direct counter to CompliAI's cloud weakness; cloud LLM only as optional fallback for hard images |
| **Demo moat** | Font-size geometry (Rule 7 mm verification) | Hardest tech = deepest moat; nobody in any lane does calibrated mm checks |

**Downstream implications:**
- Demo flow centers on inspector: scan → violations → evidence report → compounding sum (Rule 32A)
- Phase 3 must include calibration R&D as priority #1 (px→mm methods)
- Manufacturer/consumer/e-commerce modes = secondary tabs, built light
