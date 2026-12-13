# Research journal: the journey

The chronological record of the research: for each step, the question, the expectation, what was tried, what failed, and why the next step was taken. Failed and rejected attempts stay in the record. Held-out sets are run once, after the method is fixed, and a set that has been inspected is marked as development data from then on.

## Entries

The entries below were **reconstructed on 2026-11-12** from commits, experiment READMEs and the working session, after the steps had run. Times are not given, because they were not recorded. Hypotheses are stated as they were written in the issues before the runs.

### 2026-11-12-confirm-001: is a best peak a period? (issue #7)

- **Before:** the peak rule always returns a candidate. *Hypothesis:* a test against the noise level of the autocorrelation separates real periods from chance peaks. *Check:* train the thresholds on one set, then apply them unchanged to other generators and to real stems.
- **Runs:**
  - first version, rejected: the stems were downsampled, which stretched time by ×1.088;
  - second version, rejected: the shuffle control cut pieces of one fixed length (120 ms), which built a 120 ms grid;
  - final version: native sample rate, and pieces of random length with fades.
- **Outcome:** 0% false and 0% missed periods on the held-out sets, against 100% false with the bare rule. Earlier claims were corrected: the harmonic rhythm is confirmed on 4 of 7 tracks, and Loop and Repetition are never confirmed.
- **Use:** `confirm_period()` in `pts/`. PR #9.

### 2026-11-12-collider-001: runs racing the recipe; random controls (issue #8)

- **Outcome:** each run works on a snapshot of the recipe and its version, and the noise is seeded. Two renders agreed to 1.2·10⁻⁷. Checked by moving a slider in the middle of a run. PR #11.

### 2026-11-12-collider-002: false Variation at 150 BPM in 3/4 (issue #10)

- **Before:** the issue blamed the synthesis.
- **What happened:** four causes, found one after another:
  1. **The same hit rendered differently** depending on its place in a 128-frame block. Snapping the start to a whole sample did not help; removing the pitch sweep did. Fix: each hit is rendered once and copied.
  2. **The bar grid drifted.** After fix 1 the bars were equal sample for sample, but Variation was still reported. Fix: a Theil–Sen fit.
  3. **The pulse rule picked the bar** on the new sound, because the onset curve was spiky. Fix: a ±15 ms triangle.
  4. **The meter median took the upper middle value.** Fix: a true median.
- **Threshold:** a one-beat fill fell below the threshold of 0.1. The new floor (0.0035) and the weakest fill (0.081) were measured, and the threshold was set to 0.02.
- **Interrupted:** one comparison run timed out in the browser. It was repeated in the background, with its state kept in the page.
- **Outcome:** 359 of 360 settings pass, up from 304. The one failure is kept as a known limit. PR #12.

### 2026-11-12-confirm-002: a single smooth burst confirmed as a period (issue #13, review)

- **Before:** review reported three problems:
  - one swell in 100 s was confirmed at 14 σ;
  - reports ignored `confirmed=False`;
  - the wrong-period rate on real stems defaulted to "right".
- **Runs:**
  - return test with the valley searched from lag 0: 3 of 40 smooth signals were still confirmed, with 5% false detections on the test set (**rejected**);
  - valley searched from lag/2 to the lag: 0 of 40 (adopted).
- **Implementation error found:** the meter script crashed on `meter_6-8_real`, a folder without a drum stem. The input checks of issue #5 now reject that case, and the script skips such folders.
- **Outcome:** smooth signals confirmed went from 25 of 40 to 0. The thresholds came out the same. Two verdicts changed, and both are documented. PR #14.

### 2026-11-12-pulse-001: are the remaining wrong periods a defect? (issue #15)

- **Before:** one wrong period in 60 test positives. *Question:* doubling, halving, the bar, or something else?
- **What happened:**
  - there were **three** wrong periods, not one: 5 beats twice, and a beat 3.2% off;
  - the metric counted any multiple as right, which hid bar-instead-of-beat: the beat itself was chosen in only 47 and 37 of 60;
  - candidate rules were tried on synthetic and on real stems.
- **Set aside, with reasons:**
  - the shortest confirmed level returns the eighths on 6 real tracks;
  - the exact comb flips the 80 BPM retake to the eighths;
  - the old rule plus a descent to T/q was tuned on the same real tracks it would be judged on.
- **Decision (Lex):** a strict benchmark first.

### 2026-11-12-pulse-002: strict beat-level benchmark, candidate v1 (issue #15)

- **Runs:**
  - on the development set of 320 signals: rules A, B and C, the band edge, and the share ρ (the sweep scripts are preserved);
  - v1 fixed at ρ = 0.5 and 2.5 kHz, then the first final set, run once.
- **Implementation error:** a prototype produced a negative period, and `confirm_period()` raised on it. The first prototype comparison crashed for this reason and was rerun. A guard was added to `pts/`, with a test.
- **Outcome:** on the final set the old rule got 160 and v1 190 of 200, with 4 worsened. Real stems are not scored, because no label is verified. Commit `babad3f`.

### 2026-11-12-pulse-003: four worsened signals, v2, second held-out set (issue #15)

- **Status change:** the first final set became development data once it was inspected.
- **Runs:**
  - occupancy check, κ from 0.6 to 0.9: it cost 31 to 72 beats (**rejected**);
  - ratio r(T)/r(2T): the classes overlap (**rejected**);
  - support by a confirmed multiple: 505 → 510 of 520 (adopted as v2);
  - a new generator (`holdout_b.py`), committed together with v2 before either was run, then run once.
- **Outcome:** old 153, v1 188, v2 188 of 200. v2 gives nothing over v1 on independent data. The known errors are kept as strict xfail tests. Tag `beat-level-comparison-2026-11-12`.

### 2026-11-12-bands-001: does splitting events by band tell the beat from its half? (issue #15)

- **Before:** *hypothesis:* low, mid and high envelopes and their joint pattern carry beat information that the full envelope lacks. *Rule set by Lex:* if they do, make a candidate and test it on a new set; if they do not, keep the negative result.
- **Runs:**
  - hats with an accent on the beat: bands 98.1%, full 93.4%;
  - hats all at one level: 97.8% against 95.1%;
  - hats at one level and at the same physical step under both labels: 95.7% against 95.5%, McNemar χ² = 0.1.
