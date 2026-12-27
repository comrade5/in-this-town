"""Read both films back (run with Blender): facts about ours, a contact sheet, and frame pairs for the side-by-side"""
import bpy, json, os
import numpy as np, aud
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(H); O = os.path.join(H, "compare"); os.makedirs(O, exist_ok=True)
A, B = os.path.join(H, "rosies-cloud-claude.mp4"), os.path.join(R, "nells-cloud", "rosies-cloud.mp4")
c = bpy.data.movieclips.load(A); print("CHK clip", c.frame_duration, "frames", tuple(c.size), "fps", c.fps, round(os.path.getsize(A) / 1e6, 1), "MB")
snd = {}
for p in (A, B):
    s = aud.Sound(p); a = s.data(); rate, ch = s.specs; snd[p] = a[:, 0]; print("CHK sound", round(len(a) / rate, 2), "s", rate, ch, "peak", round(float(np.abs(a).max()), 2), "rms", [round(float(np.sqrt((a[int(i * rate):int((i + 3) * rate)] ** 2).mean())), 3) for i in range(0, 30, 3)])
n = min(map(len, snd.values())); x, y = (v[:n] for v in snd.values()); print("CHK soundtrack match", round(float(np.corrcoef(x, y)[0, 1]), 3))
s = bpy.context.scene; r = s.render; r.fps = 30; r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, 35; s.view_settings.view_transform = "Standard"; r.image_settings.file_format = "JPEG"; r.image_settings.quality = 92; r.use_sequencer = True; s.frame_end = 1000
q = s.sequence_editor_create(); at = 0; T = json.load(open(os.path.join(R, "nells-cloud", "timing.json"), encoding="utf-8"))
for name, p in (("claude", A), ("deepseek", B)):
    st = q.strips.new_movie(name, p, 1, 1); at = 0
    for t in T:
        for k in ((.02, .5, .98) if name == "claude" else (.75,)) + ((.75,) if name == "claude" else ()):
            f = at + round(k * (t["frames"] - 1)); s.frame_set(f + 1); r.filepath = os.path.join(O, f"{name}-{t['id']}-{int(k * 100):02d}.jpg"); bpy.ops.render.render(write_still=True)
        at += t["frames"]
    q.strips.remove(st)
