#!/usr/bin/env python3
"""H-FC: does a delta-neutral funding carry on the 9 scanner coins pay after costs?

Pre-registration: `docs/superpowers/specs/2026-12-03-funding-carry-prereg.md`. Offline, on a
workstation.

**One sleeve per coin:** long 1 notional in Binance spot, short 1 in the USDT-M perp.
- **P&L per held hour:** spot return − perp return. At each settlement the short also
  receives `rate`, or pays it when it is negative.
- **Costs:** 0.30% per round trip, half at entry and half at exit.
- **Capital:** notional × (1 + 1/L), with L = 2.
- **Liquidation:** if the perp's high reaches +45% over the spell's entry, the spell closes
  there with a 1% penalty.

**The rules:**
- **C0:** always on.
- **C1:** at each settlement, the mean of the last 9 rates decides: ≥ 0.01% enters, < 0
  exits, anything else keeps the state. The state applies from the next hour.

**Portfolio and statistic:**
- **Pooling:** 1/N of capital per sleeve, with unlisted or flat sleeves in cash.
- **Statistic:** weekly net return on capital, annualised as mean × 52.
- **Inference:** a 4-week moving-block bootstrap, Holm over C0 and C1, and a 4%/yr hurdle.

    ./venv/bin/python scripts/funding_carry_eval.py --count-only
    ./venv/bin/python scripts/funding_carry_eval.py --out data/local_tests/hfc.json
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

COINS = ("BTC", "ETH", "SOL", "BNB", "XRP", "DOGE", "ADA", "LINK", "AVAX")
WINDOWS = {"discovery": ("2020-01-01", "2023-12-31 23:00"), "confirmation": ("2024-01-01", "2026-08-29 23:00"),
           "late": ("2026-08-30", "2026-11-30 23:00")}
ROUND_TRIP, LEVERAGE, LIQ_MOVE, LIQ_PENALTY = 0.0030, 2.0, 0.45, 0.01
ENTER, EXIT, LOOKBACK = 0.0001, 0.0, 9
HURDLE, BLOCK, N_BOOT, SEED, ALPHA = 0.04, 4, 5000, 2026, 0.05
MIN_WEEKS, MIN_POS = 26, 6
HOUR = pd.Timedelta(hours=1)


def frame(perp, spot, funding):
    """Hourly frame indexed by bar CLOSE time: spot/perp close, perp high, and the funding
    rate settled at that close (NaN when no settlement)."""
    p = perp.copy(); p.index = pd.to_datetime(p["open_time"], unit="ms") + HOUR
    s = spot.copy()
    df = pd.DataFrame({"perp": p["close"].astype(float), "perp_high": p["high"].astype(float)})
    df = df.join(pd.Series(s["close"].astype(float).to_numpy(), index=s.index + HOUR, name="spot"), how="inner")
    f = funding.copy()
    ft = pd.to_datetime(f["funding_time"], unit="ms").dt.round("h")
    rates = pd.Series(f["funding_rate"].astype(float).to_numpy(), index=ft).groupby(level=0).last()
    df["rate"] = rates.reindex(df.index)
    return df.sort_index()


def simulate(df, start, end, rule, enter=ENTER, exit_=EXIT, cost=ROUND_TRIP, leverage=LEVERAGE,
             liq_move=LIQ_MOVE, penalty=LIQ_PENALTY):
    """Hourly P&L (on notional) of one sleeve in [start, end], with parts and events.
    The first eligible hour is the later of `start` and the 9th settlement."""
    sel = df[(df.index >= pd.Timestamp(start)) & (df.index <= pd.Timestamp(end))]
    settled = df["rate"].dropna()
    if len(settled) < LOOKBACK:
        return None
    first = max(pd.Timestamp(start), settled.index[LOOKBACK - 1])
    sel = sel[sel.index > first]
    if sel.empty:
        return None
    spot, perp, high, rate = (sel[c].to_numpy() for c in ("spot", "perp", "perp_high", "rate"))
    prev_spot = df["spot"].shift(1).reindex(sel.index).to_numpy()
    prev_perp = df["perp"].shift(1).reindex(sel.index).to_numpy()
    roll = settled.rolling(LOOKBACK).mean()
    mean_at = roll.reindex(sel.index).to_numpy()                  # NaN except at settlements
    pre = roll[roll.index <= first]
    m0 = pre.iloc[-1] if len(pre) else np.nan
    held = False
    pending = rule == "C0" or bool(m0 == m0 and m0 >= enter)     # the state to take from bar 0
    n = len(sel)
    fund, hedge, costs = np.zeros(n), np.zeros(n), np.zeros(n)
    hours_held = liqs = entries = 0
    entry_perp = None
    for i in range(n):
        if pending is True and not held:                      # enter at this bar's open
            held, entry_perp = True, prev_perp[i]
            costs[i] += cost / 2
            entries += 1
        elif pending is False and held:                       # exit at this bar's open
            held, entry_perp = False, None
            costs[i] += cost / 2
        pending = None
        if held:
            hours_held += 1
            hedge[i] = (spot[i] / prev_spot[i] - 1) - (perp[i] / prev_perp[i] - 1)
            if rate[i] == rate[i]:
                fund[i] = rate[i]                             # the short receives a positive rate
            if high[i] >= entry_perp * (1 + liq_move):        # liquidated inside this bar
                costs[i] += cost / 2 + penalty
                liqs += 1
                held, entry_perp = False, None
                if rule == "C0":
                    pending = True                            # C0 re-enters next hour
        if rule == "C1" and mean_at[i] == mean_at[i]:         # a settlement closed this bar
            if not held and mean_at[i] >= enter:
                pending = True
            elif held and mean_at[i] < exit_:
                pending = False
    if held:
        costs[-1] += cost / 2
    pnl = fund + hedge - costs
    capital = 1.0 + 1.0 / leverage
    out = pd.DataFrame({"pnl": pnl / capital, "fund": fund, "hedge": hedge, "cost": costs}, index=sel.index)
    out.attrs.update({"hours_held": hours_held, "liquidations": liqs, "entries": entries, "first": str(first)})
    return out


def weekly(sleeves, start, end):
    """Pooled weekly return on capital: the mean over all 9 sleeves (a missing sleeve is cash)."""
    idx = pd.date_range(pd.Timestamp(start).normalize(), pd.Timestamp(end), freq="h")
    tot = pd.Series(0.0, index=idx)
    for s in sleeves.values():
        if s is not None:
            tot = tot.add(s["pnl"].reindex(idx, fill_value=0.0), fill_value=0.0)
    tot = tot / len(COINS)
    wk = tot.groupby(tot.index.to_period("W-SUN")).sum()
    return wk


def boot(weekly_ret, hurdle=HURDLE, block=BLOCK, n_boot=N_BOOT, seed=SEED):
    """(annualised mean, ci90 annualised, p = share of bootstrap annualised means <= hurdle)."""
    x = np.asarray(weekly_ret, float)
    n = len(x)
    if n < 2:
        return float("nan"), (float("nan"), float("nan")), float("nan")
    b = min(block, n)
    rng = np.random.default_rng(seed)
    k = -(-n // b)
    starts = rng.integers(0, n - b + 1, size=(n_boot, k))
    idx = (starts[:, :, None] + np.arange(b)).reshape(n_boot, -1)[:, :n]
    m = x[idx].mean(axis=1) * 52
    return float(x.mean() * 52), (float(np.percentile(m, 5)), float(np.percentile(m, 95))), float((m <= hurdle).mean())


def holm(ps, alpha=ALPHA):
    live = sorted((p, k) for k, p in ps.items() if p == p)
    out = set()
    for i, (p, k) in enumerate(live):
        if p > alpha / (len(live) - i):
            break
        out.add(k)
    return out


def verdicts(stats):
    """stats[rule]: {"disc": annualised, "conf": annualised, "p": conf p, "pos": int, "elig": int}."""
    rej = holm({r: s["p"] for r, s in stats.items()})
    out = {}
    for r, s in stats.items():
        ok = s["disc"] > 0 and s["conf"] >= HURDLE and r in rej and s["elig"] > 0 and s["pos"] >= MIN_POS
        out[r] = "PASS" if ok else "FAIL" if not s["conf"] > 0 else "INCONCLUSIVE"
    return out


def sleeve_counts(sleeves):
    """(positive, eligible): eligible = present >= 26 weeks in the window and entered at least once."""
    pos = elig = 0
    for s in sleeves.values():
        if s is None or len(s) < MIN_WEEKS * 168 or s.attrs["entries"] == 0:
            continue
        elig += 1
        pos += s["pnl"].sum() > 0
    return pos, elig


def load(coin, perp_dir, spot_cache):
    d = Path(perp_dir) / f"{coin}USDT"
    perp = pd.read_csv(d / "perp_1h.csv")
    fund = pd.read_csv(d / "funding.csv")
    spot = load_spot(coin, spot_cache)
    return frame(perp, spot, fund)


def load_spot(coin, cache, fetch=None):
    path = Path(cache) / f"{coin}_1h.csv"
    if path.exists():
        return pd.read_csv(path, index_col=0, parse_dates=True)
    if fetch is None:
        from signals.ohlcv import _fetch_ohlcv_range as fetch
    bars = fetch(f"{coin}/USDT", "1h", int(pd.Timestamp("2019-12-25").timestamp() * 1000),
                 int(pd.Timestamp("2026-12-01").timestamp() * 1000))
    df = pd.DataFrame(bars, columns=["ts", "open", "high", "low", "close", "volume"])
    df.index = pd.to_datetime(df.pop("ts"), unit="ms")
    df = df[~df.index.duplicated()].sort_index()
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path)
    return df


def run_window(frames, w, rule, **kw):
    a, b = WINDOWS[w]
    sl = {c: simulate(frames[c], a, b, rule, **kw) for c in COINS}
    return sl, weekly(sl, a, b)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--perp", default="data/local_tests/hfc/perp")
    ap.add_argument("--spot", default="data/local_tests/hfc/spot")
    ap.add_argument("--count-only", action="store_true")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    frames = {c: load(c, args.perp, args.spot) for c in COINS}
    if args.count_only:
        for c, df in frames.items():
            r = df["rate"].dropna()
            print(f"{c:5} hours {len(df)}  {df.index[0]} -> {df.index[-1]}  settlements {len(r)}  "
                  f"first {r.index[0]}  spot NaN {int(df.spot.isna().sum())}", flush=True)
        return 0
    stats, rep = {}, {"per_sleeve": {}, "late": {}, "variants": {}}
    for rule in ("C0", "C1"):
        sd, wd = run_window(frames, "discovery", rule)
        sc, wc = run_window(frames, "confirmation", rule)
        dm, _, _ = boot(wd.values)
        cm, ci, p = boot(wc.values)
        pos, elig = sleeve_counts(sc)
        stats[rule] = {"disc": dm, "conf": cm, "ci90": ci, "p": p, "pos": pos, "elig": elig, "weeks": int(len(wc))}
        cum = wc.cumsum()
        rep["per_sleeve"][rule] = {c: (None if s is None else {
            "net_on_capital": float(s["pnl"].sum()), "funding": float(s.fund.sum()), "hedge": float(s.hedge.sum()),
            "cost": float(s.cost.sum()), "hours_held": s.attrs["hours_held"], "liquidations": s.attrs["liquidations"],
            "entries": s.attrs["entries"]}) for c, s in sc.items()}
        rep[f"{rule}_worst_drawdown_conf"] = float((cum - cum.cummax()).min())
        rep[f"{rule}_by_year"] = {str(y): float(v.sum()) for y, v in
                                  pd.concat([wd, wc]).groupby(lambda p: p.start_time.year)}
        _, wl = run_window(frames, "late", rule)
        rep["late"][rule] = float(wl.mean() * 52) if len(wl) else None
        for name, kw in (("L1", {"leverage": 1.0}), ("L3", {"leverage": 3.0, "liq_move": 0.30}),
                         ("cost015", {"cost": 0.0015}), ("cost050", {"cost": 0.0050})) + \
                        ((("enter0005", {"enter": 0.00005}), ("enter002", {"enter": 0.0002})) if rule == "C1" else ()):
            _, wv = run_window(frames, "confirmation", rule, **kw)
            rep["variants"][f"{rule} {name}"] = float(wv.mean() * 52)
    v = verdicts(stats)
    for rule, s in stats.items():
        print(f"{rule} -> {v[rule]}   discovery {s['disc']*100:+.2f}%/yr   confirmation {s['conf']*100:+.2f}%/yr "
              f"CI [{s['ci90'][0]*100:+.2f}, {s['ci90'][1]*100:+.2f}]  p(<=4%) {s['p']:.4f}  "
              f"sleeves positive {s['pos']}/{s['elig']}  weeks {s['weeks']}")
    if args.out:
        Path(args.out).write_text(json.dumps({"stats": stats, "verdicts": v, "reported": rep}, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
