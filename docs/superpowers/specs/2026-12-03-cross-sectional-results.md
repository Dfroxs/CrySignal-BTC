# Results: H-XS, cross-sectional momentum and reversal on the 9 scanner coins

Prereg `2026-12-03-cross-sectional-prereg.md` (`78789ee`), instrument
`scripts/xs_momentum_eval.py` (`1d1b933`), both committed before the run. Scored 2026-12-03
from the H-EXR bar cache; output `data/local_tests/hxs.json`, not committed.
- **Smoke run:** no missing daily closes. Momentum had 104 / 105 rebalances, reversal
  730 / 731.

## Verdicts

Net pp per period, after turnover costs; 90% CI; p is the one-sided share ≤ 0.

| test | window | net | 90% CI | p | gross | n |
|---|---|---|---|---|---|---|
| **H-XS-M** 3-week momentum, weekly | discovery 2022–23 | **+1.330** | [−0.341, +2.938] | 0.097 | +1.511 | 104 |
| | confirmation 2024–25 | **+1.170** | [+0.053, +2.594] | **0.042** | +1.349 | 105 |
| **H-XS-R** 1-day reversal, daily | discovery | −0.470 | [−0.661, −0.274] | 1.000 | −0.164 | 730 |
| | confirmation | −0.544 | [−0.723, −0.369] | 1.000 | −0.238 | 731 |

- **H-XS-M: INCONCLUSIVE.** Both windows are positive, but Holm over two tests needs the
  smaller confirmation p ≤ 0.025, and it is 0.042. That misses by the margin the prereg
  fixed.
- **H-XS-R: FAIL.** It loses in both windows. Gross it is already negative: over one day the
  coins **continue** rather than revert. Turnover (about 3 legs a day, 0.30 pp) then deepens
  the loss.

**Licensed (prereg):** no live use from this test.

## Reported, never criteria

**Robustness of H-XS-M**, net pp per week:

| variant | discovery | confirmation |
|---|---|---|
| lookback 1 week | +0.67 | +0.22 |
| lookback 2 weeks | +0.57 | +0.32 |
| lookback 3 weeks (tested) | +1.33 | +1.17 |
| lookback 4 weeks | +1.34 | −0.15 |
| top/bottom 1 | +1.41 | +1.00 |
| top/bottom 3 | +1.03 | +0.59 |
| rebalance on Tue–Sun (6 days) | +0.43 to +1.39, all > 0 | +0.42 to +1.35, all > 0 |

- **Random baseline** (200 draws): gross −0.07 / 0.00, net −0.38 / −0.31. The instrument
  is unbiased, and costs alone cost about 0.3 pp a week.
- **Both legs contribute.** Long minus the coin average: +0.61 / +0.74. The coin average
  minus short: +0.90 / +0.61.
- **Turnover:** about 1.8 of 4 legs replaced per week.
- **Crash risk is large.** The worst 4-week stretch was −35 pp (discovery) and −28 pp
  (confirmation), per unit of gross exposure.
- **BTC** is a leg in 35–38% of weeks.

## Reading

- **H-XS-M is the strongest lead this project has produced.** It is positive in both
  windows, for every rebalance weekday, with 1 to 3 legs, and at 1 to 3 week lookbacks. Its
  sign is the one the literature predicted beforehand (Liu, Tsyvinski & Wu 2022).
- **It is still not a pass.**
  - p 0.042 against the 0.025 Holm required.
  - The 4-week lookback flips sign in confirmation.
  - Weeks are volatile, with −28 to −35 pp stretches.
  - The coin list carries survivorship.
- **The prereg's rule for INCONCLUSIVE is "not pursued on these coins".** That rule closes
  this data. **Replication on data this test has not seen** is a new hypothesis and needs
  its own prereg, and it is the owner's call:
  - 2026-01 to 2026-11, never ranked cross-sectionally, about 48 weeks;
  - a forward live arm.
- **The reversal result is informative in itself.** One-day continuation (gross +0.16 /
  +0.24 for the opposite ranking) is consistent with H-XS-M, but daily turnover consumes it.
