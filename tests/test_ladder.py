"""Metrical ladder (issue #29): the levels of a pulse and their groupings.

The ladder went into pts after the held-out check (journal step 2026-11-13-ladder-001). The
evaluated copy stays in experiments/2026-11-13_metrical_ladder/ladder.py, and the last test
checks that the two agree.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "experiments", "2026-11-12_beat_level"))
sys.path.insert(0, os.path.dirname(HERE))
import bench as B             # noqa: E402
from pts import ladder as L   # noqa: E402

SR = B.SR


def clicks(beat, accent_every, dur=30.0, accent=1.6, seed=0):
    """A kick on every beat, louder on every accent_every-th beat (0: all equal)."""
    rng = np.random.default_rng(seed)
    k = B._kick(rng)
    x = np.zeros(int(dur * SR) + SR)
    for i in range(int(dur / beat)):
        B._place(x, i * beat, k, accent if accent_every and i % accent_every == 0 else 1.0)
    return x[: int(dur * SR)] + 1e-3 * rng.standard_normal(int(dur * SR))


def taus(levels):
    return [lv["tau"] for lv in levels]


def test_three_four_groups_by_three():
    lv = L.ladder(clicks(0.5, 3), SR)
    i = L.on_ladder(lv, 0.5)
    assert i is not None
    assert i + 1 < len(lv) and lv[i + 1]["step"] == 3
    assert L.on_ladder(lv, 1.0) is None


def test_four_four_groups_by_two():
    lv = L.ladder(clicks(0.5, 4), SR)
    i = L.on_ladder(lv, 0.5)
    assert i is not None
    assert i + 1 < len(lv) and lv[i + 1]["step"] == 2
    assert L.on_ladder(lv, 1.5) is None


def test_equal_clicks_have_no_grouping():
    lv = L.ladder(clicks(0.5, 0), SR)
    assert L.on_ladder(lv, 0.5) is not None
    assert all(v["role"] != "grouping" for v in lv)


def test_noise_has_an_empty_ladder():
    rng = np.random.default_rng(3)
    assert L.ladder(rng.standard_normal(30 * SR), SR) == []


def test_ladder_is_ordered_and_related():
    lv = L.ladder(clicks(0.4, 4), SR)
    t = taus(lv)
    assert t == sorted(t)
    assert len(t) >= 2
    for j in range(len(lv) - 1):
        k = lv[j + 1]["step"] if lv[j + 1]["role"] == "grouping" else lv[j]["step"]
        assert abs(t[j + 1] / t[j] / k - 1) < 0.03


def test_core_matches_the_evaluated_copy():
    import importlib.util
    path = os.path.join(os.path.dirname(HERE), "experiments", "2026-11-13_metrical_ladder", "ladder.py")
    spec = importlib.util.spec_from_file_location("ladder_evaluated", path)
    E = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(E)
    for seed in (0, 7, 21):
        x, _, _ = B.groove(seed)
        assert L.ladder(x, SR) == E.ladder(x, SR)


def test_level_p_is_evidence_only():
    """level_p adds a surrogate p to every level and changes nothing else (step 2026-11-27-ladder-003)."""
    x = clicks(0.5, 3)
    plain = L.ladder(x, SR)
    with_p = L.ladder(x, SR, level_p=True, p_k=39)
    assert [{k: v for k, v in lv.items() if k != "p"} for lv in with_p] == plain
    assert all(0.0 < lv["p"] <= 1.0 for lv in with_p)
    assert with_p[[lv["role"] for lv in with_p].index("seed")]["p"] == 1 / 40   # a clear beat sits at the floor


# ---------------------------------------------------------------- reference level (journal step 2026-12-13-level-002)

def _refsel():
    """The frozen R0 of experiments/2026-12-12_reference_level/refsel.py, without importing that module:
    it needs SciPy for rule P, and CI has only NumPy. Its constants and the four functions R0 uses are
    taken from the file's own source text and run as they are (the file itself is left unchanged)."""
    import ast
    import types
    path = os.path.join(os.path.dirname(HERE), "experiments", "2026-12-12_reference_level", "refsel.py")
    tree = ast.parse(open(path, encoding="utf-8").read())
    keep = {"RANGE", "TAU0", "WIDTH_OCT", "FLAG_SHARE", "rungs", "prior", "_flag_by_scores", "rule_r0"}
    body = [n for n in tree.body
            if (isinstance(n, ast.FunctionDef) and n.name in keep)
            or (isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id in keep for t in n.targets))]
    m = types.ModuleType("refsel_r0")
    m.np = np
    exec(compile(ast.Module(body=body, type_ignores=[]), path, "exec"), m.__dict__)
    assert keep <= set(m.__dict__)
    return m


def test_reference_level_equals_the_frozen_rule_r0():
    R = _refsel()
    rng = np.random.default_rng(20261213)
    for _ in range(2000):
        n = int(rng.integers(0, 6))
        levels = [{"tau": float(np.exp(rng.uniform(np.log(0.05), np.log(4.5)))), "role": "division"} for _ in range(n)]
        if rng.random() < 0.3 and levels:                 # exact ties and repeated periods
            levels.append(dict(levels[0]))
        assert L.reference_level(levels) == R.rule_r0(levels)


def test_reference_level_cases():
    assert L.reference_level([]) is None
    assert L.reference_level([{"tau": 0.1}, {"tau": 3.0}]) is None
    r = L.reference_level([{"tau": 0.3}, {"tau": 0.62}, {"tau": 1.24}])
    assert r["tau"] == 0.62 and not r["flag"]
    r = L.reference_level([{"tau": 0.6 * 2 ** 0.5}, {"tau": 0.6 / 2 ** 0.5 * 1.001}])
    assert r["flag"] and r["second"] is not None


def test_reference_level_on_a_ladder():
    x = clicks(0.5, 2)
    lv = L.ladder(x, SR)
    assert abs(L.reference_level(lv)["tau"] - 0.5) < 0.015
