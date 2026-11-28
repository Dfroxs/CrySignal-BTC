"""SQLite-backed signal history with query helpers.

Replaces the original flat-CSV signal log while
preserving CSV export as fallback.
"""

import logging
import os
import sqlite3
import threading
from datetime import UTC, datetime
from typing import Optional

import pandas as pd

from config import SIGNAL_HISTORY_CSV, SIGNAL_HISTORY_DB

logger = logging.getLogger(__name__)

DB = None  # lazy-init connection
_DB_LOCK = threading.RLock()  # reentrant — _conn() is called from _init_tables/_migrate


# ---------------------------------------------------------------------------
# Database lifecycle
# ---------------------------------------------------------------------------

def _conn() -> sqlite3.Connection:
    """Return (lazy-initialized) thread-safe database connection."""
    global DB
    with _DB_LOCK:
        if DB is None:
            DB = sqlite3.connect(SIGNAL_HISTORY_DB, check_same_thread=False)
            DB.row_factory = sqlite3.Row
            _init_tables()
    return DB


def _init_tables():
    """Create tables if they don't exist."""
    c = _conn()
    c.executescript("""
        CREATE TABLE IF NOT EXISTS signals (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp     TEXT    NOT NULL,
            type          TEXT    NOT NULL,
            entry_price   REAL    NOT NULL,
            stop_loss     REAL,
            take_profit   REAL,
            strength      REAL,
            rsi           REAL,
            stoch_k       REAL,
            vwap          REAL,
            htf_4h        TEXT,
            htf_1d        TEXT,
            fear_greed    INTEGER,
            news_sentiment TEXT,
            outcome       TEXT    DEFAULT '',
            closed_at     TEXT
        );

        CREATE TABLE IF NOT EXISTS cycle_log (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp     TEXT    NOT NULL,
            mode          TEXT    NOT NULL,
            type          TEXT    NOT NULL,
            price         REAL    NOT NULL,
            buy_score     REAL,
            sell_score    REAL,
            strength      REAL,
            threshold     REAL,
            gap_to_fire   REAL,
            rsi           REAL,
            stoch_k       REAL,
            stoch_d       REAL,
            macd          REAL,
            macd_signal   REAL,
            vwap          REAL,
            ema200        REAL,
            atr           REAL,
            obv_slope     REAL,
            bb_upper      REAL,
            bb_lower      REAL,
            rsi_div       TEXT,
            funding_rate  REAL,
            ls_ratio      REAL,
            dxy           REAL,
            dxy_change    REAL,
            sp500         REAL,
            sp500_change  REAL,
            btc_dom       REAL,
            stablecoin_b  REAL,
            oi_change     REAL,
            basis_pct     REAL,
            taker_ratio   REAL,
            gold          REAL,
            gold_change   REAL,
            vix           REAL,
            vix_change    REAL,
            fear_greed    INTEGER,
            news_sentiment TEXT,
            htf_data      TEXT,
            reasons       TEXT,
            contributions TEXT,
            open_positions INTEGER
        );

        CREATE TABLE IF NOT EXISTS paper_positions (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            signal_id       INTEGER REFERENCES signals(id),
            type            TEXT    NOT NULL,
            entry_price     REAL    NOT NULL,
            stop_loss       REAL    NOT NULL,
            take_profit     REAL    NOT NULL,
            opened_at       TEXT    NOT NULL,
            closed_at       TEXT,
            outcome         TEXT,
            pnl_pct         REAL,
            atr             REAL,
            trailing_stop   REAL,
            tp1             REAL,
            tp2             REAL,
            partial_closed  INTEGER DEFAULT 0,
            partial_pnl     REAL
        );

        CREATE TABLE IF NOT EXISTS signal_blocks (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp    TEXT    NOT NULL,
            mode         TEXT    NOT NULL,
            signal_type  TEXT    NOT NULL,
            gate         TEXT    NOT NULL,
            reason       TEXT,
            strength     REAL,
            confidence   TEXT,
            signal_id    INTEGER REFERENCES signals(id)
        );

        -- Exit shadow: CLOSE/HOLD opinions on open positions (agents/exit_shadow.py).
        -- Never acted on.
        CREATE TABLE IF NOT EXISTS shadow_exit_opinions (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp          TEXT    NOT NULL,
            position_id        INTEGER REFERENCES paper_positions(id),
            mode               TEXT,
            side               TEXT,
            entry_price        REAL,
            price              REAL,
            pnl_if_closed_pct  REAL,
            hours_held         REAL,
            provider           TEXT    NOT NULL,
            model              TEXT,
            verdict            TEXT,
            opinion_confidence INTEGER,
            reason             TEXT,
            error              TEXT,
            latency_ms         INTEGER,
            input_tokens       INTEGER,
            output_tokens      INTEGER
        );
        CREATE INDEX IF NOT EXISTS idx_exit_shadow_pos ON shadow_exit_opinions(position_id);

        -- Flip shadow: FLIP/HOLD opinions when an opposite signal meets an open futures
        -- position (agents/flip_shadow.py, H-FLP-C). Never acted on.
        CREATE TABLE IF NOT EXISTS shadow_flip_opinions (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp          TEXT    NOT NULL,
            position_id        INTEGER REFERENCES paper_positions(id),
            side               TEXT,
            entry_price        REAL,
            price              REAL,
            pnl_if_closed_pct  REAL,
            hours_held         REAL,
            new_side           TEXT,
            new_strength       REAL,
            new_confidence     TEXT,
            new_stop_loss      REAL,
            new_take_profit    REAL,
            provider           TEXT    NOT NULL,
            model              TEXT,
            verdict            TEXT,
            opinion_confidence INTEGER,
            reason             TEXT,
            error              TEXT,
            latency_ms         INTEGER,
            input_tokens       INTEGER,
            output_tokens      INTEGER
        );
        CREATE INDEX IF NOT EXISTS idx_flip_shadow_pos ON shadow_flip_opinions(position_id);

        -- Shadow LLM opinions on fired signals (agents/shadow.py). Never traded.
        CREATE TABLE IF NOT EXISTS shadow_opinions (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp          TEXT    NOT NULL,
            mode               TEXT,
            signal_type        TEXT,
            strength           REAL,
            threshold          REAL,
            confidence         TEXT,
            entry_price        REAL,
            stop_loss          REAL,
            take_profit        REAL,
            tp2                REAL,
            atr                REAL,
            signal_id          INTEGER REFERENCES signals(id),
            provider           TEXT    NOT NULL,
            model              TEXT,
            verdict            TEXT,
            opinion_confidence INTEGER,
            reason             TEXT,
            error              TEXT,
            latency_ms         INTEGER,
            input_tokens       INTEGER,
            output_tokens      INTEGER
        );

        CREATE INDEX IF NOT EXISTS idx_blocks_gate ON signal_blocks(gate);
        CREATE INDEX IF NOT EXISTS idx_blocks_mode_gate ON signal_blocks(mode, gate);
    """)
    c.commit()
    _migrate_paper_positions()
    _migrate_cycle_log()
    _migrate_shadow_opinions()


