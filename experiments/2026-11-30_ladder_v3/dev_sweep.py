"""Development sweep for ladder v3 (journal step 2026-11-30-ladder-004; selection rule fixed there).

Arms: v1, and each extension alone on top of v1 at each grid setting. With "combo", only v1 and the
combination given as JSON (the second stage of the selection rule).
Sets (all development): live-001 excerpts (16 labelled), negatives 2000-2119, dev grooves 0-199,
clicks 7000-7599, J 8000-8299, bars without accent 7600-7799, sparse claps 7800-7899, sung tones 7900-7999.

    PTS_TAPPING_DIR=<tapping_live folder> python dev_sweep.py dev [workers]
    PTS_TAPPING_DIR=<tapping_live folder> python dev_sweep.py combo [workers] '{"g": 0.01, "h": [0.02, 2.5]}'
"""
import collections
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
for p in (ROOT, EXP, V2, HERE, os.path.join(EXP, "2026-11-12_beat_level"), os.path.join(EXP, "2026-11-12_periodicity_confirmation"),
          os.path.join(EXP, "2026-11-13_metrical_ladder")):
    sys.path.insert(0, p)
# ladder-002's helpers (click and jitter generators, live loader) are loaded by file path in _ds2 / _ho2,
# because this file has the same name as theirs.

GRID = {"v1": {},
        "G_0.005": {"g": 0.005}, "G_0.01": {"g": 0.01},
        "H_0_3.0": {"h": (0.0, 3.0)}, "H_0_2.5": {"h": (0.0, 2.5)},
        "H_0.02_3.0": {"h": (0.02, 3.0)}, "H_0.02_2.5": {"h": (0.02, 2.5)},
        "S": {"s": True}, "V": {"v": True}}
ORDER = ["G", "H", "S", "V"]
SYNTH = ("click", "jit", "bars", "claps", "tones")


def _load(name, path):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _ds2():
    return _load("dev_sweep_v2", os.path.join(V2, "dev_sweep.py"))


def _ho2():
    return _load("holdout_v2", os.path.join(V2, "holdout.py"))


def signal(kind, key, payload):
    """(x, sr, target_s or None, desc) of one development signal."""
    import generators as G
    if kind == "click":
        x, sr, beat, d = _ds2().click_track(key)
        return x, sr, beat, d
    if kind == "jit":
        x, sr, beat, d = _ho2().jitter_track(key)
        return x, sr, beat, d
    if kind == "bars":
        return G.bars_noacc(key)
    if kind == "claps":
        return G.sparse_claps(key)
    if kind == "tones":
        return G.sung_tones(key)
    if kind == "groove":
        import bench as B
        x, beat, d = B.groove(key)
        return x, B.SR, beat, {"beat": beat, "desc": d}
    if kind == "neg":
        C = _load("conf12", os.path.join(EXP, "2026-11-12_periodicity_confirmation", "run.py"))
        rng = np.random.default_rng(key)
        dur = rng.uniform(20, 40)
        fam = list(C.NEGATIVES)[key % len(C.NEGATIVES)]
        return C.NEGATIVES[fam](rng, dur), C.SR, None, {"family": fam}
    if kind == "live":
        import soundfile as sf
        x, sr = sf.read(payload["path"])
        x = x.mean(axis=1) if x.ndim == 2 else x
        return x, sr, None, {"name": payload["name"], "beats_s": payload["beats_s"]}
    raise ValueError(kind)


def job(item):
    import ladder_v3 as V
    kind, key, payload, arms = item
    x, sr, target, d = signal(kind, key, payload)
    out = {}
    for a, kw in arms.items():
        lv = V.ladder(x, sr, **kw)
        out[a] = [{"tau": float(v["tau"]), "step": v["step"], "ext": v.get("ext")} for v in lv]
    d = {k: v for k, v in d.items()}
    d["target"] = target
    return kind, key, d, out


def on(levels, beats):
    from pts.ladder import on_ladder
    return any(on_ladder(levels, b) is not None for b in beats)


def summarise(res, arms):
    E = _load("evaluate13", os.path.join(EXP, "2026-11-13_metrical_ladder", "evaluate.py"))
    S = {}
    for a in arms:
        g = E.score([(r["out"][a], r["desc"]["beat"], r["desc"]["desc"]) for r in res["groove"]])
        s = {"groove_coverage": g["coverage"], "groove_median_size": g["median_size"], "groove_meter": g["meter_acc"],
             "groove_meter_baseline": g["meter_baseline"],
             "neg_nonempty": sum(bool(r["out"][a]) for r in res["neg"]),
             "live_on": sorted(r["key"] for r in res["live"] if on(r["out"][a], r["desc"]["beats_s"]))}
        for k in SYNTH:
            s[k + "_on"] = sum(on(r["out"][a], [r["desc"]["target"]]) for r in res[k])
        s["synth_on"] = sum(s[k + "_on"] for k in SYNTH)
        s["constraints"] = bool(s["groove_coverage"] >= 0.95 and s["groove_median_size"] <= 5 and s["groove_meter"] >= 0.70
                                and s["groove_meter"] > s["groove_meter_baseline"] and s["neg_nonempty"] <= 2)
        S[a] = s
    v1_live = set(S["v1"]["live_on"])
    for a in arms:
        s = S[a]
        s["live_lost"] = sorted(v1_live - set(s["live_on"]))
        s["live_added"] = sorted(set(s["live_on"]) - v1_live)
        s["synth_added"] = s["synth_on"] - S["v1"]["synth_on"]
        s["constraints"] = s["constraints"] and not s["live_lost"]
    return S


