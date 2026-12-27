import math
import mathutils
import base
import people
import place
import weather

RX = 40.42
RY = 0.15


def _aim(ob, loc, target):
    ob.location = loc
    d = mathutils.Vector(target) - mathutils.Vector(loc)
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = d.to_track_quat('-Z', 'Y')


def build(ctx):
    cam = ctx.cam

    spot = place.build_place()
    spot.set_only('garden')
    spot.set_dry(0.0)

    folks = people.build_people()
    for key in ('pip', 'baker', 'gent', 'tall', 'stout'):
        base.show(folks[key].root, False)
    p = folks['nell']
    base.show(p.root, True)

    cloud = weather.Cloud('s7_cloud', 'rain', 1.0)
    rain = weather.Rain('s7_rain', 1.35, 0.60)

    tear_mat = base.mat('s7_tear', '#dcefff', rough=0.04, metallic=0.0,
                        emission='#cfe6ff', strength=0.30, sss=0.18, coat=1.0)
    tear = base.ball('s7_tear', 0.013, (0.082, -0.228, 0.200), tear_mat,
                     parent=p.joints['Head'], scale=(0.85, 0.60, 1.45),
                     detail=2)
    base.show(tear, False)

    lights = base.set_look('golden')
    fill = lights['fill']
    rim = lights['rim']
    _aim(fill, (RX - 1.75, -2.15, 2.75), (RX, RY, 1.63))
    fill.data.size = 2.6
    fill.data.energy = 52.0
    _aim(rim, (RX - 1.35, 2.35, 2.95), (RX, RY + 0.05, 1.75))
    # rim is a SUN light: angular size is 'angle' (radians), energy is irradiance
    rim.data.angle = math.radians(1.3)
    rim.data.energy = 2.8

    shot = {
        'fov': 28.0,
        'down': 0.0,
        'aspect': 9.0 / 16.0,
        'safe': {'l': 0.05, 'r': 0.05, 't': 0.03, 'b': 0.0}
    }

    # framing raised: chin (z ~ 1.38) sits about 38% from the bottom,
    # frame top just above the cloud's lower edge (z ~ 2.40) so only it peeks in
    pts_a = []
    for sx in (-0.40, 0.40):
        pts_a.append(mathutils.Vector((RX + sx, RY - 0.05, 2.452)))
        pts_a.append(mathutils.Vector((RX + sx, RY + 0.05, 0.646)))

    pts_b = []
    for sx in (-0.36, 0.36):
        pts_b.append(mathutils.Vector((RX + sx, RY - 0.05, 2.367)))
        pts_b.append(mathutils.Vector((RX + sx, RY + 0.05, 0.703)))

    fit_a = base.fit_camera(pts_a, shot, 0)
    fit_b = base.fit_camera(pts_b, shot, 0)

    def update(t):
        p.reset()
        p.place(RX, RY, 0.0)

        w_up = base.pop(t, 0.70, 0.44) * (1.0 - base.ease(t, 1.30, 1.58))
        joy = base.pop(t, 2.08, 0.36)
        rec = base.pop(t, 0.04, 0.26) * (1.0 - base.ease(t, 0.30, 0.62))
        breath = math.sin(t * 2.1 + 0.6)
        dip = math.exp(-((t - 2.04) / 0.075) * ((t - 2.04) / 0.075))

        p.joints['Body'].location = (
            0.0, 0.0,
            people.HIP_Z + 0.005 * breath + 0.006 * rec
            + 0.012 * joy - 0.005 * dip
        )
        p.lean(
            forward=0.010 + 0.006 * breath - 0.012 * rec
                    - 0.022 * w_up + 0.024 * joy,
            side=0.004 * math.sin(t * 1.1 + 0.2) + 0.014 * w_up,
            twist=-0.008 + 0.008 * math.sin(t * 1.05 + 0.3)
                  + 0.016 * w_up - 0.022 * joy
        )

        tgt_a = mathutils.Vector((
            RX - 0.38 + 0.018 * math.sin(t * 1.3 + 0.4),
            RY - 1.55,
            1.36 + 0.012 * math.sin(t * 1.7 + 1.1)
        ))
        tgt_b = mathutils.Vector((
            RX + 0.020 * math.sin(t * 1.9 + 0.7),
            RY - 0.45,
            2.70
        ))
        tgt = tgt_a.lerp(tgt_b, w_up)
        amt = base.lerp(0.64, 0.62, w_up)
        p.look(tgt, amt)

        # last 0.6 s: slow 5 degree sideways head tilt, joy face
        tilt = math.radians(5.0) * base.ease(t, 2.20, 2.80)
        if tilt > 1e-4:
            hq = p.joints['Head'].rotation_quaternion.copy()
            p.joints['Head'].rotation_quaternion = (
                hq @ mathutils.Quaternion((0.0, 1.0, 0.0), tilt)
            )

        if t < 0.86:
            fname = 'wow'
        elif t < 1.46:
            fname = 'shy'
        elif t < 1.60:
            fname = 'neutral'
        elif t < 1.86:
            fname = 'shy'
        elif t < 2.10:
            fname = 'smile'
        else:
            fname = 'joy'

        blink = 0.0
        if 1.44 <= t <= 1.58:
            blink = math.sin(math.pi * (t - 1.44) / 0.14)

        p.face(fname, blink)
        p.mouth(0)

        cloud.update(t, p.top())
        rain.update(t, (RX, 0.75), 2.44, 0.0, 0.42, 1.35, 0.60)

        if t < 1.86:
            base.show(tear, False)
        else:
            base.show(tear, True)
            g = base.pop(t, 1.86, 0.16)
            if g < 0.001:
                g = 0.001
            w = base.ease(t, 1.90, 2.56)
            tx = base.lerp(0.082, 0.100, w) + 0.002 * math.sin((t - 1.90) * 14.0) * (1.0 - w)
            tyv = base.lerp(-0.228, -0.224, w)
            tz = base.lerp(0.200, 0.072, w)
            tear.location = (tx, tyv, tz)
            tear.scale = (0.85 * g, 0.60 * g, 1.45 * g)

        spot.set_flowers_sway(t)

        wp = base.ease(t, 0.02, 2.74)
        base.set_camera(cam, fit_a, fit_b, wp)
        hp = base.world_matrix(p.joints['Head']) @ mathutils.Vector((0.0, -0.20, 0.25))
        base.focus(cam, hp, 3.2)

    return update