# -*- coding: utf-8 -*-
"""Ming speaks every line of film.json. Four takes each; Whisper checks the words, then the take closest to the saved voice wins.
Writes voice/<scene>-<n>.wav, audio.wav (whole film, dry voices) and timing.json (scene lengths, line times, mouth digits)."""
import difflib, json, os, random, re, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); V = os.path.join(HERE, "..", "voice")
sys.path[:0] = [V, os.path.join(V, "ming")]; os.environ["HF_HUB_OFFLINE"] = "1"
import numpy as np, soundfile as sf, torch, torchaudio
from cast_voices import pitch, CAST, INDEX
film = json.load(open(os.path.join(HERE, "film.json"), encoding="utf-8")); index = json.load(open(INDEX, encoding="utf-8"))
OUT = os.path.join(HERE, "voice"); os.makedirs(OUT, exist_ok=True)
SR, FPS = 48000, 30
words = lambda s: re.sub(r"[^a-z0-9 ]", "", s.lower().replace("8", "eight")).split()
todo = [(s["id"], i, *l) for s in film["scenes"] for i, l in enumerate(s["lines"]) if not os.path.exists(os.path.join(OUT, f"{s['id']}-{i}.wav"))]
if todo:
    from ming_tts import MingTTS
    from faster_whisper import WhisperModel
    wd = os.path.join(V, "whisper")
    root = next((r for r, _, f in os.walk(wd) if "model.bin" in f), None)
    asr = WhisperModel(root, device="cpu", compute_type="int8")
    model = MingTTS(os.path.join(V, "model"), text_normalization=False)
    def embed(x, sr):
        e = model.spkemb_extractor(torchaudio.functional.resample(torch.from_numpy(x)[None], sr, 16000))
        e = np.asarray(e.detach().float().cpu() if torch.is_tensor(e) else e).ravel(); return e / np.linalg.norm(e)
    def load(p): x, sr = sf.read(p, always_2d=True, dtype="float32"); return x.mean(1), sr
    for sid, i, who, text, _ in todo:
        t0 = time.time(); ref, rs = load(os.path.join(CAST, who + ".wav")); re_, rp = embed(ref, rs), pitch(ref, rs); best = None
        for s in range(1, 5):
            random.seed(s); np.random.seed(s); torch.manual_seed(s); p = os.path.join(OUT, f"try{s}.wav")
            model.synthesize(task="TTS", text=text, prompt_wav_path=os.path.join(CAST, who + ".wav"), prompt_text=index[who], use_spk_emb=True, raw_text=True, output_path=p)
            x, sr = load(p); heard = " ".join(g.text for g in asr.transcribe(p, language="en", beam_size=3)[0])
            ok = difflib.SequenceMatcher(None, words(text), words(heard)).ratio(); hz = pitch(x, sr); m = float(embed(x, sr) @ re_)
            score = 2 * ok + m - .5 * abs(np.log2(max(hz, 1) / rp))
            if best is None or score > best[0]: best = (score, s, ok, m, hz, heard.strip())
        os.replace(os.path.join(OUT, f"try{best[1]}.wav"), os.path.join(OUT, f"{sid}-{i}.wav"))
        for s in range(1, 5):
            if os.path.exists(os.path.join(OUT, f"try{s}.wav")): os.remove(os.path.join(OUT, f"try{s}.wav"))
        print(f"{sid}-{i} {who}: words {best[2]:.2f} match {best[3]:.2f} pitch {best[4]:.0f}/{rp:.0f} Hz, {time.time() - t0:.0f}s | {best[5]}", flush=True)
# ---- timing and dry voice track
def clip(p):
    x, r = sf.read(p, always_2d=True, dtype="float32"); x = torchaudio.functional.resample(torch.from_numpy(x.mean(1)), r, SR).numpy()
    on = np.where(abs(x) > .015)[0]; x = x[max(0, on[0] - 1500):on[-1] + 4000]                       # trim silence
    return x * (.13 / np.sqrt((x[abs(x) > .02] ** 2).mean()))
timing, parts, start = [], [], 0.0
for s in film["scenes"]:
    t, lines, put = s["lead"], [], []
    for i, (who, text, gap) in enumerate(s["lines"]):
        x = clip(os.path.join(OUT, f"{s['id']}-{i}.wav")); t = round((t + gap) * FPS) / FPS; put.append((t, x))
        k = SR // FPS; e = np.array([np.sqrt((x[j:j + k] ** 2).mean()) for j in range(0, len(x), k)]); e = e / np.percentile(e, 95)
        lines.append({"who": who, "text": text, "from": round(t, 2), "to": round(t + len(x) / SR, 2), "firstFrame": round(t * FPS), "mouth": "".join("0" if v < .4 else "1" if v < .8 else "2" for v in e)})
        t += len(x) / SR
    n = int(np.ceil((t + s["tail"]) * FPS)); buf = np.zeros(n * SR // FPS, dtype="float32")
    for a, x in put: a = int(a * SR); buf[a:a + len(x)] += x[:len(buf) - a]
    timing.append({"id": s["id"], "start": round(start, 3), "frames": n, "seconds": round(n / FPS, 3), "lines": lines}); parts.append(buf); start += n / FPS
mix = np.concatenate(parts); mix *= min(1, .89 / abs(mix).max()); sf.write(os.path.join(HERE, "audio.wav"), mix, SR)
json.dump(timing, open(os.path.join(HERE, "timing.json"), "w", encoding="utf-8"), indent=1)
for q in timing: print(q["id"], q["seconds"], "s:", ", ".join(f"{l['who']} {l['from']}-{l['to']}" for l in q["lines"]))
print("film", round(start, 1), "s")
