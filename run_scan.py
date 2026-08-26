import argparse
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from scanner.pipeline import print_result, scan_path


def main():
    ap = argparse.ArgumentParser(description="LMPC label scanner — extract mandatory declarations")
    ap.add_argument("path", help="image file, product folder, or dataset folder")
    ap.add_argument("--json", default=None, help="save results JSON to this path")
    ap.add_argument("--pool", action="store_true",
                    help="treat the folder as ONE product (pool all photos inside)")
    ap.add_argument("--engine", default=None,
                    choices=["paddleocr", "easyocr", "rapidocr", "ensemble"],
                    help="OCR engine (default: paddleocr; ensemble = easyocr+paddleocr)")
    args = ap.parse_args()
    results = scan_path(args.path, out_json=args.json, pool=args.pool, engine_name=args.engine)
    for r in results:
        print_result(r)
    if args.json:
        print(f"\nSaved: {args.json}")


if __name__ == "__main__":
    main()
