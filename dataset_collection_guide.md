# Dataset Collection Guide v1 (Phase 4 starts early)
**Goal:** 20+ real package photos covering the full difficulty space. Phone camera is fine.

## Shot list (minimum coverage)

### A. Flat boxes/cartons (6 photos)
- [ ] Cereal/food carton — clean front
- [ ] Medicine box — small dense text
- [ ] Electronics/accessory box — MRP + specs
- [ ] Slightly tilted shot (~15°) — perspective test
- [ ] Low-light room shot
- [ ] Back panel with dense declarations

### B. Cylinders (5 photos)
- [ ] Shampoo/lotion bottle — front label
- [ ] Beverage can/bottle with glare from window
- [ ] Ghee/oil jar
- [ ] Curved label edge shot (text wrapping visible)
- [ ] Dark-colored bottle with light text

### C. Pouches/wrappers (5 photos)
- [ ] Chips/namkeen pouch — flat on table
- [ ] Same pouch CRUMPLED slightly (wrinkle test)
- [ ] Glossy wrapper with reflection
- [ ] Toothpaste tube
- [ ] Sachet (tiny text stress test)

### D. Special cases (5+ photos)
- [ ] Multipack bundle (shrink-wrap of 2+ units) — R4(2)
- [ ] Pack with MRP STICKER over printed text — R6(3)
- [ ] Imported product (origin declaration present) — R6(1)(aa)
- [ ] Hindi-primary label — Devanagari OCR test
- [ ] **Regional-script label (Tamil/Telugu/Kannada/Malayalam/Bengali/Gujarati — whatever your region has)** — multilingual OCR test; bonus if numerals (MRP/qty) visible alongside

## Calibration shots (critical for font-size engine!)
- [ ] Any 3 packages WITH A COIN (₹5/₹10) placed beside/on label plane — same photo
- [ ] One shot with a credit card/ATM card next to label (85.6 × 53.98 mm reference)
- [ ] Note actual package dimensions in a notes.txt if printed on pack (L×W×H)

## Rules for ALL shots
1. Fill the frame — label occupies ≥60% of image
2. Tap-to-focus before shooting; keep phone steady
3. Take 2 shots of anything tricky (one may fail)
4. Original resolution — NO cropping/compression by chat apps (use file transfer, not WhatsApp!)
5. Filename pattern: `archetype##_brand_note.jpg` e.g., `cyl03_himalaya_glare.jpg`

## Ground truth (while shooting)
For every pack, note in `ground_truth.csv`:
`filename, net_qty_printed, mrp_printed, mfg_date, has_consumer_care, your_measured_font_height_mm (ruler, approximate)`
This becomes our accuracy scoreboard later.
