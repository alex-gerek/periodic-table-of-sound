"""Unit tests for step 2026-12-12-level-001 (synthetic only). Run: python -m pytest test_refsel.py"""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import checks          # noqa: E402
import refsel as R     # noqa: E402
import stage_a as A    # noqa: E402


def test_c04():
    ok, det = checks.c04()
    assert ok, det


def test_c06():
    ok, det = checks.c06()
    assert ok, det


def test_flag_edges():
    one = [{"tau": 0.7, "role": "seed"}]
    assert R.rule_r0(one) == {"tau": 0.7, "second": None, "flag": False, "reason": "single rung"}
    two = [{"tau": 0.5, "role": "seed"}, {"tau": 0.75, "role": "grouping"}]   # both near 0.6 -> flagged
    out = R.rule_r0(two)
    assert out["flag"] and {out["tau"], out["second"]} == {0.5, 0.75}
    far = [{"tau": 0.6, "role": "seed"}, {"tau": 1.8, "role": "grouping"}]
    assert not R.rule_r0(far)["flag"]


def test_out_of_range_rungs_ignored():
    lv = [{"tau": 0.12, "role": "division"}, {"tau": 0.6, "role": "seed"}, {"tau": 2.4, "role": "grouping"}]
    assert R.rungs(lv) == [0.6]


def test_snap_and_flipbacks():
    assert A.snap(1.01) == 1 and A.snap(0.99) == 1 and A.snap(2.05) == 2 and A.snap(1.3) is None
    # 1.01 -> 0.99 is the same level, not a flip-back
    assert A.flipbacks([(0, 1.01), (1, 0.99), (2, 2.0)]) == []
    assert A.flipbacks([(0, 1.0), (1, 2.0), (2, 1.0)]) == [2]


def test_guard_refuses_sealed_set(tmp_path):
    with pytest.raises(PermissionError):
        A.check_path("D:/PTS_data/tapping_live2/taps.json")
    with pytest.raises(PermissionError):
        A.check_path("X:\\data\\TAPPING_LIVE2\\audio\\track_01.wav")
    A.check_path(str(tmp_path / "ok.json"))


def test_c06b_lags_exact():
    step = checks.envelope_step()
    assert abs(step - 110) < 1e-9                    # 22 050 Hz, 5 ms -> 110 samples


def test_c06c_frames_away_from_border():
    step = checks.envelope_step()
    for f in checks.C06C_FRAMES:
        assert 2 * f * step / 22050 < 2.0 * 0.985         # the double (<= 1.961 s) stays inside RANGE with margin


def test_stage_b_candidate_part():
    import stage_b as B
    det = {"x same rung": {"R0": True, "B0": True},
           "accent 2 result": {"R0": {"period_not_double": True}, "B0": {"period_not_double": False}}}
    assert B.candidate_part(det, "R0") and not B.candidate_part(det, "B0")


def test_stage_b_strict_c0_parts():
    import stage_b as B
    assert not B.c06b_ok({}) and not B.c06c_ok({}) and not B.c06c_ok({"testable_variants": 0})
    ok6b, det6b = checks.c06b()
    ok6c, det6c = checks.c06c()
    assert B.c06b_ok(det6b, "R0") and B.c06c_ok(det6c, "R0")
    assert not B.c06c_ok(det6c, "B0")                 # the known B0 defect (journal, C0.6c outcome)
    bad = json_copy(det6b)
    bad["0.5 s, on frame"]["lag_exact"] = False
    assert not B.c06b_ok(bad, "R0")


def json_copy(d):
    import json
    return json.loads(json.dumps(d, default=float))