def _migrate_cycle_log():
    """Add market-structure columns fetched every cycle but never stored.

    taker buy/sell ratio, gold and VIX were pulled on every cycle and discarded.
    They matter more than the rest: backtest.py has to score funding, L/S, open
    interest, basis, taker, gold and VIX as NEUTRAL because no free historical
    API serves them, so this log is the only place that record can come from —
    and an hour that goes by unrecorded cannot be recovered later.
    """
    c = _conn()
    cols = [
        ("taker_ratio",   "REAL"),
        ("gold",          "REAL"),
        ("gold_change",   "REAL"),
        ("vix",           "REAL"),
        ("vix_change",    "REAL"),
        # Per-condition (buy, sell) deltas as JSON. The engine already computes them and
        # this table kept only their sum, so a live-vs-replay comparison could only be made
        # on the total — where the 3.50 of SPOT_MAX_SCORE no replay can see swamps any
        # smaller drift. See docs/superpowers/specs/2026-09-24-live-vs-backtest.md.
        ("contributions", "TEXT"),
        # Score variants (signals/variants.py) as JSON — logged, never traded. NULL when
        # none were scored, which is every row before run 3.
        ("variants",      "TEXT"),
        # What each DISABLED condition would have added, (buy, sell) as JSON — never scored.
        # Kept so a pruned condition (support_resistance, H-SR) still yields live data.
        ("disabled_contributions", "TEXT"),
    ]
    for col, coltype in cols:
        try:
            c.execute(f"ALTER TABLE cycle_log ADD COLUMN {col} {coltype}")
        except Exception:
            pass  # column already exists
    c.commit()


def _migrate_shadow_opinions():
    """shadow_opinions gained the levels each opinion was judged on (2026-10-09), so H-S
    can score the trade the bot would have run. The index is created HERE, after the
    columns exist: on a table that predates `signal_id`, creating it in the schema script
    would fail before any migration ran."""
    c = _conn()
    for col, coltype in (("stop_loss", "REAL"), ("take_profit", "REAL"), ("tp2", "REAL"),
                         ("atr", "REAL"), ("mode", "TEXT"), ("signal_type", "TEXT"),
                         ("strength", "REAL"), ("threshold", "REAL"), ("confidence", "TEXT"),
                         ("entry_price", "REAL"), ("signal_id", "INTEGER"), ("model", "TEXT"),
                         ("opinion_confidence", "INTEGER"), ("reason", "TEXT"), ("error", "TEXT"),
                         ("latency_ms", "INTEGER"), ("input_tokens", "INTEGER"),
                         ("output_tokens", "INTEGER")):
        try:
            c.execute(f"ALTER TABLE shadow_opinions ADD COLUMN {col} {coltype}")
        except Exception:
            pass  # column already exists
    c.commit()
    c.execute("CREATE INDEX IF NOT EXISTS idx_shadow_signal ON shadow_opinions(signal_id)")
    c.commit()


