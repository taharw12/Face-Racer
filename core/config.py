# =============================================================
#  core/config.py  —  كل الأرقام اللي بتتظبط + الإعدادات المحفوظة
#  Owner: محمد خزاعي عزات محمد  (Part 2 — Steering & settings)
#  Team: Fsociety — Face Racer (Computational Perception)
#
#  الجزء الأول: الثوابت (كل قسم مكتوب جنبه بتاع مين).
#  الجزء التاني: Settings = الحاجات اللي اللاعب بيغيّرها وبتتحفظ في settings.json.
# =============================================================
import json
import os as _os


# ---------- Window  (Part 11) ----------
WIN_W, WIN_H = 1280, 720
WINDOW_NAME = "Face Racer"
HUD_H = 96                      # مكان زرار الـ pause تحت كروت الـ HUD

# ---------- 3D view  (Part 5) ----------
RENDER_SCALE = 0.75             # الـ 3D بيترسم أصغر وبيتكبّر (للسرعة). لو بطيئة خليها 0.6
DRAW_DISTANCE = 4200            # لحد فين الطريق باين
DEBUG = False                   # True = يطبع وقت الرسم كل 5 ثواني

# ---------- Road (world units)  (Part 4) ----------
VIEW_W = WIN_W // 2             # كل لاعب ليه نص الشاشة
ROAD_W = 480                    # عرض الطريق (3 حارات × 160)
LANES = 3
KERB_W = 16                     # الحواف الأحمر والأبيض
CAR_W, CAR_H = 70, 120          # مقاس العربية للتصادم (عرض × طول)
TRACK_LENGTH = 36000            # طول السباق (حوالي 45 ثانية)

# ---------- Levels  (Part 4 + Part 7 للكمبيوتر) ----------
# block2 = هل ممكن حارتين يتقفلوا في نفس الصف (HARD بس)
LEVELS = {
    "EASY":   dict(base_speed=470, obstacle_gap=(750, 1050), pickup_chance=0.35, rival_skill=0.55, block2=False),
    "NORMAL": dict(base_speed=560, obstacle_gap=(600, 880), pickup_chance=0.30, rival_skill=0.78, block2=False),
    "HARD":   dict(base_speed=650, obstacle_gap=(460, 700), pickup_chance=0.25, rival_skill=0.93, block2=True),
}
LEVEL_ORDER = ["EASY", "NORMAL", "HARD"]
FIRST_OBSTACLE = 1600           # أول عائق بعد البداية بالمسافة دي
HIT_SHRINK = 10                 # التصادم أسمح شوية من الرسم

# ---------- Physics  (Part 4) ----------
STEER_SPEED = 900               # سرعة العربية للجنب لما steer = 1 (أسرع من الأول)
ACCEL = 320
BOOST_FILL_RATE = 0.95          # العداد بيتملي في ثانية تقريباً وانت بتبتسم
SMILE_PULSE = 0.15              # كل ضحكة جديدة بتزوّد العداد كده على طول
BOOST_DURATION = 2.2
BOOST_EXTRA = 420
CRASH_SLOW = 0.65               # الخبطة بتهدّي العربية لـ 65% بس
CRASH_TIME = 0.35               # مدة الخبطة بالثواني
CRASH_INVULN = 1.5              # بعد الخبطة مفيش خبط تاني الفترة دي
OIL_SLOW = 0.85                 # الزيت بيهدّي لـ 85% من غير ما يلف العربية
EDGE_SLOW = 0.995
FREEZE_TIME = 2.0
FREEZE_FACTOR = 0.7
FINISH_GRACE = 6.0

# ---------- Keys (keyboard)  (Part 8) ----------
P1_KEYS = dict(left="a", right="d", boost="w")
P2_KEYS = dict(left="j", right="l", boost="i")

# ---------- Colors (BGR)  (Part 5 + Part 6) ----------
P1_COLOR = (50, 45, 225)        # أحمر
P2_COLOR = (225, 135, 30)       # أزرق
RIVAL_COLOR = (30, 190, 250)    # أصفر
GRASS_A = (58, 150, 72)
GRASS_B = (50, 136, 64)
ROAD = (78, 74, 72)
ROAD_DARK = (70, 66, 64)
WHITE = (245, 245, 245)
BLACK = (15, 15, 18)
ACCENT = (20, 200, 255)         # دهبي
GOOD = (90, 220, 90)
BAD = (70, 70, 235)
SHIELD_C = (255, 220, 80)       # سماوي
NITRO_C = (255, 150, 40)        # أزرق منوّر (البطارية)
FREEZE_C = (255, 215, 170)      # لبني
LEADERBOARD_FILE = "leaderboard.json"
SETTINGS_FILE = "settings.json"
SPEED_TO_KMH = 0.30             # للعرض بس
MAX_NAME = 12

