import math
import mathutils
import base
import people
import place
import weather

KEYS = ('gent', 'tall', 'nell', 'pip', 'baker', 'stout')

# Four seated on the bench, two standing and leaning in behind it.
SEAT = {
    'tall': -0.95,
    'nell': -0.32,
    'pip': 0.30,
    'baker': 0.92,
}

# x, y, root z, lean forward.  The small root lift keeps both standing
# faces cleanly above the seated heads in the gaps.
STAND = {
    'gent': (-0.642, 0.62, 0.28, 0.45),
    'stout': (0.54, 0.62, 0.18, 0.40),
}

PHASE = {
    'gent': 0.25,
    'tall': 1.30,
    'nell': 2.05,
    'pip': 0.75,
    'baker': 2.75,
    'stout': 1.75,
}

BLINKS = {
    'gent': (1.10, 3.80, 5.90),
    'tall': (1.70, 4.20, 6.05),
    'nell': (0.75, 3.60, 5.80),
    'pip': (0.95, 3.20, 5.35),
    'baker': (1.40, 3.60, 5.75),
    'stout': (0.65, 2.55, 4.85),
}

FRONT_TARGET = {
    'gent': (-0.64, -8.0, 1.62),
    'tall': (-0.95, -8.0, 1.62),
    'nell': (-0.32, -8.0, 1.50),
    'pip': (0.30, -8.0, 1.36),
    'baker': (0.92, -8.0, 1.52),
    'stout': (0.54, -8.0, 1.58),
}

ALT_TARGET = {
    'nell': (0.55, -1.80, 1.30),
    'pip': (-0.58, -1.80, 1.34),
}

SEAT_LEAN = {
    'tall': 0.56,
    'nell': 0.56,
    'pip': 0.50,
    'baker': 0.56,
}

S_START = {
    'fov': 30.0,
    'down': 2.0,
    'safe': {'l': 0.08, 'r': 0.02, 't': 0.07, 'b': 0.09},
}

# Width is set by the +/-1.45 group points with 7.5% side margins, so a
# 2.9-wide group fills 85% of the picture width.  The 12-degree downward
# axis keeps the sky strip at roughly 11-12% of the frame height.
S_END = {
    'fov': 32.0,
    'down': 12.0,
    'safe': {'l': 0.075, 'r': 0.075, 't': 0.06, 'b': 0.065},
}


def _mix3(a, b, w):
    return (
        a[0] + (b[0] - a[0]) * w,
        a[1] + (b[1] - a[1]) * w,
        a[2] + (b[2] - a[2]) * w,
    )


def _box_pts(x0, x1, y0, y1, z0, z1):
    out = []
    for x in (x0, x1):
        for y in (y0, y1):
            for z in (z0, z1):
                out.append((x, y, z))
    return out


def _blink(t, times):
    v = 0.0
    for bt in times:
        w = (t - bt) / 0.16
        if w > 0.0 and w < 1.0:
            b = math.sin(math.pi * w)
            if b > v:
                v = b
    return v


def _pot_arc(x):
    u = x / 1.25
    if u > 1.0:
        u = 1.0
    elif u < -1.0:
        u = -1.0
    return -0.64 - 0.24 * (1.0 - u * u)


