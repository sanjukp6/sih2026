# PS 26034 — Compliance Checklist (Machine-Checkable Rules)
**Source:** Legal Metrology (Packaged Commodities) Rules, 2011 — consolidated up to LMPC Amendment Rules 2026
**Purpose:** Backbone for automated rule engine. Each check = ID | trigger | logic | severity | citation.
**Status:** Phase 1 deliverable ✅

---

## 0. SCOPE GATES (evaluate FIRST, before any label check)

| Gate ID | Condition | Effect |
|---|---|---|
| G1 | Net qty > 25 kg / 25 L AND NOT (cement or fertilizer bag ≤ 50 kg) | SKIP all Chapter II retail checks (Rule 3) |
| G2 | Label contains "not for retail sale" | Industrial/institutional path → only verify declaration exists; skip R6 font/MRP checks |
| G3 | Context = wholesale package (≥10 retail packs / bulk) | Switch to wholesale rule-set {W1–W3} only (Rule 24) |
| G4 | Export markings ("Export Pack", "Not for sale in India") on domestic scan | FAIL R25 directly |

## 0.5 EXEMPTION RESOLVER (Rule 26 — prevents false positives)

| Exemption | Condition | Residual duty |
|---|---|---|
| X1 | Net qty ≤ 10 g / 10 ml | Fully exempt from Ch. II |
| X2 | 10 g/ml < qty ≤ 20 g/ml | MRP + net quantity STILL mandatory |
| X3 | Tobacco products | NEVER exempt (carve-out of X1/X2) |
| X4 | Fast food packed by restaurant/hotel | Exempt |
| X5 | DPCO 2013 scheduled/non-scheduled formulations | Exempt — EXCEPT medical devices declared as drugs |
| X6 | Alcoholic beverages | MRP/unit-price checks route to State Excise law where it exists |

## 1. CORE DECLARATION CHECKS (Rule 6(1) + related)

| Check ID | Declaration | Logic sketch | Citation |
|---|---|---|---|
| R6A | Manufacturer/Packer/Importer name + address | NER/regex non-null; PIN regex `^[1-9][0-9]{5}$`; state-name dictionary hit; ≥2 address tokens beyond brand | R6(1)(a), R10 |
| R6AA | Country of origin | Triggered if importer block detected OR user marks import; expect "Made in …"/"Country of origin …" | R6(1)(aa), inserted 2017 |
| R6B | Generic/common name of commodity | Non-empty; not purely a brand token; multi-product packs → name+qty of each | R6(1)(b) |
| R6C | Net quantity | Value + SI unit regex; excludes wrapper weight; multipack `N × unit` supplementary allowed | R6(1)(c), R11, R13 |
| R6D | Month & year of manufacture/pre-pack/import | Parseable formats: MM/YYYY, MMM-YY, words; not future-dated beyond tolerance | R6(1)(d) |
| R6DA | Best before / use-by date | Gated by category classifier (perishables); exempt where another law mandates it | R6(1)(da) |
| R6E | MRP in approved format + tax-inclusive phrase | Must match one of 4 approved patterns (see §1.1); bare "Price ₹x" = violation | R6(1)(e) |
| R6F | Dimensions where category requires | Textiles/bedsheets/sheets/bags triggers (see §4) | R6(1)(f), R14–17 |
| R6_2 | Consumer care details | Name/address + telephone AND e-mail (both since 01.01.2016); Indian phone regex + RFC email regex | R6(2) |
| R6_3 | Sticker legality | Stickers may ONLY lower MRP and must NOT cover original MRP; non-mandatory-declaration stickers OK | R6(3), R6(4) |
| R6_11 | Unit sale price | `unit_price == round(MRP/net_qty, 2)`; per-g(<1kg)/per-kg(>1kg), per-ml/L same ladder; skip if MRP == unit price; alcohol → excise | R6(11), w.e.f. 01.10.2022 |

### §1.1 Approved MRP patterns (R6(1)(e)) — regex targets
1. `(Maximum|Max\.?)\s+(retail\s+)?price\s*(Rs\.?|₹)\s*\d+(\.\d{1,2})?\s*\(?\s*inclusive of all taxes`
2. `(Maximum|Max\.?)\s+(retail\s+)?price\s*(Rs\.?|₹)\s*\d+(\.\d{1,2})?\s+inclusive of all taxes`
3. `MRP\s*(Rs\.?|₹)\s*\d+(\.\d{1,2})?\s*incl\.?\s*of all taxes`
4. `MRP\s*(Rs\.?|₹)\s*\d+(\.\d{1,2})?\s*\(?\s*incl\.?\s*of all taxes\)?`

