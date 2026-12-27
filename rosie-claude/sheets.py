import os
from PIL import Image, ImageDraw, ImageFont
H = os.path.dirname(os.path.abspath(__file__)); O = os.path.join(H, "compare"); w, h = 300, 533; F = lambda n: ImageFont.truetype("arial.ttf", n)
im = lambda n: Image.open(os.path.join(O, n)).convert("RGB").resize((w, h), Image.LANCZOS); S = [f"s{i}" for i in range(1, 9)]
a = Image.new("RGB", (w * 8 + 70, (h + 50) * 2), "#f3f1ec"); d = ImageDraw.Draw(a)
for r, (n, t) in enumerate((("deepseek", "DeepSeek V4.1 Flash, Blender"), ("claude", "Claude Opus 5.6 + Sonnet 5.6, Sculta + Three.js"))):
    d.text((10, r * (h + 50) + 10), t, fill="#222", font=F(28))
    for i, s in enumerate(S): a.paste(im(f"{n}-{s}-75.jpg"), (i * (w + 10), r * (h + 50) + 48))
a.save(os.path.join(H, "deepseek-vs-claude.jpg"), quality=90)
b = Image.new("RGB", (w * 8, h * 3))
for i, s in enumerate(S):
    for j, k in enumerate(("02", "50", "98")): b.paste(im(f"claude-{s}-{k}.jpg"), (i * w, j * h))
b.save(os.path.join(O, "sheet-final.jpg"), quality=88)
