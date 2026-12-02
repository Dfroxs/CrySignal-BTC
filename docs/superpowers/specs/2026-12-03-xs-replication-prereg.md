# Pre-registration: H-XS2 and H-XSL, replicate 3-week cross-sectional momentum on unseen data

Written 2026-12-03, after H-XS (`2026-12-03-cross-sectional-results.md`) and before any
cross-sectional figure on the data below. Owner: "ya siapkan segera". No live trading path
changes.

## Why

H-XS-M, 3-week momentum on the 9 scanner coins, was **INCONCLUSIVE**:
- **Results:** net +1.33 pp/week in 2022–23 and +1.17 pp/week in 2024–25. The confirmation p
  was 0.042, against 0.025 under Holm.
- **Robustness:** every rebalance weekday, 1–3 legs and 1–3 week lookbacks were positive.
- **H-XS's own rule:** that data is closed. The rule is replicated here unchanged, on data H-XS
  never ranked.

**The risk, named now: chasing.** A strategy that looked good on four years is exactly what
regresses on the fifth. That is why nothing below is tuned. The rule, costs and statistic are
H-XS-M's, byte for byte (`scripts/xs_momentum_eval.py`, `TESTS["H-XS-M"]`).

## H-XS2: the 2026 replication (historical, runs now)

- **Rule:** H-XS-M unchanged. Every Monday 00:00 UTC, rank the 9 coins by their 21-day
  return; long the top 2, short the bottom 2, equal weight; hold 7 days. Costs are 0.10 pp
  per leg opened or replaced.
- **Data:** Binance spot 1h bars, daily close = the 23:00 UTC bar's close.
- **Window:** Monday rebalances from **2026-01-05** whose 7-day hold ends by **2026-11-30
  00:00 UTC**. That is about 47 weeks.
  - **H-XS never ranked these weeks.** Its momentum "2026" line had n = 0, because its data
    ended 2026-01-08.
  - The lookback reads December 2025 prices. That is allowed: a lookback is the signal's
    input, not a scored outcome.
- **Statistic:** the mean net pp per week, with a moving-block bootstrap (block 4 weeks,
  5,000 draws, seed 2026). p is the one-sided share of bootstrap means ≤ 0.
- **Verdict (a single test, α 0.05):**
  - **PASS:** mean net > 0 and p ≤ 0.05.
  - **FAIL:** mean net ≤ 0.
  - **INCONCLUSIVE:** otherwise.
- **Power, stated now:** H-XS's weekly spread implies a standard error of about 1.15 pp over
  47 weeks. A true +1.2 pp/week passes only about a quarter of the time (it needs a sample mean above about +1.9). INCONCLUSIVE is
  therefore the likely outcome even if the effect is real, and it is not a FAIL. H-XSL
  exists for that reason.
- **Reported, never criteria:**
  - gross;
  - turnover;
  - both legs separately;
  - the worst 4-week stretch;
  - the 7 rebalance weekdays;
  - 1 to 3 week lookbacks;
  - the pooled 2022–2026 mean;
  - the random baseline (200 draws).

## H-XSL: a forward live arm (runs from the first Monday after deploy)

- **What:** the same rule runs live, every Monday 00:00 UTC.
  - **Recording:** its legs, from the scanner's own bar data, go into a new database,
    `data/xs_forward.db`.
  - **Scoring:** each week is scored from the same close-to-close prices 7 days later.
  - **No trading:** there is no book, no order and no AI.
- **Window:** 26 weeks from the first rebalance.
- **Statistic and verdict:** the same as H-XS2, over the forward weeks.
  - **PASS:** mean net > 0 and p ≤ 0.05.
  - **FAIL:** mean ≤ 0.
  - **INCONCLUSIVE:** otherwise.
- **Combined reading, reported only:** the 2026 historical weeks (H-XS2) plus the forward
  weeks. That pool is never a criterion, because the two are pre-registered separately.

## What the verdicts license

- **H-XS2 PASS and H-XSL not FAIL:** a prereg of momentum as a direction source:
  - as a scanner arm with books, scored against random and the AI arms;
  - or as a direction filter on the AI's picks.

  Still paper, never money, until a forward PASS.
- **H-XSL PASS:** the same license, from forward data alone.
- **Both FAIL:** the momentum lead is closed on these coins.
- **INCONCLUSIVE:** H-XSL keeps running to its 26 weeks. Nothing is extended beyond that.

## Instrument

- **H-XS2:** `scripts/xs_momentum_eval.py --replication` reuses `run`, `boot` and
  `daily_closes` unchanged, with its own bar cache from 2025-11-01. A smoke run comes first
  (rebalance counts only).
- **H-XSL:** a small weekly job (`agents/xs_forward.py`) with tests, committed and deployed
  by PR before its first Monday. Its verdict script runs on scoring day after week 26.
