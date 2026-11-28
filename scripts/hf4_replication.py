#!/usr/bin/env python3
"""H-F4: do basis and funding still read bearish after 2026-08-29? (six perps, ~90 days)

Pre-registration: `docs/superpowers/specs/2026-11-28-hf4-replication-prereg.md`. The fields,
z-score and forward return are H-F's own (`hist_futures_ic.load`), on a new window. One
directory per symbol, each as `fetch_futures_history.py --out` writes it:

    ./venv/bin/python scripts/hf4_replication.py --data data/local_tests/hf4 [--out r.json]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import scripts.hist_futures_ic as hf  # noqa: E402

SYMBOLS = ("BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT")
LOAD_FROM, LOAD_TO = pd.Timestamp("2026-08-23"), pd.Timestamp("2026-11-27 23:00")   # z warm-up, last fwd
WIN_FROM, WIN_TO = pd.Timestamp("2026-08-30"), pd.Timestamp("2026-11-26 23:00")
FIELDS = ("basis_pct", "funding_rate")          # criteria; taker_ratio reported
MIN_NEG = 4
BLOCK, N_BOOT, SEED = 168, 2000, 2026


def load_symbol(path):
    """H-F's frame on this window: warm-up from LOAD_FROM, rows kept for WIN_FROM..WIN_TO."""
    saved = hf.WINDOW_START, hf.WINDOW_END
    hf.WINDOW_START, hf.WINDOW_END = LOAD_FROM, LOAD_TO
    try:
        df, health = hf.load(Path(path))
    finally:
        hf.WINDOW_START, hf.WINDOW_END = saved
    return df[(df.index >= WIN_FROM) & (df.index <= WIN_TO)], health


def pooled(frames, field, n_boot=N_BOOT, seed=SEED):
    """(pooled IC, per-symbol ICs, 90% CI) with one block draw shared by every symbol."""
    cal = frames[next(iter(frames))].index
    cols = {s: (f[f"z_{field}"].reindex(cal).to_numpy(float), f["fwd_24h"].reindex(cal).to_numpy(float))
            for s, f in frames.items()}

    def ics(idx):
        out = {}
        for s, (x, y) in cols.items():
            xx, yy = x[idx], y[idx]
            m = ~(np.isnan(xx) | np.isnan(yy))
            out[s] = hf._ic(xx[m], yy[m]) if m.sum() > 10 else np.nan
        return out

    per = ics(np.arange(len(cal)))
    rng = np.random.default_rng(seed)
    n = len(cal)
    boot = []
    for _ in range(n_boot):
        idx = hf._blocks(n, rng) if n > BLOCK else np.arange(n)
        boot.append(np.nanmean(list(ics(idx).values())))
    return float(np.nanmean(list(per.values()))), per, (float(np.percentile(boot, 5)), float(np.percentile(boot, 95)))


def verdict(ic, per, ci):
    neg = sum(1 for v in per.values() if v < 0)
    if not ic < 0:
        return "FAIL"
    if ci[1] < 0 and neg >= MIN_NEG:
        return "PASS"
    return "INCONCLUSIVE"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, help="one subdirectory per symbol")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    frames, health = {}, {}
    for s in SYMBOLS:
        frames[s], health[s] = load_symbol(Path(args.data) / s)
    res = {"health": health, "hours": {s: int(len(f)) for s, f in frames.items()}, "fields": {}}
    for field in FIELDS + ("taker_ratio",):
        ic, per, ci = pooled(frames, field)
        v = verdict(ic, per, ci) if field in FIELDS else "reported"
        res["fields"][field] = {"pooled_ic": ic, "ci90": ci, "per_symbol": per, "verdict": v}
        print(f"{field:13} pooled IC {ic:+.4f} CI90 [{ci[0]:+.4f}, {ci[1]:+.4f}]  "
              f"negative {sum(1 for x in per.values() if x < 0)}/6  -> {v}")
        print("   " + "  ".join(f"{s[:-4]} {x:+.3f}" for s, x in per.items()))
    if args.out:
        Path(args.out).write_text(json.dumps(res, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
