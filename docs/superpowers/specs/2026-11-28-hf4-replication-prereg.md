# Pre-registration: H-F4, do basis and funding still read bearish after 2026-08-29?

Written 2026-11-28, before any data for this window has been fetched. Owner: "ya" (roadmap
item 2, the funding / basis follow-up on fresh data).

## Why

H-F (2026-10-09) found high basis and high funding before *lower* BTC returns, and both
PASSed on 2020 to 2026-08-29:
- basis z168 IC −0.048;
- funding −0.056.

The engine reads basis the other way round. Both faded in 2025–26, and the alt follow-ups
(H-F2/H-F3) were INCONCLUSIVE. That memory set the rule: "any follow-up must be scored on
post-2026-08-29 data". About 90 days of that data now exist, and none of it has been read
for this question.

## Data (fixed now)

- **Symbols:** Binance USDⓈ-M perpetuals BTCUSDT, plus H-F2's five (ETHUSDT, SOLUSDT,
  BNBUSDT, XRPUSDT, DOGEUSDT).
- **Window:** hours 2026-08-30 00:00 to 2026-11-26 23:00 UTC. The last 24h forward return
  completes by 2026-11-27 23:00.
- **Fetched from 2026-08-23** so the first hour of the window has a full 168h z-score. The
  warm-up hours feed only the z-score, never an IC.
- **Fields, definitions and timing are exactly H-F's** (`scripts/hist_futures_ic.load`):
  - `basis_pct` = (mark close − index close) / index close × 100;
  - `funding_rate` = the latest settled rate at the kline's close;
  - the trailing 168h z-score, with ≥ 120 valid hours;
  - the forward return log(close[t+24] / close[t]).
- **The fetch:** `scripts/fetch_futures_history.py --start/--end` on the VPS (Binance is
  blocked from the workstation), into `/tmp`, then copied. It reads public endpoints only and
  touches nothing of the bot.

## Statistic

- **Per symbol:** the Spearman IC of z(field) at t against the forward 24h return.
- **Pooled:** the mean of the six symbols' ICs.
- **Interval:** a 90% moving-block bootstrap over a calendar shared by every symbol (block
  168h, 2,000 resamples, seed 2026). One resample draws the same hours for all symbols.

## Hypotheses (sign fixed now: negative, as H-F found)

For each field in {basis_pct, funding_rate}:
- **PASS:** pooled IC < 0, the CI's upper bound < 0, and IC < 0 in at least 4 of 6 symbols.
- **FAIL:** pooled IC ≥ 0.
- **INCONCLUSIVE:** anything else.

**Power, stated now.** About 2,130 hours give only about 12 independent 168h blocks. The CI
will be wide, roughly ±0.10 or more. A true IC at H-F's size (−0.05) would most likely come
out INCONCLUSIVE. A PASS here would mean the effect is larger now, not merely alive.

## What each verdict licenses

- **PASS:** strengthens the run-6 design input "read high basis and funding as bearish".
  Turning it into a condition still needs its own test against a count-matched random
  baseline.
- **FAIL:** the H-F effect is not visible after August. Drop it from run-6 design input,
  apart from neutralising the engine's backwards bullish-basis reading, which H-F already
  supports.
- **INCONCLUSIVE:** no change.

## Reported, never criteria

- per-symbol ICs;
- taker_ratio ICs;
- quintile means;
- 4h and 12h horizons.

## Instrument

- `scripts/fetch_futures_history.py` gains `--start/--end`; its defaults stay H-F's window.
- `scripts/hf4_replication.py` reuses `hist_futures_ic.load` with this window.

Tests are in `test_pipelines.py`, and everything is committed before the fetch.
