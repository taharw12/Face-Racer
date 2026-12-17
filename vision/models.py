# =============================================================
#  vision/models.py  —  ملفات الموديلات: بندوّر عليها وبننزّلها (YuNet / FER+)
#  Owner: طه عبد السميع طه أحمد  (Part 1 — Face tracker)
#  Team: Fsociety — Face Racer (Computational Perception)
#
#  find_model(): بيدوّر على أي ملف yunet*.onnx في models/ والمشروع والفولدر اللي فوقه.
#  ModelProblem: بتقول المشكلة إيه بالظبط (missing / opencv / invalid).
#  التنزيل يدوي:   python -m vision.models          (YuNet بس، 227 KB)
#                  python -m vision.models --fer    (+ FER+ للابتسامة، 34 MB)
#  واللعبة بتنزّل YuNet لوحدها من شاشة CAMERA SETUP لو مش لاقياه.
# =============================================================
import os
import ssl
import sys
import threading
import time
import urllib.error
import urllib.request

import cv2

from core import config as C


class ModelProblem(Exception):
    """kind: "missing" (الملف مش موجود) / "opencv" (OpenCV قديم) / "invalid" (الملف بايظ)."""

    def __init__(self, kind, msg):
        super().__init__(msg)
        self.kind = kind


def cv_version():
    nums = []
    for part in cv2.__version__.split(".")[:3]:
        digits = "".join(ch for ch in part if ch.isdigit())
        nums.append(int(digits or 0))
    return tuple(nums + [0] * (3 - len(nums)))


_SKIP = {".git", "node_modules", "__pycache__", "venv", ".venv", "env", "site-packages"}
_cache = {"t": -1e9, "path": None}


def find_model():
    """بيدوّر على أي ملف YuNet (.onnx فيه كلمة yunet): في models/، وفولدر المشروع،
    والفولدر اللي فوقه (لو حد حاطط ملف Lab 6 جنب المشروع)."""
    if os.path.exists(C.YUNET_MODEL):
        return C.YUNET_MODEL
    now = time.perf_counter()
    if now - _cache["t"] < 2.0 and (_cache["path"] is None or os.path.exists(_cache["path"])):
        return _cache["path"]               # مانلفّش على الفولدرات كل فريم
    found = []
    roots = [C.MODELS_DIR, C.BASE_DIR, os.getcwd(), os.path.dirname(C.BASE_DIR)]
    seen, budget = set(), 3000
    for root in roots:
        root = os.path.abspath(root)
        if root in seen or not os.path.isdir(root):
            continue
        seen.add(root)
        base_depth = root.rstrip(os.sep).count(os.sep)
        for dirpath, dirnames, files in os.walk(root):
            budget -= 1
            if budget <= 0:
                break
            if dirpath.count(os.sep) - base_depth >= 3:
                dirnames[:] = []
            dirnames[:] = [d for d in dirnames if d not in _SKIP and not d.startswith(".")]
            for f in files:
                low = f.lower()
                if low.endswith(".onnx") and "yunet" in low:
                    found.append(os.path.join(dirpath, f))
        if found:
            break
    # الموديل العادي قبل الـ int8
    found.sort(key=lambda p: ("int8" in p.lower(), len(p)))
    _cache["t"], _cache["path"] = now, (found[0] if found else None)
    return _cache["path"]


MODELS = {
    C.YUNET_MODEL: [
        "https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx",
        "https://huggingface.co/opencv/face_detection_yunet/resolve/main/face_detection_yunet_2023mar.onnx",
    ],
    C.FER_MODEL: [
        "https://github.com/onnx/models/raw/main/validated/vision/body_analysis/emotion_ferplus/model/emotion-ferplus-8.onnx",
        "https://huggingface.co/onnxmodelzoo/legacy_models/resolve/main/validated/vision/body_analysis/"
        "emotion_ferplus/model/emotion-ferplus-8.onnx",
    ],
}


def _open(url):
    req = urllib.request.Request(url, headers={"User-Agent": "FaceRacer/1.0"})
    try:
        return urllib.request.urlopen(req, timeout=20)
    except urllib.error.URLError as e:
        # بعض نسخ Python مش لاقية شهادات SSL: نجرب certifi لو موجود
        if isinstance(getattr(e, "reason", None), ssl.SSLError):
            try:
                import certifi
            except ImportError:
                raise e
            ctx = ssl.create_default_context(cafile=certifi.where())
            return urllib.request.urlopen(req, timeout=20, context=ctx)
        raise


def fetch(path, urls, progress=None):
    """progress(done_bytes, total_bytes) بيتنده وهو بينزّل. بيرجّع (ok, error_text)."""
    if os.path.exists(path) and os.path.getsize(path) > 10_000:
        return True, ""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    last_err = ""
    for url in urls:
        part = path + ".part"
        try:
            with _open(url) as r, open(part, "wb") as f:
                total = int(r.headers.get("Content-Length") or 0)
                done = 0
                while True:
                    chunk = r.read(64 * 1024)
                    if not chunk:
                        break
                    f.write(chunk)
                    done += len(chunk)
                    if progress:
                        progress(done, total)
            if os.path.getsize(part) < 10_000:          # صفحة HTML مش الموديل
                raise ValueError("downloaded file is too small")
            os.replace(part, path)
            return True, ""
        except Exception as e:
            last_err = f"{type(e).__name__}: {e}"
            print("download failed:", url, "->", last_err)
            if os.path.exists(part):
                os.remove(part)
    return False, last_err


class ModelDownloader(threading.Thread):
    """بينزّل في الخلفية عشان اللعبة ماتقفش."""

    def __init__(self, path=C.YUNET_MODEL):
        super().__init__(daemon=True)
        self.path = path
        self.done_bytes, self.total = 0, 0
        self.finished, self.ok, self.error = False, False, ""

    def _progress(self, done, total):
        self.done_bytes, self.total = done, total

    def run(self):
        self.ok, self.error = fetch(self.path, MODELS[self.path], self._progress)
        self.finished = True


if __name__ == "__main__":
    def show(done, total):
        print(f"\r  {done // 1024} / {total // 1024 if total else '?'} KB", end="")

    ok, err = fetch(C.YUNET_MODEL, MODELS[C.YUNET_MODEL], show)
    print()
    if "--fer" in sys.argv:
        fetch(C.FER_MODEL, MODELS[C.FER_MODEL], show)
        print()
    if ok:
        print("YuNet ready:", C.YUNET_MODEL)
    else:
        print("YuNet download failed:", err)
        print("Copy face_detection_yunet_2023mar.onnx (from Lab 6) into:", C.MODELS_DIR)
