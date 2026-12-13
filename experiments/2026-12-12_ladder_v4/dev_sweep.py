"""Development sweep of step 2026-12-12-ladder-005 (arms, constraints and selection rule fixed in the
journal before this file was written). NOT RUN before review and the owner's agreement.

Arms: A0 = v1 + H, A1 = + D, A2 = + Fv, A3 = + D + Fv; v1 (pts/ladder.py) beside them.
Sets (all development): live set 1 (16 labelled excerpts; C0.3 hashes against its key), dev negatives
2000-2119, N 4000-4119 (reported only), free rhythm 4200-4319 and 4400-4519, dev grooves 0-199,
clicks 7000-7599, J 8000-8299, bars 7600-7799, claps 7800-7899, tones 7900-7999, between-frames
pulses 4600-4799.
Check set L is sealed: a guard refuses any path into it, in this process and in every worker (C0.5).

    PTS_TAPPING_DIR=D:/PTS_data/tapping_live python dev_sweep.py dev [workers]
"""
import collections
import hashlib
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
ROOT = os.path.dirname(EXP)
V3DIR = os.path.join(EXP, "2026-11-30_ladder_v3")
LEVEL = os.path.join(EXP, "2026-12-12_reference_level")
for p in (ROOT, EXP, HERE, LEVEL, V3DIR, os.path.join(EXP, "2026-11-12_beat_level"),
          os.path.join(EXP, "2026-11-12_periodicity_confirmation"), os.path.join(EXP, "2026-11-13_metrical_ladder")):
    if p not in sys.path:
        sys.path.insert(0, p)

SYNTH = ("click", "jit", "bars", "claps", "tones", "bf")
FREE_SEEDS = list(range(4200, 4320)) + list(range(4400, 4520))
MAX_DEV_NEG, MAX_FREE = 2, 4


def _load(name, path):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def guard():
    import stage_a as A           # level-001's path guard (refuses tapping_live2 and material/live2)
    A.install_guard()


def signal(kind, key, payload):
    """(x, sr, target_s or None, desc)."""
    if kind == "bf":
        import generators_v4 as G4
        x, sr, beat, d = G4.between_frames(key)
        return x, sr, beat, d
    if kind in ("free", "nneg"):
        if kind == "free":
            import generators as G3
            x, sr, d = G3.free_rhythm(key)
            return x, sr, None, d
        x, sr, fam = _load("holdout_v2", os.path.join(EXP, "2026-11-27_ladder_v2", "holdout.py")).negative(key)
        return x, sr, None, {"family": fam}
    DS3 = _load("dev_sweep_v3", os.path.join(V3DIR, "dev_sweep.py"))
    return DS3.signal(kind, key, payload)


def run_arms(x, sr):
    """v1 and every arm on one signal: levels, info, and the C0.2 check."""
    from pts import ladder as L
    import ladder_v4 as V
    import checks_v4 as K
    v1 = L.ladder(x, sr)
    out = {"v1": {"levels": [{"tau": float(v["tau"]), "step": v["step"], "role": v["role"], "ext": None} for v in v1]}}
    for a, kw in V.ARMS.items():
        info = {}
        lv = V.ladder(x, sr, info=info, **kw)
        out[a] = {"levels": [{"tau": float(v["tau"]), "step": v["step"], "role": v["role"], "ext": v["ext"]} for v in lv],
                  "info": info, "c02": K.kept_v1(v1, lv)}
    return out


def job(item):
    guard()
    kind, key, payload = item
    x, sr, target, d = signal(kind, key, payload)
    d = dict(d)
    d["target"] = target
    return kind, key, d, run_arms(x, sr)


def on(levels, beats):
    from pts.ladder import on_ladder
    return any(on_ladder(levels, b) is not None for b in beats)


def seed_counts(rows, arm):
    """B2-style counts on between-frames pulses: seed = beat, seed = double (v1: its ladder's seed)."""
    import ladder_v4 as V
    n_beat = n_double = 0
    for r in rows:
        beat = r["desc"]["target"]
        if arm == "v1":
            s = next((v["tau"] for v in r["out"]["v1"]["levels"] if v["role"] == "seed"), None)
        else:
            s = V.b2_seed(r["out"][arm]["info"])
        n_beat += V.near(s, beat)
        n_double += V.near(s, 2 * beat)
    return n_beat, n_double


def c02_violations(res, arms):
    """C0.2 per arm: the signals on which the arm lost a v1 level."""
    return {a: sorted(f"{k}:{r['key']}" for k in res for r in res[k] if not r["out"][a]["c02"]) for a in arms}


