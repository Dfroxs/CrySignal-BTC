# Pre-registration: H-SS, do the BTC bot's gates throw away the better shorts?

Written 2026-11-30, before any figure on the data below exists. Owner: "oke siapkan prereg
gate sisi SELL". The run-6 bot is not touched. A result licenses a change for run 7 only,
in its own prereg.

## Where the hypothesis comes from

H-ST and H-G3 (`2026-11-30-gates-per-candle-results.md`) were all INCONCLUSIVE. Their
**reported, never-criteria** side split showed one pattern in both BTC windows:

| D (passed − blocked, pp per 24h) | discovery BUY | discovery SELL | confirmation BUY | confirmation SELL |
|---|---|---|---|---|
| `short_term` veto, futures | +0.42 | −0.11 | +0.10 | −0.24 |
| Phase 3 stack, futures | +0.26 | −0.22 | +0.22 | −0.44 |

The gates appear to keep the better longs and drop the better shorts. It was read after the
verdicts and chosen from them. **So BTC 2019–2026 is spent for this question.** It is design
data here, never test data.

## Hypotheses

Futures mode (1h) only. Spot produces no SELL signal.

**H-SS-V: the `short_term` veto drops the better shorts.** Among engine SELL signals that
reach the veto, those it vetoes have a higher 24h short return than those it passes.

**H-SS-G: the Phase 3 stack drops the better shorts.** Among engine SELL signals that pass
every engine veto, those the stack blocks have a higher 24h short return than those it
passes. The stack is `fakeout_first`, `regime_counter`, `trend_confluence`, `psy_sl_first`
and `sr_first`, as in the H-G3 correction.

**Units, populations and outcome:** exactly as in `2026-11-29-gates-per-candle-prereg.md`,
restricted to SELL signals.
- r = −(close[t+24] / close[t] − 1) × 100.
- No cost is subtracted, because it cancels in the difference.

## Data: fresh, out of the asset the lead came from

- **Assets:** the scanner's eight altcoins, ETH, SOL, BNB, XRP, DOGE, ADA, LINK and AVAX,
  each against USDT. This is the same list as H-EA (`scripts/alt_engine_eval.py`).
- **Span:** candles closing 2019-01-01 to 2026-10-31, or from each coin's first bar with full
  warm-up (499 bars of 1h, plus the HTF EMA200) if it listed later.
- **One window per coin.** The data is new to this question, so no discovery/confirmation
  split is needed.
- **Engine:** the code as deployed for run 6, the same as H-ST/H-G3. BTC is excluded.
- **Known limits, stated now:**
  - Market-structure inputs score NEUTRAL in the replay, as in every backtest here.
  - The BTC bot's rules on altcoins did not make money (H-EA FAILED). That does not matter
    here: the question is how a gate sorts the engine's own signals, not whether they pay.

## Statistic and criteria

**Per coin:** D_SELL = mean(r | passed) − mean(r | blocked). **The hypothesis predicts
D_SELL < 0.**

**Pooled, the primary statistic:** D_SELL over the SELL candles of all eligible coins
together.
- **Inference:** a moving-block bootstrap over UTC days (block 7 days, 5,000 draws, seed
  2026). It resamples days jointly across coins, which keeps the coins' common moves
  together.
- **p:** the one-sided share of bootstrap D_SELL ≥ 0.
- **90% CI:** reported.

**Power guard:**
- A coin is eligible only with at least 100 blocked and 100 passed SELL candles in that test.
- A test needs at least 5 eligible coins. Otherwise it is INCONCLUSIVE.

**Holm:** across the two tests, H-SS-V and H-SS-G, at one-sided α 0.05.

**Verdict per test:**
- **CONFIRMED** (the gate drops the better shorts) needs both of:
  - Holm rejects on the pooled p;
  - D_SELL < 0 in at least ⅔ of eligible coins, rounded up (6 of 8, 5 of 7, 4 of 5 or 6).
- **REFUTED:** pooled D_SELL ≥ 0. The BTC pattern was noise for this gate.
- **INCONCLUSIVE:** anything else, or a failed power guard.

## What each verdict licenses

- **CONFIRMED:** pre-register run 7 with that gate applied to BUY signals only.
  - **This is a change for data yield, with no profit claim.** A blocked short that beats a
    passed short is not thereby profitable: in BTC's confirmation window the
    random-direction SELL baseline was −0.15% per 24h.
  - **A profit claim needs its own test.** It would ask whether the blocked SELLs beat a
    count-matched random SELL baseline after costs.
  - **The gate and the side:** CONFIRMED for one gate changes only that gate.
- **REFUTED or INCONCLUSIVE:** no change. Both gates stay on both sides.

Nothing changes in run 6, whatever the verdict.

## Reported, never criteria

- D_SELL per coin, with its n.
- **BUY control:** D_BUY, pooled and per coin, for both gates.
- **Blocked SELLs against the baseline:** the mean r of blocked SELLs, against the mean
  short return of every candle of that coin and span (the random SELL baseline), and the
  same less a 0.10% round-trip cost.
- **D_SELL at 72h.**
- D_SELL split by HTF regime (bullish, bearish or neutral 1d trend).
- **H-SS-G:** the share of blocked SELLs named by each gate.
- **H-SS-V:** the vetoed slope quartiles.

## Instrument

- **`scripts/gates_candle_ic.py`** gains `--symbol`, `--start` and `--end`. BTC and its two
  windows stay the default, so H-ST/H-G3 reproduce unchanged.
- **A new `scripts/sell_side_gates.py`** loops the eight coins and pools them. It writes the
  per-coin caches and computes the pooled bootstrap, the eligibility count and the verdicts.
- **Tests** go in `test_pipelines.py`, and all of it is committed before the first scored
  run.
- **A smoke run** (`--count-only`) prints SELL counts per coin and gate, never returns.
- **Where it runs:** a workstation, never the VPS, with the Mac kept awake (about 8 to 10
  hours of replay).
