import math
import mathutils
import base
import people
import place
import weather


def _vlerp(a, b, w):
    return (
        a[0] + (b[0] - a[0]) * w,
        a[1] + (b[1] - a[1]) * w,
        a[2] + (b[2] - a[2]) * w,
    )


def _quad(a, b, c, w):
    u = 1.0 - w
    return a * (u * u) + b * (2.0 * u * w) + c * (w * w)


def _aim(ob, loc, target):
    ob.location = loc
    d = mathutils.Vector(target) - mathutils.Vector(loc)
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = d.normalized().to_track_quat('-Z', 'Y')


def _blink_at(t, times, dur=0.15):
    out = 0.0
    for a in times:
        if a <= t <= a + dur:
            u = (t - a) / dur
            v = math.sin(math.pi * u)
            if v > out:
                out = v
    return out


def _find_bsdf(m):
    if m is None or m.node_tree is None:
        return None
    for n in m.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            return n
    return None


def _fit_aim(loc, target, fov):
    f = base.Fit()
    f.loc = mathutils.Vector(loc)
    d = mathutils.Vector(target) - mathutils.Vector(loc)
    f.quat = d.normalized().to_track_quat('-Z', 'Y')
    f.fov = float(fov)
    return f


def _petal_obj(name, parent, ang, rad, rlen, thick, width, mat, yoff=0.0):
    x = rad * math.cos(ang)
    z = rad * math.sin(ang)
    piv = base.empty(
        name,
        loc=(x, yoff, z),
        parent=parent,
        rot=(0.0, -ang, 0.0),
    )
    base.ball(
        name + "_m", rlen, (0.0, 0.0, 0.0), mat,
        parent=piv, scale=(1.0, thick, width), detail=2
    )
    return piv


def _bloom(name, parent, loc, scale, petal_mat, inner_mat, center_mat,
           dew_mat, tilt=-0.24, yaw=0.0, petals=9):
    grp = base.empty(name, loc, parent, rot=(tilt, 0.0, yaw))
    grp.scale = (scale, scale, scale)
    for i in range(petals):
        a = 2.0 * math.pi * i / petals
        _petal_obj(
            name + "_p%d" % i, grp, a, 0.078, 0.084, 0.24, 0.50,
            petal_mat
        )
    for i in range(6):
        a = 2.0 * math.pi * i / 6.0 + 0.35
        _petal_obj(
            name + "_q%d" % i, grp, a, 0.034, 0.064, 0.24, 0.48,
            inner_mat, yoff=-0.006
        )
    base.ball(
        name + "_c", 0.060, (0.0, -0.010, 0.0), center_mat,
        parent=grp, scale=(1.0, 0.55, 1.0), detail=2
    )
    base.ball(
        name + "_d0", 0.008, (0.105, -0.020, 0.0), dew_mat,
        parent=grp, scale=(1.0, 0.70, 1.0), detail=1
    )
    return grp


def _leaf_obj(name, parent, loc, rot, sc, mat):
    piv = base.empty(name, loc, parent, rot=rot)
    base.ball(
        name + "_m", 0.10, (0.0, 0.0, 0.0), mat,
        parent=piv, scale=sc, detail=2
    )
    return piv


