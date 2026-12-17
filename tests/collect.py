# =============================================================
#  tests/collect.py  —  جمع بيانات التست: تسجيل الفيديو + كتابة الإجابات الصح
#  Owner: يوسف سيد سعد عبد الغني  (Part 9 — Test lead)
#  Team: Fsociety — Face Racer (Computational Perception)
#
#  1) تسجيل (بعد التوقيع على report/consent_form.md):
#       python tests/collect.py record ahmed               (--players 2 للاعبين)
#     أول 3 ثواني باصص مستقيم من غير ابتسامة، وبعد كده ميل وابتسم بأي ترتيب.
#  2) الإجابات الصح بالإيد، 200 فريم:
#       python tests/collect.py label ahmed                (--player p2 للاعب اليمين)
#     A / S / D = LEFT / STRAIGHT / RIGHT   ثم   Y / N = بيبتسم ولا لأ   (B رجوع، Q حفظ)
#  بعد كده:  python tests/evaluate.py ahmed
# =============================================================
import argparse
import csv
import os
import sys
import time

import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from core import config as C  # noqa: E402

DATA = os.path.join(ROOT, "tests", "data")
STEER_KEYS = {ord("a"): "LEFT", ord("s"): "STRAIGHT", ord("d"): "RIGHT"}
SMILE_KEYS = {ord("y"): 1, ord("n"): 0}


def record():
    ap = argparse.ArgumentParser(prog="collect.py record")
    ap.add_argument("name", help="اسم الجلسة (إنجليزي من غير مسافات)")
    ap.add_argument("--players", type=int, default=1)
    ap.add_argument("--fps", type=float, default=30.0)
    args = ap.parse_args()

    ans = input(f"Did everyone in '{args.name}' sign the consent form? (y/n): ").strip().lower()
    if ans != "y":
        print("No recording without consent.")
        return

    os.makedirs(DATA, exist_ok=True)
    path = os.path.join(DATA, f"{args.name}.mp4")
    cap = cv2.VideoCapture(C.CAMERA_INDEX)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, C.CAM_W)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, C.CAM_H)
    writer, rec, t_start, frames = None, False, 0.0, 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        frame = cv2.flip(frame, 1)
        if rec:
            writer.write(frame)
            frames += 1
        view = frame.copy()
        el = time.perf_counter() - t_start if rec else 0
        if rec and el < 3:
            msg, col = f"LOOK STRAIGHT, NO SMILE  {3 - el:.1f}", (0, 220, 0)
        elif rec:
            msg, col = f"REC {el:5.1f}s  tilt left/right, smile, stop smiling", (0, 0, 255)
        else:
            msg, col = "SPACE start recording   ESC quit", (255, 255, 255)
        cv2.putText(view, msg, (12, 30), cv2.FONT_HERSHEY_DUPLEX, 0.65, col, 2, cv2.LINE_AA)
        cv2.imshow("record", view)
        k = cv2.waitKey(1) & 0xFF
        if k == 32:
            if not rec:
                h, w = frame.shape[:2]
                writer = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), args.fps, (w, h))
                rec, t_start, frames = True, time.perf_counter(), 0
            else:
                break
        elif k == 27:
            break
    if writer:
        writer.release()
        with open(os.path.join(DATA, f"{args.name}.players"), "w") as f:
            f.write(str(args.players))
        print(f"saved {frames} frames -> {path}")
    cap.release()
    cv2.destroyAllWindows()


def label():
    ap = argparse.ArgumentParser(prog="collect.py label")
    ap.add_argument("name")
    ap.add_argument("--player", default="p1")
    ap.add_argument("--count", type=int, default=200)
    ap.add_argument("--skip-seconds", type=float, default=3.0)
    args = ap.parse_args()

    path = os.path.join(DATA, f"{args.name}.mp4")
    out_path = os.path.join(DATA, f"{args.name}_{args.player}_labels.csv")
    cap = cv2.VideoCapture(path)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    start = int(args.skip_seconds * fps)
    idx = np.linspace(start, total - 1, min(args.count, total - start)).astype(int)

    labels = {}
    if os.path.exists(out_path):
        with open(out_path) as f:
            for r in csv.DictReader(f):
                labels[int(r["frame"])] = (r["steer"], int(r["smile"]))
    i = 0
    while 0 <= i < len(idx):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(idx[i]))
        ok, frame = cap.read()
        if not ok:
            break
        h, w = frame.shape[:2]
        if args.player == "p2":
            cv2.rectangle(frame, (0, 0), (w // 2, h), (0, 0, 0), -1)
        elif os.path.exists(os.path.join(DATA, f"{args.name}.players")):
            if open(os.path.join(DATA, f"{args.name}.players")).read().strip() == "2":
                cv2.rectangle(frame, (w // 2, 0), (w, h), (0, 0, 0), -1)
        steer = None
        while True:
            view = frame.copy()
            cur = labels.get(int(idx[i]))
            line1 = f"{i + 1}/{len(idx)}  frame {idx[i]}   {args.player}"
            line2 = ("steer?  A left  S straight  D right" if steer is None
                     else f"{steer}   smile?  Y yes  N no")
            if cur:
                line1 += f"   saved: {cur[0]} / {'smile' if cur[1] else 'no smile'}"
            for k, s in enumerate((line1, line2, "B back   Q save & quit")):
                cv2.putText(view, s, (10, 26 + 26 * k), cv2.FONT_HERSHEY_DUPLEX, 0.6, (0, 255, 255), 1, cv2.LINE_AA)
            cv2.imshow("label", view)
            k = cv2.waitKey(0) & 0xFF
            if k == ord("q"):
                i = -10
                break
            if k == ord("b"):
                i = max(0, i - 1)
                break
            if steer is None and k in STEER_KEYS:
                steer = STEER_KEYS[k]
            elif steer is not None and k in SMILE_KEYS:
                labels[int(idx[i])] = (steer, SMILE_KEYS[k])
                i += 1
                break
    with open(out_path, "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["frame", "steer", "smile"])
        for fr in sorted(labels):
            wr.writerow([fr, *labels[fr]])
    print(f"{len(labels)} labels -> {out_path}")
    cv2.destroyAllWindows()


def main():
    cmds = {"record": record, "label": label}
    if len(sys.argv) < 2 or sys.argv[1] not in cmds:
        print(__doc__ or "use:  python tests/collect.py record <name>   |   python tests/collect.py label <name>")
        return
    cmd = sys.argv.pop(1)
    cmds[cmd]()


if __name__ == "__main__":
    main()
