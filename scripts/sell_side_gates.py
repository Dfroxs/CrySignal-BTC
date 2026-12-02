#!/usr/bin/env python3
"""H-SS: do the BTC bot's gates throw away the better shorts? Tested on the scanner's altcoins.

Pre-registration: `docs/superpowers/specs/2026-11-30-sell-side-gates-prereg.md`. Offline, on
a workstation, never on the VPS.

Futures mode (1h) only, SELL signals only. The classification is `gates_candle_ic.py`'s, run
per coin:
- **H-SS-V:** the `short_term` veto (vetoed against passed).
- **H-SS-G:** the Phase 3 stack, on SELLs that clear every engine veto (blocked against
  passed).

**The statistic:** D_SELL = mean(r24 | passed) − mean(r24 | blocked), with r the 24h short
return. It is pooled over the eligible coins, with a 7-day block bootstrap over UTC days
resampled jointly across coins. The hypothesis predicts D_SELL < 0, so p is the share of
D* ≥ 0.

    ./venv/bin/python scripts/sell_side_gates.py --count-only        # smoke: counts, no returns
    ./venv/bin/python scripts/sell_side_gates.py --out data/local_tests/hss.json
"""
from __future__ import annotations

import argparse
import json
import logging
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import gates_candle_ic as g  # noqa: E402

logger = logging.getLogger(__name__)

COINS = ("ETH", "SOL", "BNB", "XRP", "DOGE", "ADA", "LINK", "AVAX")     # = alt_engine_eval.COINS
SPAN = ("2019-01-01", "2026-10-31 23:59")
MODE, TF = "futures", "1h"
HTF_WARM_DAYS = 200                     # the 1d EMA200 needs 200 daily bars before a candle counts
TESTS = ("H-SS-V", "H-SS-G")
MIN_N, MIN_COINS, ALPHA, COST = 100, 5, 0.05, 0.10


def effective_start(lo, htf):
    """The span's start, or later for a coin listed after it: the first candle with a full
    HTF warm-up (the 1d EMA200). 499 base bars of 1h are far inside that."""
    lo = pd.Timestamp(lo)
    if not htf:
        return lo
    firsts = [pd.Timestamp(ct[0]) for _, ct in htf.values() if len(ct)]
    if not firsts:
        return lo
    first = min(firsts)
    first = first.tz_localize(None) if first.tzinfo else first
    return max(lo, first + pd.Timedelta(days=HTF_WARM_DAYS))


def split_sell(rows, test):
    """(passed, blocked) r24 Series of SELL rows, indexed by timestamp, for one test."""
    sell = rows[rows.side == "SELL"]
    return g.split(sell, "H-ST" if test == "H-SS-V" else "H-G3")


def boot_sell(passed, blocked, **kw):
    """(D, ci90, p = share of D* >= 0). gates_candle_ic.diff_boot gives the share of D* <= 0
    for passed - blocked; swapping the arms gives -D, whose share <= 0 is D*'s share >= 0."""
    nd, (lo, hi), p = g.diff_boot(blocked, passed, **kw)
    return -nd, (-hi, -lo), p


def coin_stats(rows, test):
    p, b = split_sell(rows, test)
    return {"d": float(p.mean() - b.mean()) if len(p) and len(b) else None,
            "n_pass": int(len(p)), "n_block": int(len(b)),
            "eligible": len(p) >= MIN_N and len(b) >= MIN_N}


def pooled(rows_by_coin, test, **kw):
    """Pooled D_SELL over the eligible coins, with the joint day-block bootstrap."""
    per = {c: coin_stats(r, test) for c, r in rows_by_coin.items()}
    elig = [c for c, s in per.items() if s["eligible"]]
    ps, bs = [], []
    for c in elig:
        p, b = split_sell(rows_by_coin[c], test)
        ps.append(p)
        bs.append(b)
    if elig:
        d, ci, pv = boot_sell(pd.concat(ps), pd.concat(bs), **kw)
    else:
        d, ci, pv = float("nan"), (float("nan"), float("nan")), float("nan")
    neg = sum(1 for c in elig if per[c]["d"] < 0)
    return {"d": d, "ci90": ci, "p": pv, "per_coin": per, "eligible": elig, "n_negative": neg,
            "n_pass": int(sum(len(x) for x in ps)), "n_block": int(sum(len(x) for x in bs))}


