"""Reference-level rules on the frozen v1 ladder (journal step 2026-12-12-level-001).

Every rule chooses one rung of `pts.ladder.ladder()` with a period in RANGE and may flag a
second rung. The ladder itself is not changed. Rules (definitions as pre-registered, with
clarifications 1 and 2):

  B0  the ladder's seed (the old rule's single period)
  R0  the rung nearest TAU0 = 0.6 s on a log scale (prior only)
  R1  prior x salience, salience = confirm_period significance at the rung's lag in the
      full-band onset envelope, clipped at 0
  R2  R0 with a fitted tau0 (fitted elsewhere, passed in)
  P   PHARMAKON note 25's off-beat rule, on PHARMAKON's own band envelopes (reimplemented
      from track_map_engine.py at PHARMAKON commit cf93349)

Each rule returns {"tau", "second" (tau or None), "flag" (bool), "reason" (str)}.
"""
import os
import sys

import numpy as np
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
from pts import periodicity as P   # noqa: E402

RANGE = (0.25, 2.0)          # the seed range of the ladder
TAU0 = 0.6                   # literature prior, fixed before scoring
WIDTH_OCT = 1.0              # sd of the log-Gaussian prior, in octaves
FLAG_SHARE = 0.8             # runner-up score >= this share of the best -> flag
P_RATIO = 0.6                # PHARMAKON TEMPO_OFFBEAT_RATIO
P_MARGIN = 0.15              # PHARMAKON octave_confident margin
P_FALLBACK_TAU = 0.5         # PHARMAKON fallback: the level nearest 120 BPM
P_BANDS = ((20.0, 150.0), (150.0, 2000.0), (2000.0, 6000.0))   # kick, body, snare (hats excluded)
P_HOP, P_NFFT = 256, 2048


def rungs(levels):
    """Periods of the ladder's levels inside RANGE (seconds), each once, slowest first."""
    taus = sorted({float(lv["tau"]) for lv in levels if RANGE[0] <= lv["tau"] <= RANGE[1]}, reverse=True)
    return taus


def seed_tau(levels):
    for lv in levels:
        if lv["role"] == "seed":
            return float(lv["tau"])
    return None


def prior(tau, tau0=TAU0):
    return float(np.exp(-(np.log2(tau / tau0)) ** 2 / (2 * WIDTH_OCT ** 2)))


def _flag_by_scores(taus, scores, reason):
    order = np.argsort(scores)[::-1]
    best = taus[order[0]]
    if len(taus) == 1:
        return {"tau": best, "second": None, "flag": False, "reason": "single rung"}
    sb, s2 = scores[order[0]], scores[order[1]]
    if sb > 0 and s2 >= FLAG_SHARE * sb:
        return {"tau": best, "second": taus[order[1]], "flag": True, "reason": reason}
    return {"tau": best, "second": None, "flag": False, "reason": "clear"}


def rule_b0(levels, **_):
    t = seed_tau(levels)
    if t is None:
        return None
    return {"tau": t, "second": None, "flag": False, "reason": "seed"}


def rule_r0(levels, tau0=TAU0, **_):
    taus = rungs(levels)
    if not taus:
        return None
    return _flag_by_scores(taus, np.array([prior(t, tau0) for t in taus]), "prior close")


def salience(env, fs, tau):
    c = P.confirm_period(env, fs, P.Periodicity(tau, 0.0), min(RANGE[0], 0.5 * tau), P.autocorr)
    return max(0.0, float(c.evidence.get("significance", 0.0)))


def rule_r1(levels, env=None, fs=None, **_):
    taus = rungs(levels)
    if not taus:
        return None
    sal = np.array([salience(env, fs, t) for t in taus])
    if not np.any(sal > 0):                       # no salience anywhere: fall back to the prior alone
        out = rule_r0(levels)
        out["reason"] = "no salience; " + out["reason"]
        return out
    return _flag_by_scores(taus, np.array([prior(t) for t in taus]) * sal, "scores close")


# ---------------------------------------------------------------- rule P (PHARMAKON note 25)

def ph_bands(x, sr):
    """PHARMAKON's _onset_bands, first three bands: half-wave rectified log-spectral flux, unit std."""
    f, _, Z = signal.stft(x, sr, nperseg=P_NFFT, noverlap=P_NFFT - P_HOP, boundary=None, padded=False)
    L = np.log1p(1000.0 * np.abs(Z))
    d = np.maximum(0.0, np.diff(L, axis=1))
    fps = sr / float(P_HOP)
    w = max(3, int(round(0.4 * fps)))
    out = []
    for lo, hi in P_BANDS:
        m = (f >= lo) & (f < min(hi, 0.5 * sr))
        e = d[m].sum(axis=0) if np.any(m) else np.zeros(d.shape[1])
        e = np.maximum(e - np.convolve(e, np.ones(w) / w, mode="same"), 0.0)
        out.append(e / (np.std(e) + 1e-12))
    return np.array(out), fps


