# =============================================================
#  vision/camera.py  —  الكاميرا: بتتقري في thread لوحدها وبتفتح في الخلفية
#  Owner: عيسى علي حامد عبد الموجود  (Part 3 — Boost & camera)
#  Team: Fsociety — Face Racer (Computational Perception)
#
#  CameraStream: بيقرا آخر فريم في thread لوحده، فاللعبة تفضل 60 FPS حتى لو الكاميرا 30.
#  CameraInput = CameraStream + Pipeline: اللي اللعبة بتستخدمه.
#  CameraLoader: بيفتح الموديل والكاميرا في الخلفية (مفيش تهنيج).
# =============================================================
import sys
import threading
import time

import cv2
import numpy as np

from core import config as C
from vision.pipeline import Pipeline


_WINDOWS = sys.platform.startswith("win")


class CameraProblem(Exception):
    pass


def open_capture(index):
    """بيجرّب أكتر من backend: على Windows الـ DirectShow بيفتح أسرع وأضمن."""
    if _WINDOWS:
        backends = [("DirectShow", cv2.CAP_DSHOW), ("Media Foundation", cv2.CAP_MSMF), ("auto", cv2.CAP_ANY)]
    else:
        backends = [("auto", cv2.CAP_ANY)]
    tried = []
    for name, be in backends:
        cap = cv2.VideoCapture(index, be)
        if not cap.isOpened():
            cap.release()
            tried.append(f"{name}: can't open")
            continue
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, C.CAM_W)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, C.CAM_H)
        for _ in range(40):                     # أول فريم ممكن يتأخر لحد ثانيتين
            ok, frame = cap.read()
            if ok and frame is not None and frame.size:
                return cap, frame, name
            time.sleep(0.05)
        cap.release()
        tried.append(f"{name}: no frames")
    raise CameraProblem(f"camera {index} not working ({'; '.join(tried)}). "
                        "Is another app (Zoom, Teams, browser) using it? Try another camera number.")


class CameraStream:
    """بيقرا آخر فريم من الكاميرا في thread لوحده."""

    def __init__(self, index):
        self.index = index
        self.cap, first, self.backend = open_capture(index)
        self.lock = threading.Lock()
        self.frame, self.fid = first, 1
        self.last_ok = time.perf_counter()
        self.running = True
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()

    def _loop(self):
        while self.running:
            ok, frame = self.cap.read()
            if ok and frame is not None:
                with self.lock:
                    self.frame, self.fid = frame, self.fid + 1
                self.last_ok = time.perf_counter()
            else:
                time.sleep(0.01)

    def latest(self):
        with self.lock:
            return self.fid, self.frame

    @property
    def alive(self):
        return time.perf_counter() - self.last_ok < 2.0

    def release(self):
        self.running = False
        self.thread.join(timeout=2.0)
        self.cap.release()


class CameraInput:
    """CameraStream + Pipeline: اللي اللعبة بتستخدمه."""

    def __init__(self, n_players=1, index=C.CAMERA_INDEX, pipe=None, stream=None):
        self.pipe = pipe or Pipeline(n_players)
        self.stream = stream or CameraStream(index)
        self.index = index
        self.fid = 0
        self.t_last = None
        self.cam_fps = 0.0
        self.frame = np.zeros((C.CAM_H, C.CAM_W, 3), np.uint8)
        self.debug = self.frame

    @property
    def n(self):
        return self.pipe.n

    @property
    def alive(self):
        return self.stream.alive

    def set_players(self, n):
        if n != self.pipe.n:
            self.pipe.set_players(n)

    def read(self, dt=None):
        """بيشغّل الـ Pipeline بس لما ييجي فريم جديد من الكاميرا."""
        fid, frame = self.stream.latest()
        if frame is None or fid == self.fid:
            return self.pipe.out
        now = time.perf_counter()
        cam_dt = (now - self.t_last) if self.t_last else 1 / 30
        self.t_last, self.fid = now, fid
        self.cam_fps = self.cam_fps * 0.9 + (1 / max(cam_dt, 1e-3)) * 0.1
        self.frame = cv2.flip(frame, 1)          # mirror: يمينك يبقى يمين الشاشة
        out = self.pipe.process(self.frame, min(cam_dt, 0.2))
        self.debug = self.pipe.draw_debug(self.frame)
        return out

    def controls(self):
        return self.pipe.controls()

    def release(self):
        self.stream.release()


class CameraLoader(threading.Thread):
    """بيفتح الموديل والكاميرا في الخلفية. لما يخلص: result أو error."""

    def __init__(self, n_players, index):
        super().__init__(daemon=True)
        self.n, self.index = n_players, index
        self.stage = "loading face model"
        self.result, self.error, self.finished = None, None, False

    def run(self):
        try:
            pipe = Pipeline(self.n)
            self.stage = f"opening camera {self.index}"
            stream = CameraStream(self.index)
            self.result = CameraInput(self.n, self.index, pipe=pipe, stream=stream)
        except Exception as e:                    # ModelProblem / CameraProblem / أي حاجة تانية
            self.error = e
        self.finished = True
