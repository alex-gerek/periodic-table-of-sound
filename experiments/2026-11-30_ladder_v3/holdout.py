"""Held-out checks R, N and F for the frozen ladder v3 (journal step 2026-11-30-ladder-004). Run once.

  R  regression on sets seen before: final grooves (50000-50199), holdout_b, the negatives of 2026-11-12
     (seeds 0-59, 1000-1059), the 12 tapped tracks of 2026-11-13; S1 to S4 of ladder-001
  N  fresh negatives: seeds 4000-4119, the six families of 2026-11-12 in turn; at most 6 non-empty
  F  fresh free-rhythm negatives: seeds 4200-4319 (generators.free_rhythm); at most 6 non-empty
v1 (pts/ladder.py) runs beside v3 on every signal. Check L has its own script (score_L.py).

    PTS_TAPPING_DIR=<2026-11-13 tapping folder> PTS_METRO_STEMS=<Metro stems> python holdout.py final [workers]
"""
import collections
import importlib.util
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
ROOT = os.path.dirname(EXP)
V2 = os.path.join(EXP, "2026-11-27_ladder_v2")
for p in (ROOT, EXP, HERE, os.path.join(EXP, "2026-11-12_beat_level"), os.path.join(EXP, "2026-11-12_periodicity_confirmation"),
          os.path.join(EXP, "2026-11-13_metrical_ladder"), os.path.join(EXP, "2026-11-13_beat_tapping")):
    sys.path.insert(0, p)

ARMS = ("v1", "v3")
N_SEEDS = range(4000, 4120)
F_SEEDS = range(4200, 4320)
R_NEG_SEEDS = list(range(0, 60)) + list(range(1000, 1060))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _ho2():
    return _load("holdout_v2", os.path.join(V2, "holdout.py"))


def run_arm(arm, x, sr):
    import ladder_v3 as V
    if arm == "v1":
        from pts import ladder as L
        return L.ladder(x, sr)
    return V.frozen(x, sr)


def job(item):
    from pts import ladder as L
    kind, key = item
    if kind in ("final", "holdout_b"):
        import bench as B
        import holdout_b as H
        x, beat, d = B.groove(key) if kind == "final" else H.groove_b(key)
        return kind, key, {"beat": beat, "desc": d}, {a: [{"tau": v["tau"], "step": v["step"], "ext": v.get("ext")} for v in run_arm(a, x, B.SR)] for a in ARMS}
    if kind in ("r_neg", "n_neg"):
        x, sr, fam = _ho2().negative(key)
        return kind, key, {"family": fam}, {a: [round(60 / v["tau"], 1) for v in run_arm(a, x, sr)] for a in ARMS}
    if kind == "f_neg":
        import generators as G
        x, sr, d = G.free_rhythm(key)
        return kind, key, d, {a: [round(60 / v["tau"], 1) for v in run_arm(a, x, sr)] for a in ARMS}
    if kind == "tapped":
        import score as T
        x, sr = T.drum_stem(key["name"])
        out = {}
        for a in ARMS:
            lv = run_arm(a, x, sr)
            out[a] = {"on": L.on_ladder(lv, key["beat"]) is not None, "bpm": [round(60 / v["tau"], 1) for v in lv]}
        return kind, key["name"], {"tapped_bpm": round(60 / key["beat"], 1)}, out
    raise ValueError(kind)


