"""Stage A of step 2026-12-12-level-001: development only, run once.

  PTS_TAPPING_DIR=D:/PTS_data/tapping PTS_LIVE_TAPPING_DIR=D:/PTS_data/tapping_live \
  PTS_METRO_STEMS=<metro stems> python stage_a.py

D1 = the tapped studio tracks of 2026-11-13 (ladders on whole drum stems, as in ladder-001);
D2 = live set 1 (ladders on the tapped excerpts, as in live-001); D3 = excerpt pairs of D1 and
D2 (pair list written before any rule runs); D4 = synthetic tempo sweeps, seeds 9000-9019.
Check set L (live set 2) is sealed: every file path is checked, and a path into it stops the run.

Order: guard -> pairs.json -> C0.2 labels -> C0.1 ladders -> C0.4, C0.6 -> rung data for all
sets -> R2 fit -> C0.6 for R2, C0.5, C0.3 -> metrics, gates, selection (only if every C0 holds).
"""
import builtins
import json
import math
import os
import sys
import time

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

SEALED = ("tapping_live2", "material/live2")
OPENED = []


def check_path(p):
    s = str(os.fspath(p)).replace("\\", "/").lower()
    if any(k in s for k in SEALED):
        raise PermissionError(f"check set L is sealed; refused path: {p}")


_open, _sf_read, _sf_info = builtins.open, sf.read, sf.info


def _g_open(file, *a, **k):
    if isinstance(file, (str, bytes, os.PathLike)):
        check_path(file)
        OPENED.append(str(file))
    return _open(file, *a, **k)


def _g_read(file, *a, **k):
    check_path(file)
    OPENED.append(str(file))
    return _sf_read(file, *a, **k)


def _g_info(file, *a, **k):
    check_path(file)
    OPENED.append(str(file))
    return _sf_info(file, *a, **k)


def install_guard():
    builtins.open, sf.read, sf.info = _g_open, _g_read, _g_info


TOL = 0.03
SNAP = (0.25, 1 / 3, 0.5, 1.0, 2.0, 3.0, 4.0, 6.0)
SNAP_TOL = math.log(1.04)
R2_GRID = [0.4 * 2 ** (j / 12) for j in range(20)]           # 0.4 to 1.2 s in 1/12 octave
D4_BASE = 9000
EXCERPT = 30.0
RUNS = {"D1": os.path.join(ROOT, "experiments", "2026-11-13_metrical_ladder", "runs",
                           "20261113T071718Z-tapped-0c5a17c948e5", "results.json"),
        "D2": os.path.join(ROOT, "experiments", "2026-11-22_live_ladder", "runs",
                           "20261127T102058Z-live-64a2df2cc33c", "results.json")}
LIVE = os.path.join(ROOT, "data", "material", "live")


def snap(q):
    if q is None or q <= 0:
        return None
    r = min(SNAP, key=lambda v: abs(math.log(q / v)))
    return r if abs(math.log(q / r)) <= SNAP_TOL else None


def flipbacks(seq):
    """seq: [(tempo index, q)] in rising tempo. Indices where the snapped level falls."""
    out, prev = [], None
    for j, q in seq:
        s = snap(q)
        if s is None:
            continue
        if prev is not None and s < prev:
            out.append(j)
        prev = s
    return out


def near(a, b, tol=TOL):
    return a is not None and b is not None and abs(a / b - 1) <= tol


def mono(x):
    return x.mean(axis=1) if x.ndim == 2 else x


def bpm_list(levels):
    return [round(60 / v["tau"], 1) for v in levels]


def category(q):
    for name, r in (("x2", 2.0), ("x3", 3.0), ("x1/2", 0.5), ("x1/3", 1 / 3)):
        if abs(q / r - 1) <= TOL:
            return name
    return "other"


# ---------------------------------------------------------------- data

