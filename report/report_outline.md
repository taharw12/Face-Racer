# Face Racer — Report outline (3-5 pages)
Owner: فارس أحمد محمد زايد (Part 10 — Settings, report & risks)

> هيكل التقرير. كل جزء مكتوب جنبه هتجيبوا الأرقام منين.

## 1. The project in one sentence (½ page)
Two players race cars by tilting their heads to steer and smiling to boost, using one webcam.
- Screenshot of the race (from the game).
- The team and the owner of each part (table from the plan).

## 2. Pipeline (½ page)
- The diagram: camera → flip → YuNet → P1/P2 → steering + boost → controls → game engine → draw.
- What runs every frame, and what runs every `EXPR_EVERY` frames, and why (speed).

## 3. How each part works (1-1½ pages)
- **Face tracker:** YuNet, choosing P1/P2 by x, the missed count, landmark smoothing.
- **Steering:** `atan2` between the eyes, calibration with the median, dead zone, `STEER_ALPHA` smoothing.
- **Boost:** FER+ happiness *or* mouth width / eye distance against the player's neutral face; two thresholds (`SMILE_ON` / `SMILE_OFF`).
- **Game:** movement × dt, same track for both players (same seed), power-ups, CPU rival.

## 4. Test and results (1 page)
From `tests/results/summary.csv` and the `*_results.txt` files:
- How many people, sessions and labeled frames (e.g. 5 people × 200 frames).
- Steering accuracy + confusion matrix. Smile accuracy + confusion matrix.
- Delay added by smoothing (ms), and processing time per frame (ms / FPS) on a lab PC.
- What happened when we changed `STEER_ALPHA` (steady vs. quick): one small table.

## 5. Limits and risks (½-1 page)
Fill this from the images in `tests/results/*_fails/`:
- When it fails: backlight, glasses, a face partly out of frame, players swapping sides, a very small face (far from camera).
- Who could be harmed:
  - neck strain → short rounds (~50 s), small tilt is enough;
  - the smile value is a game button, **not** a measure of feelings (Lab 7);
  - fairness: calibration per player, tested with people outside the team;
  - privacy: recordings only with signed consent, deleted after grading, never shared.

## 6. What we would do next (few lines)
