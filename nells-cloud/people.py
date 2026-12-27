import bpy
import math
from mathutils import Vector, Quaternion, Matrix
import base

IDENT = Quaternion((1.0, 0.0, 0.0, 0.0))
ARM_U = 0.21
ARM_F = 0.21
LEG_U = 0.345
LEG_F = 0.335
HIP_Z = 0.78
CHEST_Z = 0.31
HEAD_Z = 0.29
PEL_HALF = 0.16
SOLE_OFF = Vector((0.0, -0.06, -0.11))

PARENTS = {
    'Body': 'root', 'Chest': 'Body', 'Head': 'Chest',
    'Shoulder_L': 'Chest', 'Elbow_L': 'Shoulder_L', 'Hand_L': 'Elbow_L',
    'Shoulder_R': 'Chest', 'Elbow_R': 'Shoulder_R', 'Hand_R': 'Elbow_R',
    'Hip_L': 'Body', 'Knee_L': 'Hip_L', 'Ankle_L': 'Knee_L',
    'Hip_R': 'Body', 'Knee_R': 'Hip_R', 'Ankle_R': 'Knee_R',
}

EXPR = {
    'neutral': {'mouth': 'line', 'dz': 0.0, 'tilt': 0.0, 'inw': 0.0, 'eye': 1.0},
    'smile': {'mouth': 'smile', 'dz': 0.004, 'tilt': 0.07, 'inw': 0.0, 'eye': 1.0},
    'joy': {'mouth': 'joy', 'dz': 0.026, 'tilt': 0.10, 'inw': 0.0, 'eye': 0.86},
    'sad': {'mouth': 'sad', 'dz': -0.016, 'tilt': 0.30, 'inw': 0.022, 'eye': 0.94},
    'wow': {'mouth': 'wow', 'dz': 0.045, 'tilt': 0.0, 'inw': 0.0, 'eye': 1.14},
    'shy': {'mouth': 'shy', 'dz': 0.004, 'tilt': 0.22, 'inw': 0.010, 'eye': 0.96},
}


def _two_bone(A, T, a, b, P):
    v = Vector(T) - Vector(A)
    d = v.length
    if d < 1e-5:
        v = Vector((0.0, 0.0, -1.0))
        d = 1e-5
    u = v / d
    dmax = a + b - 0.004
    dmin = abs(a - b) + 0.015
    dc = d
    if dc > dmax:
        dc = dmax
    if dc < dmin:
        dc = dmin
    T2 = Vector(A) + u * dc
    p = Vector(P)
    pp = p - u * p.dot(u)
    if pp.length < 1e-4:
        alt = Vector((0.0, 0.0, 1.0)) if abs(u.z) < 0.9 else Vector((1.0, 0.0, 0.0))
        pp = alt - u * alt.dot(u)
    n = pp.normalized()
    ca = (a * a + dc * dc - b * b) / (2.0 * a * dc)
    if ca > 1.0:
        ca = 1.0
    if ca < -1.0:
        ca = -1.0
    sa = math.sqrt(max(0.0, 1.0 - ca * ca))
    E = Vector(A) + u * (a * ca) + n * (a * sa)
    d1 = E - Vector(A)
    d2 = T2 - E
    if d1.length < 1e-6:
        d1 = -u
    else:
        d1 = d1.normalized()
    if d2.length < 1e-6:
        d2 = u
    else:
        d2 = d2.normalized()
    return d1, d2, n


def _frame_q(d1, d2, n):
    u = d1.cross(d2)
    if u.length < 1e-5:
        u = d1.cross(n)
    if u.length < 1e-5:
        alt = Vector((0.0, 0.0, 1.0)) if abs(d1.z) < 0.9 else Vector((1.0, 0.0, 0.0))
        u = d1.cross(alt)
    x1 = u.normalized()
    z1 = (-d1).normalized()
    y1 = z1.cross(x1).normalized()
    x1 = y1.cross(z1).normalized()
    m = Matrix(((x1.x, y1.x, z1.x), (x1.y, y1.y, z1.y), (x1.z, y1.z, z1.z)))
    return m.to_quaternion()


def _foot_cycle(adv, step, off):
    cyc = 2.0 * step
    f = (adv / cyc + off) % 1.0
    if f < 0.5:
        return step * 0.5 - f * cyc, 0.0, 0.0
    u = (f - 0.5) * 2.0
    e = u * u * (3.0 - 2.0 * u)
    rel = step * 0.5 * (2.0 * e - 1.0)
    sn = math.sin(math.pi * u)
    return rel, 0.14 * step * sn, 0.32 * sn


def _base_mats(skin, hair, brow, freckle=None):
    d = {
        'skin': (skin, dict(rough=0.5, sss=0.16, sheen=0.0, bump=0.08, bump_scale=70, coat=0.05)),
        'hair': (hair, dict(rough=0.55, sheen=0.35, bump=0.35, bump_scale=40)),
        'brow': (brow, dict(rough=0.5, sheen=0.2)),
        'eye': ('#1C1820', dict(rough=0.15, coat=0.8)),
        'white': ('#FFFFFF', dict(rough=0.3, emission='#FFFFFF', strength=0.5)),
        'mouth': ('#5A2430', dict(rough=0.6)),
        'tongue': ('#C9626A', dict(rough=0.5)),
    }
    if freckle is not None:
        d['freckle'] = (freckle, dict(rough=0.7))
    return d


