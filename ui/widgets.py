# =============================================================
#  ui/widgets.py  —  أدوات الواجهة: الكروت المدوّرة، والأزرار، والنص، والـ bars
#  Owner: فارس أحمد محمد زايد  (Part 10 — Menus, UI & report)
#  Team: Fsociety — Face Racer (Computational Perception)
#
#  كل الشاشات بتستخدم نفس الـ helpers دي عشان الشكل يبقى واحد ومتناسق.
#  button() بيتداس بالماوس وبيتنوّر لما الماوس يقف عليه، وجنبه الحرف المقابل في الكيبورد.
# =============================================================
import math

import cv2
import numpy as np

from core import config as C


FONT = cv2.FONT_HERSHEY_DUPLEX
TITLE_FONT = cv2.FONT_HERSHEY_TRIPLEX | cv2.FONT_ITALIC
AA = cv2.LINE_AA
VW = C.VIEW_W                   # عرض نص الشاشة (لاعب واحد)


def P(x, y):
    return int(round(x)), int(round(y))


CARD = (34, 26, 20)            # كحلي غامق
CARD_ALPHA = 0.62
GOLD = (20, 200, 255)
SILVER = (205, 200, 195)
BRONZE = (60, 130, 205)
INK = (245, 245, 245)
MUTED = (185, 180, 175)


