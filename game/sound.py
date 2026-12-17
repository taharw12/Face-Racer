# =============================================================
#  game/sound.py  —  الأصوات (بتتعمل بالكود، مفيش ملفات خارجية)
#  Owner: عبد الله محمد عمر محمد  (Part 7 — Rival, power-ups & sound)
#  Team: Fsociety — Face Racer (Computational Perception)
#
#  Windows: winsound (async).  Mac: afplay.  Linux: aplay لو موجود.
#  لو مفيش صوت، اللعبة بتشتغل عادي من غيره.
# =============================================================
import os
import shutil
import subprocess
import sys
import tempfile
import wave

import numpy as np


RATE = 22050


def _tone(freqs, dur, vol=0.35, kind="sine"):
    t = np.linspace(0, dur, int(RATE * dur), endpoint=False)
    f = np.interp(t, np.linspace(0, dur, len(freqs)), freqs)
    phase = 2 * np.pi * np.cumsum(f) / RATE
    if kind == "square":
        w = np.sign(np.sin(phase)) * 0.6
    elif kind == "noise":
        w = np.random.uniform(-1, 1, len(t))
    else:
        w = np.sin(phase)
    env = np.minimum(1, np.minimum(t / 0.01, (dur - t) / 0.06).clip(0))
    return (w * env * vol)


def _write(path, samples):
    data = (np.clip(samples, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(data.tobytes())


class Sound:
    def __init__(self, enabled=True):
        self.enabled = enabled
        self.dir = os.path.join(tempfile.gettempdir(), "face_racer_sounds")
        os.makedirs(self.dir, exist_ok=True)
        self.files = {}
        try:
            self._make()
        except Exception as e:  # الصوت مش أساسي
            print("sound disabled:", e)
            self.enabled = False
        self._player = None
        if sys.platform.startswith("win"):
            import winsound
            self._win = winsound
        else:
            self._win = None
            self._player = shutil.which("afplay") or shutil.which("aplay")

    def _make(self):
        sounds = {
            "count": _tone([520], 0.16, kind="square", vol=0.25),
            "go": _tone([880, 1100], 0.4, kind="square", vol=0.25),
            "boost": _tone([300, 900], 0.45, kind="square", vol=0.22),
            "crash": _tone([0], 0.3, kind="noise", vol=0.5) * np.linspace(1, 0, int(RATE * 0.3)),
            "oil": _tone([400, 160], 0.35, vol=0.3),
            "pickup": np.concatenate([_tone([880], 0.08), _tone([1320], 0.12)]),
            "shield": _tone([1200, 600], 0.25, vol=0.3),
            "freeze": _tone([1500, 1300, 1500, 1300], 0.3, vol=0.25),
            "finish": np.concatenate([_tone([f], 0.12, kind="square", vol=0.22) for f in (523, 659, 784, 1046)]),
        }
        for name, s in sounds.items():
            path = os.path.join(self.dir, name + ".wav")
            _write(path, s)
            self.files[name] = path

    def play(self, name):
        if not self.enabled or name not in self.files:
            return
        path = self.files[name]
        try:
            if self._win:
                self._win.PlaySound(path, self._win.SND_FILENAME | self._win.SND_ASYNC)
            elif self._player:
                subprocess.Popen([self._player, path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass
