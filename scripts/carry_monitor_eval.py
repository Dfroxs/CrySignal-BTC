#!/usr/bin/env python3
"""H-CM1: does a "carry season" flag pick the weeks when funding carry pays?

Pre-registration: `docs/superpowers/specs/2026-12-03-carry-monitor-prereg.md`. Offline, on a
workstation.
- **Universe:** 10 Binance USDT-M perps no test here has touched.
- **Flag:** at each settlement, the mean over coins of each coin's mean of its last 21
  settled rates. ON at >= 0.03%, OFF below 0.01%, otherwise unchanged. The state applies
  from the next hour.
- **Position inside a season:** H-FC's carry, unchanged. Every listed coin is in while ON,
  out while OFF, and re-enters after a liquidation while still ON.
- **Statistic:** the pooled weekly net on capital over in-season weeks (ON for at least half
  the week), annualised and bootstrapped against the 4%/yr hurdle, and compared with
  always-on C0.

    ./venv/bin/python scripts/carry_monitor_eval.py --count-only
    ./venv/bin/python scripts/carry_monitor_eval.py --out data/local_tests/hcm.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import funding_carry_eval as fc  # noqa: E402

FRESH = ("LTC", "BCH", "DOT", "ATOM", "TRX", "ETC", "FIL", "XLM", "ALGO", "VET")
SPAN = ("2020-01-01", "2026-11-30 23:00")
ON, OFF, WINDOW = 0.0003, 0.0001, 21
MIN_WEEKS, HURDLE, ALPHA = 12, 0.04, 0.05
STALE = pd.Timedelta(hours=24)


def signal(frames, window=WINDOW):
    """Universe signal at each settlement time: the mean, over coins with >= `window` settled
    rates, of each coin's rolling mean (carried at most 24h, so a coin whose settlements stop
    drops out)."""
    rolls = {}
    for c, df in frames.items():
        r = df["rate"].dropna()
        rolls[c] = r.rolling(window).mean().dropna()
    times = sorted(set().union(*[set(r.index) for r in rolls.values()]))
    idx = pd.DatetimeIndex(times)
    cols = {}
    for c, r in rolls.items():
        s = r.reindex(idx.union(r.index)).ffill(limit=None).reindex(idx)
        last_seen = pd.Series(r.index, index=r.index).reindex(idx.union(r.index)).ffill().reindex(idx)
        s[(idx - last_seen) > STALE] = np.nan
        cols[c] = s
    return pd.DataFrame(cols, index=idx).mean(axis=1, skipna=True).dropna()


def season_states(sig, on=ON, off=OFF):
    """State after each settlement (True = ON), with hysteresis; starts OFF."""
    state, out = False, []
    for v in sig.to_numpy():
        if not state and v >= on:
            state = True
        elif state and v < off:
            state = False
        out.append(state)
    return pd.Series(out, index=sig.index)


def hourly_mask(states, index):
    """The state in effect during each hourly bar (indexed by bar close): the state decided at
    the latest settlement strictly before the bar's close, so a decision at T applies from
    the bar closing T + 1h."""
    if states.empty:
        return pd.Series(False, index=index)
    pos = np.searchsorted(states.index.values, index.values, side="left") - 1
    vals = np.where(pos >= 0, states.to_numpy()[np.clip(pos, 0, None)], False)
    return pd.Series(vals.astype(bool), index=index)


def simulate_mask(df, mask, start, end, cost=fc.ROUND_TRIP, leverage=fc.LEVERAGE,
                  liq_move=fc.LIQ_MOVE, penalty=fc.LIQ_PENALTY):
    """H-FC's sleeve, held exactly while `mask` is ON (re-entering after a liquidation while
    ON). Hourly P&L on capital, plus parts and events."""
    sel = df[(df.index >= pd.Timestamp(start)) & (df.index <= pd.Timestamp(end))]
    if sel.empty:
        return None
    m = mask.reindex(sel.index, fill_value=False).to_numpy()
    spot, perp, high, rate = (sel[c].to_numpy() for c in ("spot", "perp", "perp_high", "rate"))
    prev_spot = df["spot"].shift(1).reindex(sel.index).to_numpy()
    prev_perp = df["perp"].shift(1).reindex(sel.index).to_numpy()
    n = len(sel)
    fund, hedge, costs = np.zeros(n), np.zeros(n), np.zeros(n)
    held, entry = False, None
    liqs = entries = hours = 0
    for i in range(n):
        if m[i] and not held and prev_perp[i] == prev_perp[i]:
            held, entry = True, prev_perp[i]
            costs[i] += cost / 2
            entries += 1
        elif not m[i] and held:
            held, entry = False, None
            costs[i] += cost / 2
        if held:
            hours += 1
            hedge[i] = (spot[i] / prev_spot[i] - 1) - (perp[i] / prev_perp[i] - 1)
            if rate[i] == rate[i]:
                fund[i] = rate[i]
            if high[i] >= entry * (1 + liq_move):
                costs[i] += cost / 2 + penalty
                liqs += 1
                held, entry = False, None                 # re-enters next hour if still ON
    if held:
        costs[-1] += cost / 2
    out = pd.DataFrame({"pnl": (fund + hedge - costs) / (1 + 1 / leverage), "fund": fund,
                        "hedge": hedge, "cost": costs}, index=sel.index)
    out.attrs.update({"liquidations": liqs, "entries": entries, "hours_held": hours})
    return out


def pooled_weekly(sleeves, n_coins, start, end):
    idx = pd.date_range(pd.Timestamp(start).normalize(), pd.Timestamp(end), freq="h")
    tot = pd.Series(0.0, index=idx)
    for s in sleeves.values():
        if s is not None:
            tot = tot.add(s["pnl"].reindex(idx, fill_value=0.0), fill_value=0.0)
    return (tot / n_coins).groupby(tot.index.to_period("W-SUN")).sum()


def in_season_weeks(mask, start, end):
    idx = pd.date_range(pd.Timestamp(start).normalize(), pd.Timestamp(end), freq="h")
    m = mask.reindex(idx, fill_value=False).astype(float)
    share = m.groupby(m.index.to_period("W-SUN")).mean()
    return share[share >= 0.5].index


def verdict(ann, p, n_weeks, c0):
    if n_weeks < MIN_WEEKS:
        return "INCONCLUSIVE"
    if ann <= 0 or ann <= c0:
        return "FAIL"
    if ann >= HURDLE and p <= ALPHA:
        return "PASS"
    return "INCONCLUSIVE"


def evaluate(frames, on=ON, off=OFF, span=SPAN, n_boot=fc.N_BOOT):
    sig = signal(frames)
    states = season_states(sig, on, off)
    any_index = sorted(set().union(*[set(df.index) for df in frames.values()]))
    mask = hourly_mask(states, pd.DatetimeIndex(any_index))
    sleeves = {c: simulate_mask(df, mask, *span) for c, df in frames.items()}
    wk = pooled_weekly(sleeves, len(frames), *span)
    weeks = in_season_weeks(mask, *span)
    ins = wk[wk.index.isin(weeks)]
    ann, ci, p = fc.boot(ins.values, hurdle=HURDLE, n_boot=n_boot) if len(ins) > 1 else (float("nan"), (float("nan"),) * 2, float("nan"))
    c0 = pooled_weekly({c: fc.simulate(df, *span, "C0") for c, df in frames.items()}, len(frames), *span)
    c0_ann = float(c0.mean() * 52)
    return {"verdict": verdict(ann, p, len(ins), c0_ann), "in_season_ann": ann, "ci90": ci, "p": p,
            "in_season_weeks": int(len(ins)), "c0_ann": c0_ann, "out_season_ann": float(wk[~wk.index.isin(weeks)].mean() * 52),
            "states": states, "mask": mask, "sleeves": sleeves, "signal": sig}


def seasons(states):
    """[(on_time, off_time or None)] from the settlement states."""
    out, start = [], None
    for t, s in states.items():
        if s and start is None:
            start = t
        elif not s and start is not None:
            out.append((start, t))
            start = None
    if start is not None:
        out.append((start, None))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--perp", default="data/local_tests/hcm/perp")
    ap.add_argument("--spot", default="data/local_tests/hcm/spot")
    ap.add_argument("--design-perp", default="data/local_tests/hfc/perp")
    ap.add_argument("--design-spot", default="data/local_tests/hfc/spot")
    ap.add_argument("--count-only", action="store_true")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    frames = {}
    for c in FRESH:
        try:
            frames[c] = fc.load(c, args.perp, args.spot)
        except FileNotFoundError:
            print(f"{c}: no data, left out")
    if args.count_only:
        for c, df in frames.items():
            print(f"{c:5} hours {len(df)}  settlements {int(df.rate.notna().sum())}  first {df.index[0]}")
        st = season_states(signal(frames))
        mask = hourly_mask(st, pd.DatetimeIndex(sorted(set().union(*[set(d.index) for d in frames.values()]))))
        print(f"coins {len(frames)}  seasons {len(seasons(st))}  in-season weeks {len(in_season_weeks(mask, *SPAN))}")
        return 0
    r = evaluate(frames)
    print(f"H-CM1 -> {r['verdict']}   in-season {r['in_season_ann']*100:+.2f}%/yr  CI [{r['ci90'][0]*100:+.2f}, "
          f"{r['ci90'][1]*100:+.2f}]  p(<=4%) {r['p']:.4f}  weeks {r['in_season_weeks']}   "
          f"always-on C0 {r['c0_ann']*100:+.2f}%/yr   out-of-season {r['out_season_ann']*100:+.2f}%/yr")
    ss = seasons(r["states"])
    rep = {"seasons": [(str(a), str(b)) for a, b in ss],
           "per_coin_in_season": {c: (None if s is None else {"net": float(s.pnl.sum()), "funding": float(s.fund.sum()),
                                                              "liquidations": s.attrs["liquidations"]})
                                  for c, s in r["sleeves"].items()},
           "thresholds": {}}
    for on in (0.0002, 0.0005):
        x = evaluate(frames, on=on, n_boot=500)
        rep["thresholds"][on] = {"in_season_ann": x["in_season_ann"], "weeks": x["in_season_weeks"]}
    btc = fc.load_spot("BTC", args.design_spot)["close"]
    after = []
    for a, b in ss:
        if b is not None:
            t0 = btc.index.searchsorted(b)
            t1 = btc.index.searchsorted(b + pd.Timedelta(days=30))
            if t1 < len(btc):
                after.append(float(btc.iloc[t1] / btc.iloc[t0] - 1))
    rep["btc_30d_after_season_end"] = after
    try:
        design = {c: fc.load(c, args.design_perp, args.design_spot) for c in fc.COINS}
        d = evaluate(design, n_boot=500)
        rep["design_9_coins"] = {"in_season_ann": d["in_season_ann"], "weeks": d["in_season_weeks"],
                                 "c0_ann": d["c0_ann"], "seasons": [(str(a), str(b)) for a, b in seasons(d["states"])]}
    except FileNotFoundError:
        rep["design_9_coins"] = None
    print(f"   seasons {len(ss)}; thresholds {rep['thresholds']}; BTC 30d after season end {['%+.1f%%' % (x*100) for x in after]}")
    if rep["design_9_coins"]:
        print(f"   design data (9 scanner coins, described only): in-season {rep['design_9_coins']['in_season_ann']*100:+.2f}%/yr "
              f"over {rep['design_9_coins']['weeks']} weeks")
    if args.out:
        out = {k: v for k, v in r.items() if k not in ("states", "mask", "sleeves", "signal")}
        Path(args.out).write_text(json.dumps({"result": out, "reported": rep}, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
