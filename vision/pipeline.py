# =============================================================
#  vision/pipeline.py  —  الـ Pipeline: من الفريم للـ controls (الوش ← التوجيه + الابتسامة)
#  Owner: محمد خزاعي عزات محمد  (Part 2 — Steering & settings)
#  Team: Fsociety — Face Racer (Computational Perception)
#
#  نفس الخطوات اللي في الرسمة بالظبط:
#     frame → YuNet (Part 1) → P1/P2 → Steering (Part 2) + Boost (Part 3) → controls
#  Pipeline بيشتغل على فريم واحد، فالـ Test lead بيستخدمه على الفيديوهات المتسجلة.
#  diagnose(): صفوف شاشة CAMERA SETUP (OpenCV / الموديل / الكاميرا).
# =============================================================
import os
import time

import cv2

from core import config as C
from vision.boost import Boost, ExpressionModel
from vision.face_tracker import FaceTracker, draw_face
from vision.steering import Steering
from vision.models import cv_version, find_model


PLAYER_COLORS = {"p1": C.P1_COLOR, "p2": C.P2_COLOR}


class Pipeline:
    def __init__(self, n_players=1, use_expression_model=True):
        self.tracker = FaceTracker()                 # بيرمي ModelProblem لو في مشكلة في الموديل
        self.model = ExpressionModel.load_if_exists() if use_expression_model else None
        self.ms = dict(detect=0.0, steer=0.0, boost=0.0, total=0.0)   # متوسط الوقت لكل خطوة
        self.set_players(n_players)

    def set_players(self, n):
        """1 أو 2 لاعبين، من غير ما نفتح الكاميرا من الأول."""
        self.n = n
        self.pids = ["p1", "p2"][:n]
        self.steer = {pid: Steering() for pid in self.pids}
        self.boost = {pid: Boost(self.model) for pid in self.pids}
        self.out = {pid: dict(face=None, steer=0.0, label="NO FACE", happy=0.0, boost=False) for pid in self.pids}
        self.tracker.reset()
        self.frame_no = 0
        self.calibrating = False
        self.calib_t = 0.0

    @property
    def smile_method(self):
        return self.boost[self.pids[0]].method

    # ---------------------------------------------------------- calibration
    def start_calibration(self):
        self.calibrating = True
        self.calib_t = 0.0
        for pid in self.pids:
            self.steer[pid].samples = []
            self.boost[pid].samples = []

    def calibration_progress(self):
        return min(1.0, self.calib_t / C.CALIB_SECONDS)

    def _calibrate_step(self, faces, dt):
        if all(faces.get(pid) is not None and not faces[pid].held for pid in self.pids):
            self.calib_t += dt                  # بنعد الوقت بس لما كل اللاعبين باينين
            for pid in self.pids:
                self.steer[pid].add_calibration(faces[pid])
                self.boost[pid].add_calibration(faces[pid])
        if self.calib_t >= C.CALIB_SECONDS:
            self.finish_calibration()

    def finish_calibration(self):
        for pid in self.pids:
            self.steer[pid].finish_calibration()
            self.boost[pid].finish_calibration()
        self.calibrating = False

    # ---------------------------------------------------------- per frame
    def process(self, frame, dt=1 / 30):
        """frame لازم يكون معكوس (mirror) زي ما اللاعب شايف نفسه."""
        t0 = time.perf_counter()
        faces = self.tracker.get_players(frame, self.n)
        t1 = time.perf_counter()
        if self.calibrating:
            self._calibrate_step(faces, dt)
        for pid in self.pids:
            s, label = self.steer[pid].get_steer(faces[pid])
            self.out[pid].update(face=faces[pid], steer=s, label=label)
        t2 = time.perf_counter()
        for i, pid in enumerate(self.pids):
            # كل لاعب في دوره، عشان مانشغّلش الشبكة على الاتنين في نفس الفريم
            run = (self.frame_no + i) % C.EXPR_EVERY == 0
            h, on = self.boost[pid].update(frame, faces[pid], run)
            self.out[pid].update(happy=h, boost=on and not self.calibrating)
        t3 = time.perf_counter()
        self.frame_no += 1
        for k, v in (("detect", t1 - t0), ("steer", t2 - t1), ("boost", t3 - t2), ("total", t3 - t0)):
            self.ms[k] = self.ms[k] * 0.9 + v * 1000 * 0.1
        return self.out

    def controls(self):
        return {pid: {"steer": o["steer"], "boost": o["boost"]} for pid, o in self.out.items()}

    # ---------------------------------------------------------- debug view
    def draw_debug(self, frame):
        img = frame.copy()
        for pid in self.pids:
            o = self.out[pid]
            col = PLAYER_COLORS[pid]
            if o["face"] is not None:
                draw_face(img, o["face"], col, f"{pid.upper()} {o['label']}")
                x, y, w, h = [int(v) for v in o["face"].box]
                bw = max(40, w)
                cv2.rectangle(img, (x, y + h + 6), (x + bw, y + h + 16), (40, 40, 40), -1)
                cv2.rectangle(img, (x, y + h + 6), (x + int(bw * o["happy"]), y + h + 16),
                              C.ACCENT if o["boost"] else (0, 150, 200), -1)
        if self.n == 2:
            cv2.line(img, (img.shape[1] // 2, 0), (img.shape[1] // 2, img.shape[0]), (200, 200, 200), 1)
        return img


def diagnose(cam_state, cam_detail=""):
    """الصفوف اللي بتظهر في شاشة CAMERA SETUP: (الاسم, ok/fail/warn/info/wait, التفاصيل)."""
    rows = []
    has = hasattr(cv2, "FaceDetectorYN")
    new = cv_version() >= (4, 8, 0)
    rows.append((f"OpenCV {cv2.__version__}", "ok" if has and new else "warn" if has else "fail",
                 "ok" if has and new else "needs 4.8 or newer:  pip install -U opencv-python"))
    path = find_model()
    rows.append(("Face model (YuNet)", "ok" if path else "fail",
                 os.path.relpath(path, C.BASE_DIR) if path else
                 f"missing: put face_detection_yunet_2023mar.onnx in {C.MODELS_DIR}"))
    fer = os.path.exists(C.FER_MODEL)
    rows.append(("Smile model (FER+, optional)", "ok" if fer else "info",
                 "found" if fer else "not needed: the game measures mouth width instead"))
    rows.append(("Camera", cam_state, cam_detail))
    return rows
