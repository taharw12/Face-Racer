# =============================================================
#  app/app.py  —  حالة اللعبة: الكاميرا، والانتقال بين الشاشات، والـ live loop
#  Owner: علي محمد السيد إبراهيم  (Part 11 — Main loop & integration)
#  Team: Fsociety — Face Racer (Computational Perception)
#
#  App: كل حالة اللعبة (الأسامي، المستوى، الكاميرا اللي بتفتح في الخلفية...).
#  get_controls(): هنا بيتقابل الـ vision مع اللعبة: كل لاعب {"steer", "boost"}.
#  run(): الـ live loop (waitKey ← tick ← imshow).
# =============================================================
import sys
import time

import cv2

from core import config as C
from core.config import settings
from game import engine as E
from game.leaderboard import Leaderboard
from game.rival import Rival
from game.sound import Sound
from app.input import KeyboardInput, UI
from app.flow import ScreenFlow
from ui import menus as MENUS, race_hud as HUD


def problem_of(err):
    """بيحوّل الـ exception لـ (kind, message) للشاشة."""
    kind = getattr(err, "kind", None)
    if kind is None:
        kind = "camera" if type(err).__name__ == "CameraProblem" else "other"
    return kind, str(err)


class App(ScreenFlow):
    """حالة اللعبة كلها + الكاميرا. الشاشات نفسها في app/flow.py."""

    def __init__(self):
        self.kb = KeyboardInput()
        self.ui = UI()
        self.snd = Sound()
        self.snd.enabled = self.snd.enabled and settings.get("volume_on")
        self.board = Leaderboard()
        self.level_i = 1
        self.mode = "CPU"
        self.control = "CAMERA"
        self.screen = "menu"
        self.sel = 0
        self.state = None
        self.rival = None
        self.fullscreen = False
        self.names = ["PLAYER 1", "PLAYER 2"]
        self.fresh = [True, True]
        self.active = 0
        self.records = []
        self.last_frame = None
        # camera
        self.cam = None
        self.loader = None
        self.loader_stale = False
        self.downloader = None
        self.auto_download_done = False
        self.cam_index = int(settings.get("camera_index"))
        self.cam_problem = None          # (kind, message)
        self.after_cam = "calib"         # نروح فين لما الكاميرا تجهز: calib أو test
        self._new_demo()
        if self.control == "CAMERA":
            self.want_camera()           # نسخّن الكاميرا في الخلفية من أولها

    # ================================================================ helpers
    @property
    def level(self):
        return C.LEVEL_ORDER[self.level_i]

    @property
    def n_players(self):
        return 2 if self.mode == "2P" else 1

    def _new_demo(self):
        """سباق CPU ضد CPU بيجري ورا المنيو."""
        self.demo = E.new_game("CPU", "NORMAL", "CPU 1")
        self.demo.lanes[0].car.is_cpu = True
        self.demo.countdown = 0.01
        self.demo_ai = [Rival(0.8), Rival(0.6)]

    def _demo_frame(self, dt, t):
        ctrl = {l.car.pid: ai.decide(l, dt) for l, ai in zip(self.demo.lanes, self.demo_ai)}
        E.update(self.demo, ctrl, dt)
        self.demo.pop_events()
        if self.demo.phase == "over":
            self._new_demo()
        return HUD.draw_race(self.demo, t, hud=False)

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        try:
            cv2.setWindowProperty(C.WINDOW_NAME, cv2.WND_PROP_FULLSCREEN,
                                  cv2.WINDOW_FULLSCREEN if self.fullscreen else cv2.WINDOW_NORMAL)
            if not self.fullscreen:
                fit_window()
        except cv2.error:
            pass

    # ================================================================ camera (Part 11)
    @property
    def cam_status(self):
        if self.cam is not None:
            return "ready"
        if self.loader is not None or self.downloader is not None:
            return "starting"
        if self.cam_problem is not None:
            return "problem"
        return None

    def want_camera(self, force=False):
        """بيفتح الكاميرا في الخلفية (لو مش مفتوحة)."""
        if self.downloader is not None:
            return
        if self.cam is not None:
            if self.cam.index == self.cam_index and not force:
                self.cam.set_players(self.n_players)
                return
            self.close_camera()
        if self.loader is not None:
            self.loader_stale = self.loader_stale or force or self.loader.index != self.cam_index
            return
        from vision.camera import CameraLoader
        self.cam_problem = None
        self.loader_stale = False
        self.loader = CameraLoader(self.n_players, self.cam_index)
        self.loader.start()

    def close_camera(self):
        if self.cam is not None:
            self.cam.release()
            self.cam = None

    def start_download(self):
        from vision.models import ModelDownloader
        if self.downloader is None:
            self.auto_download_done = True
            self.cam_problem = None
            self.downloader = ModelDownloader()
            self.downloader.start()

    def poll_camera(self):
        L = self.loader
        if L is not None and L.finished:
            self.loader = None
            stale = self.loader_stale or L.index != self.cam_index or self.control != "CAMERA"
            if L.result is not None:
                if stale:
                    L.result.release()
                else:
                    self.cam = L.result
                    self.cam.set_players(self.n_players)
                    self.cam_problem = None
            else:
                self.cam_problem = problem_of(L.error)
                print("camera:", self.cam_problem)
            if stale and self.control == "CAMERA":
                self.want_camera()
            elif self.cam_problem and self.cam_problem[0] == "missing" and not self.auto_download_done:
                self.start_download()          # الموديل مش موجود: ننزّله لوحدنا مرة واحدة
        dl = self.downloader
        if dl is not None and dl.finished:
            self.downloader = None
            if dl.ok:
                self.want_camera()
            else:
                self.cam_problem = ("download", dl.error)

    def camera_setup_info(self):
        from vision.pipeline import diagnose
        kind, msg = self.cam_problem or (None, "")
        busy, download = None, None
        if self.downloader is not None:
            d = self.downloader
            busy = f"downloading the face model (YuNet)  {d.done_bytes // 1024} KB"
            download = (d.done_bytes, d.total or 232_000)
        elif self.loader is not None:
            busy = f"starting:  {self.loader.stage} ..."
        if self.cam is not None:
            cam_row = ("ok", f"camera {self.cam_index} works ({self.cam.stream.backend})")
        elif self.loader is not None and "camera" in self.loader.stage:
            cam_row = ("wait", f"opening camera {self.cam_index} ...")
        elif kind == "camera":
            cam_row = ("fail", msg)
        else:
            cam_row = ("info", f"camera {self.cam_index}: not opened yet")
        messages = {
            "missing": "The game needs the YuNet face model. It downloads by itself (needs internet), "
                       "or copy face_detection_yunet_2023mar.onnx from Lab 6 into the models folder "
                       "and press TRY AGAIN.",
            "download": f"Download failed ({msg[:80]}). Copy face_detection_yunet_2023mar.onnx from Lab 6 "
                        f"into:  {C.MODELS_DIR}  then press TRY AGAIN.",
            "opencv": f"{msg}. Close the game, run  pip install -U opencv-python  and start it again.",
            "invalid": f"{msg}. Press DOWNLOAD MODEL to get a fresh copy.",
            "camera": "Close other apps that use the camera (Zoom, Teams, browser), or press CAMERA "
                      "to try the next camera number.",
            "other": msg,
        }
        buttons = []
        if kind in ("missing", "download", "invalid") and self.downloader is None:
            buttons.append(("DOWNLOAD MODEL", "download", "D"))
        buttons.append((f"CAMERA {self.cam_index}", "camidx", "N"))
        buttons.append(("TRY AGAIN", "retry", "ENTER"))
        if self.after_cam == "calib":
            buttons.append(("KEYBOARD", "keyboard", "K"))
        buttons.append(("BACK", "back", "ESC"))
        return dict(busy=busy, download=download, rows=diagnose(*cam_row),
                    message=messages.get(kind, ""), buttons=buttons)

    # ================================================================ flow
    def go_names(self, mode):
        self.mode = mode
        self.active = 0
        self.fresh = [True, True]       # ENTER يحتفظ بالاسم القديم، وأي حرف يبدأ اسم جديد
        self.screen = "names"
        if self.control == "CAMERA":
            self.want_camera()

    def names_done(self):
        if self.control == "CAMERA":
            self.after_cam = "calib"
            self.want_camera()
            self.screen = "camera"      # لو الكاميرا جاهزة بتعدّي على طول للـ calibration
        else:
            self.start_race()

    def start_race(self):
        p1, p2 = self.names
        self.state = E.new_game(self.mode, self.level, p1, p2)
        self.rival = Rival(C.LEVELS[self.level]["rival_skill"]) if self.mode == "CPU" else None
        self.records = []
        self.last_frame = None
        self.screen = "race"

    def get_controls(self, dt):
        """هنا بيتقابل الـ vision مع اللعبة: كل لاعب {"steer", "boost"}."""
        keys = {"p1": C.P1_KEYS, "p2": C.P2_KEYS}
        ctrl = {}
        cam = self.cam.controls() if (self.control == "CAMERA" and self.cam) else {}
        for pid in ["p1", "p2"][: self.n_players]:
            k = self.kb.controls(keys[pid])
            if pid in cam and k["steer"] == 0 and not k["boost"]:
                ctrl[pid] = cam[pid]
            else:
                ctrl[pid] = k
        if self.mode == "CPU":
            ctrl["p2"] = self.rival.decide(self.state.lanes[1], dt)
        return ctrl

    # ================================================================ screens
    def tick(self, key, dt, t, fps):
        act, moved = self.ui.begin_frame()
        ch = chr(key & 0xFF).lower() if key >= 0 else ""
        self.poll_camera()
        if self.cam is not None and self.screen in ("names", "camera", "calib", "race", "pause", "test"):
            self.cam.read(dt)
        return getattr(self, "_" + self.screen)(key, ch, act, moved, dt, t, fps)

    def close(self):
        self.close_camera()


