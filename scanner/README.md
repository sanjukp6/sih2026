# LMPC Label Scanner — Quick Start

## What this is
Core extraction engine for PS 26034: photo of a package → all 8 mandatory declarations
extracted as structured JSON with confidence scores + rule-based violation flags.

## Stack
- EasyOCR (English + Hindi, handles Devanagari digit artifacts)
- OpenCV preprocessing: CLAHE glare reduction + perspective rectification
- Rule-based field extraction (regex engine mapped from rules.md)

## Run on one image
```
python run_scan.py "dataset\my_photo.jpg"
```

## Run on whole folder
```
python run_scan.py dataset --json results\all_results.json
```

## Benchmark vs ground truth
1. Fill `ground_truth.csv` (one row per photo — see template row for _synthetic_test.png)
2. Run:
```
python -m scanner.benchmark dataset ground_truth.csv
```

## The 8 fields extracted
mrp · net_quantity · manufacture_date · best_before · country_of_origin ·
manufacturer · consumer_care · unit_sale_price

## Violation flags already wired
- R6(1)(e): MRP not in the 4 approved tax-inclusive formats
- R12(6): forbidden quantity words (minimum/avg/approx...) near net qty
- R11(4): "when packed" qualifier (legal only for soap/lotion/cream/camphor)
- R6(2): consumer care missing e-mail (mandatory since 2016)

## Real-world OCR defenses built in (from smoke-test learnings)
- Devanagari digits ०१२३४५६७८९ → 0123456789 transliteration
- ₹ misread as र → auto-corrected when before digits
- `g` misread as `9` in unit position → alias handling
- Split-line decimals ("₹ 0." + ".18/9") → proximity recombination
- Emails with dropped dots ("acme foods in") → reconstruction
- Multi-variant OCR (original/rectified/enhanced) → best-confidence merge per field

## Notes
- First run downloads EasyOCR models (~100 MB, one time)
- ~50 s/image on CPU (3 variants × OCR). GPU or single-variant mode = big speedup later.
- Next: font-size measurement module (calibration + Rule 7 slabs) — Phase 3A
