# Pre-registration: H-TF, does Nakhoda's Donchian 20/10 trend rule hold on crypto it never saw?

Written 2026-12-03, before any figure of this rule on the data below exists. Owner: "oke
siapkan prereg dan implementasinya". Nothing in the BTC bot or the scanner changes.

## Why

- **The only rule that ever passed out of sample in crypto,** in either of the owner's
  projects, is **Donchian 20/10**.
  - **The rule:** a slow, daily, long-or-cash trend rule over several coins.
  - **Its record:** it passed Nakhoda's locked crypto holdout at +23.6%/yr edge with breadth
    10/10 (`../Nakhoda/docs/OOS-FINDING-2026-09-08.md`).
  - **Its limit:** it failed outside crypto, with edge −2.2%/yr and timing equal to matched
    random. **Its edge is a crypto fact, not a market fact.**
- **This project's tests point the same way.** Everything at 1h to 1-week horizons failed
  or reversed: engine, gates, exits, regime exits, cross-sectional momentum in 2026.
- **The literature agrees:** time-series momentum is the robust crypto effect, concentrated
  in rising markets.
- **What this test can check,** because Nakhoda's universe never included **XRP, ADA, LINK
  or AVAX** (`../Nakhoda/research.yaml`): whether the crypto result is real, on four coins
  whose whole history no Donchian decision ever touched.

## The rule (Nakhoda's, unchanged)

Taken byte for byte from `nakhoda/research/allocation.donchian_state`:
- **Daily bars** (UTC). The channel is built from **earlier bars only**:
  `upper = high.rolling(20).max().shift(1)` and `lower = low.rolling(10).min().shift(1)`.
- **State:** 1 (hold the coin) from a close above `upper`, 0 (cash) from a close below
  `lower`, and otherwise unchanged.
- **Timing:** the weight earning bar t's return is the state at the close of bar t−1
  (`donchian()` = state shifted by 1).
- **Sleeves:** one per coin, 1/N of capital each, no rebalancing between sleeves.
- **Warm-up:** each sleeve starts at its 30th bar (`WARMUP_BARS`), and its buy-and-hold
  baseline starts at the same bar.
- **Cost:** 0.15% per switch (`COST_PER_SWITCH`, Nakhoda's crypto figure). Its out-of-domain
  run used 0.10%, which is reported here too.
- **No stop, no target, no time cap, no short.**

## H-TF1: historical, on the four unseen coins (runs now)

- **Coins:** XRP, ADA, LINK and AVAX against USDT, Binance spot daily bars, from each coin's
  first Binance bar to the bar closing 2026-11-30.
- **Criteria: Nakhoda's three out-of-domain criteria, computed with Nakhoda's own
  procedure** (`scripts/run_oos_validation.py`: `matched`, `breadth`, `_random_baseline`,
  `random_weights`, `_pool`, `metrics.annualised_edge`), vendored here unchanged:
  1. **Pooled annualised edge ≥ +3.0%/yr.**
     - **The pools:** the four strategy sleeves and the four hold sleeves, each pooled 1/N
       after renormalising at the common start (from AVAX's warm-up).
     - **Matched risk:** each pool is scaled by one constant exposure, found by bisection on
       [0.02, 5.0], so that its maximum drawdown is 35%.
     - **Edge:** `(a / b) ^ (1 / years) − 1`, with `a` and `b` the two equity multiples and
       `years` the pooled curve's own span.
  2. **Breadth ≥ 60%:** at least **3 of 4** sleeves where the rule's matched-risk return
     beats the matched-risk hold's, each sleeve alone over its own span.
  3. **Edge over matched random entry > 0.**
     - **The baseline:** Nakhoda's `random_weights`. Each sleeve gets a random hold/cash mask
       with its rule's own switch count and time in market, laid out by composition. There
       are 200 seeds (0–199).
     - **The comparison:** the rule's pooled edge minus the mean of the 200 random pooled
       edges, both at matched risk against the same matched hold.
- **Verdict:**
  - **PASS:** all three are met.
  - **FAIL:** any one is not.

  This is binary, as Nakhoda's was. There is no INCONCLUSIVE, because the criteria are
  thresholds, not intervals.
- **Reported, never criteria:**
  - per-sleeve CAGR, drawdown, switches and time in market;
  - unscaled (1/N) curves against hold;
  - the 5 overlapping coins (BTC, ETH, SOL, BNB, DOGE) after Nakhoda's data ended
    (2026-09-01 to 11-30), described only;
  - cost at 0.10% and 0.20%;
  - a **volatility-scaled** variant (each sleeve's exposure ∝ 1/realised 30-day volatility,
    normalised to a mean of 1).

    The owner asked about vol-sizing, but it is not part of the rule that passed, so here
    it is described, not tested.

## H-TF2: forward, live paper, all 9 scanner coins

- **What:** a daily job on the VPS at 00:10 UTC.
  - **Input:** each coin's daily bars, with the closed bar only.
  - **Computation:** `donchian_state`.
  - **Recording:** state, close and the previous state, into `data/trend_forward.db`.
  - **No orders, no book, no AI.**
  - **Backups:** the database is in the daily backup.
- **Window:** 26 weeks from the first run.
- **Verdict at week 26:**
  - **PASS:** the forward pooled 1/N portfolio's return beats the mean of 200 matched random
    masks (`random_weights` over the forward days), and its return minus hold's is > 0.
  - **FAIL:** the portfolio is below the random-timing mean.
  - **INCONCLUSIVE:** otherwise.

  **Power, stated now:** 26 weeks holds only a few dozen switches. A real +10–20%/yr edge
  will often read INCONCLUSIVE. That is a monitoring verdict, not a reason to extend.

## What the verdicts license

- **H-TF1 PASS:** a prereg to run Donchian as a **paper allocation arm** with books. Later,
  as the owner decides, it is the candidate replacement for the BTC bot's hourly signal: a
  daily, multi-coin, long-or-cash trend allocator, at its native shape.
  - **Never** bolted onto the bot's 4h / 72h machinery. Nakhoda measured PF ~1.0 that way.
- **H-TF1 FAIL:** the rule's crypto edge does not hold on unseen crypto, and the trend
  route closes with Nakhoda's out-of-domain FAIL. H-TF2 still runs its 26 weeks, as a
  record.
- **No money either way** until a forward PASS.

## Discipline and instrument

- **Historical instrument:** `scripts/trend_eval.py`. It reimplements `donchian_state`
  exactly (a test pins it against hand-built cases from Nakhoda's definition), with tests.
  It is committed before the first scored run. The smoke run prints bar counts, spans,
  switch counts and time in market only, with no return.
- **Forward job:** `agents/trend_forward.py` with tests, deployed by PR. Its scoring script
  is added to scoring day at week 26.
- **Nakhoda's locked holdout symbols** (SUI, INJ, PEPE and the rest) are **not touched**;
  that budget belongs to Nakhoda.
