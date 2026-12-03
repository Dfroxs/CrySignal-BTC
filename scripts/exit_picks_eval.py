#!/usr/bin/env python3
"""H-XP: does an exit rule improve the AI's picks, beyond what it does to random picks?

Pre-registration: `docs/superpowers/specs/2026-12-03-exit-on-picks-prereg.md`. Offline (or on
scoring day), never before H-MA is scored: it refuses to compute a path unless H-MA's result
file exists, and it takes H-MA's window from that file.

- **Picks:** every LONG/SHORT pick of `claude_low`, `gemini_low` and `random`, prompt v4,
  error-free cycles, decision bar in [ARMS_FROM, H-MA's last bar].
- **Path:** Binance 1h bars of the coin from the decision bar's close. A = ATR(14) on the bars
  ending at the decision bar, x sqrt 24. H-EX's rules and fill mechanics, imported from
  `scripts/exit_rules_eval.py` unchanged (0.20 pp per round trip).
- **gain** = net(rule) - net(E3) on the same pick. **DiD** per UTC day = mean gain of the AI
  arm's picks - mean gain of random's picks, on days both picked.
- **Halves:** the window's UTC days, split by date; discovery picks each arm's candidate
  (highest day-mean DiD among E0, E1, E2, E4, E5, if > 0); confirmation tests it, Holm over
  the arms with a candidate, one-sided alpha 0.05 (moving-block bootstrap over days, block 7,
  5,000 draws, seed 2026).

Instrument conventions, fixed before any pick exists:
- A pick whose rule cannot exit inside the fetched bars (E5 holds 168h) is left out of that
  rule's gain and counted, as H-EX drops trades past the period's end.
- The power guard (each half: >= 30 days with picks from both the arm and random, >= 150 of
  the arm's picks with an E3 value) is applied first: an arm without the data is
  INCONCLUSIVE, never FAIL.

    ./venv/bin/python scripts/exit_picks_eval.py --data data --smoke        # counts only
    ./venv/bin/python scripts/exit_picks_eval.py --data data --out data/scoring/H-XP.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.exit_rules_eval import RULES, atr_unit, simulate  # noqa: E402

AI_ARMS = ("claude_low", "gemini_low")
RANDOM = "random"
BASE = "E3"
CANDIDATES = ("E0", "E1", "E2", "E4", "E5")
MIN_DAYS_HALF, MIN_PICKS_HALF = 30, 150
ALPHA = 0.05
HOUR = pd.Timedelta(hours=1)
MAX_HOLD = max(r[3] for r in RULES.values())


def arm_dbs(data):
    """{arm key: database path} for the AI arms and random."""
    from agents.scanner import ARM_SPEC, RANDOM_DB_NAME
    out = {k: Path(data) / ARM_SPEC[k][2] for k in AI_ARMS}
    out[RANDOM] = Path(data) / RANDOM_DB_NAME
    return out


def load_picks(dbs, start, end):
    """One row per LONG/SHORT pick in error-free v4 cycles with bar_close in [start, end]."""
    from scripts.scanner_eval import load
    rows = []
    for arm, path in dbs.items():
        if not Path(path).exists():
            continue
        since = pd.Timestamp(start).strftime("%Y-%m-%dT%H:%M:%S+00:00")    # stored as text
        cyc, picks = load(str(path), since=since)
        cyc = cyc[cyc.error.isna() & (cyc.bar_close <= pd.Timestamp(end))]
        p = picks[picks.side.isin(("LONG", "SHORT")) & picks.cycle_id.isin(cyc.id)].merge(
            cyc[["id", "bar_close"]], left_on="cycle_id", right_on="id")
        for r in p.itertuples():
            rows.append({"arm": arm, "bar_close": r.bar_close, "day": r.bar_close.normalize(),
                         "coin": r.coin, "side": r.side, "confidence": r.confidence})
    return pd.DataFrame(rows, columns=["arm", "bar_close", "day", "coin", "side", "confidence"])


def halves(start, end):
    """(discovery days, confirmation days): the window's UTC days split in two by date; the
    first half takes the extra day when the count is odd."""
    days = pd.date_range(pd.Timestamp(start).normalize(), pd.Timestamp(end).normalize(), freq="D")
    k = -(-len(days) // 2)
    return days[:k], days[k:]


def pick_paths(picks, bars):
    """Adds, per rule, net / outcome, plus A and the 24h MAE / MFE in A units. `bars` is
    {coin: DataFrame of 1h OHLC indexed by bar OPEN time (UTC-naive)}."""
    out = []
    for r in picks.itertuples():
        row = r._asdict()
        df = bars.get(r.coin)
        t = r.bar_close - HOUR                                     # the bar that closed then
        if df is None or t not in df.index:
            out.append(row)
            continue
        i = df.index.get_loc(t)
        o, h, l, c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        a = atr_unit(h, l, c, i)
        if not a:
            out.append(row)
            continue
        d = 1 if r.side == "LONG" else -1
        row["A"] = a
        for rid, rule in RULES.items():
            s = simulate(o, h, l, c, i, d, a, rule)
            if s is not None:
                row[f"net_{rid}"], row[f"out_{rid}"] = s[0], s[1]
        if i + 24 < len(c):
            e = c[i]
            fav = (h[i + 1:i + 25].max() - e) if d > 0 else (e - l[i + 1:i + 25].min())
            adv = (e - l[i + 1:i + 25].min()) if d > 0 else (h[i + 1:i + 25].max() - e)
            row["mfe_A"], row["mae_A"] = fav / a, adv / a
        out.append(row)
    t = pd.DataFrame(out)
    for rid in RULES:
        if f"net_{rid}" not in t:
            t[f"net_{rid}"] = np.nan
        t[f"gain_{rid}"] = t[f"net_{rid}"] - t[f"net_{BASE}"]
    return t


def did_days(t, arm, rid, days):
    """Per UTC day in `days`: mean gain of `arm`'s picks - mean gain of random's, both present."""
    g = f"gain_{rid}"
    sub = t[t.day.isin(days) & t[g].notna()]
    a = sub[sub.arm == arm].groupby("day")[g].mean()
    b = sub[sub.arm == RANDOM].groupby("day")[g].mean()
    both = a.index.intersection(b.index)
    return (a[both] - b[both]).sort_index()


def powered(t, arm, days):
    """The prereg's power guard for one half."""
    base = t[t.day.isin(days) & t[f"net_{BASE}"].notna()]
    both = set(base[base.arm == arm].day) & set(base[base.arm == RANDOM].day)
    n = int((base.arm == arm).sum())
    return len(both) >= MIN_DAYS_HALF and n >= MIN_PICKS_HALF, {"days_both": len(both), "picks": n}


