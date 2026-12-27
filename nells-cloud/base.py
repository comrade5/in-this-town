import bpy
import bmesh
import math
import mathutils


_MATS = {}
_MESHES = {}
_PART_OFF = set()
_LOOK_OBJS = []
_LOOK_LIGHTS = []


def hexc(h):
    s = str(h).strip()
    if s.startswith('#'):
        s = s[1:]
    if len(s) == 3:
        s = s[0] * 2 + s[1] * 2 + s[2] * 2
    r = int(s[0:2], 16) / 255.0
    g = int(s[2:4], 16) / 255.0
    b = int(s[4:6], 16) / 255.0

    def lin(c):
        if c <= 0.04045:
            return c / 12.92
        return ((c + 0.055) / 1.055) ** 2.4

    return (lin(r), lin(g), lin(b), 1.0)


def _rgb3(h):
    c = hexc(h)
    return (c[0], c[1], c[2])


def mat(name, color, rough=0.8, metallic=0, emission=None, strength=0,
        sss=0, coat=0, sheen=0, bump=None, bump_scale=30, variation=0):
    if name in _MATS:
        return _MATS[name]

    m = bpy.data.materials.new(name)
    nt = m.node_tree
    bsdf = None
    for n in nt.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            bsdf = n
            break

    col = hexc(color)
    bsdf.inputs['Base Color'].default_value = col
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['IOR'].default_value = 1.45
    bsdf.inputs['Alpha'].default_value = 1.0

    if sss > 0.0:
        bsdf.inputs['Subsurface Weight'].default_value = sss
        bsdf.inputs['Subsurface Radius'].default_value = (1.0, 0.35, 0.18)
        bsdf.inputs['Subsurface Scale'].default_value = 0.06

    if coat > 0.0:
        bsdf.inputs['Coat Weight'].default_value = coat
        bsdf.inputs['Coat Roughness'].default_value = 0.06

    if sheen > 0.0:
        bsdf.inputs['Sheen Weight'].default_value = sheen
        bsdf.inputs['Sheen Roughness'].default_value = 0.45

    if strength > 0.0:
        ecol = hexc(emission) if emission is not None else col
        bsdf.inputs['Emission Color'].default_value = ecol
        bsdf.inputs['Emission Strength'].default_value = strength

    if variation > 0.0:
        v = variation
        if v > 1.0:
            v = 1.0
        vtex = nt.nodes.new('ShaderNodeTexNoise')
        vtex.inputs['Scale'].default_value = 4.0
        vtex.inputs['Detail'].default_value = 2.5
        vtex.inputs['Roughness'].default_value = 0.55
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        d = (
            col[0] * (1.0 - 0.18 * v),
            col[1] * (1.0 - 0.18 * v),
            col[2] * (1.0 - 0.18 * v),
            1.0
        )
        l = (
            min(1.0, col[0] * (1.0 + 0.18 * v) + 0.02 * v),
            min(1.0, col[1] * (1.0 + 0.18 * v) + 0.02 * v),
            min(1.0, col[2] * (1.0 + 0.18 * v) + 0.02 * v),
            1.0
        )
        els = ramp.color_ramp.elements
        els[0].position = 0.32
        els[0].color = d
        els[1].position = 0.72
        els[1].color = l
        nt.links.new(vtex.outputs[0], ramp.inputs[0])
        nt.links.new(ramp.outputs[0], bsdf.inputs['Base Color'])

    if bump is not None and bump > 0.0:
        btex = nt.nodes.new('ShaderNodeTexNoise')
        btex.inputs['Scale'].default_value = bump_scale
        btex.inputs['Detail'].default_value = 4.0
        btex.inputs['Roughness'].default_value = 0.55
        bn = nt.nodes.new('ShaderNodeBump')
        bn.inputs['Strength'].default_value = bump
        bn.inputs['Distance'].default_value = 0.02
        nt.links.new(btex.outputs[0], bn.inputs['Height'])
        nt.links.new(bn.outputs[0], bsdf.inputs['Normal'])

    _MATS[name] = m
    return m