def _migrate_paper_positions():
    """Add trailing-stop / partial-TP columns to existing paper_positions rows."""
    c = _conn()
    new_cols = [
        ("atr",            "REAL"),
        ("trailing_stop",  "REAL"),
        ("tp1",            "REAL"),
        ("tp2",            "REAL"),
        ("partial_closed", "INTEGER DEFAULT 0"),
        ("partial_pnl",    "REAL"),
        ("mode",           "TEXT DEFAULT 'futures'"),
        ("pyramid_entry",  "INTEGER DEFAULT NULL"),
        ("size_factor",    "REAL DEFAULT 1.0"),
        ("exit_price",     "REAL"),
        # Where the resting-order walk (trading/paper.py) resumes: the close of the last
        # 1m bar walked. NULL = a position opened before resting orders existed.
        ("last_checked_at", "TEXT"),
    ]
    for col, coltype in new_cols:
        try:
            c.execute(f"ALTER TABLE paper_positions ADD COLUMN {col} {coltype}")
        except Exception:
            pass  # column already exists
    c.commit()


    # Back-fill tp1 = take_profit for existing open positions that lack it
    c.execute("""
        UPDATE paper_positions SET tp1 = take_profit
        WHERE tp1 IS NULL AND outcome IS NULL
    """)
    c.commit()

    # ── Repair historical rows where closed_at was stored as a price string ──
    # (TIME_EXIT/VOL_EXIT/FUNDING_EXIT used to pass exit_price as closed_at.)
    # Move the numeric value into exit_price and clear closed_at so daily-PnL
    # queries (closed_at >= today) stop matching them via lexicographic compare.
    rows = c.execute(
        "SELECT id, closed_at FROM paper_positions WHERE closed_at IS NOT NULL AND exit_price IS NULL"
    ).fetchall()
    repaired = 0
    for r in rows:
        raw = r["closed_at"]
        if not raw:
            continue
        try:
            exit_px = float(raw)
        except (TypeError, ValueError):
            continue  # already a timestamp
        c.execute(
            "UPDATE paper_positions SET exit_price = ?, closed_at = NULL WHERE id = ?",
            (exit_px, r["id"]),
        )
        repaired += 1
    if repaired:
        c.commit()
        logger.warning(
            "Repaired %d paper_positions row(s): moved price-string closed_at → exit_price",
            repaired,
        )


def migrate_from_csv():
    """One-time migration from legacy CSV to SQLite."""
    if not os.path.exists(SIGNAL_HISTORY_CSV):
        return
    try:
        df = pd.read_csv(SIGNAL_HISTORY_CSV)
        if df.empty:
            return
        c = _conn()
        existing = c.execute("SELECT COUNT(*) FROM signals").fetchone()[0]
        if existing > 0:
            return
        for _, row in df.iterrows():
            c.execute(
                """INSERT INTO signals
                   (timestamp, type, entry_price, stop_loss, take_profit,
                    strength, rsi, stoch_k, vwap, htf_4h, htf_1d,
                    fear_greed, news_sentiment, outcome)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    str(row.get("timestamp", "")),
                    str(row.get("type", "HOLD")),
                    float(row.get("entry_price", 0)),
                    _maybe_float(row.get("stop_loss")),
                    _maybe_float(row.get("take_profit")),
                    float(row.get("strength", 0)),
                    float(row.get("rsi", 0)),
                    float(row.get("stoch_k", 0)),
                    float(row.get("vwap", 0)),
                    str(row.get("htf_4h", "")),
                    str(row.get("htf_1d", "")),
                    _maybe_int(row.get("fear_greed")),
                    str(row.get("news_sentiment", "")),
                    str(row.get("outcome", "")),
                ),
            )
        c.commit()
        logger.info("Migrated %d rows from CSV → SQLite", len(df))
    except Exception as e:
        logger.warning("CSV migration failed: %s", e)


def close():
    """Close the database connection (call on shutdown)."""
    global DB
    if DB:
        DB.close()
        DB = None


# ---------------------------------------------------------------------------
# Signal CRUD
# ---------------------------------------------------------------------------

def log_signal(signal, df, htf=None):
    """Append one row to the SQLite signals table.

    Also writes CSV as fallback (preserves legacy behaviour).
    """
    last = df.iloc[-1]
    row = (
        datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S"),
        signal["type"],
        signal["entry_price"],
        signal.get("stop_loss"),
        signal.get("take_profit"),
        round(signal["strength"], 2),
        round(last["RSI_14"], 2),
        round(last.get("StochRSI_K") or 0, 2),
        round(last.get("VWAP_24") or 0, 2),
        htf.get("4h", "") if htf else "",
        htf.get("1d", "") if htf else "",
        signal.get("fear_greed_value"),
        signal.get("news_sentiment", ""),
        "",
    )
    c = _conn()
    cur = c.execute(
        """INSERT INTO signals
           (timestamp, type, entry_price, stop_loss, take_profit,
            strength, rsi, stoch_k, vwap, htf_4h, htf_1d,
            fear_greed, news_sentiment, outcome)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        row,
    )
    c.commit()

    # CSV fallback
    write_header = not os.path.exists(SIGNAL_HISTORY_CSV)
    csv_row = {
        "timestamp":      row[0],
        "type":           row[1],
        "entry_price":    row[2],
        "stop_loss":      row[3] or "",
        "take_profit":    row[4] or "",
        "strength":       row[5],
        "rsi":            row[6],
        "stoch_k":        row[7],
        "vwap":           row[8],
        "htf_4h":         row[9],
        "htf_1d":         row[10],
        "fear_greed":     row[11] or "",
        "news_sentiment": row[12] or "",
        "outcome":        "",
    }
    pd.DataFrame([csv_row]).to_csv(
        SIGNAL_HISTORY_CSV, mode="a", header=write_header, index=False,
    )
    logger.info("Signal logged → %s", SIGNAL_HISTORY_DB)
    return cur.lastrowid


