# =============================================================
#  ui/menus.py  —  كل الشاشات: المنيو، الأسامي، الكاميرا، النتيجة، الـ leaderboard
#  Owner: فارس أحمد محمد زايد  (Part 10 — Menus, UI & report)
#  Team: Fsociety — Face Racer (Computational Perception)
#
#  كل شاشة بترسم أزرارها بالماوس (ui) وبترجّع صورة.
#  draw_camera_test = أصغر نسخة شغالة (LEFT / STRAIGHT / RIGHT + الابتسامة + الحساسية).
# =============================================================
import math

import cv2
import numpy as np

from core import config as C
from ui import widgets as T
from ui.widgets import AA, TITLE_FONT, _bar, button, button_row, fmt_time, panel, spinner, text, wrap


# ------------------------------------------------------------------ screens
def draw_title(img, sub=True):
    cx = C.WIN_W // 2
    text(img, "FACE RACER", (cx + 4, 168 + 4), 3.2, (0, 0, 0), 9, center=True, font=TITLE_FONT, shadow=False)
    text(img, "FACE RACER", (cx, 168), 3.2, C.ACCENT, 9, center=True, font=TITLE_FONT, shadow=False)
    text(img, "FACE RACER", (cx, 168), 3.2, C.WHITE, 2, center=True, font=TITLE_FONT, shadow=False)
    if sub:
        text(img, "tilt your head to steer  -  smile to boost", (cx, 210), 0.75, (230, 230, 230), 1, center=True)


MENU_ITEMS = ["cpu", "2p", "control", "level", "test", "board", "quit"]
CAM_STATUS_COLOR = {"ready": C.GOOD, "starting": C.ACCENT, "problem": C.BAD}