def link(obj, parent=None):
    bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
        obj.matrix_parent_inverse = mathutils.Matrix.Identity(4)
    return obj


def _assign_mat(ob, material):
    if material is None:
        return
    me = ob.data
    if me is None:
        return
    if len(me.materials) == 0:
        me.materials.append(None)
    if len(ob.material_slots) > 0:
        slot = ob.material_slots[0]
        slot.link = 'OBJECT'
        slot.material = material


def _add_wn(ob):
    mod = ob.modifiers.new('wn', 'WEIGHTED_NORMAL')
    mod.keep_sharp = True
    mod.weight = 50
    mod.mode = 'FACE_AREA'


def _new_mesh_obj(name, me, loc, material, parent, rot=(0.0, 0.0, 0.0), scale=None):
    ob = bpy.data.objects.new(name, me)
    link(ob, parent)
    ob.location = loc
    ob.rotation_euler = rot
    if scale is not None:
        ob.scale = scale
    _assign_mat(ob, material)
    return ob


def _build_box_mesh(sx, sy, sz, bv, seg):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)

    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    ex = max(xs) - min(xs)
    ey = max(ys) - min(ys)
    ez = max(zs) - min(zs)

    if ex > 1e-8:
        kx = sx / ex
        for v in bm.verts:
            v.co.x *= kx
    if ey > 1e-8:
        ky = sy / ey
        for v in bm.verts:
            v.co.y *= ky
    if ez > 1e-8:
        kz = sz / ez
        for v in bm.verts:
            v.co.z *= kz

    if bv > 1e-5:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=bv,
            segments=seg,
            profile=0.5,
            affect='EDGES',
            clamp_overlap=True
        )

    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new('bx')
    bm.to_mesh(me)
    bm.free()
    me.update()
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(50.0))
    return me


def _build_cyl_mesh(r1, r2, h, sides, bv):
    verts = []
    n = sides
    for i in range(n):
        a = 2.0 * math.pi * i / n
        verts.append((r1 * math.cos(a), r1 * math.sin(a), -h * 0.5))

    apex = r2 <= 1e-5
    top_i = -1
    if apex:
        top_i = len(verts)
        verts.append((0.0, 0.0, h * 0.5))
    else:
        for i in range(n):
            a = 2.0 * math.pi * i / n
            verts.append((r2 * math.cos(a), r2 * math.sin(a), h * 0.5))

    faces = []
    bottom = list(range(n))
    bottom.reverse()
    faces.append(bottom)

    if apex:
        for i in range(n):
            j = (i + 1) % n
            faces.append([i, j, top_i])
    else:
        top = [n + i for i in range(n)]
        faces.append(top)
        for i in range(n):
            j = (i + 1) % n
            faces.append([i, j, n + j, n + i])

    me = bpy.data.meshes.new('cy')
    me.from_pydata(verts, [], faces)
    me.update()

    if bv > 1e-5:
        bm = bmesh.new()
        bm.from_mesh(me)
        rim = []
        for e in bm.edges:
            z0 = e.verts[0].co.z
            z1 = e.verts[1].co.z
            if abs(z0 - z1) < 1e-5 and abs(abs(z0) - h * 0.5) < 1e-4:
                rim.append(e)
        if len(rim) > 0:
            bmesh.ops.bevel(
                bm,
                geom=rim,
                offset=bv,
                segments=2,
                profile=0.5,
                affect='EDGES',
                clamp_overlap=True
            )
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(me)
        bm.free()
        me.update()

    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(55.0))
    return me


def _build_ball_mesh(r, detail):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=int(detail), radius=r)
    me = bpy.data.meshes.new('bl')
    bm.to_mesh(me)
    bm.free()
    me.update()
    me.shade_smooth()
    return me