def summarise(res, arms):
    E = _load("evaluate13", os.path.join(EXP, "2026-11-13_metrical_ladder", "evaluate.py"))
    S = {}
    for a in ["v1"] + arms:
        lv = lambda r: r["out"][a]["levels"]
        g = E.score([(lv(r), r["desc"]["beat"], r["desc"]["desc"]) for r in res["groove"]])
        s = {"groove_coverage": g["coverage"], "groove_median_size": g["median_size"], "groove_meter": g["meter_acc"],
             "groove_meter_baseline": g["meter_baseline"],
             "neg_nonempty": sum(bool(lv(r)) for r in res["neg"]),
             "nneg_nonempty": sum(bool(lv(r)) for r in res["nneg"]),
             "free_nonempty": sum(bool(lv(r)) for r in res["free"]),
             "live_on": sorted(r["key"] for r in res["live"] if on(lv(r), r["desc"]["beats_s"]))}
        for k in SYNTH:
            s[k + "_on"] = sum(on(lv(r), [r["desc"]["target"]]) for r in res[k])
        s["synth_on"] = sum(s[k + "_on"] for k in SYNTH)
        s["bf_seed_beat"], s["bf_seed_double"] = seed_counts(res["bf"], a)
        S[a] = s
    v1_live = set(S["v1"]["live_on"])
    for a in arms:
        s = S[a]
        s["live_lost"] = sorted(v1_live - set(s["live_on"]))
        s["live_added"] = sorted(set(s["live_on"]) - v1_live)
        s["synth_added"] = s["synth_on"] - S["v1"]["synth_on"]
        s["constraints"] = bool(s["groove_coverage"] >= 0.95 and s["groove_median_size"] <= 5 and s["groove_meter"] >= 0.70
                                and s["groove_meter"] > s["groove_meter_baseline"] and s["neg_nonempty"] <= MAX_DEV_NEG
                                and s["free_nonempty"] <= MAX_FREE and not s["live_lost"])
    return S


def select(S, arms):
    """Most dev live tracks on, then most synthetic signals on, then fewer parts (A0, A1, A2, A3)."""
    q = [a for a in arms if S[a]["constraints"]]
    if not q:
        return None
    return max(q, key=lambda a: (len(S[a]["live_on"]), S[a]["synth_on"], -arms.index(a)))


