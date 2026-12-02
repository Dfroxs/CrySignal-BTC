# Pre-registration: H-XP, does an exit rule improve the AI's picks, beyond what it does to random picks?

Written 2026-12-03, before any pick of the H-MA window (from 2026-12-04 00:00 UTC) exists.
Owner: "keduanya dikerjakan" (option 2: an exit study on the AI's picks). Nothing in any live
process changes.

## Why

- **H-EX** (`2026-11-28-exit-rules-results.md`) asked whether an exit rule makes **random
  entries** profitable on the 9 scanner coins. No rule did, and the trailing rules' gains
  were the market's direction.
- **Theory agrees.** Kaminski & Lo (2014) show that under a random walk a stop-loss cannot
  add expected return; it adds value only with momentum or regime persistence. Random
  entries carry neither by construction.
- **The gap:** **an entry with information may behave differently.** If the AI's picks tend
  to keep moving in the picked direction, a trailing exit could capture more than a 24h
  hold. If they tend to revert, a near target could bank more. H-EX could not ask this,
  because it had no informed entries. H-MA's picks will be the first.

## Data (fixed now)

- **Picks:** every LONG/SHORT pick of `claude_low`, `gemini_low` and `random` in the H-MA
  window, from `ARMS_FROM` (2026-12-04 00:00 UTC) to the bar H-MA is scored on.
  - Error-free cycles only, as H-MA.
  - Each pick counts, whether or not its book opened a position (a pick of a coin already
    open still has a path).
- **Paths:** Binance 1h bars of the picked coin, from the decision bar's close, fetched at
  scoring time, as in `scripts/exit_rules_eval.py`.
- **A:** ATR(14) on the 1h bars ending at the decision bar, × √24. This is the book's
  scale, the same as in H-EX.
- **Cost:** 0.20 pp round trip (futures), the same for every rule.
- **Fills:** at the level's price; within a bar, the stop is checked first. A trailing stop
  moves only at a bar close and never loosens. These are H-EX's exact mechanics, reused
  from its instrument.

## Rules (fixed set, nothing added later)

The rules are H-EX's, so nothing is chosen after seeing picks:

| id | stop | target | trailing | max hold |
|---|---|---|---|---|
| E0 | 1.5 A | 3 A | — | 24h |
| E1 | 1.5 A | 1.5 A | — | 24h |
| E2 | 1 A | 1 A | — | 24h (the books' rule since addendum f) |
| E3 | — | — | — | 24h (**the baseline**, which is what H-MA scores) |
| E4 | — | — | 1.5 A | 72h |
| E5 | — | — | 2 A | 168h |

## Statistic

For each pick and rule: `gain = net(rule) − net(E3)`, the paired improvement over the 24h
hold on the same pick.

**Difference-in-differences.** For an AI arm and a rule:
- **Per UTC day:** `DiD = mean gain over the AI arm's picks − mean gain over the random
  arm's picks`.
- **Why random:** random deals the AI's count, sides and confidences (claude_low's), so it
  carries the same market exposure. Subtracting its gain removes what the rule does to any
  entry in that market, which is where H-EX's trailing "gains" came from. Only the part that
  depends on the AI's choice is left.

**Inference:** a moving-block bootstrap over days (block 7, 5,000 draws, seed 2026), as in
H-MA. p is the one-sided share of bootstrap means ≤ 0.

**Halves:** the window's UTC days are split in two by date.
- **Discovery** is the first half; **confirmation** is the second.
- Days are assigned as wholes. A pick belongs to the day of its decision bar.

## Procedure and verdicts

1. **Discovery.** For each AI arm, compute DiD for E0, E1, E2, E4 and E5. The arm's
   **candidate** is the rule with the highest day-mean DiD, provided that mean is > 0.
   Otherwise the arm has no candidate.
2. **Confirmation.** For each arm with a candidate, compute its DiD on the second half.
   **Holm** runs over the arms with a candidate (at most 2), at one-sided α 0.05.
3. **Verdict per AI arm:**
   - **PASS:** confirmation DiD > 0 and Holm rejects.
   - **FAIL:** no candidate in discovery, or confirmation DiD ≤ 0.
   - **INCONCLUSIVE:** anything else.
4. **Power guard:** each half needs at least 30 days with picks from both the arm and
   random, and 150 picks of the arm. Otherwise that arm is INCONCLUSIVE.

**What a PASS means:** on this AI's picks, that rule beats a 24h hold by more than it does
on random picks, out of sample. The AI's entries carry continuation (or reversion) that the
exit exploits. **It is not a profit claim by itself:** the picks may still lose after costs.
Profit needs H-MA-P too.

## What each verdict licenses

- **PASS:**
  - That rule replaces E2 in the arm's book, in an addendum, with a new window if the model
    sees the new levels.
  - A pre-registered exit overlay for live use becomes a candidate.
  - With H-MA-P PASS too, it is the first entry-plus-exit combination this project could
    trade.
- **FAIL or INCONCLUSIVE:** no change. E2 stays.

## Reported, never criteria

- every rule's raw gain over E3, per arm, random included, and per half;
- outcome shares (stop / target / trail / time) per rule and arm;
- MAE and MFE of the picks, in A units, per arm (Sweeney's excursions), against random;
- gains split by side and by the pick's confidence (above/below the arm's median);
- E3 itself per arm, which is H-MA's own statistic restated, for cross-checking.

## Discipline

- **When:** scored once, on scoring day, **right after H-MA is scored**. It uses H-MA's
  window and end bar.
- **Before that:** no pick's path, return, MAE or MFE is computed. The books' own
  outcomes, which are counts, stay visible on the dashboard as before.
- **The instrument:** `scripts/exit_picks_eval.py`, with tests, reuses
  `exit_rules_eval.py`'s rule mechanics. It is committed before the scoring date and added
  to `agents/scoring_day.py`.
- **If H-MA is never scored** (an arm stopped, a window reset), H-XP follows H-MA's
  window, because it is defined on the same picks.