- **Interrupted:** the first analysis crashed at the very end (`HERE` undefined), after computing every feature. It was rerun with a feature cache.
- **Outcome:** negative, within its scope (these features, two classifiers, one generator). The gain came from conventions in the generator, not from the beat. No candidate was made. Commit `ccbd8b4`.
- **Correction (issue #17):** the first wording, "the bands carry no information about the beat", was wider than the evidence. It was narrowed to the tested features, classifiers and generator.

### 2026-11-12-level-001: measure and validate the amplitude envelope (issue #21)

- **State:** planned. Written before any run.
- **Question:** can our own method read the envelope of a sound accurately, its shape and its characteristic time? And does Envelope behave as an element of the Level column when the sound is compressed or stretched in time?
- **Method:**
  - **Estimators:** a moving RMS, and the smoothed magnitude of the analytic signal (computed with the FFT, our own code). Both use a Hann analysis window w from 0.5 to 20 ms.
  - **True envelopes:** a raised-cosine rise, an exponential decay, a Gaussian burst, and a constant level.
  - **True times:** the 10–90% rise, the 90–10% fall, and the full width at half maximum, from 1 ms to 500 ms.
  - **Carriers:** a sine and a harmonic tone at 55, 220, 880 and 3520 Hz, and white noise. Additive noise at ∞, 20 and 10 dB SNR. Three seeds for the random parts.
- **Hypotheses:**
  - **H1:** where the window is at most a quarter of the true time and at least three carrier periods, the time is recovered within 10% and the shape within 0.05, measured as the RMS of the peak-normalised difference.
  - **H2:** a change faster than about two carrier periods cannot be read. The limit scales as 1/f0.
  - **H3:** a noise carrier needs a longer window, because its envelope fluctuates by itself.
  - **H4:** under a tape-speed change by k, the measured time changes by 1/k within 5%, Z moves by −log₂ k, and the normalised shape stays the same.
- **Criteria fixed now:** Envelope counts as checked, in the conditions tested, if inside a stated valid region:
  - the time error is at most 10% at the median and 20% at the 95th percentile;
  - the shape error is at most 0.05;
  - a constant tonal level shows less than 1 dB of false change;
  - doubling the amplitude raises the reading by 6.02 ± 0.1 dB;
  - the time-scaling factor holds within 5%;
  - the valid region covers the table's τ range, 2 to 50 ms, at least for tonal carriers above some stated f0.
- **Development, runs and outcomes (appended after the runs):**
  - **Grid v1** (`runs/20261112T121927Z-grid-04751999c485`): inside the region w ≤ T/4 and w·f0 ≥ 2, all 88 clean tonal cells passed, but only 1 of 88 at 20 dB SNR. *Cause:* an implementation error in the measure, not a limit of the method. The noise floor was removed in amplitude (e − floor), but noise adds in power, so every time read in noise came out short (−9 to −23%).
  - **Scaling v1:** crashed (`runs/20261112T121927Z-scaling-04751999c485` keeps the crash). The analysis margins were fixed in seconds and longer than a signal compressed eight times. Fixed by scaling the margins with the tape speed; this changes nothing at speed 1. Rerun: `runs/20261112T122408Z-scaling-04751999c485`.
  - **runlog gap found:** untracked experiment files were not in the recorded diff. Grid v1 ran on an uncommitted `envelope.py`. `runlog.py` now hashes every `.py` file of the experiment folder.
  - **Grid v2** (`runs/20261112T122633Z-grid-99c2fb42aeb6`): the floor removed in power, √(e² − floor²). Version 1 can still be run with `FLOOR = "amplitude"`. The grid is development data from here on.
  - **Scaling, dev:** it used a 2 ms window on a 220 Hz carrier (w·f0 = 0.44), which is outside the region. Its errors therefore do not test H4. A new scaling check inside the region is added for the held-out run.
- **Frozen before the held-out run:**
  - **Method:** the analytic estimator, v2.
  - **Region** (`region.py`):
    - tonal: w ≤ T/4 and w·f0 ≥ 2, and, if SNR is finite, SNR ≥ 20 dB with w ≥ T/50 and w ≥ 2 ms;
    - noise carrier: T/4 ≥ w ≥ 10 ms and SNR ≥ 20 dB;
    - outside the region: SNR below 20 dB.
  - **On development:** 168 of 168 region cells pass for both estimators; a constant tonal level shows at most 0.80 dB of false change; a noise carrier shows 2.04 dB, which is its own fluctuation.
- **Held-out:** other seeds (100–102), pitches (110, 440, 1760 and 7040 Hz), times (1.5 to 300 ms), windows (0.7 to 30 ms), and SNR 30 dB added; plus a scaling check inside the region. Run once.
- **Held-out outcome** (`runs/20261112T123234Z-holdout-c578dc8bc74d`, `…-scaling_holdout-…`), run once:
  - **Region:** 279 of 279 cells pass for both estimators; median time error 0.32%, 95th percentile 3.9%, worst 12.9%; shape error at most 0.035.
  - **Constant tonal level:** at most 0.61 dB of false change. Linearity is exact.
  - **Tape speed:** tones within 0.55%; a compressed noise carrier is off by up to 7.2%, so **that criterion is not met for noise**. The compressed noise cases leave the region, because the scaled window falls below 10 ms while the bandwidth stays full.
  - **Extra check after the held-out run, not part of it:** 20 seeds of a harmonic tone compressed by 4 gave a median of 0.09% and a maximum of 1.97%. A core test first failed with a 1% tolerance, tighter than the 5% criterion. Its tolerance now follows the criterion.
- **Decision:**
  - Envelope is **checked for tonal sounds** in the region, where a change lasts at least 8 carrier periods and the SNR is at least 20 dB. It is marked ✓ in the table for Z 5.62 to 13.26.
  - It is **not checked for noise-like sounds** at its typical time; the reading needs a 10 ms window, so only changes of 40 ms and longer.
  - The analytic estimator is adopted as `pts.amplitude_envelope()`, with tests.
  - Next: real notes with known onsets; other envelope shapes; inharmonic sounds.

### 2026-11-12-cards-001: the sample element card, Vibrato (issue #24)

- **Before:** one sample card, shown to Lex before the other nine are built. Every "measured" line on it must link to evidence. Every prediction must have been written down before its test, and must say what would prove it wrong.
- **Done:**
  - `table/cards.json` holds the card data, and `table/build_cards.py` builds it into both copies of the third edition;
  - the card opens on a click and holds its sections, a chart drawn from the vibrato experiment's numbers, and three predictions (one came true, two are waiting);
  - the collider opens from `?recipe=vibrato` with a with/without button.
- **Checks:**
  - In the browser, the card opens and has all its sections. Elements without a card keep the old panel.
  - The prediction "Vibrato lives in the Event row" is backed by the git history: the second edition placed Vibrato in row 3 (commit `3916a46`, 2026-11-10 21:32) before the measurement (`86ca8e1`, 23:11).
  - The collider found vibrato at 5.49 Hz with it on, found nothing with it off, and found 5.49 Hz again after switching back.
- **Corrections while building:**
  - The draft condition for refuting the prediction said "faster than 8 wobbles a second". The Event row ends at 20 (Z 10.7), so the condition did not match the prediction. It was corrected before publishing.
  - Locally, `edition3.html` shows broken characters, because the fragment has no charset and the local server sends none. The standalone copy and GitHub Pages are unaffected.

### 2026-11-12-cards-002: the other nine cards of wave 1 (issue #24)

- **Before:** Lex approved the Vibrato card. The rule is the same as for the sample: every measured line links to evidence, and every prediction says what would refute it and links to a record from before its test.
- **Done:**
  - cards for Pitch, Pulse, Sidechain pump, Meter, Harmonic rhythm and Envelope;
  - cards for the predicted cells Variation, Spatial motion and Width arc, which are marked 🔮 and say plainly that they are only built in the collider;
  - collider recipes `pitch`, `pulse`, `meter`, `variation`, `spatial` and `width`.
  - Envelope, Sidechain pump and Harmonic rhythm have no collider element yet. Their cards say so.
- **Checks:**
  - in the browser, all ten cards open without errors, each with its six sections;
  - every linked file exists;
  - for every recipe with a switch, the collider's detector finds the element when it is on and finds nothing when it is off: Vibrato 5.49 Hz, Pulse 110.0 BPM, Meter 3 beats, Variation 4 bars, Spatial motion 2.01 bars, Width arc 8.01 bars.
- **Corrections before publishing:**
  - Sidechain pump is built on Momentary loudness, not on "Loudness".
  - The evidence link for the bar prediction pointed to `docs/z16_border.md`, which does not hold the numbers. The real record is the tempo-series README at commit `069cff0` (2026-11-10 23:15): "the bar should land in row 5 (Z 16.58 and 16.26)". Those tracks were measured at 23:17 and 23:31.
  - Collider facts are labelled as collider facts (for example "in the collider, a rhythm without accents gives no meter").
- **Next:** collider elements for Envelope, Sidechain pump and chord changes, each with a detector and a control; then wave 2 (defects to hear).

### 2026-11-12-cards-003: the prediction scoreboard (issue #24)

- **Before:** a prediction is counted only if it was written down before its test. Every entry names its record and its test.
- **Checked in the git history:**
  - the row predictions of the second edition and the compression test date from 21:32, and the Periodicity column was measured at 21:43;
  - vibrato was measured at 23:11;
  - the bar values were written at 23:15 and measured at 23:17 and 23:31;
  - "finds 3 where 3 is" was written at 23:34 and measured at 23:46;
  - the Envelope criteria were fixed before its runs.
  - Observed patterns that became hypotheses (late vibrato, rigid harmonic rhythm) are listed as waiting, not as results.
- **Result:** `table/predictions.json` holds 23 predictions: 8 came true, 1 partly, 3 did not (Loop, Repetition, and Envelope scaling for every carrier), and 11 are waiting.
- **The scoreboard:** a strip above the table in both copies; each entry opens its element's card or panel.
- **Checked in the browser:** all 23 entries render, every element link resolves, and there are no errors.

### 2026-11-13-tapping-001: verified beat labels by tapping (issue #15)

- **State:** done. The protocol was written before any tap; the deviation and the outcome were added after the taps.
- **Question:** do the frozen pulse rules (old, candidate v1, candidate v2) return the beat on our own real recordings, when the beat is labelled by a person?
- **Protocol, fixed now:**
  - **Material:** one 30 s excerpt per track from the full mix (all stems summed), starting at 30% of the track. There are 13 tracks, the drum-stem set of `experiments/2026-11-12_beat_level/labels.json`.
  - **Blinding:** tracks are shown as "Track 1" to "Track 13" in a random order, fixed by seed 20261113. No track name, no requested tempo and no detector output is shown.
  - **Tapping:** two passes per track, with a key or a button on every beat. The first 4 taps of a pass are dropped. Intervals outside 0.6 to 1.6 times the pass median are dropped as slips. A pass needs at least 12 remaining intervals.
  - **Labels:**
    - verified: the two pass medians agree within 4%; the beat is their mean;
    - ambiguous: the passes are a factor of 2 apart (within 4%), and both levels are accepted;
    - otherwise the track is tapped again;
    - "no steady beat" is recorded as none.
  - **Scoring, after all labels are in:** the frozen old rule, v1 and v2 each run once on the drum stem of each track (full length, as in `results_real`). The beat-level metric is unchanged: exact within 3%, then precision, subdivision, multiple, other. Ambiguous tracks are scored against both levels and reported apart.
- **Hypothesis:**
  - v1 and v2 are exact on more verified tracks than the old rule;
  - the 80 BPM boom-bap retake is the expected error of the candidates.
- **Clarification of the protocol (before any real tap):**
  - when a track is tapped more than twice, any two valid passes that agree within 4% verify it; the beat is the mean of that pair;
  - a factor of 2 between two passes, with no agreeing pair, makes the track ambiguous.
  - Found while testing the page on synthetic taps: comparing only the last two passes would have asked for a fourth pass after a good first and third.
- **Deviation during tapping (written after the taps, before any scoring):**
  - the first three passes of Track 1 followed the drum rhythm (bursts of fast taps and pauses), not a steady pulse. Two of them happened to agree within 4%, so the rule alone would have accepted a label that is not a beat;
  - those passes were moved to `taps_practice.json` outside the repository (the timestamped history keeps them), Track 1 was restarted, and the page instruction was clarified to "a steady, even pulse ... the same gap every time, even through breaks";
  - lesson: agreement between passes does not prove a steady pulse. A future protocol should also bound the spread of the kept intervals;
  - the restarted Track 1 got four steady passes that never agreed (each slower than the one before), so it is incomplete and excluded;
  - the other 12 tracks were verified on their first two passes (ratios 1.000 to 1.016). No detector output was seen before or during tapping.
- **Outcome (run `20261113T060232Z-score-3ca4a3164622`, one scoring run):**
  - labels: 12 verified, 0 ambiguous, 0 none, 1 incomplete (Track 1);
  - exact on the 12 verified tracks: **old 9, v1 7, v2 7**. The hypothesis is false: the candidates are not better on tapped labels, they are worse by two tracks;
  - per track, against the old rule:
    - v1 and v2 lost `meter_3-4` (tapped 62 BPM, the bar; old found 60.8, the candidates 181.9) and `tempo_080_4-4_retake` (tapped 80.3; the candidates found 160.9);
    - v1 and v2 moved `tempo_174_4-4` from multiple (old 43.5) to subdivision (174.0); the tapped beat was 87.7, half the requested tempo, so no rule found it;
    - both 6/8 tracks were tapped at the dotted level (105.5 and 63.4 BPM) and every rule returned twice that;
    - `tempo_080_4-4` was tapped at 120.7 BPM, and every rule agreed with the listener, not with the prompt. This confirms that the prompt tempo is not a label;
  - every miss of every rule is a metrical relative of the tapped beat (×2, ×3 or ½). No rule returned an unrelated period. The rules find the metrical grid; they disagree with the listener about which level is the beat;
  - limits: one listener, 12 tracks. This listener tapped slow levels (half time, the bar in 3/4, the dotted beat in 6/8), and another listener may choose differently. A difference of two tracks is not significant, but it is against the pre-registered direction.
- **Decision (issue #15):**
  - the old rule stays; candidates v1 and v2 are not adopted. Their gains on synthetic and held-out sets did not transfer to tapped labels, because refine-from-multiples pushes them towards faster levels;
  - this is kept as a negative result, with all runs;
  - next, in a new issue: report the confirmed metrical ladder (all related levels) instead of one "beat", and collect labels from more listeners before choosing a preferred level. The beat level is a perceptual choice, and one listener cannot settle it.

### 2026-11-13-ladder-001: the metrical ladder instead of one beat (issue #29)

- **State:** done. The protocol was written before any ladder run; the dev changes, the frozen constants and the outcome were added in order.
- **Question:** can the pulse be reported as a ladder of related levels (the tatum and its groupings by 2 or by 3), each confirmed, so that the listener's beat is on the ladder without the ladder being every multiple?
- **Method, fixed now:**
  - the seed is the old rule's period (onset envelope, `envelope_periodicity`). A seed that is not confirmed gives an empty ladder;
  - **down:** from the current level l, try l/2 and l/3 (each moved to the nearest autocorrelation peak within 2%). A division joins the ladder if it passes `confirm_period`; if both pass, the one with the higher significance wins. Repeat while the level is at least 0.06 s;
  - **up:** from the current level l, try 2l and 3l. The grouping evidence for factor k is z_k = (r(kl) - mean of r(jl) for j = 1..k-1) / sigma, with the Bartlett sigma at lag kl. A grouping joins the ladder if z_k reaches Z_ACC and kl passes `confirm_period`; the larger z wins. Repeat while the level is at most 4.5 s;
  - Z_ACC is the only free constant. It is chosen on the dev grooves (seeds 0-199) and frozen before any held-out run.
- **Held-out check, run once:** the final grooves (seeds 50000-50199), the second held-out set (`holdout_b`), the negatives of the confirmation experiment, and the 12 tapped tracks.
- **Success criteria:**
  - S1, coverage: the true beat is on the ladder (within 3%) in at least 95% of the held-out grooves with a confirmed seed, and on at least 11 of the 12 tapped tracks;
  - S2, compactness: the median ladder has at most 5 levels between 0.06 s and 4.5 s (all ×2 and ×3 relatives in that range would be about 10);
  - S3, meter: for simple meters with 2, 3 or 4 beats a bar, the first grouping above the true beat is 2 for 2 and 4 beats and 3 for 3 beats in at least 70% of cases, and more often than the baseline that always answers 2;
  - S4, negatives: the ladder is empty on at least 95% of the negatives;
  - reported without a target: the level just below the beat against the true subdivision, and the meters with 5, 6 and 7 beats.
- **Decision rule:** the ladder goes into the core only if S1 to S4 all hold. Otherwise it stays an experiment and the failure is recorded.
- **Changes on the dev grooves (before any held-out run):**
  - divisions were never confirmed in the full-band onset envelope: the kick and the snare dominate its autocorrelation, and quiet hats between the beats hardly change it (dev seeds 1, 5 and 7). Divisions are now also looked for in a high-band envelope (2500 Hz to 11 kHz), and a division joins the ladder if it is confirmed in either envelope. They are still rarely confirmed when white noise covers the hats (SNR 0 to 15 dB), which is the honest answer;
  - **first tuning run, autocorrelation evidence for groupings** (its run folder was deleted by mistake before it was committed; the numbers below are copied from its console). Coverage 0.980 and median size 1 to 2 at every Z_ACC. Meter accuracy 0.537, 0.300, 0.225, 0.150, 0.113, 0.025 and 0.000 at Z_ACC 1, 2, 3, 4, 5, 6 and 8, against a baseline of 0.662 (n = 80). When a grouping was found it was mostly right (43 of 47 at Z_ACC 1), but most bars got no grouping at all. The autocorrelation difference is too weak a test;
  - the grouping evidence is therefore replaced by an accent test. The envelope maximum near each event of the level is taken in three bands (40-150 Hz, 150-2500 Hz, 2500 Hz-11 kHz). For factor k, a Welch t compares every k-th event with the others, taking the best band and the best offset. Z_ACC is now a threshold on that t;
  - the division metric in `evaluate.py` read the step of the wrong level (it scored 0.000 at every Z_ACC); this was fixed.
  - selection rule for the accent threshold, written while the second tuning run was still going: Z_ACC is the grid value (2, 3, 4, 5, 6 or 8) with the highest dev meter accuracy among those with coverage of at least 0.95 and a median size of at most 5. A tie goes to the larger value, which makes fewer false groupings.
  - **second tuning run (accent test):** coverage 0.980 and median size 2 at every Z_ACC; meter accuracy 0.762, 0.713, 0.700, 0.688, 0.637 and 0.613 at Z_ACC 2, 3, 4, 5, 6 and 8, against a baseline of 0.662 (n = 80); division 0.286;
  - two defects found by the new regression test `tests/test_ladder.py` (kicks every 0.4 s, no hats):
    - a false division at 0.14 s, confirmed in the high band from a bump inside each kick (autocorrelation 0.035 against 0.8 at the beat). A division must now reach DIV_SHARE = 0.25 of the level's own peak in the same envelope (real hats on dev give 0.5 to 1.05);
    - the meter and division metrics read the step stored on a level, which is wrong when the beat lies below the seed. Both now read the factor from the two periods;
  - so the tuning was run a third time, and the selection rule above applies to that run.

### 2026-11-13-cards-004: the Sidechain pump in the collider (issue #24)

- **State:** done.
- **What:** a new collider element, Sidechain pump (Sc). The pad and the melody pass through one gain that drops by Depth (3 to 18 dB) on every beat and ramps back over Release (60 to 400 ms, at most 90% of a beat). The Sc card now opens the recipe `?recipe=sidechain` (120 BPM, 9 dB, 200 ms), with the with / without switch.
- **Detector (sandbox only):** the level of the pad's mid signal (L + R, so that the width arc cancels) in 50 ms windows every 10 ms, in dB. It needs a level swing of at least 1.5 dB (5th to 95th percentile), then the shortest autocorrelation peak from 0.2 to 2 s whose comb over four multiples reaches 0.9 of the best, with r of at least 0.5.
- **Check, every element of the first wave on, with and without Sc,** at 60 BPM 9 dB 200 ms 4/4, 90 BPM 3 dB 100 ms 3/4, 128 BPM 6 dB 150 ms 4/4, 174 BPM 12 dB 60 ms 4/4, 200 BPM 18 dB 400 ms 7/4 and 100 BPM 3 dB 400 ms 5/4:
  - with Sc: the pump was found at the beat every time, within 0.6% (worst: 671 ms against 667 ms at 90 BPM and 3 dB, r 0.83);
  - without Sc: no pump in any of the six;
  - the pulse and the width arc were found the same with and without Sc;
  - the recipe's own control run (Pulse and Sc) removed each element in turn, and each one disappeared.
- **Limit:** this is the sandbox detector, a simplified copy; official results stay in `pts/`.

- **2026-11-13-ladder-001, continued: the frozen ladder.**
  - third tuning run `20261113T063038Z-tune`: coverage 0.980 and median size 2 at every Z_ACC; meter accuracy 0.925, 0.875, 0.863, 0.850, 0.800 and 0.775 at Z_ACC 2, 3, 4, 5, 6 and 8, against a baseline of 0.662 (n = 80); division 0.281. At Z_ACC 2, bars of 5 and 7 beats got no grouping by 2 or 3 in 50 of 54 cases;
  - by the selection rule, **Z_ACC = 2**, frozen with DIV_SHARE = 0.25 and HIGH_FMIN = 2500 Hz before any held-out run. The second tuning run is kept as `20261113T061835Z-tune`.
- **Outcome, one held-out run each** (`20261113T064201Z-final`, `20261113T071718Z-tapped`):

  | Set | Seeded | Coverage | Median size | Meter (baseline) | Division |
  |---|---|---|---|---|---|
  | final grooves | 200/200 | 0.965 | 3 | 0.888 (0.629), n 89 | 0.306 |
  | second held-out set | 199/200 | 0.965 | 3 | 0.955 (0.731), n 67 | 0.802 |
  | tapped tracks | 12/12 | 12/12 | 3 | not scored | not scored |
  | negatives | 0/120 | empty 120/120 | | | |

  - S1 to S4 all hold;
  - on the tapped tracks every listener's beat is on the ladder: the bar of the waltz (60.8 BPM, grouping by 3 above 181.8), the dotted beats of both 6/8 tracks (105.0 and 64.0), and the half time of the 174 BPM track (87.0). The prompt tempo of `tempo_080_4-4` is not on its ladder, and the listener's 120.7 is;
  - every meter error on the final grooves was a 3-beat bar read as 2 (5 cases), a 2-beat bar read as 3 (1) or no grouping (4);
  - divisions stay weak on the final grooves (0.306), where white noise often covers the hats; they are much better on the second set (0.802);
  - limits: the meter rule only says 2 or 3 above a level; 5 and 7 beats are left without a grouping in most cases (41 of 45 on the final set), which is honest but not a meter. One listener labelled the real tracks.
- **Decision:** by the pre-registered rule the ladder goes into the core, as `pts/ladder.py`, beside the old rule, which still gives the single period of `envelope_periodicity`. The evaluated copy stays in the experiment folder, and a test checks that the two agree. Issue #15's question, which level is "the beat", is now answered by not choosing: the report shows the whole ladder.

### 2026-11-22-live-001: the metrical ladder on live recordings (issue #29)

- **State:** planned. Written before any ladder run on these recordings.
- **Question:** does the frozen ladder (`pts/ladder.py`) put the listener's beat on its ladder for real musicians, in rooms, streets and old 78s, and does it stay empty where there is no steady beat?
- **Material:** 17 live recordings in `data/material/live/` (sources and licences in `SOURCES.txt`; the audio stays out of git): a folk dance band, a jig, four street and village bands, bagpipes and drums, three jazz records of 1923, a work song, body percussion, a beach celebration recorded on the move, a Macedonian tambura improvisation, a Bulgarian krivo horo, and two free-rhythm controls (a violin improvisation and a taksim soundcheck). Lex's sung pair (free, with claps, claps only) will be added before tapping if it is recorded in time, under the same protocol.
- **Excerpts:** one 30 s excerpt per recording, starting at 30% of its length, but never before the music starts (20 s for the folk festival) and never running past the end. Peak 0.89, 50 ms fades. A random order with seed 20261122 and names hidden, as in step 2026-11-13-tapping-001. **Blinding is only partial:** Lex chose these recordings and knows their kinds; the detector output stays hidden until all labels are in.
- **Labels:** the tapping protocol of 2026-11-13-tapping-001 with its clarification, plus one bound learnt from that day's rhythm-tapping passes: a pass is valid only if the spread (coefficient of variation) of its kept intervals is at most 0.15. The steady passes of 2026-11-13 reached at most 0.149; the passes that followed the drum rhythm gave 0.164 to 0.294.
- **Scoring, once, after all labels are in:** the frozen ladder runs on each 30 s excerpt (what was tapped) and, as a secondary result, on the whole recording from the music start. The first 20 s of the folk festival (room sound only) is an extra negative.
- **Hypotheses:**
  - H1: the tapped beat is on the excerpt's ladder (within 3%) on at least 80% of the verified tracks. Live tempo drift and 30 s excerpts make this harder than the synthetic check (0.965);
  - H2: the ladder is empty on the two free-rhythm controls and on the room-only segment;
  - H3, reported without a target (too few cases): where the source states the meter (3/4 waltz by tag, 6/8 jig, 4/4 "When the Saints", 4/4 jazz, an uneven krivo horo), the first grouping above the tapped beat against that meter.
- **Decision rule:** if H1 or H2 fails, the failures are analysed and a defect issue is opened; the core is not changed on this material without a new held-out check.
- **Addition on 2026-11-25, before any tap or run on the live material:** one prediction is added to H3 with a target. On the krivo horo (`tsalapishko_krivo_horo_gerganov.ogg`) the ladder finds no grouping by 2 or by 3 directly above the tapped beat. Grouping by 2 or 3 there would be a wrong meter; no grouping is the honest answer for a crooked bar. The live hypotheses H1, H2 and this one are now on the prediction scoreboard as "waiting".

### 2026-11-25-cards-005: the scoreboard after issues #15 and #29 (issue #24)

- **State:** done.
- The issue #15 prediction "a rule can be found that returns the beat itself" is now **false**: the candidate lost on the tapped labels (7 exact against 9), and the beat level proved to be the listener's choice.
- Two pre-registered ladder criteria are added as **true** (coverage, and bars of 3 against 2), and the three live predictions as **waiting**.
- Scoreboard: 28 predictions, 10 true, 1 partly, 4 false, 13 waiting.
- The Pulse card was brought up to date: the ladder in its numbers and limits, the issue #15 prediction marked false, the ladder prediction added as true.
- The table page had no `<meta charset="utf-8">`. GitHub Pages sends the encoding itself, but a local server does not, and the scoreboard symbols then showed as mojibake. The tag was added; the standalone file already had it.
- **Clarification on 2026-11-25, still before any tap on the live material:** the krivo horo prediction can only be tested if the tapped level is a beat inside the dance cycle. A crooked cycle has long and short beats, so tapping every step gives uneven intervals that the spread bound (0.15) rejects, and the listener may instead tap the whole cycle or press "No steady beat". If the tapped level is the whole cycle, a grouping found above it would be about phrases, not about the meter. So in that case, or with "No steady beat", the prediction is recorded as **not testable** and stays out of the true and false counts. The listener gets no instruction specific to this track.
- **Uneven cycles (added on 2026-11-25, before any tap on the live material):** a musician can tap the steps of a crooked dance, long and short, and that is a correct beat. So a pass that fails the spread bound is now also tested as a **repeating uneven cycle**, instead of being thrown away:
  - the first 4 taps are dropped, and only extreme slips (under 0.3 or over 3 times the median interval) are removed;
  - for k = 2 to 5 taps per cycle and every starting phase, the cycle lengths (sums of k neighbouring intervals) must have a spread of at most 0.08, each step position a spread of at most 0.15, at least 6 whole cycles must fit, and the longest step must be at least 1.25 times the shortest (otherwise the pulse is even and the normal rule applies). The smallest k that passes is taken;
  - two such passes with the same k and cycle lengths within 4% give the label **uneven**, with the cycle length and the median step lengths;
  - uneven tracks are reported apart from H1. The ladder is asked only whether it holds the cycle length, and the krivo horo prediction stays **not testable** for an uneven label, as written above. The labels are kept for a future element of uneven meters.
  - checked before any real tap: synthetic 2+2+3 steps give an uneven cycle of k = 3 and no even period; steady taps give a period and no cycle; random taps give neither; two matching uneven passes label the track "uneven", two different ones ask for another pass. None of the 2026-11-13 passes is read as a cycle, so the three passes that followed the drum rhythm are still rejected.

### 2026-11-26-collider-003: a Noise control in the collider (issue #24)

- **State:** done.
- **What:** a new collider control, Noise (Ns): independent, seeded white noise in each channel of every stem, at Level dB RMS (-40 to -6 dB, full scale 0 dB). It is a control, not an element: it has no period, the results table says "nothing to find", and the control run does not remove it. Recipe `?recipe=noise`, presets "Noise only" and "Pulse through noise".
- **Findings:**
  - **noise only**, at -36, -30, -24, -18, -12 and -6 dB and two tempi: before the fix, the width detector reported a false 378 ms period at -12 dB. The cause: in noise the side-share curve decays slowly, and a bump of 0.01 on that slope passed as a peak. `detectSlow` now needs the peak to rise at least 0.15 above the lowest correlation between half its lag and its lag (as in `confirm_period`) and the period to be at least 0.4 s. After the fix: nothing found in 12 of 12;
  - **spatial motion and width arc under noise** (60 to 200 BPM, clean, -24 and -12 dB): all 15 spatial motions were found within 1%; width arcs were found in 12 of 15. Of the 3 misses, two are a 22 s cycle at 174 BPM, half the sound, which the old rule missed too; the third (120 BPM at -12 dB) is masked by noise: the old rule would have reported a wrong 0.39 s there, the new one reports nothing;
  - **pulse under noise:** a pulse alone is found at every level up to -6 dB (13 dB of noise over the drums). With a meter, whose weak beats are at 0.42 of the downbeat, the sandbox rule reads the bar as the pulse from -24 dB on and loses the meter. This is the beat-or-bar choice of issue #15 again; the Python ladder keeps both levels, the sandbox does not. Recorded as a known limit, and said in the recipe hint.

### 2026-11-26-calib-001: a calibrated false-alarm rate for period confirmation (issue #32)

- **State:** planned. Written before any run of the surrogate test.
- **Owner:** Claude. **Previous step:** 2026-11-12, period confirmation (issue #7), `experiments/2026-11-12_periodicity_confirmation/`.
- **Question:** `confirm_period()` decides in sigma (Bartlett's formula, 5 sigma, chosen on a training set). A sigma is a distance, not a probability: smooth swells, which have no period, reach a median of 7.6 sigma on the significance test and are stopped only by the return test. Can the decision state its false-alarm rate directly, and does that change any decision?
- **Method (from our Blind Signal Discovery project, re-derived in `pts/stats.py` with numpy only):**
  - the statistic of a track is S = min(significance, return, sqrt(2) x weaker half), all three from `confirm_period` with its thresholds set to zero. The candidate is picked by the full search in 0.25 to 2 s, so the choice of the best lag is inside the statistic (the look-elsewhere effect);
  - the null cases are K = 199 surrogates of the same onset envelope: cut into pieces of tau_lo/3 to tau_lo (83 to 250 ms) of random length and shuffled. They keep the track's own sounds and density and destroy repetition at the searched lags;
  - p = (1 + number of surrogates with S >= S_track) / 200; a period passes the surrogate test at alpha = 0.01, the smallest p-value that is reachable with two tail cases (p <= 2/200);
  - all rates are reported with exact (Clopper-Pearson) 95% intervals.
- **Data and split status:**
  - **fresh**, never seen: seeds 2000 to 2119 with the generators of 2026-11-12 (the six non-periodic families in turn, and grooves as positives); the 12 real drum stems shuffled again in the audio domain with a new seed (26);
  - **development**, already inspected in 2026-11-12: the training (0 to 59) and test (1000 to 1059) seeds, and the real stems with the seed 7 shuffles. They are re-run only to compare the two rules on the same signals.
- **Hypotheses:**
  - H1 (calibration): on the shuffled real stems, the null by construction, the surrogate test passes at most 1% plus sampling error; the guarantee is approximate, because the stems are shuffled as audio and the surrogates as envelopes. Expected: 0 of 12, which can only show gross miscalibration;
  - H2 (other negatives, no guarantee): on the fresh negatives of all six families, the surrogate test passes at most 5% (6 of 120). The swells are the risk: shuffling destroys a swell, so a swell differs from its own surrogates without being periodic. The return term of S is meant to prevent that;
  - H3 (power): every positive that the sigma rule confirms has p at the floor (1/200), because rhythm reaches 19 to 55 sigma;
  - H4: the two rules disagree on at most 2% of all signals. Every disagreement is listed with its evidence.
- **Decision rule, fixed now:**
  - the surrogate p-value is added to `confirm_period` as an optional, reported piece of evidence (off by default, because it costs 199 extra searches) if H1 holds;
  - it becomes part of the decision (sigma rule AND p <= 0.01) only if, on the fresh data, it rejects at least one negative that the sigma rule confirms and loses no positive that the sigma rule confirms. If it changes nothing, it stays evidence only: a gate that never acts only adds cost;
  - if H2 fails, the surrogate test is not adopted as a gate, and the failing family is analysed in a defect note.
- **Limits known before the run:** 12 real stems can reveal only a gross error; the surrogates test "the order of events is random", which is not the only way a track can be non-periodic.
- **Run:** `20261126T124214Z-final-7d14a7e63135` (code at 7d14a7e, 534 s), one run, no reruns. Results: `experiments/2026-11-26_calibrated_confirmation/runs/20261126T124214Z-final-7d14a7e63135/`.
- **Outcome against the hypotheses:**
  - H1 **holds**: 0 of 12 shuffled real stems pass the surrogate test (95% CI 0 to 26.5%), on both shuffle seeds. As stated before the run, 12 cases can only exclude a gross error;
  - H2 **holds**: 2 of 120 fresh negatives pass (1.7%, CI 0.2 to 5.9%), against a limit of 6. One is random drum hits at p = 0.010, exactly at alpha; the other is a smooth swell at p = 0.005, the risk named before the run. The p-values of the fresh negatives are close to uniform (median 0.54, 5% of them at or below 0.05), although only the shuffled stems are exchangeable with the surrogates by construction;
  - H3 **fails by one case**: 262 of 263 positives confirmed by the sigma rule have p at the floor 1/200. The exception is a training click train (seed 58) at p = 0.010: one of its 199 surrogates reached S = 8.58 against its own 8.46. Shuffled pieces of up to 250 ms keep part of a fast pulse, so the surrogates are not a perfect null near the short end of the range (tau_lo). It still passes at alpha;
  - H4 **holds**: 4 disagreements in 528 signals (0.8%). Three are negatives that the surrogate test passes and the sigma rule rejects; one is a training click train (seed 40) that the surrogate test confirms at p = 0.010 and the sigma rule misses (4.7 sigma).
- **What this shows:** the sigma rule is **more conservative** than a 1% false-alarm rate: it passed 0 of 252 negatives in all sets (CI 0 to 1.5%), where a calibrated 1% test passes about 1%. Its real false-alarm rate is below 1.5% (95%), but sigma does not say how far below. The surrogate p-value states its rate directly and is close to calibrated even on families it does not model.
- **Decision, by the rule fixed before the run:**
  - the surrogate p-value is **adopted as reported evidence** (H1 holds): `pts.periodicity.surrogate_p()`, off by default because it costs 199 extra searches (about 1 s per track);
  - it is **not made a gate**: on the fresh data the sigma rule confirmed no negative, so the AND gate would never have acted. The decision rule stays the sigma rule;
  - every counted rate on the scoreboard now carries its exact 95% interval (computed by `table/build_cards.py`).
- **Found on the way:** with intervals, the issue #15 result reads 7 of 12 (CI 28 to 85%) against 9 of 12 (CI 43 to 94%). The prediction is "false" by its pre-registered rule (the candidate had to win and did not), but these 12 tracks do not show that the old rule is better. The scoreboard entry is unchanged; this note is the correction of its reading.
- **Limits:** the surrogates keep repetition shorter than tau_lo, so a period just above tau_lo is tested against a slightly periodic null (conservative, as seed 58 shows). The 12 real stems are the only real material; other genres are untested.
- **Next:** the pilot "seam hunt" (step 2 of the plan in issue #32's motivation): the excess-power detector and the regime monitor on Suno tracks against the live recordings, with the shuffled-pieces null from `pts/stats.py`.

### 2026-11-26-seam-001: seam hunt, pilot (issue #34)

- **State:** planned. Written before any run on the material below.
- **Owner:** Claude. **Previous step:** 2026-11-26-calib-001 (conformal p-values in `pts/stats.py`).
- **Question:** a Seam is a join in generated audio where the background changes without a musical reason. Can a join be found from the background of the sound alone, with a calibrated false-alarm rate, before we have generated tracks with known join times?
- **Detector (prototype in the experiment folder, not in `pts/`):** the idea is the regime monitor of our Blind Signal Discovery project, re-derived for music.
  - mono mix, STFT of 2048 samples, hop 50 ms; 1 s blocks;
  - per block, 9 background features: the 10th percentile of frame power (dB) in 8 log bands from 100 Hz to 16 kHz (the floor between notes, not the notes), and the bandwidth ratio: energy above 16 kHz against 8 to 16 kHz (dB);
  - change score at each block boundary: |median of the next 6 blocks - median of the previous 6| / (1.4826 x pooled MAD of both sides + 0.5 dB), per feature;
  - two scores, both fixed now: **S_all** = the largest change over all 9 features, **S_bw** = the change of the bandwidth ratio alone (the feature that arrangement changes should move least);
  - a 30 s window gets the largest score over its boundaries 6 to 24 s, and the time of that boundary.
- **Calibration:** the 17 live recordings (`data/material/live/`), cut into non-overlapping 30 s windows. Each window gets a conformal p-value against the windows of the other 16 recordings (leave one recording out). A window is flagged at p <= 0.05.
- **Known seams (injection):** every live window gets each of four seams at a time drawn uniformly in 8 to 22 s (seed 20261126), scored against the windows of the other recordings:
  - bandwidth: everything after the join low-passed at 16 kHz (8th order Butterworth, zero phase);
  - floor: white noise at -60 dB relative to the window RMS added after the join;
  - tilt: a +3 dB high shelf above 4 kHz after the join;
  - splice: the audio after the join replaced by audio of the same recording from 60 s later (or earlier, if too close to the end), joined with a 5 ms crossfade.
  A seam counts as found if the window is flagged and the found time is within 1 s of the join.
- **Generated material (exploration):** the Suno tracks we hold as stems (`data/stems/*`, `data/material/tempo_series/*`, `data/material/meters/*` without `meter_6-8_real`, `data/material/vibrato/*`), each mixed by summing its stems, cut into 30 s windows and scored against all live windows.
- **Hypotheses:**
  - P1 (calibration): at most 10% of live windows are flagged under leave-one-recording-out (5% nominal; windows of one recording are not independent);
  - P2 (sensitivity): the bandwidth seam is found in at least 80% of windows by S_bw and by S_all; the floor seam in at least 60% by S_all; the tilt seam in at least 50% by S_all. The splice is reported without a target;
  - P3 (exploration, direction only): S_bw flags a larger share of Suno windows than of live windows. If not, there is no sign of bandwidth joins in this Suno material.
- **Decision rule:** nothing goes into `pts/` from this pilot. If P1 and P2 hold, the next step is a test on generated tracks with known join times (tracks extended at recorded times, requested from Lex), and the Suno candidates of P3 are listed for that test, not counted as seams. If P1 fails, the null is analysed first. If P2 fails for a seam type, that type is outside what background features can see.
- **Not tested here:** the excess-power detector of Blind Signal Discovery itself (a join without a crossfade would be a short broadband transient). It is a separate step.
- **Known confounds:** live recordings have room noise, walking microphones and crowd; Suno tracks are studio-clean, so they are not exchangeable with the live windows, and P3 is a comparison, not a calibrated test. Arrangement changes (instruments entering) move band floors too; that is why S_bw is kept apart.
- **Run:** `20261126T130343Z-final-8b6fbfe16b76` (code at 8b6fbfe, 107 s), one run. 95 live windows from 17 recordings, 380 known seams (6 splices excluded: recordings too short for a 60 s offset), 65 Suno windows from 15 tracks.
- **Outcome against the hypotheses:**
  - P1 **holds**: 4 of 95 live windows flagged by S_all (4.2%, CI 1.2 to 10.4%), 5 of 95 by S_bw (5.3%, CI 1.7 to 11.9%);
  - P2 **fails for every seam type**: bandwidth found by S_bw in 43 of 95 (45.3%, CI 35.0 to 55.8%; target 80%) and by S_all in 9 of 95; floor 1 of 95 by S_all (target 60%); tilt 1 of 95 (target 50%); splice 0 of 89 by S_all, 3 of 89 by S_bw;
  - P3 holds by the letter: S_bw flags 13 of 65 Suno windows (20.0%, CI 11.1 to 31.8%) against 5 of 95 live. It cannot be read as seams: the same score misses half of the known bandwidth joins, and Suno mixes are studio-clean, where energy above 16 kHz comes and goes with cymbals and hats. Several candidates sit in the first 10 to 20 s of a track, where the drums enter.
- **Post-hoc diagnosis** (`diagnose.py`, run `20261126T130602Z-diagnose-6f24a5d6bb7d`, written after the results, exploratory):
  - the live null is loud: its 95th percentiles are S_all 12.7 and S_bw 4.2. With the floor, tilt and splice seams the median scores (4.4 to 5.1 for S_all) are the same as without any seam (4.3): at these levels the joins are smaller than the natural movement of a live background (walking microphones, crowds, room noise);
  - bandwidth seams are invisible where there is nothing above 16 kHz to remove (the krivo horo file, -55 dB: 0 of 7). The 1923 transfers have the most energy above 16 kHz (-3 to -7 dB), which is surface noise of the record, not music;
  - S_all is worse than S_bw on bandwidth seams (9 against 43): taking the largest change over nine features adds the volatility of eight band floors to the one feature that carries the seam.
- **Decision, by the rule fixed before the run:** nothing goes into `pts/`; P2 failed, so there is no step to Suno joins from this design. What failed is narrower than "background features cannot see seams": against a live-recording null, single seams of these sizes (-60 dB noise, +3 dB tilt, a 16 kHz low-pass, a crossfaded splice) are below the background movement of live music. The pilot does not test a studio null, larger seams or a level sweep.
- **What it says about Blind Signal Discovery:** its regime-monitor idea, ported as it is, does not find seams in music. Its calibration did its job (P1 held, and the failure is measured, not guessed).
- **Next:**
  1. ground truth first: generated tracks with known extend times (request in `data/material_request.md`, section 7). Without them a seam detector can only be tuned on our own guesses of what a seam is;
  2. on those tracks: a null of the same track (its other joins-free windows), not of live recordings; the bandwidth feature alone; and the short-scale excess-power detector of Blind Signal Discovery for joins without a crossfade;
  3. a level sweep of the injected seams on a studio null, to give a detection limit in dB instead of one pass or fail.

### 2026-11-26-leak-001: stem leakage with the other stem as a witness (issue #38)

- **State:** planned. Written before any run.
- **Owner:** Claude. **Previous step:** 2026-11-26-calib-001 (conformal p-values).
- **Question:** a separated stem can hold part of another source, for example voice in the drum stem. The vocal stem of the same track is a witness of that voice. How much of a target stem does the witness explain, and from what level can we tell?
- **Estimator** (prototype in the experiment folder; the method is the witness-channel regression used to remove known noise in gravitational-wave detectors, re-derived):
  - mono, STFT of 2048 samples with a Hann window, hop 512, at 48 kHz; bins from 100 Hz to 12 kHz;
  - for every bin k, the complex gain of the witness V in the target D over all frames, g_k = sum_t D V* / sum_t |V|^2. The **explained energy** is sum_k |sum_t D V*|^2 / sum_t |V|^2;
  - the statistic is the **explained share** of the target: explained energy / sum_k sum_t |D|^2. The leakage estimate in dB relative to the target is 10 log10 of that share;
  - significance: the same statistic for the witness circularly shifted by K = 199 random offsets between 2 s and the length minus 2 s (seed 20261126); conformal p, detection at p <= 0.01. A shift keeps the witness's own sound and timing statistics and destroys only its alignment with the target.
- **Material:** Suno stem sets with a lead vocal and drums at 48 kHz, one per song: Boo-da Boo-da Boo-da Boom, Data Corruption (The 42nd Blueprint Ash_Circuit), EVERYTHINGS ALRIGHT, Metro, Pocket Blues (from Lex's archive, listed with hashes in an internal manifest outside git; provenance guessed from Suno's stem naming, not yet confirmed by Lex) and GRAVITY and Pure voltage (`data/stems/`). Excluded: the set of 04.03.26 (its stems have different lengths, so they are not one track), the 44.1 kHz second exports of Metro and Pocket Blues (the same songs).
- **Excerpts:** 60 s per song, the window with the most lead-vocal energy (1 s steps).
- **Ground truth across songs:** for every ordered pair of different songs (7 x 6 = 42 pairs), the drums of song A are the target and the lead vocal of song B is the witness. Before writing, the true leakage of B's voice into A's drums is zero. Written in at L = -50, -45, -40, -35, -30, -25 and -20 dB of the drum energy:
  - **linear:** the witness itself, scaled;
  - **masked:** the witness passed through a random binary time-frequency mask that keeps each STFT cell with probability 0.5 (seeded), then scaled to the same leak energy. This is closer to what a separator leaves behind.
- **Hypotheses:**
  - H1 (false alarms): without writing, at most 2 of the 42 pairs are detected (1% nominal);
  - H2 (detection limit): linear leaks are detected in at least 90% of pairs at -35 dB; masked leaks at -30 dB;
  - H3 (level): for linear leaks at -40 dB and above, the median absolute error of the leakage estimate is at most 1 dB. For masked leaks the estimate only counts the part coherent with the witness; its bias is reported, not judged;
  - H4 (exploration, no target): within each song, the matrix of explained shares between all its stems (target rows, witness columns), with p-values.
- **Decision rule:** if H1 to H3 hold, the estimator goes into `pts/` as a measurement of stem leakage, with its detection limit stated, and the within-song matrices become the first leakage report on Suno stems (a candidate metric for the PHARMAKON splitter, noted in the internal journal). If H1 fails, the shift null is analysed before anything else. If H2 or H3 fails, the limit is reported as measured and nothing is adopted.
- **Limits known before the run:** seven songs, all Suno; mono only; a leak that is not coherent with the witness (a separator's own noise, a reverb tail it invents) is not measured by this estimator.
- **Amendments before the first data run** (found by a synthetic check only: white noise as the target, gated filtered noise as the witness; no stem was analysed):
  - with one complex gain per bin (508 free gains) the chance level of the explained share was about -35 dB, and a -40 dB leak read as -33 dB. The estimator now uses **one complex gain per log band (16 bands, 100 Hz to 12 kHz)**, which lowers the chance level to about -47 dB, and the leak estimate **subtracts the chance level** (the median share over the shifted witnesses). The p-value is unchanged in kind (share at shift 0 against the shifted shares);
  - the inverse STFT divided by a near-zero window sum at the two ends of the excerpt; after masking this blew the energy up by 10^4. Those edge samples are now zeroed;
  - leak levels are defined as energy **in the measured band** relative to the target's energy in that band, so that the written level and the estimate measure the same thing (white noise has half its energy above 12 kHz, which gave a +2.5 dB offset).
  - After the changes, on the same synthetic signals: linear leaks written at -45, -40 and -30 dB read -43.3, -39.1 and -29.8 dB; masked leaks -44.0, -39.9 and -30.7 dB; all with p = 0.005. Hypotheses and decision rule are unchanged.
- **Run:** `20261126T135152Z-final-30531db5f2eb` (code at 30531db, 1437 s), one run. 7 songs, 42 cross-song pairs, 7 within-song matrices. Inputs and excerpt starts with SHA-256 in `results.json`.
- **Outcome against the hypotheses:**
  - H1 **holds**: 1 of 42 pairs detected without any leak (2.4%, CI 0.1 to 12.6%; drums of Data Corruption against the voice of Pocket Blues, p = 0.005);
  - H2 **fails**: linear leaks at -35 dB are detected in 6 of 42 (14%; target 90%), masked leaks at -30 dB in 30 of 42 (71%). The measured limit: **-25 dB for both kinds** (41 of 42, CI 87 to 100%); -30 dB gives 83% (linear) and 71% (masked);
  - H3 **fails at -40 dB and holds from -35 dB up**: median absolute error 3.1 dB at -40, 0.99 at -35, 0.49 at -30, 0.17 at -25, 0.06 at -20. Masked leaks read about 1 dB low from -35 dB up (the coherent part only, as expected);
  - why the synthetic check was too optimistic: the chance level of the share on real drums is -39 dB (median; -44 to -37 by song), against -47 dB on white noise. Drum energy sits in few frames, so fewer frames carry the estimate.
- **H4, exploration** (within-song matrices; only values above -25 dB are inside the measured reliable range):
  - **voice in the drum stem:** GRAVITY -21.8 dB and Pure voltage -21.5 dB (both p = 0.005, inside the reliable range); EVERYTHINGS ALRIGHT -29.8 dB (p = 0.005, in the range where detection is 71 to 83%); not detected in Boo-da, Data Corruption, Metro, Pocket Blues (below about -30 dB, or absent);
  - **stems that share the same audio:** Keyboard and Synth explain each other at -1.0 to -1.1 dB in GRAVITY and EVERYTHINGS ALRIGHT, Bass and Synth or Keyboard at -2 dB in GRAVITY; Lead and Backing Vocals at -5 to -7 dB in four songs; Backing Vocals and Percussion at -6 dB in Data Corruption. The estimator cannot tell which stem the shared part belongs to;
  - Pure voltage is coherent almost everywhere (-5 to -30 dB between most pairs): its twelve stems are heavily mixed into each other;
  - stems that are silent in the excerpt show -inf with p = 1 (Guitar and Woodwinds in EVERYTHINGS ALRIGHT, Strings and Brass in GRAVITY).
- **Decision, by the rule fixed before the run:** H2 and H3 failed, so **nothing goes into `pts/`**. The limit is stated as measured: on 60 s excerpts of real drums, a voice leak is detected reliably from -25 dB and its level is read within 1 dB from -35 dB. The within-song findings above -25 dB are reported as measurements with that limit.
- **Next (not run):** the full track instead of 60 s (about 4 times the frames, so the chance level should fall by about 6 dB), and weighting frames by the witness's activity. Both need a new pre-registered run on the same cross-song design.

### 2026-11-26-leak-002: stem leakage on full tracks, and frames weighted by the drums (issue #38)

- **State:** planned. Written before any run of the new estimators.
- **Previous step:** 2026-11-26-leak-001 (60 s excerpts; limit -25 dB, H2 and H3 failed, nothing adopted). Its cause: on real drums the chance level of the share is -39 dB, because drum energy sits in few frames.
- **Two estimators, both fixed now:**
  - **A, full track:** the estimator of leak-001 unchanged, on the whole common length of the two stems instead of 60 s. Expected gain: about 10 log10(4) = 6 dB for a 4-minute track;
  - **B, full track, weighted (generalised least squares):** every frame of every band is weighted by the inverse of the target's own power there, smoothed by a running median over 11 frames (plus 1e-3 of the band's median power). Drum hits get little weight, the quiet frames between them get much. The gain per band is g_b = sum_t w D V* / sum_t w |V|^2. The statistic for the p-value is the weighted explained share; the leak estimate is the unweighted energy of g_b V relative to the target's band energy, minus its chance level (median over the shifted witnesses).
- **Unchanged from leak-001:** STFT 2048/512 at 48 kHz, 16 log bands 100 Hz to 12 kHz, K = 199 circular shifts between 2 s and length - 2 s, detection at p <= 0.01, linear and masked leaks at -50 to -20 dB of the target's band energy. New seed 20261127.
- **Material and split status:** the same 7 Suno songs and 42 cross-song pairs as leak-001. They are **development data** now: leak-001's result motivated this step. No parameter of A or B was fitted on them (the median window, 11 frames, and the floor, 1e-3, are fixed by reasoning, not tried). A held-out confirmation needs new stem sets (for example the extended tracks Lex will generate, which come with stems).
- **Hypotheses (the targets of leak-001, now asked of A and B):**
  - H1: without a leak, at most 2 of 42 pairs detected;
  - H2: linear leaks detected in at least 90% of pairs at -35 dB, masked leaks at -30 dB;
  - H3: median absolute error of the linear estimate at most 1 dB at -40 dB and above;
  - H4 (exploration): the within-song matrices on full tracks with the estimator that passes.
- **Decision rule:** the first estimator that meets H1 to H3 (A before B, as the simpler) goes into `pts/` as `pts/leakage.py`, with its measured limit and a note that its validation used development data; a held-out check on new stem sets follows before any PHARMAKON use. If neither meets them, the measured limits of both are reported and nothing is adopted.
### 2026-11-26-seam-002: seam protocol v2, development on studio material (issue #34)

- **State:** planned. Written before any run of the new features.
- **Why a v2:** the pilot (2026-11-26-seam-001) used live recordings as the null, and their background moves more than the joins did. Lex does not remember which archive tracks were extended, so the ground truth will be new Suno tracks with written-down extend times (material request, section 7). The protocol for them must be frozen before they arrive.
- **The question, in two stages:**
  - **Stage 1 (is a join visible?):** at each known join, a feature is compared with the same feature at other places of **the same track**. Per join and feature: the largest value in ±2 s around the join, against the largest values in ±2 s windows centred on every second of the track that is more than 10 s from any join and not in the first or last 10 s. Conformal p per join. Per feature: the number of joins with p <= 0.05 against a one-sided binomial with rate 0.05; Holm correction over the five features at 0.05;
  - **Stage 2 (blind detection):** only if Stage 1 finds a visible feature; designed after Stage 1.
- **Five features, frozen in `seam_features.py` before any run** (mono mix; STFT 2048/512; values every 0.25 s):
  - `envelope`: change of the median log energy in 24 log bands (50 Hz to 16 kHz) over 4 s before and after, mean over bands of |difference| / (1.4826 x pooled MAD + 0.5 dB);
  - `floor`: the largest change over 8 bands (100 Hz to 16 kHz) of the 10th percentile of frame power (dB) over 6 s before and after;
  - `bandwidth`: change of the median ratio of energy above 16 kHz to 8 to 16 kHz (dB) over 6 s before and after;
  - `level`: change of the median total energy (dB) over 2 s before and after;
  - `click` (the short-scale idea of the Blind Signal Discovery detector): from an STFT of 512/128, the median over 4 to 16 kHz of how far one frame's log power rises above both of its neighbours. A join without a crossfade is a one-frame broadband spike; a drum hit decays over several frames.
- **Development sweep (this step):** Suno mixes in Lex's archive (unique files of at least 90 s with a Suno version suffix, excluding separator outputs and speed-changed copies; extend status unknown). Two fake joins per track at seeded times (seed 20261126, at least 20 s from the ends and 30 s apart). Conditions: none (fake joins on untouched audio); splice (audio after the join replaced by audio of the same track at least 30 s away) with no crossfade, 5 ms and 50 ms crossfades; low-pass after the join at 16 and 12 kHz; high shelf above 4 kHz of +1, +2 and +4 dB; level step of +0.5, +1 and +2 dB; white noise at -70, -60 and -50 dB re track RMS.
- **What the sweep is for:** the sensitivity of each feature to each kind and size of join, so that the real result can be read ("no feature saw the joins" means "the joins are smaller than these limits"). No feature is changed after the sweep; the protocol freezes all five.
- **Hypothesis to check the method:** with no join written, each feature has p <= 0.05 at about 5% of the fake joins (at most 10%).
- **Development run:** `20261126T145945Z-dev-f91c371fc8cf` (code at f91c371, 3820 s), one run. 21 Suno mixes, 42 fake joins per condition.
- **Outcome:**
  - **calibration holds:** with no join written, 1 to 3 of 42 fake joins have p <= 0.05 for each feature (2 to 7%; target at most 10%);
  - **what the features see:** a low-pass at 12 kHz after the join, seen by `bandwidth` in 28 of 42 (67%); at 16 kHz, 8 of 42 (19%). Splices of the same track, seen by `floor` in 9 to 12 of 42 (21 to 29%) and by `level` in 7 to 11 (17 to 26%); a splice without a crossfade by `click` in 6 of 42 (14%), with a 5 or 50 ms crossfade not (0 to 5%);
  - **what they do not see:** level steps of +0.5 to +2 dB, a high shelf of +1 to +4 dB, and white noise down to -50 dB stay at the chance rate (2 to 14%). In music the medians of level and spectrum move by more than this within a few seconds anyway, so a join of this size is below the music's own motion at the same place in the track.
- **Reading for the real joins:** if Stage 1 finds nothing, Suno's joins are smaller than a 12 kHz bandwidth change and than an audible splice; it would not exclude small changes of level, tilt or noise. As planned, no feature is changed after the sweep: `PROTOCOL.md` and `seam_features.py` stay frozen (SHA-256 b7243441…).
- **Material status:** Lex generated a first extended track on 2026-11-26 (Paper Wings Ballad, Suno v6, extend from 1:29.0) but Suno does not allow the download without payment before 1 December. The extend times are being sent to Claude in the chat before any audio exists here.

### 2026-11-26-leak-002, outcome

- **Run:** `20261126T144633Z-final-16b0271af642` (code at 16b0271, 7410 s), one run.
- **Estimator A (full track, unweighted):** H1 holds (0 of 42 without a leak; chance level -43.6 dB, against -39 dB on 60 s). H2 fails for linear leaks (26 of 42 at -35 dB) and holds for masked leaks (40 of 42 at -30 dB). H3 fails narrowly (median absolute error 1.10 dB at -40 dB; 0.41 at -35). Measured limit: **detection from -30 dB** (41 of 42 linear, 40 of 42 masked), level within about 1 dB from -40 dB. Five dB better than on 60 s, close to the 6 dB expected.
- **Estimator B (weighted by the target):** H1, H2 and H3 all hold on the cross-song ground truth: detection 90 to 95% from -40 dB, median error under 0.1 dB, chance level -97 dB.
- **But B disagrees with A on the real stems.** Voice in the drum stem, A against B: GRAVITY -23.9 dB against -92.5 dB, Pure voltage -25.0 against -43.2, EVERYTHINGS ALRIGHT -36.8 (p = 0.005) against -98.4 (p = 0.39). A agrees with the 60 s estimator of leak-001 (-21.8, -21.5, -29.8 dB).
- **Why:** B gives almost no weight to the frames where the drums are loud. A separator leaves another source mostly in the time-frequency cells where the target is loud (its mask passes them), so B looks only where real leakage is not. The ground truth wrote the leak evenly over time (linear) or through a mask independent of the drums, so it could not reveal this. The validation passed; the validation was not representative.
- **Decision (a deviation from the pre-registered rule, recorded as such):** by the letter of the rule B would go into `pts/`. It is **not adopted**, because the evidence above shows it would mismeasure the leakage it is meant to measure. A is not adopted either (H2 and H3 failed). Nothing goes into `pts/` from this step.
- **Lesson for the ground truth:** a leak must be written the way a separator leaves it, concentrated where the target is loud. Next step (to be pre-registered): masks drawn with a probability that grows with the target's own power in each cell; A and B both tested on it, together with the uniform leaks used here.
- **What stands from this step:** with A on full tracks, voice in the drum stem is measured at -23.9 dB in GRAVITY and -25.0 dB in Pure voltage (inside A's reliable range) and -36.8 dB in EVERYTHINGS ALRIGHT (detected, below the reliable range).

### 2026-11-26-leak-003: leaks written where the target is loud (issue #38)

- **State:** planned. Written before any run.
- **Why:** in leak-002 the weighted estimator B passed a ground truth whose leaks were spread evenly in time, but on real stems it contradicted A by up to 70 dB. A separator leaves another source mostly in the cells where the target is loud. The ground truth must contain such leaks.
- **Two new kinds of leak**, both made in the STFT domain of the witness V and returned to audio by the inverse STFT (then scaled to the level L):
  - **wiener:** V times the soft mask |D|^2 / (|D|^2 + |V|^2), where D is the target (the drums of song A) and V the witness at their natural levels. This is the mask a separator would use to pass the drums, applied to the voice;
  - **loud cells:** V kept only in the cells where the target's power is above the median of its frequency bin, elsewhere zero.
- **Also run again, for one table:** linear and independent-mask leaks as in leak-002, and no leak. Levels -40, -35, -30 and -25 dB of the target's band energy. Estimators A and B unchanged (imported from leak-002). Same 7 songs and 42 pairs (development data), new seed 20261128.
- **Hypotheses:**
  - H1: at most 2 of 42 detections without a leak, for each estimator;
  - H2: on wiener and loud-cell leaks, B reads at least 10 dB too low at -30 dB (median), which would confirm the cause found in leak-002; A reads within 3 dB;
  - H3: A detects wiener and loud-cell leaks at -30 dB in at least 90% of pairs.
- **Decision rule:** an estimator goes into `pts/leakage.py` only if, for every leak kind, it has at most 2 of 42 false alarms, detects at least 90% at -30 dB and reads within 3 dB at -30 dB (median); and if on real stems it agrees within 3 dB with the 60 s estimator where both detect. The -30 dB target is the limit A reached in leak-002, set here knowing that result; what is new is the two kinds of leak. If it passes, it is adopted with the measured limit and marked as validated on development data, and a held-out check on new stem sets follows.
- **Amendments before the first data run** (from a synthetic check only: impulsive synthetic drums, gated noise as the voice; no stem analysed):
  - the synthetic check showed that **A also reads a wiener leak too low** (-40.5 dB for a leak written at -30 dB; B -77.7 dB). One gain per band over the whole track cannot describe a leak that exists only where the target is loud: it measures the part that is coherent on average. So the real values of leak-002 (about -24 dB in GRAVITY) are likely underestimates;
  - **estimator C is added:** one complex gain per band and per quartile of the target's cell power (16 x 4 gains), the same shift null and chance-level subtraction. On the same synthetic signals: linear -30.0, independent -30.7, wiener -34.7, loud cells -30.6 dB for leaks written at -30 dB; chance level -44.6 dB (A: -50.6 dB). No further tuning was done;
  - the real-stem check of the decision rule is made concrete: target = the drum stem of each song, every other stem as witness, full tracks, all three estimators computed in this run, against the 60 s values of leak-001, median absolute difference over the pairs that both detect;
  - C uses a multithreaded FFT (scipy.fft) for speed only.
- **Interrupted run:** `20261126T171045Z-final-f360bae2cf0a` (code at f360bae) stopped when the computer restarted by accident on 2026-11-26. It wrote only progress lines, no results; nothing from it was inspected. Its folder is kept. The run is repeated unchanged (same code, same seed) on 2026-11-27 under a new run ID.

### 2026-11-22-live-001, addition on 2026-11-27 (before any tap)

- Lex recorded the sung trio on 2026-11-27 (Samson Meteor USB microphone, REAPER, 48 kHz, 24-bit, mono; about 94 s each): `lex_voice_free.wav` (voice alone, music from 8 s), `lex_voice_claps.wav` (voice with claps on the beat, claps from 4 s, singing from 8 s), `lex_claps_only.wav` (claps only, the song sung silently, claps from 7 s). Sources and SHA-256 are in `data/material/live/SOURCES.txt` and the excerpt key; the audio stays out of git.
- **Deviation from the plan:** Lex does not know the words and sang reading karaoke lyrics on screen. If the lyrics were highlighted in time, the karaoke set the tempo, and `voice_free` is singing at a given tempo rather than free singing. The two free-rhythm controls (violin improvisation, taksim) are unaffected.
- Three short test takes (7.4 s and 1.1 s, and a project copy without audio) were made while setting up REAPER and are not used.
- The excerpts were cut again with the same tool and seed (20 recordings now); no tap existed. The earlier 17-recording excerpts are kept outside git, next to the new ones.
- **Tool fix during tapping (2026-11-27, before scoring):** the tapping server accepted at most 4 passes per track. On one track the passes did not agree four times, so a fifth pass and the "No steady beat" answer could not be saved ("Could not save"). The limit is raised to 8 passes (server and page); no saved pass was changed. `score_live.py` now orders passes numerically (string order would put pass 10 before pass 2). Labelling rules are unchanged.
- **Labels (2026-11-27):** Lex tapped all 20 excerpts. 15 verified, 1 ambiguous (two levels), 3 no steady beat (a work song, bagpipes, the violin improvisation), 1 incomplete (`lex_voice_claps`: 8 passes, only one steady; its passes start with fast taps on the claps and skip beats). The track with the most passes (6) ended as "no steady beat": the singer stops and restarts. Lex recognised her own tracks, so blinding did not hold for those three.
- **Score, run once:** `20261127T102058Z-live-64a2df2cc33c` (code at 64a2df2).
  - **H1 fails:** the tapped beat is on the excerpt's ladder in **6 of 16** labelled tracks (target 80%); on the whole recording in 8 of 16;
  - **7 of the 16 excerpt ladders are empty** although the listener tapped a steady beat: Lex's claps only (1.25 s per beat, 48 BPM; the whole recording gives 47 BPM, on the ladder), two 1923 jazz records, the beach celebration recorded on the move, the krivo horo, Lex's free voice, and one more 1923 record;
  - where the ladder is not empty but misses, it skips the listener's level: the waltz tapped at 65 BPM against a ladder of 198.6 only (the whole recording adds 66.1); the jig at 112 BPM against 705.9 and 220.4; the tambura at 98.8 BPM against 387.1 and 189.1;
  - **H2 holds in part:** the violin improvisation and the room-only start of the festival are empty; the taksim soundcheck is not (54.2 BPM), and the listener tapped a steady 105 BPM in it (four passes, two agreeing);
  - **H3 / krivo horo: not testable.** The listener tapped an even pulse (0.77 s) and the excerpt's ladder is empty, so there is no level above the beat to judge. The whole recording's ladder (353.7, 185.3, 92.7, 30.9 BPM) does not hold the tapped 77.6 BPM.
- **Decision, by the rule fixed before the run:** H1 fails and H2 fails in part, so the failures go to a defect issue (#41) and `pts/ladder.py` is not changed on this material. The live set is development data from now on. On the scoreboard: the live-beat prediction is **false**, the empty-controls prediction **partly** true, the krivo horo prediction **not testable** (kept, out of the true and false counts).

### 2026-11-26-leak-003, outcome

- **Run:** `20261127T090128Z-final-2ede313c2142` (code at 2ede313, unchanged since f360bae; 11682 s), the repeat of the interrupted run.
- **H1 holds** for all three estimators: 0 of 42 detections without a leak.
- **H2 holds for B and fails for A:** at -30 dB B reads wiener leaks at -84.5 dB and loud-cell leaks at -86.9 dB (the cause found in leak-002 is confirmed); A reads them at -38.0 and -32.3 dB, so A is within 3 dB on loud-cell leaks but 8 dB low on wiener leaks.
- **H3 fails:** at -30 dB A detects wiener leaks in 14 of 42 and loud-cell leaks in 35 of 42 (target 38).
- **Estimator C** reads closest (wiener -33.6, loud cells -30.7 dB at -30 dB) and agrees best with the 60 s values on real stems (median 1.6 dB over 10 pairs; A 2.2 dB, B 21.8 dB), but its 64 gains raise the chance level: at -30 dB it detects only 24 of 42 linear and 8 of 42 wiener leaks; from -25 dB it detects 42 of 42 linear, independent and loud-cell leaks and 29 of 42 wiener leaks.
- **Decision, by the rule fixed before the run:** no estimator passes; nothing goes into `pts/`.
- **What this says about the real stems:** a leak of the kind a separator leaves (a soft mask of the target applied to the voice) is read 5 to 8 dB too low by A and about 4 dB too low by C. So the voice in the drum stems of GRAVITY and Pure voltage, measured at about -24 dB by A, is **at least** that strong and probably several dB stronger; the exact level is not measured.
- **Next (not run):** an estimator that is local in time and frequency (a gain per short block and band, pooled with a penalty), and a ground truth from a real separator's mask rather than an ideal one. Both are separate steps under issue #38.

### 2026-11-27-ladder-diag-001: why the ladder misses on live music (issue #41), diagnosis only

- **Written before the run.** This is a diagnosis on development data (the live set, already scored once), not a test: no hypothesis is accepted or rejected here and `pts/ladder.py` is not changed.
- **Reading of the code first:** the seed is searched between 0.25 and 2.0 s (240 to 30 BPM) and levels may reach 4.5 s (13 BPM). So the slowest tapped beats (claps at 48 BPM, the waltz at 65 BPM) are inside the range by construction; "too slow for the ladder" is not the explanation, and the question becomes which test rejects them.
- **Part A, synthetic:** click trains of 30 s at 20 to 300 BPM, plain, with timing jitter (2% and 5% of the beat), with a slow tempo drift (3% and 6% over the excerpt), and with an accent every 3rd beat. For each: is the beat on the ladder, and which test rejects it if not.
- **Part B, live:** for every labelled excerpt whose tapped beat is not on its ladder: the seed's candidates and evidence; the four confirmation tests (significance, repetitions, stability in both halves, return) applied at the tapped beat itself; the accent t for groupings by 2 and 3 from each level towards the tapped beat; the tempo drift measured from the taps (median interval in the first against the second half).
- **Use of the result:** a list of causes, each with the tracks it explains. A fix is then written down here with its own held-out check (new tapped recordings) before any change to `pts/ladder.py`.

### 2026-11-27-ladder-diag-001, outcome

- **Run:** `20261127T143255Z-diag-78689d347713` (code at 78689d3).
- **Synthetic:** plain clicks are on the ladder from 35 to 300 BPM (the seed range ends at 30 BPM, by design); a slow drift of 3% or 6% and an accent every 3rd beat change nothing. **Timing jitter of 5% of the beat breaks the slow tempi:** at 40, 48, 60, 65 and 70 BPM the beat's peak falls below 5 sigma, and at 60 to 70 BPM the ladder reports only half the tempo (30.2 to 35.2 BPM). Sharp clicks smeared by jitter flatten the autocorrelation peak.
- **Live, 10 labelled excerpts whose tapped beat is not on the ladder; the cause at the tapped beat:**
  - **Stability in both halves is the only failing test (5 tracks):** waltz (halves 3.35 and 7.24, need 3.54), 1923 jazz (4.50, 2.88), beach celebration recorded on the move (2.70, 3.96), Lex's claps (2.49, 17.55: the first half of the excerpt is not yet steady), tambura (5.32, 2.55). The whole-excerpt peak passes in each (5.7 to 13.8 sigma).
  - **A grouping without an accent is not added (3 tracks):** the jig's tapped beat passes all four tests (9.7 sigma, halves 6.1 and 6.1) but the accent t is 1.51 (need 2.0); the waltz's 1.73; the tambura's 0.87 (and its grouping would lie 4% from the tapped beat).
  - **The onset envelope does not carry the tapped beat (3 tracks):** a 1923 blues record (3.2 sigma), the krivo horo (2.1), Lex's free voice (-0.5). The voice has no percussive onsets.
  - **Taksim control:** the tapped beat is absent from the signal (0.4 sigma); the listener imposed a beat on free rhythm. The ladder's own 54.2 BPM there is a separate question (H2).
- **Two hypotheses from the planning discussion are not supported:** the lowest reportable tempo is not the cause (all tapped beats are inside the range and their peaks are found), and the ladder does not use a background estimated from the track, so a contaminated null cannot be the cause.
- **Candidate fixes, not yet planned or run:** (1) confirmation by the calibrated surrogate p of step calib-001 instead of the fixed sigma rules, which calib-001 found conservative; (2) an onset envelope smoothed in proportion to the candidate lag, against jitter; (3) groupings without an accent reported as a separate role, scored apart; (4) a non-percussive feature (harmonic change) for voice and soft onsets. Each needs its own plan here and a held-out check on new tapped recordings.

### 2026-11-27-ladder-002: calibrated confirmation for the ladder (issue #41)

- **State:** planned. Written before any run of the candidate below; no code for it exists yet.
- **Owner:** Claude. **Previous steps:** 2026-11-27-ladder-diag-001 (the diagnosis), 2026-11-26-calib-001 (surrogate p), 2026-11-13-ladder-001 (the frozen ladder).
- **Question:** the diagnosis found that the fixed sigma rules reject real beats: in 5 of the 10 live misses only the stability test (each half at 3.54 sigma) fails, and with 5% timing jitter the beat's peak falls under 5 sigma at 40 to 70 BPM. calib-001 showed that the sigma rule is more conservative than a 1% false-alarm rate. If each level is confirmed by its calibrated surrogate p instead, are more real beats kept without more false levels?
- **Scope:** only how a level is confirmed. The seed range, the division and grouping search, the accent test (Z_ACC = 2), DIV_SHARE and HIGH_FMIN stay as frozen. Groupings without an accent and a non-percussive feature for the voice are not part of this step (6 of the 10 misses are therefore out of its reach, so a large live gain is not expected).
- **Candidate (code in `experiments/2026-11-27_ladder_v2/`, `pts/ladder.py` untouched until the decision):**
  - **C1, calibrated confirmation:** a level passes if its surrogate p is at most alpha = 0.01 (K = 199, smallest p 1/200) and it fits at least 4 times into the track (the repetitions rule is kept). The statistic is S of calib-001: min(significance, return, sqrt(2) x weaker half). For the seed the full search in 0.25 to 2 s is inside the statistic, as in calib-001; for a division or grouping at lag l it is S at l, with the same search within 2% of l on each surrogate. Surrogates are the shuffled pieces of `pts.stats.shuffle_pieces`, of tau_lo/3 to tau_lo with tau_lo = min(0.25 s, l / 2), from a seed fixed per track;
  - **C2, smoothing against jitter (optional arm):** before S is computed, the envelope is smoothed by a Gaussian of standard deviation sm x l (sm in 0.01, 0.02, 0.03), on the track and on every surrogate alike;
  - the arms are v2a = C1, and v2b(sm) = C1 + C2.
- **Development (selection only):** new synthetic click trains (seeds 7000 to 7599: 30 to 240 BPM, jitter 0 to 6%, drift up to 6%, accents every 2nd or 3rd beat, noise floors), the ladder-001 dev grooves (seeds 0 to 199), the calib-001 development negatives, and the 16 labelled live excerpts (development data since live-001).
- **Selection rule, fixed now:** among v2a and v2b(0.01, 0.02, 0.03), keep those that on development have (a) coverage on the dev grooves of at least 0.95, (b) at most 2 of the 120 development negatives with a non-empty ladder, (c) no dev live track lost that v1 has. Among them take the highest coverage on the synthetic clicks with 5% jitter; a tie goes to v2a (fewer parts), then to the smaller sm. If no arm qualifies, the step ends here and the failure is recorded. The chosen arm and its constants are frozen and committed before any held-out run.
- **Held-out checks, one run each after the freeze:**
  - **R, regression on sets already seen once** (the final grooves 50000 to 50199, `holdout_b`, the 120 negatives of 2026-11-12, the 12 tapped tracks): S1 to S4 of ladder-001 must hold again (coverage at least 0.95 on both groove sets and 11 of 12 tapped tracks; median size at most 5; meter at least 70% and above the baseline; at least 95% of negatives empty);
  - **N, fresh negatives** (seeds 3000 to 3119 with the generators of 2026-11-12, six families in turn): non-empty ladders in at most 6 of 120 (5%), with the exact 95% interval;
  - **J, fresh jitter set** (seeds 8000 to 8299: 40 to 120 BPM, jitter 3 to 6%): beat on the ladder in at least 90%, v1 reported beside it;
  - **L, a new live set**, never heard by the tapper: 16 to 20 recordings chosen by Claude under the licence rules of `data/material_request.md` section 6 (kinds as in live-001, plus slow pieces at 40 to 70 BPM), cut and blinded with the live-001 tools and seed 20261128, tapped by Lex with the live-001 protocol. Claude chooses them, so for the first time the tapper did not choose the tracks.
- **Hypotheses:** H1 = R holds; H2 = N holds; H3 = J holds; H4 = on L, v2 puts the tapped beat on the excerpt's ladder on more tracks than v1 and loses none that v1 has. The live-001 target (80%) stays on the scoreboard as it is and is reported for v2 without being part of the decision.
- **Decision rule:** v2 replaces the confirmation in `pts/ladder.py` only if H1, H2, H3 and H4 all hold. If H1 or H2 fails, v2 is not adopted, whatever its gains. If only H3 or H4 fails, v2 stays an experiment, and the surrogate p is reported on each level as evidence (as calib-001 decided for the single period).
- **Limits known before the run:** surrogates keep repetition shorter than tau_lo, so short levels are tested against a slightly periodic null (conservative, calib-001 seed 58); one tapper; 16 to 20 live tracks can show only large effects; the cost is about 199 extra searches per tested level.
- **Amendment, 2026-11-27, before any code or run of v2:** the plan named "the calib-001 development negatives" for development and "the 120 negatives of 2026-11-12" for check R, but these are the same signals (seeds 0 to 59 and 1000 to 1059). Development therefore uses calib-001's fresh negatives instead (seeds 2000 to 2119, six families in turn; seen once in calib-001, development from now on), and R keeps seeds 0 to 59 and 1000 to 1059. Fresh negatives for N stay seeds 3000 to 3119. The selection metric "synthetic clicks with 5% jitter" is the subset of seeds 7000 to 7599 whose jitter is exactly 5%: jitter is drawn from 0, 1, ..., 6% in turn (seed mod 7).
- **Deviation, 2026-11-27:** the first development sweep (`20261127T145332Z-dev-aefc16f82893`) crashed after 450 of 936 signals: jitter pushed the last click of one dev click train past the end of the track, and the generator failed. No summary was produced and nothing was read from the partial run. The generator now skips a click that falls outside the track (no other signal changes; all 600 click trains were generated once to check), and the sweep is run again unchanged otherwise.
- **Development sweep:** `20261127T151356Z-dev-748d5c56ea51` (code at 748d5c5, 2140 s).

  | Arm | Dev grooves coverage | Median size | Meter (baseline 0.662) | Dev negatives non-empty | Live dev on ladder | Clicks on ladder (600) | Clicks, 5% jitter (85) |
  |---|---|---|---|---|---|---|---|
  | v1 | 0.980 | 2 | 0.925 | 0 | 6/16 | 502 | 56 |
  | v2a | 0.985 | 3 | 0.925 | 1 (white noise) | 7/16 | 502 | 60 |
  | v2b 0.01 | 0.985 | 3 | 0.925 | 1 (smooth swells) | 7/16 | 531 | 63 |
  | v2b 0.02 | 0.985 | 3 | 0.925 | 1 (smooth swells) | 7/16 | 560 | 74 |
  | v2b 0.03 | 0.985 | 3 | 0.925 | 0 | 6/16 | 570 | 78 |

  - every v2 arm adds the beach celebration (124 BPM, tapped 127.6); v2b 0.03 loses a 1923 record that v1 has (its ladder is empty), so it does not qualify;
  - the claps (48 BPM) stay empty in every arm: the claps are sparse, and the shuffled pieces of silence and single claps reach S up to 6.5 against the track's 3.5. A sparse pulse is a limit of this null, not of the sigma rule alone;
  - groupings without an accent (waltz, jig, tambura) and the onset-less tracks are unchanged in every arm, as expected from the scope.
- **Selection, by the rule:** v2a, v2b 0.01 and v2b 0.02 qualify; the most 5% jitter clicks on the ladder: **v2b with sm = 0.02**. Frozen as `FROZEN_SM = 0.02` in `ladder_v2.py` (K = 199, alpha = 0.01, seed 20261127), before any held-out run.
- **Held-out script:** `holdout.py` runs R, N and J once, v1 beside v2. Before the run it was tried only on development seeds (a dev groove, a dev negative, a dev click) and its tapped inputs were loaded without running a ladder. J's generator is the dev click generator with 40 to 120 BPM (log-uniform) and jitter 3 to 6% (uniform).
- **Held-out run, once:** `20261127T155142Z-final-f1fed4301ab7` (code at f1fed43, 1425 s), v1 beside v2.

  | Check | v1 | v2 |
  |---|---|---|
  | R: final grooves, coverage / median size / meter (baseline 0.629) | 0.965 / 3 / 0.888 | 0.965 / 3 / 0.888 |
  | R: second held-out set, coverage / median size / meter | 0.965 / 3 / 0.955 | 0.970 / 3 / 0.956 |
  | R: 12 tapped tracks on the ladder | 12 | 12 (the same ladders) |
  | R: negatives of 2026-11-12 empty | 120 of 120 | 118 of 120 (98.3%, 95% CI 94.1 to 99.8%) |
  | N: fresh negatives non-empty | 0 of 120 | 2 of 120 (1.7%, 95% CI 0.2 to 5.9%) |
  | J: fresh jitter set, beat on the ladder | 189 of 300 (63.0%) | 264 of 300 (88.0%, 95% CI 83.8 to 91.5%) |

  - **H1 holds, H2 holds, H3 fails** (88.0% against the target of 90%, 6 tracks short); H4 needs the new live set.
  - the four non-empty v2 ladders on negatives are random clicks (2) and pink noise (2), one level each except one; v1 had none. This is close to the 1% per test that a calibrated alpha allows, where the sigma rule was more conservative (as calib-001 found).
- **Decision, by the rule fixed before the run:** H3 fails, so **v2 is not adopted**: `pts/ladder.py` keeps the v1 confirmation, and v2 stays an experiment. By the same rule, the surrogate p is to be reported on each level as evidence (a separate, small step, not done yet).
- **What this shows:** the calibrated confirmation with lag-proportional smoothing recovers jittered beats much better (63% to 88% at 40 to 120 BPM with 3 to 6% jitter) at the cost of about 1.7% false ladders on noise, and it leaves the studio and groove results unchanged. It does not reach the target set before the run, and on the live dev set it adds one track of 16. The live misses are dominated by causes outside this step: groupings without an accent, sparse pulses, and voice or soft onsets.
- **The new live set (check L) is still worth tapping:** it is the held-out material for the next candidate, not for v2.

### 2026-11-27-ladder-003: the surrogate p on every level, as evidence (issue #41)

- **State:** planned; written before the code. This carries out the decision of ladder-002 ("the surrogate p is reported on each level as evidence").
- **What:** `pts.ladder.ladder(x, sr, level_p=True)` adds to every level its surrogate p (K = 199, the shuffled pieces of calib-001): for the seed, the full search in 0.25 to 2 s inside the statistic, as `surrogate_p` does; for a division or a grouping, the statistic S at that level's lag, against the same shuffles, in the envelope where the level was confirmed. Off by default (it costs 199 searches per level).
- **What it must not do:** change which levels are on the ladder. The decision stays the frozen sigma rule. A test checks that the ladder is the same with and without the flag, and that the p is in (0, 1].
- **No data run:** this is reporting, not a hypothesis; it is checked by the unit tests only.
- **Done:** `pts.periodicity.surrogate_p_at` (S at a fixed lag against the shuffles) and `ladder(..., level_p=True)`. The new test `test_level_p_is_evidence_only` checks that the levels are identical with and without the flag, that every p is in (0, 1], and that a clear 3/4 click seed sits at the floor 1/(K + 1); all 131 tests pass. On two live dev excerpts every level sits at the floor 1/200 (jig: 705.9 and 220.4 BPM; brass band: 250.6, 120.9, 60.5 and 20.2 BPM): levels that pass the sigma rule are far beyond the calibrated 1%, as calib-001 found for single periods.
- **Check L material, 2026-11-27 (before any tap or ladder run on it):** 18 recordings chosen by Claude, listed with sources and licences in `data/material/live2/SOURCES.txt` (audio outside git): 8 Freesound field recordings (drum circles in Montreal, Tokyo and New York, a batucada, a hostel music session in Albania, a village dance band on Crete, a distant navy band, the slow funeral procession of Queen Elizabeth II), 2 unmetred controls (a sung and a violin Carnatic alap), and 8 Great 78 Project transfers of 1910 to 1925 (a reel, a jig, a waltz, a polka, a Sousa march, a rag, a tango, Beethoven's funeral march). Lex has not heard them and gave permission to download in chat.
  - **Deviation from the plan:** the plan asked for recordings "under the rules of section 6", which ask for at least 60 s and originals. Freesound originals need a login, so the Freesound files are the site's public high-quality MP3 previews (128 to 160 kbps); the 78s are FLAC. All are at least 66 s long.
  - Excerpts cut with the live-001 tool, unchanged, seed 20261128 (`make_excerpts_live2.py`), into the tapping folder; the key with the recording names is not served by the page. No ladder (v1 or v2) has been run on any of them.

### 2026-11-28-leak-004: how much voice is left in the instrumental sum? (issue #38)

- **State:** planned. Written before any run on this question; no mix or stem sum has been computed.
- **Owner:** Claude; idea by Lex Gerek. **Previous step:** 2026-11-26-leak-003 (no estimator passed; separator-like leaks are read 4 to 8 dB too low by A and C).
- **Question (Lex's idea):** take a song with its exported stems and sum every stem except the lead vocal. How much of the voice is left in that instrumental sum, and how does it sound? Vocal first, other sources later.
- **The reference point, discussed with Lex on 2026-11-28.** Two references were proposed: (a) the Suno songs themselves, with the lead-vocal stem as a witness and the mix as a check of additivity; (b) a true ground truth, a mix in which the clean voice is known (Lex's own recording over a known instrumental), split by a real separator. Lex chose **(a) only for this step**; (b) becomes the next step, split by both Suno and the PHARMAKON splitter. Consequence, stated now: without (b) there is no true value of the residue. What this step measures is the part of the residue that is coherent with the lead-vocal stem, which by leak-003 is a **lower bound**.
- **Part 1, additivity (are the stems a decomposition of the mix?).** For every song with an unprocessed Suno mix of the same length: stereo, R = mix - sum of all stems. Reported: energy of R relative to the mix, broadband and in the 16 log bands (100 Hz to 12 kHz); the same after the best integer lag within +-4800 samples (from the cross-correlation of the mono signals) and after the best single gain (least squares). Mixes, fixed now by name and length (Lex confirmed on 2026-11-28 that the mixes next to the stems are Suno originals):
  - Metro: `Metro/Metro.wav` (131.64 s, stems 131.64 s);
  - EVERYTHINGS ALRIGHT: `EVERYTHINGS ALRIGHT/EVERYTHING'S ALRIGHT.wav` (238.4 s, stems in `Stems_2` 238.4 s);
  - Pocket Blues: `Pocket Blues_V_Vocal.wav` and `Pocket Blues_V_Vocal Denny.wav` (both 479.4 s, as the stems; which one the stems belong to is not known, both are reported);
  - Boo-da Boo-da Boo-da Boom: `!!! Acid- Boo-da Boo-da Boo-da Boom.wav` (208.6 s, stems 208.4 s; the 319 s `_V0000` file is a different length and is excluded);
  - Pure voltage: `Pure voltage/Pure voltage.wav` (146.96 s, as the stems);
  - **processed controls** (expected to fail): `Pure voltage - STUDIO_REMASTER.wav` and GRAVITY's album master `Big techno/ALBUM_BANDCAMP_MASTER/01 - Gravity Has An Address.wav` (length checked in the run, compared over the common length);
  - no mix: Data Corruption (only an mp3 of another length).
- **Part 2, the voice in the instrumental sum.** For all 7 stem sets of leak-001 (full common length, mono): target I1 = sum of all stems except Lead Vocals, target I2 = I1 minus Backing Vocals; witness = Lead Vocals. Estimators A (leak-002) and C (leak-003) imported unchanged: STFT 2048/512, 16 log bands 100 Hz to 12 kHz, K = 199 circular shifts (2 s to length - 2 s), detection at p <= 0.01, chance level subtracted; new seed 20261128 + 1 = 20261129. Also, as context, the same estimators with each single non-vocal stem as the target (as in leak-002 H4), and the per-band explained share of A for I1.
- **Part 3, listening files** (outside git, in the run folder, ignored by `.gitignore`): per song, the instrumental sum I1, the part of it that A attributes to the voice (per-band gain times the lead-vocal stem, returned to audio), and, where a mix exists, R. For Lex to listen to if she wishes; no listening test is part of any decision.
- **Hypotheses:**
  - H1 (additivity): for every unprocessed mix, R is at most -30 dB of the mix (gain 1, after the best lag); the two processed controls fail it. If an unprocessed mix fails, its stems are not a decomposition of that file and part 2 for that song is read with this caveat;
  - H2 (residue exists): A detects the lead voice in I1 of GRAVITY and Pure voltage (where it found voice in the drum stem at about -24 dB of the drums);
  - H3 (exploration, no target): the level of the residue in I1 against the levels in the single stems, i.e. whether the leaks of the stems add up or cancel in the sum; and I2 against I1, i.e. how much of what A sees is the backing vocals.
- **Decision rule:** this is a measurement step; nothing goes into `pts/`. If H1 holds, the next step (the true ground truth (b)) can use "the stems sum to the mix" as part of its design. The values of part 2 are reported as lower bounds (coherent part, read 4 to 8 dB low on separator-like leaks), never as the true residue.
- **Known limits:** Suno only, and the mixes come from the same system as the stems; mono estimators; the residue that is not coherent with the lead-vocal stem (a voice the vocal stem itself lost, or a different version of it) is invisible here; the Backing Vocals stem shares audio with Lead Vocals (leak-001 H4), so I2 removes some leaked lead voice too.
- **Addition on 2026-11-28, during the run (prior work found by the cross-project registry):** part 1 repeats a check that PHARMAKON had already made (its dev note 37, 2026-11-22): on Metro, EVERYTHING'S ALRIGHT, Pocket Blues and Acid Boo-da the Suno stem sum correlates with the mix at 0.906 to 0.961, with a residual of -6.8 to -9.1 dB. H1 (residual at most -30 dB) was written without knowing this and is kept as written. When this addition was written, the run had printed its first two progress lines (Acid Boo-da -6.8 dB, EVERYTHING'S ALRIGHT -8.2 dB), which agree with note 37. What part 1 adds is the per-band residual, the lag and the fitted gain. Also found: the Data Corruption stems used here and in leak-001 to leak-003 had been reserved by PHARMAKON's voice research as an unseen test song on 2026-11-24; for PHARMAKON's separator they stay unseen, but as stems they are no longer blind. Lex decides whether they stay in that test set.

### 2026-11-28-leak-004, outcome

- **Run:** `20261128T065059Z-final-ff9931b9961b` (code at ff9931b; 1651 s), one run. Listening files (921 MB, not in git) are in the run's `listen/` folder.
- **H1 fails, and the controls do not discriminate.** Mix minus the sum of all stems, best lag (0 or 1 sample), gain 1: Acid Boo-da -6.8 dB, EVERYTHING'S ALRIGHT -8.2, Metro -9.1, Pocket Blues (`_V_Vocal`) -7.6, Pure voltage -4.8 dB of the mix; a fitted gain lowers it by at most 2 dB (gains 0.71 to 1.30). The processed controls read the same (GRAVITY album master -8.2 dB, Pure voltage remaster -4.3 dB). `Pocket Blues_V_Vocal Denny` is a different take (fitted gain 0.0009; lag -4666). This agrees with PHARMAKON note 37 (-6.8 to -9.1 dB). Suno's stems are not a sample-level decomposition of the delivered mix: the mix is processed after the stems are summed, or rendered separately. The check "mix minus stems" therefore cannot tell a processed file from an original either.
- **H2 holds.** The lead voice witnessed by the Lead Vocals stem in the instrumental sum I1 (estimator A / C, dB of I1's band energy, all p = 0.005 unless noted): Pure voltage -15.9 / -15.1, GRAVITY -17.0 / -15.3, EVERYTHING'S ALRIGHT -19.6 / -17.4, Metro -28.3 / -28.9 (C p = 0.03), Pocket Blues -37.4 / -34.2, Acid Boo-da not detected by A (p = 0.06) / -35.2 by C (p = 0.010), Data Corruption not detected (p >= 0.5). By leak-003 these are lower bounds.
- **H3 (exploration):**
  - **the backing-vocals stem carries much of it:** without it (I2) the residue falls to -27.1 dB in EVERYTHING'S ALRIGHT (from -19.6), -22.4 in Pure voltage (from -15.9), and below detection in Metro; in GRAVITY only to -18.6, because there the voice is in every stem (Bass -17.9, Other -20.9, Synth -22.4, Drums -23.9, Keyboard -25.6 dB of each stem);
  - **the leaks add up in phase:** the residue in I1 is 3 to 5 dB above the sum of the detected per-stem residue energies in GRAVITY (-17.0 against -21.8, A), Pure voltage (-15.9 against -20.0) and EVERYTHING'S ALRIGHT (-19.6 against -22.6), and equal to it in Metro and Pocket Blues. The voice left in different stems is the same voice in the same phase, so summing the stems reinforces it rather than cancelling it;
  - per band, the residue in Pure voltage peaks at 0.4 to 1.1 kHz (-8.9 to -12.6 dB of I1 in those bands), in EVERYTHING'S ALRIGHT at 0.6 to 1.5 kHz (-12.6 to -15.4 dB): the voice's own core band.
- **Decision, by the rule fixed before the run:** a measurement step; nothing goes into `pts/`. The "true ground truth" step (b) cannot rely on Suno's mix being the sum of Suno's stems; it must build its own mix from a known voice and a known instrumental (as planned), so that the sum is exact by construction.
- **What it means for Lex's question:** in Suno songs, the sum of all stems except the lead vocal still holds the lead voice at -15 to -20 dB of the instrumental in three of seven songs (GRAVITY, Pure voltage, EVERYTHING'S ALRIGHT), at least; removing the backing vocals too lowers it by 2 to 8 dB. "All stems minus the vocal stem" is therefore not a clean instrumental, and Suno's stems are not a ground truth for a voice remover at that level.

### 2026-11-29-live2-taps: the labels of check L are in (issue #41)

- **State:** labels done; **no ladder (v1 or v2) has been run on check L**, and none will be until the next ladder candidate is frozen (step ladder-002: L is held out for that candidate).
- Lex tapped all 18 excerpts blind (she had not heard the recordings, which Claude chose), on 2026-11-29 (37 saved passes, 08:45 to 13:33 UTC), with the live-001 protocol (spread bound 0.15, uneven cycles accepted).
- Labels by the protocol: **13 verified, 5 none** ("No steady beat"), 0 ambiguous, 0 uneven, 0 incomplete. The five without a steady beat are both unmetred controls (the sung and the violin Carnatic alap), and three that were expected to have a beat: the hostel music session in Albania, Beethoven's funeral march (1910s 78), and the Turkish oompah band.
- The tapped beats range from 51.3 to 143.1 BPM; 7 of the 13 are slow, under 65 BPM, as the plan wanted.
- The raw taps stay outside git (`D:/PTS_data/tapping_live2/taps.json`, SHA-256 `a70aee2bbdb88451a0bbcdf91ce99f90844c991394a622bb49b1d03b4a2a5aae`), so that any later change to the labels can be seen.

### 2026-11-30-ladder-004: ladder v3, extensions for groupings without accent, slow and sparse pulses, and soft onsets (issue #41)

- **State:** planned. Written on 2026-11-30 before any code of the candidate exists and before any run on check L. No ladder (v1, v2 or this candidate) has been run on check L.
- **Owner:** Claude. **Previous steps:** 2026-11-27-ladder-diag-001 (the causes), 2026-11-27-ladder-002 (v2, not adopted), 2026-11-27-ladder-003 (surrogate p as evidence), 2026-11-29-live2-taps (the labels of check L).
- **Prior work checked in the cross-project registry (2026-11-30):** overlap O6 (tempo, beat level and grid in PHARMAKON notes 5, 25, 27, 31, 33, 34). PHARMAKON's downbeat rule (note 27: the beat where spectral change and low-end onsets concentrate; note 34: the backbeat on the snare) is a shipped heuristic for studio 4/4; it is not a test with a false-alarm rate and was never run on live or 3/4 material. The grouping-by-pattern test below rests on the same idea (the bar is where the sound changes, not only where it is loud), made into a permutation test. Nothing here repeats a PHARMAKON experiment. Check L is "unseen" in the registry and is touched only by the one run below.
- **Question:** the diagnosis found four causes for the 10 live misses of v1: (1) groupings without a loudness accent (waltz, jig, tambura); (2) the stability test (each half at 5/sqrt(2) = 3.54 sigma) rejecting slow or jittered beats whose whole-excerpt peak passes (waltz, a 1923 record, the beach celebration, the claps, the tambura); (3) sparse pulses (the claps at 48 BPM); (4) no percussive onset at the tapped beat (Lex's voice, a 1923 blues, the krivo horo). Can extensions aimed at these causes put more tapped beats on the ladder of new live recordings without breaking the frozen ladder's synthetic and studio results or adding false ladders?
- **Design principle, fixed now: v1 first.** v3 runs v1 unchanged and only adds levels. Every level v1 reports is kept, with its tau, step and role; each added level carries the name of the extension that added it. So v3 cannot lose a level that v1 has; a unit test checks this. Each upward or downward step tries v1's rule first; an extension is consulted only where v1's rule adds nothing at that step, and the search then continues from the new level (v1's rule first again).
- **Extensions** (code in `experiments/2026-11-30_ladder_v3/`; `pts/ladder.py` untouched until the decision). Each has a small grid; its setting is chosen on development data only:
  - **G, grouping by pattern (cause 1).** For a level l and k in {2, 3} with kl <= 4.5 s: the events of l on its grid (phase as in `strengths`); per event, a vector of the mean log power in 16 log bands (50 Hz to 8 kHz) over the first half of the interval after the event, each band standardised over the events. Statistic: a pseudo-F, the between-class over the within-class sum of squares summed over bands, with classes = event index mod k (at least 6 whole cycles, otherwise no test). Null: K_G = 199 random permutations of the event order (seed fixed per track); p_G = (1 + #null >= F) / 200. A grouping joins if p_G <= ALPHA_G and kl passes `confirm_period` (or the H rule, if H is selected). If both k pass, the smaller p_G wins, then the larger (F - null mean) / null sd. Grid: ALPHA_G in {0.005, 0.01}.
  - **H, a stability rule for slow and jittered beats (cause 2).** Where v1's `confirm_period` rejects a candidate (the seed, a division, a grouping), it is tested again on the envelope smoothed by a Gaussian of sd = SM x lag, with the halves threshold Z_HALF instead of 3.54; significance (5 sigma), return (5 sigma) and repetitions (4) stay as frozen. The seed's tau is v1's candidate; H does not change which lag is tested. Grid: (SM, Z_HALF) in {0, 0.02} x {3.0, 2.5}.
  - **S, a sparse-pulse path (cause 3), only where the ladder is still empty.** Events are the local maxima of the onset envelope at least 0.1 s apart and above median + 8 x MAD of the envelope. The event train (unit impulses, smoothed by a Gaussian of 10 ms) replaces the envelope; the seed search (0.25 to 2 s) and the confirmation (v1's rule, or H if selected) run on it. At least 12 events are required. Grid: on or off.
  - **V, soft-onset envelopes for the seed (cause 4), only where the ladder is still empty.** Two further envelopes, tried in this order, the first confirmed seed wins: (a) a fine spectral flux: STFT 2048 samples, hop 5 ms, magnitude compressed as log(1 + 100 |X| / max |X|), the rise over the previous frame after a maximum filter of 3 bins across frequency on that previous frame (so that vibrato does not count as a new note), summed over 80 Hz to 5 kHz; (b) `harmonic_change` of `pts.periodicity`. Divisions and groupings then continue in that envelope (groupings by accent and, if selected, by G). Grid: on or off.
- **Development data (all already inspected; selection only):** the dev click trains (seeds 7000 to 7599) and ladder-002's held-out jitter set J (seeds 8000 to 8299, used once, development from now on); the ladder-001 dev grooves (seeds 0 to 199); calib-001's fresh negatives (seeds 2000 to 2119; development since ladder-002); the 16 labelled live-001 excerpts (`D:/PTS_data/tapping_live`, development since live-001); and three new synthetic generators, all development: (i) **bars without accent** (seeds 7600 to 7799: 2, 3 or 4 beats a bar, equal loudness, the first beat a low note and the others a mid chord, 50 to 160 BPM, jitter 0 to 4%, a noise floor); (ii) **sparse claps** (seeds 7800 to 7899: one clap per beat, 40 to 80 BPM, jitter 1 to 4%, a room-noise floor, nothing else); (iii) **sung tones** (seeds 7900 to 7999: harmonic tones with 60 to 120 ms attacks, legato, vibrato 5 to 6 Hz, a new pitch on each beat, 45 to 120 BPM, jitter 0 to 4%). Changes made during development are added to this entry as dated amendments before any held-out run.
- **Constraints any arm must meet on development:** dev grooves coverage >= 0.95, median size <= 5, meter >= 0.70 and above the baseline; at most 2 of the 120 dev negatives non-empty; no dev live track lost against v1 (guaranteed by construction, checked anyway).
- **Selection rule, fixed now:** each extension is tried alone on top of v1 at each of its grid settings. A setting qualifies if v1 + it meets the constraints and adds at least 1 dev live track or at least 3 synthetic dev signals (clicks, J, the three new generators) with the beat on the ladder. Per extension, the qualifying setting with the most dev live tracks added wins, then the most synthetic dev signals, then the more conservative setting (smaller ALPHA_G; higher Z_HALF, then smaller SM). The candidate v3 is v1 plus every extension that has a winning setting. If v3 as a whole fails a constraint, the extension with the smallest dev live gain is dropped (ties: the last in the order G, H, S, V) until it meets them. The chosen settings are frozen and committed before any held-out run.
- **Held-out checks, one run after the freeze, v1 beside v3:**
  - **R, regression** (sets seen before): the final grooves (50000 to 50199), `holdout_b`, the negatives of 2026-11-12 (seeds 0 to 59, 1000 to 1059), the 12 tapped tracks of 2026-11-13. S1 to S4 of ladder-001 must hold for v3;
  - **N, fresh negatives:** seeds 4000 to 4119 with the six families of 2026-11-12 in turn (never generated before); v3 non-empty on at most 6 of 120 (5%), with the exact 95% interval;
  - **F, fresh free-rhythm negatives** (new, because V and S look where v1 did not): seeds 4200 to 4319, half sung-tone and half clap sequences from the new generators with event times drawn at random (exponential intervals, the same mean rate as the positives); v3 non-empty on at most 6 of 120;
  - **L, check L** (18 excerpts in `D:/PTS_data/tapping_live2`; labels by `label()` of `experiments/2026-11-22_live_ladder/score_live.py`): the SHA-256 of `taps.json` is verified first against `a70aee2b…5aae`; a mismatch stops the run. v1 and v3 run once on each excerpt.
- **Hypotheses:**
  - H1: R holds for v3;
  - H2: N holds for v3;
  - H3: F holds for v3;
  - H4: on the 13 verified tracks of L, v3 puts the tapped beat on the ladder (within 3%) on at least 2 more tracks than v1, and loses none that v1 has. One more track could be chance; two is the smallest gain this set can show;
  - H5: v3's ladder is empty on both unmetred controls of L (the sung and the violin Carnatic alap);
  - reported without a target: the counts of v1 and v3 against the live-001 target (80% of verified tracks); for each added level, the extension that added it; the ladders on the three other "none" tracks (a hostel session, a funeral march, an oompah band), where the listener found no steady beat but a periodicity may exist, so a non-empty ladder there is not counted as a false alarm.
- **Decision rule:** v3's extensions go into `pts/ladder.py` only if H1 to H5 all hold. If H1, H2 or H3 fails, v3 is not adopted, whatever its live gain. If only H4 or H5 fails, v3 stays an experiment and the result is recorded; L then becomes development data, and the next candidate needs a new blind live set.
- **Limits known before the run:** one tapper; 13 verified tracks can show only large effects; the dev live set is small and the selection uses it, so the dev gain is optimistic by construction; the permutation null of G treats events as exchangeable, which a slow change of timbre does not violate (the classes interleave) but a pattern at another period could.
- **Amendments during development, 2026-11-30 (development data only; nothing has run on R, N, F or L):**
  - with all extensions off, v3 gives exactly v1's ladder on 12 dev grooves and 6 dev live excerpts (checked before the sweep; a unit test follows at the freeze);
  - **G, tracked events.** On a fixed grid the pattern test saw nothing on the dev waltz (track_01, k = 3: p = 0.73): over 99 events a tempo error of half a percent moves the grid by half a beat and mixes the classes. Each event is now looked for at the envelope maximum within ±15% of a lag after the previous one (`TRACK_TOL`); the waltz then gives p = 0.035 for k = 3. Three event features were tried on six dev live excerpts (mean log band level over the first half of the interval, as planned; the band rise at the event; its logarithm): none reaches p <= 0.01 at the jig's or the tambura's grouping, so the planned feature is kept. G is therefore not expected to add much; the sweep decides;
  - **the new generators are easier than the live cases.** A smoke run of 16 bars without accent, 12 sparse clap tracks and 12 sung-tone tracks gave v1 14, 9 and 12 on the ladder: v1's three-band accent test already tells a low note from a chord, and the onset envelope already sees harmonic tones with 60 to 120 ms attacks. They are kept unchanged, as regression checks; making them harder until v1 fails would be fitting the data to the candidate;
  - for the bars generator the target is the bar (the level G is meant to add), as its docstring says; the beat is recorded beside it;
  - the second stage of the selection rule (v3 as a whole against the constraints) is a second run, `dev_sweep.py combo`.
- **Selection and freeze, 2026-11-30 (development data only; nothing has run on R, N, F or L):**
  - first stage, run `20261130T071357Z-dev-004177796f40` (code `0041777`, 1636 dev signals, 9 arms, 82 min). v1: dev grooves 0.980 / 2 / 0.925 (baseline 0.662), 0 of 120 dev negatives non-empty, 6 of 16 dev live tracks on, clicks 502/600, J 189/300, bars 186/200, claps 90/100, tones 96/100. Each extension alone met every constraint. **G does not qualify** (both settings: no live track, +1 synthetic signal, the jig's bar at 54.8 BPM on track_04, which v1 already had on the beat). **H** qualifies at all four settings, each adding track_05 (beach celebration, 124 BPM); the winner is (SM, Z_HALF) = (0.02, 2.5) with +143 synthetic signals (clicks +56, J +76). **S** qualifies with +48 synthetic, no live track, one dev negative non-empty (seed 2068, smooth swells). **V** qualifies with track_05 (124.4 BPM from the fine flux) and +112 synthetic; it also puts a wrong level on track_12 (78.3 BPM against a tapped 53.3), which counts as no gain;
  - second stage, run `20261130T083638Z-combo-699b32ff8716`: v1 + H (0.02, 2.5) + S + V **fails** the negatives constraint (3 of 120 non-empty: seed 2008 smooth swells, 230.1 BPM, from V's `harmonic_change` seed confirmed by H; seed 2068, from S; seed 2071 pink noise, 237.4 BPM, from V-harm + H). It adds track_05 and track_10 (Lex's claps, 47.0 BPM from the fine flux confirmed by H, a gain neither extension had alone);
  - by the rule the extension with the smallest dev live gain alone is dropped: **S** (0; H and V 1 each). Note for the record: two of the three false ladders come from V with H, not from S; the rule is applied as fixed;
  - run `20261130T085420Z-combo2-699b32ff8716`: v1 + H (0.02, 2.5) + V meets the constraints: dev grooves 0.980 / 2 / 0.925, dev negatives 2 of 120 (1.7%, 95% CI 0.2 to 5.9%; seeds 2008 and 2071, both V-harm + H), dev live 8 of 16 (track_05, track_10 added, none lost), clicks 569/600, J 273/300, bars 187/200, claps 98/100, tones 99/100 (+163 synthetic);
  - **frozen:** `FROZEN = {"g": None, "h": (0.02, 2.5), "s": False, "v": True}` in `ladder_v3.py`. Both unit tests pass with the frozen setting (all off equals v1; v1's levels kept, added levels marked). The dev live gain (+2 of 16) is optimistic by construction, because the selection used those tracks. Risk to watch on N and F: both dev false ladders come from the harmonic-change seed confirmed by H, at 230 to 240 BPM.
- **Interrupted held-out run, 2026-11-30:** run `20261130T091453Z-final-1dc935c394a9` (holdout.py, frozen code `1dc935c`) stopped at 550 of 772 signals when the computer restarted after a system error. It wrote only `console.txt` (progress lines); no results file was written and no outcome was scored or seen. The folder is kept as it is. The same frozen code is run again from the start under a new run ID; this is not a second look at any result.
- **Outcome, 2026-11-30.** Held-out run `20261130T092935Z-final-e4e0ebeb5b44` (frozen code, 772 signals, 922 s), v1 beside v3:
  - **R holds (H1):** final grooves coverage 0.965, median size 3, meter 0.888 (baseline 0.629, n 89), the same as v1; holdout_b 0.965 / 3 / 0.955 (baseline 0.731, n 67), the same as v1; tapped tracks 12 of 12 (median size 3), the same ladders as v1; R negatives empty 118 of 120 (98.3%, 95% CI 94.1 to 99.8%; v1 120 of 120): pink noise seeds 13 and 37, 228 and 240 BPM;
  - **N holds (H2):** 2 of 120 non-empty (1.7%, 95% CI 0.2 to 5.9%; v1 0): smooth swells seeds 4066 and 4096, 231 and 232 BPM;
  - **F fails (H3):** **40 of 120 non-empty (33.3%, 95% CI 25.0 to 42.5%; limit 6; v1 1 of 120).** 39 of the 40 are clap sequences with random timing (39 of the 60 clap seeds), almost all with one level between 185 and 235 BPM (one at 39.3 BPM); the 40th, a sung-tone seed (4310), is v1's own ladder (308.4, 149.2 BPM), which v3 keeps;
  - **decision: v3 is not adopted** (the rule: if H1, H2 or H3 fails, v3 is not adopted whatever its live gain). `pts/ladder.py` stays v1.
  - **Check L was not run (deviation from the plan, decided after the H3 failure).** The decision is already fixed by H3; a run on L could not change it and would make L development data, the only blind live set. It stays held out for the next candidate, as after check L's labelling (step of `67386b9`). H4 and H5 are not scored.
  - **Diagnosis after the decision** (`diag_F_after_decision.py`, six F seeds, which are development data from now on): H alone gives no ladder on any of them; on five clap seeds the false level comes from V: four from the `harmonic_change` seed (alone or confirmed by H; 191 to 235 BPM), one from the fine flux (39.3 BPM). The same band (228 to 240 BPM) is behind every false ladder on the dev, R and N negatives. The harmonic-change envelope seems to carry a periodicity of about 0.26 to 0.31 s of its own on broadband events. This was visible on development (both dev false ladders were V-harm + H at 230 and 237 BPM), but the dev negatives had no event trains, so the constraint did not catch it; the new free-rhythm family did. Lesson: a seed envelope added to the ladder needs negatives with irregular events in development, not only in the held-out check.
  - **Next decision:** a next candidate (issue #41) could keep H (no false ladder of its own on any set; dev gain track_05 and +143 synthetic signals) and drop or rebuild V's harmonic-change path, with free-rhythm event trains (new seeds) added to the development negatives. It would need a new pre-registration; L stays blind for it.

### 2026-12-12-level-001: which rung of the ladder is "the beat"? A reference level on the metrical ladder (issue #41; draft)

- **State:** **draft pre-registration**, written on 2026-12-12 before any code of the candidates exists. Nothing has been run for it. It waits for review by the second assistant and the owner's agreement; no counted run and no run on real audio happens before both.
- **Owner:** Claude (research lead). **Issue:** filed under #41 for now; a dedicated issue ("reference level on the ladder") is proposed to the owner and will be named here once it exists.
- **Previous steps:** 2026-11-12-pulse-001..003 and bands-001 (choosing the level from the signal), 2026-11-13-tapping-001 (the listener's level), 2026-11-13-ladder-001 (report all levels), 2026-11-22-live-001 and ladder-diag-001 (live coverage), 2026-11-27-ladder-002, 2026-11-30-ladder-004 (coverage candidates, not adopted).
- **Prior work checked in the cross-project registry (2026-12-12):** overlap O6. PHARMAKON note 25 decides the tempo octave with a signal rule (climb from the slowest level until the off-beats stop carrying kick, body or snare hits, ratio < 0.6) and shows the other octave as an alternative; acc1 86% on 22 synthetic tracks and 75% on 32 held-out synthetic tempos. It was never scored against tapped beats. No project has scored a level-choice rule against human taps except tapping-001 here. Nothing below repeats an experiment; testing note 25's idea against taps is one of the new parts.

#### What is known and closed

- Every miss of every single-period rule on tapped music is a metrical relative of the tapped beat (x2, x3, 1/2); none is unrelated (tapping-001). The difficulty is the choice of level, not finding the grid.
- Rules that refine towards faster levels (pulse v1, v2) win on synthetic sets whose "beat" is a generator convention, and lose on tapped labels (old 9, v1 7, v2 7 of 12). Synthetic labels cannot decide the level.
- Band envelopes add nothing about the level once hat conventions are removed (bands-001, within its scope).
- The ladder (ladder-001) answers by not choosing: it reports every confirmed level, and the tapped beat was on it on 12 of 12 studio tracks. On live excerpts it was on it only 6 of 16 times (live-001); the coverage line (ladder-002, ladder-004) is still open under #41.
- The one listener tapped slow levels: half time at 174 BPM, the bar of a 3/4 waltz, the dotted beat of 6/8, and on the blind set L 7 of 13 beats under 65 BPM.

#### What is open, and what this step adds

- **Open:** the table names one "beat" per element card and in the scoreboard, but no rule for which rung is the beat has been validated against a listener. The old rule's single period (`envelope_periodicity`) is used by default.
- **New here:** (1) rules that choose a rung of the confirmed ladder from a perceptual prior on the period, rather than from the signal alone; (2) an ambiguity flag that names the second rung when two are close, so that a half/double choice is reported as such instead of being hidden; (3) an objective stability check of the choice that needs no listener; (4) PHARMAKON note 25's off-beat rule scored against taps for the first time.
- **Not new, not repeated:** more listeners. The 2026-11-13 decision asked for them; under the owner's rule there are no new listening tests, so this step uses only taps that already exist, and its limits say so.

#### Question and hypothesis

- **Question:** given the confirmed ladder, can a fixed rule choose the rung that the listener tapped more often than the old rule's single period, and say honestly when two rungs are equally good?
- **Hypothesis (direction fixed now):** a period prior (a resonance near 0.5 to 0.7 s, as reported in the tapping literature, e.g. Parncutt 1994, van Noorden and Moelants 1999; the second assistant is asked to check these references) combined with the ladder chooses the tapped rung on more covered development tracks than the old rule. Expected risk, also fixed now: this listener taps slower than the literature's resonance, so the a-priori prior may pick the rung below the tapped one on about a third of the tracks.

#### Data and split status (before this step)

| Set | Size | Status | Use here |
|---|---|---|---|
| D1: tapped studio tracks, 2026-11-13 | 12 verified (1 incomplete excluded) | development (seen in tapping-001, ladder-001, R checks) | accuracy, stage A |
| D2: live set 1, 2026-11-27 | 15 verified + 1 ambiguous; 3 none | development (live-001, diag, ladder-002, ladder-004) | accuracy, stage A; the ambiguous track is scored against both levels and reported apart |
| D3: recordings of D1 and D2 long enough for two non-overlapping 30 s excerpts | about 20 (counted and listed before scoring) | development | stability, stage A |
| D4: new synthetic tempo sweeps (seeds 9000 to 9399, never generated) | 400 | fresh, but synthetic truth is not perceptual | stability only, stage A |
| L: live set 2, tapped 2026-11-29 | 13 verified, 5 none | **sealed** (`taps.json` SHA-256 `a70aee2b…5aae`); no ladder has run on it | **not touched in stage A**; stage B only, see below |

Stage A must not read any file under `D:/PTS_data/tapping_live2`; the code refuses that path and a unit test checks the refusal.

#### Candidates (fixed now; the only fitted one is labelled as such)

All rules choose among the levels of the frozen v1 ladder (`pts/ladder.py`, unchanged) whose period lies in 0.25 to 2.0 s (the seed range). An empty ladder gives no choice.

- **B0, baseline:** the ladder's seed, which is the old rule's single period. This is today's answer.
- **R0, period prior only:** the level nearest to tau0 = 0.6 s on a log scale. No parameter is fitted; tau0 is taken from the literature before scoring.
- **R1, prior times salience:** score = exp(-(log2(tau / 0.6))^2 / 2) x s(tau), where s is the significance (sigma) of `confirm_period` at that level's lag in the full-band onset envelope. The width (1 octave) is fixed now, not fitted.
- **P, off-beat rule after PHARMAKON note 25:** start at the slowest level of the range; move to the next faster level while the events of that faster level that fall between the current level's events carry at least 0.6 of the current level's event strength in the low (40 to 150 Hz) or mid (150 to 2500 Hz) band of the ladder's accent bands (the high band is excluded, as note 25 excludes hats). The 0.6 is note 25's constant, unchanged. Reimplemented in this repository with numpy only; PHARMAKON's code is not imported or changed.
- **R2, listener prior (fitted, reported apart):** R0 with tau0 chosen by leave-one-track-out on D1 + D2 from the grid 0.4 to 1.2 s in steps of 1/12 octave. It describes this one listener; it can be selected only by the rule below.
- **Ambiguity flag (on R0, R1, R2):** if the second-best level's score is at least 0.8 of the best, both are reported, the best first. For R0 the score is the prior value. The 0.8 is fixed now.

#### Metrics

On the verified tracks of a set, a level hits if it is within 3% of the tapped beat (the live-001 tolerance).

- **M1, choice given coverage:** among tracks whose tapped beat is on the ladder, the share where the chosen level hits. This isolates the choice from the coverage problem of #41.
- **M2, end to end:** among all verified tracks, the share where the chosen level hits (an empty ladder is a miss). B0 is compared on the same tracks.
- **M3, what the misses are:** counts of chosen / tapped = 2, 3, 1/2, 1/3, other.
- **M4, top two:** hit if the tapped beat is the best level or the flagged second; with the flag rate (share of tracks flagged).
- **M5, stability (no listener):** on D3, the share of recordings whose two excerpts give the same chosen level (within 3%). On D4 (click and groove trains with accents every 2nd or 3rd beat, tempo swept from 40 to 240 BPM in 400 steps, other parameters as the ladder-002 dev clicks), the number of non-monotone switches of the chosen period as tempo rises, and where each switch happens.

#### Stage A: development only (selection and freeze)

- Run once on D1, D2, D3 and D4 (one run ID through `experiments/runlog.py`), every candidate beside B0.
- **Selection rule, fixed now.** A candidate qualifies if, on D1 + D2: (a) M2 is not below B0's M2; (b) the flag rate is at most 30%; (c) on D4 at most 5% of the sweeps have a non-monotone switch. Among the qualifying candidates the one with the most M1 hits is frozen; ties go to fewer parts (R0, then R1, then P). R2 can be frozen only if its leave-one-out M1 exceeds the best non-fitted candidate by at least 2 tracks, and then only as a listener-specific option, never as the table's default.
- **Stop rule:** if no candidate has at least 2 more M1 hits than B0 on D1 + D2, the step ends as a negative result: the table keeps the full ladder with no chosen rung, B0 stays the default single period, and L stays sealed.
- The frozen rule, its constants and the code hash are committed before stage B.

#### Stage B: the one look at L (fixed now, run later)

- L is spent once. It is run only together with the next frozen ladder candidate of #41 (if there is one by then), in the same single run, so that one look answers both coverage and choice; if the owner prefers not to wait, it may run with v1 alone, and then the next coverage candidate needs a new blind live set. The choice between these two is the owner's.
- Before the run, the SHA-256 of `taps.json` is checked; a mismatch stops the run. Labels come from `label()` of `experiments/2026-11-22_live_ladder/score_live.py`, unchanged.
- **H-B1:** the frozen rule's M1 on L is at least 70% of the covered verified tracks, and its count of M1 hits is at least B0's.
- **H-B2:** its M2 on L is not below B0's.
- **H-B3:** on fresh sweeps (seeds 9400 to 9799, never generated) at most 5% non-monotone switches.
- **Decision rule:** if H-B1, H-B2 and H-B3 all hold, `pts.ladder` gains a reported field "reference level" (the chosen rung, with the flagged second rung when there is one); the full ladder stays the primary output and nothing else changes. If any fails, nothing is adopted and the result is recorded.

#### Validity checks (C0), before any metric is read

- C0.1: the v1 ladders recomputed on D1 and D2 equal the saved ones (ladder-001 tapped run `20261113T071718Z-tapped-0c5a17c948e5`, live-001 run `20261127T102058Z-live-64a2df2cc33c`) to 0.1 BPM. Note: D1's ladders were computed on drum stems while the taps were made on full mixes; this stays as in ladder-001 and is reported.
- C0.2: the labels of D1 and D2 equal the saved labels.
- C0.3: no path under `tapping_live2` is opened in stage A (test plus a check of the run's file log).
- C0.4: unit tests on synthetic signals: R0 picks the level nearest 0.6 s; P stays at the slow level on a half-time groove with nothing between the beats and moves down when the off-beats carry the snare.
- C0.5: every chosen level is a level of the ladder (no new periods are introduced).
- A run that fails a C0 check is invalid; it is kept and not scored.

#### Limits known before any run

- One listener for every label. A rule that matches this listener may not match another; the literature reports listeners split between octaves on many pieces. The adopted field would be "a reference level calibrated on one listener", and the ladder stays primary.
- Small sets: D1 + D2 give about 18 covered tracks under v1, L perhaps 6 to 10. Stage B can only reject a weak rule (below about 40% true accuracy), not prove a good one.
- The development taps are already known to the research lead; R0 and R1 use a literature prior fixed before scoring, but the expectation in the hypothesis was written knowing them. R2 is fitted on them by design.
- The choice is bounded by coverage: where the tapped beat is not on the ladder (10 of 16 live excerpts under v1), no rule can choose it. That is #41's problem, measured apart by M1 against M2.

#### Cost

- Stage A: writing the code and tests, then one light run of about 30 ladders on 30 s excerpts plus about 20 excerpt pairs, plus 400 synthetic sweeps of 30 s: estimated 15 to 40 minutes on one process, daytime, never in parallel with another project's long run. Stage B: a few minutes for L alone.

#### Clarification 1 to level-001, 2026-12-12 (after the second assistant's review; still nothing run)

- **Meaning of the result.** The ladder stays the main result. The reference level is a testable hypothesis about one listener's choice, named in code and text **"reference level, checked against one listener's tapping"**, not "where people count". When two rungs score close (the flag), both are shown, the reference first. The second assistant agreed with this meaning; **the owner's confirmation is pending** and is recorded here when given.
- **Terms.** *Subdivision* = a shorter period (more often, e.g. 0.25 s under a 0.5 s beat). *Half tempo* = a longer period (less often, 1 s for a 0.5 s beat). *Bar* = a grouping level. "Half" alone is not used. Correspondingly, tapping-001's 9 against 7 of 12 does not show that the old rule is better; it shows only that the candidates were not better.
- **Rule P, corrected after reading PHARMAKON's code** (`track_map_engine.py` at PHARMAKON commit `cf93349`, functions `_beat_offbeat` and step 2 of `detect_tempo`). The draft's description (descend while the faster level's in-between events are strong) had the right idea but not the implementation. P is now:
  - rungs = the ladder's levels in 0.25 to 2.0 s, tested **from the slowest**;
  - for a rung tau: the phase is the one that maximises the mean of the low + mid accent envelopes (each spread by a maximum over ±10 ms) on the grid of tau; beat positions are that grid, off-beat positions are the midpoints (tau / 2 later); per band (low 40 to 150 Hz, mid 150 to 2500 Hz; the high band is excluded, as PHARMAKON excludes hats), ratio = mean at off-beats / mean at beats;
  - the chosen rung is the **slowest rung whose largest ratio is below 0.6** (a rung whose midpoints still carry hits is "too slow"); if no rung qualifies, the rung nearest 0.5 s (120 BPM) on a log scale, as PHARMAKON's fallback;
  - P's flag follows PHARMAKON's margin: flagged if 0.6 minus the chosen rung's ratio, or the next slower rung's ratio minus 0.6, is below 0.15; the flagged second rung is the neighbour on the side of the smaller margin;
  - differences from PHARMAKON, recorded: only confirmed ladder rungs are tested (PHARMAKON tests octaves of its tempo, confirmed or not); a rung below a grouping by 3 is still tested at its midpoints, as PHARMAKON does, which may misread triple metres; ±10 ms replaces PHARMAKON's ±1 frame.
- **Stability is an acceptance condition, defined now** (it was only reported in the draft). Both gates compare against B0, because coverage changes of the ladder itself move every rule; zero switches is not required.
  - **D3 excerpt pairs:** for each recording of D1 and D2 whose music lasts at least 60 s, excerpt A is the tapped excerpt and excerpt B is the 30 s right after it if it fits, otherwise right before it (the list of pairs is written to the run folder before any rule runs). A pair is *scorable* if both ladders are non-empty; *agree* if the two reference levels are within 3%. Pairs with an empty ladder are counted and reported, not scored. A flagged second rung does not count as agreement (it is reported separately). **Gate S-D3:** the candidate's disagreeing pairs are at most B0's plus 1. If fewer than 8 pairs are scorable, S-D3 is reported as not evaluable, and the candidate can then be frozen on S-D4 alone, which is recorded.
  - **D4 sweeps, defined exactly:** 20 families (seed 9000 + f, f = 0 to 19: click train or groove in turn, accent every 2nd or 3rd beat, jitter 0 to 4%, the ladder-002 dev click generator), each at 20 tempi log-spaced from 40 to 240 BPM (400 signals). Along a family, the reference level is expressed as its ratio to the generator's beat; a *flip-back* is a step to a higher tempo where that ratio falls (the choice moves back to a faster relative rung). Points with an empty ladder are skipped. **Gate S-D4:** the number of families with at least one flip-back is at most B0's plus 1. Absolute counts and where each flip-back happens are reported.
  - The selection rule's criterion (c) (at most 5% of sweeps with a non-monotone switch) is **replaced** by S-D3 and S-D4. H-B3 in stage B becomes S-D4 on fresh families (seeds 9400 to 9419, same design).
- **Literature:** the second assistant reports that it checked the references for the period prior; the prior (tau0 = 0.6 s, width 1 octave) is unchanged.
- Nothing else in the draft changes. No code exists yet; nothing has been run; L is sealed.

#### Clarification 2 to level-001, 2026-12-12 (second review; still nothing run)

- **S-D4, flip-backs counted between levels, not as noise.** Along a family, the reference level's ratio q to the generator's beat is snapped to the nearest metrical relative in {1/4, 1/3, 1/2, 1, 2, 3, 4, 6} if it lies within 4% (log scale) of it; otherwise the point is *unrelated*. A *flip-back* is a step to a higher tempo where the snapped level falls (for example 2 to 1, or 1 to 1/2). Changes inside the tolerance (1.01 to 0.99) are the same level and do not count. Per family the run reports separately: points with an empty ladder, unrelated points, and steps where the ladder's own set of rungs changes. **Skipped points are not evidence of stability:** the gate counts flip-backs among scored points only, and every family with a skipped point is listed beside the gate.
- **S-D3, eligibility from the actual excerpt bounds.** Let the tapped excerpt be [a0, a1] (30 s) and the music span be [m0, m1] (music start as in the live-001 tooling; the end of the file). Excerpt B is [a1, a1 + 30] if a1 + 30 <= m1, otherwise [a0 - 30, a0] if a0 - 30 >= m0, otherwise the recording is not eligible (counted, with its bounds). The 60 s condition of clarification 1 is withdrawn. **Sources:** for D1 both excerpts are cut from the drum stem (the material its ladders and scores used); for D2 both are cut from the full recording (what was tapped). Reproducing the saved whole-stem ladders of D1 stays a separate check (C0.1); M1 and M2 on D1 use the whole drum stems, as in ladder-001.
- **What the stability gates can claim.** B0 + 1 and the 8-pair floor are working conditions chosen in advance. With 8 pairs one more disagreement is 12.5 points, so passing S-D3 means "worsening against B0 is bounded", not "stability is shown". If S-D3 is not evaluable, the result carries the limit "stability on real music not shown"; S-D4 is synthetic and does not stand in for it.
- **Rule P, closer to PHARMAKON.** P now computes PHARMAKON's own band envelopes on our audio, reimplemented with numpy and scipy from `_onset_bands` at PHARMAKON commit `cf93349`: STFT 2048, hop 256, log(1 + 1000 |X|), half-wave rectified frame difference, summed in the bands 20 to 150, 150 to 2000 and 2000 to 6000 Hz (kick, body, snare; the 6 to 16 kHz hats band is not used, as in PHARMAKON), minus a 0.4 s moving mean, floored at 0, divided by its standard deviation. The spread is ±1 frame, as in PHARMAKON. This replaces the two ladder accent bands of clarification 1. **Remaining differences, recorded:** P tests only confirmed ladder rungs (PHARMAKON tests octaves of its own tempo estimate, confirmed or not); P's range is 0.25 to 2.0 s (240 to 30 BPM; PHARMAKON 50 to 210 BPM); rungs under a grouping by 3 are tested at midpoints, which may misread triple metres.
- **Flag, edge cases (all rules):**
  - a ladder with one rung in the range: no flag; reported as *single rung*;
  - P, chosen rung is the slowest in the range: the slower margin is taken as 1.0 (no slower rung), as in PHARMAKON;
  - P, flagged: the second rung is the next faster rung if the margin on the chosen rung's own ratio is the smaller one, otherwise the next slower rung; if that neighbour is not on the ladder, the flag is kept with *no neighbour on the ladder* and no second rung;
  - P, fallback (no rung below 0.6): always flagged as *not decided*; the second rung is the next nearest to 0.5 s on a log scale;
  - R0, R1, R2: the second rung is the runner-up score; with a single rung there is no flag.
  - Each flag reason is reported; for M4, a flag without a second rung counts as best rung only.
- **Related work in a private sibling project (separation engine), reflected at the owner's request before the freeze.** Details are in the internal journal. What level-001 takes from it, without a new run and without a new candidate:
  - **a check case:** there, a 2.0 s loop whose period fell between envelope frames was taken as 4.0 s, because the split peak lost to the double period's single-frame peak. Added as **C0.6:** a synthetic pulse whose period falls between envelope frames (on-frame and half-frame versions of the same signal, at 0.5 s and 2.0 s); each rule must choose the same rung (within 3%) in both versions;
  - **a lesson about rules:** its fix (the shortest local maximum within 80% of the largest) is itself a level-choice rule that prefers the faster level. That is the direction of pulse v1/v2, which did not do better on taps, so it is not added as a candidate here;
  - **a feature for later, not for this step:** it measures repetition of the spectral pattern (per-bin autocorrelation averaged up to 8 kHz) rather than onsets. That bears on coverage for voice and soft chords (issue #41), not on choosing a rung. A similar non-percussive envelope (V, harmonic change, ladder-004) produced false ladders on free-rhythm negatives, so any such envelope needs free-rhythm event trains among its development negatives;
  - **what it does not answer:** its period serves the separation of an accompaniment; success there does not show agreement with a listener's tapping. Its saved results have no taps, so there is nothing to compare against the listener here.
- Nothing else changes. No code exists yet; nothing has been run; L is sealed. Stage A runs only after the second assistant closes the review and the owner agrees.

#### Review of the stage A protocol closed, 2026-12-12

- The second assistant closed its review of the stage A protocol at commit `1684654` with no blocking remarks. This closes the review of the protocol only; it does not validate future code or the method. A failing C0 check (including C0.6) makes a run invalid; the cause is kept and analysed before any metric is read.
- Still needed before any run: the owner's own decision on the meaning of the result and on starting stage A (forwarded messages do not stand in for it). Nothing has been run; L is sealed.

#### Owner's decision, 2026-12-12

- The owner answered "Yes, run stage A" to the question whether they agree with the meaning of the result (the ladder is the main result; the reference level is checked against one listener's tapping) and allow stage A. Stage A starts now: code first, the C0 checks on synthetic signals, then one run. Stage A uses development data only; a bug found after the run is fixed under a new run ID, with the first run kept. The second assistant reviews the code and the run together afterwards (a change from the order announced earlier, where code review came first; stage B, the one look at L, still waits for a code review).

#### Stage A, crashed run and input repair, 2026-12-12

- **Run `20261212T184110Z-stageA-92cf24f5c043` crashed** while loading the inputs, before any ladder, C0 check or metric: `D:/PTS_data/tapping_live/audio/track_11.wav` (the school marching band excerpt of live set 1) was **0 bytes**. It was read in live-001 on 2026-11-27 (its ladder 53.7 BPM is saved), so it was emptied afterwards; the cause is not known (the computer restarted after a system error on 2026-11-30). The folder of the crashed run is kept. A second empty file was found while searching: `D:/PTS_data/tapping_live_17rec_2026-11-22/audio/track_03.wav` (an older cut, not used here).
- **Repair:** the excerpt was cut again from its source recording with the live-001 tool's own steps (`make_excerpts.py`: start 15.348 s, 30 s, 50 ms fades, peak 0.89, PCM 16); its SHA-256 equals the one written in the key on 2026-11-27 (`078cf36e…4b1c`), so the file is byte for byte the tapped excerpt. The empty file is kept beside it as `track_11.wav.zero-bytes-found-2026-12-12`. The other 19 excerpts match their key hashes.
- **Code change before the rerun:** check C0.0 added to `stage_a.py`: every D2 excerpt must match its key hash, or the run stops as invalid. No other change. The rerun gets a new run ID.

#### Stage A outcome, 2026-12-12

- **Run `20261212T184219Z-stageA-b38183c3cb74`** (code `b38183c`, 467 s, one process). Every C0 check holds: C0.0 inputs, C0.1 ladders reproduce the saved ones, C0.2 labels, C0.3 L not opened (file log in `results.json`), C0.4 units, C0.5 choices on the ladder, C0.6 on and between frames (also for R2 with its fitted tau0). The run is valid. Before it, the rules were tried only on synthetic signals with seeds outside every registered set (base 123000, 12 signals) to check the code.
- **Choice on development (verified tracks; M1 = covered tracks, M2 = all verified tracks):**

  | Rule | D1 M1 | D2 M1 | **D1 + D2 M1** | D1 + D2 M2 | Flags | Top two (M4) |
  |---|---|---|---|---|---|---|
  | B0 (today's single period) | 9/12 | 3/5 | **12/17** | 12/27 | 0/21 | 12/27 |
  | R0 (prior, 0.6 s) | 11/12 | 5/5 | **16/17** | 16/27 | 3/21 | 17/27 |
  | R1 (prior x salience) | 11/12 | 5/5 | **16/17** | 16/27 | 2/21 | 17/27 |
  | P (PHARMAKON off-beat rule) | 8/12 | 3/5 | **11/17** | 11/27 | 6/21 | 14/27 |
  | R2 (fitted, tau0 0.673 s, leave one out) | 11/12 | 5/5 | **16/17** | 16/27 | 3/21 | 17/27 |

  - R0 and R1 make the same choice on every verified track. Against B0 they gain the dotted beat of `meter_6-8_retake` (105 BPM; B0 210), the half time of `tempo_174_4-4` (87 BPM; B0 43.5), and two live tracks where B0 took twice the tapped tempo (body percussion 109.6 against 219.2; a street band 98.8 against 197.7). They lose nothing B0 has.
  - The one covered miss of R0 and R1 is `meter_6-8` (tapped the dotted beat at 63.4 BPM; chosen 128.0, x2), flagged by R0. The other misses (M3) are on tracks where the tapped beat is not on the ladder (10 of the 27 verified tracks: 7 empty ladders, 3 without the tapped level), so no rule could choose it.
  - P chooses the faster level where its midpoints carry hits; its misses are mostly half the tapped period (7 of 10 misses, x1/2), the direction of the pulse candidates that lost on taps in 2026-11-13.
  - The fitted listener prior (R2) adds nothing over the literature prior: tau0 = 0.673 s, the same choices.
  - The ambiguous live track (brass band, tapped 122 or 60 BPM): every rule hits (120.9 BPM).
- **Stability:**
  - S-D3: 21 of the pairs are scorable (both ladders non-empty), so the gate is evaluable. Disagreeing pairs: B0 4, R0 4, R1 4, P 3, R2 5. Every rule is within B0 + 1. Passing means "no more unstable than B0", not "stable".
  - S-D4: families with at least one flip-back: B0 16, R0 14, R1 12, P 15, R2 15 of 20. Every rule is within B0 + 1. **High absolute counts, for every rule including B0:** the ladder's own seed flips between the beat and twice the beat near 200 to 240 BPM, at the bottom of its 0.25 s seed range, and with 1 to 4% jitter at some slower tempi. R0's flip-backs are mostly at 240 BPM (3 to 2 in triple accents). This is a property of the ladder at fast tempi as much as of the rules; it is recorded as a limit, and a rule cannot be called stable on synthetic sweeps from this.
- **Selection, by the rule fixed before the run:** R0, R1 and R2 qualify (M2 not below B0, flag rate at most 30%, S-D3 and S-D4 within B0 + 1); P does not (M2 11 < 12). R0 and R1 tie on M1 (16); the tie goes to fewer parts: **R0 is frozen** (`refsel.rule_r0`, TAU0 = 0.6 s, width 1 octave, flag at 0.8, range 0.25 to 2.0 s, code `b38183c`). The stop rule does not apply (16 >= 12 + 2). R2 is not a listener option (it does not beat the best non-fitted rule by 2).
- **What this supports, and what not:** on the development tracks of one listener, choosing the rung nearest 0.6 s chooses the tapped rung far more often than today's single period (16 against 12 of 17 covered tracks) and never loses one that B0 had. It does not show that this holds for other listeners or for unseen music; the prior's expected risk (this listener taps slower than 0.6 s) did not show on covered tracks, but the development taps were known when the hypothesis was written. Coverage is still the larger problem: on 10 of 27 tracks the tapped beat is not on the ladder at all (issue #41).
- **Next (stage B, fixed in advance):** the one look at L, with R0 frozen. Before it: a code review of `refsel.py` and `stage_a.py` by the second assistant, a stage B script (checks H-B1 to H-B3, the L hash, the same C0 checks), and the owner's choice between running L now with the v1 ladder (then the next coverage candidate of #41 needs a new blind live set) or waiting for the next ladder candidate so that one look answers both. Nothing changes in `pts/` before stage B.
- **Correction (same day, after a recount from `results.json`):** of the 10 verified tracks whose tapped beat is not on the ladder, **6** have an empty ladder (King Oliver 1923, the beach celebration, the claps, the 1923 blues, the krivo horo, the free voice) and **4** have a ladder without the tapped level (folk festival, taksim, tambura, jig); the outcome above said 7 and 3. No other number changes.

#### C0.6 found too weak in review; C0.6b, 2026-12-12 (before the run)

- **Review finding (second assistant):** C0.6 computed its periods for a nominal 5 ms step, but the onset envelope's real step is round(0.005 x sr) = 110 samples at 22 050 Hz (4.989 ms). Its "on frame" case (0.5 s) was 100.227 frames, so on and between frames were not what the check claimed. Its 2 s case was a grouping of 0.5 s beats, and every rule chose about 0.5 s there; it did not reproduce the sibling project's failure (a period read as its double). The review found no other defect: code hashes match the run, the counts and the selection of R0 recompute from `results.json`, R1 does use salience, the D3 cuts and P follow the protocol, and S-D4 is weak (B0 16 of 20) but implemented as planned.
- **C0.6b (replaces C0.6; C0.6 and its result stay as history):** plain clicks without accent, whose period is a whole or a half number of envelope frames derived from the real step: 0.5 s (100 / 100.5 frames), 1 s (200 / 200.5; its double, 2 s, is inside the choice range, so this is the sibling project's failure mode in our range) and 2 s (400 / 399.5; its double, 4 s, is outside the choice range by construction, which is reported, not tested). It also checks that each lag is exactly whole or half. Pass: every rule chooses the same rung relative to the period in both versions (within 3%). R2 uses the tau0 fitted in stage A.
- Run alone and once (`c06b.py`), synthetic only. If it fails, stage A's selection is not used for stage B until the cause is found; the real-data run is not repeated unless the cause touches the rules.
- **C0.6b outcome:** run `20261212T185421Z-c06b-eff84733b33f` (code `eff8473`). **Passes.** The envelope step is 110 samples; every lag is exactly whole or half (100, 100.5, 200, 200.5, 400, 399.5 frames). Every rule chooses the period itself in all six signals (chosen / period = 1.000). In the 1 s case the double (2 s) is on the ladder in both versions and no rule chooses it, so the sibling project's failure does not occur here. Side observation: the ladder itself is not identical on and between frames (0.5 s: one rung on frame, a grouping at 1 s added between frames; 2 s: 4 s added between frames), but the choices are. Stage A's selection (R0) stands; the real-data run is not repeated.

#### Correction to the C0.6b outcome, and C0.6c, 2026-12-12 (second review; before the run)

- **Correction.** The C0.6b outcome above says that in the 1 s case "the double (2 s) is on the ladder in both versions and no rule chooses it". That is wrong, as the second assistant found in the saved result: on frame the ladder held only 0.99773 s; between frames it held 1.00023 and 2.00045 s, and 2.00045 s is outside the choice range (at most 2.0 s), so the rules again had a single rung to choose from. C0.6b's pass (same rung on and between frames) stands; its claim about the sibling project's failure mode does not. The original text is kept above.
- **C0.6c:** the period is moved away from the border, 196 and 196.5 envelope frames (0.97778 and 0.98027 s; doubles 1.95556 and 1.96054 s), plain clicks (accent 1) and clicks with every 2nd one louder (accent 2). A variant is *testable* only if both the period and its double are in-range rungs in both versions; the check fails if no variant is testable. Pass: in every testable variant every rule chooses the period itself (within 3%), on and between frames. R2 uses stage A's tau0. Run alone and once (`c06c.py`), synthetic only.
- **C0.6c outcome:** run `20261212T185636Z-c06c-dc3c11e1aa9b`. **Fails as pre-registered, because of the baseline B0, not because of a candidate.**
  - Accent 1 is not testable: on frame the ladder holds only the period (0.97778 s), so the double is not a candidate there.
  - Accent 2 is testable (period and double are in-range rungs in both versions). **R0, R1, P and R2 choose the period in both versions** (on frame 1.000, between frames 1.003). **B0 chooses the double between frames** (1.96055 s against a period of 0.98027 s; on frame it chooses the period). The ladder's seed, which is the old rule's single period (`envelope_periodicity`), is the double there, and the period enters the ladder only as a division (0.98277 s).
  - So the sibling project's failure mode (a period split between envelope frames loses to its double, which falls on one frame) **exists in PTS's old single-period rule and therefore in the ladder's seed.** The reference-level rules recover from it here because the period is still on the ladder as a division.
- **Decision (research lead), with the reason, for review:** the C0 rule says a failing check makes the run invalid. C0.6c was written to test the candidates' code; B0 is not new code but the frozen old rule, called unchanged. Its failure is a measured property of that rule, not an implementation error of this experiment. Therefore: stage A stays valid for the candidates; B0's stage A numbers stand as the measured behaviour of today's rule; R0 stays frozen for stage B. The failure is kept visible here, and C0.6c is to be read as "candidates pass, the baseline fails". If the second assistant or the owner reads the rule strictly (every rule must pass), stage A's selection would have to be set aside until the old rule is fixed; that reading is recorded as the alternative.
- **New finding to follow up (not part of level-001):** the old rule's period, and the ladder's seed, can be the double of a pulse whose period falls between envelope frames. This may cost coverage on live music (issue #41) and wrong single periods elsewhere in the table. It needs its own step (a rule like "the shortest peak within a share of the best, with sub-frame interpolation", checked on synthetic on-frame and between-frame pulses and on the existing held-out sets); nothing in `pts/` is changed now.

#### Protocol amendment after the C0.6c failure, 2026-12-12 (made after the result, before L is opened)

- **Status, stated strictly (second assistant's review):** C0.6c **failed** under its pre-registered condition (every rule must choose the period). It is not renamed as passed. **Stage A's results are kept; C0.6c revealed a defect of B0. Continuing with R0 is proposed by a protocol amendment made after the result.** The research lead's earlier wording ("candidates pass, the baseline fails"; "stage A stays valid for the candidates") is superseded by this wording. That this defect lowers coverage on live music is a hypothesis, not a finding.
- **The amendment (written after the C0.6c failure was seen; L has not been opened):**
  - B0 is the measured comparison: today's rule, called unchanged, which may have known defects. The C0 requirements on rule behaviour (C0.4, C0.6b, C0.6c) apply to the candidate going to stage B (R0); B0's results in them are reported, not required.
  - R0 stays the candidate with unchanged parameters (TAU0 = 0.6 s, width 1 octave, flag at 0.8, range 0.25 to 2.0 s, code `b38183c`, `refsel.rule_r0`).
  - B0 is not fixed before stage B. Fixing it would change both the comparison and the ladder (the seed); that is a separate step.
- The second assistant closed the technical review of stage A with this amendment.

#### Stage B script, 2026-12-12 (written for review; not run; L not opened)

- `experiments/2026-12-12_reference_level/stage_b.py`. Order, so that L is opened only after every check that does not need it:
  1. C0 on synthetic signals: C0.4; C0.6b and C0.6c for R0 (required) and B0 (reported); stop if R0 fails any.
  2. H-B3: fresh D4 families, seeds 9400 to 9419, same design as stage A; families with a flip-back, R0 against B0 + 1.
  3. Only then L: SHA-256 of `taps.json` must equal `a70aee2bbdb88451a0bbcdf91ce99f90844c991394a622bb49b1d03b4a2a5aae`, and every excerpt must equal its key hash (C0.0); a mismatch stops the run.
  4. Labels by `label()` of `experiments/2026-11-22_live_ladder/score_live.py`; the frozen v1 ladder (`pts/ladder.py`) on each excerpt; B0 and R0 chosen from it.
  5. H-B1: R0's M1 >= 70% of covered verified tracks, and R0's M1 hits >= B0's. H-B2: R0's M2 hits >= B0's. Decision rule as pre-registered: all three hold, then `pts.ladder` gains a reported "reference level" field; otherwise nothing is adopted.
  - Reported without a target: v1's coverage on L (the tapped beat on the ladder; this is check L's first ladder run), R1, P and R2 (stage A's tau0) on L, flags, misses, the ladders on the five "none" tracks.
- It runs with the v1 ladder. If the owner chooses to wait for the next ladder candidate of #41, the script gets that candidate's ladder beside v1 before L is opened, under that candidate's own pre-registration.

#### Stage B script, review fixes, 2026-12-12 (not run; L not opened)

- **Stop order, added to the protocol before any run:** if H-B3 fails on the fresh synthetic families, adoption is already impossible; the run saves the synthetic result, records "nothing adopted", and stops **without opening L** (a valid outcome, not an invalid run). L is opened only if R0 passes its C0 behaviour checks and H-B3 holds.
- **Strict C0 gates for R0:** `c06b_ok` and `c06c_ok` replace `candidate_part` (kept only for its old unit test). They require every expected case to be present, every lag exactly whole or half, at least one testable C0.6c variant, and R0's result in every testable variant; an empty or broken detail dictionary fails. Unit tests check this, including that B0 fails C0.6c as found.
- **Synthetic evidence saved as in stage A:** every H-B3 signal (parameters, ladder, rung data) and, per rule and family, the snapped levels, flip-backs, empty and unrelated points and changes of the ladder's rung set.
- Reviewer's notes accepted as recorded: the `key.json` fields of L match its generator code (checked without opening L); R1, P and R2 on L are reported without choosing a new winner (if one beats R0, that motivates a next study, not a replacement of the candidate); the owner's agreement to stage A does not extend to opening L.

#### Owner's decision on check L, 2026-12-12

- Asked when check L should be spent (now, with the v1 ladder, or with the next ladder candidate of issue #41), the owner answered **"Wait for #41"**. Stage B is therefore not run now. L stays sealed until the next ladder candidate of #41 is frozen; one run will then answer both coverage (that candidate's pre-registration) and the reference-level choice (R0, frozen at `b38183c`, with the stage B checks as amended). The stage B script (`20e043d`) will get that candidate's ladder beside v1 before L is opened, under the new candidate's own pre-registration; the second assistant's review of the script is to be closed on that version.

### 2026-12-12-ladder-005: ladder v4 — H kept, the harmonic-change seed dropped, a sub-frame seed, free-rhythm negatives in development (issue #41; draft)

- **State:** **draft pre-registration**, written on 2026-12-12 before any code of v4 exists. Nothing has been run for it. It waits for the second assistant's review and the owner's agreement. No counted run before both; no heavy run while another project's long run is going; daytime only.
- **Owner:** Claude (research lead). **Previous steps:** 2026-11-27-ladder-diag-001 (causes), ladder-002 (v2, not adopted), ladder-004 (v3, not adopted: F failed), 2026-12-12-level-001 (C0.6c: the seed doubles a period that falls between envelope frames; R0 frozen; stage B waits for this step).
- **Prior work checked in the registry (2026-12-12):** the ladder rows of PTS (ladder-001 to -004, level-001); PHARMAKON note 25 (tempo octave, synthetic only); the private sibling project's bar-period rule (the split-peak case behind C0.6c). Nothing here repeats an experiment.

#### Question and what is new

- **Question:** can a ladder that keeps v1's levels and adds only parts with no false ladders of their own put more tapped beats on the ladder of new live recordings, without false ladders on free rhythm?
- **What is new against ladder-004:** (1) the `harmonic_change` seed path is removed (it caused 4 of the 6 diagnosed F false ladders and both dev false ladders); (2) free-rhythm event trains are in the **development** negatives, so the constraint that missed V's failure in ladder-004 now sees it; (3) a new component D for the seed's doubling between frames; (4) the one look at check L also answers level-001 stage B.

#### Components (code in a new folder `experiments/2026-12-1x_ladder_v4/`; `pts/ladder.py` untouched until the decision)

v4 = v1 first, as in ladder-004: every level v1 reports is kept; each added level names the component that added it.

- **H (kept, not re-tuned):** the smoothed halves rule of ladder-004 at its frozen setting (SM = 0.02, Z_HALF = 2.5). On every set H gave no false ladder of its own (ladder-004 diagnosis).
- **D, sub-frame seed (new):** v1's seed rule (`pick_period` with the comb over 4 multiples and the shortest peak within 0.9 of the best) scores the comb at integer lags. When the period lies between envelope frames, its peak is split and its multiples drift by m/2 frames, while the double lands on whole frames and wins (C0.6c). D scores the same comb at sub-frame lags: each candidate peak is first refined by parabolic interpolation, and the comb reads the autocorrelation at m x (refined lag), m = 1 to 4, by linear interpolation. The rule (0.9 of the best, shortest first) and the confirmation are unchanged. D applies to the seed only and only where it changes the seed; the old seed is then still tested and kept if it is confirmed (v1 first).
- **Fv, fine spectral flux seed (optional arm):** ladder-004's V path (a) only (STFT 2048, hop 5 ms, compressed magnitude, rise over a 3-bin maximum of the previous frame, 80 Hz to 5 kHz), consulted only where the ladder is still empty. In ladder-004 it added Lex's claps on development (with H) and caused one of the six diagnosed F false ladders (39.3 BPM).
- **Dropped and recorded:** V's `harmonic_change` path; S (sparse event train; dropped by ladder-004's rule; its one dev false ladder); G (grouping by timbre pattern; no dev gain).

#### Development data (selection only; all inspected or new and declared development now)

- The ladder-004 development sets: dev click trains 7000 to 7599, J 8000 to 8299, dev grooves 0 to 199, dev negatives 2000 to 2119, generators 7600 to 7999, live set 1 (16 labelled excerpts; `track_11` restored by hash on 2026-12-12).
- Sets of ladder-004's held-out run, seen once and development from now on: N seeds 4000 to 4119 and **F seeds 4200 to 4319** (free rhythm).
- **New development free-rhythm negatives:** seeds 4400 to 4519 (`generators.free_rhythm` of ladder-004, never generated).
- **New development between-frames pulses:** seeds 4600 to 4799: click trains and grooves (the level-001 D4 instruments) whose beat lies on a whole, a half or a random fraction of an envelope frame, 40 to 200 BPM, accents every 1, 2 or 3 beats, jitter 0 to 2%.

#### Arms, constraints and selection (fixed now)

- **Arms:** A0 = v1 + H; A1 = v1 + H + D; A2 = v1 + H + Fv; A3 = v1 + H + D + Fv. v1 is reported beside them.
- **Constraints on development (each arm):** dev grooves coverage >= 0.95, median size <= 5, meter >= 0.70 and above the baseline; at most 2 of 120 dev negatives (2000 to 2119) non-empty; **at most 4 of the 240 free-rhythm dev negatives (4200 to 4319 and 4400 to 4519) non-empty**; no dev live track lost against v1 (true by construction; checked).
- **Selection rule:** among the arms that meet every constraint, the one with the most dev live tracks with the tapped beat on the ladder; then the most synthetic dev signals with the beat on the ladder (clicks, J, the generators, the between-frames pulses); then fewer parts (A0, A1, A2, A3). If no arm meets the constraints, the step ends here as a negative result and L stays sealed. The chosen arm is frozen and committed before any held-out run.

#### Held-out checks, one run after the freeze, v1 beside v4 (order fixed so that L is opened last)

- **R, regression** (sets seen before): ladder-001's S1 to S4 on the final grooves 50000 to 50199, `holdout_b`, the 2026-11-12 negatives and the 12 tapped tracks.
- **N2, fresh negatives:** seeds 5000 to 5119, the six families of 2026-11-12 in turn; v4 non-empty on at most 6 of 120.
- **F2, fresh free-rhythm negatives:** seeds 5200 to 5319 (`generators.free_rhythm`); v4 non-empty on at most 6 of 120.
- **B2, fresh between-frames pulses** (only if D is selected): seeds 5600 to 5799, the dev design; the beat on the ladder in at least 95%, and the seed is the beat or a confirmed level of v1's ladder, not a double absent from it, in at least as many signals as v1.
- **If R, N2, F2 (and B2) all hold, then L**, in the same run: the `taps.json` and excerpt hashes are checked first; v1 and v4 run once on each of the 18 excerpts.
  - **H4:** on the 13 verified tracks, v4 puts the tapped beat on the ladder on at least 2 more tracks than v1 and loses none;
  - **H5:** v4's ladder is empty on both unmetred controls;
  - **level-001 stage B, in the same run** (its script and amended checks): R0 frozen at `b38183c` chooses on the ladder that `pts` will hold after this step's decision (v4 if adopted, else v1); B0 beside it. Both ladders' results are reported.
- **If R, N2 or F2 (or B2) fails:** v4 is not adopted, and **the run stops before L**. L stays sealed, and whether to spend it on level-001 stage B with v1 alone goes back to the owner.
- **Decision rule:** v4's components go into `pts/ladder.py` only if R, N2, F2 (B2 if D is selected), H4 and H5 all hold. If only H4 or H5 fails, v4 stays an experiment; L is development data from then on, and the next live candidate needs a new blind set.

#### Validity checks (C0)

- C0.1: with every component off, v4 equals `pts.ladder.ladder` on the dev grooves and the dev live excerpts (bitwise in levels).
- C0.2: v4 keeps every v1 level on every signal of every set (a unit test, then checked in each run).
- C0.3: the input hashes (live set 1 excerpts against their key; L as above).
- C0.4: D on the level-001 C0.6b and C0.6c signals chooses the period, not the double, on and between frames; on whole-frame signals D's seed equals v1's within 0.5%.
- C0.5: no path under `tapping_live2` or `material/live2` is opened before the L stage (guard as in level-001).
- A failed C0 check makes a run invalid; it is kept, the cause is found, and no metric is read from it.

#### Limits known before the run

- One tapper; 13 verified tracks show only large effects (as in ladder-004).
- The dev live set is small and used for selection, so the dev gain is optimistic.
- H was frozen on ladder-004's development; keeping it here is not a fresh selection, and its held-out behaviour on F2 is the first test of H alone on free rhythm.
- D is new code in the seed, the most used part of the ladder; R and C0.4 guard against regressions.

#### Cost

- Development sweep: 4 arms on about 2,100 signals, estimated 60 to 100 minutes in one process (ladder-004: 82 minutes for 9 arms on 1,636 signals, most of them cheaper than this). Held-out run: about 20 to 30 minutes, plus a few minutes for L. Code and unit tests first, in a separate sitting.

#### Clarification 1 to ladder-005, 2026-12-12 (after the second assistant's review; nothing run)

- **1. R0 on v1 and on v4 are fixed separately, with a joint rule; L does not choose the base afterwards.** The draft let v4's adoption on L choose the ladder on which R0 is judged. Replaced by:
  - **B-v1:** level-001 stage B as amended (H-B1, H-B2, H-B3) with R0 and B0 on the v1 ladder;
  - **B-v4:** the same hypotheses, with R0 and B0 on the v4 ladder (B0 = v1's seed in both, today's rule);
  - **joint rule, fixed now:** (a) v4 adopted and B-v4 holds: `pts` gets v4 and the reference-level field; (b) v4 adopted and B-v4 fails: `pts` gets v4 and **no** reference-level field, whatever B-v1 shows (R0 is not validated on the ladder `pts` would hold); (c) v4 not adopted and B-v1 holds: `pts` keeps v1 and gets the reference-level field; (d) v4 not adopted and B-v1 fails: nothing is adopted. Both B-v1 and B-v4 are always reported. No case picks the better of the two after seeing L.
- **2. D, specified exactly** (a testable hypothesis, not a claimed fix):
  - candidates: the integer local maxima of the autocorrelation in [tau_lo, tau_hi), as in `pick_period`;
  - refined lag of a candidate p: lambda = p + delta, delta the parabolic shift from r[p - 1], r[p], r[p + 1] (zero if the parabola is not concave), **clipped to [-0.5, 0.5]**;
  - comb score at lambda: for m = 1 to 4, the centre is c_m = round(m x lambda) and the value is the **maximum of r over c_m - 1 to c_m + 1**; the ±1-frame window of `comb_score` is kept, only its centre moves from m x p to round(m x lambda). No point interpolation of r;
  - a multiple whose window does not fit in r (c_m + 1 >= len(r)) ends the comb there, and the score is the mean of the multiples that fit (as `comb_score` does); r has the same length as in `envelope_periodicity`;
  - the choice rule is unchanged: the shortest candidate whose score is at least 0.9 of the best; its period is lambda / fs (a refined lag may lie up to half a frame past tau_hi x fs; it is kept);
  - whether this removes the doubling of C0.6c is what C0.4 and B2 test.
- **3. How the ladders are combined, and B2 counted separately.**
  - v1's ladder is computed first, unchanged. **B0's seed is always v1's seed.**
  - D's seed s_D is computed beside v1's seed s_1. If s_D is within 3% of s_1, nothing changes. Otherwise s_D is added as a level if it passes v1's confirmation or H and is not within 3% of a level already on the ladder; divisions and groupings are then searched from s_D (v1's rule first, then H), and each new level is added only if it is not within 3% of an existing level. Near-equal levels (within 3%) are merged by keeping the level already there (v1's first, then the earlier-added).
  - If v1's ladder is empty and s_D is confirmed, s_D becomes the seed (role "seed", component "D"); Fv is consulted only if the ladder is still empty after v1, H and D.
  - **v4's seed** for B2 is s_D if it was added or became the seed, else s_1.
  - **B2, three counts, thresholds fixed now:** (i) the beat on v4's ladder (within 3%) in at least 95% of the pulses; (ii) v4's seed equals the beat (within 3%) in at least as many pulses as v1's seed; (iii) v4's seed is the double of the beat (within 3%) in **fewer** pulses than v1's seed if v1 has any such case, and in none if v1 has none. All three must hold. The "confirmed level of v1" allowance of the draft is withdrawn: a wrong double can be confirmed.
- **4. Every check that does not need L comes before it.** Order of the held-out run: C0 checks → level-001's R0 behaviour checks (C0.4, C0.6b, C0.6c, strict gates of `stage_b.py`) and H-B3 on fresh families 9400 to 9419 (for B-v1 and B-v4) → R → N2 → F2 → B2 (if D) → L. **Any failure before L stops the run with L sealed**, and the next decision goes back to the owner.
- **Reviewer's non-blocking notes, accepted:** 4/240 on development against 6/120 held out is a stricter selection bound and a looser test bound chosen in advance, not a guaranteed false-alarm rate. H is kept at its frozen setting; that no false ladder of its own was found before does not prove it has none, and F2 and the new development negatives test exactly that.
- **Cost, as the reviewer counted:** about 1 h 20 min to 2 h 10 min of computation, plus a few minutes for L; code, tests and fixes come on top.

#### Clarification 2 to ladder-005, 2026-12-12 (second review; nothing run)

- **Contradiction found by the reviewer:** in the C0.6c case the right period is already on v1's ladder as a division of the doubled seed. Under clarification 1, D's seed s_D would not be added (a level within 3% exists), so "v4's seed" would stay the doubled s_1, B2 would not count D's correction, and the search from s_D would not run.
- **Replaced by:**
  - D's choice is kept on its own: **s_D is v4's D-seed whenever it is confirmed (v1's confirmation or H)**, whether or not a level within 3% is already on the ladder. A match with an existing level only removes the duplicate (the existing level is kept as the rung); it does not cancel D's choice.
  - The search for divisions and groupings from s_D (v1's rule first, then H) **always runs when s_D is confirmed and differs from s_1 by more than 3%**; each level it finds is added only if not within 3% of an existing level.
  - The run saves, per signal, v1's seed, D's seed (confirmed or not) and the list of levels each component added.
  - **B2 judges D's confirmed seed** (counts ii and iii), even when its rung was already on the ladder; where s_D is not confirmed, v4's seed for B2 is s_1. Count (i) judges v4's ladder.
  - **B0 still uses v1's seed s_1** everywhere (level-001 and B2's comparison).
- With this, the second assistant sees no obstacle to closing the plan review. No new method or run was needed for the change.

#### Redaction before publication, 2026-12-12

- Before the public export, three files of level-001 held local paths: the `opened_files` list of stage A's `results.json` (absolute paths of the repository, the tapping folders and the metro stems), the crash traceback in the console of the crashed run (the Python package folder), and one unit-test string with a drive path. The paths were replaced by placeholders (`<repo>`, `<PTS_data>`, `<metro stems>`, `<python site-packages>`) and the test string by a neutral drive; the meaning is unchanged (C0.3 still shows no path into check L). The unredacted files remain in the local history (commit `8bb7789` and before).
- The export tool's scan matched a Windows user-folder path only when written with single backslashes, not in its JSON-escaped form (doubled backslashes) or with forward slashes; both forms are now caught too (internal tool, not exported).

#### Code for ladder-005, 2026-12-12 (owner's go-ahead for code and tests; nothing run on data)

- **Owner's decision (2026-12-12):** write and test the code today; the development and held-out runs come after the private sibling project's long run on 2026-12-13, in daytime, one heavy job at a time.
- **Written:** `experiments/2026-12-12_ladder_v4/` (`ladder_v4.py`, `generators_v4.py`, `checks_v4.py`, `dev_sweep.py`, `holdout.py`, `test_ladder_v4.py`, `README.md`). Level-001's `checks.py` gained an optional `ladder_fn` argument for C0.6b and C0.6c (default `pts.ladder.ladder`, behaviour unchanged, its 10 tests pass) so that the same checks run on the v4 ladder.
- **Unit tests:** 14 pass, synthetic only (seeds 123000 and up, in no registered set). They include C0.1 (all off = v1, levels to 1e-9 s), arm A0 = `ladder_v3.ladder(h=H)` exactly, C0.2 for every arm, C0.4 (D's seed is the period on and between frames on all C0.6b and C0.6c signals; on whole frames it equals v1's seed within 0.5%), D's seed kept when its rung already exists (clarification 2), the B2 counts, the selection rule, B0 = v1's seed on the v4 ladder, and the path guard.
- **One implementation error found by the tests and fixed before commit:** in ladder_v3's walk a level found by v1's rule *after* an H level was labelled as v1's (ext None) although v1's ladder does not have it. v4 now carries the H tag along the chain (labels only; the levels are identical to ladder_v3's, which the A0 test checks).
- **Implementation choices the plan left open (for review):**
  1. A walk (from v1's seed or from D's) passes through every level it finds, including one not added because a level within 3% exists.
  2. D's seed is confirmed like v1's seed (`confirm_period` with tau_lo = 0.25 s), then by H, as `ladder_v3._seed`; c_m = round(m x lambda) rounds half up.
  3. Fv is ladder-004's path (a) with v1's seed rule on the flux envelope; D is not applied to it.
  4. B0 on the v4 ladder is v1's seed-rule period when v1's rule or H confirmed it; a seed found by D or Fv (role "seed" only when v1's ladder was empty) is relabelled before level-001's rules run.
  5. The held-out run stops before L if **either** B-v1 or B-v4 fails a level-001 R0 gate or H-B3, as clarification 1 (point 4) reads literally, although a B-v4 failure alone would only block the reference-level field on v4.
  6. C0.1 runs on dev grooves 0-9 and the dev live excerpts in the sweep, and on final grooves 50000-50009 (set R) in the held-out run; N 4000-4119 is reported in development but is not a constraint (the plan lists none for it).
  7. H4 counts "verified" and "ambiguous" tracks as ladder-004's `score_L.py` did; stage B scores "verified" only, as level-001's `stage_b.py`.
  8. Between-frames pulses: kind = seed // 2 mod 3 (whole, half, random fraction), even seeds clicks and odd seeds grooves; flooring the frame count lets the tempo reach about 200.5 BPM.
- **Smoke timing** (non-registered seeds, single process): about 2.3 s per development signal for v1 plus four arms, and 0.8 to 2.2 s per held-out signal; one D4 signal with v4 and the rule data 0.8 s. Estimated: development sweep about 15 to 25 minutes on 7 workers; held-out run about 20 to 30 minutes (the two H-B3 sweeps run in one process, about 11 minutes). Below the earlier estimate of 80 to 130 minutes.
- **Next:** code review by the second assistant; then, after the sibling project's run, the development sweep, the freeze (a commit setting `FROZEN`), and the held-out run.

#### Code review of ladder-005, 2026-12-12: two errors fixed (nothing run on data)

- **Error 1, B0 (found by the second assistant on a mock ladder):** `v4_for_rules()` relabelled only seeds found by D or Fv, so a seed that v1's rule rejected and H confirmed kept the role "seed", and B0 answered where v1 gives no answer. This contradicts the plan (B0 = v1's seed everywhere) and item 4 of the implementation choices above, which is withdrawn. **Fix:** `b0_view()` relabels every seed whose component is not v1's rule (H, D, D+H, Fv, Fv+H); on the v4 ladder B0 is then exactly the seed of the unchanged v1 ladder. A test checks this on mock ladders for every component and on six synthetic signals against `pts.ladder.ladder`.
- **Error 2, C0 failures and adoption:**
  - On L, a lost v1 level (C0.2) only blocked adopting v4, after which outcome (c) "v1 + R0" could still be taken. Now a C0.2 failure on L stops the run as **invalid**, with the evidence saved and **no adoption decision**.
  - A failed level-001 R0 behaviour gate stopped with valid = True. Now it is invalid.
  - `stop()` takes validity explicitly. C0 failures are invalid runs (decision None); H-B3 failures and failed held-out checks before L are valid negative results ("nothing adopted; L stays sealed").
  - In the development sweep, C0.1 and C0.2 are now decided before any metric is computed. If either fails, the raw results are saved and no metric or selection is produced.
- **H4 counts verified tracks only,** as pre-registered (item 7 above is withdrawn); ambiguous tracks are reported apart. The decision rule is a separate function, `decide()`.
- **New tests for the corrected branches:** B0 view (mock and real ladders), H4 on verified only with ambiguous apart, the joint rule (a)-(d), a C0.2 loss on L, the R0-gate failure as an invalid run, the H-B3 failure as a valid negative with L sealed (both through `holdout.main()` with the expensive parts patched and the output in a temporary folder), and the development C0.2 count. 20 tests of ladder-005 and 10 of level-001 pass (30); synthetic only.
- Precision on the line above: the C0.2 loss on L is tested where it is detected (`l_summary` sets C0.2 false). The stop that follows in `main()` is the same `stop(..., valid=False)` call that the R0-gate test exercises; the L branch itself is not run in a test, because that would need L's files.

#### Code review of ladder-005 closed, 2026-12-12

- The second assistant closed the code review at `406ac61` with no blocking remarks and reran the tests itself (30 of 30 pass). The limit of the test of the L-stage stop is recorded above. Nothing was run on data; L is sealed.
- **Order of the runs (already authorised, no new go-ahead needed):** on 2026-12-13, after the private sibling project's long run has finished, in daytime: the development sweep, then a commit freezing the chosen arm (`FROZEN` in `ladder_v4.py`), then the held-out run. L is opened only if every check before it holds.

#### ladder-005 runs started, 2026-12-13

- 08:07 local time: the sibling project's long run has finished (reported by the session that runs it), no other heavy job is running, and the owner said to start. The development sweep starts now in the background at below-normal priority with 7 workers. Expected: about 15 to 25 minutes, then the freeze commit and the held-out run (about 20 to 30 minutes), all well before evening.

#### ladder-005 development sweep: outcome, and the freeze, 2026-12-13

- **Run** `20261213T130757Z-dev-6441ed9c094e` (3,203 s, 7 workers, below-normal priority; slower than the smoke estimate of 15 to 25 minutes, about 1.4 s per signal in the pool). **Valid:** C0.1, C0.2, C0.3 (live set 1 hashes), C0.4 and C0.5 passed.
- **Results** (development, so optimistic; v1 beside):

| | v1 | A0 (H) | A1 (H+D) | A2 (H+Fv) | A3 (H+D+Fv) |
|---|---|---|---|---|---|
| Dev grooves coverage / median size / meter (baseline 0.662) | 0.980 / 2 / 0.925 | 0.980 / 2 / 0.925 | 0.980 / 2 / 0.938 | 0.980 / 2 / 0.925 | 0.980 / 2 / 0.938 |
| Dev negatives 2000-2119 non-empty | 0/120 | 0/120 | 0/120 | 0/120 | 0/120 |
| Free rhythm 4200-4319 + 4400-4519 non-empty | 1/240 | 1/240 | 1/240 | 2/240 | 2/240 |
| N 4000-4119 non-empty (reported) | 0/120 | 0/120 | 0/120 | 0/120 | 0/120 |
| Live set 1, tapped beat on the ladder | 6/16 | 7/16 | 7/16 | 8/16 | 8/16 |
| Clicks / J / bars / claps / tones | 502 / 189 / 186 / 90 / 96 | 558 / 265 / 187 / 98 / 98 | 562 / 267 / 188 / 99 / 98 | 565 / 267 / 187 / 98 / 98 | 567 / 269 / 188 / 99 / 98 |
| Between-frames pulses: beat on the ladder | 200/200 | 200/200 | 200/200 | 200/200 | 200/200 |
| Between-frames pulses: seed = beat / seed = double | 181 / 14 | 181 / 14 | 188 / 8 | 181 / 14 | 188 / 8 |
| Constraints | — | yes | yes | yes | yes |

- Live tracks added: track_05 (H) and track_10 (Fv); none lost. Non-empty free-rhythm ladders: seed 4310 (sung tones, random timing; 308.4 and 149.2 BPM) for v1 and every arm, and seed 4283 (claps, random timing; 39.3 BPM) for the Fv arms, the same 39.3 BPM case that ladder-004's diagnosis had found on F.
- **What D did:** on the 200 development between-frames pulses the seed became the double in 8 instead of 14 and the beat in 188 instead of 181; every pulse already had its beat somewhere on the ladder. D also raised the dev groove meter from 0.925 to 0.938.
- **Selection rule:** every arm meets the constraints. A2 and A3 have the most live tracks (8); A3 has more synthetic signals on (+158 against +152). **A3 is chosen and frozen** (`FROZEN = "A3"` in `ladder_v4.py`, this commit). B2 therefore runs in the held-out run.

#### ladder-005 and level-001 stage B: held-out outcome, 2026-12-13

- **Run** `20261213T140202Z-final-3175630a2b55` (1,761 s, 09:02 to 09:31, 7 workers, below-normal priority), frozen arm A3. **Valid:** C0.1, C0.4 (D), level-001's R0 gates for B-v1 and B-v4 (C0.4, C0.6b, C0.6c; B0 fails C0.6c on both ladders, as in stage A, and is only reported), C0.2 on every held-out signal and on L, the taps.json hash and all excerpt hashes of L.
- **Checks before L (all hold):**
  - **H-B3**, fresh families 9400 to 9419: families with a flip-back, B0 17 and R0 11, the same on the v1 and the v4 ladder. Holds for B-v1 and B-v4.
  - **R:** final grooves coverage v1 0.965, v4 0.970; `holdout_b` 0.965 and 0.965; median size 3 everywhere; meter v1 0.888 and 0.955, v4 0.878 and 0.955 (baselines 0.622 to 0.731); tapped tracks 12/12 for both; R negatives 120/120 empty for both. Holds.
  - **N2** (5000 to 5119): v4 0/120 non-empty (v1 0/120). Holds.
  - **F2** (5200 to 5319): v4 1/120 non-empty (v1 0/120); the bound is 6. Holds.
  - **B2** (5600 to 5799): beat on v4's ladder 200/200; seed = beat, v1 181 and v4 185; seed = double, v1 16 and v4 14. All three counts hold. D's effect is smaller here than in development (14 to 8 there).
- **Check L (opened once, 18 excerpts; 13 verified, no ambiguous, 5 none):**
  - verified tracks with the tapped beat on the ladder: **v1 5/13, v4 6/13** (track_12 added: 64.4 BPM by H, tapped 64.9; none lost). **H4 fails** (it needs v1 + 2 = 7).
  - **H5 holds:** both unmetred controls (track_01, track_15) are empty for v4. Reported: one other "none" track (track_07) gets a v4 ladder (120.5 BPM, Fv+H); v1 gives none there.
  - Other v4 additions on verified tracks did not hit the tapped beat: track_02 (H; 240.6 and 80.2 BPM, tapped 61.2), track_04 (Fv; 78.2, tapped 62.1), track_06 (H; 226.7, tapped 56.4).
- **Level-001 stage B on L:**

| | B-v1 (v1 ladder) | B-v4 (v4 ladder) |
|---|---|---|
| Verified tracks with the tapped beat on the ladder | 5/13 | 6/13 |
| M1 (hit given coverage): B0 / **R0** / R1 / P / R2 | 2/5 / **5/5** / 5/5 / 3/5 / 5/5 | 2/6 / **6/6** / 6/6 / 4/6 / 6/6 |
| M2 (end to end): B0 / **R0** | 2/13 / **5/13** | 2/13 / **6/13** |
| H-B1 (R0 >= 0.70 x covered and >= B0) / H-B2 (R0 M2 >= B0) / H-B3 | hold / hold / hold | hold / hold / hold |

  - R0 chose the tapped level on every verified track whose tapped beat was on the ladder. B0 (the old rule's seed) chose a double or half on track_05, track_13 and track_16 (169.5, 38.0, 236.8 BPM against tapped 85.8, 74.8, 117.5). One R0 choice was flagged (track_08, a miss whose tapped beat is not on the ladder).
- **Decision by the pre-registered joint rule: outcome (c).** v4 is not adopted (H4 fails); `pts` keeps ladder v1, and **the reference-level field (rule R0, frozen at `b38183c`) is adopted** on the v1 ladder, because B-v1 holds. v4 stays an experiment. As pre-registered, check L is development data from now on; the next live ladder candidate needs a new blind set.
- **What this teaches:**
  - The three components each did what their synthetic tests promised: H and Fv reach soft or slow beats, and D halves the between-frames doubling in development (less held out). On 13 live tracks this added only one tapped beat. Most misses on L are not doublings. Either the ladder is empty (track_14) or it finds a different pulse, often about 4/3 or 3/2 of the tapped one (track_02, 04, 06, 09).
  - The reference rule matters more than the ladder's extra levels. On the same ladders, picking the rung nearest 0.6 s turned 2 hits into 5 (v1) or 6 (v4) of 13.
- **Next:** implement the adopted field in `pts` (a reviewed change linked to this entry and to level-001), and decide with the owner how to get a new blind live set before any further ladder candidate.
- **Review of the outcome closed (2026-12-13):** the second assistant checked the saved results, the counts, the adoption conditions and the code hashes, and found decision (c) consistent with the protocol; no blocking remarks, no audio recomputed. Its caution is recorded: R0 hits the tapped level whenever that level is on the ladder (5/5 on v1), but end to end the system finds the tapped beat on 5 of 13 live tracks, so **finding the pulse in live music remains open**. The adopted field is not yet in `pts`.

### 2026-12-13-level-002: the adopted reference level goes into pts (issue #41)

- **State:** implementation of a decision already taken (level-001 stage B, joint-rule outcome (c) of ladder-005). No new method, no data run.
- **Change:** `pts.ladder.reference_level(levels)`, rule R0 exactly as frozen at `b38183c` (`experiments/2026-12-12_reference_level/refsel.py`, unchanged since): the rungs are the ladder's levels inside 0.25 to 2.0 s, each period once; the score is a log-Gaussian prior around 0.6 s with a width of 1 octave; the highest score is chosen; when the runner-up scores at least 0.8 of the best, the result is flagged and the runner-up is reported. An empty ladder, or one with no rung in range, gives None. The ladder's levels themselves are unchanged.
- **Meaning, as validated:** the level that is closest to a 0.6 s period, checked against one listener's tapping. On 13 live tracks it chose the tapped level whenever that level was on the ladder (5 of 5), but end to end only 5 of 13 tracks had the tapped beat chosen; it is not "the beat" in general.
- **Checks:** a test compares `reference_level` with the frozen `refsel.rule_r0` on random ladders and on the C0.6b/C0.6c signals; the existing ladder tests must still pass.
- **Outcome:** `reference_level` added to `pts/ladder.py` with three tests (equal to the frozen `rule_r0` on 2,000 random ladders including repeated periods; edge cases; a click ladder). All 134 repository tests pass (6 expected failures unchanged). ROADMAP updated.
- **CI failure on the export PR, fixed (2026-12-13):** GitHub's checks failed because the new test imported `experiments/2026-12-12_reference_level/refsel.py`, which imports SciPy (for rule P); CI installs only NumPy and pytest. The test now takes R0's constants and four functions from that file's source text (parsed, not imported) and runs them unchanged, so the comparison is still against the frozen code and the file itself is untouched. The usage line in `pts/ladder.py` now imports `reference_level` too. With SciPy blocked, all 134 tests pass (6 expected failures).
