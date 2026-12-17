# =============================================================
#  graphics/road3d.py  —  الكاميرا والسما والطريق (pseudo-3D)
#  Owner: حازم محمد سيد محمود  (Part 5 — 3D graphics)
#  Team: Fsociety — Face Racer (Computational Perception)
#
#  أي نقطة في العالم (x جانبي، y ارتفاع، z قدام الكاميرا) بتتحول للشاشة:
#      sx = W/2 + (x - cam_x) * F / z        sy = horizon + (CAM_H - y) * F / z
#  الطريق متقسم segments، بنرسمها polygons من البعيد للقريب، وبيلف يمين وشمال
#  للشكل بس (الـ gameplay طريق مستقيم، فالتصادم هو هو اللي بتشوفه).
#  draw_world() بترسم السما + الجبال + الأرض + الطريق، والباقي في scene3d.py.
# =============================================================
import math
import random
from types import SimpleNamespace

import cv2
import numpy as np

from core import config as C


# ---------------------------------------------------------------- camera / world
CAM_H = 150.0               # ارتفاع الكاميرا
CAM_BACK = 220.0            # الكاميرا ورا العربية بالمسافة دي
HORIZON = 0.34              # مكان الأفق من فوق (نسبة من الطول)
CAR_BOTTOM = 0.935          # ضهر العربية بيقف هنا على الشاشة (نسبة من الطول)
CAR_VIS = 1.45              # العربية مرسومة أعرض شوية من مقاس التصادم
SEG = 80.0                  # طول الـ segment
FOLLOW = 0.75               # الكاميرا بتمشي ورا العربية في الجنب بالنسبة دي
RAIL_OFF = C.ROAD_W / 2 + 70
SHORE_OFF = C.ROAD_W / 2 + 330
WATER_OFF = SHORE_OFF + 50
CURVE_AMP = 1.7e-4
START_LINE = 420.0          # خط البداية قدام العربيات بالمسافة دي


# ---------------------------------------------------------------- colors (BGR)
SKY_TOP = (205, 105, 35)
SKY_LOW = (250, 222, 185)
HAZE = (235, 215, 190)
GRASS = [(70, 168, 92), (62, 154, 82)]
FAR_GRASS = (120, 175, 125)
ROAD_C = [(96, 92, 90), (88, 84, 82)]
RUMBLE = [(52, 52, 215), (240, 240, 240)]
LINE = (235, 235, 235)
YELLOW = (40, 200, 250)
SAND = (150, 190, 205)
WATER = [(205, 150, 60), (195, 140, 52)]
RAIL_TOP = (215, 215, 222)
RAIL_LOW = (150, 150, 158)
POST = (95, 95, 102)
SHADOW = (52, 50, 50)
_bg_cache = {}
_haze_cache = {}


# ---------------------------------------------------------------- curves
def _curve_params(seed):
    r = random.Random(seed * 7 + 1)
    return r.uniform(0, 6.28), r.uniform(0, 6.28), r.choice([-1, 1])


def curve_at(d, prm):
    p1, p2, sgn = prm
    return CURVE_AMP * sgn * (0.65 * math.sin(d / 2300.0 + p1) + 0.35 * math.sin(d / 5100.0 + p2))


def heading(d, prm):
    """تكامل المنحنى (بيحرك الجبال والسما وانت بتلف)."""
    p1, p2, sgn = prm
    return CURVE_AMP * sgn * (-0.65 * 2300 * math.cos(d / 2300.0 + p1) - 0.35 * 5100 * math.cos(d / 5100.0 + p2))


# ---------------------------------------------------------------- background (مرة واحدة)
def _ridge(xs, pw, parts, base, rng):
    """خط الجبل: قمم حادة (1 - |sin|)^1.5 بترددات صحيحة عشان الصورة تتلف من غير قطع."""
    y = np.full(xs.shape, base, np.float32)
    for f, amp in parts:
        ph = rng.uniform(0, 6.28)
        y -= amp * (1 - np.abs(np.sin(np.pi * f * xs / pw + ph))) ** 1.5
    return y


