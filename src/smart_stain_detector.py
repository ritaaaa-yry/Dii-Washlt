import json
from pathlib import Path

import cv2
import numpy as np


DEFAULT_COLOR_MODEL = {
    "red1_lower": [0, 45, 45],
    "red1_upper": [10, 255, 255],
    "red2_lower": [160, 45, 45],
    "red2_upper": [180, 255, 255],
    "brown_lower": [8, 40, 35],
    "brown_upper": [30, 255, 235],
    "yellow_lower": [16, 45, 45],
    "yellow_upper": [45, 255, 255],
    "sat_min": 35,
    "val_min": 40,
    "lab_b_min": 136,
    "morph_kernel": 5,
    "morph_close_iter": 2,
    "morph_open_iter": 1,
}

_COLOR_MODEL = dict(DEFAULT_COLOR_MODEL)


def load_trained_color_model(model_path) -> bool:
    """
    Load trained model parameters from json file.
    Returns True when loaded successfully; otherwise uses defaults.
    """
    global _COLOR_MODEL
    try:
        path = Path(model_path)
        if not path.exists():
            _COLOR_MODEL = dict(DEFAULT_COLOR_MODEL)
            return False

        data = json.loads(path.read_text(encoding="utf-8"))
        merged = dict(DEFAULT_COLOR_MODEL)
        for key in merged:
            if key in data:
                merged[key] = data[key]
        _COLOR_MODEL = merged
        return True
    except Exception:
        _COLOR_MODEL = dict(DEFAULT_COLOR_MODEL)
        return False


def classify_image(image):
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    _, s, v = cv2.split(hsv)

    v_mean = float(np.mean(v))
    s_mean = float(np.mean(s))
    v_std = float(np.std(v))

    red_mask1 = cv2.inRange(hsv, np.array([0, 70, 50]), np.array([10, 255, 255]))
    red_mask2 = cv2.inRange(hsv, np.array([160, 70, 50]), np.array([180, 255, 255]))
    brown_mask = cv2.inRange(hsv, np.array([10, 70, 30]), np.array([30, 255, 200]))

    total_pixels = image.shape[0] * image.shape[1]
    red_ratio = float((np.sum(red_mask1 > 0) + np.sum(red_mask2 > 0)) / total_pixels)
    brown_ratio = float(np.sum(brown_mask > 0) / total_pixels)

    info = {
        "v_mean": v_mean,
        "s_mean": s_mean,
        "v_std": v_std,
        "red_ratio": red_ratio,
        "brown_ratio": brown_ratio,
        "is_light_cloth": v_mean > 150,
        "has_color_stain": (red_ratio > 0.001 or brown_ratio > 0.002),
        "has_strong_shadow": v_std > 40,
    }

    if info["is_light_cloth"] and info["has_color_stain"]:
        category = "light_with_color_stain"
    elif info["is_light_cloth"] and info["has_strong_shadow"]:
        category = "light_with_shadow"
    elif info["is_light_cloth"]:
        category = "light_simple"
    else:
        category = "dark_cloth"

    return category, info


def detect_color_stains(image, hsv):
    m = _COLOR_MODEL

    red_mask1 = cv2.inRange(hsv, np.array(m["red1_lower"]), np.array(m["red1_upper"]))
    red_mask2 = cv2.inRange(hsv, np.array(m["red2_lower"]), np.array(m["red2_upper"]))
    red_mask = cv2.bitwise_or(red_mask1, red_mask2)

    brown_mask = cv2.inRange(hsv, np.array(m["brown_lower"]), np.array(m["brown_upper"]))
    yellow_mask = cv2.inRange(hsv, np.array(m["yellow_lower"]), np.array(m["yellow_upper"]))

    _, s, v = cv2.split(hsv)
    sat_gate = cv2.inRange(s, int(m["sat_min"]), 255)
    val_gate = cv2.inRange(v, int(m["val_min"]), 255)

    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
    b_channel = lab[:, :, 2]
    yellowish_gate = cv2.inRange(b_channel, int(m["lab_b_min"]), 255)

    color_mask = cv2.bitwise_or(red_mask, cv2.bitwise_or(brown_mask, yellow_mask))
    color_mask = cv2.bitwise_and(color_mask, sat_gate)
    color_mask = cv2.bitwise_and(color_mask, val_gate)
    color_mask = cv2.bitwise_and(color_mask, yellowish_gate)

    k = int(m["morph_kernel"])
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    color_mask = cv2.morphologyEx(color_mask, cv2.MORPH_CLOSE, kernel, iterations=int(m["morph_close_iter"]))
    color_mask = cv2.morphologyEx(color_mask, cv2.MORPH_OPEN, kernel, iterations=int(m["morph_open_iter"]))

    details = {"red": red_mask, "brown": brown_mask, "yellow": yellow_mask}
    return color_mask, details


