#!/usr/bin/env python3
"""H-XS: does ranking the 9 scanner coins against each other pick direction?

Pre-registration: `docs/superpowers/specs/2026-12-03-cross-sectional-prereg.md`. Offline, on
a workstation.
- **H-XS-M, 3-week momentum:** every Monday 00:00 UTC, rank coins by their 21-day return;
  long the top 2, short the bottom 2; hold 7 days.
- **H-XS-R, 1-day reversal:** every day 00:00 UTC, rank coins by their 24h return; long the
  bottom 2, short the top 2; hold 24h.

The period's net return is mean(long) - mean(short) - 0.10 pp per leg opened or replaced
(0.20 pp round trip on a half-side leg). Discovery runs 2022-2023, confirmation 2024-2025.
The test is a moving-block bootstrap with Holm over the two hypotheses.

    ./venv/bin/python scripts/xs_momentum_eval.py --count-only
    ./venv/bin/python scripts/xs_momentum_eval.py --out data/local_tests/hxs.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.exit_rules_eval import COINS  # noqa: E402

WINDOWS = {"discovery": ("2022-01-01", "2023-12-31"), "confirmation": ("2024-01-01", "2025-12-31")}
LEG_COST = 0.10                       # pp of the period's return per leg opened or replaced
N_LEGS = 2
BOOT, SEED, ALPHA = 5000, 2026, 0.05
# id: (lookback days, hold days, weekday or None for daily, reverse, bootstrap block)
TESTS = {"H-XS-M": (21, 7, 0, False, 4), "H-XS-R": (1, 1, None, True, 7)}


def daily_closes(bars):
    """{coin: 1h frame indexed by bar OPEN} -> daily closes indexed by the close time, 00:00
    UTC (the close of the 23:00 bar)."""
    cols = {}
    for c, df in bars.items():
        last = df[df.index.hour == 23]["close"]
        cols[c] = pd.Series(last.to_numpy(float), index=last.index + pd.Timedelta(hours=1))
    return pd.DataFrame(cols).sort_index()


def rebalances(px, start, end, weekday):
    days = px.index[(px.index >= pd.Timestamp(start)) & (px.index <= pd.Timestamp(end) + pd.Timedelta(hours=23))]
    return [t for t in days if weekday is None or t.weekday() == weekday]


def run(px, dates, lookback, hold, reverse=False, n=N_LEGS, pick=None):
    """One row per rebalance: gross R, cost, net, and the legs. `pick(ranked, n)` overrides the
    ranking (the random baseline). A rebalance whose lookback or hold is not in the data, or
    with fewer than 2n coins priced, is skipped."""
    rows, prev = [], set()
    for t in dates:
        t0, t1 = t - pd.Timedelta(days=lookback), t + pd.Timedelta(days=hold)
        if t0 not in px.index or t1 not in px.index:
            continue
        past = (px.loc[t] / px.loc[t0] - 1).dropna()
        fwd = (px.loc[t1] / px.loc[t] - 1) * 100
        past = past[fwd.reindex(past.index).notna()]
        if len(past) < 2 * n:
            continue
        ranked = list(past.sort_values(ascending=False).index)          # strongest first
        if pick is not None:
            long, short = pick(ranked, n)
        elif reverse:
            long, short = ranked[-n:], ranked[:n]
        else:
            long, short = ranked[:n], ranked[-n:]
        legs = {(c, "L") for c in long} | {(c, "S") for c in short}
        cost = LEG_COST * len(legs - prev)
        gross = float(fwd[long].mean() - fwd[short].mean())
        rows.append({"t": t, "gross": gross, "cost": cost, "net": gross - cost,
                     "long": list(long), "short": list(short),
                     "long_r": float(fwd[long].mean()), "short_r": float(fwd[short].mean()),
                     "all_r": float(fwd[past.index].mean())})
        prev = legs
    return pd.DataFrame(rows, columns=["t", "gross", "cost", "net", "long", "short", "long_r", "short_r", "all_r"])


def boot(x, block, n_boot=BOOT, seed=SEED):
    """(mean, ci90, p = share of bootstrap means <= 0), moving blocks over periods."""
    x = np.asarray(x, float)
    n = len(x)
    if n < 2:
        return float("nan"), (float("nan"), float("nan")), float("nan")
    b = min(block, n)
    rng = np.random.default_rng(seed)
    k = -(-n // b)
    starts = rng.integers(0, n - b + 1, size=(n_boot, k))
    idx = (starts[:, :, None] + np.arange(b)).reshape(n_boot, -1)[:, :n]
    m = x[idx].mean(axis=1)
    return float(x.mean()), (float(np.percentile(m, 5)), float(np.percentile(m, 95))), float((m <= 0).mean())


def holm(ps, alpha=ALPHA):
    live = sorted((p, k) for k, p in ps.items() if p == p)
    out = set()
    for i, (p, k) in enumerate(live):
        if p > alpha / (len(live) - i):
            break
        out.add(k)
    return out


def verdicts(stats):
    """stats: {test: {"discovery": {"mean"}, "confirmation": {"mean", "p"}}}."""
    rej = holm({k: s["confirmation"]["p"] for k, s in stats.items()})
    out = {}
    for k, s in stats.items():
        d, c = s["discovery"]["mean"], s["confirmation"]["mean"]
        out[k] = ("PASS" if d > 0 and c > 0 and k in rej else "FAIL" if not c > 0 else "INCONCLUSIVE")
    return out


def random_baseline(px, dates, lookback, hold, draws=200, seed=SEED):
    rng = np.random.default_rng(seed)

    def pick(ranked, n):
        s = list(rng.permutation(ranked))
        return s[:n], s[n:2 * n]
    g, nt = [], []
    for _ in range(draws):
        r = run(px, dates, lookback, hold, pick=pick)
        g.append(r.gross.mean())
        nt.append(r.net.mean())
    return {"gross_mean": float(np.mean(g)), "net_mean": float(np.mean(nt)), "draws": draws}


def reported(px, test, spec):
    lb, hold, wd, rev, block = spec
    out = {}
    for w, (a, b) in WINDOWS.items():
        dates = rebalances(px, a, b, wd)
        r = run(px, dates, lb, hold, rev)
        o = {"gross": float(r.gross.mean()), "turnover_legs": float((r.cost / LEG_COST).mean()),
             "long_minus_all": float((r.long_r - r.all_r).mean()), "all_minus_short": float((r.all_r - r.short_r).mean()),
             "btc_share": float(np.mean([("BTC" in l) or ("BTC" in s) for l, s in zip(r.long, r.short)])),
             "worst_4w": float(r.net.rolling(max(1, 28 // hold)).sum().min()),
             "lookbacks": {}, "legs": {}, "weekdays": {}}
        for alt in ((7, 14, 28) if test == "H-XS-M" else (3,)):
            o["lookbacks"][alt] = float(run(px, dates, alt, hold, rev).net.mean())
        for n in (1, 3):
            o["legs"][n] = float(run(px, dates, lb, hold, rev, n=n).net.mean())
        if wd is not None:
            for d in range(1, 7):
                o["weekdays"][d] = float(run(px, rebalances(px, a, b, d), lb, hold, rev).net.mean())
        o["random"] = random_baseline(px, dates, lb, hold)
        out[w] = o
    late = rebalances(px, "2026-01-01", "2026-12-31", wd)
    r26 = run(px, late, lb, hold, rev)
    out["2026"] = {"n": int(len(r26)), "net": float(r26.net.mean()) if len(r26) else None}
    return out


REPL_WINDOW = ("2026-01-05", "2026-11-23")           # H-XS2: Mondays whose 7-day hold ends by 2026-11-30
REPL_SINCE, REPL_UNTIL = "2025-11-01", "2026-12-01"


def load_range(coin, cache, since=REPL_SINCE, until=REPL_UNTIL, fetch=None):
    """1h bars for [since, until), cached as CSV (H-XS2's own cache)."""
    path = Path(cache) / f"{coin}_1h.csv"
    if path.exists():
        return pd.read_csv(path, index_col=0, parse_dates=True)
    if fetch is None:
        from signals.ohlcv import _fetch_ohlcv_range as fetch
    bars = fetch(f"{coin}/USDT", "1h", int(pd.Timestamp(since).timestamp() * 1000),
                 int(pd.Timestamp(until).timestamp() * 1000))
    df = pd.DataFrame(bars, columns=["ts", "open", "high", "low", "close", "volume"])
    df.index = pd.to_datetime(df.pop("ts"), unit="ms")
    df = df[~df.index.duplicated()].sort_index()
    df = df[df.index < pd.Timestamp(until)]
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path)
    return df


