# =============================================================
#  ui/race_hud.py  —  شاشة السباق: نصين 3D + كروت الـ HUD الشفافة
#  Owner: محمد أحمد قياتي عبد الغني  (Part 8 — Input, HUD & leaderboard)
#  Team: Fsociety — Face Racer (Computational Perception)
#
#  draw_race(state, ...) بترجّع فريم جاهز لـ cv2.imshow.
#  كارت لكل لاعب (1ST / 2ND، السرعة، الـ boost)، وكارت الوقت والتقدّم في النص،
#  وصورة الكاميرا تحت، والعد التنازلي، وزرار الـ pause (بالماوس).
# =============================================================
import math
import time

import cv2
import numpy as np

from core import config as C
from game import engine as E
from graphics import scene3d as R
from ui import widgets as T
from ui.widgets import AA, FONT, VW, fmt_time, mix, panel


# ------------------------------------------------------------------ 3D race + floating HUD
_perf = {"t": 0.0, "n": 0, "last": time.perf_counter()}


def positions(state):
    """مين الأول ومين التاني (اللي خلّص الأول، وبعدين الأبعد)."""
    cars = [l.car for l in state.lanes]
    order = sorted(cars, key=lambda c: (not c.finished, c.finish_time or 0, -c.distance))
    return {c.pid: i + 1 for i, c in enumerate(order)}


def _player_card(img, car, pos, x1, t, right=False):
    w, h = 330, 118
    x2 = x1 + w
    y1 = 14
    T.rounded_rect(img, x1, y1, x2, y1 + h, r=16)
    acc_x = x2 - 6 if right else x1
    T.rounded_rect(img, acc_x, y1 + 14, acc_x + 6, y1 + h - 14, r=3, color=car.color, alpha=1.0)
    bcx = x1 + 52
    T.badge(img, bcx, y1 + 50, 30, "1ST" if pos == 1 else "2ND", T.GOLD if pos == 1 else T.SILVER)
    tx = x1 + 96
    T.text(img, car.name, (tx, y1 + 34), 0.68, T.INK, 2)
    kmh = int(car.speed * C.SPEED_TO_KMH)
    w_, _ = T.text(img, f"{kmh}", (tx, y1 + 78), 1.35, T.INK, 2)
    T.text(img, "km/h", (tx + w_ + 8, y1 + 78), 0.5, T.MUTED, 1)
    boosting = car.boost_t > 0
    val = car.boost_t / C.BOOST_DURATION if boosting else car.meter
    col = mix(C.NITRO_C, (255, 255, 255), 0.25 + 0.25 * math.sin(t * 18)) if boosting else \
        mix((0, 150, 220), C.ACCENT, car.meter)
    T.bar(img, tx, y1 + 90, x2 - 22, y1 + 104, val, col, glow=boosting or car.meter > 0.95, t=t)
    T.text(img, "BOOST!" if boosting else "BOOST", (x2 - 24, y1 + 78), 0.45,
           C.NITRO_C if boosting else T.MUTED, 1, right=True)
    # chips تحت الكارت
    cx = x1 + 6
    chips = []
    if car.shield:
        chips.append(("SHIELD", C.SHIELD_C))
    if car.freeze_t > 0:
        chips.append(("FROZEN", C.FREEZE_C))
    if car.finished:
        chips.append((fmt_time(car.finish_time), C.GOOD))
    chips.append((f"HITS {car.crashes}", T.MUTED))
    for label, col in chips:
        cx += T.chip(img, cx, y1 + h + 8, label, col) + 8


