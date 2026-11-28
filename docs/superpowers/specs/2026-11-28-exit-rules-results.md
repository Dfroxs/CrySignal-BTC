# Results: H-EX, exit rules on random entries — FAIL

Run once, 2026-11-28, under `2026-11-28-exit-rules-prereg.md` (commit `f8eb406`), with the
instrument `scripts/exit_rules_eval.py` (commit `3dc43d8`), both committed before the run.
- **Data:** Binance spot 1h bars. The ccxt endpoint failed, so they came from the
  `data-api.binance.vision` fallback.
- **Output:** `data/local_tests/hex_result.json`, not committed.

## Verdict

**H-EX-1 FAIL.** No exit rule reaches the 12 of 18 positive cells that discovery requires,
so confirmation (2026) does not run, as the prereg says. The scanner books keep E0.

| rule | positive cells (of 18) | pooled net per trade | LONG | SHORT | exits |
|---|---|---|---|---|---|
| E0 (books today) | 0 | −0.190 pp | −0.115 | −0.265 | time 92%, stop 7%, target **0.9%** |
| E1 stop 1.5A / target 1.5A | 0 | −0.200 | −0.138 | −0.262 | time 87% |
| E2 stop 1A / target 1A | 0 | −0.200 | −0.167 | −0.233 | time 68% |
| E3 time only 24h | 0 | −0.200 | −0.084 | −0.316 | time 100% |
| E4 trail 1.5A, 72h | 2 | −0.094 | +0.039 | −0.227 | trail 33%, mean hold 59h |
| E5 trail 2A, 168h | 6 | −0.092 | +0.148 | −0.332 | trail 48%, mean hold 124h |

About 39,000 trades per rule.

## Reading

- **E1, E2 and E3 come out at exactly −0.200 pp in every cell, and this is correct.** Each
  entry is taken in both directions. A rule whose stop and target sit at the same distance
  then gives the LONG and the SHORT mirror outcomes on the same path, so the pair nets to
  exactly the cost. Only asymmetric rules (E0, E4, E5) can differ from −cost, and that is
  the design: the direction pair removes the market's drift.
- **The trailing rules gain only through the trend's direction, not through asymmetry.**
  E4 and E5 are positive on LONGs in 2024–2025, a rising market, and negative on SHORTs. In
  2026 (reported, not a criterion) the sign flips: E5 makes −0.73 pp on LONGs and +0.13 pp on
  SHORTs. Their cells split by coin and year (E5: DOGE 2024 +0.68, AVAX 2025 −0.54). That is
  the market's direction, not an exit edge.
- **E0's target is reached in 0.9% of trades.** That confirms the book observation. It costs
  little against the alternatives, because no rule here makes money from random entries.

**Conclusion.** No exit rule here extracts profit on its own from random entries on these 9
coins and 1h bars. Profit has to come from the entry, picking direction or coin better than
random, and that is what H-MA tests. Changing the exit rule is not the route to profit.

## Reported: logged scanner picks replayed (2026-11-16 to 28, about 13 days, never a criterion)

| arm database | E0 | E1 | E2 | E3 | E4 | E5 |
|---|---|---|---|---|---|---|
| scanner.db (Claude) | −0.47 (373) | −0.25 | −0.19 | −0.33 | −0.99 (303) | −2.49 (183) |
| scanner_hybrid.db | −0.38 (306) | −0.13 | −0.04 | −0.30 | −0.95 | −2.58 |
| scanner_random.db | −0.34 (321) | −0.15 | −0.13 | −0.16 | −0.87 | −2.11 |

Net pp per pick, with the pick count in brackets. E4 and E5 have fewer picks because their
long holds had not finished.
- E2 lost least on these picks, but 13 overlapping days are noise.
- The prereg licenses no book change on a FAIL, so none is made.
- The trailing rules lost heavily here. November 2026 fell, and many picks were LONG.
