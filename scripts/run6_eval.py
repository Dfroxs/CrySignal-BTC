#!/usr/bin/env python3
"""Score H-R6 exactly as pre-registered: `docs/superpowers/specs/2026-11-28-run6-engine-prereg.md`.

Three live variants against run 6's base, on the first 60 days of run 6's futures cycles,
with `live_ic`'s statistics (Spearman IC of the net score vs forward 24h, 24h blocks, 90%),
Holm over the three at one-sided alpha 0.05:

- H-R6-N:  IC(base) - IC(run5_sp500)  > 0   neutralising S&P helped
- H-R6-S:  IC(sp500_flip) - IC(base)  > 0   flipping S&P beats neutral
- H-R6-DG: IC(no_dxy_gold) - IC(base) > 0   dropping DXY and gold helps

    ./venv/bin/python scripts/run6_eval.py --db data/signal_history.db \
        --manifest data/paper_run_manifest.json --out data/scoring/H-R6.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.live_ic import HORIZON, N_BOOT, SEED, _blocks, _ic, health, load_cycles  # noqa: E402

DAYS = 60
MIN_N = 1000
ALPHA = 0.05
TESTS = (("H-R6-N", "base", "run5_sp500"), ("H-R6-S", "sp500_flip", "base"), ("H-R6-DG", "no_dxy_gold", "base"))


def run_start(manifest):
    """Run 6's started_at (naive UTC) from the manifest written on the host at the restart."""
    ts = pd.Timestamp(json.loads(Path(manifest).read_text())["started_at"])
    return ts.tz_convert(None) if ts.tzinfo else ts


def window(df, start):
    end = start + pd.Timedelta(days=DAYS)
    out = df[(df.index >= start.ceil("h")) & (df.index + pd.Timedelta(hours=HORIZON) <= end)]
    assert out.empty or out.index.min() >= start, "row before run 6 in a scored set: discard"
    return out


def paired(a, b, y, n_boot=N_BOOT, seed=SEED):
    """(IC(a) - IC(b), 5th, 95th, one-sided p = share of resampled differences <= 0, n)."""
    a, b, y = (np.asarray(v, float) for v in (a, b, y))
    m = ~(np.isnan(a) | np.isnan(b) | np.isnan(y))
    a, b, y = a[m], b[m], y[m]
    if len(y) < 3:
        return float("nan"), float("nan"), float("nan"), float("nan"), len(y)
    rng = np.random.default_rng(seed)
    boot = np.array([_ic(a[s], y[s]) - _ic(b[s], y[s]) for s in (_blocks(len(y), rng) for _ in range(n_boot))])
    return (_ic(a, y) - _ic(b, y), float(np.percentile(boot, 5)), float(np.percentile(boot, 95)),
            float((boot <= 0).mean()), len(y))


def verdicts(res, discard):
    """Holm over the three, per the prereg. Adds 'verdict' to each test in `res`."""
    live = sorted((t["p"], k) for k, t in res.items()
                  if not discard and t["n"] >= MIN_N and t["p"] == t["p"])
    rejected = set()
    for i, (p, k) in enumerate(live):
        if p > ALPHA / (len(live) - i):
            break
        rejected.add(k)
    for k, t in res.items():
        if discard or t["n"] < MIN_N or t["diff"] != t["diff"]:
            t["verdict"] = "INCONCLUSIVE"
        elif t["diff"] <= 0:
            t["verdict"] = "FAIL"
        else:
            t["verdict"] = "PASS" if k in rejected else "INCONCLUSIVE"
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", type=Path, required=True)
    ap.add_argument("--manifest", type=Path, default=Path("data/paper_run_manifest.json"))
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args(argv)
    start = run_start(args.manifest)
    end = start + pd.Timedelta(days=DAYS)
    if pd.Timestamp.now("UTC").tz_localize(None) < end:
        print(f"refused: H-R6 may not be scored before {end} UTC")
        return 2
    df = window(load_cycles(args.db, str(start)), start)
    hl = health(df)
    y = df["fwd_24h"].values
    res = {}
    for name, a, b in TESTS:
        d, lo, hi, p, n = paired(df[f"net_{a}"].values, df[f"net_{b}"].values, y)
        res[name] = {"diff": d, "ci90": [lo, hi], "p": p, "n": n, "a": a, "b": b}
    verdicts(res, hl["discard"])
    print(f"run 6  {start} -> {end}  cycles={hl['cycles']}  discard={hl['discard']}")
    for k, t in res.items():
        print(f"{k:8} IC({t['a']}) - IC({t['b']}) = {t['diff']:+.3f} [{t['ci90'][0]:+.3f}, {t['ci90'][1]:+.3f}]"
              f"  p={t['p']:.4f}  n={t['n']}  -> {t['verdict']}")
    if args.out:
        args.out.write_text(json.dumps({"window": [str(start), str(end)], "health": hl, "tests": res},
                                       indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
