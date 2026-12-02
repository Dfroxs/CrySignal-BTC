#!/usr/bin/env python3
"""Score H-LV exactly as pre-registered — `docs/superpowers/specs/2026-12-03-live-fields-prereg.md`.

Do the live-only fields the engine scores but no test ever checked predict BTC's next 24h?
Read from futures `cycle_log`, cycles stamped from 2026-11-17 whose forward 24h return
completes by 2027-02-15:
- **H-LV1:** F1 `stable_7d`, the % change of `stablecoin_b` over 168h. IC > 0.
- **H-LV2:** F2 `oi_change`, as logged. IC > 0.
- **H-LV3 (screen):** F3 `dom_24h`, the change in `btc_dom` over 24h. A lead if its 90% CI
  excludes 0.

Spearman IC; 168h moving-block bootstrap, 2,000 resamples, seed 2026; Holm over H-LV1 and
H-LV2. It refuses to compute any IC before 2027-02-15 00:00 UTC; `--smoke` prints counts only.

    ./venv/bin/python scripts/hlv_eval.py --db data/signal_history.db --smoke
    ./venv/bin/python scripts/hlv_eval.py --db data/signal_history.db --out data/scoring/H-LV.json
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from live_ic import _ic, norm_ts, ts_sql  # noqa: E402

FROM = pd.Timestamp("2026-11-17 00:00")          # first cycle never printed (H-L.txt ends 11-16 15:00)
RETURN_BY = pd.Timestamp("2027-02-15 00:00")     # forward returns complete by; also the scoring date
LOOKBACK_H = 168                                 # F1's window; rows before FROM are read for it only
H = 24
BLOCK, N_BOOT, SEED = 168, 2000, 2026
MIN_OBS, ALPHA = 500, 0.05
RAW = ("stablecoin_b", "oi_change", "btc_dom")
DIRECTIONAL = (("H-LV1", "stable_7d"), ("H-LV2", "oi_change"))
SCREEN = ("H-LV3", "dom_24h")


def load(db, mode="futures"):
    """Hourly grid of price and the raw fields for one mode, from LOOKBACK_H hours before
    FROM. A blank or 0 is a failed fetch, so it becomes NaN. Missing hours stay empty, so a
    shift never pairs a cycle with the wrong hour."""
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    start = FROM - pd.Timedelta(hours=LOOKBACK_H + H)
    df = pd.read_sql(f"SELECT timestamp, price, {', '.join(RAW)} FROM cycle_log "
                     f"WHERE mode=? AND {ts_sql('timestamp')} >= ? ORDER BY timestamp",
                     con, params=[mode, norm_ts(start)])
    con.close()
    df.index = pd.to_datetime(df["timestamp"].str.replace("T", " ").str[:19]).dt.floor("h")
    df = df[~df.index.duplicated(keep="first")].drop(columns="timestamp")
    for c in RAW:
        df.loc[df[c] == 0, c] = np.nan
    if df.empty:
        return df
    return df.asfreq("h")


def features(df):
    """F1-F3 and forward returns on the hourly grid. A lookback reads the latest cycle at or
    before t - k (forward-filled), never a later one."""
    out = pd.DataFrame(index=df.index)
    stab = df["stablecoin_b"].ffill()
    dom = df["btc_dom"].ffill()
    out["stable_7d"] = (df["stablecoin_b"] / stab.shift(LOOKBACK_H) - 1) * 100
    out["oi_change"] = df["oi_change"]
    out["dom_24h"] = df["btc_dom"] - dom.shift(H)
    out["stablecoin_b"] = df["stablecoin_b"]
    out["btc_dom"] = df["btc_dom"]
    for h in (4, 12, 24):
        out[f"fwd_{h}h"] = df["price"].shift(-h) / df["price"] - 1
    return out


def window(feat):
    """Rows stamped in [FROM, RETURN_BY - 24h]: on or after FROM, return complete by RETURN_BY."""
    w = feat[(feat.index >= FROM) & (feat.index + pd.Timedelta(hours=H) <= RETURN_BY)]
    assert w.empty or w.index.min() >= FROM, "a design-data row in a scored set: discard"
    return w


def _blocks(n, rng, block=BLOCK):
    k = max(-(-n // block), 1)
    starts = rng.integers(0, max(n - block + 1, 1), k)
    return np.concatenate([np.arange(s, min(s + block, n)) for s in starts])[:max(n, 1)]


def block_ic(x, y, n_boot=N_BOOT, seed=SEED, block=BLOCK):
    """(IC, ci90, p_le0 = share of bootstrap IC <= 0, n) on rows where both are present."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    m = ~(np.isnan(x) | np.isnan(y))
    x, y = x[m], y[m]
    n = len(x)
    if n < 3 or np.unique(x).size < 2:
        return float("nan"), (float("nan"), float("nan")), float("nan"), n
    rng = np.random.default_rng(seed)
    boot = []
    for _ in range(n_boot):
        s = _blocks(n, rng, block)
        if np.unique(x[s]).size > 1 and np.unique(y[s]).size > 1:
            boot.append(_ic(x[s], y[s]))
    boot = np.array(boot)
    return (_ic(x, y), (float(np.percentile(boot, 5)), float(np.percentile(boot, 95))),
            float((boot <= 0).mean()), n)


