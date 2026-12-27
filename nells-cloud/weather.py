import bpy
import bmesh
import math
import random
from mathutils import Vector
import base

TAU = 2.0 * math.pi

SLANT = math.radians(3.0)
SL_X = math.sin(SLANT)
SL_Z = math.cos(SLANT)

_CLOUD_MESHES = {}
_CLOUD_MATS = {}

_CLOUD_STYLE = {
    'white': {
        'top': '#fcfdff', 'bottom': '#c4d6e9',
        'rough': 0.62, 'sss': 0.34, 'sheen': 0.22,
        'bump': 0.055, 'bump_scale': 18.0,
        'zmin': 0.02, 'zmax': 0.52
    },
    'rain': {
        'top': '#a9bdd5', 'bottom': '#41546c',
        'rough': 0.58, 'sss': 0.20, 'sheen': 0.22,
        'bump': 0.060, 'bump_scale': 18.0,
        'zmin': 0.02, 'zmax': 0.52
    },
    'dry': {
        'top': '#fff1d6', 'bottom': '#dcc79c',
        'rough': 0.78, 'sss': 0.18, 'sheen': 0.14,
        'bump': 0.045, 'bump_scale': 22.0,
        'zmin': 0.02, 'zmax': 0.52
    }
}


def _seed_from_name(name):
    s = 0
    for i, ch in enumerate(name):
        s = (s * 131 + ord(ch) * (i + 7) + 17) % 1000003
    return s


def _phase_from_name(name):
    return (_seed_from_name(name) % 1000) / 1000.0 * TAU


def _set_alpha(mat, alpha):
    mat.surface_render_method = 'BLENDED'
    for n in mat.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            n.inputs['Alpha'].default_value = alpha
    return mat


def _mesh_obj(name, verts, faces, mats, parent=None, loc=(0.0, 0.0, 0.0),
              smooth=False, face_mats=None):
    me = bpy.data.meshes.new(name + "_mesh")
    me.from_pydata(verts, [], faces)
    me.update()
    if smooth:
        me.shade_smooth()
    obj = bpy.data.objects.new(name, me)
    base.link(obj, parent)
    obj.location = loc
    for m in mats:
        me.materials.append(m)
    if face_mats is not None:
        for i, p in enumerate(me.polygons):
            p.material_index = face_mats[i]
    return obj


def _cyl_between(name, p1, p2, r, mat, parent=None, sides=12, bevel=0.006):
    v1 = Vector(p1)
    v2 = Vector(p2)
    d = v2 - v1
    length = d.length
    if length < 0.0001:
        length = 0.0001
        d = Vector((0.0, 0.0, 1.0))
    mid = (v1 + v2) * 0.5
    z = Vector((0.0, 0.0, 1.0))
    rot = z.rotation_difference(d.normalized()).to_euler()
    return base.cyl(
        name, r, length, (mid.x, mid.y, mid.z), mat, parent=parent,
        rot=(rot.x, rot.y, rot.z), sides=sides, bevel=bevel
    )


def _set_first_mat(obj, mat):
    me = obj.data
    if len(me.materials) == 0:
        me.materials.append(mat)
    else:
        me.materials[0] = mat


