import bpy
import math
from mathutils import Vector
import base
import people
import place
import weather

GX = 40.0
FPS = 30.0
CRATE_H = 0.10
CLOUD_TOP_ADD = 0.659


def bell(t, t0, d):
    if d <= 0.0:
        return 0.0
    x = abs(t - t0) / d
    if x >= 1.0:
        return 0.0
    return 0.5 + 0.5 * math.cos(math.pi * x)


def blink_at(t, times, dur=0.18):
    v = 0.0
    for t0 in times:
        u = (t - (t0 - dur * 0.5)) / dur
        if 0.0 < u < 1.0:
            s = 0.5 - 0.5 * math.cos(2.0 * math.pi * u)
            if s > v:
                v = s
    return v


def aim(ob, loc, target):
    ob.location = loc
    d = (Vector(target) - Vector(loc)).normalized()
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = d.to_track_quat('-Z', 'Y')


def light_col(ld, hx):
    c = base.hexc(hx)
    ld.color = (c[0], c[1], c[2])


def add_flower(parent, u, y, h, pname, phex, npet, rad, tilt, phase, heads):
    stem_m = base.mat("PL_GdStem", "#3F8F4A", rough=0.50, coat=0.3, variation=0.04)
    leaf_m = base.mat("PL_GdLeaf", "#2E9E4F", rough=0.25, coat=0.8,
                      bump=0.08, bump_scale=22, variation=0.10)
    leaf_d = base.mat("PL_GdLeafDark", "#1F7A3F", rough=0.25, coat=0.8,
                      bump=0.08, bump_scale=22, variation=0.10)
    petal_m = base.mat(pname, phex, rough=0.32, coat=0.35, variation=0.04)
    cent_m = base.mat("PL_GdFlowerCenter", "#FFE14A", rough=0.45, variation=0.04)

    base.cyl("S6_Stem", 0.016, h, (u, y, h * 0.5), stem_m, parent=parent,
             r2=0.011, sides=10, bevel=0.005)
    base.ball("S6_Leaf", 0.10, (u + 0.09, y + 0.02, h * 0.38), leaf_m,
              parent=parent, scale=(1.45, 0.50, 0.38), detail=2)
    base.ball("S6_Leaf2", 0.09, (u - 0.08, y - 0.01, h * 0.58), leaf_d,
              parent=parent, scale=(1.35, 0.48, 0.38), detail=2)

    head = base.empty("S6_FlowerHead", (u, y, h), parent=parent,
                      rot=(tilt, 0.0, 0.0))
    heads.append((head, tilt, phase))

    for k in range(npet):
        a = 2.0 * math.pi * k / npet + 0.31 + 0.11 * math.sin(phase)
        pr = rad * 0.56
        pet = base.ball(
            "S6_Petal", rad * 0.34,
            (pr * math.cos(a), 0.0, pr * math.sin(a)),
            petal_m, parent=head,
            scale=(1.35, 0.30, 0.82), detail=2
        )
        pet.rotation_euler = (0.0, -a, 0.0)
    base.ball("S6_Center", rad * 0.28, (0.0, 0.014, 0.0), cent_m,
              parent=head, scale=(1.0, 0.48, 1.0), detail=2)


