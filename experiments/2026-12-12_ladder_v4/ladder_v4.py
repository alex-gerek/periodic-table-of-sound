"""Ladder v4 (journal step 2026-12-12-ladder-005, clarifications 1 and 2; issue #41). NOT frozen.

v4 = v1 first. v1's ladder (pts/ladder.py) is computed unchanged and every level it reports is kept;
each added level names the component that added it in "ext":

  H   ladder-004's smoothed-halves confirmation at its frozen setting (SM 0.02, Z_HALF 2.5), not re-tuned;
      the walk from v1's seed is exactly ladder_v3.ladder(x, sr, h=H) (v1's rule first at every step)
  D   sub-frame seed: v1's comb rule with each candidate lag refined by a clipped parabolic shift and
      each multiple's +-1-frame window centred on round(m x refined lag) (clarification 1, point 2)
  Fv  ladder-004's fine spectral flux seed (V path (a) only), consulted only if the ladder is still empty

    from ladder_v4 import ladder
    levels = ladder(x, sr)                               # H only (arm A0)
    levels = ladder(x, sr, d=True, fv=True)              # arm A3
    levels = ladder(x, sr, h=None)                       # every component off: exactly v1
    info = {}; levels = ladder(x, sr, d=True, info=info) # info: v1's seed, D's seed, levels per component

Merging (clarifications 1 and 2): a level within 3% of a level already on the ladder is not added (the
existing one is kept); D's confirmed seed stays D's choice even when its rung exists, and the walk from it
always runs when it differs from v1's seed by more than 3%. The walk passes through every level it finds,
added or not. B0 (level-001) is v1's seed: info["s1"] when info["s1_confirmed"].
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
ROOT = os.path.dirname(EXP)
for p in (ROOT, os.path.join(EXP, "2026-11-30_ladder_v3")):
    if p not in sys.path:
        sys.path.insert(0, p)
from pts import ladder as L1          # noqa: E402
from pts import periodicity as P      # noqa: E402
import ladder_v3 as V3                # noqa: E402

H = (0.02, 2.5)                       # ladder-004's frozen H, kept (not re-tuned)
TOL = 0.03                            # "within 3%" everywhere in this step
ARMS = {"A0": {"d": False, "fv": False}, "A1": {"d": True, "fv": False},
        "A2": {"d": False, "fv": True}, "A3": {"d": True, "fv": True}}
FROZEN = "A3"                         # frozen 2026-12-13 by the selection rule (run 20261213T130757Z-dev-6441ed9c094e)


def near(a, b, tol=TOL):
    return a is not None and b is not None and abs(a / b - 1) <= tol


# ---------------------------------------------------------------- D: the sub-frame seed

def refine(r, p):
    """Refined lag of an integer local maximum p: p + parabolic shift, zero unless concave, clipped to +-0.5."""
    a, b, c = r[p - 1], r[p], r[p + 1]
    den = a - 2 * b + c
    delta = 0.5 * (a - c) / den if den < 0 else 0.0
    return p + float(np.clip(delta, -0.5, 0.5))


def comb_score_at(r, lam, n_mult=P.N_MULT):
    """comb_score with each +-1-frame window centred on round(m x lam) (half up) instead of m x p.
    A multiple whose window does not fit ends the comb; the score is the mean of those that fit."""
    vals = []
    for m in range(1, n_mult + 1):
        c = int(np.floor(m * lam + 0.5))
        if c + 1 >= len(r):
            break
        vals.append(r[c - 1:c + 2].max())
    return float(np.mean(vals)) if vals else 0.0


def seed_d(env, fs, tau_lo=L1.SEED_LO, tau_hi=L1.SEED_HI, n_mult=P.N_MULT, rule=P.RULE):
    """D's candidate seed in seconds, or None. Same candidates, autocorrelation length and rule as
    envelope_periodicity / pick_period; only the comb is read at the refined lags."""
    r = P.autocorr(env, int(n_mult * tau_hi * fs) + 2)
    lo = max(1, int(np.floor(tau_lo * fs)))
    hi = min(len(r) - 2, int(np.ceil(tau_hi * fs)))
    if hi <= lo:
        return None
    k = np.arange(lo, hi + 1)
    peaks = k[(r[k] > r[k - 1]) & (r[k] >= r[k + 1]) & (r[k] > 0)]
    peaks = peaks[(peaks / fs >= tau_lo) & (peaks / fs < tau_hi)]
    if len(peaks) == 0:
        return None
    lams = np.array([refine(r, int(p)) for p in peaks])
    score = np.array([comb_score_at(r, lam, n_mult) for lam in lams])
    best = score.max()
    if not best > 0:
        return None
    return float(lams[np.flatnonzero(score >= rule * best)[0]] / fs)


def confirm_seed(env, fs, tau, h):
    """(confirmed, ext) of a seed candidate: v1's seed confirmation (tau_lo = SEED_LO), then H."""
    if tau is None:
        return False, None
    if P.confirm_period(env, fs, P.Periodicity(tau, 0.0), L1.SEED_LO, P.autocorr).confirmed:
        return True, None
    if h is not None and V3.confirm_h(env, fs, tau, h):
        return True, "H"
    return False, None