def _cloud_material(kind):
    m = _CLOUD_MATS.get(kind)
    if m is not None:
        return m

    cfg = _CLOUD_STYLE[kind]
    m = bpy.data.materials.new('cloud_' + kind + '_gradient')
    nt = m.node_tree

    bsdf = None
    for n in nt.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            bsdf = n
            break

    bsdf.inputs['Base Color'].default_value = base.hexc(cfg['top'])
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Roughness'].default_value = cfg['rough']
    bsdf.inputs['IOR'].default_value = 1.45
    bsdf.inputs['Alpha'].default_value = 1.0

    bsdf.inputs['Subsurface Weight'].default_value = cfg['sss']
    bsdf.inputs['Subsurface Radius'].default_value = (0.75, 0.85, 1.0)
    bsdf.inputs['Subsurface Scale'].default_value = 0.07

    bsdf.inputs['Sheen Weight'].default_value = cfg['sheen']
    bsdf.inputs['Sheen Roughness'].default_value = 0.45

    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    sub = nt.nodes.new('ShaderNodeMath')
    sub.operation = 'SUBTRACT'
    sub.inputs[1].default_value = cfg['zmin']
    mul = nt.nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    mul.inputs[1].default_value = 1.0 / (cfg['zmax'] - cfg['zmin'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')

    els = ramp.color_ramp.elements
    els[0].position = 0.0
    els[0].color = base.hexc(cfg['bottom'])
    els[1].position = 1.0
    els[1].color = base.hexc(cfg['top'])

    nt.links.new(tc.outputs['Object'], sep.inputs[0])
    nt.links.new(sep.outputs[2], sub.inputs[0])
    nt.links.new(sub.outputs[0], mul.inputs[0])
    nt.links.new(mul.outputs[0], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bsdf.inputs['Base Color'])

    if cfg['bump'] > 0.0:
        ntex = nt.nodes.new('ShaderNodeTexNoise')
        ntex.inputs['Scale'].default_value = cfg['bump_scale']
        ntex.inputs['Detail'].default_value = 3.0
        ntex.inputs['Roughness'].default_value = 0.55
        bmp = nt.nodes.new('ShaderNodeBump')
        bmp.inputs['Strength'].default_value = cfg['bump']
        bmp.inputs['Distance'].default_value = 0.02
        nt.links.new(ntex.outputs[0], bmp.inputs['Height'])
        nt.links.new(bmp.outputs[0], bsdf.inputs['Normal'])

    _CLOUD_MATS[kind] = m
    return m


def _cloud_mesh(kind):
    me = _CLOUD_MESHES.get(kind)
    if me is not None:
        return me

    elems = [
        ((0.00, 0.00, 0.25), 0.30),
        ((-0.26, 0.02, 0.23), 0.24),
        ((0.26, -0.02, 0.23), 0.24),
        ((-0.12, -0.11, 0.31), 0.22),
        ((0.12, 0.11, 0.32), 0.22),
        ((0.00, -0.01, 0.39), 0.20),
        ((-0.35, 0.00, 0.19), 0.16),
        ((0.35, 0.00, 0.19), 0.16),
        ((0.02, -0.18, 0.24), 0.17),
        ((-0.04, 0.18, 0.24), 0.17),
        ((-0.18, 0.00, 0.16), 0.18),
        ((0.18, 0.00, 0.16), 0.18),
        ((0.00, 0.00, 0.15), 0.20),
    ]

    mb = bpy.data.metaballs.new('cl_meta_' + kind)
    mb.resolution = 0.035
    mb.render_resolution = 0.035
    mb.threshold = 0.60
    for co, rad in elems:
        e = mb.elements.new()
        e.co = co
        e.radius = rad
        e.stiffness = 2.0

    mob = bpy.data.objects.new('cl_meta_obj_' + kind, mb)
    base.link(mob)
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    ev = mob.evaluated_get(deps)
    me = bpy.data.meshes.new_from_object(ev)

    bpy.data.objects.remove(mob, do_unlink=True)
    bpy.data.metaballs.remove(mb)

    xs = [v.co.x for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    zs = [v.co.z for v in me.vertices]
    minx = min(xs)
    maxx = max(xs)
    miny = min(ys)
    maxy = max(ys)
    minz = min(zs)
    maxz = max(zs)

    cx = (minx + maxx) * 0.5
    cy = (miny + maxy) * 0.5
    sx = 0.95 / max(0.0001, maxx - minx)
    sy = 0.62 / max(0.0001, maxy - miny)
    sz = 0.50 / max(0.0001, maxz - minz)

    for v in me.vertices:
        x = (v.co.x - cx) * sx
        y = (v.co.y - cy) * sy
        z = 0.02 + (v.co.z - minz) * sz
        if z < 0.14:
            dz = z - 0.02
            if dz < 0.0:
                dz = 0.0
            z = 0.02 + (dz * dz) / 0.12
        v.co = (x, y, z)

    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(me)
    bm.free()

    me.update()
    me.shade_smooth()
    me.name = 'cloud_' + kind + '_fused'

    cm = _cloud_material(kind)
    if len(me.materials) == 0:
        me.materials.append(cm)
    else:
        me.materials[0] = cm

    _CLOUD_MESHES[kind] = me
    return me


class CloudObj:
    def update(self, t, over, bob=1.0, grow=1.0):
        g = grow
        if g < 0.0:
            g = 0.0
        if g <= 0.001:
            base.show(self.obj, False)
            return

        base.show(self.obj, True)

        ph = self.phase
        b = bob
        sx = 0.055 * math.sin(t * 0.70 + ph) * b
        sy = 0.035 * math.sin(t * 0.53 + ph * 1.7) * b
        sz = 0.045 * math.sin(t * 1.15 + ph * 0.6) * b

        self.obj.location = (
            over[0] + sx,
            over[1] + sy,
            over[2] + 0.45 + sz
        )
        s = self.size * self.kind_scale * g
        self.obj.scale = (s, s, s * self.kind_z)
        self.obj.rotation_euler = (
            0.020 * math.sin(t * 0.31 + ph),
            0.020 * math.sin(t * 0.27 + ph * 1.3),
            0.050 * math.sin(t * 0.37 + ph * 0.7) * b
        )


def Cloud(name, kind='white', size=1.0):
    if kind == 'rain':
        kind_scale = 1.05
        kind_z = 1.08
    elif kind == 'dry':
        kind_scale = 0.45
        kind_z = 0.70
    else:
        kind = 'white'
        kind_scale = 1.0
        kind_z = 1.0

    root = base.empty(name)
    me = _cloud_mesh(kind)
    cob = bpy.data.objects.new(name + "_cloud", me)
    base.link(cob, root)

    base.show(root, True)

    obj = CloudObj()
    obj.obj = root
    obj.size = float(size)
    obj.kind_scale = kind_scale
    obj.kind_z = kind_z
    obj.phase = _phase_from_name(name)
    obj.kind = kind
    return obj


class RainObj:
    def update(self, t, center, top_z, ground_z=0.0, amount=1.0,
               width=None, depth=None):
        if amount <= 0.0001:
            base.show(self.obj, False)
            return

        base.show(self.obj, True)

        amt = amount
        if amt < 0.0:
            amt = 0.0
        if amt > 1.0:
            amt = 1.0

        w = self.width if width is None else width
        d = self.depth if depth is None else depth
        self.obj.location = (center[0], center[1], 0.0)

        height = top_z - ground_z
        n_streaks = self.n_streaks
        n_splash = self.n_splash
        vis_streaks = int(round(amt * n_streaks))
        vis_splash = int(round(amt * n_splash))

        enter = 0.10
        z_start = top_z + enter
        travel = z_start - ground_z
        if travel < 0.05:
            travel = 0.05
        rate = 5.0 / travel

        me = self.streak_obj.data
        verts = me.vertices

        for i in range(n_streaks):
            b = i * 14
            lx = self.s_lx[i] * w
            ly = self.s_ly[i] * d

            if self.s_rank[i] >= vis_streaks or height <= 0.05:
                for k in range(14):
                    verts[b + k].co = (lx, ly, ground_z)
                continue

            p = (self.s_off[i] + t * rate) % 1.0
            z_top = z_start - p * travel
            if z_top > z_start:
                z_top = z_start

            z_bot = z_top - self.s_len[i]
            if z_bot < ground_z:
                z_bot = ground_z

            L = z_top - z_bot
            if L < 0.008:
                for k in range(14):
                    verts[b + k].co = (lx, ly, ground_z)
                continue

            r = self.s_r[i]
            cap = r
            if L < 4.0 * r:
                cap = L * 0.25

            verts[b + 0].co = (lx, ly, z_bot)

            along = cap
            for k in range(6):
                ang = TAU * k / 6.0
                cu = r * math.cos(ang)
                sv = r * math.sin(ang)
                x = lx + SL_X * along + SL_Z * cu
                y = ly + sv
                z = z_bot + SL_Z * along - SL_X * cu
                verts[b + 1 + k].co = (x, y, z)

            along = L - cap
            if along < 0.0:
                along = 0.0
            for k in range(6):
                ang = TAU * k / 6.0
                cu = r * math.cos(ang)
                sv = r * math.sin(ang)
                x = lx + SL_X * along + SL_Z * cu
                y = ly + sv
                z = z_bot + SL_Z * along - SL_X * cu
                verts[b + 7 + k].co = (x, y, z)

            verts[b + 13].co = (lx + SL_X * L, ly, z_bot + SL_Z * L)

        me.update()

        sme = self.splash_obj.data
        sverts = sme.vertices
        seg = self.splash_segs

        for j in range(n_splash):
            b = j * 50
            lx = self.sp_lx[j] * w
            ly = self.sp_ly[j] * d

            if j >= vis_splash or height <= 0.05:
                for k in range(50):
                    sverts[b + k].co = (lx, ly, ground_z)
                continue

            src = self.sp_src[j]
            ps = (self.s_off[src] + t * rate) % 1.0
            p_hit = 1.0 - self.s_len[src] / travel
            if p_hit < 0.0:
                p_hit = 0.0
            p = (ps - p_hit) % 1.0

            fade = 1.0 - p
            r = self.sp_rad[j] * (0.18 + 0.82 * p)
            th = 0.006 * (fade ** 0.6) * (0.25 + 0.75 * math.sin(math.pi * p))
            if th < 0.0:
                th = 0.0
            crown = 0.010 * math.sin(math.pi * p)
            z0 = ground_z + 0.0025

            for k in range(seg):
                ang = TAU * k / seg
                ca = math.cos(ang)
                sa = math.sin(ang)
                inner_r = r - th * 0.5
                if inner_r < 0.0:
                    inner_r = 0.0
                outer_r = r + th * 0.5
                wave = 0.55 + 0.45 * math.cos(4.0 * ang + j * 0.8)
                z_in = z0 + crown * 0.25 * wave
                z_out = z0 + crown * wave
                sverts[b + 2 * k].co = (lx + inner_r * ca, ly + inner_r * sa, z_in)
                sverts[b + 2 * k + 1].co = (lx + outer_r * ca, ly + outer_r * sa, z_out)

            if p < 0.66:
                q = p / 0.66
                for dk in range(3):
                    di = j * 3 + dk
                    angd = self.sp_ang[di]
                    dist = self.sp_spd[di] * q
                    cx = lx + math.cos(angd) * dist
                    cy = ly + math.sin(angd) * dist
                    cz = ground_z + 0.004 + 0.038 * math.sin(math.pi * q)
                    rr = self.sp_dr[di] * (0.15 + 0.85 * math.sin(math.pi * q))
                    db = b + 32 + dk * 6
                    sverts[db + 0].co = (cx, cy, cz + rr)
                    sverts[db + 1].co = (cx, cy, cz - rr)
                    sverts[db + 2].co = (cx + rr, cy, cz)
                    sverts[db + 3].co = (cx - rr, cy, cz)
                    sverts[db + 4].co = (cx, cy + rr, cz)
                    sverts[db + 5].co = (cx, cy - rr, cz)
            else:
                for dk in range(3):
                    db = b + 32 + dk * 6
                    for k in range(6):
                        sverts[db + k].co = (lx, ly, ground_z)

        sme.update()


def Rain(name, width=1.0, depth=0.8):
    root = base.empty(name)
    rnd = random.Random(_seed_from_name(name))

    n_streaks = 130
    n_splash = 14
    cols = 13
    rows = 10

    s_lx = []
    s_ly = []
    s_off = []
    s_len = []
    s_r = []
    s_rank = []

    for i in range(n_streaks):
        col = i % cols
        row = i // cols
        jx = rnd.random() - 0.5
        jy = rnd.random() - 0.5
        lx = ((col + 0.5 + 0.60 * jx) / cols) - 0.5
        ly = ((row + 0.5 + 0.60 * jy) / rows) - 0.5
        s_lx.append(lx)
        s_ly.append(ly)

        perm = (i * 37 + 11) % n_streaks
        s_off.append((perm + rnd.random()) / n_streaks)
        s_len.append(0.12 + 0.12 * rnd.random())
        s_r.append((0.007 + 0.004 * rnd.random()) * 0.5)
        s_rank.append((i * 53 + 7) % n_streaks)

    sp_src = []
    sp_lx = []
    sp_ly = []
    sp_rad = []
    sp_ang = []
    sp_spd = []
    sp_dr = []

    for j in range(n_splash):
        src = (j * 9 + 5) % n_streaks
        sp_src.append(src)
        sp_lx.append(s_lx[src])
        sp_ly.append(s_ly[src])
        sp_rad.append(0.030 + 0.030 * rnd.random())
        for k in range(3):
            sp_ang.append(rnd.random() * TAU)
            sp_spd.append(0.028 + 0.032 * rnd.random())
            sp_dr.append(0.0055 + 0.0030 * rnd.random())

    streak_mat = base.mat(
        'rain_streak_thin', '#dceeff', rough=0.22,
        emission='#b8ddff', strength=0.45
    )
    _set_alpha(streak_mat, 0.55)

    splash_mat = base.mat(
        'rain_splash_small', '#d8eeff', rough=0.18,
        emission='#bfe5ff', strength=0.50
    )
    _set_alpha(splash_mat, 0.62)

    streak_verts = []
    streak_faces = []
    for i in range(n_streaks):
        b = i * 14
        for k in range(14):
            streak_verts.append((0.0, 0.0, 0.0))
        for k in range(6):
            kn = (k + 1) % 6
            streak_faces.append((b + 0, b + 1 + kn, b + 1 + k))
            streak_faces.append((b + 1 + k, b + 1 + kn, b + 7 + kn, b + 7 + k))
            streak_faces.append((b + 13, b + 7 + k, b + 7 + kn))

    streak_obj = _mesh_obj(
        name + "_streaks", streak_verts, streak_faces,
        [streak_mat], parent=root, smooth=True
    )

    splash_segs = 16
    splash_verts = []
    splash_faces = []
    for j in range(n_splash):
        b = j * 50
        for k in range(50):
            splash_verts.append((0.0, 0.0, 0.0))
        for k in range(splash_segs):
            kn = (k + 1) % splash_segs
            splash_faces.append((b + 2 * k, b + 2 * k + 1, b + 2 * kn + 1, b + 2 * kn))
        for dk in range(3):
            db = b + 32 + dk * 6
            splash_faces.append((db + 0, db + 2, db + 4))
            splash_faces.append((db + 0, db + 4, db + 3))
            splash_faces.append((db + 0, db + 3, db + 5))
            splash_faces.append((db + 0, db + 5, db + 2))
            splash_faces.append((db + 1, db + 4, db + 2))
            splash_faces.append((db + 1, db + 3, db + 4))
            splash_faces.append((db + 1, db + 5, db + 3))
            splash_faces.append((db + 1, db + 2, db + 5))

    splash_obj = _mesh_obj(
        name + "_splash", splash_verts, splash_faces,
        [splash_mat], parent=root, smooth=True
    )

    base.show(root, True)

    obj = RainObj()
    obj.obj = root
    obj.width = float(width)
    obj.depth = float(depth)
    obj.n_streaks = n_streaks
    obj.n_splash = n_splash
    obj.splash_segs = splash_segs
    obj.streak_obj = streak_obj
    obj.splash_obj = splash_obj
    obj.s_lx = s_lx
    obj.s_ly = s_ly
    obj.s_off = s_off
    obj.s_len = s_len
    obj.s_r = s_r
    obj.s_rank = s_rank
    obj.sp_src = sp_src
    obj.sp_lx = sp_lx
    obj.sp_ly = sp_ly
    obj.sp_rad = sp_rad
    obj.sp_ang = sp_ang
    obj.sp_spd = sp_spd
    obj.sp_dr = sp_dr
    return obj


class PuddleObj:
    def place(self, x, y, z=0.012, v=1.0):
        self.v = v
        self.obj.location = (x, y, z)
        s = v if v > 0.001 else 0.001
        self.obj.scale = (s, s, 1.0)
        base.show(self.obj, v > 0.001)

    def update(self, t):
        if self.v <= 0.001:
            base.show(self.obj, False)
            return

        base.show(self.obj, True)

        me = self.ripple_obj.data
        verts = me.vertices
        seg = self.ripple_segs
        rings = self.ripple_rings
        rad = self.radius

        for i in range(rings):
            b = i * seg * 2
            p = (t * 0.55 + i / float(rings) + self.phase) % 1.0
            r = rad * (0.14 + 0.56 * p)
            fade = 1.0 - p
            th = rad * 0.022 * fade * (0.28 + 0.72 * math.sin(math.pi * p))
            if th < 0.0:
                th = 0.0
            z = 0.0050
            for k in range(seg):
                ang = TAU * k / seg
                ca = math.cos(ang)
                sa = math.sin(ang)
                inner_r = r - th * 0.5
                if inner_r < 0.0:
                    inner_r = 0.0
                outer_r = r + th * 0.5
                verts[b + 2 * k].co = (inner_r * ca, inner_r * sa, z)
                verts[b + 2 * k + 1].co = (outer_r * ca, outer_r * sa, z)

        me.update()


def Puddle(name, radius=0.6):
    root = base.empty(name)

    puddle_mat = base.mat(
        'puddle_dark_water', '#1c2c38', rough=0.03, metallic=0.10,
        coat=0.55, variation=0.06, bump=0.012, bump_scale=12
    )

    seg = 64
    rnd = random.Random(_seed_from_name(name))
    p2 = rnd.random() * TAU
    p3 = rnd.random() * TAU
    p4 = rnd.random() * TAU
    p5 = rnd.random() * TAU

    ring_xy = []
    for k in range(seg):
        a = TAU * k / seg
        rr = 1.0
        rr += 0.090 * math.sin(2.0 * a + p2)
        rr += 0.065 * math.sin(3.0 * a + p3)
        rr += 0.045 * math.sin(4.0 * a + p4)
        rr += 0.030 * math.sin(5.0 * a + p5)
        r = radius * rr
        ring_xy.append((r * math.cos(a), r * math.sin(a)))

    verts = [(0.0, 0.0, 0.004)]
    for x, y in ring_xy:
        verts.append((x, y, 0.004))
    for x, y in ring_xy:
        verts.append((x, y, 0.0))
    bottom_center = len(verts)
    verts.append((0.0, 0.0, 0.0))

    faces = []
    for k in range(seg):
        kn = (k + 1) % seg
        faces.append((0, 1 + k, 1 + kn))
    for k in range(seg):
        kn = (k + 1) % seg
        top_i = 1 + k
        top_n = 1 + kn
        bot_i = 1 + seg + k
        bot_n = 1 + seg + kn
        faces.append((top_i, bot_i, bot_n, top_n))
    for k in range(seg):
        kn = (k + 1) % seg
        faces.append((bottom_center, 1 + seg + kn, 1 + seg + k))

    disc_obj = _mesh_obj(
        name + "_disc", verts, faces, [puddle_mat],
        parent=root, smooth=False
    )

    ripple_segs = 48
    ripple_rings = 3
    rverts = []
    rfaces = []
    for i in range(ripple_rings * ripple_segs * 2):
        rverts.append((0.0, 0.0, 0.0))
    for i in range(ripple_rings):
        b = i * ripple_segs * 2
        for k in range(ripple_segs):
            kn = (k + 1) % ripple_segs
            rfaces.append((b + 2 * k, b + 2 * k + 1, b + 2 * kn + 1, b + 2 * kn))

    ripple_mat = base.mat(
        'puddle_ripple_soft', '#cfe6f2', rough=0.12,
        emission='#cfe6f2', strength=0.30
    )
    _set_alpha(ripple_mat, 0.34)

    ripple_obj = _mesh_obj(
        name + "_ripples", rverts, rfaces, [ripple_mat],
        parent=root, smooth=True
    )

    base.show(root, True)

    obj = PuddleObj()
    obj.obj = root
    obj.radius = float(radius)
    obj.phase = _phase_from_name(name)
    obj.disc_obj = disc_obj
    obj.ripple_obj = ripple_obj
    obj.ripple_segs = ripple_segs
    obj.ripple_rings = ripple_rings
    obj.v = 1.0
    return obj


def _make_canopy(root, name, mat):
    seg = 16
    thickness = 0.012
    z_rim = 0.950
    dome_h = 0.350
    z_apex = z_rim + dome_h

    fr = [0.20, 0.42, 0.64, 0.84, 1.0]
    ring_pts = []

    for ri, f in enumerate(fr):
        ring = []
        for j in range(seg):
            a = TAU * j / seg
            r = 0.75 * f
            z = z_rim + dome_h * (1.0 - (f ** 1.8))
            if ri == len(fr) - 1:
                if j % 2 == 1:
                    r = 0.75 * 0.91
                    z = z_rim + 0.020
                else:
                    r = 0.75
                    z = z_rim
            elif ri == len(fr) - 2:
                if j % 2 == 1:
                    r *= 0.975
                    z += 0.004
            ring.append((r * math.cos(a), r * math.sin(a), z))
        ring_pts.append(ring)

    verts = [(0.0, 0.0, z_apex)]
    for ring in ring_pts:
        for p in ring:
            verts.append(p)

    bot_off = len(verts)
    verts.append((0.0, 0.0, z_apex - thickness))
    for ring in ring_pts:
        for p in ring:
            verts.append((p[0], p[1], p[2] - thickness))

    faces = []
    for j in range(seg):
        jn = (j + 1) % seg
        faces.append((0, 1 + j, 1 + jn))

    for i in range(len(fr) - 1):
        for j in range(seg):
            jn = (j + 1) % seg
            a = 1 + i * seg + j
            b = 1 + (i + 1) * seg + j
            c = 1 + (i + 1) * seg + jn
            d = 1 + i * seg + jn
            faces.append((a, b, c, d))

    for j in range(seg):
        jn = (j + 1) % seg
        faces.append((bot_off, bot_off + 1 + jn, bot_off + 1 + j))

    for i in range(len(fr) - 1):
        for j in range(seg):
            jn = (j + 1) % seg
            a = bot_off + 1 + i * seg + j
            b = bot_off + 1 + (i + 1) * seg + j
            c = bot_off + 1 + (i + 1) * seg + jn
            d = bot_off + 1 + i * seg + jn
            faces.append((a, d, c, b))

    li = len(fr) - 1
    for j in range(seg):
        jn = (j + 1) % seg
        top_i = 1 + li * seg + j
        top_n = 1 + li * seg + jn
        bot_i = bot_off + 1 + li * seg + j
        bot_n = bot_off + 1 + li * seg + jn
        faces.append((top_i, bot_i, bot_n, top_n))

    ob = _mesh_obj(
        name + "_canopy", verts, faces, [mat],
        parent=root, smooth=True
    )
    ob.data.set_sharp_from_angle(angle=math.radians(55.0))
    return ob


def umbrella(name, color='#d94b4b'):
    root = base.empty(name)

    colkey = color.replace('#', '')
    canopy_mat = base.mat(
        'umbrella_canopy_' + colkey, color, rough=0.55, sheen=0.35,
        coat=0.15, bump=0.03, bump_scale=30, variation=0.10
    )
    metal_mat = base.mat('umbrella_metal', '#777b82', rough=0.35, metallic=0.80)
    wood_mat = base.mat(
        'umbrella_handle', '#5a3a24', rough=0.50,
        bump=0.12, bump_scale=25, variation=0.20
    )
    rib_mat = base.mat('umbrella_rib', '#3b3f46', rough=0.40, metallic=0.55)

    _make_canopy(root, name, canopy_mat)

    fr = [0.0, 0.30, 0.58, 0.82, 1.0]
    for k in range(8):
        a = TAU * k / 8.0
        ca = math.cos(a)
        sa = math.sin(a)
        pts = []
        for f in fr:
            r = 0.75 * f
            z = 0.950 + 0.350 * (1.0 - (f ** 1.8)) - 0.014
            pts.append((r * ca, r * sa, z))
        for i in range(len(pts) - 1):
            _cyl_between(
                name + "_rib" + str(k) + "_" + str(i),
                pts[i], pts[i + 1], 0.007, rib_mat,
                parent=root, sides=8, bevel=0.002
            )

    base.cyl(
        name + "_shaft", 0.018, 1.28, (0.0, 0.0, 0.64),
        metal_mat, parent=root, sides=16, bevel=0.004
    )
    base.ball(
        name + "_finial", 0.025, (0.0, 0.0, 1.315),
        metal_mat, parent=root, scale=(1.0, 1.0, 0.8), detail=2
    )

    handle_pts = [
        (0.000, 0.0, 0.040),
        (0.000, 0.0, -0.060),
        (0.015, 0.0, -0.120),
        (0.060, 0.0, -0.160),
        (0.115, 0.0, -0.145),
        (0.135, 0.0, -0.100),
    ]
    for i in range(len(handle_pts) - 1):
        _cyl_between(
            name + "_handle" + str(i), handle_pts[i], handle_pts[i + 1],
            0.024, wood_mat, parent=root, sides=12, bevel=0.006
        )

    base.show(root, True)
    return root


class PotObj:
    def set_bloom(self, v):
        if v < 0.0:
            v = 0.0
        if v > 1.0:
            v = 1.0

        a = 1.0 - v

        self.p1.rotation_euler = (0.0, 0.55 * a, 0.0)
        self.p2.rotation_euler = (0.0, 0.65 * a, 0.0)
        self.p3.rotation_euler = (0.0, 0.55 * a, 0.0)

        leaf_angle = -0.35 + 1.25 * a
        for pivot, side in self.leaf_pivots:
            pivot.rotation_euler = (0.0, side * leaf_angle, 0.0)

        s = 0.18 + 0.82 * v
        self.flower_pivot.scale = (s, s, s)
        tilt = math.radians(45.0) * v
        self.flower_pivot.rotation_euler = (tilt, 0.60 * a, 0.0)

        happy = v > 0.35
        stem_mat = self.stem_green if happy else self.stem_brown
        leaf_mat = self.leaf_green if happy else self.leaf_brown
        petal_mat = self.petal_happy if happy else self.petal_sad

        for seg in self.stem_segs:
            _set_first_mat(seg, stem_mat)
        for leaf in self.leaves:
            _set_first_mat(leaf, leaf_mat)
        for petal in self.petals:
            _set_first_mat(petal, petal_mat)

    def update(self, t):
        return


def Pot(name, color='#ff6fa8'):
    root = base.empty(name)

    pot_mat = base.mat(
        'pot_terracotta', '#c46a3f', rough=0.75,
        bump=0.12, bump_scale=25, variation=0.15
    )
    soil_mat = base.mat(
        'pot_soil', '#3a2618', rough=0.95,
        bump=0.20, bump_scale=30, variation=0.10
    )
    stem_green = base.mat(
        'pot_stem_green', '#3e7a2e', rough=0.70,
        bump=0.10, bump_scale=30, variation=0.12
    )
    stem_brown = base.mat(
        'pot_stem_brown', '#7a5a32', rough=0.90,
        bump=0.12, bump_scale=30, variation=0.12
    )
    leaf_green = base.mat(
        'pot_leaf_green', '#4f9a3a', rough=0.65, sheen=0.20,
        bump=0.08, bump_scale=30, variation=0.15
    )
    leaf_brown = base.mat(
        'pot_leaf_brown', '#8a6a3a', rough=0.90,
        bump=0.10, bump_scale=30, variation=0.15
    )

    colkey = color.replace('#', '')
    petal_happy = base.mat(
        'pot_petal_' + colkey, color, rough=0.45, sheen=0.50,
        coat=0.20, variation=0.15, bump=0.02, bump_scale=30
    )
    petal_sad = base.mat(
        'pot_petal_sad', '#8a6a3a', rough=0.85,
        bump=0.10, bump_scale=30, variation=0.15
    )
    center_mat = base.mat(
        'pot_flower_center', '#e8b93a', rough=0.60,
        bump=0.08, bump_scale=30, variation=0.12
    )

    base.cyl(
        name + "_body", 0.095, 0.20, (0.0, 0.0, 0.10),
        pot_mat, parent=root, r2=0.12, sides=24, bevel=0.012
    )
    base.cyl(
        name + "_rim", 0.13, 0.035, (0.0, 0.0, 0.2175),
        pot_mat, parent=root, sides=24, bevel=0.012
    )
    base.cyl(
        name + "_soil", 0.115, 0.020, (0.0, 0.0, 0.226),
        soil_mat, parent=root, sides=24, bevel=0.005
    )

    soil_top = 0.236
    seg_len = 0.13

    p1 = base.empty(name + "_p1", loc=(0.0, 0.0, soil_top), parent=root)
    seg1 = base.cyl(
        name + "_seg1", 0.012, seg_len, (0.0, 0.0, seg_len * 0.5),
        stem_green, parent=p1, r2=0.010, sides=12, bevel=0.004
    )

    p2 = base.empty(name + "_p2", loc=(0.0, 0.0, seg_len), parent=p1)
    seg2 = base.cyl(
        name + "_seg2", 0.011, seg_len, (0.0, 0.0, seg_len * 0.5),
        stem_green, parent=p2, r2=0.009, sides=12, bevel=0.004
    )

    p3 = base.empty(name + "_p3", loc=(0.0, 0.0, seg_len), parent=p2)
    seg3 = base.cyl(
        name + "_seg3", 0.010, seg_len, (0.0, 0.0, seg_len * 0.5),
        stem_green, parent=p3, r2=0.008, sides=12, bevel=0.004
    )

    flower_pivot = base.empty(
        name + "_flower_pivot", loc=(0.0, 0.0, seg_len), parent=p3
    )

    leaf_pivots = []
    leaves = []
    leaf_specs = [
        (p1, 0.060, 1.0),
        (p1, 0.095, -1.0),
        (p2, 0.055, 1.0),
        (p2, 0.090, -1.0),
    ]
    for i, item in enumerate(leaf_specs):
        parent_pivot, zloc, side = item
        lp = base.empty(
            name + "_leafpivot" + str(i),
            loc=(0.0, 0.0, zloc), parent=parent_pivot
        )
        leaf = base.ball(
            name + "_leaf" + str(i), 0.070,
            (0.065 * side, 0.0, 0.0), leaf_green,
            parent=lp, scale=(1.0, 0.45, 0.32), detail=2
        )
        leaf_pivots.append((lp, side))
        leaves.append(leaf)

    petals = []
    n_petals = 8
    for k in range(n_petals):
        ang = TAU * k / n_petals
        px = 0.052 * math.cos(ang)
        py = 0.052 * math.sin(ang)
        petal = base.ball(
            name + "_petal" + str(k), 0.046,
            (px, py, 0.0), petal_happy,
            parent=flower_pivot, scale=(1.15, 0.62, 0.30), detail=3
        )
        petal.rotation_euler = (0.0, 0.0, ang)
        petals.append(petal)

    base.ball(
        name + "_center", 0.030, (0.0, 0.0, 0.012),
        center_mat, parent=flower_pivot, scale=(1.0, 1.0, 0.62), detail=3
    )

    base.show(root, True)

    obj = PotObj()
    obj.obj = root
    obj.p1 = p1
    obj.p2 = p2
    obj.p3 = p3
    obj.stem_segs = [seg1, seg2, seg3]
    obj.leaf_pivots = leaf_pivots
    obj.leaves = leaves
    obj.flower_pivot = flower_pivot
    obj.petals = petals
    obj.stem_green = stem_green
    obj.stem_brown = stem_brown
    obj.leaf_green = leaf_green
    obj.leaf_brown = leaf_brown
    obj.petal_happy = petal_happy
    obj.petal_sad = petal_sad
    obj.set_bloom(1.0)
    return obj


def pot(name, color='#ff6fa8'):
    return Pot(name, color)