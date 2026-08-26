import cv2
import numpy as np


def load_image(path):
    data = np.fromfile(path, dtype=np.uint8)
    img = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError(f"Cannot read image: {path}")
    return img


def resize_max(img, max_side=2000):
    h, w = img.shape[:2]
    scale = max_side / max(h, w)
    if scale < 1.0:
        img = cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    return img


def reduce_glare(img):
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
    l2 = clahe.apply(l)
    merged = cv2.cvtColor(cv2.merge([l2, a, b]), cv2.COLOR_LAB2BGR)
    return merged


def order_corners(pts):
    pts = np.array(pts, dtype="float32")
    s = pts.sum(axis=1)
    d = np.diff(pts, axis=1)
    return np.array([
        pts[np.argmin(s)],
        pts[np.argmin(d)],
        pts[np.argmax(s)],
        pts[np.argmax(d)],
    ], dtype="float32")


def rectify_perspective(img):
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blur, 60, 180)
    edges = cv2.dilate(edges, np.ones((3, 3), np.uint8), iterations=1)
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    h, w = img.shape[:2]
    best = None
    best_area = 0
    for c in contours:
        area = cv2.contourArea(c)
        if area < 0.25 * h * w:
            continue
        peri = cv2.arcLength(c, True)
        approx = cv2.approxPolyDP(c, 0.02 * peri, True)
        if len(approx) == 4 and cv2.isContourConvex(approx):
            if area > best_area:
                best_area = area
                best = approx
    if best is None:
        return None, None
    corners = order_corners(best.reshape(4, 2))
    widthA = np.linalg.norm(corners[2] - corners[3])
    widthB = np.linalg.norm(corners[1] - corners[0])
    heightA = np.linalg.norm(corners[1] - corners[2])
    heightB = np.linalg.norm(corners[3] - corners[0])
    maxW, maxH = int(max(widthA, widthB)), int(max(heightA, heightB))
    if maxW < 100 or maxH < 100:
        return None, None
    dst = np.array([[0, 0], [maxW - 1, 0], [maxW - 1, maxH - 1], [0, maxH - 1]], dtype="float32")
    M = cv2.getPerspectiveTransform(corners, dst)
    warped = cv2.warpPerspective(img, M, (maxW, maxH))
    return warped, corners.tolist()


def build_variants(img):
    img = resize_max(img)
    variants = [("original", img)]
    h, w = img.shape[:2]
    if max(h, w) < 1100 or min(h, w) < 700:
        up = cv2.resize(img, (w * 2, h * 2), interpolation=cv2.INTER_CUBIC)
        variants.append(("upscaled", up))
    enhanced = reduce_glare(img)
    warped, corners = rectify_perspective(enhanced)
    if warped is not None:
        variants.append(("rectified", warped))
    variants.append(("enhanced", enhanced))

    # Dark background detection and inversion
    gray = cv2.cvtColor(enhanced, cv2.COLOR_BGR2GRAY)
    if np.mean(gray) < 127:
        inverted = cv2.bitwise_not(enhanced)
        variants.append(("inverted", inverted))

    # Fast edge-preserving denoise (100x faster than NLM on CPU)
    denoised = cv2.bilateralFilter(enhanced, d=7, sigmaColor=50, sigmaSpace=50)
    variants.append(("denoised", denoised))

    # Crisp unsharp-mask sharpening
    blur = cv2.GaussianBlur(enhanced, (0, 0), sigmaX=1.5)
    sharpened = cv2.addWeighted(enhanced, 1.5, blur, -0.5, 0)
    variants.append(("sharpened", sharpened))

    # Adaptive binarization — rescues low-contrast print / uneven lighting
    # where global enhancement leaves grey-on-grey text.
    th = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                               cv2.THRESH_BINARY, 31, 15)
    variants.append(("adaptive", cv2.cvtColor(th, cv2.COLOR_GRAY2BGR)))

    # Mild upscale even for large photos — tiny inkjet print (batch no,
    # MRP stamp) sits below the detector's sweet spot at native size.
    up16 = cv2.resize(enhanced, None, fx=1.6, fy=1.6, interpolation=cv2.INTER_CUBIC)
    variants.append(("upscaled1.6", up16))

    # Multi-angle orientation variants for sideways/vertical packaging
    if max(h, w) / min(h, w) >= 1.25:
        variants.append(("rot270", cv2.rotate(enhanced, cv2.ROTATE_90_COUNTERCLOCKWISE)))
        variants.append(("rot90", cv2.rotate(enhanced, cv2.ROTATE_90_CLOCKWISE)))

    return variants, corners