# Reasons stored per cycle. The engine appends its veto lines AFTER the ~10
# condition lines, so the flat `reasons[:10]` slice this used to take dropped
# every one of them: across the first 24 days of the paper run, 195 cycles
# cleared the score bar, were vetoed by an engine gate, and stored a reason
# explaining that for 3. Keep the decisive lines unconditionally and
# spend the budget on the descriptive ones.
_REASON_BUDGET = 10          # descriptive lines kept per cycle
_VETO_MARKER = "⛔"
# The macro and post-news gates force HOLD through a warning line, not a veto
# marker, so they are matched on the phrase that states the verdict.
_HOLD_PHRASES = ("forced HOLD", "downgraded to HOLD")


def _is_decisive(reason):
    """True when this reason changed the verdict rather than describing it."""
    return reason.startswith(_VETO_MARKER) or any(p in reason for p in _HOLD_PHRASES)


def _select_reasons(reasons_raw, budget=_REASON_BUDGET):
    """Every decisive reason plus up to `budget` descriptive ones, in engine order."""
    keep, spent = [], 0
    for r in reasons_raw:
        if _is_decisive(r):
            keep.append(r)
        elif spent < budget:
            keep.append(r)
            spent += 1
    return [r[2:].strip() if r[:1] in "✓✗⚠" else r.strip() for r in keep]


