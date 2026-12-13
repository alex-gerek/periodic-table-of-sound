"""C0.4 and C0.6 of step 2026-12-12-level-001, on synthetic signals only.

Used by test_refsel.py and run again at the start of stage_a.py. Each check returns
(passed, details).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
from pts import ladder as L   # noqa: E402
import refsel as R            # noqa: E402
import synth as S             # noqa: E402


def c04():
    det = {}
    fake = [{"tau": 0.3, "role": "division"}, {"tau": 0.62, "role": "seed"}, {"tau": 1.24, "role": "grouping"}]
    det["R0_nearest_0.6"] = R.rule_r0(fake)["tau"]
    ok = abs(det["R0_nearest_0.6"] - 0.62) < 1e-9
    lv = [{"tau": 1.0, "role": "seed"}, {"tau": 0.5, "role": "division"}]
    for snare in (False, True):
        x = S.half_time(1.0, snare)
        out = R.rule_p(lv, bands=R.ph_bands(x, S.SR))
        det[f"P_snare_between_{snare}"] = {"tau": out["tau"], "ratios": out["ratios"], "reason": out["reason"]}
        ok &= abs(out["tau"] - (0.5 if snare else 1.0)) < 1e-9
    return bool(ok), det


C06_CASES = {"beat on frame": 0.5, "beat between frames": 0.4975, "bar between frames": 1.9975 / 4}


def c06(rules=("B0", "R0", "R1", "P", "R2"), tau0_r2=R.TAU0):
    """Same relative rung chosen when the period falls on or between envelope frames (5 ms)."""
    rel = {}
    det = {}
    for name, beat in C06_CASES.items():
        x = S.pulse(beat, 4)
        lv = L.ladder(x, S.SR)
        ch = R.choose_all(lv, x, S.SR, tau0_r2=tau0_r2)
        rel[name] = {r: (ch[r]["tau"] / beat if ch[r] else None) for r in rules}
        det[name] = {"beat_s": beat, "ladder_s": [round(v["tau"], 5) for v in lv], "chosen_over_beat": rel[name]}
    ok = True
    ref = rel["beat on frame"]
    for name in C06_CASES:
        for r in rules:
            a, b = ref[r], rel[name][r]
            same = a is not None and b is not None and abs(b / a - 1) <= 0.03
            det[name].setdefault("same_as_on_frame", {})[r] = same
            ok &= same
    return bool(ok), det


# ---------------------------------------------------------------- C0.6b (after the second assistant's review)
# C0.6 above computed its periods for a nominal 5 ms step; the onset envelope's real step is
# round(0.005 * sr) samples (110 at 22 050 Hz, 4.989 ms), so its "on frame" case was 100.227 frames,
# and its 2 s case was a grouping of 0.5 s beats. C0.6 is kept unchanged as history; C0.6b replaces it.

def envelope_step(sr=S.SR, hop_s=0.005):
    import numpy as np
    from pts import periodicity as P
    _, fs = P.onset_envelope(np.zeros(sr), sr, hop_s)
    return sr / fs                                   # samples per envelope frame


C06B_FRAMES = {"0.5 s": (100, 100.5), "1 s": (200, 200.5), "2 s": (400, 399.5)}


def c06b(rules=("B0", "R0", "R1", "P", "R2"), tau0_r2=R.TAU0, ladder_fn=None):
    """Plain clicks (no accent) whose period is a whole or a half number of envelope frames, derived from
    the real step. Each rule must choose the same rung relative to the period in both versions. The 1 s case
    is the sibling project's failure mode inside our range (its double, 2 s, can be chosen); at 2 s the
    double (4 s) is outside the choice range by construction, which is reported.
    ladder_fn (default pts.ladder.ladder) lets step ladder-005 run the same check on the v4 ladder."""
    step = envelope_step()
    det, ok = {"step_samples": step, "step_s": step / S.SR}, True
    for name, (on, half) in C06B_FRAMES.items():
        rel = {}
        for tag, frames in (("on frame", on), ("between frames", half)):
            period = frames * step / S.SR
            lag = period * S.SR / step
            exact = abs(lag - round(lag)) < 1e-9 if tag == "on frame" else abs(lag - round(lag) - 0.5) < 1e-9 or abs(lag - round(lag) + 0.5) < 1e-9
            ok &= exact
            x = S.pulse(period, 1)
            lv = (ladder_fn or L.ladder)(x, S.SR)
            ch = R.choose_all(lv, x, S.SR, tau0_r2=tau0_r2)
            rel[tag] = {r: (ch[r]["tau"] / period if ch[r] else None) for r in rules}
            det[f"{name}, {tag}"] = {"period_s": period, "lag_frames": lag, "lag_exact": exact,
                                     "ladder_s": [round(v["tau"], 5) for v in lv], "chosen_over_period": rel[tag]}
        same = {}
        for r in rules:
            a, b = rel["on frame"][r], rel["between frames"][r]
            same[r] = a is not None and b is not None and abs(b / a - 1) <= 0.03
            ok &= same[r]
        det[name + " same rung"] = same
        det[name + " double chosen"] = {r: rel[t][r] is not None and abs(rel[t][r] / 2 - 1) <= 0.03
                                        for r in rules for t in ("between frames",)}
    return bool(ok), det


# ---------------------------------------------------------------- C0.6c (second review of C0.6b)
# In C0.6b's 1 s case the on-frame ladder held only the period, and the between-frame double (2.00045 s)
# was outside RANGE, so no rule had the double to choose. C0.6c moves the period away from the border
# (196 / 196.5 frames, about 0.98 s, doubles about 1.96 s) and requires both the period and its double
# to be in-range rungs in both versions; otherwise the check fails as not testable.

C06C_FRAMES = (196, 196.5)


def c06c(rules=("B0", "R0", "R1", "P", "R2"), tau0_r2=R.TAU0, ladder_fn=None):
    """ladder_fn: as in c06b (default v1; ladder-005 passes the v4 ladder)."""
    step = envelope_step()
    det, ok, testable = {"step_samples": step}, True, 0
    for accent in (1, 2):
        rel, both = {}, True
        for tag, frames in zip(("on frame", "between frames"), C06C_FRAMES):
            period = frames * step / S.SR
            lag = period * S.SR / step
            exact = abs(2 * lag - round(2 * lag)) < 1e-9 and (abs(lag - round(lag)) < 1e-9) == (tag == "on frame")
            ok &= exact
            x = S.pulse(period, accent)
            lv = (ladder_fn or L.ladder)(x, S.SR)
            rr = R.rungs(lv)
            has = {"period": any(abs(t / period - 1) <= 0.03 for t in rr),
                   "double": any(abs(t / (2 * period) - 1) <= 0.03 for t in rr)}
            both &= has["period"] and has["double"]
            ch = R.choose_all(lv, x, S.SR, tau0_r2=tau0_r2)
            rel[tag] = {r: (ch[r]["tau"] / period if ch[r] else None) for r in rules}
            det[f"accent {accent}, {tag}"] = {"period_s": period, "lag_frames": lag, "lag_exact": exact,
                                              "rungs_in_range_s": [round(t, 5) for t in rr], "candidates": has,
                                              "chosen_over_period": rel[tag]}
        det[f"accent {accent} testable (period and double in range, both versions)"] = both
        if not both:
            continue
        testable += 1
        for r in rules:
            a, b = rel["on frame"][r], rel["between frames"][r]
            same = a is not None and b is not None and abs(b / a - 1) <= 0.03
            period_chosen = same and abs(a - 1) <= 0.03 and abs(b - 1) <= 0.03
            det.setdefault(f"accent {accent} result", {})[r] = {"same_rung": same, "period_not_double": period_chosen}
            ok &= period_chosen
    det["testable_variants"] = testable
    return bool(ok and testable > 0), det
