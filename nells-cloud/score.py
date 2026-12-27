import math
import numpy as np


def _midi(m):
    return 440.0 * (2.0 ** ((m - 69.0) / 12.0))


def _ar_env(t, attack, release, dur):
    attack = max(float(attack), 1e-6)
    release = max(float(release), 1e-6)
    a = np.clip(t / attack, 0.0, 1.0)
    a = 0.5 - 0.5 * np.cos(math.pi * a)
    r = np.clip((dur - t) / release, 0.0, 1.0)
    r = 0.5 - 0.5 * np.cos(math.pi * r)
    return a * r


def _add(buf, sr, start, arr, gain=1.0):
    if arr is None or len(arr) == 0:
        return
    i0 = int(round(start * sr))
    n = len(buf)
    if i0 >= n:
        return
    if i0 < 0:
        cut = -i0
        if cut >= len(arr):
            return
        arr = arr[cut:]
        i0 = 0
    m = min(len(arr), n - i0)
    if m > 0:
        buf[i0:i0 + m] += gain * arr[:m]


def _pluck(freq, dur, amp, sr, bright=1.0, decay=4.5):
    n = int(max(1, round(dur * sr)))
    t = np.arange(n, dtype=np.float64) / sr
    env = _ar_env(t, 0.004, min(0.12, max(0.03, dur * 0.35)), dur)
    sig = np.zeros(n, dtype=np.float64)
    partials = (
        (1.0, 1.0, 1.0),
        (2.0, 0.34 * bright, 1.55),
        (3.01, 0.16 * bright, 2.15),
        (4.02, 0.085 * bright, 2.80),
        (5.03, 0.050 * bright, 3.40),
    )
    for k, a, d in partials:
        sig += a * np.sin(2.0 * math.pi * freq * k * t + 0.17 * k) * np.exp(-decay * d * t)
    sig *= env * amp
    return sig


def _bass_pluck(freq, dur, amp, sr):
    n = int(max(1, round(dur * sr)))
    t = np.arange(n, dtype=np.float64) / sr
    env = _ar_env(t, 0.008, min(0.15, max(0.05, dur * 0.40)), dur)
    sig = np.sin(2.0 * math.pi * freq * t)
    sig += 0.26 * np.sin(2.0 * math.pi * 2.0 * freq * t + 0.2) * np.exp(-3.0 * t)
    sig += 0.08 * np.sin(2.0 * math.pi * 3.0 * freq * t + 0.5) * np.exp(-5.0 * t)
    sig *= np.exp(-2.8 * t) * env * amp
    return sig


def _low_note(freq, dur, amp, sr):
    n = int(max(1, round(dur * sr)))
    t = np.arange(n, dtype=np.float64) / sr
    env = _ar_env(t, 0.28, 0.50, dur)
    phase = 2.0 * math.pi * freq * t + 0.03 * np.sin(2.0 * math.pi * 4.2 * t)
    sig = np.sin(phase)
    sig += 0.18 * np.sin(2.0 * phase + 0.3)
    sig += 0.06 * np.sin(3.0 * phase + 0.7)
    sig *= (1.0 + 0.03 * np.sin(2.0 * math.pi * 0.31 * t)) * env * amp
    return sig


def _pad(midis, dur, amp, sr, attack=0.5, release=0.7):
    n = int(max(1, round(dur * sr)))
    t = np.arange(n, dtype=np.float64) / sr
    env = _ar_env(t, attack, release, dur)
    sig = np.zeros(n, dtype=np.float64)
    for m in midis:
        f = _midi(m)
        sig += 0.55 * np.sin(2.0 * math.pi * f * t)
        sig += 0.30 * np.sin(2.0 * math.pi * f * 1.0025 * t + 0.6)
        sig += 0.22 * np.sin(2.0 * math.pi * f * 0.9975 * t + 1.1)
        sig += 0.07 * np.sin(2.0 * math.pi * 2.0 * f * t + 0.4)
    sig *= amp / max(1, len(midis))
    sig *= (1.0 + 0.05 * np.sin(2.0 * math.pi * 0.11 * t + 0.4)) * env
    return sig


