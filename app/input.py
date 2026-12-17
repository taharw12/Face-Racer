# =============================================================
#  app/input.py  —  التحكم: الكيبورد والماوس
#  Owner: محمد أحمد قياتي عبد الغني  (Part 8 — Input, HUD & leaderboard)
#  Team: Fsociety — Face Racer (Computational Perception)
#
#  KeyboardInput: بيرجّع نفس شكل controls الوش  {"steer": -1..+1, "boost": True/False}
#                (على Windows بيقرا الزرار وهو مضغوط فعلاً).
#  UI: كل شاشة بتسجّل أزرارها، ولما اللاعب يدوس بنرجّع الـ action بتاعه.
# =============================================================
import sys
import time

import cv2


_IS_WINDOWS = sys.platform.startswith("win")
if _IS_WINDOWS:
    import ctypes
    _user32 = ctypes.windll.user32


class KeyboardInput:
    """على Windows بنقرا الزرار وهو مضغوط فعلاً (GetAsyncKeyState).
    على أي نظام تاني بنستخدم ضغطات cv2.waitKey ونمسكها لحظة قصيرة."""

    HOLD = 0.16  # ثواني (للأنظمة غير Windows)

    def __init__(self):
        self._until = {}

    def feed(self, key):
        """نديله الرقم اللي رجع من cv2.waitKey كل فريم."""
        if key is None or key < 0:
            return
        ch = chr(key & 0xFF).lower()
        self._until[ch] = time.perf_counter() + self.HOLD

    def held(self, ch):
        if _IS_WINDOWS:
            return bool(_user32.GetAsyncKeyState(ord(ch.upper())) & 0x8000)
        return self._until.get(ch, 0.0) > time.perf_counter()

    def controls(self, keys):
        steer = 0.0
        if self.held(keys["left"]):
            steer -= 1.0
        if self.held(keys["right"]):
            steer += 1.0
        return {"steer": steer, "boost": self.held(keys["boost"])}


class Mouse:
    def __init__(self):
        self.x, self.y = -1, -1
        self.clicks = []
        self.moved = False
        self.down = False        # الزرار الشمال مداس دلوقتي (للسحب في الـ sliders)

    def on_event(self, event, x, y, flags, param):
        """cv2.setMouseCallback بيندهها (x, y بإحداثيات الصورة حتى لو الشباك متكبّر)."""
        self.x, self.y = x, y
        if event == cv2.EVENT_MOUSEMOVE:
            self.moved = True
        elif event == cv2.EVENT_LBUTTONDOWN:
            self.clicks.append((x, y))
            self.down = True
        elif event == cv2.EVENT_LBUTTONUP:
            self.down = False


class UI:
    def __init__(self):
        self.mouse = Mouse()
        self.buttons = []        # أزرار الفريم اللي بيترسم دلوقتي
        self.shown = []          # أزرار الفريم اللي اللاعب شايفه

    def attach(self, window):
        cv2.setMouseCallback(window, self.mouse.on_event)

    def begin_frame(self):
        """أول كل فريم: يرجّع (action اللي اتداس، هل الماوس اتحرك)."""
        self.shown, self.buttons = self.buttons, []
        action = None
        for x, y in self.mouse.clicks:
            action = self._hit(x, y) or action
        self.mouse.clicks = []
        moved, self.mouse.moved = self.mouse.moved, False
        return action, moved

    def _hit(self, x, y):
        for x1, y1, x2, y2, act in reversed(self.shown):   # اللي اترسم آخر واحد فوق
            if x1 <= x < x2 and y1 <= y < y2:
                return act
        return None

    def add(self, x1, y1, x2, y2, action):
        self.buttons.append((int(x1), int(y1), int(x2), int(y2), action))

    def over(self, x1, y1, x2, y2):
        return x1 <= self.mouse.x < x2 and y1 <= self.mouse.y < y2

    def hovered_rect(self):
        """(action, (x1, y1, x2, y2)) للحاجة اللي الماوس واقف عليها، أو None."""
        for x1, y1, x2, y2, act in reversed(self.shown):
            if x1 <= self.mouse.x < x2 and y1 <= self.mouse.y < y2:
                return act, (x1, y1, x2, y2)
        return None

    def hovered(self):
        """الـ action اللي الماوس واقف عليه دلوقتي (أو None)."""
        return self._hit(self.mouse.x, self.mouse.y)

    def click(self, action):
        """للتست: يدوس على زرار بالاسم كأن الماوس داس عليه."""
        for x1, y1, x2, y2, act in self.buttons:
            if act == action:
                self.mouse.on_event(cv2.EVENT_LBUTTONDOWN, (x1 + x2) // 2, (y1 + y2) // 2, 0, None)
                return True
        return False