class Person:
    def build(self, key, cfg):
        self.key = key
        self.scale = float(cfg.get('scale', 1.0))
        self.hs = float(cfg.get('hs', 1.0))
        self.sh_w = float(cfg.get('sh_w', 0.385))
        self.hip_w = float(cfg.get('hip_w', 0.139))
        self.crown_z = float(cfg.get('crown_z', 0.55))
        sc = self.scale
        self.root = base.empty(key + '_root')
        self.root.rotation_mode = 'QUATERNION'
        self.root.scale = (sc, sc, sc)
        self.root_q = IDENT.copy()
        self.root.rotation_quaternion = self.root_q
        self.root.location = (0.0, 0.0, 0.0)
        self.joints = {}
        self.q = {}
        self.arm_state = {}
        self.leg_state = {}
        self.look_state = None
        self.lean_f = 0.0
        self.lean_s = 0.0
        self.lean_t = 0.0
        self.yaw = 0.0
        J = self.joints
        J['Body'] = self._joint('Body', (0.0, 0.0, HIP_Z), self.root)
        J['Chest'] = self._joint('Chest', (0.0, 0.0, CHEST_Z), J['Body'])
        J['Head'] = self._joint('Head', (0.0, 0.0, HEAD_Z), J['Chest'])
        for sd, sx in (('L', 1.0), ('R', -1.0)):
            J['Shoulder_' + sd] = self._joint('Shoulder_' + sd, (sx * self.sh_w, 0.0, 0.25), J['Chest'])
            J['Elbow_' + sd] = self._joint('Elbow_' + sd, (0.0, 0.0, -ARM_U), J['Shoulder_' + sd])
            J['Hand_' + sd] = self._joint('Hand_' + sd, (0.0, 0.0, -ARM_F), J['Elbow_' + sd])
            J['Hip_' + sd] = self._joint('Hip_' + sd, (sx * self.hip_w, 0.0, 0.0), J['Body'])
            J['Knee_' + sd] = self._joint('Knee_' + sd, (0.0, 0.0, -LEG_U), J['Hip_' + sd])
            J['Ankle_' + sd] = self._joint('Ankle_' + sd, (0.0, 0.0, -LEG_F), J['Knee_' + sd])
        self.mat = {}
        for mn, spec in cfg['mats'].items():
            kw = spec[1] if len(spec) > 1 else {}
            self.mat[mn] = base.mat(key + '_' + mn, spec[0], **kw)
        self._body(cfg)
        self._head(cfg)
        self._extras(cfg)
        self.expr = 'neutral'
        self.blink = 0.0
        self.mouth_level = 0
        self.reset()

    def _joint(self, nm, loc, parent):
        o = base.empty(self.key + '_j_' + nm, loc, parent)
        o.rotation_mode = 'QUATERNION'
        self.joints[nm] = o
        self.q[nm] = IDENT.copy()
        return o

    def _setq(self, nm, q):
        self.q[nm] = q.copy()
        self.joints[nm].rotation_quaternion = q

    def _wq(self, nm):
        chain = []
        n = nm
        while n != 'root':
            chain.append(n)
            n = PARENTS[n]
        chain.reverse()
        q = self.root_q.copy()
        for n in chain:
            q = q @ self.q[n]
        return q

    def _body(self, cfg):
        key = self.key
        m = self.mat
        r = cfg['roles']
        J = self.joints
        tw = float(cfg.get('torso_w', 0.56))
        td = float(cfg.get('torso_d', 0.30))
        aw = float(cfg.get('arm_w', 1.0))
        lw = float(cfg.get('leg_w', 1.0))
        tt = float(cfg.get('torso_top', 0.30))
        tb = float(cfg.get('torso_bot', -0.34))
        base.box(key + '_pelvis', (tw * 0.93, td * 1.02, 0.26), (0.0, 0.0, -0.03), m[r['pelvis']], J['Body'], bevel=0.05)
        if cfg.get('stripe'):
            n = 6
            h = (tt - tb) / n
            for i in range(n):
                zc = tb + h * (i + 0.5)
                mk = 'stripe_a' if (i % 2 == 0) else 'stripe_b'
                base.box(key + '_tb%d' % i, (tw, td, h + 0.006), (0.0, 0.0, zc), m[r[mk]], J['Chest'], bevel=0.028)
        else:
            base.box(key + '_torso', (tw, td, tt - tb), (0.0, 0.0, (tt + tb) * 0.5), m[r['torso']], J['Chest'], bevel=0.05)
        base.cyl(key + '_neck', 0.085, 0.17, (0.0, 0.012, 0.33), m['skin'], J['Chest'], bevel=0.02, sides=16)
        for sd, sx in (('L', 1.0), ('R', -1.0)):
            sh = J['Shoulder_' + sd]
            el = J['Elbow_' + sd]
            hd = J['Hand_' + sd]
            hp = J['Hip_' + sd]
            kn = J['Knee_' + sd]
            an = J['Ankle_' + sd]
            base.box(key + '_shcap_' + sd, (0.195 * aw, 0.235 * aw, 0.17), (0.0, 0.0, 0.015), m[r['shoulder']], sh, bevel=0.05)
            base.ball(key + '_elb_' + sd, 0.092 * aw, (0.0, 0.0, 0.0), m[r['sleeve']], el, detail=2)
            if cfg.get('stripe'):
                for i, zc in enumerate((-0.045, -0.125, -0.205)):
                    mk = 'stripe_a' if (i % 2 == 0) else 'stripe_b'
                    base.box(key + '_ua%d_%s' % (i, sd), (0.175 * aw, 0.205 * aw, 0.088), (0.0, 0.0, zc), m[r[mk]], sh, bevel=0.03)
                    base.box(key + '_fa%d_%s' % (i, sd), (0.16 * aw, 0.19 * aw, 0.088), (0.0, 0.0, zc), m[r[mk]], el, bevel=0.03)
            else:
                base.box(key + '_uarm_' + sd, (0.175 * aw, 0.205 * aw, 0.28), (0.0, 0.0, -0.10), m[r['sleeve']], sh, bevel=0.05)
                base.box(key + '_farm_' + sd, (0.16 * aw, 0.19 * aw, 0.26), (0.0, 0.0, -0.105), m[r['sleeve']], el, bevel=0.045)
            base.box(key + '_cuff_' + sd, (0.175 * aw, 0.205 * aw, 0.055), (0.0, 0.0, -0.005), m[r['cuff']], hd, bevel=0.022)
            base.box(key + '_hand_' + sd, (0.15 * aw, 0.185 * aw, 0.22), (0.0, 0.0, -0.11), m[r['hand']], hd, bevel=0.045)
            if cfg.get('shorts'):
                base.box(key + '_thigh_' + sd, (0.255 * lw, 0.275 * lw, 0.27), (0.0, 0.0, -0.115), m[r['thigh']], hp, bevel=0.05)
                base.box(key + '_thigh2_' + sd, (0.20 * lw, 0.22 * lw, 0.20), (0.0, 0.0, -0.29), m[r['shin']], hp, bevel=0.05)
            else:
                base.box(key + '_thigh_' + sd, (0.255 * lw, 0.275 * lw, 0.38), (0.0, 0.0, -0.175), m[r['thigh']], hp, bevel=0.05)
            base.ball(key + '_knee_' + sd, 0.115 * lw, (0.0, 0.0, 0.0), m[r['knee']], kn, detail=2)
            base.box(key + '_shin_' + sd, (0.225 * lw, 0.245 * lw, 0.36), (0.0, 0.0, -0.165), m[r['shin']], kn, bevel=0.05)
            base.box(key + '_foot_' + sd, (0.23 * lw, 0.33, 0.09), (0.0, -0.06, -0.045), m[r['foot']], an, bevel=0.035)
            base.box(key + '_sole_' + sd, (0.245 * lw, 0.35, 0.032), (0.0, -0.06, -0.094), m[r['sole']], an, bevel=0.012)
        if cfg.get('panel'):
            L = float(cfg.get('panel_len', 0.28))
            pm = m[cfg['panel']]
            for sd in ('L', 'R'):
                base.box(key + '_panel_' + sd, (0.30 * lw, 0.33 * lw, L), (0.0, 0.0, 0.04 - L * 0.5), pm, J['Hip_' + sd], bevel=0.05)
                if key == 'nell':
                    base.box(key + '_hem_' + sd, (0.31 * lw, 0.34 * lw, 0.075), (0.0, 0.0, -0.005), m['trim'], J['Hip_' + sd], bevel=0.02)

    def _head(self, cfg):
        key = self.key
        m = self.mat
        H = self.joints['Head']
        hs = self.hs

        def P(x, y, z):
            return (x * hs, y * hs, z * hs)

        base.box(key + '_skull', (0.46 * hs, 0.43 * hs, 0.42 * hs), P(0.0, 0.0, 0.205), m['skin'], H, bevel=0.055 * hs, segments=4)
        er = float(cfg.get('ear', 0.055))
        for sd, sx in (('L', 1.0), ('R', -1.0)):
            base.ball(key + '_ear_' + sd, er * hs, P(sx * (0.225 + er * 0.15), 0.02, 0.205), m['skin'], H, scale=(0.5, 0.85, 1.1), detail=2)
        base.ball(key + '_nose', 0.042 * hs, P(0.0, -0.222, 0.175), m['skin'], H, scale=(1.0, 0.85, 0.9), detail=2)
        self.eye_s = tuple(cfg.get('eye_scale', (0.72, 0.30, 0.95)))
        ex = float(cfg.get('eye_x', 0.10))
        ey = float(cfg.get('eye_y', -0.210))
        ez = float(cfg.get('eye_z', 0.25))
        self.eye_x = ex
        self.eye_objs = {}
        self.eye_base = {}
        self.hi_objs = {}
        for sd, sx in (('L', 1.0), ('R', -1.0)):
            e = base.ball(key + '_eye_' + sd, 0.05 * hs, P(sx * ex, ey, ez), m['eye'], H, scale=self.eye_s, detail=3)
            self.eye_objs[sd] = e
            self.eye_base[sd] = e.scale.copy()
            hl = base.ball(key + '_hi_' + sd, 0.014 * hs, P(sx * ex + 0.012, ey - 0.014, ez + 0.022), m['white'], H, scale=(1.0, 0.5, 1.0), detail=2)
            self.hi_objs[sd] = hl
        self.brow_objs = {}
        for sd, sx in (('L', 1.0), ('R', -1.0)):
            b = base.box(key + '_brow_' + sd, (0.105 * hs, 0.035 * hs, 0.026 * hs), P(sx * 0.10, -0.212, 0.335), m['brow'], H, bevel=0.008 * hs)
            self.brow_objs[sd] = b
        my = -0.212
        self.mouths = {}

        def add(shape, obj):
            if shape not in self.mouths:
                self.mouths[shape] = []
            self.mouths[shape].append(obj)

        def mb(shape, nm, sx_, sy_, sz_, x, y, z, rot=(0.0, 0.0, 0.0), mk='mouth'):
            o = base.box(key + '_mo_' + nm, (sx_ * hs, sy_ * hs, sz_ * hs), P(x, y, z), m[mk], H, bevel=0.008 * hs, rot=rot)
            add(shape, o)

        def mball(shape, nm, r, x, y, z, scl, mk='mouth'):
            o = base.ball(key + '_mo_' + nm, r * hs, P(x, y, z), m[mk], H, scale=scl, detail=2)
            add(shape, o)

        mb('line', 'line', 0.085, 0.030, 0.022, 0.0, my, 0.115)
        mb('smile', 'smi_c', 0.075, 0.030, 0.020, 0.0, my, 0.106)
        mb('smile', 'smi_l', 0.050, 0.030, 0.018, 0.058, my, 0.118, rot=(0.0, -0.75, 0.0))
        mb('smile', 'smi_r', 0.050, 0.030, 0.018, -0.058, my, 0.118, rot=(0.0, 0.75, 0.0))
        R = 0.075
        topz = 0.142
        nseg = 20
        jv = [(-R * hs, 0.0, 0.0)]
        for i in range(nseg - 1, 0, -1):
            a = math.pi * i / nseg
            jv.append((R * math.cos(a) * hs, 0.0, -R * math.sin(a) * hs))
        jv.append((R * hs, 0.0, 0.0))
        jf = [tuple(range(len(jv)))]
        jm = base.mesh(key + '_mo_joy_disc', jv, jf, m['mouth'], H, loc=P(0.0, my - 0.008, topz), smooth=False)
        add('joy', jm)
        mb('joy', 'joy_teeth', 0.125, 0.026, 0.024, 0.0, my - 0.012, topz - 0.012, mk='white')
        mball('joy', 'joy_tongue', 0.030, 0.0, my - 0.016, topz - 0.057, (1.15, 0.30, 0.50), mk='tongue')
        mb('sad', 'sad_c', 0.070, 0.030, 0.020, 0.0, my, 0.126)
        mb('sad', 'sad_l', 0.048, 0.030, 0.018, 0.052, my, 0.116, rot=(0.0, 0.70, 0.0))
        mb('sad', 'sad_r', 0.048, 0.030, 0.018, -0.052, my, 0.116, rot=(0.0, -0.70, 0.0))
        mball('wow', 'wow_m', 0.045, 0.0, my + 0.004, 0.112, (0.78, 0.32, 1.0))
        mball('wow', 'wow_t', 0.020, 0.0, my - 0.004, 0.092, (1.0, 0.5, 0.7), mk='tongue')
        mb('shy', 'shy_m', 0.062, 0.030, 0.020, 0.010, my, 0.110, rot=(0.0, -0.12, 0.0))
        mb('shy', 'shy_e', 0.045, 0.030, 0.018, 0.050, my, 0.122, rot=(0.0, -0.70, 0.0))
        mb('talk1', 't1_m', 0.075, 0.032, 0.036, 0.0, my + 0.001, 0.110)
        mb('talk1', 't1_t', 0.048, 0.026, 0.016, 0.0, my - 0.003, 0.100, mk='tongue')
        mb('talk2', 't2_m', 0.098, 0.034, 0.062, 0.0, my + 0.002, 0.106)
        mb('talk2', 't2_t', 0.060, 0.030, 0.026, 0.0, my - 0.005, 0.088, mk='tongue')

    def _extras(self, cfg):
        if self.key == 'nell':
            self._x_nell()
        elif self.key == 'pip':
            self._x_pip()
        elif self.key == 'baker':
            self._x_baker()
        elif self.key == 'gent':
            self._x_gent()
        elif self.key == 'tall':
            self._x_tall()
        elif self.key == 'stout':
            self._x_stout()

    def _x_nell(self):
        key = self.key
        m = self.mat
        J = self.joints
        H = J['Head']
        C = J['Chest']
        base.box(key + '_hood', (0.36, 0.085, 0.25), (0.0, 0.192, 0.015), m['coat'], C, bevel=0.042, rot=(0.05, 0.0, 0.0))
        base.box(key + '_hood_rim', (0.30, 0.06, 0.07), (0.0, 0.222, 0.115), m['coat'], C, bevel=0.028, rot=(0.20, 0.0, 0.0))
        base.box(key + '_collar', (0.32, 0.07, 0.10), (0.0, -0.135, 0.265), m['coat'], C, bevel=0.03, rot=(-0.25, 0.0, 0.0))
        for i, z in enumerate((0.16, 0.04, -0.08, -0.20)):
            base.ball(key + '_btn%d' % i, 0.038, (0.0, -0.182, z), m['trim'], C, scale=(1.0, 0.55, 1.0), detail=2)
        fr = m['freckle']
        spots = ((0.055, 0.205), (0.085, 0.192), (0.115, 0.200), (-0.055, 0.205), (-0.085, 0.192), (-0.115, 0.200), (0.024, 0.216), (-0.024, 0.216))
        for i, sp in enumerate(spots):
            base.ball(key + '_fr%d' % i, 0.011, (sp[0], -0.218, sp[1]), fr, H, scale=(1.0, 0.35, 1.0), detail=2)
        hair = m['hair']
        base.box(key + '_hr_crown', (0.50, 0.46, 0.17), (0.0, 0.055, 0.355), hair, H, bevel=0.08)
        base.ball(key + '_hr_top', 0.24, (0.0, 0.055, 0.43), hair, H, scale=(1.06, 1.0, 0.48), detail=3)
        base.box(key + '_hr_fringe', (0.46, 0.13, 0.11), (0.0, -0.185, 0.415), hair, H, bevel=0.035, rot=(0.18, 0.0, 0.0))
        base.box(key + '_hr_lockL', (0.16, 0.09, 0.26), (0.185, -0.175, 0.30), hair, H, bevel=0.03, rot=(0.05, 0.12, -0.12))
        base.box(key + '_hr_lockR', (0.14, 0.09, 0.22), (-0.19, -0.17, 0.31), hair, H, bevel=0.03, rot=(0.05, -0.10, 0.10))
        base.box(key + '_hr_back', (0.47, 0.15, 0.60), (0.0, 0.195, 0.14), hair, H, bevel=0.06)
        for sd, sx in (('L', 1.0), ('R', -1.0)):
            base.box(key + '_hr_side_' + sd, (0.085, 0.24, 0.50), (sx * 0.235, 0.05, 0.13), hair, H, bevel=0.035)
            base.box(key + '_hr_strand_' + sd, (0.075, 0.085, 0.32), (sx * 0.22, -0.125, 0.22), hair, C, bevel=0.03, rot=(0.14, 0.0, sx * 0.12))

    def _x_pip(self):
        key = self.key
        m = self.mat
        J = self.joints
        H = J['Head']
        C = J['Chest']
        hs = self.hs
        hair = m['hair']
        base.box(key + '_hr_crown', (0.50 * hs, 0.44 * hs, 0.20 * hs), (0.0, 0.05 * hs, 0.40 * hs), hair, H, bevel=0.08 * hs)
        locks = (
            (0.18, 0.18, 0.18, 0.00, 0.02, 0.52, 0.20, 0.30, 0.20),
            (0.16, 0.16, 0.20, -0.15, 0.04, 0.47, 0.25, -0.50, 0.30),
            (0.16, 0.16, 0.18, 0.16, 0.06, 0.46, -0.10, 0.55, -0.25),
            (0.14, 0.14, 0.16, 0.05, 0.18, 0.49, 0.50, 0.10, 0.10),
            (0.14, 0.14, 0.16, -0.06, -0.02, 0.55, -0.20, 0.10, 0.40),
            (0.15, 0.10, 0.12, 0.13, -0.185, 0.42, 0.20, 0.10, -0.25),
            (0.15, 0.10, 0.11, -0.02, -0.19, 0.43, 0.15, -0.15, 0.20),
            (0.14, 0.10, 0.11, -0.15, -0.18, 0.42, 0.20, 0.10, 0.30),
        )
        for i, L in enumerate(locks):
            base.box(key + '_hr_l%d' % i, (L[0] * hs, L[1] * hs, L[2] * hs), (L[3] * hs, L[4] * hs, L[5] * hs), hair, H, bevel=0.045 * hs, rot=(L[6], L[7], L[8]))
        for sd, sx in (('L', 1.0), ('R', -1.0)):
            base.box(key + '_hr_tuft_' + sd, (0.09 * hs, 0.16 * hs, 0.20 * hs), (sx * 0.245 * hs, 0.02 * hs, 0.29 * hs), hair, H, bevel=0.04 * hs, rot=(0.0, sx * 0.18, 0.0))
        base.box(key + '_bib', (0.30, 0.05, 0.20), (0.0, -0.155, 0.06), m['denim'], C, bevel=0.03)
        for sd, sx in (('L', 1.0), ('R', -1.0)):
            base.box(key + '_strap_' + sd, (0.075, 0.045, 0.36), (sx * 0.115, -0.148, 0.16), m['denim'], C, bevel=0.02, rot=(0.10, 0.0, -sx * 0.05))
            base.ball(key + '_dbtn_' + sd, 0.028, (sx * 0.115, -0.178, 0.135), m['brass'], C, scale=(1.0, 0.6, 1.0), detail=2)

    def _x_baker(self):
        key = self.key
        m = self.mat
        J = self.joints
        H = J['Head']
        C = J['Chest']
        hair = m['hair']
        curls = (
            (0.235, 0.06, 0.32, 0.085), (-0.235, 0.06, 0.32, 0.085),
            (0.22, 0.16, 0.40, 0.09), (-0.22, 0.16, 0.40, 0.09),
            (0.10, 0.24, 0.36, 0.09), (-0.10, 0.24, 0.36, 0.09),
            (0.0, 0.245, 0.26, 0.09), (0.20, 0.13, 0.21, 0.08),
            (-0.20, 0.13, 0.21, 0.08), (0.15, -0.185, 0.40, 0.055),
            (-0.15, -0.185, 0.40, 0.055),
        )
        for i, c in enumerate(curls):
            base.ball(key + '_curl%d' % i, c[3], (c[0], c[1], c[2]), hair, H, detail=2)
        base.cyl(key + '_cap_band', 0.245, 0.11, (0.0, 0.03, 0.43), m['cap'], H, sides=28, bevel=0.03)
        base.ball(key + '_cap_puff', 0.27, (0.0, 0.03, 0.53), m['cap'], H, scale=(1.0, 1.0, 0.55), detail=3)
        apron = m['apron']
        base.box(key + '_bib', (0.40, 0.05, 0.56), (0.0, -0.212, -0.02), apron, C, bevel=0.02)
        base.box(key + '_waist', (0.70, 0.48, 0.09), (0.0, 0.0, -0.30), apron, C, bevel=0.03)
        for sd, sx in (('L', 1.0), ('R', -1.0)):
            base.box(key + '_strap_f_' + sd, (0.08, 0.05, 0.11), (sx * 0.13, -0.207, 0.285), apron, C, bevel=0.02)
            base.box(key + '_strap_t_' + sd, (0.08, 0.38, 0.05), (sx * 0.13, 0.0, 0.318), apron, C, bevel=0.02)
            base.box(key + '_strap_b_' + sd, (0.08, 0.05, 0.60), (sx * 0.13, 0.212, 0.0), apron, C, bevel=0.02)
            base.box(key + '_skirt_' + sd, (0.355, 0.44, 0.34), (0.0, 0.0, -0.12), apron, J['Hip_' + sd], bevel=0.05)

    def _x_gent(self):
        key = self.key
        m = self.mat
        J = self.joints
        H = J['Head']
        C = J['Chest']
        base.box(key + '_vest', (0.57, 0.325, 0.44), (0.0, 0.0, -0.06), m['vest'], C, bevel=0.05)
        base.box(key + '_vfront', (0.09, 0.035, 0.18), (0.0, -0.166, 0.14), m['shirt'], C, bevel=0.015)
        for i, z in enumerate((0.07, -0.04, -0.15, -0.25)):
            base.ball(key + '_vbtn%d' % i, 0.022, (0.0, -0.176, z), m['brass'], C, scale=(1.0, 0.6, 1.0), detail=2)
        for sd, sx in (('L', 1.0), ('R', -1.0)):
            base.box(key + '_collar_' + sd, (0.14, 0.05, 0.075), (sx * 0.075, -0.145, 0.265), m['shirt'], C, bevel=0.02, rot=(0.20, 0.0, sx * 0.25))
        for sd, sx in (('L', 1.0), ('R', -1.0)):
            base.ball(key + '_hr_puff_' + sd, 0.085, (sx * 0.215, 0.04, 0.28), m['hair'], H, scale=(0.55, 1.0, 1.15), detail=2)
        base.box(key + '_hr_back', (0.40, 0.11, 0.22), (0.0, 0.185, 0.26), m['hair'], H, bevel=0.05)
        base.cyl(key + '_hat_brim', 0.30, 0.035, (0.0, 0.03, 0.425), m['hat'], H, sides=32, bevel=0.015)
        base.cyl(key + '_hat_crown', 0.205, 0.15, (0.0, 0.03, 0.505), m['hat'], H, r2=0.175, sides=32, bevel=0.03)
        base.ball(key + '_hat_top', 0.185, (0.0, 0.03, 0.575), m['hat'], H, scale=(1.0, 1.0, 0.42), detail=3)
        base.cyl(key + '_hat_band', 0.212, 0.05, (0.0, 0.03, 0.455), m['band'], H, sides=32, bevel=0.012)
        for sd, sx in (('L', 1.0), ('R', -1.0)):
            base.box(key + '_whisk_' + sd, (0.16, 0.03, 0.058), (sx * 0.072, -0.227, 0.155), m['whisk'], H, bevel=0.012, rot=(0.0, -sx * 0.40, 0.0))

    def _x_tall(self):
        key = self.key
        m = self.mat
        J = self.joints
        H = J['Head']
        C = J['Chest']
        base.cyl(key + '_scarf', 0.15, 0.11, (0.0, 0.0, 0.235), m['scarf'], C, sides=20, bevel=0.035)
        base.box(key + '_scarf_end', (0.095, 0.045, 0.26), (0.07, -0.155, 0.15), m['scarf'], C, bevel=0.025, rot=(0.10, 0.0, 0.08))
        for i, z in enumerate((0.10, 0.0, -0.10, -0.20)):
            base.ball(key + '_btn%d' % i, 0.026, (0.0, -0.142, z), m['frame'], C, scale=(1.0, 0.6, 1.0), detail=2)
        hair = m['hair']
        base.box(key + '_hr_crown', (0.48, 0.44, 0.20), (0.0, 0.05, 0.40), hair, H, bevel=0.08)
        base.ball(key + '_hr_bun', 0.115, (0.0, 0.225, 0.47), hair, H, scale=(1.0, 1.0, 0.95), detail=3)
        base.box(key + '_hr_fringe', (0.36, 0.08, 0.095), (0.0, -0.19, 0.405), hair, H, bevel=0.03, rot=(0.10, 0.0, 0.0))
        for sd, sx in (('L', 1.0), ('R', -1.0)):
            base.box(key + '_hr_side_' + sd, (0.07, 0.22, 0.22), (sx * 0.235, 0.04, 0.34), hair, H, bevel=0.03)
        base.box(key + '_hr_strand', (0.09, 0.08, 0.24), (0.175, -0.17, 0.31), hair, H, bevel=0.03, rot=(0.05, 0.10, -0.10))
        fr = m['frame']
        for sd, sx in (('L', 1.0), ('R', -1.0)):
            gx = sx * 0.10
            base.box(key + '_gl_t_' + sd, (0.135, 0.022, 0.018), (gx, -0.228, 0.312), fr, H, bevel=0.006)
            base.box(key + '_gl_b_' + sd, (0.135, 0.022, 0.018), (gx, -0.228, 0.188), fr, H, bevel=0.006)
            base.box(key + '_gl_o_' + sd, (0.018, 0.022, 0.142), (sx * 0.163, -0.228, 0.25), fr, H, bevel=0.006)
            base.box(key + '_gl_i_' + sd, (0.018, 0.022, 0.142), (sx * 0.037, -0.228, 0.25), fr, H, bevel=0.006)
            base.box(key + '_gl_arm_' + sd, (0.016, 0.23, 0.016), (sx * 0.235, -0.115, 0.262), fr, H, bevel=0.005)
        base.box(key + '_gl_bridge', (0.045, 0.02, 0.016), (0.0, -0.228, 0.262), fr, H, bevel=0.006)

    def _x_stout(self):
        key = self.key
        m = self.mat
        J = self.joints
        H = J['Head']
        C = J['Chest']
        base.box(key + '_belly', (0.70, 0.42, 0.42), (0.0, -0.075, -0.14), m['jacket'], C, bevel=0.11, segments=4)
        base.ball(key + '_btn0', 0.032, (0.0, -0.283, -0.09), m['brass'], C, scale=(1.0, 0.55, 1.0), detail=2)
        base.ball(key + '_btn1', 0.032, (0.0, -0.283, -0.22), m['brass'], C, scale=(1.0, 0.55, 1.0), detail=2)
        base.cyl(key + '_scarf', 0.29, 0.13, (0.0, 0.0, 0.31), m['scarf'], C, sides=28, bevel=0.055)
        base.box(key + '_scarf_t', (0.14, 0.07, 0.20), (0.11, -0.245, 0.18), m['scarf'], C, bevel=0.03, rot=(0.10, 0.0, -0.10))
        hair = m['beard']
        base.box(key + '_hr_crown', (0.49, 0.43, 0.18), (0.0, 0.05, 0.40), hair, H, bevel=0.07)
        base.box(key + '_hr_fringe', (0.40, 0.09, 0.10), (0.0, -0.185, 0.41), hair, H, bevel=0.03, rot=(0.12, 0.0, 0.0))
        for sd, sx in (('L', 1.0), ('R', -1.0)):
            base.box(key + '_hr_burn_' + sd, (0.07, 0.13, 0.22), (sx * 0.225, -0.055, 0.30), hair, H, bevel=0.03)
            base.box(key + '_bd_jaw_' + sd, (0.075, 0.15, 0.23), (sx * 0.165, -0.145, 0.085), hair, H, bevel=0.03, rot=(0.0, 0.0, -sx * 0.10))
            base.box(key + '_whisk_' + sd, (0.105, 0.04, 0.05), (sx * 0.058, -0.222, 0.160), hair, H, bevel=0.02, rot=(0.0, -sx * 0.30, 0.0))
        base.box(key + '_bd_chin', (0.30, 0.09, 0.15), (0.0, -0.218, 0.005), hair, H, bevel=0.04, rot=(0.10, 0.0, 0.0))

    # ---------------- pose ----------------

    def reset(self):
        self.joints['Body'].location = (0.0, 0.0, HIP_Z)
        self.lean_f = 0.0
        self.lean_s = 0.0
        self.lean_t = 0.0
        self.look_state = None
        self.arm_state = {}
        self.leg_state = {}
        rx = self.sh_w + 0.07
        for sd, sx in (('L', 1.0), ('R', -1.0)):
            self.arm_state[sd] = ('local', Vector((sx * rx, -0.04, -0.16)), None)
            self.leg_state[sd] = ('local', Vector((sx * 0.145, 0.0, 0.0)), 0.0, 0.0)
        self.face('neutral', 0.0)
        self.mouth(0)
        self._apply()

    def place(self, x, y, yaw=0.0, z=0.0):
        self.yaw = float(yaw)
        self.root_q = Quaternion((0.0, 0.0, 1.0), self.yaw)
        self.root.rotation_quaternion = self.root_q
        self.root.location = (float(x), float(y), float(z))
        self._apply()

    def _apply(self):
        qc = Quaternion((0.0, 0.0, 1.0), self.lean_t) @ Quaternion((1.0, 0.0, 0.0), self.lean_f) @ Quaternion((0.0, 1.0, 0.0), self.lean_s)
        self._setq('Chest', qc)
        self._setq('Head', IDENT.copy())
        for sd in ('L', 'R'):
            self._arm(sd)
        for sd in ('L', 'R'):
            self._leg(sd)
        if self.look_state is not None:
            self._apply_look()

    def _arm(self, sd):
        sx = 1.0 if sd == 'L' else -1.0
        mode = self.arm_state.get(sd)
        if mode is None:
            mode = ('local', Vector((sx * (self.sh_w + 0.07), -0.04, -0.16)), None)
        Cr = self._wq('Chest')
        Cm = base.world_matrix(self.joints['Chest'])
        A = base.world_matrix(self.joints['Shoulder_' + sd]).translation.copy()
        dpl = Vector((sx * 0.35, 0.9, -0.15))
        if mode[0] == 'local':
            T = Cm @ Vector(mode[1])
            pl = mode[2]
            P = Cr @ (dpl if pl is None else Vector(pl))
        else:
            T = Vector(mode[1])
            pl = mode[2]
            P = Cr @ dpl if pl is None else Vector(pl)
        a = ARM_U * self.scale
        b = ARM_F * self.scale
        d1, d2, nrm = _two_bone(A, T, a, b, P)
        R1 = _frame_q(d1, d2, nrm)
        self._setq('Shoulder_' + sd, Cr.inverted() @ R1)
        l2 = R1.inverted() @ d2
        th = math.atan2(l2.y, -l2.z)
        self._setq('Elbow_' + sd, Quaternion((1.0, 0.0, 0.0), th))
        self._setq('Hand_' + sd, IDENT.copy())

    def _leg(self, sd):
        sx = 1.0 if sd == 'L' else -1.0
        s = self.scale
        mode = self.leg_state.get(sd)
        if mode is None:
            mode = ('local', Vector((sx * 0.145, 0.0, 0.0)), 0.0, 0.0)
        if mode[0] == 'local':
            pos = base.world_matrix(self.root) @ Vector(mode[1])
            yaw = self.yaw + mode[2]
            pitch = mode[3]
        else:
            pos = Vector(mode[1])
            yaw = mode[2]
            pitch = mode[3]
        qf = Quaternion((0.0, 0.0, 1.0), yaw) @ Quaternion((1.0, 0.0, 0.0), pitch)
        ankle = pos - (qf @ (SOLE_OFF * s))
        A = base.world_matrix(self.joints['Hip_' + sd]).translation.copy()
        P = qf @ Vector((sx * 0.18, -1.0, 0.0))
        d1, d2, nrm = _two_bone(A, ankle, LEG_U * s, LEG_F * s, P)
        R1 = _frame_q(d1, d2, nrm)
        self._setq('Hip_' + sd, self._wq('Body').inverted() @ R1)
        l2 = R1.inverted() @ d2
        th = math.atan2(l2.y, -l2.z)
        qk = Quaternion((1.0, 0.0, 0.0), th)
        self._setq('Knee_' + sd, qk)
        qkw = R1 @ qk
        self._setq('Ankle_' + sd, qkw.inverted() @ qf)

    def foot(self, side, pos, yaw=0.0, pitch=0.0):
        self.leg_state[side] = ('world', Vector(pos), float(yaw), float(pitch))
        self._leg(side)

    def hand(self, side, pos, pole=None):
        self.arm_state[side] = ('world', Vector(pos), None if pole is None else Vector(pole))
        self._arm(side)

    def hand_on_body(self, side, x, y, z, pole=None):
        loc = Vector((float(x), -float(z), float(y) - 1.09))
        pl = None if pole is None else Vector((float(pole[0]), -float(pole[2]), float(pole[1])))
        self.arm_state[side] = ('local', loc, pl)
        self._arm(side)

    def lean(self, forward=0.0, side=0.0, twist=0.0):
        self.lean_f = float(forward)
        self.lean_s = float(side)
        self.lean_t = float(twist)
        self._apply()

    def look(self, target, amount=1.0):
        self.look_state = (Vector(target), float(amount))
        self._apply_look()

    def _apply_look(self):
        tgt = self.look_state[0]
        amt = self.look_state[1]
        Cm = base.world_matrix(self.joints['Chest'])
        Ci = Cm.inverted()
        hloc = Ci @ base.world_matrix(self.joints['Head']).translation
        hloc = hloc + Vector((0.0, 0.0, 0.25 * self.hs))
        d = (Ci @ Vector(tgt)) - hloc
        yaw = math.atan2(d.x, -d.y)
        pitch = -math.atan2(d.z, math.hypot(d.x, d.y))
        if yaw > 1.0472:
            yaw = 1.0472
        if yaw < -1.0472:
            yaw = -1.0472
        if pitch > 0.4363:
            pitch = 0.4363
        if pitch < -0.4363:
            pitch = -0.4363
        q = Quaternion((0.0, 0.0, 1.0), yaw * amt) @ Quaternion((1.0, 0.0, 0.0), pitch * amt)
        self._setq('Head', q)

    def face(self, name, blink=0.0):
        self.expr = name if name in EXPR else 'neutral'
        self.blink = float(blink)
        self._update_face()
        self._apply_mouth()

    def _update_face(self):
        ex = EXPR.get(self.expr, EXPR['neutral'])
        hs = self.hs
        bl = self.blink
        if bl < 0.0:
            bl = 0.0
        if bl > 1.0:
            bl = 1.0
        k = 1.0 - 0.90 * bl
        for sd, sx in (('L', 1.0), ('R', -1.0)):
            b = self.brow_objs[sd]
            b.location = (sx * (0.10 - ex['inw']) * hs, -0.212 * hs, (0.335 + ex['dz']) * hs)
            b.rotation_euler = (0.0, ex['tilt'] * sx, 0.0)
            e = self.eye_objs[sd]
            bs = self.eye_base[sd]
            e.scale = (bs.x, bs.y, bs.z * ex['eye'] * k)
            base.show_part(self.hi_objs[sd], bl < 0.45)

    def mouth(self, level):
        self.mouth_level = int(level)
        self._apply_mouth()

    def _apply_mouth(self):
        lvl = self.mouth_level
        if lvl == 1:
            act = 'talk1'
        elif lvl >= 2:
            act = 'talk2'
        else:
            act = EXPR.get(self.expr, EXPR['neutral'])['mouth']
        for sh in self.mouths:
            on = (sh == act)
            for o in self.mouths[sh]:
                base.show_part(o, on)

    def sit(self, x, y, seat_z=0.52, yaw=0.0):
        s = self.scale
        self.yaw = float(yaw)
        self.root_q = Quaternion((0.0, 0.0, 1.0), self.yaw)
        self.root.rotation_quaternion = self.root_q
        self.root.location = (float(x), float(y), 0.0)
        bw = float(seat_z) + PEL_HALF * s
        self.joints['Body'].location = (0.0, 0.0, bw / s)
        self.lean_f = 0.06
        self.lean_s = 0.0
        self.lean_t = 0.0
        self.look_state = None
        Rm = base.world_matrix(self.root)
        fwd = self.root_q @ Vector((0.0, -1.0, 0.0))
        dangle = (bw - 0.79 * s) > 0.02
        rx = self.sh_w + 0.07
        for sd, sx in (('L', 1.0), ('R', -1.0)):
            bp = Rm @ Vector((sx * 0.15, 0.0, 0.0))
            if dangle:
                pos = bp + fwd * (0.17 * s)
                pos.z = bw - 0.62 * s
                pitch = 0.42
            else:
                pos = bp + fwd * (0.27 * s)
                pos.z = 0.0
                pitch = 0.0
            self.leg_state[sd] = ('world', pos, self.yaw, pitch)
            self.arm_state[sd] = ('local', Vector((sx * rx, -0.10, -0.16)), None)
        self._apply()

    def walk(self, x0, y0, x1, y1, t, speed=1.1):
        s = self.scale
        dx = x1 - x0
        dy = y1 - y0
        L = math.hypot(dx, dy)
        if L < 1e-4:
            dv = Vector((0.0, -1.0, 0.0))
            L = 0.0
        else:
            dv = Vector((dx / L, dy / L, 0.0))
        yaw = math.atan2(dv.x, -dv.y)
        self.yaw = yaw
        self.root_q = Quaternion((0.0, 0.0, 1.0), yaw)
        self.root.rotation_quaternion = self.root_q
        adv = speed * max(0.0, float(t))
        if adv > L:
            adv = L
        cx = x0 + dv.x * adv
        cy = y0 + dv.y * adv
        self.root.location = (cx, cy, 0.0)
        step = 0.60 * s
        cyc = 2.0 * step
        f = (adv / cyc) % 1.0
        bob = -0.020 * math.cos(4.0 * math.pi * f)
        self.joints['Body'].location = (0.0, 0.0, HIP_Z + bob)
        self.lean_f = 0.05
        self.lean_s = 0.0
        self.lean_t = 0.08 * math.cos(2.0 * math.pi * f)
        self.look_state = None
        leftv = self.root_q @ Vector((1.0, 0.0, 0.0))
        rx = self.sh_w + 0.07
        for sd, sx, off in (('L', 1.0, 0.0), ('R', -1.0, 0.5)):
            rel, lift, pitch = _foot_cycle(adv, step, off)
            px = x0 + dv.x * (adv + rel) + leftv.x * (sx * 0.13 * s)
            py = y0 + dv.y * (adv + rel) + leftv.y * (sx * 0.13 * s)
            self.leg_state[sd] = ('world', Vector((px, py, lift)), yaw, pitch)
            sw = 0.13 * math.cos(2.0 * math.pi * f) * (1.0 if sd == 'L' else -1.0)
            self.arm_state[sd] = ('local', Vector((sx * rx, -0.04 + sw, -0.16 + 0.02 * abs(sw))), None)
        self._apply()
        return (cx, cy)

    def top(self):
        return base.world_matrix(self.joints['Head']) @ Vector((0.0, 0.0, self.crown_z * self.hs))


