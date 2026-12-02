#!/usr/bin/env python3
"""H-TF2: the forward record of Nakhoda's Donchian 20/10 on the 9 scanner coins.

Pre-registration: `docs/superpowers/specs/2026-12-03-trend-donchian-prereg.md`. It runs
daily from cron at 00:10 UTC. For each coin it reads the daily bars, keeps closed bars only,
computes `donchian_state` (the position to hold from that close on) and records it. There
are no orders, no book and no AI, so nothing here can trade.

`data/trend_forward.db`, table `trend_days`: one row per (day, coin), where `day` is the
UTC date of the closed bar. A rerun the same day writes nothing new. `meta.first_day` is
the window's first day (26 weeks, prereg).

    ./venv/bin/python -m agents.trend_forward            # record yesterday's closed bar
    ./venv/bin/python -m agents.trend_forward --dry-run  # print, write nothing
"""
from __future__ import annotations

import argparse
import logging
import sqlite3
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.trend_eval import ENTRY_LEN, EXIT_LEN, donchian_state  # noqa: E402

COINS = ("BTC", "ETH", "SOL", "BNB", "XRP", "DOGE", "ADA", "LINK", "AVAX")   # the scanner's 9
DB_PATH = ROOT / "data" / "trend_forward.db"
BARS = 60                       # 20-day channel plus margin
DAY_MS = 86_400_000
log = logging.getLogger("trend_forward")


def connect(path=DB_PATH):
    con = sqlite3.connect(path)
    con.execute("""CREATE TABLE IF NOT EXISTS trend_days (
        day TEXT NOT NULL, coin TEXT NOT NULL, close REAL NOT NULL, high REAL NOT NULL,
        low REAL NOT NULL, upper REAL, lower REAL, state REAL NOT NULL, prev_state REAL,
        recorded_at TEXT NOT NULL, PRIMARY KEY (day, coin))""")
    con.execute("CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT)")
    return con


def closed_daily(bars, now_ms):
    """Daily bars as a frame indexed by open time (ms), forming bar dropped."""
    df = pd.DataFrame(bars, columns=["ts", "open", "high", "low", "close", "volume"]).set_index("ts")
    df = df[~df.index.duplicated()].sort_index()
    return df[df.index + DAY_MS <= now_ms][["high", "low", "close"]].astype(float)


def decide(df):
    """(day, close, high, low, upper, lower, state, prev_state) for the last closed bar."""
    st = donchian_state(df, ENTRY_LEN, EXIT_LEN)
    upper = df["high"].rolling(ENTRY_LEN).max().shift(1)
    lower = df["low"].rolling(EXIT_LEN).min().shift(1)
    day = datetime.fromtimestamp(df.index[-1] / 1000, UTC).strftime("%Y-%m-%d")
    return (day, float(df["close"].iloc[-1]), float(df["high"].iloc[-1]), float(df["low"].iloc[-1]),
            float(upper.iloc[-1]), float(lower.iloc[-1]), float(st.iloc[-1]),
            float(st.iloc[-2]) if len(st) > 1 else None)


def run(fetch, con, now_ms=None, dry=False):
    """Record every coin's last closed day. Returns {coin: state}; a coin whose fetch fails
    is skipped and logged, never recorded as cash."""
    now_ms = now_ms or int(time.time() * 1000)
    out = {}
    for coin in COINS:
        try:
            df = closed_daily(fetch(f"{coin}/USDT", "1d", BARS), now_ms)
        except Exception as exc:  # noqa: BLE001
            log.warning("%s: fetch failed (%s); not recorded", coin, exc)
            continue
        if len(df) < ENTRY_LEN + 2:
            log.warning("%s: only %d closed daily bars; not recorded", coin, len(df))
            continue
        row = decide(df)
        out[coin] = row[6]
        if dry:
            print(coin, row)
            continue
        con.execute("INSERT OR IGNORE INTO trend_days VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (row[0], coin, *row[1:], datetime.now(UTC).isoformat()))
        con.execute("INSERT OR IGNORE INTO meta VALUES ('first_day', ?)", (row[0],))
    if not dry:
        con.commit()
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--db", default=str(DB_PATH))
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    from signals.ohlcv import _fetch_ohlcv_paged
    con = connect(args.db)
    states = run(_fetch_ohlcv_paged, con, dry=args.dry_run)
    log.info("recorded %d of %d coins: %s", len(states), len(COINS), states)
    return 0 if states else 1


if __name__ == "__main__":
    sys.exit(main())
