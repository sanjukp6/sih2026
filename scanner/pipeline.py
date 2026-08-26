import json
import os
import time
from collections import Counter

from scanner.preprocess import load_image, build_variants
from scanner.ocr_engines import get_engines
from scanner import field_extractor

CORE_FIELDS = [
    "mrp", "net_quantity", "manufacture_date", "best_before",
    "country_of_origin", "manufacturer", "consumer_care", "unit_sale_price",
]

_engine_cache = {}


def get_engine(engine_name=None):
    key = engine_name or "default"
    if key not in _engine_cache:
        from scanner.ocr_engines import EasyOCREngine, PaddleOCREngine, RapidOCREngine, HAS_RAPID
        if engine_name == "paddleocr":
            eng = PaddleOCREngine()
        elif engine_name == "rapidocr" and HAS_RAPID:
            eng = RapidOCREngine()
        else:
            # English-only recognition: the Hindi model added noise on
            # mostly-English FMCG labels and slowed every call.
            eng = EasyOCREngine(langs=("en",))
        _engine_cache[key] = eng
    return _engine_cache[key]


def merge_fields(candidates):
    all_keys = set()
    for cand in candidates:
        all_keys.update(k for k in cand.keys() if not k.startswith("_"))
    merged = {}
    for field in all_keys:
        best = None
        for cand in candidates:
            f = cand.get(field)
            if not f or not f.get("found"):
                continue
            conf = f.get("confidence", 0)
            if best is None or conf > best.get("confidence", 0):
                best = dict(f)
                best["variant"] = cand.get("_variant")
        merged[field] = best if best else {"found": False, "confidence": 0.0}
    return merged


def run_scan(image_path, engine_name=None):
    t0 = time.time()
    img = load_image(image_path)
    variants, corners = build_variants(img)
    eng = get_engine(engine_name)
    candidates = []
    all_lines = {}
    found_history = []
    for name, vimg in variants:
        lines = eng.run(vimg)
        all_lines[name] = lines
        if lines:
            fields = field_extractor.extract_all(lines)
            fields["_variant"] = name
            candidates.append(fields)
        merged = merge_fields(candidates)
        core_ok = all(merged.get(k, {}).get("found") and merged[k].get("confidence", 0) >= 0.7 for k in CORE_FIELDS)
        if core_ok:
            break
        found_now = frozenset(k for k in CORE_FIELDS if merged.get(k, {}).get("found"))
        found_history.append(found_now)
        if len(found_history) >= 2 and found_history[-1] == found_history[-2]:
            break
    merged = merge_fields(candidates)
    found_count = sum(1 for f in CORE_FIELDS if merged[f].get("found"))
    result = {
        "image": os.path.basename(image_path),
        "engine": getattr(eng, "name", "unknown"),
        "variants_ocr": {k: len(v) for k, v in all_lines.items()},
        "perspective_corners": corners,
        "fields": merged,
        "fields_found": found_count,
        "fields_total": len(CORE_FIELDS),
        "flags": [],
        "elapsed_sec": round(time.time() - t0, 2),
    }
    nq = merged["net_quantity"]
    if nq.get("found"):
        if nq.get("forbidden_words_nearby"):
            result["flags"].append({
                "rule": "R12(6)",
                "type": "forbidden_quantity_words",
                "detail": nq["forbidden_words_nearby"],
            })
        if nq.get("when_packed_qualifier"):
            result["flags"].append({
                "rule": "R11(4)/Third Schedule",
                "type": "when_packed_qualifier",
                "detail": "Legal only for soaps, lotions, non-milk cream, camphor",
            })
    mrp = merged["mrp"]
    if mrp.get("found") and not mrp.get("format_ok"):
        result["flags"].append({
            "rule": "R6(1)(e)",
            "type": "mrp_format_nonstandard",
            "detail": "MRP present but not in the 4 approved tax-inclusive formats",
        })
    cc = merged["consumer_care"]
    if cc.get("found"):
        if not cc.get("has_email"):
            result["flags"].append({
                "rule": "R6(2)",
                "type": "consumer_care_missing_email",
                "detail": "Phone found but e-mail missing (mandatory since 01.01.2016)",
            })
    return result


QUALITY_RANK = {
    "anchored_same_line": 4,
    "anchored_next_line": 4,
    "same_line": 2,
    "window_anchored": 1,
    "window": 0,
}
STRONG_UNITS = {"ml", "l", "g", "kg"}


def _pool_key(f):
    unit_bonus = 1 if f.get("unit") in STRONG_UNITS else 0
    return (QUALITY_RANK.get(f.get("source"), 1) + unit_bonus, f.get("confidence", 0))


def _norm_value(f):
    """Canonical key for comparing the same field across faces/variants."""
    val = str(f.get("value", "")).strip().lower()
    unit = str(f.get("unit", "")).strip().lower()
    return (val, unit)


