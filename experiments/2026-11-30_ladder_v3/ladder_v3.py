"""Ladder v3: v1 first, plus extensions (journal step 2026-11-30-ladder-004, issue #41).

v3 runs the frozen ladder (pts/ladder.py) unchanged and only adds levels. At every step v1's rule is
tried first; an extension is consulted only where v1's rule adds nothing at that step.

  G  grouping by pattern: a permutation test of the timbre of every k-th event (16 log bands)
  H  a stability rule for slow and jittered beats: the envelope smoothed by sm x lag, halves >= z_half
  S  a sparse-pulse path, only where the ladder is still empty: the seed in a train of detected events
  V  soft-onset envelopes for the seed, only where the ladder is still empty: fine spectral flux,
     then harmonic change

    from ladder_v3 import ladder
    levels = ladder(x, sr, g=0.01, h=(0.02, 3.0), s=True, v=True)
    levels = ladder(x, sr)                  # all extensions off: exactly v1
Each level has "ext": None for v1's rule, else the extension that added it.
"""
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from pts import ladder as L1          # noqa: E402
from pts import periodicity as P      # noqa: E402

# Frozen by the selection rule of ladder-004 (filled in at the freeze; None = extension off).
FROZEN = {"g": None, "h": (0.02, 2.5), "s": False, "v": True}   # frozen 2026-11-30 by the selection rule (runs 20261130T071357Z-dev, -T083638Z-combo, -T085420Z-combo2)

K_G = 199                 # permutations for G
MIN_CYCLES_G = 6          # whole cycles of k events needed for G
G_BANDS = (16, 50.0, 8000.0)
S_MAD = 8.0               # event threshold: median + S_MAD x MAD of the onset envelope
S_MIN_EVENTS = 12
S_GAP = 0.1               # events at least this far apart (s)
S_SMOOTH = 0.010          # Gaussian sd of each event in the train (s)
V_FMIN, V_FMAX = 80.0, 5000.0


# ---------------------------------------------------------------- helpers

def smooth(e, sd):
    """Gaussian smoothing with sd in samples (none below half a sample)."""
    if sd < 0.5:
        return e
    h = int(np.ceil(3 * sd))
    k = np.exp(-0.5 * (np.arange(-h, h + 1) / sd) ** 2)
    return np.convolve(e, k / k.sum(), mode="same")


def confirm_v1(e, fs, tau):
    return L1._confirm(e, fs, tau).confirmed


def confirm_h(e, fs, tau, h):
    """H: the v1 tests on the envelope smoothed by sm x lag, with the halves threshold z_half."""
    sm, z_half = h
    es = smooth(e, sm * tau * fs)
    c = P.confirm_period(es, fs, P.Periodicity(tau, 0.0), min(L1.SEED_LO, 0.5 * tau), P.autocorr, z_min=0.0, min_reps=0.0)
    ev = c.evidence
    if "significance" not in ev:
        return False
    return bool(ev["repetitions"] >= P.MIN_REPS and ev["significance"] >= P.Z_MIN and ev["return"] >= P.Z_MIN
                and min(ev["significance_halves"]) >= z_half)


def confirm_any(e, fs, tau, h):
    """(confirmed, ext): v1's rule first, then H."""
    if confirm_v1(e, fs, tau):
        return True, None
    if h is not None and confirm_h(e, fs, tau, h):
        return True, "H"
    return False, None


# ---------------------------------------------------------------- S: event train

def event_train(env, fs):
    """Unit impulses at the clear peaks of an onset envelope, smoothed; None if too few events."""
    med = np.median(env)
    mad = np.median(np.abs(env - med))
    thr = med + S_MAD * mad
    pk = np.flatnonzero((env[1:-1] > env[:-2]) & (env[1:-1] >= env[2:]) & (env[1:-1] > thr)) + 1
    if len(pk) == 0:
        return None
    gap = int(round(S_GAP * fs))
    taken = []
    occupied = np.zeros(len(env), bool)
    for i in pk[np.argsort(-env[pk])]:
        if not occupied[max(0, i - gap):i + gap + 1].any():
            taken.append(i)
            occupied[i] = True
    if len(taken) < S_MIN_EVENTS:
        return None
    t = np.zeros(len(env))
    t[np.array(taken)] = 1.0
    return smooth(t, S_SMOOTH * fs)


# ---------------------------------------------------------------- V: soft-onset envelopes

