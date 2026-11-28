# Pre-registration: run 6 engine changes (H-R6), and what run 6's own cycles will test

Written 2026-11-28, before any run-6 cycle exists, and before any variant below has been
scored on any data. Owner: "oke siapkan prereg perbaikan engine run 6".

## Where the evidence stands (closed tests, never re-tested)

| input | test | finding |
|---|---|---|
| S&P 500, condition 10 | H-MK (2026-11-28) | **WRONG-WAY**. IC −0.035 in 2018–22 and −0.062 in 2023–26, CI [−0.115, −0.015]. After S&P-down days BTC runs +0.36 pp above the mean, and the engine adds to SELL then. |
| F&G ≥ 80 → SELL +1.5 | H-FG2 (2026-11-19) | Greed comes before *better* returns: ≥ 70 is +0.69 pp with the CI above 0, and ≥ 80 is +2.20 pp (descriptive). The bonus bets the wrong way, on the same evidence that removed the ≥ 70 BUY penalty. |
| DXY, part of condition 9 | H-MK | INCONCLUSIVE: the sign flips between periods. |
| gold, in `gold_vix` | H-MK | INCONCLUSIVE: about 0. |
| basis | H-F, H-F4 | Already disabled since 2026-10-15. H-F4 shows no signal after August. No change. |
| F&G fear leg | H-FG1 | INCONCLUSIVE, kept by the owner. No change. |

## Part A: base engine changes for run 6 (design decisions, no profit claim)

These remove inputs measured to point the wrong way. They ship when run 6 starts. Neither
claims that the bot will make money.

**A1. S&P gets its own checkpoint, then is disabled.**
- The S&P block moves out of the `market_structure` checkpoint, after it, with its own
  `_mark('sp500')`. Scores are additive, and only funding and L/S interact (the tie-break),
  so the move changes no total.
  - A guard test asserts that every pre-move signal scores the same with `sp500` enabled.
- **CONDITION_MAX:**
  - `market_structure` goes (3.00, 4.75) → (2.50, 3.75);
  - a new `sp500` row is (0.50, 1.00).
- `"sp500"` joins `DISABLED_CONDITIONS`. Its would-be contribution keeps a live record in
  `cycle_log.disabled_contributions`.
- **The ceilings follow:** futures 24.25 → 23.25 and spot 21.75 → 21.25. Thresholds are
  fractions of the ceiling, so the bar drops with them (CLAUDE.md, Signal scoring).

**A2. The extreme-greed SELL bonus is removed.**
`integrate_news_with_signal` no longer adds +1.5 to a SELL at F&G ≥ 80. The extreme-fear BUY
bonus and the fear SELL penalty stay (H-FG1, the owner's decision).

**A3. DXY and gold stay as they are.** INCONCLUSIVE is not wrong-way, and Part B tests
neutralising them.

## Part B: live variants on run 6 (logged every cycle, never traded)

`signals/variants.py` gains three variants. Each goes through the same engine and news
overlay, per its existing contract.

| variant | what it rewrites |
|---|---|
| `run5_sp500` | S&P enabled with the run-5 reading (the run-6 disabled set minus `sp500`) |
| `sp500_flip` | S&P enabled, its bias inverted (BULLISH ↔ BEARISH) |
| `no_dxy_gold` | the base, with the DXY bias set NEUTRAL and gold's change set to 0 (VIX untouched) |

This needs `score_variants` to accept a per-variant `disabled` override and a bias rewrite,
built test-first.

### Window and statistics (as H-VR, `run4b_eval` / `live_ic`)

- **Data:** run-6 futures cycles from the first full hour after run 6's `started_at`, whose
  24h return completes within **60 days**.
- **Statistic:** the Spearman IC of each book's net score (buy − sell) against the forward
  24h return. Paired differences use the same resampled rows, with moving 24h blocks, 2,000
  resamples, seed 2026, and a 90% interval. The one-sided p is the share of resampled
  differences ≤ 0.
- **Power guard:** 1,000 cycles with every input present.
- **Health:** the window is discarded (INCONCLUSIVE) if more than 5% of cycles lack variants
  or more than 10% have a funding placeholder.

### Hypotheses (Holm over the three, one-sided α 0.05)

| test | difference | PASS licenses |
|---|---|---|
| **H-R6-N**, neutralising S&P helped | IC(base) − IC(`run5_sp500`) > 0 | keep A1 |
| **H-R6-S**, flipping beats neutral | IC(`sp500_flip`) − IC(base) > 0 | pre-register the flip for run 7 |
| **H-R6-DG**, dropping DXY and gold helps | IC(`no_dxy_gold`) − IC(base) > 0 | neutralise both in run 7 |

- **PASS:** the difference is > 0 and Holm rejects it.
- **FAIL:** the difference is ≤ 0.
- **INCONCLUSIVE:** anything else.

A FAIL on H-R6-N does not by itself restore S&P. H-MK's 9-year evidence outweighs 60 days.
It is reported and goes to the owner.

### Reported, never criteria

- each book's own IC;
- trades per book when replayed under the bot's exits (`scripts/variant_books.py`);
- how often F&G ≥ 80 coincided with a SELL, which is what A2 changed.

## When run 6 may start

A restart that changes signals ends these windows (their own preregs):
- **H-VG:** the window ends at 2027-02-18 17:57 UTC; a restart before that scores H-VG on the
  opinions before it, under its power guard.
- **H-VR/H-BS:** the window ends 2027-01-16 / 01-19.

**The earliest clean start is 2027-02-18 18:00 UTC.** Starting earlier is the owner's call,
recorded in `PAPER_RUN.md` with what it truncates. H-MA (the scanner) and H-DR (the archive)
do not depend on the bot and are unaffected.

## What this does not claim

The engine's entry has tested no better than random (2026-09-24), and that holds for every
component (STEP 1). Removing wrong-way inputs makes it less wrong. It does not make it
profitable. The route to profit remains H-MA and whatever a passing test licenses.

## Instrument (to build before run 6 starts, test-first)

- the engine split and `CONDITION_MAX` rows (A1), with a guard test that totals are unchanged
  when enabled;
- the A2 change, with a test;
- the three variants and the `score_variants` override, with tests;
- `scripts/run6_eval.py`, reusing `run4b_eval` and `live_ic`;
- a scoring-day entry keyed on run 6's `started_at` + 60 days.

All of it is on `develop`, and none of it is deployed while run 5 is live.

## Addendum 2026-11-28b: start now, and a run-scoped breaker (owner: "oke mulai sekarang, run 6 baru")

- **When:** run 6 starts at the next bot restart after this ships, not on 2027-02-18. The
  owner chose a new run, so the demo account restarts at $1,000. Open position #24 (futures
  SELL $59,217) is carried as run 5's and runs out on its own levels.
- **What it truncates, per those preregs:** H-VG's and H-VR/H-BS's windows restart at run 6's
  `started_at`. Each had about 8 days. Their addenda carry the new dates.
- **A4, design decision: the circuit breaker counts only this run's positions.**
  `trading.history.get_drawdown(mode, since=started_at)`. It used to read the all-time
  curve, where futures sat at 7.7% of its 15% limit. Earlier runs' losses would have blocked
  run 6's entries after two losses. The daily-loss limit is unchanged (it is per UTC day).
- The ceilings and thresholds are as stated in A1: futures 23.25 / 4.56 and spot 21.25 /
  4.06. Both are base values, which the adaptive controller then moves.
