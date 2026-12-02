# Results: H-ST and H-G3, the BTC bot's gates measured per candle

Prereg: `2026-11-29-gates-per-candle-prereg.md` (with its 2026-11-29 correction). Instrument
`scripts/gates_candle_ic.py` at `17efc68`, scored 2026-11-30 from the smoke run's cache
(`data/local_tests/hst/`, output `data/local_tests/hst.json`). Nothing in run 6 changes.

## Verdicts: all three INCONCLUSIVE

D = mean(r24 | passed) − mean(r24 | blocked), in percentage points; 7-day block bootstrap,
5,000 draws, seed 2026; p = one-sided share of D ≤ 0.

| test | window | D | 90% CI | p | passed (mean r24) | blocked (mean r24) |
|---|---|---|---|---|---|---|
| H-ST futures 1h | discovery | +0.175 | [−0.143, +0.517] | 0.186 | 4,567 (+0.312) | 1,447 (+0.136) |
| | confirmation | −0.012 | [−0.192, +0.167] | 0.559 | 4,288 (+0.050) | 1,503 (+0.062) |
| H-ST spot 4h | discovery | −0.254 | [−0.760, +0.239] | 0.811 | 1,317 (+0.484) | 380 (+0.738) |
| | confirmation | +0.233 | [−0.149, +0.613] | 0.168 | 1,560 (+0.152) | 527 (−0.080) |
| H-G3 futures 1h | discovery | +0.050 | [−0.258, +0.355] | 0.396 | 2,609 (+0.333) | 1,958 (+0.283) |
| | confirmation | +0.012 | [−0.208, +0.230] | 0.474 | 2,525 (+0.056) | 1,763 (+0.043) |

- **Power guard:** met everywhere (smallest group 380), so these are not data-starved.
- **H-ST futures and spot:** D changes sign between windows, so neither PASS nor FAIL.
- **H-G3:** D > 0 in both windows, but tiny and far from significant (Holm needs p ≤ 0.017
  for the smallest of three; the smallest confirmation p is 0.168).

**What the verdicts license (prereg):** no change. The `short_term` veto and the Phase 3
stack stay. For the first time the "no effect" reading rests on thousands of candles, not on
single-digit trade counts: if either gate selects, the effect is well under 0.2 pp per 24h.

## Reported, never criteria

**By side (D, BUY / SELL):**

| test | discovery BUY | discovery SELL | confirmation BUY | confirmation SELL |
|---|---|---|---|---|
| H-ST futures | +0.42 | −0.11 | +0.10 | −0.24 |
| H-G3 futures | +0.26 | −0.22 | +0.22 | −0.44 |

In both windows and for both gates, D is positive on BUYs and negative on SELLs: the gates
keep the better longs and throw away the better shorts. Spot has no SELL signals.
**This is a lead, not a finding.** It was not pre-registered, it was read after the
verdicts, and a side split chosen from it would be fitted. It may deserve its own prereg
(a side-specific gate, tested on data not used here).

**D at 72h:** H-ST futures +0.08 / +0.25; H-ST spot −0.28 / +0.60; H-G3 +0.23 / +0.24
(discovery / confirmation).

**Base rate (mean r24 of every candle, in the direction):** futures BUY +0.44 / +0.16,
SELL +0.08 / −0.15; spot BUY +0.54 / +0.09. The passed signals are not above these random
baselines, consistent with the entry-results finding that the assembled entry does not beat
random.

**H-ST vetoed slopes (|slope| in ATR, quartiles):** about 0.59 / 0.99 / 1.9 in every cell.

**H-G3, share of stack-blocked signals named by each gate (discovery / confirmation):**
trend_confluence 0.54 / 0.57, regime_counter 0.46 / 0.48, fakeout_first 0.40 / 0.45,
sr_first 0.38 / 0.17, psy_sl_first 0.07 / 0.23. Shares sum above 1: the gates overlap.

**Not yet reported:** D by HTF regime, D in slope buckets, and the run-6 live veto counts
listed in the prereg. They are descriptive only and change no verdict.