Rounding: nearest rupee or 50 paise.

### §1.2 Suppression flags (R6(1)(g) provisos)
- No month-year: bidi packages, incense sticks, domestic LPG (14.2 kg / 5 kg PSU)
- No MRP: bidi packages, domestic LPG under APM

## 2. FONT-SIZE CHECKS (Rule 7) — need px→mm calibration

Inputs: PDP area A (cm²), glyph cap-height in mm, surface-type flag (blown/moulded/embossed/perforated).

### Table-I — net quantity by WEIGHT/VOLUME
| PDP area (cm²) | Normal min (mm) | Blown/moulded min (mm) |
|---|---|---|
| A < 50 | 1.0 | 2.0 *(corrected by G.S.R. 1373(E)/2017)* |
| 50 ≤ A < 100 | 1.5 | 3.0 |
| 100 ≤ A < 500 | 2.5 | 4.0 |
| 500 ≤ A < 2500 | 4.0 | 6.0 |
| A ≥ 2500 | 6.0 | 6.0 |

### Table-II — net quantity by LENGTH/AREA/NUMBER
| PDP area (cm²) | Normal (mm) | Blown/moulded (mm) |
|---|---|---|
| ≤ 100 | 1 | 2 |
| >100–500 | 2 | 4 |
| >500–2500 | 4 | 6 |
| >2500 | 6 | 6 |

### Other letter rules
| Check | Logic |
|---|---|
| F7L | All letters height ≥ 1 mm (≥ 2 mm if moulded/embossed) |
| F7W | Width ≥ ⅓ of height, whitelist {'1', 'i', 'I', 'l'} |
| F7A | PDP area computation: rectangular = h×w; cylindrical = 40% × h × circumference; other = 40% total surface. Exclude can flanges, bottle shoulders/necks |
| F7C | Capacity ≤ 10 cc: PDP may be affixed card/tape/tag |
| Confidence gate | Low calibration confidence → MANUAL_REVIEW outcome, never silent FAIL |

## 3. PLACEMENT & MANNER (Rules 8–9)

| Check | Logic |
|---|---|
| P8_1 | Every declaration on the PDP |
| P8_1b | Clear space around net-qty bbox: above/below ≥ glyph height; left/right ≥ 2× glyph height (mm via calibration) |
| P8_2 | Returnable soft-drink bottles: MRP may be on crown cap / bottle |
| P9_1 | Contrast check: glyph-stroke vs local background ΔL > ~40/255; skip if moulded |
| P9_2 | Declarations not requiring reading through liquid (inspector prompt) |
| P9_3 | Outer wrapper repeats ALL declarations unless transparent & inner readable |
| P9_4 | Script check: Hindi (Devanagari) OR English required; other-language-only → WARN/FAIL |

## 4. CATEGORY-TRIGGERED CHECKS

| Trigger category | Extra requirement | Citation |
|---|---|---|
| Bedsheets, sarees, towels, dhoties, fabric etc. | Number + finished dimensions per piece; multi-piece → dims + price each | R14 |
| Price tied to dimension/weight | Quantity declaration must include that dimension/weight | R15 |
| Foil, tissues, toilet paper, waxed paper | "N usable sheets" + sheet dimensions | R16 |
| Bags/boxes/cups/pans sold as containers | Count + linear dims/diameter/depth per type | R17 |
| Multi-component packs | Main package carries full declarations + info about accompanying units | R6(5) |
| GM food | "GM" mark at top of PDP | R6(6)-(9) |
| Soaps/shampoos/toothpaste/cosmetics/toiletries | Red/brown dot (non-veg) vs green dot (veg) at top of PDP | R6(6)-(9) |
| Food articles | FSS Act/FSSAI labelling governs identity blocks (R6(1)(a) Expl. III); month-year per FSS regime | R6(1) provisos |
| Cosmetics | Drugs & Cosmetics Rules 1945 date marking | R6(1)(d) proviso |
| Third Schedule classes: soaps, lotions, cream (non-milk), camphor | "When packed" qualifier PERMITTED | R11(4), Third Schedule |
| Fourth Schedule commodities | Unit-form exceptions (e.g., ice cream = volume; curd = weight; garments = number) | R12(2), Fourth Schedule |

## 5. QUANTITY LANGUAGE & UNIT RULES (Rules 11–13)

