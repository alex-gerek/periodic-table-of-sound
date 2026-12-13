# Ladder v4 (journal step 2026-12-12-ladder-005, issue #41)

Pre-registered in `docs/research_journal.md` (draft, clarifications 1 and 2). **Nothing here has been run on
data**: the code waits for review and the owner's agreement. Check set L is sealed.

| File | What it is |
|---|---|
| `ladder_v4.py` | v4 = v1 first; H (ladder-004's frozen), D (sub-frame seed), Fv (fine flux seed, only if empty); arms A0-A3; `FROZEN` is set at the freeze |
| `generators_v4.py` | between-frames pulses (dev 4600-4799, held-out B2 5600-5799) |
| `checks_v4.py` | C0.1 (all off = v1), C0.2 (v1 levels kept), C0.4 (D on level-001's C0.6b/C0.6c signals) |
| `dev_sweep.py` | development sweep of the four arms, constraints and selection rule |
| `holdout.py` | the one held-out run: C0, level-001 R0 gates and H-B3 for B-v1 and B-v4, R, N2, F2, B2, then L with H4, H5, stage B and the joint rule |
| `test_ladder_v4.py` | unit tests, synthetic only (seeds 123000 and up, in no registered set) |

    python -m pytest experiments/2026-12-12_ladder_v4/test_ladder_v4.py
    PTS_TAPPING_DIR=D:/PTS_data/tapping_live python dev_sweep.py dev
    (freeze: set FROZEN in ladder_v4.py, commit)
    PTS_TAPPING_DIR=D:/PTS_data/tapping PTS_METRO_STEMS=<stems> PTS_L_DIR=D:/PTS_data/tapping_live2 python holdout.py final
