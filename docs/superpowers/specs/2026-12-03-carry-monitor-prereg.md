# Pre-registration: H-CM, does a "carry season" flag pick the weeks when funding carry pays?

Written 2026-12-03, after H-FC (`2026-12-03-funding-carry-results.md`) and before any figure
on the data below. Owner: "oke siapkan prereg monitor carry". The live part is a monitor and
a paper record only. It places no orders.

## Why, and what has already been seen

- **What H-FC found:** a delta-neutral carry (long spot, short perp) on the 9 scanner coins
  earned +2.9%/yr in 2024–26, under the 4%/yr stablecoin hurdle.
- **But it is regime-bound:** +17.6% in 2021 and close to 0 in 2025–26. BIS WP 1087 ties
  high carry to leveraged retail demand in euphoric phases.
- **The idea:** run the carry only in "seasons", when funding runs well above baseline.
- **The idea came from H-FC's per-year table, so the 9 scanner coins' 2020–2026 history is
  design data here,** and it is never scored. The test uses:
  1. **10 Binance USDT-M perps no test in this project has touched:** LTC, BCH, DOT, ATOM,
     TRX, ETC, FIL, XLM, ALGO and VET.
     - None is in H-F, H-F2, H-F3, H-F4, H-D, H-DR or H-FC.
     - None is in Nakhoda's holdout set (SUI, INJ, PEPE, TURBO, TRUMP, WLD, BIGTIME), so
       Nakhoda's budget is untouched.
  2. **Forward data** from the monitor's first day.

## The season flag (fixed now; settled rates only)

- **Signal:** at each 8h settlement, the **mean over the universe's coins of each coin's
  mean of its last 21 settled rates** (7 days).
- **Season ON** when the signal is **≥ 0.03%** per 8h. That is 3× Binance's baseline rate,
  about 33%/yr gross.
- **Season OFF** when the signal falls **< 0.01%** (the baseline).
- **Otherwise** the state is unchanged. A new state applies from the next hour.

The thresholds are round multiples of the baseline, fixed before any figure. They were not
read from H-FC's data, which reported no funding levels by week.

## The carry inside a season

H-FC's position and costs, unchanged (`scripts/funding_carry_eval.py`):
- long spot + short perp, 1/N of capital per coin;
- returns on 1.5 × notional (L = 2);
- 0.30% per round trip;
- liquidation at a +45% perp high, with a 1% penalty.

**Every listed coin enters when the season turns ON and exits when it turns OFF.** Within a
season it behaves as C0, re-entering after a liquidation. Outside a season the capital is in
cash.

## H-CM1: historical, on the 10 fresh perps (runs now)

- **Data:** funding, perp 1h and spot 1h bars, from 2020-01-01 (or listing) to 2026-11-30.
  Perp and funding are fetched with `scripts/fetch_futures_history.py`; spot from the Mac.
  The signal is computed over these 10 coins.
- **Statistic:** the annualised net return on capital **per in-season week**: the pooled
  weekly return over the weeks with the season ON for at least half the week, × 52.
- **Inference:** a moving-block bootstrap over those weeks (block 4, 5,000 draws, seed
  2026). p is the share of bootstrap annualised means ≤ 4%.
- **Verdict:**
  - **PASS needs all of:**
    - at least 12 in-season weeks;
    - in-season annualised net ≥ 4%/yr with p ≤ 0.05;
    - the in-season annualised net above the all-weeks always-on carry (C0) of the same 10
      coins. That is the flag's added value, reported with its own bootstrap difference.
  - **FAIL:** in-season annualised net ≤ 0, or ≤ always-on C0.
  - **INCONCLUSIVE:** anything else, including fewer than 12 in-season weeks.

## H-CM2: the live monitor (forward)

- **What:** a daily job on the VPS at 00:20 UTC, `agents/carry_monitor.py`.
  - **Input:** the last 21 settled rates for each of the 9 scanner coins.
  - **Output:** it computes the signal and season state and records them in
    `data/carry_monitor.db`.
  - **Telegram:** **one message when the season turns ON or OFF**, and none otherwise.
- **Paper record:** while ON, it also records a paper carry book on the 9 coins (H-FC's
  rules, from settled funding and closes) in the same database. **No orders.**
- **The database** is in the daily backup.
- **Window:** 52 weeks from the first run.
- **Verdict at week 52:**
  - **PASS:** at least 4 in-season weeks and in-season annualised net ≥ 4%.
  - **FAIL:** in-season net ≤ 0.
  - **INCONCLUSIVE:** otherwise, including "no season in 52 weeks". In a quiet market that
    is the likely outcome, and it is not a fault.

## What the verdicts license

- **H-CM1 PASS:** the season flag is a real filter. When H-CM2 flags a season, the owner has
  out-of-sample grounds to consider funding a carry, and the paper record shows how it is
  going. **Real capital is the owner's decision,** separately.
- **H-CM1 FAIL:** the flag does not pick paying weeks. H-CM2 still runs as an information
  alert, with no claim attached to it.
- **No change to the BTC bot or the scanner, whatever the result.**

## Reported, never criteria

- the number and length of seasons, and their dates;
- in-season vs out-of-season funding;
- per-coin in-season net;
- liquidations in season;
- **the BIS crash warning:** BTC's return over the 30 days after each season ends;
- the same flag on the 9 scanner coins' history, which is **design data, described only**;
- thresholds of 0.02% and 0.05%.

## Instrument

- **H-CM1:** `scripts/carry_monitor_eval.py`. It reuses `funding_carry_eval.frame` and
  `simulate` mechanics, has tests, and is committed before the scored run. The smoke run
  prints settlement counts and the number of in-season weeks only, with no return.
- **H-CM2:** `agents/carry_monitor.py` with tests, deployed by PR, with a crontab line added
  with the owner's approval. Its scorer is added to scoring day before week 52.