def replication(px, count_only=False, n_boot=BOOT):
    """H-XS2: H-XS-M unchanged on the 2026 Mondays; one test, alpha 0.05."""
    lb, hold, wd, rev, block = TESTS["H-XS-M"]
    dates = rebalances(px, *REPL_WINDOW, wd)
    r = run(px, dates, lb, hold, rev)
    if r.empty or (r.t.max() + pd.Timedelta(days=hold)) > pd.Timestamp("2026-11-30"):
        assert r.empty, "a hold past 2026-11-30 in H-XS2's window"
    if count_only:
        return {"n": int(len(r)), "first": str(r.t.min()) if len(r) else None, "last": str(r.t.max()) if len(r) else None}
    mean, ci, p = boot(r.net.values, block, n_boot=n_boot)
    verdict = "PASS" if mean > 0 and p <= ALPHA else "FAIL" if not mean > 0 else "INCONCLUSIVE"
    rep = {"gross": float(r.gross.mean()), "turnover_legs": float((r.cost / LEG_COST).mean()),
           "long_minus_all": float((r.long_r - r.all_r).mean()), "all_minus_short": float((r.all_r - r.short_r).mean()),
           "worst_4w": float(r.net.rolling(4).sum().min()),
           "weekdays": {d: float(run(px, rebalances(px, *REPL_WINDOW, d), lb, hold, rev).net.mean()) for d in range(1, 7)},
           "lookbacks": {k: float(run(px, dates, k, hold, rev).net.mean()) for k in (7, 14)},
           "random": random_baseline(px, dates, lb, hold)}
    return {"n": int(len(r)), "mean": mean, "ci90": ci, "p": p, "verdict": verdict, "reported": rep}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default="data/local_tests/hexr")
    ap.add_argument("--count-only", action="store_true", help="smoke: rebalance counts and coverage only")
    ap.add_argument("--out")
    ap.add_argument("--replication", action="store_true", help="H-XS2: the 2026 weeks (own cache)")
    args = ap.parse_args(argv)
    if args.replication:
        from scripts.gates_candle_ic import fresh_connections
        fresh_connections()
        cache = args.cache if args.cache != "data/local_tests/hexr" else "data/local_tests/hxs2"
        px = daily_closes({c: load_range(c, cache) for c in COINS})
        res = replication(px, count_only=args.count_only)
        print(f"H-XS2 daily closes {px.index[0]} -> {px.index[-1]}  missing {int(px.isna().sum().sum())}")
        if args.count_only:
            print(f"H-XS2 rebalances {res['n']}  first {res['first']}  last {res['last']}")
            return 0
        print(f"H-XS2 -> {res['verdict']}  net {res['mean']:+.3f}pp/week  CI [{res['ci90'][0]:+.3f}, "
              f"{res['ci90'][1]:+.3f}]  p {res['p']:.4f}  n {res['n']}")
        if args.out:
            Path(args.out).write_text(json.dumps(res, indent=1, default=str))
        return 0
    from scripts.regime_exits_eval import load_bars
    px = daily_closes({c: load_bars(c, args.cache) for c in COINS})
    if args.count_only:
        print(f"daily closes {px.index[0]} -> {px.index[-1]}  coins {list(px.columns)}  missing {int(px.isna().sum().sum())}")
        for test, (lb, hold, wd, rev, block) in TESTS.items():
            for w, (a, b) in WINDOWS.items():
                r = run(px, rebalances(px, a, b, wd), lb, hold, rev)
                print(f"{test} {w:12} rebalances {len(r)}  first {r.t.min() if len(r) else '-'}  last {r.t.max() if len(r) else '-'}")
        return 0
    stats, rows = {}, {}
    for test, (lb, hold, wd, rev, block) in TESTS.items():
        stats[test] = {}
        for w, (a, b) in WINDOWS.items():
            r = run(px, rebalances(px, a, b, wd), lb, hold, rev)
            mean, ci, p = boot(r.net.values, block)
            stats[test][w] = {"mean": mean, "ci90": ci, "p": p, "n": int(len(r)), "gross": float(r.gross.mean())}
    v = verdicts(stats)
    for test, s in stats.items():
        print(f"{test} -> {v[test]}")
        for w, x in s.items():
            print(f"   {w:12} net {x['mean']:+.3f}pp/period  CI [{x['ci90'][0]:+.3f}, {x['ci90'][1]:+.3f}]  "
                  f"p {x['p']:.4f}  gross {x['gross']:+.3f}  n {x['n']}")
    rep = {t: reported(px, t, spec) for t, spec in TESTS.items()}
    if args.out:
        Path(args.out).write_text(json.dumps({"stats": stats, "verdicts": v, "reported": rep}, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
