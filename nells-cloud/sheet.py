"""Join the pictures of frames/<folder> into sheet-<folder>.jpg. Usage: sheet.py folder [columns] [cell width]"""
import glob, os, sys
from PIL import Image, ImageDraw, ImageFont
H = os.path.dirname(os.path.abspath(__file__)); f = sys.argv[1]; c = int(sys.argv[2]) if len(sys.argv) > 2 else 6; w = int(sys.argv[3]) if len(sys.argv) > 3 else 330
q = sorted(glob.glob(os.path.join(H, "frames", f, "*.jpg"))); h = w * 16 // 9; s = Image.new("RGB", (w * min(c, len(q)), h * -(-len(q) // c)))
for i, p in enumerate(q):
    n = int(os.path.basename(p)[:-4]); im = Image.open(p).resize((w, h), Image.LANCZOS); ImageDraw.Draw(im).text((8, 6), f"{n / 30:.1f}s" if f.startswith("draft") else str(n), fill="white", stroke_width=2, stroke_fill="black", font=ImageFont.load_default(20)); s.paste(im, (i % c * w, i // c * h))
s.save(os.path.join(H, f"sheet-{f}.jpg"), quality=88); print("sheet", f, len(q))