def fit_window():
    """الشباك 1280x720، أو أصغر لو الشاشة صغيرة (لابتوب 1366x768)."""
    w, h = C.WIN_W, C.WIN_H
    if sys.platform.startswith("win"):
        try:
            import ctypes
            sw = ctypes.windll.user32.GetSystemMetrics(0)
            sh = ctypes.windll.user32.GetSystemMetrics(1)
            k = min(1.0, (sw - 40) / C.WIN_W, (sh - 110) / C.WIN_H)
            w, h = int(C.WIN_W * k), int(C.WIN_H * k)
        except Exception:
            pass
    cv2.resizeWindow(C.WINDOW_NAME, w, h)


def run():
    cv2.namedWindow(C.WINDOW_NAME, cv2.WINDOW_NORMAL)
    fit_window()
    app = App()
    app.ui.attach(C.WINDOW_NAME)
    t0 = prev = time.perf_counter()
    fps = 60.0
    try:
        while True:
            now = time.perf_counter()
            dt = min(now - prev, 0.05)          # لو فريم اتأخر، اللعبة ماتنطّش
            prev = now
            fps = fps * 0.95 + (1.0 / max(dt, 1e-4)) * 0.05

            key = cv2.waitKey(1)
            app.kb.feed(key)
            frame = app.tick(key, dt, now - t0, fps)
            if frame is None:
                break
            cv2.imshow(C.WINDOW_NAME, frame)
            if cv2.getWindowProperty(C.WINDOW_NAME, cv2.WND_PROP_VISIBLE) < 1:
                break
    finally:
        app.close()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    run()
