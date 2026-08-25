"""
batch_benchmark.py — run OCR extraction on every product subfolder in a dataset.

Usage:
    python batch_benchmark.py dataset/flat --engine easyocr --workers 2
    python batch_benchmark.py dataset/flat --engine easyocr --out results/batch.json

No product names or field values are hardcoded.  The engine works purely from
what OCR reads off the label images.
"""

import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

sys.stdout.reconfigure(encoding="utf-8", errors="replace")


# ── worker ──────────────────────────────────────────────────────────────────

def _scan_one(args):
    """Run scan for one product folder.  Runs in a subprocess."""
    product_dir, engine_name = args
    from scanner.pipeline import run_product, CORE_FIELDS
    try:
        r = run_product(product_dir, engine_name)
        return r
    except Exception as exc:
        return {
            "product": os.path.basename(product_dir),
            "error": str(exc),
        }


# ── reporting ────────────────────────────────────────────────────────────────

def _field_status(f):
    """Return (symbol, conf_str) for one field dict."""
    if not f.get("found"):
        return "✗", "-"
    conf = f.get("confidence", 0.0)
    sym = "✓" if conf >= 0.6 else "?"
    return sym, f"{conf:.2f}"


def print_summary(results, core_fields):
    total = len(results)
    errors = [r for r in results if "error" in r]
    ok = [r for r in results if "error" not in r]

    print(f"\n{'═'*70}")
    print(f"  BATCH BENCHMARK  —  {total} products  ({len(errors)} errors)")
    print(f"{'═'*70}")

    # Per-field recall
    hits = {f: 0 for f in core_fields}
    confs = {f: [] for f in core_fields}
    for r in ok:
        for f in core_fields:
            fv = r["fields"].get(f, {})
            if fv.get("found"):
                hits[f] += 1
                confs[f].append(fv.get("confidence", 0.0))

    denom = max(len(ok), 1)
    print(f"\n{'Field':20s}  {'Found':>8}  {'Recall':>8}  {'AvgConf':>8}")
    print("-" * 52)
    for f in core_fields:
        avg = sum(confs[f]) / len(confs[f]) if confs[f] else 0.0
        print(f"  {f:20s}  {hits[f]:>6}/{denom}  {hits[f]/denom*100:>7.1f}%  {avg:>8.2f}")

    total_fields = len(core_fields) * denom
    total_found = sum(hits.values())
    overall = total_found / total_fields * 100 if total_fields else 0
    print(f"\n  Overall recall: {total_found}/{total_fields} = {overall:.1f}%")

    # Per-product table
    print(f"\n{'─'*70}")
    print(f"  {'Product':22s}  {'Found':>6}  {'Time':>6}  Fields")
    print(f"{'─'*70}")
    for r in sorted(ok, key=lambda x: x.get("product", "")):
        name = str(r.get("product", "?"))[:22]
        fnd = r.get("fields_found", 0)
        tot = r.get("fields_total", len(core_fields))
        secs = r.get("elapsed_sec", 0)
        field_row = "  ".join(
            _field_status(r["fields"].get(f, {}))[0] for f in core_fields
        )
        print(f"  {name:22s}  {fnd:>3}/{tot}  {secs:>5.0f}s  {field_row}")

    if errors:
        print(f"\n  ERRORS:")
        for r in errors:
            print(f"    ✗ {r.get('product','?')}: {r['error']}")

    print(f"\n  Legend: ✓=found conf≥0.6  ?=found low-conf  ✗=missing")
    print(f"  Fields: {' '.join(f[:4] for f in core_fields)}")