def build(ctx):
    cam = ctx.cam

    plc = place.build_place()
    plc.set_only('square')
    base.set_look('golden')

    ppl = people.build_people()

    # One big puffy rain cloud plus a smaller cloud on each side.  Scales
    # are applied uniformly after Cloud.update() so the mass stays round.
    cloud_specs = (
        ('RosieCloud', 0.00, 0.10, 1.70),
        ('RosieCloudL', -1.12, 0.12, 1.20),
        ('RosieCloudR', 1.12, 0.10, 1.20),
    )
    clouds = []
    for nm, ox, oy, sc in cloud_specs:
        c = weather.Cloud(nm, kind='rain', size=1.0)
        clouds.append((c, ox, oy, sc))

    rain = weather.Rain('BenchRain', width=3.65, depth=1.20)

    # Small reflective puddles in the gaps between the pots.
    pud_x = (-0.94, -0.465, 0.005, 0.475, 0.945)
    pud_r = (0.13, 0.16, 0.18, 0.16, 0.13)
    puds = []
    for i in range(5):
        px = pud_x[i]
        py = _pot_arc(px) - 0.13
        rad = pud_r[i]
        pd = weather.Puddle('Puddle' + chr(65 + i), radius=rad)
        pd.place(px, py, 0.060, 1.0)
        puds.append((pd, px, py))

    # Six ground pots in a shallow arc, scaled 1.25.  No pot is on a lap.
    pot_slots = (-1.18, -0.70, -0.23, 0.24, 0.71, 1.18)
    pot_info = (
        ('gent', '#2F6BFF', 3.1),
        ('tall', '#8C3DFF', 3.3),
        ('nell', '#FFD000', 3.5),
        ('pip', '#FF6A00', 3.7),
        ('baker', '#FF2E86', 3.9),
        ('stout', '#1FC55A', 4.1),
    )
    pots = []
    for i in range(6):
        nm, col, tb = pot_info[i]
        px = pot_slots[i]
        py = _pot_arc(px)
        po = weather.Pot('Pot_' + nm, color=col)
        po.obj.location = (px, py, 0.060)
        po.obj.scale = (1.25, 1.25, 1.25)
        po.set_bloom(0.0)
        base.show(po.obj, True)
        pots.append((po, tb))

    # Opening close on Rosie and pip, with tall just entering at frame left.
    start_pts = []
    start_pts += _box_pts(-1.22, 0.55, -0.35, 0.35, 2.30, 3.00)
    start_pts += _box_pts(-0.77, 0.14, -0.42, 0.20, 0.45, 1.90)
    start_pts += _box_pts(-0.01, 0.58, -0.40, 0.16, 0.45, 1.68)
    start_pts += _box_pts(-1.23, -0.68, -0.18, 0.18, 1.22, 1.99)

    # End framing is driven by the compact 2.9-wide group, not by sky or
    # distant set points.  The cloud top is included only vertically.
    end_pts = []
    end_boxes = (
        (-0.95, 0.50, -0.36, 0.28, 1.96),   # tall
        (-0.32, 0.47, -0.38, 0.26, 1.84),   # Rosie / nell
        (0.30, 0.44, -0.34, 0.24, 1.66),    # pip
        (0.92, 0.53, -0.36, 0.28, 1.98),    # baker
        (-0.642, 0.46, 0.30, 0.96, 2.31),   # gent, standing behind
        (0.54, 0.50, 0.30, 0.96, 2.04),     # stout, standing behind
    )
    for sx, hw, y0, y1, z1 in end_boxes:
        end_pts += _box_pts(sx - hw, sx + hw, y0, y1, 0.05, z1)
    end_pts.append((0.00, 0.12, 3.33))
    end_pts.append((-1.34, -0.67, 0.02))
    end_pts.append((1.34, -0.67, 0.02))
    end_pts.append((-1.25, -1.00, 0.02))
    end_pts.append((1.25, -1.00, 0.02))
    end_pts.append((0.00, -1.03, 0.02))

    fit_start = base.fit_camera(start_pts, S_START)
    fit_end = base.fit_camera(end_pts, S_END)

    hold_point = (-0.02, 0.08, 1.45)

    def update(t):
        for k in KEYS:
            ppl[k].reset()

        # Pull-back is complete by t = 2.8; only a whisper of drift follows.
        ecam = base.ease(t, 0.30, 2.80)
        wlin = (t - 0.30) / 2.50
        if wlin < 0.0:
            wlin = 0.0
        elif wlin > 1.0:
            wlin = 1.0

        base.set_camera(cam, fit_start, fit_end, wlin)

        if t > 2.80:
            drift = (t - 2.80) / 3.533
            if drift > 1.0:
                drift = 1.0
            q = cam.rotation_quaternion.copy()
            fwdv = q @ mathutils.Vector((0.0, 0.0, -1.0))
            loc = cam.location.copy()
            loc += fwdv * (0.052 * drift)
            loc += mathutils.Vector((0.022 * drift, 0.0, 0.008 * drift))
            cam.location = loc

        base.focus(cam, hold_point, 5.2 + 1.8 * ecam)

        # The square revives as the rain falls.
        plc.set_dry(0.8 * (1.0 - base.ease(t, 0.0, 3.0)))
        plc.set_flowers_sway(t)

        # Pip and Rosie show joy from 3.2; everyone else keeps a closed smile.
        wp = base.ease(t, 4.25, 4.55)
        wr = base.ease(t, 4.05, 4.35) * (1.0 - base.ease(t, 5.05, 5.40))

        for k in KEYS:
            p = ppl[k]
            sway = 0.006 * math.sin(t * 0.85 + PHASE[k] * 1.3)
            twist = 0.008 * math.sin(t * 0.60 + PHASE[k])

            lean_fwd = 0.0

            if k in SEAT:
                # Seated neighbours.
                p.sit(SEAT[k], 0.0, seat_z=0.52, yaw=0.0)

                lean_fwd = SEAT_LEAN[k] + 0.016 * math.sin(t * 1.25 + PHASE[k])
                p.lean(forward=lean_fwd, side=sway, twist=twist)

                # Hands rest as far forward/down on their own knees as the
                # toy proportions allow.  Pip and Rosie meet hands instead.
                knee_l = base.world_matrix(p.joints['Knee_L']).translation.copy()
                knee_r = base.world_matrix(p.joints['Knee_R']).translation.copy()
                tgt_l = knee_l + mathutils.Vector((0.0, -0.025, 0.045))
                tgt_r = knee_r + mathutils.Vector((0.0, -0.025, 0.045))

                if k == 'pip':
                    p.hand('L', tgt_l, pole=mathutils.Vector((0.60, 0.52, -0.18)))
                    p.hand(
                        'R',
                        mathutils.Vector((-0.005, -0.230, 0.70)),
                        pole=mathutils.Vector((-0.60, 0.52, -0.18)),
                    )
                elif k == 'nell':
                    p.hand(
                        'L',
                        mathutils.Vector((-0.020, -0.215, 0.73)),
                        pole=mathutils.Vector((0.60, 0.52, -0.18)),
                    )
                    p.hand('R', tgt_r, pole=mathutils.Vector((-0.60, 0.52, -0.18)))
                else:
                    p.hand('L', tgt_l, pole=mathutils.Vector((0.60, 0.52, -0.18)))
                    p.hand('R', tgt_r, pole=mathutils.Vector((-0.60, 0.52, -0.18)))

            else:
                # Standing neighbours leaning in behind the bench.
                sx, sy, sz, base_lean = STAND[k]
                p.place(sx, sy, yaw=0.0, z=sz)
                lean_fwd = base_lean + 0.012 * math.sin(t * 1.20 + PHASE[k])
                p.lean(forward=lean_fwd, side=sway, twist=twist)

                spread = 0.31 if k == 'gent' else 0.36
                p.hand(
                    'L',
                    mathutils.Vector((sx + spread, 0.33, 1.36)),
                    pole=mathutils.Vector((0.70, 0.56, -0.10)),
                )
                p.hand(
                    'R',
                    mathutils.Vector((sx - spread, 0.33, 1.36)),
                    pole=mathutils.Vector((-0.70, 0.56, -0.10)),
                )

            # Looking.  Only pip and Rosie exchange a glance.
            if k == 'nell':
                tgt = _mix3(FRONT_TARGET[k], ALT_TARGET[k], wr)
            elif k == 'pip':
                tgt = _mix3(FRONT_TARGET[k], ALT_TARGET[k], wp)
            else:
                tgt = FRONT_TARGET[k]

            p.look(tgt, 1.0)

            # Counter the forward hunch a little more so faces stay open
            # and readable under the higher end camera.
            extra = lean_fwd - 0.42
            if extra > 0.0:
                qb = p.q['Head'].copy()
                qup = mathutils.Quaternion((1.0, 0.0, 0.0), -0.85 * extra)
                p._setq('Head', qup @ qb)

            if k == 'pip':
                qb = p.q['Head'].copy()
                qr = mathutils.Quaternion((0.0, 1.0, 0.0), -0.32 * wp)
                p._setq('Head', qr @ qb)

            if k == 'nell' or k == 'pip':
                expr = 'joy' if t >= 3.2 else 'smile'
            else:
                expr = 'smile'
            p.face(expr, _blink(t, BLINKS[k]))

        # Three overlapping rain clouds form one wide pancake over all six.
        cloud_z = 2.00
        for c, ox, oy, sc in clouds:
            c.update(t, (ox, oy, cloud_z), bob=1.0, grow=1.0)
            c.obj.scale = (sc, sc, sc)

        rw = 2.10 + 1.55 * ecam
        rd = 1.05 + 0.15 * ecam
        rain.update(
            t, (0.0, 0.10), 2.44,
            ground_z=0.055, amount=1.0,
            width=rw, depth=rd
        )

        vp = 0.78 + 0.22 * ecam
        for pd, px, py in puds:
            pd.place(px, py, 0.060, vp)
            pd.update(t)

        for po, tb in pots:
            po.set_bloom(base.pop(t, tb, 0.45))
            po.update(t)

    return update