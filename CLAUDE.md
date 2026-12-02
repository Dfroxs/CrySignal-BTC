# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

> **Start with `PAPER_RUN.md`.** A live paper run is in progress. (A second bot,
> `nakhoda-alloc` from the sibling `../Nakhoda` repo, shared the VPS until 2026-11-11 and
> has been removed.) That note says what is running, what changed between runs, which open
> items need `sudo`, and the traps that have already cost a session time. Nothing here supersedes its one rule:
> **change nothing while a run is live.**

## Goal: collect data, then improve toward real profit

**Reset by the owner on 2026-10-09.** Until then this section read "development is
stopped". The bot is still paper-only, and its job is now two things: **yield trade
data**, and be **iteratively improved until it makes real profit**. A paper run that
opens nothing tests nothing. Run 1 opened 3 spot and 0 futures positions in 35 days,
and run 2 opened none. That is the anomaly to fix, not a safe state. Virtual losses cost
nothing; missing data costs the run.

**What is already known, and must not be forgotten while improving:**

- STEP 1 (2026-08-30) tested all 22 scoring conditions across 8 assets and 7 years.
  **No component's predictive power survived a change of market or period.** See
  CHANGELOG "STEP 1 CLOSED".
- The assembled entry is **no better than random entry**, and the sign flips with the
  period (`docs/superpowers/specs/2026-09-24-entry-results.md`).
- Confidence tiers do not order outcomes (`2026-10-04-deadzone-results.md`).
- The Phase 3 gate stack admits ~3% of engine BUYs. At that rate **no single gate can be
  judged on its own trade count** (`2026-10-09-reentry-age-results.md`).
- Every value in `config.py` rests on 2–8 closed trades drawn from mutually blocking
  sequences.
- **Closed 2026-11-20/21, never re-test (results docs in `docs/superpowers/specs/`):**
  - S/R as a scoring bonus failed in both forms:
    - H-SR: the repaired 50-bar rule, 5 of 10 cells;
    - H-SR2: trader-style HTF zones, 4 of 10 cells.
  - The BTC bot's rules on the scanner's 8 altcoins (H-EA) failed: 9 of 16 cells against a
    mirror twin, netting +0.02% per trade.
  - **Closed 2026-11-28:** exit rules alone (H-EX) failed. On random entries in both
    directions over the 9 scanner coins, no stop/target/trailing rule reached 12 of 18
    positive cells. The trailing rules' gains were the market's direction.
  - **Closed 2026-11-28:** cross-asset inputs (H-MK).
    - The S&P 500 condition is **WRONG-WAY**: a falling S&P comes before a better BTC day.
    - DXY, gold and VIX are INCONCLUSIVE.
  - **Closed 2026-11-28:** basis and funding after August (H-F4) are INCONCLUSIVE. The
    pooled IC is about 0, and BTC flipped sign. H-F's effect is not visible on fresh data.

So the route to profit is probably **not** retuning existing weights, thresholds or
gates. That has been tried, and it produced the noise-fitted values above.

**How to improve without fooling ourselves.** This discipline is what makes a profit
claim real; it is not an obstacle to profit:

1. **Pre-register** a change, with its pass/fail criteria, before any figure exists.
2. Test it **against a count-matched random baseline**, on data not used to design it
   (`scripts/entry_ic.py`, `condition_ic.py --matrix --only`, `reentry_ic.py`).
3. Changes that exist to make the paper run **yield data** (e.g. ending a gate lockout)
   may ship as recorded **design decisions** without a profit claim. Write them up as
   such, never as test results.

**Most promising source of edge:** the data only the live bot sees. `backtest.py` must
score funding, L/S, open interest, basis, taker ratio, gold, VIX and the news overlay as
NEUTRAL, because no free historical API serves them. That was 7.5 of the then 26.5-point
futures ceiling (basis and taker are now pruned), never tested. The live bot fetches all of it every cycle, and
`cycle_log` persists 37 fields hourly. Testing those fields against forward returns, as
the data accumulates, is the first edge search this project has never been able to run.

**Run 5** (started 2026-11-20 17:57 UTC, see `PAPER_RUN.md`) runs unattended on a VPS
(`~/playground/CrySignal-BTC`, systemd unit `spotsignal`). Land changes on `develop`, then
cherry-pick onto a `deploy/*` branch from `origin/main` and open a PR; the owner merges
it. The server tracks `main` and is updated deliberately:

```bash
cd ~/playground/CrySignal-BTC && git pull && sudo systemctl restart spotsignal
```

`deploy/setup.sh` provisions a fresh host end to end. Its step 0 refuses to
proceed unless Binance answers 200 — see the silent-failure note below for why
that check is not optional.

## Running the bot

```bash
source venv/bin/activate
python3 run_bot.py              # one full cycle (spot + futures)
python3 run_bot.py --loop 60   # repeat every 60 minutes
python3 news_scraper.py        # Phase 1 only — update data/CSVs
python3 backtest.py            # replay 90 days of 1H OHLCV (futures, default)
python3 backtest.py --mode spot # replay 90 days of 4H OHLCV (spot)
```

The venv uses **Python 3.14**. To install/sync dependencies:
```bash
venv/bin/pip install -r requirements.txt
```

## Configuration

All tunable values are in `config.py`, overridable via environment variables. Copy `.env.example` to `.env` — it lists every supported variable.

⚠️ Setting `SIGNAL_THRESHOLD` or `SPOT_THRESHOLD` in `.env` **switches the
adaptive controller off entirely** — `_get_adaptive_threshold()` returns the
override and never runs its frequency or win-rate logic. Both lines ship
commented out for that reason.

⚠️ **When Binance is unreachable the bot does not fail — it degrades.** Funding,
L/S, open interest, basis and taker ratio each fall back to NEUTRAL on their own,
so the system keeps running as a quieter, weaker version of itself, with nothing in the
signal to say so. The Yahoo series (gold, VIX, DXY, S&P) fail the same way; gold and VIX
were blank in 740 and 191 cycles until `range=5d` (2026-11-20). The hourly alarm now raises
`data:<name>` when any of these is blank in 3 futures cycles in a row. The spot
mirror in `signals/market_data.py` covers spot reads only; futures endpoints have
no fallback. Detect it after the fact with:

```sql
SELECT COUNT(*) FROM cycle_log WHERE mode='futures' AND funding_rate = 0;
```

## Architecture

Four-phase single-pass pipeline per cycle:

**Phase 1 — `news_scraper.py`**
Fetches FinancialJuice RSS, CoinGecko API, and ForexFactory XML macro calendar. Deduplicates, scores keyword sentiment, writes `data/crypto_news_sentiment.csv` and `data/macro_events.csv`. Non-fatal — analysis continues on stale data if scrape fails.

**Phase 2 — `signals/` package**
Computes indicators, scores every numbered condition in `signals/engine.py:generate_signals()`, and applies the news/macro overlay.

*Spot (4H):* `analyze_spot_signal()` fetches 4H OHLCV (VWAP over 6 candles = 24H), then runs conditions via `generate_signals(..., mode='spot')`. HTF trend uses 1D + 1W EMA200 (`get_spot_htf_trend()`). Futures-only conditions (funding, L/S, OI, basis) are skipped. Threshold: `SPOT_THRESHOLD` (base 4.06 since run 6), max score: `SPOT_MAX_SCORE` (21.25).

*Futures (1H):* `analyze_futures_signal()` fetches 1H OHLCV (VWAP over 24 candles), runs all conditions via `generate_signals(..., mode='futures')`. HTF trend uses 4H + 1D EMA200 (`get_htf_trend()`). Threshold: `SIGNAL_THRESHOLD` (base 4.56 since run 6), max score: `SIGNAL_MAX_SCORE` (23.25).