# ---------------- character definitions ----------------

def _cfg_nell():
    mm = _base_mats('#F0C4A4', '#3A1B31', '#3A1B31', '#B56B48')
    mm['hair'] = ('#3A1B31', dict(rough=0.34, coat=0.3, sheen=0.3, bump=0.4, bump_scale=45))
    mm['coat'] = ('#F5B81C', dict(rough=0.35, sheen=0.5, bump=0.3, bump_scale=110, coat=0.4, variation=0.35))
    mm['trim'] = ('#17696E', dict(rough=0.28, coat=0.6, sheen=0.2))
    mm['trouser'] = ('#2A3140', dict(rough=0.8, sheen=0.35, bump=0.3))
    mm['boot'] = ('#168C90', dict(rough=0.22, coat=0.6, sheen=0.15))
    mm['sole'] = ('#0C3F42', dict(rough=0.6))
    return {
        'scale': 1.0, 'hs': 1.0, 'sh_w': 0.385, 'hip_w': 0.14,
        'torso_w': 0.56, 'torso_d': 0.33, 'torso_top': 0.30, 'torso_bot': -0.36,
        'arm_w': 1.0, 'leg_w': 1.0, 'mats': mm, 'ear': 0.055,
        'roles': {'torso': 'coat', 'sleeve': 'coat', 'shoulder': 'coat', 'cuff': 'trim', 'hand': 'skin',
                  'pelvis': 'coat', 'thigh': 'trouser', 'shin': 'boot', 'foot': 'boot', 'sole': 'sole', 'knee': 'boot'},
        'panel': 'coat', 'panel_len': 0.28, 'crown_z': 0.55,
    }