def build(ctx):
    cam = ctx.cam
    secs = float(ctx.seconds)

    # ---------------- place ----------------
    plc = place.build_place()
    plc.set_only('garden')
    plc.set_dry(0.0)
    plc.set_flowers_sway(0.0)

    # ---------------- look + lights ----------------
    lights = base.set_look('drought')
    aim(lights['fill'], (GX - 4.2, 1.2, 4.2), (GX, -4.35, 1.45))
    lights['fill'].data.energy = 520.0
    lights['fill'].data.size = 6.0
    light_col(lights['fill'].data, '#ffe6cf')

    ld = bpy.data.lights.new('S6_KeyFill', 'AREA')
    light_col(ld, '#ffe8d4')
    ld.energy = 260.0
    ld.shape = 'DISK'
    ld.size = 4.5
    ld.use_shadow = False
    lo = bpy.data.objects.new('S6_KeyFill', ld)
    base.link(lo)
    aim(lo, (GX + 3.6, 1.4, 3.0), (GX, -4.25, 1.40))

    # ---------------- people ----------------
    ppl = people.build_people()
    base.show(ppl['nell'].root, False)
    base.show(ppl['stout'].root, False)

    names = ('pip', 'baker', 'tall', 'gent')
    adults = ('baker', 'tall', 'gent')

    # Layout check, world units relative to GX:
    # pip   ( 0.00, -3.28) + crate 0.10, face centre z 1.33, head top 1.67
    # baker (+0.65, -4.35)
    # tall  ( 0.00, -5.05)  0.70 behind the front adult row
    # gent  (-0.65, -4.35)
    # baker-tall = hypot(0.65, 0.70) = 0.955
    # gent-tall  = hypot(0.65, 0.70) = 0.955
    # baker-gent = 1.30
    # Screen checks at the final fit: gate top ~31%, pip top ~59%,
    # tall chin ~61%, tall mouth ~64%, cloud tops ~90-92%, sky ~8-9%.
    locs = {
        'pip': (0.0, -3.28),
        'baker': (0.65, -4.35),
        'tall': (0.0, -5.05),
        'gent': (-0.65, -4.35),
    }
    phases = {
        'pip': 0.0, 'baker': 3.2, 'tall': 1.3, 'gent': 4.3,
    }
    pot_specs = {
        'baker': {'fwd': 0.27, 'z': 0.89, 'yaw': math.pi * 0.5},
        'tall': {'fwd': 0.27, 'z': 0.99, 'yaw': 0.0},
        'gent': {'fwd': 0.27, 'z': 0.87, 'yaw': math.pi},
    }
    pot_cols = {
        'baker': '#FFD166',
        'tall': '#4F8FD9',
        'gent': '#8A3FE0',
    }

    clouds = {}
    pots = {}
    tops = {}
    for k in names:
        p = ppl[k]
        base.show(p.root, True)
        u, y = locs[k]
        p.reset()
        if k == 'pip':
            p.place(GX + u, y, math.pi, CRATE_H)
        else:
            p.place(GX + u, y, math.pi, 0.0)
        tops[k] = p.top().z

        cl = weather.Cloud('s6_cloud_' + k, kind='dry', size=1.0)
        base.show(cl.obj, True)
        clouds[k] = cl

        if k != 'pip':
            po = weather.Pot('s6_pot_' + k, color=pot_cols[k])
            po.set_bloom(0.0)
            base.show(po.obj, True)
            pots[k] = po

    # ---------------- crate for pip ----------------
    crate_m = base.mat("S6_CrateWood", "#8A5A2F", rough=0.62,
                       bump=0.18, bump_scale=22, variation=0.12)
    strap_m = base.mat("S6_CrateStrap", "#57331A", rough=0.66,
                       bump=0.14, bump_scale=20, variation=0.08)
    py0 = locs['pip'][1]
    base.box("S6_Crate", (0.62, 0.42, CRATE_H),
             (0.0, py0, CRATE_H * 0.5), crate_m, parent=plc.garden,
             bevel=0.018, segments=2)
    base.box("S6_CrateBand", (0.64, 0.44, 0.030),
             (0.0, py0, CRATE_H * 0.48), strap_m, parent=plc.garden,
             bevel=0.008, segments=1)

    # ---------------- two small corner flowers, round petals ----------------
    heads = []
    add_flower(plc.garden, 0.62, -2.48, 0.78, "PL_GdPetal_Pink", "#F04AA0",
               10, 0.112, 0.26, 0.2, heads)
    add_flower(plc.garden, -0.62, -2.48, 0.82, "PL_GdPetal_Yellow", "#FFD21E",
               9, 0.108, 0.24, 1.4, heads)

    # ---------------- line data ----------------
    line_first = 0
    line_start = 1.2
    line_end = 2.75
    digits = []
    for L in ctx.lines:
        try:
            who = L['who']
        except Exception:
            who = ''
        if who == 'kid' or who == 'pip':
            try:
                line_first = int(L['first'])
                digits = list(L['digits'])
                line_start = float(L['start'])
                line_end = float(L['end'])
            except Exception:
                pass

    digit_unit = False
    if len(digits) > 0:
        mxd = 0.0
        for dv in digits:
            v = float(dv)
            if v > mxd:
                mxd = v
        digit_unit = mxd <= 1.001

    # ---------------- camera fits ----------------
    shot = {
        'fov': 50.0, 'down': 14.0,
        'safe': {'l': 0.05, 'r': 0.05, 't': 0.08, 'b': 0.04}
    }
    head_hw = {'pip': 0.27, 'baker': 0.33, 'tall': 0.28, 'gent': 0.31}
    cloud_hw = 0.28

    def make_pts(grow, top_extra, bot_extra):
        pts = []
        for k in names:
            u, y = locs[k]
            zt = tops[k]
            hw = head_hw[k] + grow
            for sx in (-hw, hw):
                pts.append((GX + u + sx, y + 0.04, zt - 0.18))
            cw = cloud_hw + grow
            zc = zt + CLOUD_TOP_ADD + top_extra
            for sx in (-cw, cw):
                pts.append((GX + u + sx, y, zc))
            pts.append((GX + u, y, zc))
        pts.append((GX, -3.0, -bot_extra))
        pts.append((GX - 0.35, -3.0, -bot_extra))
        pts.append((GX + 0.35, -3.0, -bot_extra))
        return pts

    fit_a = base.fit_camera(make_pts(0.015, 0.05, 0.04), shot, yaw=180.0)
    fit_b = base.fit_camera(make_pts(0.0, 0.0, 0.0), shot, yaw=180.0)
    base.set_camera(cam, fit_a)

    # ---------------- per-frame update ----------------
    def update(t):
        for k in names:
            ppl[k].reset()
        plc.set_flowers_sway(t)

        raw = t / secs if secs > 0.0 else 0.0
        if raw < 0.0:
            raw = 0.0
        if raw > 1.0:
            raw = 1.0
        we = raw * raw * (3.0 - 2.0 * raw)
        base.set_camera(cam, fit_a, fit_b, raw)
        cam_loc = fit_a.loc.lerp(fit_b.loc, we)

        for hd in heads:
            hd[0].rotation_euler = (
                hd[1] + 0.018 * math.sin(t * 1.15 + hd[2]),
                0.0,
                0.020 * math.sin(t * 0.85 + hd[2] * 1.3)
            )

        frame = int(math.floor(t * FPS + 0.5))
        lvl = 0
        if len(digits) > 0:
            idx = frame - line_first
            if 0 <= idx < len(digits):
                v = float(digits[idx])
                if digit_unit:
                    if v < 0.40:
                        lvl = 0
                    elif v < 0.80:
                        lvl = 1
                    else:
                        lvl = 2
                else:
                    lvl = int(round(v))
                    if lvl < 0:
                        lvl = 0
                    if lvl > 2:
                        lvl = 2
        else:
            if line_start <= t <= line_end:
                ss = math.sin((t - line_start) * 21.0) * math.sin((t - line_start) * 9.5 + 0.8)
                if ss > 0.30:
                    lvl = 2
                elif ss > -0.15:
                    lvl = 1
                else:
                    lvl = 0

        line_on = (t >= line_start - 0.0001 and t <= line_end + 0.0001)
        resp = bell(t, 1.80, 0.14)
        nudge = bell(t, 2.10, 0.16)

        # ------------- Pip -------------
        p = ppl['pip']
        u, y = locs['pip']
        ph = phases['pip']
        breath = 0.007 * math.sin(t * 1.5 + ph)
        lf = 0.030 + 0.008 * math.sin(t * 1.2 + 0.5) + breath
        ls = 0.005 * math.sin(t * 0.95 + ph * 1.2)
        p.place(GX + u, y, math.pi, CRATE_H)
        p.lean(lf, ls, 0.0)

        gate_l = Vector((GX - 0.20, -3.04, 0.95))
        gate_r = Vector((GX + 0.34, -3.05, 0.93))
        p.hand('L', gate_l, (-0.45, -0.20, -0.88))

        k_raise = Vector((GX + 0.33, -3.13, 0.99))
        k_hit = Vector((GX + 0.33, -3.09, 0.92))
        wk = 0.0
        for tk in (0.33, 0.53, 0.73):
            if tk - 0.09 <= t <= tk + 0.10:
                if t <= tk:
                    ww = base.ease(t, tk - 0.09, tk)
                else:
                    ww = 1.0 - base.ease(t, tk, tk + 0.10)
                if ww > wk:
                    wk = ww
        kpos = k_raise + (k_hit - k_raise) * wk
        mixh = base.ease(t, 0.82, 1.05)
        rh = kpos * (1.0 - mixh) + gate_r * mixh
        p.hand('R', rh, (0.45, -0.20, -0.88))

        gate_pt = Vector((GX + 0.18, -2.10, 1.30))
        uw = base.ease(t, 0.78, 1.05)
        lt = gate_pt * (1.0 - uw) + cam_loc * uw
        p.look(lt)

        if line_on:
            ex = 'smile'
        elif t > 0.80:
            ex = 'smile'
        else:
            ex = 'neutral'
        bl = blink_at(t, (0.16, 2.96))
        p.face(ex, bl)
        if line_on or t > 0.80:
            for sd in ('L', 'R'):
                bb = p.brow_objs[sd]
                bb.location.z = bb.location.z + 0.050 * p.hs
        p.mouth(lvl if line_on else 0)
        clouds['pip'].update(t, p.top(), 1.0, 1.0)

        hm = base.world_matrix(ppl['pip'].joints['Head']).translation
        pip_face = Vector((hm.x, hm.y + 0.15, hm.z + 0.20))

        # ------------- Three adults -------------
        for k in adults:
            p = ppl[k]
            u, y = locs[k]
            ph = phases[k]
            breath = 0.008 * math.sin(t * 1.42 + ph)
            sway_s = 0.004 * math.sin(t * 0.95 + ph * 1.3)

            if k == 'tall':
                lf = 0.040 + breath
                ls = sway_s + 0.020 * resp
                away = Vector((GX + 0.55, -3.60, 1.55))
                aa = base.ease(t, 1.18, 1.38)
                bb = base.ease(t, 1.75, 1.98)
                lt = pip_face * (1.0 - aa) + away * aa
                lt = lt * (1.0 - bb) + pip_face * bb
                bl = blink_at(t, (1.02, 2.55))
            elif k == 'baker':
                lf = 0.045 + breath + 0.020 * base.ease(t, 2.20, 2.70)
                ls = sway_s
                pot_pt = Vector((GX + 0.65, -4.10, 1.10))
                aa = base.ease(t, 0.65, 0.95)
                bb = base.ease(t, 1.18, 1.45)
                lt = pip_face * (1.0 - aa) + pot_pt * aa
                lt = lt * (1.0 - bb) + pip_face * bb
                bl = blink_at(t, (0.72, 2.86))
            else:
                lf = 0.042 + breath + 0.025 * nudge
                ls = sway_s + 0.070 * nudge
                lt = pip_face
                bl = blink_at(t, (0.45, 3.05))

            p.place(GX + u, y, math.pi, 0.0)
            p.lean(lf, ls, 0.0)

            spec = pot_specs[k]
            pdx = 0.005 * math.sin(t * 1.1 + ph + 0.7)
            if k == 'gent':
                pdx = pdx + 0.010 * nudge
            px = GX + u + pdx
            py = y + spec['fwd']
            pz = spec['z'] + 0.004 * math.sin(t * 1.5 + ph)
            po = pots[k].obj
            po.location = (px, py, pz)
            po.rotation_euler = (
                0.012 * math.sin(t * 0.9 + ph),
                0.010 * math.sin(t * 1.25 + ph * 1.3),
                spec['yaw'] + 0.022 * math.sin(t * 0.65 + ph)
            )

            off = 0.185 + 0.015 * p.scale
            gz = pz + 0.25
            grip_l = Vector((px - off, py, gz))
            grip_r = Vector((px + off, py, gz))
            p.hand('L', grip_l, (-0.30, -0.18, -0.92))
            p.hand('R', grip_r, (0.30, -0.18, -0.92))
            p.look(lt)
            p.face('shy', bl)
            p.mouth(0)
            clouds[k].update(t, p.top(), 1.0, 1.0)

        base.focus(cam, pip_face, 5.0)

    return update