def pool_product_faces(face_results):
    merged = {}
    evidence = {}
    conflicts = []
    all_keys = set()
    for res in face_results:
        all_keys.update(res["fields"].keys())
    for field in all_keys:
        best = None
        best_face = None
        best_key = None
        found_values = []          # (value, unit, face) for conflict detection
        norm_counts = Counter()     # how many faces agree on each normalized value
        for res in face_results:
            f = res["fields"].get(field)
            if not f or not f.get("found"):
                continue
            val = f.get("value")
            if val is not None:
                unit = f.get("unit", "")
                found_values.append((val, unit, res["image"]))
            norm_counts[_norm_value(f)] += 1
            rank = QUALITY_RANK.get(f.get("source"), 1)
            key = _pool_key(f)
            if best is None or key > best_key:
                best = key
                best_key = key
                best_face = dict(f)
                best_face["face"] = res["image"]
        if best_face:
            # Cross-face agreement bonus: the same value read on 2+ faces is
            # far more trustworthy than a single lucky high-confidence read.
            agreement = norm_counts.get(_norm_value(best_face), 0)
            if agreement >= 2:
                best_face["confidence"] = min(0.99, best_face["confidence"] + 0.15)
                best_face["cross_face_agreement"] = agreement
            merged[field] = best_face
            evidence[field] = best_face.get("face")
            if field == "net_quantity" and len(found_values) > 1:
                distinct = {(v, u) for v, u, _ in found_values}
                if len(distinct) > 1:
                    conflicts.append({
                        "field": field,
                        "values": [f"{v}{u} ({img})" for v, u, img in found_values],
                    })
        else:
            merged[field] = {"found": False, "confidence": 0.0}

    # Cross-face derived Unit Sale Price (USP = MRP / Net Qty)
    if not merged.get("unit_sale_price", {}).get("found"):
        mrp_f = merged.get("mrp", {})
        nq_f = merged.get("net_quantity", {})
        if mrp_f.get("found") and nq_f.get("found"):
            try:
                mrp_v = float(mrp_f.get("value", 0))
                nq_v = float(nq_f.get("value", 0))
                u = nq_f.get("unit", "g")
                if mrp_v > 0 and 0 < nq_v <= 5000:
                    usp_val = round(mrp_v / nq_v, 2)
                    merged["unit_sale_price"] = {
                        "found": True,
                        "value": usp_val,
                        "per_unit": u,
                        "derived": True,
                        "confidence": round(min(mrp_f.get("confidence", 0.7), nq_f.get("confidence", 0.7)), 2),
                    }
                    evidence["unit_sale_price"] = "derived"
            except Exception:
                pass

    return merged, evidence, conflicts


