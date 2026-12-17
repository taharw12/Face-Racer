# =============================================================
#  tests/evaluate.py  —  نقارن البرنامج بالإجابات الصح (زي Part 3 في Lab 5)
#  Owner: يوسف سيد سعد عبد الغني  (Part 9 — Test lead)
#  Team: Fsociety — Face Racer (Computational Perception)
#
#  python tests/evaluate.py ahmed                (--player p2 للاعب اليمين)
#  python tests/evaluate.py --all                ← كل الفيديوهات اللي ليها labels
#
#  بيشغّل نفس الـ Pipeline بتاع اللعبة على الفيديو فريم بفريم:
#     - أول 3 ثواني calibration (زي اللعبة)
#     - دقة التوجيه + confusion matrix
#     - دقة الابتسامة + confusion matrix
#     - التأخير اللي الـ smoothing بيضيفه (بالفريمات والملي ثانية)
#     - وقت المعالجة لكل فريم (perf_counter)
#  وبيحفظ صور الفريمات اللي غلط فيها في results/<name>_fails/ عشان التقرير.
# =============================================================
import argparse
import csv
import glob
import os
import sys
import time

import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from core import config as C  # noqa: E402
from vision.pipeline import Pipeline  # noqa: E402
from vision.steering import angle_to_steer  # noqa: E402


DATA = os.path.join(ROOT, "tests", "data")
RESULTS = os.path.join(ROOT, "tests", "results")
STEER = ["LEFT", "STRAIGHT", "RIGHT"]


def label_of(v):
    return "LEFT" if v <= -C.STEER_LABEL_AT else "RIGHT" if v >= C.STEER_LABEL_AT else "STRAIGHT"


def confusion(truth, pred, classes):
    m = np.zeros((len(classes), len(classes)), int)
    for t, p in zip(truth, pred):
        if p in classes:
            m[classes.index(t), classes.index(p)] += 1
    return m


def fmt_matrix(m, classes, title):
    w = max(len(c) for c in classes) + 2
    lines = [title, " " * w + "".join(f"{('→' + c):>{w}}" for c in classes)]
    for i, c in enumerate(classes):
        lines.append(f"{c:<{w}}" + "".join(f"{v:>{w}}" for v in m[i]))
    return "\n".join(lines)


