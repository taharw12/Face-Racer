# =============================================================
#  vision/boost.py  —  الابتسامة / الضحكة ← الـ boost
#  Owner: عيسى علي حامد عبد الموجود  (Part 3 — Boost & camera)
#  Team: Fsociety — Face Racer (Computational Perception)
#
#  طريقتين لقياس الابتسامة (happy من 0 لـ 1):
#   1) شبكة التعبيرات FER+ (زي expressions في Lab 7) لو ملفها موجود في models/:
#      happy = happiness + نص surprise (الضحكة بتطلع مفاجأة شوية).
#   2) لو مش موجودة: الفم بيوسع + أطراف البق بتطلع لفوق، مقارنةً بالوش
#      الطبيعي بتاع اللاعب (calibration). بناخد الأكبر فيهم، فأي ضحكة بتتلقط.
#  الرقم بيتضرب في smile_sensitivity من settings.
#  العقد:  update(frame, face, run_model) -> (happy, boost_on)
#  ملاحظة: الرقم ده زرار في لعبة، ومابيقولش حاجة عن إحساس الشخص (Lab 7).
# =============================================================
import os

import cv2
import numpy as np

from core import config as C
from core.config import settings


class ExpressionModel:
    """FER+ : الدخل صورة رمادي 64x64، والخرج 8 أرقام (التاني = happiness)."""
    LABELS = ["neutral", "happiness", "surprise", "sadness", "anger", "disgust", "fear", "contempt"]

    def __init__(self, path=C.FER_MODEL):
        self.net = cv2.dnn.readNetFromONNX(path)

    @classmethod
    def load_if_exists(cls, path=C.FER_MODEL):
        if os.path.exists(path):
            try:
                return cls(path)
            except cv2.error as e:
                print("expression model could not load, using mouth width instead:", e)
        return None

    def happy(self, frame, face):
        x, y, w, h = face.box
        pad = 0.1 * w
        x1, y1 = int(max(0, x - pad)), int(max(0, y - pad))
        x2, y2 = int(min(frame.shape[1], x + w + pad)), int(min(frame.shape[0], y + h + pad))
        if x2 - x1 < 16 or y2 - y1 < 16:
            return 0.0
        gray = cv2.cvtColor(frame[y1:y2, x1:x2], cv2.COLOR_BGR2GRAY)
        blob = cv2.resize(gray, (64, 64)).astype(np.float32).reshape(1, 1, 64, 64)
        self.net.setInput(blob)
        s = self.net.forward().flatten()
        p = np.exp(s - s.max())
        p /= p.sum()
        return float(min(1.0, p[1] + 0.5 * p[2]))     # happiness + نص surprise


def mouth_ratio(face):
    """عرض البق ÷ المسافة بين العينين."""
    (e1, e2), (m1, m2) = face.eyes(), face.mouth()
    eye = np.linalg.norm(np.subtract(e2, e1))
    return float(np.linalg.norm(np.subtract(m2, m1)) / eye) if eye > 1 else 0.0


def mouth_height(face):
    """أطراف البق تحت المناخير بكام (÷ المسافة بين العينين)، في اتجاه الوش نفسه،
    فميل الراس مابيأثرش. لما بتبتسم الرقم بيقل (الأطراف بتطلع لفوق)."""
    (e1, e2), (m1, m2) = face.eyes(), face.mouth()
    e = np.subtract(e2, e1).astype(float)
    eye = np.linalg.norm(e)
    if eye <= 1:
        return 0.0
    u = e / eye
    v = np.array([-u[1], u[0]])                  # عمودي على خط العينين (لتحت)
    nose = np.asarray(face.lm[2], float)
    h = (np.dot(np.subtract(m1, nose), v) + np.dot(np.subtract(m2, nose), v)) / 2
    return float(h / eye)


class Boost:
    def __init__(self, model=None):
        self.model = model
        self.neutral = None          # عرض البق الطبيعي
        self.neutral_h = None        # ارتفاع أطراف البق الطبيعي
        self.samples = []
        self.raw = 0.0
        self.happy = 0.0
        self.on = False

    @property
    def method(self):
        return "FER+" if self.model is not None else "mouth"

    # ---------- calibration: وش طبيعي من غير ابتسامة ----------
    def add_calibration(self, face):
        if face is not None and not face.held:
            self.samples.append((mouth_ratio(face), mouth_height(face)))

    def finish_calibration(self):
        if self.samples:
            w = sorted(s[0] for s in self.samples)
            h = sorted(s[1] for s in self.samples)
            self.neutral = w[len(w) // 2]
            self.neutral_h = h[len(h) // 2]
        self.samples = []

    def mouth_score(self, face):
        ref_w = self.neutral or 0.75
        width = (mouth_ratio(face) / ref_w - 1 - C.SMILE_MIN) / C.SMILE_RANGE
        lift = 0.0
        if self.neutral_h is not None:
            lift = ((self.neutral_h - mouth_height(face)) - C.LIFT_MIN) / C.LIFT_RANGE
        return float(np.clip(max(width, lift), 0, 1))

    # ---------- every frame ----------
    def update(self, frame, face, run_model=True):
        sens = settings.get("smile_sensitivity")
        if face is None:
            self.raw = 0.0
        elif self.model is not None:
            if run_model:
                self.raw = min(1.0, self.model.happy(frame, face) * sens)
        else:
            self.raw = min(1.0, self.mouth_score(face) * sens)
        self.happy += (self.raw - self.happy) * C.SMILE_ALPHA
        if not self.on and self.happy >= C.SMILE_ON:
            self.on = True
        elif self.on and self.happy <= C.SMILE_OFF:
            self.on = False
        return self.happy, self.on
