"""Validity checks of step 2026-12-12-ladder-005 that need no data (synthetic only).

  C0.1  every component off: v4 equals pts.ladder.ladder (levels: period to 1e-9 s, step, role)
  C0.2  v4 keeps every v1 level (checked per signal in the runs by kept_v1())
  C0.4  D on the C0.6b and C0.6c signals of level-001: D's seed is the period, on and between frames
        (accent 1 and 2); on whole-frame signals D's seed equals v1's seed within 0.5%
Each check returns (passed, details).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
LEVEL = os.path.join(EXP, "2026-12-12_reference_level")
for p in (os.path.dirname(EXP), HERE, LEVEL, os.path.join(EXP, "2026-11-12_beat_level")):
    if p not in sys.path:
        sys.path.insert(0, p)
from pts import ladder as L        # noqa: E402
import ladder_v4 as V              # noqa: E402
import synth as S                  # noqa: E402  (level-001)
import checks as C                 # noqa: E402  (level-001)


def key(levels):
    return [(round(float(v["tau"]), 9), v["step"], v["role"]) for v in levels]


def kept_v1(v1, v4):
    """C0.2 on one signal: every v1 level (period within 1e-9 s and step) is on the v4 ladder."""
    have = {(round(float(v["tau"]), 9), v["step"]) for v in v4}
    return all((round(float(v["tau"]), 9), v["step"]) in have for v in v1)


def c01(signals):
    det = []
    for name, x, sr in signals:
        det.append({"signal": name, "equal": key(V.ladder(x, sr, h=None)) == key(L.ladder(x, sr))})
    return all(d["equal"] for d in det), det


def c04():
    step = C.envelope_step()
    det, ok = {"step_samples": step}, True
    cases = [(f"C0.6b {name}", on, half, 1) for name, (on, half) in C.C06B_FRAMES.items()]
    cases += [(f"C0.6c accent {a}", C.C06C_FRAMES[0], C.C06C_FRAMES[1], a) for a in (1, 2)]
    for name, on, half, accent in cases:
        for tag, frames in (("on frame", on), ("between frames", half)):
            period = frames * step / S.SR
            info = {}
            V.ladder(S.pulse(period, accent), S.SR, d=True, info=info)
            d_ok = V.near(info["sD"], period) and info["sD_confirmed"]
            row = {"period_s": period, "sD_over_period": info["sD"] / period if info["sD"] else None,
                   "s1_over_period": info["s1"] / period if info["s1"] else None,
                   "sD_confirmed": info["sD_confirmed"], "sD_is_period": bool(d_ok)}
            if tag == "on frame":
                row["sD_equals_s1_within_0.5%"] = bool(info["s1"] and abs(info["sD"] / info["s1"] - 1) <= 0.005)
                ok &= row["sD_equals_s1_within_0.5%"]
            ok &= bool(d_ok)
            det[f"{name}, {tag}"] = row
    return bool(ok), det