Both use `ThreadPoolExecutor` to fetch market data in parallel. Spot skips funding rate, L/S ratio, and open interest fetches entirely.

After scoring, `integrate_news_with_signal()` applies the macro hold gate (HIGH-impact USD event within 2h reduces score by −2.0 and forces HOLD if weak) and adjusts strength based on Fear & Greed.

**Phase 3 — `trading/` package**
- `trading/paper.py` — opens and closes paper positions per mode (`'spot'` or `'futures'`). Implements trailing stop + partial TP:
  - **TP1** (50%) hit → trailing stop moves to breakeven
  - **TP2** (50%, 2× TP1 distance) hit or trailing stop triggered → full close
  - P&L blended: `partial_pnl * 0.5 + remaining_pnl * 0.5`
  - MACRO_CLOSE outcome when all positions force-closed ahead of HIGH-impact event
- **Spot pyramiding:** on STRONG BUY with an open BUY position, opens a pyramid entry (max 3 total). Each level uses tighter SL (×0.8) and smaller size (×0.5), with 11 safety gates.
- Max positions: 3 spot (1 initial + 2 pyramid). Futures holds **one** position
  at a time — an opposite signal closes and flips, a same-direction one is skipped.

**Phase 4 — `notifier/` package**
- `notifier/common.py` — shared helpers + `send_signal_alert()` dispatcher
- `notifier/telegram.py` — Telegram formatters (compact card, consolidated, close) + sender
- `send_signal_alert(spot_signal, futures_signal)` sends one combined Telegram message. Each section shows full analysis: price & trend, market structure, top headlines, all-time performance, position sizing (SPOT + FUTURES), and NOTE verdict. HTML parse mode.

## Persistence

`trading/history.py` — SQLite `data/signal_history.db` with three tables:
- `signals` — one row per signal fired, with indicator snapshot and outcome
- `paper_positions` — open/closed trades with `mode` column (`'spot'`/`'futures'`), trailing stop, TP1/TP2, partial close state
- `cycle_log` — every cycle including HOLDs; 35+ fields: scores, all technicals, market structure, HTF indicators (JSON), sentiment, reasons, open position count, `contributions`, `variants`, and `disabled_contributions` (what each disabled condition would have added; never scored)

All queries that touch paper positions accept `mode=None` (all) or `mode='spot'`/`mode='futures'` for per-mode filtering: `get_open_positions(mode)`, `get_closed_pnl(mode)`.

Legacy CSV (`data/signal_history.csv`) is still written as fallback. `migrate_from_csv()` runs on import.

**Cache files in `data/`** (6-hour TTL, checked by `_cache_fresh()`):
- `stablecoin_cache.json`, `btc_dom_cache.json`, `oi_cache.json` — market structure data
- `threshold_state.json` — futures adaptive threshold rolling signal log
- `spot_threshold_state.json` — spot adaptive threshold rolling signal log

## Signal scoring — when adding new conditions

`generate_signals(df, htf=None, market_structure=None, sr=None, mode='futures', threshold_override=None, disabled=None)`

- `threshold_override` is how `signals/spot.py` and `signals/futures.py` inject their per-mode adaptive threshold.
- `disabled` selects the active condition set: `None` applies `config.DISABLED_CONDITIONS`, an empty collection scores everything, and a list ablates exactly those names. Ablation rolls the accumulators back at the condition's checkpoint, so it cannot drift from the real scoring path — but flags a condition sets for later blocks (`_rsi_os` and friends) are *not* unset.

**Adding a condition means adding a row to `config.CONDITION_MAX`**, keyed by the name its `_mark()` checkpoint emits, with its BUY-side ceiling for `(spot, futures)`. Use `0.00` for the mode that skips it. `SIGNAL_MAX_SCORE` and `SPOT_MAX_SCORE` are summed from that table over the active set — do not hand-edit them.

