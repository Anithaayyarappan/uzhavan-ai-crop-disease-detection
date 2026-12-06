"""
Uzhavan AI (உழவன் AI) - AI-Powered Crop Disease Detection
Run:  python app.py   then open  http://127.0.0.1:5000
"""

import os
import uuid

import cv2
from flask import Flask, abort, jsonify, render_template, request, url_for

from utils import advice, db, image_utils, tts
from utils.model_utils import Predictor

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "static", "uploads")
AUDIO_DIR = os.path.join(BASE_DIR, "static", "audio")
MODEL_PATH = os.path.join(BASE_DIR, "model", "crop_model.keras")
CLASSES_PATH = os.path.join(BASE_DIR, "model", "class_names.json")
CONFIDENCE_THRESHOLD = 0.50  # below this the app asks for a better photo
ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB upload limit

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(AUDIO_DIR, exist_ok=True)
db.init_db()
predictor = Predictor(MODEL_PATH, CLASSES_PATH)


def _save(img, suffix):
    name = f"{uuid.uuid4().hex[:12]}_{suffix}.jpg"
    cv2.imwrite(os.path.join(UPLOAD_DIR, name), img, [cv2.IMWRITE_JPEG_QUALITY, 90])
    return name


def _audio_url(text, lang):
    fname = tts.speak(text, lang, AUDIO_DIR)
    return url_for("static", filename=f"audio/{fname}") if fname else None


def _read_image():
    """Image comes either as a file upload ('image') or a webcam data URL ('image_b64')."""
    file = request.files.get("image")
    if file and file.filename:
        if os.path.splitext(file.filename.lower())[1] not in ALLOWED_EXT:
            return None
        return image_utils.decode_bytes(file.read())
    return image_utils.decode_base64(request.form.get("image_b64", ""))


# ------------------------------------------------------------------ pages
@app.route("/")
def index():
    return render_template("index.html", model_ready=predictor.available, model_error=predictor.error)


@app.route("/history")
def history():
    return render_template("history.html")


@app.route("/report/<int:scan_id>")
def report(scan_id):
    scan = db.get_scan(scan_id)
    if not scan:
        abort(404)
    lang = request.args.get("lang", scan.get("lang") or "ta")
    lang = "ta" if lang == "ta" else "en"
    info = advice.get_info(scan["class_name"])
    level_label = advice.LEVEL_LABEL[lang][scan["level"]]
    return render_template("report.html", scan=scan, info=info, lang=lang, level_label=level_label)


# ------------------------------------------------------------------ API
@app.route("/predict", methods=["POST"])
def predict():
    lang = "ta" if request.form.get("lang", "ta") == "ta" else "en"
    img = _read_image()
    if img is None:
        return jsonify(status="error", message="Please upload a valid image (jpg / png)."), 400

    # 1) OpenCV quality gate: dark / bright / blurry / not a leaf
    quality = image_utils.check_quality(img)
    if not quality["ok"]:
        msg = advice.reject_message(quality["reason"], lang)
        return jsonify(status="rejected", reason=quality["reason"], message=msg,
                       audio_url=_audio_url(msg, lang), speak_text=msg, metrics=quality["metrics"])

    if not predictor.available:
        return jsonify(status="error", message=predictor.error), 503

    # 2) CNN prediction (top-3)
    preds = predictor.predict(img, top_k=3)
    top3 = []
    for p in preds:
        i = advice.get_info(p["class_name"])
        top3.append({"crop": i["crop"], "disease": i["disease"], "confidence": round(p["confidence"] * 100, 1)})

    best = preds[0]
    if best["confidence"] < CONFIDENCE_THRESHOLD:
        msg = advice.reject_message("uncertain", lang)
        return jsonify(status="uncertain", message=msg, top3=top3,
                       audio_url=_audio_url(msg, lang), speak_text=msg)

    info = advice.get_info(best["class_name"])

    # 3) Explainability (Grad-CAM) + 4) Severity (OpenCV HSV segmentation)
    cam = predictor.gradcam(img, best["index"])
    heatmap_img = image_utils.overlay_heatmap(img, cam)
    severity, spots_img = image_utils.estimate_severity(img)
    if info["healthy"]:
        severity = 0.0
    level = image_utils.severity_level(severity, healthy=info["healthy"])

    original_name = _save(img, "orig")
    gradcam_name = _save(heatmap_img, "cam")
    spots_name = _save(spots_img, "spots")

    # 5) Tamil / English voice alert
    voice_text = advice.voice_message(info, best["confidence"], severity, level, lang)

    # 6) Save to history
    scan_id = db.save_scan(
        class_name=best["class_name"],
        crop_en=info["crop"]["en"], crop_ta=info["crop"]["ta"],
        disease_en=info["disease"]["en"], disease_ta=info["disease"]["ta"],
        healthy=int(info["healthy"]), confidence=round(best["confidence"] * 100, 1),
        severity=severity, level=level,
        image=original_name, gradcam=gradcam_name, spots=spots_name, lang=lang,
    )

    return jsonify(
        status="ok",
        scan_id=scan_id,
        info=info,
        confidence=round(best["confidence"] * 100, 1),
        top3=top3,
        severity=severity,
        level=level,
        level_label=advice.LEVEL_LABEL["en"][level],
        level_label_ta=advice.LEVEL_LABEL["ta"][level],
        images={
            "original": url_for("static", filename=f"uploads/{original_name}"),
            "gradcam": url_for("static", filename=f"uploads/{gradcam_name}"),
            "spots": url_for("static", filename=f"uploads/{spots_name}"),
        },
        speak_text=voice_text,
        audio_url=_audio_url(voice_text, lang),
        report_url=url_for("report", scan_id=scan_id, lang=lang),
    )


@app.route("/speak/<int:scan_id>")
def speak(scan_id):
    """Re-creates the voice alert of an old scan in the requested language."""
    scan = db.get_scan(scan_id)
    if not scan:
        abort(404)
    lang = "ta" if request.args.get("lang", "ta") == "ta" else "en"
    info = advice.get_info(scan["class_name"])
    text = advice.voice_message(info, scan["confidence"] / 100, scan["severity"], scan["level"], lang)
    return jsonify(audio_url=_audio_url(text, lang), speak_text=text)


@app.route("/api/history")
def api_history():
    return jsonify(scans=db.list_scans())


@app.route("/api/history", methods=["DELETE"])
def api_clear_history():
    db.clear_scans()
    return jsonify(status="ok")


@app.route("/api/status")
def api_status():
    return jsonify(model_ready=predictor.available, classes=len(predictor.class_names), error=predictor.error)


@app.errorhandler(413)
def too_large(_):
    return jsonify(status="error", message="Image is too large (max 10 MB)."), 413


if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)  # reloader off so TensorFlow loads only once
