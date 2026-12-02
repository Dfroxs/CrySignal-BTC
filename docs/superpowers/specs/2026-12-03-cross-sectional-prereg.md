# Pre-registration: H-XS, does ranking the 9 scanner coins against each other pick direction?

Written 2026-12-03, before any cross-sectional figure on these coins exists. Owner: "oke
kerjakan" (a new family of direction signals, unlike the engine's). No live process
changes.

## Why

- **The problem is direction.** Every component of the engine's entry has failed to beat
  random (STEP 1, the entry results, H-ST/H-G3/H-SS), and no exit rescues a directionless
  entry (H-EX, H-EXR).
- **This is a different family.** The engine reads one coin's own indicators. A
  cross-sectional signal reads **which coin is stronger than the others**, and is long the
  strong and short the weak. It is market-neutral, so the market's direction cancels.
- **The literature points both ways** (search 2026-12-03):
  - **Momentum:** Liu, Tsyvinski & Wu (2022, *Journal of Finance*) find 1–4 week
    cross-sectional momentum in crypto, strongest at a 3-week lookback.
  - **Weaker among large coins:** later work finds momentum weak once small and illiquid
    coins are excluded, and prone to crashes among large caps.
  - **Reversal:** short-horizon reversal is reported as more consistent in liquid coins.
  - **Both are tested here, each with its direction fixed now.** Neither is chosen after
    seeing results.

## Data

- **Coins:** BTC, ETH, SOL, BNB, XRP, DOGE, ADA, LINK and AVAX: the scanner's universe.
- **Bars:** Binance spot 1h, from 2021-10-01, the same cache as H-EXR
  (`data/local_tests/hexr/`). The daily close is the close of the 23:00 UTC bar.
- **Discovery:** rebalances from 2022-01-01 to 2023-12-31.
- **Confirmation:** rebalances from 2024-01-01 to 2025-12-31.
  - **No cross-sectional figure has been computed** on these coins in either period.
  - H-EX and H-EXR used the same bars only for per-coin exit rules on random entries.
- **Known limit, stated now (survivorship):** the 9 coins are today's large coins, chosen
  with hindsight. A long-short portfolio is less exposed to this than a long-only one, but
  not immune.

## Hypotheses

**H-XS-M, 3-week momentum (Liu, Tsyvinski & Wu's best lookback):**
- **Rebalance:** every Monday 00:00 UTC.
- **Rank:** coins by their return over the previous 21 days.
- **Positions:** long the top 2, short the bottom 2, equal weight, held 7 days.

**H-XS-R, 1-day reversal:**
- **Rebalance:** every day at 00:00 UTC.
- **Rank:** coins by their return over the previous 24 hours.
- **Positions:** long the **bottom** 2, short the **top** 2, held 24 hours.

## Return and cost

- **Per period:** R = mean(long legs' returns) − mean(short legs' returns), from close to
  close, in pp.
- **Cost:** 0.20 pp round trip, the futures cost the books use. Each leg is half of its
  side, so a leg that is opened or replaced costs 0.10 pp of the period's return. A leg kept
  from the previous period costs nothing.
- **Net:** R − cost.
- **Random baseline:** 2 random longs and 2 random shorts per period. Its expected gross R is
  0. Means are reported for 200 random draws, as a check on the instrument.

## Statistic and verdict

- **Statistic:** the mean net R per period, in each window.
- **Inference:** a moving-block bootstrap over periods. Blocks are 4 weeks for H-XS-M and
  7 days for H-XS-R; 5,000 draws, seed 2026. p is the one-sided share of bootstrap means ≤ 0.
- **Holm:** across the two hypotheses, on the confirmation p, at one-sided α 0.05.

**Verdicts:**
- **PASS needs all of:**
  - discovery mean net > 0;
  - confirmation mean net > 0;
  - Holm rejects on the confirmation p.
- **FAIL:** confirmation mean net ≤ 0.
- **INCONCLUSIVE:** anything else.

## What each verdict licenses

- **PASS:** the first direction signal in this project with out-of-sample support. It
  licenses a prereg to run it live, for example:
  - as a rule-based arm in the scanner, next to the AI arms and random;
  - as a filter on the AI's picks.

  It still needs a forward live test before any money.
- **FAIL or INCONCLUSIVE:** that signal is not pursued further on these coins.

## Reported, never criteria

- **Gross R,** before costs, and turnover (legs replaced per period).
- **Other lookbacks:** for momentum, 1, 2 and 4 weeks; for reversal, 3 days.
- **Top and bottom 1 or 3** instead of 2.
- **Momentum rebalanced on each other weekday,** to show the result does not hinge on
  Monday.
- **Long and short legs separately,** and **BTC's share** of the legs.
- **The worst 4-week stretch,** for crash risk.
- **2026,** where data exists, described only.

## Instrument

- **Script:** `scripts/xs_momentum_eval.py`, with tests in `test_pipelines.py`, committed
  before the first scored run.
- **Smoke run first:** rebalance counts and data coverage only, with no return.
- **Where it runs:** offline, on the workstation.