def flux_envelope(x, sr, hop_s=0.005, size=2048):
    """Fine spectral flux: rise of log-compressed magnitude over a frequency-max-filtered previous frame."""
    Pw, fs = P.stft_power(x, sr, size, hop_s)
    M = np.sqrt(Pw)
    f = np.fft.rfftfreq(size, 1 / sr)
    band = (f >= V_FMIN) & (f <= V_FMAX)
    C = np.log1p(100.0 * M[:, band] / (M.max() + 1e-12))
    prev = np.maximum(np.maximum(C[:-1], np.roll(C[:-1], 1, axis=1)), np.roll(C[:-1], -1, axis=1))
    rise = np.maximum(C[1:] - prev, 0.0).sum(axis=1)
    return np.concatenate([[0.0], rise]), fs


# ---------------------------------------------------------------- G: grouping by pattern

def band_frames(x, sr):
    Pw, fs = P.stft_power(x, sr, 1024, 0.005)
    n, lo, hi = G_BANDS
    return P.log_bands(Pw, sr, 1024, n, lo, hi), fs


TRACK_TOL = 0.15          # each event is looked for within +-15% of a lag after the previous one


def _grid(env, fs, tau):
    """Frame index of each event of a level, tracked: the first from the fold of the envelope (as in
    strengths), each next at the envelope maximum within +-TRACK_TOL of a lag after the previous one,
    so that a live tempo that drifts does not mix the classes (a fixed grid did, dev track_01)."""
    lag = tau * fs
    m = int((len(env) - 1) // lag)
    if m < 2:
        return None
    grid = np.arange(m) * lag
    fold = [np.mean(env[np.round(grid + ph).astype(int).clip(0, len(env) - 1)]) for ph in range(max(1, int(lag)))]
    pos = [int(np.argmax(fold))]
    w = max(1, int(TRACK_TOL * lag))
    while True:
        c = int(round(pos[-1] + lag))
        if c + w >= len(env):
            break
        pos.append(c - w + int(np.argmax(env[c - w:c + w + 1])))
    return np.array(pos)


def _pseudo_f(V, cls, k):
    n = len(V)
    tot = float((V ** 2).sum())
    between = 0.0
    for c in range(k):
        g = V[cls == c]
        between += len(g) * float((g.mean(axis=0) ** 2).sum())
    within = tot - between
    if within <= 0:
        return np.inf
    return (between / (k - 1)) / (within / (n - k))


def pattern_test(Bf, bfs, env, efs, tau, k, rng):
    """p of "every k-th event of level tau has its own timbre" (permutation), and the standardised F.
    Returns (p, zF) or None when there are too few cycles."""
    centres = _grid(env, efs, tau)
    if centres is None:
        return None
    m = len(centres) // k * k
    if m // k < MIN_CYCLES_G:
        return None
    centres = centres[:m]
    w = max(1, int(0.5 * tau * bfs))
    rows = []
    for c in centres:
        a = int(round(c / efs * bfs))
        seg = Bf[a:a + w]
        if len(seg) == 0:
            return None
        rows.append(seg.mean(axis=0))
    V = np.array(rows)
    sd = V.std(axis=0)
    keep = sd > 1e-9
    if not keep.any():
        return None
    V = (V[:, keep] - V[:, keep].mean(axis=0)) / sd[keep]
    cls = np.arange(m) % k
    f_obs = _pseudo_f(V, cls, k)
    null = np.array([_pseudo_f(V[rng.permutation(m)], cls, k) for _ in range(K_G)])
    p = (1 + np.sum(null >= f_obs)) / (K_G + 1)
    z = (f_obs - null.mean()) / (null.std() + 1e-12)
    return float(p), float(z)


# ---------------------------------------------------------------- the ladder

def _seed(env, fs, h):
    """(tau, confirmed, ext, evidence) of the seed in one envelope: v1's rule, then H."""
    seed = P.envelope_periodicity(env, fs, L1.SEED_LO, L1.SEED_HI)
    if seed.confirmed:
        return seed.tau, True, None, seed.evidence.get("significance", 0.0)
    if seed.tau is not None and h is not None and confirm_h(env, fs, seed.tau, h):
        return seed.tau, True, "H", seed.evidence.get("significance", 0.0)
    return seed.tau, False, None, 0.0


def ladder(x, sr, g=None, h=None, s=False, v=False, z_acc=None, seed_rng=20261130):
    """The ladder of x with the chosen extensions. All off = pts.ladder.ladder (v1)."""
    z_acc = L1.Z_ACC if z_acc is None else z_acc
    x = P.mono(np.asarray(x, dtype=np.float64))
    env, fs = P.onset_envelope(x, sr)
    tau, ok, ext, z = _seed(env, fs, h)
    base, bfs, base_name = env, fs, "onset"
    if not ok and s:
        et = event_train(env, fs)
        if et is not None:
            tau, ok, ext0, z = _seed(et, fs, h)
            if ok:
                base, base_name, ext = et, "events", "S" + ("+H" if ext0 else "")
    if not ok and v:
        for name, make in (("flux", lambda: flux_envelope(x, sr)), ("harm", lambda: P.harmonic_change(x, sr))):
            e2, fs2 = make()
            tau, ok, ext0, z = _seed(e2, fs2, h)
            if ok:
                base, bfs, base_name, ext = e2, fs2, name, "V-" + name + ("+H" if ext0 else "")
                break
    if not ok:
        return []
    levels = [{"tau": tau, "step": None, "z": z, "role": "seed", "ext": ext, "env": base_name}]

    # down: divisions by 2 or 3, in the base or the high band; v1's rule first, then H
    hi, hfs = L1.high_envelope(x, sr)
    tracks = [(base, bfs, P.autocorr(base, int(L1.SEED_HI * 1.05 * bfs) + 2)),
              (hi, hfs, P.autocorr(hi, int(L1.SEED_HI * 1.05 * hfs) + 2))]
    l = tau
    while True:
        best = None
        for use_h in ((False, True) if h is not None else (False,)):
            for k in (2, 3):
                if l / k < L1.LEVEL_MIN:
                    continue
                for e, efs, re in tracks:
                    pos, val = L1._at(re, l / k * efs)
                    _, top = L1._at(re, l * efs)
                    if pos is None or top is None or top <= 0 or val < L1.DIV_SHARE * top:
                        continue
                    if not use_h:
                        c = L1._confirm(e, efs, pos / efs)
                        if c.confirmed and (best is None or c.evidence["significance"] > best[2]):
                            best = (k, pos / efs, c.evidence["significance"], None)
                    elif confirm_h(e, efs, pos / efs, h):
                        zz = L1._confirm(e, efs, pos / efs).evidence.get("significance", 0.0)
                        if best is None or zz > best[2]:
                            best = (k, pos / efs, zz, "H")
            if best is not None:
                break
        if best is None:
            break
        k, l, zz, e_ext = best
        levels.insert(0, {"tau": l, "step": k, "z": zz, "role": "division", "ext": e_ext})

    # up: groupings by 2 or 3; accent with v1's confirmation, then accent with H, then G
    feats = L1.band_envelopes(x, sr)
    Bf = bfs_g = None
    rng = np.random.default_rng(seed_rng)
    l = tau
    while True:
        best = None
        accents = {k: L1.accent_t(feats, fs, l, k) for k in (2, 3) if k * l <= L1.LEVEL_MAX}
        for k, za in accents.items():
            if za >= z_acc and L1._confirm(base, bfs, k * l).confirmed and (best is None or za > best[2]):
                best = (k, k * l, za, None)
        if best is None and h is not None:
            for k, za in accents.items():
                if za >= z_acc and confirm_h(base, bfs, k * l, h) and (best is None or za > best[2]):
                    best = (k, k * l, za, "H")
        if best is None and g is not None:
            if Bf is None:
                Bf, bfs_g = band_frames(x, sr)
            cands = []
            for k in accents:
                pt = pattern_test(Bf, bfs_g, env, fs, l, k, rng)
                if pt is None or pt[0] > g:
                    continue
                okk, e2 = confirm_any(base, bfs, k * l, h)
                if okk:
                    cands.append((pt[0], -pt[1], k, "G" + ("+H" if e2 else "")))
            if cands:
                p_, mz, k, e_ext = min(cands)
                best = (k, k * l, -mz, e_ext)
        if best is None:
            break
        k, l, zz, e_ext = best
        levels.append({"tau": l, "step": k, "z": zz, "role": "grouping", "ext": e_ext})
    return levels


def frozen(x, sr):
    """v3 with the frozen settings."""
    return ladder(x, sr, **FROZEN)
