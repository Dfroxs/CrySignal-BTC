# Results: H-EXR, exit rules chosen by market regime — FAIL

Prereg `2026-12-03-regime-exits-prereg.md` (`40d7517`), instrument
`scripts/regime_exits_eval.py` (`bca2063`), both committed before the run. Scored 2026-12-03;
output `data/local_tests/hexr.json`, not committed. Bars: Binance spot 1h through the
`data-api.binance.vision` fallback.
- **Smoke run (label counts only):** every coin-year had 184 to 656 entries per regime, so
  all 18 cells were eligible in every regime.

## H-EXR-1, discovery (2024–2025, 18 cells per regime)

Positive cells out of 18, and pooled net pp per trade, both directions:

| regime | E0 | E1 | E2 | E3 | E4 | E5 | M1 | M2 | selected |
|---|---|---|---|---|---|---|---|---|---|
| TREND | 0, −0.20 | 0, −0.20 | 0, −0.20 | 0, −0.20 | 1, −0.20 | 5, −0.31 | 0, −0.19 | 0, −0.20 | — FAIL |
| RANGE | 0, −0.17 | 0, −0.20 | 0, −0.20 | 0, −0.20 | 13, +0.08 | **13, +0.23** | 0, −0.26 | 0, −0.25 | **E5** |
| VOL_HIGH | 0, −0.24 | 0, −0.20 | 0, −0.20 | 0, −0.20 | 3, −0.28 | 3, −0.29 | 0, −0.20 | 0, −0.18 | — FAIL |
| VOL_LOW | 0, −0.15 | 0, −0.20 | 0, −0.20 | 0, −0.20 | 10, +0.04 | 11, +0.10 | 0, −0.25 | 0, −0.26 | — FAIL (11 < 12) |

## H-EXR-2, confirmation (2022–2023), RANGE → E5: FAIL

With k = 1, the test uses a one-sided 95% lower bound.

| pooled mean | lower bound | positive cells | verdict |
|---|---|---|---|
| +0.047 pp | −0.402 | 9 of 18 (needs 12) | **FAIL** |

Cell means split by coin and year with no pattern (SOL 2022 −0.39, SOL 2023 +0.96, BNB 2023
−0.42, ETH 2022 +0.49).

**Verdict: H-EXR FAIL.** No exit rule, chosen by trend or volatility regime, makes random
entries profitable out of sample.

## Reading

- **The trend-follower's rule loses in trends.** In TREND, the trailing rules lose (E5
  −0.31 pp). The textbook advice "trail in trends" is wrong-way here: by the time 4h ADX
  reads ≥ 25, the move is mostly done.
- **The trailing rules won in quiet markets, in 2024–2025.** RANGE (E5 +0.23) and VOL_LOW
  (E5 +0.10) look like "compression, then breakout". But the gain was almost all on SHORTs
  (RANGE E5: LONG −0.04, SHORT +0.50). That is the direction of those years' breakdowns,
  not an exit edge, and it did not survive 2022–2023.
- **The reversion rules lose in ranges.** M1 and M2 in RANGE run −0.26 / −0.25. A near
  target with a far stop does not "take what the range gives" on these coins.
- **Symmetric rules (E1, E2, E3) are exactly −0.20 in every regime,** as the design
  requires: the direction pair cancels them.

**Conclusion, together with H-EX:** neither a fixed exit rule nor one chosen by regime
extracts profit on its own. TP/SL stay volatility-scaled (E2 in the scanner books). Profit
has to come from the entry, which is what H-MA, H-LV and H-XP test.