def _cfg_pip():
    mm = _base_mats('#F4CBA9', '#D2621E', '#C25A18')
    mm['hair'] = ('#D2621E', dict(rough=0.6, sheen=0.35, bump=0.4, bump_scale=50))
    mm['red'] = ('#CE2E2E', dict(rough=0.78, sheen=0.45, bump=0.35, bump_scale=110))
    mm['cream'] = ('#F1E2C4', dict(rough=0.78, sheen=0.45, bump=0.35, bump_scale=110))
    mm['denim'] = ('#3D6CA8', dict(rough=0.82, sheen=0.3, bump=0.45, bump_scale=140))
    mm['shoe'] = ('#B2452F', dict(rough=0.4, coat=0.35, sheen=0.2))
    mm['sole'] = ('#EDE3D0', dict(rough=0.6))
    mm['brass'] = ('#E8C15A', dict(rough=0.3, metallic=0.6, coat=0.4))
    return {
        'scale': 0.75, 'hs': 1.15, 'sh_w': 0.33, 'hip_w': 0.12,
        'torso_w': 0.46, 'torso_d': 0.27, 'torso_top': 0.28, 'torso_bot': -0.31,
        'arm_w': 0.9, 'leg_w': 0.9, 'mats': mm, 'ear': 0.12,
        'stripe': True, 'shorts': True,
        'roles': {'torso': 'red', 'sleeve': 'red', 'shoulder': 'red', 'stripe_a': 'red', 'stripe_b': 'cream',
                  'cuff': 'cream', 'hand': 'skin', 'pelvis': 'denim', 'thigh': 'denim', 'shin': 'skin',
                  'foot': 'shoe', 'sole': 'sole', 'knee': 'skin'},
        'crown_z': 0.62,
    }


