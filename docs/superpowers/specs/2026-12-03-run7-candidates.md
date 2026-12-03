# Run 7 candidates from the 2026-12-03 crash (notes, not decisions)

Written 2026-12-03, after BTC fell about 12% in 24 hours. **Nothing in run 6 changes.** Each
item needs the owner's decision, and a pre-registration if it claims profit.

## What happened

- **#26 futures SELL** (entry $60,396) hit TP1 and then TP2 at $55,928 on 2026-12-03 08:01
  UTC: **WIN +6.54%**.
- **The next five SELL signals (09:01–13:01 UTC) were all blocked,** while BTC kept falling
  to about $51,400:
  - `reentry_first` (2): the entry was "worse" than the last short's $60,396, and confidence
    did not rise.
  - `aggregate_risk` (3): 8.4–9.3% against the 8% cap, **with no position open**.

## Candidate 1: size down instead of blocking (`aggregate_risk`)

- **What the gate actually measures.** `run_bot._calc_aggregate_risk` sums
  `|entry − stop| / entry` over open positions plus the new one, at `size_factor` 1.0. With no
  position open, it is **the new stop's distance in percent**.
- **So it is a volatility cutoff.** When ATR spikes, the stop (after
  `stop_distance_mult`) passes 8%, and the bot does not trade at all.
- **The candidate:** open at `size_factor = min(1, 8% / stop%)`, so the risk stays at the cap
  and the trade still happens.
- **It is a design decision for yielding data,** not a profit claim. Paper P&L would need to
  be read as size-weighted.

## Candidate 2: the re-entry anchor after a win (`reentry_first`)

- **The known lockout pattern** (memory: re-entry lockout): a winning position blocks
  same-direction entries at "worse" prices in the trend it caught.
- **Candidate:** after a **win**, don't anchor to its entry, or anchor to its exit price.
- It needs its own test against the blocked signals' outcomes.

## Evidence to collect first (read-only)

- **On 2026-12-06,** when 72h have passed, record each blocked signal's outcome under the
  bot's own levels. That is 5 signals, so it is a lead only.
- **Over run 6:** how often `aggregate_risk` blocked with no position open, and in what ATR
  regime.
