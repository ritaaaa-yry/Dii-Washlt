import argparse
import json
from pathlib import Path

import cv2
import numpy as np


def load_image(path: Path):
    data = np.fromfile(str(path), dtype=np.uint8)
    return cv2.imdecode(data, cv2.IMREAD_COLOR)


def clamp(v, lo, hi):
    return int(max(lo, min(hi, round(float(v)))))


def train_model(image_dir: Path):
    image_files = sorted(
        [p for p in image_dir.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp"}],
        key=lambda x: int(x.stem) if x.stem.isdigit() else x.stem,
    )
    if not image_files:
        raise ValueError(f"No images found in {image_dir}")

    bg_s = []
    bg_v = []
    bg_b = []
    stain_h = []
    stain_s = []
    stain_v = []
    stain_b = []

    for p in image_files:
        img = load_image(p)
        if img is None:
            continue

        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        h, s, v = cv2.split(hsv)
        lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
        b = lab[:, :, 2]

        # Pseudo background: low saturation + high value + not edge area
        hh, ww = s.shape
        edge = np.zeros_like(s, dtype=np.uint8)
        margin = max(5, int(min(hh, ww) * 0.03))
        edge[:margin, :] = 1
        edge[-margin:, :] = 1
        edge[:, :margin] = 1
        edge[:, -margin:] = 1
        bg_mask = (s < 35) & (v > 100) & (edge == 0)

        if np.any(bg_mask):
            bg_s.append(s[bg_mask])
            bg_v.append(v[bg_mask])
            bg_b.append(b[bg_mask])

        # Pseudo stain candidates: colored + brighter than deep shadow + yellowish
        candidate = (s > 30) & (v > 40) & (b > 132)
        if np.any(candidate):
            hh_vals = h[candidate]
            sel = (hh_vals >= 5) & (hh_vals <= 55)
            if np.any(sel):
                stain_h.append(hh_vals[sel])
                stain_s.append(s[candidate][sel])
                stain_v.append(v[candidate][sel])
                stain_b.append(b[candidate][sel])

    if not bg_s or not bg_v or not bg_b:
        raise ValueError("Cannot estimate background distribution from dataset")

    bg_s_all = np.concatenate(bg_s)
    bg_v_all = np.concatenate(bg_v)
    bg_b_all = np.concatenate(bg_b)

    sat_min = clamp(np.percentile(bg_s_all, 95) + 6, 20, 70)
    val_min = clamp(np.percentile(bg_v_all, 3) - 5, 30, 70)
    lab_b_min = clamp(np.percentile(bg_b_all, 97) + 2, 130, 175)

    # If we have enough pseudo-stain samples, adapt brown/yellow hue boundaries.
    if stain_h:
        stain_h_all = np.concatenate(stain_h)
        h_low = clamp(np.percentile(stain_h_all, 5), 5, 25)
        h_high = clamp(np.percentile(stain_h_all, 95), 25, 60)
        stain_s_all = np.concatenate(stain_s)
        stain_v_all = np.concatenate(stain_v)
        stain_b_all = np.concatenate(stain_b)
        sat_min = clamp(min(sat_min, np.percentile(stain_s_all, 15)), 20, 70)
        val_min = clamp(min(val_min, np.percentile(stain_v_all, 10)), 25, 70)
        lab_b_min = clamp(min(lab_b_min, np.percentile(stain_b_all, 20)), 126, 170)
    else:
        h_low, h_high = 10, 42

    # Keep detector practical: avoid too-high V gate for light fabric scenes.
    val_min = clamp(min(val_min, 62), 25, 70)
    sat_min = clamp(min(sat_min, 40), 20, 70)

    model = {
        "red1_lower": [0, max(30, sat_min - 5), max(30, val_min - 18)],
        "red1_upper": [10, 255, 255],
        "red2_lower": [160, max(30, sat_min - 5), max(30, val_min - 18)],
        "red2_upper": [180, 255, 255],
        "brown_lower": [max(6, h_low - 2), sat_min, max(30, val_min - 16)],
        "brown_upper": [min(35, h_high), 255, 240],
        "yellow_lower": [max(12, h_low), sat_min, max(30, val_min - 16)],
        "yellow_upper": [min(55, h_high + 8), 255, 255],
        "sat_min": sat_min,
        "val_min": val_min,
        "lab_b_min": lab_b_min,
        "morph_kernel": 5,
        "morph_close_iter": 2,
        "morph_open_iter": 1,
        "meta": {
            "num_images": len(image_files),
            "background_pixels": int(bg_s_all.size),
            "stain_pixels": int(np.concatenate(stain_h).size) if stain_h else 0,
        },
    }
    return model


def main():
    parser = argparse.ArgumentParser(description="Train stain color model from local dataset images")
    parser.add_argument(
        "--data-dir",
        type=str,
        default=str(Path(__file__).resolve().parent.parent / "data" / "data" / "Clothes_Samples"),
    )
    parser.add_argument(
        "--output",
        type=str,
        default=str(Path(__file__).resolve().parent.parent / "model" / "color_model.json"),
    )
    args = parser.parse_args()

    data_dir = Path(args.data_dir)
    output = Path(args.output)
    model = train_model(data_dir)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(model, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"trained_model={output}")
    print(json.dumps(model.get("meta", {}), ensure_ascii=False))


if __name__ == "__main__":
    main()
