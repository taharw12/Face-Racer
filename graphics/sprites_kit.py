# =============================================================
#  graphics/sprites_kit.py  —  أدوات الرسم: Canvas ورسم الـ sprites بسرعة
#  Owner: أحمد السعودي جاد الكريم جوده  (Part 6 — 3D art)
#  Team: Fsociety — Face Racer (Computational Perception)
#
#  Canvas: بنرسم أكبر 4 مرات وبنصغّر (supersampling) عشان الحواف تبقى ناعمة.
#  الصورة بتتخزن premultiplied + alpha، فالرسم فوق الطريق سريع:
#      out = background * (1 - alpha) + sprite
#  draw(img, name, cx, bottom_y, height) بيرسم أي sprite بأي حجم (والأحجام بتتحفظ في cache).
# =============================================================
import math
import random

import cv2
import numpy as np


SS = 4                       # supersampling
_BASE = {}                   # name -> (premult BGR float32, alpha float32 HxWx1)
_CACHE = {}                  # (name, h) -> (pre, inv_alpha)


# ------------------------------------------------------------------ drawing helpers
def shade(c, k):
    return tuple(int(max(0, min(255, v * k))) for v in c)


def mix(a, b, t):
    return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))


class Canvas:
    """رسم بالإحداثيات العادية، والكانفاس جوه أكبر SS مرة."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.img = np.zeros((h * SS, w * SS, 4), np.uint8)

    def _pts(self, pts):
        return np.int32(np.round(np.array(pts, np.float64) * SS))

    def _apply(self, mask, color, a):
        """بيحط اللون فوق اللي مرسوم (alpha "over") جوه الـ mask."""
        m = mask > 0
        if a >= 255:
            self.img[..., :3][m] = color
            self.img[..., 3][m] = 255
            return
        k = a / 255.0
        dst = self.img[m].astype(np.float32)
        da = dst[:, 3:4] / 255.0
        out_a = k + da * (1 - k)
        out_c = (np.float32(color) * k + dst[:, :3] * da * (1 - k)) / np.maximum(out_a, 1e-6)
        self.img[m] = np.concatenate([out_c, out_a * 255], axis=1).astype(np.uint8)

    def _mask(self):
        return np.zeros(self.img.shape[:2], np.uint8)

    def poly(self, pts, color, a=255):
        if a >= 255:
            cv2.fillPoly(self.img, [self._pts(pts)], (*color, 255))
            return
        m = self._mask()
        cv2.fillPoly(m, [self._pts(pts)], 255)
        self._apply(m, color, a)

    def gpoly(self, pts, c_top, c_bot, a=255, horizontal=False):
        """polygon بلون متدرّج (من فوق لتحت، أو من الشمال لليمين)."""
        p = self._pts(pts)
        x, y, w, h = cv2.boundingRect(p)
        x2, y2 = min(x + w, self.img.shape[1]), min(y + h, self.img.shape[0])
        x, y = max(0, x), max(0, y)
        if x2 <= x or y2 <= y:
            return
        mask = np.zeros((y2 - y, x2 - x), np.uint8)
        cv2.fillPoly(mask, [p - [x, y]], 255)
        n = (x2 - x) if horizontal else (y2 - y)
        t = np.linspace(0, 1, n, dtype=np.float32)
        grad = np.outer(1 - t, c_top) + np.outer(t, c_bot)          # n x 3
        if horizontal:
            block = np.broadcast_to(grad[None, :, :], (y2 - y, x2 - x, 3))
        else:
            block = np.broadcast_to(grad[:, None, :], (y2 - y, x2 - x, 3))
        roi = self.img[y:y2, x:x2]
        m = mask > 0
        roi[..., :3][m] = block[m].astype(np.uint8)
        roi[..., 3][m] = a

    def circle(self, c, r, color, a=255):
        m = self._mask()
        cv2.circle(m, tuple(int(v * SS) for v in c), int(r * SS), 255, -1)
        self._apply(m, color, a)

    def ellipse(self, c, axes, color, a=255, angle=0):
        m = self._mask()
        cv2.ellipse(m, tuple(int(v * SS) for v in c), tuple(int(v * SS) for v in axes), angle, 0, 360, 255, -1)
        self._apply(m, color, a)

    def line(self, p1, p2, color, thick, a=255):
        m = self._mask()
        cv2.line(m, tuple(int(v * SS) for v in p1), tuple(int(v * SS) for v in p2), 255,
                 max(1, int(thick * SS)))
        self._apply(m, color, a)

    def rect(self, x1, y1, x2, y2, color, a=255):
        self.poly([(x1, y1), (x2, y1), (x2, y2), (x1, y2)], color, a)

    def text(self, s, center, scale, color, thick=2):
        (tw, th), _ = cv2.getTextSize(s, cv2.FONT_HERSHEY_DUPLEX, scale * SS, int(thick * SS))
        org = (int(center[0] * SS - tw / 2), int(center[1] * SS + th / 2))
        cv2.putText(self.img, s, org, cv2.FONT_HERSHEY_DUPLEX, scale * SS, (*color, 255), int(thick * SS),
                    cv2.LINE_AA)

    def finish(self, blur=0):
        """premultiply ← تصغير (ده اللي بيعمل الحواف الناعمة) ← (pre, alpha)."""
        a = self.img[..., 3:4].astype(np.float32) / 255.0
        pre = self.img[..., :3].astype(np.float32) * a
        pre = cv2.resize(pre, (self.w, self.h), interpolation=cv2.INTER_AREA)
        a = cv2.resize(a, (self.w, self.h), interpolation=cv2.INTER_AREA)
        if blur:
            pre = cv2.GaussianBlur(pre, (0, 0), blur)
            a = cv2.GaussianBlur(a, (0, 0), blur)
        if a.ndim == 2:
            a = a[..., None]
        return pre, a


def lowpoly_blob(cv, cx, cy, rx, ry, base, seed, n=9):
    """كتلة low-poly (شجرة / شجيرة / صخرة): مثلثات بدرجات مختلفة، النور جاي من فوق شمال."""
    rng = random.Random(seed)
    outer, inner = [], []
    for i in range(n):
        a = 2 * math.pi * i / n + rng.uniform(-0.18, 0.18)
        r = rng.uniform(0.86, 1.05)
        outer.append((cx + math.cos(a) * rx * r, cy + math.sin(a) * ry * r))
        a2 = a + math.pi / n
        r2 = rng.uniform(0.45, 0.6)
        inner.append((cx + math.cos(a2) * rx * r2 - rx * 0.06, cy + math.sin(a2) * ry * r2 - ry * 0.08))
    light = (-0.6, -0.8)

    def tone(pts, extra=1.0):
        mx = sum(p[0] for p in pts) / 3 - cx
        my = sum(p[1] for p in pts) / 3 - cy
        d = math.hypot(mx, my) or 1
        k = 0.78 + 0.32 * ((mx * light[0] + my * light[1]) / d) * min(1, d / (0.5 * rx))
        return shade(base, k * extra * rng.uniform(0.95, 1.05))

    center = (cx - rx * 0.08, cy - ry * 0.1)
    for i in range(n):
        o1, o2 = outer[i], outer[(i + 1) % n]
        i1, i0 = inner[i], inner[i - 1]
        for tri in ((o1, o2, i1), (i0, o1, i1)):
            cv.poly(tri, tone(tri))
    for i in range(n):
        tri = (center, inner[i - 1], inner[i])
        cv.poly(tri, tone(tri, 1.08))


def _put(name, canvas, blur=0):
    _BASE[name] = canvas.finish(blur)


def aspect(name):
    pre, _ = _BASE[name]
    return pre.shape[1] / pre.shape[0]


# ------------------------------------------------------------------ drawing with cache
def _get(name, h):
    """الـ sprite بالطول ده (بنقرّب لأقرب 2 أو 4 بكسل عشان الـ cache)."""
    h = int(h)
    h = h if h < 40 else (h // 2) * 2 if h < 160 else (h // 4) * 4
    key = (name, h)
    hit = _CACHE.get(key)
    if hit is None:
        pre, a = _BASE[name]
        w = max(1, int(round(h * pre.shape[1] / pre.shape[0])))
        interp = cv2.INTER_AREA if h < pre.shape[0] else cv2.INTER_LINEAR
        pre_s = cv2.resize(pre, (w, h), interpolation=interp)
        a_s = cv2.resize(a, (w, h), interpolation=interp)
        if a_s.ndim == 2:
            a_s = a_s[..., None]
        hit = (pre_s, 1.0 - a_s)
        if len(_CACHE) > 4000:
            _CACHE.clear()
        _CACHE[key] = hit
    return hit


def draw(img, name, cx, bottom_y, height, opacity=1.0, additive=False, tint=None):
    """بيرسم الـ sprite وتحته في النص عند (cx, bottom_y)، بطول height بكسل."""
    if height < 2:
        return
    pre, inv = _get(name, height)
    h, w = pre.shape[:2]
    x0, y0 = int(round(cx - w / 2)), int(round(bottom_y - h))
    H, W = img.shape[:2]
    x1, y1, x2, y2 = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if x2 <= x1 or y2 <= y1:
        return
    sp = pre[y1 - y0:y2 - y0, x1 - x0:x2 - x0]
    roi = img[y1:y2, x1:x2]
    if tint is not None:
        sp = sp * np.float32(tint[0]) + (1 - inv[y1 - y0:y2 - y0, x1 - x0:x2 - x0]) * np.float32(tint[1])
    if additive:
        add = sp * np.float32(opacity)
        img[y1:y2, x1:x2] = np.minimum(roi.astype(np.float32) + add, 255).astype(np.uint8)
        return
    ia = inv[y1 - y0:y2 - y0, x1 - x0:x2 - x0]
    if opacity < 1.0:
        ia = 1.0 - (1.0 - ia) * np.float32(opacity)
        sp = sp * np.float32(opacity)
    img[y1:y2, x1:x2] = (roi.astype(np.float32) * ia + sp).astype(np.uint8)


def draw_rotated(img, name, cx, bottom_y, height, angle_deg, opacity=1.0):
    """زي draw بس بيميّل الـ sprite (للعربية وهي بتلف)."""
    if abs(angle_deg) < 0.3:
        return draw(img, name, cx, bottom_y, height, opacity)
    pre, inv = _get(name, height)
    h, w = pre.shape[:2]
    pad = int(0.25 * max(w, h))
    a = 1.0 - inv[..., 0]
    big_pre = cv2.copyMakeBorder(pre, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=0)
    big_a = cv2.copyMakeBorder(a, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=0)
    M = cv2.getRotationMatrix2D((pad + w / 2, pad + h * 0.85), -angle_deg, 1.0)
    size = (w + 2 * pad, h + 2 * pad)
    big_pre = cv2.warpAffine(big_pre, M, size, flags=cv2.INTER_LINEAR)
    big_a = cv2.warpAffine(big_a, M, size, flags=cv2.INTER_LINEAR)[..., None]
    x0, y0 = int(round(cx - w / 2 - pad)), int(round(bottom_y - h - pad))
    H, W = img.shape[:2]
    x1, y1, x2, y2 = max(0, x0), max(0, y0), min(W, x0 + size[0]), min(H, y0 + size[1])
    if x2 <= x1 or y2 <= y1:
        return
    sp = big_pre[y1 - y0:y2 - y0, x1 - x0:x2 - x0] * np.float32(opacity)
    ia = 1.0 - big_a[y1 - y0:y2 - y0, x1 - x0:x2 - x0] * np.float32(opacity)
    roi = img[y1:y2, x1:x2]
    img[y1:y2, x1:x2] = (roi.astype(np.float32) * ia + sp).astype(np.uint8)