def evaluate(name, player, calib_seconds=3.0, save_fails=True):
    video = os.path.join(DATA, f"{name}.mp4")
    lab_path = os.path.join(DATA, f"{name}_{player}_labels.csv")
    with open(lab_path) as f:
        labels = {int(r["frame"]): (r["steer"], int(r["smile"])) for r in csv.DictReader(f)}
    pf = os.path.join(DATA, f"{name}.players")
    n = int(open(pf).read().strip()) if os.path.exists(pf) else 1

    pipe = Pipeline(n)
    cap = cv2.VideoCapture(video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    dt = 1.0 / fps
    pipe.start_calibration()

    pred, times, lost = {}, [], 0
    raw_hist, smooth_hist = [], []
    fails_dir = os.path.join(RESULTS, f"{name}_{player}_fails")
    if save_fails:
        os.makedirs(fails_dir, exist_ok=True)
        for old in glob.glob(os.path.join(fails_dir, "*.jpg")):
            os.remove(old)
    fno = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if pipe.calibrating and fno >= calib_seconds * fps:
            pipe.finish_calibration()
        t0 = time.perf_counter()
        out = pipe.process(frame, dt)[player]
        times.append((time.perf_counter() - t0) * 1000)
        if not pipe.calibrating:
            raw_hist.append(label_of(angle_to_steer(pipe.steer[player].angle)) if out["face"] is not None else None)
            smooth_hist.append(out["label"])
        if fno in labels:
            if out["face"] is None:
                lost += 1
            pred[fno] = (out["label"], int(out["boost"]))
            if save_fails and pred[fno] != labels[fno]:
                img = pipe.draw_debug(frame)
                txt = f"true {labels[fno][0]}/{'smile' if labels[fno][1] else 'no'}   " \
                      f"pred {pred[fno][0]}/{'smile' if pred[fno][1] else 'no'}"
                cv2.putText(img, txt, (10, img.shape[0] - 14), cv2.FONT_HERSHEY_DUPLEX, 0.6, (0, 0, 255), 2)
                cv2.imwrite(os.path.join(fails_dir, f"frame_{fno:05d}.jpg"), img)
        fno += 1
    cap.release()

    keys = sorted(k for k in labels if k in pred)
    t_steer = [labels[k][0] for k in keys]
    p_steer = [pred[k][0] for k in keys]
    t_smile = [labels[k][1] for k in keys]
    p_smile = [pred[k][1] for k in keys]
    acc_steer = np.mean([a == b for a, b in zip(t_steer, p_steer)]) if keys else 0
    acc_smile = np.mean([a == b for a, b in zip(t_smile, p_smile)]) if keys else 0
    m_steer = confusion(t_steer, p_steer, STEER)
    m_smile = confusion(["SMILE" if v else "NO" for v in t_smile], ["SMILE" if v else "NO" for v in p_smile],
                        ["NO", "SMILE"])

    # التأخير اللي بيضيفه الـ smoothing: من ساعة ما الزاوية تعدّي الحد لحد ما الكلمة تتغير
    delays = []
    for i in range(1, len(raw_hist)):
        if raw_hist[i] is not None and raw_hist[i] != raw_hist[i - 1]:
            for j in range(i, min(i + int(fps), len(raw_hist))):
                if raw_hist[j] != raw_hist[i]:
                    break
                if smooth_hist[j] == raw_hist[i]:
                    delays.append(j - i)
                    break

    report = [
        f"=== {name}  ({player}, {n} player{'s' if n > 1 else ''}) ===",
        f"labeled frames: {len(keys)}    face lost on {lost} of them",
        f"smile method: {pipe.smile_method}",
        f"STEERING accuracy: {acc_steer * 100:.1f}%",
        fmt_matrix(m_steer, STEER, "steering  (rows = true, columns = program)"),
        f"SMILE accuracy: {acc_smile * 100:.1f}%",
        fmt_matrix(m_smile, ["NO", "SMILE"], "smile  (rows = true, columns = program)"),
        f"delay added by smoothing: {np.mean(delays) if delays else 0:.1f} frames "
        f"= {np.mean(delays) * 1000 / fps if delays else 0:.0f} ms  (over {len(delays)} changes)",
        f"processing time per frame: mean {np.mean(times):.1f} ms, max {np.max(times):.1f} ms"
        f"  -> up to {1000 / max(np.mean(times), 1e-3):.0f} FPS for the vision part",
        f"wrong frames saved in: {fails_dir}" if save_fails else "",
    ]
    text = "\n".join(report)
    os.makedirs(RESULTS, exist_ok=True)
    with open(os.path.join(RESULTS, f"{name}_{player}_results.txt"), "w", encoding="utf-8") as f:
        f.write(text + "\n")
    print(text, "\n")
    return dict(name=name, player=player, n=len(keys), steer=acc_steer, smile=acc_smile,
                delay_ms=(np.mean(delays) * 1000 / fps) if delays else 0, ms=np.mean(times))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name", nargs="?")
    ap.add_argument("--player", default="p1")
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()
    if args.all:
        rows = []
        for lab in sorted(glob.glob(os.path.join(DATA, "*_labels.csv"))):
            base = os.path.basename(lab)[: -len("_labels.csv")]
            name, player = base.rsplit("_", 1)
            rows.append(evaluate(name, player))
        if rows:
            path = os.path.join(RESULTS, "summary.csv")
            with open(path, "w", newline="") as f:
                wr = csv.DictWriter(f, fieldnames=list(rows[0]))
                wr.writeheader()
                wr.writerows(rows)
            tot = sum(r["n"] for r in rows)
            print(f"ALL: {tot} frames   steering {sum(r['steer'] * r['n'] for r in rows) / tot * 100:.1f}%"
                  f"   smile {sum(r['smile'] * r['n'] for r in rows) / tot * 100:.1f}%   -> {path}")
    elif args.name:
        evaluate(args.name, args.player)
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
