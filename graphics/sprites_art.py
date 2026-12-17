# =============================================================
#  graphics/sprites_art.py  —  الرسومات نفسها: العربيات والشجر والأقماع والحواجز...
#  Owner: أحمد السعودي جاد الكريم جوده  (Part 6 — 3D art)
#  Team: Fsociety — Face Racer (Computational Perception)
#
#  كل حاجة مرسومة بالكود (مفيش صور خارجية)، ومرة واحدة أول ما اللعبة تفتح: build().
# =============================================================
import math

from core import config as C
from graphics.sprites_kit import Canvas, _BASE, _put, lowpoly_blob, shade


# ------------------------------------------------------------------ the art
def _car(name, body):
    W, H = 240, 156
    cv = Canvas(W, H)
    dark, light, vlight = shade(body, 0.55), shade(body, 1.22), shade(body, 1.45)
    tire = (28, 28, 32)
    # tires
    for x1, x2 in ((18, 56), (184, 222)):
        cv.gpoly([(x1, 100), (x2, 100), (x2, 152), (x1, 152)], (55, 55, 60), tire)
        cv.rect(x1 + 4, 104, x2 - 4, 108, (70, 70, 76))
    # side mirrors
    cv.poly([(6, 42), (22, 40), (24, 54), (8, 56)], shade(body, 0.8))
    cv.poly([(234, 42), (218, 40), (216, 54), (232, 56)], shade(body, 0.8))
    # spoiler wing
    cv.rect(70, 48, 78, 66, (30, 30, 34))
    cv.rect(162, 48, 170, 66, (30, 30, 34))
    # roof + rear window
    cv.gpoly([(66, 6), (174, 6), (184, 18), (56, 18)], vlight, light)
    cv.gpoly([(56, 18), (184, 18), (204, 50), (36, 50)], (70, 52, 40), (34, 28, 24))
    cv.poly([(84, 20), (104, 20), (80, 48), (60, 48)], (255, 255, 255), 38)      # reflection
    cv.poly([(112, 20), (120, 20), (98, 48), (90, 48)], (255, 255, 255), 24)
    # trunk deck
    cv.gpoly([(36, 50), (204, 50), (224, 70), (16, 70)], vlight, body)
    # rear panel
    cv.gpoly([(12, 70), (228, 70), (232, 108), (222, 122), (18, 122), (8, 108)], body, shade(body, 0.68))
    cv.line((16, 70), (224, 70), vlight, 1.6)
    # taillights
    for sgn in (-1, 1):
        cx = 120 + sgn * 74
        pts = [(cx - 36, 78), (cx + 36, 78), (cx + 34 * 1, 94), (cx - 34, 94)]
        cv.gpoly(pts, (70, 60, 255), (20, 20, 170))
        cv.poly([(cx - 30, 82), (cx + 30, 82), (cx + 29, 86), (cx - 29, 86)], (180, 180, 255))
    cv.rect(82, 84, 158, 88, (30, 30, 150))
    # wing on top
    cv.gpoly([(20, 38), (220, 38), (218, 50), (22, 50)], (70, 70, 76), (24, 24, 28))
    cv.line((22, 39), (218, 39), (120, 120, 128), 1.2)
    # lower bumper + diffuser
    cv.gpoly([(18, 118), (222, 118), (214, 140), (26, 140)], dark, shade(body, 0.4))
    cv.gpoly([(66, 124), (174, 124), (164, 144), (76, 144)], (40, 40, 44), (20, 20, 22))
    for x in (92, 148):
        cv.circle((x, 134), 9, (200, 200, 206))
        cv.circle((x, 134), 6, (30, 30, 34))
    # plate
    cv.rect(100, 98, 140, 112, (235, 235, 235))
    cv.text("FS", (120, 105), 0.32, (40, 40, 40), 1)
    _put(name, cv)


def _car_glow():
    cv = Canvas(240, 156)
    for sgn in (-1, 1):
        cv.ellipse((120 + sgn * 74, 86), (52, 22), (40, 40, 255), 200)
    _put("car_glow", cv, blur=5)


