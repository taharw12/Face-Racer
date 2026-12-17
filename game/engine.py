# =============================================================
#  game/engine.py  —  الفيزيا والتصادمات: update() كل فريم
#  Owner: طه محمد طه مظهر  (Part 4 — Game engine)
#  Team: Fsociety — Face Racer (Computational Perception)
#
#  العقد:  update(state, controls, dt)
#     controls = {"p1": {"steer": float, "boost": bool},
#                 "p2": {"steer": float, "boost": bool}}
#  كل الحركة بتتضرب في dt، فسرعة اللعبة ماتتغيرش لو الـ FPS نزل.
# =============================================================
import math
import random

from core import config as C
from game import powerups
from game.track import (Car, GameState, Lane, Obstacle, Particle,  # noqa: F401  (E.new_game ...)
                        lane_center, new_game, progress, road_limit)


# ------------------------------------------------------------------
def update(state, controls, dt):
    if state.phase == "countdown":
        before = math.ceil(state.countdown)
        state.countdown -= dt
        after = math.ceil(state.countdown)
        if state.countdown <= 0:
            state.phase = "race"
            state.events.append(("go", None))
        elif after != before:
            state.events.append(("count", after))
        for lane in state.lanes:
            _update_particles(lane, dt)
        return state

    state.time += dt
    base = C.LEVELS[state.level]["base_speed"]

    for i, lane in enumerate(state.lanes):
        other = state.lanes[1 - i]
        car = lane.car
        ctrl = controls.get(car.pid, {"steer": 0.0, "boost": False})
        _update_car(state, lane, other, car, ctrl, base, dt)
        _update_particles(lane, dt)
        lane.shake = max(0.0, lane.shake - dt)

    # نهاية السباق
    if state.phase == "race":
        all_done = all(l.car.finished for l in state.lanes)
        grace = state.winner_time is not None and state.time - state.winner_time > C.FINISH_GRACE
        if all_done or grace:
            state.phase = "over"
            state.events.append(("over", state.winner))
    return state


def _update_car(state, lane, other, car, ctrl, base, dt):
    # ---- timers ----
    for name in ("boost_t", "freeze_t", "invuln_t", "crash_t", "msg_t"):
        setattr(car, name, max(0.0, getattr(car, name) - dt))
    car.spin = car.spin * (1 - min(1.0, dt * 8)) if car.crash_t <= 0 else car.spin + 160 * dt

    if car.finished:
        car.speed = max(0.0, car.speed - 420 * dt)
        car.distance += car.speed * dt
        car.steer_vis *= (1 - min(1.0, dt * 8))
        return

    # ---- steering ----
    steer = max(-1.0, min(1.0, float(ctrl.get("steer", 0.0))))
    grip = 0.6 if car.crash_t > 0 else 1.0
    car.x += steer * C.STEER_SPEED * grip * dt
    car.steer_vis += (steer - car.steer_vis) * min(1.0, dt * 10)
    lim = road_limit()
    if abs(car.x) > lim:
        car.x = math.copysign(lim, car.x)
        car.speed *= C.EDGE_SLOW

    # ---- boost meter ----
    # ضحكة جديدة (من مش بيضحك لبيضحك) = دفعة صغيرة في العداد على طول
    pressed = bool(ctrl.get("boost"))
    if pressed and not car.prev_boost and car.boost_t <= 0:
        car.meter = min(1.0, car.meter + C.SMILE_PULSE)
    car.prev_boost = pressed
    if ctrl.get("boost") and car.boost_t <= 0:
        car.meter = min(1.0, car.meter + C.BOOST_FILL_RATE * dt)
        if car.meter >= 1.0:
            car.boost_t = C.BOOST_DURATION
            car.meter = 0.0
            car.toast("BOOST!")
            state.events.append(("boost", car.pid))

    # ---- speed ----
    target = base * (1 + 0.12 * min(1.0, state.time / 20))   # بتسرع شوية مع الوقت
    if car.boost_t > 0:
        target += C.BOOST_EXTRA
    if car.freeze_t > 0:
        target *= C.FREEZE_FACTOR
    if car.crash_t > 0:
        target *= 0.5
    acc = C.ACCEL * (3 if car.boost_t > 0 else 1)
    diff = target - car.speed
    car.speed += max(-acc * 2 * dt, min(acc * dt, diff))
    car.distance += car.speed * dt

    # ---- boost flame ----
    if car.boost_t > 0:
        for _ in range(3):
            lane.particles.append(Particle(car.x + random.uniform(-10, 10), car.distance - C.CAR_H / 2,
                                           random.uniform(-30, 30), -random.uniform(80, 220),
                                           0.3, 0.3, random.choice([C.NITRO_C, C.ACCENT, (80, 220, 255)]),
                                           random.uniform(4, 7)))

    # ---- collisions ----
    for ob in lane.obstacles:
        if ob.d < car.distance - 150:
            continue
        if ob.d > car.distance + 150:
            break
        if ob.hit:
            continue
        if abs(ob.d - car.distance) < (ob.h + C.CAR_H) / 2 - C.HIT_SHRINK \
                and abs(ob.x - car.x) < (ob.w + C.CAR_W) / 2 - C.HIT_SHRINK:
            _hit(state, lane, car, ob)

    powerups.check(lane, other, state.events)

    # ---- finish ----
    if car.distance >= C.TRACK_LENGTH:
        car.finished = True
        car.finish_time = state.time
        state.events.append(("finish", car.pid))
        lane.burst(car.x, car.distance, C.ACCENT, 40, 340)
        if state.winner is None:
            state.winner = car.pid
            state.winner_time = state.time
            car.toast("WINNER!", 4)


def _hit(state, lane, car, ob):
    if ob.kind == "oil":
        ob.hit = True
        if car.invuln_t > 0:
            return
        car.speed *= C.OIL_SLOW            # بيهدّي بس، من غير ما يلف العربية
        car.toast("OIL!")
        state.events.append(("oil", car.pid))
        return
    if car.invuln_t > 0:
        return
    ob.hit = True
    if car.shield:
        car.shield = False
        car.invuln_t = 0.6
        car.toast("SHIELD SAVED YOU")
        lane.burst(ob.x, ob.d, C.SHIELD_C, 22)
        state.events.append(("shield", car.pid))
        return
    car.speed *= C.CRASH_SLOW
    car.crash_t = C.CRASH_TIME
    car.invuln_t = C.CRASH_INVULN
    car.crashes += 1
    lane.shake = 0.3
    car.toast("CRASH!")
    lane.burst(ob.x, ob.d, (60, 200, 255), 26, 320)
    state.events.append(("crash", car.pid))


def _update_particles(lane, dt):
    alive = []
    for p in lane.particles:
        p.life -= dt
        if p.life > 0:
            p.x += p.vx * dt
            p.d += p.vd * dt
            alive.append(p)
    lane.particles = alive[-400:]