def log_cycle(signal, df, market_structure, htf, mode):
    """Log every cycle (including HOLD) to cycle_log for later analysis."""
    last     = df.iloc[-1]
    buy_s    = signal.get("buy_score", 0)
    sell_s   = signal.get("sell_score", 0)
    thresh   = signal.get("_threshold", 0)

    # Market structure
    mkt = market_structure or {}
    funding  = mkt.get("funding", {})
    ls       = mkt.get("long_short", {})
    dxy      = mkt.get("dxy", {})
    sp500    = mkt.get("sp500", {})
    btcdom   = mkt.get("btc_dom", {})
    stable   = mkt.get("stablecoin", {})
    oi       = mkt.get("open_interest", {})
    taker    = mkt.get("taker", {})          # futures only — NULL on spot rows
    gold     = mkt.get("gold", {})
    vix      = mkt.get("vix", {})

    # HTF as JSON
    htf_clean = {}
    if htf:
        for k, v in htf.items():
            if k.endswith("_indicators") and isinstance(v, dict):
                htf_clean[k] = {ik: iv for ik, iv in v.items()
                                if not isinstance(iv, float) or iv == iv}  # skip NaN
            else:
                htf_clean[k] = v
    import json
    htf_json = json.dumps(htf_clean) if htf_clean else ""

    reasons_clean = _select_reasons(signal.get("reasons", []))

    # NULL, not "{}", when the engine produced none: "no contributions recorded" and
    # "every condition scored zero" are different facts and the column must keep them apart.
    _contrib = signal.get("_contributions")
    contributions_json = json.dumps(
        {k: [round(float(v[0]), 4), round(float(v[1]), 4)] for k, v in _contrib.items()}
    ) if _contrib else None

    _variants = signal.get("_variants")
    variants_json = json.dumps(_variants, default=float) if _variants else None
    _dis = signal.get("_disabled_contributions")
    disabled_json = json.dumps(
        {k: [round(float(v[0]), 4), round(float(v[1]), 4)] for k, v in _dis.items()}
    ) if _dis else None

    # Open positions count for this mode
    open_count = len(get_open_positions(mode))

    row = (
        datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S"),
        mode,
        signal["type"],
        round(last["close"], 2),
        round(buy_s, 2),
        round(sell_s, 2),
        round(signal.get("strength", 0), 2),
        round(thresh, 2),
        round(thresh - max(buy_s, sell_s), 2) if signal["type"] == "HOLD" else 0,
        round(last.get("RSI_14", 0), 2),
        round(last.get("StochRSI_K") or 0, 2),
        round(last.get("StochRSI_D") or 0, 2),
        round(last.get("MACD", 0), 2),
        round(last.get("MACD_Signal", 0), 2),
        round(last.get("VWAP_24") or 0, 2),
        round(last.get("EMA_200", 0), 2),
        round(last.get("ATR_14", 0), 2),
        round(df["OBV"].iloc[-1] - df["OBV"].iloc[-5], 2),
        round(last.get("BB_Upper", 0), 2),
        round(last.get("BB_Lower", 0), 2),
        signal.get("rsi_divergence", "NONE"),
        round(funding.get("rate_pct", 0), 6) if funding else 0,
        round(ls.get("ratio", 1), 4) if ls else 0,
        round(dxy.get("current", 0), 3) if dxy else 0,
        round(dxy.get("change_pct", 0), 4) if dxy else 0,
        round(sp500.get("current", 0), 2) if sp500 else 0,
        round(sp500.get("change_pct", 0), 4) if sp500 else 0,
        round(btcdom.get("current", 0), 2) if btcdom else 0,
        round(stable.get("total_b", 0), 2) if stable else 0,
        round(oi.get("change_pct", 0), 4) if oi else 0,
        round(funding.get("basis_pct", 0), 6) if funding else 0,
        round(taker.get("ratio"), 4) if taker.get("ratio") is not None else None,
        round(gold.get("current"), 2) if gold.get("current") else None,
        round(gold.get("change_pct"), 3) if gold.get("current") else None,
        round(vix.get("current"), 2) if vix.get("current") else None,
        round(vix.get("change_pct"), 3) if vix.get("current") else None,
        signal.get("fear_greed_value"),
        signal.get("news_sentiment", "NEUTRAL"),
        htf_json,
        " | ".join(reasons_clean),
        contributions_json,
        variants_json,
        disabled_json,
        open_count,
    )
    c = _conn()
    c.execute(
        """INSERT INTO cycle_log
           (timestamp, mode, type, price, buy_score, sell_score, strength, threshold,
            gap_to_fire, rsi, stoch_k, stoch_d, macd, macd_signal, vwap, ema200, atr,
            obv_slope, bb_upper, bb_lower, rsi_div, funding_rate, ls_ratio, dxy,
            dxy_change, sp500, sp500_change, btc_dom, stablecoin_b, oi_change,
            basis_pct, taker_ratio, gold, gold_change, vix, vix_change,
            fear_greed, news_sentiment, htf_data, reasons, contributions, variants,
            disabled_contributions, open_positions)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        row,
    )
    c.commit()


def get_market_history(hours=168):
    """Trailing funding / L/S / basis readings for signals/variants.py.

    Read from FUTURES rows only — they are hourly, and spot rows repeat the same market
    data every 4h. A fetch failure logs 0 / 1.0 / 0, and those placeholders are dropped
    per field: a z-score against them would measure outages, not the market.
    """
    rows = _conn().execute(
        "SELECT funding_rate, ls_ratio, basis_pct FROM cycle_log "
        "WHERE mode='futures' ORDER BY timestamp DESC LIMIT ?", (hours,)
    ).fetchall()
    out = {"funding_rate": [], "ls_ratio": [], "basis_pct": []}
    for fr, ls, basis in rows:
        if fr not in (None, 0.0):
            out["funding_rate"].append(fr)
        if ls not in (None, 1.0, 0.0):
            out["ls_ratio"].append(ls)
        if basis not in (None, 0.0):
            out["basis_pct"].append(basis)
    return out


def update_signal_outcome(signal_id, outcome, closed_at=None):
    """Mark a signal row as WIN / LOSS / BREAKEVEN."""
    c = _conn()
    c.execute(
        "UPDATE signals SET outcome=?, closed_at=? WHERE id=?",
        (outcome, closed_at or datetime.now(UTC).isoformat(), signal_id),
    )
    c.commit()


_SHADOW_COLS = ("timestamp", "mode", "signal_type", "strength", "threshold", "confidence",
                "entry_price", "stop_loss", "take_profit", "tp2", "atr",
                "signal_id", "provider", "model", "verdict",
                "opinion_confidence", "reason", "error", "latency_ms", "input_tokens",
                "output_tokens")


def log_shadow_opinion(rec, conn=None):
    """Store one agents/shadow.py record. Shadow opinions never feed back into trading.
    `conn` lets the background shadow thread write through its own connection."""
    c = conn if conn is not None else _conn()
    c.execute(f"INSERT INTO shadow_opinions ({', '.join(_SHADOW_COLS)}) "
              f"VALUES ({', '.join('?' * len(_SHADOW_COLS))})",
              tuple(rec.get(k) for k in _SHADOW_COLS))
    c.commit()


_EXIT_COLS = ("timestamp", "position_id", "mode", "side", "entry_price", "price",
              "pnl_if_closed_pct", "hours_held", "provider", "model", "verdict",
              "opinion_confidence", "reason", "error", "latency_ms", "input_tokens",
              "output_tokens")


def log_exit_opinion(rec, conn=None):
    """Store one agents/exit_shadow.py record. Exit opinions never close a position."""
    c = conn if conn is not None else _conn()
    c.execute(f"INSERT INTO shadow_exit_opinions ({', '.join(_EXIT_COLS)}) "
              f"VALUES ({', '.join('?' * len(_EXIT_COLS))})",
              tuple(rec.get(k) for k in _EXIT_COLS))
    c.commit()


_FLIP_COLS = ("timestamp", "position_id", "side", "entry_price", "price", "pnl_if_closed_pct",
              "hours_held", "new_side", "new_strength", "new_confidence", "new_stop_loss",
              "new_take_profit", "provider", "model", "verdict", "opinion_confidence",
              "reason", "error", "latency_ms", "input_tokens", "output_tokens")


def log_flip_opinion(rec, conn=None):
    """Store one agents/flip_shadow.py record. Flip opinions never close or open a position."""
    c = conn if conn is not None else _conn()
    c.execute(f"INSERT INTO shadow_flip_opinions ({', '.join(_FLIP_COLS)}) "
              f"VALUES ({', '.join('?' * len(_FLIP_COLS))})",
              tuple(rec.get(k) for k in _FLIP_COLS))
    c.commit()


def log_signal_block(mode, signal_type, gate, reason, strength=None, confidence=None, signal_id=None):
    """Record a Phase 3 gate block for retrospective analysis.

    Lets us answer "which gate blocks the most signals" so we can tune the
    pipeline — e.g. if 'confidence_first' fires 90% of the time, the
    NORMAL floor may be too strict for the current market regime.
    """
    c = _conn()
    c.execute(
        """INSERT INTO signal_blocks
           (timestamp, mode, signal_type, gate, reason, strength, confidence, signal_id)
           VALUES (?,?,?,?,?,?,?,?)""",
        (
            datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S"),
            mode, signal_type, gate, reason,
            float(strength) if strength is not None else None,
            confidence, signal_id,
        ),
    )
    c.commit()


# ---------------------------------------------------------------------------
# Paper position CRUD
# ---------------------------------------------------------------------------

def open_paper_position(signal, mode='futures', pyramid_entry=None, size_factor=1.0):
    """Record a new open paper position from a BUY/SELL signal.

    Returns the position row id.
    """
    conn = _conn()
    tp1 = signal["take_profit"]
    tp2 = signal.get("tp2", tp1)
    opened_at = datetime.now(UTC).isoformat()
    atr = signal.get("atr")
    cur = conn.execute(
        """INSERT INTO paper_positions
           (signal_id, type, entry_price, stop_loss, take_profit,
            opened_at, atr, trailing_stop, tp1, tp2, partial_closed, mode, pyramid_entry, size_factor,
            last_checked_at)
           VALUES (?,?,?,?,?,?,?,?,?,?,0,?,?,?,?)""",
        (
            signal.get("db_id"),
            signal["type"],
            signal["entry_price"],
            signal["stop_loss"],
            tp1,
            opened_at,
            atr,
            signal["stop_loss"],   # trailing_stop starts at original SL
            tp1,
            tp2,
            mode,
            pyramid_entry,
            size_factor,
            opened_at,
        ),
    )
    conn.commit()
    return cur.lastrowid


def get_open_positions(mode=None):
    """Return list of dicts for all open paper positions, optionally filtered by mode."""
    c = _conn()
    if mode is not None:
        rows = c.execute(
            "SELECT * FROM paper_positions WHERE outcome IS NULL AND mode = ?", (mode,)
        ).fetchall()
    else:
        rows = c.execute(
            "SELECT * FROM paper_positions WHERE outcome IS NULL"
        ).fetchall()
    return [dict(r) for r in rows]


def has_open_position_same_direction(direction, mode=None):
    """Return True if an open position already exists with the same direction."""
    c = _conn()
    if mode is not None:
        row = c.execute(
            "SELECT COUNT(*) FROM paper_positions WHERE outcome IS NULL AND type = ? AND mode = ?",
            (direction, mode),
        ).fetchone()
    else:
        row = c.execute(
            "SELECT COUNT(*) FROM paper_positions WHERE outcome IS NULL AND type = ?",
            (direction,),
        ).fetchone()
    return row[0] > 0


def get_open_position_count_by_direction(direction, mode=None):
    """Return count of open positions with the given direction, optionally filtered by mode."""
    c = _conn()
    if mode is not None:
        row = c.execute(
            "SELECT COUNT(*) FROM paper_positions WHERE outcome IS NULL AND type = ? AND mode = ?",
            (direction, mode),
        ).fetchone()
    else:
        row = c.execute(
            "SELECT COUNT(*) FROM paper_positions WHERE outcome IS NULL AND type = ?",
            (direction,),
        ).fetchone()
    return row[0]


def close_paper_position(pos_id, outcome, pnl_pct, closed_at=None, exit_price=None):
    """Mark a paper position as closed, weighting P&L by size_factor for pyramid entries.

    `closed_at` is always a timestamp (ISO string); `exit_price` stores the fill
    price separately so that day-bucketed queries on `closed_at` are not corrupted
    by numeric values.

    Also propagates the outcome to the linked `signals` row when one exists, so
    retrospective queries on the signals table (score vs realised outcome) work.
    """
    c = _conn()
    row = c.execute(
        "SELECT size_factor, signal_id FROM paper_positions WHERE id=?", (pos_id,)
    ).fetchone()
    sf = float(row["size_factor"] or 1.0) if row else 1.0
    signal_id = row["signal_id"] if row else None

    # Back-compat: callers used to pass a numeric `closed_at` meaning exit price.
    # Detect that case and route it into the right column with a warning.
    if closed_at is not None and not isinstance(closed_at, str):
        try:
            exit_price = exit_price if exit_price is not None else float(closed_at)
        except (TypeError, ValueError):
            pass
        closed_at = None

    ts_iso = closed_at or datetime.now(UTC).isoformat()
    c.execute(
        """UPDATE paper_positions
           SET outcome=?, pnl_pct=?, closed_at=?, exit_price=?
           WHERE id=?""",
        (
            outcome, round(pnl_pct * sf, 3), ts_iso,
            float(exit_price) if exit_price is not None else None,
            pos_id,
        ),
    )
    # Propagate to the linked signal row — ONLY for WIN/LOSS. Non-organic
    # closes (VOL_EXIT, TIME_EXIT, FUNDING_EXIT, MACRO_CLOSE, FLIP,
    # BREAKER_CLOSE) cut the trade short before the signal had a chance to
    # play out, so they don't reflect signal quality. Leaving signals.outcome
    # NULL for those keeps retrospective queries clean (signal score vs
    # realised outcome → only WIN/LOSS resolved trades).
    if signal_id is not None and outcome in ("WIN", "LOSS"):
        c.execute(
            "UPDATE signals SET outcome=?, closed_at=? WHERE id=?",
            (outcome, ts_iso, signal_id),
        )
    c.commit()


def update_trailing_stop(pos_id, new_sl):
    """Move the trailing stop to *new_sl*."""
    c = _conn()
    c.execute(
        "UPDATE paper_positions SET trailing_stop=? WHERE id=?",
        (round(new_sl, 2), pos_id),
    )
    c.commit()


def set_last_checked(pos_id, iso):
    """Record where the resting-order walk resumes for this position."""
    c = _conn()
    c.execute("UPDATE paper_positions SET last_checked_at=? WHERE id=?", (iso, pos_id))
    c.commit()


def partial_close_position(pos_id, pnl_pct, new_sl):
    """Record the first-half exit at TP1.

    Marks partial_closed=1, stores partial_pnl, and moves trailing_stop to
    *new_sl* — the caller decides where: futures snaps to breakeven, spot uses
    entry − 0.5×ATR so fees don't turn the remaining half into a loss.
    """
    c = _conn()
    c.execute(
        """UPDATE paper_positions
           SET partial_closed=1, partial_pnl=?, trailing_stop=?
           WHERE id=?""",
        (round(pnl_pct, 3), round(new_sl, 2), pos_id),
    )
    c.commit()


# ---------------------------------------------------------------------------
# Statistics
# ---------------------------------------------------------------------------

def get_recent_signals(limit=50):
    """Return the most recent *limit* signal rows as dicts."""
    rows = _conn().execute(
        "SELECT * FROM signals ORDER BY id DESC LIMIT ?", (limit,)
    ).fetchall()
    return [dict(r) for r in reversed(rows)]


def get_win_rate(mode=None):
    """Win rate = WINS / (WINS + LOSSES) from paper_positions.

    MACRO_CLOSE and BREAKEVEN excluded from denominator.
    Returns None when there is no resolved data.
    """
    c = _conn()
    mf, mp = ("AND mode = ?", [mode]) if mode else ("", [])
    total = c.execute(
        f"SELECT COUNT(*) FROM paper_positions WHERE outcome IN ('WIN','LOSS') {mf}",
        mp,
    ).fetchone()[0]
    if total == 0:
        return None
    wins = c.execute(
        f"SELECT COUNT(*) FROM paper_positions WHERE outcome='WIN' {mf}", mp
    ).fetchone()[0]
    return wins / total


def get_outcome_breakdown(mode=None):
    """Return dict of outcome → count from paper_positions for stats display."""
    c = _conn()
    mf, mp = ("AND mode = ?", [mode]) if mode else ("", [])
    rows = c.execute(
        f"SELECT outcome, COUNT(*) as cnt FROM paper_positions "
        f"WHERE outcome IS NOT NULL {mf} GROUP BY outcome", mp
    ).fetchall()
    return {r["outcome"]: r["cnt"] for r in rows}


def get_profit_factor(mode=None):
    """Profit factor = gross winning P&L / gross losing P&L from paper_positions.

    Returns float('inf') when there are wins but no losses.
    Returns None when there is no resolved data at all.
    """
    c = _conn()
    mf, mp = ("AND mode = ?", [mode]) if mode else ("", [])
    wins = c.execute(
        f"SELECT COALESCE(SUM(pnl_pct), 0) FROM paper_positions WHERE outcome='WIN' {mf}",
        mp,
    ).fetchone()[0]
    losses = c.execute(
        f"SELECT COALESCE(SUM(ABS(pnl_pct)), 0) FROM paper_positions WHERE outcome='LOSS' {mf}",
        mp,
    ).fetchone()[0]
    if losses == 0:
        return float("inf") if wins > 0 else None
    return wins / losses


def get_daily_pnl(mode=None):
    """Sum of pnl_pct for positions closed today (UTC). Used for daily loss limit."""
    c = _conn()
    today = datetime.now(UTC).strftime("%Y-%m-%d")
    mf, mp = ("AND mode = ?", [mode]) if mode else ("", [])
    rows = c.execute(
        f"SELECT pnl_pct FROM paper_positions "
        f"WHERE pnl_pct IS NOT NULL AND closed_at >= ? {mf}",
        [today + " 00:00:00"] + (mp if isinstance(mp, list) else [mp] if mp else []),
    ).fetchall()
    return sum(r["pnl_pct"] for r in rows) if rows else 0.0


def get_drawdown(mode=None, since=None):
    """Return (current_drawdown_pct, max_drawdown_pct) from the closed-trade
    equity curve.

    `get_closed_pnl()` returns the SUM of realised returns — cumulative P&L, not
    drawdown. An account up 30% that gives back 18% sits in an 18% drawdown while
    its cumulative return is still +12%, so a breaker reading `max(0, -total)`
    saw 0 and never fired. Peak starts at 0, so an account that has only ever
    lost still reports its full loss, exactly as before.

    `since` (run 6, 2026-11-28): only positions OPENED at or after it count, so a new run's
    breaker is not tripped by an earlier run's losses. None keeps the all-time curve.
    """
    c = _conn()
    mf, mp = ("AND mode = ?", [mode]) if mode else ("", [])
    if since:
        mf += " AND substr(replace(opened_at, 'T', ' '), 1, 19) >= substr(replace(?, 'T', ' '), 1, 19)"
        mp = mp + [since]
    rows = c.execute(
        f"SELECT pnl_pct FROM paper_positions WHERE pnl_pct IS NOT NULL {mf} "
        f"ORDER BY COALESCE(closed_at, ''), id",
        mp,
    ).fetchall()
    cum = peak = max_dd = 0.0
    for r in rows:
        cum += r["pnl_pct"]
        peak = max(peak, cum)
        max_dd = max(max_dd, peak - cum)
    return round(peak - cum, 3), round(max_dd, 3)


def get_closed_pnl(mode=None):
    """Return (total_pnl_pct, total_trades, avg_pnl_pct) for paper positions."""
    c = _conn()
    if mode is not None:
        rows = c.execute(
            "SELECT pnl_pct FROM paper_positions WHERE pnl_pct IS NOT NULL AND mode = ?", (mode,)
        ).fetchall()
    else:
        rows = c.execute(
            "SELECT pnl_pct FROM paper_positions WHERE pnl_pct IS NOT NULL"
        ).fetchall()
    if not rows:
        return 0, 0, 0
    pnls = [r["pnl_pct"] for r in rows]
    return sum(pnls), len(pnls), sum(pnls) / len(pnls)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _maybe_float(val) -> Optional[float]:
    if val is None or val == "" or (isinstance(val, float) and pd.isna(val)):
        return None
    try:
        return float(val)
    except (ValueError, TypeError):
        return None


def _maybe_int(val) -> Optional[int]:
    if val is None or val == "" or (isinstance(val, float) and pd.isna(val)):
        return None
    try:
        return int(float(val))
    except (ValueError, TypeError):
        return None


# Auto-migrate on import
migrate_from_csv()