def box(name, size, loc=(0, 0, 0), mat=None, parent=None, bevel=0.02,
        rot=(0, 0, 0), segments=3):
    sx = abs(size[0])
    sy = abs(size[1])
    sz = abs(size[2])
    mn = min(sx, min(sy, sz))
    bv = 0.0
    if bevel is not None and bevel > 0.0 and mn > 0.0:
        bv = min(bevel, 0.45 * mn)
    seg = max(1, int(segments))

    bx = round(sx, 4)
    by = round(sy, 4)
    bz = round(sz, 4)
    br = round(bv, 4)
    key = ('box', bx, by, bz, br, seg)
    me = _MESHES.get(key)
    if me is None:
        me = _build_box_mesh(bx, by, bz, br, seg)
        _MESHES[key] = me

    ob = _new_mesh_obj(name, me, loc, mat, parent, rot)
    _add_wn(ob)
    return ob


def cyl(name, r, h, loc, mat, parent=None, r2=None, rot=(0, 0, 0),
        sides=24, bevel=0.01):
    rr = abs(r)
    rr2 = rr if r2 is None else abs(r2)
    hh = abs(h)
    n = max(3, int(sides))
    rmin = rr if rr2 <= 1e-5 else min(rr, rr2)
    bv = 0.0
    if bevel is not None and bevel > 0.0 and rmin > 0.0 and hh > 0.0:
        bv = min(bevel, 0.45 * min(rmin, hh * 0.5))

    r1k = round(rr, 4)
    r2k = round(rr2, 4)
    hk = round(hh, 4)
    bk = round(bv, 4)
    key = ('cyl', r1k, r2k, hk, n, bk)
    me = _MESHES.get(key)
    if me is None:
        me = _build_cyl_mesh(r1k, r2k, hk, n, bk)
        _MESHES[key] = me

    ob = _new_mesh_obj(name, me, loc, mat, parent, rot)
    _add_wn(ob)
    return ob


def ball(name, r, loc, mat, parent=None, scale=(1, 1, 1), detail=3):
    rr = round(abs(r), 4)
    det = max(1, int(detail))
    key = ('ball', rr, det)
    me = _MESHES.get(key)
    if me is None:
        me = _build_ball_mesh(rr, det)
        _MESHES[key] = me
    return _new_mesh_obj(name, me, loc, mat, parent, scale=scale)


