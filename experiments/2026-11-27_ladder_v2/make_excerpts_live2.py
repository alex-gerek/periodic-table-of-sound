"""Cut the blinded tapping excerpts of the new live set (check L of journal step 2026-11-27-ladder-002).

  PTS_TAPPING_DIR=<new output folder> python make_excerpts_live2.py

The live-001 tool, unchanged, pointed at data/material/live2/ and run with seed 20261128 (as the
plan states). One 30 s excerpt per recording, from 30% of its length, never before the music starts.
"""
import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
ROOT = os.path.dirname(EXP)

spec = importlib.util.spec_from_file_location("make_excerpts", os.path.join(EXP, "2026-11-22_live_ladder", "make_excerpts.py"))
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)
M.LIVE = os.path.join(ROOT, "data", "material", "live2")
M.SEED = 20261128

if __name__ == "__main__":
    if os.path.exists(os.path.join(os.environ["PTS_TAPPING_DIR"], "key.json")):
        raise SystemExit("key.json exists: the excerpts were already cut")
    M.main()