def load_sets(T, SL):
    """Labels and audio sources of D1 and D2 (no ladder yet)."""
    d1dir, d2dir = os.environ["PTS_TAPPING_DIR"], os.environ["PTS_LIVE_TAPPING_DIR"]
    out = []
    taps = json.load(open(os.path.join(d1dir, "taps.json"), encoding="utf-8"))
    for k in json.load(open(os.path.join(d1dir, "key.json"), encoding="utf-8"))["tracks"]:
        out.append({"set": "D1", "id": k["id"], "name": k["name"], "label": T.label(taps.get(k["id"], {})),
                    "start_s": k["start_s"]})
    taps = json.load(open(os.path.join(d2dir, "taps.json"), encoding="utf-8"))
    for k in json.load(open(os.path.join(d2dir, "key.json"), encoding="utf-8"))["tracks"]:
        out.append({"set": "D2", "id": k["id"], "name": k["name"], "label": SL.label(taps.get(k["id"], {})),
                    "start_s": k["start_s"], "music_start_s": k["music_start_s"],
                    "excerpt": os.path.join(d2dir, "audio", k["id"] + ".wav")})
    return out


def source(T, tr):
    """The audio the ladder of M1/M2 runs on, and the audio D3 excerpts are cut from."""
    if tr["set"] == "D1":
        x, sr = T.drum_stem(tr["name"])
        return x, sr, x, sr
    x, sr = sf.read(tr["excerpt"])
    full, fsr = sf.read(os.path.join(LIVE, tr["name"]))
    return mono(x), sr, mono(full), fsr


def pair_bounds(tr, n, sr):
    a0 = tr["start_s"]
    a1 = a0 + EXCERPT
    m0 = tr.get("music_start_s", 0.0)
    m1 = n / sr
    if a1 + EXCERPT <= m1:
        b = (a1, a1 + EXCERPT)
    elif a0 - EXCERPT >= m0:
        b = (a0 - EXCERPT, a0)
    else:
        b = None
    return {"A": (a0, a1), "B": b, "music": (m0, m1)}


# ---------------------------------------------------------------- evaluation

def choice(R, info, rule, tau0):
    return R.from_info(info, rule, tau0=tau0 if rule == "R2" else R.TAU0)


def covered(tr):
    return any(near(t, b) for t in tr["ladder_tau"] for b in tr["beats"])


def fit_tau0(R, tracks):
    """R2: the grid value with the most M1 hits on the given covered tracks; ties to the value
    nearest 0.6 s (log), then the smaller."""
    best = None
    for g in R2_GRID:
        hits = sum(any(near(choice(R, t["info"], "R2", g)["tau"], b) for b in t["beats"]) for t in tracks)
        key = (hits, -abs(math.log2(g / R.TAU0)), -g)
        if best is None or key > best[0]:
            best = (key, g)
    return best[1]


def score_tracks(R, tracks, rule, tau0_for):
    rows = []
    for t in tracks:
        c = choice(R, t["info"], rule, tau0_for(t)) if t["info"]["rungs"] or rule == "B0" else None
        if rule == "B0" and t["info"]["seed"] is None:
            c = None
        hit = c is not None and any(near(c["tau"], b) for b in t["beats"])
        top2 = hit or (c is not None and c["second"] is not None and any(near(c["second"], b) for b in t["beats"]))
        q = c["tau"] / t["beats"][0] if c else None
        rows.append({"id": t["id"], "set": t["set"], "name": t["name"], "covered": t["covered"],
                     "tapped_bpm": [round(60 / b, 2) for b in t["beats"]],
                     "chosen_bpm": round(60 / c["tau"], 2) if c else None,
                     "second_bpm": round(60 / c["second"], 2) if c and c["second"] else None,
                     "flag": bool(c and c["flag"]), "reason": c["reason"] if c else "empty ladder",
                     "hit": hit, "top2": top2, "miss": None if (hit or c is None) else category(q)})
    return rows


