# =============================================================
#  game/rival.py  —  عربية الكمبيوتر
#  Owner: عبد الله محمد عمر محمد  (Part 7 — Rival, power-ups & sound)
#  Team: Fsociety — Face Racer (Computational Perception)
#
#  decide(lane, dt) بترجّع controls بنفس شكل اللاعب بالظبط:
#     {"steer": -1..+1, "boost": True/False}
#  skill من 0 لـ 1: بيحدد بيشوف لقدام قد إيه، وبيتأخر قد إيه، وبيغلط قد إيه.
# =============================================================
import random

from core import config as C
from game import engine as E


class Rival:
    def __init__(self, skill=0.75, seed=None):
        self.skill = skill
        self.rng = random.Random(seed)
        self.target_x = 0.0
        self.think_t = 0.0
        self.smile_t = 0.0

    def decide(self, lane, dt):
        car = lane.car
        if car.finished:
            return {"steer": 0.0, "boost": False}

        look = 260 + 420 * self.skill            # بيشوف لقدام قد إيه
        self.think_t -= dt
        if self.think_t <= 0:
            self.think_t = 0.34 - 0.24 * self.skill   # وقت رد الفعل
            self.target_x = self._choose_x(lane, look)

        # steering ناعم ناحية الهدف
        err = self.target_x - car.x
        steer = max(-1.0, min(1.0, err / 36.0))
        if abs(err) < 6:
            steer = 0.0

        # "الابتسامة": بيملا الـ boost لما الطريق قدامه فاضي
        self.smile_t -= dt
        clear = self._lane_danger(lane, car.x, look * 0.8) > look * 0.75
        if self.smile_t <= 0:
            self.smile_t = self.rng.uniform(0.4, 1.0)
            self._smiling = clear and self.rng.random() < 0.35 + 0.6 * self.skill
        return {"steer": steer, "boost": getattr(self, "_smiling", False)}

    # --------------------------------------------------------------
    def _lane_danger(self, lane, x, look):
        """المسافة لأقرب عائق قدام العربية في الحارة دي (أكبر = أأمن)."""
        car = lane.car
        nearest = look + 1
        for ob in lane.obstacles:
            if ob.hit or ob.d < car.distance - C.CAR_H:
                continue
            gap = ob.d - car.distance
            if gap > look:
                break
            if abs(ob.x - x) < (ob.w + C.CAR_W) / 2 + 10:
                nearest = min(nearest, gap)
        return nearest

    def _choose_x(self, lane, look):
        car = lane.car
        options = [E.lane_center(i) for i in range(C.LANES)]

        # غلطة أحياناً (كل ما الـ skill يقل، بيغلط أكتر)
        if self.rng.random() < (1 - self.skill) * 0.18:
            return self.rng.choice(options)

        best, best_score = self.target_x, -1e9
        for x in options:
            score = self._lane_danger(lane, x, look)
            score -= abs(x - car.x) * 0.35              # يفضّل مايلفّش كتير
            for p in lane.pickups:                      # يحب الـ power-ups
                if not p.taken and 0 < p.d - car.distance < look and abs(p.x - x) < 40:
                    score += 160 * self.skill
            if score > best_score:
                best, best_score = x, score
        return best
