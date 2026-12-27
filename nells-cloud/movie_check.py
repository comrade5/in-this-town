"""Read rosies-cloud.mp4 back: length, size, sound level, and 24 pictures -> frames/final"""
import bpy, json, os
import numpy as np, aud
H = os.path.dirname(os.path.abspath(__file__)); p = os.path.join(H, "rosies-cloud.mp4"); c = bpy.data.movieclips.load(p); print("CHK clip", c.frame_duration, "frames", tuple(c.size), "fps", c.fps)
snd = aud.Sound(p); a = snd.data(); rate, ch = snd.specs; print("CHK sound", round(len(a) / rate, 2), "s", rate, ch, "peak", round(float(np.abs(a).max()), 2), "rms per 3 s", [round(float(np.sqrt((a[int(i * rate):int((i + 3) * rate)] ** 2).mean())), 3) for i in range(0, 30, 3) if i * rate < len(a)])
s = bpy.context.scene; r = s.render; r.fps = 30; r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, 35; s.view_settings.view_transform = "Standard"
s.sequence_editor_create().strips.new_movie("m", p, 1, 1); r.image_settings.file_format = "JPEG"; r.use_sequencer = True; out = os.path.join(H, "frames", "final"); os.makedirs(out, exist_ok=True); at = 0
for q in json.load(open(os.path.join(H, "timing.json"), encoding="utf-8")):
    for k in (0, .5, 1):
        f = at + round(k * (q["frames"] - 1)); s.frame_set(f + 1); r.filepath = os.path.join(out, f"{f:04d}.jpg"); bpy.ops.render.render(write_still=True)
    at += q["frames"]