def mesh(name, verts, faces, mat, parent=None, loc=(0, 0, 0), smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    if smooth:
        me.shade_smooth()
    ob = bpy.data.objects.new(name, me)
    link(ob, parent)
    ob.location = loc
    _assign_mat(ob, mat)
    return ob


def empty(name, loc=(0, 0, 0), parent=None, rot=(0, 0, 0)):
    ob = bpy.data.objects.new(name, None)
    link(ob, parent)
    ob.location = loc
    ob.rotation_euler = rot
    return ob


def _collect_tree(o, out):
    out.append(o)
    for c in o.children:
        _collect_tree(c, out)


def show(obj, on):
    arr = []
    _collect_tree(obj, arr)
    for o in arr:
        if on:
            hid = o in _PART_OFF
            o.hide_render = hid
            o.hide_viewport = hid
        else:
            o.hide_render = True
            o.hide_viewport = True


def show_part(obj, on):
    if on:
        _PART_OFF.discard(obj)
    else:
        _PART_OFF.add(obj)
    obj.hide_render = not on
    obj.hide_viewport = not on


def world_matrix(obj):
    m = obj.matrix_basis.copy()
    cur = obj
    while cur.parent is not None:
        p = cur.parent
        m = p.matrix_basis @ cur.matrix_parent_inverse @ m
        cur = p
    return m


def ease(t, a, b):
    if b == a:
        return 1.0 if t >= b else 0.0
    w = (t - a) / (b - a)
    if w < 0.0:
        w = 0.0
    elif w > 1.0:
        w = 1.0
    return w * w * (3.0 - 2.0 * w)


def lerp(a, b, w):
    return a + (b - a) * w


def pop(t, a, d=0.35):
    if d <= 0.0:
        return 1.0 if t >= a else 0.0
    w = (t - a) / d
    if w <= 0.0:
        return 0.0
    if w >= 1.0:
        return 1.0
    c1 = 1.70158
    c3 = c1 + 1.0
    u = w - 1.0
    return 1.0 + c3 * u * u * u + c1 * u * u


_ARMS_W = {
    'down': 0.27,
    'raised': 0.36,
    'wide': 0.50,
    'cropped': 0.16
}


def person_box(x, y, H=2, arms='down', frm=0, to=1.02, hat=0):
    w = H * _ARMS_W.get(arms, 0.27)
    d = H * 0.2
    y0 = H * frm
    y1 = H * (to + hat)
    pts = []
    for sx in (-w, w):
        for hz in (y0, y1):
            for sy in (-d, d):
                pts.append(mathutils.Vector((x + sx, y + sy, hz)))
    return pts


SHOTS = {
    'wide': {
        'fov': 35, 'down': 9, 'share': 0.25,
        'safe': {'l': 0.06, 'r': 0.06, 't': 0.06, 'b': 0.10}
    },
    'crowd': {
        'fov': 32, 'down': 16,
        'safe': {'l': 0.05, 'r': 0.05, 't': 0.08, 'b': 0.10}
    },
    'full': {
        'fov': 32, 'down': 3, 'share': 0.80,
        'safe': {'l': 0.06, 'r': 0.06, 't': 0.08, 'b': 0.10}
    },
    'two': {
        'fov': 32, 'down': 3,
        'safe': {'l': 0.06, 'r': 0.06, 't': 0.08, 'b': 0.12}
    },
    'medium': {
        'fov': 30, 'down': 2,
        'safe': {'l': 0.06, 'r': 0.06, 't': 0.12, 'b': 0.0}
    },
    'close': {
        'fov': 28, 'down': 0,
        'safe': {'l': 0.08, 'r': 0.08, 't': 0.12, 'b': 0.0}
    },
    'detail': {
        'fov': 28, 'down': 18,
        'safe': {'l': 0.15, 'r': 0.15, 't': 0.20, 'b': 0.20}
    }
}


def crowd_spots(counts, front, spacing=1.2, gap=1.3):
    out = []
    for row in range(len(counts)):
        n = counts[row]
        for i in range(n):
            x = (i - (n - 1) * 0.5) * spacing
            y = front + row * gap
            out.append((x, y))
    return out


class Fit:
    pass


def _make_fit(loc, quat, fov):
    f = Fit()
    f.loc = loc
    f.quat = quat
    f.fov = fov
    return f


def fit_camera(points, shot, yaw=0):
    yaw_deg = shot.get('yaw', yaw)
    down_deg = shot.get('down', 0.0)
    fov = shot.get('fov', 32.0)
    aspect = shot.get('aspect', 9.0 / 16.0)
    safe = shot.get('safe', {'l': 0.06, 'r': 0.06, 't': 0.08, 'b': 0.10})

    ky = math.radians(yaw_deg)
    kd = math.radians(down_deg)

    fwd = mathutils.Vector((
        -math.sin(ky) * math.cos(kd),
        math.cos(ky) * math.cos(kd),
        -math.sin(kd)
    ))
    right = mathutils.Vector((math.cos(ky), math.sin(ky), 0.0))
    up = right.cross(fwd)

    ty = math.tan(math.radians(fov) * 0.5)
    tx = ty * aspect

    R = tx * (1.0 - 2.0 * safe['r'])
    L = tx * (1.0 - 2.0 * safe['l'])
    T = ty * (1.0 - 2.0 * safe['t'])
    B = ty * (1.0 - 2.0 * safe['b'])

    inf = float('inf')
    xr = -inf
    xl = -inf
    yt = -inf
    yb = -inf
    near = inf

    for p in points:
        pv = mathutils.Vector(p)
        a = pv.dot(right)
        b = pv.dot(up)
        c = pv.dot(fwd)
        v = a - R * c
        if v > xr:
            xr = v
        v = -a - L * c
        if v > xl:
            xl = v
        v = b - T * c
        if v > yt:
            yt = v
        v = -b - B * c
        if v > yb:
            yb = v
        if c < near:
            near = c

    if near == inf:
        return _make_fit(
            mathutils.Vector((0.0, -5.0, 1.5)),
            mathutils.Quaternion(),
            fov
        )

    zc = min(-(xr + xl) / (R + L), -(yt + yb) / (T + B))

    share = shot.get('share', 0.0)
    if share is not None and share > 0.0:
        H = shot.get('H', 2.0)
        lim = near - H / (2.0 * ty * share)
        if lim < zc:
            zc = lim

    xc = (xr + R * zc - xl - L * zc) * 0.5
    yc = -yb - B * zc

    loc = right * xc + up * yc + fwd * zc
    nf = -fwd

    m = mathutils.Matrix((
        (right.x, up.x, nf.x, 0.0),
        (right.y, up.y, nf.y, 0.0),
        (right.z, up.z, nf.z, 0.0),
        (0.0, 0.0, 0.0, 1.0)
    ))
    quat = m.to_quaternion()
    return _make_fit(loc, quat, fov)


def set_camera(cam, a, b=None, w=0):
    if b is None:
        b = a
    ww = w
    if ww < 0.0:
        ww = 0.0
    elif ww > 1.0:
        ww = 1.0
    e = ww * ww * (3.0 - 2.0 * ww)

    loc = a.loc + (b.loc - a.loc) * e

    qa = a.quat.copy()
    qb = b.quat.copy()
    dotv = qa.w * qb.w + qa.x * qb.x + qa.y * qb.y + qa.z * qb.z
    if dotv < 0.0:
        qb = mathutils.Quaternion((-qb.w, -qb.x, -qb.y, -qb.z))
    quat = qa.slerp(qb, e)

    fov = a.fov + (b.fov - a.fov) * e

    cam.location = loc
    cam.rotation_mode = 'QUATERNION'
    cam.rotation_quaternion = quat

    cd = cam.data
    cd.sensor_fit = 'VERTICAL'
    cd.angle_y = math.radians(fov)
    cd.clip_start = 0.03
    cd.clip_end = 300.0


def focus(cam, point, fstop=2.8):
    m = world_matrix(cam)
    loc = m.to_translation()
    quat = m.to_quaternion()
    fwd = quat @ mathutils.Vector((0.0, 0.0, -1.0))
    d = mathutils.Vector(point) - loc
    dist = d.dot(fwd)
    if dist < 0.05:
        dist = d.length
    if dist < 0.05:
        dist = 0.05
    cd = cam.data
    cd.dof.use_dof = True
    cd.dof.focus_distance = dist
    cd.dof.aperture_fstop = fstop


_LOOKS = {
    'day': {
        'sky_horizon': '#BFE3F5',
        'sky_mid': '#8CCBEE',
        'sky_zenith': '#4E9FDB',
        'sky': 1.12,
        'world_color': '#b8d9f6',
        'world': 0.54,
        'sun_color': '#fff4e2',
        'sun_energy': 4.2,
        'sun_deg': 2.5,
        'sun_az': 48.0,
        'sun_el': 38.0,
        'fill_color': '#d5e8ff',
        'fill_energy': 288.0,
        'fill_size': 5.0,
        'rim_color': '#ffd79e',
        'rim_energy': 320.0,
        'rim_size': 2.0,
        'exposure': 0.35,
        'look': 'AgX - Punchy'
    },
    'grey': {
        'sky_horizon': '#E2EDF6',
        'sky_mid': '#A8BFD2',
        'sky_zenith': '#6D89A3',
        'sky': 1.0,
        'world_color': '#c8d6e4',
        'world': 0.50,
        'sun_color': '#f2f6ff',
        'sun_energy': 2.4,
        'sun_deg': 14.0,
        'sun_az': 38.0,
        'sun_el': 46.0,
        'fill_color': '#e2ecff',
        'fill_energy': 330.0,
        'fill_size': 6.0,
        'rim_color': '#ffe6c8',
        'rim_energy': 210.0,
        'rim_size': 2.4,
        'exposure': 0.48,
        'look': 'AgX - Punchy'
    },
    'drought': {
        'sky_horizon': '#FBE7B0',
        'sky_mid': '#F4CF94',
        'sky_zenith': '#EDB878',
        'sky': 1.22,
        'world_color': '#f0e4cf',
        'world': 0.50,
        'sun_color': '#ffeed6',
        'sun_energy': 4.6,
        'sun_deg': 3.0,
        'sun_az': 46.0,
        'sun_el': 34.0,
        'fill_color': '#f4ecdf',
        'fill_energy': 269.0,
        'fill_size': 5.0,
        'rim_color': '#ffc48a',
        'rim_energy': 320.0,
        'rim_size': 2.0,
        'exposure': 0.40,
        'look': 'AgX - Punchy'
    },
    'golden': {
        'sky_horizon': '#FFC79A',
        'sky_mid': '#F7B7B0',
        'sky_zenith': '#8CC4EA',
        'sky_h_pos': 0.50,
        'sky_m_pos': 0.525,
        'sky_z_pos': 0.585,
        'sky': 1.20,
        'world_color': '#e4dcd4',
        'world': 0.50,
        'sun_color': '#FFD9A6',
        'sun_energy': 4.6,
        'sun_deg': 2.5,
        'sun_az': 48.0,
        'sun_el': 30.0,
        'fill_color': '#f2ead9',
        'fill_energy': 250.0,
        'fill_size': 5.0,
        'rim_color': '#FFB36E',
        'rim_energy': 340.0,
        'rim_size': 2.0,
        'exposure': 0.42,
        'look': 'AgX - Punchy'
    }
}


def _clear_look():
    for o in list(_LOOK_OBJS):
        try:
            bpy.data.objects.remove(o, do_unlink=True)
        except Exception:
            pass
    for ld in list(_LOOK_LIGHTS):
        try:
            bpy.data.lights.remove(ld)
        except Exception:
            pass
    _LOOK_OBJS.clear()
    _LOOK_LIGHTS.clear()


def _setup_world(cfg):
    scene = bpy.context.scene
    w = scene.world
    if w is None:
        w = bpy.data.worlds.new('LookWorld')
        scene.world = w

    nt = w.node_tree
    nt.nodes.clear()

    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg_cam = nt.nodes.new('ShaderNodeBackground')
    bg_lit = nt.nodes.new('ShaderNodeBackground')
    mix = nt.nodes.new('ShaderNodeMixShader')
    lp = nt.nodes.new('ShaderNodeLightPath')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    mul = nt.nodes.new('ShaderNodeMath')
    add = nt.nodes.new('ShaderNodeMath')
    ramp = nt.nodes.new('ShaderNodeValToRGB')

    mul.operation = 'MULTIPLY'
    mul.inputs[0].default_value = 1.0
    mul.inputs[1].default_value = 0.5
    add.operation = 'ADD'
    add.inputs[0].default_value = 0.0
    add.inputs[1].default_value = 0.5

    els = ramp.color_ramp.elements
    els[0].position = cfg.get('sky_h_pos', 0.5)
    els[0].color = hexc(cfg['sky_horizon'])
    els[1].position = cfg.get('sky_z_pos', 0.66)
    els[1].color = hexc(cfg['sky_zenith'])
    mid = els.new(cfg.get('sky_m_pos', 0.55))
    mid.color = hexc(cfg['sky_mid'])

    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs[2], mul.inputs[0])
    nt.links.new(mul.outputs[0], add.inputs[0])
    nt.links.new(add.outputs[0], ramp.inputs[0])

    nt.links.new(ramp.outputs[0], bg_cam.inputs[0])
    bg_cam.inputs[1].default_value = cfg['sky']
    bg_lit.inputs[0].default_value = hexc(cfg['world_color'])
    bg_lit.inputs[1].default_value = cfg['world']

    nt.links.new(lp.outputs['Is Camera Ray'], mix.inputs[0])
    nt.links.new(bg_lit.outputs[0], mix.inputs[1])
    nt.links.new(bg_cam.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])