def _rounded_mask(w, h, r):
    m = np.zeros((h, w), np.uint8)
    r = int(max(0, min(r, w // 2, h // 2)))
    if r == 0:
        m[:] = 255
        return m
    cv2.rectangle(m, (r, 0), (w - 1 - r, h - 1), 255, -1)
    cv2.rectangle(m, (0, r), (w - 1, h - 1 - r), 255, -1)
    for cx, cy in ((r, r), (w - 1 - r, r), (r, h - 1 - r), (w - 1 - r, h - 1 - r)):
        cv2.circle(m, (cx, cy), r, 255, -1, AA)
    return m


_mask_cache = {}


def rounded_rect(img, x1, y1, x2, y2, r=12, color=CARD, alpha=CARD_ALPHA, border=None, border_th=2):
    """مستطيل بحواف مدوّرة وشفاف (alpha blending)، ومعاه border اختياري."""
    x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
    W, H = img.shape[1], img.shape[0]
    cx1, cy1, cx2, cy2 = max(0, x1), max(0, y1), min(W, x2), min(H, y2)
    if cx2 <= cx1 or cy2 <= cy1:
        return
    key = (x2 - x1, y2 - y1, r)
    m = _mask_cache.get(key)
    if m is None:
        m = _rounded_mask(x2 - x1, y2 - y1, r).astype(np.float32)[..., None] / 255.0
        if len(_mask_cache) > 500:
            _mask_cache.clear()
        _mask_cache[key] = m
    m = m[cy1 - y1:cy2 - y1, cx1 - x1:cx2 - x1] * alpha
    roi = img[cy1:cy2, cx1:cx2]
    img[cy1:cy2, cx1:cx2] = (roi * (1 - m) + np.float32(color) * m).astype(np.uint8)
    if border is not None:
        rr = int(max(0, min(r, (x2 - x1) // 2, (y2 - y1) // 2)))
        if rr == 0:
            cv2.rectangle(img, (x1, y1), (x2 - 1, y2 - 1), border, border_th, AA)
            return
        for (ax, ay), a0 in (((x1 + rr, y1 + rr), 180), ((x2 - 1 - rr, y1 + rr), 270),
                             ((x2 - 1 - rr, y2 - 1 - rr), 0), ((x1 + rr, y2 - 1 - rr), 90)):
            cv2.ellipse(img, (ax, ay), (rr, rr), 0, a0, a0 + 90, border, border_th, AA)
        cv2.line(img, (x1 + rr, y1), (x2 - 1 - rr, y1), border, border_th, AA)
        cv2.line(img, (x1 + rr, y2 - 1), (x2 - 1 - rr, y2 - 1), border, border_th, AA)
        cv2.line(img, (x1, y1 + rr), (x1, y2 - 1 - rr), border, border_th, AA)
        cv2.line(img, (x2 - 1, y1 + rr), (x2 - 1, y2 - 1 - rr), border, border_th, AA)


def chip(img, x, y, label, color, right=False, scale=0.45):
    """علامة صغيرة مدوّرة (SHIELD / FROZEN / HITS)."""
    (w, h), _ = cv2.getTextSize(label, FONT, scale, 1)
    pw = w + 20
    x1 = x - pw if right else x
    rounded_rect(img, x1, y, x1 + pw, y + h + 14, r=(h + 14) // 2, alpha=0.7)
    cv2.circle(img, (x1 + 9, y + (h + 14) // 2), 3, color, -1, AA)
    text(img, label, (x1 + 15, y + h + 7), scale, color, 1, shadow=False)
    return pw


def bar(img, x1, y1, x2, y2, value, color, glow=False, t=0.0):
    """شريط مدوّر (للـ boost والـ progress)."""
    h = y2 - y1
    rounded_rect(img, x1, y1, x2, y2, r=h // 2, color=(20, 16, 14), alpha=0.75)
    fw = int((x2 - x1) * max(0.0, min(1.0, value)))
    if fw > 2:
        if glow:
            rounded_rect(img, x1 - 3, y1 - 3, x1 + fw + 3, y2 + 3, r=h // 2 + 3, color=color, alpha=0.25)
        rounded_rect(img, x1, y1, x1 + fw, y2, r=h // 2, color=color, alpha=1.0)
        rounded_rect(img, x1 + 2, y1 + 1, x1 + max(4, fw - 2), y1 + h // 3, r=h // 6, color=(255, 255, 255),
                     alpha=0.25)


def badge(img, cx, cy, r, label, color):
    """دايرة المركز (1ST / 2ND)."""
    cv2.circle(img, (cx, cy), r + 3, (25, 20, 16), -1, AA)
    cv2.circle(img, (cx, cy), r, color, -1, AA)
    cv2.circle(img, (cx - r // 4, cy - r // 4), r // 2, tuple(min(255, int(c * 1.18)) for c in color), -1, AA)
    cv2.circle(img, (cx, cy), r, (255, 255, 255), 1, AA)
    (w, h), _ = cv2.getTextSize(label, FONT, 0.55, 2)
    cv2.putText(img, label, (cx - w // 2, cy + h // 2), FONT, 0.55, (25, 20, 16), 2, AA)


# ------------------------------------------------------------------ helpers
def text(img, s, org, scale=0.7, color=C.WHITE, thick=1, center=False, right=False,
         font=FONT, shadow=True):
    (w, h), _ = cv2.getTextSize(s, font, scale, thick)
    x, y = org
    if center:
        x -= w // 2
    elif right:
        x -= w
    if shadow:
        cv2.putText(img, s, (int(x) + 2, int(y) + 2), font, scale, (0, 0, 0), thick, AA)
    cv2.putText(img, s, (int(x), int(y)), font, scale, color, thick, AA)
    return w, h


def shade(color, k):
    return tuple(int(max(0, min(255, c * k))) for c in color)


def mix(a, b, t):
    return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))


def panel(img, x1, y1, x2, y2, color=(18, 18, 24), alpha=0.72, border=None, r=None):
    """كارت شفاف بحواف مدوّرة (لو مالي الشاشة كلها من غير تدوير)."""
    if r is None:
        r = 0 if (x2 - x1) >= img.shape[1] - 2 else 12
    rounded_rect(img, x1, y1, x2, y2, r=r, color=color, alpha=alpha, border=border)


def alpha_draw(img, box, alpha, fn):
    """يرسم بشفافية (alpha blending زي Lab 8) جوه مربع معيّن بس."""
    x1, y1, x2, y2 = [int(v) for v in box]
    x1, y1 = max(0, x1), max(0, y1)
    x2, y2 = min(img.shape[1], x2), min(img.shape[0], y2)
    if x2 <= x1 or y2 <= y1:
        return
    tmp = img.copy()
    fn(tmp)
    img[y1:y2, x1:x2] = cv2.addWeighted(tmp[y1:y2, x1:x2], alpha, img[y1:y2, x1:x2], 1 - alpha, 0)


def paste(img, patch, x, y):
    """يلزق صورة صغيرة جوه الكبيرة حتى لو جزء منها طالع بره."""
    x, y = int(round(x)), int(round(y))
    h, w = patch.shape[:2]
    x1, y1, x2, y2 = max(0, x), max(0, y), min(img.shape[1], x + w), min(img.shape[0], y + h)
    if x2 > x1 and y2 > y1:
        img[y1:y2, x1:x2] = patch[y1 - y:y2 - y, x1 - x:x2 - x]


def rot(pts, ang, cx, cy):
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    return np.array([[cx + x * ca - y * sa, cy + x * sa + y * ca] for x, y in pts], np.int32)


def fmt_time(t):
    if t is None:
        return "--:--.--"
    m, s = divmod(t, 60)
    return f"{int(m):02d}:{s:05.2f}"


# ------------------------------------------------------------------ buttons (ماوس + كيبورد)
BTN_IDLE = (90, 90, 100)


def button(img, ui, x, y, w, h, label, action, key=None, active=False, scale=0.7, hover=True):
    """زرار بيتداس بالماوس، وبيتنوّر لما الماوس يقف عليه.
    key = الزرار المقابل في الكيبورد (بيظهر في مربع على الشمال)."""
    hov = hover and ui is not None and ui.over(x, y, x + w, y + h)
    on = active or hov
    col = C.ACCENT if on else BTN_IDLE
    panel(img, x, y, x + w, y + h, (46, 46, 60) if on else (20, 20, 28), 0.88, border=col)
    th = cv2.getTextSize(label, FONT, scale, 1)[0][1]
    ty = y + (h + th) // 2
    if key is not None:
        (kw_t, kh_t), _ = cv2.getTextSize(key, FONT, 0.6, 2)
        kw = max(56, kw_t + 22)
        cv2.rectangle(img, (x, y), (x + kw, y + h), col, -1)
        text(img, key, (x + kw // 2, y + (h + kh_t) // 2), 0.6, (15, 15, 15), 2, center=True, shadow=False)
        text(img, label, (x + kw + 16, ty), scale, C.WHITE, 1)
    else:
        text(img, label, (x + w // 2, ty), scale, C.WHITE, 1, center=True)
    if ui is not None:
        ui.add(x, y, x + w, y + h, action)
    return hov


def _btn_width(label, key, scale):
    w = cv2.getTextSize(label, FONT, scale, 1)[0][0] + 34
    if key is not None:
        w += max(56, cv2.getTextSize(key, FONT, 0.6, 2)[0][0] + 22)
    return w


def button_row(img, ui, y, items, h=50, gap=18, scale=0.65, min_w=200):
    """صف أزرار في نص الشاشة. items = [(label, action, key), ...]"""
    while True:
        w = max([min_w] + [_btn_width(lb, k, scale) for lb, _, k in items])
        total = len(items) * w + (len(items) - 1) * gap
        if total <= C.WIN_W - 40 or scale <= 0.45:
            break
        scale -= 0.05
        gap = max(10, gap - 2)
    x = C.WIN_W // 2 - total // 2
    for label, action, key in items:
        button(img, ui, x, y, w, h, label, action, key=key, scale=scale)
        x += w + gap


def wrap(s, scale, max_w, font=FONT):
    """بيقسم الكلام لسطور على قد العرض (حتى المسارات الطويلة)."""
    lines, cur = [], ""
    for word in str(s).split():
        while cv2.getTextSize(word, font, scale, 1)[0][0] > max_w and len(word) > 1:
            cut = len(word)
            while cut > 1 and cv2.getTextSize(word[:cut], font, scale, 1)[0][0] > max_w:
                cut -= 1
            if cur:
                lines.append(cur)
                cur = ""
            lines.append(word[:cut])
            word = word[cut:]
        trial = (cur + " " + word).strip()
        if cv2.getTextSize(trial, font, scale, 1)[0][0] <= max_w:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def spinner(img, cx, cy, t, r=18, col=C.ACCENT):
    a = (t * 360) % 360
    cv2.ellipse(img, (int(cx), int(cy)), (r, r), 0, a, a + 270, col, 4, AA)


def _bar(img, x, y, w, h, v, col, signed=False):
    cv2.rectangle(img, (x, y), (x + w, y + h), (40, 40, 48), -1)
    if signed:
        mid = x + w // 2
        end = int(mid + v * w / 2)
        cv2.rectangle(img, (min(mid, end), y), (max(mid, end), y + h), col, -1)
        cv2.line(img, (mid, y - 3), (mid, y + h + 3), C.WHITE, 1)
    else:
        cv2.rectangle(img, (x, y), (x + int(w * v), y + h), col, -1)
    cv2.rectangle(img, (x, y), (x + w, y + h), (120, 120, 130), 1)