def _clarinet(freq, dur, amp, sr):
    n = int(max(1, round(dur * sr)))
    t = np.arange(n, dtype=np.float64) / sr
    env = _ar_env(t, 0.045, min(0.14, max(0.06, dur * 0.35)), dur)
    vibrato_phase = 0.0030 * freq / 5.0
    phase = 2.0 * math.pi * freq * t
    phase += vibrato_phase * np.sin(2.0 * math.pi * 5.0 * t) * np.clip(t / 0.12, 0.0, 1.0)
    sig = np.sin(phase)
    sig += 0.24 * np.sin(3.0 * phase + 0.2)
    sig += 0.08 * np.sin(5.0 * phase + 0.5)
    sig += 0.06 * np.sin(2.0 * phase + 0.1)
    sig *= env * amp
    return sig


def _glide(f0, f1, dur, amp, sr):
    n = int(max(1, round(dur * sr)))
    t = np.arange(n, dtype=np.float64) / sr
    env = _ar_env(t, 0.08, 0.30, dur)
    ratio = f1 / f0
    k = math.log(ratio)
    if abs(k) < 1e-6:
        phase = 2.0 * math.pi * f0 * t
    else:
        phase = (2.0 * math.pi * f0 * dur / k) * (np.exp(k * t / dur) - 1.0)
    sig = np.sin(phase)
    sig += 0.18 * np.sin(2.0 * phase + 0.4)
    sig *= (1.0 + 0.02 * np.sin(2.0 * math.pi * 4.0 * t)) * env * amp
    return sig


def _chirp(f0, f1, dur, amp, sr):
    n = int(max(1, round(dur * sr)))
    t = np.arange(n, dtype=np.float64) / sr
    phase = 2.0 * math.pi * (f0 * t + 0.5 * (f1 - f0) * t * t / dur)
    env = np.sin(math.pi * np.clip(t / dur, 0.0, 1.0)) ** 2
    sig = (np.sin(phase) + 0.18 * np.sin(2.0 * phase + 0.3)) * env * amp
    return sig


def _band_noise(n, sr, rng, lo, hi):
    if n <= 0:
        return np.zeros(0, dtype=np.float64)
    white = rng.standard_normal(n)
    spec = np.fft.rfft(white)
    f = np.fft.rfftfreq(n, 1.0 / sr)
    f[0] = 1.0
    hp = (f / lo) ** 2 / np.sqrt(1.0 + (f / lo) ** 4)
    lp = 1.0 / np.sqrt(1.0 + (f / hi) ** 4)
    spec *= hp * lp
    out = np.fft.irfft(spec, n=n)
    rms = math.sqrt(float(np.mean(out * out)))
    if rms > 1e-12:
        out /= rms
    return out


def _make_rain(sr, dur, level, rng, droplet_rate=4.0, tail_fade=0.0):
    n = int(max(1, round(dur * sr)))
    t = np.arange(n, dtype=np.float64) / sr
    noise = _band_noise(n, sr, rng, 420.0, 6500.0)
    p1 = rng.uniform(0.0, 2.0 * math.pi)
    p2 = rng.uniform(0.0, 2.0 * math.pi)
    mod = 1.0 + 0.10 * np.sin(2.0 * math.pi * 0.7 * t + p1)
    mod += 0.05 * np.sin(2.0 * math.pi * 1.9 * t + p2)
    seg = noise * mod

    count = int(dur * droplet_rate)
    for _ in range(count):
        td = rng.uniform(0.04, max(0.05, dur - 0.10))
        f = rng.uniform(1500.0, 4300.0)
        d_p = rng.uniform(0.035, 0.080)
        a_p = rng.uniform(0.50, 1.35)
        nping = int(max(1, round(d_p * sr)))
        tt = np.arange(nping, dtype=np.float64) / sr
        env_p = (1.0 - np.exp(-tt / 0.0012)) * np.exp(-tt / (d_p * 0.25))
        env_p *= np.clip((d_p - tt) / 0.010, 0.0, 1.0)
        ping = a_p * env_p * np.sin(2.0 * math.pi * f * tt + rng.uniform(0.0, 2.0 * math.pi))
        _add(seg, sr, td, ping, 1.0)

    env = _ar_env(t, 0.15, 0.15, dur)
    if tail_fade > 0.0:
        tf = np.clip((dur - t) / tail_fade, 0.0, 1.0)
        tf = 0.5 - 0.5 * np.cos(math.pi * tf)
        env *= tf
    seg *= env * level
    return seg


