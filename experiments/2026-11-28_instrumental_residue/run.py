"""The voice left in the instrumental sum (issue #38, journal step 2026-11-28-leak-004).

Plan, hypotheses and decision rule were committed (56d909a) before this script was first run.

Part 1, additivity: R = mix - sum of all stems (stereo), energy relative to the mix, broadband and
        in the 16 log bands; at lag 0 and gain 1, after the best lag (+-4800 samples), and after the
        best single gain.
Part 2, the voice in the instrumental sum: target I1 = all stems but Lead Vocals, I2 = I1 minus
        Backing Vocals, witness = Lead Vocals; estimators A (leak-002) and C (leak-003) unchanged;
        also each single non-vocal stem as the target; per-band explained share of A for I1.
Part 3, listening files (wav, ignored by git) in the run folder: I1, A's voice part of I1, R.

Usage: PTS_ARCHIVE_DIR=<archive> python run.py [label]
"""
import glob
import importlib.util
import json
import os
import sys
import time

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
ROOT = os.path.dirname(EXP)
sys.path.insert(0, ROOT)
sys.path.insert(0, EXP)
from pts.stats import conformal_p  # noqa: E402
from runlog import run_folder  # noqa: E402


def _load(name, folder):
    spec = importlib.util.spec_from_file_location(name, os.path.join(EXP, folder, "run.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


L1 = _load("leak001", "2026-11-26_stem_leakage")
L2 = _load("leak002", "2026-11-26_stem_leakage_full")
L3 = _load("leak003", "2026-11-26_stem_leakage_loud")

SEED = 20261129
MAX_LAG = 4800
LAG_WINDOW_S = (10, 70)            # the part of the track used to find the lag
ADDITIVE_DB = -30.0
VOX, BVOX = "Lead Vocals", "Backing Vocals"

MIXES = {   # song -> list of (mix file relative to PTS_ARCHIVE_DIR, processed control?)
    "Metro": [("Metro/Metro.wav", False)],
    "EVERYTHINGS ALRIGHT": [("EVERYTHINGS ALRIGHT/EVERYTHING'S ALRIGHT.wav", False)],
    "Pocket Blues": [("Pocket Blues/Pocket Blues_V_Vocal.wav", False), ("Pocket Blues/Pocket Blues_V_Vocal Denny.wav", False)],
    "Boo-da Boo-da Boo-da Boom": [("Boo-da Boo-da Boo-da Boom/!!! Acid- Boo-da Boo-da Boo-da Boom.wav", False)],
    "Pure voltage": [("Pure voltage/Pure voltage.wav", False), ("Pure voltage/Pure voltage - STUDIO_REMASTER.wav", True)],
    "GRAVITY HAS AN ADDRESS": [("Big techno/ALBUM_BANDCAMP_MASTER/01 - Gravity Has An Address.wav", True)],
}


def db(x):
    return float(10 * np.log10(x)) if x > 0 else float("-inf")


def load_stereo(folder):
    out = {}
    for p in sorted(glob.glob(os.path.join(folder, "*"))):
        m = L1.STEM_RE.match(os.path.basename(p))
        if m:
            x, sr = sf.read(p, always_2d=True)
            assert sr == L1.SR, p
            out[m.group(1).strip()] = x
    return out


def band_energies(x_mono):
    S = L1.stft(x_mono)[:, L1.BAND]
    return np.array([np.sum(np.abs(S[:, L2.BAND_OF == b]) ** 2) for b in range(L2.N_BANDS)])


def best_lag(mix, s):
    a, b = (int(LAG_WINDOW_S[0] * L1.SR), int(LAG_WINDOW_S[1] * L1.SR))
    m, t = mix[a:b].mean(axis=1), s[a:b].mean(axis=1)
    n = 1 << int(np.ceil(np.log2(len(m) + len(t))))
    c = np.fft.irfft(np.fft.rfft(m, n) * np.conj(np.fft.rfft(t, n)), n)
    lags = np.concatenate([np.arange(0, MAX_LAG + 1), np.arange(-MAX_LAG, 0)])
    vals = np.concatenate([c[:MAX_LAG + 1], c[-MAX_LAG:]])
    return int(lags[np.argmax(vals)])


def additivity(mix, ssum):
    n = min(len(mix), len(ssum))
    mix, ssum = mix[:n], ssum[:n]
    lag = best_lag(mix, ssum)
    out = {"lag_samples": lag, "length_s": n / L1.SR}
    sh = np.roll(ssum, lag, axis=0)
    lo, hi = MAX_LAG, n - MAX_LAG                       # drop the samples wrapped by the roll
    m, s = mix[lo:hi], sh[lo:hi]
    em = float(np.sum(m ** 2))
    g = float(np.sum(m * s) / np.sum(s * s))
    for key, r in (("lag0_gain1", mix[lo:hi] - ssum[lo:hi]), ("lag_gain1", m - s), ("lag_bestgain", m - g * s)):
        out[key + "_db"] = db(float(np.sum(r ** 2)) / em)
    out["best_gain"] = g
    R = m - s
    eb_m, eb_r = band_energies(m.mean(axis=1)), band_energies(R.mean(axis=1))
    out["bands_db_lag_gain1"] = [db(r / x) if x > 0 else None for r, x in zip(eb_r, eb_m)]
    out["mono_lag_gain1_db"] = db(float(np.sum(R.mean(axis=1) ** 2)) / float(np.sum(m.mean(axis=1) ** 2)))
    return out, R


def a_per_band(D, V, shifts):
    """Per band: A's explained share of the target's band energy, minus its chance level; and gains."""
    idx = np.concatenate([[0], shifts])
    res, gains = [], np.zeros(L2.N_BANDS, complex)
    for b in range(L2.N_BANDS):
        sel = L2.BAND_OF == b
        ev, ed = float(np.sum(np.abs(V[:, sel]) ** 2)), float(np.sum(np.abs(D[:, sel]) ** 2))
        if ev <= 0 or ed <= 0:
            res.append({"db": None, "p": None})
            continue
        C = L2.xcorr_t(D[:, sel], V[:, sel]).sum(axis=1)[idx]
        share = np.abs(C) ** 2 / ev / ed
        gains[b] = C[0] / ev
        est = share[0] - float(np.median(share[1:]))
        res.append({"db": db(est), "p": conformal_p(share[0], share[1:]),
                    "f_lo": float(L1.BAND_EDGES[b]), "f_hi": float(L1.BAND_EDGES[b + 1])})
    return res, gains


def voice_part(v, gains, n):
    Vf = L1.stft(v[:n])
    Y = np.zeros_like(Vf)
    cols = np.where(L1.BAND)[0]
    for b in range(L2.N_BANDS):
        c = cols[L2.BAND_OF == b]
        Y[:, c] = gains[b] * Vf[:, c]
    return L1.istft(Y, n)


def main():
    label = sys.argv[1] if len(sys.argv) > 1 else "run"
    archive = os.environ["PTS_ARCHIVE_DIR"]
    with run_folder(__file__, label) as run:
        t0 = time.time()
        rng = np.random.default_rng(SEED)
        listen = os.path.join(run.path, "listen")
        os.makedirs(listen, exist_ok=True)
        part1, part2, inputs = {}, {}, {}
        for song, folder in L1.song_folders().items():
            safe = "".join(ch if ch.isalnum() else "_" for ch in song)
            # ---- part 1
            if song in MIXES:
                st = load_stereo(folder)
                n = min(len(x) for x in st.values())
                ssum = sum(x[:n] for x in st.values())
                part1[song] = []
                for rel, processed in MIXES[song]:
                    p = os.path.join(archive, rel)
                    mix, sr = sf.read(p, always_2d=True)
                    assert sr == L1.SR, p
                    a, R = additivity(mix, ssum)
                    a.update({"mix": rel, "processed_control": processed, "mix_sha256": L1.sha256(p),
                              "mix_length_s": len(mix) / L1.SR, "stems_length_s": n / L1.SR})
                    a["additive"] = bool(a["lag_gain1_db"] <= ADDITIVE_DB)
                    part1[song].append(a)
                    if not processed:
                        tag = "" if len(MIXES[song]) == 1 else "_" + "".join(ch if ch.isalnum() else "_" for ch in os.path.basename(rel))[:40]
                        sf.write(os.path.join(listen, f"{safe}_mix_minus_stems{tag}.wav"), R, L1.SR, subtype="PCM_24")
                    print(f"{song} / {rel}: residual {a['lag_gain1_db']:.1f} dB (lag {a['lag_samples']}, gain {a['best_gain']:.4f})", flush=True)
                del st, ssum
            # ---- part 2
            stems, hashes = L1.load_song(folder)
            inputs[song] = hashes
            n = len(stems[VOX])
            others = [k for k in stems if k != VOX]
            i1 = sum(stems[k] for k in others)
            i2 = i1 - stems[BVOX] if BVOX in stems else None
            specs = {"I1": L2.spec(i1), VOX: L2.spec(stems[VOX])}
            if i2 is not None:
                specs["I2"] = L2.spec(i2)
            for k in others:
                specs[k] = L2.spec(stems[k])
            T = min(s.shape[0] for s in specs.values())
            sh = L2.shifts_for(T, rng)
            V = specs[VOX][:T]
            rows = {}
            for tgt in ["I1", "I2"] + others:
                if tgt not in specs:
                    continue
                D = specs[tgt][:T]
                if float(np.sum(np.abs(D) ** 2)) <= 0:
                    rows[tgt] = {"silent": True}
                    continue
                rows[tgt] = L3.estimate_all(D, V, sh)
                rows[tgt]["energy_db_re_I1"] = db(float(np.sum(np.abs(D) ** 2)) / float(np.sum(np.abs(specs["I1"][:T]) ** 2)))
            pb, gains = a_per_band(specs["I1"][:T], V, sh)
            part2[song] = {"frames": T, "targets": rows, "I1_bands_A": pb}
            nn = (T - 1) * L1.HOP + L1.NFFT
            sf.write(os.path.join(listen, f"{safe}_instrumental_sum.wav"), i1[:nn], L1.SR, subtype="PCM_24")
            sf.write(os.path.join(listen, f"{safe}_voice_part_of_sum_A.wav"), voice_part(stems[VOX], gains, nn), L1.SR, subtype="PCM_24")
            print(f"{song}: part 2 done ({time.time() - t0:.0f} s)", flush=True)

        # ---- report
        L = ["# The voice left in the instrumental sum: results", "",
             f"Run `{os.path.basename(run.path)}`. Detection at p <= {L1.ALPHA:g} against K = {L1.K} shifts.", "",
             "## Part 1: mix minus the sum of all stems (dB of the mix)", "",
             "| Song | Mix | Control | Lag (samples) | Lag 0, gain 1 | Best lag, gain 1 | Best lag and gain (gain) | Additive (<= -30 dB) |",
             "|---|---|---|---|---|---|---|---|"]
        for song, lst in part1.items():
            for a in lst:
                L.append(f"| {song} | {os.path.basename(a['mix'])} | {'processed' if a['processed_control'] else 'Suno'} | {a['lag_samples']} | "
                         f"{a['lag0_gain1_db']:.1f} | {a['lag_gain1_db']:.1f} | {a['lag_bestgain_db']:.1f} ({a['best_gain']:.4f}) | {'yes' if a['additive'] else 'no'} |")
        unproc = [a for lst in part1.values() for a in lst if not a["processed_control"]]
        ctrl = [a for lst in part1.values() for a in lst if a["processed_control"]]
        h1 = all(a["additive"] for a in unproc) and not any(a["additive"] for a in ctrl)
        L += ["", f"**H1** (every Suno mix additive, both controls not): {'holds' if h1 else 'fails'}.", "",
              "## Part 2: lead voice in the instrumental sum, witnessed by the Lead Vocals stem", "",
              "Leak estimate in dB of the target's band energy (100 Hz to 12 kHz), chance level subtracted; p in brackets; bold = detected. "
              "Target energy in dB relative to I1.", ""]
        for song, r in part2.items():
            L += [f"### {song}", "", "| Target | Energy re I1 | A | C |", "|---|---|---|---|"]
            for tgt, e in r["targets"].items():
                if e.get("silent"):
                    L.append(f"| {tgt} | silent | – | – |")
                    continue
                cells = []
                for est in ("A", "C"):
                    c = f"{e[est]['db']:.1f} ({e[est]['p']:.3f})"
                    cells.append(f"**{c}**" if e[est]["p"] <= L1.ALPHA else c)
                L.append(f"| {tgt} | {e['energy_db_re_I1']:.1f} | " + " | ".join(cells) + " |")
            L += ["", "A per band for I1: " + ", ".join(
                f"{b['f_lo']:.0f}-{b['f_hi']:.0f} Hz {b['db']:.1f}{'*' if b['p'] is not None and b['p'] <= L1.ALPHA else ''}"
                for b in r["I1_bands_A"] if b["db"] is not None), ""]
        h2 = all(part2[s]["targets"]["I1"]["A"]["p"] <= L1.ALPHA for s in ("GRAVITY HAS AN ADDRESS", "Pure voltage"))
        L += [f"**H2** (A detects the voice in I1 of GRAVITY and Pure voltage): {'holds' if h2 else 'fails'}.", "",
              f"Run time: {time.time() - t0:.0f} s."]
        json.dump({"seed": SEED, "part1": part1, "part2": part2, "inputs": inputs, "H1": h1, "H2": h2},
                  open(os.path.join(run.path, "results.json"), "w", encoding="utf-8"), indent=1, default=float)
        open(os.path.join(run.path, "results.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
        print("\n".join(L))


if __name__ == "__main__":
    main()