def _flame():
    """نار الـ boost: من برتقالي لأصفر لأبيض، طالعة ناحية الكاميرا."""
    cv = Canvas(40, 90)
    cv.poly([(20, 2), (36, 40), (30, 70), (20, 88), (10, 70), (4, 40)], (30, 110, 255), 200)
    cv.poly([(20, 10), (30, 42), (26, 64), (20, 76), (14, 64), (10, 42)], (60, 200, 255), 230)
    cv.ellipse((20, 30), (6, 16), (230, 250, 255), 255)
    _put("flame", cv, blur=1.6)


def _trees():
    # conifer
    cv = Canvas(120, 220)
    cv.gpoly([(54, 170), (66, 170), (68, 218), (52, 218)], (40, 70, 110), (25, 45, 75))
    for i, (top, bot, half) in enumerate(((8, 80, 30), (44, 130, 44), (88, 182, 58))):
        cv.poly([(60, top), (60 - half, bot), (60, bot - 6)], (60, 150, 60))
        cv.poly([(60, top), (60 + half, bot), (60, bot - 6)], (40, 105, 40))
    _put("tree_pine", cv)
    # round low-poly trees
    for name, col, seed in (("tree_green", (60, 165, 75), 1), ("tree_orange", (30, 140, 245), 2),
                            ("tree_red", (55, 60, 215), 3), ("tree_yellow", (40, 200, 245), 4)):
        cv = Canvas(160, 200)
        cv.gpoly([(72, 120), (88, 120), (92, 198), (68, 198)], (40, 70, 110), (25, 45, 75))
        lowpoly_blob(cv, 80, 84, 70, 74, col, seed)
        _put(name, cv)
    cv = Canvas(120, 70)
    lowpoly_blob(cv, 60, 40, 56, 30, (55, 150, 70), 7, n=8)
    _put("bush", cv)
    cv = Canvas(100, 64)
    lowpoly_blob(cv, 50, 36, 46, 28, (150, 150, 155), 9, n=7)
    _put("rock", cv)


def _pole():
    cv = Canvas(70, 260)
    cv.gpoly([(30, 20), (38, 20), (40, 258), (28, 258)], (190, 190, 196), (120, 120, 126), horizontal=True)
    cv.gpoly([(34, 18), (66, 8), (66, 14), (36, 26)], (180, 180, 186), (130, 130, 136))
    cv.poly([(52, 12), (68, 6), (68, 16), (54, 20)], (210, 245, 255))
    _put("pole", cv)


def _cone():
    cv = Canvas(100, 110)
    cv.gpoly([(4, 92), (96, 92), (90, 108), (10, 108)], (20, 110, 235), (10, 70, 170))
    cv.poly([(50, 4), (24, 94), (50, 96)], (40, 150, 255))
    cv.poly([(50, 4), (76, 94), (50, 96)], (20, 110, 225))
    for y1, y2 in ((34, 46), (62, 74)):
        k1, k2 = (y1 - 4) / 90, (y2 - 4) / 90
        cv.poly([(50 - 26 * k1, y1), (50, y1), (50, y2), (50 - 26 * k2, y2)], (250, 250, 250))
        cv.poly([(50, y1), (50 + 26 * k1, y1), (50 + 26 * k2, y2), (50, y2)], (205, 205, 210))
    _put("cone", cv)


def _barrier():
    cv = Canvas(260, 110)
    cv.gpoly([(10, 30), (250, 30), (258, 100), (2, 100)], (200, 200, 205), (140, 140, 146))
    cv.gpoly([(18, 8), (242, 8), (250, 30), (10, 30)], (225, 225, 230), (190, 190, 196))
    # stripes panel
    x1, x2, y1, y2 = 14, 246, 36, 82
    cv.rect(x1, y1, x2, y2, (30, 200, 250))
    x = x1 - 60
    while x < x2:
        cv.poly([(max(x1, x), y2), (min(x2, x + 22), y2), (min(x2, x + 22 + 46), y1), (max(x1, x + 46), y1)],
                (25, 25, 28))
        x += 44
    cv.rect(x1 - 8, y1 - 6, x1, y2 + 4, (170, 170, 176))      # نغطي الأطراف
    cv.rect(x2, y1 - 6, x2 + 8, y2 + 4, (170, 170, 176))
    cv.rect(x1, y1, x2, y1 + 2, (20, 20, 24))
    cv.rect(x1, y2 - 2, x2, y2, (20, 20, 24))
    _put("barrier", cv)