Thresholds are derived as a **fraction of that ceiling**, not absolute numbers, so pruning a condition lowers the bar with it. The fractions in `config.py` reproduce the historical 5.2 / 4.3 / 4.0 / 8.0 / 3.0 / 7.0 exactly at the pre-pruning maxima of 26.50 and 22.50 — that is 19.6% and 19.1% of max, not the ~25–30% an earlier revision of this file claimed.

Every condition also emits `signal['_contributions'][name] = (buy_delta, sell_delta)` via a read-only checkpoint. `scripts/condition_ic.py` correlates those against forward returns; `backtest.py --disable` ablates them.

A **disabled** condition scores (0, 0), but `_mark()` records what it *would* have added in `signal['_disabled_contributions']`, persisted as `cycle_log.disabled_contributions`. So a pruned or not-yet-tested condition keeps a live record. `condition_ic.py --include-disabled` scores it from that record. Today `DISABLED_CONDITIONS` holds `basis`, `taker`, `support_resistance` (H-SR FAILED), `sr_zone` (built disabled, H-SR2 FAILED) and, since run 6, `sp500` (own checkpoint; H-MK WRONG-WAY), so the ceilings are futures 23.25 and spot 21.25.

### Threshold layering — do not re-floor in the engine

Three things adjust the bar, and each owns a different layer:

1. `market_data._get_adaptive_threshold()` moves the **base** on signal
   frequency and win rate, and clamps it with `max(base - step, t_min)`. The
   per-mode minimum lives here and nowhere else.
2. `generate_signals()` adds the **session and regime bumps** on top, in full.
3. Only `_ABS_MIN_THRESHOLD` (0.5) remains as a floor — below that a threshold
   is an off switch, not a bar.

Re-applying the per-mode minimum after step 2 looks like a safety fix and is
not: once the controller has walked the base down to `THRESHOLD_MIN`,
`max(4.0 − 0.25 − 0.25, 4.0)` discards both negative bumps at exactly the moment
a lower bar is the controller's intent, leaving only the `+0.5` Asia bump. This
was shipped and reverted within one release; `test_engine_does_not_reapply_the_mode_minimum`
guards it.

## Only closed bars are scored

`fetch_ohlcv_df(..., closed_only=True)` — the default — drops the bar still forming
before any indicator is computed. The exchange serves it as the last row and
`engine.generate_signals` scores `df.iloc[-1]`, so until 2026-10-04 the bot was scoring a
bar **one minute old**: open, high, low and close within a few dollars, every rolling
indicator ending on a stub, and the entry-wick gate dividing by a range of a few dollars.

Measured over 1,200 candles, that changed the verdict on **13.6%** of them and the score
by up to **3.75 of SPOT_MAX_SCORE 22.50**. It also left `backtest.py` unable to reproduce
the live bot at all, since the backtest scores closed bars — no backtest figure produced
before this described the system that was running.

The bot runs at `:01`, one minute after a bar closes, so the newest closed bar's close is
the live price for every purpose here and nothing needs injecting to replace it.

**This landed on `develop` and belongs to the NEXT run.** The paper run started
2026-08-30 is pinned to the version it began with.

## Backtest limitations

`backtest.py` only tests technical conditions (EMA, RSI, MACD, volume, BB, HTF, divergence, OBV, StochRSI, ADX, S/R, VWAP). All market structure conditions (funding, L/S, DXY, S&P, stablecoin, BTC.D, OI, basis) score as NEUTRAL — no historical API exists for these. Results are therefore **conservative** compared to live trading.

HTF comes from the real 1D/1W (spot) or 4H/1D (futures) series fetched from the exchange, using the same `htf_indicator_series()` the live path uses — not from resampling the base timeframe, which could not hold enough bars for an EMA200. The backtest reads only HTF bars that had already **closed** at the candle being evaluated, so it lags live by at most one HTF bar rather than leaking the rest of a forming bar backwards.

