#!/usr/bin/env python3
"""H-EXR: does an exit rule chosen by market regime make random entries profitable?

Pre-registration: `docs/superpowers/specs/2026-12-03-regime-exits-prereg.md`. Offline, on a
workstation. The entries, unit, mechanics and costs are H-EX's (`exit_rules_eval.simulate`).
What is new:
- **Regime labels at the entry:**
  - 4h ADX(14) gives TREND (>= 25) and RANGE (< 20);
  - ATR(14) of the 1h bars over its median across the previous 720 hours gives VOL_HIGH
    (> 1.25) and VOL_LOW (< 0.80).
- **Two reversion rules:** M1 and M2.
- **Periods:** discovery 2024-2025, confirmation 2022-2023.

    ./venv/bin/python scripts/regime_exits_eval.py --count-only     # smoke: label counts only
    ./venv/bin/python scripts/regime_exits_eval.py --out data/local_tests/hexr.json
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

from scripts.exit_rules_eval import COINS, ENTRY_HOURS, HOUR, RULES as HEX_RULES, atr_unit, simulate  # noqa: E402

RULES = dict(HEX_RULES, M1=(1.5, 0.75, None, 24), M2=(2.0, 1.0, None, 24))
DISCOVERY_YEARS, CONFIRM_YEARS = (2024, 2025), (2022, 2023)
REGIMES = ("TREND", "RANGE", "VOL_HIGH", "VOL_LOW")
ADX_N, ADX_TREND, ADX_RANGE = 14, 25.0, 20.0
VOL_N, VOL_LOOKBACK, VOL_HIGH, VOL_LOW = 14, 720, 1.25, 0.80
MIN_ENTRIES, MIN_CELLS = 60, 12
BLOCK, N_BOOT, SEED, ALPHA = 7, 5000, 2026, 0.05
SINCE = "2021-10-01"


def _rma(x, n):
    """Wilder's smoothing (alpha = 1/n), NaN until n values have been seen."""
    out = np.full(len(x), np.nan)
    s, k = 0.0, 0
    for i, v in enumerate(x):
        if np.isnan(v):
            continue
        if k < n:
            s += v
            k += 1
            if k == n:
                s /= n
                out[i] = s
        else:
            s = s + (v - s) / n
            out[i] = s
    return out


def adx(h, l, c, n=ADX_N):
    """Wilder's ADX on arrays of one timeframe."""
    up = np.diff(h, prepend=np.nan)
    dn = -np.diff(l, prepend=np.nan)
    pdm = np.where((up > dn) & (up > 0), up, 0.0)
    ndm = np.where((dn > up) & (dn > 0), dn, 0.0)
    prev = np.concatenate([[np.nan], c[:-1]])
    tr = np.nanmax(np.vstack([h - l, np.abs(h - prev), np.abs(l - prev)]), axis=0)
    pdm[0] = ndm[0] = np.nan
    tr[0] = np.nan
    atr, pdi_s, ndi_s = _rma(tr, n), _rma(pdm, n), _rma(ndm, n)
    with np.errstate(invalid="ignore", divide="ignore"):
        pdi, ndi = 100 * pdi_s / atr, 100 * ndi_s / atr
        dx = 100 * np.abs(pdi - ndi) / (pdi + ndi)
    return _rma(dx, n)


def regime_series(df):
    """Per 1h bar (indexed by OPEN time): the trend label from the last 4h bar complete at this
    bar's close, and the volatility label. Closed bars only."""
    h4 = df.resample("4h", origin="epoch").agg({"high": "max", "low": "min", "close": "last",
                                                 "open": "count"}).rename(columns={"open": "n"})
    h4 = h4[h4.n == 4]                                         # complete 4h bars only
    a4 = pd.Series(adx(h4.high.to_numpy(float), h4.low.to_numpy(float), h4.close.to_numpy(float)),
                   index=h4.index + pd.Timedelta(hours=4))       # known at the 4h bar's close
    closes_at = df.index + HOUR
    pos = np.searchsorted(a4.index.values, closes_at.values, side="right") - 1
    adx_at = np.where(pos >= 0, a4.to_numpy()[np.clip(pos, 0, None)], np.nan)
    trend = np.where(adx_at >= ADX_TREND, "TREND", np.where(adx_at < ADX_RANGE, "RANGE", None))
    trend = np.where(np.isnan(adx_at), None, trend)
    h, l, c = (df[k].to_numpy(float) for k in ("high", "low", "close"))
    prev = np.concatenate([[np.nan], c[:-1]])
    tr = np.nanmax(np.vstack([h - l, np.abs(h - prev), np.abs(l - prev)]), axis=0)
    atr = pd.Series(tr).rolling(VOL_N).mean()
    med = atr.shift(1).rolling(VOL_LOOKBACK).median()
    ratio = (atr / med).to_numpy()
    vol = np.where(ratio > VOL_HIGH, "VOL_HIGH", np.where(ratio < VOL_LOW, "VOL_LOW", None))
    vol = np.where(np.isnan(ratio), None, vol)
    return pd.DataFrame({"adx": adx_at, "trend": trend, "vol_ratio": ratio, "vol": vol}, index=df.index)


