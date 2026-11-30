"""Diagnosis after the decision of ladder-004 (H3 failed): which extension adds the false ladders on six F seeds.
Run after the held-out result was final; these F seeds are development data from now on."""
import sys, os
sys.path.insert(0, os.getcwd()); sys.path.insert(0, os.path.dirname(os.path.dirname(os.getcwd())))
import generators as G, ladder_v3 as V
for s in (4205, 4211, 4237, 4283, 4291, 4310):
    x, sr, d = G.free_rhythm(s)
    out = {}
    for name, kw in (("H", {"h": (0.02, 2.5)}), ("V", {"v": True}), ("v3", V.FROZEN)):
        out[name] = [(round(60 / l["tau"], 1), l.get("ext")) for l in V.ladder(x, sr, **kw)]
    print(s, d.get("kind", d), out, flush=True)