def main():
    from runlog import run_folder
    from pts.stats import rate_text
    import bench as B
    import holdout_b as H
    E = _load("evaluate13", os.path.join(EXP, "2026-11-13_metrical_ladder", "evaluate.py"))
    import ladder_v3 as V
    label = sys.argv[1] if len(sys.argv) > 1 else "final"
    workers = int(sys.argv[2]) if len(sys.argv) > 2 else max(1, (os.cpu_count() or 2) - 1)
    items = (_ho2().tapped_items() + [("r_neg", s) for s in R_NEG_SEEDS] + [("n_neg", s) for s in N_SEEDS]
             + [("f_neg", s) for s in F_SEEDS] + [("final", s) for s in B.FINAL_SEEDS] + [("holdout_b", s) for s in H.SEEDS])
    with run_folder(__file__, label) as run:
        print("frozen v3:", json.dumps(V.FROZEN, default=list), flush=True)
        t0 = time.time()
        res = collections.defaultdict(list)
        with ProcessPoolExecutor(workers) as ex:
            for i, (kind, key, d, out) in enumerate(ex.map(job, items, chunksize=2)):
                res[kind].append({"key": key, "desc": d, "out": out})
                if (i + 1) % 50 == 0:
                    print(f"{i + 1}/{len(items)} done ({time.time() - t0:.0f} s)", flush=True)
        S = {}
        for a in ARMS:
            s = {}
            for gs in ("final", "holdout_b"):
                g = E.score([(r["out"][a], r["desc"]["beat"], r["desc"]["desc"]) for r in res[gs]])
                s[gs] = {k: g[k] for k in ("coverage", "median_size", "meter_acc", "meter_baseline")}
                s[gs]["meter_n"] = g["meter_detail"].get("scored", 0)
            s["tapped_on"] = sum(r["out"][a]["on"] for r in res["tapped"])
            s["tapped_n"] = len(res["tapped"])
            s["tapped_median_size"] = float(np.median([len(r["out"][a]["bpm"]) for r in res["tapped"]]))
            s["r_neg_empty"] = sum(not r["out"][a] for r in res["r_neg"])
            s["n_neg_nonempty"] = sum(bool(r["out"][a]) for r in res["n_neg"])
            s["f_neg_nonempty"] = sum(bool(r["out"][a]) for r in res["f_neg"])
            sizes_ok = all(s[gs]["median_size"] <= 5 for gs in ("final", "holdout_b")) and s["tapped_median_size"] <= 5
            meter_ok = all(s[gs]["meter_acc"] >= 0.70 and s[gs]["meter_acc"] > s[gs]["meter_baseline"] for gs in ("final", "holdout_b"))
            s["H1_R"] = bool(all(s[gs]["coverage"] >= 0.95 for gs in ("final", "holdout_b")) and s["tapped_on"] >= 11
                             and sizes_ok and meter_ok and s["r_neg_empty"] >= 0.95 * len(res["r_neg"]))
            s["H2_N"] = bool(s["n_neg_nonempty"] <= 6)
            s["H3_F"] = bool(s["f_neg_nonempty"] <= 6)
            S[a] = s
        lines = ["# Ladder v3, held-out checks R, N, F", "", f"Run `{os.path.basename(run.path)}`, {time.time() - t0:.0f} s. "
                 f"Frozen v3: `{json.dumps(V.FROZEN, default=list)}`.", "", "| | v1 | v3 |", "|---|---|---|"]
        for gs in ("final", "holdout_b"):
            for k, f in (("coverage", "{:.3f}"), ("median_size", "{:.0f}"), ("meter_acc", "{:.3f}")):
                lines.append(f"| R {gs}: {k} | " + " | ".join(f.format(S[a][gs][k]) for a in ARMS) + " |")
            lines.append(f"| R {gs}: meter baseline, n | " + " | ".join(f"{S[a][gs]['meter_baseline']:.3f}, {S[a][gs]['meter_n']}" for a in ARMS) + " |")
        lines += [f"| R tapped tracks on the ladder (median size) | " + " | ".join(f"{S[a]['tapped_on']}/{S[a]['tapped_n']} ({S[a]['tapped_median_size']:.0f})" for a in ARMS) + " |",
                  f"| R negatives empty | " + " | ".join(rate_text(S[a]['r_neg_empty'], len(res['r_neg'])) for a in ARMS) + " |",
                  f"| N fresh negatives non-empty | " + " | ".join(rate_text(S[a]['n_neg_nonempty'], len(res['n_neg'])) for a in ARMS) + " |",
                  f"| F free-rhythm negatives non-empty | " + " | ".join(rate_text(S[a]['f_neg_nonempty'], len(res['f_neg'])) for a in ARMS) + " |",
                  "", f"**v3:** H1 (R) {'holds' if S['v3']['H1_R'] else 'fails'}, H2 (N) {'holds' if S['v3']['H2_N'] else 'fails'}, "
                  f"H3 (F) {'holds' if S['v3']['H3_F'] else 'fails'}. H4 and H5 are scored on check L by score_L.py.", ""]
        nonempty = [(k, r["key"], r["desc"].get("family"), r["out"]["v3"]) for k in ("r_neg", "n_neg", "f_neg") for r in res[k] if r["out"]["v3"]]
        lines += ["Non-empty v3 ladders on negatives: " + ("; ".join(f"{k} seed {s} ({f}): {b}" for k, s, f, b in nonempty) or "none") + "."]
        lines += ["", "Tapped tracks: " + "; ".join(f"{r['key']} {r['desc']['tapped_bpm']}: v1 {r['out']['v1']['bpm']}, v3 {r['out']['v3']['bpm']}" for r in res["tapped"])]
        md = "\n".join(lines) + "\n"
        print(md)
        open(os.path.join(run.path, "results.md"), "w", encoding="utf-8").write(md)
        json.dump({"frozen": V.FROZEN, "summary": S, "results": res}, open(os.path.join(run.path, "results.json"), "w", encoding="utf-8"), indent=1, default=float)


if __name__ == "__main__":
    main()
