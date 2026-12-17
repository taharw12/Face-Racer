# =============================================================
#  game/leaderboard.py  —  أحسن الأزمنة محفوظة بين الماتشات
#  Owner: محمد أحمد قياتي عبد الغني  (Part 8 — Input, HUD & leaderboard)
#  Team: Fsociety — Face Racer (Computational Perception)
# =============================================================
import json
import os
import time

from core import config as C


_PATH = os.path.join(C.BASE_DIR, C.LEADERBOARD_FILE)


class Leaderboard:
    def __init__(self, path=_PATH, keep=50):
        self.path = path
        self.keep = keep
        self.rows = self._load()

    def _load(self):
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                rows = json.load(f)
            return [r for r in rows if "name" in r and "time" in r]
        except (OSError, ValueError):
            return []

    def _save_file(self):
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(self.rows, f, indent=2, ensure_ascii=False)
        except OSError as e:
            print("leaderboard: could not save:", e)

    def top(self, n=5, level=None):
        rows = [r for r in self.rows if level is None or r.get("level") == level]
        return sorted(rows, key=lambda r: r["time"])[:n]

    def rank_of(self, t, level, n=5):
        """لو الزمن ده يدخل أحسن n يرجّع ترتيبه (1..n)، غير كده None."""
        better = sum(1 for r in self.top(n, level) if r["time"] <= t)
        return better + 1 if better < n else None

    def save(self, name, t, level, mode):
        name = (name.strip() or "PLAYER")[:12].upper()
        self.rows.append({"name": name, "time": round(t, 2), "level": level,
                          "mode": mode, "date": time.strftime("%Y-%m-%d")})
        self.rows = sorted(self.rows, key=lambda r: r["time"])[: self.keep]
        self._save_file()
