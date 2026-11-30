"""Check L of journal step 2026-11-30-ladder-004: v1 and the frozen v3 on the 18 excerpts of the
second live set, run once, after the freeze.

The SHA-256 of taps.json is verified first (journal step 2026-11-29-live2-taps); a mismatch stops
the run before any ladder runs. Labels by label() of experiments/2026-11-22_live_ladder/score_live.py.

  H4  verified tracks with the tapped beat on the ladder (within 3%): v3 >= v1 + 2, and v3 loses none of v1's
  H5  v3's ladder is empty on both unmetred controls (the two Carnatic alaps)

    PTS_TAPPING_DIR=D:/PTS_data/tapping_live2 python score_L.py L
"""
import hashlib
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
ROOT = os.path.dirname(EXP)
for p in (ROOT, EXP, HERE):
    sys.path.insert(0, p)

TAPS_SHA256 = "a70aee2bbdb88451a0bbcdf91ce99f90844c991394a622bb49b1d03b4a2a5aae"
CONTROLS = ("193926__sankalp__carnatic-music-aalap-shankarabharanam.mp3", "161825__xserra__carnatic-violin-alap.mp3")


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main():
    from runlog import run_folder
    import soundfile as sf
    from pts import ladder as L
    import ladder_v3 as V
    data = os.environ["PTS_TAPPING_DIR"]
    raw = open(os.path.join(data, "taps.json"), "rb").read()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != TAPS_SHA256:
        raise SystemExit(f"taps.json SHA-256 {sha} does not match the journal ({TAPS_SHA256}); nothing was run")
    S = _load("score_live", os.path.join(EXP, "2026-11-22_live_ladder", "score_live.py"))
    taps = json.loads(raw.decode("utf-8"))
    key = json.load(open(os.path.join(data, "key.json"), encoding="utf-8"))["tracks"]
    label = sys.argv[1] if len(sys.argv) > 1 else "L"
    with run_folder(__file__, label) as run:
        print(f"taps.json SHA-256 verified: {sha}", flush=True)
        print("frozen v3:", json.dumps(V.FROZEN, default=list), flush=True)
        rows = []
        for k in key:
            lab = S.label(taps.get(k["id"], {}))
            x, sr = sf.read(os.path.join(data, "audio", k["id"] + ".wav"))
            x = x.mean(axis=1) if x.ndim == 2 else x
            lv = {"v1": L.ladder(x, sr), "v3": V.frozen(x, sr)}
            row = {"id": k["id"], "name": k["name"], "label": lab, "control": k["name"] in CONTROLS}
            for a, levels in lv.items():
                row[a] = [{"bpm": round(60 / v["tau"], 1), "role": v["role"], "ext": v.get("ext")} for v in levels]
                row[a + "_empty"] = not levels
                if lab["status"] in ("verified", "ambiguous"):
                    row[a + "_on"] = any(L.on_ladder(levels, b) is not None for b in lab["beats_s"])
            rows.append(row)
            print(json.dumps(row, default=float), flush=True)
        ver = [r for r in rows if r["label"]["status"] in ("verified", "ambiguous")]
        none = [r for r in rows if r["label"]["status"] == "none"]
        on1 = {r["id"] for r in ver if r["v1_on"]}
        on3 = {r["id"] for r in ver if r["v3_on"]}
        lost = sorted(on1 - on3)
        ctrl = [r for r in rows if r["control"]]
        h4 = len(on3) >= len(on1) + 2 and not lost
        h5 = len(ctrl) == 2 and all(r["v3_empty"] for r in ctrl)
        lines = ["# Ladder v3, check L (run once)", "", f"Run `{os.path.basename(run.path)}`. taps.json SHA-256 verified. "
                 f"Frozen v3: `{json.dumps(V.FROZEN, default=list)}`.", "",
                 f"Labels: " + ", ".join(f"{s} {sum(r['label']['status'] == s for r in rows)}" for s in ("verified", "ambiguous", "uneven", "none", "incomplete")) + ".", "",
                 f"- verified tracks with the tapped beat on the ladder: **v1 {len(on1)}/{len(ver)}, v3 {len(on3)}/{len(ver)}**; "
                 f"lost by v3: {', '.join(lost) or 'none'}; added by v3: {', '.join(sorted(on3 - on1)) or 'none'};",
                 f"- live-001 target (80% of verified, reported only): v1 {len(on1) / max(1, len(ver)):.0%}, v3 {len(on3) / max(1, len(ver)):.0%};",
                 f"- 'none' tracks with an empty ladder: v1 {sum(r['v1_empty'] for r in none)}/{len(none)}, v3 {sum(r['v3_empty'] for r in none)}/{len(none)};",
                 f"- unmetred controls empty (v3): {sum(r['v3_empty'] for r in ctrl)}/{len(ctrl)};",
                 f"- **H4 {'holds' if h4 else 'fails'}, H5 {'holds' if h5 else 'fails'}.**", "",
                 "| Track | Recording | Label | Tapped BPM | v1 ladder | v3 ladder (extension) |", "|---|---|---|---|---|---|"]
        for r in rows:
            lab = r["label"]
            tb = [round(60 / b, 1) for b in lab.get("beats_s", [])]
            fmt = lambda a: (("**on** " if r.get(a + "_on") else "") + (", ".join(f"{v['bpm']}" + (f" ({v['ext']})" if v.get("ext") else "") for v in r[a]) or "empty"))
            lines.append(f"| {r['id']} | {r['name'][:45]}{' (control)' if r['control'] else ''} | {lab['status']} | {tb or '—'} | {fmt('v1')} | {fmt('v3')} |")
        md = "\n".join(lines) + "\n"
        print(md)
        open(os.path.join(run.path, "results.md"), "w", encoding="utf-8").write(md)
        json.dump({"taps_sha256": sha, "frozen": V.FROZEN, "rows": rows, "H4": h4, "H5": h5,
                   "v1_on": sorted(on1), "v3_on": sorted(on3), "lost": lost},
                  open(os.path.join(run.path, "results.json"), "w", encoding="utf-8"), indent=1, default=float)


if __name__ == "__main__":
    main()