def _make_wind(sr, dur, level, rng):
    n = int(max(1, round(dur * sr)))
    t = np.arange(n, dtype=np.float64) / sr
    noise = _band_noise(n, sr, rng, 70.0, 850.0)
    p = rng.uniform(0.0, 2.0 * math.pi)
    gust = 0.5 + 0.5 * np.sin(2.0 * math.pi * 0.23 * t + p)
    mod = 0.35 + 0.65 * gust
    env = _ar_env(t, 0.25, 0.30, dur)
    return noise * mod * env * level


def _make_cicada(sr, dur, amp, rng):
    n = int(max(1, round(dur * sr)))
    t = np.arange(n, dtype=np.float64) / sr
    ph0 = rng.uniform(0.0, 2.0 * math.pi)
    phase = 2.0 * math.pi * 4200.0 * t
    phase += 0.5 * np.sin(2.0 * math.pi * 17.0 * t + ph0)
    phase += 0.12 * np.sin(2.0 * math.pi * 0.7 * t + 0.3)
    carrier = np.sin(phase)
    am = 0.55 + 0.45 * np.sin(2.0 * math.pi * 68.0 * t + 0.2)
    env = _ar_env(t, 0.35, 0.45, dur)
    sig = (carrier + 0.22 * np.sin(2.0 * phase + 0.2)) * am * env * amp
    return sig


def _knock(sr, rng, freq, amp):
    dur = 0.16
    n = int(max(1, round(dur * sr)))
    t = np.arange(n, dtype=np.float64) / sr
    env = _ar_env(t, 0.002, 0.060, dur)
    sig = np.sin(2.0 * math.pi * freq * t + 0.2) * np.exp(-22.0 * t)
    sig += 0.35 * np.sin(2.0 * math.pi * 2.1 * freq * t + 0.7) * np.exp(-35.0 * t)
    click = _band_noise(n, sr, rng, 500.0, 2500.0) * np.exp(-t / 0.006) * 0.30
    return (sig + click) * env * amp


def _scrape(sr, rng, amp):
    dur = 0.16
    n = int(max(1, round(dur * sr)))
    t = np.arange(n, dtype=np.float64) / sr
    noise = _band_noise(n, sr, rng, 350.0, 2200.0)
    env = _ar_env(t, 0.010, 0.055, dur)
    mod = 0.60 + 0.40 * np.sin(2.0 * math.pi * 58.0 * t + rng.uniform(0.0, 2.0 * math.pi))
    return noise * env * mod * amp


def _poof(sr, rng, amp):
    dur = 0.20
    n = int(max(1, round(dur * sr)))
    t = np.arange(n, dtype=np.float64) / sr
    noise = _band_noise(n, sr, rng, 70.0, 1600.0)
    env = _ar_env(t, 0.003, 0.080, dur)
    thump = 0.35 * np.sin(2.0 * math.pi * 85.0 * t) * np.exp(-t / 0.022)
    sig = (noise + thump) * env * amp
    return sig


def _pop(sr, rng, freq, amp):
    dur = 0.13
    n = int(max(1, round(dur * sr)))
    t = np.arange(n, dtype=np.float64) / sr
    phase = 2.0 * math.pi * (freq * 1.18 * t - 0.5 * (freq * 0.36 / dur) * t * t)
    env = _ar_env(t, 0.002, 0.045, dur) * np.exp(-t / 0.035)
    sig = np.sin(phase) + 0.20 * np.sin(2.0 * phase + 0.3)
    click = _band_noise(n, sr, rng, 700.0, 3000.0) * np.exp(-t / 0.004) * 0.25
    return (sig + click) * env * amp


