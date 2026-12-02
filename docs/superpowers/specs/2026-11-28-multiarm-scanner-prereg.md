# Pre-registration: H-MA, four AI configurations against a random coin

Written 2026-11-28, before any v3 cycle and before any call with these four configurations.

**Owner's decisions:**
- "tidak ada anggaran maksimum. prioritasku menghasilkan profit": no cost cap;
- "aku tidak menyuruh kamu adil": pick for profit, not for a fair comparison;
- the models, chosen by the owner: Claude Opus 5.5, and Gemini 3.8 Flash for being Stable;
- 4 AI arms plus random.

**What this supersedes:** for v3 cycles, H-MA supersedes H-SC (`2026-11-17-claude-scanner-prereg.md`)
and H-SC3/H-SC4 (`2026-11-28-gemini-scanner-prereg.md`). None of them has any v3 data. H-SC2
stays stopped.

## Arms

All five arms see the v3 prompt, identical apart from each arm's own OPEN POSITIONS. They
run on the same bar, at the cron's :05.

| key | database | model | effort |
|---|---|---|---|
| claude_low | `scanner.db` | `claude-opus-5-5` | `output_config.effort` low |
| claude_high | `scanner_claude_high.db` | `claude-opus-5-5` | high |
| gemini_low | `scanner_gemini.db` | `gemini-3.8-flash` | `thinking_level` low |
| gemini_high | `scanner_gemini_high.db` | `gemini-3.8-flash` | high |
| random | `scanner_random.db` | none | deals claude_low's picks (count, sides, confidences) to random coins |

- Models are constants in `agents.scanner.ARMS`. There is no `.env` override, so a host
  setting can never split a test silently.
- A model change is a new test, written as an addendum before it ships.
- If Google retires `gemini-3.8-flash`, its arms stop and their tests are INCONCLUSIVE.

Each AI arm has its own futures and spot demo books of $1,000 under the existing rules. The
books are reported only, never criteria: they depend on overlapping exits.

## Phase 0: trial (health only, never scored)

While `agents.scanner.ARMS_FROM` is None, every arm, random included, writes to the trial
twin of its database (`<name>_trial.db`). Trial picks and positions are never scored and
never enter a balance.

After at least 24 trial cycles per arm, these health gates are read per arm, and nothing
else:

| gate | pass |
|---|---|
| error share (incl. unparsed replies) | ≤ 5% |
| latency | median ≤ 60 s, max ≤ 300 s |

Cost has no gate (owner: no cap). It is measured and reported.

- **Every arm passes:** `ARMS_FROM` and `WINDOW_FROM` are set to the next 00:00 UTC, in a
  commit and an addendum written before that midnight.
- **An arm fails:** that arm is dropped, in an addendum, and the window starts for the rest.
  Returns are never looked at.

## Unit, statistics, window

- **Window:** v3 cycles with `bar_close >= ARMS_FROM`, scored once at ARMS_FROM + 90 days
  (scoring day, `scripts/multiarm_eval.py`).
- **Per pick** (direction d = +1 LONG, −1 SHORT; r = 24h close-to-close return; m = the
  universe mean of r):
  - `excess = d × (r − m)`;
  - `net = d × r − 0.20`, the futures round-trip cost.
- **Per UTC day:** the mean over that day's picks.
- **Inference:** a moving-block bootstrap over days (block 7, 5,000 draws, seed 2026). The
  one-sided p is the share of bootstrap means ≤ 0.
- **Eligibility per arm:**
  - ≥ 90 days and ≥ 300 picks;
  - error share ≤ 20% over the window.

  An ineligible test is INCONCLUSIVE and does not enter its family's correction.

## Tests

Each family is Holm-corrected at one-sided α = 0.05.

- **PASS:** Holm rejects the test and its mean is > 0.
- **FAIL:** the mean is ≤ 0.
- **INCONCLUSIVE:** anything else.

