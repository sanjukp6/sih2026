import os
import json

from scanner.pipeline import run_scan, CORE_FIELDS


def load_ground_truth(csv_path):
    gt = {}
    if not os.path.exists(csv_path):
        return gt
    with open(csv_path, "r", encoding="utf-8") as f:
        header = f.readline().strip().split(",")
        for line in f:
            parts = line.strip().split(",")
            if len(parts) < len(header):
                continue
            row = dict(zip(header, parts))
            fname = row.get("filename")
            if not fname:
                continue
            gt[fname] = row
    return gt


def run_benchmark(folder, ground_truth_csv=None, out="results/benchmark_report.json"):
    results = []
    files = [os.path.join(folder, f) for f in sorted(os.listdir(folder))
             if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp", ".bmp"))]
    for f in files:
        try:
            r = run_scan(f)
        except Exception as e:
            r = {"image": os.path.basename(f), "error": str(e)}
        results.append(r)
    gt = load_ground_truth(ground_truth_csv) if ground_truth_csv else {}
    field_hits = {k: 0 for k in CORE_FIELDS}
    field_total = 0
    per_image = []
    for r in results:
        if "error" in r:
            per_image.append({"image": r["image"], "error": r["error"]})
            continue
        row = {"image": r["image"], "found": r["fields_found"], "total": r["fields_total"]}
        g = gt.get(r["image"])
        if g:
            exact = 0
            checked = 0
            for k in CORE_FIELDS:
                expected = g.get(k)
                if not expected:
                    continue
                checked += 1
                got = r["fields"].get(k, {})
                val = got.get("value") if isinstance(got, dict) else None
                if val is not None and str(val).strip().lower() == str(expected).strip().lower():
                    exact += 1
            row["gt_exact"] = f"{exact}/{checked}"
        per_image.append(row)
        for k in CORE_FIELDS:
            field_total += 1
            if r["fields"][k].get("found"):
                field_hits[k] += 1
    summary = {
        "images": len(results),
        "field_hit_rate": {
            k: {"found": v, "total": field_total // len(CORE_FIELDS),
                "rate": round(v / max(1, field_total // len(CORE_FIELDS)), 2)}
            for k, v in field_hits.items()
        },
    }
    report = {"summary": summary, "per_image": per_image}
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)
    print(json.dumps(summary, indent=2))
    print(f"Saved: {out}")
    return report


if __name__ == "__main__":
    import sys
    folder = sys.argv[1] if len(sys.argv) > 1 else "dataset"
    gt = sys.argv[2] if len(sys.argv) > 2 else None
    run_benchmark(folder, gt)
