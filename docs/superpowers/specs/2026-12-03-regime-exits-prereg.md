# Pre-registration: H-EXR, does an exit rule chosen by market regime make random entries profitable?

Written 2026-12-03, before any regime-split figure exists. Owner: "ya siapkan" (TP/SL that
adapt to market conditions). No live process changes.

## Why

- **H-EX** (`2026-11-28-exit-rules-results.md`) found that no single exit rule makes random
  entries profitable on the 9 scanner coins (2024–2025).
- **The owner asks whether TP/SL that adapt to conditions would.** Today's levels adapt to
  volatility through the ATR unit, but the multipliers are the same in every regime.
- **What theory and the literature say:**
  - **Kaminski & Lo (2014):** exits can add value only where returns persist (momentum or
    regime persistence).
  - **The usual practitioner claim:** in trending markets a trailing stop "lets profits run",
    and in ranging markets a near target "takes what the range gives".
  - **The evidence for that claim is thin** (search 2026-12-03). H-EX averaged over regimes,
    so a rule that works in one regime and loses in another would look like nothing.
- **This test asks:** inside one regime, does a rule win?

## Data

- **Coins:** the 9 scanner coins, as H-EX: BTC, ETH, SOL, BNB, XRP, DOGE, ADA, LINK, AVAX.
- **Bars:** Binance spot 1h, fetched as H-EX does (`signals.ohlcv._fetch_ohlcv_range`), from
  2021-10-01 for warm-up.
- **Discovery:** calendar 2024 and 2025, 18 cells (coin × year). H-EX used these years, but
  only for unconditional means. No figure was ever split by regime.
- **Confirmation:** calendar **2022 and 2023**, 18 cells. **No exit test here has ever looked
  at them.** Confirming backwards in time is out of sample all the same; 2022 is a bear
  year and 2023 a recovery, regimes that 2024–2025 do not repeat.
- **2026 is excluded:** H-EX printed its unconditional figures, so it is neither discovery
  nor confirmation here.

## Entries and mechanics: exactly H-EX's

- **When:** each coin at the close of every 00:00, 08:00 and 16:00 UTC bar, in **both
  directions**, LONG and SHORT, as two separate trades.
  - The pair cancels the market's drift.
  - A symmetric rule (stop = target) nets exactly −cost on the pair, in any regime. Only
    asymmetric rules can win.
- **Unit:** A = ATR(14) on the 1h bars ending at the entry × √24.
- **Execution:** the same as H-EX:
  - levels fill at their price, and the stop is checked first within a bar;
  - a trailing stop moves at bar closes and never loosens;
  - a time exit fills at the close;
  - the round trip costs 0.20 pp.
- **Reuse:** the simulation is `exit_rules_eval.simulate`.

## Regimes (fixed now, measured at the entry, closed bars only)

- **Trend, from ADX(14) on 4h bars** (resampled from the 1h bars, the last complete 4h bar
  at the entry). Wilder's usual bands:
  - **TREND:** ADX ≥ 25.
  - **RANGE:** ADX < 20.
  - Between them, no trend label.
- **Volatility, from ATR(14) of the 1h bars at the entry, over the median of the same ATR
  across the previous 720 hours (30 days):**
  - **VOL_HIGH:** ratio > 1.25.
  - **VOL_LOW:** ratio < 0.80.
  - Between them, no volatility label.

That makes four regimes: TREND, RANGE, VOL_HIGH and VOL_LOW. A trade can carry one trend
label and one volatility label.

## Rules (fixed set, nothing added later)

H-EX's six, plus two **reversion** rules, because H-EX had none (a near target with a far
stop is the "range" rule practitioners describe):

| id | stop | target | trailing | max hold |
|---|---|---|---|---|
| E0 | 1.5 A | 3 A | — | 24h |
| E1 | 1.5 A | 1.5 A | — | 24h |
| E2 | 1 A | 1 A | — | 24h |
| E3 | — | — | — | 24h |
| E4 | 1.5 A | — | 1.5 A | 72h |
| E5 | 2 A | — | 2 A | 168h |
| M1 | 1.5 A | 0.75 A | — | 24h |
| M2 | 2 A | 1 A | — | 24h |

## Statistic

- **Per regime and rule:** the cell mean of net P&L over that regime's trades, both
  directions.
- **Cell eligibility:** a cell counts for a regime only with at least 60 entries (120 trades)
  in it.
- **Inference:** runs over cells (discovery) and over days (confirmation), never over
  trades.

## H-EXR-1: discovery (2024–2025)

For each regime:
- **A rule qualifies** when the regime has at least 12 eligible cells and the rule's cell
  mean is > 0 in at least ⅔ of them (rounded up).
- **The selected rule** for that regime is the qualifying rule with the highest pooled mean.
- **No rule qualifies:** that regime FAILS, and its confirmation does not run.

## H-EXR-2: confirmation (2022–2023), each selected regime-rule pair

Let k be the number of pairs selected in discovery, at most 4. **PASS needs all three:**
1. a pooled mean > 0;
2. the lower bound of a one-sided (1 − 0.05/k) moving-block bootstrap interval over the daily
   mean across coins > 0 (Bonferroni over the k pairs; block 7 days, 5,000 draws, seed 2026);
3. a cell mean > 0 in at least ⅔ of the eligible cells.

Anything else is **FAIL**.

## What each verdict licenses

- **PASS for a regime:** an exit rule extracts profit from random entries in that regime,
  out of sample. That is an edge usable behind any entry.
  - It licenses a prereg of a regime-switching exit for the scanner books. That would be a
    new window, since the model sees the levels.
  - It also licenses a forward test on live data. It is still not money.
- **FAIL everywhere:** conditioning the exit on regime does not rescue exits. TP/SL stay
  volatility-scaled only (E2), and the answer to "dynamic TP/SL" is measured, not assumed.

## Reported, never criteria

- every rule's cell means in every regime and both periods;
- outcome shares and mean hold per regime;
- LONG and SHORT separately;
- the regime shares (how often each label occurs, per coin and year);
- a composite "switch" rule (TREND → its best, RANGE → its best, else E2), described only.

## Discipline and instrument

- **Instrument:** `scripts/regime_exits_eval.py` with tests in `test_pipelines.py`,
  committed before the first scored run.
- **Smoke run first:** regime label counts per cell only, no P&L.
- **Where it runs:** offline, on the workstation. The VPS is not touched.
