# Pre-registration: H-FC, does a delta-neutral funding carry on the 9 scanner coins pay after costs?

Written 2026-12-03, before any carry return on these coins has been computed. Owner: "oke
siapkan prereg funding carry". Nothing live changes.

## Why

- **Every direction source tested here has failed or is still waiting:** the engine, gates,
  exits, regime exits, cross-sectional momentum, and Donchian on unseen coins (2 of 3
  criteria).
- **The open-source projects that make money in crypto mostly do not predict direction.**
  Hummingbot ships market making, arbitrage and a funding-rate arbitrage
  (`scripts/v2_funding_rate_arb.py`).
- **The academic evidence on carry is strong.** Schmeling, Schrimpf & Todorov (BIS WP 1087,
  "Crypto carry", 2023, revised 2025) find:
  - the cash-and-carry spread (long spot, short futures) averaged **above 10% a year**, up
    to 60% in euphoric spells;
  - it is driven by leveraged retail demand and limited arbitrage capital;
  - **high carry predicts crashes.**
- **What this test asks:** whether that yield is collectable on Binance perpetuals for these
  coins, after costs, recently.

**What has been seen before, stated now:** H-F, H-F2, H-F3 and H-F4 used Binance's funding
history (2020 to 2026-11) **as a predictor of price direction**, through ICs of z-scored
funding. No carry *return* (funding collected plus the hedge's P&L, after costs) was ever
computed. The general size of funding (about 0.01% per 8h at baseline) is public knowledge,
not a finding of this project.

## The position

**One sleeve per coin:** long 1 unit of notional in Binance spot and short 1 unit in the
USDT-M perpetual, opened together. It is delta-neutral.

**P&L per sleeve:**
- **Funding:** the short receives `rate × notional` at each settlement when the rate is
  positive, and pays when it is negative. `rate` is Binance's settled `fundingRate`.
- **The hedge:** (spot return − perp return) on the notional, from the 1h closes. That
  captures the premium's drift and convergence.
- **Costs:** 0.30% per round trip on the notional. That is spot taker 0.10% × 2 plus perp
  taker 0.05% × 2, at the books' conventions. It is charged half at entry and half at exit.

**Capital:** notional × (1 + 1/L) with **L = 2**: spot fully paid, plus perp margin of half
the notional. Returns are stated **on capital**.
- **Liquidation, approximated:** at L = 2 the short is liquidated if the perp price rises
  about **45%** above its entry while held.
- **A breach** closes the spell at that bar, with an extra **1% of notional** penalty for the
  liquidation fee and the forced unwind. The sleeve may re-enter under its rule.
- L = 1 and L = 3 are reported only.

## Rules (fixed now, decided only from settlements already paid)

- **C0, always on:** each sleeve opens at its first eligible bar in the window and holds to
  the window's end. One round trip, liquidations aside.
- **C1, switch on carry:** at each funding settlement, read the mean of the **last 9 settled
  rates** (3 days).
  - **Enter** (if flat) when that mean is **≥ 0.01%**, Binance's baseline rate (about
    11%/yr).
  - **Exit** (if held) when that mean is **< 0**.
  - Otherwise, keep the current state.
  - The new state applies from the next hour.

## Data

- **Coins:** BTC, ETH, SOL, BNB, XRP, DOGE, ADA, LINK and AVAX.
- **Sources:**
  - Binance USDT-M settled funding (`/fapi/v1/fundingRate`) and perp 1h klines, fetched on
    the VPS with `scripts/fetch_futures_history.py`;
  - Binance spot 1h klines.
- **Sleeve start:** each sleeve starts at the later of the window start and its perp's
  listing + 9 settlements.
- **Windows:**
  - **Discovery:** 2020-01-01 to 2023-12-31.
  - **Confirmation:** 2024-01-01 to 2026-08-29.
  - **Reported only:** 2026-08-30 to 2026-11-30. H-F4 used those months, for ICs.

## Portfolio and statistic

- **Pooling:** 1/N of capital per sleeve; sleeves not yet listed hold cash. A flat C1 sleeve
  holds cash earning 0. Returns with a 4%/yr cash yield are reported.
- **Unit:** the pooled portfolio's **weekly** net return on capital (Monday 00:00 UTC weeks).
- **Annualised:** mean weekly return × 52.
- **Inference:** a moving-block bootstrap over weeks (block 4, 5,000 draws, seed 2026).

## Hypotheses and verdicts

**Two tests, C1 and C0, each judged on confirmation.** Holm runs over the two, at one-sided
α 0.05.
- **The p:** the bootstrap share of annualised means ≤ the hurdle.
- **The hurdle: 4%/yr on capital.** That approximates what idle USDT earns in stablecoin
  lending. A carry that cannot beat it is not worth its risk.

**Verdicts:**
- **PASS needs all of:**
  1. discovery annualised net > 0;
  2. confirmation annualised net ≥ 4%/yr;
  3. Holm rejects on the confirmation p;
  4. at least 6 of 9 sleeves with positive confirmation net, counting only sleeves held
     ≥ 26 weeks in the window. For C1, a sleeve that never entered is not counted.
- **FAIL:** confirmation annualised net ≤ 0.
- **INCONCLUSIVE:** anything else, for example positive but under the hurdle, or not
  significant.

## What each verdict licenses

- **PASS:** a prereg for a **forward paper carry book**: a daily job on the VPS, live
  funding, no orders, recorded like H-TF2.
  - It is separate from the BTC bot and the scanner.
  - Real capital remains the owner's decision, and only after a forward PASS.
- **FAIL or INCONCLUSIVE:** the carry route closes on these coins on Binance at these costs.
  The reported per-year table shows whether it is "gone" or "regime-bound".

## Reported, never criteria

- per-sleeve and per-year annualised net, funding collected, hedge P&L, costs, and time
  held;
- **liquidation breaches** per sleeve, and the worst drawdown of the pooled curve;
- **negative-funding spells:** their count, length and cost;
- L = 1 and L = 3; costs at 0.15% and 0.50% per round trip;
- **C1's thresholds at 0.005% and 0.02%,** described only, never chosen from;
- the 2026-08-30 to 11-30 months;
- the cash-yield-adjusted figures (+4%/yr on idle capital);
- **the BIS warning, measured:** pooled funding level against the next 30 days' BTC return.

## Instrument

- **Data fetch:** `scripts/fetch_futures_history.py` runs on the VPS for the 9 perps (funding
  + perp klines), and the files are scp'd back with SHA-256 sums.
- **Analysis:** `scripts/funding_carry_eval.py`, with tests, committed before the first
  scored run, offline on the workstation.
- **Smoke run first:** settlement counts, spans and sleeve starts only, with no return.