def trades(df, reg, start, end, rules=RULES):
    """H-EX's entries (00/08/16 UTC closes, both directions) in [start, end], every rule, with
    the entry's regime labels. A trade whose exit falls past `end` is dropped and counted."""
    o, h, l, c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    closes_at = df.index + HOUR
    last = np.searchsorted(closes_at, pd.Timestamp(end), side="right") - 1
    rows, dropped = [], 0
    sel = (closes_at >= pd.Timestamp(start)) & (closes_at <= pd.Timestamp(end)) & np.isin(closes_at.hour, ENTRY_HOURS)
    for i in np.flatnonzero(sel):
        a = atr_unit(h, l, c, i)
        if not a:
            continue
        tl, vl = reg.trend.iat[i], reg.vol.iat[i]
        for rid, rule in rules.items():
            if i + rule[3] > last:
                dropped += 2
                continue
            for d in (1, -1):
                r = simulate(o, h, l, c, i, d, a, rule)
                if r is None:
                    dropped += 1
                    continue
                rows.append({"rule": rid, "entry": closes_at[i], "side": "LONG" if d > 0 else "SHORT",
                             "net": r[0], "outcome": r[1], "hours": r[2], "trend": tl, "vol": vl})
    out = pd.DataFrame(rows, columns=["rule", "entry", "side", "net", "outcome", "hours", "trend", "vol"])
    out.attrs["dropped"] = dropped
    return out


def in_regime(t, regime):
    col = "trend" if regime in ("TREND", "RANGE") else "vol"
    return t[t[col] == regime]


def regime_cells(cells, regime, rid):
    """{cell: mean net} over cells with >= MIN_ENTRIES entries in the regime, for one rule."""
    out = {}
    for key, t in cells.items():
        x = in_regime(t[t.rule == rid], regime)
        if len(x) >= 2 * MIN_ENTRIES:
            out[key] = float(x.net.mean())
    return out


def discovery(cells, rules=RULES):
    """Per regime: qualifying rules (>= 2/3 of >= 12 eligible cells positive) and the one
    with the highest pooled mean."""
    res = {}
    for regime in REGIMES:
        per = {}
        for rid in rules:
            means = regime_cells(cells, regime, rid)
            pooled = pd.concat([in_regime(t[t.rule == rid], regime) for k, t in cells.items() if k in means]) \
                if means else pd.DataFrame(columns=["net"])
            per[rid] = {"eligible": len(means), "positive": sum(m > 0 for m in means.values()),
                        "pooled_mean": float(pooled.net.mean()) if len(pooled) else float("nan"),
                        "cell_means": {f"{k[0]} {k[1]}": v for k, v in means.items()}}
        ok = [r for r, x in per.items() if x["eligible"] >= MIN_CELLS
              and x["positive"] >= math.ceil(2 * x["eligible"] / 3)]
        chosen = max(ok, key=lambda r: per[r]["pooled_mean"]) if ok else None
        res[regime] = {"rules": per, "selected": chosen}
    return res


