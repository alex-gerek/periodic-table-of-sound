"""Run C0.6b once, alone (step 2026-12-12-level-001, after the second assistant's review of stage A).

  python c06b.py

Synthetic only. R2 uses the tau0 fitted in stage A run 20261212T184219Z-stageA-b38183c3cb74.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
from runlog import run_folder   # noqa: E402
import checks                  # noqa: E402

STAGE_A = os.path.join(HERE, "runs", "20261212T184219Z-stageA-b38183c3cb74", "results.json")

with run_folder(__file__, "c06b") as run:
    tau0 = json.load(open(STAGE_A, encoding="utf-8"))["R2"]["tau0_all_s"]
    ok, det = checks.c06b(tau0_r2=tau0)
    det["R2_tau0_s"] = tau0
    print(json.dumps({"passed": ok, **det}, indent=1, default=float), flush=True)
    json.dump({"passed": ok, "details": det}, open(os.path.join(run.path, "results.json"), "w", encoding="utf-8"),
              indent=1, default=float)