def _cfg_baker():
    mm = _base_mats('#8B5A3C', '#2A1A14', '#1F120E')
    mm['skin'] = ('#8B5A3C', dict(rough=0.45, sss=0.14, sheen=0.0, bump=0.08, bump_scale=70, coat=0.06))
    mm['hair'] = ('#2A1A14', dict(rough=0.66, sheen=0.3, bump=0.6, bump_scale=55))
    mm['blouse'] = ('#EFE4CC', dict(rough=0.78, sheen=0.45, bump=0.3, bump_scale=110))
    mm['apron'] = ('#EFA3B8', dict(rough=0.75, sheen=0.45, bump=0.25, bump_scale=100))
    mm['cap'] = ('#F5F2EA', dict(rough=0.7, sheen=0.35, bump=0.3, bump_scale=120))
    mm['trouser'] = ('#3A2E2A', dict(rough=0.82, sheen=0.3, bump=0.35))
    mm['shoe'] = ('#23201E', dict(rough=0.35, coat=0.4, sheen=0.2))
    mm['sole'] = ('#141212', dict(rough=0.6))
    return {
        'scale': 1.0, 'hs': 1.0, 'sh_w': 0.42, 'hip_w': 0.16,
        'torso_w': 0.62, 'torso_d': 0.38, 'torso_top': 0.30, 'torso_bot': -0.36,
        'arm_w': 1.05, 'leg_w': 1.08, 'mats': mm, 'ear': 0.055,
        'roles': {'torso': 'blouse', 'sleeve': 'blouse', 'shoulder': 'blouse', 'cuff': 'blouse', 'hand': 'skin',
                  'pelvis': 'trouser', 'thigh': 'trouser', 'shin': 'trouser', 'foot': 'shoe', 'sole': 'sole', 'knee': 'trouser'},
        'crown_z': 0.68,
    }


