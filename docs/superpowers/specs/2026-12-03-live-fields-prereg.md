# Pre-registration: H-LV, do the untested live-only fields predict BTC's next 24h?

Written 2026-12-03, before any IC on `cycle_log` rows stamped on or after 2026-11-17 has been
computed for these fields. Owner: "oke siapkan prereg data live". Nothing in run 6 changes.

## Which live fields are left

The live bot logs about 37 fields per hourly cycle. Most of them already have a test:

| field | test | status |
|---|---|---|
| `basis_pct`, `funding_rate` | H-L1 (run 3), H-F4 | H-L1 PASS, then H-F4 INCONCLUSIVE |
| `ls_ratio`, L/S stats, taker, OI on alts | H-L2, H-D, H-DR | H-DR scores 2027-02-06 |
| `dxy`, `sp500`, `vix`, `gold` | H-MK | closed 2026-11-28 |
| `fear_greed` | H-FG, H-FG2 | closed |
| the engine's net score and variants | H-V1, H-VR/H-BS, H-R6 | scored later |
| **`stablecoin_b`** (condition 11, 0.75) | **never** | lead only |
| **`oi_change`** BTC (condition 13, 0.5) | **never** for BTC | lead only |
| **`btc_dom`** (condition 12, 0.75) | **never** | lead only |
| `news_sentiment` | never | **not testable**, see below |

**The leads come from the run-3 window** (2026-10-09 to 2026-11-16, 891 cycles). They were
printed as a descriptive table, never a criterion
(`2026-11-16-run3-futures-results-run/H-L.txt`):

| field | IC vs forward 24h | 90% CI |
|---|---|---|
| `stablecoin_b` (level) | +0.282 | [+0.071, +0.472] |
| `oi_change` | +0.078 | [+0.017, +0.133] |
| `btc_dom` (level) | −0.155 | [−0.313, +0.036] |

Twelve fields were printed, so one or two CIs clearing zero is what chance alone gives. The
run-1+2 exploratory scan used the same fields. **Every cycle up to 2026-11-16 is therefore
design data and is never scored here.**

**Levels are not tested.** `stablecoin_b` and `btc_dom` are levels of slowly trending
series. Over a few weeks, a level's IC mostly says whether returns drifted over time. So the
+0.28 is most likely a trend artifact. The engine itself reads both as **changes** (cycle
to cycle, ±0.5 band), and changes are what is tested here. Levels are reported only.

**`news_sentiment` is excluded.** A health check on 2026-11-17 to 2026-12-02 (counts only)
found 370 of 380 futures cycles BEARISH and 10 NEUTRAL, with no BULLISH at all. Fear & Greed
makes up half of it, so it is nearly constant in a fearful market and cannot rank anything.

## Data (fixed now)

- **Rows:** `cycle_log`, futures mode, on the VPS database (scored on a pulled copy).
- **Window:** cycles stamped from **2026-11-17 00:00 UTC** whose forward 24h return
  completes by **2027-02-15 00:00 UTC**, about 90 days and about 2,150 cycles.
- **No overlap with the design data:** the last row in `H-L.txt` is 2026-11-16 15:00.
- **Forward return:** r = price[t + 24h] / price[t] − 1, from `cycle_log.price` matched by
  timestamp, exactly as `scripts/live_ic.py` computes it. Rows without a cycle 24h later are
  dropped.
- **Placeholders:** a blank or 0 value is a failed fetch. It is dropped per field, as in
  `live_ic.PLACEHOLDERS`.
- **Health (counts only), 2026-11-17 to 2026-12-02:**
  - `stablecoin_b`: 0 blank, 27 distinct values;
  - `btc_dom`: 1 zero, 22 distinct values (one decimal place);
  - `oi_change`: 0 blank, 347 distinct values.

## Features (fixed now)

- **F1, `stable_7d`:** the % change of `stablecoin_b` over the last 168 hours, from the
  latest cycle at or before t − 168h. Stablecoin supply moves over days, and it is stored in
  whole billions, so an hourly change is mostly rounding.
- **F2, `oi_change`:** as logged. It is the engine's own reading of open-interest change.
- **F3, `dom_24h`:** the change in `btc_dom` (percentage points) over the last 24 hours.

## Statistics

- **IC:** Spearman, between the feature and r, over every cycle with both.
- **90% CI and p:** a moving-block bootstrap with **168h blocks**, 2,000 resamples, seed
  2026. F1's 7-day window makes neighbouring cycles share most of their information, and
  shorter blocks would understate that. The same block length is used for all three, for
  one rule.
- **p** is the one-sided share of bootstrap ICs on the wrong side of 0.
- **Power guard:** fewer than 500 cycles with both feature and return makes that test
  INCONCLUSIVE.
- **Holm:** over the two directional tests, at one-sided α 0.05.

## Hypotheses

**Directional, with the engine's own direction:**
- **H-LV1, rising stablecoin supply is bullish (F1, IC > 0).** The engine adds 0.75 to BUY.
- **H-LV2, rising open interest is bullish (F2, IC > 0).** The engine adds 0.5 to BUY.
  This direction also matches the run-3 lead.

Per test:
- **PASS:** IC > 0 and Holm rejects on its p.
- **FAIL:** IC ≤ 0.
- **INCONCLUSIVE:** anything else, or a failed power guard.

**Screen, with no prior direction:**
- **H-LV3, BTC dominance change (F3).** The engine reads rising dominance as bullish. The
  run-3 level lead pointed the other way.
- F3 is a **lead** if its 90% CI excludes 0. That fixes a direction for a later, separate
  prereg and licenses nothing else.

**Power, stated now.** With about 90 days and 168h blocks there are only about 13
independent blocks. A true IC of about +0.15 is needed to PASS reliably. An INCONCLUSIVE is
the expected outcome for a weak effect, and is not a reason to extend the window.

## What each outcome licenses

- **PASS:** that field's condition keeps its place, now with out-of-sample support.
  - Its weight can be re-examined in a run-7 prereg, against a count-matched random
    baseline.
  - It also becomes a candidate scanner input in a separate prereg.
- **FAIL:**
  - A run-7 prereg may disable that condition, as a design decision with no profit claim.
  - Its `_disabled_contributions` record keeps a shadow of it.
- **INCONCLUSIVE:** no change.
- **H-LV3 lead:** a direction for a later prereg, nothing more.

Nothing changes in run 6, whatever the verdict.

## Reported, never criteria

- Level ICs of `stablecoin_b` and `btc_dom`, to show whether the run-3 level lead was a
  trend.
- ICs at 4h and 12h.
- ICs in the first and second halves of the window.
- The spot-mode cycles' ICs for F1 and F3. Spot has no OI.
- Rows, blanks and distinct values per field.

## Discipline

- **No IC, correlation or return figure** for F1 to F3, or for the two levels, is computed
  on any cycle stamped from 2026-11-17 before **2027-02-15 00:00 UTC**. Health counts are
  allowed.
- **Other scorers** that run inside this window, such as `run4b_eval.py`, `run6_eval.py`
  and a `live_ic.py` descriptive table, must not print these fields' ICs for it. If one
  does, that is recorded here, and the affected test becomes INCONCLUSIVE.
- **The instrument** (`scripts/hlv_eval.py`, with tests) is written and committed before
  the scoring date and added to `agents/scoring_day.py`.
- **The fields' logging** (`cycle_log` columns, the stablecoin and dominance fetchers) is
  frozen until scoring. A change to it ends the window at the change.
