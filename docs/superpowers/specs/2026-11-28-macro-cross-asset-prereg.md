# Pre-registration: H-MK, do DXY, S&P 500, gold and VIX predict BTC?

Written 2026-11-28, before any figure in this scope exists. Owner: "oke lanjut nomor 2"
(roadmap item 2, the data the backtest never sees).

## Why

The BTC bot scores four cross-asset inputs:
- condition 9: DXY;
- condition 10: S&P 500;
- `gold_vix`: gold and VIX.

`backtest.py` scores all of them NEUTRAL, so none has ever been tested. The entry results
doc (2026-09-24) says they have "no historical source". That is wrong: Yahoo serves daily
history for all four back to 2018 and earlier.

Fear & Greed was tested separately (H-FG, 2026-11-19). Stablecoin supply and BTC dominance
have no free long history, so they stay untested and are out of scope.

## How the engine reads them (the expected sign)

| feature | definition | engine reading | expected IC with BTC forward return |
|---|---|---|---|
| `dxy_chg` | DX-Y.NYB daily close % change | falling DXY → BUY (weak USD) | **negative** |
| `spx_chg` | ^GSPC daily close % change | rising S&P → BUY (risk-on) | **positive** |
| `gold_chg` | GC=F daily close % change | gold up → SELL (safe haven) | **negative** |
| `vix_chg` | ^VIX daily close % change | VIX spike → BUY (contrarian) | **positive** |

`vix_level`, the ^VIX close, is not used by the engine. It is reported, never a criterion.

## Data and timing

- **Cross-asset:** Yahoo chart API, daily. Changes are taken between consecutive trading days
  of each series. A day without a print (weekend, holiday) carries no observation.
- **BTC:** Binance spot BTC/USDT daily bars (00:00 UTC open).
- **Timing:** a US close on trading day D prints by 22:00 UTC on D. The forward return starts
  at the open of BTC's next UTC day:
  - 24h is D+1 open to D+1 close (the criterion);
  - 72h is D+1 open to D+3 close (reported).

  No feature uses a price later than its stamp.
- **Discovery:** trading days 2018-01-01 to 2022-12-31.
- **Confirmation:** 2023-01-01 to 2026-11-20, the last day whose 72h return is complete.

## Statistics

- **Spearman IC:** per feature and per period, between the feature and the 24h forward return.
- **90% CI:** a moving-block bootstrap over trading days (block 10, 5,000 resamples, seed 2026).
- **One-sided p:** the share of bootstrap ICs on the wrong side of 0 (the sign above).
  Computed on confirmation only.

## Criteria per feature

- **PASS needs all three:**
  1. the discovery IC has the engine's sign;
  2. the confirmation IC has the engine's sign;
  3. Holm (one-sided α 0.05 over the 4 features) rejects in confirmation.
- **WRONG-WAY:** the confirmation IC has the opposite sign, and its CI excludes 0 on that
  side.
- **FAIL:** the confirmation IC is opposite to the engine's sign (CI not excluding 0).
- **INCONCLUSIVE:** anything else.

## What each verdict licenses (the BTC bot; any change ships between runs)

- **PASS:** the condition stays as it is. Re-weighting it is a separate test.
- **WRONG-WAY:** pre-register flipping the condition's sign for the next run. Do not flip it
  directly.
- **FAIL or INCONCLUSIVE:** the condition is a candidate to neutralise. That is an owner
  decision, as with H-FG.

There is no profit claim either way.

## Reported, never criteria

- ICs at 72h;
- `vix_level`;
- quintile means of the forward return;
- the engine's own thresholded events (DXY ±0.3%, S&P ±0.5%, gold ±0.5%, VIX +3%), each as
  the mean forward return on event days minus the all-days mean;
- yearly ICs.

## Instrument

`scripts/macro_cross_asset_ic.py`, tests in `test_pipelines.py`. Both are committed before
the first run. Offline, on a workstation.

## Correction 2026-11-28, before any run

The S&P event threshold in "Reported" was written as ±0.3%. The engine uses ±0.5%
(`signals/market_data.py`). This affects a reported item only, and no figure existed.