def verdicts(stats, alpha=ALPHA):
    """CONFIRMED: Holm rejects on the pooled p and D_SELL < 0 in >= 2/3 of the eligible coins
    (rounded up). REFUTED: pooled D_SELL >= 0. INCONCLUSIVE: otherwise, or < 5 eligible coins."""
    powered = {k: len(s["eligible"]) >= MIN_COINS for k, s in stats.items()}
    rej = g.holm({k: s["p"] for k, s in stats.items() if powered[k]}, alpha)
    out = {}
    for k, s in stats.items():
        need = math.ceil(2 * len(s["eligible"]) / 3)
        if not powered[k]:
            out[k] = "INCONCLUSIVE"
        elif k in rej and s["n_negative"] >= need:
            out[k] = "CONFIRMED"
        elif s["d"] >= 0:
            out[k] = "REFUTED"
        else:
            out[k] = "INCONCLUSIVE"
    return out


def regime_of(rows, htf):
    """The slow HTF trend (1d for futures) as of each row, from closed HTF bars only."""
    from backtest import _htf_at
    if not htf:
        return pd.Series("NEUTRAL", index=rows.index)
    slow = list(htf)[1]
    return pd.Series([(_htf_at(htf, ts) or {}).get(slow, "NEUTRAL") for ts in rows.ts], index=rows.index)


def reported(rows_by_coin, data_by_coin, test, stats):
    """Never criteria: the BUY control, blocked SELLs against the random SELL baseline (and
    less a 0.10% round trip), D_SELL at 72h, D_SELL by HTF regime, gate shares / slopes."""
    out = {}
    elig = stats["eligible"]
    gtest = "H-ST" if test == "H-SS-V" else "H-G3"
    buy = {}
    for c, rows in rows_by_coin.items():
        p, b = g.split(rows[rows.side == "BUY"], gtest)
        buy[c] = {"d": float(p.mean() - b.mean()) if len(p) and len(b) else None,
                  "n": [int(len(p)), int(len(b))]}
    bp = [g.split(rows_by_coin[c][rows_by_coin[c].side == "BUY"], gtest) for c in elig]
    out["buy_control"] = {"pooled_d": float(pd.concat([x[0] for x in bp]).mean() - pd.concat([x[1] for x in bp]).mean())
                          if bp else None, "per_coin": buy}
    base = {}
    for c in elig:
        df, _ = data_by_coin[c]
        lo = rows_by_coin[c].ts.min()
        cl = df["close"][df.index >= lo].to_numpy(float)
        short = -(cl[24:] / cl[:-24] - 1) * 100
        _, b = split_sell(rows_by_coin[c], test)
        base[c] = {"blocked_mean": float(b.mean()), "random_sell": float(short.mean()),
                   "blocked_less_cost": float(b.mean() - COST)}
    out["blocked_vs_random_sell"] = base
    r72 = []
    for c in elig:
        r = rows_by_coin[c].dropna(subset=["r72"]).copy()
        r["r24"] = r["r72"]
        r72.append(split_sell(r, test))
    out["d_sell_72h"] = (float(pd.concat([x[0] for x in r72]).mean() - pd.concat([x[1] for x in r72]).mean())
                         if r72 else None)
    reg = {}
    for c in elig:
        rows = rows_by_coin[c].copy()
        rows["regime"] = regime_of(rows, data_by_coin[c][1])
        for name, sub in rows.groupby("regime"):
            p, b = split_sell(sub, test)
            acc = reg.setdefault(name, ([], []))
            acc[0].append(p)
            acc[1].append(b)
    out["d_sell_by_regime"] = {k: {"d": float(pd.concat(v[0]).mean() - pd.concat(v[1]).mean()),
                                   "n": [int(sum(map(len, v[0]))), int(sum(map(len, v[1])))]}
                               for k, v in reg.items() if sum(map(len, v[0])) and sum(map(len, v[1]))}
    sells = pd.concat([rows_by_coin[c][rows_by_coin[c].side == "SELL"] for c in elig]) if elig else pd.DataFrame()
    if test == "H-SS-V" and len(sells):
        v = sells[sells.vetoed]
        out["slope_vetoed_quartiles"] = v.slope.abs().quantile([.25, .5, .75]).round(2).tolist() if len(v) else []
    elif len(sells):
        s = sells[~sells.vetoed & sells.gates.map(bool)]
        out["gate_share"] = {x: float(s.gates.map(lambda y, x=x: x in y).mean()) for x in g.STACK} if len(s) else {}
    return out


