#!/usr/bin/env python3
"""H-ST / H-G3: do the BTC bot's gates select, measured per candle?

Pre-registration: `docs/superpowers/specs/2026-11-29-gates-per-candle-prereg.md`. Offline,
on a workstation, never on the VPS.

Every candle on which the engine produced a BUY or SELL is a unit:
- **H-ST:** the engine's `short_term` veto, in futures 1h and spot 4h. Each signal is
  scored with `short_term` ablated, then again with the live veto set. A signal the live
  run turns into HOLD is **vetoed**; every other signal is **passed**.
- **H-G3:** the futures Phase 3 stack, on signals that clear every engine veto. A signal
  is **blocked** when `backtest._failing_gates` names any gate in STACK.

The outcome is the forward return over 24h in the signal's direction. The statistic is
D = mean(passed) - mean(blocked), with a 7-day block bootstrap over UTC days.

    ./venv/bin/python scripts/gates_candle_ic.py --count-only       # smoke: counts, no returns
    ./venv/bin/python scripts/gates_candle_ic.py --out data/local_tests/hst.json
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

logger = logging.getLogger(__name__)

MODES = {"futures": "1h", "spot": "4h"}
BARS_PER_H = {"1h": 1, "4h": 0.25}
WINDOWS = {"discovery": ("2019-01-01", "2022-12-31 23:59"),
           "confirmation": ("2023-01-01", "2026-10-31 23:59")}
H_HOURS, H72 = 24, 72
STACK = ("fakeout_first", "regime_counter", "trend_confluence", "psy_sl_first", "sr_first")
BLOCK_DAYS, N_BOOT, SEED = 7, 5000, 2026
MIN_N, ALPHA = 100, 0.05
TESTS = (("H-ST", "futures"), ("H-ST", "spot"), ("H-G3", "futures"))


def _live_vetoes(mode):
    from config import VETOES_DISABLED
    return frozenset(VETOES_DISABLED.get(mode, frozenset()))


def sma5_slope(window):
    """The veto's own measure, as signals/engine.py computes it: the 5-bar SMA's change
    over the last 5 bars, in units of the bar's ATR(14)."""
    sma5 = window["close"].rolling(5).mean()
    atr = float(window["ATR_14"].iloc[-1])
    return float((sma5.iloc[-1] - sma5.iloc[-5]) / atr) if atr > 0 else 0.0


def score(window, htf, mode, threshold, gates_disabled):
    from signals.engine import generate_signals
    from signals.indicators import detect_support_resistance
    return generate_signals(window, htf=htf, market_structure=None,
                            sr=detect_support_resistance(window), mode=mode,
                            threshold_override=threshold, gates_disabled=gates_disabled)


def candle_rows(df, htf_frames, mode, lo, hi, scorer=score, failing=None):
    """One row per candle in [lo, hi] on which the engine, with `short_term` ablated,
    produced a BUY or SELL. Columns: ts, side, vetoed, gates (failing STACK gates, for
    signals that clear every live veto), slope, idx (position in `df`)."""
    from backtest import LIVE_BASE_BARS, _htf_at, _live_indicators, _vwap_period
    from config import SIGNAL_THRESHOLD, SPOT_THRESHOLD
    if failing is None:
        from backtest import _failing_gates as failing
    tf = MODES[mode]
    threshold = SPOT_THRESHOLD if mode == "spot" else SIGNAL_THRESHOLD
    live = _live_vetoes(mode)
    ablated = tuple(sorted(live | {"short_term"}))
    first = max(LIVE_BASE_BARS - 1, int(df.index.searchsorted(pd.Timestamp(lo))))
    last = int(df.index.searchsorted(pd.Timestamp(hi), side="right"))
    rows = []
    for i in range(first, last):
        if (i - first) % 5000 == 0:
            logger.info("%s %s .. %s: candle %d of %d", mode, lo, hi, i - first, last - first)
        window = _live_indicators(df.iloc[max(0, i - LIVE_BASE_BARS + 1): i + 1], _vwap_period(tf))
        try:
            htf = _htf_at(htf_frames, window.index[-1]) if htf_frames else None
        except Exception:  # noqa: BLE001 - as backtest: no HTF is a degraded candle
            htf = None
        a = scorer(window, htf, mode, threshold, ablated)
        if a["type"] not in ("BUY", "SELL"):
            continue
        b = scorer(window, htf, mode, threshold, tuple(sorted(live)))
        vetoed = b["type"] == "HOLD"
        stack = None
        if not vetoed and mode == "futures":
            stack = [g for g in failing(b, mode, window, None) if g in STACK]
        rows.append({"ts": window.index[-1], "idx": i, "side": a["type"], "vetoed": vetoed,
                     "gates": stack, "slope": sma5_slope(window)})
    return pd.DataFrame(rows)