| family | tests | statistic |
|---|---|---|
| **H-MA-S** selection | 4 (each arm) | day-mean excess > 0 |
| **H-MA-P** profit | 4 (each arm) | day-mean net > 0, i.e. it made money after costs over a 24h hold |
| **H-MA-T** thinking | 2 (Claude, Gemini) | paired day difference, high − low, > 0 (≥ 60 paired days) |
| **H-MA-C** consensus | 1 | see below |

**H-MA-C, consensus.** A consensus pick is claude_high and gemini_high picking the same bar,
the same coin and the same side, both cycles error-free.
- **PASS needs both:**
  - the day-mean excess is > 0 at p ≤ 0.05;
  - on those days it beats claude_high's own day mean.
- **Minimum:** ≥ 60 days and ≥ 100 consensus picks.

The profit family is the owner's question, and it includes the market's direction. A PASS
there with a FAIL in selection would mean the model rode a trend, not that it picked coins.
Both are reported.

## Reported, never criteria

- every book's balance, profit factor and drawdown;
- LONG and SHORT split;
- 4h and 72h horizons;
- confidence terciles;
- agreement rates between arms;
- tokens and dollars per arm;
- latency.

## A 1-month checkpoint

About 30 days in, a report covers health, cost, agreement and books per arm. It decides
nothing. Error share above 20% over 7 days stops that arm.

## What each verdict licenses

- **A PASS in H-MA-P and H-MA-S for an arm:** pre-registering a paper book driven by that
  arm alone, with fixed sizing, on fresh days. Then, only if that also passes, the owner
  decides about small real money.
- **H-MA-C PASS:** the same, for a book driven by consensus picks.
- **H-MA-T:** decides which effort the next tests use. It licenses nothing else.
- **FAIL or INCONCLUSIVE:** no change. A new model or prompt is a new test.

## Instrument

- `agents/scanner.py`: `ARMS`, `ARMS_FROM`, `arm_db`, `active_db_names`.
- `agents/llm.py`: `ask(effort=...)`.
- `scripts/multiarm_eval.py`: `block_p`, `holm`, `score`.
- Scoring day entry H-MA. H-SCD now runs after H-MA, on claude_low.
- The alarm and the ops report watch only the databases the cron currently writes.
- The dashboard shows all five accounts.

All of this is committed before the first call with these configurations.

## Addendum 2026-11-29: scored on counts, not on day 90 (written in the trial, before ARMS_FROM)

**The flaw.** Read in the trial, before any window existed:
- this prereg scored H-MA at ARMS_FROM + 90 days;
- it also required ≥ 90 UTC days carrying a pick per arm;
- inside a 90-day window, that means every single day must hold a pick.

The trial shows Claude low and Gemini high picking in about 14% of cycles, about 3 picks a
day. One empty day would make an arm INCONCLUSIVE by construction. The design error was found
from pick rates only. No return was looked at.

**The fix:**
- **When:** H-MA is scored once, at the first scoring day on which **every** AI arm has
  ≥ 90 UTC days carrying a LONG/SHORT pick and ≥ 300 such picks (the eligibility counts
  above), or at **ARMS_FROM + 180 days**, whichever comes first. The counts are the
  dashboard's `_v2_days`, error-free cycles of the current prompt from `WINDOW_FROM`.
- **Window:** every cycle from ARMS_FROM up to the scoring run whose 24h return is complete.
- **Eligibility per arm is unchanged** (90 days, 300 picks, error share ≤ 20%). An arm short
  of it on the scoring date is INCONCLUSIVE and leaves its Holm family, as before.
- **Unchanged:** every statistic, family, α, Holm, and the consensus and thinking minimums.

The 1-month checkpoint is unchanged.

## Addendum 2026-11-29b: the trial passed, and the window opens 2026-12-01 00:00 UTC (written before it)