def score(t, disc_days, conf_days):
    from scripts.multiarm_eval import block_p, holm
    from scripts.scanner_eval import block_ci
    res, family = {}, {}
    for arm in AI_ARMS:
        if not (t.arm == arm).any():
            continue
        ok_d, n_d = powered(t, arm, disc_days)
        ok_c, n_c = powered(t, arm, conf_days)
        disc = {rid: float(did_days(t, arm, rid, disc_days).mean()) for rid in CANDIDATES}
        live = {k: v for k, v in disc.items() if np.isfinite(v)}
        best = max(live, key=live.get) if live else None
        cand = best if best is not None and live[best] > 0 else None
        r = {"discovery_did": disc, "candidate": cand, "power": {"discovery": n_d, "confirmation": n_c},
             "powered": bool(ok_d and ok_c)}
        if cand is not None:
            x = did_days(t, arm, cand, conf_days)
            r["confirmation"] = {"rule": cand, "mean": float(x.mean()) if len(x) else float("nan"),
                                 "ci90": block_ci(x.values), "p": block_p(x.values), "days": int(len(x))}
            if r["powered"]:
                family[arm] = {"mean": r["confirmation"]["mean"], "p": r["confirmation"]["p"], "eligible": True}
        res[arm] = r
    holm(family)
    for arm, r in res.items():
        if not r["powered"]:
            r["verdict"] = "INCONCLUSIVE"
        elif r["candidate"] is None:
            r["verdict"] = "FAIL"
        else:
            r["verdict"] = family[arm]["verdict"]
    return res


