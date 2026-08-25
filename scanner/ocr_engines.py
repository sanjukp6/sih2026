import cv2
import numpy as np


class EasyOCREngine:
    name = "easyocr"

    def __init__(self, langs=("en",), gpu=False):
        import easyocr
        self.reader = easyocr.Reader(list(langs), gpu=gpu, verbose=False)

    def run(self, bgr_image):
        rgb = cv2.cvtColor(bgr_image, cv2.COLOR_BGR2RGB)
        results = self.reader.readtext(rgb, detail=1, paragraph=False)
        lines = []
        for bbox, text, conf in results:
            pts = np.array(bbox, dtype="float32").tolist()
            lines.append({"text": text, "confidence": float(conf), "bbox": pts})
        return lines


class PaddleOCREngine:
    name = "paddleocr"

    def __init__(self, lang="en", gpu=False):
        from paddleocr import PaddleOCR
        import paddle
        if gpu and paddle.is_compiled_with_cuda():
            paddle.set_device("gpu")
        else:
            paddle.set_device("cpu")
        self.ocr = PaddleOCR(
            lang=lang,
            ocr_version="PP-OCRv4",
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False,
            enable_mkldnn=True,
        )

    def run(self, bgr_image):
        rgb = cv2.cvtColor(bgr_image, cv2.COLOR_BGR2RGB)
        lines = []
        try:
            results = self.ocr.predict(rgb)
        except Exception:
            results = None
        if results:
            for res in results:
                texts = res.get("rec_texts", [])
                scores = res.get("rec_scores", [])
                polys = res.get("rec_polys", res.get("dt_polys", []))
                for i, text in enumerate(texts):
                    conf = float(scores[i]) if i < len(scores) else 0.0
                    box = polys[i] if i < len(polys) else []
                    box_list = np.array(box, dtype="float32").tolist() if len(box) else []
                    lines.append({"text": text, "confidence": conf, "bbox": box_list})
        return lines


try:
    from rapidocr_onnxruntime import RapidOCR
    HAS_RAPID = True
except Exception:
    HAS_RAPID = False


class RapidOCREngine:
    name = "rapidocr"

    def __init__(self):
        self.ocr = RapidOCR()

    def run(self, bgr_image):
        result, _ = self.ocr(bgr_image)
        lines = []
        if result:
            for box, text, conf in result:
                lines.append({"text": text, "confidence": float(conf), "bbox": [[float(x), float(y)] for x, y in box]})
        return lines


def get_engines(prefer=("paddleocr", "easyocr", "rapidocr")):
    engines = []
    for name in prefer:
        if name == "easyocr":
            engines.append(EasyOCREngine)
        elif name == "paddleocr":
            engines.append(PaddleOCREngine)
        elif name == "rapidocr" and HAS_RAPID:
            engines.append(RapidOCREngine)
    return engines