`_fetch_ohlcv_paged()` pages around the exchange's 1000-bar cap on a single `fetch_ohlcv()` call — without it a request for 2360 hourly candles silently returned 1000. `_fetch_ohlcv_range()` pages forward through an explicit span so one period can be tested against another.

An HTF fetch that fails degrades to `htf=None` with a warning rather than aborting the run — `scripts/backtest_offline.py` relies on that, since it patches `fetch_ohlcv_df` and the HTF loader deliberately bypasses it.

### Backtest flags

```
--start / --end YYYY-MM-DD   explicit window, so 2024 can be tested against 2025
--walk-forward N             split the window into N sequential periods, parameters fixed
--gates                      also simulate every signal the entry gates rejected
--costs                      re-price every trade at other execution-cost levels
--disable a,b                ablate conditions on top of config.DISABLED_CONDITIONS
--all-conditions             ignore DISABLED_CONDITIONS for this run
```

`--gates` reports per-trade P&L on both sides. Comparing totals across unequal trade counts cannot show whether the gates *select* or merely *thin*; only the per-trade figures can.

### A threshold sweep does not measure selectivity

Two things make threshold comparisons in this harness misleading, and both are
structural rather than statistical:

1. **Lowering the threshold replaces trades rather than adding them.**
   `open_until` blocks a same-direction signal while a position is open, so a
   lower bar fires an earlier signal whose position then swallows the window the
   higher bar's trade would have used. Measured on spot 2024: the losing trade
   at $43,242 that the 4.3 threshold takes does not exist at 2.8, where two
   different winners appear near the same price instead. Each threshold samples
   a **different sequence**, so results are non-monotonic by construction.

2. **`OPEN` rows inflate the apparent sample.** A position still alive at
   `max_hold` is recorded at 0.00% and excluded from every statistic. Spot 2024
   reports 3 signals at threshold 4.3 but closes **2**; 8 signals at 2.8 but
   closes **5**.

Together these mean no threshold in this repository has ever been calibrated on
more than a handful of closed trades drawn from mutually exclusive sequences —
including the configured 5.2 / 4.3. Treat a sweep as a description of what
happened, never as a basis for picking a value.

## scripts/

- `condition_ic.py` — scores each condition's contribution against forward
  returns over thousands of candles. The full system fires ~12–15 times a year
  and can never be validated on its own trade count; its components are
  evaluated every candle. `--start/--end` makes one period testable against
  another, `--horizons` sweeps holding periods from a single pass.
- `start_paper_run.py` — writes `data/paper_run_manifest.json` on the host that
  will run it. A manifest describes one run on one machine, so it is generated
  there and never committed.
- `backtest_offline.py` — deterministic replay from `data/btc_*_90d.csv`
  (not in the repo). It patches `fetch_ohlcv_df`; the HTF loader bypasses that
  patch by design and degrades to `htf=None`.
- `loss_forensics.py` — post-mortem on individual losing trades.
- `alt_engine_eval.py` — H-EA: the BTC bot's rules on the scanner's altcoins against a mirror twin (FAILED 2026-11-21). It checkpoints each cell (`--cache`), because a Binance timeout once killed a 4-hour run.

Run the heavy ones on a workstation, not the VPS: `backtest.py` and
`condition_ic.py` hold frames of thousands of rows and will exhaust 1 GB. They
need nothing from the server — both replay market data fetched from the
exchange. Only `analyze.py` reads the run's database:

```bash
scp <host>:~/playground/CrySignal-BTC/data/signal_history.db data/server.db
./venv/bin/python analyze.py --db data/server.db
```

`--db` exists so a pulled copy can be analysed without overwriting the local
database, which is the only copy of whatever it holds. Every report names its
source file and the span it covers, because two hosts otherwise produce reports
that are indistinguishable.

