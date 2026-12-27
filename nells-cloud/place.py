import bpy
import math
import random
import mathutils
import base


_SPH_CACHE = {}
_CONE_CACHE = {}

_BOX_V = [
    (-0.5, -0.5, -0.5), (0.5, -0.5, -0.5), (0.5, 0.5, -0.5), (-0.5, 0.5, -0.5),
    (-0.5, -0.5, 0.5), (0.5, -0.5, 0.5), (0.5, 0.5, 0.5), (-0.5, 0.5, 0.5)
]
_BOX_F = [
    (0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
    (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)
]

_LEAF_V = [
    (0.0, 0.0, 0.0), (0.45, 0.18, 0.03),
    (1.0, 0.0, 0.0), (0.45, -0.18, 0.03)
]
_LEAF_F = [(0, 1, 2), (0, 2, 3)]


def _vlerp(a, b, w):
    return (a[0] + (b[0] - a[0]) * w,
            a[1] + (b[1] - a[1]) * w,
            a[2] + (b[2] - a[2]) * w)


def _clerp(a, b, w):
    return (a[0] + (b[0] - a[0]) * w,
            a[1] + (b[1] - a[1]) * w,
            a[2] + (b[2] - a[2]) * w,
            1.0)


def _set_base_color(m, col):
    nt = m.node_tree
    if nt is None:
        return
    bsdf = None
    for node in nt.nodes:
        if node.type == 'BSDF_PRINCIPLED':
            bsdf = node
            break
    if bsdf is None:
        return
    inp = bsdf.inputs['Base Color']
    inp.default_value = col
    if inp.is_linked:
        src = inp.links[0].from_node
        if src.type == 'VALTORGB':
            els = src.color_ramp.elements
            if len(els) >= 2:
                d = (col[0] * 0.87, col[1] * 0.87, col[2] * 0.87, 1.0)
                l = (min(1.0, col[0] * 1.11 + 0.008),
                     min(1.0, col[1] * 1.11 + 0.008),
                     min(1.0, col[2] * 1.11 + 0.008), 1.0)
                els[0].color = d
                els[1].color = l


def _dry_material(dry_mats, name, lush_hex, dry_hex, **kw):
    m = base.mat(name, lush_hex, **kw)
    dry_mats.append((m, base.hexc(lush_hex), base.hexc(dry_hex)))
    return m


def _fix_mesh_material(me, material):
    if len(me.materials) == 0:
        me.materials.append(material)
    else:
        me.materials[0] = material


def _inst(name, mesh_data, parent, loc=(0.0, 0.0, 0.0),
          rot=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0)):
    ob = bpy.data.objects.new(name, mesh_data)
    base.link(ob, parent)
    ob.location = loc
    ob.rotation_euler = rot
    ob.scale = scale
    return ob


def _mesh_from_box(name, size, mat, parent, bevel=0.02, segments=2):
    ob = base.box(name, size, (0.0, 0.0, 0.0), mat, parent=parent,
                  bevel=bevel, segments=segments)
    src = ob.data
    me = src.copy()
    _fix_mesh_material(me, mat)
    bpy.data.objects.remove(ob, do_unlink=True)
    return me


def _mesh_from_ball(name, r, mat, parent, detail=1):
    ob = base.ball(name, r, (0.0, 0.0, 0.0), mat, parent=parent, detail=detail)
    src = ob.data
    me = src.copy()
    _fix_mesh_material(me, mat)
    bpy.data.objects.remove(ob, do_unlink=True)
    return me


def _mesh_from_cyl(name, r, h, mat, parent, r2=None, sides=8, bevel=0.0):
    ob = base.cyl(name, r, h, (0.0, 0.0, 0.0), mat, parent=parent,
                  r2=r2, sides=sides, bevel=bevel)
    src = ob.data
    me = src.copy()
    _fix_mesh_material(me, mat)
    bpy.data.objects.remove(ob, do_unlink=True)
    return me


def _make_mesh_data(name, verts, faces, mats, face_mats=None, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    for m in mats:
        me.materials.append(m)
    if face_mats is not None:
        for i, p in enumerate(me.polygons):
            if i < len(face_mats):
                p.material_index = face_mats[i]
    if smooth:
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(55.0))
    return me


def _new_mesh_obj(name, verts, faces, mats, face_mats=None, parent=None,
                  loc=(0.0, 0.0, 0.0), rot=(0.0, 0.0, 0.0),
                  scale=(1.0, 1.0, 1.0), smooth=False):
    me = _make_mesh_data(name, verts, faces, mats, face_mats, smooth)
    ob = bpy.data.objects.new(name, me)
    base.link(ob, parent)
    ob.location = loc
    ob.rotation_euler = rot
    ob.scale = scale
    return ob


def _append_geom(verts, faces, fmats, src_v, src_f, loc,
                 rot=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0), mat_idx=0):
    e = mathutils.Euler(rot, 'XYZ')
    rm = e.to_matrix()
    off = len(verts)
    sx, sy, sz = scale
    for v in src_v:
        p = mathutils.Vector((v[0] * sx, v[1] * sy, v[2] * sz))
        p = rm @ p
        verts.append((p.x + loc[0], p.y + loc[1], p.z + loc[2]))
    for f in src_f:
        faces.append(tuple(off + i for i in f))
        if fmats is not None:
            fmats.append(mat_idx)


def _append_mesh_data(verts, faces, fmats, me, loc,
                      rot=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0), mat_idx=0):
    src_v = [v.co for v in me.vertices]
    src_f = [tuple(p.vertices) for p in me.polygons]
    _append_geom(verts, faces, fmats, src_v, src_f, loc, rot, scale, mat_idx)


def _unit_sphere(lat, lon):
    lat = max(2, int(lat))
    lon = max(3, int(lon))
    key = (lat, lon)
    got = _SPH_CACHE.get(key)
    if got is not None:
        return got
    verts = [(0.0, 0.0, 1.0)]
    for i in range(1, lat):
        phi = math.pi * i / lat
        z = math.cos(phi)
        r = math.sin(phi)
        for j in range(lon):
            th = 2.0 * math.pi * j / lon
            verts.append((r * math.cos(th), r * math.sin(th), z))
    verts.append((0.0, 0.0, -1.0))
    bottom = len(verts) - 1
    faces = []
    for j in range(lon):
        j2 = (j + 1) % lon
        faces.append((0, 1 + j, 1 + j2))
    for i in range(1, lat - 1):
        row0 = 1 + (i - 1) * lon
        row1 = 1 + i * lon
        for j in range(lon):
            j2 = (j + 1) % lon
            faces.append((row0 + j, row1 + j, row1 + j2, row0 + j2))
    last = 1 + (lat - 2) * lon
    for j in range(lon):
        j2 = (j + 1) % lon
        faces.append((bottom, last + j2, last + j))
    _SPH_CACHE[key] = (verts, faces)
    return verts, faces


def _cone_geom(sides=4):
    n = max(3, int(sides))
    key = n
    got = _CONE_CACHE.get(key)
    if got is not None:
        return got
    verts = []
    for i in range(n):
        a = 2.0 * math.pi * i / n
        verts.append((math.cos(a), math.sin(a), 0.0))
    verts.append((0.0, 0.0, 1.0))
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n))
    faces.append(tuple(reversed(range(n))))
    _CONE_CACHE[key] = (verts, faces)
    return verts, faces


def _append_cyl_z(verts, faces, fmats, cx, cy, z0, z1, r0, r1,
                  sides, mat_idx, rot_z=0.0):
    base_i = len(verts)
    for z, r in ((z0, r0), (z1, r1)):
        for i in range(sides):
            a = 2.0 * math.pi * i / sides + rot_z
            verts.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
    for i in range(sides):
        j = (i + 1) % sides
        faces.append((base_i + i, base_i + j,
                      base_i + sides + j, base_i + sides + i))
        if fmats is not None:
            fmats.append(mat_idx)
    faces.append(tuple(base_i + i for i in reversed(range(sides))))
    if fmats is not None:
        fmats.append(mat_idx)
    faces.append(tuple(base_i + sides + i for i in range(sides)))
    if fmats is not None:
        fmats.append(mat_idx)


def _append_flower_disc(verts, faces, fmats, cx, cy, cz, tip_r,
                        petal_count, petal_idx, center_idx):
    for k in range(petal_count):
        a = 2.0 * math.pi * k / petal_count + 0.17
        ca = math.cos(a)
        sa = math.sin(a)
        r0 = tip_r * 0.16
        rmid = tip_r * 0.58
        w0 = tip_r * 0.10
        wmid = tip_r * 0.28
        pts = [
            (r0, -w0, 0.004), (r0, w0, 0.004),
            (rmid, wmid, 0.020), (rmid, -wmid, 0.020),
            (tip_r, 0.0, 0.006)
        ]
        base_i = len(verts)
        for lx, ly, lz in pts:
            verts.append((cx + lx * ca - ly * sa,
                          cy + lx * sa + ly * ca,
                          cz + lz))
        faces.append((base_i, base_i + 1, base_i + 2, base_i + 3))
        if fmats is not None:
            fmats.append(petal_idx)
        faces.append((base_i + 3, base_i + 2, base_i + 4))
        if fmats is not None:
            fmats.append(petal_idx)
    sv, sf = _unit_sphere(2, 6)
    _append_geom(verts, faces, fmats, sv, sf,
                 (cx, cy, cz + tip_r * 0.18), (0.0, 0.0, 0.0),
                 (tip_r * 0.34, tip_r * 0.34, tip_r * 0.20), center_idx)


def _make_flower_mesh_data(name, petal_mat, center_mat, stem_mat,
                           petal_count, tip_r=0.085, height=0.30,
                           leaf_scale=1.0):
    verts = []
    faces = []
    fmats = []
    mats = [stem_mat, petal_mat, center_mat]
    _append_cyl_z(verts, faces, fmats, 0.0, 0.0, 0.0, height,
                  0.013, 0.009, 6, 0)
    for li, ang in ((0, 0.4), (1, 2.6)):
        z = height * (0.34 + 0.22 * li)
        _append_geom(verts, faces, fmats, _LEAF_V, _LEAF_F,
                     (0.0, 0.0, z), (0.0, 0.30, ang),
                     (0.13 * leaf_scale, 0.11 * leaf_scale,
                      0.6 * leaf_scale), 0)
    _append_flower_disc(verts, faces, fmats, 0.0, 0.0, height,
                        tip_r, petal_count, 1, 2)
    return _make_mesh_data(name, verts, faces, mats, fmats, smooth=True)


