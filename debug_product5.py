import os
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from scanner.ocr_engines import EasyOCREngine
from scanner.preprocess import load_image, build_variants
from scanner import field_extractor

eng = EasyOCREngine(langs=("en",), gpu=False)

folder = "dataset/flat/product 5"
# Only look at image 1 (back of box) and only inverted + denoised variants
fname = "WhatsApp Image 2026-08-24 at 10.02.46 PM.jpeg"
path = os.path.join(folder, fname)
img = load_image(path)
variants, _ = build_variants(img)

TARGET_VARIANTS = {"original", "inverted", "denoised", "sharpened"}

for vname, vimg in variants:
    if vname not in TARGET_VARIANTS:
        continue
    lines = eng.run(vimg)
    print(f"\n{'='*55}")
    print(f"VARIANT: {vname} ({len(lines)} lines)")
    print(f"{'='*55}")
    # Show only date/MRP/manufacturer-related lines
    for ln in lines:
        t = ln["text"].lower()
        if any(k in t for k in ["mfg", "exp", "mrp", "date", "pack", "sold", "shivam", "international", "999", "30"]):
            print(f"  {ln['confidence']:.2f} | {ln['text']}")
    # Show field extraction
    if lines:
        full = "\n".join(l["text"] for l in lines)
        fields = field_extractor.extract_all(lines)
        print(f"\n  --- fields ---")
        for k in ["mrp", "manufacture_date", "best_before", "net_quantity", "manufacturer", "consumer_care"]:
            v = fields.get(k, {})
            if v.get("found"):
                raw = str(v.get("raw",""))[:60].replace("\n", " | ")
                print(f"  FOUND {k}: {raw} (conf={v.get('confidence',0):.2f})")
            else:
                print(f"  MISS  {k}")