def detect_dark_stains_local_contrast(gray):
    local_mean = cv2.blur(gray, (81, 81))
    diff = local_mean.astype(np.float32) - gray.astype(np.float32)
    dark_mask = (diff > 25).astype(np.uint8) * 255
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    dark_mask = cv2.morphologyEx(dark_mask, cv2.MORPH_OPEN, kernel, iterations=2)
    dark_mask = cv2.morphologyEx(dark_mask, cv2.MORPH_CLOSE, kernel, iterations=1)
    return dark_mask


def filter_by_shape(mask, min_area_ratio=0.00005, max_area_ratio=0.05):
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    filtered_mask = np.zeros_like(mask)

    img_h, img_w = mask.shape[:2]
    img_area = img_h * img_w
    min_area = img_area * min_area_ratio
    max_area = img_area * max_area_ratio
    edge_margin = max(2, int(min(img_h, img_w) * 0.005))

    valid_contours = []
    for contour in contours:
        area = cv2.contourArea(contour)
        if area < min_area or area > max_area:
            continue

        perimeter = cv2.arcLength(contour, True)
        if perimeter == 0:
            continue

        circularity = 4 * np.pi * area / (perimeter * perimeter)
        x, y, w, h = cv2.boundingRect(contour)
        aspect_ratio = max(w, h) / max(min(w, h), 1)

        is_seam = aspect_ratio > 3.2
        is_button = circularity > 0.8 and area < img_area * 0.0005
        is_too_small = area < img_area * 0.0002
        touches_border = (
            x <= edge_margin
            or y <= edge_margin
            or (x + w) >= (img_w - edge_margin)
            or (y + h) >= (img_h - edge_margin)
        )

        if not is_seam and not is_button and not is_too_small and not touches_border:
            cv2.drawContours(filtered_mask, [contour], -1, 255, -1)
            valid_contours.append(
                {
                    "contour": contour,
                    "area": float(area),
                    "circularity": float(circularity),
                    "aspect_ratio": float(aspect_ratio),
                }
            )

    return filtered_mask, valid_contours


def detect_stains_smart(image):
    denoised = cv2.GaussianBlur(image, (5, 5), 0)
    hsv = cv2.cvtColor(denoised, cv2.COLOR_BGR2HSV)
    gray = cv2.cvtColor(denoised, cv2.COLOR_BGR2GRAY)

    category, info = classify_image(image)
    color_mask, color_details = detect_color_stains(image, hsv)
    dark_mask = detect_dark_stains_local_contrast(gray)

    if category in ("light_with_color_stain", "light_with_shadow", "light_simple"):
        combined = color_mask
    else:
        combined = cv2.bitwise_or(color_mask, dark_mask)

    final_mask, valid_contours = filter_by_shape(combined)

    results = {
        "original": image,
        "gray": gray,
        "category": category,
        "info": info,
        "color_mask": color_mask,
        "color_details": color_details,
        "dark_mask": dark_mask,
        "combined_before_filter": combined,
        "final_mask": final_mask,
        "valid_contours": valid_contours,
    }
    return final_mask, results


def mark_stains(original_image, stain_mask, results):
    marked = original_image.copy()
    contours, _ = cv2.findContours(stain_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    for contour in contours:
        mask_temp = np.zeros(stain_mask.shape, dtype=np.uint8)
        cv2.drawContours(mask_temp, [contour], -1, 255, -1)
        color_overlap = cv2.bitwise_and(mask_temp, results.get("color_mask", mask_temp))
        if np.sum(color_overlap) > np.sum(mask_temp) * 0.3:
            cv2.drawContours(marked, [contour], -1, (0, 0, 255), 3)
        else:
            cv2.drawContours(marked, [contour], -1, (255, 0, 0), 3)

    return marked, len(contours)

