"""Runner (plumbing only). blender -b --factory-startup --offline-mode -P run.py -- MODE NAME
MODE: draft (12 small frames), full (all frames 1080x1920), check (build only), assets (preview.py shots)
DeepSeek's modules are scanned first: no files, network, operators or system access."""
import ast, json, os, sys, time, traceback
import bpy
HERE = os.path.dirname(os.path.abspath(__file__)); mode, name = sys.argv[sys.argv.index("--") + 1:][:2]
ALLOWED = {"bpy", "bmesh", "mathutils", "math", "random", "base", "people", "place", "weather"}
BAD_NAMES = {"open", "exec", "eval", "compile", "getattr", "setattr", "delattr", "globals", "locals", "vars", "input", "breakpoint", "help", "exit", "quit"}
BAD_ATTRS = {"ops", "app", "utils", "texts", "libraries", "images", "sounds", "movieclips", "fonts", "cache_files", "driver_add", "handlers", "msgbus", "filepath", "filepath_raw", "save", "save_render", "load", "path", "as_module", "driver_namespace", "script", "scripts", "system"}
def scan(p):
    out = []
    for n in ast.walk(ast.parse(open(p, encoding="utf-8").read())):
        if isinstance(n, ast.Import): out += [f"import {a.name}" for a in n.names if a.name.split(".")[0] not in ALLOWED]
        elif isinstance(n, ast.ImportFrom):
            if n.level or (n.module or "").split(".")[0] not in ALLOWED: out.append(f"from {n.module}")
            out += [f"from-import {a.name}" for a in n.names if a.name in BAD_ATTRS]
        elif isinstance(n, ast.Name) and (n.id in BAD_NAMES or n.id.startswith("__") and n.id != "__name__"): out.append(f"line {n.lineno}: {n.id}")
        elif isinstance(n, ast.Attribute) and n.attr == "ops" and isinstance(n.value, ast.Name) and n.value.id == "bmesh": continue   # pure mesh maths
        elif isinstance(n, ast.Attribute) and (n.attr in BAD_ATTRS or n.attr.startswith("__") and n.attr != "__init__"): out.append(f"line {n.lineno}: .{n.attr}")
    return out
def fail(e): print(f"ERROR {name}: {e}", flush=True); sys.stdout.flush(); os._exit(1)
try:
    mods = [m for m in ("base", "people", "place", "weather") if os.path.exists(os.path.join(HERE, m + ".py"))] + ([name] if mode != "assets" else [])
    for m in mods:
        bad = scan(os.path.join(HERE, m + ".py"))
        if bad: fail(f"static scan of {m}.py: {'; '.join(bad[:8])}")
    sys.path.insert(0, HERE); sys.dont_write_bytecode = True
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene; r = s.render; r.engine = "BLENDER_EEVEE"; r.fps = 30; r.resolution_x, r.resolution_y = 1080, 1920
    r.image_settings.file_format = "JPEG"; r.image_settings.quality = 95; r.use_overwrite = True
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); s.collection.objects.link(cam); s.camera = cam
    t0 = time.time()
    if mode == "assets":
        import preview; shots = preview.shots(s, cam, name)
        r.resolution_percentage = 50; s.eevee.taa_render_samples = 24
        for i, fn in enumerate(shots):
            fn(); bpy.context.view_layer.update(); r.filepath = os.path.join(HERE, "frames", f"asset-{name}", f"{i:04d}.jpg"); bpy.ops.render.render(write_still=True)
        print(f"DONE {name}: {len(shots)} pictures, {len(bpy.data.objects)} objects, {time.time() - t0:.0f}s", flush=True); os._exit(0)
    from types import SimpleNamespace
    shot = next(q for q in json.load(open(os.path.join(HERE, "timing.json"), encoding="utf-8")) if q["id"] == name)
    ctx = SimpleNamespace(scene=s, cam=cam, seconds=shot["seconds"], frames=shot["frames"], lines=[SimpleNamespace(who=l["who"], start=l["from"], end=l["to"], first=l["firstFrame"], digits=l["mouth"]) for l in shot["lines"]])
    module = __import__(name); update = module.build(ctx); built = time.time() - t0
    n = shot["frames"]; draft = mode == "draft"
    todo = [round((i + .5) * n / 12) for i in range(12)] if draft else range(n)
    r.resolution_percentage = 35 if draft else 100; s.eevee.taa_render_samples = 16 if draft else 48
    out = os.path.join(HERE, "frames", ("draft-" if draft else "") + name); os.makedirs(out, exist_ok=True)
    if mode == "check":
        for f in (0, n // 2, n - 1): update(f / 30)
        print(f"OK {name}"); os._exit(0)
    t1 = time.time()
    for f in todo:
        file = os.path.join(out, f"{f:04d}.jpg")
        if not draft and os.path.exists(file): continue                    # an interrupted render continues
        update(f / 30); bpy.context.view_layer.update(); r.filepath = file; bpy.ops.render.render(write_still=True)
    d = time.time() - t1
    print(f"DONE {name}: {len(todo)} frames in {d:.0f}s ({d / len(todo):.2f}s each), build {built:.0f}s, {len(bpy.data.objects)} objects", flush=True); os._exit(0)
except SystemExit: raise
except BaseException:
    fail(traceback.format_exc()[-1800:])
