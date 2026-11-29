"""So sánh bộ lọc trên cùng một vùng ảnh ở độ phân giải gốc."""
import base64
import io
from time import perf_counter

import numpy as np
from flask import abort, jsonify, request, send_file
from PIL import Image
from pydicom.errors import InvalidDicomError

from engine import bilateral, bitmap, gaussian, render


def phantom():
    y, x = np.ogrid[:192, :256]
    distance = ((x - 128) / 72)**2 + ((y - 96) / 58)**2
    clean = np.where(distance <= 1, 175, 70).astype(np.float32)
    noisy = np.random.default_rng(42).normal(clean, 9)
    image = Image.fromarray(np.uint8(np.clip(np.rint(noisy), 0, 255))).convert("RGB")
    flat = (distance < .60) | (distance > 1.55)
    return image, clean, flat


def png(image):
    data = io.BytesIO()
    image.save(data, format="PNG")
    data.seek(0)
    return data


def metrics(image, clean, flat):
    values = np.asarray(image.convert("L"), dtype=np.float32)
    residual = (values - clean)[flat]
    jumps = []
    for axis in (0, 1):
        reference = np.diff(clean, axis=axis)
        edges = reference != 0
        jumps.append(np.diff(values, axis=axis)[edges] * np.sign(reference[edges]))
    contrast = np.concatenate(jumps)
    return dict(noise=float(residual.std()) if residual.size > 1 else None,
                contrast=float(contrast.mean()) if contrast.size else None)


def compare(image, x, y, size, style, strength, sigma, reference=None):
    w, h = image.size
    rw, rh = min(size, w), min(size, h)
    left = max(0, min(w - rw, round(x * (w - 1) - (rw - 1)/2)))
    top = max(0, min(h - rh, round(y * (h - 1) - (rh - 1)/2)))
    # Include neighboring source pixels through the widest filter (pencil background).
    margin = max(4, int(np.ceil(9 * sigma)), int(np.ceil(3 * sigma)) + 3)
    tx, ty = max(0, left - margin), max(0, top - margin)
    tile = image.crop((tx, ty, min(w, left + rw + margin), min(h, top + rh + margin)))
    box = (left - tx, top - ty, left - tx + rw, top - ty + rh)
    rgb = np.asarray(tile, dtype=np.float32) / 255
    times = {}
    images = {"input": tile.crop(box)}
    radius = int(np.ceil(3 * sigma))
    for name, fn, args in (("gauss", gaussian, (sigma,)), ("bilat", bilateral, (radius, sigma))):
        start = perf_counter()
        filtered = fn(rgb, *args)
        times[name] = 1000 * (perf_counter() - start)
        images[name] = bitmap(filtered).crop(box)
    images["art"] = render(tile, style, strength, sigma).crop(box)
    scores = {}
    if reference is not None:
        region = np.s_[top:top+rh, left:left+rw]
        clean, flat = (a[region] for a in reference)
        scores = {k: metrics(images[k], clean, flat) for k in ("input", "gauss", "bilat")}
    return dict(roi=[left, top, rw, rh], full=[w, h], tile=list(tile.size),
                times=times, scores=scores, images={k: base64.b64encode(png(v).getvalue()).decode("ascii")
                                                   for k, v in images.items()})


def register_lab(app, decode):
    @app.get("/lab/phantom")
    def lab_phantom():
        return send_file(png(phantom()[0]), mimetype="image/png")

    @app.post("/lab")
    def run_lab():
        if request.headers.get("Sec-Fetch-Site") == "cross-site":
            abort(403)
        try:
            data = request.form
            x, y = float(data.get("x", .5)), float(data.get("y", .5))
            size = int(data.get("size", 160))
            sigma, strength = float(data.get("sigma", 1.2)), float(data.get("strength", .9))
            style = data.get("style", "pencil")
            if not (0 <= x <= 1 and 0 <= y <= 1 and size in (80, 160, 240)
                    and .5 <= sigma <= 3 and 0 <= strength <= 1 and style in ("pencil", "ink", "water", "toon")):
                raise ValueError("Thông số vùng ảnh không hợp lệ.")
            reference = None
            if data.get("mode") == "phantom":
                image, *reference = phantom()
            elif request.files.get("image"):
                image = decode(request.files["image"])
            else:
                raise ValueError("Hãy mở một ảnh.")
            return jsonify(compare(image, x, y, size, style, strength, sigma, reference))
        except (ValueError, OSError, RuntimeError, AttributeError, KeyError, NotImplementedError,
                InvalidDicomError, Image.DecompressionBombError):
            return jsonify(error="Không thể phân tích. Hãy kiểm tra ảnh và thông số đã chọn."), 400