def run_product(product_dir, engine_name=None):
    t0 = time.time()
    if engine_name == "ensemble":
        from scanner.ocr_engines import EasyOCREngine, PaddleOCREngine
        engines = [get_engine("easyocr"), get_engine("paddleocr")]
    else:
        engines = [get_engine(engine_name)]
    files = [os.path.join(product_dir, f) for f in sorted(os.listdir(product_dir))
             if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp", ".bmp"))]
    face_results = []
    for f in files:
        img = load_image(f)
        variants, corners = build_variants(img)
        candidates = []
        line_counts = {}
        merged = {}
        found_history = []
        stop = False
        for name, vimg in variants:
            for eng in engines:
                lines = eng.run(vimg)
                key = f"{name}:{getattr(eng, 'name', '?')}"
                line_counts[key] = len(lines)
                if lines:
                    fields = field_extractor.extract_all(lines)
                    fields["_variant"] = key
                    candidates.append(fields)
            merged = merge_fields(candidates)
            core_ok = all(merged.get(k, {}).get("found") and
                          merged[k].get("confidence", 0) >= 0.7
                          for k in CORE_FIELDS)
            if core_ok:
                break
            found_now = frozenset(k for k in CORE_FIELDS
                                  if merged.get(k, {}).get("found"))
            # Compute average confidence of found core fields for this merged state
            found_confs = [merged[k].get("confidence", 0.0) for k in CORE_FIELDS
                           if merged.get(k, {}).get("found")]
            avg_conf = round(sum(found_confs) / max(len(found_confs), 1), 3)
            found_history.append((found_now, avg_conf))
            if len(found_history) >= 3:
                # Stop only if the found-set AND average confidence both haven't changed
                s0, c0 = found_history[-3]
                s1, c1 = found_history[-2]
                s2, c2 = found_history[-1]
                if s0 == s1 == s2 and abs(c2 - c0) < 0.03:
                    break
        face_results.append({
            "image": os.path.basename(f),
            "fields": merged,
            "variants_ocr": line_counts,
            "perspective_corners": corners,
        })
    pooled, evidence, conflicts = pool_product_faces(face_results)
    # Ensure every CORE_FIELD key exists even when OCR found nothing
    for _cf in CORE_FIELDS:
        pooled.setdefault(_cf, {"found": False, "confidence": 0.0})
    found_count = sum(1 for f in CORE_FIELDS if pooled[f].get("found"))
    result = {
        "product": os.path.basename(product_dir.rstrip("\\/")),
        "faces": [fr["image"] for fr in face_results],
        "engine": getattr(engines[0], "name", "unknown"),
        "fields": pooled,
        "field_evidence": evidence,
        "fields_found": found_count,
        "fields_total": len(CORE_FIELDS),
        "flags": [],
        "elapsed_sec": round(time.time() - t0, 2),
    }
    for c in conflicts:
        result["flags"].append({
            "rule": "MANUAL_REVIEW",
            "type": "cross_face_value_conflict",
            "detail": f"{c['field']}: {c['values']}",
        })
    nq = pooled["net_quantity"]
    if nq.get("found"):
        if nq.get("forbidden_words_nearby"):
            result["flags"].append({
                "rule": "R12(6)",
                "type": "forbidden_quantity_words",
                "detail": nq["forbidden_words_nearby"],
            })
        if nq.get("when_packed_qualifier"):
            result["flags"].append({
                "rule": "R11(4)/Third Schedule",
                "type": "when_packed_qualifier",
                "detail": "Legal only for soaps, lotions, non-milk cream, camphor",
            })
    mrp = pooled.get("mrp", {})
    if mrp.get("found") and mrp.get("format_ok") is False:
        result["flags"].append({
            "rule": "R6(1)(e)",
            "type": "mrp_format_nonstandard",
            "detail": "MRP present but not in the 4 approved tax-inclusive formats",
        })
    cc = pooled.get("consumer_care", {})
    if cc.get("found") and not cc.get("has_email"):
        result["flags"].append({
            "rule": "R6(2)",
            "type": "consumer_care_missing_email",
            "detail": "Phone found but e-mail missing (mandatory since 01.01.2016)",
        })
    return result


def scan_path(path, out_json=None, pool=False, engine_name=None):
    results = []
    if os.path.isdir(path):
        entries = sorted(os.listdir(path))
        subdirs = [os.path.join(path, e) for e in entries
                   if os.path.isdir(os.path.join(path, e))]
        if subdirs and not pool:
            for sd in subdirs:
                try:
                    results.append(run_product(sd, engine_name))
                except Exception as e:
                    results.append({"product": os.path.basename(sd), "error": str(e)})
        else:
            try:
                results.append(run_product(path, engine_name))
            except Exception as e:
                results.append({"product": os.path.basename(path), "error": str(e)})
    else:
        try:
            results.append(run_scan(path, engine_name))
        except Exception as e:
            results.append({"image": os.path.basename(path), "error": str(e)})
    if out_json:
        os.makedirs(os.path.dirname(out_json) or ".", exist_ok=True)
        with open(out_json, "w", encoding="utf-8") as fh:
            json.dump(results, fh, indent=2, ensure_ascii=False)
    return results


def print_result(r):
    if "error" in r:
        label = r.get("product") or r.get("image")
        print(f"\n✗ {label}: ERROR {r['error']}")
        return
    bar = "═" * 58
    label = r.get("product") or r.get("image")
    faces = f"  faces={r['faces']}" if r.get("faces") else ""
    print(f"\n{bar}")
    print(f"📦 {label}   engine={r['engine']}   {r['elapsed_sec']}s   "
          f"fields {r['fields_found']}/{r['fields_total']}{faces}")
    print(bar)
    for name in CORE_FIELDS:
        f = r["fields"][name]
        if f.get("found"):
            conf = f.get("confidence", 0)
            mark = "✓" if conf >= 0.6 else "?"
            src = f.get("source") or f.get("face") or ""
            agree = f.get("cross_face_agreement")
            agree_s = f" ×{agree}faces" if agree and agree >= 2 else ""
            val = f.get("value") if "value" in f else f.get("raw", "")[:40]
            print(f" {mark} {name:18s} conf={conf:.2f}{agree_s} "
                  f"{str(val)[:44]:44s} [{f.get('variant', src)}]")
        else:
            print(f" ✗ {name:18s} MISSING")
    extras = [k for k in r["fields"].keys() if k not in CORE_FIELDS
              and r["fields"][k].get("found")]
    for k in extras:
        f = r["fields"][k]
        print(f" + {k:18s} conf={f.get('confidence', 0):.2f} {str(f.get('value', ''))[:44]}")
    for flag in r["flags"]:
        print(f" ⚠ FLAG [{flag['rule']}] {flag['type']}: {flag['detail']}")
