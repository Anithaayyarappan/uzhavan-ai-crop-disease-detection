"""OpenCV helpers: decoding, image-quality checks, leaf segmentation, severity and heatmap overlays."""

import base64

import cv2
import numpy as np

MAX_SIDE = 1024

# Quality thresholds (tune them if your camera gives different values)
BLUR_THRESHOLD = 35.0  # Laplacian variance below this = blurry
DARK_THRESHOLD = 40.0  # mean brightness below this = too dark
BRIGHT_THRESHOLD = 235.0  # mean brightness above this = over-exposed
PLANT_RATIO_MIN = 0.08  # at least 8% of pixels must look like plant tissue
GREEN_RATIO_MIN = 0.03  # at least 3% of pixels must be green


def _limit_size(img):
    h, w = img.shape[:2]
    scale = MAX_SIDE / max(h, w)
    if scale < 1:
        img = cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    return img


def decode_bytes(data: bytes):
    """Bytes of a jpg/png file -> BGR image (or None)."""
    if not data:
        return None
    arr = np.frombuffer(data, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    return None if img is None else _limit_size(img)


def decode_base64(data_url: str):
    """'data:image/jpeg;base64,....' (from the webcam canvas) -> BGR image (or None)."""
    if not data_url:
        return None
    if "," in data_url:
        data_url = data_url.split(",", 1)[1]
    try:
        return decode_bytes(base64.b64decode(data_url))
    except (ValueError, TypeError):
        return None


def check_quality(bgr):
    """Returns {"ok": bool, "reason": None|"dark"|"bright"|"blurry"|"not_leaf", "metrics": {...}}."""
    small = cv2.resize(bgr, (512, int(512 * bgr.shape[0] / bgr.shape[1])), interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
    h, s, v = cv2.split(hsv)

    blur = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness = float(gray.mean())
    colourful = (s > 35) & (v > 25)
    plant_ratio = float(np.mean(colourful & (h <= 95)))  # red-brown-yellow-green hues
    green_ratio = float(np.mean(colourful & (h >= 25) & (h <= 95)))

    metrics = {
        "blur": round(blur, 1),
        "brightness": round(brightness, 1),
        "plant_ratio": round(plant_ratio, 3),
        "green_ratio": round(green_ratio, 3),
    }
    reason = None
    if brightness < DARK_THRESHOLD:
        reason = "dark"
    elif brightness > BRIGHT_THRESHOLD:
        reason = "bright"
    elif blur < BLUR_THRESHOLD:
        reason = "blurry"
    elif plant_ratio < PLANT_RATIO_MIN or green_ratio < GREEN_RATIO_MIN:
        reason = "not_leaf"
    return {"ok": reason is None, "reason": reason, "metrics": metrics}


def leaf_mask(bgr):
    """Binary mask (255 = leaf) of the biggest coloured object, holes (lesions) filled."""
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    h, s, v = cv2.split(hsv)
    # plant colours only (red-brown-yellow-green); excludes grey and blue/purple backgrounds
    mask = (((h <= 95) | (h >= 170)) & (s >= 40) & (v >= 30)).astype(np.uint8) * 255
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    filled = np.zeros(mask.shape, dtype=np.uint8)
    if contours:
        largest = max(contours, key=cv2.contourArea)
        cv2.drawContours(filled, [largest], -1, 255, thickness=cv2.FILLED)
    return filled


def estimate_severity(bgr):
    """
    Severity = diseased leaf area / total leaf area * 100.
    Healthy tissue = green hue (30..95 in OpenCV's 0..180 scale). Everything else on the leaf
    (yellow, brown, black, white powder) is counted as diseased.
    Returns (percent, overlay_image_with_spots_in_red).
    """
    mask = leaf_mask(bgr)
    leaf_px = int(np.count_nonzero(mask))
    if leaf_px < 0.02 * mask.size:
        return 0.0, bgr.copy()

    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    healthy = cv2.inRange(hsv, (30, 30, 25), (95, 255, 255))
    diseased = cv2.bitwise_and(mask, cv2.bitwise_not(healthy))
    diseased = cv2.morphologyEx(diseased, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))

    percent = round(100.0 * np.count_nonzero(diseased) / leaf_px, 1)

    overlay = bgr.copy()
    red = np.zeros_like(bgr)
    red[:] = (0, 0, 255)
    spots = diseased > 0
    overlay[spots] = cv2.addWeighted(bgr, 0.4, red, 0.6, 0)[spots]
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(overlay, contours, -1, (0, 255, 255), 2)
    return float(percent), overlay


def severity_level(percent, healthy=False):
    if healthy:
        return "healthy"
    if percent < 15:
        return "mild"
    if percent < 40:
        return "moderate"
    return "severe"


def overlay_heatmap(bgr, cam, alpha=0.45):
    """Grad-CAM (0..1 float map) -> coloured heatmap blended on the original image."""
    cam = cv2.resize(cam.astype(np.float32), (bgr.shape[1], bgr.shape[0]))
    heat = cv2.applyColorMap(np.uint8(255 * np.clip(cam, 0, 1)), cv2.COLORMAP_JET)
    return cv2.addWeighted(heat, alpha, bgr, 1 - alpha, 0)