def holm(ps, alpha=ALPHA):
    live = sorted((p, k) for k, p in ps.items() if p == p)
    out = set()
    for i, (p, k) in enumerate(live):
        if p > alpha / (len(live) - i):
            break
        out.add(k)
    return out


def verdicts(stats):
    """Directional: PASS = IC > 0 and Holm rejects; FAIL = IC <= 0; else INCONCLUSIVE.
    Screen: LEAD (+/-) when the CI excludes 0, else 'no lead'. n < 500: INCONCLUSIVE."""
    powered = {k: s["n"] >= MIN_OBS and s["ic"] == s["ic"] for k, s in stats.items()}
    rej = holm({k: stats[k]["p"] for k, _ in DIRECTIONAL if powered[k]})
    out = {}
    for k, _ in DIRECTIONAL:
        s = stats[k]
        out[k] = ("INCONCLUSIVE" if not powered[k] else "PASS" if s["ic"] > 0 and k in rej
                  else "FAIL" if s["ic"] <= 0 else "INCONCLUSIVE")
    k = SCREEN[0]
    s = stats[k]
    lo, hi = s["ci90"]
    out[k] = ("INCONCLUSIVE" if not powered[k] else "LEAD (+)" if lo > 0
              else "LEAD (-)" if hi < 0 else "no lead")
    return out


def _stat(w, col, fwd="fwd_24h", **kw):
    ic, ci, p, n = block_ic(w[col], w[fwd], **kw)
    return {"ic": ic, "ci90": ci, "p": p, "n": n}


def health(w):
    return {c: {"rows": int(w.index.size), "present": int(w[c].notna().sum()),
                "distinct": int(w[c].nunique())} for c in ("stablecoin_b", "btc_dom", "oi_change")}


def score(db, **kw):
    w = window(features(load(db)))
    stats = {k: _stat(w, col, **kw) for k, col in DIRECTIONAL + (SCREEN,)}
    v = verdicts(stats)
    half = w.index[0] + (w.index[-1] - w.index[0]) / 2 if len(w) else None
    rep = {"levels": {c: _stat(w, c, **kw) for c in ("stablecoin_b", "btc_dom")},
           "horizons": {f"{col} {h}": _stat(w, col, f"fwd_{h}", **kw)
                        for _, col in DIRECTIONAL + (SCREEN,) for h in ("4h", "12h")},
           "halves": ({f"{col} {name}": _stat(part, col, **kw)
                       for _, col in DIRECTIONAL + (SCREEN,)
                       for name, part in (("first", w[w.index <= half]), ("second", w[w.index > half]))}
                      if half is not None else {}),
           "health": health(w)}
    spot = load(db, "spot")
    if not spot.empty:
        sw = window(features(spot))
        rep["spot"] = {col: _stat(sw, col, **kw) for col in ("stable_7d", "dom_24h")}
    return stats, v, rep, w


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", type=Path, required=True)
    ap.add_argument("--smoke", action="store_true", help="counts only, allowed any day")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args(argv)
    if args.smoke:
        w = window(features(load(args.db)))
        print(f"H-LV smoke  {args.db}  rows {len(w)}"
              + (f"  {w.index[0]} -> {w.index[-1]}" if len(w) else ""))
        for c, h in health(w).items():
            print(f"  {c:14} present {h['present']}  distinct {h['distinct']}")
        for col in ("stable_7d", "oi_change", "dom_24h"):
            print(f"  {col:14} with a 24h return {int((w[col].notna() & w['fwd_24h'].notna()).sum())}")
        return 0
    if datetime.now(UTC).replace(tzinfo=None) < RETURN_BY.to_pydatetime():
        print(f"H-LV refuses to score before {RETURN_BY} UTC (prereg); use --smoke for counts.")
        return 2
    stats, v, rep, w = score(args.db)
    print(f"H-LV  {args.db}  futures cycles {len(w)}  {w.index[0]} -> {w.index[-1]}")
    for k, col in DIRECTIONAL + (SCREEN,):
        s = stats[k]
        print(f"  {k} {col:10} IC {s['ic']:+.3f}  CI [{s['ci90'][0]:+.3f}, {s['ci90'][1]:+.3f}]  "
              f"p {s['p']:.4f}  n {s['n']}  -> {v[k]}")
    print("reported, never criteria:")
    for c, s in rep["levels"].items():
        print(f"  level {c:12} IC {s['ic']:+.3f}  CI [{s['ci90'][0]:+.3f}, {s['ci90'][1]:+.3f}]")
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps({"stats": stats, "verdicts": v, "reported": rep}, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