# =============================================================
#  Camera & vision  (Parts 1, 2, 3)
# =============================================================
BASE_DIR = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))   # فولدر المشروع
MODELS_DIR = _os.path.join(BASE_DIR, "models")
YUNET_MODEL = _os.path.join(MODELS_DIR, "face_detection_yunet_2023mar.onnx")
FER_MODEL = _os.path.join(MODELS_DIR, "emotion-ferplus-8.onnx")   # اختياري
CAMERA_INDEX = 0                # الافتراضي، والمختار بيتحفظ في settings.json
CAM_W, CAM_H = 640, 480
DET_WIDTH = 320

# Part 1 — Face tracker
FACE_SCORE = 0.7
MAX_MISSED = 8
LANDMARK_ALPHA = 0.85           # smoothing خفيف جداً = رد فعل أسرع

# Part 2 — Steering (بالدرجات)
STEER_DEAD = 2.5                # أقل من كده = مستقيم
STEER_FULL = 12.0               # من هنا وطالع = لف كامل
STEER_CURVE = 0.7               # < 1 = الحركات الصغيرة بتأثر بسرعة
STEER_ALPHA = 0.75              # 1 = من غير smoothing، أصغر = أنعم بس أبطأ
STEER_LABEL_AT = 0.15

# Part 3 — Boost (الابتسامة)
SMILE_ALPHA = 0.55
SMILE_ON = 0.40                 # الـ boost يبدأ يتملي فوق كده
SMILE_OFF = 0.22                # ويقف تحت كده (hysteresis)
SMILE_MIN = 0.02                # الفم يوسع 2% بس عن الطبيعي عشان يتحسب
SMILE_RANGE = 0.08              # ولما يوسع 10% = ابتسامة كاملة
LIFT_MIN = 0.03                 # أطراف البق بتطلع لفوق (نسبة من المسافة بين العينين)
LIFT_RANGE = 0.08
EXPR_EVERY = 2

# Sensitivity sliders (CAMERA TEST)
SENS_MIN, SENS_MAX = 0.5, 2.0

# Calibration
CALIB_SECONDS = 2.0


# =============================================================
#  الإعدادات المحفوظة (settings.json): الحساسية، رقم الكاميرا، الصوت
#  بتتغير من شاشة CAMERA TEST، وبتفضل محفوظة للمرة الجاية.
#  الاستخدام:  from core.config import settings  ثم  settings.get("steer_sensitivity")
# =============================================================
class Settings:
    DEFAULTS = {
        "steer_sensitivity": 1.0,   # 0.5 .. 2.0  (أكبر = ميل أصغر يكفي)
        "smile_sensitivity": 1.0,   # 0.5 .. 2.0  (أكبر = ابتسامة أصغر تكفي)
        "volume_on": True,
        "camera_index": CAMERA_INDEX,
    }

    def __init__(self, path):
        self.path = path
        self.data = dict(self.DEFAULTS)
        self.load()

    def load(self):
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                saved = json.load(f)
            for k in self.DEFAULTS:
                if k in saved:
                    self.data[k] = type(self.DEFAULTS[k])(saved[k])
        except (OSError, ValueError, TypeError):
            pass
        for k in ("steer_sensitivity", "smile_sensitivity"):
            self.data[k] = self.clamp_sens(self.data[k])
        return self.data

    def save(self):
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2)
        except OSError as e:
            print("settings: could not save:", e)

    def get(self, key):
        return self.data.get(key, self.DEFAULTS.get(key))

    def set(self, key, value):
        if key.endswith("_sensitivity"):
            value = self.clamp_sens(value)
        self.data[key] = value
        self.save()

    @staticmethod
    def clamp_sens(v):
        return round(max(SENS_MIN, min(SENS_MAX, float(v))), 2)


settings = Settings(_os.path.join(BASE_DIR, SETTINGS_FILE))
