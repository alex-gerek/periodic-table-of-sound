"""Checks of the design principle of ladder v3 (journal step 2026-11-30-ladder-004), on development signals only.

    python -m pytest experiments/2026-11-30_ladder_v3/test_ladder_v3.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
for p in (os.path.dirname(EXP), HERE, os.path.join(EXP, "2026-11-12_beat_level")):
    sys.path.insert(0, p)

import bench as B           # noqa: E402
import generators as G      # noqa: E402
import ladder_v3 as V       # noqa: E402
from pts import ladder as L  # noqa: E402

ALL_ON = {"g": 0.01, "h": (0.02, 2.5), "s": True, "v": True}


def _sig():
    yield B.groove(3)[0], B.SR
    yield B.groove(11)[0], B.SR
    yield G.bars_noacc(7601)[0], G.SR
    yield G.sparse_claps(7803)[0], G.SR
    yield G.sung_tones(7905)[0], G.SR


def _key(levels):
    return [(round(v["tau"], 6), v["step"]) for v in levels]


def test_all_off_is_v1():
    for x, sr in _sig():
        assert _key(V.ladder(x, sr)) == _key(L.ladder(x, sr))


def test_v1_levels_are_kept():
    for x, sr in _sig():
        v1 = set(_key(L.ladder(x, sr)))
        for kw in (ALL_ON, V.FROZEN):
            v3 = V.ladder(x, sr, **kw)
            assert v1 <= set(_key(v3))
            assert all((v["ext"] is None) == ((round(v["tau"], 6), v["step"]) in v1) for v in v3 if v["role"] != "seed")
