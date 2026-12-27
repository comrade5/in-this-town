import math
import mathutils
import base
import people
import place
import weather


def _blink_pulse(t, t0, dur=0.14):
    d = abs(t - t0) / (dur * 0.5)
    if d >= 1.0:
        return 0.0
    v = 1.0 - d
    return v * v * (3.0 - 2.0 * v)


def _slide(t, t0, x0, x1, dur=0.25, settle=0.18):
    """Quick 0.25 s hop-shuffle from x0 to x1, followed by a short settle.

    Returns (x, hop_height, tilt_toward_far_end).  The far end is -X, so the
    tilt is negative (roll about Y) while the slide is in progress.
    """
    p = (t - t0) / dur
    if p <= 0.0:
        return x0, 0.0, 0.0

    if p >= 1.0:
        x = x1
        hop = 0.0
        tilt = 0.0
        ts = t - (t0 + dur)
        if ts < settle:
            q = ts / settle
            s = math.sin(math.pi * q)
            hop = 0.010 * s
            tilt = -0.030 * s
        return x, hop, tilt

    e = p * p * (3.0 - 2.0 * p)
    x = x0 + (x1 - x0) * e
    s = math.sin(math.pi * p)
    hop = 0.062 * s
    tilt = -0.115 * s
    return x, hop, tilt