def _make_sun(kind, cfg):
    ld = bpy.data.lights.new('LookSun_' + kind, 'SUN')
    ld.color = _rgb3(cfg['sun_color'])
    ld.energy = cfg['sun_energy']
    ld.angle = math.radians(cfg['sun_deg'])
    ld.use_shadow = True

    ob = bpy.data.objects.new(ld.name, ld)
    link(ob)
    ob.visible_camera = False

    az = math.radians(cfg['sun_az'])
    el = math.radians(cfg['sun_el'])
    src = mathutils.Vector((
        math.sin(az) * math.cos(el),
        -math.cos(az) * math.cos(el),
        math.sin(el)
    ))
    ob.location = src * 8.0
    d = (-src).normalized()
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = d.to_track_quat('-Z', 'Y')
    return ob, ld


def _make_rim_sun(kind, cfg):
    ld = bpy.data.lights.new('LookRimSun_' + kind, 'SUN')
    ld.color = _rgb3(cfg['rim_color'])
    ld.energy = 1.0
    ld.angle = math.radians(5.0)
    ld.use_shadow = True

    ob = bpy.data.objects.new(ld.name, ld)
    link(ob)
    ob.visible_camera = False

    az = math.radians(205.0)
    el = math.radians(38.0)
    src = mathutils.Vector((
        math.sin(az) * math.cos(el),
        -math.cos(az) * math.cos(el),
        math.sin(el)
    ))
    ob.location = src * 8.0
    d = (-src).normalized()
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = d.to_track_quat('-Z', 'Y')
    return ob, ld