def _center_card(img, state, t):
    cx = C.WIN_W // 2
    T.rounded_rect(img, cx - 150, 14, cx + 150, 96, r=16)
    T.text(img, fmt_time(state.time), (cx, 52), 1.0, T.INK, 2, center=True)
    mode = "1P vs CPU" if state.mode == "CPU" else "2 PLAYERS"
    T.text(img, f"{state.level}  |  {mode}", (cx, 72), 0.42, T.MUTED, 1, center=True)
    x1, x2, y = cx - 120, cx + 108, 84
    cv2.line(img, (x1, y), (x2, y), (90, 85, 80), 4, AA)
    for k in range(6):
        col = (245, 245, 245) if k % 2 == 0 else (20, 20, 20)
        cv2.rectangle(img, (x2 + 4 + (k % 3) * 4, y - 6 + (k // 3) * 4), (x2 + 8 + (k % 3) * 4, y - 2 + (k // 3) * 4),
                      col, -1)
    for lane, dy in zip(state.lanes, (-1, 1)):
        px = int(x1 + (x2 - x1) * E.progress(lane.car))
        cv2.circle(img, (px, y + dy * 2), 6, lane.car.color, -1, AA)
        cv2.circle(img, (px, y + dy * 2), 6, (255, 255, 255), 1, AA)


def _hint(img, msg, x, right=False):
    (w, h), _ = cv2.getTextSize(msg, FONT, 0.52, 1)
    x1 = x - w - 28 if right else x
    T.rounded_rect(img, x1, C.WIN_H - 50, x1 + w + 28, C.WIN_H - 16, r=17, alpha=0.6)
    T.text(img, msg, (x1 + 14, C.WIN_H - 27), 0.52, T.INK, 1, shadow=False)


def _count_in(img, cx, cy, state):
    if state.phase == "countdown":
        n = math.ceil(state.countdown)
        k = state.countdown - math.floor(state.countdown)       # 1 ← 0 خلال الثانية
        r = int(62 + 26 * k)
        T.rounded_rect(img, cx - r, cy - r, cx + r, cy + r, r=r, color=(30, 22, 16), alpha=0.55)
        cv2.circle(img, (cx, cy), r, C.ACCENT, 4, AA)
        sc = 2.6 + 0.8 * k
        T.text(img, str(n), (cx, cy + int(18 * sc)), sc, T.INK, 5, center=True)
    elif state.phase == "race" and state.time < 0.9:
        k = 1 - state.time / 0.9
        sc = 2.6 + 1.2 * (1 - k)
        T.text(img, "GO!", (cx, cy + int(18 * sc)), sc, mix((40, 60, 40), C.GOOD, k), 6, center=True)


def draw_race(state, t, fps=None, hints=(None, None), cam=None, ui=None, hud=True):
    """hud=False للسباق اللي ورا المنيو (من غير كروت ولا عد تنازلي)."""
    t0 = time.perf_counter()
    frame = np.empty((C.WIN_H, C.WIN_W, 3), np.uint8)
    rw, rh = int(VW * C.RENDER_SCALE), int(C.WIN_H * C.RENDER_SCALE)
    k = 1.0 / C.RENDER_SCALE
    l0, l1 = state.lanes
    infos = []
    for i, (lane, other) in enumerate(((l0, l1), (l1, l0))):
        img, info = R.render_view(lane, other, t, rw, rh, state.seed)
        frame[:, i * VW:(i + 1) * VW] = cv2.resize(img, (VW, C.WIN_H), interpolation=cv2.INTER_LINEAR)
        infos.append(info)
    # الفاصل في النص
    cv2.rectangle(frame, (VW - 3, 0), (VW + 3, C.WIN_H), (30, 22, 16), -1)
    cv2.line(frame, (VW, 0), (VW, C.WIN_H), C.ACCENT, 2, AA)
    if not hud:
        return frame
    # رسايل فوق العربيات (BOOST! / CRASH! ...)
    for i, (lane, info) in enumerate(zip(state.lanes, infos)):
        car = lane.car
        if car.msg_t > 0:
            a = min(1.0, car.msg_t * 3)
            col = mix((60, 60, 60), (90, 90, 255) if car.msg in ("CRASH!", "OIL!", "FROZEN!") else C.ACCENT, a)
            T.text(frame, car.msg, (i * VW + info["car_x"] * k, info["car_y"] * k - 18 - (1 - a) * 24), 0.95, col, 2,
                   center=True)
    # HUD
    pos = positions(state)
    _player_card(frame, l0.car, pos[l0.car.pid], 14, t)
    _player_card(frame, l1.car, pos[l1.car.pid], C.WIN_W - 344, t, right=True)
    _center_card(frame, state, t)
    if hints[0]:
        _hint(frame, hints[0], 16)
    if hints[1]:
        _hint(frame, hints[1], C.WIN_W - 16, right=True)
    if cam is not None:                                       # صورة الكاميرا تحت في النص
        tw, th_ = 240, 180
        thumb = cv2.resize(cam, (tw, th_))
        y1, x1 = C.WIN_H - th_ - 14, VW - tw // 2
        T.rounded_rect(frame, x1 - 5, y1 - 5, x1 + tw + 5, y1 + th_ + 5, r=10, color=(30, 22, 16), alpha=0.8)
        frame[y1:y1 + th_, x1:x1 + tw] = thumb
        cv2.rectangle(frame, (x1, y1), (x1 + tw, y1 + th_), C.ACCENT, 2)
    for i in range(2):
        _count_in(frame, i * VW + VW // 2, int(C.WIN_H * 0.42), state)
    if fps is not None:
        T.text(frame, f"{fps:4.0f} FPS", (C.WIN_W - 14, C.WIN_H - 60), 0.42, T.MUTED, 1, right=True)
    if ui is not None:
        pause_button(frame, ui)
    if C.DEBUG:
        _perf["t"] += time.perf_counter() - t0
        _perf["n"] += 1
        if time.perf_counter() - _perf["last"] > 5:
            print(f"render: {_perf['t'] / max(1, _perf['n']) * 1000:.1f} ms / frame")
            _perf.update(t=0.0, n=0, last=time.perf_counter())
    return frame


def pause_button(img, ui):
    """زرار الـ pause فوق في النص."""
    x1, y1, s = C.WIN_W // 2 - 24, C.HUD_H + 10, 48
    hov = ui.over(x1, y1, x1 + s, y1 + s)
    col = C.ACCENT if hov else (150, 150, 160)
    panel(img, x1, y1, x1 + s, y1 + s, (44, 44, 58) if hov else (18, 18, 24), 0.85, border=col)
    cv2.rectangle(img, (x1 + 15, y1 + 13), (x1 + 21, y1 + 35), col, -1)
    cv2.rectangle(img, (x1 + 27, y1 + 13), (x1 + 33, y1 + 35), col, -1)
    ui.add(x1, y1, x1 + s, y1 + s, "pause")
