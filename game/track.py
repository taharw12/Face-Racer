# =============================================================
#  game/track.py  —  الطريق والعربيات: شكل البيانات وبناء التراك
#  Owner: طه محمد طه مظهر  (Part 4 — Game engine)
#  Team: Fsociety — Face Racer (Computational Perception)
#
#  Car / Obstacle / Lane / GameState: كل حاجة في السباق.
#  _build_track(): العوائق والـ power-ups (نفس الطريق للاعبين الاتنين، نفس الـ seed).
#  new_game(): بيبدأ سباق جديد.
# =============================================================
import copy
import math
import random
from dataclasses import dataclass, field

from core import config as C
from game import powerups


# ------------------------------------------------------------------
@dataclass
class Car:
    pid: str
    name: str
    color: tuple
    is_cpu: bool = False
    x: float = 0.0
    speed: float = 0.0
    distance: float = 0.0
    meter: float = 0.0          # عداد الـ boost من 0 لـ 1
    boost_t: float = 0.0
    shield: bool = False
    freeze_t: float = 0.0
    invuln_t: float = 0.0
    crash_t: float = 0.0
    spin: float = 0.0           # لف العربية وقت الحادثة (درجات)
    prev_boost: bool = False    # عشان نعرف إمتى ضحكة جديدة بدأت
    steer_vis: float = 0.0      # ميل العربية في الرسم
    finished: bool = False
    finish_time: float = None
    crashes: int = 0
    msg: str = ""
    msg_t: float = 0.0

    def toast(self, text, secs=1.2):
        self.msg, self.msg_t = text, secs


@dataclass
class Obstacle:
    kind: str                   # cone / barrel / block / oil
    x: float
    d: float
    w: float
    h: float
    hit: bool = False


OBSTACLE_SIZES = {"cone": (42, 42), "barrel": (54, 54), "block": (124, 46), "oil": (96, 70)}


@dataclass
class Particle:
    x: float
    d: float
    vx: float
    vd: float
    life: float
    max_life: float
    color: tuple
    size: float


@dataclass
class Lane:
    """طريق لاعب واحد (نص الشاشة)."""
    car: Car
    obstacles: list
    pickups: list
    particles: list = field(default_factory=list)
    shake: float = 0.0

    def burst(self, x, d, color, n=14, speed=260):
        for _ in range(n):
            a = random.uniform(0, 2 * math.pi)
            v = random.uniform(0.3, 1.0) * speed
            life = random.uniform(0.35, 0.7)
            self.particles.append(Particle(x, d, math.cos(a) * v, math.sin(a) * v,
                                           life, life, color, random.uniform(3, 6)))


@dataclass
class GameState:
    mode: str                   # "2P" أو "CPU"
    level: str
    lanes: list
    phase: str = "countdown"    # countdown / race / over
    countdown: float = 3.0
    time: float = 0.0
    winner: str = None
    winner_time: float = None
    events: list = field(default_factory=list)
    seed: int = 0               # نفس الـ seed = نفس الطريق ونفس المنحنيات في الرسم

    def pop_events(self):
        ev, self.events = self.events, []
        return ev


# ------------------------------------------------------------------
def lane_center(i):
    return (i - (C.LANES - 1) / 2) * (C.ROAD_W / C.LANES)


def road_limit():
    return C.ROAD_W / 2 - C.KERB_W - C.CAR_W / 2


def _build_track(level, seed):
    """نفس الطريق للاعبين الاتنين (نفس الـ seed) عشان السباق يبقى عادل.
    قواعد عشان العوائق ماتعطلش العربية كتير:
      - EASY و NORMAL: حارة واحدة بس مقفولة في كل صف.
      - HARD: ممكن حارتين، بس عمر ما صفين ورا بعض يبقوا حارتين.
      - الحارة الفاضية دايماً جنب (أو نفس) الحارة الفاضية اللي قبلها، فتلحق تعدّي."""
    rng = random.Random(seed)
    cfg = C.LEVELS[level]
    obstacles, pickups = [], []
    d = float(C.FIRST_OBSTACLE)
    prev_free, prev_double = 1, False
    while d < C.TRACK_LENGTH - 600:
        # الحارة اللي هتفضل فاضية أكيد: نفس القديمة أو جنبها
        free = max(0, min(C.LANES - 1, prev_free + rng.choice([-1, 0, 0, 1])))
        others = [ln for ln in range(C.LANES) if ln != free]
        double = cfg["block2"] and not prev_double and rng.random() < 0.35
        blocked = others if double else [rng.choice(others)]
        for ln in blocked:
            kind = rng.choices(["cone", "barrel", "block", "oil"], weights=[3, 3, 2.2, 0.6])[0]
            w, h = OBSTACLE_SIZES[kind]
            x = lane_center(ln) + rng.uniform(-12, 12)
            obstacles.append(Obstacle(kind, x, d + rng.uniform(-25, 25), w, h))
        empty = [ln for ln in range(C.LANES) if ln not in blocked]
        if rng.random() < cfg["pickup_chance"]:
            pickups.append(powerups.make(rng, lane_center(rng.choice(empty)), d + rng.uniform(-40, 40)))
        prev_free, prev_double = free, double
        d += rng.uniform(*cfg["obstacle_gap"])
    obstacles.sort(key=lambda o: o.d)
    pickups.sort(key=lambda p: p.d)
    return obstacles, pickups


def new_game(mode, level, p1_name="PLAYER 1", p2_name="PLAYER 2", seed=None):
    seed = seed if seed is not None else random.randrange(1 << 30)
    obstacles, pickups = _build_track(level, seed)
    p1 = Car("p1", p1_name, C.P1_COLOR)
    if mode == "CPU":
        p2 = Car("p2", "CPU", C.RIVAL_COLOR, is_cpu=True)
    else:
        p2 = Car("p2", p2_name, C.P2_COLOR)
    lanes = [Lane(p1, copy.deepcopy(obstacles), copy.deepcopy(pickups)),
             Lane(p2, copy.deepcopy(obstacles), copy.deepcopy(pickups))]
    st = GameState(mode, level, lanes, seed=seed)
    st.events.append(("count", 3))
    return st


def progress(car):
    return min(1.0, car.distance / C.TRACK_LENGTH)
