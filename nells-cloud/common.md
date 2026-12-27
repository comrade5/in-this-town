# "Nell's Cloud": a 30-second vertical short, rendered with Blender 5.2 Eevee

Several workers write Python modules at the same time. Keep every name, unit and convention below exactly.
**Look:** a premium toy-like town film. Blocky, softly bevelled people and buildings (a Roblox-like proportion, but original designs, no logos or brand names) with the richness Blender allows: soft light, contact shadows, gentle subsurface in skin, subtle fabric, wood and plaster texture through noise bump, wet reflective ground under rain, warm rim light. Saturated but harmonious colours. Never plain grey, never flat.

**Story:** Everyone in town has their own little white cloud floating over their head. Nell's never stops raining, so nobody sits next to her. Then comes a summer without rain, every garden dies except hers, and the town comes to ask whether they can borrow her.

## Conventions
- Picture 1080 x 1920 (9:16), 30 fps. Units: an adult is H = 2.0 high. **+Z is up. People face -Y. A person's left side (_L) is on +X.** The camera normally stands at negative Y and looks toward +Y, so +X is right in the picture.
- Attached guides written for Three.js use y-up. Convert (x, y, z) there to **(x, -z, y)** here; "forward" is -Y.
- All motion is a pure function of time: `update(t)` sets every transform, visibility and value from t alone (seconds within the shot). No keyframes, drivers, handlers, modifiers that need simulation, no state carried from earlier frames, no unseeded randomness.
- Shared code: base.py, people.py, place.py, weather.py, each imported as a module (`import base`).

## Safety rules, checked automatically; a module that breaks them is rejected
Only these imports: bpy, bmesh, mathutils, math, random, base, people, place, weather. **No bpy.ops at all** (build meshes with bmesh or mesh.from_pydata, link with base.link). No bpy.app, bpy.utils, bpy.data.texts, bpy.data.libraries, no images, no files, no open/exec/eval/getattr/setattr/globals, no names with double underscores. Do not name your own attributes: ops, app, utils, load, save, path, script, system.

## This exact Blender version (read from the program itself)
- Engine is BLENDER_EEVEE, already set by the runner. New materials and worlds already have node trees (Principled BSDF / Background). Find nodes by `type`, not by name.
- Principled inputs: Base Color, Metallic, Roughness, IOR, Alpha, Normal, Subsurface Weight, Subsurface Radius, Subsurface Scale, Specular IOR Level, Transmission Weight, Coat Weight, Coat Roughness, Sheen Weight, Sheen Roughness, Emission Color, Emission Strength. (No "Specular", "Subsurface", "Clearcoat", "Emission".)
- Noise Texture **output is named "Factor"** (not "Fac"); inputs Vector, Scale, Detail, Roughness, Distortion. ColorRamp and Mix inputs are also "Factor". ShaderNodeTexMusgrave does not exist. ShaderNodeMix has duplicate socket names: with data_type 'RGBA' use inputs[0], inputs[6], inputs[7], outputs[2]. ShaderNodeBump inputs: Strength, Distance, Height, Normal.
- Mesh: `shade_smooth()`, `set_sharp_from_angle(angle=...)`, `from_pydata`. No use_auto_smooth.
- Transparency: material.surface_render_method = 'BLENDED' or 'DITHERED'. No shadow_method. blend_method is obsolete.
- scene.eevee has taa_render_samples, use_raytracing, ray_tracing_options, use_fast_gi, fast_gi_distance, fast_gi_ray_count, use_shadows, shadow_ray_count, shadow_step_count, light_threshold. No use_gtao, use_bloom or use_ssr. Sample count and resolution belong to the runner.
- Lights: energy, color, angle (sun), shape/size/size_y (area), shadow_soft_size (point), use_shadow. View: scene.view_settings.view_transform 'AgX' with look 'AgX - Medium High Contrast' (or 'AgX - Punchy'), exposure.
- Colours given as sRGB hex must be converted to linear.
- Matrices are only refreshed by the dependency graph. Never read obj.matrix_world right after setting a transform; calculate with your own matrices (matrix_basis up the parent chain).

## base.py (written by one worker, used by all)
```
link(obj, parent=None)                      # link into the scene collection, parent with identity inverse; returns obj
hexc(h) -> (r,g,b,1) linear
mat(name, color, rough=0.8, metallic=0, emission=None, strength=0, sss=0, coat=0, sheen=0, bump=None, bump_scale=30, variation=0)
                                            # color = hex string; cached by name; bump = strength 0..1 of procedural noise relief; variation = subtle colour noise
box(name, size, loc=(0,0,0), mat=None, parent=None, bevel=0.02, rot=(0,0,0), segments=3)  # size = (x, y, z) full extents, centred on loc; rot in radians XYZ
cyl(name, r, h, loc, mat, parent=None, r2=None, rot=(0,0,0), sides=24, bevel=0.01)        # along Z, centred
ball(name, r, loc, mat, parent=None, scale=(1,1,1), detail=3)                              # smooth
mesh(name, verts, faces, mat, parent=None, loc=(0,0,0), smooth=False)
empty(name, loc=(0,0,0), parent=None, rot=(0,0,0))
show(obj, on)                               # hide_render and hide_viewport for the whole hierarchy; keeps nested hides made by show_part
show_part(obj, on)                          # switches one object (mouth shapes etc.) without being overruled by show(root, True)
world_matrix(obj)                           # from matrix_basis up the parent chain, always current
ease(t, a, b) -> 0..1 smoothstep;  lerp(a, b, w);  pop(t, a, d=0.35) -> 0..1 with small overshoot
person_box(x, y, H=2, arms='down', frm=0, to=1.02, hat=0) ; SHOTS ; fit_camera(points, shot, yaw=0) -> Fit ; set_camera(cam, a, b=None, w=0)
                                            # exact port of the HELPERS block in directing-standard.md; Fit(loc, quat, fov vertical in degrees)
focus(cam, point, fstop=2.8)                # depth of field on a world point
set_look(kind)                              # 'day' fresh blue morning, 'grey' cool overcast yet clearly readable, 'drought' hot orange dusty late sun, 'golden' warm evening after rain.
                                            # World gradient sky, sun, camera-side soft fill, back rim, view settings, eevee ray tracing and fast GI. Returns dict of lights so a shot may move the fill.
```