def _barrel():
    cv = Canvas(100, 120)
    cv.gpoly([(8, 16), (92, 16), (92, 108), (8, 108)], (240, 150, 70), (150, 60, 20), horizontal=True)
    cv.gpoly([(52, 16), (92, 16), (92, 108), (52, 108)], (180, 90, 30), (110, 40, 10), horizontal=True)
    for y in (40, 80):
        cv.rect(8, y, 92, y + 5, (130, 60, 20))
    cv.ellipse((50, 16), (42, 11), (200, 120, 60))
    cv.ellipse((50, 16), (34, 7), (120, 60, 20))
    cv.ellipse((50, 108), (42, 9), (110, 40, 10))
    _put("barrel", cv)


def _pickups():
    # nitro battery (زي الصورة: بطارية زرقا منوّرة)
    cv = Canvas(90, 130)
    cv.gpoly([(16, 24), (74, 24), (74, 124), (16, 124)], (255, 170, 60), (180, 80, 10), horizontal=True)
    cv.rect(34, 10, 56, 24, (220, 220, 226))
    cv.rect(16, 24, 74, 32, (255, 230, 170))
    cv.poly([(52, 38), (30, 80), (46, 80), (38, 114), (62, 66), (46, 66), (58, 38)], (80, 240, 255))
    cv.poly([(50, 44), (36, 76), (44, 76)], (255, 255, 255))
    _put("battery", cv)
    # shield bubble
    cv = Canvas(110, 110)
    cv.circle((55, 55), 50, (255, 230, 120), 140)
    cv.circle((55, 55), 44, (255, 200, 60), 200)
    cv.poly([(55, 24), (80, 34), (76, 64), (55, 86), (34, 64), (30, 34)], (255, 255, 255))
    cv.poly([(55, 32), (72, 39), (69, 62), (55, 77)], (255, 220, 120))
    cv.ellipse((40, 34), (12, 7), (255, 255, 255), 160, angle=-35)
    _put("shield", cv)
    # freeze snowflake
    cv = Canvas(110, 110)
    cv.circle((55, 55), 50, (255, 235, 200), 150)
    cv.circle((55, 55), 44, (240, 200, 150), 220)
    for k in range(6):
        a = k * math.pi / 3
        x2, y2 = 55 + math.cos(a) * 34, 55 + math.sin(a) * 34
        cv.line((55, 55), (x2, y2), (255, 255, 255), 5)
        for s in (-1, 1):
            b = a + s * 0.7
            xm, ym = 55 + math.cos(a) * 22, 55 + math.sin(a) * 22
            cv.line((xm, ym), (xm + math.cos(b) * 10, ym + math.sin(b) * 10), (255, 255, 255), 3.5)
    _put("snowflake", cv)
    # glow (بيتجمع على الصورة)
    cv = Canvas(160, 160)
    cv.circle((80, 80), 40, (255, 255, 255), 255)
    _put("glow", cv, blur=12)


def _arch(name, label):
    W, H = 640, 300
    cv = Canvas(W, H)
    for x1, x2 in ((0, 46), (W - 46, W)):
        cv.gpoly([(x1, 40), (x2, 40), (x2, H), (x1, H)], (200, 200, 206), (130, 130, 136), horizontal=True)
    cv.gpoly([(0, 20), (W, 20), (W, 118), (0, 118)], (60, 60, 66), (30, 30, 34))
    sq = 16
    for row in range(3):
        for k in range((W - 40) // sq):
            col = (245, 245, 245) if (k + row) % 2 == 0 else (25, 25, 28)
            x = 20 + k * sq
            cv.rect(x, 26 + row * sq, x + sq, 26 + (row + 1) * sq, col)
    cv.gpoly([(W / 2 - 150, 78), (W / 2 + 150, 78), (W / 2 + 150, 116), (W / 2 - 150, 116)],
             (40, 40, 46), (20, 20, 24))
    cv.text(label, (W / 2, 97), 1.05, (30, 205, 255), 2)
    _put(name, cv)


def build():
    """بيترسم مرة واحدة (حوالي نص ثانية)."""
    if _BASE:
        return
    _car("car_p1", C.P1_COLOR)
    _car("car_p2", C.P2_COLOR)
    _car("car_cpu", C.RIVAL_COLOR)
    _car_glow()
    _flame()
    _trees()
    _pole()
    _cone()
    _barrier()
    _barrel()
    _pickups()
    _arch("arch_start", "START")
    _arch("arch_finish", "FINISH")