## Other processes on the VPS (read `PAPER_RUN.md` for their state)

- **Scanner** (`agents/scanner.py`, cron `:05`): prompt v4 (forced ranking of all coins; the top `TOP_K` = 2 are the picks, addendum d) to two AI arms plus random (the
  high-effort arms were stopped 2026-11-29 by the owner, addendum c, and the text below still describes all four)
  (H-MA, `docs/superpowers/specs/2026-11-28-multiarm-scanner-prereg.md`). Each arm has a
  futures and a spot demo book of $1,000:
  - Claude Opus 5.5, effort low (`scanner.db`) and high (`scanner_claude_high.db`);
  - Gemini 3.8 Flash, thinking low (`scanner_gemini.db`) and high (`scanner_gemini_high.db`);
  - a count-matched random arm (`scanner_random.db`), which deals Claude low's picks.

  Models are constants in `ARMS`, with no `.env` override. H-MA tests selection, profit
  after costs, thinking (high vs low) and consensus (both high arms), each family
  Holm-corrected.

  The hybrid arm (Claude + engine score, H-SC2) stopped 2026-11-28 and is never scored.
  `scanner_hybrid.db` stays as history and in the backups; `--hybrid` still runs it.

  `WINDOW_FROM` (set together with `ARMS_FROM`, 2026-12-04, addendum f) is the one boundary for the books' balances and the
  H-SC and H-SCD windows. Older positions are "carried": they run out but count in
  no balance, and they hold their coin's slot. To move the boundary again, change that one
  constant, add prereg addenda, and wrap fixture-dated tests with `_before_scanner_reset`.

  `ARMS_FROM` is H-MA's start.
  - **While it is None (phase 0),** every arm, random included, writes to `<db>_trial.db`,
    never scored.
  - **The alarm and the ops report watch only the databases the cron currently writes**
    (`active_db_names`).
  - **It is set,** together with `WINDOW_FROM`, only after every arm's health gates pass.
    The v3 trial passed 2026-11-29 (addendum b), prompt v4 (addendum d) reset it to None for its own trial,
    and the v4 trial passed 2026-11-30 (addendum e). Addendum f (2026-12-03) moved
    `ARMS_FROM = WINDOW_FROM` to 2026-12-04 00:00 UTC with new book levels (H-EX rule E2:
    stop 1 × and target 1 × ATR(1h) × √24). The model sees the levels, so the window restarted.
  - **Without `GEMINI_API_KEY`** the Gemini arms are skipped.
- **Dashboard** (`agents/dashboard.py`, user unit `spotsignal-dash`, `127.0.0.1:8080`, read-only):
  - tabs per method, each with a "Cara kerja" box;
  - open positions as tables grouped by method, coloured by book (futures purple, spot amber).

  Its `FIXED_TESTS` dates are copied from the scorers, and
  `test_dashboard_fixed_tests_match_their_scorers` fails when a window moves without them.
- **Q&A bot** (`spotsignal-qa`): reads `agents/qa_knowledge.md` on every question, so no
  restart is needed for knowledge edits.
- **Cron jobs:** alarm `:10`; backup 03:00; report 03:30; derivs archive 03:40; scoring day
  04:20, which runs each scorer once when it is due; news archive `:03`; trend forward
  00:10 (H-TF2, `agents/trend_forward.py`, Donchian 20/10 states of the 9 coins into
  `data/trend_forward.db`; no orders, no AI); carry monitor 00:20 (H-CM2,
  `agents/carry_monitor.py`, the funding "carry season" flag of the 9 coins into
  `data/carry_monitor.db`, Telegram only when it turns ON or OFF; paper record, no orders).
- **Secrets:** the Telegram token travels in URLs. Any process that configures logging calls
  `notifier.common.install_log_redaction()` so it never lands in a log.

## Changelog

Update `CHANGELOG.md` after every fix or feature change.