def build(ctx):
    town = place.build_place()
    town.set_only('square')
    town.set_dry(0.0)
    town.set_flowers_sway(0.0)

    cast = people.build_people()
    rosie = cast['nell']
    stout = cast['stout']
    gent = cast['gent']

    for key, person in cast.items():
        if person is rosie or person is stout or person is gent:
            base.show(person.root, True)
        else:
            base.show(person.root, False)

    # Seat depth offsets.  Gent sits slightly nearer the camera (negative Y),
    # stout slightly further back.  This keeps stout's near arm behind gent
    # instead of in front of him while both are close together on the bench.
    y_r = -0.02
    y_s = 0.02
    y_g = -0.10

    # Actual seated crown heights, used to build the camera boxes.
    tops = {}
    for tag, person in (('rosie', rosie), ('stout', stout), ('gent', gent)):
        person.reset()
        person.sit(0.0, -0.02, 0.52, 0.0)
        tops[tag] = person.top()

    c_rosie = weather.Cloud('S3_Cloud_Rosie', 'rain', size=1.0)
    c_stout = weather.Cloud('S3_Cloud_Stout', 'white', size=1.0)
    c_gent = weather.Cloud('S3_Cloud_Gent', 'white', size=1.0)

    rain = weather.Rain('S3_Rain', width=1.20, depth=1.55)
    puddle = weather.Puddle('S3_Puddle', radius=0.58)
    puddle.place(0.90, -0.82, 0.062, 1.0)

    splash_mat = base.mat(
        'S3_SplashWater', '#d8f0ff', rough=0.12, coat=0.85,
        emission='#bfe5ff', strength=0.55
    )
    splash_root = base.empty('S3_SplashRoot', (0.56, -1.18, 0.062))
    splash_parts = []
    for i in range(5):
        ang = 2.0 * math.pi * i / 5.0 + 0.25
        rad = 0.022 + 0.008 * (i % 2)
        drop = base.ball(
            'S3_SplashDrop%d' % i, 0.020, (0.0, 0.0, 0.0),
            splash_mat, parent=splash_root, scale=(1.0, 1.0, 1.0), detail=2
        )
        splash_parts.append((drop, ang, rad, 0.85 + 0.16 * (i % 3)))
    base.show(splash_root, False)

    base.set_look('grey')

    # ----- camera fit boxes -----
    pts = []

    def add_person_box(x, y, half_w):
        for sx in (-half_w, half_w):
            for sy in (-0.24, 0.22):
                for z in (0.0, 1.95):
                    pts.append(mathutils.Vector((x + sx, y + sy, z)))

    def add_cloud_box(x, y, top):
        z0 = top.z + 0.45
        z1 = top.z + 1.08
        for sx in (-0.50, 0.50):
            for sy in (-0.30, 0.30):
                pts.append(mathutils.Vector((x + sx, y + sy, z0)))
                pts.append(mathutils.Vector((x + sx, y + sy, z1)))

    # Rosie is fixed.  Stout and gent are included at every rest position.
    add_person_box(1.30, y_r, 0.49)
    add_cloud_box(1.30, y_r, tops['rosie'])

    for x_s in (0.10, -0.45, -0.92):
        add_person_box(x_s, y_s, 0.57)
    add_cloud_box(0.10, y_s, tops['stout'])
    add_cloud_box(-0.92, y_s, tops['stout'])

    for x_g in (-0.62, -1.05, -1.55):
        add_person_box(x_g, y_g, 0.48)
    add_cloud_box(-1.55, y_g, tops['gent'])

    # Full bench.
    for bx in (-1.80, 1.80):
        for by in (-0.30, 0.36):
            pts.append(mathutils.Vector((bx, by, 0.0)))
            pts.append(mathutils.Vector((bx, by, 1.30)))

    # Puddle and the splash cue.
    for px, py in ((0.32, -0.82), (1.48, -0.82), (0.90, -1.40), (0.90, -0.24)):
        pts.append(mathutils.Vector((px, py, 0.06)))
    pts.append(mathutils.Vector((0.56, -1.18, 0.06)))
    pts.append(mathutils.Vector((0.56, -1.18, 0.30)))

    shot_base = {
        'fov': 31.0,
        'down': 8.5,
        'aspect': 9.0 / 16.0,
        'safe': {'l': 0.015, 'r': 0.015, 't': 0.015, 'b': 0.18}
    }
    fit_a = base.fit_camera(pts, shot_base, yaw=5.0)

    # Stronger end push: same orientation, dolly in 0.56 units (original 0.42).
    fit_b = base.Fit()
    cam_fwd = fit_a.quat @ mathutils.Vector((0.0, 0.0, -1.0))
    fit_b.loc = fit_a.loc + cam_fwd * 0.56
    fit_b.quat = fit_a.quat.copy()
    fit_b.fov = fit_a.fov

    base.set_camera(ctx.cam, fit_a)
    base.focus(ctx.cam, (0.65, -0.22, 1.12), 5.6)

    def update(t):
        rosie.reset()
        stout.reset()
        gent.reset()

        # Two quick 0.25 s hop-shuffles with settle.  Gent shifts first by a
        # few frames so he opens room before stout follows him leftward.
        x_s1, hop_s1, tilt_s1 = _slide(t, 2.04, 0.10, -0.45)
        x_s2, hop_s2, tilt_s2 = _slide(t, 2.54, -0.45, -0.92)
        x_s = x_s2
        hop_s = hop_s1 + hop_s2
        tilt_s = tilt_s1 + tilt_s2

        x_g1, hop_g1, tilt_g1 = _slide(t, 2.00, -0.62, -1.05)
        x_g2, hop_g2, tilt_g2 = _slide(t, 2.52, -1.05, -1.55)
        x_g = x_g2
        hop_g = hop_g1 + hop_g2
        tilt_g = tilt_g1 + tilt_g2

        x_r = 1.30

        # Body facings.  Both men turn slightly away toward the far (left) end
        # by the finish.  Gent's negative yaw also brings his near shoulder
        # forward of stout's near arm, helping keep stout's arm behind him.
        turn_s = base.ease(t, 2.28, 2.40) * (1.0 - base.ease(t, 2.50, 2.64))
        w_away_s = base.ease(t, 2.56, 3.02)
        yaw_s = -0.06 + 0.035 * turn_s - 0.06 * w_away_s
        yaw_g = -0.10 - 0.055 * base.ease(t, 2.55, 3.02)
        yaw_r = base.lerp(-0.16, 0.0, base.ease(t, 2.62, 3.02))

        rosie.sit(x_r, y_r, 0.52, yaw_r)
        stout.sit(x_s, y_s, 0.52 + hop_s, yaw_s)
        gent.sit(x_g, y_g, 0.52 + hop_g, yaw_g)

        # Breathing, leaning and sliding weight.
        breath_r = 0.009 * math.sin(t * 1.65 + 0.4)
        breath_s = 0.012 * math.sin(t * 1.45 + 1.2)
        breath_g = 0.010 * math.sin(t * 1.35 + 2.4)

        lean_f_r = 0.06 + breath_r + 0.015 * base.ease(t, 2.85, 3.15)
        rosie.lean(forward=lean_f_r, side=0.0, twist=0.0)

        stout.lean(
            forward=0.06 + breath_s - 0.010 * turn_s,
            side=tilt_s,
            twist=0.035 * turn_s - 0.020 * w_away_s
        )

        gent.lean(
            forward=0.06 + breath_g,
            side=tilt_g,
            twist=-0.010 * w_away_s
        )

        # Both hands rest on their owner's own thighs.  Each wrist target sits
        # just in front of the chest and barely inboard of the shoulder, at
        # arm's reach, so the upper arm hangs down beside the body (about 2
        # degrees of spread, 30 degrees of forward swing in chest space, ~26
        # degrees in world) with the elbow low; the elbow hint points down and
        # outward so the forearm folds forward and inward over the thigh
        # instead of flaring the upper arm sideways or up.
        rosie.hand_on_body('L', 0.267, 1.036, 0.220,
                           pole=(0.90, -0.40, -0.10))
        rosie.hand_on_body('R', -0.267, 1.036, 0.220,
                           pole=(-0.90, -0.40, -0.10))

        stout.hand_on_body('L', 0.337, 1.036, 0.220,
                           pole=(0.90, -0.40, -0.10))
        stout.hand_on_body('R', -0.337, 1.036, 0.220,
                           pole=(-0.90, -0.40, -0.10))

        gent.hand_on_body('L', 0.257, 1.036, 0.220,
                          pole=(0.90, -0.40, -0.10))
        gent.hand_on_body('R', -0.257, 1.036, 0.220,
                          pole=(-0.90, -0.40, -0.10))

        # Gaze.
        w_turn_r = base.ease(t, 2.72, 3.05)
        w_drop_r = base.ease(t, 2.78, 3.12)
        ang_r = base.lerp(-0.55, 0.0, w_turn_r)
        z_r = base.lerp(1.50, 1.34, w_drop_r)
        dist_r = base.lerp(2.0, 1.55, w_turn_r)
        rosie.look((
            x_r + math.sin(ang_r) * dist_r,
            y_r - math.cos(ang_r) * dist_r,
            z_r
        ), 1.0)

        w_in_s = base.ease(t, 2.28, 2.40) * (1.0 - base.ease(t, 2.50, 2.66))
        w_away_s_gaze = base.ease(t, 2.56, 2.90)
        ang_s = base.lerp(-0.23, 0.72, w_in_s)
        z_s = base.lerp(1.28, 0.15, w_in_s)
        ang_s = base.lerp(ang_s, -0.36, w_away_s_gaze)
        z_s = base.lerp(z_s, 1.08, w_away_s_gaze)
        stout.look((
            x_s + math.sin(ang_s) * 2.0,
            y_s - math.cos(ang_s) * 2.0,
            z_s
        ), 1.0)

        w_away_g = base.ease(t, 2.62, 3.05)
        ang_g = base.lerp(-0.14, -0.38, w_away_g)
        z_g = base.lerp(1.32, 1.08, w_away_g)
        gent.look((
            x_g + math.sin(ang_g) * 2.0,
            y_g - math.cos(ang_g) * 2.0,
            z_g
        ), 1.0)

        # Expressions and staggered blinks.  Rosie's late blink is moved out of
        # the final hold so her sad face is readable at the very end.
        blink_r = max(_blink_pulse(t, 1.20), _blink_pulse(t, 3.18))
        blink_s = max(_blink_pulse(t, 0.80), _blink_pulse(t, 3.45))
        blink_g = max(_blink_pulse(t, 1.70), _blink_pulse(t, 3.72))

        if t < 2.58:
            expr_r = 'smile'
        elif t < 2.90:
            expr_r = 'neutral'
        else:
            expr_r = 'sad'

        if 2.30 <= t < 2.50:
            expr_s = 'wow'
        elif t >= 2.56:
            expr_s = 'shy'
        else:
            expr_s = 'neutral'

        expr_g = 'shy' if t >= 2.66 else 'neutral'

        rosie.face(expr_r, blink_r)
        stout.face(expr_s, blink_s)
        gent.face(expr_g, blink_g)

        # Clouds follow their own person's crown.
        tr = rosie.top()
        ts = stout.top()
        tg = gent.top()
        c_rosie.update(t, tr, 1.0, 1.0)
        c_stout.update(t, ts, 1.0, 1.0)
        c_gent.update(t, tg, 1.0, 1.0)

        # Rain falls from Rosie's cloud; the puddle catches it.
        rain.update(
            t, (1.15, -0.42), tr.z + 0.40, 0.05, 1.0,
            width=1.20, depth=1.55
        )
        puddle.update(t)

        # Splash cue around 2.4-2.5: five tiny round drops of radius 0.02.
        u_splash = (t - 2.30) / 0.30
        active = u_splash > 0.0 and u_splash < 1.0
        base.show(splash_root, active)
        if active:
            env = math.sin(math.pi * u_splash)
            for drop, ang, rad0, sp in splash_parts:
                rad = rad0 + 0.14 * u_splash
                h = 0.020 + 0.16 * env * sp
                drop.location = (
                    math.cos(ang) * rad,
                    math.sin(ang) * rad,
                    h
                )
                sc = 0.60 + 0.40 * env
                drop.scale = (sc, sc, sc)

        town.set_flowers_sway(t)

        # Last-second push in on Rosie and the empty middle.
        push = base.ease(t, 2.86, 3.90)
        base.set_camera(ctx.cam, fit_a, fit_b, push)
        base.focus(ctx.cam, (0.65, -0.22, 1.12), 5.6)

    return update