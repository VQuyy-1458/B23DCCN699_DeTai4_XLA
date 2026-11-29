import io
import os
from pathlib import Path

import numpy as np
import pydicom
from flask import Flask, abort, jsonify, request, send_file
from PIL import Image, ImageOps, UnidentifiedImageError
from pydicom.pixels import apply_modality_lut, apply_voi_lut

from engine import render
from lab import register_lab

ROOT = Path(__file__).resolve().parent
app = Flask(__name__, static_folder="static")
app.config["MAX_CONTENT_LENGTH"] = 32 * 1024**2
LIMIT = 10_000_000


def check_size(w, h):
    if min(w, h) < 1 or w*h > LIMIT:
        raise ValueError("Ảnh phải có từ 1 đến 10 triệu điểm ảnh.")


def decode(file):
    if file.filename.lower().endswith((".dcm", ".dicom")):
        ds = pydicom.dcmread(file.stream)
        check_size(int(ds.Columns), int(ds.Rows))
        if int(getattr(ds, "NumberOfFrames", 1)) != 1 or ds.PhotometricInterpretation not in ("MONOCHROME1", "MONOCHROME2"):
            raise ValueError("Chỉ hỗ trợ DICOM đơn sắc, một khung hình.")
        a = np.asarray(apply_voi_lut(apply_modality_lut(ds.pixel_array, ds), ds), dtype=np.float32)
        low, high = np.percentile(a, [0.5, 99.5])
        if high <= low:
            low, high = a.min(), a.max()
        a = np.clip((a-low)/max(float(high-low), 1e-8), 0, 1)
        if ds.PhotometricInterpretation == "MONOCHROME1":
            a = 1-a
        return Image.fromarray(np.rint(255*a).astype("uint8")).convert("RGB")
    with Image.open(file.stream) as im:
        check_size(*im.size)
        im = ImageOps.exif_transpose(im)
        if im.mode in ("I", "F") or im.mode.startswith("I;16"):
            a = np.asarray(im, dtype=np.float32)
            return Image.fromarray(np.rint((a-a.min())/max(float(np.ptp(a)),1)*255).astype("uint8")).convert("RGB")
        rgba = im.convert("RGBA")
        background = Image.new("RGB", rgba.size, "white")
        background.paste(rgba, mask=rgba.getchannel("A"))
        return background


@app.get("/")
def index():
    return app.send_static_file("index.html")


@app.post("/render")
def process():
    if request.headers.get("Sec-Fetch-Site") == "cross-site":
        abort(403)
    f = request.files.get("image")
    if not f:
        return jsonify(error="Hãy chọn một ảnh."), 400
    try:
        style = request.form.get("style", "pencil")
        stage = request.form.get("stage", "result")
        fmt = request.form.get("format", "PNG")
        strength = float(request.form.get("strength", ".9"))
        sigma = float(request.form.get("sigma", "1.2"))
        if style not in ("pencil","ink","water","toon") or stage not in ("original","gray","smooth","edges","result") or fmt not in ("PNG","JPEG") or not 0 <= strength <= 1 or not .5 <= sigma <= 3:
            raise ValueError("Thông số không hợp lệ.")
        image = decode(f)
        if request.form.get("export") != "1":
            image.thumbnail((1000, 850), Image.Resampling.LANCZOS)
        result = image if stage == "original" else render(image, style, strength, sigma, stage)
        out = io.BytesIO()
        result.save(out, format=fmt, quality=94)
        out.seek(0)
        return send_file(out, mimetype="image/" + fmt.lower())
    except (ValueError, OSError, RuntimeError, AttributeError, KeyError, NotImplementedError, pydicom.errors.InvalidDicomError, Image.DecompressionBombError) as exc:
        message = str(exc) if isinstance(exc, ValueError) else "Không đọc được ảnh. Hãy kiểm tra định dạng hoặc bộ giải mã DICOM."
        return jsonify(error=message), 400


register_lab(app, decode)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("NETMUC_PORT", "8765")), threaded=False)
