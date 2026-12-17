# =============================================================
#  graphics/scene3d.py  —  المشهد: الشجر والعوائق والـ power-ups والعربيات
#  Owner: حازم محمد سيد محمود  (Part 5 — 3D graphics)
#  Team: Fsociety — Face Racer (Computational Perception)
#
#  render_view(lane, other_lane, t, w, h, seed) -> (صورة BGR, info)
#  كل حاجة فوق الأرض بتتجمع في list، وبتترسم من البعيد للقريب (painter's algorithm)،
#  وبتكبر حسب F / z. وفي الآخر عربيتك + النار + الدرع.
# =============================================================
import math
import random

import cv2
import numpy as np

from core import config as C
from graphics import sprites_kit as S
from graphics import sprites_art
from graphics.road3d import (
    CAM_BACK, CAM_H, CAR_VIS, POST, RAIL_LOW, RAIL_OFF, RAIL_TOP, SEG, SHADOW, SHORE_OFF, START_LINE,
    _haze, draw_world
)


CAR_SPRITE = {"p1": "car_p1", "p2": "car_p2"}
TREES = ["tree_pine", "tree_pine", "tree_green", "tree_green", "tree_orange", "tree_red", "tree_yellow"]
TREE_H = {"tree_pine": 330, "tree_green": 290, "tree_orange": 280, "tree_red": 280, "tree_yellow": 280}


def car_sprite(car):
    return "car_cpu" if car.is_cpu else CAR_SPRITE.get(car.pid, "car_p1")


_scenery_cache = {}


def _scenery(seg, seed):
    """الشجر والحاجات اللي جنب الطريق لكل segment (ثابتة، فبنحفظها)."""
    key = (seg, seed)
    got = _scenery_cache.get(key)
    if got is not None:
        return got
    r = random.Random(seg * 9973 + seed)
    out = []
    for side in (-1, 1):
        if r.random() < 0.72:
            if side < 0:
                lat = -(RAIL_OFF + 90 + r.uniform(0, 700))
            else:
                lat = RAIL_OFF + 80 + r.uniform(0, SHORE_OFF - RAIL_OFF - 140)
            name = r.choice(TREES)
            out.append((r.uniform(0, SEG), name, lat, TREE_H[name] * r.uniform(0.8, 1.2)))
        if r.random() < 0.25:
            out.append((r.uniform(0, SEG), r.choice(["bush", "bush", "rock"]),
                        side * (RAIL_OFF + 40 + r.uniform(0, 70)), 46))
    if seg % 7 == 0:
        out.append((0.0, "pole", -(RAIL_OFF + 26), 360))
    if r.random() < 0.3:
        out.append((r.uniform(0, SEG), "rock", SHORE_OFF + 15 + r.uniform(0, 25), 40))
    if len(_scenery_cache) > 20000:
        _scenery_cache.clear()
    _scenery_cache[key] = out
    return out


