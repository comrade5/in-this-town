"""Print the setting names that really exist in this Blender version, for DeepSeek's brief."""
import bpy
s = bpy.context.scene
def props(o): return ", ".join(p.identifier for p in o.bl_rna.properties if p.identifier not in ("rna_type", "name"))
print("API engines:", [e.identifier for e in s.render.bl_rna.properties["engine"].enum_items], "current", s.render.engine)
for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try: s.render.engine = e; print("API engine ok:", e)
    except Exception as x: print("API engine bad:", e)
print("API scene.eevee:", props(s.eevee))
print("API scene.eevee.ray_tracing_options:", props(s.eevee.ray_tracing_options) if hasattr(s.eevee, "ray_tracing_options") else "none")
print("API view_transform:", [e.identifier for e in s.view_settings.bl_rna.properties["view_transform"].enum_items])
for v in ("AgX", "Filmic", "Standard", "Khronos PBR Neutral"):
    try: s.view_settings.view_transform = v; print("API view", v, "looks:", [e.identifier for e in s.view_settings.bl_rna.properties["look"].enum_items][:20])
    except Exception as x: print("API view bad:", v)
m = bpy.data.materials.new("m"); print("API new material has nodes:", m.node_tree is not None)
if m.node_tree is None: m.use_nodes = True
print("API nodes:", [n.bl_idname + ":" + n.name for n in m.node_tree.nodes])
b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); print("API Principled inputs:", [i.name for i in b.inputs])
print("API material:", props(m))
w = bpy.data.worlds.new("w"); print("API new world has nodes:", w.node_tree is not None, "| world:", props(w))
for t in ("SUN", "AREA", "POINT"): print("API light", t, props(bpy.data.lights.new(t, t)))
print("API camera.dof:", props(bpy.data.cameras.new("c").dof))
print("API compositor on scene:", [a for a in ("node_tree", "compositing_node_group", "use_nodes") if hasattr(s, a)])
print("API image formats:", [e.identifier for e in s.render.image_settings.bl_rna.properties["file_format"].enum_items])
print("API image_settings:", props(s.render.image_settings))
me = bpy.data.meshes.new("x"); print("API mesh:", [a for a in ("shade_smooth", "shade_auto_smooth", "use_auto_smooth", "set_sharp_from_angle", "from_pydata") if hasattr(me, a)])
for n in ("ShaderNodeTexSky", "ShaderNodeTexNoise", "ShaderNodeBump", "ShaderNodeMix", "ShaderNodeMixRGB", "ShaderNodeValToRGB", "ShaderNodeSeparateXYZ", "ShaderNodeTexMusgrave", "ShaderNodeNewGeometry", "ShaderNodeAmbientOcclusion"):
    try: x = m.node_tree.nodes.new(n); print("API node", n, "in", [i.name for i in x.inputs], "out", [i.name for i in x.outputs], ("sky " + str([e.identifier for e in x.bl_rna.properties["sky_type"].enum_items])) if n == "ShaderNodeTexSky" else "")
    except Exception as x: print("API node missing:", n)
print("API modifiers BEVEL:", props(bpy.data.objects.new("o", me).modifiers.new("b", "BEVEL")))