# ---------------------------------------------------------------- the walk from a seed (ladder_v3's, with merging)

def _divisions(tau, base, bfs, hi, hfs, h, via=None):
    """ladder_v3's walk down from tau: [(tau, step, z, ext)], v1's rule first at every step, then H.
    Once H has added a level (or the walk starts from a level H confirmed, via="H"), every later level of
    the chain is tagged "H" too: v1 would have stopped there, so none of them is a v1 level."""
    tracks = [(base, bfs, P.autocorr(base, int(L1.SEED_HI * 1.05 * bfs) + 2)),
              (hi, hfs, P.autocorr(hi, int(L1.SEED_HI * 1.05 * hfs) + 2))]
    out, l = [], tau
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
                    elif V3.confirm_h(e, efs, pos / efs, h):
                        zz = L1._confirm(e, efs, pos / efs).evidence.get("significance", 0.0)
                        if best is None or zz > best[2]:
                            best = (k, pos / efs, zz, "H")
            if best is not None:
                break
        if best is None:
            return out
        k, l, zz, e_ext = best
        via = via or e_ext
        out.append((l, k, zz, via))


def _groupings(tau, base, bfs, feats, fs, h, z_acc, via=None):
    """ladder_v3's walk up from tau (G off): accent with v1's confirmation, then accent with H (tags as _divisions)."""
    out, l = [], tau
    while True:
        best = None
        accents = {k: L1.accent_t(feats, fs, l, k) for k in (2, 3) if k * l <= L1.LEVEL_MAX}
        for k, za in accents.items():
            if za >= z_acc and L1._confirm(base, bfs, k * l).confirmed and (best is None or za > best[2]):
                best = (k, k * l, za, None)
        if best is None and h is not None:
            for k, za in accents.items():
                if za >= z_acc and V3.confirm_h(base, bfs, k * l, h) and (best is None or za > best[2]):
                    best = (k, k * l, za, "H")
        if best is None:
            return out
        k, l, zz, e_ext = best
        via = via or e_ext
        out.append((l, k, zz, via))


def _tag(comp, ext):
    """Component label of a level found on a walk: the walk's component, plus H if H confirmed it."""
    if comp is None:
        return ext
    return comp + ("+H" if ext == "H" and not comp.endswith("+H") else "")


def _walk(levels, tau, base, bfs, x, sr, h, z_acc, comp, merge, shared, via=None):
    """Add the divisions and groupings found from tau. merge=False reproduces ladder_v3 exactly."""
    if "hi" not in shared:
        shared["hi"] = L1.high_envelope(x, sr)
        shared["feats"] = L1.band_envelopes(x, sr)
    hi, hfs = shared["hi"]
    added = []
    for role, found in (("division", _divisions(tau, base, bfs, hi, hfs, h, via)),
                        ("grouping", _groupings(tau, base, bfs, shared["feats"], shared["fs"], h, z_acc, via))):
        for l, k, zz, e_ext in found:
            if merge and any(near(l, v["tau"]) for v in levels):
                continue
            lv = {"tau": l, "step": k, "z": zz, "role": role, "ext": _tag(comp, e_ext)}
            levels.append(lv)
            added.append(lv)
    return added


