# Results: H-XS2, 3-week momentum replicated on 2026 — FAIL

Prereg `2026-12-03-xs-replication-prereg.md` (`b2edc53`), instrument
`scripts/xs_momentum_eval.py --replication` (`1204ea6`), both committed before the run.
Output `data/local_tests/hxs2.json`, not committed.
- **Smoke run:** 47 Monday rebalances (2026-01-05 to 11-23), no missing closes.

## Verdict: FAIL

| net pp/week | 90% CI | p (share ≤ 0) | gross | n |
|---|---|---|---|---|
| **−1.293** | [−2.137, −0.007] | 0.951 | −1.078 | 47 |

## Reported, never criteria

- **Every rebalance weekday** is negative (−0.69 to −1.62), and so are the 1- and 2-week
  lookbacks (−1.67, −1.46).
- **Both legs lose.** Long minus the coin average is −0.46; the coin average minus short is
  −0.61. In 2026 last month's winners lagged and its losers led.
- **The worst 4-week stretch** was −24.5 pp. Turnover was 2.1 legs a week.
- **The random baseline** (200 draws) had gross +0.05 and net −0.26, so the instrument is
  unbiased.
- **Pooled 2022–2026** (about 256 weeks, a description only): roughly +0.7 pp/week, with
  2026 alone giving back about a quarter of it.

## Reading

- **The chasing risk named in the prereg materialised.** Momentum looked robust over four
  years and every variant, then reversed in the fifth, across every variant.
- **This matches the literature's warning:** among large coins, cross-sectional momentum is
  regime-dependent and prone to crashes. **It is not a stable direction source here.**
- **H-XS-M (INCONCLUSIVE) plus H-XS2 (FAIL) close the historical case** on these coins.
- **H-XSL is still licensed by its prereg:** a forward PASS alone would license a scanner arm.
  It is cheap (no AI, no book), but after a FAIL its prior is low. Whether to build it is the
  owner's call.
