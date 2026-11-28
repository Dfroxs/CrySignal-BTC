# Results: H-F4, basis and funding after 2026-08-29: INCONCLUSIVE (both)

Run once, 2026-11-28, under `2026-11-28-hf4-replication-prereg.md`. The prereg and the
instrument were committed before the fetch, at `d9fadc7`.

**Data:** fetched on the VPS into `/tmp`, then copied and deleted there. That is 2,328 hours
per symbol (2026-08-23 to 11-27 23:00), with no gaps. The SHA-256 of every CSV is in
`data/local_tests/hf4/SHA256SUMS`. The window holds 2,136 scored hours per symbol.

| field | pooled IC (6 perps) | 90% CI | symbols with IC < 0 | verdict |
|---|---|---|---|---|
| basis_pct | −0.002 | [−0.071, +0.028] | 4/6 | **INCONCLUSIVE** |
| funding_rate | −0.012 | [−0.107, +0.027] | 4/6 | **INCONCLUSIVE** |
| taker_ratio (reported) | −0.007 | [−0.028, +0.010] | 3/6 | — |

**Per symbol:**

| field | BTC | ETH | SOL | BNB | XRP | DOGE |
|---|---|---|---|---|---|---|
| basis | **+0.078** | −0.046 | −0.044 | −0.002 | +0.050 | −0.048 |
| funding | **+0.110** | −0.092 | −0.064 | +0.054 | −0.033 | −0.048 |

## Reading

- **The pooled ICs are about 0.** Most of H-F's −0.05 is gone, and both CIs straddle 0. The
  prereg said in advance that an effect of H-F's size would most likely come out
  INCONCLUSIVE over about 12 independent blocks.
- **BTC has the opposite sign on both fields.** H-F found its effect on BTC. After August,
  BTC's high basis and high funding came before *higher* returns. The negatives are on the
  alts.
- **Together with H-F's own 2025–26 fade and the alt follow-ups (H-F2/H-F3 INCONCLUSIVE),**
  there is no current evidence that basis or funding carries a usable signal in either
  direction.

## What is licensed

No change. Only the earlier H-F support stands: **neutralise the engine's bullish reading
of high basis.** That reading is the opposite of every sign seen anywhere except BTC in this
window, so there is no case for keeping it. "Read high basis and funding as bearish" is not
strengthened, and it is not a run-6 condition.
