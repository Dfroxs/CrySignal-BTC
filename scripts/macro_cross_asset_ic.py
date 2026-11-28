#!/usr/bin/env python3
"""H-MK: do DXY, S&P 500, gold and VIX daily changes predict BTC's next-day return?

Pre-registration: `docs/superpowers/specs/2026-11-28-macro-cross-asset-prereg.md`. Offline, on
a workstation. Yahoo daily closes (dated in each exchange's own time zone) against Binance spot
BTC/USDT daily bars: a print on trading day D is scored against BTC from D+1's open.

    ./venv/bin/python scripts/macro_cross_asset_ic.py [--cache data/local_tests/hmk] [--out r.json]
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# feature: (Yahoo symbol, engine's expected IC sign)
FEATURES = {"dxy_chg": ("DX-Y.NYB", -1), "spx_chg": ("^GSPC", +1),
            "gold_chg": ("GC=F", -1), "vix_chg": ("^VIX", +1)}
EVENTS = {"dxy_chg": ("<", -0.3, ">", 0.3), "spx_chg": (">", 0.5, "<", -0.5),
          "gold_chg": ("<", -0.5, ">", 0.5), "vix_chg": (">", 3.0, None, None)}   # (bull op, x, bear op, x)
DISCOVERY = ("2018-01-01", "2022-12-31")
CONFIRM = ("2023-01-01", "2026-11-20")
ALPHA = 0.05
BLOCK, N_BOOT, SEED = 10, 5000, 2026


def fetch_yahoo(symbol, start="2017-12-01", end="2026-11-28", get=None):
    """{trading date: close}, the date taken in the exchange's own time zone."""
    if get is None:
        import requests
        get = lambda url, params: requests.get(url, params=params, headers={"User-Agent": "Mozilla/5.0"},
                                               timeout=20).json()
    p1 = int(pd.Timestamp(start, tz="UTC").timestamp())
    p2 = int(pd.Timestamp(end, tz="UTC").timestamp())
    j = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}",
            {"period1": p1, "period2": p2, "interval": "1d"})["chart"]["result"][0]
    tz = ZoneInfo(j["meta"].get("exchangeTimezoneName") or "America/New_York")
    closes = j["indicators"]["quote"][0]["close"]
    out = {}
    for ts, c in zip(j["timestamp"], closes):
        if c is not None:
            out[datetime.fromtimestamp(ts, tz).date()] = float(c)
    return pd.Series(out).sort_index()


def fetch_btc(fetch=None):
    """Binance spot BTC/USDT daily (open, close) by UTC date."""
    if fetch is None:
        from signals.ohlcv import _fetch_ohlcv_range as fetch
    bars = fetch("BTC/USDT", "1d", int(pd.Timestamp("2017-12-01").timestamp() * 1000), None)
    df = pd.DataFrame(bars, columns=["ts", "open", "high", "low", "close", "volume"])
    df.index = pd.to_datetime(df.pop("ts"), unit="ms").dt.date
    return df[["open", "close"]]


def frame(series, btc):
    """One row per trading day D: the % change to D, and BTC's 24h / 72h return from D+1's open."""
    chg = series.pct_change() * 100
    days = list(btc.index)
    pos = {d: i for i, d in enumerate(days)}
    rows = []
    for d, x in chg.dropna().items():
        nxt = pd.Timestamp(d) + pd.Timedelta(days=1)
        i = pos.get(nxt.date())
        if i is None or i + 2 >= len(days):
            continue
        o1 = btc["open"].iloc[i]
        rows.append({"date": d, "x": x, "level": series[d],
                     "r24": (btc["close"].iloc[i] / o1 - 1) * 100,
                     "r72": (btc["close"].iloc[i + 2] / o1 - 1) * 100})
    return pd.DataFrame(rows).set_index("date")


def spearman(a, b):
    return float(pd.Series(a).rank().corr(pd.Series(b).rank()))


