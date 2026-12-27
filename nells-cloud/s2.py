import math
import mathutils
import base
import people
import place
import weather

TWO_PI = 2.0 * math.pi
X = 4.34
Y = 1.20
GROUND = 0.064


def build(ctx):
    cam = ctx.cam
    dur = ctx.seconds

    # ---------- place: town square (wet cobbles, raised beds, bench, houses) ----------
    pl = place.build_place()
    pl.set_only('square')

    # ---------- cast: Rosie alone ----------
    chars = people.build_people()
    p = chars['nell']
    for key in chars:
        if key != 'nell':
            base.show(chars[key].root, False)
    base.show(p.root, True)
    p.reset()
    p.place(X, Y, 0.0)

    # ---------- look "grey" and lights aimed at the subject ----------
    look = base.set_look('grey')

    def aim(ob, loc, target):
        ob.location = loc
        d = mathutils.Vector(target) - mathutils.Vector(loc)
        ob.rotation_mode = 'QUATERNION'
        ob.rotation_quaternion = d.normalized().to_track_quat('-Z', 'Y')

    aim(look['fill'], (X - 3.0, Y - 4.6, 3.4), (X, Y, 1.40))
    aim(look['rim'], (X - 2.4, Y + 3.4, 4.4), (X, Y, 1.60))

    # ---------- her cloud, her private rain, the puddle under her boots ----------
    cloud = weather.Cloud('S2_Cloud', 'rain', size=0.90)
    rain = weather.Rain('S2_Rain', width=0.90, depth=0.58)
    pud = weather.Puddle('S2_Puddle', radius=0.54)
    pud.place(X, Y - 0.06, GROUND, 1.0)

    # ---------- camera boxes (whole body + hand, cloud, puddle) ----------
    pts = []

    def addbox(x0, x1, y0, y1, z0, z1):
        for xx in (x0, x1):
            for yy in (y0, y1):
                for zz in (z0, z1):
                    pts.append(mathutils.Vector((xx, yy, zz)))

    addbox(X - 0.56, X + 0.60, Y - 0.36, Y + 0.56, 2.15, 2.85)   # cloud
    addbox(X - 0.56, X + 0.90, Y - 0.46, Y + 0.34, 0.00, 1.97)   # Rosie + outstretched left hand
    addbox(X - 0.68, X + 0.68, Y - 0.74, Y + 0.62, 0.05, 0.08)   # puddle

    fitB = base.fit_camera(pts, base.SHOTS['full'], yaw=0)
    fwdB = fitB.quat @ mathutils.Vector((0.0, 0.0, -1.0))
    fitA = base.Fit()
    fitA.loc = fitB.loc - fwdB * 0.36
    fitA.quat = fitB.quat.copy()
    fitA.fov = fitB.fov

    def blink_at(t, tc, w=0.095):
        d = abs(t - tc)
        if d >= w:
            return 0.0
        return 1.0 - base.ease(d, 0.0, w)

    def lerp3(a, b, w):
        return (base.lerp(a[0], b[0], w),
                base.lerp(a[1], b[1], w),
                base.lerp(a[2], b[2], w))

    def update(t):
        p.reset()
        p.place(X, Y, 0.0)

        # slow, eased push in
        prog = t / dur if dur > 0.0 else 1.0
        base.set_camera(cam, fitA, fitB, prog)
        base.focus(cam, (X, Y - 0.20, 1.58), 4.0)

        # beat timings
        e_up = base.ease(t, 0.22, 0.66)      # down -> cloud
        e_dn = base.ease(t, 0.96, 1.32)      # cloud -> camera
        shy_w = base.ease(t, 1.34, 1.76)     # shy settle
        hand_w = base.pop(t, 1.34, 0.52)     # hand out, small overshoot

        # breathing
        br = math.sin(TWO_PI * 0.36 * t + 0.5)
        p.joints['Body'].location = (0.0, 0.0, 0.78 + 0.006 * br)

        # torso: lean back a touch to look up, forward a touch to the camera
        lean_f = -0.040 * e_up * (1.0 - e_dn) + 0.018 * e_dn + 0.004 * br
        p.lean(lean_f, -0.010 * hand_w, 0.022 * hand_w)

        # left hand out to the side, palm up, with one small checking dip
        dip = 0.0
        if 2.14 < t < 2.58:
            u = (t - 2.14) / 0.44
            dip = math.sin(math.pi * u)
            dip = dip * dip
        wx = base.lerp(X + 0.455, X + 0.660, hand_w)
        wy = base.lerp(Y - 0.040, Y - 0.180, hand_w)
        wz = base.lerp(0.930, 1.260, hand_w) - 0.018 * dip
        wz += 0.004 * math.sin(TWO_PI * 0.45 * t + 1.2) * hand_w
        p.hand('L', (wx, wy, wz), (0.25, 0.55, -0.80))

        # eyes: puddle -> cloud -> camera
        cp = cam.location
        tgt = lerp3((X + 0.08, Y - 0.55, 0.55),
                    (X + 0.05, Y - 0.35, 2.80), e_up)
        tgt = lerp3(tgt, (cp.x, cp.y, 1.62), e_dn)
        amt = base.lerp(base.lerp(0.45, 0.95, e_up), 1.0, e_dn)
        p.look(tgt, amt)

        # shy head roll toward the raised hand
        if shy_w > 0.0:
            qh = p.joints['Head'].rotation_quaternion.copy()
            p.joints['Head'].rotation_quaternion = qh @ mathutils.Quaternion(
                (0.0, 1.0, 0.0), 0.055 * shy_w)

        # face: neutral, then shy; two blinks outside the reveal; mouth always closed
        expr = 'shy' if t >= 1.35 else 'neutral'
        bl = blink_at(t, 0.18)
        bl2 = blink_at(t, 2.58)
        if bl2 > bl:
            bl = bl2
        p.face(expr, bl)
        p.mouth(0)

        # cloud over her head, sitting low and heavy
        top = p.top()
        cloud.update(t, top, 1.0, 1.0)
        cl = cloud.obj.location
        cloud.obj.location = (cl[0], cl[1], cl[2] - 0.12)

        # rain on her only, puddle ripples, flowers sway
        pud.update(t)
        rain.update(t, (cl[0], cl[1], 0.0), 2.42, GROUND, 1.0, 0.90, 0.58)
        pl.set_flowers_sway(t)

    return update