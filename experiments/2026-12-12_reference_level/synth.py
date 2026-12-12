"""Synthetic signals for step 2026-12-12-level-001: the D4 tempo sweeps and the C0 check signals.

D4: 20 families (seed base + f), each rendered at 20 tempi log-spaced from 40 to 240 BPM.
Even f: a click train (the ladder-002 dev click generator, with the tempo fixed and no drift);
odd f: a groove with the instruments of experiments/2026-11-12_beat_level/bench.py.
Accent every 2nd beat for f // 2 even, every 3rd beat otherwise; jitter (f // 4) % 5 percent
of the beat (0 to 4%). Fixed parameters come from the family seed, the per-tempo randomness
(jitter, noise) from the pair (family seed, tempo index).
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-12_beat_level"))
import bench as Bn   # noqa: E402

SR = 22050
DUR = 30.0
N_FAM, N_TEMPI = 20, 20
TEMPI = [40.0 * (240.0 / 40.0) ** (j / (N_TEMPI - 1)) for j in range(N_TEMPI)]


def family_params(base, f):
    rng = np.random.default_rng(base + f)
    return {"family": f, "seed": base + f, "kind": "click" if f % 2 == 0 else "groove",
            "accent": 2 if (f // 2) % 2 == 0 else 3, "jitter": ((f // 4) % 5) / 100.0,
            "snr_db": float(rng.uniform(10, 40)), "pattern": str(rng.choice(Bn.PATTERNS)),
            "inst_seed": int(rng.integers(1 << 30))}


def clicks(bpm, accent, jitter, snr_db, rng, inst_rng):
    n = int(DUR * SR)
    x = np.zeros(n)
    beat = 60.0 / bpm
    m = int(0.03 * SR)
    burst = inst_rng.standard_normal(m) * np.exp(-np.arange(m) / (0.005 * SR))
    t, i = 0.2, 0
    while t < DUR - 0.05:
        a = int(max(0.0, t + rng.normal(0, jitter * beat)) * SR) if jitter else int(t * SR)
        g = 2.0 if i % accent == 0 else 1.0
        if a < n:
            seg = burst[: n - a]
            x[a:a + len(seg)] += g * seg
        t += beat
        i += 1
    rms = np.sqrt(np.mean(x ** 2))
    return x + rng.standard_normal(n) * rms * 10 ** (-snr_db / 20)


def groove(bpm, accent, jitter, snr_db, pattern, rng, inst_rng):
    beat = 60.0 / bpm
    k, s, h = Bn._kick(inst_rng), Bn._snare(inst_rng), Bn._hat(inst_rng)
    old = Bn.SR
    x = np.zeros(int(DUR * SR) + SR)
    j = lambda: rng.normal(0, jitter * beat) if jitter else 0.0
    for i in range(int(DUR / beat)):
        t, pos = i * beat, i % accent
        amp = 1.4 if pos == 0 else 1.0
        if pattern == "four":
            Bn._place(x, t + j(), k, amp)
            if pos % 2 == 1:
                Bn._place(x, t + j(), s, 0.7)
        elif pattern == "backbeat":
            Bn._place(x, t + j(), k if pos % 2 == 0 else s, amp)
        elif pattern == "oompah":
            Bn._place(x, t + j(), k if pos == 0 else s, amp if pos == 0 else 0.6)
        else:
            Bn._place(x, t + j(), k if pos % 2 == 0 else s, amp)
        Bn._place(x, t + j(), h, 0.3)
        Bn._place(x, t + 0.5 * beat + j(), h, 0.24)
    assert Bn.SR == old == SR
    x = x[: int(DUR * SR)]
    p = np.mean(x ** 2) + 1e-12
    return x + rng.standard_normal(len(x)) * np.sqrt(p / 10 ** (snr_db / 10))


def d4_signal(base, f, j):
    """Family f at tempo index j: (signal, sr, beat_s, params)."""
    pr = family_params(base, f)
    bpm = TEMPI[j]
    rng = np.random.default_rng([pr["seed"], j])
    inst_rng = np.random.default_rng(pr["inst_seed"])
    if pr["kind"] == "click":
        x = clicks(bpm, pr["accent"], pr["jitter"], pr["snr_db"], rng, inst_rng)
    else:
        x = groove(bpm, pr["accent"], pr["jitter"], pr["snr_db"], pr["pattern"], rng, inst_rng)
    return x, SR, 60.0 / bpm, dict(pr, bpm=bpm, tempo_index=j)


def pulse(beat_s, accent, dur=30.0, sr=SR, seed=0):
    """C0.6: plain clicks every beat_s, every accent-th one twice as loud, no noise or jitter."""
    rng = np.random.default_rng(seed)
    n = int(dur * sr)
    x = np.zeros(n)
    m = int(0.03 * sr)
    burst = rng.standard_normal(m) * np.exp(-np.arange(m) / (0.005 * sr))
    t, i = 0.2, 0
    while t < dur - 0.05:
        a = int(round(t * sr))
        seg = burst[: n - a]
        x[a:a + len(seg)] += (2.0 if i % accent == 0 else 1.0) * seg
        t += beat_s
        i += 1
    return x + 1e-4 * rng.standard_normal(n)


def half_time(beat_s, snare_between, dur=30.0, sr=SR, seed=0):
    """C0.4: a kick every beat_s; with snare_between, a snare in the middle of each beat."""
    rng = np.random.default_rng(seed)
    k, s = Bn._kick(rng), Bn._snare(rng)
    x = np.zeros(int(dur * sr) + sr)
    for i in range(int(dur / beat_s)):
        Bn._place(x, i * beat_s, k, 1.0)
        if snare_between:
            Bn._place(x, i * beat_s + beat_s / 2, s, 1.0)
    x = x[: int(dur * sr)]
    return x + 1e-4 * rng.standard_normal(len(x))
