"""Held-out run of step 2026-12-12-ladder-005, once, after the freeze (ladder_v4.FROZEN set and committed).
NOT RUN before review and the owner's agreement. Order fixed by clarification 1 (point 4); L is last.

  1. C0: C0.1 (v4 with every component off = v1), C0.4 if D is in the frozen arm;
     level-001's R0 behaviour checks (C0.4, C0.6b, C0.6c, strict gates of stage_b.py) on the v1 ladder (B-v1)
     and on the v4 ladder (B-v4);
  2. level-001's H-B3 on fresh families 9400-9419, for B-v1 and B-v4;
  3. R (ladder-001's S1-S4), N2 5000-5119 (<= 6/120 non-empty), F2 5200-5319 (<= 6/120 non-empty),
     B2 5600-5799 if D is in the frozen arm (three counts, clarifications 1 and 2);
  4. only if everything above holds: check L (taps.json and excerpt hashes first), v1 and v4 once on each
     excerpt; H4, H5; level-001 stage B on v1 (B-v1) and on v4 (B-v4); the joint rule.
Any failure in 1 to 3 stops the run with L sealed; the next decision goes back to the owner.
B0 is v1's seed everywhere: on the v4 ladder a seed that D or Fv found is relabelled before the rules run.

    PTS_TAPPING_DIR=D:/PTS_data/tapping PTS_METRO_STEMS=<Metro stems> PTS_L_DIR=D:/PTS_data/tapping_live2 python holdout.py final [workers]
"""
import builtins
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
          os.path.join(EXP, "2026-11-12_periodicity_confirmation"), os.path.join(EXP, "2026-11-13_metrical_ladder"),
          os.path.join(EXP, "2026-11-13_beat_tapping"), os.path.join(EXP, "2026-11-22_live_ladder")):
    if p not in sys.path:
        sys.path.insert(0, p)

TAPS_SHA = "a70aee2bbdb88451a0bbcdf91ce99f90844c991394a622bb49b1d03b4a2a5aae"
CONTROLS = ("193926__sankalp__carnatic-music-aalap-shankarabharanam.mp3", "161825__xserra__carnatic-violin-alap.mp3")
N2_SEEDS, F2_SEEDS, B2_SEEDS = range(5000, 5120), range(5200, 5320), range(5600, 5800)
R_NEG_SEEDS = list(range(0, 60)) + list(range(1000, 1060))
MAX_N2, MAX_F2, B2_COVER = 6, 6, 0.95
D4_BASE_B = 9400


def _load(name, path):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def guard():
    import stage_a as A
    A.install_guard()


def lift_guard():
    import stage_a as A
    import soundfile as sf
    builtins.open, sf.read, sf.info = A._open, A._sf_read, A._sf_info


def v4(x, sr, info=None):
    import ladder_v4 as V
    return V.frozen(x, sr, info=info)


def b0_view(levels):
    """B0 is the seed of the unchanged v1 ladder (review of f3bba9c): on a v4 ladder only a seed with
    ext None is v1's (v1's rule confirmed it); a seed that H, D or Fv confirmed is relabelled, so that B0
    gives no answer where v1 gives none. R0 and the other rules use every rung."""
    out = []
    for v in levels:
        v = dict(v)
        if v["role"] == "seed" and v.get("ext") is not None:
            v["role"] = "seed-" + v["ext"]
        out.append(v)
    return out


def v4_for_rules(x, sr):
    """The v4 ladder as level-001's rules see it (b0_view)."""
    return b0_view(v4(x, sr))


def ladders(x, sr):
    from pts import ladder as L
    info = {}
    a = L.ladder(x, sr)
    b = v4(x, sr, info)
    return a, b, info


