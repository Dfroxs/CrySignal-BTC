# Results: H-SS, do the BTC bot's gates throw away the better shorts?

Prereg: `2026-11-30-sell-side-gates-prereg.md`. Instrument `scripts/sell_side_gates.py` at
`8a914ae`, scored 2026-12-03 from the smoke run's cache (`data/local_tests/hss/`, output
`data/local_tests/hss.json`). Nothing in run 6 changes.

## Verdicts: both INCONCLUSIVE

D_SELL = mean(r24 | passed) − mean(r24 | blocked), in percentage points of 24h short
return. The hypothesis predicts D_SELL < 0. The pooled bootstrap uses 7-day blocks of UTC
days, resampled jointly across coins; p is the share of D* ≥ 0.

| test | pooled D_SELL | 90% CI | p | passed / blocked | coins with D < 0 | verdict |
|---|---|---|---|---|---|---|
| H-SS-V (`short_term` veto) | −0.086 | [−0.311, +0.143] | 0.267 | 32,742 / 13,115 | 4 of 8 | INCONCLUSIVE |
| H-SS-G (Phase 3 stack) | −0.167 | [−0.396, +0.058] | 0.104 | 19,186 / 13,556 | **8 of 8** | INCONCLUSIVE |

All eight coins were eligible in both tests (smallest group 1,314).

| coin | H-SS-V D | H-SS-G D |
|---|---|---|
| ETH | +0.015 | −0.451 |
| SOL | −0.144 | −0.127 |
| BNB | +0.190 | −0.097 |
| XRP | −0.228 | −0.231 |
| DOGE | +0.046 | −0.205 |
| ADA | +0.084 | −0.161 |
| LINK | −0.229 | −0.082 |
| AVAX | −0.451 | −0.025 |

**H-SS-V:** the veto shows no side effect off BTC. D_SELL is split 4 to 4 and the pooled
value is near zero. The BTC pattern for this gate looks like noise.

**H-SS-G:** the direction replicates in every coin, but the pooled effect is not
significant. Holm would need p ≤ 0.025, and p is 0.104. The coins move together, so 8 of 8
is far less independent evidence than it looks; the joint day-block bootstrap accounts for
that, and it does not reach significance.

**What the verdicts license (prereg):** no change. Both gates stay on both sides.

## Reported, never criteria

- **BUY control (pooled D_BUY):** veto −0.01, stack +0.31. The stack's BUY selection seen in
  BTC (+0.26 / +0.22) also appears on the altcoins.
- **D_SELL at 72h:** veto +0.08, stack −0.19.
- **HTF regime:** every SELL candle fell in a BEARISH 1d regime, because the engine's
  `counter_trend` veto removes shorts against a bullish daily trend. So the regime split
  carries no information here.
- **Blocked SELLs against the random SELL baseline:** the blocked SELLs' mean (−0.43 to
  +0.45) sits above every coin's unconditional random short (−0.42 to −0.09). That baseline
  is not regime-matched, though, and every SELL here is in a bearish regime, so this is not
  evidence of profit.
- **H-SS-G gate shares among blocked SELLs:** trend_confluence 0.50, fakeout_first 0.49,
  sr_first 0.39, regime_counter 0.37, psy_sl_first 0.00.
- **H-SS-V vetoed slope quartiles:** 0.73 / 1.00 / 1.40 ATR.

## Reading

Together with H-ST/H-G3:
- **The `short_term` veto** selects nothing measurable, on either side, in BTC or on eight
  altcoins.
- **The Phase 3 stack** consistently leans toward keeping better longs and dropping better
  shorts. On BTC and on all eight altcoins, every one of the 10 SELL cells is negative. But
  no single pre-registered test reaches significance, so the leaning stays a lead, worth at
  most 0.1–0.4 pp per 24h.
