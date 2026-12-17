# =============================================================
#  make_submission.py  —  بيعمل ملف الـ zip اللي بيترفع للدكتور
#  Owner: فارس أحمد محمد زايد  (Part 10 — Menus, UI & report)
#  Team: Fsociety — Face Racer (Computational Perception)
#
#  غيّر TEAM_NUMBER تحت، وبعدين:   python make_submission.py
#  ← "<رقم الفريق> - طه عبد السميع طه احمد - Face Racer.zip" جنب فولدر المشروع.
#  جواه: الكود كله، وبيانات التست مع الإجابات الصح، والتقرير، و README، و team.txt.
#  وقبل ما يعمل الـ zip بيقول لو حاجة من المطلوب ناقصة.
# =============================================================
TEAM_NUMBER = "2"                      # <-- غيّر ده لرقم الفريق لما تعرفه
TEAM_LEADER = "طه عبد السميع طه احمد"
IDEA = "Face Racer"

import argparse  # noqa: E402
import glob  # noqa: E402
import os  # noqa: E402
import sys  # noqa: E402
import zipfile  # noqa: E402

ROOT = os.path.dirname(os.path.abspath(__file__))
SKIP_DIRS = {"__pycache__", ".git", ".vscode", ".idea", "venv", ".venv"}
SKIP_FILES = {"settings.json", "leaderboard.json"}
SKIP_EXT = {".pyc", ".part"}


def check():
    """المطلوب من الدكتور: كل واحد موجود ولا لأ."""
    rel = lambda p: os.path.relpath(p, ROOT)                    # noqa: E731
    videos = glob.glob(os.path.join(ROOT, "tests", "data", "*.mp4"))
    labels = glob.glob(os.path.join(ROOT, "tests", "data", "*_labels.csv"))
    results = glob.glob(os.path.join(ROOT, "tests", "results", "*_results.txt"))
    reports = [p for p in glob.glob(os.path.join(ROOT, "report", "*"))
               if p.lower().endswith((".pdf", ".docx"))]
    rows = [
        ("رقم الفريق", TEAM_NUMBER != "XX" or "--team" in " ".join(sys.argv),
         "غيّر TEAM_NUMBER في أول make_submission.py"),
        ("الكود كامل", os.path.exists(os.path.join(ROOT, "main.py")), "main.py + الفولدرات"),
        ("بيانات الاختبار (فيديوهات)", bool(videos), f"{len(videos)} فيديو في tests/data/"),
        ("الإجابات الصحيحة", bool(labels), f"{len(labels)} ملف labels في tests/data/"),
        ("نتايج التست", bool(results), f"{len(results)} ملف في tests/results/  (python tests/evaluate.py --all)"),
        ("التقرير (3-5 صفحات)", bool(reports),
         ", ".join(rel(p) for p in reports) or "حط التقرير PDF أو DOCX في فولدر report/"),
        ("README", os.path.exists(os.path.join(ROOT, "README.md")), "README.md"),
        ("team.txt", os.path.exists(os.path.join(ROOT, "team.txt")), "team.txt"),
        ("requirements.txt", os.path.exists(os.path.join(ROOT, "requirements.txt")), "requirements.txt"),
        ("الموديل YuNet", bool(glob.glob(os.path.join(ROOT, "models", "*.onnx"))),
         "models/  (عشان اللعبة تشتغل عند الدكتور من غير نت)"),
    ]
    missing = 0
    for name, ok, detail in rows:
        print(f"  [{'OK' if ok else '!!'}] {name:28s} {detail}")
        missing += not ok
    return missing


def build(team, leader, idea, out_dir):
    name = f"{team} - {leader} - {idea}.zip"
    out = os.path.join(out_dir, name)
    count = 0
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for dirpath, dirnames, files in os.walk(ROOT):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            for f in files:
                if f in SKIP_FILES or os.path.splitext(f)[1] in SKIP_EXT:
                    continue
                full = os.path.join(dirpath, f)
                if os.path.abspath(full) == os.path.abspath(out):
                    continue
                z.write(full, os.path.join("face_racer", os.path.relpath(full, ROOT)))
                count += 1
    mb = os.path.getsize(out) / 1e6
    print(f"\n{count} files -> {out}  ({mb:.1f} MB)")
    if mb > 100:
        print("الملف كبير: قصّروا الفيديوهات أو قللوا عددها قبل الرفع.")
    return out


def main():
    ap = argparse.ArgumentParser(description="Face Racer submission zip")
    ap.add_argument("--team", default=TEAM_NUMBER, help="رقم الفريق (أو غيّر TEAM_NUMBER)")
    ap.add_argument("--leader", default=TEAM_LEADER, help="اسم الـ Team Leader")
    ap.add_argument("--idea", default=IDEA)
    ap.add_argument("--force", action="store_true", help="اعمل الـ zip حتى لو في حاجة ناقصة")
    args = ap.parse_args()
    print("Checking what the doctor asked for:")
    missing = check()
    if missing and not args.force:
        print(f"\n{missing} حاجة ناقصة. كمّلوها، أو شغّلوا تاني بـ --force.")
        sys.exit(1)
    build(args.team, args.leader, args.idea, os.path.dirname(ROOT))


if __name__ == "__main__":
    main()