def _make_area(light_name, hex_col, energy, size, loc, target, shadow, specular=1.0):
    ld = bpy.data.lights.new(light_name, 'AREA')
    ld.color = _rgb3(hex_col)
    ld.energy = energy
    ld.shape = 'DISK'
    ld.size = size
    ld.use_shadow = shadow
    ld.specular_factor = specular

    ob = bpy.data.objects.new(ld.name, ld)
    link(ob)
    ob.visible_camera = False

    locv = mathutils.Vector(loc)
    ob.location = locv
    d = (mathutils.Vector(target) - locv).normalized()
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = d.to_track_quat('-Z', 'Y')
    return ob, ld


def set_look(kind):
    _clear_look()

    cfg = _LOOKS.get(kind)
    if cfg is None:
        cfg = _LOOKS['day']

    _setup_world(cfg)

    scene = bpy.context.scene
    vs = scene.view_settings
    vs.view_transform = 'AgX'
    vs.look = cfg['look']
    vs.exposure = cfg['exposure']

    ee = scene.eevee
    ee.use_raytracing = True
    ee.use_fast_gi = True
    ee.fast_gi_distance = 2.5
    ee.fast_gi_ray_count = 2
    ee.use_shadows = True
    ee.shadow_ray_count = 2
    ee.shadow_step_count = 8
    ee.light_threshold = 0.01

    sun_ob, sun_ld = _make_sun(kind, cfg)

    fill_ob, fill_ld = _make_area(
        'LookFill_' + kind,
        cfg['fill_color'],
        cfg['fill_energy'],
        cfg['fill_size'],
        (-4.2, -5.6, 3.9),
        (0.0, 0.0, 1.15),
        False,
        0.0
    )

    rim_ob, rim_ld = _make_rim_sun(kind, cfg)

    _LOOK_OBJS.extend([sun_ob, fill_ob, rim_ob])
    _LOOK_LIGHTS.extend([sun_ld, fill_ld, rim_ld])

    return {'sun': sun_ob, 'fill': fill_ob, 'rim': rim_ob}