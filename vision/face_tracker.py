# =============================================================
#  vision/face_tracker.py  —  نلاقي الوشوش ونعرف مين P1 ومين P2
#  Owner: طه عبد السميع طه أحمد  (Part 1 — Face tracker)
#  Team: Fsociety — Face Racer (Computational Perception)
#
#  YuNet (Lab 6) بيدّي لكل وش: box + 5 landmarks + score
#     landmarks: [right eye, left eye, nose, right mouth, left mouth]
#  العقد:  get_players(frame, n) -> {"p1": Face | None, "p2": Face | None}
# =============================================================
from dataclasses import dataclass

import cv2
import numpy as np

from core import config as C
from vision.models import ModelProblem, cv_version, find_model, os


@dataclass
class Face:
    box: np.ndarray            # x, y, w, h
    lm: np.ndarray             # 5 x 2
    score: float
    held: bool = False         # True لو ده آخر وش اتشاف (الوش اختفى كام فريم)

    @property
    def cx(self):
        return float(self.box[0] + self.box[2] / 2)

    @property
    def area(self):
        return float(self.box[2] * self.box[3])

    def eyes(self):
        """العينين مترتبين من شمال الصورة ليمينها."""
        a, b = self.lm[0], self.lm[1]
        return (a, b) if a[0] <= b[0] else (b, a)

    def mouth(self):
        a, b = self.lm[3], self.lm[4]
        return (a, b) if a[0] <= b[0] else (b, a)


class FaceTracker:
    def __init__(self, model_path=None, det_width=C.DET_WIDTH, score=C.FACE_SCORE):
        path = model_path or find_model()
        if path is None or not os.path.exists(path):
            raise ModelProblem("missing", "YuNet face model not found in the models folder")
        if not hasattr(cv2, "FaceDetectorYN"):
            raise ModelProblem("opencv", f"OpenCV {cv2.__version__} has no FaceDetectorYN: "
                                         "pip install -U opencv-python")
        self.model_path = path
        self.det_width = det_width
        try:
            self.det = cv2.FaceDetectorYN.create(path, "", (det_width, det_width), score, 0.3, 5000)
            self.det.detect(np.zeros((det_width, det_width, 3), np.uint8))     # نتأكد إنه شغال فعلاً
        except cv2.error as e:
            if "2023" in os.path.basename(path) and cv_version() < (4, 8, 0):
                raise ModelProblem("opencv", f"OpenCV {cv2.__version__} is too old for this model "
                                             "(needs 4.8+): pip install -U opencv-python") from e
            print("YuNet load error:", e)
            raise ModelProblem("invalid", f"could not load {os.path.basename(path)} "
                                          "(the file is broken or is not a YuNet model)") from e
        self.size = None
        self.prev = {}
        self.missed = {}

    def reset(self):
        self.prev = {}
        self.missed = {}

    # ---------------------------------------------------------- raw detection
    def detect(self, frame):
        h, w = frame.shape[:2]
        s = self.det_width / w
        small = cv2.resize(frame, (self.det_width, int(round(h * s))))
        size = (small.shape[1], small.shape[0])
        if size != self.size:
            self.det.setInputSize(size)
            self.size = size
        _, faces = self.det.detect(small)
        if faces is None:
            return []
        out = []
        for f in faces:
            v = f[:14] / s
            out.append(Face(v[0:4].copy(), v[4:14].reshape(5, 2).copy(), float(f[14])))
        return out

    # ---------------------------------------------------------- players
    def get_players(self, frame, n=2):
        """أكبر n وشوش، والأقرب لشمال الشاشة هو P1."""
        w = frame.shape[1]
        faces = sorted(self.detect(frame), key=lambda f: f.area, reverse=True)[:n]
        faces.sort(key=lambda f: f.cx)
        pids = ["p1", "p2"][:n]
        found = {pid: None for pid in pids}

        if n == 1 and faces:
            found["p1"] = faces[0]
        elif n == 2 and len(faces) == 2:
            found["p1"], found["p2"] = faces
        elif n == 2 and len(faces) == 1:
            # وش واحد بس: نديه للاعب اللي كان أقرب له، أو حسب نص الشاشة
            f = faces[0]
            near = None
            for pid in pids:
                p = self.prev.get(pid)
                if p is not None and (near is None or abs(p.cx - f.cx) < abs(self.prev[near].cx - f.cx)):
                    near = pid
            found[near or ("p1" if f.cx < w / 2 else "p2")] = f

        result = {}
        for pid in pids:
            f = found[pid]
            if f is not None:
                p = self.prev.get(pid)
                if p is not None and not p.held:
                    a = C.LANDMARK_ALPHA
                    f.lm = a * f.lm + (1 - a) * p.lm
                    f.box = a * f.box + (1 - a) * p.box
                self.prev[pid] = f
                self.missed[pid] = 0
                result[pid] = f
            else:
                self.missed[pid] = self.missed.get(pid, 0) + 1
                p = self.prev.get(pid)
                if p is not None and self.missed[pid] <= C.MAX_MISSED:
                    result[pid] = Face(p.box, p.lm, p.score, held=True)
                else:
                    result[pid] = None
        return result


def draw_face(img, face, color, label=None):
    """رسم للـ debug: المربع والـ landmarks وخط العينين."""
    x, y, w, h = [int(v) for v in face.box]
    cv2.rectangle(img, (x, y), (x + w, y + h), color, 2, cv2.LINE_AA)
    for px, py in face.lm:
        cv2.circle(img, (int(px), int(py)), 3, (255, 255, 255), -1, cv2.LINE_AA)
    e1, e2 = face.eyes()
    cv2.line(img, tuple(int(v) for v in e1), tuple(int(v) for v in e2), color, 2, cv2.LINE_AA)
    if label:
        cv2.putText(img, label, (x, max(18, y - 8)), cv2.FONT_HERSHEY_DUPLEX, 0.6, color, 2, cv2.LINE_AA)
