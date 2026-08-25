# Shape Research — Market Package Taxonomy & Handling Strategy
**Purpose:** How the pipeline detects, normalizes, and reads EVERY package shape in the Indian market.
**Status:** Phase 3 research input ✅

---

## 1. MARKET SHAPE TAXONOMY (what officers actually encounter)

| # | Shape class | Real Indian products | Share of shelf (est.) | Difficulty |
|---|---|---|---|---|
| 1 | **Prismatic / flat** | biscuit cartons, medicine boxes, electronics, detergent boxes | ~35% | Easy |
| 2 | **Cylindrical (straight)** | shampoo/water/oil bottles, cans, ghee jars, paint tins | ~30% | Medium |
| 3 | **Flexible pouch** | chips, namkeen, milk, refills, gutka | ~20% | Hard (wrinkles+glare) |
| 4 | **Tube** | toothpaste, face cream, ointments | ~5% | Medium (crimped end) |
| 5 | **Sachet / micro** | shampoo sachets, condiments | ~4% | Hard (1mm text) |
| 6 | **Tapered / conical** | buckets, cups, ice-cream cones, flower pots | ~2% | Medium |
| 7 | **Complex (neck+shoulder)** | trigger sprays, aerosols, dome lids | ~3% | Hard (curvature varies) |
| 8 | **Multipack / shrink-wrap** | 6-packs, combo bundles | ~1% | Medium (multiple labels) |

**Coverage math:** classes 1–5 ≈ **94%** of retail packages → mastering five handlers covers nearly everything; 6–8 get graceful fallbacks.

## 2. HANDLING MATRIX (detect → normalize → read)

### 2.1 Flat / prismatic
- **Detect:** quadrilateral contour (largest 4-point polygon) or YOLOv8 segmentation mask
- **Normalize:** 4-point homography → axis-aligned rectangle (classic OpenCV `getPerspectiveTransform`)
- **Read:** direct OCR on rectified plane; font-height math valid everywhere on the plane
- **Risk:** low. Tilt ≤15° barely hurts modern OCR anyway.

### 2.2 Cylindrical (straight)
- **Detect:** ellipse-fit residual on label contour (high residual = curved) or user taps "bottle" icon
- **Normalize — two weapons:**
  1. **Cylindrical unwrapping** (polar-to-rectangular remap) — open-source reference: `github.com/Nepherhotep/unwrap_labels` (wine-bottle label unroller); same technique as RoboRealm "Bottle Unwrap"; industrial multi-camera fusion systems use it for curved code reading
  2. **Multi-shot field pooling** (our design): front face + back face + cap/base shots, merged per-field — no unwarp needed when fields are captured face-on
- **⚠ FONT-MEASUREMENT SAFE ZONE (critical accuracy rule):** on a cylinder, text near the silhouette edges is compressed and foreshortened — heights there are UNRELIABLE. Measure glyph heights **only within the central ~120° band facing the camera**, or after unwrap. Outside the zone → confidence gate → retake. This prevents false font FAILs — the #1 way competitors would embarrass themselves.
- **Laser-coded dates:** often on cap/neck/base, not the label → field-driven "check cap/bottom" prompt (already in workflow doc)

### 2.3 Flexible pouch (wrinkles + glare)
- **Detect:** non-quadratic contour, high shading variance
- **Normalize:**
  - Document-dewarping class of models: DewarpNet lineage; **2025 hybrid method (arXiv 2501.03145): YOLOv8 segmentation + cubic-polynomial geometry restoration** — efficient, phone-class hardware friendly
  - Shading/illumination flattening: Retinex / CLAHE before OCR; specular highlight inpainting
  - Practical assist: capture guide "smooth the pouch on a flat surface" — officer-side fix beats any algorithm
- **Read:** OCR on dewarped image; per-field confidence gates; multi-frame best-pick (shoot 2, keep sharper)

### 2.4 Tube (toothpaste/cream)
- **Detect:** elongated contour + crimped-end signature (straight fold line at one end)
- **Normalize:** crimp end = naturally flat zone → guide officer to shoot the flat body region; treat as partial cylinder (safe-zone rule applies)
- **Read:** standard OCR on flat zone; date usually crimp-embossed → macro prompt for crimp code

### 2.5 Sachet / micro packs
- **Detect:** tiny bounding box relative to frame → auto-zoom guidance ("move 10 cm closer")
- **Normalize:** super-resolution crop (ESRGAN-class, optional) before OCR
- **Legal hook:** ≤10 g/ml exempt (Rule 26); 10–20 g/ml still needs MRP+qty — exemption resolver prevents false flags on tiny packs

### 2.6 Tapered / conical
- **Detect:** label edges converge (trapezoid with unequal sides)
- **Normalize:** piecewise homography strips, or multi-shot pooling like cylinders
- **Read:** safe-zone rule applies (center band measurement only)

### 2.7 Complex (neck + shoulder, aerosols)
- **Detect:** silhouette analysis shows width profile change (shoulder curve)
- **Normalize:** NEVER attempt text on shoulders/domes — **and the law agrees: Rule 7(4) excludes can flanges, bottle shoulders/necks from PDP area computation.** Our geometry module mirrors the statute — shoot straight body only.
- **Read:** straight body region = cylinder pipeline; dome text ignored (legally irrelevant)

### 2.8 Multipack / shrink-wrap
- **Detect:** multiple label-like regions in one frame (connected components / YOLO multi-instance)
- **Normalize:** split into per-pack sub-images
- **Read:** full check-set per pack (Rule 4(2), 2021 amendment: every unit in promo bundles must comply individually)

## 3. THE UNIVERSAL LADDER (every shape walks the same path)

```
CAPTURE (guided, shape-aware hints)
  ↓
SHAPE CLASSIFIER (fast: contour heuristics + tiny CNN; ~10 ms)
  ↓
SHAPE NORMALIZER (homography | unwrap | dewarp | safe-zone mask)
  ↓
OCR RELAY (local engine → VLM cross-check → cloud fallback → MANUAL_REVIEW)
  ↓
FIELD POOLING (multi-shot merge, cross-face consistency check)
  ↓
RULE ENGINE → VERDICT + confidence + evidence stamps
```

**Golden rule:** low confidence NEVER silently fails — it asks for a retake ("smooth the pouch", "rotate the bottle", "move closer") or flags MANUAL_REVIEW. Honest fallbacks > fake universality.

## 4. KEY SOURCES
- `github.com/Nepherhotep/unwrap_labels` — open-source cylindrical label unwrapping
- RoboRealm Bottle Unwrap — established polar-remap technique
- arXiv 2501.03145 (2025) — YOLOv8 + cubic polynomial dewarping, efficient hybrid
- `github.com/fh2019ustc/Awesome-Document-Image-Rectification` — curated dewarping paper list (DewarpNet lineage)
- Springer 2023 — 3D point-cloud text detection on cylindrical objects (research frontier; overkill for us)
- Industrial confirmations (Inferensys, Visionify, iFactory): off-the-shelf OCR fails on curved/reflective surfaces without geometric normalization — validates our normalizer-first architecture

## 5. IMPLICATIONS FOR OUR 20-PHOTO DATASET
- Cylinders: MUST include edge-of-label text shots (to validate safe-zone logic) + cap/base date shots
- Pouches: wrinkled + glare shots (dewarp validation)
- One tapered item if available (bucket/cup)
- Coin calibration shots remain critical — now also for validating the safe-zone measurement band