**Gates read 2026-11-29 20:06 UTC,** after the 24th trial cycle of every arm (bars 2026-11-28
21:00 to 2026-11-29 20:00). Health only: no return and no position outcome was looked at.

| arm | cycles | errors | latency median / max | cost over the trial |
|---|---|---|---|---|
| claude_low | 24 | 0 | 3.8 / 5.3 s | $0.29 |
| claude_high | 24 | 0 | 4.9 / 9.2 s | $0.44 |
| gemini_low | 24 | 0 | 3.1 / 7.8 s | $0.06 |
| gemini_high | 24 | 0 | 23.6 / 47.7 s | $0.31 |
| random | 24 | 0 | — | $0 |

**Every arm passes,** so none is dropped.

**`ARMS_FROM` and `WINDOW_FROM` are set to 2026-12-01 00:00 UTC, not 2026-11-30.** This
prereg asked for the next 00:00 UTC. That was under four hours away, at 03:00 in the owner's
time zone, and the change only takes effect once the owner has merged and the VPS has pulled.
A deploy after midnight would put the window's first hours into the trial twins. Taking the
following midnight removes the race. The trial simply runs one more day, unscored.

**What follows from the date:**
- The 180-day bound is 2027-05-30.
- The 1-month checkpoint is about 2026-12-31.
- The six AI books and the random book start at $1,000 from 2026-12-01. Every older position
  in the scored databases is carried.

Nothing else changes.

## Addendum 2026-11-29c: both high-effort arms stopped (owner, before ARMS_FROM)

**Owner, 2026-11-29:** "eksekusi yang tidak efektif dan paling bekerja keras". Asked which arms
that means, the owner chose **both high arms**: claude_high and gemini_high.

**Basis: cost and latency only, read from the trial's health table.** No return was looked
at, in the trial or anywhere else.
- **Claude high** is the dearest arm, at $0.44 a day.
- **Gemini high** is the slowest, with a median of 23.6 s, and costs $0.31 a day.
- **Together** they were $0.75 of the trial's $1.10 a day.

**What changes, from ARMS_FROM (2026-12-01 00:00 UTC):**
- **Arms:** claude_low, gemini_low and random. The high arms make no more calls. Their trial
  databases stay as history and in the backups.
- **H-MA-S and H-MA-P:** 2 tests per family, Holm-corrected at one-sided α 0.05. That makes
  the first threshold 0.025 instead of 0.0125.
- **H-MA-T (thinking) and H-MA-C (consensus):** not run, because their arms do not exist.
  They are not FAIL; they were never tested.
- **The scoring condition** ("every AI arm has 90 days with picks and 300 picks") now means
  both remaining arms.

**Unchanged:**
- every statistic, eligibility rule and window date;
- the 180-day bound (2027-05-30);
- the random arm, which still deals claude_low's picks;
- the 1-month checkpoint.

**What a high arm returning would mean:** a new test with its own prereg.

## Addendum 2026-11-29d: prompt v4, a forced ranking, with its own trial (owner, before ARMS_FROM)

**Why: data yield, from pick counts only.** In the v3 trial, Claude low picked 3 of 216
coin-hours, about 3 picks a day, at a mean confidence of 49. At that rate:
- 300 picks takes about 100 days;
- 90 UTC days carrying a pick is unlikely before the 180-day bound;
- so Claude low would very likely end INCONCLUSIVE.

No return was looked at. The owner chose the ranking form (2026-11-29).

**Prompt v4 (`PROMPT_VERSION = "v4"`):**
- **Same inputs** as v3, and the same books and rules.
- **Every hour, the model ranks every fetched coin,** best first, each with a side (LONG or
  SHORT), a confidence and a reason. There is no NONE.
- **Reply:** `{"ranking": [{"coin", "side", "confidence", "reason"}, ...]}`, holding every
  coin exactly once. Anything else is an error row: a missing coin, a repeat, an unknown
  coin, or a bad side or confidence.
