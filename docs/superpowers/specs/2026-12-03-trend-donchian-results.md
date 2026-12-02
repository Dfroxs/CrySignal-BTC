# Results: H-TF1, Donchian 20/10 on XRP, ADA, LINK and AVAX — FAIL (breadth), 2 of 3 criteria met

Prereg `2026-12-03-trend-donchian-prereg.md` (`5013b94`), instrument `scripts/trend_eval.py`
(`71f942a`), both committed before the run.
- **The vendored functions** were checked identical to Nakhoda's code on XRP's real bars
  before the run.
- **Output:** `data/local_tests/htf.json`, not committed.
- **Matched-risk bisection** converged for both pools.

## Verdict: FAIL

| criterion | required | measured | |
|---|---|---|---|
| Pooled matched-risk edge (2020-10 to 2026-11, 6.2 years) | ≥ +3.0%/yr | **+4.6%/yr** | met |
| Breadth (sleeves beating matched-risk hold) | ≥ 60% (3 of 4) | **50% (2 of 4)** | **not met** |
| Edge over matched random entry (200 masks) | > 0 | **+8.0%/yr** (random −3.5%/yr) | met |

Per sleeve, matched risk, each over its own span:

| coin | rule | hold | edge | |
|---|---|---|---|---|
| XRP | +102% | +170% | −3.3%/yr | loses |
| ADA | +171% | +78% | +5.0%/yr | beats |
| LINK | +95% | +486% | −13.0%/yr | loses |
| AVAX | +333% | +106% | +12.8%/yr | beats |

**The verdict is FAIL** because the prereg requires all three. It is recorded as such, and
is not overwritten.

## Reported, never criteria

- **Cost sensitivity:** the pooled edge is +4.9%/yr at 0.10% and +4.2%/yr at 0.20%. It is
  not cost-fragile.
- **Volatility-scaled variant:** pooled edge +5.4%/yr.
- **Unscaled 1/N against unscaled hold**, over each full span:

  | coin | rule | hold |
  |---|---|---|
  | XRP | +181% | +36% |
  | ADA | +817% | −39% |
  | LINK | +265% | +2,018% |
  | AVAX | +2,003% | +52% |

  Drawdowns were still deep: −77% to −88% for the rule, against −83% to −96% for hold.
- **The 5 overlapping coins after Nakhoda's data ended** (2026-09-01 to 11-30, a falling
  market): the rule lost less than hold on all five.

  | coin | rule | hold | in market |
  |---|---|---|---|
  | BTC | −7.8% | −23.0% | 0.4 |
  | ETH | −8.1% | −31.1% | 0.3 |
  | SOL | 0.0% | −27.4% | 0.4 |
  | BNB | +7.8% | −18.8% | 0.4 |
  | DOGE | −12.6% | −27.4% | 0.3 |

## Reading

- **This is the closest any rule here has come to a pass on unseen data.**
  - **Timing is real here:** +8.0%/yr over matched random entry. That is the reverse of
    Nakhoda's non-crypto result (−0.007%/yr), so on crypto the rule's timing carries
    information that random timing does not.
  - **The pooled edge clears its bar,** and costs do not erase it.
- **It fails on breadth, and the failure is specific.** On LINK and XRP, holding through
  their huge rallies beat a rule that was out for part of them. A trend filter gives up some
  upside in exchange for avoiding crashes. Where one big run dominates a coin's history, that
  trade loses at matched risk.
- **What it licenses (prereg):** H-TF1 FAIL closes the historical route. H-TF2, the forward
  record on all 9 coins, still runs its 26 weeks. No book, no money, and no change to the
  BTC bot.
- **What it does not license:** loosening breadth to 2 of 4 after seeing this, or dropping
  LINK. Either would be fitting the criterion to the result.
