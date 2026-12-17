# Face Racer — Fsociety

لعبة سباق لاتنين قدام كاميرا واحدة: **ميّل راسك عشان توجّه، وابتسم عشان تملا الـ boost.**
الشاشة متقسمة نصين، وكل لاعب شايف عربيته من ورا (3D).

## التشغيل

| | |
|---|---|
| **Python** | 3.9 أو أحدث (اتجرب على 3.13) |
| **المكتبات** | `opencv-python` 4.8 أو أحدث، و`numpy` (الاتنين في `requirements.txt`) |
| **التسطيب** | `pip install -r requirements.txt` |
| **التشغيل** | `python main.py` |

```
pip install -r requirements.txt
python main.py
```

- **موديل الوشوش (YuNet):** موجود في `models/`. ولو اتمسح، اللعبة بتنزّله لوحدها (227 KB، محتاج نت)، أو نزّله يدوي بـ `python -m vision.models`.
- **شبكة FER+ للابتسامة (اختيارية، 34 MB):** `python -m vision.models --fer`.
- **أسامي الفريق والأجزاء:** في `team.txt`.

## الفولدرات

```
face_racer/
├── main.py              ← تشغيل اللعبة
├── core/                ← الإعدادات
│   └── config.py            كل الأرقام اللي بتتظبط + settings.json (الحساسية، الكاميرا)
├── vision/              ← الكمبيوتر فيجن
│   ├── face_tracker.py      YuNet: الوشوش، ومين P1 ومين P2
│   ├── models.py            البحث عن الموديلات وتنزيلها
│   ├── steering.py          ميل الراس ← التوجيه
│   ├── pipeline.py          الفريم ← الوش ← التوجيه + الابتسامة ← controls
│   ├── boost.py             الابتسامة / الضحكة ← الـ boost
│   └── camera.py            الكاميرا (thread لوحدها، وبتفتح في الخلفية)
├── game/                ← قواعد اللعبة
│   ├── track.py             العربيات والطريق والعوائق (البيانات + بناء التراك)
│   ├── engine.py            الفيزيا والتصادمات كل فريم
│   ├── powerups.py          درع / Nitro / تجميد
│   ├── rival.py             عربية الكمبيوتر
│   ├── sound.py             الأصوات
│   └── leaderboard.py       أحسن الأزمنة
├── graphics/            ← الرسم الـ 3D
│   ├── road3d.py            الكاميرا والسما والجبال والطريق
│   ├── scene3d.py           الشجر والعوائق والعربيات فوق الطريق
│   ├── sprites_kit.py       أدوات رسم الـ sprites
│   └── sprites_art.py       الرسومات نفسها (العربيات، الشجر، الأقماع...)
├── ui/                  ← الشاشات
│   ├── widgets.py           الأزرار والكروت والنص
│   ├── menus.py             المنيو والأسامي والكاميرا والنتيجة
│   └── race_hud.py          شاشة السباق والـ HUD
├── app/                 ← ربط كل حاجة ببعض
│   ├── app.py               حالة اللعبة والكاميرا والـ live loop
│   ├── flow.py              كل شاشة بتعمل إيه مع الماوس والكيبورد
│   └── input.py             الكيبورد والماوس
├── tests/               ← التست
│   ├── collect.py           تسجيل الفيديو + كتابة الإجابات الصح
│   └── evaluate.py          الدقة والـ confusion matrix والتأخير والسرعة
├── report/              ← التقرير + فورم الموافقة
├── team.txt             ← أسامي الفريق رباعي والأجزاء
├── requirements.txt     ← المكتبات
├── make_submission.py   ← بيعمل الـ zip للتسليم
└── models/              ← ملفات الموديلات (.onnx)
```

## التقسيمة (كل ملف أول سطور فيه اسم صاحبه)

| # | الشخص | الملفات | سطور |
|---|---|---|---|
| 1 | طه عبد السميع طه أحمد | `vision/face_tracker.py`, `vision/models.py` | 316 |
| 2 | محمد خزاعي عزات محمد | `vision/steering.py`, `vision/pipeline.py`, `core/config.py` | 374 |
| 3 | عيسى علي حامد عبد الموجود | `vision/boost.py`, `vision/camera.py` | 282 |
| 4 | طه محمد طه مظهر | `game/track.py`, `game/engine.py` | 342 |
| 5 | حازم محمد سيد محمود | `graphics/road3d.py`, `graphics/scene3d.py` | 482 |
| 6 | أحمد السعودي جاد الكريم جوده | `graphics/sprites_kit.py`, `graphics/sprites_art.py` | 460 |
| 7 | عبد الله محمد عمر محمد | `game/rival.py`, `game/powerups.py`, `game/sound.py` | 244 |
| 8 | محمد أحمد قياتي عبد الغني | `app/input.py`, `ui/race_hud.py`, `game/leaderboard.py` | 343 |
| 9 | يوسف سيد سعد عبد الغني | `tests/collect.py`, `tests/evaluate.py` | 343 |
| 10 | فارس أحمد محمد زايد | `ui/widgets.py`, `ui/menus.py`, `report/`, `make_submission.py` | 539 |
| 11 | علي محمد السيد إبراهيم | `app/app.py`, `app/flow.py`, `main.py` | 600 |

