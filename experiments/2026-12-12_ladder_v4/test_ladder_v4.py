"""Unit tests of step 2026-12-12-ladder-005, on synthetic signals only (no registered seed of a set is scored).

    python -m pytest experiments/2026-12-12_ladder_v4/test_ladder_v4.py
"""
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
for p in (os.path.dirname(EXP), HERE, os.path.join(EXP, "2026-12-12_reference_level"), os.path.join(EXP, "2026-11-30_ladder_v3"),
          os.path.join(EXP, "2026-11-12_beat_level")):
    if p not in sys.path:
        sys.path.insert(0, p)

import bench as B                 # noqa: E402
import checks as C                # noqa: E402  (level-001)
import checks_v4 as K             # noqa: E402
import generators as G3           # noqa: E402
import generators_v4 as G4        # noqa: E402
import ladder_v3 as V3            # noqa: E402
import ladder_v4 as V             # noqa: E402
import synth as S                 # noqa: E402
from pts import ladder as L       # noqa: E402
from pts import periodicity as P  # noqa: E402

STEP = C.envelope_step()


def _here(name):
    """This folder's holdout.py / dev_sweep.py (ladder-004's folder has files of the same names)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(name + "_v4", os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _sig():
    yield "groove 123001", B.groove(123001)[0], B.SR
    yield "groove 123002", B.groove(123002)[0], B.SR
    yield "claps 123003", G3.sparse_claps(123003)[0], G3.SR
    yield "tones 123004", G3.sung_tones(123004)[0], G3.SR
    yield "pulse 196.5 frames, accent 2", S.pulse(196.5 * STEP / S.SR, 2), S.SR
    yield "between frames 123005", G4.between_frames(123005)[0], G4.SR


SIGNALS = list(_sig())


def test_c01_all_off_is_v1():
    ok, det = K.c01(SIGNALS)
    assert ok, det


def test_a0_is_ladder_v3_with_h_only():
    for _, x, sr in SIGNALS:
        assert K.key(V.ladder(x, sr)) == K.key(V3.ladder(x, sr, h=V.H))


def test_c02_v1_levels_kept_and_labelled():
    for _, x, sr in SIGNALS:
        v1 = L.ladder(x, sr)
        v1keys = {(round(v["tau"], 9), v["step"]) for v in v1}
        for kw in V.ARMS.values():
            lv = V.ladder(x, sr, **kw)
            assert K.kept_v1(v1, lv)
            for v in lv:
                if (round(v["tau"], 9), v["step"]) not in v1keys:
                    assert v["ext"] is not None


def test_no_two_levels_within_3_percent_after_d():
    for _, x, sr in SIGNALS:
        lv = V.ladder(x, sr, d=True, fv=True)
        t = sorted(v["tau"] for v in lv)
        added = [v for v in lv if v["ext"] and v["ext"][0] in "DF"]
        for v in added:
            assert sum(V.near(v["tau"], u) for u in t) == 1


def test_c04_d_chooses_the_period_between_frames():
    ok, det = K.c04()
    assert ok, det
    row = det["C0.6c accent 2, between frames"]
    assert abs(row["s1_over_period"] - 2) < 0.03          # v1's seed doubles (level-001, C0.6c)
    assert abs(row["sD_over_period"] - 1) < 0.03          # D's does not


def test_d_seed_kept_when_its_rung_exists():
    info = {}
    x = S.pulse(196.5 * STEP / S.SR, 2)
    lv = V.ladder(x, S.SR, d=True, info=info)
    assert info["sD_confirmed"] and info["sD_differs"] and info["sD_rung_existed"]
    assert V.near(V.b2_seed(info), 196.5 * STEP / S.SR)
    assert sum(V.near(v["tau"], info["sD"]) for v in lv) == 1


def test_comb_at_integer_lag_equals_v1_comb():
    r = P.autocorr(np.random.default_rng(0).standard_normal(3000), 900)
    for p in (60, 101, 150, 199):
        assert V.comb_score_at(r, float(p)) == P.comb_score(r, p, P.N_MULT)


def test_refine_is_clipped():
    r = np.array([0.0, 0.1, 1.0, 0.99, 0.0])
    assert -0.5 <= V.refine(r, 2) - 2 <= 0.5
    flat = np.array([0.0, 1.0, 1.0, 1.0, 0.0])
    assert V.refine(flat, 2) == 2.0


def test_between_frames_generator():
    for s in range(123100, 123112):
        x, sr, beat, p = G4.between_frames(s)
        frames = beat * sr / G4.frame_step()
        assert abs(frames - p["frames"]) < 1e-9
        frac = frames - np.floor(frames + 1e-9)
        if p["frame_kind"] == "whole":
            assert abs(frac) < 1e-9
        if p["frame_kind"] == "half":
            assert abs(frac - 0.5) < 1e-9
        assert 40 <= p["bpm"] <= 200.5 and p["accent"] in (1, 2, 3) and 0 <= p["jitter"] <= 0.02
        x2 = G4.between_frames(s)[0]
        assert np.array_equal(x, x2)


def test_frozen_raises_before_the_freeze():
    if V.FROZEN is None:
        with pytest.raises(RuntimeError):
            V.frozen(np.zeros(1000), 22050)


def test_b2_counts():
    HO = _here("holdout")
    beat = 0.5
    seed = lambda t: [{"tau": t, "step": None, "role": "seed", "ext": None}]
    rows = [{"desc": {"beat": beat}, "out": {"v1": seed(1.0), "v4": seed(1.0) + [{"tau": 0.5}],
                                            "info": {"sD": 0.5, "sD_confirmed": True, "s1": 1.0, "s1_confirmed": True}}}] * 20
    b = HO.score_b2(rows)
    assert b["holds"] and b["seed_double"] == {"v1": 20, "v4": 0}
    rows2 = [{"desc": {"beat": beat}, "out": {"v1": seed(1.0), "v4": seed(1.0),
                                             "info": {"sD": None, "sD_confirmed": False, "s1": 1.0, "s1_confirmed": True}}}] * 20
    assert not HO.score_b2(rows2)["holds"]


def test_selection_rule():
    DS = _here("dev_sweep")
    base = {"constraints": True, "live_on": ["a"], "synth_on": 10}
    S_ = {"A0": dict(base), "A1": dict(base, synth_on=12), "A2": dict(base, live_on=["a", "b"], constraints=False),
          "A3": dict(base, synth_on=12)}
    assert DS.select(S_, list(V.ARMS)) == "A1"            # most synthetic, then fewer parts (A1 before A3)
    assert DS.select({a: dict(base, constraints=False) for a in V.ARMS}, list(V.ARMS)) is None


def test_b0_is_the_unchanged_v1_seed():
    """Review of f3bba9c: a seed that H, D or Fv confirmed must not give B0 an answer."""
    HO = _here("holdout")
    import refsel as R
    for ext in ("H", "D", "D+H", "Fv", "Fv+H"):
        fake = [{"tau": 0.5, "step": None, "role": "seed", "ext": ext}, {"tau": 1.0, "step": 2, "role": "grouping", "ext": ext}]
        assert R.seed_tau(HO.b0_view(fake)) is None
        assert R.rungs(HO.b0_view(fake)) == R.rungs(fake)
    v1seed = [{"tau": 0.5, "step": None, "role": "seed", "ext": None}, {"tau": 0.5 * 2.04, "step": None, "role": "d-seed", "ext": "D"}]
    assert R.seed_tau(HO.b0_view(v1seed)) == 0.5


def test_b0_view_on_real_ladders_matches_v1():
    HO = _here("holdout")
    import refsel as R
    for _, x, sr in SIGNALS:
        assert R.seed_tau(HO.b0_view(V.ladder(x, sr, d=True, fv=True))) == R.seed_tau(L.ladder(x, sr))


def _row(i, status, v1_on, v4_on, control=False, v4_empty=False, c02=True):
    return {"id": f"t{i}", "label": {"status": status}, "v1_on": v1_on, "v4_on": v4_on, "control": control,
            "v4_empty": v4_empty, "c02": c02}


def test_h4_counts_verified_only():
    HO = _here("holdout")
    rows = ([_row(i, "verified", False, False) for i in range(10)] + [_row(10, "verified", True, True)]
            + [_row(11 + i, "ambiguous", False, True) for i in range(3)]
            + [_row(20, "none", False, False, True, True), _row(21, "none", False, False, True, True)])
    ls = HO.l_summary(rows)
    assert not ls["H4"] and ls["H5"] and len(ls["ambiguous"]["v4_on"]) == 3
    rows[0]["v4_on"] = rows[1]["v4_on"] = True
    assert HO.l_summary(rows)["H4"]
    rows[10]["v4_on"] = False
    assert not HO.l_summary(rows)["H4"]
    rows[3]["c02"] = False
    assert not HO.l_summary(rows)["C0.2"]


def test_joint_rule():
    HO = _here("holdout")
    pre = {"R": True, "N2": True, "F2": True}
    assert HO.decide(pre, True, True, True, True)[1].startswith("(a)")
    assert HO.decide(pre, True, True, True, False)[1].startswith("(b)")
    assert HO.decide(pre, False, True, True, False)[1].startswith("(c)")
    assert HO.decide(pre, True, False, False, True)[1].startswith("(d)")


def _run_holdout(tmp_path, monkeypatch, patch):
    """Run holdout.main() with expensive parts patched; returns its results.json."""
    import contextlib
    import json as _json
    import types
    import runlog
    HO = _here("holdout")
    import checks as Cl
    import stage_b as SB
    monkeypatch.setattr(V, "FROZEN", "A1")

    @contextlib.contextmanager
    def fake_run(file, label):
        yield types.SimpleNamespace(path=str(tmp_path))
    monkeypatch.setattr(runlog, "run_folder", fake_run)
    monkeypatch.setattr(K, "c01", lambda sigs: (True, []))
    monkeypatch.setattr(K, "c04", lambda: (True, {}))
    monkeypatch.setattr(Cl, "c04", lambda: (True, {}))
    monkeypatch.setattr(Cl, "c06b", lambda **k: (True, {}))
    monkeypatch.setattr(Cl, "c06c", lambda **k: (True, {}))
    monkeypatch.setattr(SB, "c06b_ok", lambda d, rule="R0": True)
    monkeypatch.setattr(SB, "c06c_ok", lambda d, rule="R0": True)
    monkeypatch.setattr(B, "groove", lambda s: (np.zeros(10), 0.5, {}))
    patch(SB)
    monkeypatch.setattr(sys, "argv", ["holdout.py", "test", "1"])
    import builtins
    import soundfile as sf
    saved = builtins.open, sf.read, sf.info
    try:
        HO.main()
    finally:
        builtins.open, sf.read, sf.info = saved
    return _json.load(open(tmp_path / "results.json", encoding="utf-8"))


def test_r0_gate_failure_is_an_invalid_run(tmp_path, monkeypatch):
    out = _run_holdout(tmp_path, monkeypatch, lambda SB: monkeypatch.setattr(SB, "c06c_ok", lambda d, rule="R0": False))
    assert out["valid"] is False and out["decision"] is None and not out["L_opened"]


def test_h_b3_failure_is_a_valid_negative_with_l_sealed(tmp_path, monkeypatch):
    def patch(SB):
        def sweeps(R, S, L, A, base, tau0):
            return {"R0": {"families_with_flipback": 5}, "B0": {"families_with_flipback": 1}}
        monkeypatch.setattr(SB, "sweeps", sweeps)
    out = _run_holdout(tmp_path, monkeypatch, patch)
    assert out["valid"] is True and out["decision"].startswith("nothing adopted; L stays sealed") and not out["L_opened"]


def test_dev_c02_violations():
    DS = _here("dev_sweep")
    res = {"free": [{"key": 1, "out": {"A0": {"c02": True}, "A1": {"c02": False}}}]}
    assert DS.c02_violations(res, ["A0", "A1"]) == {"A0": [], "A1": ["free:1"]}


def test_guard_refuses_check_L():
    DS = _here("dev_sweep")
    import builtins
    import soundfile as sf
    import stage_a as A
    saved = builtins.open, sf.read, sf.info
    try:
        DS.guard()
        with pytest.raises(PermissionError):
            open("X:/data/tapping_live2/taps.json")
    finally:
        builtins.open, sf.read, sf.info = saved
    assert builtins.open is A._open