def _add_sparkle(buf, sr, start, rng):
    dur = 0.55
    n = int(max(1, round(dur * sr)))
    t = np.arange(n, dtype=np.float64) / sr
    f0 = 1200.0
    f1 = 5200.0
    k = math.log(f1 / f0)
    phase = (2.0 * math.pi * f0 * dur / k) * (np.exp(k * t / dur) - 1.0)
    env = _ar_env(t, 0.03, 0.25, dur)
    sig = (0.55 * np.sin(phase) + 0.18 * np.sin(2.0 * phase + 0.4)) * env * 0.022
    _add(buf, sr, start, sig, 1.0)

    for i in range(8):
        f = 1600.0 * (3.0 ** (i / 7.0))
        tp = start + 0.045 * i
        d = 0.16
        nn = int(max(1, round(d * sr)))
        tt = np.arange(nn, dtype=np.float64) / sr
        pp = np.sin(2.0 * math.pi * f * tt + 0.2)
        pp += 0.25 * np.sin(2.0 * math.pi * 1.5 * f * tt)
        pp *= _ar_env(tt, 0.002, 0.09, d) * np.exp(-tt / 0.06) * 0.030
        _add(buf, sr, tp, pp, 1.0)


def _shape_music(x, sr, target_rms, target_peak):
    peak = float(np.max(np.abs(x)))
    if peak < 1e-12:
        return x
    y = x / peak
    n = len(y)
    w = max(1, int(round(0.40 * sr)))

    sq = y * y
    c = np.cumsum(np.concatenate((np.zeros(1, dtype=np.float64), sq)))
    idx = np.arange(n, dtype=np.int64)
    i0 = np.clip(idx - w // 2, 0, n)
    i1 = np.clip(idx - w // 2 + w, 0, n)
    env = np.sqrt(np.maximum(c[i1] - c[i0], 0.0) / np.maximum(i1 - i0, 1))

    c = np.cumsum(np.concatenate((np.zeros(1, dtype=np.float64), env)))
    env = (c[i1] - c[i0]) / np.maximum(i1 - i0, 1)

    gain = target_rms / np.maximum(env, 1e-6)
    gain = np.clip(gain, 0.6, 1.8)
    z = y * gain

    rms_z = math.sqrt(float(np.mean(z * z)))
    if rms_z > 1e-12:
        z *= target_rms / rms_z
        pz = float(np.max(np.abs(z)))
        if pz > target_peak:
            z *= target_peak / pz
    return z


def render_score(sr, seconds):
    sr = int(sr)
    n = int(round(float(seconds) * sr))
    music = np.zeros(n, dtype=np.float64)
    sfx = np.zeros(n, dtype=np.float64)
    rng = np.random.default_rng(20240517)

    # ------------------------------------------------------------------
    # MUSIC
    # ------------------------------------------------------------------

    # 0.0 - 3.2: opening, D major motif, light and bouncy
    for t0, m, a in (
        (0.000, 38, 0.20),
        (0.652, 33, 0.17),
        (1.304, 38, 0.18),
        (1.957, 33, 0.16),
        (2.609, 38, 0.18),
    ):
        _add(music, sr, t0, _bass_pluck(_midi(m), 0.55, a, sr))

    for t0, m, d, a in (
        (0.00, 62, 0.38, 0.38),
        (0.33, 66, 0.34, 0.34),
        (0.66, 69, 0.30, 0.30),
        (2.72, 66, 0.30, 0.33),
        (2.90, 64, 0.26, 0.30),
        (3.04, 62, 0.18, 0.32),
    ):
        _add(music, sr, t0, _pluck(_midi(m), d, a, sr, bright=1.25, decay=4.8))

    # 3.2 - 6.1: same motif in B minor, slower, solo music box
    for t0, m, d, a in (
        (3.250, 59, 0.85, 0.32),
        (3.800, 62, 0.75, 0.30),
        (4.850, 66, 0.75, 0.32),
        (5.150, 62, 0.55, 0.27),
        (5.450, 61, 0.45, 0.25),
        (5.750, 59, 0.55, 0.27),
    ):
        _add(music, sr, t0, _pluck(_midi(m), d, a, sr, bright=0.90, decay=3.2))

    # 6.1 - 10.1: sparse comic low plucks
    _add(music, sr, 8.40, _bass_pluck(_midi(38), 0.55, 0.30, sr))
    _add(music, sr, 8.90, _bass_pluck(_midi(33), 0.55, 0.28, sr))

    # 10.1 - 13.5: drought, long low note and wilting downward glide
    _add(music, sr, 10.20, _low_note(_midi(38), 2.60, 0.038, sr))
    _add(music, sr, 11.55, _glide(_midi(64), _midi(50), 1.25, 0.030, sr))

    # 13.5 - 17.0: garden reveal, warm bloom and harp-like upward run
    _add(music, sr, 13.50, _pad((38, 45, 50), 1.00, 0.12, sr, attack=0.30, release=0.30))
    _add(music, sr, 14.10, _pad((38, 45, 50, 54, 57, 62), 2.80, 0.22, sr, attack=0.20, release=0.60))
    _add(music, sr, 14.10, _bass_pluck(_midi(38), 0.60, 0.16, sr))
    harp_notes = (50, 57, 62, 66, 69, 74)
    for i, m in enumerate(harp_notes):
        _add(music, sr, 14.10 + 0.035 * i, _pluck(_midi(m), 0.65, 0.22, sr, bright=1.30, decay=3.8))
    for t0, m, a in (
        (15.25, 62, 0.22),
        (15.55, 66, 0.22),
        (15.85, 69, 0.22),
        (16.15, 66, 0.20),
        (16.45, 64, 0.18),
        (16.75, 62, 0.20),
    ):
        _add(music, sr, t0, _pluck(_midi(m), 0.75, a, sr, bright=1.00, decay=3.6))

    # 17.0 - 20.4: hold breath, soft pad only
    _add(music, sr, 17.00, _pad((38, 45, 50, 52, 57, 62), 3.40, 0.18, sr, attack=0.60, release=0.70))

    # 20.4 - 23.2: hesitant clarinet motif
    _add(music, sr, 20.40, _pad((38, 45, 50, 54), 2.80, 0.060, sr, attack=0.40, release=0.50))
    for t0, m, d, a in (
        (20.50, 62, 0.34, 0.090),
        (20.95, 66, 0.32, 0.085),
        (21.45, 69, 0.42, 0.090),
        (22.25, 66, 0.30, 0.083),
        (22.56, 64, 0.28, 0.078),
        (22.86, 62, 0.34, 0.083),
    ):
        _add(music, sr, t0, _clarinet(_midi(m), d, a, sr))

    # 23.2 - 29.6: full motif, warm, all instruments
    _add(music, sr, 23.20, _bass_pluck(_midi(38), 0.55, 0.22, sr))
    for t0, m, d, a in (
        (23.20, 62, 0.36, 0.38),
        (23.55, 66, 0.34, 0.34),
        (23.85, 69, 0.30, 0.32),
    ):
        _add(music, sr, t0, _pluck(_midi(m), d, a, sr, bright=1.25, decay=4.8))

    _add(music, sr, 23.20, _pad((38, 45, 50, 54, 57, 62), 4.35, 0.20, sr, attack=0.30, release=0.45))

    # Low-register full motif during narration (24.0 - 26.1)
    for t0, m in (
        (24.15, 50),
        (24.50, 54),
        (24.85, 57),
        (25.20, 54),
        (25.55, 52),
        (25.90, 50),
    ):
        _add(music, sr, t0, _pluck(_midi(m), 0.55, 0.22, sr, bright=0.35, decay=4.2))

    _add(music, sr, 24.20, _bass_pluck(_midi(38), 0.55, 0.18, sr))
    _add(music, sr, 25.20, _bass_pluck(_midi(33), 0.55, 0.16, sr))

    # High full motif after narration, all instruments
    high_times = (26.15, 26.40, 26.65, 26.90, 27.15, 27.40)
    high_midis = (62, 66, 69, 66, 64, 62)
    for t0, m in zip(high_times, high_midis):
        _add(music, sr, t0, _clarinet(_midi(m), 0.27, 0.30, sr))
        _add(music, sr, t0, _pluck(_midi(m), 0.42, 0.30, sr, bright=1.20, decay=4.5))

    for t0, m, a in (
        (26.15, 38, 0.24),
        (26.65, 33, 0.20),
        (27.15, 38, 0.24),
    ):
        _add(music, sr, t0, _bass_pluck(_midi(m), 0.55, a, sr))

    # Final chord at 27.6, ringing out to silence
    _add(music, sr, 27.60, _pad((38, 45, 50, 54, 57, 62, 66, 69), 1.95, 0.30, sr, attack=0.12, release=1.30))
    _add(music, sr, 27.60, _bass_pluck(_midi(38), 1.50, 0.28, sr))
    for m, a in ((62, 0.30), (66, 0.26), (69, 0.24), (74, 0.20)):
        _add(music, sr, 27.60, _pluck(_midi(m), 1.45, a, sr, bright=1.00, decay=2.8))
    _add(music, sr, 27.60, _clarinet(_midi(69), 1.30, 0.22, sr))

    # ------------------------------------------------------------------
    # SFX
    # ------------------------------------------------------------------

    # Two birds, 0.2 - 1.4
    bird_specs = (
        (0.22, 2600.0, 3400.0, 0.085, 0.100),
        (0.38, 3400.0, 2800.0, 0.075, 0.090),
        (0.52, 2800.0, 3600.0, 0.090, 0.100),
        (0.96, 2200.0, 2900.0, 0.080, 0.085),
        (1.10, 2900.0, 2300.0, 0.080, 0.080),
        (1.24, 2400.0, 3100.0, 0.080, 0.085),
        (1.31, 3100.0, 2500.0, 0.070, 0.070),
    )
    for t0, f0, f1, d, a in bird_specs:
        _add(sfx, sr, t0, _chirp(f0, f1, d, a, sr))

    # Rain segments
    _add(sfx, sr, 3.20, _make_rain(sr, 6.10 - 3.20, 0.050, rng, droplet_rate=5.0), 1.0)
    _add(sfx, sr, 6.10, _make_rain(sr, 10.10 - 6.10, 0.032, rng, droplet_rate=2.0), 1.0)
    _add(sfx, sr, 13.50, _make_rain(sr, 17.00 - 13.50, 0.024, rng, droplet_rate=3.5), 1.0)
    _add(sfx, sr, 20.40, _make_rain(sr, 23.20 - 20.40, 0.010, rng, droplet_rate=2.0), 1.0)
    _add(sfx, sr, 23.20, _make_rain(sr, 29.60 - 23.20, 0.018, rng, droplet_rate=4.0, tail_fade=1.2), 1.0)

    # Bench scrapes at 8.4 and 8.9
    _add(sfx, sr, 8.40, _scrape(sr, rng, 0.12), 1.0)
    _add(sfx, sr, 8.90, _scrape(sr, rng, 0.12), 1.0)

    # Hot dry wind, one cicada, tiny dry poof
    _add(sfx, sr, 10.15, _make_wind(sr, 3.20, 0.025, rng), 1.0)
    _add(sfx, sr, 11.00, _make_cicada(sr, 2.00, 0.012, rng), 1.0)
    _add(sfx, sr, 12.60, _poof(sr, rng, 0.045), 1.0)

    # Three soft wooden gate knocks
    for k, t0 in enumerate((17.30, 17.50, 17.70)):
        _add(sfx, sr, t0, _knock(sr, rng, 190.0 - 5.0 * k, 0.14), 1.0)

    # Small sparkling rise at 22.0
    _add_sparkle(sfx, sr, 22.00, rng)

    # Six flower pops, rising pitch
    pop_freqs = (440.0, 493.88, 587.33, 659.25, 739.99, 880.0)
    for i, f in enumerate(pop_freqs):
        _add(sfx, sr, 26.30 + 0.20 * i, _pop(sr, rng, f, 0.11), 1.0)

    # ------------------------------------------------------------------
    # MASTER
    # ------------------------------------------------------------------
    music = _shape_music(music, sr, target_rms=0.105, target_peak=0.80)
    mix = music + sfx

    # Guarantee a clean silent tail at the end.
    tail = min(n, int(round(0.25 * sr)))
    if tail > 1:
        f = 0.5 + 0.5 * np.cos(np.linspace(0.0, math.pi, tail))
        mix[-tail:] *= f

    mix = np.nan_to_num(mix, nan=0.0, posinf=0.0, neginf=0.0)
    peak = float(np.max(np.abs(mix))) if n > 0 else 0.0
    if peak > 0.85:
        mix = 0.85 * np.tanh(mix / 0.85)
        peak = float(np.max(np.abs(mix))) if n > 0 else 0.0
    if peak > 1e-9:
        mix *= 0.85 / peak

    mix = np.clip(mix, -1.0, 1.0)
    return mix.astype(np.float32)