import base64
import contextlib
import io
from pathlib import Path

import cv2
import numpy as np
from flask import Flask, jsonify, request, send_from_directory

from smart_stain_detector import detect_stains_smart, mark_stains, load_trained_color_model

BASE_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = BASE_DIR / "web"
MODEL_PATH = BASE_DIR / "model" / "color_model.json"

app = Flask(__name__, static_folder=str(BASE_DIR), static_url_path="")
load_trained_color_model(MODEL_PATH)


@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "GET,POST,OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type,Authorization"
    return response


def decode_uploaded_image(file_bytes: bytes) -> np.ndarray:
    data = np.frombuffer(file_bytes, dtype=np.uint8)
    image = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("上传文件不是有效图片")
    return image


def encode_image_to_base64(image: np.ndarray) -> str:
    ok, encoded = cv2.imencode(".jpg", image, [int(cv2.IMWRITE_JPEG_QUALITY), 92])
    if not ok:
        raise ValueError("结果图片编码失败")
    return base64.b64encode(encoded.tobytes()).decode("ascii")


def extract_boxes(stain_mask: np.ndarray):
    contours, _ = cv2.findContours(stain_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    boxes = []
    for idx, contour in enumerate(contours, start=1):
        x, y, w, h = cv2.boundingRect(contour)
        area = float(cv2.contourArea(contour))
        boxes.append(
            {
                "id": idx,
                "x": int(x),
                "y": int(y),
                "width": int(w),
                "height": int(h),
                "area": round(area, 2),
            }
        )
    boxes.sort(key=lambda item: item["area"], reverse=True)
    return boxes


@app.errorhandler(Exception)
def handle_exception(exc):
    return jsonify({"error": f"服务端异常: {exc}"}), 500


@app.get("/")
def index() -> object:
    return send_from_directory(BASE_DIR, "index.html")


@app.get("/api/ping")
def ping():
    return jsonify({"ok": True, "service": "stain-detector"})


@app.route("/api/detect", methods=["POST", "OPTIONS"])
def detect():
    if request.method == "OPTIONS":
        return jsonify({"ok": True})

    file = request.files.get("image")
    if file is None or file.filename == "":
        return jsonify({"error": "请先上传图片"}), 400

    image = decode_uploaded_image(file.read())

    with contextlib.redirect_stdout(io.StringIO()):
        stain_mask, results = detect_stains_smart(image)
        marked_image, count = mark_stains(image, stain_mask, results)

    payload = {
        "count": count,
        "boxes": extract_boxes(stain_mask),
        "category": results.get("category", "unknown"),
        "imageWidth": int(image.shape[1]),
        "imageHeight": int(image.shape[0]),
        "markedImage": f"data:image/jpeg;base64,{encode_image_to_base64(marked_image)}",
    }
    return jsonify(payload)


@app.get("/<path:path>")
def static_proxy(path: str) -> object:
    return send_from_directory(BASE_DIR, path)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
