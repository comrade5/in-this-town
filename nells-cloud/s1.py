import math
import mathutils
import base
import people
import place
import weather


def build(ctx):
    dur = float(ctx.seconds)
    if dur <= 0.0:
        dur = 3.2

    # ---------- place and look ----------
    sq = place.build_place()
    sq.set_only('square')
    sq.set_dry(0.0)
    sq.set_flowers_sway(0.0)
    base.show(sq.bench, False)

    base.set_look('day')

    # ---------- cast ----------
    cast = people.build_people()
    used = ('gent', 'tall', 'baker', 'pip')
    for k in cast:
        base.show(cast[k].root, k in used)

    # ---------- clouds ----------
    # Slightly smaller than before so the four clouds stay separate in frame.
    cloud_sizes = {
        'gent': 0.66,
        'tall': 0.66,
        'baker': 0.62,
        'pip': 0.54,
    }
    clouds = {
        'gent': weather.Cloud('s1_cloud_gent', 'white', cloud_sizes['gent']),
        'tall': weather.Cloud('s1_cloud_tall', 'white', cloud_sizes['tall']),
        'baker': weather.Cloud('s1_cloud_baker', 'white', cloud_sizes['baker']),
        'pip': weather.Cloud('s1_cloud_pip', 'white', cloud_sizes['pip']),
    }

    # ---------- routes ----------
    # Two depths: back row y=-0.60 -> -1.15, front row y=-2.20 -> -2.75.
    # Every route is 0.585 long.  dx=+/-0.20, dy=-0.55 gives a 20 degree
    # body turn from the camera, well under the 35 degree limit.
    # gent/baker move right (+x); tall/pip move left (-x).
    # Nobody enters the bench box (y -0.3..0.35, x -1.8..1.8).
    routes = {
        'gent': (-1.45, -0.60, -1.25, -1.15),
        'tall': (1.45, -0.60, 1.25, -1.15),
        'baker': (-0.55, -2.20, -0.35, -2.75),
        'pip': (0.55, -2.20, 0.35, -2.75),
    }
    speeds = {}
    for k in used:
        r = routes[k]
        length = math.hypot(r[2] - r[0], r[3] - r[1])
        speeds[k] = length / dur

    lag = 0.10

    def pos_on(key, tt):
        sx, sy, ex, ey = routes[key]
        length = math.hypot(ex - sx, ey - sy)
        if length < 0.0001:
            return sx, sy
        adv = speeds[key] * max(0.0, float(tt))
        if adv > length:
            adv = length
        w = adv / length
        return sx + (ex - sx) * w, sy + (ey - sy) * w

    def crown_top(p):
        m = base.world_matrix(p.joints['Head'])
        return m.translation.z + p.crown_z * p.hs * p.scale

    tops = {}
    for k in used:
        p = cast[k]
        p.reset()
        p.place(0.0, 0.0, 0.0)
        tops[k] = crown_top(p)

    # ---------- custom slow walk with small visible steps ----------
    def foot_cycle(adv, step, off):
        cyc = 2.0 * step
        f = (adv / cyc + off) % 1.0
        if f < 0.5:
            return step * 0.5 - f * cyc, 0.0, 0.0
        u = (f - 0.5) * 2.0
        e = u * u * (3.0 - 2.0 * u)
        rel = step * 0.5 * (2.0 * e - 1.0)
        sn = math.sin(math.pi * u)
        return rel, 0.38 * step * sn, 0.32 * sn

    def walk_along(p, x0, y0, x1, y1, t):
        dx = x1 - x0
        dy = y1 - y0
        L = math.hypot(dx, dy)
        if L < 0.0001:
            p.place(x0, y0, 0.0)
            return

        dvx = dx / L
        dvy = dy / L
        yaw = math.atan2(dvx, -dvy)

        u = t / dur
        if u < 0.0:
            u = 0.0
        elif u > 1.0:
            u = 1.0
        adv = L * u

        cx = x0 + dvx * adv
        cy = y0 + dvy * adv
        p.place(cx, cy, yaw)

        s = p.scale
        step = 0.17 * s
        cyc = 2.0 * step
        f = adv / cyc

        bob_z = -0.014 * s * math.cos(4.0 * math.pi * f)
        p.joints['Body'].location = (0.0, 0.0, people.HIP_Z + bob_z)

        leftv = p.root_q @ mathutils.Vector((1.0, 0.0, 0.0))
        for sd, sx, off in (('L', 1.0, 0.0), ('R', -1.0, 0.5)):
            rel, lift, pitch = foot_cycle(adv, step, off)
            px = x0 + dvx * (adv + rel) + leftv.x * (sx * 0.13 * s)
            py = y0 + dvy * (adv + rel) + leftv.y * (sx * 0.13 * s)
            p.foot(sd, (px, py, lift), yaw, pitch)

        swing = 0.045 * math.cos(2.0 * math.pi * f)
        for sd, sx in (('L', 1.0), ('R', -1.0)):
            amp = swing if sd == 'R' else -swing
            hx = sx * (p.sh_w + 0.07)
            p.hand_on_body(sd, hx, 0.93, 0.04 + amp)

        p.lean(forward=0.045, side=0.0,
               twist=0.07 * math.sin(2.0 * math.pi * f))

    # ---------- camera fits ----------
    def fit_points(tt, raised):
        pts = []
        for k in used:
            px, py = pos_on(k, tt)
            H = 2.0 * cast[k].scale
            arm_mode = 'down'
            if raised and k in ('gent', 'pip'):
                arm_mode = 'raised'
            pts.extend(base.person_box(px, py, H=H, arms=arm_mode,
                                       frm=0.0, to=1.06))

            cx, cy = pos_on(k, tt - lag)
            size = cloud_sizes[k]
            ccz = tops[k] + 0.45
            hx = 0.475 * size + 0.06
            hy = 0.31 * size + 0.06
            z0 = ccz - 0.05
            z1 = ccz + 0.52 * size + 0.06
            for ox in (-hx, hx):
                for oy in (-hy, hy):
                    pts.append(mathutils.Vector((cx + ox, cy + oy, z0)))
                    pts.append(mathutils.Vector((cx + ox, cy + oy, z1)))

            if raised and k == 'gent':
                pts.append(mathutils.Vector((px - 0.58, py, 1.65)))
            if raised and k == 'pip':
                pts.append(mathutils.Vector(
                    (px + 0.48 * cast[k].scale, py, 1.35)))
        return pts

    shot_a = dict(base.SHOTS['wide'])
    shot_a['safe'] = {'l': 0.035, 'r': 0.035, 't': 0.06, 'b': 0.10}
    shot_a['share'] = 0.306

    shot_b = dict(shot_a)
    shot_b['safe'] = dict(shot_a['safe'])
    shot_b['share'] = 0.325

    fit_a = base.fit_camera(fit_points(0.0, False), shot_a, yaw=0.0)
    fit_b = base.fit_camera(fit_points(dur, True), shot_b, yaw=0.0)
    ctx.cam.data.dof.use_dof = False

    # ---------- small acting helpers ----------
    def blink_pulse(t, center):
        d = abs(t - center)
        if d >= 0.075:
            return 0.0
        w = 1.0 - d / 0.075
        return w * w * (3.0 - 2.0 * w)

    def nod_pulse(t):
        a = 0.0
        if 1.42 <= t <= 1.86:
            u = (t - 1.42) / 0.44
            a = 0.20 * math.sin(math.pi * u)
        if 1.90 <= t <= 2.12:
            u = (t - 1.90) / 0.22
            a += 0.08 * math.sin(math.pi * u)
        return a

    def set_head(p, yaw=0.0, pitch=0.0):
        p.joints['Head'].rotation_quaternion = (
            mathutils.Quaternion((0.0, 0.0, 1.0), yaw) @
            mathutils.Quaternion((1.0, 0.0, 0.0), pitch)
        )

    # Screen-x separation check (tan units, start/end):
    # gent  -0.119 -> -0.109 ; baker -0.052 -> -0.035
    # pip   +0.052 -> +0.035 ; tall  +0.119 -> +0.109
    # Cloud half-widths incl. sway are <= 0.031, so every adjacent
    # head/cloud pair keeps clear horizontal space all shot.

    def update(t):
        for k in used:
            cast[k].reset()

        sq.set_flowers_sway(t)

        # ---------- slow camera push in ----------
        u = t / dur
        if u < 0.0:
            u = 0.0
        elif u > 1.0:
            u = 1.0
        base.set_camera(ctx.cam, fit_a, fit_b, u)

        # ---------- Gent: back left, walks right, lifts right hand to greet ----------
        p = cast['gent']
        r = routes['gent']
        walk_along(p, r[0], r[1], r[2], r[3], t)
        p.face('smile', blink_pulse(t, 0.38))
        set_head(p, -0.12, 0.0)

        rw = base.pop(t, 0.90, 0.42)
        wave_env = base.ease(t, 1.15, 1.32) * (1.0 - base.ease(t, 1.85, 2.15))
        wave_ph = (t - 1.25) * 2.0 * math.pi * 1.5
        wave_x = -0.035 * math.sin(wave_ph) * wave_env
        wave_y = 0.020 * math.cos(wave_ph) * wave_env
        hx = base.lerp(-0.445, -0.48, rw) + wave_x
        hy = base.lerp(0.93, 1.62, rw) + wave_y
        hz = base.lerp(0.04, 0.10, rw)
        p.hand_on_body('R', hx, hy, hz)

        # ---------- Tall: back right, walks left, nods back ----------
        p = cast['tall']
        r = routes['tall']
        walk_along(p, r[0], r[1], r[2], r[3], t)
        p.face('smile', blink_pulse(t, 0.72))
        set_head(p, 0.12, nod_pulse(t))

        # ---------- Baker: front centre-left, walks right ----------
        p = cast['baker']
        r = routes['baker']
        walk_along(p, r[0], r[1], r[2], r[3], t)
        p.face('smile', blink_pulse(t, 2.35))
        set_head(p, -0.10, 0.0)

        # ---------- Pip: front centre-right, walks left, looks up and pats ----------
        p = cast['pip']
        r = routes['pip']
        walk_along(p, r[0], r[1], r[2], r[3], t)
        p.face('smile', blink_pulse(t, 2.92))

        # Head pitch stays <= 15 degrees; face stays toward camera.
        set_head(p, 0.10, -0.22)

        rw = base.pop(t, 0.95, 0.45)
        pat_env = base.ease(t, 1.25, 1.45) * (1.0 - base.ease(t, 2.35, 2.75))
        pat = 0.045 * math.sin((t - 1.35) * 2.0 * math.pi * 1.4) * pat_env
        hx = base.lerp(0.40, 0.48, rw)
        hy = base.lerp(0.93, 1.78, rw) + pat
        hz = base.lerp(0.04, 0.02, rw)
        # 'L' is +X, the outer side for pip.
        p.hand_on_body('L', hx, hy, hz)

        # ---------- clouds follow slightly behind their owners ----------
        for k in used:
            p = cast[k]
            cx, cy = pos_on(k, t - lag)
            cz = crown_top(p)
            clouds[k].update(t, (cx, cy, cz), bob=0.5, grow=1.0)

    return update