def _cfg_gent():
    mm = _base_mats('#EBB68F', '#C9C6C2', '#EDEAE2')
    mm['shirt'] = ('#F1EDE2', dict(rough=0.78, sheen=0.4, bump=0.3, bump_scale=110))
    mm['vest'] = ('#1E5C3A', dict(rough=0.72, sheen=0.4, bump=0.35, bump_scale=100))
    mm['trouser'] = ('#6E6A66', dict(rough=0.82, sheen=0.3, bump=0.35))
    mm['shoe'] = ('#3E2A1E', dict(rough=0.35, coat=0.45, sheen=0.2))
    mm['sole'] = ('#231710', dict(rough=0.6))
    mm['hat'] = ('#2A2422', dict(rough=0.45, coat=0.3, sheen=0.25, bump=0.2, bump_scale=90))
    mm['band'] = ('#14110F', dict(rough=0.5, sheen=0.4))
    mm['whisk'] = ('#FFFFFF', dict(rough=0.65, sheen=0.4, bump=0.3, bump_scale=70))
    mm['brass'] = ('#C9A24A', dict(rough=0.32, metallic=0.65, coat=0.4))
    mm['hair'] = ('#C9C6C2', dict(rough=0.5, sheen=0.4, bump=0.3, bump_scale=50))
    return {
        'scale': 1.0, 'hs': 1.0, 'sh_w': 0.375, 'hip_w': 0.135,
        'torso_w': 0.55, 'torso_d': 0.30, 'torso_top': 0.30, 'torso_bot': -0.36,
        'arm_w': 0.98, 'leg_w': 1.0, 'mats': mm, 'ear': 0.058,
        'roles': {'torso': 'shirt', 'sleeve': 'shirt', 'shoulder': 'shirt', 'cuff': 'shirt', 'hand': 'skin',
                  'pelvis': 'trouser', 'thigh': 'trouser', 'shin': 'trouser', 'foot': 'shoe', 'sole': 'sole', 'knee': 'trouser'},
        'crown_z': 0.655,
    }