- **Picks:** the `TOP_K = 2` coins ranked first. They open book positions and are what every
  H-MA test scores. The other coins are stored as NONE, with their `rank` and `lean`
  (new `scan_picks` columns).
- **Random arm:** it deals Claude low's 2 picks per cycle (count, sides, confidences), as
  before.
- **Expected yield:** about 48 picks a day per arm, so the 300-pick and 90-day counts are
  met at about day 90.

**Trial again.** `ARMS_FROM` is reset to None:
- Every arm writes to its trial twin again.
- **Never scored:** v3 trial cycles, and every v4 trial cycle.
- **The gates are as in phase 0:** ≥ 24 v4 cycles per arm, error share ≤ 5% (an unparsed
  or incomplete ranking counts as an error), and latency median ≤ 60 s, max ≤ 300 s.
- **On a pass:** `ARMS_FROM` and `WINDOW_FROM` are set to the first 00:00 UTC that a
  merged and pulled deploy can reach. This is written in an addendum before that midnight.

**Unchanged:**
- every statistic, family, α and eligibility rule;
- the count-gated scoring with its 180-day bound, which now counts from the new
  `ARMS_FROM`;
- the 1-month checkpoint, measured from the new `ARMS_FROM`.

The arms stay Claude low, Gemini low and random (addendum c).

**Smoke test before the trial (2026-11-29, outside every arm database).**
- **What was run:** one live call per arm, on the VPS, from a throwaway worktree.
- **What it checked:** only that the format holds. No return was looked at.
- **What it found:** Gemini read "best first" as most bullish first, so its strongest
  SHORT came last.
- **The fix:** the prompt now says the ranking is by the position's expected profit on its
  own side, not by direction.
- **Re-run:** both arms returned complete rankings with sides mixed by conviction. Claude
  low cost $0.021 per call (about $0.50 a day) and Gemini low $0.004 (about $0.10 a day).

**Reported, never a criterion:** per arm, the Spearman correlation between the rank, signed
by the lean, and the 24h excess return over all ranked coins. The instrument for it comes
before scoring day.

**Addendum d, notes (2026-11-29, before any v4 trial cycle):**
- **Repeat picks.** A coin can be a pick in consecutive hours. Each pick is scored on its own
  24h return, so picks overlap. The day mean and the 7-day block bootstrap already absorb
  that dependence. Nothing changes.
- **H-SCD** (diagnosis, after H-MA, on claude_low) reads the same v4 picks. Its parts and
  mimics are unchanged: a pick is still a LONG or SHORT on a coin and a bar.

## Addendum 2026-11-30e: the window opens 2026-12-01 00:00 UTC, set at 18 of 24 v4 cycles (owner, before it)

**Health read 2026-11-30 15:33 UTC,** on v4 cycles only (bars 2026-11-29 22:00 to 2026-11-30
15:00). Health only: no return and no position outcome was looked at.

| arm | v4 cycles | errors | latency median / max | cost so far |
|---|---|---|---|---|
| claude_low | 18 | 0 | 6.6 / 8.4 s | $0.40 |
| gemini_low | 18 | 0 | 6.2 / 6.8 s | $0.065 |
| random | 18 | 0 | — | $0 |

Every cycle held 2 picks and 9 ranked rows per AI arm.

**The owner chose 2026-12-01 00:00 UTC and asked to merge now,** before the 24th cycle
(21:00 UTC). Waiting for it would have left a merge window of 04:12 to 07:00 in the owner's
time zone. This departs from addendum d's order ("on a pass, set ..."), and is recorded as
the owner's decision.

**Why it is safe to set early:** `arm_db` routes a cycle by its bar. Every bar before
2026-12-01 00:00 UTC still goes to the trial twins, so nothing before the window changes.