def lower_bound(x, pct, block=BLOCK, n_boot=N_BOOT, seed=SEED):
    """`pct`-th percentile of moving-block bootstrap means of the series x."""
    x = np.asarray(x, float)
    n = len(x)
    if n < 2:
        return float("nan")
    b = min(block, n)
    rng = np.random.default_rng(seed)
    k = -(-n // b)
    starts = rng.integers(0, n - b + 1, size=(n_boot, k))
    idx = (starts[:, :, None] + np.arange(b)).reshape(n_boot, -1)[:, :n]
    return float(np.percentile(x[idx].mean(axis=1), pct))


def confirmation(cells, regime, rid, k):
    """PASS: pooled > 0, the one-sided (1 - 0.05/k) block-bootstrap lower bound of the daily
    mean > 0, and >= 2/3 of eligible cells positive."""
    means = regime_cells(cells, regime, rid)
    if not means:
        return {"regime": regime, "rule": rid, "verdict": "FAIL", "eligible": 0}
    t = pd.concat([in_regime(x[x.rule == rid], regime) for key, x in cells.items() if key in means])
    daily = t.groupby(pd.DatetimeIndex(t.entry).normalize()).net.mean().sort_index()
    lb = lower_bound(daily.values, 100 * ALPHA / k)
    pos = sum(m > 0 for m in means.values())
    mean = float(t.net.mean())
    ok = mean > 0 and lb > 0 and pos >= math.ceil(2 * len(means) / 3)
    return {"regime": regime, "rule": rid, "verdict": "PASS" if ok else "FAIL", "pooled_mean": mean,
            "lower_bound": lb, "pct": 100 * ALPHA / k, "eligible": len(means), "positive": pos,
            "cell_means": {f"{a} {b}": v for (a, b), v in means.items()}}


def load_bars(coin, cache, fetch=None):
    path = Path(cache) / f"{coin}_1h.csv"
    if path.exists():
        return pd.read_csv(path, index_col=0, parse_dates=True)
    if fetch is None:
        from signals.ohlcv import _fetch_ohlcv_range as fetch
    since = int(pd.Timestamp(SINCE).timestamp() * 1000)
    until = int(pd.Timestamp("2026-01-08").timestamp() * 1000)
    bars = fetch(f"{coin}/USDT", "1h", since, until)
    df = pd.DataFrame(bars, columns=["ts", "open", "high", "low", "close", "volume"])
    df.index = pd.to_datetime(df.pop("ts"), unit="ms")
    df = df[~df.index.duplicated()].sort_index()
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path)
    return df


def build(cache, years, bars=None, regs=None):
    cells = {}
    for c in COINS:
        df = bars[c] if bars else load_bars(c, cache)
        reg = regs[c] if regs else regime_series(df)
        for y in years:
            cells[(c, y)] = trades(df, reg, f"{y}-01-01", f"{y}-12-31 23:00")
    return cells


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default="data/local_tests/hexr")
    ap.add_argument("--count-only", action="store_true", help="smoke: regime label counts per cell, no P&L")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    from scripts.gates_candle_ic import fresh_connections
    fresh_connections()
    bars = {c: load_bars(c, args.cache) for c in COINS}
    regs = {c: regime_series(bars[c]) for c in COINS}
    if args.count_only:
        for c in COINS:
            df, reg = bars[c], regs[c]
            closes_at = df.index + HOUR
            for y in DISCOVERY_YEARS + CONFIRM_YEARS:
                m = (closes_at.year == y) & np.isin(closes_at.hour, ENTRY_HOURS)
                r = reg[m]
                print(f"{c:5} {y}  entries {int(m.sum())}  TREND {int((r.trend == 'TREND').sum())}  "
                      f"RANGE {int((r.trend == 'RANGE').sum())}  VOL_HIGH {int((r.vol == 'VOL_HIGH').sum())}  "
                      f"VOL_LOW {int((r.vol == 'VOL_LOW').sum())}  first bar {df.index[0]}", flush=True)
        return 0
    disc_cells = build(None, DISCOVERY_YEARS, bars, regs)
    disc = discovery(disc_cells)
    print("H-EXR-1 discovery (2024-2025):")
    for regime, r in disc.items():
        line = "  ".join(f"{rid} {x['positive']}/{x['eligible']} {x['pooled_mean']:+.3f}" for rid, x in r["rules"].items())
        print(f"  {regime:8} -> {r['selected'] or 'FAIL'}   {line}")
    chosen = [(g, r["selected"]) for g, r in disc.items() if r["selected"]]
    res = {"discovery": disc, "confirmation": {}}
    if chosen:
        conf_cells = build(None, CONFIRM_YEARS, bars, regs)
        for g, rid in chosen:
            x = confirmation(conf_cells, g, rid, len(chosen))
            res["confirmation"][g] = x
            print(f"H-EXR-2 {g} {rid}: {x['verdict']}  pooled {x.get('pooled_mean', float('nan')):+.4f}  "
                  f"lower({x.get('pct', 0):.2f}%) {x.get('lower_bound', float('nan')):+.4f}  "
                  f"positive {x.get('positive', 0)}/{x['eligible']}")
    else:
        print("H-EXR: no regime selected a rule in discovery; confirmation does not run -> FAIL")
    res["reported"] = {
        "outcomes": {g: {rid: in_regime(pd.concat([t[t.rule == rid] for t in disc_cells.values()]), g)
                         .outcome.value_counts(normalize=True).round(4).to_dict() for rid in RULES} for g in REGIMES},
        "long_short": {g: {rid: [float(in_regime(pd.concat([t[(t.rule == rid) & (t.side == s)] for t in disc_cells.values()]), g).net.mean())
                                 for s in ("LONG", "SHORT")] for rid in RULES} for g in REGIMES},
        "dropped": {f"{c} {y}": t.attrs["dropped"] for (c, y), t in disc_cells.items()}}
    if args.out:
        Path(args.out).write_text(json.dumps(res, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