def render_view(lane, other, t, w, h, seed=0):
    """نص شاشة لاعب واحد: الطريق (road3d) + الشجر والعوائق والعربيات."""
    sprites_art.build()
    car = lane.car
    v = draw_world(lane, t, w, h, seed)
    img, F, hy, cam_x, cam_d, z_near, W2 = v.img, v.F, v.hy, v.cam_x, v.cam_d, v.z_near, v.W2
    ks, zk, xo, sc, sy, X = v.ks, v.zk, v.xo, v.sc, v.sy, v.X

    # ---- الحاجات اللي فوق الأرض: نجمعها ونرسمها من البعيد للقريب ----
    items = []      # (z, kind, data)
    z_min, z_max = z_near * 0.9, zk[-1]
    # scenery لكل segment
    for i in range(1, len(ks)):
        z = zk[i]
        for dz, name, lat, hw in _scenery(int(ks[i]), seed):
            items.append((z + dz, "spr", (name, lat, hw)))
        items.append((z, "rail", i))
    # البداية والنهاية
    for d_arch, name in ((START_LINE, "arch_start"), (float(C.TRACK_LENGTH), "arch_finish")):
        z = d_arch - cam_d
        if z_min < z < z_max:
            items.append((z, "arch", name))
    # عوائق
    for ob in lane.obstacles:
        z = ob.d - cam_d
        if z > z_max:
            break
        if z < z_min or (ob.hit and ob.kind != "oil"):
            continue
        items.append((z, "ob", ob))
    for p in lane.pickups:
        z = p.d - cam_d
        if z > z_max:
            break
        if z < z_min or p.taken:
            continue
        items.append((z, "pick", p))
    # الخصم
    if other is not None:
        oc = other.car
        z = oc.distance - cam_d
        if z_min < z < z_max and abs(z - CAM_BACK) > 1:
            items.append((z, "car", oc))
    # particles
    for p in lane.particles:
        z = p.d - cam_d
        if CAM_BACK + 10 < z < z_max:                     # اللي ورا العربية مش باين
            items.append((z, "part", p))
    items.sort(key=lambda it: -it[0])

    def proj(lat, z, y=0.0):
        s = F / z
        xo_z = np.interp(z, zk, xo)
        return W2 + (lat + xo_z - cam_x) * s, hy + (CAM_H - y) * s, s

    rail_pts = {}
    for side in (-1, 1):
        lat = side * RAIL_OFF
        rail_pts[side] = [(X(lat, i), sy[i], sc[i]) for i in range(len(ks))]

    for z, kind, data in items:
        if kind == "rail":
            i = data
            for side in (-1, 1):
                xa, ya, sa = rail_pts[side][i]
                xb, yb, sb = rail_pts[side][i - 1]
                if yb < hy:
                    continue
                top = np.array([[xa, ya - 44 * sa], [xb, yb - 44 * sb], [xb, yb - 30 * sb], [xa, ya - 30 * sa]])
                low = np.array([[xa, ya - 30 * sa], [xb, yb - 30 * sb], [xb, yb - 22 * sb], [xa, ya - 22 * sa]])
                cv2.fillPoly(img, [np.int32(top)], RAIL_TOP, cv2.LINE_AA)
                cv2.fillPoly(img, [np.int32(low)], RAIL_LOW, cv2.LINE_AA)
                pw_ = max(1, int(5 * sb))
                cv2.line(img, (int(xb), int(yb)), (int(xb), int(yb - 46 * sb)), POST, pw_)
        elif kind == "spr":
            name, lat, hw = data
            sx, gy, s = proj(lat, z)
            hpx = hw * s
            if hpx >= 3 and -hpx < sx < w + hpx:
                S.draw(img, name, sx, gy, hpx)
        elif kind == "arch":
            sx, gy, s = proj(0, z)
            width = (C.ROAD_W + 200) * s
            S.draw(img, data, sx, gy, width / S.aspect(data))
        elif kind == "ob":
            ob = data
            sx, gy, s = proj(ob.x, z)
            if ob.kind == "oil":
                ax, ay = int(ob.w / 2 * s), max(1, int(ob.h / 2 * s * CAM_H / z * 0.9))
                cv2.ellipse(img, (int(sx), int(gy)), (ax, ay), 0, 0, 360, (30, 26, 32), -1, cv2.LINE_AA)
                cv2.ellipse(img, (int(sx - ax * 0.3), int(gy - ay * 0.3)), (max(1, ax // 3), max(1, ay // 4)),
                            0, 0, 360, (120, 80, 140), -1, cv2.LINE_AA)
                continue
            name = {"cone": "cone", "barrel": "barrel", "block": "barrier"}[ob.kind]
            vis_w = ob.w * {"cone": 1.35, "barrel": 1.1, "block": 1.05}[ob.kind]
            cv2.ellipse(img, (int(sx + 4 * s), int(gy)), (max(1, int(vis_w * 0.55 * s)), max(1, int(8 * s))),
                        0, 0, 360, SHADOW, -1, cv2.LINE_AA)
            S.draw(img, name, sx, gy + 2 * s, vis_w * s / S.aspect(name))
        elif kind == "pick":
            p = data
            bob = 26 + 8 * math.sin(t * 4 + p.d)
            sx, gy, s = proj(p.x, z, bob)
            name = {"nitro": "battery", "shield": "shield", "freeze": "snowflake"}[p.kind]
            size = 64 * s
            cv2.ellipse(img, (int(proj(p.x, z)[0]), int(proj(p.x, z)[1])), (max(1, int(22 * s)), max(1, int(6 * s))),
                        0, 0, 360, SHADOW, -1, cv2.LINE_AA)
            S.draw(img, "glow", sx, gy + size * 0.35, size * 1.9, opacity=0.55, additive=True,
                   tint=None)
            S.draw(img, name, sx, gy, size)
        elif kind == "car":
            oc = data
            sx, gy, s = proj(oc.x, z)
            cw = C.CAR_W * CAR_VIS * s
            cv2.ellipse(img, (int(sx), int(gy)), (max(1, int(cw * 0.58)), max(1, int(cw * 0.1))),
                        0, 0, 360, SHADOW, -1, cv2.LINE_AA)
            op = 0.55 if abs(z - CAM_BACK) < C.CAR_H * 1.2 else 1.0
            S.draw(img, car_sprite(oc), sx, gy, cw / S.aspect("car_p1"), opacity=op)
        elif kind == "part":
            p = data
            sx, gy, s = proj(p.x, z, 18)
            r_ = max(1, int(p.size * s * 0.9 * p.life / p.max_life))
            cv2.circle(img, (int(sx), int(gy)), r_, p.color, -1, cv2.LINE_AA)

    # ---- ضباب عند الأفق ----
    hzy, band, inv_a, add = _haze(w, h)
    y0, y1 = hzy, min(h, hzy + band)
    img[y0:y1] = (img[y0:y1].astype(np.float32) * inv_a[: y1 - y0] + add[: y1 - y0]).astype(np.uint8)

    # ---- عربيتك ----
    sx, gy, s = proj(car.x, CAM_BACK)
    cw = C.CAR_W * CAR_VIS * s
    ch = cw / S.aspect("car_p1")
    roll = car.steer_vis * 5 + (math.sin(t * 45) * 6 * car.crash_t / C.CRASH_TIME if car.crash_t > 0 else 0)
    cv2.ellipse(img, (int(sx), int(gy - 2)), (int(cw * 0.6), max(2, int(ch * 0.12))), 0, 0, 360,
                SHADOW, -1, cv2.LINE_AA)
    blink = car.invuln_t > 0 and car.crash_t <= 0 and int(t * 14) % 2 == 0
    S.draw_rotated(img, car_sprite(car), sx, gy, ch, roll, opacity=0.55 if blink else 1.0)
    if car.crash_t > 0 or car.speed < 0.6 * C.LEVELS["EASY"]["base_speed"]:
        S.draw(img, "car_glow", sx, gy - ch * 0.02, ch, opacity=0.9, additive=True)
    if car.boost_t > 0:
        fl = ch * (0.42 + 0.1 * math.sin(t * 50))
        for ex in (92, 148):
            fx = sx - cw / 2 + cw * ex / 240
            S.draw(img, "flame", fx, gy - ch * 0.08 + fl * 0.75, fl, additive=True)
        r2 = random.Random(int(t * 30))
        for _ in range(12):                              # speed lines على الجناب بس
            side = r2.choice((-1, 1))
            a = r2.uniform(-0.15, 0.75)
            a = a if side > 0 else math.pi - a
            r0 = r2.uniform(0.42, 0.55) * w
            ln = r2.uniform(0.08, 0.18) * w
            p0 = (W2 + math.cos(a) * r0, hy + math.sin(a) * r0 * 0.75)
            p1 = (W2 + math.cos(a) * (r0 + ln), hy + math.sin(a) * (r0 + ln) * 0.75)
            cv2.line(img, (int(p0[0]), int(p0[1])), (int(p1[0]), int(p1[1])), (235, 235, 235), 1, cv2.LINE_AA)
    if car.shield:
        ov = img.copy()
        cv2.ellipse(ov, (int(sx), int(gy - ch * 0.5)), (int(cw * 0.75), int(ch * 0.85)), 0, 0, 360,
                    (255, 220, 90), -1, cv2.LINE_AA)
        cv2.addWeighted(ov, 0.22, img, 0.78, 0, img)
        cv2.ellipse(img, (int(sx), int(gy - ch * 0.5)), (int(cw * 0.75), int(ch * 0.85)), 0, 0, 360,
                    (255, 235, 150), 2, cv2.LINE_AA)
    if car.freeze_t > 0:
        ov = img.copy()
        cv2.rectangle(ov, (0, 0), (w, h), C.FREEZE_C, -1)
        cv2.addWeighted(ov, 0.18, img, 0.82, 0, img)
    info = dict(car_x=sx, car_y=gy - ch, horizon=hy)
    return img, info
