# Your job: base.py, exactly the API in common.md
The other modules are being written against it right now, so names, argument order and defaults must match. HELPERS in directing-standard.md must be ported precisely to z-up (camera forward for yaw 0 = +Y; yaw 30 moves the camera toward +X; Blender cameras look along local -Z with +Y up; use cam.data.sensor_fit = 'VERTICAL' and angle_y so fov is the vertical one). `points` are mathutils Vectors or 3-tuples. person_box takes frm/to like from/to there.

set_look must give a rich picture in Eevee: soft sun shadows (angle 2-4 degrees), bounce through fast GI and ray tracing, faces brighter than walls, no blown whites and no black shadows. The sun comes from the front left of the people (from negative Y), 35-45 degrees high. set_look removes lights it made earlier. Keep the sky a pretty vertical gradient driven by the view direction, with a warm horizon.

Bevels must be real geometry (bmesh.ops.bevel, clamped to 45% of the smallest side) with smooth shading and flat-looking faces (set_sharp_from_angle or weighted normals). Share meshes through a cache when size and bevel are equal; assign the material through the object slot (slot.link = 'OBJECT') so shared meshes can have different materials.

Reply with a short plan and then the complete file in one ```python block.
