"""Review pictures of the shared modules (checking only, not part of the film). shots(scene, cam, group) -> list of functions."""
import math
from mathutils import Vector
import base

def look_at(cam, p, q, fov=30):
    cam.location = p; cam.rotation_mode = "QUATERNION"; cam.rotation_quaternion = (Vector(q) - Vector(p)).to_track_quat("-Z", "Y")
    cam.data.sensor_fit = "VERTICAL"; cam.data.angle_y = math.radians(fov); cam.data.dof.use_dof = False

def shots(s, cam, group):
    import people, place, weather
    order = ["nell", "pip", "baker", "gent", "tall", "stout"]
    if group == "people":
        P = people.build_people(); g = base.box("floor", (40, 40, .1), (0, 0, -.05), base.mat("floor", "#8FA08A")); out = []
        def row(names, view, fn=None):
            def f():
                base.set_look("day")
                for n in order: base.show(P[n].root, n in names)
                for i, n in enumerate(names): P[n].reset(); P[n].place((i - (len(names) - 1) / 2) * 1.15, 0, view)
                if fn: fn()
                base.set_camera(cam, base.fit_camera([p for i in range(len(names)) for p in base.person_box((i - (len(names) - 1) / 2) * 1.15, 0, hat=.1)], base.SHOTS["two"]))
            return f
        out += [row(order[:3], 0), row(order[3:], 0), row(order[:3], .8), row(order[3:], math.pi)]
        def seated():
            for i, n in enumerate(order[:3]): P[n].sit((i - 1) * 1.15, 0)
        out.append(row(order[:3], 0, seated))
        def aim():
            for n in order[3:]: P[n].look(Vector((6, -3, 1.6))); P[n].hand_on_body("L", .62, 1.62, .12); P[n].hand_on_body("R", -.22, 1.2, .34, (-.8, -.3, .6)); P[n].face("wow")
        out.append(row(order[3:], 0, aim))
        def stride():
            for i, n in enumerate(order[:3]): P[n].walk((i - 1) * 1.15 - .3, 0, (i - 1) * 1.15 + .3, -.4, .35)
        out.append(row(order[:3], 0, stride))
        def face(n, e):
            def f():
                base.set_look("day")
                for m in order: base.show(P[m].root, m == n)
                P[n].reset(); P[n].place(0, 0); P[n].face(e); base.set_camera(cam, base.fit_camera(base.person_box(0, 0, H=1.5 if n == "pip" else 2, frm=.55, hat=.06), base.SHOTS["close"]))
            return f
        return out + [face("nell", e) for e in ("neutral", "smile", "sad", "wow", "shy")]
    if group == "place":
        L = place.build_place(); out = []
        def view(where, kind, dry, p, q, fov=35):
            def f(): L.set_only(where); L.set_dry(dry); L.set_flowers_sway(1.0); base.set_look(kind); look_at(cam, p, q, fov)
            return f
        return [view("square", "day", 0, (0, -9, 2.2), (0, 0, 2.2)), view("square", "drought", 1, (0, -9, 2.2), (0, 0, 2.2)), view("square", "golden", 0, (2, -5, 1.4), (0, 0, 1)),
                view("garden", "grey", 0, (40, -10, 2), (40, 0, 1.6)), view("garden", "golden", 0, (41.5, -5, 1.6), (40, 2, 1.2)), view("garden", "drought", 1, (40, 1, 1.7), (40, -5, 1.2), 45)]
    if group == "weather":
        base.box("floor", (40, 40, .1), (0, 0, -.05), base.mat("floor", "#8FA08A")); base.box("wall", (20, .2, 8), (0, 4, 4), base.mat("wall", "#D9B48A"))
        A = [weather.Cloud("a", "white"), weather.Cloud("b", "rain", 1.2), weather.Cloud("c", "dry")]; R = weather.Rain("r"); Q = weather.Puddle("q", .7); U = weather.umbrella("u", "#C8323C"); W = [weather.Pot(f"p{i}", c) for i, c in enumerate(("#F2B632", "#E2557B", "#7A5BD0"))]
        def f(kind, t):
            def g():
                base.set_look(kind)
                for i, c in enumerate(A): c.update(t, Vector(((i - 1) * 1.3, 0, 2.0)))
                R.update(t, Vector((0, 0, 0)), 2.5); Q.place(0, 0); Q.update(t); U.location = (1.6, .4, 1.0)
                for i, w in enumerate(W): w.obj.location = (-1.6 + i * .5, -.6, 0); w.set_bloom(i / 2)
                look_at(cam, (0, -8, 1.8), (0, 0, 1.4), 36)
            return g
        def near():
            f("grey", .4)(); look_at(cam, (0, -4, 2.4), (0, 0, 2.4), 28)
        def pots():
            f("day", .4)(); look_at(cam, (-1.1, -3, .6), (-1.1, -.6, .3), 26)
        return [f("day", .1), f("grey", .5), f("drought", 1.0), f("golden", 1.3), near, pots]