def build(ctx):
    cam = ctx.cam

    pl = place.build_place()
    pr = people.build_people()
    rosie = pr['nell']
    for k in pr:
        base.show(pr[k].root, k == 'nell')

    leaf_a = base.mat(
        "S5_LeafA", "#1C8C39", rough=0.16, coat=0.88, sheen=0.20,
        bump=0.05, bump_scale=55, variation=0.12
    )
    leaf_b = base.mat(
        "S5_LeafB", "#2DB34C", rough=0.18, coat=0.82, sheen=0.22,
        bump=0.05, bump_scale=50, variation=0.14
    )
    stem_m = base.mat(
        "S5_Stem", "#3C8F42", rough=0.42, coat=0.25, sheen=0.12,
        bump=0.06, bump_scale=60, variation=0.10
    )
    pink = base.mat(
        "S5_Pink", "#FF3D8E", rough=0.25, coat=0.50, sheen=0.45,
        bump=0.035, bump_scale=48, variation=0.07
    )
    pink_in = base.mat(
        "S5_PinkIn", "#FF9BC8", rough=0.25, coat=0.45, sheen=0.40,
        bump=0.03, bump_scale=50, variation=0.06
    )
    coral = base.mat(
        "S5_Coral", "#FF6B45", rough=0.25, coat=0.48, sheen=0.40,
        bump=0.03, bump_scale=48, variation=0.06
    )
    coral_in = base.mat(
        "S5_CoralIn", "#FFB27A", rough=0.25, coat=0.45, sheen=0.40,
        variation=0.05
    )
    warm_yel = base.mat(
        "S5_WarmYel", "#FFC83D", rough=0.27, coat=0.45, sheen=0.38,
        variation=0.06
    )
    warm_yel_in = base.mat(
        "S5_WarmYelIn", "#FFE7A0", rough=0.27, coat=0.40, sheen=0.35,
        variation=0.05
    )
    center_m = base.mat(
        "S5_Center", "#FFD21E", rough=0.38, coat=0.30, sheen=0.25,
        bump=0.08, bump_scale=80, variation=0.10
    )
    dew_m = base.mat(
        "S5_Dew", "#DDF2FF", rough=0.03, coat=1.0, variation=0.0
    )
    dew_node = _find_bsdf(dew_m)
    if dew_node is not None:
        dew_node.inputs['Transmission Weight'].default_value = 0.85
        dew_node.inputs['IOR'].default_value = 1.33
        dew_node.inputs['Roughness'].default_value = 0.03

    # ---------- hero flowering vine on the right gate post ----------
    gate_root = base.empty(
        "S5GateRoot", loc=(0.95, -3.10, 0.72), parent=pl.garden
    )
    base.cyl(
        "S5GateStem0", 0.018, 0.60, (0.0, 0.0, -0.02), stem_m,
        parent=gate_root, r2=0.013, sides=10, bevel=0.005
    )
    base.cyl(
        "S5GateStem1", 0.012, 0.38, (-0.075, 0.01, 0.06), stem_m,
        parent=gate_root, r2=0.010, sides=8, bevel=0.004,
        rot=(0.05, -0.45, 0.10)
    )
    base.cyl(
        "S5GateStem2", 0.011, 0.34, (0.09, 0.02, 0.01), stem_m,
        parent=gate_root, r2=0.009, sides=8, bevel=0.004,
        rot=(-0.05, 0.55, -0.08)
    )
    _bloom(
        "S5GateBloomA", gate_root, (0.00, -0.06, 0.25), 1.18,
        pink, pink_in, center_m, dew_m, tilt=-0.26, yaw=0.04
    )
    _bloom(
        "S5GateBloomB", gate_root, (-0.14, 0.02, 0.34), 0.86,
        coral, coral_in, center_m, dew_m, tilt=-0.22, yaw=-0.08
    )
    _bloom(
        "S5GateBloomC", gate_root, (0.15, 0.03, -0.05), 0.68,
        warm_yel, warm_yel_in, center_m, dew_m, tilt=-0.20,
        yaw=0.10
    )
    base.ball(
        "S5GateBud", 0.050, (-0.11, 0.04, -0.19), pink,
        parent=gate_root, scale=(0.68, 0.68, 1.28), detail=2
    )

    gate_leaves = [
        ((-0.12, -0.03, -0.26), (0.15, 0.70, 0.25), (1.05, 0.22, 0.56), leaf_a),
        ((0.13, -0.02, -0.27), (-0.10, -0.72, -0.20), (1.05, 0.22, 0.54), leaf_b),
        ((-0.17, 0.01, -0.04), (0.00, 0.85, 0.35), (0.98, 0.20, 0.50), leaf_a),
        ((0.18, 0.00, -0.08), (0.00, -0.82, -0.30), (1.00, 0.22, 0.52), leaf_b),
        ((-0.05, -0.05, 0.08), (0.20, 0.45, 0.10), (0.98, 0.20, 0.48), leaf_a),
        ((0.10, -0.04, 0.30), (-0.10, -0.55, 0.15), (0.90, 0.20, 0.45), leaf_b),
        ((-0.20, 0.04, 0.16), (0.10, 0.80, -0.25), (0.95, 0.20, 0.46), leaf_a),
        ((0.20, 0.04, 0.08), (0.00, -0.78, 0.25), (0.95, 0.20, 0.46), leaf_b),
        ((0.02, -0.07, -0.30), (0.35, 0.15, 0.05), (0.95, 0.22, 0.50), leaf_a),
        ((-0.08, 0.07, 0.26), (0.25, -0.35, 0.20), (0.85, 0.20, 0.42), leaf_b),
        ((0.12, 0.07, -0.16), (0.15, -0.62, 0.30), (0.85, 0.20, 0.42), leaf_a),
        ((-0.02, -0.06, 0.46), (-0.10, 0.25, 0.00), (0.75, 0.18, 0.40), leaf_b),
    ]
    for i, item in enumerate(gate_leaves):
        _leaf_obj(
            "S5GateLeaf%02d" % i, gate_root,
            item[0], item[1], item[2], item[3]
        )

    gate_dew = [
        (0.06, -0.105, 0.17, 0.009),
        (0.16, -0.045, -0.25, 0.008),
    ]
    for i, item in enumerate(gate_dew):
        base.ball(
            "S5GateDew%d" % i, item[3],
            (item[0], item[1], item[2]), dew_m,
            parent=gate_root, scale=(1.0, 0.75, 1.0), detail=1
        )

    # ---------- tall flower beside Rosie ----------
    tall_root = base.empty(
        "S5TallRoot", loc=(0.95, 0.42, 0.0), parent=pl.garden
    )
    base.cyl(
        "S5TallStem", 0.022, 1.92, (0.0, 0.0, 0.96), stem_m,
        parent=tall_root, r2=0.014, sides=12, bevel=0.006
    )

    tall_leaves = [
        (0.32, 1, -0.02, (1.30, 0.22, 0.58)),
        (0.50, -1, -0.01, (1.22, 0.22, 0.56)),
        (0.68, 1, -0.03, (1.18, 0.20, 0.54)),
        (0.86, -1, -0.02, (1.15, 0.20, 0.52)),
        (1.03, 1, -0.04, (1.08, 0.20, 0.50)),
        (1.18, -1, -0.03, (1.02, 0.18, 0.48)),
        (1.32, 1, -0.03, (0.92, 0.18, 0.44)),
        (1.44, -1, -0.02, (0.84, 0.16, 0.40)),
    ]
    for i, item in enumerate(tall_leaves):
        z, side, yy, sc = item
        _leaf_obj(
            "S5TallLeaf%02d" % i, tall_root,
            (side * 0.115, yy, z),
            (0.10 * side, -side * 0.45, 0.0),
            sc, leaf_a if (i % 2 == 0) else leaf_b
        )

    _bloom(
        "S5TallBloomA", tall_root, (0.00, -0.04, 1.53), 1.44,
        pink, pink_in, center_m, dew_m, tilt=-0.26, yaw=0.02,
        petals=10
    )
    _bloom(
        "S5TallBloomB", tall_root, (0.02, 0.02, 1.80), 0.98,
        coral, coral_in, center_m, dew_m, tilt=-0.22, yaw=-0.10,
        petals=9
    )
    base.ball(
        "S5TallBud", 0.052, (-0.02, 0.05, 1.98), pink,
        parent=tall_root, scale=(0.66, 0.66, 1.35), detail=2
    )

    tall_dew = [
        (0.03, -0.066, 1.54, 0.009),
        (0.12, -0.045, 0.86, 0.008),
    ]
    for i, item in enumerate(tall_dew):
        base.ball(
            "S5TallDew%d" % i, item[3],
            (item[0], item[1], item[2]), dew_m,
            parent=tall_root, scale=(1.0, 0.75, 1.0), detail=1
        )

    # ---------- sparkling drops on petals ----------
    sparkles = []

    gate_spark = [
        (0.124, -0.084, 0.250, 0.010),
        (0.095, -0.064, 0.330, 0.009),
    ]
    for i, item in enumerate(gate_spark):
        sm = base.mat(
            "S5_SparkG%d" % i, "#DDF2FF", rough=0.03, coat=1.0,
            variation=0.0
        )
        node = _find_bsdf(sm)
        if node is not None:
            node.inputs['Transmission Weight'].default_value = 0.85
            node.inputs['IOR'].default_value = 1.33
        ob = base.ball(
            "S5SparkG%d" % i, item[3],
            (item[0], item[1], item[2]), sm,
            parent=gate_root, scale=(1.0, 0.80, 1.0), detail=2
        )
        sparkles.append((ob, node, 0.5 + 0.83 * i, 2.3 + 0.31 * (i % 3)))

    tall_spark = [
        (0.151, -0.069, 1.530, 0.010),
        (0.122, -0.045, 1.619, 0.009),
    ]
    for i, item in enumerate(tall_spark):
        sm = base.mat(
            "S5_SparkT%d" % i, "#DDF2FF", rough=0.03, coat=1.0,
            variation=0.0
        )
        node = _find_bsdf(sm)
        if node is not None:
            node.inputs['Transmission Weight'].default_value = 0.85
            node.inputs['IOR'].default_value = 1.33
        ob = base.ball(
            "S5SparkT%d" % i, item[3],
            (item[0], item[1], item[2]), sm,
            parent=tall_root, scale=(1.0, 0.80, 1.0), detail=2
        )
        sparkles.append((ob, node, 0.9 + 0.77 * i, 2.1 + 0.37 * (i % 3)))

    # ---------- look and local lighting ----------
    lights = base.set_look('golden')
    _aim(lights['fill'], (35.8, -5.6, 3.9), (40.0, 0.70, 1.35))
    _aim(lights['rim'], (37.8, 5.2, 4.5), (40.0, 0.40, 1.35))

    pl.set_only('garden')
    pl.set_dry(0.0)

    # ---------- camera fits ----------
    # Start: just the big wet gate-post flowers, from the left side so Rosie
    # and her cloud sit completely outside the left edge.
    start_fit = _fit_aim(
        (40.60, -4.90, 0.98),
        (40.95, -3.12, 0.85),
        33.0
    )

    # End: ground outside fence 5% of height, Rosie ~38%, ridge ~92%,
    # chimney ~94%, leaving golden sky above the roof. Pickets cover only
    # the lower part of her boots.
    end_fit = _fit_aim(
        (40.00, -7.80, 1.60),
        (40.00, 2.185, 1.053),
        33.78
    )

    start_focus = (40.94, -3.20, 0.96)
    end_focus = (40.00, 0.42, 1.34)

    rosie_cloud = weather.Cloud('S5RosieCloud', kind='rain', size=1.0)
    rosie_rain = weather.Rain('S5RosieRain', width=1.30, depth=1.00)

    def update(t):
        rosie.reset()

        breath = 0.005 * math.sin(t * 1.55 + 0.4)
        rosie.joints['Body'].location = (0.0, 0.0, people.HIP_Z + breath)
        rosie.place(40.0, 0.6, 0.0)

        bl = _blink_at(t, (1.54, 2.98), 0.16)
        expr = 'smile' if t >= 1.30 else 'neutral'
        rosie.face(expr, bl)

        reach = base.ease(t, 0.90, 1.78)
        lean_f = 0.015 + 0.018 * reach + 0.004 * math.sin(t * 1.7 + 0.2)
        lean_s = 0.010 + 0.026 * reach + 0.003 * math.sin(t * 1.3 + 1.0)
        lean_t = 0.030 + 0.050 * reach + 0.004 * math.sin(t * 1.1 + 0.5)
        rosie.lean(lean_f, lean_s, lean_t)

        cm = base.world_matrix(rosie.joints['Chest'])
        chest_q = cm.to_quaternion()
        p0 = cm @ mathutils.Vector((0.455, -0.04, -0.16))

        ant = base.ease(t, 0.55, 0.88) * (1.0 - base.ease(t, 0.88, 1.16))
        p_start = p0 + mathutils.Vector((0.012, -0.012, -0.040)) * ant

        p_touch = mathutils.Vector((40.66, 0.42, 1.37))
        p_hover = p_touch + mathutils.Vector((0.016, -0.010, 0.042))
        p_mid = mathutils.Vector((40.72, 0.34, 1.10))

        wreach = base.ease(t, 0.92, 1.64)
        wdown = base.ease(t, 1.64, 1.92)
        hand_pos = _quad(p_start, p_mid, p_hover, wreach)
        hand_pos = hand_pos * (1.0 - wdown) + p_touch * wdown

        def_pole = chest_q @ mathutils.Vector((0.35, 0.90, -0.15))
        reach_pole = mathutils.Vector((0.60, 0.70, -0.60))
        arm_pole = def_pole * (1.0 - reach) + reach_pole * reach
        rosie.hand('L', hand_pos, pole=arm_pole)

        look_amt = 0.38 * base.ease(t, 0.95, 1.62)
        rosie.look((40.88, 0.35, 1.50), look_amt)

        rosie_cloud.update(t, rosie.top())
        rosie_rain.update(
            t, (40.0, 0.58), 2.50, 0.05, 0.95, 1.30, 1.00
        )

        gate_root.rotation_euler = (
            0.020 * math.sin(t * 1.05 + 0.3),
            0.024 * math.sin(t * 0.85 + 1.1),
            0.012 * math.sin(t * 0.70 + 0.2),
        )
        tall_root.rotation_euler = (
            0.010 * math.sin(t * 0.95 + 0.6),
            0.012 * math.sin(t * 0.82 + 1.9),
            0.0,
        )
        pl.set_flowers_sway(t)

        # camera reveal: hint of flowers first, then rise and pull back
        u = (t - 0.45) / 1.75
        if u < 0.0:
            u = 0.0
        elif u > 1.0:
            u = 1.0
        base.set_camera(cam, start_fit, end_fit, u)

        fw = u * u * (3.0 - 2.0 * u)
        focus_point = _vlerp(start_focus, end_focus, fw)
        base.focus(cam, focus_point, base.lerp(2.1, 5.0, fw))

    return update