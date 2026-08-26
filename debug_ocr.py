import sys
sys.stdout.reconfigure(encoding="utf-8")
from scanner.preprocess import load_image
from paddleocr import PaddleOCR

img = load_image(r"dataset\flat\product 2\back.jpeg")
ocr = PaddleOCR(lang="en", use_doc_orientation_classify=False,
                use_doc_unwarping=False, use_textline_orientation=False)
res = ocr.predict(img)
print(type(res), len(res))
r0 = res[0]
print(type(r0))
print([k for k in r0.keys()] if hasattr(r0, "keys") else dir(r0)[:30])
texts = r0.get("rec_texts", None)
print("texts via get:", texts[:10] if texts else None)
