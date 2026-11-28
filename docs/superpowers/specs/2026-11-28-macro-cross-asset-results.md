# Results: H-MK, DXY / S&P 500 / gold / VIX against BTC's next day

Run 2026-11-28 under `2026-11-28-macro-cross-asset-prereg.md`.

**Commits, all before the run:**
- `50bef76`: the prereg;
- `9b67c59`: a correction to a reported threshold;
- `9175b70`: the instrument;
- `7f150f8`: a fix for a crash on the BTC date index, before any figure was printed.

**Data:** Yahoo daily closes and Binance spot BTC/USDT daily bars, from the
`data-api.binance.vision` fallback. The output is in `data/local_tests/hmk_result.json`, not
committed.

## Verdicts

| feature | engine reads | discovery IC 2018–22 (n≈1,259) | confirmation IC 2023–26 (n≈978) | 90% CI | one-sided p | verdict |
|---|---|---|---|---|---|---|
| S&P 500 daily change | up → BUY (+) | −0.035 | **−0.062** | [−0.115, −0.015] | 0.988 | **WRONG-WAY** |
| VIX daily change | spike → BUY (+) | +0.013 | +0.059 | [+0.012, +0.112] | 0.019 | INCONCLUSIVE (Holm needs ≤ 0.0125) |
| DXY daily change | down → BUY (−) | +0.039 | −0.026 | [−0.072, +0.023] | 0.204 | INCONCLUSIVE (the sign flips between periods) |
| gold daily change | up → SELL (−) | −0.022 | −0.007 | [−0.061, +0.040] | 0.362 | INCONCLUSIVE |

## Reading

**The S&P condition bets the wrong way.**
- **The IC is negative in both periods,** and in 8 of the 10 calendar years (2017–2026). A
  falling S&P comes before a *better* BTC next day.
- **The engine's own event days (±0.5%), reported:** in confirmation, BTC beat the all-days
  mean by **+0.36 pp** on S&P-down days and fell short by −0.05 pp on S&P-up days. In
  discovery the figures were +0.11 / −0.11.
- **The engine does the opposite:** it adds 1.0 point (futures) or 0.5 (spot) to SELL on an
  S&P-down day, and the same to BUY on an up day.

**VIX tells the same story from the other side.** VIX change runs strongly opposite to S&P
change, and its IC is positive, as the engine's contrarian reading expects. In confirmation
it fails Holm by a margin (p 0.019 against 0.0125), and discovery is ≈ 0. It is not a second,
independent finding.

**DXY flips sign between the periods.** Discovery event days ran against the engine: −0.43 pp
on DXY-down days. Confirmation runs with it. Nothing stable.

**Gold:** about zero in both.

**Context for size:** the S&P effect is about 0.3 pp a day on event days, against the bot's
0.05% taker fee. These are daily correlations of a few percent, not a stand-alone strategy.

## What is licensed

- **S&P (WRONG-WAY):** pre-register flipping condition 10's sign for the next run, or
  neutralising it. Do not flip it directly. Until then it is a known wrong-way input in the
  live engine.
- **DXY and gold (INCONCLUSIVE):** candidates to neutralise. That is an owner decision, as
  with H-FG.
- **VIX:** no change. It stays at its current small weight.

There is no profit claim.