def _make_head_mesh_data(name, petal_mat, center_mat,
                         petal_count=7, tip_r=0.095):
    verts = []
    faces = []
    fmats = []
    mats = [petal_mat, center_mat]
    _append_flower_disc(verts, faces, fmats, 0.0, 0.0, 0.0,
                        tip_r, petal_count, 0, 1)
    return _make_mesh_data(name, verts, faces, mats, fmats, smooth=True)


def _make_hollyhock_mesh_data(name, petal_mat, center_mat, stem_mat,
                              height=1.45, blossoms=6):
    verts = []
    faces = []
    fmats = []
    mats = [stem_mat, petal_mat, center_mat]
    _append_cyl_z(verts, faces, fmats, 0.0, 0.0, 0.0, height,
                  0.018, 0.008, 6, 0)
    for li in range(5):
        z = height * (0.12 + 0.15 * li)
        ang = li * 1.7 + 0.3
        _append_geom(verts, faces, fmats, _LEAF_V, _LEAF_F,
                     (0.0, 0.0, z), (0.0, 0.25, ang),
                     (0.22, 0.16, 0.7), 0)
    for bi in range(blossoms):
        f = (bi + 0.5) / blossoms
        z = height * (0.48 + 0.50 * f)
        ang = bi * 2.4
        off = 0.045 * (0.4 + 0.6 * f)
        cx = math.cos(ang) * off
        cy = math.sin(ang) * off * 0.5
        _append_flower_disc(verts, faces, fmats, cx, cy, z,
                            0.065, 6, 1, 2)
    _append_flower_disc(verts, faces, fmats, 0.0, 0.0,
                        height * 0.99, 0.070, 6, 1, 2)
    return _make_mesh_data(name, verts, faces, mats, fmats, smooth=True)


def _append_ground_line(verts, faces, fmats, p0, p1, width, z, mat_idx=0):
    dx = p1[0] - p0[0]
    dy = p1[1] - p0[1]
    ln = math.hypot(dx, dy)
    if ln < 0.0001:
        return
    nx = -dy / ln * width * 0.5
    ny = dx / ln * width * 0.5
    b = len(verts)
    verts.append((p0[0] + nx, p0[1] + ny, z))
    verts.append((p1[0] + nx, p1[1] + ny, z))
    verts.append((p1[0] - nx, p1[1] - ny, z))
    verts.append((p0[0] - nx, p0[1] - ny, z))
    faces.append((b, b + 1, b + 2, b + 3))
    if fmats is not None:
        fmats.append(mat_idx)


def _add_branch(parent, start, end, r1, r2, mat, name="Branch"):
    dx = end[0] - start[0]
    dy = end[1] - start[1]
    dz = end[2] - start[2]
    vec = mathutils.Vector((dx, dy, dz))
    length = vec.length
    if length < 0.00001:
        return None
    eul = vec.to_track_quat('Z', 'Y').to_euler()
    mid = ((start[0] + end[0]) * 0.5,
           (start[1] + end[1]) * 0.5,
           (start[2] + end[2]) * 0.5)
    return base.cyl(name, r1, length, mid, mat, parent=parent, r2=r2,
                    rot=(eul.x, eul.y, eul.z), sides=8, bevel=0.01)


def _make_gable(parent, x_c, y_c, z0, depth, rise, mat, name="Gable"):
    hd = depth * 0.5
    th = 0.06
    verts = [(-th, -hd, 0.0), (th, -hd, 0.0), (th, hd, 0.0), (-th, hd, 0.0),
             (-th, 0.0, rise), (th, 0.0, rise)]
    faces = [(0, 3, 4), (1, 5, 2), (0, 1, 2, 3), (0, 4, 5, 1), (3, 2, 5, 4)]
    return base.mesh(name, verts, faces, mat, parent=parent,
                     loc=(x_c, y_c, z0), smooth=False)


def _add_flower(parent, x, y, z, height, color_mesh, stem_mesh, scale, sway,
                dry_plants=None, dry_scale=0.55, dry_rot=(0.7, 0.0, 0.0),
                sway_amp=0.04, phase=0.0):
    if height > 0.04:
        _inst("Stem", stem_mesh, parent, (x, y, z + height * 0.5),
              (0.0, 0.0, 0.0), (1.0, 1.0, height / 0.3))
    hscale = (scale, scale, scale * 0.55)
    head = _inst("Flower", color_mesh, parent, (x, y, z + height),
                 (0.0, 0.0, 0.0), hscale)
    freq = 1.3 + 0.4 * math.sin(phase * 1.7)
    if dry_plants is None:
        drot = (0.0, 0.0, 0.0)
    else:
        drot = dry_rot
    sway.append((head, (0.0, 0.0, 0.0), drot, sway_amp, freq, phase))
    if dry_plants is not None:
        dscale = (hscale[0] * dry_scale, hscale[1] * dry_scale,
                  hscale[2] * dry_scale * 0.8)
        dry_plants.append((head, hscale, dscale, (0.0, 0.0, 0.0), dry_rot))
    return head


def _make_tree(parent, x, y, trunk_h, canopy_r, trunk_mat, branch_mat,
               leaf_meshes, sway, dry_plants=None, n_leaves=18,
               seed=0.0, leaf_scale=5.0, dry_scale=0.75):
    base.cyl("Trunk", 0.18, trunk_h, (x, y, trunk_h * 0.5),
             trunk_mat, parent=parent, r2=0.12, sides=10, bevel=0.02)
    for i in range(5):
        ang = i * 2.399 + seed
        start = (x, y, trunk_h * 0.82)
        end = (x + math.cos(ang) * canopy_r * 0.55,
               y + math.sin(ang) * canopy_r * 0.55,
               trunk_h + canopy_r * 0.55)
        _add_branch(parent, start, end, 0.08, 0.03, branch_mat, "Branch")
    for i in range(n_leaves):
        ang = i * 2.399 + seed * 1.3
        rad = canopy_r * (0.25 + 0.45 * ((i % 4) / 3.0))
        zz = trunk_h + canopy_r * 0.65 + math.sin(i * 1.9 + seed) * canopy_r * 0.28
        px = x + math.cos(ang) * rad
        py = y + math.sin(ang) * rad
        s = leaf_scale * (0.75 + 0.25 * math.sin(i * 1.3 + seed))
        me = leaf_meshes[i % len(leaf_meshes)]
        rot = (0.2 * math.sin(i * 1.1), 0.2 * math.cos(i * 0.9), i * 0.7)
        scale = (s, s, s * 0.8)
        ob = _inst("LeafCluster", me, parent, (px, py, zz), rot, scale)
        phase = i * 1.3 + seed
        freq = 0.8 + 0.3 * math.sin(phase * 1.4)
        if dry_plants is not None:
            drot = (rot[0] + 0.15, rot[1] + 0.15, rot[2])
            dscale = (scale[0] * dry_scale, scale[1] * dry_scale,
                      scale[2] * dry_scale)
            dry_plants.append((ob, scale, dscale, rot, drot))
            sway.append((ob, rot, drot, 0.025, freq, phase))
        else:
            sway.append((ob, rot, rot, 0.025, freq, phase))


def _make_dry_tree(parent, x, y, height, mat):
    base.cyl("DryTrunk", 0.16, height * 0.55, (x, y, height * 0.275),
             mat, parent=parent, r2=0.10, sides=8, bevel=0.01)
    for i in range(6):
        ang = i * 2.1 + x
        start = (x, y, height * 0.42 + i * 0.10)
        end = (x + math.cos(ang) * height * 0.34,
               y + math.sin(ang) * height * 0.28,
               height * (0.72 + 0.08 * math.sin(i)))
        _add_branch(parent, start, end, 0.06, 0.02, mat, "DryBranch")
        if i % 2 == 0:
            end2 = (end[0] + math.cos(ang + 0.8) * height * 0.15,
                    end[1] + math.sin(ang + 0.8) * height * 0.14,
                    end[2] + height * 0.12)
            _add_branch(parent, end, end2, 0.03, 0.01, mat, "DryTwig")


class Place:
    def set_only(self, which):
        on_square = (which == 'square')
        base.show(self.square, on_square)
        base.show(self.garden, not on_square)

    def set_dry(self, v):
        w = max(0.0, min(1.0, v))
        self._dryv = w
        for m, lush, dry in self._dry_mats:
            _set_base_color(m, _clerp(lush, dry, w))
        for ob, bsc, dsc, brot, drot in self._dry_plants:
            ob.scale = _vlerp(bsc, dsc, w)
            ob.rotation_euler = _vlerp(brot, drot, w)

    def set_flowers_sway(self, t):
        w = self._dryv
        for ob, brot, drot, amp, freq, phase in self._sway:
            br = _vlerp(brot, drot, w)
            a = amp * math.sin(t * freq + phase)
            b = amp * 0.6 * math.sin(t * freq * 0.73 + phase * 1.7)
            ob.rotation_euler = (br[0] + a, br[1] + b, br[2])


