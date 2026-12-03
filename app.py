import json
import os
import subprocess
import tempfile
from pathlib import Path

from flask import Flask, jsonify, render_template, request
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024  # 20 MB per upload

ALLOWED_EXTENSIONS = {
    "jpg", "jpeg", "png", "webp", "gif", "bmp", "tif", "tiff",
    "heic", "heif", "cr2", "cr3", "nef", "arw", "orf", "rw2"
}

CATEGORIES = {
    "Camera & Lens": ["Make", "Model", "CameraModelName", "LensModel", "LensInfo", "LensMake", "LensSerialNumber"],
    "Camera Settings": ["ISO", "ExposureTime", "FNumber", "FocalLength", "FocalLengthIn35mmFormat",
                        "ExposureProgram", "ExposureMode", "MeteringMode", "WhiteBalance", "Flash",
                        "ExposureCompensation", "ApertureValue", "ShutterSpeed"],
    "Image Properties": ["ImageWidth", "ImageHeight", "BitsPerSample", "ColorSpace", "ImageSize",
                         "Megapixels", "Orientation", "Compression", "MIMEType", "FileType"],
    "Date & Time": ["DateTimeOriginal", "CreateDate", "ModifyDate", "DateTimeDigitized", "SubSecTimeOriginal"],
    "GPS Location": ["GPSLatitude", "GPSLongitude", "GPSPosition", "GPSAltitude", "GPSDateStamp",
                     "GPSTimeStamp", "GPSImgDirection"],
    "File Information": ["FileName", "FileSize", "FileType", "FileTypeExtension", "FileModifyDate", "Directory"],
    "Author & Copyright": ["Artist", "Author", "Creator", "Copyright", "CopyrightNotice", "Credit", "OwnerName"],
    "Description & Tags": ["Description", "ImageDescription", "Caption", "Title", "Keywords", "Subject",
                           "City", "State", "Country", "Location"],
    "Software & Device": ["Software", "HostComputer", "CreatorTool", "DeviceModel", "DeviceManufacturer"],
    "Advanced EXIF": ["ExifVersion", "FlashpixVersion", "SensingMethod", "SceneType", "SceneCaptureType",
                      "GainControl", "Contrast", "Saturation", "Sharpness", "SubjectDistance"],
}

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

def extract_metadata(path):
    # ExifTool reads metadata only; it does not modify the uploaded image.
    result = subprocess.run(
        ["exiftool", "-j", "-a", "-G", "-n", str(path)],
        capture_output=True, text=True, timeout=25, check=False
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "ExifTool could not read this file.")
    records = json.loads(result.stdout or "[]")
    if not records:
        return {}
    record = records[0]
    record.pop("SourceFile", None)
    return record

@app.get("/")
def home():
    return render_template("index.html")

@app.post("/api/analyze")
def analyze():
    uploaded = request.files.get("image")
    if not uploaded or not uploaded.filename:
        return jsonify(error="Please choose an image first."), 400
    if not allowed_file(uploaded.filename):
        return jsonify(error="This file extension is not supported."), 415

    safe_name = secure_filename(uploaded.filename) or "uploaded-image"
    suffix = Path(safe_name).suffix.lower()
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp:
            uploaded.save(temp.name)
            temp_path = Path(temp.name)

        raw = extract_metadata(temp_path)
        if not raw:
            return jsonify(error="No readable metadata was found in this image."), 422

        categories = {}
        for category, keys in CATEGORIES.items():
            values = {key: raw[key] for key in keys if key in raw and raw[key] not in (None, "", "0")}
            if values:
                categories[category] = values

        known = {key for keys in CATEGORIES.values() for key in keys}
        other = {key: value for key, value in raw.items()
                 if key not in known and value not in (None, "", "0")}
        if other:
            categories["Other Metadata"] = other

        summary_keys = ["FileName", "Make", "Model", "DateTimeOriginal", "ImageSize", "FileSize", "FileType"]
        summary = {key: raw[key] for key in summary_keys if raw.get(key) not in (None, "")}

        gps = raw.get("GPSPosition")
        if not gps and raw.get("GPSLatitude") is not None and raw.get("GPSLongitude") is not None:
            gps = f'{raw["GPSLatitude"]}, {raw["GPSLongitude"]}'

        return jsonify({
            "filename": safe_name,
            "summary": summary,
            "categories": categories,
            "gps": gps,
            "all_raw": raw,
            "privacy_note": "GPS and other metadata can reveal personal information. Share results carefully."
        })
    except subprocess.TimeoutExpired:
        return jsonify(error="Analysis took too long. Try a smaller image."), 408
    except FileNotFoundError:
        return jsonify(error="ExifTool is not installed on the hosting server. Check the deployment setup."), 500
    except Exception as exc:
        app.logger.exception("Image analysis failed")
        return jsonify(error=f"Could not analyze this image: {str(exc)[:180]}"), 500
    finally:
        if temp_path and temp_path.exists():
            try:
                temp_path.unlink()
            except OSError:
                app.logger.warning("Could not remove temporary upload file")

@app.errorhandler(413)
def too_large(_error):
    return jsonify(error="Image is too large. Maximum upload size is 20 MB."), 413

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
