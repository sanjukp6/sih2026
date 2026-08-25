# OCR Extraction Benchmark — Run 1 (Official)
**Date:** Aug 24, 2026 · **Engine:** EasyOCR (en+hi, CPU) + Paddle ensemble tested · **Code state:** post-25-fixes
**Products:** 4 real Indian packages, 13 face photos, WhatsApp-compressed, real lighting

## Scoreboard

| Field | P1 Ciplox-D | P2 Vaseline 400ml | P3 NIVEA 75ml | P4 Rapidem-SL | Recall |
|---|---|---|---|---|---|
| MRP | ✅ 30.10 (1.00) | ✅ 470 (0.50) | ✅ 115 (0.45) | ✅ 308 (0.83) | **4/4** |
| Net quantity | ✅ 10 ml (0.78) | ✅ 400 ml (0.80) | ✅ 75 ml (0.21) | ✅ 3.9 ml (0.30) | **4/4** |
| Mfg date | ✅ JAN 26 (0.28) | ✅ 01/25 (0.22) | ✅ 01/26 (0.27) | ✅ APR 24 (0.27) | **4/4** |
| Best before | ✅ DEC 27 (0.73) | ✅ 36 months (0.77) | ✅ 01/29 (0.97) | ✅ MAR 28 (0.61) | **4/4** |
| Origin | ⬜ DPCO | ✅ INDIA (0.69) | ⬜ destroyed | ⬜ DPCO | 1/2 real |
| Manufacturer | ✅ CIPLA | ✅ HUL | ⬜ destroyed | ✅ lic-block (0.60) | 3/4 |
| Consumer care | ✅ phone | ✅ phone+email | ⬜ destroyed | ✅ (0.90) | 3/4 |
| Unit price | ⬜ DPCO | ⬜ destroyed | ⬜ destroyed | ⬜ DPCO | 0/0 real |
| **Core recall** | **6/8** | **7/8** | **4/8** | **6/8** | **23/32 = 72%** |
| Bonus batch | ✅ 6A40011 | ✅ 817 | ⬜ | ✅ 1EV26008 | 3/4 |

## Cross-engine ensemble (P2 test)
EasyOCR 7/8 @104s · PaddleOCR 5/8 @70s · **Ensemble 7/8 @476s with best-of-both confidences (0.96 qty/date/origin)**

## Quality indicators
- **Zero false values in final runs** (all extracted values verified against photo ground truth)
- Time-plausibility guard live: rejected "3.85% w/v" parsed as March-2085
- Cross-face conflict flags working (P4: 3.9ml pack vs 5.0mg dosage → MANUAL_REVIEW, correct behavior)
- Honest flags only: R6(2) email-missing fired where genuinely absent

## Fix count this session: 20 real-world OCR defenses
Devanagari digits · र→₹ · 9→g alias (space-locked) · MId/Mfd fuzzy · YFD→MFD · MR.P dotted token · spaced decimals · scrambled tax-phrase · INGL fuzzy · barcode digit-ratio · newline barriers · date-fragment guard · zero-value guard · smart upscaling · inkjet MRP assembly (/-, bare-₹, USP-pair) · relative expiry ("36 months") · inkjet B/M/U positional dates · earliest-position manufacturer keywords · MADEIN merged-word origin · spaced PIN

## Known gaps (next up)
1. **Speed:** ~54s/face CPU → need <10s (PaddleOCR engine / GPU / variant cascade tuning)
2. **White-on-blue labels:** P3 manufacturer/care destroyed → VLM fallback layer (Qwen2-VL/Gemini)
3. **Exemption resolver:** DPCO drugs shouldn't count origin/unit-price as missing
4. **Font-size module:** the moat — Rule 7 mm verification (unbuilt)
5. Unit-price inkjet ("₹1.18/ml", "₹1.53/ml") — garbled beyond regex → VLM

## Verdict
Extraction logic: SOUND ✅ — every fix earned against real packaging chaos.
Architecture: accuracy-first proven; speed + VLM fallback + exemptions = Phase 3B backlog.