def boot(x, y, sign, block=BLOCK, n_boot=N_BOOT, seed=SEED):
    """(ic, ci90, one-sided p on the wrong side of 0 for `sign`) by moving blocks over days."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    n = len(x)
    ic = spearman(x, y)
    if n < 2 * block:
        return ic, (float("nan"), float("nan")), float("nan")
    rng = np.random.default_rng(seed)
    k = -(-n // block)
    ics = np.empty(n_boot)
    for b in range(n_boot):
        idx = (rng.integers(0, n - block + 1, k)[:, None] + np.arange(block)).ravel()[:n]
        ics[b] = spearman(x[idx], y[idx])
    p = float((ics * sign <= 0).mean())
    return ic, (float(np.percentile(ics, 5)), float(np.percentile(ics, 95))), p


def holm_reject(ps, alpha=ALPHA):
    """{name: p} -> set of names Holm rejects."""
    out = set()
    live = sorted((p, n) for n, p in ps.items() if np.isfinite(p))
    for i, (p, n) in enumerate(live):
        if p > alpha / (len(live) - i):
            break
        out.add(n)
    return out


def verdicts(stats):
    """stats: {feature: {"sign", "disc_ic", "conf_ic", "conf_ci", "conf_p"}} -> verdict per feature."""
    rej = holm_reject({f: s["conf_p"] for f, s in stats.items()})
    out = {}
    for f, s in stats.items():
        sg, d, c, (lo, hi) = s["sign"], s["disc_ic"], s["conf_ic"], s["conf_ci"]
        if d * sg > 0 and c * sg > 0 and f in rej:
            out[f] = "PASS"
        elif c * sg < 0 and ((sg > 0 and hi < 0) or (sg < 0 and lo > 0)):
            out[f] = "WRONG-WAY"
        elif c * sg < 0:
            out[f] = "FAIL"
        else:
            out[f] = "INCONCLUSIVE"
    return out


def period(df, lo, hi):
    return df[(df.index >= pd.Timestamp(lo).date()) & (df.index <= pd.Timestamp(hi).date())]


def event_excess(df, feat):
    """Reported: mean 24h return on the engine's bullish / bearish event days minus all days."""
    bop, bx, sop, sx = EVENTS[feat]
    cmp = lambda s, op, v: s < v if op == "<" else s > v
    out = {"all_mean": float(df.r24.mean())}
    out["bull_days"] = int(cmp(df.x, bop, bx).sum())
    out["bull_excess"] = float(df.r24[cmp(df.x, bop, bx)].mean() - df.r24.mean())
    if sop:
        out["bear_days"] = int(cmp(df.x, sop, sx).sum())
        out["bear_excess"] = float(df.r24[cmp(df.x, sop, sx)].mean() - df.r24.mean())
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default="data/local_tests/hmk")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    cache = Path(args.cache)
    cache.mkdir(parents=True, exist_ok=True)
    bp = cache / "btc_1d.csv"
    if bp.exists():
        btc = pd.read_csv(bp, index_col=0)
        btc.index = pd.to_datetime(btc.index).date
    else:
        btc = fetch_btc()
        btc.to_csv(bp)
    stats, rep = {}, {}
    for feat, (sym, sign) in FEATURES.items():
        sp = cache / f"{feat}.csv"
        if sp.exists():
            s = pd.read_csv(sp, index_col=0).iloc[:, 0]
            s.index = pd.to_datetime(s.index).date
        else:
            s = fetch_yahoo(sym)
            s.to_csv(sp)
        df = frame(s, btc)
        disc, conf = period(df, *DISCOVERY), period(df, *CONFIRM)
        d_ic, d_ci, _ = boot(disc.x, disc.r24, sign)
        c_ic, c_ci, c_p = boot(conf.x, conf.r24, sign)
        stats[feat] = {"sign": sign, "disc_ic": d_ic, "disc_ci": d_ci, "disc_n": int(len(disc)),
                       "conf_ic": c_ic, "conf_ci": c_ci, "conf_p": c_p, "conf_n": int(len(conf))}
        rep[feat] = {"ic_72h": {"disc": spearman(disc.x, disc.r72), "conf": spearman(conf.x, conf.r72)},
                     "yearly_ic": {str(y): spearman(g.x, g.r24) for y, g in df.groupby(pd.to_datetime(df.index).year)},
                     "quintiles_conf": conf.groupby(pd.qcut(conf.x.rank(method="first"), 5, labels=False)).r24.mean().round(3).to_dict(),
                     "events_disc": event_excess(disc, feat), "events_conf": event_excess(conf, feat)}
        if feat == "vix_chg":
            rep["vix_level"] = {"disc": spearman(disc.level, disc.r24), "conf": spearman(conf.level, conf.r24)}
    v = verdicts(stats)
    for f, s in stats.items():
        print(f"{f:9} expect {'+' if s['sign'] > 0 else '-'}  disc IC {s['disc_ic']:+.4f} (n {s['disc_n']})  "
              f"conf IC {s['conf_ic']:+.4f} CI [{s['conf_ci'][0]:+.4f}, {s['conf_ci'][1]:+.4f}] p {s['conf_p']:.4f} "
              f"(n {s['conf_n']})  -> {v[f]}")
    if args.out:
        Path(args.out).write_text(json.dumps({"stats": stats, "verdicts": v, "reported": rep}, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