# ---------------------------------------------------------------- the ladder

def ladder(x, sr, h=H, d=False, fv=False, z_acc=None, info=None):
    """The v4 ladder of x, sorted by period. h=None, d=False, fv=False is exactly pts.ladder.ladder (v1)."""
    z_acc = L1.Z_ACC if z_acc is None else z_acc
    x = P.mono(np.asarray(x, dtype=np.float64))
    env, fs = P.onset_envelope(x, sr)
    shared = {"fs": fs}
    levels = []
    rec = {"s1": None, "s1_confirmed": False, "s1_ext": None, "sD": None, "sD_confirmed": False,
           "sD_ext": None, "sD_differs": False, "sD_rung_existed": False, "seed_fv": None, "added_by": {}}

    # v1's seed, confirmed by v1's rule or H (ladder_v3._seed), and the walk from it (no merging: = ladder_v3)
    seed = P.envelope_periodicity(env, fs, L1.SEED_LO, L1.SEED_HI)
    rec["s1"] = seed.tau
    if seed.confirmed:
        ok1, ext1, z1 = True, None, seed.evidence["significance"]
    elif seed.tau is not None and h is not None and V3.confirm_h(env, fs, seed.tau, h):
        ok1, ext1, z1 = True, "H", seed.evidence.get("significance", 0.0)
    else:
        ok1, ext1, z1 = False, None, 0.0
    rec["s1_confirmed"], rec["s1_ext"] = ok1, ext1
    if ok1:
        levels.append({"tau": seed.tau, "step": None, "z": z1, "role": "seed", "ext": ext1})
        _walk(levels, seed.tau, env, fs, x, sr, h, z_acc, None, False, shared, via=ext1)

    # D: the sub-frame seed, on the same onset envelope
    if d:
        sD = seed_d(env, fs)
        okD, extD = confirm_seed(env, fs, sD, h)
        rec["sD"], rec["sD_confirmed"], rec["sD_ext"] = sD, okD, extD
        rec["sD_differs"] = sD is not None and not near(sD, seed.tau)
        if okD and rec["sD_differs"]:
            comp = "D" + ("+H" if extD == "H" else "")
            zD = P.confirm_period(env, fs, P.Periodicity(sD, 0.0), L1.SEED_LO, P.autocorr).evidence.get("significance", 0.0)
            rec["sD_rung_existed"] = any(near(sD, v["tau"]) for v in levels)
            if not levels:
                levels.append({"tau": sD, "step": None, "z": zD, "role": "seed", "ext": comp})
            elif not rec["sD_rung_existed"]:
                levels.append({"tau": sD, "step": None, "z": zD, "role": "d-seed", "ext": comp})
            _walk(levels, sD, env, fs, x, sr, h, z_acc, comp, True, shared)

    # Fv: ladder-004's fine flux seed (v1's seed rule on the flux envelope, then H), only if still empty
    if fv and not levels:
        e2, fs2 = V3.flux_envelope(x, sr)
        tF, okF, extF, zF = V3._seed(e2, fs2, h)
        rec["seed_fv"] = tF if okF else None
        if okF:
            comp = "Fv" + ("+H" if extF == "H" else "")
            levels.append({"tau": tF, "step": None, "z": zF, "role": "seed", "ext": comp})
            _walk(levels, tF, e2, fs2, x, sr, h, z_acc, comp, True, shared)

    levels.sort(key=lambda v: v["tau"])
    for v in levels:
        rec["added_by"].setdefault(str(v["ext"]), []).append(float(v["tau"]))
    if info is not None:
        info.update(rec)
    return levels


def b2_seed(info):
    """v4's seed for B2 (clarification 2): D's seed if confirmed, else v1's seed if confirmed, else None."""
    if info.get("sD_confirmed"):
        return info["sD"]
    return info["s1"] if info["s1_confirmed"] else None


def frozen(x, sr, info=None):
    """v4 with the frozen arm (raises before the freeze)."""
    if FROZEN is None:
        raise RuntimeError("ladder v4 is not frozen yet")
    return ladder(x, sr, info=info, **ARMS[FROZEN])
