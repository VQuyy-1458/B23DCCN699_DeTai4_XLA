"""Các phép lọc trên mảng float trong miền [0, 1]."""
import numpy as np
from PIL import Image


def gaussian(a, sigma):
    radius = int(np.ceil(3 * sigma))
    x = np.arange(-radius, radius + 1)
    weights = np.exp(-0.5 * (x / sigma) ** 2)
    weights /= weights.sum()
    for axis in (0, 1):
        pads = [(0, 0)] * a.ndim
        pads[axis] = (radius, radius)
        padded = np.pad(a, pads, mode="edge").swapaxes(0, axis)
        out = np.zeros_like(a).swapaxes(0, axis)
        for i, w in enumerate(weights):
            out += w * padded[i:i + out.shape[0]]
        a = out.swapaxes(0, axis)
    return a


def bilateral(a, radius=2, spatial_sigma=2):
    h, w = a.shape[:2]
    p = np.pad(a, ((radius, radius), (radius, radius), (0, 0)), mode="edge")
    total = np.zeros_like(a)
    norm = np.zeros((h, w), np.float32)
    for y in range(-radius, radius + 1):
        for x in range(-radius, radius + 1):
            near = p[radius+y:radius+y+h, radius+x:radius+x+w]
            distance = np.mean((near-a)**2, axis=2)
            weight = np.exp(-(x*x+y*y)/(2*spatial_sigma**2) - distance/(2*0.09**2))
            total += near * weight[:, :, None]
            norm += weight
    return total / norm[:, :, None]


def sobel(a):
    p = np.pad(a, 1, mode="edge")
    gx = p[:-2, 2:] + 2*p[1:-1, 2:] + p[2:, 2:] - p[:-2, :-2] - 2*p[1:-1, :-2] - p[2:, :-2]
    gy = p[2:, :-2] + 2*p[2:, 1:-1] + p[2:, 2:] - p[:-2, :-2] - 2*p[:-2, 1:-1] - p[:-2, 2:]
    return np.clip(np.hypot(gx, gy) / 2, 0, 1)


def bitmap(a):
    return Image.fromarray(np.rint(np.clip(a, 0, 1)*255).astype(np.uint8))


def render(image, style, strength, sigma, stage="result"):
    rgb = np.asarray(image, dtype=np.float32) / 255
    gray = rgb @ np.array([.299, .587, .114], dtype=np.float32)
    if stage == "gray":
        return bitmap(gray)
    color = style in ("water", "toon")
    if color:
        flat = bilateral(rgb)
        if style == "water":
            flat = gaussian(flat, sigma)
        smooth = flat @ np.array([.299, .587, .114], dtype=np.float32)
    else:
        smooth = gaussian(gray, sigma)
    if stage == "smooth":
        return bitmap(flat if color else smooth)
    if style == "ink":
        wide = gaussian(gray, 1.6*sigma)
        response = smooth + 14*(smooth-wide)
        lines = np.clip(-np.tanh(5*(response-.52)), 0, 1)
    else:
        lines = sobel(smooth)
    if stage == "edges":
        return bitmap(1-lines)
    if style == "pencil":
        base = np.minimum(1, (gray+.002)/(gaussian(gray, 3*sigma)+.002))
        art = np.repeat((base*(1-.85*lines))[:, :, None], 3, axis=2)
    elif style == "ink":
        art = (1-lines)[:, :, None]
    elif style == "toon":
        levels = round(4 + 4/sigma)
        art = np.round(flat*levels)/levels * (1-.9*lines[:, :, None])
    else:
        art = (.14+.86*flat)*(1-.52*lines[:, :, None])
    return bitmap((1-strength)*rgb + strength*art)
