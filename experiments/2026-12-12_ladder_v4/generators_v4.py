"""Between-frames pulses for step 2026-12-12-ladder-005 (development 4600-4799, held-out B2 5600-5799).

A click train (even seed) or a groove (odd seed), with the instruments of step level-001's synth.py,
whose beat is a whole, a half or a random fraction of an onset-envelope frame past a whole number
of frames (kind = seed // 2 % 3: whole, half, random), 40 to 200 BPM (log-uniform), accent every
1, 2 or 3 beats, jitter 0 to 2% of the beat, SNR 10 to 40 dB. 30 s at 22 050 Hz.
The free-rhythm negatives are ladder-004's generators.free_rhythm (dev 4200-4319 and 4400-4519,
held-out F2 5200-5319).
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
for p in (os.path.dirname(EXP), os.path.join(EXP, "2026-12-12_reference_level")):
    if p not in sys.path:
        sys.path.insert(0, p)
import synth as S      # noqa: E402  (level-001)

SR = S.SR
KINDS = ("whole", "half", "random")


def frame_step(sr=SR, hop_s=0.005):
    """Samples per onset-envelope frame: round(hop_s x sr) (110 at 22 050 Hz)."""
    return int(round(hop_s * sr))


def between_frames(seed):
    """(x, sr, beat_s, params)."""
    rng = np.random.default_rng(seed)
    kind = KINDS[(seed // 2) % 3]
    step = frame_step()
    bpm0 = float(np.exp(rng.uniform(np.log(40.0), np.log(200.0))))
    n = int(np.floor(60.0 / bpm0 * SR / step))
    frac = {"whole": 0.0, "half": 0.5}.get(kind)
    if frac is None:
        frac = float(rng.uniform(0.0, 1.0))
    beat = (n + frac) * step / SR
    pr = {"seed": seed, "instrument": "click" if seed % 2 == 0 else "groove", "frame_kind": kind,
          "frames": n + frac, "bpm": 60.0 / beat, "accent": int(rng.integers(1, 4)),
          "jitter": float(rng.uniform(0.0, 0.02)), "snr_db": float(rng.uniform(10, 40)),
          "pattern": str(rng.choice(S.Bn.PATTERNS)), "inst_seed": int(rng.integers(1 << 30))}
    sig_rng = np.random.default_rng([seed, 1])
    inst_rng = np.random.default_rng(pr["inst_seed"])
    if pr["instrument"] == "click":
        x = S.clicks(pr["bpm"], pr["accent"], pr["jitter"], pr["snr_db"], sig_rng, inst_rng)
    else:
        x = S.groove(pr["bpm"], pr["accent"], pr["jitter"], pr["snr_db"], pr["pattern"], sig_rng, inst_rng)
    return x, SR, beat, pr