def _cfg_tall():
    mm = _base_mats('#F1C9AC', '#D6D5DB', '#C6C5CC')
    mm['coat'] = ('#5B2C60', dict(rough=0.72, sheen=0.5, bump=0.35, bump_scale=105))
    mm['scarf'] = ('#E9E0CE', dict(rough=0.8, sheen=0.5, bump=0.5, bump_scale=120))
    mm['trouser'] = ('#2B2A33', dict(rough=0.82, sheen=0.3, bump=0.35))
    mm['shoe'] = ('#1E1C22', dict(rough=0.3, coat=0.5, sheen=0.2))
    mm['sole'] = ('#121016', dict(rough=0.6))
    mm['frame'] = ('#201A18', dict(rough=0.3, coat=0.5))
    mm['hair'] = ('#D6D5DB', dict(rough=0.45, sheen=0.45, bump=0.3, bump_scale=50))
    return {
        'scale': 1.08, 'hs': 0.98, 'sh_w': 0.345, 'hip_w': 0.12,
        'torso_w': 0.49, 'torso_d': 0.27, 'torso_top': 0.30, 'torso_bot': -0.38,
        'arm_w': 0.86, 'leg_w': 0.85, 'mats': mm, 'ear': 0.055,
        'roles': {'torso': 'coat', 'sleeve': 'coat', 'shoulder': 'coat', 'cuff': 'coat', 'hand': 'skin',
                  'pelvis': 'coat', 'thigh': 'trouser', 'shin': 'trouser', 'foot': 'shoe', 'sole': 'sole', 'knee': 'trouser'},
        'panel': 'coat', 'panel_len': 0.34, 'crown_z': 0.585,
    }


