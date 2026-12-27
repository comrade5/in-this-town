import math
import base
import people
import place
import weather


def _mix3(a, b, w):
    return (
        base.lerp(a[0], b[0], w),
        base.lerp(a[1], b[1], w),
        base.lerp(a[2], b[2], w)
    )


def _blink(t, at, dur=0.16):
    w = (t - at) / dur
    if w <= 0.0 or w >= 1.0:
        return 0.0
    return math.sin(math.pi * w)


def build(ctx):
    cam = ctx.cam

    pl = place.build_place()
    pl.set_only('square')
    base.set_look('drought')

    # The dried beds must read clearly: the bench was hiding them.
    base.show(pl.bench, False)

    cast = people.build_people()
    baker = cast['baker']
    gent = cast['gent']

    for key in ('nell', 'pip', 'tall', 'stout'):
        base.show(cast[key].root, False)
    base.show(baker.root, True)
    base.show(gent.root, True)

    pot_b = weather.Pot('s4_pot_baker', '#e07a56')
    pot_g = weather.Pot('s4_pot_gent', '#e07a56')
    pot_b.obj.parent = baker.joints['Chest']
    pot_b.obj.location = (0.0, -0.46, -0.33)
    pot_g.obj.parent = gent.joints['Chest']
    pot_g.obj.location = (0.0, -0.46, -0.33)
    base.show(pot_b.obj, True)
    base.show(pot_g.obj, True)

    cloud_b = weather.Cloud('s4_cloud_baker', 'dry', size=1.0)
    cloud_g = weather.Cloud('s4_cloud_gent', 'dry', size=1.0)

    # Seven small, soft puffs for Gent's cloud poof.
    puff_mat = base.mat(
        's4_puff_mat', '#f8ecd6', rough=0.86, sss=0.22,
        sheen=0.22, bump=0.04, bump_scale=24.0
    )
    poof = base.empty('s4_poof')
    puffs = []
    for i in range(7):
        pb = base.ball(
            's4_puff_%d' % i, 0.085, (0.0, 0.0, 0.0),
            puff_mat, parent=poof, detail=3
        )
        puffs.append(pb)
    base.show(poof, False)

    baker_x = -0.62
    baker_y = 0.20
    baker_yaw = 0.20
    gent_x = 0.62
    gent_y = 0.50
    gent_yaw = -0.24

    # Camera fit points: actual head/feet/shoulder extents only.
    pts = []
    for px, py in ((baker_x, baker_y), (gent_x, gent_y)):
        pts.append((px, py, 2.05))
        pts.append((px, py - 0.17, 0.0))
        pts.append((px, py + 0.15, 0.0))
        for sx in (-0.55, 0.55):
            pts.append((px + sx, py, 1.00))
            pts.append((px + sx, py, 1.75))

    # Higher, wider camera. Vertical FOV 74 deg, down angle 11 deg.
    # People end at about 40% of frame height; at the same time the frame
    # holds both dried beds (left/right), inner brown tree crowns, roofs
    # and a strip of hot drought sky above the ridge lines.
    shot0 = {
        'fov': 74.0,
        'down': 11.0,
        'safe': {'l': 0.04, 'r': 0.04, 't': 0.08, 'b': 0.10},
        'share': 0.445
    }
    shot1 = {
        'fov': 74.0,
        'down': 11.0,
        'safe': {'l': 0.04, 'r': 0.04, 't': 0.08, 'b': 0.10},
        'share': 0.430
    }
    fit0 = base.fit_camera(pts, shot0)
    fit1 = base.fit_camera(pts, shot1)

    base.set_camera(cam, fit0)
    base.focus(cam, (-0.05, 0.35, 1.30), 8.0)

    def update(t):
        baker.reset()
        gent.reset()

        # 0 -> 1 over 0-1.6 s: we actually see green turn brown and flowers drop.
        dv = base.ease(t, 0.0, 1.6)
        pl.set_dry(dv)
        pl.set_flowers_sway(t)

        # Potted plants wilt at the same time, bloom 0.8 -> 0.
        bloom = 0.8 * (1.0 - base.ease(t, 0.0, 1.6))
        pot_b.set_bloom(bloom)
        pot_g.set_bloom(bloom)

        # ---------------- Baker ----------------
        # Quiet sad hold, one shoulder/chest sigh.
        sigh_up = base.ease(t, 1.62, 1.98)
        sigh_dn = base.ease(t, 1.98, 2.50)
        sigh = sigh_up * (1.0 - sigh_dn)

        breath_b = 0.004 * math.sin(t * 1.7 + 0.4)
        baker.place(baker_x, baker_y, baker_yaw)
        baker.joints['Chest'].location = (
            0.0, 0.0, 0.31 + breath_b + 0.030 * sigh
        )
        baker.lean(forward=0.075 - 0.040 * sigh, side=0.0, twist=0.0)
        baker.hand_on_body('L', 0.26, 0.97, 0.37, (0.8, -0.3, 0.6))
        baker.hand_on_body('R', -0.26, 0.97, 0.37, (-0.8, -0.3, 0.6))

        baker.look((-0.53, -0.22, 0.96), 0.78)
        baker.face('sad', _blink(t, 0.95))

        # ---------------- Gent ----------------
        # Looks at his pot; after the cloud poof he looks up at empty air,
        # then turns sad to Baker.
        look_up = base.ease(t, 2.84, 3.00)
        look_baker = base.ease(t, 3.06, 3.22)

        breath_g = 0.004 * math.sin(t * 1.5 + 2.1)
        gent.place(gent_x, gent_y, gent_yaw)
        gent.joints['Chest'].location = (0.0, 0.0, 0.31 + breath_g)
        gent.lean(
            forward=0.055 - 0.035 * look_up,
            side=0.0,
            twist=-0.04 - 0.10 * look_baker
        )
        gent.hand_on_body('L', 0.24, 0.97, 0.37, (0.8, -0.3, 0.6))
        gent.hand_on_body('R', -0.24, 0.97, 0.37, (-0.8, -0.3, 0.6))

        tgt_pot = (0.52, 0.10, 0.96)
        tgt_air = (0.55, 0.28, 2.80)
        tgt_baker = (-0.60, 0.18, 1.64)

        tgt = _mix3(tgt_pot, tgt_air, look_up)
        tgt = _mix3(tgt, tgt_baker, look_baker)

        amt_g = base.lerp(0.82, 0.90, look_up)
        amt_g = base.lerp(amt_g, 1.0, look_baker)
        gent.look(tgt, amt_g)

        if t < 2.62 or t >= 3.02:
            gent.face('sad', _blink(t, 2.44))
        else:
            gent.face('wow', _blink(t, 2.56))

        # Clouds
        cloud_b.update(t, baker.top(), bob=1.0, grow=1.0)
        grow_g = 1.0 - base.ease(t, 2.50, 2.70)
        cloud_g.update(t, gent.top(), bob=1.0, grow=grow_g)

        # Seven-puff poof: radiate outward in the view plane and shrink.
        poof_d = 0.38
        wp = (t - 2.50) / poof_d
        if wp > 0.0 and wp < 1.0:
            base.show(poof, True)
            gt = gent.top()
            poof.location = (gt.x, gt.y, gt.z + 0.52)

            out = 1.0 - (1.0 - wp) * (1.0 - wp)
            rad = 0.05 + 0.50 * out
            lift = 0.05 * wp + 0.03 * math.sin(math.pi * wp)

            appear = wp / 0.08
            if appear > 1.0:
                appear = 1.0
            shrink = (1.0 - wp) * appear

            for i in range(7):
                ang = i * (2.0 * math.pi / 7.0) + 0.26
                dx = math.cos(ang)
                dz = math.sin(ang) * 0.88
                dy = 0.30 * math.sin(ang * 2.0 + i * 0.85)
                pb = puffs[i]
                pb.location = (
                    dx * rad,
                    dy * rad * 0.55,
                    dz * rad + lift
                )
                bscale = 0.60 + 0.18 * math.sin(i * 1.9 + 0.4)
                s = bscale * shrink
                if s < 0.0:
                    s = 0.0
                pb.scale = (s, s, s)
        else:
            base.show(poof, False)

        # Slow, gentle pull back.
        w_cam = base.ease(t, 0.0, 3.4)
        base.set_camera(cam, fit0, fit1, w_cam)
        base.focus(cam, (-0.05, 0.35, 1.30), 8.0)

    return update