def main():
    from runlog import run_folder
    from pts.stats import rate_text
    import ladder_v4 as V
    import checks_v4 as K
    import stage_a as A
    guard()
    label = sys.argv[1] if len(sys.argv) > 1 else "dev"
    workers = int(sys.argv[2]) if len(sys.argv) > 2 else max(1, (os.cpu_count() or 2) - 1)
    arms = list(V.ARMS)
    data = os.environ["PTS_TAPPING_DIR"]
    with run_folder(__file__, label) as run:
        t0 = time.time()
        c0 = {}
        # C0.3: live set 1 excerpts against their key
        keyd = {t["id"]: t for t in json.load(open(os.path.join(data, "key.json"), encoding="utf-8"))["tracks"]}
        live = [("live", k, p) for _, k, p in _load("dev_sweep_v2", os.path.join(EXP, "2026-11-27_ladder_v2", "dev_sweep.py")).live_items(data)]
        bad = [k for _, k, p in live if hashlib.sha256(open(p["path"], "rb").read()).hexdigest() != keyd[k]["sha256"]]
        c0["C0.3_live1_hashes"] = {"passed": not bad, "bad": bad, "n": len(live)}
        # C0.4: D on the C0.6b / C0.6c signals
        ok4, det4 = K.c04()
        c0["C0.4"] = {"passed": ok4, "details": det4}
        print("C0.3", not bad, "C0.4", ok4, flush=True)
        if bad or not ok4:
            json.dump({"valid": False, "c0": c0}, open(os.path.join(run.path, "results.json"), "w", encoding="utf-8"), indent=1, default=float)
            raise SystemExit("a C0 check failed; no metric is read from this run")
        items = (live + [("neg", s, None) for s in range(2000, 2120)] + [("nneg", s, None) for s in range(4000, 4120)]
                 + [("free", s, None) for s in FREE_SEEDS] + [("bf", s, None) for s in range(4600, 4800)]
                 + [("groove", s, None) for s in range(0, 200)] + [("bars", s, None) for s in range(7600, 7800)]
                 + [("claps", s, None) for s in range(7800, 7900)] + [("tones", s, None) for s in range(7900, 8000)]
                 + [("jit", s, None) for s in range(8000, 8300)] + [("click", s, None) for s in range(7000, 7600)])
        res = collections.defaultdict(list)
        with ProcessPoolExecutor(workers) as ex:
            for i, (kind, key, d, out) in enumerate(ex.map(job, items, chunksize=2)):
                res[kind].append({"key": key, "desc": d, "out": out})
                if (i + 1) % 100 == 0:
                    print(f"{i + 1}/{len(items)} done ({time.time() - t0:.0f} s)", flush=True)
        # C0.1 on the dev grooves 0-9 and the dev live excerpts (bitwise in levels), and C0.2, before any metric
        import soundfile as sf
        import bench as B
        sigs = [(f"groove {s}", B.groove(s)[0], B.SR) for s in range(10)]
        for _, k, p in live:
            x, sr = sf.read(p["path"])
            sigs.append((k, A.mono(x), sr))
        ok1, det1 = K.c01(sigs)
        c0["C0.1"] = {"passed": ok1, "details": det1}
        c02 = c02_violations(res, arms)
        c0["C0.2"] = {"passed": not any(c02.values()), "violations": c02}
        c0["C0.5_sealed_paths_refused"] = {"passed": True, "note": "guard installed in the main process and every worker"}
        if not (ok1 and c0["C0.2"]["passed"]):
            json.dump({"valid": False, "c0": c0, "arms": V.ARMS, "results": res,
                       "invalid": "a C0 check failed: no metric is read and no arm is selected"},
                      open(os.path.join(run.path, "results.json"), "w", encoding="utf-8"), indent=1, default=float)
            raise SystemExit("C0.1 or C0.2 failed; evidence saved, no metric computed")
        valid = True
        S = summarise(res, arms)
        chosen = select(S, arms) if valid else None
        n = {k: len(res[k]) for k in res}
        lines = [f"# Ladder v4, development sweep ({label})", "", f"Run `{os.path.basename(run.path)}`, {time.time() - t0:.0f} s. "
                 f"C0: " + ", ".join(f"{k} {'passed' if v['passed'] else 'FAILED'}" for k, v in c0.items()) + ".", "",
                 "| Arm | Grooves cov / size / meter (base) | Dev neg | Free rhythm | N (reported) | Live on | added | lost | Clicks | J | Bars | Claps | Tones | Between frames | BF seed = beat / double | Synth added | Constraints |",
                 "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for a in ["v1"] + arms:
            s = S[a]
            lines.append(f"| {a} | {s['groove_coverage']:.3f} / {s['groove_median_size']:.0f} / {s['groove_meter']:.3f} ({s['groove_meter_baseline']:.3f}) | "
                         f"{rate_text(s['neg_nonempty'], n['neg'])} | {rate_text(s['free_nonempty'], n['free'])} | {rate_text(s['nneg_nonempty'], n['nneg'])} | "
                         f"{len(s['live_on'])}/{n['live']} | {', '.join(s.get('live_added', [])) or '—'} | {', '.join(s.get('live_lost', [])) or '—'} | "
                         f"{s['click_on']}/{n['click']} | {s['jit_on']}/{n['jit']} | {s['bars_on']}/{n['bars']} | {s['claps_on']}/{n['claps']} | "
                         f"{s['tones_on']}/{n['tones']} | {s['bf_on']}/{n['bf']} | {s['bf_seed_beat']} / {s['bf_seed_double']} | "
                         f"{s.get('synth_added', 0):+d} | {('yes' if s['constraints'] else 'no') if a != 'v1' else '—'} |")
        lines += ["", f"**Selection rule:** {'arm ' + chosen + ' is chosen' if chosen else ('no arm meets the constraints: negative result, L stays sealed' if valid else 'run invalid (a C0 check failed)')}.", ""]
        neg = [(k, r["key"], r["desc"].get("family"), a, [round(60 / v["tau"], 1) for v in r["out"][a]["levels"]])
               for k in ("neg", "free", "nneg") for r in res[k] for a in arms if r["out"][a]["levels"]]
        lines += ["Non-empty ladders on negatives: " + ("; ".join(f"{k} {s} ({f}) {a}: {b}" for k, s, f, a, b in neg) or "none") + "."]
        md = "\n".join(lines) + "\n"
        print(md)
        open(os.path.join(run.path, "results.md"), "w", encoding="utf-8").write(md)
        json.dump({"valid": valid, "c0": c0, "arms": V.ARMS, "summary": S, "chosen": chosen, "results": res,
                   "opened_files_count": len(A.OPENED)},
                  open(os.path.join(run.path, "results.json"), "w", encoding="utf-8"), indent=1, default=float)


if __name__ == "__main__":
    main()