def beat_offbeat(B, tau):
    """PHARMAKON's _beat_offbeat with tau in frames: per-band off-beat / beat strength ratios."""
    n = B.shape[1]
    E = B[0] + B[1] + B[2]
    spread = lambda e: np.maximum(np.maximum(e, np.roll(e, 1)), np.roll(e, -1))
    Em = spread(E)
    best_b, best_ph = -1.0, 0.0
    for ph in np.arange(0.0, tau, 1.0):
        b = Em[np.round(np.arange(ph, n - 1, tau)).astype(int)].mean()
        if b > best_b:
            best_b, best_ph = b, ph
    pos = np.arange(best_ph, n - 1, tau)
    off = pos + tau / 2.0
    off = off[off < n - 1]
    ratios = []
    for k in range(B.shape[0]):
        em = spread(B[k])
        b = em[np.round(pos).astype(int)].mean()
        o = em[np.round(off).astype(int)].mean() if len(off) else 0.0
        ratios.append(float(o / (b + 1e-12)))
    return ratios


def rule_p(levels, bands=None, **_):
    taus = rungs(levels)                          # slowest first
    if not taus:
        return None
    B, fps = bands
    if len(taus) == 1:
        return {"tau": taus[0], "second": None, "flag": False, "reason": "single rung",
                "ratios": [max(beat_offbeat(B, taus[0] * fps))]}
    ratios = [max(beat_offbeat(B, t * fps)) for t in taus]
    chosen = next((i for i, r in enumerate(ratios) if r < P_RATIO), None)
    if chosen is None:                            # fallback: nearest 0.5 s, always flagged
        order = sorted(range(len(taus)), key=lambda i: abs(np.log2(taus[i] / P_FALLBACK_TAU)))
        return {"tau": taus[order[0]], "second": taus[order[1]], "flag": True, "reason": "not decided",
                "ratios": ratios}
    margin_up = P_RATIO - ratios[chosen]
    margin_down = ratios[chosen - 1] - P_RATIO if chosen > 0 else 1.0
    if margin_up >= P_MARGIN and margin_down >= P_MARGIN:
        return {"tau": taus[chosen], "second": None, "flag": False, "reason": "clear", "ratios": ratios}
    nb = chosen + 1 if margin_up < margin_down else chosen - 1     # faster if its own margin is the smaller
    if 0 <= nb < len(taus):
        return {"tau": taus[chosen], "second": taus[nb], "flag": True, "reason": "small margin", "ratios": ratios}
    return {"tau": taus[chosen], "second": None, "flag": True, "reason": "small margin; no neighbour on the ladder",
            "ratios": ratios}


RULES = ("B0", "R0", "R1", "P", "R2")


def choose_all(levels, x, sr, tau0_r2=None):
    """All rules on one ladder. Returns {rule: choice or None}."""
    xm = P.mono(np.asarray(x, dtype=np.float64))
    env, fs = P.onset_envelope(xm, sr)
    bands = ph_bands(xm, sr)
    out = {"B0": rule_b0(levels), "R0": rule_r0(levels), "R1": rule_r1(levels, env=env, fs=fs),
           "P": rule_p(levels, bands=bands)}
    out["R2"] = rule_r0(levels, tau0=tau0_r2) if tau0_r2 else None
    return out


def rung_info(levels, x, sr):
    """What the rules need, saved per signal so that R2 can be refitted without recomputing:
    the in-range rungs, the seed, each rung's salience, P's choice."""
    xm = P.mono(np.asarray(x, dtype=np.float64))
    env, fs = P.onset_envelope(xm, sr)
    taus = rungs(levels)
    return {"rungs": taus, "seed": seed_tau(levels),
            "salience": [salience(env, fs, t) for t in taus],
            "P": rule_p(levels, bands=ph_bands(xm, sr)) if taus else None}


def from_info(info, rule, tau0=TAU0):
    """A rule's choice from saved rung_info (identical to the direct rules)."""
    taus = info["rungs"]
    if rule == "B0":
        return None if info["seed"] is None else {"tau": info["seed"], "second": None, "flag": False, "reason": "seed"}
    if not taus:
        return None
    if rule == "P":
        return info["P"]
    if rule in ("R0", "R2"):
        return _flag_by_scores(taus, np.array([prior(t, tau0) for t in taus]), "prior close")
    if rule == "R1":
        sal = np.array(info["salience"])
        if not np.any(sal > 0):
            out = _flag_by_scores(taus, np.array([prior(t) for t in taus]), "prior close")
            out["reason"] = "no salience; " + out["reason"]
            return out
        return _flag_by_scores(taus, np.array([prior(t) for t in taus]) * sal, "scores close")
    raise ValueError(rule)
