Test data for Face Racer  (Part 9 — يوسف سيد سعد عبد الغني)

Files in this folder:
- <session>.mp4                 webcam recording (mirrored, like the game). First 3 seconds: looking
                                straight with a normal face (used for calibration, like in the game).
- <session>.players             1 or 2 players in the video.
- <session>_<p1|p2>_labels.csv  the correct answers, written by hand BEFORE running the program.
                                Columns: frame, steer (LEFT / STRAIGHT / RIGHT), smile (1 = smiling, 0 = not).
                                Keys used: A / S / D = LEFT / STRAIGHT / RIGHT, then Y / N = smile / no smile.
                                200 frames per session, spread over the video (after the first 3 seconds).

How they were made:
  python tests/collect.py record <session>     (--players 2 for two players)
  python tests/collect.py label <session>      (--player p2 for the right player)
Results:
  python tests/evaluate.py --all   ->  tests/results/summary.csv, <session>_<player>_results.txt,
                                       <session>_<player>_fails/ (frames the program got wrong)

Privacy: everyone recorded signed the consent form (report/consent_form.md).
Sessions use first names only. The recordings are used for this project only and deleted after grading.