def job(item):
    guard()
    import checks_v4 as K
    kind, key = item
    if kind in ("final", "holdout_b"):
        import bench as B
        import holdout_b as Hb
        x, beat, d = B.groove(key) if kind == "final" else Hb.groove_b(key)
        a, b, _ = ladders(x, B.SR)
        return kind, key, {"beat": beat, "desc": d}, {"v1": _lv(a), "v4": _lv(b), "c02": K.kept_v1(a, b)}
    if kind in ("r_neg", "n_neg"):
        x, sr, fam = _load("holdout_v2", os.path.join(EXP, "2026-11-27_ladder_v2", "holdout.py")).negative(key)
        a, b, _ = ladders(x, sr)
        return kind, key, {"family": fam}, {"v1": _lv(a), "v4": _lv(b), "c02": K.kept_v1(a, b)}
    if kind == "f_neg":
        import generators as G3
        x, sr, d = G3.free_rhythm(key)
        a, b, _ = ladders(x, sr)
        return kind, key, d, {"v1": _lv(a), "v4": _lv(b), "c02": K.kept_v1(a, b)}
    if kind == "b2":
        import generators_v4 as G4
        x, sr, beat, d = G4.between_frames(key)
        a, b, info = ladders(x, sr)
        d = dict(d, beat=beat)
        return kind, key, d, {"v1": _lv(a), "v4": _lv(b), "info": info, "c02": K.kept_v1(a, b)}
    if kind == "tapped":
        import score as T
        x, sr = T.drum_stem(key["name"])
        a, b, _ = ladders(x, sr)
        return kind, key["name"], {"beat": key["beat"]}, {"v1": _lv(a), "v4": _lv(b), "c02": K.kept_v1(a, b)}
    raise ValueError(kind)


def _lv(levels):
    return [{"tau": float(v["tau"]), "step": v["step"], "role": v["role"], "ext": v.get("ext")} for v in levels]


def on(levels, beats):
    from pts.ladder import on_ladder
    return any(on_ladder(levels, b) is not None for b in beats)


def score_r(res, E):
    """ladder-001's S1-S4 as in ladder-004's H1 (R), for v1 and v4."""
    import numpy as np
    S = {}
    for a in ("v1", "v4"):
        s = {}
        for gs in ("final", "holdout_b"):
            g = E.score([(r["out"][a], r["desc"]["beat"], r["desc"]["desc"]) for r in res[gs]])
            s[gs] = {k: g[k] for k in ("coverage", "median_size", "meter_acc", "meter_baseline")}
        s["tapped_on"] = sum(on(r["out"][a], [r["desc"]["beat"]]) for r in res["tapped"])
        s["tapped_n"] = len(res["tapped"])
        s["tapped_median_size"] = float(np.median([len(r["out"][a]) for r in res["tapped"]]))
        s["r_neg_empty"] = sum(not r["out"][a] for r in res["r_neg"])
        s["n2_nonempty"] = sum(bool(r["out"][a]) for r in res["n_neg"])
        s["f2_nonempty"] = sum(bool(r["out"][a]) for r in res["f_neg"])
        sizes = all(s[gs]["median_size"] <= 5 for gs in ("final", "holdout_b")) and s["tapped_median_size"] <= 5
        meter = all(s[gs]["meter_acc"] >= 0.70 and s[gs]["meter_acc"] > s[gs]["meter_baseline"] for gs in ("final", "holdout_b"))
        s["R"] = bool(all(s[gs]["coverage"] >= 0.95 for gs in ("final", "holdout_b")) and s["tapped_on"] >= 11
                      and sizes and meter and s["r_neg_empty"] >= 0.95 * len(res["r_neg"]))
        s["N2"] = s["n2_nonempty"] <= MAX_N2
        s["F2"] = s["f2_nonempty"] <= MAX_F2
        S[a] = s
    return S


def score_b2(rows):
    """B2 (clarifications 1 and 2): (i) beat on v4's ladder in >= 95%; (ii) v4's seed (D's if confirmed)
    = beat at least as often as v1's seed; (iii) = double less often than v1's (none if v1 has none)."""
    import ladder_v4 as V
    n = len(rows)
    cov = sum(on(r["out"]["v4"], [r["desc"]["beat"]]) for r in rows)
    s1 = [next((v["tau"] for v in r["out"]["v1"] if v["role"] == "seed"), None) for r in rows]
    s4 = [V.b2_seed(r["out"]["info"]) for r in rows]
    beat1 = sum(V.near(s, r["desc"]["beat"]) for s, r in zip(s1, rows))
    beat4 = sum(V.near(s, r["desc"]["beat"]) for s, r in zip(s4, rows))
    dbl1 = sum(V.near(s, 2 * r["desc"]["beat"]) for s, r in zip(s1, rows))
    dbl4 = sum(V.near(s, 2 * r["desc"]["beat"]) for s, r in zip(s4, rows))
    ok = cov >= B2_COVER * n and beat4 >= beat1 and (dbl4 < dbl1 if dbl1 > 0 else dbl4 == 0)
    return {"n": n, "v4_cover": cov, "seed_beat": {"v1": beat1, "v4": beat4}, "seed_double": {"v1": dbl1, "v4": dbl4},
            "holds": bool(ok)}