def summarise(rows):
    cov = [r for r in rows if r["covered"]]
    nonempty = [r for r in rows if r["chosen_bpm"] is not None]
    misses = {}
    for r in rows:
        if r["miss"]:
            misses[r["miss"]] = misses.get(r["miss"], 0) + 1
    return {"M1": f"{sum(r['hit'] for r in cov)}/{len(cov)}", "M1_hits": sum(r["hit"] for r in cov),
            "M2": f"{sum(r['hit'] for r in rows)}/{len(rows)}", "M2_hits": sum(r["hit"] for r in rows),
            "M3_misses": misses, "M4_top2": f"{sum(r['top2'] for r in rows)}/{len(rows)}",
            "flags": f"{sum(r['flag'] for r in nonempty)}/{len(nonempty)}",
            "flag_rate": (sum(r["flag"] for r in nonempty) / len(nonempty)) if nonempty else 0.0}


def main():
    install_guard()
    from runlog import run_folder                                     # noqa: E402
    from pts import ladder as L                                       # noqa: E402
    import refsel as R                                                # noqa: E402
    import synth as S                                                 # noqa: E402
    import checks                                                     # noqa: E402
    sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-13_beat_tapping"))
    import score as T                                                 # noqa: E402
    sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-22_live_ladder"))
    import score_live as SL                                           # noqa: E402

    with run_folder(__file__, "stageA") as run:
        t0 = time.time()
        res = {"c0": {}, "valid": True}

        def fail(name, det):
            res["c0"][name] = {"passed": False, "details": det}
            res["valid"] = False

        def dump():
            res["opened_files"] = sorted(set(OPENED))
            json.dump(res, _open(os.path.join(run.path, "results.json"), "w", encoding="utf-8"), indent=1,
                      default=float)

        tracks = load_sets(T, SL)
        # C0.0 inputs: every D2 excerpt matches the SHA-256 in its key (added after the crashed run
        # 20261212T184110Z, which found track_11.wav empty)
        import hashlib
        d2key = {k["id"]: k for k in json.load(open(os.path.join(os.environ["PTS_LIVE_TAPPING_DIR"], "key.json"),
                                                      encoding="utf-8"))["tracks"]}
        bad = [tr["id"] for tr in tracks if tr["set"] == "D2"
               and hashlib.sha256(open(tr["excerpt"], "rb").read()).hexdigest() != d2key[tr["id"]]["sha256"]]
        res["c0"]["C0.0_inputs"] = {"passed": not bad, "details": bad}
        if bad:
            fail("C0.0_inputs", bad)
            print("INVALID: input hashes differ", bad, flush=True)
            dump()
            return
        audio = {}
        pairs = []
        for tr in tracks:
            x, sr, full, fsr = source(T, tr)
            audio[tr["id"] + tr["set"]] = (x, sr, full, fsr)
            pb = pair_bounds(tr, len(full), fsr)
            pairs.append({"set": tr["set"], "id": tr["id"], "name": tr["name"], **pb,
                          "source": "drum stem" if tr["set"] == "D1" else "full recording"})
        json.dump(pairs, _open(os.path.join(run.path, "pairs.json"), "w", encoding="utf-8"), indent=1)
        print(f"pairs written: {sum(p['B'] is not None for p in pairs)} eligible of {len(pairs)}", flush=True)

        # C0.2 labels
        saved = {k: json.load(open(v, encoding="utf-8")) for k, v in RUNS.items()}
        d1_saved = {r["track"]: r for r in saved["D1"]["tracks"]}
        d2_saved = {r["id"]: r for r in saved["D2"]["rows"]}
        bad = []
        for tr in tracks:
            lab = tr["label"]
            if tr["set"] == "D1":
                s = d1_saved.get(tr["name"])
                if (lab["status"] == "verified") != (s is not None) or (s and abs(60 / lab["beats_s"][0] / s["tapped_bpm"] - 1) > 1e-9):
                    bad.append(tr["id"] + " D1")
            else:
                s = d2_saved[tr["id"]]["label"]
                if s["status"] != lab["status"] or any(abs(a - b) > 1e-9 for a, b in zip(s.get("beats_s", []), lab.get("beats_s", []))):
                    bad.append(tr["id"] + " D2")
        res["c0"]["C0.2_labels"] = {"passed": not bad, "details": bad}
        if bad:
            fail("C0.2_labels", bad)

        # C0.1 ladders reproduce the saved ones
        bad = []
        for tr in tracks:
            x, sr = audio[tr["id"] + tr["set"]][:2]
            lv = L.ladder(x, sr)
            tr["levels"] = lv
            tr["ladder_tau"] = [v["tau"] for v in lv]
            got = bpm_list(lv)
            want = (d1_saved[tr["name"]]["ladder_bpm"] if tr["name"] in d1_saved else None) if tr["set"] == "D1" \
                else d2_saved[tr["id"]]["excerpt_bpm"]
            if want is not None and (len(got) != len(want) or any(abs(a - b) > 0.1 + 1e-9 for a, b in zip(got, want))):
                bad.append({"id": tr["id"], "set": tr["set"], "got": got, "saved": want})
        res["c0"]["C0.1_ladders"] = {"passed": not bad, "details": bad}
        if bad:
            fail("C0.1_ladders", bad)
        print(f"C0.1 {'pass' if not bad else 'FAIL'}; C0.2 {res['c0']['C0.2_labels']['passed']}  ({time.time() - t0:.0f} s)", flush=True)

        ok4, det4 = checks.c04()
        ok6, det6 = checks.c06(rules=("B0", "R0", "R1", "P"))
        res["c0"]["C0.4_units"] = {"passed": ok4, "details": det4}
        res["c0"]["C0.6_between_frames"] = {"passed": ok6, "details": det6}
        if not ok4:
            fail("C0.4_units", det4)
        if not ok6:
            fail("C0.6_between_frames", det6)
        if not res["valid"]:
            print("INVALID before scoring:", [k for k, v in res["c0"].items() if not v["passed"]], flush=True)
            dump()
            return

        # rung data: D1, D2
        for tr in tracks:
            x, sr = audio[tr["id"] + tr["set"]][:2]
            tr["info"] = R.rung_info(tr["levels"], x, sr)
            lab = tr["label"]
            tr["beats"] = lab.get("beats_s", [])
            tr["covered"] = bool(tr["beats"]) and covered(tr)
        # D3
        d3 = []
        for p, tr in zip(pairs, tracks):
            if p["B"] is None:
                continue
            _, _, full, fsr = audio[tr["id"] + tr["set"]]
            ex = {}
            for side in ("A", "B"):
                a, b = p[side]
                y = full[int(a * fsr):int(b * fsr)]
                lv = L.ladder(y, fsr)
                ex[side] = {"ladder_bpm": bpm_list(lv), "info": R.rung_info(lv, y, fsr)}
            d3.append({"set": p["set"], "id": p["id"], "name": p["name"], **ex})
        print(f"D3 done: {len(d3)} pairs  ({time.time() - t0:.0f} s)", flush=True)
        # D4
        d4 = []
        for f in range(S.N_FAM):
            for j in range(S.N_TEMPI):
                x, sr, beat, pr = S.d4_signal(D4_BASE, f, j)
                lv = L.ladder(x, sr)
                d4.append({"params": pr, "beat_s": beat, "ladder_bpm": bpm_list(lv), "info": R.rung_info(lv, x, sr)})
            print(f"D4 family {f} done  ({time.time() - t0:.0f} s)", flush=True)

        # R2 fit (leave one track out for M1/M2; all covered tracks for D3/D4)
        ver = [t for t in tracks if t["label"]["status"] == "verified"]
        cov = [t for t in ver if t["covered"]]
        tau0_all = fit_tau0(R, cov)
        loo = {t["id"] + t["set"]: fit_tau0(R, [c for c in cov if c is not t]) for t in ver}
        res["R2"] = {"tau0_all_s": tau0_all, "tau0_loo_s": loo}
        ok6b, det6b = checks.c06(rules=("R2",), tau0_r2=tau0_all)
        res["c0"]["C0.6_between_frames_R2"] = {"passed": ok6b, "details": det6b}
        if not ok6b:
            fail("C0.6_between_frames_R2", det6b)

        # C0.5 every choice is a rung of its ladder
        bad = []
        infos = [("track", t["id"], t["info"]) for t in tracks] + \
                [("D3", p["id"] + s, p[s]["info"]) for p in d3 for s in ("A", "B")] + \
                [("D4", f"{d['params']['family']}/{d['params']['tempo_index']}", d["info"]) for d in d4]
        for kind, ident, info in infos:
            for rule in R.RULES:
                c = choice(R, info, rule, tau0_all)
                if c is None:
                    continue
                allowed = info["rungs"] + ([info["seed"]] if info["seed"] else [])
                for v in (c["tau"], c["second"]):
                    if v is not None and not any(abs(v - a) < 1e-12 for a in allowed):
                        bad.append((kind, ident, rule, v))
        res["c0"]["C0.5_chosen_on_ladder"] = {"passed": not bad, "details": bad[:20]}
        if bad:
            fail("C0.5_chosen_on_ladder", bad[:20])
        sealed = [p for p in OPENED if any(k in p.replace("\\", "/").lower() for k in SEALED)]
        res["c0"]["C0.3_L_not_opened"] = {"passed": not sealed, "details": sealed}
        if sealed:
            fail("C0.3_L_not_opened", sealed)
        if not res["valid"]:
            print("INVALID before scoring:", [k for k, v in res["c0"].items() if not v["passed"]], flush=True)
            dump()
            return

        # ---- metrics (only reached when every C0 holds)
        res["tracks"] = [{"set": t["set"], "id": t["id"], "name": t["name"], "label": t["label"],
                          "ladder_bpm": bpm_list(t["levels"]), "covered": t.get("covered"), "info": t["info"]}
                         for t in tracks]
        tau0_for = {"R2": lambda t: loo[t["id"] + t["set"]]}
        res["M"] = {}
        for group, sel in (("D1", [t for t in ver if t["set"] == "D1"]), ("D2", [t for t in ver if t["set"] == "D2"]),
                           ("D1+D2", ver)):
            res["M"][group] = {}
            for rule in R.RULES:
                rows = score_tracks(R, sel, rule, tau0_for.get(rule, lambda t: R.TAU0))
                res["M"][group][rule] = {"summary": summarise(rows), "rows": rows}
        amb = [t for t in tracks if t["label"]["status"] == "ambiguous"]
        for t in amb:
            t["covered"] = covered(t)
        res["ambiguous"] = {rule: score_tracks(R, amb, rule, lambda t: tau0_all if rule == "R2" else R.TAU0)
                            for rule in R.RULES}

        # S-D3
        sd3 = {"pairs": len(d3), "ineligible": [{"set": p["set"], "id": p["id"], "A": p["A"], "music": p["music"]}
                                               for p in pairs if p["B"] is None]}
        scorable = [p for p in d3 if p["A"]["info"]["rungs"] and p["B"]["info"]["rungs"]]
        sd3["scorable"] = len(scorable)
        sd3["empty_pairs"] = [p["set"] + " " + p["id"] for p in d3 if p not in scorable]
        sd3["evaluable"] = len(scorable) >= 8
        sd3["per_rule"] = {}
        for rule in R.RULES:
            dis, via_flag, rows = 0, 0, []
            for p in scorable:
                a, b = choice(R, p["A"]["info"], rule, tau0_all), choice(R, p["B"]["info"], rule, tau0_all)
                agree = near(a["tau"], b["tau"])
                fl = (not agree) and (near(a["second"], b["tau"]) or near(b["second"], a["tau"]))
                dis += not agree
                via_flag += fl
                rows.append({"pair": p["set"] + " " + p["id"], "A_bpm": round(60 / a["tau"], 2),
                             "B_bpm": round(60 / b["tau"], 2), "agree": agree, "agree_via_flag": fl})
            sd3["per_rule"][rule] = {"disagree": dis, "agree_via_flag_only": via_flag, "rows": rows}
        res["S_D3"] = sd3

        # S-D4
        sd4 = {}
        for rule in R.RULES:
            fams = []
            for f in range(S.N_FAM):
                pts = [d for d in d4 if d["params"]["family"] == f]
                seq, empty, unrelated, rungset_changes, prev_set = [], [], [], [], None
                for d in pts:
                    j = d["params"]["tempo_index"]
                    c = choice(R, d["info"], rule, tau0_all)
                    if c is None:
                        empty.append(j)
                        continue
                    q = c["tau"] / d["beat_s"]
                    if snap(q) is None:
                        unrelated.append(j)
                    seq.append((j, q))
                    rs = tuple(sorted({snap(t / d["beat_s"]) or -1 for t in d["info"]["rungs"]}))
                    if prev_set is not None and rs != prev_set:
                        rungset_changes.append(j)
                    prev_set = rs
                fb = flipbacks(seq)
                fams.append({"family": f, "kind": pts[0]["params"]["kind"], "accent": pts[0]["params"]["accent"],
                             "jitter": pts[0]["params"]["jitter"], "flipbacks_at_tempo_index": fb,
                             "flipback_bpm": [round(S.TEMPI[j], 1) for j in fb], "empty": empty,
                             "unrelated": unrelated, "rungset_changes": rungset_changes,
                             "levels": [snap(q) for _, q in seq]})
            sd4[rule] = {"families_with_flipback": sum(bool(x["flipbacks_at_tempo_index"]) for x in fams),
                         "families_with_skipped_points": sum(bool(x["empty"] or x["unrelated"]) for x in fams),
                         "families": fams}
        res["S_D4"] = sd4

        # selection
        b0 = res["M"]["D1+D2"]["B0"]["summary"]
        sel = {}
        for rule in ("R0", "R1", "P", "R2"):
            s = res["M"]["D1+D2"][rule]["summary"]
            g = {"a_M2_not_below_B0": s["M2_hits"] >= b0["M2_hits"],
                 "b_flag_rate_le_30pct": s["flag_rate"] <= 0.30,
                 "S_D3": (sd3["per_rule"][rule]["disagree"] <= sd3["per_rule"]["B0"]["disagree"] + 1)
                 if sd3["evaluable"] else "not evaluable",
                 "S_D4": sd4[rule]["families_with_flipback"] <= sd4["B0"]["families_with_flipback"] + 1}
            g["qualifies"] = all(v is True or v == "not evaluable" for v in g.values())
            g["M1_hits"] = s["M1_hits"]
            sel[rule] = g
        q = [r for r in ("R0", "R1", "P") if sel[r]["qualifies"]]
        frozen = max(q, key=lambda r: (sel[r]["M1_hits"], -("R0", "R1", "P").index(r))) if q else None
        best_nonfit = max(sel[r]["M1_hits"] for r in ("R0", "R1", "P"))
        r2_option = sel["R2"]["qualifies"] and sel["R2"]["M1_hits"] >= best_nonfit + 2
        stop = frozen is None or sel[frozen]["M1_hits"] < b0["M1_hits"] + 2
        res["selection"] = {"gates": sel, "B0_M1_hits": b0["M1_hits"], "B0_M2_hits": b0["M2_hits"],
                            "frozen_default": None if stop else frozen, "best_qualifying": frozen,
                            "R2_listener_option": r2_option, "stop_rule_applies": stop,
                            "S_D3_evaluable": sd3["evaluable"]}
        res["seconds"] = time.time() - t0
        dump()
        print(json.dumps({"M_D1+D2": {r: res["M"]["D1+D2"][r]["summary"] for r in R.RULES},
                          "S_D3": {r: sd3["per_rule"][r]["disagree"] for r in R.RULES} | {"scorable": sd3["scorable"]},
                          "S_D4": {r: sd4[r]["families_with_flipback"] for r in R.RULES},
                          "selection": res["selection"]}, indent=1, default=float), flush=True)


if __name__ == "__main__":
    main()
