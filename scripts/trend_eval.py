#!/usr/bin/env python3
"""H-TF1: Nakhoda's Donchian 20/10 on crypto it never saw (XRP, ADA, LINK, AVAX).

Pre-registration: `docs/superpowers/specs/2026-12-03-trend-donchian-prereg.md`. Offline, on a
workstation.

The rule and the three criteria are Nakhoda's, vendored unchanged. Each function below names
its source in `../Nakhoda`, and a test checks them against the sibling repo when it is
present:
- `nakhoda/research/allocation.py`: donchian_state, donchian, run_allocation,
  portfolio_curve, max_drawdown, switch_count, WARMUP_BARS, COST_PER_SWITCH;
- `nakhoda/research/metrics.py`: annualised_edge;
- `scripts/run_oos_validation.py`: _pool, curve_years, matched, breadth, _compose,
  random_weights, _random_baseline.

    ./venv/bin/python scripts/trend_eval.py --count-only       # smoke: spans, switches, time in market
    ./venv/bin/python scripts/trend_eval.py --out data/local_tests/htf.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

COINS = ("XRP", "ADA", "LINK", "AVAX")          # not in Nakhoda's research.yaml universe
OVERLAP = ("BTC", "ETH", "SOL", "BNB", "DOGE")  # in Nakhoda; reported after its data ended only
END = "2026-11-30"                              # last bar: the day closing 2026-11-30 24:00 UTC
NAKHODA_END = "2026-09-01"
ENTRY_LEN, EXIT_LEN = 20, 10
WARMUP_BARS = 30
COST_PER_SWITCH = 0.0015
TARGET = 35.0
YEAR_MS = 365.25 * 86400 * 1000
SEEDS = 200
EDGE_MIN, BREADTH_MIN = 0.03, 0.60


# ── allocation.py ──────────────────────────────────────────────────────────────────────
def donchian_state(df, n_in=ENTRY_LEN, n_out=EXIT_LEN):
    c, h, l = df["close"].astype(float), df["high"].astype(float), df["low"].astype(float)
    upper = h.rolling(n_in).max().shift(1)
    lower = l.rolling(n_out).min().shift(1)
    sig = pd.Series(np.nan, index=c.index)
    sig[c > upper] = 1.0
    sig[c < lower] = 0.0
    return sig.ffill().fillna(0.0)


def donchian(df, n_in=ENTRY_LEN, n_out=EXIT_LEN):
    return donchian_state(df, n_in, n_out).shift(1).fillna(0.0)


def _switches(weight, warmup):
    w = weight.to_numpy(dtype=float).copy()
    w[:warmup + 1] = 0.0
    return np.abs(np.diff(w, prepend=0.0))


def switch_count(weight, warmup=WARMUP_BARS):
    return int(_switches(pd.Series(weight).astype(float), warmup).sum())


def run_allocation(close, weight, cost=COST_PER_SWITCH, warmup=WARMUP_BARS):
    close = pd.Series(close).astype(float)
    w = pd.Series(weight).astype(float)
    ret = np.r_[1.0, close.to_numpy()[1:] / close.to_numpy()[:-1]]
    wv = w.to_numpy().copy()
    wv[:warmup + 1] = 0.0
    step = (wv * ret + (1.0 - wv)) * (1.0 - cost * _switches(w, warmup))
    step[:warmup + 1] = 1.0
    return pd.Series(np.cumprod(step), index=close.index)


def portfolio_curve(curves):
    if not curves:
        return pd.Series(dtype=float)
    return pd.concat(curves, axis=1).sort_index().ffill().dropna().mean(axis=1)


def max_drawdown(curve):
    x = pd.Series(curve).to_numpy(dtype=float)
    if x.size < 2:
        return 0.0
    return float(((x - np.maximum.accumulate(x)) / np.maximum.accumulate(x)).min() * 100)


def summarise(curve):
    x = pd.Series(curve).to_numpy(dtype=float)
    return {"return_pct": float((x[-1] - 1.0) * 100) if x.size else 0.0, "max_drawdown": max_drawdown(curve)}


# ── metrics.py ─────────────────────────────────────────────────────────────────────────
def annualised_edge(strategy_return_pct, hold_return_pct, years):
    if years <= 0:
        return 0.0
    a = 1.0 + strategy_return_pct / 100.0
    b = 1.0 + hold_return_pct / 100.0
    if a <= 0 or b <= 0:
        return float(a - b)
    return float((a / b) ** (1.0 / years) - 1.0)


# ── run_oos_validation.py ──────────────────────────────────────────────────────────────
def _pool(curves):
    start = max(c.index.min() for c in curves.values())
    aligned = {}
    for t, c in curves.items():
        c = c[c.index >= start]
        if len(c):
            aligned[t] = c / c.iloc[0]
    return portfolio_curve(aligned)


def curve_years(curve):
    if len(curve) < 2:
        return 0.0
    return (curve.index.max() - curve.index.min()) / YEAR_MS


def evaluate(frames, tickers, alloc, cost, weights_for):
    curves = {}
    for t in tickers:
        df = frames[t]
        if len(df) < WARMUP_BARS + 2:
            continue
        w = weights_for(df, t) if weights_for is not None else pd.Series(1.0, index=df.index)
        if weights_for is None:
            w.iloc[:WARMUP_BARS + 1] = 0.0
        curves[t] = run_allocation(df["close"], w * alloc, cost=cost)
    if not curves:
        return None
    curve = _pool(curves)
    out = summarise(curve)
    out["n"] = len(curves)
    out["curve"] = curve
    return out


def matched(frames, tickers, cost, weights_for):
    lo, hi = 0.02, 5.0
    for _ in range(20):
        mid = (lo + hi) / 2
        r = evaluate(frames, tickers, mid, cost, weights_for)
        if r is None:
            return None, None
        if abs(r["max_drawdown"]) > TARGET:
            hi = mid
        else:
            lo = mid
    result = evaluate(frames, tickers, lo, cost, weights_for)
    result["converged"] = abs(abs(result["max_drawdown"]) - TARGET) < 1.0
    return lo, result


def rule_weights(df, ticker=None):
    return donchian(df)


def breadth(frames, tickers, cost):
    beat, n, per = 0, 0, {}
    for t in tickers:
        _, r = matched(frames, [t], cost, rule_weights)
        _, h = matched(frames, [t], cost, None)
        if r is None or h is None:
            continue
        n += 1
        won = r["return_pct"] > h["return_pct"]
        beat += won
        per[t] = {"rule_return": r["return_pct"], "hold_return": h["return_pct"], "beats": bool(won),
                  "edge": annualised_edge(r["return_pct"], h["return_pct"], curve_years(r["curve"]))}
    return (beat / n if n else 0.0), n, per


def _compose(total, parts, minimum, rng):
    if parts <= 0:
        return np.array([], dtype=int)
    slack = total - parts * minimum
    if slack < 0:
        return None
    cuts = np.sort(rng.integers(0, slack + 1, parts - 1)) if parts > 1 else np.array([], dtype=int)
    return np.diff(np.r_[0, cuts, slack]).astype(int) + minimum


def random_weights(index, switches, time_in_market, seed):
    rng = np.random.default_rng(seed)
    n = len(index)
    w = np.zeros(n)
    start = WARMUP_BARS + 1
    usable = n - start
    if usable <= 1 or switches < 1:
        return pd.Series(w, index=index)
    held = max(0, min(int(round(usable * time_in_market)), usable))
    if held == 0:
        return pd.Series(w, index=index)
    gap = usable - held
    k = max(1, switches // 2)
    k = min(k, held, gap + 1)
    blocks = _compose(held, k, 1, rng)
    gaps = _compose(gap - (k - 1), k + 1, 0, rng)
    gaps[1:k] += 1
    pos = start + gaps[0]
    for i in range(k):
        w[pos:pos + blocks[i]] = 1.0
        pos += blocks[i] + gaps[i + 1]
    return pd.Series(w, index=index)


def random_baseline(frames, tickers, cost, seeds=SEEDS):
    params = {}
    for t in tickers:
        w = donchian(frames[t])
        params[t] = (switch_count(w), float(w.iloc[WARMUP_BARS + 1:].mean()))
    _, hold_r = matched(frames, tickers, cost, None)
    if hold_r is None:
        return 0.0
    yrs = curve_years(hold_r["curve"])
    edges = []
    for seed in range(seeds):
        def wf(df, ticker, _seed=seed):
            sw, tim = params[ticker]
            return random_weights(df.index, sw, tim, _seed)
        _, r = matched(frames, tickers, cost, wf)
        if r is not None:
            edges.append(annualised_edge(r["return_pct"], hold_r["return_pct"], yrs))
    return float(np.mean(edges)) if edges else 0.0


# ── H-TF1 ──────────────────────────────────────────────────────────────────────────────
def verdict(frames, tickers=COINS, cost=COST_PER_SWITCH, seeds=SEEDS):
    _, res = matched(frames, list(tickers), cost, rule_weights)
    _, hold = matched(frames, list(tickers), cost, None)
    years = curve_years(res["curve"])
    edge = annualised_edge(res["return_pct"], hold["return_pct"], years)
    br, n, per = breadth(frames, tickers, cost)
    rand = random_baseline(frames, list(tickers), cost, seeds)
    fails = []
    if edge < EDGE_MIN:
        fails.append("edge")
    if br < BREADTH_MIN:
        fails.append("breadth")
    if edge - rand <= 0:
        fails.append("random")
    return {"verdict": "PASS" if not fails else "FAIL", "fails": fails, "edge": edge, "years": years,
            "breadth": br, "breadth_n": n, "per_sleeve": per, "random_edge": rand, "edge_over_random": edge - rand,
            "converged": bool(res["converged"] and hold["converged"]),
            "rule_return": res["return_pct"], "hold_return": hold["return_pct"]}


def load_daily(coin, cache, end=END, fetch=None):
    """Binance spot 1d bars from the first listed bar through `end`, indexed by open time in
    ms (Nakhoda's convention), cached as CSV."""
    path = Path(cache) / f"{coin}_1d.csv"
    if path.exists():
        df = pd.read_csv(path, index_col=0)
    else:
        if fetch is None:
            from signals.ohlcv import _fetch_ohlcv_range as fetch
        bars = fetch(f"{coin}/USDT", "1d", int(pd.Timestamp("2017-01-01").timestamp() * 1000),
                     int(pd.Timestamp(end).timestamp() * 1000))
        df = pd.DataFrame(bars, columns=["ts", "open", "high", "low", "close", "volume"]).set_index("ts")
        df = df[~df.index.duplicated()].sort_index()
        path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(path)
    df.index = df.index.astype("int64")
    return df[df.index <= int(pd.Timestamp(end).timestamp() * 1000)][["high", "low", "close"]].astype(float)


def vol_scaled_weights(df, ticker=None, window=30):
    """Reported only: the rule's weight x (1 / realised 30-day vol), normalised to mean 1 over
    the bars the rule holds; known at the previous close."""
    w = donchian(df)
    vol = df["close"].pct_change().rolling(window).std().shift(1)
    inv = (1.0 / vol).replace([np.inf, -np.inf], np.nan)
    held = inv[w > 0]
    scale = inv / held.mean() if held.notna().any() else inv * 0
    return (w * scale.fillna(0.0)).clip(upper=3.0)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default="data/local_tests/htf")
    ap.add_argument("--count-only", action="store_true")
    ap.add_argument("--seeds", type=int, default=SEEDS, help="the prereg's 200; lower only for a dry run")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    from scripts.gates_candle_ic import fresh_connections
    fresh_connections()
    frames = {c: load_daily(c, args.cache) for c in COINS + OVERLAP}
    if args.count_only:
        for c in COINS + OVERLAP:
            df = frames[c]
            w = donchian(df)
            print(f"{c:5} bars {len(df)}  {pd.to_datetime(df.index[0], unit='ms').date()} -> "
                  f"{pd.to_datetime(df.index[-1], unit='ms').date()}  switches {switch_count(w)}  "
                  f"time in market {w.iloc[WARMUP_BARS + 1:].mean():.2f}", flush=True)
        return 0
    v = verdict(frames, COINS, COST_PER_SWITCH, args.seeds)
    print(f"H-TF1 -> {v['verdict']}  fails {v['fails']}")
    print(f"   pooled edge {v['edge']*100:+.1f}%/yr over {v['years']:.1f}y (need >= +3.0)   "
          f"breadth {v['breadth']*100:.0f}% of {v['breadth_n']} (need >= 60)   "
          f"random {v['random_edge']*100:+.1f}%/yr, edge over random {v['edge_over_random']*100:+.1f}%/yr (need > 0)")
    for t, x in v["per_sleeve"].items():
        print(f"   {t:5} rule {x['rule_return']:+.0f}%  hold {x['hold_return']:+.0f}%  edge {x['edge']*100:+.1f}%/yr  "
              f"{'beats' if x['beats'] else 'loses'}")
    rep = {"cost_sensitivity": {}, "unscaled": {}, "overlap_after_nakhoda": {}}
    for cost in (0.0010, 0.0020):
        _, r = matched(frames, list(COINS), cost, rule_weights)
        _, h = matched(frames, list(COINS), cost, None)
        rep["cost_sensitivity"][cost] = annualised_edge(r["return_pct"], h["return_pct"], curve_years(r["curve"]))
    for t in COINS:
        df = frames[t]
        w = donchian(df)
        rc, hc = run_allocation(df["close"], w), run_allocation(df["close"], pd.Series(1.0, index=df.index).where(
            np.arange(len(df)) > WARMUP_BARS, 0.0))
        rep["unscaled"][t] = {"rule": summarise(rc), "hold": summarise(hc), "switches": switch_count(w),
                              "time_in_market": float(w.iloc[WARMUP_BARS + 1:].mean())}
    cut = int(pd.Timestamp(NAKHODA_END).timestamp() * 1000)
    for t in OVERLAP:
        df = frames[t]
        w = donchian(df)
        m = df.index >= cut
        if m.sum() > 1:
            ret = df["close"][m].pct_change().fillna(0).to_numpy()
            rep["overlap_after_nakhoda"][t] = {"rule_pct": float((np.prod(1 + w[m].to_numpy() * ret) - 1) * 100),
                                               "hold_pct": float((df["close"][m].iloc[-1] / df["close"][m].iloc[0] - 1) * 100),
                                               "in_market": float(w[m].mean())}
    _, rv = matched(frames, list(COINS), COST_PER_SWITCH, vol_scaled_weights)
    _, h = matched(frames, list(COINS), COST_PER_SWITCH, None)
    rep["vol_scaled_edge"] = annualised_edge(rv["return_pct"], h["return_pct"], curve_years(rv["curve"]))
    print(f"   reported: cost 0.10% {rep['cost_sensitivity'][0.0010]*100:+.1f}%/yr, 0.20% "
          f"{rep['cost_sensitivity'][0.0020]*100:+.1f}%/yr; vol-scaled {rep['vol_scaled_edge']*100:+.1f}%/yr")
    if args.out:
        v.pop("curve", None)
        Path(args.out).write_text(json.dumps({"verdict": v, "reported": rep}, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