def l_summary(rows):
    """H4 on verified tracks only (as pre-registered); ambiguous tracks reported apart. H5 on the controls."""
    out = {}
    for status in ("verified", "ambiguous"):
        sel = [r for r in rows if r["label"]["status"] == status]
        on1 = {r["id"] for r in sel if r["v1_on"]}
        on4 = {r["id"] for r in sel if r["v4_on"]}
        out[status] = {"n": len(sel), "v1_on": sorted(on1), "v4_on": sorted(on4), "lost": sorted(on1 - on4)}
    v = out["verified"]
    ctrl = [r for r in rows if r["control"]]
    out["H4"] = bool(len(v["v4_on"]) >= len(v["v1_on"]) + 2 and not v["lost"])
    out["H5"] = bool(len(ctrl) == 2 and all(r["v4_empty"] for r in ctrl))
    out["C0.2"] = all(r["c02"] for r in rows)
    return out


def decide(pre_l, h4, h5, b_v1, b_v4):
    """The joint rule (clarification 1), for a valid run that reached L. Returns (v4_adopted, decision)."""
    v4_adopted = bool(all(pre_l.values()) and h4 and h5)
    if v4_adopted:
        return True, "(a) v4 and the reference-level field" if b_v4 else "(b) v4 only, no reference-level field"
    return False, "(c) v1 kept, reference-level field added" if b_v1 else "(d) nothing adopted"