def save_report(results, out_path, core_fields):
    ok = [r for r in results if "error" not in r]
    hits = {f: 0 for f in core_fields}
    confs = {f: [] for f in core_fields}
    for r in ok:
        for f in core_fields:
            fv = r["fields"].get(f, {})
            if fv.get("found"):
                hits[f] += 1
                confs[f].append(fv.get("confidence", 0.0))
    denom = max(len(ok), 1)
    summary = {
        "products_total": len(results),
        "products_ok": len(ok),
        "products_error": len(results) - len(ok),
        "field_recall": {
            f: {
                "found": hits[f],
                "total": denom,
                "recall_pct": round(hits[f] / denom * 100, 1),
                "avg_conf": round(sum(confs[f]) / len(confs[f]), 3) if confs[f] else 0.0,
            }
            for f in core_fields
        },
        "overall_recall_pct": round(
            sum(hits.values()) / max(len(core_fields) * denom, 1) * 100, 1
        ),
    }
    report = {"summary": summary, "per_product": results}
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)
    print(f"\nSaved: {out_path}")


# ── main ─────────────────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser(description="Batch OCR benchmark over all product subfolders")
    ap.add_argument("dataset", help="root folder containing product subfolders (e.g. dataset/flat)")
    ap.add_argument("--engine", default="easyocr",
                    choices=["paddleocr", "easyocr", "rapidocr", "ensemble"],
                    help="OCR engine to use (default: easyocr)")
    ap.add_argument("--workers", type=int, default=1,
                    help="parallel workers (each loads OCR model; use 1 on CPU to avoid OOM)")
    ap.add_argument("--out", default="results/batch_benchmark.json",
                    help="output JSON path")
    ap.add_argument("--limit", type=int, default=None,
                    help="cap number of products (for quick smoke-test)")
    args = ap.parse_args()

    # Discover product folders — any subdir containing at least one image
    IMG_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
    product_dirs = []
    for entry in sorted(os.listdir(args.dataset)):
        d = os.path.join(args.dataset, entry)
        if not os.path.isdir(d):
            continue
        has_images = any(
            os.path.splitext(f)[1].lower() in IMG_EXTS
            for f in os.listdir(d)
        )
        if has_images:
            product_dirs.append(d)

    if not product_dirs:
        print(f"No product folders with images found in {args.dataset}")
        sys.exit(1)

    if args.limit:
        product_dirs = product_dirs[: args.limit]

    print(f"Found {len(product_dirs)} product folders in '{args.dataset}'")
    print(f"Engine: {args.engine}  |  Workers: {args.workers}")
    print(f"Running extraction...\n")

    from scanner.pipeline import CORE_FIELDS

    t0 = time.time()
    results = []

    if args.workers == 1:
        # Sequential — simpler, avoids model reload overhead on CPU
        for d in product_dirs:
            print(f"  → {os.path.basename(d)}", end="", flush=True)
            r = _scan_one((d, args.engine))
            results.append(r)
            if "error" in r:
                print(f"  ✗ ERROR: {r['error']}")
            else:
                fnd = r.get("fields_found", 0)
                tot = r.get("fields_total", len(CORE_FIELDS))
                secs = r.get("elapsed_sec", 0)
                print(f"  {fnd}/{tot} fields  {secs:.0f}s")
    else:
        tasks = [(d, args.engine) for d in product_dirs]
        with ProcessPoolExecutor(max_workers=args.workers) as ex:
            futs = {ex.submit(_scan_one, t): t[0] for t in tasks}
            done = 0
            for fut in as_completed(futs):
                done += 1
                d = futs[fut]
                r = fut.result()
                results.append(r)
                if "error" in r:
                    print(f"  [{done}/{len(tasks)}] {os.path.basename(d)}  ✗ ERROR")
                else:
                    fnd = r.get("fields_found", 0)
                    tot = r.get("fields_total", len(CORE_FIELDS))
                    print(f"  [{done}/{len(tasks)}] {os.path.basename(d)}  {fnd}/{tot}")

    elapsed = time.time() - t0
    print(f"\nTotal time: {elapsed:.0f}s")

    print_summary(results, CORE_FIELDS)
    save_report(results, args.out, CORE_FIELDS)


if __name__ == "__main__":
    main()
