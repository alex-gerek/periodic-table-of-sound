"""Synthetic generators of step 2026-11-30-ladder-004 (all 30 s at 22050 Hz).

Development (selection only):
  bars_noacc(seed)   seeds 7600-7799: 2, 3 or 4 beats a bar, equal loudness, beat 1 a low note,
                     the others a mid chord; 50-160 BPM; jitter 0-4%; noise floor 20-40 dB down.
                     The target is the bar (what G is meant to find); the beat is reported too.
  sparse_claps(seed) seeds 7800-7899: one clap per beat, 40-80 BPM, jitter 1-4%, a room-noise floor
  sung_tones(seed)   seeds 7900-7999: harmonic tones, 60-120 ms attacks, legato, vibrato 5-6 Hz,
                     a new pitch on each beat, 45-120 BPM, jitter 0-4%
Held-out negatives (check F, seeds 4200-4319, run once after the freeze):
  free_rhythm(seed)  even seeds sung tones, odd seeds claps, with exponential intervals of the same
                     mean as a beat of 45-120 (tones) or 40-80 BPM (claps)
Each returns (x, sr, target_s, desc).
"""
import numpy as np

SR = 22050
DUR = 30.0


def _times(rng, beat, jitter, random_timing=False):
    t, out = 0.3, []
    while t < DUR - 0.1:
        a = t + (rng.normal(0, jitter * beat) if jitter else 0.0)
        if 0 <= a < DUR - 0.05:
            out.append(a)
        t += rng.exponential(beat) if random_timing else beat
    return np.array(out)


def _tone(f0, n, sr, partials=6, decay=None, vib=None, rng=None):
    t = np.arange(n) / sr
    ph_mod = 0.0
    if vib is not None:
        rate, cents = vib
        ph = rng.uniform(0, 2 * np.pi)
        inst = f0 * 2 ** (cents / 1200 * np.sin(2 * np.pi * rate * t + ph))
        phase = 2 * np.pi * np.cumsum(inst) / sr
    else:
        phase = 2 * np.pi * f0 * t
    y = sum(np.sin(h * phase) / h for h in range(1, partials + 1) if h * f0 < sr / 2 - 500)
    if decay is not None:
        y = y * np.exp(-t / decay)
    return y


def _noise_floor(rng, x, snr_db):
    rms = np.sqrt(np.mean(x ** 2)) + 1e-12
    nz = rng.standard_normal(len(x))
    nz = np.convolve(nz, np.ones(8) / 8, mode="same")          # a duller, room-like floor
    nz *= rms * 10 ** (-snr_db / 20) / (np.sqrt(np.mean(nz ** 2)) + 1e-12)
    return x + nz


def bars_noacc(seed):
    rng = np.random.default_rng(seed)
    per_bar = int(rng.choice([2, 3, 4]))
    bpm = float(np.exp(rng.uniform(np.log(50), np.log(160))))
    jitter = float(rng.uniform(0, 0.04))
    snr = float(rng.uniform(20, 40))
    beat = 60 / bpm
    n = int(DUR * SR)
    x = np.zeros(n)
    f_low = float(rng.uniform(55, 110))
    f_chord = float(rng.uniform(220, 330)) * np.array([1.0, 1.26, 1.5])
    m = int(0.6 * beat * SR)
    low = _tone(f_low, m, SR, decay=0.25 * beat)
    chord = sum(_tone(f, m, SR, decay=0.2 * beat) for f in f_chord)
    low /= np.sqrt(np.mean(low ** 2))
    chord /= np.sqrt(np.mean(chord ** 2))
    att = np.minimum(1.0, np.arange(m) / (0.005 * SR))
    for i, t in enumerate(_times(rng, beat, jitter)):
        a = int(t * SR)
        seg = (low if i % per_bar == 0 else chord) * att
        seg = seg[: n - a]
        x[a:a + len(seg)] += seg
    x = _noise_floor(rng, x, snr)
    return x, SR, per_bar * beat, {"bpm": bpm, "per_bar": per_bar, "beat_s": beat, "jitter": jitter, "snr": snr}


def _clap(rng):
    m = int(0.06 * SR)
    b = rng.standard_normal(m)
    b = np.convolve(b, np.array([1, 0, -1]), mode="same")      # remove the lowest part
    return b * np.exp(-np.arange(m) / (0.012 * SR))


def sparse_claps(seed, random_timing=False):
    rng = np.random.default_rng(seed)
    bpm = float(np.exp(rng.uniform(np.log(40), np.log(80))))
    jitter = float(rng.uniform(0.01, 0.04))
    snr = float(rng.uniform(15, 35))
    beat = 60 / bpm
    n = int(DUR * SR)
    x = np.zeros(n)
    for t in _times(rng, beat, jitter, random_timing):
        a = int(t * SR)
        c = _clap(rng) * 10 ** (rng.uniform(-3, 3) / 20)
        c = c[: n - a]
        x[a:a + len(c)] += c
    # the floor is set against the claps' own level, not the mostly silent track
    lvl = np.sqrt(np.mean(_clap(rng) ** 2))
    nz = np.convolve(rng.standard_normal(n), np.ones(8) / 8, mode="same")
    x += nz * lvl * 10 ** (-snr / 20) / np.sqrt(np.mean(nz ** 2))
    return x, SR, beat, {"bpm": bpm, "jitter": jitter, "snr": snr, "random_timing": random_timing}


SCALE = np.array([0, 2, 3, 5, 7, 8, 10, 12])


def sung_tones(seed, random_timing=False):
    rng = np.random.default_rng(seed)
    bpm = float(np.exp(rng.uniform(np.log(45), np.log(120))))
    jitter = float(rng.uniform(0, 0.04))
    att = float(rng.uniform(0.06, 0.12))
    base = float(rng.uniform(150, 300))
    beat = 60 / bpm
    n = int(DUR * SR)
    x = np.zeros(n)
    times = _times(rng, beat, jitter, random_timing)
    prev = -1
    for i, t in enumerate(times):
        nxt = times[i + 1] if i + 1 < len(times) else DUR
        a = int(t * SR)
        m = min(n - a, int((nxt - t + 0.03) * SR))
        if m <= 0:
            continue
        step = prev
        while step == prev:
            step = int(rng.integers(len(SCALE)))
        prev = step
        f0 = base * 2 ** (SCALE[step] / 12)
        y = _tone(f0, m, SR, partials=8, vib=(float(rng.uniform(5, 6)), 30.0), rng=rng)
        k = np.arange(m) / SR
        env = np.minimum(1.0, 0.5 - 0.5 * np.cos(np.pi * np.minimum(k / att, 1.0)))
        env *= np.minimum(1.0, (m / SR - k) / 0.03)                # 30 ms release into the next note
        x[a:a + m] += y * env
    x = _noise_floor(rng, x, 40.0)
    return x, SR, beat, {"bpm": bpm, "jitter": jitter, "attack": att, "random_timing": random_timing}


def free_rhythm(seed):
    """Check F (held-out): no steady beat, the sounds of the positives."""
    if seed % 2 == 0:
        x, sr, _, d = sung_tones(seed, random_timing=True)
        d["family"] = "sung tones, random timing"
    else:
        x, sr, _, d = sparse_claps(seed, random_timing=True)
        d["family"] = "claps, random timing"
    return x, sr, d