def build_place():
    random.seed(20250607)

    square = base.empty("Square", (0.0, 0.0, 0.0))
    garden = base.empty("Garden", (40.0, 0.0, 0.0))

    dry_mats = []
    dry_plants = []
    sway = []

    # ---------- shared materials ----------
    stone_mat = base.mat("PL_Stone", "#8C857B", rough=0.85,
                         bump=0.25, bump_scale=18, variation=0.10)
    cobble_ground = base.mat("PL_CobbleGround", "#786A5B", rough=0.52, coat=0.18,
                             bump=0.35, bump_scale=25, variation=0.14)
    cobble_a = base.mat("PL_CobbleA", "#7E6E5E", rough=0.40, coat=0.28,
                        bump=0.25, bump_scale=30, variation=0.12)
    cobble_b = base.mat("PL_CobbleB", "#8B7A68", rough=0.38, coat=0.30,
                        bump=0.25, bump_scale=28, variation=0.12)
    cobble_c = base.mat("PL_CobbleC", "#695B50", rough=0.42, coat=0.25,
                        bump=0.25, bump_scale=32, variation=0.12)
    wood_mat = base.mat("PL_Wood", "#6B3F23", rough=0.58,
                        bump=0.18, bump_scale=22, variation=0.10)
    wood_dark = base.mat("PL_WoodDark", "#4A2B18", rough=0.65,
                         bump=0.18, bump_scale=18, variation=0.08)
    white_wood = base.mat("PL_WhiteWood", "#F2EAD8", rough=0.55,
                          bump=0.08, bump_scale=25, variation=0.04)
    win_frame = base.mat("PL_WindowFrame", "#F5E9D0", rough=0.50, variation=0.04)
    win_glass_cool = base.mat("PL_WindowGlassCool", "#789AB4", rough=0.10,
                              coat=0.75, metallic=0.12,
                              emission="#A6C2D6", strength=0.18)
    win_glass_warm = base.mat("PL_WindowGlassWarm", "#FFD9A0", rough=0.20,
                              emission="#FFB84D", strength=0.95, coat=0.25)
    shutter_green = base.mat("PL_ShutterGreen", "#2F6B4F", rough=0.60,
                             bump=0.10, variation=0.08)
    shutter_blue = base.mat("PL_ShutterBlue", "#3B5C8A", rough=0.60,
                            bump=0.10, variation=0.08)
    tile_red_mat = base.mat("PL_TileRed", "#C65A3A", rough=0.62,
                            bump=0.20, bump_scale=30, variation=0.10)
    tile_blue_mat = base.mat("PL_TileBlue", "#4F6D8A", rough=0.58,
                             bump=0.20, bump_scale=30, variation=0.10)
    tile_brown_mat = base.mat("PL_TileBrown", "#7A4A2E", rough=0.62,
                              bump=0.20, bump_scale=30, variation=0.10)
    roof_base = base.mat("PL_RoofBase", "#4A2A1E", rough=0.82, variation=0.08)
    chimney_mat = base.mat("PL_Chimney", "#9B6B58", rough=0.85,
                           bump=0.30, bump_scale=20, variation=0.10)
    brass_mat = base.mat("PL_Brass", "#D4A537", rough=0.25, metallic=0.9)
    lamp_glass = base.mat("PL_LampGlass", "#FFD27A", rough=0.20,
                          emission="#FFD27A", strength=4.5)
    lamp_metal = base.mat("PL_LampMetal", "#2B2B2B", rough=0.35, metallic=0.7)
    bunt_red = base.mat("PL_BuntingRed", "#D94F4F", rough=0.72)
    bunt_yellow = base.mat("PL_BuntingYellow", "#F2C14E", rough=0.72)
    bunt_blue = base.mat("PL_BuntingBlue", "#4F8FD9", rough=0.72)
    bunt_green = base.mat("PL_BuntingGreen", "#5FBF6A", rough=0.72)
    puddle_mat = base.mat("PL_Puddle", "#3C5A6E", rough=0.05, coat=1.0,
                          metallic=0.1)
    wet_stone = base.mat("PL_WetStone", "#777C77", rough=0.16, coat=0.72,
                         bump=0.10, variation=0.08)
    bird_water = base.mat("PL_BirdWater", "#4F8FB0", rough=0.05, coat=0.85,
                          metallic=0.12)
    dry_earth = base.mat("PL_DryEarth", "#C2A36B", rough=0.95,
                         bump=0.45, bump_scale=14, variation=0.18)
    crack_mat = base.mat("PL_Crack", "#4A3A28", rough=0.95)
    dry_grass_mat = base.mat("PL_DryGrass", "#C2A36B", rough=0.90, bump=0.10)
    haze_hill = base.mat("PL_HazeHill", "#7C8C8A", rough=0.95, variation=0.05)
    lush_hill = base.mat("PL_LushHill", "#4F8A5B", rough=0.90,
                         bump=0.15, variation=0.10)
    cottage_wall = base.mat("PL_CottageWall", "#E8D7B9", rough=0.80,
                            bump=0.15, bump_scale=22, variation=0.08)
    cottage_roof = base.mat("PL_CottageRoof", "#5B6E4A", rough=0.85,
                            bump=0.35, bump_scale=20, variation=0.20)
    moss_mat = base.mat("PL_Moss", "#4E7A3A", rough=0.90,
                        bump=0.20, variation=0.12)
    door_blue = base.mat("PL_DoorBlue", "#3F7FBF", rough=0.35, coat=0.4)
    dry_wood = base.mat("PL_DryWood", "#8C7256", rough=0.85,
                        bump=0.25, bump_scale=18, variation=0.10)

    plaster_rose = base.mat("PL_PlasterRose", "#D98C8C", rough=0.82,
                            bump=0.12, bump_scale=26, variation=0.07)
    plaster_cream = base.mat("PL_PlasterCream", "#F0DDBB", rough=0.82,
                             bump=0.12, bump_scale=26, variation=0.07)
    plaster_ochre = base.mat("PL_PlasterOchre", "#DDB26B", rough=0.82,
                             bump=0.12, bump_scale=26, variation=0.07)
    plaster_sage = base.mat("PL_PlasterSage", "#9DB38A", rough=0.82,
                            bump=0.12, bump_scale=26, variation=0.07)
    plaster_blue = base.mat("PL_PlasterBlue", "#9AB7C9", rough=0.82,
                            bump=0.12, bump_scale=26, variation=0.07)

    # dryable square materials
    sq_grass_mat = _dry_material(dry_mats, "PL_SqGrass", "#5DBB4A", "#C4A45A",
                                 rough=0.85, bump=0.10, bump_scale=16,
                                 variation=0.12)
    sq_leaf_mat = _dry_material(dry_mats, "PL_SqLeaf", "#3F9E4D", "#C9A22E",
                                rough=0.70, bump=0.12, bump_scale=20,
                                variation=0.10)
    sq_leaf_dark = _dry_material(dry_mats, "PL_SqLeafDark", "#2E7D3A", "#B08A25",
                                 rough=0.75, bump=0.12, bump_scale=20,
                                 variation=0.10)
    sq_soil_mat = _dry_material(dry_mats, "PL_SqSoil", "#5A3E2B", "#C8B48A",
                                rough=0.95, bump=0.35, bump_scale=18,
                                variation=0.12)
    sq_trunk_mat = _dry_material(dry_mats, "PL_SqTreeTrunk", "#6B4A2F",
                                 "#8B7355", rough=0.80, bump=0.20,
                                 bump_scale=18, variation=0.08)
    sq_stem_mat = _dry_material(dry_mats, "PL_SqStem", "#4E9A4E", "#B89B6A",
                                rough=0.60, variation=0.04)

    # garden lush materials
    gd_ground = base.mat("PL_GdGround", "#3E7A3F", rough=0.86,
                         bump=0.25, bump_scale=18, variation=0.12)
    gd_leaf_mat = base.mat("PL_GdLeaf", "#2E9E4F", rough=0.25, coat=0.8,
                           bump=0.08, bump_scale=22, variation=0.10)
    gd_leaf_dark = base.mat("PL_GdLeafDark", "#1F7A3F", rough=0.25, coat=0.8,
                            bump=0.08, bump_scale=22, variation=0.10)
    ivy_mat = base.mat("PL_Ivy", "#1E6A3A", rough=0.34, coat=0.5,
                       bump=0.08, bump_scale=24, variation=0.10)
    gd_stem_mat = base.mat("PL_GdStem", "#3F8F4A", rough=0.50, coat=0.3,
                           variation=0.04)
    gd_trunk_mat = base.mat("PL_GdTreeTrunk", "#5A3D28", rough=0.75,
                            bump=0.18, bump_scale=18, variation=0.08)
    gd_flower_center = base.mat("PL_GdFlowerCenter", "#FFE14A", rough=0.45,
                                variation=0.04)
    sunflower_center = base.mat("PL_SunflowerCenter", "#4A2A14", rough=0.65,
                                variation=0.08)

    # square flower colours
    sq_colors = [
        ("Red", "#E85D5D", "#B89B6A"),
        ("Yellow", "#FFD166", "#C2A45A"),
        ("Pink", "#F7A8C4", "#B89B6A"),
        ("Purple", "#A78BFA", "#A98F63"),
        ("Blue", "#5DA9E9", "#A98F63"),
        ("White", "#FFF4E6", "#C8B48A"),
        ("Orange", "#FF9F43", "#C2A45A"),
    ]
    sq_flower_meshes = []
    for nm, lush, dry in sq_colors:
        fm = _dry_material(dry_mats, "PL_SqFlower_" + nm,
                           lush, dry, rough=0.55, variation=0.06)
        sq_flower_meshes.append(
            _mesh_from_ball("SqFlowerHead_" + nm, 0.085, fm, square, detail=1)
        )

    # garden flower colours
    gd_colors = [
        ("Red", "#E83045"),
        ("Orange", "#FF7A1A"),
        ("Yellow", "#FFD21E"),
        ("Pink", "#F04AA0"),
        ("Purple", "#8A3FE0"),
        ("Blue", "#2F6FE0"),
        ("Teal", "#14B8A6"),
        ("White", "#FFF4E6"),
    ]
    gd_flower_meshes = []
    for i, (nm, lush) in enumerate(gd_colors):
        pm = base.mat("PL_GdPetal_" + nm, lush, rough=0.32,
                      coat=0.35, variation=0.04)
        me = _make_flower_mesh_data(
            "GdFlowerMesh_" + nm, pm, gd_flower_center, gd_stem_mat,
            petal_count=6 + (i % 3),
            tip_r=0.085 + 0.004 * (i % 2),
            height=0.30, leaf_scale=1.0
        )
        gd_flower_meshes.append(me)

    sunflower_petal = base.mat("PL_SunflowerPetal", "#FFC21E", rough=0.35,
                               coat=0.2, variation=0.05)
    sunflower_mesh = _make_flower_mesh_data(
        "GdSunflowerMesh", sunflower_petal, sunflower_center, gd_stem_mat,
        petal_count=8, tip_r=0.155, height=0.30, leaf_scale=2.0
    )

    holly_pink = base.mat("PL_HollyhockPink", "#F06AA8", rough=0.35,
                          coat=0.3, variation=0.04)
    holly_purple = base.mat("PL_HollyhockPurple", "#8C58D8", rough=0.35,
                            coat=0.3, variation=0.04)
    holly_meshes = [
        _make_hollyhock_mesh_data("GdHollyhockPink", holly_pink,
                                  gd_flower_center, gd_stem_mat,
                                  height=1.45, blossoms=6),
        _make_hollyhock_mesh_data("GdHollyhockPurple", holly_purple,
                                  gd_flower_center, gd_stem_mat,
                                  height=1.45, blossoms=6),
    ]

    rose_red = base.mat("PL_RoseRed", "#D62845", rough=0.28, coat=0.35,
                        variation=0.04)
    rose_pink = base.mat("PL_RosePink", "#F06A9A", rough=0.28, coat=0.35,
                         variation=0.04)
    rose_white = base.mat("PL_RoseWhite", "#FFF0E8", rough=0.30, coat=0.35,
                          variation=0.03)
    rose_meshes = [
        _make_head_mesh_data("GdRoseRed", rose_red, gd_flower_center, 7, 0.095),
        _make_head_mesh_data("GdRosePink", rose_pink, gd_flower_center, 7, 0.095),
        _make_head_mesh_data("GdRoseWhite", rose_white, gd_flower_center, 6, 0.090),
    ]

    # ---------- linked prototype meshes ----------
    sq_leaf_mesh = _mesh_from_ball("SqLeafMesh", 0.20, sq_leaf_mat, square, detail=1)
    sq_leaf_dark_mesh = _mesh_from_ball("SqLeafDarkMesh", 0.18, sq_leaf_dark,
                                        square, detail=1)
    sq_stem_mesh = _mesh_from_cyl("SqStemMesh", 0.012, 0.3, sq_stem_mat,
                                  square, sides=6, bevel=0.0)
    sq_tuft_mesh = _mesh_from_cyl("SqTuftMesh", 0.07, 0.30, sq_grass_mat,
                                  square, r2=0.0, sides=6, bevel=0.0)
    cobble_proto = _mesh_from_box("CobbleProto", (0.30, 0.24, 0.05),
                                  cobble_a, square, bevel=0.025, segments=2)
    tile_proto = _mesh_from_box("TileProto", (0.28, 0.34, 0.045),
                                tile_red_mat, square, bevel=0.015, segments=2)

    gd_leaf_mesh = _mesh_from_ball("GdLeafMesh", 0.20, gd_leaf_mat,
                                   garden, detail=1)
    gd_leaf_dark_mesh = _mesh_from_ball("GdLeafDarkMesh", 0.18, gd_leaf_dark,
                                        garden, detail=1)
    gd_walk_stone = _mesh_from_ball("GdWalkStone", 0.30, wet_stone,
                                    garden, detail=1)
    picket_mesh = _mesh_from_box("PicketMesh", (0.09, 0.07, 0.9),
                                 white_wood, garden, bevel=0.012, segments=2)
    puddle_mesh = _mesh_from_ball("PuddleMesh", 0.5, puddle_mat,
                                  garden, detail=1)
    hill_mesh = _mesh_from_ball("HillMesh", 1.0, lush_hill, garden, detail=2)
    haze_hill_mesh = _mesh_from_ball("HazeHillMesh", 1.0, haze_hill,
                                     garden, detail=2)

    # ============================================================
    # SQUARE
    # ============================================================
    base.box("SqGround", (36.0, 36.0, 0.2), (0.0, 2.0, -0.1),
             cobble_ground, parent=square, bevel=0.01, segments=1)

    # warm mixed-tone irregular cobbles near the bench, batched by tone
    cob_v = [[], [], []]
    cob_f = [[], [], []]
    for iy in range(39):
        yy = -5.55 + iy * 0.27
        off = 0.15 if (iy % 2) else 0.0
        for ix in range(50):
            xx = -8.00 + ix * 0.33 + off
            if xx > 8.10:
                continue
            tone = (ix * 3 + iy * 5) % 3
            sx = 0.82 + 0.30 * abs(math.sin(ix * 1.7 + iy * 2.3))
            sy = 0.80 + 0.28 * abs(math.cos(ix * 1.3 + iy * 1.9))
            sz = 0.90 + 0.18 * math.sin(ix * 0.7 + iy * 1.1)
            zz = 0.028 + 0.004 * math.sin(ix * 1.7 + iy * 2.3)
            rz = 0.08 * math.sin(ix * 0.9 + iy * 1.3)
            _append_mesh_data(cob_v[tone], cob_f[tone], None, cobble_proto,
                              (xx, yy, zz), (0.0, 0.0, rz),
                              (sx, sy, sz), 0)
    _new_mesh_obj("CobblesA", cob_v[0], cob_f[0], [cobble_a], None,
                  parent=square, smooth=True)
    _new_mesh_obj("CobblesB", cob_v[1], cob_f[1], [cobble_b], None,
                  parent=square, smooth=True)
    _new_mesh_obj("CobblesC", cob_v[2], cob_f[2], [cobble_c], None,
                  parent=square, smooth=True)

    # ---------- house window helper ----------
    def add_window(x, y_wall, z, ww, hh, shutter_mat):
        base.box("WinFrame", (ww + 0.14, 0.08, hh + 0.14),
                 (x, y_wall - 0.05, z), win_frame, parent=square,
                 bevel=0.02, segments=2)
        base.box("WinGlass", (ww, 0.06, hh), (x, y_wall - 0.09, z),
                 win_glass_cool, parent=square, bevel=0.01, segments=2)
        base.box("WinMullV", (0.035, 0.04, hh), (x, y_wall - 0.12, z),
                 win_frame, parent=square, bevel=0.005, segments=1)
        base.box("WinMullH", (ww, 0.04, 0.035), (x, y_wall - 0.12, z),
                 win_frame, parent=square, bevel=0.005, segments=1)
        base.box("ShutterL", (0.11, 0.05, hh + 0.08),
                 (x - ww * 0.5 - 0.12, y_wall - 0.07, z),
                 shutter_mat, parent=square, bevel=0.015, segments=2)
        base.box("ShutterR", (0.11, 0.05, hh + 0.08),
                 (x + ww * 0.5 + 0.12, y_wall - 0.07, z),
                 shutter_mat, parent=square, bevel=0.015, segments=2)
        box_z = z - hh * 0.5 - 0.04
        base.box("FlowerBox", (ww + 0.20, 0.18, 0.16),
                 (x, y_wall - 0.18, box_z), wood_mat, parent=square,
                 bevel=0.02, segments=2)
        top_z = box_z + 0.08
        for fi in range(4):
            fx = x - (ww + 0.10) * 0.5 + (fi + 0.5) * (ww + 0.10) / 4.0
            ci = (fi + int(abs(x) * 10.0) + int(z * 10.0)) % len(sq_flower_meshes)
            _add_flower(square, fx, y_wall - 0.18, top_z, 0.12,
                        sq_flower_meshes[ci], sq_stem_mesh, 0.62, sway,
                        dry_plants, dry_scale=0.55,
                        dry_rot=(0.8, 0.0, 0.1),
                        sway_amp=0.05, phase=fi * 1.7 + x + z)
        for fi in range(2):
            fx = x - 0.14 + fi * 0.28
            lrot = (0.0, 0.0, fi * 1.2 + x)
            lsc = (0.35, 0.25, 0.20)
            lf = _inst("SqFlowerLeaf", sq_leaf_mesh, square,
                       (fx, y_wall - 0.20, top_z + 0.02), lrot, lsc)
            drot = (0.45, 0.0, lrot[2])
            dry_plants.append((lf, lsc,
                               (lsc[0] * 0.65, lsc[1] * 0.65,
                                lsc[2] * 0.55), lrot, drot))
            sway.append((lf, lrot, drot, 0.035, 1.4, fi * 1.1 + x))

    # ---------- five storybook houses ----------
    houses = [
        (-4.8, 3.40, 3.40, plaster_rose, tile_red_mat, shutter_green),
        (-2.4, 4.15, 4.15, plaster_cream, tile_blue_mat, shutter_blue),
        (0.0, 3.75, 3.75, plaster_ochre, tile_red_mat, shutter_green),
        (2.4, 4.35, 4.35, plaster_sage, tile_brown_mat, shutter_blue),
        (4.8, 3.50, 3.50, plaster_blue, tile_blue_mat, shutter_green),
    ]
    for hx, hw, hh, plaster, tmat, shmat in houses:
        yf = 5.0 + 0.045 * hx * hx
        yc = yf + 0.9
        depth = 1.8

        base.box("HouseBody", (hw, depth, hh), (hx, yc, hh * 0.5),
                 plaster, parent=square, bevel=0.04, segments=3)
        base.box("HousePlinth", (hw + 0.12, depth + 0.12, 0.28),
                 (hx, yc, 0.14), stone_mat, parent=square,
                 bevel=0.03, segments=2)

        for ox in (-hw * 0.5 + 0.08, -hw / 6.0, hw / 6.0, hw * 0.5 - 0.08):
            base.box("TimberV", (0.12, 0.08, hh - 0.20),
                     (hx + ox, yf - 0.025, hh * 0.5), wood_dark,
                     parent=square, bevel=0.012, segments=2)
        for oz in (hh * 0.38, hh * 0.78):
            base.box("TimberH", (hw, 0.08, 0.12),
                     (hx, yf - 0.025, oz), wood_dark,
                     parent=square, bevel=0.012, segments=2)
        for sgn in (-1.0, 1.0):
            base.box("TimberDiag", (0.10, 0.08, hh * 0.34),
                     (hx + sgn * hw * 0.23, yf - 0.026, hh * 0.70),
                     wood_dark, parent=square, bevel=0.012,
                     rot=(0.0, sgn * 0.62, 0.0), segments=2)

        base.box("DoorFrame", (0.90, 0.07, 1.66),
                 (hx, yf - 0.04, 0.83), wood_dark, parent=square,
                 bevel=0.02, segments=2)
        base.box("Door", (0.72, 0.08, 1.50),
                 (hx, yf - 0.075, 0.78), wood_mat, parent=square,
                 bevel=0.025, segments=2)
        base.ball("DoorKnob", 0.045,
                  (hx + 0.24, yf - 0.12, 0.82), brass_mat,
                  parent=square, detail=1)
        base.box("DoorStep", (1.15, 0.42, 0.12),
                 (hx, yf - 0.22, 0.06), stone_mat, parent=square,
                 bevel=0.02, segments=2)

        rows = [1.62]
        if hh > 3.55:
            rows.append(2.86)
        for r_idx, wz in enumerate(rows):
            if r_idx == 0:
                add_window(hx - 0.72, yf, wz, 0.44, 0.72, shmat)
                add_window(hx + 0.72, yf, wz, 0.44, 0.72, shmat)
            else:
                add_window(hx - 0.55, yf, wz, 0.52, 0.80, shmat)
                add_window(hx + 0.55, yf, wz, 0.52, 0.80, shmat)

        eaves = hh + 0.05
        half_depth = depth * 0.5 + 0.25
        rise = 1.10 + 0.12 * hh
        slope = math.atan2(rise, half_depth)
        slab_len = math.sqrt(rise * rise + half_depth * half_depth) + 0.10

        base.box("RoofFront", (hw + 0.35, slab_len, 0.08),
                 (hx, yc - half_depth * 0.5, eaves + rise * 0.5),
                 roof_base, parent=square, bevel=0.01,
                 rot=(slope, 0.0, 0.0), segments=2)
        base.box("RoofBack", (hw + 0.35, slab_len, 0.08),
                 (hx, yc + half_depth * 0.5, eaves + rise * 0.5),
                 roof_base, parent=square, bevel=0.01,
                 rot=(-slope, 0.0, 0.0), segments=2)

        _make_gable(square, hx - hw * 0.5, yc, hh, depth, rise,
                    plaster, "GableL")
        _make_gable(square, hx + hw * 0.5, yc, hh, depth, rise,
                    plaster, "GableR")

        base.cyl("Ridge", 0.07, hw + 0.45, (hx, yc, eaves + rise + 0.02),
                 tmat, parent=square, rot=(0.0, math.pi * 0.5, 0.0),
                 sides=8, bevel=0.01)

        # one joined tile mesh for this roof
        tv = []
        tf = []
        cols = max(2, int((hw + 0.10) / 0.29))
        nrows = max(3, int(slab_len / 0.34))
        for side in (0, 1):
            for rr in range(nrows):
                ss = -slab_len * 0.5 + 0.18 + rr * 0.34
                if side == 0:
                    cy = yc - half_depth * 0.5 + ss * math.cos(slope)
                    cz = eaves + rise * 0.5 + ss * math.sin(slope) + 0.055
                    crot = (slope, 0.0, 0.0)
                else:
                    cy = yc + half_depth * 0.5 + ss * math.cos(slope)
                    cz = eaves + rise * 0.5 - ss * math.sin(slope) + 0.055
                    crot = (-slope, 0.0, 0.0)
                for cc in range(cols):
                    cx = hx - (hw + 0.10) * 0.5 + 0.14 + cc * ((hw + 0.10) / cols)
                    if rr % 2:
                        cx += 0.10
                    if abs(cx - hx) > hw * 0.5 + 0.12:
                        continue
                    _append_mesh_data(tv, tf, None, tile_proto,
                                      (cx, cy, cz), crot, (1.0, 1.0, 1.0), 0)
        _new_mesh_obj("RoofTiles", tv, tf, [tmat], None,
                      parent=square, smooth=True)

        base.box("Chimney", (0.35, 0.35, 1.0),
                 (hx + hw * 0.22, yc + 0.20, eaves + rise - 0.18),
                 chimney_mat, parent=square, bevel=0.03, segments=2)
        base.box("ChimneyCap", (0.46, 0.46, 0.12),
                 (hx + hw * 0.22, yc + 0.20, eaves + rise + 0.34),
                 stone_mat, parent=square, bevel=0.02, segments=2)

    # ---------- square trees, moved to x about ±4.2 and y >= 3.5 ----------
    _make_tree(square, -4.20, 4.45, 3.00, 2.05, sq_trunk_mat, sq_trunk_mat,
               [sq_leaf_mesh, sq_leaf_dark_mesh], sway, dry_plants,
               n_leaves=18, seed=1.3, leaf_scale=4.6, dry_scale=0.80)
    _make_tree(square, 4.20, 4.45, 2.90, 2.00, sq_trunk_mat, sq_trunk_mat,
               [sq_leaf_mesh, sq_leaf_dark_mesh], sway, dry_plants,
               n_leaves=18, seed=4.1, leaf_scale=4.5, dry_scale=0.80)

    # ---------- lamp posts ----------
    for lx, ly in ((-3.05, 2.05), (3.05, 2.05)):
        base.cyl("LampBase", 0.14, 0.22, (lx, ly, 0.11),
                 lamp_metal, parent=square, sides=12, bevel=0.02)
        base.cyl("LampPole", 0.045, 2.35, (lx, ly, 1.40),
                 lamp_metal, parent=square, sides=10, bevel=0.01)
        base.box("LampCage", (0.28, 0.28, 0.38),
                 (lx, ly, 2.72), lamp_glass, parent=square,
                 bevel=0.03, segments=2)
        base.box("LampCap", (0.36, 0.36, 0.08),
                 (lx, ly, 2.94), lamp_metal, parent=square,
                 bevel=0.02, segments=2)
        base.cyl("LampFinial", 0.05, 0.20, (lx, ly, 3.08),
                 lamp_metal, parent=square, r2=0.0, sides=8, bevel=0.01)

    # ---------- bunting ----------
    bunting_meshes = [
        _mesh_from_box("BuntRedMesh", (0.18, 0.02, 0.22),
                       bunt_red, square, bevel=0.01, segments=1),
        _mesh_from_box("BuntYellowMesh", (0.18, 0.02, 0.22),
                       bunt_yellow, square, bevel=0.01, segments=1),
        _mesh_from_box("BuntBlueMesh", (0.18, 0.02, 0.22),
                       bunt_blue, square, bevel=0.01, segments=1),
        _mesh_from_box("BuntGreenMesh", (0.18, 0.02, 0.22),
                       bunt_green, square, bevel=0.01, segments=1),
    ]
    for i in range(18):
        f = (i + 0.5) / 18.0
        bx = -5.0 + 10.0 * f
        bz = 4.60 - 0.45 * math.sin(math.pi * f)
        _inst("BuntFlag", bunting_meshes[i % 4], square,
              (bx, 4.55, bz), (0.0, 0.0, 0.0))
    for i in range(9):
        f0 = i / 9.0
        f1 = (i + 1) / 9.0
        x0 = -5.0 + 10.0 * f0
        x1 = -5.0 + 10.0 * f1
        z0 = 4.60 - 0.45 * math.sin(math.pi * f0)
        z1 = 4.60 - 0.45 * math.sin(math.pi * f1)
        ln = math.sqrt((x1 - x0) * (x1 - x0) + (z1 - z0) * (z1 - z0))
        ang = math.atan2(z1 - z0, x1 - x0)
        base.box("BuntRope", (ln, 0.015, 0.015),
                 ((x0 + x1) * 0.5, 4.55, (z0 + z1) * 0.5),
                 wood_dark, parent=square, bevel=0.0,
                 rot=(0.0, -ang, 0.0), segments=1)

    # ---------- two raised garden beds, tall shrubs and many flowers ----------
    for side in (-1.0, 1.0):
        bx = side * 2.30
        by = 2.60
        base.box("BedFrame", (2.0, 1.10, 0.35),
                 (bx, by, 0.175), wood_mat, parent=square,
                 bevel=0.03, segments=2)
        base.box("BedSoil", (1.80, 0.90, 0.08),
                 (bx, by, 0.36), sq_soil_mat, parent=square,
                 bevel=0.02, segments=2)

        # one joined grass-tuft patch per bed
        btv = []
        btf = []
        for gi in range(14):
            gx = math.sin(gi * 2.3 + side) * 0.72
            gy = math.cos(gi * 1.7 + side * 2.0) * 0.34
            gs = 0.75 + 0.25 * math.sin(gi * 1.1 + side)
            grot = (0.0, 0.0, gi * 0.8 + side)
            _append_mesh_data(btv, btf, None, sq_tuft_mesh,
                              (gx, gy, 0.15 * gs), grot,
                              (gs, gs, gs), 0)
        _new_mesh_obj("SqBedTufts", btv, btf, [sq_grass_mat], None,
                      parent=square, loc=(bx, by, 0.40), smooth=True)

        for fi in range(24):
            fx = bx + math.sin(fi * 1.9 + side * 2.0) * 0.78
            fy = by + math.cos(fi * 2.4 + side) * 0.36
            h = 0.45 + 0.40 * (0.5 + 0.5 * math.sin(fi * 1.3 + side))
            ci = (fi * 3 + int(side + 2.0)) % len(sq_flower_meshes)
            sc = 0.95 + 0.22 * math.sin(fi * 1.7 + side)
            _add_flower(square, fx, fy, 0.40, h,
                        sq_flower_meshes[ci], sq_stem_mesh, sc,
                        sway, dry_plants, dry_scale=0.55,
                        dry_rot=(0.75, 0.05, 0.08 * side),
                        sway_amp=0.045, phase=fi * 1.4 + side)

        # tall 0.7-1.1 shrubs
        for si in range(3):
            sx = bx + (si - 1) * 0.62
            sy = by + 0.14 * math.sin(si * 2.0 + side)
            for li in range(5):
                if li == 0:
                    ox = 0.0
                    oy = 0.0
                    lz = 0.55
                    sxy = 2.1
                    sz = 2.8
                else:
                    ang = li * 1.57 + si
                    ox = 0.16 * math.cos(ang)
                    oy = 0.13 * math.sin(ang)
                    lz = 0.47
                    sxy = 1.8
                    sz = 2.4
                sxy *= 1.0 + 0.10 * math.sin(si * 1.3 + li)
                sz *= 1.0 + 0.10 * math.cos(si * 1.1 + li)
                lrot = (0.0, 0.0, li * 1.2 + si)
                lsc = (sxy, sxy * 0.9, sz)
                lf = _inst("SqShrub", sq_leaf_dark_mesh, square,
                           (sx + ox, sy + oy, lz), lrot, lsc)
                drot = (0.28, 0.12, lrot[2])
                dsc = (lsc[0] * 0.80, lsc[1] * 0.80, lsc[2] * 0.80)
                dry_plants.append((lf, lsc, dsc, lrot, drot))
                sway.append((lf, lrot, drot, 0.018,
                             1.0 + 0.2 * math.sin(si + li), si + li))

    # ---------- bench (kept) ----------
    bench_empty = base.empty("BenchRoot", (0.0, 0.0, 0.0), parent=square)
    for sy in (-0.19, -0.06, 0.07, 0.20):
        base.box("SeatSlat", (3.60, 0.11, 0.06),
                 (0.0, sy, 0.49), wood_mat, parent=bench_empty,
                 bevel=0.018, segments=2)
    for lx in (-1.62, 1.62):
        for ly in (-0.18, 0.18):
            base.box("BenchLeg", (0.12, 0.12, 0.46),
                     (lx, ly, 0.23), wood_dark, parent=bench_empty,
                     bevel=0.015, segments=2)
        base.box("BackPost", (0.12, 0.12, 1.25),
                 (lx, 0.245, 0.625), wood_dark, parent=bench_empty,
                 bevel=0.015, segments=2)
        base.box("ArmRest", (0.10, 0.50, 0.06),
                 (lx + (0.12 if lx > 0 else -0.12), 0.0, 0.72),
                 wood_mat, parent=bench_empty, bevel=0.015, segments=2)
        base.box("ArmPost", (0.08, 0.08, 0.20),
                 (lx + (0.12 if lx > 0 else -0.12), -0.18, 0.62),
                 wood_dark, parent=bench_empty, bevel=0.012, segments=2)
    for bz in (0.72, 0.95, 1.18):
        base.box("BackSlat", (3.60, 0.06, 0.16),
                 (0.0, 0.285, bz), wood_mat, parent=bench_empty,
                 bevel=0.018, segments=2)
    for cx in (-1.45, 1.45):
        base.box("SeatSupport", (0.10, 0.42, 0.10),
                 (cx, 0.0, 0.43), wood_dark, parent=bench_empty,
                 bevel=0.015, segments=2)

    # keep roofs evenly sunlit: overlapping houses, tree crowns and bunting
    # must not cast hard shadows onto the roofs
    for ob in square.children:
        nm = ob.name
        if nm.startswith(("Roof", "Gable", "House", "Chimney", "Ridge",
                          "LeafCluster", "Bunt")):
            ob.visible_shadow = False

    # ============================================================
    # GARDEN
    # ============================================================
    base.box("GdLushGround", (12.0, 6.4, 0.2),
             (0.0, 0.2, -0.1), gd_ground, parent=garden,
             bevel=0.01, segments=1)
    base.box("GdDryGround", (120.0, 90.0, 0.2),
             (0.0, -48.0, -0.1), dry_earth, parent=garden,
             bevel=0.01, segments=1)

    # one path of irregular round-cornered stones, no centre gap
    for iy in range(20):
        wy = 2.85 - iy * 0.305
        for ci in range(3):
            wx = (ci - 1) * 0.44 + 0.035 * math.sin(iy * 1.7 + ci * 2.1)
            wyy = wy + 0.04 * math.cos(iy * 1.3 + ci * 1.9)
            sx = 0.64 + 0.10 * math.sin(iy * 1.1 + ci * 2.3)
            sy = 0.48 + 0.08 * math.cos(iy * 1.4 + ci * 1.2)
            sz = 0.18 + 0.04 * math.sin(iy * 2.0 + ci)
            rz = 0.28 * math.sin(iy * 0.9 + ci * 1.8)
            _inst("WalkStone", gd_walk_stone, garden,
                  (wx, wyy, 0.035), (0.0, 0.0, rz), (sx, sy, sz))

    # moss along the path gaps, one mesh
    path_moss_v = []
    path_moss_f = []
    sv_small, sf_small = _unit_sphere(2, 5)
    for i in range(52):
        my = 2.60 - i * 0.108
        if i % 3 == 0:
            mx = 0.44 * math.sin(i * 2.1)
        else:
            mx = 0.63 if (i % 2 == 0) else -0.63
        _append_geom(path_moss_v, path_moss_f, None, sv_small, sf_small,
                     (mx, my, 0.048), (0.0, 0.0, i * 0.7),
                     (0.07 + 0.04 * abs(math.sin(i * 1.4)),
                      0.06 + 0.02 * abs(math.cos(i * 1.1)), 0.026), 0)
    _new_mesh_obj("PathMoss", path_moss_v, path_moss_f, [moss_mat], None,
                  parent=garden, smooth=True)

    puddles = [
        (0.20, -1.25), (-0.25, 0.75), (1.45, 1.55), (-1.60, 0.35),
        (2.15, -1.45), (-2.00, -1.05), (0.12, 2.10), (-0.42, -2.20)
    ]
    for pi, (px, py) in enumerate(puddles):
        sc = (0.65 + 0.20 * math.sin(pi * 1.7),
              0.45 + 0.12 * math.cos(pi * 1.1), 0.018)
        _inst("Puddle", puddle_mesh, garden, (px, py, 0.045),
              (0.0, 0.0, pi * 0.7), sc)

    # picket fence and gate
    for side in (-1.0, 1.0):
        start = side * 0.92
        for i in range(20):
            fx = start + side * (i * 0.18)
            if abs(fx) > 4.45:
                break
            _inst("Picket", picket_mesh, garden, (fx, -3.0, 0.45),
                  (0.0, 0.0, 0.0))
        rail_x = side * 2.65
        base.box("FenceRailLow", (3.45, 0.07, 0.08),
                 (rail_x, -2.96, 0.32), white_wood, parent=garden,
                 bevel=0.012, segments=2)
        base.box("FenceRailHigh", (3.45, 0.07, 0.08),
                 (rail_x, -2.96, 0.66), white_wood, parent=garden,
                 bevel=0.012, segments=2)
    for gx in (-0.86, 0.86):
        base.box("GatePost", (0.14, 0.14, 1.10),
                 (gx, -3.0, 0.55), white_wood, parent=garden,
                 bevel=0.02, segments=2)
    for side in (-1.0, 1.0):
        leaf_x = side * 0.42
        base.box("GateRailLow", (0.78, 0.06, 0.08),
                 (leaf_x, -2.98, 0.24), white_wood, parent=garden,
                 bevel=0.012, segments=2)
        base.box("GateRailHigh", (0.78, 0.06, 0.08),
                 (leaf_x, -2.98, 0.64), white_wood, parent=garden,
                 bevel=0.012, segments=2)
        for gi in range(4):
            px = leaf_x - 0.28 + gi * 0.187
            _inst("GatePicket", picket_mesh, garden, (px, -2.99, 0.45),
                  (0.0, 0.0, 0.0))

    # ---------- cottage ----------
    base.box("CottageBody", (4.0, 2.2, 2.6),
             (0.0, 4.1, 1.3), cottage_wall, parent=garden,
             bevel=0.04, segments=3)
    base.box("CottagePlinth", (4.1, 2.3, 0.25),
             (0.0, 4.1, 0.125), stone_mat, parent=garden,
             bevel=0.03, segments=2)

    c_eaves = 2.65
    c_half = 1.10 + 0.35
    c_rise = 1.30
    c_slope = math.atan2(c_rise, c_half)
    c_len = math.sqrt(c_rise * c_rise + c_half * c_half) + 0.12
    base.box("CottageRoofFront", (4.45, c_len, 0.10),
             (0.0, 4.1 - c_half * 0.5, c_eaves + c_rise * 0.5),
             cottage_roof, parent=garden, bevel=0.02,
             rot=(c_slope, 0.0, 0.0), segments=2)
    base.box("CottageRoofBack", (4.45, c_len, 0.10),
             (0.0, 4.1 + c_half * 0.5, c_eaves + c_rise * 0.5),
             cottage_roof, parent=garden, bevel=0.02,
             rot=(-c_slope, 0.0, 0.0), segments=2)
    _make_gable(garden, -2.0, 4.1, 2.6, 2.2, c_rise,
                cottage_wall, "CottageGableL")
    _make_gable(garden, 2.0, 4.1, 2.6, 2.2, c_rise,
                cottage_wall, "CottageGableR")
    base.cyl("CottageRidge", 0.075, 4.55, (0.0, 4.1, c_eaves + c_rise + 0.03),
             cottage_roof, parent=garden,
             rot=(0.0, math.pi * 0.5, 0.0), sides=8, bevel=0.01)

    # many small green roof-moss tufts in one mesh
    roof_moss_v = []
    roof_moss_f = []
    for i in range(110):
        u = (i * 0.6180339) % 1.0
        v = (i * 0.377 + 0.13) % 1.0
        mx = -1.95 + 3.90 * u
        side = i % 2
        ss = -0.52 + 1.04 * v
        if side == 0:
            my = 4.1 - c_half * 0.5 + ss * math.cos(c_slope)
            mz = c_eaves + c_rise * 0.5 + ss * math.sin(c_slope) + 0.095
        else:
            my = 4.1 + c_half * 0.5 + ss * math.cos(c_slope)
            mz = c_eaves + c_rise * 0.5 - ss * math.sin(c_slope) + 0.095
        for j in range(2):
            rr = 0.055 + 0.055 * abs(math.sin(i * 1.7 + j * 2.1))
            _append_geom(roof_moss_v, roof_moss_f, None,
                         sv_small, sf_small,
                         (mx + 0.08 * math.sin(i * 1.1 + j),
                          my + 0.05 * math.cos(i * 0.9 + j),
                          mz + 0.015 * j),
                         (0.0, 0.0, i * 0.7 + j),
                         (rr * 1.7, rr * 1.3, rr * 0.55), 0)
    _new_mesh_obj("CottageRoofMoss", roof_moss_v, roof_moss_f,
                  [moss_mat], None, parent=garden, smooth=True)

    # round-topped blue door
    base.box("CottageDoorLow", (0.80, 0.07, 1.20),
             (0.0, 2.94, 0.60), door_blue, parent=garden,
             bevel=0.03, segments=2)
    base.cyl("CottageDoorTop", 0.40, 0.07, (0.0, 2.94, 1.20),
             door_blue, parent=garden,
             rot=(math.pi * 0.5, 0.0, 0.0), sides=24, bevel=0.02)
    base.ball("CottageDoorKnob", 0.045, (0.25, 2.89, 0.94),
              brass_mat, parent=garden, detail=1)
    base.box("CottageStep", (1.20, 0.45, 0.12),
             (0.0, 2.82, 0.06), stone_mat, parent=garden,
             bevel=0.02, segments=2)

    # warm cottage windows, only these stay warm
    for wx in (-1.25, 1.25):
        base.box("CottageWinFrame", (0.72, 0.08, 0.90),
                 (wx, 2.90, 1.55), win_frame, parent=garden,
                 bevel=0.02, segments=2)
        base.box("CottageWinGlass", (0.56, 0.06, 0.74),
                 (wx, 2.86, 1.55), win_glass_warm, parent=garden,
                 bevel=0.01, segments=2)
        base.box("CottageMullV", (0.035, 0.04, 0.74),
                 (wx, 2.83, 1.55), win_frame, parent=garden,
                 bevel=0.005, segments=1)
        base.box("CottageMullH", (0.56, 0.04, 0.035),
                 (wx, 2.83, 1.55), win_frame, parent=garden,
                 bevel=0.005, segments=1)

    # crooked chimney
    base.box("CottageChimney", (0.40, 0.40, 1.40),
             (1.20, 4.45, 3.35), chimney_mat, parent=garden,
             bevel=0.03, rot=(0.08, 0.12, 0.04), segments=2)
    base.box("CottageChimneyCap", (0.52, 0.52, 0.14),
             (1.28, 4.48, 4.10), stone_mat, parent=garden,
             bevel=0.02, rot=(0.08, 0.12, 0.04), segments=2)

    # climbing rose foliage, two batched wall layers
    rose_leaf_v0 = []
    rose_leaf_f0 = []
    rose_leaf_v1 = []
    rose_leaf_f1 = []
    for i in range(150):
        if i % 4 == 0:
            x = -0.78 + 1.56 * ((i * 7) % 150) / 150.0
            z = 1.36 + 0.52 * (1.0 - abs(x) / 0.85) + 0.12 * math.sin(i * 1.7)
        else:
            s = -1.0 if (i % 2 == 0) else 1.0
            u = ((i * 13) % 150) / 150.0
            x = s * (0.54 + 1.62 * u)
            z = 0.16 + 2.88 * ((i * 17) % 150) / 150.0
        if z < 0.12:
            z = 0.12
        if z > 3.18:
            z = 3.18
        if abs(x) < 0.50 and z < 1.48:
            continue
        sc = (0.10 + 0.07 * abs(math.sin(i * 1.3)),
              0.024, 0.07 + 0.05 * abs(math.cos(i * 1.1)))
        rot = (0.0, 0.0, i * 0.7)
        if i % 2 == 0:
            _append_geom(rose_leaf_v0, rose_leaf_f0, None,
                         sv_small, sf_small, (x, 2.945, z),
                         rot, sc, 0)
        else:
            _append_geom(rose_leaf_v1, rose_leaf_f1, None,
                         sv_small, sf_small, (x, 2.955, z),
                         rot, sc, 0)
    _new_mesh_obj("RoseLeavesDark", rose_leaf_v0, rose_leaf_f0,
                  [gd_leaf_dark], None, parent=garden, smooth=True)
    _new_mesh_obj("RoseLeavesLight", rose_leaf_v1, rose_leaf_f1,
                  [gd_leaf_mat], None, parent=garden, smooth=True)

    # rose flower heads around the door and up to the roof
    for i in range(34):
        if i % 4 == 0:
            x = -0.72 + 1.44 * ((i * 5) % 34) / 34.0
            z = 1.42 + 0.42 * (1.0 - abs(x) / 0.8) + 0.10 * math.sin(i * 1.3)
        else:
            s = -1.0 if (i % 2 == 0) else 1.0
            u = ((i * 11) % 34) / 34.0
            x = s * (0.58 + 1.50 * u)
            z = 0.34 + 2.72 * ((i * 7) % 34) / 34.0
        if abs(x) < 0.48 and z < 1.48:
            continue
        sc = 0.86 + 0.28 * abs(math.sin(i * 1.7))
        _inst("RoseHead", rose_meshes[i % 3], garden,
              (x, 2.865, z), (math.pi * 0.5, 0.0, 0.0),
              (sc, sc, sc))

    # ivy batch on the cottage wall
    ivy_v = []
    ivy_f = []
    for i in range(170):
        s = -1.0 if (i % 2 == 0) else 1.0
        u = ((i * 19) % 170) / 170.0
        v = ((i * 29) % 170) / 170.0
        if i % 5 == 0:
            x = -2.08 + 4.16 * u
            z = 2.72 + 0.45 * v
        else:
            x = s * (1.42 + 0.78 * u)
            z = 0.12 + 2.95 * v
        if abs(x) < 0.50 and z < 1.50:
            continue
        sc = (0.08 + 0.06 * abs(math.sin(i * 1.4)),
              0.022, 0.06 + 0.05 * abs(math.cos(i * 1.2)))
        _append_geom(ivy_v, ivy_f, None, sv_small, sf_small,
                     (x, 2.965, z), (0.0, 0.0, i * 0.9), sc, 0)
    _new_mesh_obj("CottageIvy", ivy_v, ivy_f, [ivy_mat], None,
                  parent=garden, smooth=True)

    # ---------- helper to place combined garden plants ----------
    def _place_plant(mesh_data, base_h, x, y, height, xy_scale, phase,
                     tilt_x=0.0, tilt_y=0.0, yaw=0.0, sway_amp=0.045,
                     name="GdPlant"):
        ob = _inst(name, mesh_data, garden, (x, y, 0.02),
                   (tilt_x, tilt_y, yaw),
                   (xy_scale, xy_scale, height / base_h))
        brot = (tilt_x, tilt_y, yaw)
        sway.append((ob, brot, brot, sway_amp,
                     1.1 + 0.3 * math.sin(phase * 1.7), phase))
        return ob

    def _flower_color(x, y, side):
        ix = int(math.floor((x + 6.0) * 1.05))
        iy = int(math.floor((y + 3.0) * 1.25))
        return (ix * 5 + iy * 11 + (0 if side < 0 else 7)) % len(gd_flower_meshes)

    def _place_flower(x, y, height, ci, xy_scale, phase):
        yaw = 0.7 * math.sin(x * 3.1 + y * 2.3)
        return _place_plant(gd_flower_meshes[ci % len(gd_flower_meshes)],
                            0.30, x, y, height, xy_scale, phase,
                            0.0, 0.0, yaw, 0.045, "GdFlower")

    # low border next to path: 0.20-0.45
    for side in (-1.0, 1.0):
        for iy in range(21):
            yy = -2.75 + iy * 0.28
            for j in range(3):
                xx = side * (0.86 + j * 0.30 +
                             0.05 * math.sin(iy * 1.7 + j * 2.3 + side))
                yy2 = yy + 0.06 * math.cos(iy * 1.3 + j * 1.9)
                h = 0.22 + 0.20 * (0.5 + 0.5 * math.sin(iy * 1.1 + j * 1.7 + side))
                sc = 0.90 + 0.25 * math.sin(iy * 1.9 + j * 1.1 + side)
                phase = iy * 1.2 + j * 1.7 + side
                ci = _flower_color(xx, yy2, side)
                _place_flower(xx, yy2, h, ci, sc, phase)

    # second height step behind it: 0.50-0.80
    for side in (-1.0, 1.0):
        for iy in range(19):
            yy = -2.65 + iy * 0.31
            for j in range(3):
                xx = side * (1.34 + j * 0.36 +
                             0.06 * math.sin(iy * 1.5 + j * 2.1 + side))
                yy2 = yy + 0.06 * math.sin(iy * 1.7 + j * 1.3)
                h = 0.50 + 0.30 * (0.5 + 0.5 * math.sin(iy * 1.4 + j * 1.9 + side))
                sc = 0.92 + 0.24 * math.cos(iy * 1.6 + j * 1.2 + side)
                phase = iy * 1.3 + j * 1.9 + side * 2.0
                ci = _flower_color(xx, yy2, side)
                _place_flower(xx, yy2, h, ci, sc, phase)

    # outer bed fill
    for side in (-1.0, 1.0):
        for iy in range(17):
            yy = -2.70 + iy * 0.34
            for j in range(4):
                xx = side * (2.08 + j * 0.52 +
                             0.08 * math.sin(iy * 1.9 + j * 1.7 + side))
                yy2 = yy + 0.08 * math.cos(iy * 1.2 + j * 2.2)
                if abs(xx) > 4.55:
                    continue
                if side > 0.0 and (xx - 2.6) * (xx - 2.6) + (yy2 - 1.2) * (yy2 - 1.2) < 0.55 * 0.55:
                    continue
                h = 0.36 + 0.38 * (0.5 + 0.5 * math.sin(iy * 1.3 + j * 2.0 + side))
                sc = 0.90 + 0.24 * math.sin(iy * 1.8 + j * 1.4 + side)
                phase = iy * 1.6 + j * 1.3 + side * 3.0
                ci = _flower_color(xx, yy2, side)
                _place_flower(xx, yy2, h, ci, sc, phase)

    # tall step near cottage wall, only x beyond 1.8 from the path
    for side in (-1.0, 1.0):
        for i in range(6):
            xx = side * (2.15 + 0.42 * i + 0.06 * math.sin(i * 1.7 + side))
            yy = 2.25 + 0.65 * ((i * 5) % 6) / 6.0
            hh = 1.0 + 0.55 * ((i * 3) % 6) / 6.0
            if hh > 1.65:
                hh = 1.65
            ci = _flower_color(xx, yy, side)
            _place_flower(xx, yy, hh, ci, 1.05 + 0.20 * math.sin(i * 1.3 + side),
                          i * 1.2 + side)

    # sunflowers and hollyhocks near the cottage wall
    for side in (-1.0, 1.0):
        for i in range(5):
            xx = side * (1.95 + 0.40 * i + 0.05 * math.sin(i * 1.7 + side))
            yy = 2.38 + 0.45 * ((i * 3) % 5) / 5.0
            if i % 2 == 0:
                _place_plant(holly_meshes[i % 2], 1.45, xx, yy,
                             1.10 + 0.25 * ((i * 2) % 5) / 5.0,
                             0.95, i * 1.2 + side, 0.0, 0.0,
                             i * 0.8, 0.035, "GdHollyhock")
            else:
                _place_plant(sunflower_mesh, 0.30, xx, yy,
                             1.05 + 0.35 * ((i * 3) % 5) / 5.0,
                             0.95, i * 1.4 + side,
                             0.32, 0.08 * side, i * 0.7, 0.035,
                             "GdSunflower")

    # tall blooming plants framing the gate from both sides
    gate_spots = [
        (1.18, -2.58), (1.52, -2.18),
        (1.85, -1.78), (1.38, -1.58)
    ]
    for side in (-1.0, 1.0):
        for gi, (ax, ay) in enumerate(gate_spots):
            xx = side * ax
            yy = ay + 0.05 * math.sin(gi * 1.7 + side)
            if gi % 2 == 0:
                _place_plant(holly_meshes[gi % 2], 1.45, xx, yy,
                             1.35 + 0.15 * math.sin(gi + side),
                             1.0, gi * 1.1 + side, 0.0, 0.0,
                             gi * 0.9, 0.035, "GdGateHolly")
            else:
                _place_plant(sunflower_mesh, 0.30, xx, yy,
                             1.35 + 0.18 * math.cos(gi * 1.3 + side),
                             1.0, gi * 1.5 + side,
                             0.35, 0.10 * side, gi * 0.8, 0.035,
                             "GdGateSunflower")

    # big wet leaves
    for li in range(110):
        side = -1.0 if (li % 2 == 0) else 1.0
        lx = side * (0.82 + 3.65 * ((li * 13) % 110) / 110.0)
        ly = -2.58 + 5.30 * ((li * 19) % 110) / 110.0
        lh = 0.08 + 0.26 * (0.5 + 0.5 * math.sin(li * 1.7))
        s = 1.05 + 0.65 * (0.5 + 0.5 * math.cos(li * 1.2))
        lrot = (0.05 * math.sin(li * 1.1), 0.05 * math.cos(li * 0.9),
                li * 0.8)
        lsc = (s, s * 0.58, s * 0.12)
        me = gd_leaf_dark_mesh if (li % 3 == 0) else gd_leaf_mesh
        lf = _inst("GdLeaf", me, garden, (lx, ly, lh), lrot, lsc)
        sway.append((lf, lrot, lrot, 0.03,
                     1.1 + 0.3 * math.sin(li * 0.7), li * 1.3))

    # shrubs
    for si in range(12):
        side = -1.0 if (si % 2 == 0) else 1.0
        sx = side * (2.45 + 1.45 * ((si * 5) % 12) / 12.0)
        sy = -2.10 + 4.30 * ((si * 7) % 12) / 12.0
        for bi in range(3):
            bx = sx + 0.18 * math.sin(bi * 2.1 + si)
            by2 = sy + 0.14 * math.cos(bi * 1.6 + si)
            bs = 1.45 + 0.30 * math.sin(si * 1.3 + bi)
            lrot = (0.0, 0.0, bi * 1.2 + si)
            lsc = (bs, bs * 0.9, bs * 0.85)
            lf = _inst("GdShrub", gd_leaf_dark_mesh, garden,
                       (bx, by2, 0.58 + 0.12 * bi), lrot, lsc)
            sway.append((lf, lrot, lrot, 0.022,
                         1.0 + 0.2 * math.sin(si), si + bi))

    # groundcover batches, so no lawn is bare
    for side in (-1.0, 1.0):
        for band in range(2):
            gv = []
            gf = []
            y0 = -2.75 if band == 0 else -0.10
            y1 = -0.10 if band == 0 else 2.80
            mat_i = 0 if (band == 0) else 1
            for gi in range(150):
                u = ((gi * 0.6180339) % 1.0)
                v = ((gi * 0.377 + 0.11) % 1.0)
                gx = side * (0.80 + 3.65 * u)
                gy = y0 + (y1 - y0) * v
                ang = gi * 1.3 + side * 0.7
                ln = 0.15 + 0.10 * abs(math.sin(gi * 1.1))
                wd = 0.18 + 0.10 * abs(math.cos(gi * 1.4))
                _append_geom(gv, gf, None, _LEAF_V, _LEAF_F,
                             (gx, gy, 0.030), (0.0, 0.0, ang),
                             (ln, wd, 0.20), 0)
            _new_mesh_obj("GdGroundCover", gv, gf,
                          [gd_leaf_dark if mat_i == 0 else gd_leaf_mat],
                          None, parent=garden, smooth=False)

    # two round bushes
    base.ball("RoundBushL", 0.56, (-3.12, 1.82, 0.54),
              gd_leaf_dark, parent=garden, scale=(1.15, 1.05, 0.95), detail=2)
    base.ball("RoundBushR", 0.56, (3.12, 1.82, 0.54),
              gd_leaf_dark, parent=garden, scale=(1.15, 1.05, 0.95), detail=2)

    # small fruit tree on each side
    for tx, ty, sd in ((-3.72, 1.05, 2.7), (3.72, 0.85, 5.2)):
        _make_tree(garden, tx, ty, 1.22, 0.96,
                   gd_trunk_mat, gd_trunk_mat,
                   [gd_leaf_mesh, gd_leaf_dark_mesh], sway, dry_plants=None,
                   n_leaves=12, seed=sd, leaf_scale=3.15, dry_scale=1.0)
        for fi in range(8):
            ang = fi * 2.399 + sd
            rad = 0.72 * (0.35 + 0.45 * ((fi % 3) / 2.0))
            fz = 1.72 + 0.45 * math.sin(fi * 1.7 + sd)
            fruit_mat = sq_flower_meshes[0].materials[0] if False else None
            fm = base.mat("PL_FruitRed", "#D93A3A", rough=0.35, coat=0.3,
                          variation=0.05) if (fi % 2 == 0) else \
                 base.mat("PL_FruitOrange", "#F08A2A", rough=0.35, coat=0.3,
                          variation=0.05)
            base.ball("Fruit", 0.065,
                      (tx + math.cos(ang) * rad,
                       ty + math.sin(ang) * rad, fz),
                      fm, parent=garden, detail=1)

    # bird bath
    base.cyl("BirdBathBase", 0.14, 0.12, (2.60, 1.20, 0.06),
             stone_mat, parent=garden, sides=12, bevel=0.02)
    base.cyl("BirdBathStem", 0.10, 0.50, (2.60, 1.20, 0.36),
             stone_mat, parent=garden, sides=12, bevel=0.02)
    base.cyl("BirdBathBasin", 0.38, 0.10, (2.60, 1.20, 0.64),
             stone_mat, parent=garden, sides=18, bevel=0.04)
    base.cyl("BirdBathWater", 0.30, 0.025, (2.60, 1.20, 0.705),
             bird_water, parent=garden, sides=18, bevel=0.01)

    # ---------- backdrop trees and hills behind the cottage ----------
    for tx, ty, th, cr, sd in ((-5.0, 9.0, 2.6, 2.0, 1.0),
                               (4.6, 10.0, 2.8, 2.1, 2.2),
                               (-1.8, 12.0, 2.5, 1.9, 3.4),
                               (7.2, 8.6, 2.4, 1.8, 4.6)):
        _make_tree(garden, tx, ty, th, cr,
                   gd_trunk_mat, gd_trunk_mat,
                   [gd_leaf_mesh, gd_leaf_dark_mesh], sway, dry_plants=None,
                   n_leaves=12, seed=sd, leaf_scale=4.0, dry_scale=1.0)
    _inst("HillBackA", hill_mesh, garden, (0.0, 28.0, -2.0),
          (0.0, 0.0, 0.0), (25.0, 8.0, 6.0))
    _inst("HillBackB", hill_mesh, garden, (-22.0, 31.0, -3.0),
          (0.0, 0.0, 0.4), (20.0, 7.0, 5.0))
    _inst("HillBackC", hill_mesh, garden, (22.0, 32.0, -3.0),
          (0.0, 0.0, 0.8), (21.0, 7.0, 5.2))

    # ---------- drought outside the garden: cracked polygons and dead tufts ----------
    crack_v = []
    crack_f = []
    gx_n = 17
    gy_n = 22
    pts = []
    for iy in range(gy_n):
        row = []
        for ix in range(gx_n):
            x = -18.0 + ix * (36.0 / (gx_n - 1))
            y = -4.2 - iy * (31.0 / (gy_n - 1))
            x += 0.55 * math.sin(ix * 1.7 + iy * 2.3) + 0.22 * math.sin(ix * 4.1 + iy * 0.7)
            y += 0.45 * math.cos(ix * 1.3 + iy * 1.9)
            row.append((x, y))
        pts.append(row)
    for iy in range(gy_n):
        for ix in range(gx_n - 1):
            if (ix * 7 + iy * 11) % 13 != 0:
                _append_ground_line(crack_v, crack_f, None,
                                    pts[iy][ix], pts[iy][ix + 1],
                                    0.045, 0.012, 0)
    for iy in range(gy_n - 1):
        for ix in range(gx_n):
            if (ix * 5 + iy * 3) % 11 != 0:
                _append_ground_line(crack_v, crack_f, None,
                                    pts[iy][ix], pts[iy + 1][ix],
                                    0.045, 0.012, 0)
    for iy in range(gy_n - 1):
        for ix in range(gx_n - 1):
            if (ix * 3 + iy * 7) % 5 == 0:
                _append_ground_line(crack_v, crack_f, None,
                                    pts[iy][ix], pts[iy + 1][ix + 1],
                                    0.035, 0.012, 0)
    _new_mesh_obj("DroughtCracks", crack_v, crack_f, [crack_mat], None,
                  parent=garden, smooth=False)

    # all dead tufts in one patch mesh
    dry_tuft_v = []
    dry_tuft_f = []
    cone_v, cone_f = _cone_geom(4)
    for i in range(72):
        tx = -16.0 + 32.0 * ((i * 37) % 72) / 72.0 + 0.3 * math.sin(i * 1.7)
        ty = -4.3 - 23.0 * ((i * 53) % 72) / 72.0 + 0.3 * math.cos(i * 1.3)
        for b in range(3):
            ang = b * 2.1 + i * 0.7
            hh = 0.14 + 0.28 * abs(math.sin(i * 1.1 + b * 1.7))
            _append_geom(dry_tuft_v, dry_tuft_f, None, cone_v, cone_f,
                         (tx + 0.04 * math.cos(ang),
                          ty + 0.04 * math.sin(ang), 0.0),
                         (0.25 * math.sin(ang), 0.25 * math.cos(ang), ang),
                         (0.035, 0.035, hh), 0)
    _new_mesh_obj("DroughtTuftPatch", dry_tuft_v, dry_tuft_f,
                  [dry_grass_mat], None, parent=garden, smooth=False)

    _make_dry_tree(garden, -4.5, -12.5, 3.8, dry_wood)
    _make_dry_tree(garden, 5.5, -17.0, 4.2, dry_wood)

    _inst("HazeHillA", haze_hill_mesh, garden, (-16.0, -50.0, -2.0),
          (0.0, 0.0, 0.0), (36.0, 10.0, 7.0))
    _inst("HazeHillB", haze_hill_mesh, garden, (12.0, -53.0, -2.5),
          (0.0, 0.0, 0.6), (32.0, 9.0, 6.5))
    _inst("HazeHillC", haze_hill_mesh, garden, (36.0, -50.0, -3.0),
          (0.0, 0.0, 1.1), (30.0, 9.0, 6.2))

    place = Place()
    place.square = square
    place.garden = garden
    place.bench = bench_empty
    place.bench_seats = [-1.45, -0.87, -0.29, 0.29, 0.87, 1.45]
    place._dry_mats = dry_mats
    place._dry_plants = dry_plants
    place._sway = sway
    place._dryv = 0.0
    place.set_dry(0.0)
    place.set_flowers_sway(0.0)
    return place