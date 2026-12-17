# =============================================================
#  vision/steering.py  —  ميل الراس ← توجيه العربية
#  Owner: محمد خزاعي عزات محمد  (Part 2 — Steering & settings)
#  Team: Fsociety — Face Racer (Computational Perception)
#
#  الزاوية = atan2 للخط اللي بين العينين، ناقص زاوية اللاعب الطبيعية
#  (calibration)، مضروبة في الحساسية، وبعدين dead zone صغيرة،
#  وبعدين منحنى (curve) بيخلي الحركات الصغيرة تأثر بسرعة، وبعدين smoothing خفيف.
#  العقد:  get_steer(face) -> (steer من -1 لـ +1, "LEFT" / "STRAIGHT" / "RIGHT")
# =============================================================
import math

from core import config as C
from core.config import settings


def head_angle(face):
    """بالدرجات. الصورة معكوسة (mirror)، فميل الراس يمين = زاوية موجبة."""
    (x1, y1), (x2, y2) = face.eyes()
    return math.degrees(math.atan2(y2 - y1, x2 - x1))


def angle_to_steer(a, dead=C.STEER_DEAD, full=C.STEER_FULL, curve=C.STEER_CURVE):
    """dead zone ← نسبة من 0 لـ 1 ← أُس أقل من 1 (رد فعل سريع للميل الصغير)."""
    if abs(a) < dead:
        return 0.0
    k = min(1.0, (abs(a) - dead) / (full - dead))
    return math.copysign(k ** curve, a)


class Steering:
    def __init__(self):
        self.neutral = 0.0
        self.samples = []
        self.value = 0.0
        self.angle = 0.0
        self.label = "STRAIGHT"

    # ---------- calibration: اللاعب باصص قدامه مستقيم ----------
    def add_calibration(self, face):
        if face is not None and not face.held:
            self.samples.append(head_angle(face))

    def finish_calibration(self):
        if self.samples:
            s = sorted(self.samples)
            self.neutral = s[len(s) // 2]          # median: مايتأثرش بفريم غلط
        self.samples = []

    # ---------- every frame ----------
    def get_steer(self, face):
        if face is None:
            self.value *= 0.7                      # الوش ضاع: نرجع مستقيم بسرعة
            self.label = "NO FACE"
            return self.value, self.label
        self.angle = head_angle(face) - self.neutral
        target = angle_to_steer(self.angle * settings.get("steer_sensitivity"))
        self.value += (target - self.value) * C.STEER_ALPHA
        if self.value <= -C.STEER_LABEL_AT:
            self.label = "LEFT"
        elif self.value >= C.STEER_LABEL_AT:
            self.label = "RIGHT"
        else:
            self.label = "STRAIGHT"
        return self.value, self.label
