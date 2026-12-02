# Results: H-FC, delta-neutral funding carry on the 9 scanner coins — both INCONCLUSIVE

Prereg `2026-12-03-funding-carry-prereg.md` (`5969bfc`), instrument
`scripts/funding_carry_eval.py` (`fff7bc9`), both committed before the run.
- **Data:**
  - perp and funding from the VPS (`fetch_futures_history.py`, 2020-01 to 2026-11), with 36
    files checked by SHA-256 after the copy;
  - spot 1h from the Mac.
- **Smoke run:** 6,776 to 7,573 settlements per coin, no missing spot hours.
- **Output:** `data/local_tests/hfc.json`, not committed.

## Verdicts

Annualised net return on capital (1.5 × notional), pooled 1/N over 9 sleeves; confirmation
is 139 weeks.

| rule | discovery 2020–23 | confirmation 2024–26-08 | 90% CI | p(≤ 4%) | sleeves > 0 | verdict |
|---|---|---|---|---|---|---|
| **C0** always on | +5.52%/yr | **+2.92%/yr** | [+1.89, +4.09] | 0.94 | 8 of 9 | **INCONCLUSIVE** |
| **C1** switch on carry | +6.22%/yr | **+2.01%/yr** | [+0.89, +3.27] | 0.99 | 9 of 9 | **INCONCLUSIVE** |

**Both are positive in both windows, but under the 4%/yr hurdle** (stablecoin lending) in
confirmation. That is INCONCLUSIVE by the prereg, not FAIL: the carry exists, it just does
not beat idle USDT recently.

## Reported, never criteria

**By year, net on capital:**

| | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 (to Aug) |
|---|---|---|---|---|---|---|---|
| C0 | +4.6% | **+17.6%** | −3.7% | +3.7% | +5.6% | +1.7% | +0.5% |
| C1 | +7.0% | **+15.7%** | +0.3% | +2.0% | +5.0% | +0.5% | −0.1% |

- **Risk is low.** The worst drawdown in confirmation was −0.3% (C0) and −0.5% (C1) of
  capital. The hedge cancels price risk: hedge P&L stays within about ±1% of notional per
  sleeve.
- **Liquidations (at L = 2, the +45% approximation):** 1 to 4 per sleeve over the
  confirmation window under C0, each costing a round trip plus the 1% penalty. They are the
  main cost on XRP and DOGE.
- **Confirmation per sleeve, C0** (funding collected, % of notional): BTC 18.7, ETH 18.9,
  LINK 21.5, DOGE 20.0, XRP 17.2, ADA 18.6, SOL 12.9, AVAX 10.9, and **BNB −3.5** (negative
  funding).
- **Variants (confirmation, annualised):**
  - C0: L = 1 +2.19%, L = 3 +2.88%, cost 0.15% +3.05%, cost 0.50% +2.75%.
  - C1: enter 0.005% +1.38%, enter 0.02% +2.06%.
  - **None reaches 4%.**
- **Late months** (2026-08-30 to 11-30): C0 +1.3%/yr, C1 +0.1%/yr.

## Reading

- **The carry is real, but it is regime-bound.** It paid +15–18% in 2021's euphoria,
  a little in 2024, and almost nothing since. This matches BIS WP 1087: the carry is driven
  by leveraged retail demand. That demand has been weak in the 2025–26 falling market, and
  more arbitrage capital now competes for it.
- **As a strategy today it loses to its own opportunity cost.** About +2–3%/yr on capital,
  with exchange and liquidation risk, against about 4% from lending the same USDT.
- **What it licenses (prereg):** no forward carry book. The carry route closes on these
  coins at these costs for now.
- **What the per-year table suggests (not licensed, the owner's call):** the carry comes back
  in euphoric phases. A cheap monitor that flags when pooled funding runs well above
  baseline would be a new hypothesis with its own prereg. It is not a reason to re-read this
  data.