def _cfg_stout():
    mm = _base_mats('#EBB48F', '#B4551F', '#B4551F')
    mm['hair'] = ('#B4551F', dict(rough=0.62, sheen=0.35, bump=0.45, bump_scale=50))
    mm['beard'] = ('#B4551F', dict(rough=0.62, sheen=0.35, bump=0.45, bump_scale=50))
    mm['jacket'] = ('#22345F', dict(rough=0.74, sheen=0.45, bump=0.35, bump_scale=105))
    mm['scarf'] = ('#E27A1E', dict(rough=0.8, sheen=0.5, bump=0.5, bump_scale=130))
    mm['trouser'] = ('#3A3A44', dict(rough=0.82, sheen=0.3, bump=0.35))
    mm['shoe'] = ('#4A2E1E', dict(rough=0.35, coat=0.4, sheen=0.2))
    mm['sole'] = ('#2A1A10', dict(rough=0.6))
    mm['brass'] = ('#C8A24A', dict(rough=0.32, metallic=0.65, coat=0.4))
    return {
        'scale': 1.0, 'hs': 0.98, 'sh_w': 0.455, 'hip_w': 0.17,
        'torso_w': 0.70, 'torso_d': 0.42, 'torso_top': 0.30, 'torso_bot': -0.36,
        'arm_w': 1.12, 'leg_w': 1.12, 'mats': mm, 'ear': 0.055,
        'roles': {'torso': 'jacket', 'sleeve': 'jacket', 'shoulder': 'jacket', 'cuff': 'jacket', 'hand': 'skin',
                  'pelvis': 'trouser', 'thigh': 'trouser', 'shin': 'trouser', 'foot': 'shoe', 'sole': 'sole', 'knee': 'trouser'},
        'crown_z': 0.49,
    }


def build_people():
    makers = (('nell', _cfg_nell), ('pip', _cfg_pip), ('baker', _cfg_baker),
              ('gent', _cfg_gent), ('tall', _cfg_tall), ('stout', _cfg_stout))
    out = {}
    for key, fn in makers:
        p = Person()
        p.build(key, fn())
        out[key] = p
    return out