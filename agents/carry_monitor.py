#!/usr/bin/env python3
"""H-CM2: the live carry-season monitor (forward record, no orders).

Pre-registration: `docs/superpowers/specs/2026-12-03-carry-monitor-prereg.md`. It runs daily
from cron at 00:20 UTC, after the 00:00 funding settlement. For each of the 9 scanner coins
it reads the last settled funding rates, and takes the mean of the last 21 (7 days). The
universe signal is the mean of those means, over coins with 21 settlements.
- **Season:** ON at >= 0.03%, OFF below 0.01%, otherwise unchanged. The state is evaluated
  once a day at the 00:00 settlement.
- **Telegram:** one message when the season turns ON or OFF, and none otherwise.
- **Paper record:** while ON, each coin's spot and perp price and the funding settled since
  the last run, into `paper_days`. The scorer turns them into H-FC's P&L. There is no order
  path.

`data/carry_monitor.db`: `signal_log` (one row per run), `paper_days` (one row per coin per
day while ON) and `meta.first_day`.

    ./venv/bin/python -m agents.carry_monitor            # record and alert on a change
    ./venv/bin/python -m agents.carry_monitor --dry-run  # print only
"""
from __future__ import annotations

import argparse
import json
import logging
import sqlite3
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

COINS = ("BTC", "ETH", "SOL", "BNB", "XRP", "DOGE", "ADA", "LINK", "AVAX")
ON, OFF, WINDOW, MIN_COINS = 0.0003, 0.0001, 21, 5
DB_PATH = ROOT / "data" / "carry_monitor.db"
FAPI, SPOT_APIS = "https://fapi.binance.com", ("https://api.binance.com", "https://data-api.binance.vision")
log = logging.getLogger("carry_monitor")


def connect(path=DB_PATH):
    con = sqlite3.connect(path)
    con.execute("""CREATE TABLE IF NOT EXISTS signal_log (
        run_at TEXT PRIMARY KEY, signal REAL, state INTEGER NOT NULL, prev_state INTEGER NOT NULL,
        n_coins INTEGER NOT NULL, per_coin TEXT NOT NULL)""")
    con.execute("""CREATE TABLE IF NOT EXISTS paper_days (
        day TEXT NOT NULL, coin TEXT NOT NULL, spot REAL, perp REAL, funding_since_last REAL,
        last_settlement TEXT, state INTEGER NOT NULL, PRIMARY KEY (day, coin))""")
    con.execute("CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT)")
    return con


def universe_signal(rates):
    """{coin: [settled rates, oldest first]} -> (signal or None, {coin: 21-mean})."""
    means = {c: sum(r[-WINDOW:]) / WINDOW for c, r in rates.items() if len(r) >= WINDOW}
    if len(means) < MIN_COINS:
        return None, means
    return sum(means.values()) / len(means), means


def next_state(prev, sig):
    if sig is None:
        return prev
    if not prev and sig >= ON:
        return True
    if prev and sig < OFF:
        return False
    return prev


def _http_get(url, params):
    import requests
    r = requests.get(url, params=params, timeout=20, headers={"User-Agent": "curl/8.4"})
    r.raise_for_status()
    return r.json()


def fetch_rates(coin, get=_http_get):
    rows = get(f"{FAPI}/fapi/v1/fundingRate", {"symbol": f"{coin}USDT", "limit": 30})
    return [(int(x["fundingTime"]), float(x["fundingRate"])) for x in rows]


def fetch_prices(coin, get=_http_get):
    perp = float(get(f"{FAPI}/fapi/v1/ticker/price", {"symbol": f"{coin}USDT"})["price"])
    for base in SPOT_APIS:
        try:
            return float(get(f"{base}/api/v3/ticker/price", {"symbol": f"{coin}USDT"})["price"]), perp
        except Exception:  # noqa: BLE001 - try the mirror
            continue
    return None, perp


def run(con, get=_http_get, send=None, now=None, dry=False):
    now = now or datetime.now(UTC)
    row = con.execute("SELECT state FROM signal_log ORDER BY run_at DESC LIMIT 1").fetchone()
    prev = bool(row[0]) if row else False
    rates, last_ts = {}, {}
    for c in COINS:
        try:
            got = fetch_rates(c, get)
        except Exception as exc:  # noqa: BLE001
            log.warning("%s: funding fetch failed (%s); left out", c, exc)
            continue
        rates[c] = [r for _, r in got]
        last_ts[c] = got
    sig, means = universe_signal(rates)
    state = next_state(prev, sig)
    if dry:
        print(f"signal {sig}  prev {prev}  state {state}  coins {len(means)}")
        return state
    con.execute("INSERT OR REPLACE INTO signal_log VALUES (?,?,?,?,?,?)",
                (now.isoformat(timespec="seconds"), sig, int(state), int(prev), len(means), json.dumps(means)))
    day = now.strftime("%Y-%m-%d")
    con.execute("INSERT OR IGNORE INTO meta VALUES ('first_day', ?)", (day,))
    if state or prev:                                  # record while ON, and the closing day
        last = dict(con.execute("SELECT coin, last_settlement FROM paper_days WHERE day = "
                                "(SELECT MAX(day) FROM paper_days)").fetchall())
        for c, got in last_ts.items():
            since = last.get(c)
            fsum = sum(r for t, r in got if since is None or t > int(since)) if prev else 0.0
            try:
                spot, perp = fetch_prices(c, get)
            except Exception as exc:  # noqa: BLE001
                log.warning("%s: price fetch failed (%s)", c, exc)
                spot = perp = None
            con.execute("INSERT OR IGNORE INTO paper_days VALUES (?,?,?,?,?,?,?)",
                        (day, c, spot, perp, fsum, str(got[-1][0]) if got else None, int(state)))
    con.commit()
    if state != prev and send is not None:
        if state:
            text = (f"🟢 <b>Musim carry ON</b> ({day})\nFunding rata-rata 7 hari 9 koin: {sig * 100:.4f}% per 8 jam "
                    f"(ambang ON 0,03%). Buku carry paper mulai mencatat. Bukan order; keputusan modal di tangan pemilik "
                    f"(H-CM2).")
        else:
            text = (f"⚪ <b>Musim carry OFF</b> ({day})\nFunding rata-rata 7 hari turun ke {sig * 100:.4f}% per 8 jam "
                    f"(di bawah 0,01%). Buku carry paper berhenti mencatat (H-CM2).")
        send(text)
    return state


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--db", default=str(DB_PATH))
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    from notifier.common import _send_telegram_message, install_log_redaction
    install_log_redaction()
    con = connect(args.db)
    state = run(con, send=lambda t: _send_telegram_message(t, "carry"), dry=args.dry_run)
    log.info("season %s", "ON" if state else "OFF")
    return 0


if __name__ == "__main__":
    sys.exit(main())
