# Officer Workflow — REVISED v3 (Officer-Leads Principle)
**Revision reason:** v1 assumed warehouse inventory data that doesn't exist. v2 fixed realism but over-prescribed process. v3 principle: **officers are trained experts — they decide what and where to inspect; our software is the validation instrument, not their guide.**

## Design philosophy
- Like a weighing scale: it never tells the inspector HOW to inspect — it gives an instant, accurate, defensible number.
- Officer's trained judgment picks the packs; software reads tiny text in seconds, measures mm precisely, cites exact rules, computes penalties, stamps evidence.
- Human stays supreme: every low-confidence result routes to MANUAL_REVIEW (officer decision), never silent auto-fail.

## Reality constraints (design inputs)
- Target venues: distributor godowns, C&F depots, factory stores, retail backrooms — mostly NO digital inventory, NO WMS API access
- Stock may be moved/hidden before arrival → enforcement tactic issue, handled by surprise visits + obstruction law (Act §§49–50), not by our software
- Officer has: smartphone, training, legal authority. Nothing else guaranteed.

## CORE LOOP (must be flawless)
```
Point camera at label (officer's choice of pack)
  → preprocessing (perspective/glare)
  → OCR/local extraction (+ cloud fallback if online)
  → field validation against versioned rules
  → VERDICT + cited rule + measured values
  → evidence card (photo + bbox overlay + GPS + timestamp + hash)
```

## Tally helper (optional, one screen)
- Running count of scans + PASS/FAIL ticker for the officer's own record-keeping
- Fifth Schedule reference (32/80 thresholds) available as info, not instruction
- NO maps, NO coordinates, NO integrations, NO process prescriptions

## Evidence integrity (answers "what if stock gets moved")
- Each scan: EXIF GPS + timestamp + perceptual hash stored locally first, synced later
- Court-ready chain: "evidence captured 11:42, geo-tagged, hash-verified, unedited"
- Refusal/obstruction → one-tap incident note (links to §49/50 context)

## Explicitly CUT from scope
- Warehouse mapping / rack-bin coordinates
- WMS/ERP integrations
- Process guidance/checklists that second-guess trained officers

## Explicitly DEFERRED (future scope slide)
- Consumer crowdsourced reporting network
- E-commerce bulk crawler mode
- Registry cross-match with Rule 27 register

## Multi-Face Capture (cylinders & multi-sided packs)
- Round products split declarations across faces (name front, dates back, laser codes on cap/base) → guided 2–3 shot flow.
- **Field-driven guidance:** after each shot the app lists which of the 8 mandatory fields are still missing and hints where to look ("rotate — date not captured", "check cap/bottom for laser-coded date").
- **Lazy capture:** if one shot captures all fields confidently, no extra shots demanded.
- **Field pooling:** one verdict per package; every field keeps its source photo as evidence ("back face", "cap").
- **Cross-face consistency:** same field found on two faces must match — mismatch flags dual-declaration (Rule 18(2A)) check.

## Success metric for the hackathon
One scan loop executed end-to-end in <10 s on a mid-range phone, offline, with correct verdicts on 20 real packages — including at least one font-size FAIL caught by geometry that presence-checkers miss.