| Check | Logic |
|---|---|
| Q11_WP | Forbidden qualifier phrases {"when packed", "at time of packing"} UNLESS SKU ∈ Third-Schedule set → else FAIL |
| Q12_6 | Forbidden hedging tokens near net-qty region (±60 chars): minimum, not less than, avg, average, about, approximately, approx. → FAIL |
| Q13_2 | Qty < 1 kg → grams; < 1 m → cm; < 1 L → ml (canonical small-unit ladder) |
| Q13_3 | Qty ≥ 1 kg/kg-equivalents → kg/m/L (decimals allowed) |
| Q13_4 | dozen/gross/score/great gross tokens → FAIL |
| Q13_5 | Sold-by-number → symbol N or U |
| Q13_L | Litre must use letter 'L' (not l/I/1) → WARN on mismatch |
| Q13_6 | Multipack supplementary pattern `\d+\s*[x×]\s*\d+\s*(g|ml|N)` recognized compliant |

## 6. PRICE INTEGRITY (Rule 18)

| Check | Logic |
|---|---|
| PR18_2 | Selling above MRP — bill-photo mode: OCR invoice vs pack MRP |
| PR18_2A | Dual-MRP detection across same GTIN/SKU in repository history |
| PR18_5 | Obliteration/smudge/overwrite heuristics on MRP zone image |
| PR18_7 | Weigh-machine receipt mode (weight/volume-declared retail, class III, division ≤ 1 g) |

## 7. WHOLESALE PACKAGES (Rule 24) — active set when G3 fires

| Check | Requirement |
|---|---|
| W1 | Name + address of manufacturer/importer (or packer) |
| W2 | Identity of commodity |
| W3 | TOTAL number of retail packages OR net quantity in standard units |

## 8. E-COMMERCE LISTING MODE (Rules 6(10), 6(10A), 31)

| Check | Logic |
|---|---|
| E10 | ALL R6 declarations except month-year present on listing payload/images |
| E10A | Imported SKUs: searchable/sortable country-of-origin filter available (w.e.f. 01.07.2026) |
| E31 | Ad/listing image shows price → co-present net-qty text with comparable rendered pixel-height (ratio ≈ 1 ± tolerance) |
| E_SAFE | Marketplace safe-harbour evaluation (intermediary criteria a-c) → routes liability to seller/manufacturer |

## 9. VIOLATION SEVERITY & PENALTY MAPPING (Act §36, Rule 32A compounding sums)

| Violation class | Anchor | Compounding: Retailer/Wholesaler | Mfr/Importer |
|---|---|---|---|
| Declarations don't conform | Act §36(1) | ₹5,000 | ₹25,000 |
| Net-quantity error beyond limits | Act §36(2) | ₹10,000 | ₹50,000 |
| Other contraventions | Rule 32 | ₹5,000 flat | ₹5,000 flat |
| First offence §36(1) court fine | §36(1) | ≤ ₹25,000 | ≤ ₹25,000 |
| Repeat §36(1) | §36(1) | ₹50k–1L and/or ≤ 1 yr imprisonment | same |

Report output maps every failed check → violator role → compounding sum → PDF case summary.

## 10. ENGINE VERSIONING MANDATE

Each rule object stores `{citation, gsr_notification[], effective_date, omitted_date?}`.
Score every scan against the rule version in force ON THE SCAN DATE.
Key dates: 01.04.2011 (base) · 01.01.2016 (email mandatory) · 01.01.2018 (e-commerce 6(10), origin, best-before, new font tables) · 01.10.2022 (unit sale price 6(11); Rule 5 omitted — pack sizes no longer restricted!) · 01.07.2026 (origin filter 6(10A)).
Default scoring version = consolidated text post-01.07.2026.

---

## ⚠ TOP TRAPS (false-positive killers — encode carefully)
1. **Non-standard pack sizes are NO LONGER violations** (Rule 5 omitted 01.10.2022). Never flag a 275 g biscuit pack.
2. **Moulded/embossed surfaces get DOUBLE font minimums** — detect surface type first.
3. **Sticker lowering MRP is legal**; sticker raising/covering MRP is not.
4. **Tobacco never escapes micro-pack exemptions**; medical devices never escape DPCO exemption.
5. **"When packed" is legal only for soaps/lotions/non-milk cream/camphor.**
6. **Font-size confidence gate:** low calibration → MANUAL_REVIEW, never auto-FAIL.
7. **Multipack bundles:** run FULL check-set on EACH distinct visible pack (R4(2), 2021).