الملفات الطويلة اتقسمت على ملفين لنفس الشخص، والملفات الصغيرة اتجمعت مع بعض.
الـ Part 1 لحد 3 هما الكمبيوتر فيجن، و 4 و 7 قواعد اللعبة، و 5 و 6 الـ 3D، و 8 و 10 الواجهة، و 11 الربط.

## إزاي الأجزاء بتتكلم مع بعض

```
camera.py → pipeline.py:  face_tracker (YuNet) → P1 / P2
                         → steering: atan2(eyes) − neutral → × sensitivity → dead zone → curve → smoothing
                         → boost: FER+ كل فريمين، أو عرض البق + طلوع أطرافه
          → controls = {"p1": {"steer": -1..+1, "boost": bool}, "p2": ...}     (app/app.py: get_controls)
          → game/engine.update(state, controls, dt)      (+ powerups, rival)
          → ui/race_hud.draw_race → graphics/scene3d.render_view → road3d + sprites
```

الكيبورد بيرجّع نفس شكل الـ controls بالظبط، فاللعبة بتشتغل من غير كاميرا كمان.

## إزاي بتتلعب

**كل الشاشات بالماوس:** دوس على أي زرار. وكل زرار مكتوب جنبه الحرف اللي بيعمل نفس الحاجة من الكيبورد.

1. من المنيو: **1 PLAYER vs CPU** أو **2 PLAYERS**.
2. **اكتبوا الأسامي** (حروف إنجليزي وأرقام). دوسوا على الخانة بالماوس أو `TAB` عشان تبدّلوا بين اللاعبين، وبعدين **START**.
3. **Calibration (ثانيتين):** بصّوا للشاشة مستقيم من غير ابتسامة.
4. **السباق:** اللاعب 1 على الشمال، واللاعب 2 على اليمين. زرار ⏸ (أو `P`) بيعمل pause.
5. **النتيجة:** الأرقام القياسية بتتحفظ باسم اللاعب لوحدها.

الكيبورد شغال دايمًا للسواقة، حتى في وضع الكاميرا: P1 `A`/`D` + `W`، و P2 `J`/`L` + `I`.

## الحساسية

- **من الشاشة:** في **CAMERA TEST** فيه sliders للـ **STEER** والـ **SMILE**. اسحبهم بالماوس، أو استخدم `[` `]` و`-` `=`. القيم بتتحفظ في `settings.json`.
- **من الكود:** الأرقام الثابتة في `core/config.py`، كل قسم مكتوب جنبه تبع أنهي Part:
  - `STEER_DEAD` و`STEER_FULL` و`STEER_ALPHA`: التوجيه.
  - `SMILE_ON` و`SMILE_MIN` و`SMILE_PULSE`: الابتسامة.
  - `LEVELS`: كتر العوائق في كل مستوى.
  - `RENDER_SCALE`: لو اللعبة بطيئة خليها 0.6.

## لو الكاميرا مش شغالة

افتحوا **CAMERA TEST** من المنيو. لو في مشكلة هتظهر شاشة **CAMERA SETUP**، وفيها حالة كل حاجة:

| الحاجة | لو فيها PROBLEM |
|---|---|
| OpenCV | `pip install -U opencv-python` وشغّلوا اللعبة تاني |
| Face model (YuNet) | زرار **DOWNLOAD MODEL**، أو انسخوا الملف في `models/` واضغطوا **TRY AGAIN** |
| Camera | اقفلوا أي برنامج تاني بيستخدم الكاميرا (Zoom / Teams / المتصفح)، أو اضغطوا **CAMERA** عشان تجرّبوا اللي بعدها |

## التست (Part 9)

```
python tests/collect.py record ahmed      # بعد التوقيع على report/consent_form.md
python tests/collect.py label ahmed       # 200 فريم: A/S/D توجيه، ثم Y/N ابتسامة
python tests/evaluate.py ahmed            # أو --all لكل الجلسات
```

الـ evaluate بيشغّل نفس `vision/pipeline.py` بتاع اللعبة على الفيديو، وبيطلّع:

- دقة التوجيه والابتسامة، ولكل واحدة confusion matrix.
- التأخير اللي بيضيفه الـ smoothing.
- وقت المعالجة لكل فريم.
- صور الفريمات اللي البرنامج غلط فيها، في `tests/results/`.

لجلسة فيها لاعبين: `--players 2` في الـ record، و`--player p2` في الـ label والـ evaluate.

## التسليم

1. شغّلوا التست: `python tests/evaluate.py --all`
2. حطوا التقرير PDF في `report/` (مثلًا `report/Face_Racer_Report.pdf`).
3. افتحوا `make_submission.py` وغيّروا أول سطر: `TEAM_NUMBER = "XX"` لرقم الفريق.
4. شغّلوا: `python make_submission.py`

السكريبت بيتأكد إن كل المطلوب موجود الأول: الكود، وبيانات التست مع الإجابات الصح، والنتايج، والتقرير، و README، و `team.txt`.
بعد كده بيعمل `<رقم الفريق> - طه عبد السميع طه احمد - Face Racer.zip` جنب فولدر المشروع، والـ Team Leader يرفعه على الفورم.
