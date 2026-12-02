# Results: H-CM1, the carry-season flag on 10 untouched perps — PASS

Prereg `2026-12-03-carry-monitor-prereg.md` (`492d6f2`), instrument
`scripts/carry_monitor_eval.py` (`17a86a9`), both committed before the run.
- **Data:**
  - perp and funding from the VPS (`fetch_futures_history.py`), with 40 files checked by
    SHA-256;
  - spot 1h through the `data-api.binance.vision` mirror.
- **Smoke run (counts only):** 10 coins, 6,707 to 7,573 settlements each, 11 seasons and 55
  in-season weeks.
- **Output:** `data/local_tests/hcm.json`, not committed.

## Verdict: PASS (all three conditions)

| condition | required | measured |
|---|---|---|
| In-season weeks | ≥ 12 | **55** |
| In-season annualised net on capital | ≥ 4%/yr, p ≤ 0.05 | **+26.21%/yr**, 90% CI [+20.91, +34.14], p 0.0000 |
| Better than always-on carry (C0) | in-season > C0 | C0 **+5.00%/yr** (out of season: −0.63%/yr) |

## Reported, never criteria

**The 11 seasons** (ON → OFF, UTC):
- **2020:** Jan 18 → Mar 13; Jul 26 → Sep 9; Nov 22 → Dec 15; Dec 20 → Dec 27.
- **2021:** Jan 3 → Feb 28; Mar 9 → May 19; Aug 16 → Sep 13; Oct 20 → Nov 22.
- **2023–24:** Dec 27 2023 → Jan 9 2024; Feb 28 → Apr 14 2024.
- **2024:** Dec 7 → Dec 16.

**There has been no season since December 2024.**

- **Per coin, in season** (net on capital / funding on notional / liquidations):

  | coin | net | funding | liquidations |
  |---|---|---|---|
  | LTC | +32.4% | 57.0% | 4 |
  | BCH | +17.9% | 47.7% | 7 |
  | DOT | +24.9% | 47.5% | 5 |
  | ATOM | +30.5% | 59.5% | 9 |
  | TRX | +16.5% | 40.5% | 8 |
  | ETC | +26.1% | 51.2% | 9 |
  | FIL | +17.8% | 40.9% | 8 |
  | XLM | +20.3% | 67.5% | 7 |
  | ALGO | +22.4% | 48.8% | 11 |
  | VET | +31.1% | 58.2% | 6 |

  All 10 are positive. **Liquidations are frequent in season** (4 to 11 per coin), because
  euphoric rallies run past +45%. Their cost is included.
- **Thresholds:**
  - ON at 0.02%: +23.8%/yr over 66 weeks.
  - ON at 0.05%: +30.3%/yr over 38 weeks.

  Monotone and robust; neither was chosen from.
- **Design data, the 9 scanner coins** (described only): in-season +23.0%/yr over 46
  weeks, against always-on +4.7%. The same picture.
- **The BIS crash warning, measured:** BTC's return over the 30 days after each season
  ended was +29.4, +7.3, +94.7, +18.1, +34.9, −7.6, +28.1, −15.1, −3.9, −1.3 and −8.1%.
  **No consistent crash** followed a season's end here.

## Reading

- **The flag works out of sample.** On 10 perps no test here had touched, the carry earned
  about 26%/yr *while in season*, against about 0 out of season. It does so with almost no
  price risk, since the position is delta-neutral.
- **What it means as a yearly figure:** seasons covered about 55 of 360 weeks (15% of the
  time).
  - Capital idle otherwise and earning nothing gives roughly **+4%/yr overall**.
  - Idle capital lent at about 4% out of season gives roughly **+7%/yr**.
  - **This is a yield strategy, not a trading edge.** Its value is in knowing *when* to
    deploy.
- **Caveats, stated plainly:**
  - **Seasons are few and clustered:** 8 of 11 in 2020–21, so the weekly bootstrap
    overstates how independent the evidence is.
  - **Liquidations are approximated** at +45% and L = 2.
  - **Execution is assumed at taker cost,** with no slippage beyond the 0.30% round trip.
  - **Exchange counterparty risk is not modelled.**
- **What it licenses (prereg):**
  - H-CM2, the live monitor, now carries an out-of-sample PASS. When it flags a season, the
    owner has grounds to consider funding a carry, and its paper record shows the forward
    result.
  - **Real capital is the owner's decision,** separately. Nothing in the BTC bot or the
    scanner changes.
