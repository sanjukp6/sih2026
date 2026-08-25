import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from scanner.ocr_engines import EasyOCREngine
from scanner.preprocess import load_image, build_variants
from scanner import field_extractor

eng = EasyOCREngine(langs=("en",), gpu=False)

def inspect_product(prod_dir):
    print(f"\n=======================================================")
    print(f"INSPECTING: {prod_dir}")
    print(f"=======================================================")
    for f in sorted(os.listdir(prod_dir)):
        if not f.lower().endswith((".jpg", ".jpeg", ".png")):
            continue
        p = os.path.join(prod_dir, f)
        img = load_image(p)
        print(f"\n--- Face: {f} ---")
        lines = eng.run(img)
        print(f"Total lines: {len(lines)}")
        for idx, l in enumerate(lines):
            print(f"  [{idx:02d}] conf={l['confidence']:.2f} | {l['text']}")
        
        extracted = field_extractor.extract_all(lines)
        print("\n  Extracted fields for this face:")
        for k, v in extracted.items():
            if isinstance(v, dict) and v.get("found"):
                print(f"    {k}: {v}")

inspect_product("dataset/flat/1")
inspect_product("dataset/flat/10")
