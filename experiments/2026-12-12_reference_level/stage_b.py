"""Stage B of step 2026-12-12-level-001: the one look at check L, with R0 frozen. NOT RUN before review.

  PTS_L_DIR=D:/PTS_data/tapping_live2 python stage_b.py

Order (L is opened only after the checks that do not need it):
  1. C0.4, C0.6b, C0.6c on synthetic signals; R0 must pass, B0 is reported (amendment after C0.6c);
  2. H-B3 on fresh D4 families (seeds 9400-9419);
  3. L: taps.json hash, excerpt hashes (C0.0);
  4. labels, v1 ladders, B0 and R0 (others reported without a target);
  5. H-B1, H-B2, decision.
"""
import hashlib
import json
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

TAPS_SHA = "a70aee2bbdb88451a0bbcdf91ce99f90844c991394a622bb49b1d03b4a2a5aae"
D4_BASE_B = 9400
STAGE_A = os.path.join(HERE, "runs", "20261212T184219Z-stageA-b38183c3cb74", "results.json")
CONTROLS_UNMETRED = 2          # the sung and the violin Carnatic alap (reported only)


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def candidate_part(det, rule="R0"):
    """Kept for the unit test of 995e0f4; superseded by r0_c06b_ok and r0_c06c_ok (review of 995e0f4)."""
    ok = True
    for k, v in det.items():
        if k.endswith("same rung"):
            ok &= bool(v.get(rule))
        if k.endswith(" result"):
            ok &= bool(v[rule]["period_not_double"])
    return ok


def c06b_ok(det, rule="R0"):
    """Every expected C0.6b case is present, every lag is exactly whole or half, and `rule` chose the same rung."""
    import checks
    for name in checks.C06B_FRAMES:
        for tag in ("on frame", "between frames"):
            case = det.get(f"{name}, {tag}")
            if not case or case.get("lag_exact") is not True:
                return False
        same = det.get(name + " same rung")
        if not same or same.get(rule) is not True:
            return False
    return True


def c06c_ok(det, rule="R0"):
    """At least one testable C0.6c variant, every lag exact, and `rule` chose the period in every testable one."""
    if det.get("testable_variants", 0) < 1:
        return False
    n_res = 0
    for accent in (1, 2):
        for tag in ("on frame", "between frames"):
            case = det.get(f"accent {accent}, {tag}")
            if not case or case.get("lag_exact") is not True:
                return False
        if det.get(f"accent {accent} testable (period and double in range, both versions)"):
            res = det.get(f"accent {accent} result", {}).get(rule)
            if not res or res.get("period_not_double") is not True:
                return False
            n_res += 1
    return n_res == det["testable_variants"]


def sweeps(R, S, L, A, base, tau0):
    """H-B3 on fresh families, saved as in stage A: every signal (params, ladder, rung data) and, per rule and
    family, the snapped levels, flip-backs, empty and unrelated points and changes of the ladder's rung set."""
    signals = []
    for f in range(S.N_FAM):
        for j in range(S.N_TEMPI):
            x, sr, beat, pr = S.d4_signal(base, f, j)
            lv = L.ladder(x, sr)
            signals.append({"params": pr, "beat_s": beat, "ladder_bpm": A.bpm_list(lv), "info": R.rung_info(lv, x, sr)})
    out = {"signals": signals}
    for rule in ("B0", "R0"):
        fams = []
        for f in range(S.N_FAM):
            pts = [d for d in signals if d["params"]["family"] == f]
            seq, empty, unrelated, rungset_changes, prev_set = [], [], [], [], None
            for d in pts:
                j = d["params"]["tempo_index"]
                c = R.from_info(d["info"], rule, tau0=tau0)
                if c is None:
                    empty.append(j)
                    continue
                q = c["tau"] / d["beat_s"]
                if A.snap(q) is None:
                    unrelated.append(j)
                seq.append((j, q))
                rs = tuple(sorted({A.snap(t / d["beat_s"]) or -1 for t in d["info"]["rungs"]}))
                if prev_set is not None and rs != prev_set:
                    rungset_changes.append(j)
                prev_set = rs
            fb = A.flipbacks(seq)
            fams.append({"family": f, "kind": pts[0]["params"]["kind"], "accent": pts[0]["params"]["accent"],
                         "jitter": pts[0]["params"]["jitter"], "flipbacks_at_tempo_index": fb,
                         "flipback_bpm": [round(S.TEMPI[j], 1) for j in fb], "empty": empty,
                         "unrelated": unrelated, "rungset_changes": rungset_changes,
                         "levels": [A.snap(q) for _, q in seq]})
        out[rule] = {"families_with_flipback": sum(bool(x["flipbacks_at_tempo_index"]) for x in fams),
                     "families_with_skipped_points": sum(bool(x["empty"] or x["unrelated"]) for x in fams),
                     "families": fams}
    return out