**The 24-cycle gate is still read,** at 2026-11-30 21:12 UTC, with the same criteria:
≥ 24 v4 cycles, error share ≤ 5%, latency median ≤ 60 s and max ≤ 300 s.
- **Every arm passes:** nothing changes.
- **An AI arm fails:** it is dropped from H-MA in an addendum, as phase 0 prescribes. Its
  scored cycles are never scored. If claude_low fails, the random arm (which deals its picks)
  is dropped with it, and H-MA is re-planned in its own addendum.

**`ARMS_FROM` and `WINDOW_FROM` are 2026-12-01 00:00 UTC.** What follows from that date:
- The 180-day bound is 2027-05-30.
- The 1-month checkpoint is about 2026-12-31.
- The AI books and the random book start at $1,000 from 2026-12-01. Every older position
  in the scored databases is carried.

Nothing else changes.

**Addendum e, the 24-cycle gate (read 2026-11-30 22:35 UTC, before the window):** every arm
passes, so none is dropped. The read came late, because the scheduled check on the
workstation paused while the machine slept. The criteria are unchanged.

| arm | v4 cycles | errors | latency median / max | cost over the v4 trial |
|---|---|---|---|---|
| claude_low | 25 | 0 | 6.7 / 9.4 s | $0.565 |
| gemini_low | 25 | 0 | 5.9 / 6.8 s | $0.091 |
| random | 25 | 0 | — | $0 |

## Addendum 2026-12-03f: new book levels (H-EX rule E2), and the window restarts 2026-12-04 00:00 UTC (owner)

**What the owner saw:** every scanner position closed at the 24h cap. In 54 live positions
across the three books since 2026-12-01, none reached its target or its stop. The owner
asked for reachable levels, chose to restart the window, and asked for the levels to be
decided from research data.
- **The read:** outcome counts and level distances only. No pick's return or P&L was
  looked at.

**The levels: rule E2 of H-EX** (`2026-11-28-exit-rules-results.md`): stop 1 × and target 1 ×
the 24h ATR (ATR(1h) × √24), with the 24h cap and stop-first unchanged.
- **Reachable:** on 39,366 historical random-entry trades in these 9 coins, E2 ended at its
  target in 16.1%, at its stop in 16.2% and at 24h in 67.7%. The old levels (1.5 × / 3 ×,
  E0) reached the target in 0.9%.
- **No cost in expectation:** no exit rule in H-EX made money from random entries, in line
  with Kaminski & Lo (2014): under no momentum a stop cannot add expected return. E2's
  pooled net (−0.200 pp) equals the round-trip cost, the same as every symmetric rule. So
  the change buys realism, not profit, and claims none.
- **Why E2 over a new 1:2 rule:** E2 is the only reachable rule with measured outcome shares
  on these coins. An untested ratio would be a choice without data.
- **Reported in H-EX, never a criterion:** E2 lost least on the logged picks of 2026-11-16 to
  28. That is 13 overlapping days, so it is noise and does not motivate this choice.

**Why the window restarts:** the H-MA statistics use the 24h close-to-close return, not the
book exits, so the levels do not enter any test. **But the model is shown its levels.**
`stop_pct` and `target_pct` are columns of its table, and the prompt asks it to rank by
expected profit under them. New levels are a new input, so mixing the two inside one
window would mix two tests. The window restarts:
- **`ARMS_FROM` and `WINDOW_FROM` are 2026-12-04 00:00 UTC.** Bars before it go to the
  trial twins again and are never scored. That includes the 2026-12-01 to 12-03 cycles
  already in the scored databases.
- **The bounds move with it:**
  - the 180-day bound is 2027-06-02;
  - the 1-month checkpoint is about 2027-01-03;
  - H-SCD counts from the same date.
- **Positions:** positions opened before the change keep their old levels. Positions opened
  before 2026-12-04 are carried.
- **No new trial.** The prompt text, models and arms are unchanged; only two numbers per
  row differ. The days until 2026-12-04 run the new levels in the trial twins.

Unchanged: every statistic, family, α, eligibility rule and arm.
