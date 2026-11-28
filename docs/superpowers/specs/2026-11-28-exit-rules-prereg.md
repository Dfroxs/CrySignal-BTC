# Pre-registration: H-EX, can an exit rule make random entries profitable?

Written 2026-11-28, before any figure in this document's scope exists. Owner: "oke mulai
nomor 1" (roadmap item 1, exit rules).

## Why

The scanner books ran 21–28 Nov (Opus, v2) with about 210 positions.
- **0 hit the target.** The target sits at 3 × ATR(1h) × √24 from entry, about 16% then.
- **Nearly every position exited at the 24h time cap.**
- The stops that did fire were one squeeze on 23 Nov hitting stacked SHORTs.

The AI picks were about as good as random ones. So the exit rule is a lever that does not
depend on picking skill, and it can be tested on random entries over years of data. There
are many more of those than of real picks.

**The question:** does any exit rule in a small fixed set make random-direction entries
profitable after costs, consistently across coins and periods? Under a pure random walk none
can, and every rule loses its cost. A rule that wins needs trends that persist long enough
for its asymmetry (cut fast, let run) to pay. That would be an edge on its own, usable
behind any entry.

## Data

- **Coins:** the scanner's 9 (BTC, ETH, SOL, BNB, XRP, DOGE, ADA, LINK, AVAX), all fixed.
- **Bars:** Binance spot 1h OHLC through `signals.ohlcv._fetch_ohlcv_range`, a proxy for the
  perps. The two prices track within a few basis points.
- **Discovery:** calendar 2024 and 2025, cells = coin × year, so 18 cells.
- **Confirmation:** 2026-01-01 to 2026-10-31, one cell per coin, so 9 cells. Nothing in this
  study has looked at these months. The run's 2026 experience (November) lies outside them.

## Entries

- **When:** each coin at the close of every 00:00, 08:00 and 16:00 UTC bar, in both
  directions, LONG and SHORT, as two separate trades. Roughly 2 × 1,095 trades per coin-year.
- **The direction pair cancels the market's drift.** A rule cannot win here by being long in
  a bull year. LONG-only and SHORT-only figures are reported, never criteria.
- **The unit `A`:** ATR(14) on the 1h bars ending at the entry, in price, × √24. It is the
  same scale as the books' levels today (`BOOK_ATR_SCALE`).

## Exit rules (fixed set, nothing added later)

| id | stop | target | trailing | max hold |
|---|---|---|---|---|
| E0 (current books) | 1.5 A | 3 A | none | 24 h |
| E1 | 1.5 A | 1.5 A | none | 24 h |
| E2 | 1 A | 1 A | none | 24 h |
| E3 | none | none | none | 24 h (time only) |
| E4 | 1.5 A initial | none | 1.5 A behind the best close since entry | 72 h |
| E5 | 2 A initial | none | 2 A behind the best close since entry | 168 h |

**Mechanics, identical for every rule:**
- Levels are checked against each bar's high and low, from the first bar after entry.
- A level is filled exactly at its price. Within one bar, a stop is checked before a target,
  so a bar touching both counts as the stop, as in the books today.
- A trailing stop moves only at a bar close and never loosens. A move counts from the next
  bar.
- A time exit fills at the close of the bar `max hold` hours after entry.
- Every trade pays a 0.20 pp round trip, the futures cost the books use.
- A trade whose exit would fall after the last bar of its period is dropped and counted.

## Statistic

- **Per trade:** net P&L in percent.
- **Per cell:** the mean over all its trades, both directions.
- Trades in one coin overlap in time, so inference runs over cells (discovery) or over days
  (confirmation), never over trades.

## H-EX-1: discovery (2024–2025, 18 cells)

- **Qualifies:** a rule whose cell mean is > 0 in at least **12 of 18** cells.
- **The selected rule:** among qualifying rules, the one with the highest pooled mean.
- **No rule qualifies:** H-EX **FAIL**. No exit rule in this set makes random entries
  profitable. Confirmation does not run, and the books keep E0.

## H-EX-2: confirmation (2026-01 to 2026-10, 9 cells), the selected rule only

**PASS needs all three:**
1. a pooled mean > 0;
2. a positive lower bound of the 90% moving-block bootstrap CI over the daily mean across
   coins (block 7, 5,000 draws, seed 2026);
3. a cell mean > 0 in at least **6 of 9** coins.

Anything else is **FAIL**.

## What each verdict licenses

- **PASS:** the scanner books switch to the selected rule. This is a recorded design change,
  in an addendum to the multi-arm prereg.
  - If it is written before `ARMS_FROM`, it applies from the window's first bar.
  - After that, it waits for the next window.

  PASS also licenses pre-registering an exit-rule overlay test on the BTC bot. It is not
  money.
- **FAIL:** the books keep E0, and the exit rule is not the route to profit.

There is no profit claim either way. H-EX says whether exits alone extract trend from
random entries, not that any strategy is profitable.

## Reported, never criteria

- every rule's cell means in all 27 cells;
- outcome shares (stop / target / trail / time);
- the mean hold;
- LONG and SHORT separately;
- by coin;
- the logged scanner picks (every arm, 2026-11-16 onward) replayed under every rule, as a
  description of what the books would have done.

## Instrument

`scripts/exit_rules_eval.py`, tests in `test_pipelines.py`. Both are committed before the
first run. The run is offline, on a workstation. The VPS is not touched.
