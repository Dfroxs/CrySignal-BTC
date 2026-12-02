# Pre-registration: H-ST and H-G3, do the BTC bot's gates select, measured per candle?

Written 2026-11-29, before any figure in this scope exists. Owner: "oke siapkan prereg
analisis gate". The run-6 bot is not touched. A result licenses a change for run 7 only, in
its own prereg.

## What has been tested, and why it never resolved

| gate | test | verdict |
|---|---|---|
| `counter_trend` (engine) | H-CT 2026-10-09 | INCONCLUSIVE (n < 100); stays |
| `no_chase`, `anti_fomo`, `entry_wick` (engine) | H-B 2026-09-24 | did not pay; off in both modes since run 3 |
| `short_term` (engine, 5-SMA slope) | **never** | run-4 backlog: "untested, candidate" |
| futures Phase 3 (`fakeout_first`, `regime_counter`, `trend_confluence`, `psy_sl_first`) | 2026-10-09 | all INCONCLUSIVE: "only-blocked" n of 0 to 5 |
| spot `regime_counter`, `sr_first`, `psy_sl_first` | H-RG, H-SR, H-PSY | INCONCLUSIVE; all stay |

Every earlier gate test counted **trades**. The gate stack plus one position at a time
admits about 3% of engine signals, and the gates overlap. So a gate's "only-blocked" trades
numbered in the single digits (`2026-10-09-reentry-age-results.md`: "no single gate in this
stack can ever be judged on its own trade count").

**This test counts candles instead.** Every candle on which the engine produced a BUY or
SELL is a unit, whether or not a position was open. Its outcome is the forward return in
the signal's direction. This is how `condition_ic.py` gets power where trade counts have
none.

## Hypotheses

**H-ST: does the `short_term` veto select?** This is the engine's last veto
(`signals/engine.py`).
- **What it does:** it turns a BUY into HOLD when the 5-bar SMA has moved below −0.5 ATR
  over 5 bars, and a SELL into HOLD when it has moved above +0.5 ATR.
- **Why it matters:** on 2026-11-29 it held every futures SELL from 15:00 to 20:00 UTC.
- **Tested in each mode separately:** futures 1h and spot 4h.

**H-G3: does the futures Phase 3 stack select, as a whole?**
- **The gates:** `fakeout_first`, `regime_counter`, `trend_confluence` and `psy_sl_first`,
  evaluated by `backtest._failing_gates`.
- **Why as a stack:** the stack is the unit the bot actually applies. The single gates were
  unresolvable because they overlap.
- **Excluded:** confidence, re-entry and already-open. They depend on position state and
  have their own tests.

## Data

- **Series:** BTC/USDT 1h (futures mode) and 4h (spot mode), fetched as `backtest.py` and
  `condition_ic.py` fetch them.
- **Higher timeframes:** from the real 4h/1d or 1d/1w series, through
  `htf_indicator_series`, reading closed HTF bars only.
- **Discovery:** candles closing 2019-01-01 to 2022-12-31.
- **Confirmation:** 2023-01-01 to 2026-10-31. That ends before run 6, so no live run-6
  candle is used.
- **Engine:** the code as deployed for run 6, including `DISABLED_CONDITIONS` and
  `VETOES_DISABLED`.
- **A known limit, stated now:** the replay scores the market-structure inputs (funding,
  L/S, OI, DXY, gold, VIX and the rest) as NEUTRAL, as every backtest here does. So replay
  signals are not live signals, and the gate is tested on the signals the replay produces.

## Units and outcome

For each candle t and each mode:
1. **The veto population.** Run `generate_signals` with `short_term` ablated
   (`gates_disabled` = the mode's live set plus `short_term`). That gives every BUY or
   SELL that reached the short-term veto. Then evaluate the veto's own rule on the same
   bar. Each signal is **vetoed** if the rule fires, and **passed** otherwise.
2. **The H-G3 population** (futures only). Take the signals that pass every engine veto,
   `short_term` included. Each one is **stack-blocked** when `_failing_gates` names at least
   one of the four gates, and **stack-passed** otherwise.
3. **Outcome.** `r = d × (close[t+H] / close[t] − 1) × 100`, with d = +1 for BUY and −1 for
   SELL.
   - H = 24 hours: 24 bars in futures mode, 6 in spot.
   - No cost is subtracted. Both arms would pay the same cost, so it cancels in the
     difference.

## Statistic and criteria (each test: one mode, one window)

- **The difference:** `D = mean(r | passed) − mean(r | blocked)`. A positive D means the
  gate keeps the better signals.
- **Inference:** a moving-block bootstrap over UTC days (block 7 days, 5,000 draws, seed
  2026), resampling days and recomputing D. This handles the overlap between consecutive
  candles. It gives a 90% CI and a one-sided p of the share of D ≤ 0.
- **Power guard:** at least 100 blocked and 100 passed candles in the window. Fewer than
  that makes the test INCONCLUSIVE.
- **Holm:** across the three tests (H-ST futures, H-ST spot,
  H-G3), one-sided α 0.05, on the confirmation p.

**Verdict per test:**
- **PASS** (the gate selects) needs all of:
  - D > 0 in discovery;
  - D > 0 in confirmation;
  - Holm rejects on the confirmation p.
- **FAIL** (the gate throws away signals that are at least as good): D ≤ 0 in both windows.
- **INCONCLUSIVE:** anything else, or a failed power guard.

## What each verdict licenses

- **PASS:** the gate stays, now with a measured effect.
- **FAIL:** pre-register removing that gate in run 7, as a change for data yield. A FAIL
  carries no profit claim: removing a gate on an entry with no edge makes the bot trade
  more, not better.
- **INCONCLUSIVE:** no change.

Nothing changes in run 6, whatever the verdict.

## Reported, never criteria

- **D split** by side (BUY / SELL) and by HTF regime.
- **D at 72h.**
- **H-ST:** the slope distribution of vetoed signals, and D in slope buckets. No threshold
  is chosen from these buckets.
- **Base rate:** the mean r of all candles in the same direction (the random baseline),
  against blocked and against passed.
- **H-G3:** the share of stack-blocked signals blocked by each gate, and their overlaps.
- **Live, run 6:** counts of `short_term` vetoes in `cycle_log.reasons`. Counts only, too
  few to score.

## Instrument

- `scripts/gates_candle_ic.py`, with tests in `test_pipelines.py`. Both are committed
  before the first scored run.
- A smoke run before that commit prints counts only, never returns.
- The script runs offline, on a workstation, never on the VPS.

## Correction 2026-11-29, before any run (instrument written, no figure)

**H-G3's stack gains `sr_first`.** Building the instrument showed that `run_bot.py`
applies `sr_first` to futures first entries too. It sits between `psy_sl_first` and
`regime_counter`, and `FUTURES_CONFIG["entry"]["disabled_gates"]` is empty.
- **Why:** the stack as the bot applies it is five gates: `fakeout_first`,
  `regime_counter`, `trend_confluence`, `psy_sl_first`, `sr_first`.
- **What changes:** only the stack's membership. Every other rule is unchanged.

**Instrument details fixed now:**
- **Ablated score:** each candle is scored with `gates_disabled` = the mode's live set plus
  `short_term`.
- **Live score:** a signal is scored again with the live set. A HOLD there means
  **vetoed**.
- **Classification comes from the engine itself, not a re-implementation.** The slope is
  computed separately and is reported only.
- **H-G3:** reads `backtest._failing_gates(signal, "futures", window, None)` on the
  live-set signal, keeping only STACK names.
- **Data path:** the window and indicators come from `backtest._live_indicators` over
  `LIVE_BASE_BARS` (499); the HTF from `backtest._load_htf_series` and `_htf_at`.
