"""Voices + DeepSeek's score (ducked under speech) -> mix.wav. score.py is scanned like the Blender modules."""
import ast, json, os, sys, time
import numpy as np, soundfile as sf
H = os.path.dirname(os.path.abspath(__file__)); SR = 48000; src = open(os.path.join(H, "score.py"), encoding="utf-8").read()
for n in ast.walk(ast.parse(src)):
    bad = (isinstance(n, ast.Import) and any(a.name.split(".")[0] not in ("numpy", "math") for a in n.names)) or (isinstance(n, ast.ImportFrom) and (n.level or n.module.split(".")[0] not in ("numpy", "math", "__future__"))) \
        or (isinstance(n, ast.Name) and n.id in ("open", "exec", "eval", "compile", "getattr", "setattr", "globals", "locals", "vars", "__import__", "__builtins__")) or (isinstance(n, ast.Attribute) and (n.attr.startswith("__") or n.attr in ("load", "save", "savez", "savetxt", "loadtxt", "fromfile", "tofile", "memmap", "genfromtxt", "ctypeslib", "f2py", "distutils", "DataSource", "lib")))
    if bad: sys.exit(f"ERROR score: static scan, line {n.lineno}")
t = time.time(); ns = {"__name__": "score"}; exec(compile(src, "score.py", "exec"), ns)
tm = json.load(open(os.path.join(H, "timing.json"), encoding="utf-8")); sec = sum(q["frames"] for q in tm) / 30; N = round(sec * SR)
m = np.asarray(ns["render_score"](SR, sec), dtype="float32"); assert m.shape == (N,), m.shape; assert np.isfinite(m).all(), "not finite"
v, _ = sf.read(os.path.join(H, "audio.wav"), dtype="float32"); v = np.pad(v, (0, max(0, N - len(v))))[:N]
t2 = time.time()
def smooth(a, k): c = np.cumsum(np.concatenate([np.full(k // 2 + 1, a[0]), a, np.full(k - k // 2, a[-1])]).astype("float64")); return ((c[k:] - c[:-k]) / k)[:len(a)]   # moving average
e = smooth(np.abs(v), SR // 10) > .008; g = smooth(smooth(np.where(e, .25, 1.0), SR // 6), SR // 6); print(f"score.py alone {t2 - t:.1f}s")
x = v * 1.25 + m * g; x = np.tanh(x * 1.05); x *= .89 / np.abs(x).max(); sf.write(os.path.join(H, "mix.wav"), x, SR)
rms = lambda a: float(np.sqrt((a ** 2).mean())); print(f"score rendered in {time.time() - t:.1f}s, peak {np.abs(m).max():.2f}")
for q in tm: a, b = int(q["start"] * SR), int((q["start"] + q["seconds"]) * SR); print(q["id"], f"score level {rms(m[a:b]):.3f}")
print(f"voice over music while speaking: {20 * np.log10(rms(v[e] * 1.25) / rms((m * g)[e])):.1f} dB, jumps > 0.4: {(np.abs(np.diff(m)) > .4).sum()}")
