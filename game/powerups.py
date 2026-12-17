# =============================================================
#  game/powerups.py  —  الحاجات اللي على الطريق وأثرها
#  Owner: عبد الله محمد عمر محمد  (Part 7 — Rival, power-ups & sound)
#  Team: Fsociety — Face Racer (Computational Perception)
#
#  SHIELD : درع بيصد خبطة واحدة (أو تجميد من الخصم)
#  NITRO  : boost فوري
#  FREEZE : الخصم يبطّأ شوية
# =============================================================
from dataclasses import dataclass

from core import config as C


KINDS = ("shield", "nitro", "freeze")
WEIGHTS = (0.38, 0.40, 0.22)
SIZE = 52
LABEL = {"shield": "S", "nitro": "N", "freeze": "F"}
COLOR = {"shield": C.SHIELD_C, "nitro": C.NITRO_C, "freeze": C.FREEZE_C}


@dataclass
class Pickup:
    kind: str
    x: float          # جانبي (0 = نص الطريق)
    d: float          # مكانه على طول الطريق
    taken: bool = False


def make(rng, x, d):
    kind = rng.choices(KINDS, weights=WEIGHTS)[0]
    return Pickup(kind, x, d)


def _touch(car, p):
    return (abs(p.d - car.distance) < (SIZE + C.CAR_H) / 2
            and abs(p.x - car.x) < (SIZE + C.CAR_W) / 2)


def check(lane, other_lane, events):
    """يتنادى كل فريم من game_engine.update لكل لاعب."""
    car = lane.car
    for p in lane.pickups:
        if p.taken or p.d < car.distance - 200:
            continue
        if p.d > car.distance + 200:
            break  # الحاجات مترتبة بالمسافة
        if _touch(car, p):
            p.taken = True
            apply(p.kind, car, other_lane.car if other_lane else None, events)
            lane.burst(p.x, p.d, COLOR[p.kind], 18)


def apply(kind, car, opponent, events):
    events.append(("pickup", car.pid))
    if kind == "shield":
        car.shield = True
        car.toast("SHIELD")
    elif kind == "nitro":
        car.boost_t = C.BOOST_DURATION
        car.meter = 0.0
        car.toast("NITRO!")
        events.append(("boost", car.pid))
    elif kind == "freeze" and opponent is not None and not opponent.finished:
        if opponent.shield:
            opponent.shield = False
            opponent.toast("SHIELD BLOCKED")
        else:
            opponent.freeze_t = C.FREEZE_TIME
            opponent.toast("FROZEN!")
        car.toast("FREEZE SENT")
        events.append(("freeze", opponent.pid))
