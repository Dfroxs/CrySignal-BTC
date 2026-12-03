"""H-MA scorer: four model configurations on the same v3 prompt, against a random coin.

Pre-registration: `docs/superpowers/specs/2026-11-28-multiarm-scanner-prereg.md`. Reads the
arm databases in `--data` (pull them from the VPS), prices from Binance 1h klines.

Families, each Holm-corrected at one-sided alpha 0.05:
  H-MA-S  selection: day-mean `excess = d x (r - m)` > 0, per arm (4 tests)
  H-MA-P  profit:    day-mean `net = d x r - 0.20` > 0, per arm (4 tests)
  H-MA-T  thinking:  paired day difference high - low > 0, per provider (2 tests)
  H-MA-C  consensus: Claude high + Gemini high agreeing, excess > 0 and above Claude high
                     alone (1 test)

    ./venv/bin/python scripts/multiarm_eval.py --data data [--out result.json]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agents.scanner import ARMS  # noqa: E402
from scripts.scanner_eval import (BLOCK, HORIZON_H, MAX_ERROR_SHARE, N_BOOT, SEED,  # noqa: E402
                                  block_ci, closes_by_coin, consensus_picks, day_values,
                                  leakage_ok, load, pick_values)

ALPHA = 0.05
MIN_DAYS, MIN_PICKS = 90, 300           # per arm, H-MA-S and H-MA-P
MIN_PAIRED_DAYS = 60                    # H-MA-T
MIN_CONS_DAYS, MIN_CONS_PICKS = 60, 100  # H-MA-C
# Addendum 2026-11-29c: both high arms stopped before ARMS_FROM, so H-MA-T and H-MA-C are not run.
THINKING_PAIRS = ()
CONSENSUS = None


def block_p(x, block=BLOCK, n_boot=N_BOOT, seed=SEED):
    """One-sided p: the share of moving-block bootstrap means at or below 0."""
    x = np.asarray(x, float)
    n = len(x)
    if n == 0:
        return float("nan")
    b = min(block, n)
    rng = np.random.default_rng(seed)
    k = -(-n // b)
    starts = rng.integers(0, n - b + 1, size=(n_boot, k))
    idx = (starts[:, :, None] + np.arange(b)).reshape(n_boot, -1)[:, :n]
    return float((x[idx].mean(axis=1) <= 0).mean())


def holm(tests, alpha=ALPHA):
    """tests: {name: {"mean", "p", "eligible"}}. Adds "verdict" per the prereg: an eligible
    test PASSes when Holm rejects it; FAIL when mean <= 0; else INCONCLUSIVE. Ineligible
    tests (too few days/picks, too many errors) are INCONCLUSIVE and do not enter the family."""
    live = sorted((t["p"], n) for n, t in tests.items() if t["eligible"] and np.isfinite(t["p"]))
    m, rejected = len(live), set()
    for i, (p, n) in enumerate(live):
        if p <= alpha / (m - i):
            rejected.add(n)
        else:
            break
    for n, t in tests.items():
        if not t["eligible"]:
            t["verdict"] = "INCONCLUSIVE"
        elif not t["mean"] > 0:
            t["verdict"] = "FAIL"
        else:
            t["verdict"] = "PASS" if n in rejected else "INCONCLUSIVE"
    return tests


def arm_frames(data, since):
    out = {}
    for key, _, name, *_ in ARMS:
        path = Path(data) / name
        if path.exists():
            cyc, picks = load(str(path), since=since)
            out[key] = (cyc, picks)
    return out


def score(frames, closes):
    res = {"selection": {}, "profit": {}, "thinking": {}, "consensus": {}}
    days = {}
    for key, (cyc, picks) in frames.items():
        ok = cyc[cyc.error.isna()]
        err = float(cyc.error.notna().mean()) if len(cyc) else 1.0
        pv = pick_values(ok, picks[picks.cycle_id.isin(ok.id)], closes, HORIZON_H)
        dx = day_values(pv) if len(pv) else pd.Series(dtype=float)
        dn = day_values(pv, "net") if len(pv) else pd.Series(dtype=float)
        days[key] = dx
        eligible = err <= MAX_ERROR_SHARE and len(dx) >= MIN_DAYS and len(pv) >= MIN_PICKS
        for fam, ser in (("selection", dx), ("profit", dn)):
            res[fam][key] = {"mean": float(ser.mean()) if len(ser) else float("nan"),
                             "ci90": block_ci(ser.values), "p": block_p(ser.values),
                             "days": int(len(ser)), "picks": int(len(pv)), "error_share": err,
                             "eligible": bool(eligible)}
    for fam in ("selection", "profit"):
        holm(res[fam])
    for name, lo, hi in THINKING_PAIRS:
        if lo not in days or hi not in days:
            continue
        both = days[lo].index.intersection(days[hi].index)
        diff = (days[hi][both] - days[lo][both]).sort_index().values
        errs = max(res["selection"][lo]["error_share"], res["selection"][hi]["error_share"])
        res["thinking"][name] = {"mean": float(np.mean(diff)) if len(diff) else float("nan"),
                                 "ci90": block_ci(diff), "p": block_p(diff), "paired_days": int(len(diff)),
                                 "eligible": bool(errs <= MAX_ERROR_SHARE and len(diff) >= MIN_PAIRED_DAYS)}
    holm(res["thinking"])
    a, b = CONSENSUS or (None, None)
    if a in frames and b in frames:
        (ca, pa), (cb, pb) = frames[a], frames[b]
        cons = consensus_picks(ca, pa, cb, pb)
        oka = ca[ca.error.isna()]
        pv = pick_values(oka, cons, closes, HORIZON_H)
        dc = day_values(pv) if len(pv) else pd.Series(dtype=float)
        both = dc.index.intersection(days[a].index)
        diff = float(np.mean((dc[both] - days[a][both]).values)) if len(both) else float("nan")
        errs = max(res["selection"][a]["error_share"], res["selection"][b]["error_share"])
        t = {"mean": float(dc.mean()) if len(dc) else float("nan"), "ci90": block_ci(dc.values),
             "p": block_p(dc.values), "vs_claude_high_pp": diff, "days": int(len(dc)), "picks": int(len(pv)),
             "eligible": bool(errs <= MAX_ERROR_SHARE and len(dc) >= MIN_CONS_DAYS and len(pv) >= MIN_CONS_PICKS)}
        holm({"c": t})
        if t["verdict"] == "PASS" and not diff > 0:
            t["verdict"] = "FAIL"                     # prereg: must also beat Claude high alone
        res["consensus"] = t
    return res


def main(argv=None):
    from agents.scanner import ARMS_FROM
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    if ARMS_FROM is None:
        print("ARMS_FROM is not set (trial): nothing to score")
        return 1
    frames = arm_frames(args.data, ARMS_FROM)
    if not frames:
        print("no arm database in the window")
        return 1
    for key, (cyc, _) in frames.items():
        bad = leakage_ok(cyc)
        if bad:
            print(f"LEAKAGE CHECK FAILED for {key} cycles {bad[:10]} ({len(bad)}): run discarded")
            return 2
    starts = [c.bar_close.min() for c, _ in frames.values() if len(c)]
    ends = [c.bar_close.max() for c, _ in frames.values() if len(c)]
    closes = closes_by_coin(min(starts), max(ends))
    res = score(frames, closes)
    res["window"] = {"from": ARMS_FROM, "to": str(max(ends))}   # H-XP (2026-12-03) scores the same window
    for fam in ("selection", "profit", "thinking"):
        for k, t in res[fam].items():
            print(f"H-MA-{fam[0].upper()} {k}: {t['verdict']}  mean {t['mean']:+.3f}pp p {t['p']:.4f}")
    if res["consensus"]:
        c = res["consensus"]
        print(f"H-MA-C: {c['verdict']}  mean {c['mean']:+.3f}pp vs Claude high {c['vs_claude_high_pp']:+.3f}pp")
    if args.out:
        Path(args.out).write_text(json.dumps(res, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