def main():
    from runlog import run_folder                  # noqa: E402
    from pts import ladder as L                    # noqa: E402
    import refsel as R                             # noqa: E402
    import synth as S                              # noqa: E402
    import checks                                  # noqa: E402
    import stage_a as A                            # noqa: E402
    sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-22_live_ladder"))
    import score_live as SL                        # noqa: E402

    tau0_r2 = json.load(open(STAGE_A, encoding="utf-8"))["R2"]["tau0_all_s"]
    with run_folder(__file__, "stageB") as run:
        t0 = time.time()
        res = {"c0": {}, "valid": True}

        def stop(why, valid=False):
            res["valid"] = valid                    # an H-B3 failure is a valid outcome, a failed check is not
            res["stopped"] = why
            print("STOPPED:", why, flush=True)
            json.dump(res, open(os.path.join(run.path, "results.json"), "w", encoding="utf-8"), indent=1, default=float)

        ok4, det4 = checks.c04()
        ok6b, det6b = checks.c06b(tau0_r2=tau0_r2)
        ok6c, det6c = checks.c06c(tau0_r2=tau0_r2)
        r0_ok = ok4 and c06b_ok(det6b) and c06c_ok(det6c)
        res["c0"] = {"C0.4": ok4, "C0.6b_all_rules": ok6b, "C0.6c_all_rules": ok6c,
                     "C0.6b_R0": c06b_ok(det6b), "C0.6c_R0": c06c_ok(det6c),
                     "C0.6b_B0": c06b_ok(det6b, "B0"), "C0.6c_B0": c06c_ok(det6c, "B0"),
                     "details": {"c04": det4, "c06b": det6b, "c06c": det6c}}
        if not r0_ok:
            return stop("R0 fails a C0 behaviour check; L not opened")

        res["H_B3_sweeps"] = sweeps(R, S, L, A, D4_BASE_B, tau0_r2)
        hb3 = res["H_B3_sweeps"]["R0"]["families_with_flipback"] <= res["H_B3_sweeps"]["B0"]["families_with_flipback"] + 1
        print(f"H-B3 {hb3}  ({time.time() - t0:.0f} s)", flush=True)
        if not hb3:                                # adoption is already impossible: keep L sealed
            res["hypotheses"] = {"H_B3": False}
            res["decision"] = "nothing adopted (H-B3 failed before L)"
            return stop("H-B3 failed; nothing adopted; L not opened", valid=True)
        print("opening L", flush=True)

        ldir = os.environ["PTS_L_DIR"]
        if sha(os.path.join(ldir, "taps.json")) != TAPS_SHA:
            return stop("taps.json hash differs")
        key = json.load(open(os.path.join(ldir, "key.json"), encoding="utf-8"))["tracks"]
        bad = [k["id"] for k in key if sha(os.path.join(ldir, "audio", k["id"] + ".wav")) != k["sha256"]]
        res["c0"]["C0.0_inputs"] = not bad
        if bad:
            return stop(f"excerpt hashes differ: {bad}")
        taps = json.load(open(os.path.join(ldir, "taps.json"), encoding="utf-8"))

        tracks = []
        for k in key:
            x, sr = sf.read(os.path.join(ldir, "audio", k["id"] + ".wav"))
            x = A.mono(x)
            lv = L.ladder(x, sr)
            lab = SL.label(taps.get(k["id"], {}))
            t = {"set": "L", "id": k["id"], "name": k["name"], "label": lab, "levels": lv,
                 "ladder_tau": [v["tau"] for v in lv], "beats": lab.get("beats_s", []),
                 "info": R.rung_info(lv, x, sr)}
            t["covered"] = bool(t["beats"]) and A.covered(t)
            tracks.append(t)
            print(k["id"], lab["status"], A.bpm_list(lv), flush=True)
        ver = [t for t in tracks if t["label"]["status"] == "verified"]
        res["M"] = {}
        for rule in ("B0", "R0", "R1", "P", "R2"):
            rows = A.score_tracks(R, ver, rule, lambda t: tau0_r2 if rule == "R2" else R.TAU0)
            res["M"][rule] = {"summary": A.summarise(rows), "rows": rows}
        b0, r0 = res["M"]["B0"]["summary"], res["M"]["R0"]["summary"]
        n_cov = sum(t["covered"] for t in ver)
        hb1 = n_cov > 0 and r0["M1_hits"] >= 0.70 * n_cov and r0["M1_hits"] >= b0["M1_hits"]
        hb2 = r0["M2_hits"] >= b0["M2_hits"]
        res["coverage_v1"] = f"{n_cov}/{len(ver)}"
        res["none_tracks"] = [{"id": t["id"], "name": t["name"], "ladder_bpm": A.bpm_list(t["levels"])}
                              for t in tracks if t["label"]["status"] == "none"]
        res["hypotheses"] = {"H_B1": hb1, "H_B2": hb2, "H_B3": hb3}
        res["decision"] = "adopt reference level field (R0)" if (hb1 and hb2 and hb3) else "nothing adopted"
        res["seconds"] = time.time() - t0
        json.dump(res, open(os.path.join(run.path, "results.json"), "w", encoding="utf-8"), indent=1, default=float)
        print(json.dumps({"coverage_v1": res["coverage_v1"], "M": {r: v["summary"] for r, v in res["M"].items()},
                          "hypotheses": res["hypotheses"], "decision": res["decision"]}, indent=1, default=float))


if __name__ == "__main__":
    main()
