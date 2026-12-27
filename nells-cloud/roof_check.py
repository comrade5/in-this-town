"""Which object shades the blue roof? Shoots rays from roof points toward the sun."""
import os, sys, bpy
from collections import Counter
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
bpy.ops.wm.read_factory_settings(use_empty=True)
import base, place
L = place.build_place(); L.set_only("square"); L.set_dry(0); base.set_look("day"); s = bpy.context.scene; bpy.context.view_layer.update(); g = bpy.context.evaluated_depsgraph_get()
sun = next(o for o in s.objects if o.type == "LIGHT" and o.data.type == "SUN"); to = (sun.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized(); print("CHK to sun", [round(v, 2) for v in to])
for x in (-4, -3.2, -2.4, -1.6, -.8):
    row = []
    for z in (4.6, 5.0, 5.4, 5.8, 6.2, 6.6):
        ok, p, n, i, o, m = s.ray_cast(g, Vector((x, -9, z)), Vector((0, 1, 0)))
        if not ok: row.append("sky"); continue
        h, q, *_, b, _m = s.ray_cast(g, p + n * .02, to); row.append(f"{o.name}<-{b.name if h else 'SUNLIT'}")
    print("CHK x", x, row)