def draw_menu(bg, level, control, sel, t, ui=None, notice=None, fullscreen=False, cam_status=None):
    img = bg.copy()
    panel(img, 0, 0, C.WIN_W, C.WIN_H, (10, 10, 14), 0.55)
    draw_title(img)
    x, w = C.WIN_W // 2 - 230, 460
    labels = {"cpu": ("1", "1 PLAYER  vs  CPU"), "2p": ("2", "2 PLAYERS"),
              "control": ("C", f"CONTROL:  {control}"), "level": ("L", f"LEVEL:  {level}"),
              "test": ("T", "CAMERA TEST"), "board": ("B", "LEADERBOARD"), "quit": ("ESC", "QUIT")}
    for i, item in enumerate(MENU_ITEMS):
        k, label = labels[item]
        y = 236 + i * 54
        button(img, ui, x, y, w, 44, label, item, key=k, active=(i == sel), hover=False)
        if item == "control" and control == "CAMERA" and cam_status:
            col = CAM_STATUS_COLOR.get(cam_status, C.WHITE)
            cv2.circle(img, (x + w - 110, y + 22), 6, col, -1, AA)
            text(img, cam_status, (x + w - 96, y + 28), 0.5, col, 1)
    button(img, ui, C.WIN_W - 214, 14, 200, 40, "WINDOW" if fullscreen else "FULLSCREEN", "full",
           key="F", scale=0.55)
    text(img, "mouse: click a button      keyboard: W / S + ENTER, or the key",
         (C.WIN_W // 2, 636), 0.5, (200, 200, 200), 1, center=True)
    if notice:
        lines = wrap(notice, 0.55, 980)[:2]
        y1 = 652
        panel(img, C.WIN_W // 2 - 510, y1, C.WIN_W // 2 + 510, y1 + 14 + 24 * len(lines), (20, 20, 80), 0.88)
        for i, ln in enumerate(lines):
            text(img, ln, (C.WIN_W // 2, y1 + 28 + 24 * i), 0.55, C.WHITE, 1, center=True)
    else:
        text(img, "keyboard driving:  P1  A / D + W      P2  J / L + I      P pause",
             (C.WIN_W // 2, C.WIN_H - 26), 0.55, (220, 220, 220), 1, center=True)
    return img


def draw_names(bg, names, active, n, control, t, ui=None, cam_status=None):
    img = bg.copy()
    panel(img, 0, 0, C.WIN_W, C.WIN_H, (10, 10, 14), 0.72)
    cx = C.WIN_W // 2
    text(img, "WHO IS RACING?", (cx, 130), 1.8, C.ACCENT, 4, center=True, font=TITLE_FONT)
    cols = [C.P1_COLOR, C.P2_COLOR]
    for i in range(n):
        y = 190 + i * 120
        on = i == active
        side = ("  (left side)" if i == 0 else "  (right side)") if n == 2 else ""
        text(img, f"PLAYER {i + 1}{side}", (cx - 300, y), 0.65, cols[i], 2)
        x1, y1, x2, y2 = cx - 300, y + 14, cx + 300, y + 84
        hov = ui is not None and ui.over(x1, y1, x2, y2)
        panel(img, x1, y1, x2, y2, (32, 32, 44) if hov else (20, 20, 28), 0.9,
              border=C.ACCENT if on else (150, 150, 160) if hov else (90, 90, 100))
        cursor = "_" if on and int(t * 2) % 2 == 0 else " "
        text(img, names[i] + (cursor if on else ""), (x1 + 20, y + 64), 1.3, C.WHITE, 2)
        if ui is not None:
            ui.add(x1, y1, x2, y2, f"field{i}")
    y = 190 + n * 120 + 6
    text(img, "type the name on the keyboard (A-Z, 0-9)      click a box or press TAB to switch player",
         (cx, y), 0.55, (210, 210, 210), 1, center=True)
    button_row(img, ui, y + 24, [("START", "start", "ENTER"), ("BACK", "back", "ESC")])
    if control == "CAMERA":
        col = CAM_STATUS_COLOR.get(cam_status, (200, 200, 200))
        text(img, f"camera: {cam_status or '-'}", (cx, y + 112), 0.6, col, 1, center=True)
    else:
        text(img, "control: KEYBOARD", (cx, y + 112), 0.6, (170, 170, 180), 1, center=True)
    return img


def _cam_big(img, cam, x, y, w, h):
    th = cv2.resize(cam, (w, h))
    img[y:y + h, x:x + w] = th
    cv2.rectangle(img, (x, y), (x + w, y + h), C.ACCENT, 2)


def draw_calibration(bg, cam, pipe, names, t, ui=None):
    img = bg.copy()
    panel(img, 0, 0, C.WIN_W, C.WIN_H, (10, 10, 14), 0.82)
    cx = C.WIN_W // 2
    text(img, "CALIBRATION", (cx, 62), 1.5, C.ACCENT, 3, center=True, font=TITLE_FONT)
    text(img, "look straight at the screen  -  keep a normal face, no smile", (cx, 98), 0.7, C.WHITE, 1,
         center=True)
    _cam_big(img, cam, cx - 280, 114, 560, 420)
    k = pipe.calibration_progress()
    cv2.rectangle(img, (cx - 280, 548), (cx + 280, 564), (40, 40, 48), -1)
    cv2.rectangle(img, (cx - 280, 548), (cx - 280 + int(560 * k), 564), C.GOOD, -1)
    status = []
    for i, pid in enumerate(pipe.pids):
        f = pipe.out[pid]["face"]
        status.append(f"{names[i]}: {'OK' if f is not None and not f.held else 'NO FACE'}")
    text(img, "     ".join(status), (cx, 594), 0.65, C.WHITE, 1, center=True)
    button_row(img, ui, 618, [("SKIP", "skip", "SPACE"), ("BACK", "back", "ESC")], h=46)
    return img


def slider(img, ui, x1, x2, y, value, vmin, vmax, label, action, keys):
    """slider بالماوس (دوس أو اسحب) وبالكيبورد."""
    k = (value - vmin) / (vmax - vmin)
    text(img, label, (x1 - 250, y + 6), 0.55, C.WHITE, 1)
    text(img, keys, (x1 - 250, y + 26), 0.42, (160, 160, 170), 1)
    hov = ui is not None and ui.over(x1 - 10, y - 16, x2 + 10, y + 16)
    T.bar(img, x1, y - 6, x2, y + 6, k, C.ACCENT if hov else (0, 170, 230))
    kx = int(x1 + (x2 - x1) * k)
    cv2.circle(img, (kx, y), 11 if hov else 9, (255, 255, 255), -1, AA)
    cv2.circle(img, (kx, y), 11 if hov else 9, C.ACCENT, 2, AA)
    text(img, f"{value:.1f}x", (x2 + 18, y + 7), 0.6, C.WHITE, 1)
    if ui is not None:
        ui.add(x1 - 10, y - 16, x2 + 10, y + 16, action)


def draw_camera_test(cam, pipe, fps, t, ui=None, cam_index=0, cam_fps=0.0, sens=(1.0, 1.0)):
    """أصغر نسخة شغالة: الشاشة بتكتب LEFT / STRAIGHT / RIGHT وقيمة الابتسامة، والحساسية."""
    img = np.full((C.WIN_H, C.WIN_W, 3), (30, 22, 16), np.uint8)
    text(img, "CAMERA TEST", (24, 64), 1.4, C.ACCENT, 3, font=TITLE_FONT)
    _cam_big(img, cam, 24, 92, 600, 450)
    x = 664
    cols = {"p1": C.P1_COLOR, "p2": C.P2_COLOR}
    for i, pid in enumerate(pipe.pids):
        o, y = pipe.out[pid], 116 + i * 186
        panel(img, x - 12, y - 30, C.WIN_W - 20, y + 150, (40, 30, 22), 0.9)
        text(img, pid.upper(), (x, y), 0.8, cols[pid], 2)
        text(img, o["label"], (x, y + 52), 1.5, C.WHITE, 3)
        text(img, f"angle {pipe.steer[pid].angle:+5.1f} deg", (x + 330, y + 46), 0.55, (180, 180, 190), 1)
        text(img, "steer", (x, y + 90), 0.5, (180, 180, 190), 1)
        _bar(img, x + 70, y + 78, 400, 16, o["steer"], cols[pid], signed=True)
        text(img, "smile", (x, y + 126), 0.5, (180, 180, 190), 1)
        T.bar(img, x + 70, y + 114, x + 470, y + 130, o["happy"], C.ACCENT if o["boost"] else (0, 150, 200),
              glow=o["boost"])
        if o["boost"]:
            text(img, "BOOST", (x + 485, y + 128), 0.6, C.ACCENT, 2)
    sy = 490 if pipe.n == 2 else 330
    panel(img, x - 12, sy - 34, C.WIN_W - 20, sy + 92, (40, 30, 22), 0.9)
    slider(img, ui, x + 250, x + 470, sy, sens[0], C.SENS_MIN, C.SENS_MAX, "STEER SENSITIVITY", "slider_steer",
           "keys  [  ]")
    slider(img, ui, x + 250, x + 470, sy + 52, sens[1], C.SENS_MIN, C.SENS_MAX, "SMILE SENSITIVITY",
           "slider_smile", "keys  -  =")
    ms = pipe.ms
    text(img, f"YuNet {ms['detect']:.1f} ms   steering {ms['steer']:.2f} ms   smile ({pipe.smile_method}) "
              f"{ms['boost']:.1f} ms   total {ms['total']:.1f} ms   |   camera {cam_fps:.0f} FPS   game {fps:.0f} FPS",
         (24, 576), 0.52, (200, 200, 210), 1)
    button_row(img, ui, 606, [("CALIBRATE", "calib", "K"), ("1 PLAYER", "one", "1"), ("2 PLAYERS", "two", "2"),
                              (f"CAMERA {cam_index}", "camidx", "N"), ("BACK", "back", "ESC")], h=48)
    text(img, "calibrate: look straight, no smile.   sensitivity is saved for next time.", (C.WIN_W // 2, 690),
         0.5, (170, 170, 180), 1, center=True)
    if pipe.calibrating:
        text(img, f"CALIBRATING... {int(pipe.calibration_progress() * 100)}%", (324, 320), 1.0, C.GOOD, 2,
             center=True)
    return img


def draw_camera_setup(bg, info, t, ui=None):
    """شاشة تجهيز الكاميرا: بتقول إيه الشغال وإيه لأ، وإزاي نصلحه."""
    img = bg.copy()
    panel(img, 0, 0, C.WIN_W, C.WIN_H, (10, 10, 14), 0.84)
    cx = C.WIN_W // 2
    text(img, "CAMERA SETUP", (cx, 74), 1.6, C.ACCENT, 3, center=True, font=TITLE_FONT)
    x1, x2 = 150, C.WIN_W - 150
    y = 112
    if info.get("busy"):
        spinner(img, x1 + 22, y + 22, t)
        text(img, info["busy"], (x1 + 56, y + 30), 0.75, C.WHITE, 1)
        dl = info.get("download")
        if dl:
            done, total = dl
            k = done / total if total else 0
            cv2.rectangle(img, (x1 + 56, y + 44), (x2, y + 56), (40, 40, 48), -1)
            cv2.rectangle(img, (x1 + 56, y + 44), (x1 + 56 + int((x2 - x1 - 56) * k), y + 56), C.GOOD, -1)
        y += 76
    rows = [(label, state, detail, wrap(detail, 0.5, x2 - x1 - 90)[:2]) for label, state, detail in info["rows"]]
    height = sum(46 + 20 * max(1, len(lines)) for *_, lines in rows)
    panel(img, x1, y, x2, y + 10 + height, (20, 20, 28), 0.9, border=(90, 90, 100))
    dot = {"ok": C.GOOD, "fail": C.BAD, "warn": C.ACCENT, "info": (150, 150, 160), "wait": C.ACCENT}
    word = {"ok": "OK", "fail": "PROBLEM", "warn": "CHECK", "info": "-", "wait": "..."}
    ry = y + 14
    for label, state, detail, lines in rows:
        col = dot.get(state, C.WHITE)
        if state == "wait":
            spinner(img, x1 + 30, ry + 22, t, r=10)
        else:
            cv2.circle(img, (x1 + 30, ry + 22), 10, col, -1, AA)
        text(img, label, (x1 + 56, ry + 28), 0.65, C.WHITE, 1)
        text(img, word.get(state, ""), (x2 - 20, ry + 28), 0.6, col, 2, right=True)
        for i, ln in enumerate(lines):
            text(img, ln, (x1 + 56, ry + 52 + 20 * i), 0.5, (180, 180, 190), 1)
        ry += 46 + 20 * max(1, len(lines))
    y = ry + 12
    for ln in wrap(info.get("message", ""), 0.6, x2 - x1)[:4]:
        text(img, ln, (cx, y + 18), 0.6, C.ACCENT, 1, center=True)
        y += 28
    button_row(img, ui, 628, info["buttons"], h=50)
    return img


def draw_pause(frame, ui=None):
    img = frame.copy()
    panel(img, 0, 0, C.WIN_W, C.WIN_H, (10, 10, 14), 0.6)
    text(img, "PAUSED", (C.WIN_W // 2, 300), 2.2, C.WHITE, 4, center=True, font=TITLE_FONT)
    button_row(img, ui, 360, [("RESUME", "resume", "P"), ("RESTART", "restart", "R"), ("MENU", "menu", "M")])
    return img


def draw_results(frame, state, records, t, ui=None):
    img = frame.copy()
    panel(img, 0, 0, C.WIN_W, C.WIN_H, (10, 10, 14), 0.62)
    cx = C.WIN_W // 2
    w_car = next((l.car for l in state.lanes if l.car.pid == state.winner), None)
    title = f"{w_car.name} WINS!" if w_car else "NO WINNER"
    col = w_car.color if w_car else C.WHITE
    pulse = 1 + 0.04 * math.sin(t * 5)
    text(img, title, (cx, 190), 2.0 * pulse, col, 5, center=True, font=TITLE_FONT)
    panel(img, cx - 330, 230, cx + 330, 420, (20, 20, 28), 0.85, border=(90, 90, 100))
    text(img, "PLAYER", (cx - 300, 268), 0.6, (170, 170, 180), 1)
    text(img, "TIME", (cx + 20, 268), 0.6, (170, 170, 180), 1)
    text(img, "HITS", (cx + 230, 268), 0.6, (170, 170, 180), 1)
    cars = sorted((l.car for l in state.lanes), key=lambda c: (c.finish_time is None, c.finish_time or 0))
    for i, car in enumerate(cars):
        y = 320 + i * 60
        text(img, f"{i + 1}.  {car.name}", (cx - 300, y), 0.9, car.color, 2)
        text(img, fmt_time(car.finish_time) if car.finished else "DNF", (cx + 20, y), 0.9, C.WHITE, 2)
        text(img, str(car.crashes), (cx + 230, y), 0.9, C.WHITE, 2)
    for i, (name, rank) in enumerate(records):
        text(img, f"NEW RECORD!  {name}  is  #{rank}  on {state.level}", (cx, 466 + i * 32), 0.75, C.ACCENT, 2,
             center=True)
    button_row(img, ui, 560, [("REMATCH", "rematch", "R"), ("MENU", "menu", "M"),
                              ("LEADERBOARD", "board", "B")])
    return img


def draw_leaderboard(bg, board, t, ui=None):
    img = bg.copy()
    panel(img, 0, 0, C.WIN_W, C.WIN_H, (10, 10, 14), 0.7)
    text(img, "LEADERBOARD", (C.WIN_W // 2, 110), 2.0, C.ACCENT, 4, center=True, font=TITLE_FONT)
    for i, lvl in enumerate(C.LEVEL_ORDER):
        x = 90 + i * 380
        panel(img, x, 160, x + 340, 560, (20, 20, 28), 0.85, border=(90, 90, 100))
        text(img, lvl, (x + 170, 200), 0.9, C.WHITE, 2, center=True)
        rows = board.top(5, lvl)
        if not rows:
            text(img, "no times yet", (x + 170, 300), 0.6, (150, 150, 160), 1, center=True)
        for j, r in enumerate(rows):
            y = 260 + j * 58
            col = C.ACCENT if j == 0 else C.WHITE
            text(img, f"{j + 1}. {r['name']}", (x + 24, y), 0.7, col, 2 if j == 0 else 1)
            text(img, fmt_time(r["time"]), (x + 316, y), 0.7, col, 2 if j == 0 else 1, right=True)
    button_row(img, ui, 596, [("BACK", "back", "ESC")])
    return img