def add_returns(rows, df, tf):
    """Directional forward returns at 24h and 72h (pp), from the candle's close. A candle
    whose horizon runs past the data gets NaN and is dropped from that horizon's figures."""
    close = df["close"].to_numpy(float)
    out = rows.copy()
    for h, col in ((H_HOURS, "r24"), (H72, "r72")):
        k = int(round(h * BARS_PER_H[tf]))
        fwd = np.array([close[i + k] / close[i] - 1 if i + k < len(close) else np.nan
                        for i in out["idx"]]) * 100
        out[col] = np.where(out["side"] == "BUY", 1, -1) * fwd
    return out


def diff_boot(passed, blocked, block_days=BLOCK_DAYS, n_boot=N_BOOT, seed=SEED):
    """(D, ci90, one-sided p = share of D* <= 0). `passed` / `blocked`: Series of returns
    indexed by timestamp. Days are resampled in moving blocks; each draw recomputes both
    means over the candles of the drawn days."""
    d = float(passed.mean() - blocked.mean())
    days = sorted(set(pd.DatetimeIndex(passed.index).normalize()) | set(pd.DatetimeIndex(blocked.index).normalize()))
    n = len(days)
    if n < 2 * block_days or not len(passed) or not len(blocked):
        return d, (float("nan"), float("nan")), float("nan")
    pos = {day: j for j, day in enumerate(days)}
    def per_day(s):
        g = s.groupby(pd.DatetimeIndex(s.index).normalize())
        sums, cnts = np.zeros(n), np.zeros(n)
        for day, v in g:
            sums[pos[day]], cnts[pos[day]] = v.sum(), len(v)
        return sums, cnts
    ps, pc = per_day(passed)
    bs, bc = per_day(blocked)
    rng = np.random.default_rng(seed)
    k = -(-n // block_days)
    starts = rng.integers(0, n - block_days + 1, size=(n_boot, k))
    idx = (starts[:, :, None] + np.arange(block_days)).reshape(n_boot, -1)[:, :n]
    with np.errstate(invalid="ignore", divide="ignore"):
        ds = ps[idx].sum(1) / pc[idx].sum(1) - bs[idx].sum(1) / bc[idx].sum(1)
    ds = ds[np.isfinite(ds)]
    return d, (float(np.percentile(ds, 5)), float(np.percentile(ds, 95))), float((ds <= 0).mean())


def split(rows, test):
    """(passed, blocked) Series of r24 for one test."""
    r = rows.dropna(subset=["r24"]).set_index("ts")
    if test == "H-ST":
        return r.loc[~r.vetoed, "r24"], r.loc[r.vetoed, "r24"]
    s = r[~r.vetoed]
    blocked = s["gates"].map(bool)
    return s.loc[~blocked, "r24"], s.loc[blocked, "r24"]


def holm(ps, alpha=ALPHA):
    live = sorted((p, k) for k, p in ps.items() if np.isfinite(p))
    out = set()
    for i, (p, k) in enumerate(live):
        if p > alpha / (len(live) - i):
            break
        out.add(k)
    return out


def verdicts(stats):
    """stats: {(test, mode): {"disc": {"d", "n_pass", "n_block"}, "conf": {..., "p"}}}."""
    powered = {k: all(s[w]["n_pass"] >= MIN_N and s[w]["n_block"] >= MIN_N for w in ("disc", "conf"))
               for k, s in stats.items()}
    rej = holm({k: s["conf"]["p"] for k, s in stats.items() if powered[k]})
    out = {}
    for k, s in stats.items():
        d1, d2 = s["disc"]["d"], s["conf"]["d"]
        if not powered[k]:
            out[k] = "INCONCLUSIVE"
        elif d1 > 0 and d2 > 0 and k in rej:
            out[k] = "PASS"
        elif d1 <= 0 and d2 <= 0:
            out[k] = "FAIL"
        else:
            out[k] = "INCONCLUSIVE"
    return out


def reported(rows, test):
    """Never criteria: D by side, D at 72h, base rate, and (H-ST) slope buckets / (H-G3)
    gate shares."""
    r = rows.dropna(subset=["r24"])
    passed, blocked = split(rows, test)
    out = {"base_rate_r24": {s: float(r.loc[r.side == s, "r24"].mean()) for s in ("BUY", "SELL")}}
    for side in ("BUY", "SELL"):
        sub = rows[rows.side == side]
        p, b = split(sub, test)
        out[f"d_{side}"] = float(p.mean() - b.mean()) if len(p) and len(b) else None
        out[f"n_{side}"] = [int(len(p)), int(len(b))]
    r72 = rows.dropna(subset=["r72"]).copy()
    r72["r24"] = r72["r72"]
    p, b = split(r72, test)
    out["d_72h"] = float(p.mean() - b.mean()) if len(p) and len(b) else None
    if test == "H-ST":
        v = rows[rows.vetoed]
        out["slope_vetoed_quantiles"] = v.slope.abs().quantile([.1, .5, .9]).round(2).tolist() if len(v) else []
    else:
        s = rows[~rows.vetoed & rows.gates.map(bool)]
        out["gate_share"] = {g: float(s.gates.map(lambda x, g=g: g in x).mean()) for g in STACK} if len(s) else {}
    return out


def fresh_connections():
    """Every exchange request on a new connection. Computing the HTF series takes minutes of
    CPU between fetches, and the pooled connection to the data mirror dies in that gap: the
    next request hung until its timeout, every time (smoke runs 2026-11-29). Patched here,
    in the research script only; signals/ is not touched during a run."""
    from signals.market_data import exchange
    for name in ("_primary", "_mirror"):
        ex = getattr(exchange, name, None)
        if ex is None or getattr(ex, "_fresh", False):
            continue
        real = ex.fetch

        def fetch(*a, _real=real, _ex=ex, **k):
            try:
                _ex.session.close()
            except Exception:  # noqa: BLE001
                pass
            return _real(*a, **k)
        ex.fetch = fetch
        ex._fresh = True


def load(mode, lo, hi, cache=None, symbol="BTC/USDT"):
    """OHLCV and HTF frames for one mode, window and symbol, as backtest.run_backtest loads
    them. `symbol` is BTC for H-ST/H-G3; H-SS (scripts/sell_side_gates.py) passes altcoins."""
    from backtest import LIVE_BASE_BARS, MIN_WARMUP, _load_htf_series, _vwap_period
    from signals.ohlcv import fetch_ohlcv_df
    tf = MODES[mode]
    warm = max(MIN_WARMUP, LIVE_BASE_BARS)
    since = int((pd.Timestamp(lo) - pd.Timedelta(hours=4 if tf == "4h" else 1) * warm).timestamp() * 1000)
    until = int((pd.Timestamp(hi) + pd.Timedelta(hours=H72 + 8)).timestamp() * 1000)
    # HTF first: it is a few small requests, and the long base-bar paging that follows is
    # what the data mirror throttles (a smoke run timed out on the 1d fetch made after it).
    htf = _load_htf_series(symbol, tf, 0, start=lo, end=hi)
    df = fetch_ohlcv_df(symbol, tf, since=since, until=until, vwap_period=_vwap_period(tf))
    return df, htf


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default="data/local_tests/hst")
    ap.add_argument("--count-only", action="store_true", help="smoke run: counts only, no returns")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    fresh_connections()
    cache = Path(args.cache)
    cache.mkdir(parents=True, exist_ok=True)
    frames = {}
    for mode, tf in MODES.items():
        for w, (lo, hi) in WINDOWS.items():
            path = cache / f"{mode}_{w}.pkl"
            raw = cache / f"{mode}_{w}_data.pkl"
            if path.exists():
                rows, df = pd.read_pickle(path)
            else:
                if raw.exists():
                    df, htf = pd.read_pickle(raw)
                for attempt in range(5 if not raw.exists() else 0):          # a Binance timeout must not kill the run
                    try:
                        df, htf = load(mode, lo, hi)
                        break
                    except Exception as exc:  # noqa: BLE001
                        if attempt == 4:
                            raise
                        logger.warning("fetch failed (%s), retry %d in 60 s", exc, attempt + 1)
                        import time
                        time.sleep(60)
                if not raw.exists():
                    pd.to_pickle((df, htf), raw)
                rows = candle_rows(df, htf, mode, lo, hi)
                pd.to_pickle((rows, df[["close"]]), path)
            frames[(mode, w)] = (rows, df)
            if args.count_only:
                st = rows[~rows.vetoed]
                print(f"{mode:8} {w:12} signals {len(rows)}  short_term vetoed {int(rows.vetoed.sum())}  "
                      + (f"stack-blocked {int(st.gates.map(bool).sum())} stack-passed {int((~st.gates.map(bool)).sum())}"
                         if mode == "futures" else ""))
    if args.count_only:
        return 0
    stats, rep = {}, {}
    for test, mode in TESTS:
        k = (test, mode)
        stats[k] = {}
        for w, short in (("discovery", "disc"), ("confirmation", "conf")):
            rows, df = frames[(mode, w)]
            rows = add_returns(rows, df, MODES[mode])
            p, b = split(rows, test)
            d, ci, pv = diff_boot(p, b)
            stats[k][short] = {"d": d, "ci90": ci, "p": pv, "n_pass": int(len(p)), "n_block": int(len(b)),
                               "mean_pass": float(p.mean()), "mean_block": float(b.mean())}
            rep[f"{test} {mode} {w}"] = reported(rows, test)
    v = verdicts(stats)
    for k, s in stats.items():
        print(f"{k[0]} {k[1]:8} -> {v[k]}")
        for w in ("disc", "conf"):
            x = s[w]
            print(f"   {w}: D {x['d']:+.3f}pp CI [{x['ci90'][0]:+.3f}, {x['ci90'][1]:+.3f}] p {x['p']:.4f} "
                  f"pass {x['n_pass']} ({x['mean_pass']:+.3f}) block {x['n_block']} ({x['mean_block']:+.3f})")
    if args.out:
        Path(args.out).write_text(json.dumps({"stats": {" ".join(k): s for k, s in stats.items()},
                                              "verdicts": {" ".join(k): x for k, x in v.items()},
                                              "reported": rep}, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
