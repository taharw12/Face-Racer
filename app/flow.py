# =============================================================
#  app/flow.py  —  الشاشات: كل شاشة بتعمل إيه مع الماوس والكيبورد
#  Owner: علي محمد السيد إبراهيم  (Part 11 — Main loop & integration)
#  Team: Fsociety — Face Racer (Computational Perception)
# =============================================================
from core import config as C
from core.config import settings
from game import engine as E
from ui import menus as MENUS, race_hud as HUD


KEY_ESC, KEY_TAB, KEY_SPACE = 27, 9, 32
ENTER = (13, 10)
BACKSPACE = (8, 127)
MAX_CAMERA_INDEX = 4


class ScreenFlow:
    """كل method هنا = شاشة: بتقرا الماوس / الكيبورد وبترسم الشاشة.
    المنيو ← الأسامي ← (CAMERA SETUP) ← calibration ← السباق ← النتيجة."""

    # ---------------------------------------------------------------- menu
    def _menu(self, key, ch, act, moved, dt, t, fps):
        items = MENUS.MENU_ITEMS
        hov = self.ui.hovered()
        if moved and hov in items:
            self.sel = items.index(hov)          # الماوس بيحرّك الاختيار
        if ch == "w":
            self.sel = (self.sel - 1) % len(items)
        elif ch == "s":
            self.sel = (self.sel + 1) % len(items)
        if act is None:
            shortcut = {"1": "cpu", "2": "2p", "c": "control", "l": "level", "t": "test", "b": "board",
                        "f": "full"}
            act = items[self.sel] if key in ENTER else shortcut.get(ch)
            if key == KEY_ESC:
                act = "quit"
        if act == "cpu":
            self.go_names("CPU")
        elif act == "2p":
            self.go_names("2P")
        elif act == "control":
            self.control = "KEYBOARD" if self.control == "CAMERA" else "CAMERA"
            if self.control == "KEYBOARD":
                self.close_camera()
            else:
                self.want_camera()
            self.snd.play("pickup")
        elif act == "level":
            self.level_i = (self.level_i + 1) % len(C.LEVEL_ORDER)
            self.snd.play("pickup")
        elif act == "test":
            self.control = "CAMERA"
            self.after_cam = "test"
            self.want_camera()
            self.screen = "camera"
        elif act == "board":
            self.screen = "board"
        elif act == "full":
            self.toggle_fullscreen()
        elif act == "quit":
            return None
        if self.screen != "menu":
            return self.tick_again(dt, t, fps)
        notice = None
        if self.control == "CAMERA" and self.cam_problem:
            short = {"missing": "the face model (YuNet) is missing",
                     "download": "could not download the face model (no internet?)",
                     "opencv": "OpenCV is too old for the face model",
                     "invalid": "the face model file is broken",
                     "camera": "the camera is not working"}.get(self.cam_problem[0], "camera problem")
            notice = f"{short}   -   click CAMERA TEST to fix it, or C for keyboard"
        elif self.downloader is not None:
            notice = "downloading the face model (YuNet) ..."
        return MENUS.draw_menu(self._demo_frame(dt, t), self.level, self.control, self.sel, t, self.ui,
                           notice, self.fullscreen, self.cam_status)

    # ---------------------------------------------------------------- names
    def _names(self, key, ch, act, moved, dt, t, fps):
        n = self.n_players
        i = self.active
        if act in ("field0", "field1"):
            self.active = min(int(act[-1]), n - 1)
        elif act == "back" or key == KEY_ESC:
            self.screen = "menu"
        elif key == KEY_TAB:
            self.active = (i + 1) % n
        elif act == "start" or key in ENTER:
            for j in range(n):
                if not self.names[j].strip():
                    self.names[j] = f"PLAYER {j + 1}"
            if act != "start" and i < n - 1:
                self.active = i + 1          # ENTER في أول خانة بيروح للتانية
            else:
                self.names_done()
        elif key in BACKSPACE:
            self.names[i] = self.names[i][:-1]
            self.fresh[i] = False
        elif key >= 0 and ch.isascii() and (ch.isalnum() or ch == " "):
            if self.fresh[i]:
                self.names[i], self.fresh[i] = "", False
            if len(self.names[i]) < C.MAX_NAME:
                self.names[i] += ch.upper()
        if self.screen != "names":
            return self.tick_again(dt, t, fps)
        return MENUS.draw_names(self._demo_frame(dt, t), self.names, self.active, n, self.control, t, self.ui,
                            self.cam_status)

    def tick_again(self, dt, t, fps):
        """لما الشاشة تتغير، نرسم الشاشة الجديدة على طول من غير فريم فاضي."""
        return getattr(self, "_" + self.screen)(-1, "", None, False, dt, t, fps)

    # ---------------------------------------------------------------- camera setup
    def _camera(self, key, ch, act, moved, dt, t, fps):
        if self.cam is not None:                       # جاهزة: نكمّل
            if self.after_cam == "calib":
                self.cam.pipe.start_calibration()
                self.screen = "calib"
            else:
                self.screen = "test"
            return self.tick_again(dt, t, fps)
        if act is None:
            act = {"n": "camidx", "k": "keyboard", "d": "download"}.get(ch)
            if key in ENTER:
                act = "retry"
            elif key == KEY_ESC:
                act = "back"
        if act == "back":
            self.screen = "names" if self.after_cam == "calib" else "menu"
        elif act == "retry":
            self.want_camera(force=True)
        elif act == "camidx":
            self.cam_index = (self.cam_index + 1) % MAX_CAMERA_INDEX
            settings.set("camera_index", self.cam_index)
            self.want_camera(force=True)
        elif act == "keyboard" and self.after_cam == "calib":
            self.control = "KEYBOARD"
            self.close_camera()
            self.start_race()
        elif act == "download":
            self.start_download()
        if self.screen != "camera":
            return self.tick_again(dt, t, fps)
        if self.cam is None and self.loader is None and self.downloader is None and self.cam_problem is None:
            self.want_camera()
        return MENUS.draw_camera_setup(self._demo_frame(dt, t), self.camera_setup_info(), t, self.ui)

    # ---------------------------------------------------------------- calibration
    def _calib(self, key, ch, act, moved, dt, t, fps):
        if self.cam is None:
            self.screen = "camera"
            return self.tick_again(dt, t, fps)
        pipe = self.cam.pipe
        if act == "back" or key == KEY_ESC:
            pipe.calibrating = False
            self.screen = "names"
            return self.tick_again(dt, t, fps)
        if act == "skip" or key == KEY_SPACE:
            pipe.finish_calibration()
        if not pipe.calibrating:
            self.snd.play("go")
            self.start_race()
            return self.tick_again(dt, t, fps)
        return MENUS.draw_calibration(self._demo_frame(dt, t), self.cam.debug, pipe, self.names, t, self.ui)

    # ---------------------------------------------------------------- camera test
    def _test(self, key, ch, act, moved, dt, t, fps):
        """أصغر نسخة شغالة: LEFT / STRAIGHT / RIGHT + الابتسامة."""
        if act is None:
            act = {"k": "calib", "1": "one", "2": "two", "n": "camidx", "m": "back"}.get(ch)
            if key == KEY_ESC:
                act = "back"
        # الحساسية: سحب بالماوس على الـ slider، أو [ ] و - =
        hv = self.ui.hovered_rect()
        if self.ui.mouse.down and hv and hv[0].startswith("slider_"):
            name, (x1, y1, x2, y2) = hv
            frac = (self.ui.mouse.x - (x1 + 10)) / max(1, (x2 - x1 - 20))
            val = C.SENS_MIN + max(0.0, min(1.0, frac)) * (C.SENS_MAX - C.SENS_MIN)
            settings.set("steer_sensitivity" if name == "slider_steer" else "smile_sensitivity", val)
        step = {"[": ("steer_sensitivity", -0.1), "]": ("steer_sensitivity", 0.1),
                "-": ("smile_sensitivity", -0.1), "=": ("smile_sensitivity", 0.1)}.get(ch)
        if step:
            settings.set(step[0], settings.get(step[0]) + step[1])
        if act == "back":
            self.screen = "menu"
        elif self.cam is None or act == "camidx":
            if act == "camidx":
                self.cam_index = (self.cam_index + 1) % MAX_CAMERA_INDEX
                settings.set("camera_index", self.cam_index)
                self.want_camera(force=True)
            self.after_cam = "test"
            self.screen = "camera"
        elif act == "calib":
            self.cam.pipe.start_calibration()
        elif act in ("one", "two"):
            self.mode = "CPU" if act == "one" else "2P"
            self.cam.set_players(self.n_players)
        if self.screen != "test":
            return self.tick_again(dt, t, fps)
        return MENUS.draw_camera_test(self.cam.debug, self.cam.pipe, fps, t, self.ui, self.cam_index, self.cam.cam_fps,
                                  (settings.get("steer_sensitivity"), settings.get("smile_sensitivity")))

    # ---------------------------------------------------------------- leaderboard
    def _board(self, key, ch, act, moved, dt, t, fps):
        if act == "back" or key == KEY_ESC or ch in ("m", "b"):
            self.screen = "menu"
            return self.tick_again(dt, t, fps)
        return MENUS.draw_leaderboard(self._demo_frame(dt, t), self.board, t, self.ui)

    # ---------------------------------------------------------------- race
    def _race(self, key, ch, act, moved, dt, t, fps):
        if (act == "pause" or ch == "p" or key == KEY_ESC) and self.last_frame is not None:
            self.screen = "pause"
            return self.tick_again(dt, t, fps)
        st = self.state
        E.update(st, self.get_controls(dt), dt)
        for name, _ in st.pop_events():
            self.snd.play(name)
        show = st.phase == "countdown" or st.time < 6
        if self.control == "CAMERA" and self.cam:
            hint = "tilt head to steer     smile to boost" if show else None
            hints = (hint, hint if self.mode == "2P" else None)
            cam_img = self.cam.debug
        else:
            hints = ("A / D  steer     W  boost" if show else None,
                     "J / L  steer     I  boost" if show and self.mode == "2P" else None)
            cam_img = None
        frame = HUD.draw_race(st, t, fps, hints, cam=cam_img)
        self.last_frame = frame.copy()                 # من غير زرار الـ pause (للـ pause والنتيجة)
        HUD.pause_button(frame, self.ui)
        if st.phase == "over":
            self.screen = "results"
            self.records = self._save_records()
        return frame

    def _pause(self, key, ch, act, moved, dt, t, fps):
        if act is None:
            act = {"p": "resume", "r": "restart", "m": "menu"}.get(ch)
            if key == KEY_ESC:
                act = "resume"
        if act == "resume":
            self.screen = "race"
        elif act == "restart":
            self.start_race()
        elif act == "menu":
            self.screen = "menu"
        if self.screen != "pause":
            return self.tick_again(dt, t, fps)
        return MENUS.draw_pause(self.last_frame, self.ui)

    def _save_records(self):
        """كل لاعب حقيقي خلّص السباق وزمنه يدخل أحسن 5 بيتحفظ باسمه."""
        out = []
        for lane in self.state.lanes:
            car = lane.car
            if car.is_cpu or not car.finished:
                continue
            rank = self.board.rank_of(car.finish_time, self.level)
            if rank:
                self.board.save(car.name, car.finish_time, self.level, self.mode)
                out.append((car.name, rank))
        if out:
            self.snd.play("finish")
        return out

    def _results(self, key, ch, act, moved, dt, t, fps):
        if act is None:
            act = {"r": "rematch", "m": "menu", "b": "board"}.get(ch)
            if key == KEY_ESC:
                act = "menu"
        if act == "rematch":
            self.start_race()            # نفس الأسامي ونفس الـ calibration
        elif act == "menu":
            self.screen = "menu"
        elif act == "board":
            self.screen = "board"
        if self.screen != "results":
            return self.tick_again(dt, t, fps)
        return MENUS.draw_results(self.last_frame, self.state, self.records, t, self.ui)
