# Reference level on the metrical ladder (journal step 2026-12-12-level-001)

Which rung of the frozen v1 ladder (`pts/ladder.py`) is "the beat"? Rules B0, R0, R1, P, R2 choose one rung
and may flag a second; the ladder is unchanged. Protocol, clarifications and outcome: `docs/research_journal.md`.

- `refsel.py` the rules; `synth.py` D4 sweeps and C0 signals; `checks.py` C0.4 and C0.6;
  `test_refsel.py` unit tests (synthetic only); `stage_a.py` the stage A run (development data only).
- Check set L (live set 2) is sealed: `stage_a.py` refuses any path under `tapping_live2` or `material/live2`.

## Stage A outcome (2026-12-12, development only)

Run `20261212T184219Z-stageA-b38183c3cb74`, all C0 checks pass. M1 (tapped rung chosen, covered tracks): B0 12/17,
R0 16/17, R1 16/17, P 11/17, R2 16/17. R0 (rung nearest 0.6 s) is frozen for stage B (check L, not run).
The earlier run `20261212T184110Z-stageA-92cf24f5c043` crashed on an empty input file (kept; see the journal).
