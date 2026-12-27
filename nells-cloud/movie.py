"""Join all rendered frames and mix.wav into rosies-cloud.mp4 with Blender's own encoder. blender -b --factory-startup --offline-mode -P movie.py"""
import bpy, json, os
H = os.path.dirname(os.path.abspath(__file__)); s = bpy.context.scene; r = s.render; r.fps = 30; r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, 100
s.view_settings.view_transform = "Standard"; se = s.sequence_editor_create(); at = 1
for q in json.load(open(os.path.join(H, "timing.json"), encoding="utf-8")):
    d = os.path.join(H, "frames", q["id"]); fs = sorted(f for f in os.listdir(d) if f.endswith(".jpg")); assert len(fs) == q["frames"], (q["id"], len(fs), q["frames"])
    st = se.strips.new_image(q["id"], os.path.join(d, fs[0]), 1, at)
    for f in fs[1:]: st.elements.append(f)
    st.frame_final_duration = q["frames"]; at += q["frames"]
se.strips.new_sound("mix", os.path.join(H, "mix.wav"), 2, 1); s.frame_start, s.frame_end = 1, at - 1
i = r.image_settings
if hasattr(i, "media_type"): i.media_type = "VIDEO"
i.file_format = "FFMPEG"; f = r.ffmpeg; f.format = "MPEG4"; f.codec = "H264"; f.constant_rate_factor = "HIGH"; f.ffmpeg_preset = "GOOD"; f.audio_codec = "AAC"; f.audio_bitrate = 192; r.use_sequencer = True
r.filepath = os.path.join(H, "rosies-cloud.mp4"); r.use_file_extension = False; bpy.ops.render.render(animation=True); print("MOVIE", at - 1, "frames")
