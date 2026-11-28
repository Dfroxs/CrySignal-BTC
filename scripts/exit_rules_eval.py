#!/usr/bin/env python3
"""H-EX: can an exit rule make random-direction entries profitable after costs?

Pre-registration: `docs/superpowers/specs/2026-11-28-exit-rules-prereg.md`. Offline, on a
workstation; the VPS is never touched. Every coin, every 00/08/16 UTC bar close, LONG and
SHORT, under six fixed exit rules (E0 = the scanner books today).

    ./venv/bin/python scripts/exit_rules_eval.py [--cache data/local_tests/hex] [--out r.json]
    ./venv/bin/python scripts/exit_rules_eval.py --picks data/vps_scan   # + replay logged picks
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

COINS = ("BTC", "ETH", "SOL", "BNB", "XRP", "DOGE", "ADA", "LINK", "AVAX")     # prereg: fixed
DISCOVERY = [(c, y) for c in COINS for y in (2024, 2025)]
CONFIRM = ("2026-01-01", "2026-10-31 23:00")
ENTRY_HOURS = (0, 8, 16)            # bar CLOSE hour, UTC
ATR_N, SCALE = 14, 24 ** 0.5
COST_PP = 0.20
# id: (stop A, target A, trail A, max hold h). None = not used.
RULES = {"E0": (1.5, 3.0, None, 24), "E1": (1.5, 1.5, None, 24), "E2": (1.0, 1.0, None, 24),
         "E3": (None, None, None, 24), "E4": (1.5, None, 1.5, 72), "E5": (2.0, None, 2.0, 168)}
MIN_POS_DISC, MIN_POS_CONF = 12, 6
BLOCK, N_BOOT, SEED = 7, 5000, 2026
HOUR = pd.Timedelta(hours=1)


def simulate(o, h, l, c, i, d, a, rule):
    """One trade entered at the close of bar i, direction d (+1 LONG, -1 SHORT), unit a (price).
    Returns (net pp, outcome, hours held) or None when the exit falls past the data."""
    stop_k, tgt_k, trail_k, hold = rule
    if i + hold >= len(c):
        return None
    e = c[i]
    stop = e - d * stop_k * a if stop_k is not None else None
    tgt = e + d * tgt_k * a if tgt_k is not None else None
    best = e
    for j in range(i + 1, i + hold + 1):
        if stop is not None and ((d > 0 and l[j] <= stop) or (d < 0 and h[j] >= stop)):
            px, out = stop, "TRAIL" if trail_k is not None and stop != e - d * stop_k * a else "STOP"
            return d * (px / e - 1) * 100 - COST_PP, out, j - i
        if tgt is not None and ((d > 0 and h[j] >= tgt) or (d < 0 and l[j] <= tgt)):
            return d * (tgt / e - 1) * 100 - COST_PP, "TARGET", j - i
        if trail_k is not None:                      # moves at the close, from the next bar
            best = max(best, c[j]) if d > 0 else min(best, c[j])
            cand = best - d * trail_k * a
            stop = max(stop, cand) if d > 0 else min(stop, cand)
    j = i + hold
    return d * (c[j] / e - 1) * 100 - COST_PP, "TIME", hold


def atr_unit(h, l, c, i):
    """ATR(14) on the 1h bars ending at bar i, x sqrt 24 (the books' scale), or None."""
    if i < ATR_N:
        return None
    tr = np.maximum(h[i - ATR_N + 1:i + 1] - l[i - ATR_N + 1:i + 1],
                    np.maximum(abs(h[i - ATR_N + 1:i + 1] - c[i - ATR_N:i]),
                               abs(l[i - ATR_N + 1:i + 1] - c[i - ATR_N:i])))
    return float(tr.mean()) * SCALE


def trades(df, start, end):
    """Every entry with close time in [start, end] (00/08/16 UTC), both directions, every rule.
    `df` is indexed by bar OPEN time. Returns a DataFrame; trades past the period end dropped."""
    o, h, l, c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    closes_at = df.index + HOUR
    last = np.searchsorted(closes_at, pd.Timestamp(end), side="right") - 1
    rows, dropped = [], 0
    for i in np.flatnonzero((closes_at >= pd.Timestamp(start)) & (closes_at <= pd.Timestamp(end))
                            & np.isin(closes_at.hour, ENTRY_HOURS)):
        a = atr_unit(h, l, c, i)
        if not a:
            continue
        for rid, rule in RULES.items():
            if i + rule[3] > last:
                dropped += 2
                continue
            for d in (1, -1):
                r = simulate(o, h, l, c, i, d, a, rule)
                if r is None:
                    dropped += 1
                    continue
                rows.append({"rule": rid, "entry": closes_at[i], "side": "LONG" if d > 0 else "SHORT",
                             "net": r[0], "outcome": r[1], "hours": r[2]})
    out = pd.DataFrame(rows)
    out.attrs["dropped"] = dropped
    return out


def load_bars(coin, cache=None, fetch=None):
    """Binance spot 1h bars from 2023-12-30 to now (the replay needs the latest picks; every
    test period is cut by its own end), cached as CSV under `cache`."""
    path = Path(cache) / f"{coin}_1h.csv" if cache else None
    if path and path.exists():
        df = pd.read_csv(path, index_col=0, parse_dates=True)
        return df
    if fetch is None:
        from signals.ohlcv import _fetch_ohlcv_range as fetch
    since = int(pd.Timestamp("2023-12-30").timestamp() * 1000)
    bars = fetch(f"{coin}/USDT", "1h", since, None)
    df = pd.DataFrame(bars, columns=["ts", "open", "high", "low", "close", "volume"])
    df.index = pd.to_datetime(df.pop("ts"), unit="ms")
    if path:
        path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(path)
    return df


def block_ci(x, block=BLOCK, n_boot=N_BOOT, seed=SEED):
    x = np.asarray(x, float)
    n = len(x)
    if n == 0:
        return (float("nan"), float("nan"))
    b = min(block, n)
    rng = np.random.default_rng(seed)
    k = -(-n // b)
    starts = rng.integers(0, n - b + 1, size=(n_boot, k))
    idx = (starts[:, :, None] + np.arange(b)).reshape(n_boot, -1)[:, :n]
    m = x[idx].mean(axis=1)
    return (float(np.percentile(m, 5)), float(np.percentile(m, 95)))


def describe(t):
    """Reported only: outcome shares, mean hours, LONG/SHORT means."""
    if t.empty:
        return {}
    return {"n": int(len(t)), "mean": float(t.net.mean()),
            "outcomes": {k: round(float(v), 4) for k, v in t.outcome.value_counts(normalize=True).items()},
            "mean_hours": float(t.hours.mean()),
            "long": float(t[t.side == "LONG"].net.mean()), "short": float(t[t.side == "SHORT"].net.mean())}


def discovery(cells):
    """cells: {(coin, year): trades frame}. H-EX-1 per the prereg."""
    res = {}
    for rid in RULES:
        means = {f"{c} {y}": float(t[t.rule == rid].net.mean()) for (c, y), t in cells.items()}
        pooled = pd.concat([t[t.rule == rid] for t in cells.values()])
        res[rid] = {"positive_cells": sum(m > 0 for m in means.values()), "cells": len(means),
                    "pooled_mean": float(pooled.net.mean()), "cell_means": means, **{"detail": describe(pooled)}}
    ok = [r for r in RULES if res[r]["positive_cells"] >= MIN_POS_DISC]
    chosen = max(ok, key=lambda r: res[r]["pooled_mean"]) if ok else None
    return {"rules": res, "selected": chosen, "verdict": "SELECTED" if chosen else "FAIL"}


def confirmation(cells, rid):
    """cells: {coin: trades frame} for 2026-01..10. H-EX-2 per the prereg."""
    t = pd.concat([x[x.rule == rid].assign(coin=c) for c, x in cells.items()])
    daily = t.groupby(t.entry.dt.normalize()).net.mean().sort_index()
    lo, hi = block_ci(daily.values)
    means = {c: float(x[x.rule == rid].net.mean()) for c, x in cells.items()}
    pos = sum(m > 0 for m in means.values())
    mean = float(t.net.mean())
    ok = mean > 0 and lo > 0 and pos >= MIN_POS_CONF
    return {"rule": rid, "verdict": "PASS" if ok else "FAIL", "pooled_mean": mean, "ci90_daily": [lo, hi],
            "positive_cells": pos, "cell_means": means, "detail": describe(t)}


def replay_picks(scan_dir, bars):
    """Reported only: every logged LONG/SHORT pick of every arm database in `scan_dir`, entered
    at its bar close, under every rule."""
    out = {}
    for db in sorted(Path(scan_dir).glob("scanner*.db")):
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        rows = con.execute("SELECT c.bar_close, p.coin, p.side FROM scan_picks p JOIN scan_cycles c "
                           "ON c.id = p.cycle_id WHERE c.error IS NULL AND p.side IN ('LONG','SHORT') "
                           "AND c.bar_close >= '2026-11-16'").fetchall()
        con.close()
        res = {rid: [] for rid in RULES}
        for bar, coin, side in rows:
            df = bars.get(coin)
            if df is None:
                continue
            t = pd.Timestamp(bar).tz_convert(None) - HOUR          # the bar that closed then
            if t not in df.index:
                continue
            i = df.index.get_loc(t)
            o, h, l, c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
            a = atr_unit(h, l, c, i)
            for rid, rule in RULES.items():
                r = simulate(o, h, l, c, i, 1 if side == "LONG" else -1, a, rule) if a else None
                if r:
                    res[rid].append(r[0])
        out[db.name] = {rid: {"n": len(v), "mean": float(np.mean(v)) if v else None} for rid, v in res.items()}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default="data/local_tests/hex")
    ap.add_argument("--picks", help="directory of pulled scanner*.db files (reported replay)")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    bars = {c: load_bars(c, args.cache) for c in COINS}
    cells = {(c, y): trades(bars[c], f"{y}-01-01", f"{y}-12-31 23:00") for c, y in DISCOVERY}
    disc = discovery(cells)
    res = {"discovery": disc, "dropped": {f"{c} {y}": t.attrs["dropped"] for (c, y), t in cells.items()}}
    print("H-EX-1 discovery (2024-2025, 18 cells):")
    for rid, r in disc["rules"].items():
        print(f"  {rid}: positive {r['positive_cells']}/18  pooled {r['pooled_mean']:+.4f}pp  "
              f"outcomes {r['detail']['outcomes']}  hours {r['detail']['mean_hours']:.1f}")
    print(f"  -> {disc['verdict']} {disc['selected'] or ''}")
    conf_cells = {c: trades(bars[c], *CONFIRM) for c in COINS}
    if disc["selected"]:
        res["confirmation"] = confirmation(conf_cells, disc["selected"])
        r = res["confirmation"]
        print(f"H-EX-2 confirmation ({disc['selected']}): {r['verdict']}  pooled {r['pooled_mean']:+.4f}pp  "
              f"CI90 [{r['ci90_daily'][0]:+.4f}, {r['ci90_daily'][1]:+.4f}]  positive {r['positive_cells']}/9")
    res["reported_2026"] = {rid: describe(pd.concat([t[t.rule == rid] for t in conf_cells.values()])) for rid in RULES}
    if args.picks:
        res["picks_replay"] = replay_picks(args.picks, bars)
    if args.out:
        Path(args.out).write_text(json.dumps(res, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