def main():
    from types import SimpleNamespace
    from runlog import run_folder
    from pts import ladder as L
    import ladder_v4 as V
    import checks_v4 as K
    import refsel as R
    import synth as S
    import checks as C
    import stage_a as A
    import stage_b as SB
    E = _load("evaluate13", os.path.join(EXP, "2026-11-13_metrical_ladder", "evaluate.py"))
    if V.FROZEN is None:
        raise SystemExit("ladder v4 is not frozen; nothing was run")
    guard()
    label = sys.argv[1] if len(sys.argv) > 1 else "final"
    workers = int(sys.argv[2]) if len(sys.argv) > 2 else max(1, (os.cpu_count() or 2) - 1)
    tau0_r2 = json.load(open(SB.STAGE_A, encoding="utf-8"))["R2"]["tau0_all_s"]
    use_d = V.ARMS[V.FROZEN]["d"]
    with run_folder(__file__, label) as run:
        t0 = time.time()
        res_all = {"frozen": V.FROZEN, "arm": V.ARMS[V.FROZEN], "c0": {}, "valid": True, "L_opened": False}

        def save():
            res_all["seconds"] = time.time() - t0
            json.dump(res_all, open(os.path.join(run.path, "results.json"), "w", encoding="utf-8"), indent=1, default=float)

        def stop(why, valid):
            """valid=False: a C0 check failed; the run is invalid, evidence is kept, no decision is taken.
            valid=True: a pre-registered negative result; nothing adopted."""
            res_all["valid"] = valid
            res_all["stopped"] = why
            if valid:
                res_all["decision"] = ("nothing adopted; " + ("L stays sealed; " if not res_all["L_opened"] else "")
                                       + "the next decision goes back to the owner")
            else:
                res_all["decision"] = None
                res_all["invalid"] = "a C0 check failed: no metric is read and no adoption decision is taken"
            print("STOPPED:", why, flush=True)
            save()

        # 1. C0
        import bench as B
        ok1, det1 = K.c01([(f"groove {s}", B.groove(s)[0], B.SR) for s in range(50000, 50010)])
        res_all["c0"]["C0.1"] = {"passed": ok1, "details": det1}
        if use_d:
            ok4, det4 = K.c04()
            res_all["c0"]["C0.4_D"] = {"passed": ok4, "details": det4}
        else:
            ok4 = True
        if not (ok1 and ok4):
            return stop("a C0 check of v4 failed", valid=False)
        gates = {}
        okc04, detc04 = C.c04()
        for name, fn in (("B-v1", L.ladder), ("B-v4", v4_for_rules)):
            _, d6b = C.c06b(tau0_r2=tau0_r2, ladder_fn=fn)
            _, d6c = C.c06c(tau0_r2=tau0_r2, ladder_fn=fn)
            gates[name] = {"C0.4": okc04, "C0.6b_R0": SB.c06b_ok(d6b), "C0.6c_R0": SB.c06c_ok(d6c),
                           "C0.6b_B0": SB.c06b_ok(d6b, "B0"), "C0.6c_B0": SB.c06c_ok(d6c, "B0"),
                           "details": {"c06b": d6b, "c06c": d6c}}
        res_all["c0"]["level001_R0_gates"] = gates
        if not all(g["C0.4"] and g["C0.6b_R0"] and g["C0.6c_R0"] for g in gates.values()):
            return stop("R0 fails a level-001 C0 behaviour check (B-v1 or B-v4)", valid=False)
        print(f"C0 done ({time.time() - t0:.0f} s)", flush=True)

        # 2. H-B3 on fresh families, B-v1 and B-v4
        res_all["H_B3"] = {}
        for name, fn in (("B-v1", L.ladder), ("B-v4", v4_for_rules)):
            sw = SB.sweeps(R, S, SimpleNamespace(ladder=fn), A, D4_BASE_B, tau0_r2)
            hb3 = sw["R0"]["families_with_flipback"] <= sw["B0"]["families_with_flipback"] + 1
            res_all["H_B3"][name] = {"holds": bool(hb3), "sweeps": sw}
            print(name, "H-B3", hb3, f"({time.time() - t0:.0f} s)", flush=True)
        if not all(v["holds"] for v in res_all["H_B3"].values()):
            return stop("H-B3 fails for B-v1 or B-v4", valid=True)

        # 3. R, N2, F2, B2
        items = (_load("holdout_v2", os.path.join(EXP, "2026-11-27_ladder_v2", "holdout.py")).tapped_items()
                 + [("r_neg", s) for s in R_NEG_SEEDS] + [("n_neg", s) for s in N2_SEEDS] + [("f_neg", s) for s in F2_SEEDS]
                 + [("final", s) for s in B.FINAL_SEEDS] + [("holdout_b", s) for s in _holdout_b_seeds()]
                 + ([("b2", s) for s in B2_SEEDS] if use_d else []))
        res = collections.defaultdict(list)
        with ProcessPoolExecutor(workers) as ex:
            for i, (kind, key, d, out) in enumerate(ex.map(job, items, chunksize=2)):
                res[kind].append({"key": key, "desc": d, "out": out})
                if (i + 1) % 50 == 0:
                    print(f"{i + 1}/{len(items)} done ({time.time() - t0:.0f} s)", flush=True)
        c02 = sorted(f"{k}:{r['key']}" for k in res for r in res[k] if not r["out"]["c02"])
        res_all["c0"]["C0.2"] = {"passed": not c02, "violations": c02}
        res_all["results"] = res
        if c02:
            return stop("C0.2 failed: v4 lost a v1 level", valid=False)
        Sr = score_r(res, E)
        res_all["R_N2_F2"] = Sr
        checks_pre = {"R": Sr["v4"]["R"], "N2": Sr["v4"]["N2"], "F2": Sr["v4"]["F2"]}
        if use_d:
            res_all["B2"] = score_b2(res["b2"])
            checks_pre["B2"] = res_all["B2"]["holds"]
        res_all["pre_L"] = checks_pre
        print("pre-L checks", checks_pre, f"({time.time() - t0:.0f} s)", flush=True)
        if not all(checks_pre.values()):
            return stop("a held-out check before L fails: " + ", ".join(k for k, v in checks_pre.items() if not v), valid=True)

        # 4. L
        lift_guard()
        res_all["L_opened"] = True
        ldir = os.environ["PTS_L_DIR"]
        sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
        if sha(os.path.join(ldir, "taps.json")) != TAPS_SHA:
            return stop("taps.json hash differs", valid=False)
        key = json.load(open(os.path.join(ldir, "key.json"), encoding="utf-8"))["tracks"]
        bad = [k["id"] for k in key if sha(os.path.join(ldir, "audio", k["id"] + ".wav")) != k["sha256"]]
        res_all["c0"]["C0.3_L_hashes"] = {"passed": not bad, "bad": bad}
        if bad:
            return stop(f"excerpt hashes differ: {bad}", valid=False)
        taps = json.load(open(os.path.join(ldir, "taps.json"), encoding="utf-8"))
        SL = _load("score_live", os.path.join(EXP, "2026-11-22_live_ladder", "score_live.py"))
        import soundfile as sf
        rows, tracks = [], {"B-v1": [], "B-v4": []}
        for k in key:
            x, sr = sf.read(os.path.join(ldir, "audio", k["id"] + ".wav"))
            x = A.mono(x)
            lab = SL.label(taps.get(k["id"], {}))
            a, b, info = ladders(x, sr)
            row = {"id": k["id"], "name": k["name"], "label": lab, "control": k["name"] in CONTROLS,
                   "v1": _lv(a), "v4": _lv(b), "info": info, "c02": K.kept_v1(a, b)}
            for arm, lv in (("v1", a), ("v4", b)):
                row[arm + "_empty"] = not lv
                if lab["status"] in ("verified", "ambiguous"):
                    row[arm + "_on"] = on(lv, lab["beats_s"])
            rows.append(row)
            for name, lv in (("B-v1", a), ("B-v4", b0_view(b))):
                t = {"set": "L", "id": k["id"], "name": k["name"], "label": lab, "levels": lv,
                     "ladder_tau": [v["tau"] for v in lv], "beats": lab.get("beats_s", []), "info": R.rung_info(lv, x, sr)}
                t["covered"] = bool(t["beats"]) and A.covered(t)
                tracks[name].append(t)
            print(k["id"], lab["status"], "v1", A.bpm_list(a), "v4", A.bpm_list(b), flush=True)
        ls = l_summary(rows)
        res_all["L"] = dict(ls, rows=rows)
        res_all["c0"]["C0.2_L"] = {"passed": ls["C0.2"]}
        if not ls["C0.2"]:
            return stop("C0.2 failed on L: v4 lost a v1 level", valid=False)
        h4, h5 = ls["H4"], ls["H5"]
        stageb = {}
        for name in ("B-v1", "B-v4"):
            vt = [t for t in tracks[name] if t["label"]["status"] == "verified"]
            M = {}
            for rule in R.RULES:
                rr = A.score_tracks(R, vt, rule, lambda t, rule=rule: tau0_r2 if rule == "R2" else R.TAU0)
                M[rule] = {"summary": A.summarise(rr), "rows": rr}
            b0, r0 = M["B0"]["summary"], M["R0"]["summary"]
            n_cov = sum(t["covered"] for t in vt)
            hb1 = n_cov > 0 and r0["M1_hits"] >= 0.70 * n_cov and r0["M1_hits"] >= b0["M1_hits"]
            hb2 = r0["M2_hits"] >= b0["M2_hits"]
            stageb[name] = {"coverage": f"{n_cov}/{len(vt)}", "M": M, "H_B1": bool(hb1), "H_B2": bool(hb2),
                            "H_B3": res_all["H_B3"][name]["holds"], "holds": bool(hb1 and hb2 and res_all["H_B3"][name]["holds"])}
        res_all["stage_B"] = stageb
        v4_adopted, dec = decide(checks_pre, h4, h5, stageb["B-v1"]["holds"], stageb["B-v4"]["holds"])
        res_all["v4_adopted"] = bool(v4_adopted)
        res_all["decision"] = dec
        save()
        print(json.dumps({"pre_L": checks_pre, "H4": h4, "H5": h5, "verified": {k: (len(v) if isinstance(v, list) else v) for k, v in ls["verified"].items()},
                          "ambiguous (reported)": {k: (len(v) if isinstance(v, list) else v) for k, v in ls["ambiguous"].items()},
                          "stage_B": {n: {k: v for k, v in s.items() if k != "M"} | {"M1/M2": {r: (s["M"][r]["summary"]["M1"], s["M"][r]["summary"]["M2"]) for r in R.RULES}}
                                      for n, s in stageb.items()},
                          "decision": dec}, indent=1, default=float))


def _holdout_b_seeds():
    import holdout_b as Hb
    return Hb.SEEDS


if __name__ == "__main__":
    main()