def reported(t, disc_days, conf_days):
    """Never criteria: raw gains per arm / rule / half, outcome shares, MAE / MFE, side and
    confidence splits, E3 per arm."""
    rep = {}
    for arm, g in t.groupby("arm"):
        med = g.confidence.median()
        a = {"n": int(len(g)), "E3_mean_net": float(g[f"net_{BASE}"].mean()),
             "mae_A": float(g.get("mae_A", pd.Series(dtype=float)).mean()),
             "mfe_A": float(g.get("mfe_A", pd.Series(dtype=float)).mean()), "rules": {}}
        for rid in RULES:
            col = f"gain_{rid}"
            a["rules"][rid] = {
                "gain_all": float(g[col].mean()), "n": int(g[col].notna().sum()),
                "left_out": int(g[f"net_{rid}"].isna().sum()),
                "gain_discovery": float(g[g.day.isin(disc_days)][col].mean()),
                "gain_confirmation": float(g[g.day.isin(conf_days)][col].mean()),
                "outcomes": {k: round(float(v), 4) for k, v in g[f"out_{rid}"].value_counts(normalize=True).items()}
                if f"out_{rid}" in g else {},
                "long": float(g[g.side == "LONG"][col].mean()), "short": float(g[g.side == "SHORT"][col].mean()),
                "conf_above_median": float(g[g.confidence > med][col].mean()),
                "conf_at_or_below_median": float(g[g.confidence <= med][col].mean())}
        rep[arm] = a
    return rep


def fetch_bars(coins, start, end, fetch=None):
    """{coin: 1h OHLC indexed by bar OPEN time}, from 2 days before the window (ATR warm-up)
    to MAX_HOLD hours past its last bar, or to now."""
    if fetch is None:
        from signals.ohlcv import fetch_ohlcv_df
        fetch = fetch_ohlcv_df
    since = int((pd.Timestamp(start).tz_localize(None) - pd.Timedelta(days=2)).timestamp() * 1000)
    until = int((pd.Timestamp(end).tz_localize(None) + pd.Timedelta(hours=MAX_HOLD + 2)).timestamp() * 1000)
    return {c: fetch(f"{c}/USDT", "1h", since=since, until=until)[["open", "high", "low", "close"]] for c in coins}


def window(hma_path):
    """(from, to) of H-MA's scored window, UTC-naive, from its result file."""
    w = json.loads(Path(hma_path).read_text())["window"]
    f = lambda s: pd.Timestamp(s).tz_convert(None) if pd.Timestamp(s).tzinfo else pd.Timestamp(s)
    return f(w["from"]), f(w["to"])


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data")
    ap.add_argument("--hma", default="data/scoring/H-MA.json", help="H-MA's result (gives the window)")
    ap.add_argument("--smoke", action="store_true", help="pick and day counts only; no path, no return")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    dbs = arm_dbs(args.data)
    if args.smoke:
        from agents.scanner import ARMS_FROM
        start = pd.Timestamp(ARMS_FROM).tz_convert(None)
        p = load_picks(dbs, start, pd.Timestamp.max)
        end = p.bar_close.max() if len(p) else start
        d, c = halves(start, end)
        for arm in (*AI_ARMS, RANDOM):
            q = p[p.arm == arm]
            print(f"{arm:11s} picks {len(q):5d}  days {q.day.nunique():3d}  "
                  f"discovery {int(q.day.isin(d).sum()):5d}  confirmation {int(q.day.isin(c).sum()):5d}")
        print(f"window {start} .. {end}  halves {len(d)} + {len(c)} days")
        return 0
    if not Path(args.hma).exists():
        print(f"H-MA is not scored yet ({args.hma} missing): H-XP computes nothing before it")
        return 1
    start, end = window(args.hma)
    picks = load_picks(dbs, start, end)
    if picks.empty or not (picks.arm == RANDOM).any():
        print("no picks, or no random arm, in H-MA's window")
        return 1
    t = pick_paths(picks, fetch_bars(sorted(picks.coin.unique()), start, end))
    disc_days, conf_days = halves(start, end)
    res = score(t, disc_days, conf_days)
    for arm, r in res.items():
        c = r.get("confirmation")
        print(f"H-XP {arm}: {r['verdict']}  candidate {r['candidate']}  "
              + (f"confirmation DiD {c['mean']:+.3f}pp p {c['p']:.4f} ({c['days']} days)" if c else "")
              + f"  power {r['power']}")
    rep = reported(t, disc_days, conf_days)
    if args.out:
        Path(args.out).write_text(json.dumps({"window": [str(start), str(end)], "result": res, "reported": rep},
                                             indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