def load_coin(coin, cache):
    """(rows with returns, (df, htf)) for one coin, cached; a fetch is retried 5 times."""
    path, raw = cache / f"{coin}.pkl", cache / f"{coin}_data.pkl"
    if raw.exists():
        df, htf = pd.read_pickle(raw)
    else:
        for attempt in range(5):          # a Binance timeout must not kill an 8-coin run
            try:
                df, htf = g.load(MODE, *SPAN, symbol=f"{coin}/USDT")
                break
            except Exception as exc:  # noqa: BLE001
                if attempt == 4:
                    raise
                logger.warning("%s fetch failed (%s), retry %d in 60 s", coin, exc, attempt + 1)
                time.sleep(60)
        pd.to_pickle((df, htf), raw)
    if path.exists():
        rows = pd.read_pickle(path)
    else:
        lo = effective_start(SPAN[0], htf)
        logger.info("%s: %d bars from %s, scored from %s", coin, len(df), df.index[0], lo)
        rows = g.candle_rows(df, htf, MODE, str(lo), SPAN[1])
        pd.to_pickle(rows, path)
    return rows, (df, htf)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default="data/local_tests/hss")
    ap.add_argument("--coins", default=",".join(COINS), help="smoke runs only; the prereg is all eight")
    ap.add_argument("--count-only", action="store_true", help="smoke run: counts only, no returns")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    g.fresh_connections()
    cache = Path(args.cache)
    cache.mkdir(parents=True, exist_ok=True)
    coins = [c for c in args.coins.split(",") if c]
    rows_by, data_by = {}, {}
    for c in coins:
        rows, data = load_coin(c, cache)
        data_by[c] = data
        if args.count_only:
            s = rows[rows.side == "SELL"]
            kept = s[~s.vetoed]
            print(f"{c:5} from {rows.ts.min() if len(rows) else '-'}  SELL {len(s)}  "
                  f"vetoed {int(s.vetoed.sum())} passed {len(kept)}  "
                  f"stack-blocked {int(kept.gates.map(bool).sum())} stack-passed {int((~kept.gates.map(bool)).sum())}  "
                  f"(BUY {int((rows.side == 'BUY').sum())})", flush=True)
            continue
        rows_by[c] = g.add_returns(rows, data[0], TF)
    if args.count_only:
        return 0
    if sorted(coins) != sorted(COINS):
        logger.warning("scored on %s, not the prereg's eight coins: not a verdict", coins)
    stats = {t: pooled(rows_by, t) for t in TESTS}
    v = verdicts(stats)
    rep = {t: reported(rows_by, data_by, t, stats[t]) for t in TESTS}
    for t, s in stats.items():
        print(f"{t} -> {v[t]}   pooled D_SELL {s['d']:+.3f}pp CI [{s['ci90'][0]:+.3f}, {s['ci90'][1]:+.3f}] "
              f"p {s['p']:.4f}  pass {s['n_pass']} block {s['n_block']}  "
              f"negative in {s['n_negative']} of {len(s['eligible'])} eligible")
        for c, x in s["per_coin"].items():
            print(f"   {c:5} D {x['d']:+.3f}  pass {x['n_pass']} block {x['n_block']}"
                  + ("" if x["eligible"] else "  (not eligible)") if x["d"] is not None else f"   {c:5} -")
    if args.out:
        Path(args.out).write_text(json.dumps({"stats": stats, "verdicts": v, "reported": rep},
                                             indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