def _background(w, h):
    key = (w, h)
    if key in _bg_cache:
        return _bg_cache[key]
    hy = int(h * HORIZON)
    pw = w * 4
    rng = random.Random(42)
    img = np.zeros((hy + 2, pw, 3), np.uint8)
    t = np.linspace(0, 1, hy + 2, dtype=np.float32)[:, None] ** 1.3
    img[:] = (np.outer(1 - t, SKY_TOP) + np.outer(t, SKY_LOW)).reshape(hy + 2, 1, 3).astype(np.uint8)
    # clouds: طبقة ناعمة، وبتتلف على العرض كله (مفيش خط مقطوع)
    half_w = pw // 2
    cl = np.zeros((hy // 2 + 1, half_w), np.float32)
    for _ in range(16):
        cx, cy = rng.uniform(0, half_w), rng.uniform(hy * 0.05, hy * 0.24)
        s_ = rng.uniform(0.5, 1.1) * h * 0.02
        puffs = [(rng.uniform(-1.6, 1.6) * s_, rng.uniform(-0.5, 0.1) * s_, rng.uniform(0.7, 1.15) * s_)
                 for _ in range(6)]
        for shift in (-half_w, 0, half_w):
            for dx_, dy_, r_ in puffs:
                cv2.circle(cl, (int(cx + dx_ + shift), int(cy + dy_)), int(r_), 1.0, -1)
            cv2.rectangle(cl, (int(cx - 1.6 * s_ + shift), int(cy)), (int(cx + 1.6 * s_ + shift), int(cy + 0.45 * s_)),
                          1.0, -1)
    cl = cv2.GaussianBlur(cl, (0, 0), max(0.8, h * 0.0018))
    cl = cv2.resize(cl, (pw, hy + 2))[..., None] * 0.92
    img = (img * (1 - cl) + np.float32((255, 253, 252)) * cl).astype(np.uint8)
    xs = np.arange(pw, dtype=np.float32)
    Y = np.arange(hy + 2, dtype=np.float32)[:, None]
    # جبال: البعيدة أفتح، وعليها تلج
    layers = [
        (_ridge(xs, pw, [(5, h * 0.11), (11, h * 0.05), (23, h * 0.02)], hy - h * 0.015, rng), (200, 175, 150), True),
        (_ridge(xs, pw, [(7, h * 0.075), (16, h * 0.03), (31, h * 0.012)], hy, rng), (170, 145, 118), True),
        (_ridge(xs, pw, [(9, h * 0.035), (21, h * 0.012)], hy + 2, rng), (105, 140, 95), False),
    ]
    for ridge, col, snow in layers:
        mask = Y >= ridge[None, :]
        # ناحية النور أفتح والناحية التانية أغمق (تدريجي على ميل الجبل الكبير)
        slope = cv2.GaussianBlur(np.gradient(ridge)[None, :].astype(np.float32), (0, 0), 4)[0]
        light = (0.97 - 0.13 * np.tanh(slope * 3)).astype(np.float32)
        layer = (np.float32(col)[None, :] * light[:, None]).clip(0, 255).astype(np.uint8)[None, :, :]
        img = np.where(mask[..., None], np.broadcast_to(layer, img.shape), img)
        if snow:
            top = ridge.min()
            peak = top + (hy - top) * 0.32
            snow_m = mask & (Y < peak + 4 * np.sin(xs / 11)[None, :] + (Y - ridge[None, :]) * 0)
            snow_col = (250 - 22 * (np.tanh(slope * 3) + 1) / 2).astype(np.uint8)
            img[snow_m] = np.broadcast_to(np.stack([snow_col, snow_col, snow_col + 0], -1)[None], img.shape)[snow_m]
    # خط شجر بعيد عند الأفق
    tree_line = hy - (h * 0.012) * (1 + np.abs(np.sin(xs / 7.0)) + 0.6 * np.abs(np.sin(xs / 3.1)))
    img[Y >= tree_line[None, :]] = (70, 115, 70)
    _bg_cache[key] = (img, hy, pw)
    return _bg_cache[key]


def _haze(w, h):
    """ضباب خفيف حوالين الأفق: بيدّي إحساس بالمسافة."""
    key = (w, h)
    if key not in _haze_cache:
        hy = int(h * HORIZON)
        up, down = int(h * 0.05), int(h * 0.15)
        a = np.concatenate([np.linspace(0.0, 0.5, up, dtype=np.float32) ** 1.5,
                            np.linspace(0.5, 0.0, down, dtype=np.float32) ** 1.8])[:, None, None]
        _haze_cache[key] = (hy - up, up + down, 1.0 - a, np.float32(HAZE) * a)
    return _haze_cache[key]


def draw_world(lane, t, w, h, seed=0):
    """بيرسم السما والجبال والطريق، وبيرجّع الكاميرا والـ segments للمشهد."""
    car = lane.car
    prm = _curve_params(seed)
    bg, hy0, pw = _background(w, h)
    img = np.empty((h, w, 3), np.uint8)

    # ---- camera ----
    boost = 1.0 if car.boost_t > 0 else 0.0
    F0 = (CAR_BOTTOM - HORIZON) * h * (CAM_BACK - C.CAR_H / 2) / CAM_H
    F = F0 * (1 - 0.07 * boost)                           # FOV أوسع شوية وقت الـ boost
    shake = lane.shake / 0.3 if lane.shake > 0 else 0.0
    rnd = random.Random(int(t * 60))
    hy = hy0 + (rnd.uniform(-1, 1) * 6 * shake if shake else 0)
    cam_x = car.x * FOLLOW + (rnd.uniform(-1, 1) * 10 * shake if shake else 0)
    cam_d = car.distance - CAM_BACK
    z_near = CAM_H * F / (h - hy) * 0.98
    W2 = w / 2.0

    # ---- sky (بيتحرك مع اللفة) ----
    off = int(heading(car.distance, prm) * w * 2.2 + cam_x * 0.15) % pw
    if off + w <= pw:
        img[:hy0] = bg[:hy0, off:off + w]
    else:
        k = pw - off
        img[:hy0, :k] = bg[:hy0, off:]
        img[:hy0, k:] = bg[:hy0, :w - k]
    img[hy0:] = FAR_GRASS

    # ---- segments (z & curve offset عند كل حد) ----
    first = math.floor((cam_d + z_near) / SEG)
    if first * SEG - cam_d < 20:
        first += 1
    n = int(C.DRAW_DISTANCE / SEG) + 2
    ks = np.arange(first, first + n + 1)
    dk = ks * SEG
    zk = dk - cam_d
    p1, p2, sgn = prm
    curv = CURVE_AMP * sgn * (0.65 * np.sin(dk / 2300.0 + p1) + 0.35 * np.sin(dk / 5100.0 + p2))
    step = np.diff(np.concatenate([[0.0], zk]))
    dxs = np.cumsum(curv * step)
    xo = np.cumsum(dxs * step)
    xo -= np.interp(CAM_BACK, zk, xo)                     # نص الطريق عند العربية = 0
    sc = F / zk                                           # scale لكل حد
    sy = hy + CAM_H * sc                                  # مكان الأرض على الشاشة

    def X(lat, i):
        return W2 + (lat + xo[i] - cam_x) * sc[i]

    def L(lat):
        return W2 + (lat + xo - cam_x) * sc

    # segment j = بين الحد j (قريب) و j+1 (بعيد)
    near_y, far_y = sy[:-1], sy[1:]
    vis = (near_y >= hy - 1) & (far_y <= h + 2)
    seg_id = ks[:-1]

    def quads(l, r, mask):
        xl, xr = L(l), L(r)
        q = np.stack([np.stack([xl[1:], far_y], -1), np.stack([xr[1:], far_y], -1),
                      np.stack([xr[:-1], near_y], -1), np.stack([xl[:-1], near_y], -1)], 1)
        return list(np.int32(np.round(q[mask & vis])))

    half = C.ROAD_W / 2
    kerb = 26
    even3 = (seg_id // 3) % 2 == 0
    even2 = (seg_id // 2) % 2 == 0
    even1 = seg_id % 2 == 0
    full = np.ones_like(vis)
    bands = np.stack([np.stack([np.zeros_like(far_y), far_y], -1), np.stack([np.full_like(far_y, w), far_y], -1),
                      np.stack([np.full_like(near_y, w), near_y], -1), np.stack([np.zeros_like(near_y), near_y], -1)], 1)
    layers = [
        (list(np.int32(np.round(bands[vis & even3]))), GRASS[0]),
        (list(np.int32(np.round(bands[vis & ~even3]))), GRASS[1]),
        (quads(SHORE_OFF, WATER_OFF, full), SAND),
        (quads(WATER_OFF, WATER_OFF + 20000, even2), WATER[0]),
        (quads(WATER_OFF, WATER_OFF + 20000, ~even2), WATER[1]),
        (quads(-half, half, even3), ROAD_C[0]),
        (quads(-half, half, ~even3), ROAD_C[1]),
        (quads(-half - kerb, -half, even1) + quads(half, half + kerb, even1), RUMBLE[0]),
        (quads(-half - kerb, -half, ~even1) + quads(half, half + kerb, ~even1), RUMBLE[1]),
        (quads(half - 18, half - 10, full)
         + sum((quads(-half + ln * C.ROAD_W / C.LANES - 5, -half + ln * C.ROAD_W / C.LANES + 5, even1)
                for ln in range(1, C.LANES)), []), LINE),
        (quads(-half + 10, -half + 18, full), YELLOW),
    ]
    # خط البداية والنهاية (مربعات)
    cols = 8
    for d_line in (START_LINE, float(C.TRACK_LENGTH)):
        on = (dk[:-1] <= d_line + 80) & (dk[1:] >= d_line)
        if on.any():
            for c_ in range(cols):
                lx = -half + c_ * C.ROAD_W / cols
                layers.append((quads(lx, lx + C.ROAD_W / cols, on),
                               (245, 245, 245) if c_ % 2 == 0 else (25, 25, 28)))
    for ps, col in layers:
        if ps:
            cv2.fillPoly(img, ps, col, cv2.LINE_AA)

    return SimpleNamespace(img=img, F=F, hy=hy, cam_x=cam_x, cam_d=cam_d, z_near=z_near, W2=W2,
                           ks=ks, zk=zk, xo=xo, sc=sc, sy=sy, X=X)