def select(S):
    """The selection rule of ladder-004, first stage: a winning setting per extension."""
    conservative = {"G_0.005": 0, "G_0.01": 1, "H_0_3.0": 0, "H_0.02_3.0": 1, "H_0_2.5": 2, "H_0.02_2.5": 3, "S": 0, "V": 0}
    win = {}
    for ext in ORDER:
        q = [a for a in S if a.split("_")[0] == ext and S[a]["constraints"]
             and (len(S[a]["live_added"]) >= 1 or S[a]["synth_added"] >= 3)]
        if q:
            win[ext] = max(q, key=lambda a: (len(S[a]["live_added"]), S[a]["synth_added"], -conservative[a]))
    return win


def main():
    from runlog import run_folder
    from pts.stats import rate_text
    label = sys.argv[1] if len(sys.argv) > 1 else "dev"
    workers = int(sys.argv[2]) if len(sys.argv) > 2 else max(1, (os.cpu_count() or 2) - 1)
    if label.startswith("combo"):
        kw = json.loads(sys.argv[3])
        if "h" in kw and kw["h"] is not None:
            kw["h"] = tuple(kw["h"])
        arms = {"v1": {}, "v3": kw}
    else:
        arms = GRID
    live = [("live", k, p) for _, k, p in _ds2().live_items(os.environ["PTS_TAPPING_DIR"])]
    items = (live + [("neg", s, None) for s in range(2000, 2120)] + [("groove", s, None) for s in range(0, 200)]
             + [("bars", s, None) for s in range(7600, 7800)] + [("claps", s, None) for s in range(7800, 7900)]
             + [("tones", s, None) for s in range(7900, 8000)] + [("jit", s, None) for s in range(8000, 8300)]
             + [("click", s, None) for s in range(7000, 7600)])
    items = [(k, key, p, arms) for k, key, p in items]
    with run_folder(__file__, label) as run:
        print("arms:", json.dumps(arms, default=list))
        t0 = time.time()
        res = collections.defaultdict(list)
        with ProcessPoolExecutor(workers) as ex:
            for i, (kind, key, d, out) in enumerate(ex.map(job, items, chunksize=2)):
                res[kind].append({"key": key, "desc": d, "out": out})
                if (i + 1) % 100 == 0:
                    print(f"{i + 1}/{len(items)} done ({time.time() - t0:.0f} s)", flush=True)
        S = summarise(res, arms)
        win = select(S) if not label.startswith("combo") else None
        n = {k: len(res[k]) for k in res}
        lines = [f"# Ladder v3, development sweep ({label})", "", f"Run `{os.path.basename(run.path)}`, {time.time() - t0:.0f} s.", "",
                 "| Arm | Grooves cov / size / meter (base) | Dev neg non-empty | Live dev on | added | lost | Clicks | J | Bars (bar on) | Claps | Tones | Synth added | Constraints |",
                 "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for a in arms:
            s = S[a]
            lines.append(f"| {a} | {s['groove_coverage']:.3f} / {s['groove_median_size']:.0f} / {s['groove_meter']:.3f} ({s['groove_meter_baseline']:.3f}) | "
                         f"{rate_text(s['neg_nonempty'], n['neg'])} | {len(s['live_on'])}/{n['live']} | {', '.join(s['live_added']) or '—'} | "
                         f"{', '.join(s['live_lost']) or '—'} | {s['click_on']}/{n['click']} | {s['jit_on']}/{n['jit']} | {s['bars_on']}/{n['bars']} | "
                         f"{s['claps_on']}/{n['claps']} | {s['tones_on']}/{n['tones']} | {s['synth_added']:+d} | {'yes' if s['constraints'] else 'no'} |")
        if win is not None:
            lines += ["", "**First stage of the selection rule, winning setting per extension:** "
                      + (", ".join(f"{e}: {a}" for e, a in win.items()) or "none") + "."]
        lines += ["", "## Live dev tracks (BPM; extension that added a level in brackets)", "",
                  "| Track | Tapped BPM | " + " | ".join(arms) + " |", "|---" * (len(arms) + 2) + "|"]
        for r in sorted(res["live"], key=lambda r: r["key"]):
            cells = []
            for a in arms:
                lv = r["out"][a]
                txt = ", ".join(f"{60 / v['tau']:.1f}" + (f" ({v['ext']})" if v["ext"] else "") for v in lv) or "empty"
                cells.append(("**on** " if on(lv, r["desc"]["beats_s"]) else "") + txt)
            lines.append(f"| {r['key']} {r['desc']['name'][:30]} | {[round(60 / b, 1) for b in r['desc']['beats_s']]} | " + " | ".join(cells) + " |")
        neg = [(r["key"], r["desc"]["family"], a, [round(60 / v["tau"], 1) for v in r["out"][a]]) for r in res["neg"] for a in arms if r["out"][a]]
        lines += ["", "Non-empty ladders on dev negatives: " + ("; ".join(f"seed {k} ({f}) {a}: {b}" for k, f, a, b in neg) or "none") + "."]
        md = "\n".join(lines) + "\n"
        print(md)
        open(os.path.join(run.path, "results.md"), "w", encoding="utf-8").write(md)
        json.dump({"arms": arms, "summary": S, "winners": win, "results": res},
                  open(os.path.join(run.path, "results.json"), "w", encoding="utf-8"), indent=1, default=float)


if __name__ == "__main__":
    main()
