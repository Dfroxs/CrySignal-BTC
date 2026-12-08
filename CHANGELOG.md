# Changelog

All notable changes to the SpotSignal project.

---

## 2026-12-08 — Mac backup pull: wait for network, retry, no false "VPS down"

`scripts/pull_backups.sh` (Mac only; nothing on the VPS changes).
- **Symptom:** the VPS's `offsite` alarm fired with the stamp 84 h old. From 12-06 to 12-08,
  five launchd runs in a row stopped at the first SSH check and sent a false "VPS tidak bisa
  dihubungi". That Telegram failed too. The VPS was up the whole time.
- **Cause:** launchd fires a missed run the moment the Mac wakes, before Wi-Fi is back.
  Separately, single timeouts had cost two pulls: 12-05 (rsync of `signal_history.csv`) and
  12-06 (the stamp, after a verified pull).
- **Fix:**
  - wait up to ~5 min for the Mac's own network (`api.telegram.org`). If it never comes,
    log "Mac offline" and skip without an alarm. The VPS's 72 h offsite alarm still catches
    a Mac that stays offline.
  - retry SSH, every rsync and the stamp 3 times.
  - the "VPS down" alarm now fires only when the Mac is online and 3 SSH tries failed.
- **Verified:** `retry` passes on the 2nd try and gives up after 3. A full run by hand ended
  `pull ok`, 472 MB.

---

## 2026-12-03 — H-XP instrument: exit rules on the AI's picks, scored right after H-MA

`scripts/exit_picks_eval.py`, per `2026-12-03-exit-on-picks-prereg.md`, committed before any
pick of the H-MA window exists. Nothing live changes.
- **Mechanics:** H-EX's rules and fills, imported unchanged from `exit_rules_eval.py`. Each
  pick's gain is net(rule) − net(E3); DiD per UTC day is the AI arm's mean gain minus random's.
- **Procedure:** halves by date; each arm's candidate is the best discovery DiD (> 0); Holm on
  confirmation over the arms with a candidate.
- **Conventions fixed now:** a pick whose rule cannot exit inside the fetched bars (E5 holds
  168h) is left out of that rule and counted; the power guard (30 days, 150 picks per half)
  comes first, so an under-powered arm is INCONCLUSIVE, never FAIL.
- **No path before H-MA:** the script refuses to compute anything until `H-MA.json` exists,
  and takes H-MA's window from it. `--smoke` prints counts only.
- **`multiarm_eval.py`** writes its window (`ARMS_FROM` to the last bar) into `H-MA.json`.
- **`scoring_day`:** H-XP runs in H-MA's run, after H-SCD-1. Tests added and updated.

**Run 7 candidates noted** (`2026-12-03-run7-candidates.md`), nothing changed in run 6.

---

## 2026-12-03 — Dashboard: a "Monitor · carry & tren" tab

**What the tab shows:**
- **Carry season (H-CM2):** state ON/OFF, the 7-day funding mean against the 0.03% / 0.01%
  thresholds, the last 7 runs, and the paper days.
- **Trend record (H-TF2):** each coin's hold/cash with its close and channel, coins newly
  switched, and the day count.
- **Plain-language "Cara kerja" boxes,** including the H-CM1 PASS and the H-TF1 result.

**Behaviour:**
- Both databases are read-only. A database that does not exist yet reads "belum ada
  catatan".
- A monitor more than 26h late is raised as an issue in the health badge.
- The backup labels name both databases.

**Tests:** a new test covering the empty state, the ON state, hold/cash and newly switched
coins, and the 26h late issue.

## 2026-12-03 — H-CM1 scored: PASS, the first out-of-sample pass in this project

`docs/superpowers/specs/2026-12-03-carry-monitor-results.md`.
- **The result:** on 10 perps no test here had touched (LTC, BCH, DOT, ATOM, TRX, ETC, FIL,
  XLM, ALGO, VET), 2020 to 2026-11, the carry-season flag (7-day funding ≥ 3× baseline)
  earned **+26.2%/yr on capital in season**, CI [+20.9, +34.1], over 55 weeks.
- **The comparison:** +5.0% always-on and −0.6% out of season.
- **Breadth:** all 10 coins are positive in season. It is robust to the thresholds.
- **Caveats:**
  - The seasons cluster (8 of 11 in 2020–21), and there has been none since 2024-12.
  - Liquidations are frequent and are costed.
  - As a yearly yield it is about +4 to +7%/yr, depending on what idle capital earns.

**Licensed:** the live monitor H-CM2, with paper only. Capital is the owner's decision.

## 2026-12-03 — H-CM instruments: `scripts/carry_monitor_eval.py` and `agents/carry_monitor.py`

**H-CM1** (`scripts/carry_monitor_eval.py`):
- **The flag:** the universe signal (the mean of each coin's 21-settlement mean, with a coin
  dropped 24h after its settlements stop), with 0.03% / 0.01% hysteresis. A decision at T
  applies from the bar closing T + 1h.
- **The carry:** H-FC's, held exactly while ON.
- **The verdict:** in-season weeks (ON for at least half the week) against the 4% hurdle,
  and against always-on C0.

**H-CM2** (`agents/carry_monitor.py`, daily at 00:20 UTC):
- **Signal:** each coin's last 21 settled rates, needing at least 5 coins.
- **State:** the hysteresis is carried across runs.
- **Telegram:** one message per change, and none otherwise.
- **Paper record:** `paper_days` while ON, plus the closing day.
- **No order path.** The database is backed up.

**Data:** the 10 fresh perps (LTC, BCH, DOT, ATOM, TRX, ETC, FIL, XLM, ALGO, VET) are
fetched on the VPS. The Mac's IP got a Binance 418 (temporary ban) during the first
attempt, so that attempt was stopped.

**Tests:** two new tests: the flag, hysteresis, timing, stale coins and verdicts; and the
monitor's alerts, paper days, the coin guard and no order path.

## 2026-12-03 — Prereg: H-CM, a "carry season" monitor

`docs/superpowers/specs/2026-12-03-carry-monitor-prereg.md`.

**The flag:** the universe's mean 7-day funding ≥ 0.03% per 8h (3× baseline) turns the
season ON; < 0.01% turns it OFF. Inside a season the position is H-FC's carry, unchanged.

**H-CM1 (historical):** 10 Binance perps no test here has touched (LTC, BCH, DOT, ATOM, TRX,
ETC, FIL, XLM, ALGO, VET), 2020 to 2026-11.
- **PASS needs:** at least 12 in-season weeks, in-season net ≥ 4%/yr with p ≤ 0.05, and
  in-season above always-on.
- **The 9 scanner coins are design data** (H-FC's per-year table), described only.

**H-CM2 (live):** a daily monitor on the 9 coins with a Telegram alert only when a season
turns ON or OFF, plus a paper carry record while ON. No orders, 52 weeks.

## 2026-12-03 — H-FC scored: both INCONCLUSIVE (carry real but under the 4%/yr hurdle)

`docs/superpowers/specs/2026-12-03-funding-carry-results.md`.
- **C0** (always on): +5.5%/yr in discovery and +2.9%/yr in confirmation, CI [+1.9, +4.1].
- **C1** (switch): +6.2%/yr and +2.0%/yr.
- **Both** are positive in 8–9 of 9 sleeves with a worst drawdown under 1%, but below the
  stablecoin-yield hurdle.
- **By year:** +17.6% in 2021, then about 0–6%; 2025–26 is close to 0.

**Licensed:** no forward carry book. The carry is regime-bound: it pays in euphoric phases.

## 2026-12-03 — H-FC instrument: `scripts/funding_carry_eval.py`

**What it computes:**
- **One sleeve per coin:** long spot + short perp.
  - **Hourly P&L:** spot − perp return. At each settlement the short collects the settled
    rate; a negative rate is paid.
  - **Costs and capital:** 0.30% per round trip, half at each side. Returns are on 1.5×
    notional (L = 2).
  - **Liquidation:** a +45% perp high liquidates the spell with a 1% penalty.
- **The rules:**
  - **C0:** always on; after a liquidation it re-enters the next hour.
  - **C1:** the 9-settlement mean decides at each settlement and applies from the next hour.
- **Portfolio:** 1/N pooled weekly returns on capital, with missing or flat sleeves in cash.
- **Inference:** a 4-week block bootstrap of the annualised mean against the 4%/yr hurdle,
  Holm over C0 and C1, and at least 6 eligible sleeves positive.
- **Reported:** per-sleeve funding, hedge and costs; liquidations; by year; the late months;
  L = 1 and L = 3; costs; C1 thresholds.

**Data:**
- Spot 1h bars (2019-12 to 2026-11) were fetched from the Mac, which reaches Binance again.
- Perp and funding history comes from the VPS (`fetch_futures_history.py`, 2020-01 to
  2026-11).

**Tests:** a new test covering funding collected, the hedge, one round trip, the return on
capital, C1's next-hour entry, a liquidation with C0 re-entering, and the hurdle, Holm and
sleeve verdicts.

## 2026-12-03 — Prereg: H-FC, delta-neutral funding carry on the 9 scanner coins

`docs/superpowers/specs/2026-12-03-funding-carry-prereg.md`, written before any carry return
on these coins. It was prompted by the GitHub survey (Hummingbot's funding-rate arbitrage)
and by BIS WP 1087 ("Crypto carry", above 10%/yr historically).

**The position:** long spot + short Binance USDT-M perp, per coin.
- **P&L:** funding collected plus the hedge's P&L, minus 0.30% per round trip.
- **Capital:** spot plus 50% perp margin (L = 2), with a liquidation approximation at a +45%
  rally.

**The rules:**
- **C0:** always on.
- **C1:** enter when the 3-day mean funding is ≥ 0.01% per 8h, exit when it is < 0.

**How it is judged:**
- **Discovery:** 2020–2023. **Confirmation:** 2024 to 2026-08-29.
- **PASS needs:** confirmation net ≥ 4%/yr on capital (the stablecoin-yield hurdle), Holm
  over C0 and C1, and at least 6 of 9 sleeves positive.
- **PASS licenses** a forward paper carry book.

## 2026-12-03 — H-TF2: `agents/trend_forward.py`, the forward Donchian record

**What it does:**
- **Schedule:** daily from cron at 00:10 UTC.
- **Input:** each of the 9 scanner coins' daily bars, with the forming bar dropped.
- **Output:** Nakhoda's `donchian_state` for the last closed day, with close, channel and
  previous state, into `data/trend_forward.db` (`trend_days`, one row per day and coin).
  `meta.first_day` starts the 26-week window.

**Safety properties:**
- A failed fetch is skipped, never recorded as cash.
- A rerun writes nothing new.
- There is no order path, no book and no AI.

**Supporting changes:**
- `deploy/backup_db.sh` backs up `trend_forward.db`.
- `PAPER_RUN.md` and `CLAUDE.md` carry the crontab line.

**Dry run on live data (2026-12-03):** 9 of 9 coins read, and all are in cash for the
2026-12-01 bar.

**Tests:** a new test covering closed bars only, once per day, a skipped failure, and no
order path.

## 2026-12-03 — H-TF1 scored: FAIL on breadth (2 of 3 criteria met)

`docs/superpowers/specs/2026-12-03-trend-donchian-results.md`. Donchian 20/10 on XRP, ADA,
LINK and AVAX (unseen by Nakhoda), 2020-10 to 2026-11:
- **Pooled matched-risk edge:** +4.6%/yr (needs ≥ +3; met).
- **Edge over matched random entry:** +8.0%/yr (needs > 0; met).
- **Breadth:** 2 of 4 (needs 3; **not met**). XRP and LINK lost to holding through their
  rallies.
- **Not cost-fragile:** +4.2%/yr at 0.20%.
- **After Nakhoda's data ended** (Sep–Nov 2026), the rule lost less than hold on all 5
  overlapping coins.

**Licensed:** no change. H-TF2, the forward record, still runs.

## 2026-12-03 — H-TF1 instrument: `scripts/trend_eval.py`

**What it vendors:** Nakhoda's Donchian 20/10 and its out-of-domain criteria, unchanged:
- `donchian_state`, `donchian`, `run_allocation`, `portfolio_curve`, `max_drawdown`,
  `annualised_edge`;
- `_pool`, `matched`, `breadth`, `random_weights`, `_random_baseline`.

**Checked against Nakhoda's own code** (its venv, on XRP's real bars): signal, alloc,
switches, constants, random masks, edge, pooling and drawdown are all identical.

**Smoke run (counts only):**
- XRP: 3,133 bars, 76 switches.
- ADA: 3,150 bars, 82 switches.
- LINK: 2,876 bars, 90 switches.
- AVAX: 2,261 bars, 54 switches.
- Time in market: 0.34–0.42.

**Tests:** a new test covering entry and exit from earlier bars only, the one-bar delay,
the cost per switch, random masks matching switches and time in market, matched()
converging to a 35% drawdown, and the verdict logic.

## 2026-12-03 — Prereg: H-TF, Nakhoda's Donchian 20/10 on crypto it never saw

`docs/superpowers/specs/2026-12-03-trend-donchian-prereg.md`. It is the one rule in either
project that passed out of sample in crypto.
- **H-TF1 (historical, now):** XRP, ADA, LINK and AVAX, which are not in Nakhoda's
  universe, over their full Binance history to 2026-11-30.
  - **Criteria: Nakhoda's three,** with its own procedures vendored: pooled matched-risk
    edge ≥ +3%/yr, breadth ≥ 3 of 4, and an edge over 200 matched random masks > 0.
- **H-TF2 (forward):** all 9 scanner coins, a daily job into `data/trend_forward.db`, over
  26 weeks.
- **Vol-scaled sizing** is described only; it is not part of the rule that passed.

## 2026-12-03 — H-XS2 scored: FAIL (2026 momentum −1.29 pp/week)

`docs/superpowers/specs/2026-12-03-xs-replication-results.md`.
- **Result:** the unchanged 3-week momentum rule over 47 Mondays of 2026 made −1.29 pp/week
  net (CI [−2.14, −0.01]).
- **Every weekday and lookback variant is negative,** and both legs lose.
- **Reading:** momentum among these large coins is regime-dependent. The historical case is
  closed. H-XSL (the forward arm) is still licensed, but it is not built; that is the owner's
  call.

## 2026-12-03 — H-XS2 instrument: `xs_momentum_eval.py --replication`

**What it adds:** H-XS-M's `run`, `boot` and `daily_closes`, unchanged, on its own bar cache
(2025-11-01 to 2026-12-01). It scores the Monday rebalances from 2026-01-05 to 2026-11-23,
as a single test at α 0.05.

**Smoke run (counts only):** 47 rebalances, no missing closes.

**Tests:** the H-XS test now also covers the window bounds, a PASS on persistent ranks and a
FAIL on ranks that flip every week.

## 2026-12-03 — Prereg: H-XS2 (2026 replication) and H-XSL (forward live arm) of 3-week momentum

`docs/superpowers/specs/2026-12-03-xs-replication-prereg.md`. H-XS-M is replicated
unchanged on data H-XS never ranked.
- **H-XS2:** Monday rebalances from 2026-01-05 to holds ending 2026-11-30, about 47 weeks.
  A single test at α 0.05. The power statement: it passes about a quarter of the time even
  if the effect is real.
- **H-XSL:** a forward job each Monday, recording to `data/xs_forward.db`, over 26 weeks.
  No book and no AI.

## 2026-12-03 — H-XS scored: momentum INCONCLUSIVE (p 0.042 vs 0.025), reversal FAIL

`docs/superpowers/specs/2026-12-03-cross-sectional-results.md`.
- **H-XS-M** (3-week momentum, weekly, long top 2 and short bottom 2): net +1.33 pp/week in
  2022–23 and +1.17 pp/week in 2024–25.
  - Confirmation p is 0.042, and Holm needs 0.025, so **INCONCLUSIVE**.
  - **Robust across** all 7 rebalance weekdays, 1 to 3 legs, and 1 to 3 week lookbacks.
  - **Weak points:** the 4-week lookback flips sign in confirmation; the worst 4-week
    stretch is −28 to −35 pp; the coin list carries survivorship.
- **H-XS-R** (1-day reversal): **FAIL** in both windows (−0.47 / −0.54 pp/day). Over one day
  the coins continue rather than revert.

**Licensed:** no live use. Replication on unseen data (2026, or a forward arm) needs its
own prereg.

## 2026-12-03 — H-XS instrument: `scripts/xs_momentum_eval.py`

**What it computes:**
- **Prices:** daily closes (the 23:00 UTC bar's close) from the H-EXR cache.
- **Ranking:** momentum is long the strongest; reversal is long the weakest.
- **Costs:** 0.10 pp per leg opened or replaced; a kept leg costs nothing.
- **Inference:** moving-block bootstrap, with Holm, verdicts as the prereg sets them.
- **Random baseline:** 200 draws.
- **Reported:** other lookbacks, 1 or 3 legs, rebalancing on other weekdays, the worst 4-week
  stretch, and 2026.

**Smoke run (counts only):** no missing closes. Momentum has 104 rebalances in discovery
and 105 in confirmation; reversal has 730 and 731.

**Tests:** a new test covering the daily-close timing, rank direction, turnover cost,
skipped rebalances, a random baseline near 0, and the verdicts with Holm.

## 2026-12-03 — Prereg: H-XS, cross-sectional momentum and reversal on the 9 scanner coins

`docs/superpowers/specs/2026-12-03-cross-sectional-prereg.md`, written before any
cross-sectional figure on these coins. It tests a new family of direction signals,
market-neutral, with each direction fixed from the literature:
- **H-XS-M:** 3-week momentum, weekly. Long the top 2, short the bottom 2.
- **H-XS-R:** 1-day reversal, daily. Long the bottom 2, short the top 2.

**How it is judged:**
- Costs are charged on turnover.
- **Discovery:** 2022–2023. **Confirmation:** 2024–2025.
- Inference is a block bootstrap, with Holm over the two hypotheses.
- **PASS licenses** a live-test prereg, for example as a rule-based scanner arm.

## 2026-12-03 — H-EXR scored: FAIL

`docs/superpowers/specs/2026-12-03-regime-exits-results.md`.
- **Discovery (2024–2025):** only RANGE selected a rule, E5 trailing (13/18 cells,
  +0.23 pp). TREND, VOL_HIGH and VOL_LOW qualified none.
- **Confirmation (2022–2023):** RANGE → E5 had a pooled mean of +0.05 pp, a lower bound of
  −0.40 and 9 of 18 cells positive, so **FAIL**.
- **Readings:**
  - Trailing loses in trends (TREND E5 −0.31).
  - Reversion rules lose in ranges (M1/M2 −0.26).
  - The 2024–25 RANGE gain was mostly SHORTs, that period's direction.

**Licensed:** no change. TP/SL stay volatility-scaled (E2).

## 2026-12-03 — H-EXR instrument: `scripts/regime_exits_eval.py`

**What it reuses:** H-EX's entries, unit, simulation and costs (`exit_rules_eval`).

**What it adds:**
- **Regime labels:**
  - **Trend:** Wilder ADX(14) on complete 4h bars, read at the last 4h close known at the
    entry.
  - **Volatility:** ATR(14) of the 1h bars over the median of the previous 720 hours.
- **Rules:** the M1 and M2 reversion rules.
- **Periods:** discovery 2024–2025, confirmation 2022–2023.
- **Selection and verdicts:** per regime, per the prereg, with Bonferroni across the
  confirmed pairs.

**Data handling:** bars from 2021-10 are cached under `data/local_tests/hexr/`, with a new
connection per request. `--count-only` is the smoke run (label counts, no P&L).

**Tests:** a new test covering that ADX separates a trend from noise, that no label reads a
later bar, the 30-day volatility warm-up, the mirror pair netting twice the cost, and every
discovery and confirmation branch.

## 2026-12-03 — Prereg: H-EXR, exit rules chosen by market regime

`docs/superpowers/specs/2026-12-03-regime-exits-prereg.md`, written before any regime-split
figure.

**The question:** within one regime, does an exit rule make random entries (both
directions, H-EX's mechanics) profitable?
- **Regimes:** 4h ADX(14) gives TREND (≥ 25) and RANGE (< 20). ATR against its 30-day median
  gives VOL_HIGH (> 1.25) and VOL_LOW (< 0.80).
- **Rules:** H-EX's six, plus two reversion rules: M1 (stop 1.5 A, target 0.75 A) and M2
  (2 A / 1 A).

**How it is judged:**
- **Discovery:** 2024–2025. A rule qualifies with ⅔ of eligible cells positive.
- **Confirmation:** 2022–2023, data no exit test has seen. It needs a pooled mean > 0, a
  Bonferroni block-bootstrap lower bound > 0, and ⅔ of cells positive.
- **2026 is excluded,** because H-EX printed it.

**PASS licenses** a regime-switching exit prereg. No profit claim.

## 2026-12-03 — Prereg: H-XP, exit rules on the AI's picks

`docs/superpowers/specs/2026-12-03-exit-on-picks-prereg.md`, written before the H-MA
window's first pick.

**The question:** does any of H-EX's exit rules (E0–E5) improve the AI's picks over the 24h
hold, beyond what it does to the random arm's picks? This is a difference-in-differences
per day, which removes the market-direction "gains" H-EX found.
- **Halves:** the candidate rule is chosen in the first half and confirmed in the second,
  with Holm over the two AI arms.
- **When:** scored right after H-MA.
- **PASS licenses:** that rule for the arm's book and an exit-overlay candidate. No profit
  claim on its own.
- **Instrument:** `scripts/exit_picks_eval.py`, still to be built before the scoring date.

## 2026-12-03 — Scanner books: rule E2 levels; H-MA window restarts 2026-12-04 (addendum f)

**Why: the owner, after seeing every scanner position close at the 24h cap.** Since
2026-12-01, none of 54 positions reached its target (14–15% away) or its stop (7–7.6%).
Outcome counts were read; returns were not.

**What changed:**
- **`agents/scanner.py`:** `BOOK_STOP_ATR` and `BOOK_TARGET_ATR` go from 1.5 / 3.0 to
  1.0 / 1.0. That is H-EX rule E2, chosen from research data:
  - **Reachable:** in 39,366 historical trades on these coins, it ends at its target in 16%,
    at its stop in 16% and at 24h in 68%. The old rule reached its target in 0.9%.
  - **No cost:** it costs the same as any rule on random entries. No exit rule made money
    there, and Kaminski & Lo (2014) show a stop cannot add expected return without momentum.
  - **No profit claim.**
- **The window restarts:** `ARMS_FROM` and `WINDOW_FROM` move to 2026-12-04 00:00 UTC. The
  model sees `stop_pct` and `target_pct`, so the input changed. The H-MA statistics (24h
  close-to-close) are unchanged.
  - The bound is 2027-06-02.
  - Cycles of 2026-12-01 to 12-03 are never scored.
  - Cycles before 2026-12-04 go to the trial twins.
- **Docs:** prereg addendum f, the dashboard rule note, `PAPER_RUN.md`, `CLAUDE.md` and the
  Q&A knowledge.
- **Tests:** the three book-mechanics tests run with the levels their fixtures were built
  for (`_with_book_levels`). A new `test_scanner_book_levels_are_rule_e2` pins E2 and the
  window. The date assertions moved.

**Deploy:** pull, then restart `spotsignal-dash`. The cron reads the scanner each hour, so
the new levels apply from the next cycle.

## 2026-12-03 — H-LV instrument: `scripts/hlv_eval.py`, scheduled on scoring day

**What it does:** scores the H-LV prereg on futures `cycle_log`.
- **Window:** cycles from 2026-11-17 whose 24h return completes by 2027-02-15.
- **Features:**
  - **F1:** the % change of `stablecoin_b` over 168h, using the latest cycle at or before
    t − 168h.
  - **F2:** `oi_change`, as logged.
  - **F3:** the change in `btc_dom` over 24h.
  - A 0 is a failed fetch and becomes NaN.
- **Statistics:** Spearman IC with a 168h moving-block bootstrap (2,000 resamples, seed
  2026). Holm runs over H-LV1 and H-LV2. H-LV3 is a screen ("LEAD (+/−)" or "no lead"). The
  power guard is 500 cycles.
- **Reported, never criteria:** levels, 4h and 12h horizons, the two halves, spot cycles
  and health.
- **Guards:** it refuses to score before 2027-02-15 00:00 UTC. `--smoke` prints counts only.
  It opens the database read-only.

**Scheduling:**
- `agents/scoring_day.py` runs it on its date.
- The dashboard's progress board shows it (`FIXED_TESTS`).

**Smoke on the VPS (2026-12-03, counts only):** 380 futures cycles from 2026-11-17; 356 with
F1 and a 24h return, 356 with F2 and 355 with F3.

**Tests:** a new test covering the window bounds, the lookback, the placeholders, each
feature's arithmetic, a planted effect found, every verdict branch including Holm and the
power guard, the date guard and the smoke run. The scoring-day and dashboard-date tests now
include H-LV.

**Deploy:** pull, then restart `spotsignal-dash`. The trading path is not touched.

## 2026-12-03 — Prereg: H-LV, the untested live-only fields

`docs/superpowers/specs/2026-12-03-live-fields-prereg.md`, written before any IC on its
window.

- **What it tests:** BTC futures `cycle_log`, from 2026-11-17 to returns complete by
  2027-02-15 (about 90 days, scored after that date).
  - **H-LV1:** the 7-day change in stablecoin supply, IC > 0.
  - **H-LV2:** BTC open-interest change, IC > 0.
  - **H-LV3:** a screen of the 24h change in BTC dominance.
- **Why these three:** every other live field already has a test (H-L, H-D/H-DR, H-F4,
  H-MK, H-FG). These three have only run-3 descriptive leads, so cycles up to 2026-11-16
  are design data.
- **Levels are reported only:** the run-3 `stablecoin_b` lead (+0.28) was on a trending
  level, most likely an artifact.
- **`news_sentiment` is excluded:** 370 of 380 cycles were BEARISH, so it is near-constant.
- **Statistics:** 168h block bootstrap, Holm over H-LV1 and H-LV2. The power statement:
  about 13 independent blocks.
- **Instrument:** `scripts/hlv_eval.py`, still to be written before 2027-02-15 and added to
  scoring day.

## 2026-12-03 — H-SS scored: both INCONCLUSIVE

`docs/superpowers/specs/2026-12-03-sell-side-gates-results.md`. On the eight scanner
altcoins, futures 1h from 2019 to 2026-10, SELL signals only:
- **H-SS-V** (`short_term` veto): pooled D_SELL −0.09 pp, p 0.27, negative in 4 of 8 coins.
  The BTC pattern does not carry over.
- **H-SS-G** (Phase 3 stack): pooled D_SELL −0.17 pp, p 0.10, negative in all 8 coins. The
  direction replicates, but Holm needs p ≤ 0.025.

**Licensed:** no change; both gates stay on both sides.

## 2026-11-30 — H-SS instrument: `scripts/sell_side_gates.py`

**What it does:** per the H-SS prereg, it replays the BTC bot's futures engine on the eight
scanner altcoins from 2019 to 2026-10. It keeps SELL signals only and pools the coins.
- **Statistic:** D_SELL (passed − blocked) per coin and pooled. The pooled bootstrap
  resamples 7-day blocks of UTC days jointly across coins. p is the share of D* ≥ 0.
- **Eligibility:** a coin needs at least 100 passed and 100 blocked SELLs, and a test needs
  at least 5 eligible coins.
- **Verdicts:** CONFIRMED needs Holm and D_SELL < 0 in at least ⅔ of the eligible coins.
  REFUTED is a pooled D_SELL ≥ 0.
- **Late listings:** a coin listed after 2019 starts 200 days after its first daily bar,
  once the 1d EMA200 is warm.
- **Data handling:** per-coin raw data and rows are cached, with 5 retries per fetch.
  `--count-only` is the smoke run.

**Supporting changes:**
- `gates_candle_ic.load` gains `symbol`. BTC stays the default, and H-ST/H-G3 re-score
  identically from the cache.
- **Tests:** a new test covering the SELL-only splits, the p direction, pooling over
  eligible coins only, every verdict branch, the warm-up start, the symbol pass-through and
  the reported block.

## 2026-11-30 — Prereg: H-SS, do the gates throw away the better shorts?

`docs/superpowers/specs/2026-11-30-sell-side-gates-prereg.md`, written before any figure on
its data. It tests the lead from H-ST/H-G3: in both BTC windows, the `short_term` veto and the
futures Phase 3 stack dropped the better SELLs.

- **Data:** the scanner's eight altcoins, futures 1h, 2019 to 2026-10. BTC is excluded
  because the lead was read from it.
- **Statistic:** D_SELL (passed − blocked) pooled over the coins, with a day-block bootstrap
  over all coins together, Holm over the two gates, and D_SELL < 0 in at least ⅔ of the
  coins.
- **CONFIRMED licenses** a run-7 prereg applying that gate to BUYs only, as a data-yield
  change with no profit claim.

## 2026-11-30 — H-ST and H-G3 scored: all three INCONCLUSIVE

`docs/superpowers/specs/2026-11-30-gates-per-candle-results.md`. Per candle, with every
group well above the 100-candle power guard (smallest 380):
- **H-ST futures** (`short_term` veto): D +0.18 pp in discovery, −0.01 in confirmation.
- **H-ST spot:** −0.25, then +0.23.
- **H-G3** (futures Phase 3 stack): +0.05, then +0.01; confirmation p 0.47.

**Licensed:** no change; both gates stay. Any selection they do is well under 0.2 pp per 24h.

**Lead, not a finding (reported, not pre-registered):** in both windows the gates keep the
better BUYs and drop the better SELLs (D on SELLs −0.11 to −0.44). Worth its own prereg.

## 2026-11-30 — H-MA v4 window opens 2026-12-01 00:00 UTC (addendum e)

**The owner chose 1 Dec and asked to merge at 18 of 24 v4 trial cycles.** Health so far, on
v4 cycles only, with no return looked at:
- **claude_low:** 18 cycles, 0 errors, latency median 6.6 s and max 8.4 s, $0.40.
- **gemini_low:** 18 cycles, 0 errors, 6.2 s and 6.8 s, $0.065.
- **random:** 18 cycles, 0 errors.

**What changed:**
- `agents/scanner.py`: `ARMS_FROM = WINDOW_FROM = "2026-12-01T00:00:00+00:00"`. Bars before
  that still go to the trial twins, so an early deploy changes nothing before the window.
- **Prereg addendum e:** the decision, and the rule if the 24-cycle gate (read 21:12 UTC)
  fails: that arm is dropped in an addendum.
- **Tests:** the v4 trial assertion and the scoring-day facts now expect 2026-12-01 and its
  180-day bound, 2027-05-30.
- `PAPER_RUN.md`, `CLAUDE.md` and the Q&A knowledge are updated.

**24-cycle gate (2026-11-30 22:35 UTC):** every arm passed, with 25 v4 cycles and 0 errors.
Claude low ran at 6.7 / 9.4 s and Gemini low at 5.9 / 6.8 s. None is dropped.

**Deploy:** pull, then restart `spotsignal-dash` (it reads `ARMS_FROM` at import). The
scanner needs no restart; the cron reads the file each hour.

## 2026-11-29 — Prereg: H-ST and H-G3, the BTC bot's gates measured per candle

`docs/superpowers/specs/2026-11-29-gates-per-candle-prereg.md`, written before any figure.

**What it tests:**
- **H-ST:** the engine's `short_term` (5-SMA slope) veto, the only gate never tested, in
  futures 1h and spot 4h.
- **H-G3:** the futures Phase 3 stack (`fakeout_first`, `regime_counter`,
  `trend_confluence`, `psy_sl_first`), as one unit.

**How:** every candle on which the engine produced a signal is a unit, not every trade.
That avoids the power-guard dead end of every earlier gate test.
- **Windows:** discovery 2019–2022, confirmation 2023 to 2026-10.
- **Statistic:** the passed − blocked difference in 24h directional return.
- **Inference:** a 7-day block bootstrap, with Holm across the three tests.

**Scope:** it changes nothing in run 6. The instrument is still to be built:
`scripts/gates_candle_ic.py`.

## 2026-11-29 — Scanner prompt v4: a forced ranking, top 2 traded (H-MA addendum d)

**Why: data yield.** In the v3 trial, Claude low picked about 3 coins a day, so H-MA would
very likely have ended INCONCLUSIVE for lack of picks. This was read from pick counts only.

**What changed:**
- **Prompt v4** (`agents/scanner.py`):
  - The model ranks every coin every hour, best first, each with a side, a confidence and a
    reason. There is no NONE.
  - `parse_ranking` rejects a ranking that misses a coin, repeats one, names an unknown one,
    or has a bad side or confidence.
  - The `TOP_K = 2` coins ranked first are the picks. The rest are stored as NONE with
    their `rank` and `lean`, in new `scan_picks` columns added by `connect`.
  - Expected yield: about 48 picks a day per arm.
- **`ARMS_FROM` is None again.** v4 runs its own 24-cycle trial in the trial twins, under
  the same health gates. The window opens at the first midnight a deploy can reach after a
  pass.
- **Unchanged:** the random arm still deals Claude low's picks, so it now deals 2 per
  cycle. The books, rules and statistics are as they were.
- **Tests:** a `_v4_reply` helper, fixtures moved to v4, and parser tests.
- **Smoke test:** one live call per arm, on the VPS, outside every database.
  - Gemini first sorted bullish-to-bearish, so the prompt now says to rank by the
    position's expected profit on its own side, not by direction.
  - Re-run: both arms returned complete, mixed-side rankings.
  - Cost per call: Claude low $0.021, Gemini low $0.004.
- **Review pass:**
  - The dashboard's "Cara kerja", "Pilihan jam ini" and trial-progress texts now describe v4
    and the two arms.
  - The Q&A knowledge no longer promises a 1 Dec start.
  - The `WINDOW_FROM` comment is corrected.
  - The addendum notes repeat picks and H-SCD.

**Expected effect:**
- **Cost:** a little more output per call, because every coin now gets a reason.
- **Telegram:** the digest, sent when a position opens or closes, is likely to come almost
  every hour once the window opens.

## 2026-11-29 — H-MA: both high-effort arms stopped before the window (owner, addendum c)

**The owner's call,** made before ARMS_FROM and from the trial's cost and latency only. No
return was looked at. Claude high was the dearest arm at $0.44 a day; Gemini high was the
slowest, with a median of 23.6 s, at $0.31 a day.

**What changed:**
- `agents/scanner.py`: `ARMS` now holds claude_low and gemini_low. The two others move to
  `STOPPED_ARMS`, kept for reference.
- `scripts/multiarm_eval.py`: `THINKING_PAIRS = ()` and `CONSENSUS = None`, so H-MA-T and
  H-MA-C are not run. Selection and profit are now 2 tests per family under Holm.
- `agents/dashboard.py`: the board shows three accounts (Claude low, Gemini low, random).
- `agents/scoring_day.py`: the H-MA label.
- **Alarm, ops report, scoring-day counts:** they follow `ARMS` and `active_db_names`
  without any change. The trial databases stay in the backups.
- **Tests:** updated. The four-arm `main()` test now pins `ARMS_FROM = None`, so it no
  longer depends on today's date.

**Effect:** AI cost falls from about $1.10 to about $0.35 a day.

**Follow-up:** the dashboard's scanner "Cara kerja" box now describes two AI arms, the stop and the window date. The scanner group header reads "2 AI".

## 2026-11-29 — H-MA trial passed; the scored window opens 2026-12-01 00:00 UTC

**Trial result.** After 24 trial cycles, every arm passed the health gates (prereg addendum
2026-11-29b):
- 0 errors in every arm;
- the slowest arm, Gemini high, has a median latency of 23.6 s and a max of 47.7 s;
- the whole trial cost about $1.10.

No return was looked at.

**What changed:**
- `agents/scanner.py`: `ARMS_FROM = WINDOW_FROM = "2026-12-01T00:00:00+00:00"`. From that
  bar, every arm writes to its scored database, and the books restart at $1,000.
- The date is the following midnight, not the next one. The next one was under four hours
  away, before the owner could merge.
- The H-MA 180-day bound is 2027-05-30.
- Tests dated for the trial now pin `ARMS_FROM = None` themselves, through
  `_at_scanner_window` or a save/restore.

## 2026-11-29 — H-MA scored on counts, not on day 90 (prereg addendum, written in the trial)

The trial's pick rates showed a design flaw: H-MA was scored at ARMS_FROM + 90 days and also
required ≥ 90 days *with picks* per arm. Claude low and Gemini high pick in about 14% of
cycles, so one empty day would have made an arm INCONCLUSIVE. Found from pick counts only; no
return was looked at.

**The fix** (addendum in `2026-11-28-multiarm-scanner-prereg.md`): H-MA is scored once, when
every AI arm has ≥ 90 days with picks and ≥ 300 picks, or at ARMS_FROM + 180 days, whichever
comes first. Statistics, Holm and eligibility are unchanged.

**Where:** `scoring_day` (`arms_counts`, `arms_counts_met`, `ARMS_*`) and the dashboard board
(the latest bound).

**Tests:** 373/374 pass. The one failure is the pre-existing `resting orders` test.

---

## 2026-11-28 — run 6 started (21:51:54 UTC, `12d6338`); H-VG and H-VR/H-BS windows restart there

**What was done:** run 5 was archived (manifest, plus a FINAL DB backup with integrity ok),
the new manifest was written, and the bot was respawned (pid 530254). #24 is carried.

**Windows:** the scorer constants move to the run-6 start, per the amendments of this date:
- `veto_gate_eval.FROM` → 2026-11-28 21:51:54, scored 2027-02-26;
- `run4b_eval.FROM` → the same, scored 2027-01-27;
- the dashboard's `FIXED_TESTS` follow, and the guard test passes.

**Tests:** the window tests moved. 373/374 pass; the one failure is the pre-existing
`resting orders` test.

---

## 2026-11-28 — run 6 engine (built): S&P off on its own checkpoint, greed SELL bonus off, run-scoped breaker, 3 live variants

Owner: "oke mulai sekarang, run 6 baru". Pre-registered in
`docs/superpowers/specs/2026-11-28-run6-engine-prereg.md` and its addendum b. Ships at the
next bot restart, which starts run 6 with a new manifest.

**Engine:**
- **A1:** S&P moves out of `market_structure` into `_mark('sp500')`, and goes into
  `DISABLED_CONDITIONS`, where it keeps a live record. CONDITION_MAX becomes
  `market_structure` (2.50, 3.75) and `sp500` (0.50, 1.00).
- **Ceilings and base thresholds:** futures 23.25 / 4.56, spot 21.25 / 4.06.
- **A2:** `integrate_news_with_signal` no longer adds +1.5 to a SELL at F&G ≥ 80 (H-FG2). The
  fear leg stays.
- **A4:** the circuit breaker reads `get_drawdown(mode, since=started_at)`. Earlier runs'
  losses sat at 7.7% of the 15% futures limit, and no longer count.

**Variants:** `signals/variants.py` gains `run5_sp500`, `sp500_flip` and `no_dxy_gold`
(`rewrite_variant`, and a per-variant `enable` override of the disabled set).

**Scoring:**
- `scripts/run6_eval.py` runs H-R6-N/S/DG with Holm.
- The scoring-day entry H-R6 is due 60 days after a run-6 manifest.
- `live_ic.BOOKS` adds the three variants.

**Windows:** H-VG and H-VR/H-BS restart at run 6's start (amendments). Their constants are set
right after the restart.

**Tests:**
- 5 new: A1, A2, B, the H-R6 scorer, and run-scoped drawdown.
- Four run-5 era tests moved to run 6.
- 373/374 pass. The one failure is the pre-existing `resting orders` test.

---

## 2026-11-28 — dashboard + alarm fixes for the multi-arm trial

Found on the live page after the deploy at `bb88c4e`, which showed "5 masalah".

**Fixes:**
- **False backup alarm.** The five new trial databases were flagged "backup tidak ada" one
  hour after they were created, by the dashboard and by the hourly Telegram alarm. A scanner
  database whose first cycle is younger than one backup cycle (`MAX_FILE_AGE_H`) is no longer
  checked until it has met a 03:00 backup.
- **The trial was invisible.** The dashboard read the empty scored databases. It now reads
  the databases the cron writes now (`arm_db`): the trial twins before `ARMS_FROM`, the scored
  ones from it. The trial is labelled "uji coba, tidak dinilai".
- **Stale labels:**
  - three AI accounts said "Claude + skor engine bot BTC", and each now shows its own method;
  - "Tiga akun" is now four AIs plus random;
  - "Claude memilih dari 9 koin" is now "4 AI memilih dari 9 koin";
  - "Biaya Claude API" is now "Biaya AI (Claude + Gemini)";
  - "Cara kerja Scanner Claude" is now "Scanner AI".
- The technical detail lists calls, failures and cost for every AI arm, not only Claude low.

**Tests:**
- `test_dashboard_shows_the_trial_databases_while_arms_from_is_unset` (new);
- the alarm test now covers a young database;
- the four-arm test no longer reads the workstation's `.env`;
- 369/370 pass. The one failure is the pre-existing `resting orders` test.

**Deploy:** `git pull` and restart `spotsignal-dash`. The bot is untouched.

---

## 2026-11-28 — prereg: run-6 engine changes (H-R6)

`docs/superpowers/specs/2026-11-28-run6-engine-prereg.md`, written before any run-6 cycle.

**Part A (design decisions, base engine):**
- **A1:** S&P moves to its own `sp500` checkpoint and is disabled (H-MK WRONG-WAY).
  Ceilings become 23.25 / 21.25.
- **A2:** the F&G ≥ 80 SELL +1.5 bonus is removed (H-FG2: greed comes before better returns).
- **A3:** DXY and gold are unchanged.

**Part B (live variants on run 6, Holm over 3 tests):**
- `run5_sp500` (H-R6-N);
- `sp500_flip` (H-R6-S);
- `no_dxy_gold` (H-R6-DG).

Scored on 60 days of run-6 futures cycles, like H-VR.

**Earliest clean start:** 2027-02-18 18:00 UTC, after H-VG. Nothing is built or deployed
yet. The instrument is listed in the prereg, to be built test-first before run 6.

---

## 2026-11-28 — results: H-F4, basis and funding after August INCONCLUSIVE (pooled IC ≈ 0; BTC flips sign)

This replicates H-F's z168 IC on fresh data: 2026-08-30 to 11-26, six perps. The prereg and
instrument were committed (`d9fadc7`) before the fetch. The fetch ran on the VPS in `/tmp`,
read-only, and was cleaned up.

**Results:**
- basis: pooled IC −0.002, CI [−0.071, +0.028];
- funding: pooled IC −0.012, CI [−0.107, +0.027];
- BTC alone is +0.08 / +0.11, the opposite of H-F.

**Conclusion:** no current evidence either way, so no change. H-F's earlier case for
neutralising the engine's bullish basis reading stands. Results are in
`docs/superpowers/specs/2026-11-28-hf4-replication-results.md`.

---

## 2026-11-28 — results: H-MK, the S&P 500 condition is WRONG-WAY; DXY, gold and VIX INCONCLUSIVE

The first test of the engine's cross-asset inputs. `backtest.py` scores them NEUTRAL, and the
entry results had called them unhistoried, but Yahoo has daily history. Pre-registered in
`docs/superpowers/specs/2026-11-28-macro-cross-asset-prereg.md`; results are in
`2026-11-28-macro-cross-asset-results.md`.

**Method:** the daily change on day D against BTC from D+1's open, 24h. Discovery 2018–22,
confirmation 2023–26, Holm over the 4 features.

**S&P 500 is WRONG-WAY:**
- IC −0.035 in discovery, −0.062 in confirmation, CI [−0.115, −0.015];
- negative in 8 of 10 years;
- in confirmation, BTC runs **+0.36 pp** above the mean after S&P-down days.

The engine adds to SELL on those days, which is backwards.

**The others:**
- VIX is positive but fails Holm. It is the same effect seen from the other side.
- DXY flips sign between the periods.
- Gold is about 0.

**Licensed:** pre-register flipping or neutralising condition 10 for the next run, and treat
DXY and gold as candidates to neutralise (an owner decision). Nothing changes during the run.

---

## 2026-11-28 — results: H-EX FAIL (no exit rule makes random entries profitable; books keep E0)

Run under `docs/superpowers/specs/2026-11-28-exit-rules-prereg.md`, where the prereg
(`f8eb406`) and the instrument (`3dc43d8`) were committed before the run. Results are in
`2026-11-28-exit-rules-results.md`.

**Setup:**
- 9 coins on 1h bars, entries at 00/08/16 UTC in both directions, 6 exit rules, about 39k
  trades per rule.
- Discovery: 2024–2025 cells.

**Discovery result:**
- No rule reached 12 of 18 positive cells. The best were the trailing rules E5 (6/18,
  −0.092 pp) and E4 (2/18, −0.094 pp).
- Their gains came from the market's direction: LONGs gained in 2024–25 and lost in 2026.
- Confirmation did not run, per the prereg.

**Also found:**
- E0, the books' rule, reaches its target in 0.9% of trades.
- Symmetric rules net exactly −cost by construction, because of the direction pair.

**Conclusion:** profit must come from the entry (H-MA), not from the exit. No book change.

---

## 2026-11-28 — scanner: four AI arms (Claude Opus 5.5 / Gemini 3.8 Flash × low / high) + random, H-MA

Owner: "tidak ada anggaran maksimum. prioritasku menghasilkan profit". The owner chose
Opus 5.5 and Gemini 3.8 Flash (Stable). Pre-registered in
`docs/superpowers/specs/2026-11-28-multiarm-scanner-prereg.md` before any call. It
supersedes H-SC, H-SC3 and H-SC4 for v3.

**Arms:**
- `agents/scanner.ARMS`:
  - claude_low (`scanner.db`) and claude_high (`scanner_claude_high.db`);
  - gemini_low (`scanner_gemini.db`) and gemini_high (`scanner_gemini_high.db`).
- Models are constants. The `SCANNER_MODEL` / `GEMINI_SCANNER_MODEL` overrides are removed,
  so a host setting cannot split a test.
- `llm.ask(effort=...)` sets Claude's `output_config.effort` or Gemini's `thinking_level`.

**Trial:**
- `ARMS_FROM` (None = trial) sends every arm, random included, to `<db>_trial.db`.
  `GEMINI_FROM` is gone.
- `active_db_names` makes the alarm and the ops report watch only the databases being
  written. Otherwise the idle `scanner.db` would page as "macet" all trial long.
- Health gates per arm: errors ≤ 5%, latency median ≤ 60 s and max ≤ 300 s. No cost gate.

**Scorer:** `scripts/multiarm_eval.py`, with a one-sided block-bootstrap p and a Holm
correction per family:
- selection (4);
- profit after costs (4);
- thinking, high − low (2);
- consensus of the two high arms (1).

Scored once on scoring day at ARMS_FROM + 90 days. H-SCD follows H-MA.

**Also updated:** the dashboard (five accounts, two new colours, the test board), ops report
labels, alarm, backups and pull for all ten databases, and `scanner_diag`.

**Tests:**
- 2 new: four arms with one prompt and trial routing; Holm and bootstrap p.
- The rest are moved to the new keys.
- 365/366 pass. The one failure is the pre-existing `resting orders` test.

**Deploy:** `git pull`, `pip install -r requirements.txt`, `GEMINI_API_KEY` in `.env`, and a
`spotsignal-dash` restart. The `SCANNER_MODEL` line in the VPS `.env` is now ignored and can
be deleted.

---

## 2026-11-28 — scanner prompt v3: trade rules, open positions, HTF, derivative changes, market, macro

Owner: "kerjakan prompt v3", after an input audit. The v2 input was clean: 188 cycles and
0–0.1% nulls. But the model never saw how its picks are traded or what it already held. On
11-23 it stacked SHORTs that one squeeze stopped together.

**Added to every cycle's input:**
- the books' rules and a profit goal, in `SYSTEM`;
- `stop_pct` and `target_pct`;
- 4h and daily trend fields and `ret_30d_pct` (`htf_features`, closed bars only);
- `funding_avg_24h_pct`, `oi_change_4h_pct`, `ls_change_24h` and `taker_ratio_24h`;
- a MARKET line from the BTC bot's `cycle_log` (`market_context`: ≤2h old, never after the
  decision, a 0 level = null);
- a MACRO line (`macro_context`);
- OPEN POSITIONS (`open_positions`).

Columns now come in a fixed order (`COLUMNS`). `PROMPT_VERSION` is `v3`, so only v3 cycles
are scored. Addenda are in the H-SC and Gemini preregs.

**Dry run on the VPS** (read-only, no model asked): 0 nulls, a table of 2,257 characters,
and a system prompt of 2,577 characters.

**Tests:**
- `test_scanner_v3_market_macro_and_open_positions_reach_the_prompt` (new);
- the snapshot test checks the v3 columns, and the fake fapi honours intervals and serves
  `fundingRate`;
- fixtures moved to v3;
- 364/365 pass. The one failure is the pre-existing `resting orders` test.

---

## 2026-11-28 — scanner: hybrid arm replaced by Gemini (H-SC3, H-SC4), trial first

Owner: "ganti hybrid dengan gemini", to compare Claude with Gemini side by side.
Pre-registered in `docs/superpowers/specs/2026-11-28-gemini-scanner-prereg.md` before any
Gemini call.

**Arms:**
- **Hybrid stopped:** the Claude + engine arm (H-SC2) is never scored, on H-EA's prior.
  `--hybrid` still runs it, and its database stays in the backups.
- **Gemini arm:** `gemini-3.8-flash` with `thinking_level` low, through `google-genai`.
  It gets the same snapshot, table and system prompt as Claude pure, plus its own books.
  Overridable with `GEMINI_SCANNER_MODEL`.

**Trial:**
- While `GEMINI_FROM` is None, cycles go to `scanner_gemini_trial.db` and are never scored.
- Health gates: errors ≤ 5%, latency median ≤ 30 s and max ≤ 120 s, cost ≤ $0.010 per call
  at 2027 prices.
- Without `GEMINI_API_KEY` the arm is skipped, so no error rows.

**Tests:**
- **H-SC3:** Gemini vs the closed-form baseline, under H-SC's statistic and criteria.
- **H-SC4:** consensus (same bar, coin and side). PASS needs CI90 > 0 and a positive
  paired difference against Claude alone. Minimum 60 days and 100 picks.
- Both run on H-SC3's date (`scanner_eval --only hsc3|hsc4`, scoring day).

**`agents/llm.py`:**
- `gemini` provider. Thinking tokens are billed as output.
- `price_of()` follows announced price changes: gemini-3.8-flash goes $0.75/$3.75 →
  $1.50/$7.50 on 2027-01-01.

**Swapped hybrid for Gemini:** alarm, ops report, dashboard (account, board, "Cara kerja"),
scoring day, `scanner_diag`, `backup_db.sh` and `pull_backups.sh`. The trial database is
watched and backed up too.

**Docs:** CLAUDE.md's scanner section now also states WINDOW_FROM 2026-11-29, which PR #84
had missed.

**Test suite:**
- 3 new tests: the adapter; the arm and its trial routing; the consensus scorer.
- Hybrid-era tests updated.
- 363/364 pass. The one failure is the pre-existing `resting orders` test.

**Deploy:**
- `pip install -r requirements.txt` (adds `google-genai==3.6.1`);
- `GEMINI_API_KEY` in the VPS `.env`;
- `spotsignal-dash` restart.

---

## 2026-11-28 — AI cost cut: scanner to Sonnet 5.5 (windows restart 11-29), exit shadow to Haiku 4.5

Owner, after the API usage limit stopped both Claude scanner arms from 14:00 to 16:00 UTC:
"ingin saya hemat lagi". VPS spend was about $0.58 a day:
- scanner pure, about $0.19 a day;
- scanner hybrid, about $0.24 a day;
- exit shadow, about $0.09 a day;
- entry shadow, about $0.05 a day.

**Scanner:**
- Model `claude-opus-5-5` → `claude-sonnet-5-5`, for both arms (`DEFAULT_MODEL`, plus
  `SCANNER_MODEL` in the VPS `.env`).
- A new model is a new test, so `WINDOW_FROM` moves to 2026-11-29 00:00 UTC. That boundary
  covers H-SC, H-SC2 and H-SCD, plus all six books, which start again at $1,000.
- The 8 days of Opus v2 cycles are kept and never scored.
- Addenda were written in all three scanner preregs before any Sonnet figure existed.
- **Earliest scoring:** H-SC2 about 2027-01-28, H-SC about 2027-02-27.

**Exit shadow:**
- Claude's exit opinions use `claude-haiku-4-5` (`agents.exit_shadow.EXIT_MODELS`,
  overridable with `EXIT_SHADOW_MODEL`). No running test scores them; H-X closed
  INCONCLUSIVE in run 3.
- Live only from the next bot restart. The restart changes no signal, gate or exit, so it
  does not end the H-VG window.

**Not changed:** the entry shadow (H-VG scores Opus until 2027-02-15), the flip shadow, and
the Q&A bot (already Sonnet).

**Expected:** about $17 a month → about $9.5.

**Tests:**
- `test_exit_shadow_asks_claude_on_haiku_and_leaves_the_entry_shadow_on_its_model` (new);
- the scanner reset test moved to the new boundary and also checks `DEFAULT_MODEL`.

**Unrelated, found on this run:** `test_resting_orders_fill_at_their_level_between_checks`
fails on `develop` without these changes too. It is not fixed here.

---

## 2026-11-21 — docs: README and CLAUDE.md brought up to date

**README** was months stale: it still listed 19 conditions, the ceilings 22.25 / 18.75 and
the thresholds 5.2 / 4.3.
- **New "Status" section:** paper only; run 5; what has been learned; the tests running; the
  processes.
- **Conditions:** the table now points to `CONDITION_MAX` and `DISABLED_CONDITIONS` as the
  source of truth.
- **Figures:** the current ceilings (24.25 / 21.75) and thresholds (4.76 / 4.16, with their
  adaptive bands).
- **Output files:** the scanner, archive and scoring entries.

**CLAUDE.md:**
- **Known results:** H-SR, H-SR2 and H-EA join the closed list.
- **Run 5 and the deploy flow:** work lands on `develop`, goes to a `deploy/*` branch as a
  PR, and the owner merges.
- **Figures:** the current thresholds and ceilings.
- **Silent degradation:** now covers the Yahoo series, and the new alarm.
- **Shadow record:** `disabled_contributions` and `--include-disabled`.
- **New section, "Other processes on the VPS":**
  - the scanner `WINDOW_FROM` reset;
  - the dashboard tabs and the dates guard;
  - Q&A knowledge read per question;
  - the cron schedule;
  - log redaction of the Telegram token.
- **`alt_engine_eval.py`** in the scripts list.

---

## 2026-11-21 — H-EA FAIL: the BTC bot's rules on the scanner's altcoins

The owner asked for a "BTC bot mode for the scanner coins", so it was tested offline first,
pre-registered (`2026-11-21-alt-engine-prereg.md`). Results are in
`2026-11-21-alt-engine-results.md`.
- **Test:** `scripts/alt_engine_eval.py` runs `backtest.run_backtest` unchanged on 8 altcoins
  × 2024–25. Every trade is paired with its mirror twin: the same entry in the opposite
  direction, levels reflected, the same exits and costs.
- **FAIL:**
  - 9 of 16 cells positive, where 12 were needed;
  - pooled `d` +0.197 pp, CI90 [−0.137, +0.537].
- **Reported only:** the engine nets +0.02 % per trade over 1,166 trades, with a 37 % win
  rate.
- **The first run** died on a Binance timeout at cell 7. The rerun, which checkpoints each
  cell and retries failed fetches, reproduced its six cells exactly.
- **No live "Engine" book** is built. That would be the owner's call, for data only.

---

## 2026-11-21 — dashboard: position tables fit the page

The owner's screenshot showed the 13-column BTC table running off the page, with Leverage cut
to "3x · margin" and Sisa gone.
- **Columns:** BTC now has 10, scanner 9.
  - The book sits under the side, and the age under the time left.
  - Entry is stacked over the price now in one column.
  - The leverage cell shows "3x", with the liquidation price small beneath it.
- **Cells:** Status wraps (150–210 px); every other cell stays on one line, and the number
  columns are right-aligned.
- **Checked:** a headless screenshot at 1,280 px of the live data shows every column.
- **Spot vs futures** (owner: "tambah warna ... agar mudah dibedakan"): the book is a coloured chip under the side, futures purple and spot amber, and each row has a left bar in the same colour. Futures is purple, not the accent blue, so it cannot be read as the "Claude murni" label.
- **Suite:** 360/360.

---

## 2026-11-21 — dashboard: open positions as tables grouped by method

The owner asked for tables in place of cards, "klasifikasinya jelas: bot BTC, scanner".
- **One table per method,** each under its own heading line: Bot BTC, Scanner Claude murni,
  Claude + engine, Acak.
- **The heading line carries the method's rules:**
  - Bot BTC: "leverage per posisi: perkiraan; hasil dicatat tanpa leverage";
  - scanner: "tanpa leverage · satu target, tanpa TP2 · maksimal 24 jam".
- **Columns:**
  - BTC: Koin, Arah, Buku, Dibuka, Status, Untung/rugi, Masuk, Sekarang, SL, TP1, TP2,
    Leverage, Sisa;
  - scanner: Modal and one Target in place of TP1/TP2/Leverage.
- **Cells still say it in words:** "TP1 tercapai, separuh posisi sudah ditutup",
  "+6,25% final / sisa … belum final", "ikut bergerak", "bawaan (tidak dihitung saldo)".
- **Carried scanner positions** fold into one table per book.
- **Test:** `test_dashboard_positions_are_tables_grouped_by_method`. The card tests' facts all
  still hold. Suite 360/360. Rendered on copies of the live databases.

---

## 2026-11-21 — fix: the Telegram bot token never reaches a log

A Telegram outage on 2026-11-20 at 18:07 UTC ("Network is unreachable") wrote the bot token
into `data/scanner.log` four times. The token travels in the URL path
(`/bot<token>/sendMessage`). It leaked twice over:
- our own `Telegram <label> failed: <error>` line printed the exception, URL included;
- urllib3's retry warnings print the full URL.

The Q&A bot already masked it; the scanner and the bot did not. No other log on the VPS, and
no Mac copy, held it: the Mac had pulled before the outage.

- **Fix:** `notifier/common.redact()` and `install_log_redaction()`, a filter on every root
  handler that turns `bot<digits>:<secret>` into `bot***`, whichever logger emits it. It is
  installed by `agents/scanner.main` and `run_bot.py`, and the "failed" line redacts its
  exception too.
- **Test:** `test_logs_never_carry_the_telegram_token` covers the urllib3 line, our own line,
  and a real `_send_telegram_message` failure.
- **Takes effect:** the scanner from its next cron run (no restart). The bot only at its next
  restart, which is held until one is needed. Until then a bot-side Telegram failure could
  still log it.
- **Owner action recommended:** rotate the token in @BotFather and update `.env` on the VPS.

---

## 2026-11-20 — dashboard readability: a tab per method, one card per position

The owner found that the positions and the tabs did not say which method they came from,
and that P&L, SL, TP1, TP2, leverage and status were unclear. The trigger was #20's
"target $54.684,16", shown after TP1 with no word that half the position was already
closed.
- **Design:** `docs/superpowers/specs/2026-11-20-dashboard-readability-design.md`, both
  choices made by the owner in browser mockups.
- **Plan:** `docs/superpowers/plans/2026-11-20-dashboard-readability.md`.

**What changed:**
- **Tabs:** `Ringkasan | Bot BTC · aturan indikator | Scanner Claude · AI pilih koin |
  Sistem`. Each method tab opens with a **"Cara kerja"** box: who decides (rules, not AI;
  or Claude), which coins, leverage or not, how positions close, and what is being tested.
- **One card per open position:**
  - a method label;
  - status in words ("TP1 tercapai, separuh posisi sudah ditutup", "berjalan", "bawaan");
  - P&L in % and $, the closed half kept apart from the open half;
  - entry, price now, SL (with "ikut bergerak" when trailing), TP1 ✓ and TP2;
  - for scanner cards, "satu target, tanpa TP2" and "tanpa leverage";
  - BTC leverage, margin and liquidation;
  - time left.
- **Carried positions:** scanner ones fold into one line per book. BTC's stay in full,
  because #20 is the BTC tab's only position.
- **Ringkasan:** one line per position, by method, linking to its tab.
- **Money format:** Indonesian everywhere ("$1,14").
- **Glossary:** TP1, TP2, trailing stop, leverage, liquidation and "bawaan".
- **Code:** `db_facts` open rows gain `partial_pnl`, `tp1`, `trailing` and `sizing`. The old
  positions table (`_positions`) is gone.

**Tests:** five new dashboard tests. Suite 357/357. Checked on copies of the live
databases: #20 renders TP1 ✓, +6.25% final, TP2 54.684,16, 3x and liquidation $83.287,67,
the scanner's carried positions are folded, and nothing fails to read.

**Deploy:** a `spotsignal-dash` restart only.

---

## 2026-11-20 — H-SR2-1 FAIL: S/R as a scoring bonus is closed

Results: `docs/superpowers/specs/2026-11-20-sr-zone-results.md`.
- **The verdict:** `sr_zone` (HTF fractal zones, ≥ 2 touches, rejection bar) is positive in
  **4 of 10** cells at horizon 6, where ≥ 8 were needed, and in 2–4 of 10 at 3, 12 and 24.
  - No cell is thin: it fires on about 25% of bars.
  - The sign flips between markets and years (BTC 2024 −3.7, XRP 2025 +2.7), so it is not an
    inverted signal either.
- **Per the prereg:**
  - both S/R scoring forms are closed (H-SR, H-SR2);
  - `sr_zone` stays disabled and will be recorded live from the next restart;
  - S/R keeps its TP-cap and gate roles;
  - a new role needs its own prereg.

---

## 2026-11-20 — H-SR2: S/R zones as a trader draws them (pre-registered, disabled, recorded)

This answers the owner's point that S/R matters in technical analysis. H-SR tested one crude
rule; this design follows `docs/superpowers/specs/2026-11-20-sr-zone-prereg.md`, committed
(`e526099`) before any code or figure.
- **`signals/indicators.detect_sr_zones`:**
  - higher-timeframe bars built from closed base bars (futures 1H → 4H, spot 4H → 1D), with
    incomplete buckets dropped;
  - the last 90 HTF bars;
  - 5-bar Williams fractal pivots, highs and lows together (polarity flip);
  - pivots merged within 0.5 × ATR14(HTF); zones need ≥ 2 touches.
- **Condition `sr_zone` (engine 16b):** a rejection bar at a zone scores ±0.75. The bar's
  low (high) must be within ±0.5 × ATR of the zone, close on the far side, and close up
  (down).
  - It is in `DISABLED_CONDITIONS` from this first commit, so no score, ceiling (24.25 /
    21.75) or threshold (4.76 / 4.16) moves.
  - It is recorded in `disabled_contributions` once deployed.
- **`scripts/condition_ic.py --include-disabled`** scores disabled conditions from the
  engine's shadow record.
- **Power guard** (prereg; firing rate only, no returns): BTC 1H fires on 25.3% of 2,499
  bars (BUY 12.6%, SELL 12.7%), well over the 1% floor. Spot 4H fires on 19.1%.
- **Tests:**
  - new: `test_sr_zones_follow_the_h_sr2_prereg`;
  - four ceiling tests now name `sr_zone` as postdating the documented maxima.
  - Suite 353/353.
- **Deploy:** engine code, so it waits for the next restart made for another reason. The
  offline test needs no deploy.

---

## 2026-11-20 — deployed #73–#75: run 5 restarts at 17:57; H-VG and H-VR/H-BS windows restart

- **Deploy:** pulled `f10a685`, one restart for all three PRs. Bot restarted 17:57:15 UTC,
  pid 424373; `spotsignal-qa` and `spotsignal-dash` restarted.
- **Live now:**
  - `support_resistance` OFF: thresholds futures 4.76, spot 4.16.
  - Disabled conditions recorded in `cycle_log.disabled_contributions`.
  - Shadow context with gold, and failed Yahoo series sent as null.
  - Updated Q&A knowledge.
- **Manifest** regenerated: `started_at = 2026-11-20T17:57:21Z`, freezing the new thresholds.
  The 17:05 manifest is archived as `paper_run_manifest.run5-1705.json`; in between there
  were 0 positions and 0 entry opinions.
- **Windows** (prereg amendments; 52 minutes old, nothing computed):
  - H-VG: `veto_gate_eval.FROM` → 17:57:15.
  - H-VR/H-BS: `run4b_eval.FROM` → 17:57:15, END 2027-01-19 17:57:15.
  - Dashboard `FIXED_TESTS` updated to match, as its guard test requires.

---

## 2026-11-20 — disabled conditions keep a shadow record (`cycle_log.disabled_contributions`)

The owner wanted S/R's live data kept after it was pruned.
- **Engine:** `_mark()` now records what a disabled condition WOULD have added, as
  `signal['_disabled_contributions']`, before it rolls the accumulators back.
  - The rollback is unchanged, so no score, reason or `_contributions` entry moves.
  - It covers every disabled condition: S/R, basis and taker.
- **Storage:** `trading/history.log_cycle` stores it in a new column, `disabled_contributions`
  (JSON, NULL when there is none). It is added by the same migration list as `variants`.
- **Prereg:** H-SR-2 now reads this column (amendment in the prereg). It stays report-only.
- **Why not the `variants` path:** that path re-scores market-structure biases, and one of
  its variants (`rel_ic_dir`) is under test in H-VR.
- **Test:** `test_disabled_conditions_keep_a_shadow_record_without_scoring`. Over 120 windows
  it shows three things: the shadow value equals S/R's live contribution with it enabled,
  live scores differ by exactly that, and the column round-trips. Suite 352/352.

---

## 2026-11-20 — support_resistance OFF, as H-SR licenses; ships with the shadow-context fix

The owner chose to deploy the shadow fix now and to turn S/R off with it. H-SR's prereg sends
the condition into `DISABLED_CONDITIONS` at the first restart made for another reason, and
this is that restart.
- **Both ceilings fall by 0.75,** and every derived threshold follows:

  | | ceiling | threshold | min | max |
  |---|---|---|---|---|
  | futures | 25.00 → 24.25 | 4.91 → 4.76 | 3.66 | 7.32 |
  | spot | 22.50 → 21.75 | 4.30 → 4.16 | 2.90 | 6.77 |

- **Controller state:** the adaptive controller's state files hold only timestamps, so no
  old absolute threshold carries over.
- **The repaired code stays:** turning S/R back on means removing one name. Under the prereg
  that needs a new, differently designed hypothesis, never a re-score.
- **No live record:** once off, S/R contributes (0, 0), so H-SR-2 keeps only the
  17:05 → restart hour.
- **Test:** `test_support_resistance_is_pruned_from_both_modes_after_h_sr_failed`. The
  repair's own test now scores with `disabled=()`. Suite 351/351.
- **Deploy:** trading-path change, so it needs a bot restart and restarts H-VG and
  H-VR/H-BS. It must reach the VPS before 2026-11-21 00:00 UTC, because the hybrid scanner
  arm reads the engine score.

---

## 2026-11-20 — shadow context: failed Yahoo series go out as null; gold added

**On `develop`, not deployed.** The shadow agents run inside the bot, so this needs a bot
restart, and it changes H-VG's input, so the window restarts with it.
- **The bug:** `agents/shadow.build_context` sent failed Binance fields (funding, basis, L/S,
  OI, taker) as null. The Yahoo series (DXY, S&P 500, VIX) went out raw, so a failed fetch
  (current 0, change 0) read to Claude as "0% change", a calm market. That is the same
  class as the gold/VIX gap.
- **Fix:** each `*_change_pct` is now null when its `current` is 0.
- **Gold added:** `gold_change_pct` is now sent. The engine scores gold in `gold_vix`, but
  Claude was never shown it.
- **Who sees it:** the entry, exit and flip shadows all build on this context.
- **Test:** `test_shadow_context_sends_failed_fetches_as_missing_not_as_numbers` is
  extended. Suite 350/350.

---

## 2026-11-20 — Q&A knowledge brought up to date with today's changes

`agents/qa_knowledge.md` is read on every question, so this takes effect without a restart.
- **New section "Run sekarang dan reset 2026-11-20":**
  - run 5, with each run's $1,000 account;
  - carried ("bawaan") positions, such as #20 belonging to run 4;
  - the circuit breaker and Telegram performance still counting every run;
  - the scanner reset from 2026-11-21 00:00;
  - the gold/VIX fix and the new alarm;
  - the S/R repair and its H-SR-1 FAIL.
- **Scoring dates:** test dates are deliberately not written down. They moved twice today,
  so the bot is told to point at the dashboard's board.
- **Corrected:**
  - `reentry_first` also ignores anchors from before the run (2026-11-19).
  - Stops and targets rest like exchange orders (2026-11-20).

---

## 2026-11-20 — H-SR-1 FAIL; dashboard: scanner ETA before its window, carried group headers

- **H-SR-1 FAIL** (`docs/superpowers/specs/2026-11-20-sr-fix-results.md`). The repaired
  S/R condition is positive in 5 of 10 cells at horizon 6 (it needed ≥ 8), and in 4–6 of 10
  at 3, 12 and 24 (it needed ≥ 7). Per the prereg:
  - it stays live for data until the next restart made for another reason;
  - at that restart it goes into `DISABLED_CONDITIONS`;
  - no re-scoring.
- **Dashboard, scanner tests:** the board read "menunggu prompt baru" before the reset
  window's first cycle. It now counts from `WINDOW_FROM` (H-SC 19 Feb 2027, H-SC2 20 Jan
  2027, at the earliest).
- **Dashboard, open positions:** a group made only of carried positions read "4 posisi,
  +0,00 $". It now reads "4 posisi bawaan", or "n posisi + m bawaan", and its P&L counts the
  new positions only.
- **Checked against the database:**
  - the live page's prices, scores, thresholds, #20's trailing stop, F&G, VIX, run history
    and service health;
  - every figure matched, including spot's "BUY melewati garis" (3.60 against 3.55; the
    controller had lowered the bar).

---

## 2026-11-20 — audit of today's changes: dashboard test dates, alarm for blank macro data

Owner: "ada sisi lain yang berhubungan yang terlewat tidak".
- **Dashboard test board showed stale windows.** `dashboard.FIXED_TESTS` copies the test
  dates by hand, because the scorers load pandas and the dashboard does not.
  - It still showed H-VG from 11-20 03:22 and H-VR/H-BS from 11-19 01:13, after three
    restarts had moved both. Now 2026-11-20 17:05:03.
  - New guard: `test_dashboard_fixed_tests_match_their_scorers` fails when a scorer's window
    moves and the dashboard is not updated. It covers H-DR, H-VG and H-VR/H-BS.
- **No alarm watched any data source except funding**, which is how gold and VIX stayed
  blank for weeks.
  - New hourly check in `agents/alarm.py` covers gold, VIX, DXY, S&P 500 and L/S. A source
    that is NULL or at its fallback value in each of the newest 3 futures cycles raises
    `data:<name>`.
  - A column missing from an old database is skipped.
  - On a copy of the live DB it raises nothing.
  - Test: `test_alarm_flags_a_macro_source_blank_in_three_futures_cycles`.
- **Found, not changed:**
  - The circuit breaker, the startup summary and the Telegram performance lines still count
    every run since run 1, not run 5. Drawdown today: spot 2.88%, futures 0%, limit 15%.
    Scoping the breaker to the run is a trading-path change, left for the next restart.
  - H-SR-2's live report has no script yet. Its data is kept in `cycle_log.contributions`.
- **Suite:** 350/350.

---

## 2026-11-20 — S/R fix deployed: run 5 restarts at 17:05; H-VG and H-VR/H-BS windows restart

- **Deploy:** pulled `ac5ab68` (PR #69). The bot restarted at 17:05:03 UTC, pid 422848.
- **Manifest:** regenerated, `started_at = 2026-11-20T17:05:36Z`. The 15:19 one is archived
  as `paper_run_manifest.run5-1519.json`. In between there were 0 positions, 3 blocked
  SELLs and 1 shadow opinion.
- **Windows** (prereg amendments; about 1h45m old, nothing computed):
  - H-VG: `veto_gate_eval.FROM` → 2026-11-20 17:05:03.
  - H-VR/H-BS: `run4b_eval.FROM` → 2026-11-20 17:05:03, END 2027-01-19 17:05:03.
- **Scanner:** its window (2026-11-21 00:00) starts after the fix, so it is not cut.

---

## 2026-11-20 — fix: the S/R condition can fire (H-SR pre-registered)

This is a design decision for data yield (owner: "perbaiki ... ketimbang di hapus tidak punya
data kita"). It is not a test result. The test is pre-registered in
`docs/superpowers/specs/2026-11-20-sr-fix-prereg.md`, written before any return was computed.

- **Bug:** condition 16 (`support_resistance`, ceiling 0.75 in both modes) read `sr`, and
  `detect_support_resistance` returns only levels at least 0.5% from the close. The condition
  scores within 0.2×ATR, about 0.27% on 1H and 0.37% on 4H, so it could never fire.
  - It was found in 2026-08 and never fixed.
  - Live: 0 of 1,297 cycles since 10-09.
  - Its 0.75 still counted in both ceilings, so the thresholds sat about 0.15 above what the
    live conditions could reach.
- **Fix:** the condition finds its own levels with `tolerance=0.0` (`signals/engine.py`).
  - Unchanged: the window, the bounce rule, the weight, the ceilings and the thresholds.
  - `sr` itself is untouched, so the TP caps, the pyramid gate and the terminal read what
    they did.
  - No value was chosen: 0.0 is the detector with its exclusion removed.
- **Firing rate**, the only figure seen (BTC, about 2,950 bars, no returns computed):

  | | 1H | 4H |
  |---|---|---|
  | before | 0% | 0% |
  | after | 3.6% | 3.2% |

- **Test:** `test_sr_condition_reads_its_own_levels_and_can_fire` fails on the old engine and
  passes now. Suite 348/348.
- **Deploy:** this is a trading-path change, so it needs a bot restart and restarts H-VG and
  H-VR/H-BS. It must reach the VPS before 2026-11-21 00:00 UTC, or the scanner's new window
  starts with a mixed engine (the hybrid arm reads the engine's score).

---

## 2026-11-20 — scanner reset: books back to $1,000, H-SC/H-SC2/H-SCD windows from 2026-11-21 00:00

This is the owner's decision ("reset saldo + jendela 90 hari"), not a test result. The
gold/VIX fix never reaches the scanner. Nothing on the old windows had been computed.

- **One boundary:** `agents.scanner.WINDOW_FROM = "2026-11-21T00:00:00+00:00"`, a bar close
  on a UTC-day boundary, since a day is H-SC's unit.
  - **Scoring:** `scanner_eval.load` keeps only cycles from it. That covers H-SC, H-SC2,
    H-SCD (through `scanner_diag`) and the scoring-day counts (`dashboard._v2_days`).
  - **Books:** `book_account` (sizing, the Telegram digest, the ops report) and
    `dashboard.scan_book` count only positions opened from it.
- **Carried positions:** scanner positions opened before the boundary are **carried**. They
  close on their own levels within 24h and keep their coin's slot, but are in no balance.
  The dashboard lists them as "bawaan".
- **BTC dashboard:** the BTC account and "BTC + saran Claude" no longer count an open
  position from before the run's `started_at`.
  - **Bug fixed:** run 5 showed #20's unrealised P&L and margin, which would have vanished
    from the account when it closed.
  - #20 is now listed as "bawaan" and counted by run 4.
- **Prereg addenda:** H-SC, H-SC2 and H-SCD.
- **Tests:**
  - `test_scanner_reset_carries_old_positions_and_restarts_every_window` is new.
  - Four older scanner tests run with the window opened back (`_before_scanner_reset`),
    since their fixtures are dated 11-17/18.
  - Suite 347/347.
- **Checked against copies of the live databases:** the BTC account and all six books read
  $1,000 with every open position carried, and the full dashboard renders.

---

## 2026-11-20 — run 5 starts at the gold/VIX restart; H-VG and H-VR/H-BS windows restart

The owner reset the run ("reset balance dan 90 harinya") when PR #66 was deployed.
- **Restart:** bot restarted 2026-11-20 15:19:44 UTC at `d954cc1` (pid 421157). New
  manifest `started_at = 2026-11-20T15:19:48Z`, so the dashboard account restarts at $1,000.
- **Archives:** run 4's manifest is `paper_run_manifest.run4.json`, and its final DB is
  `FINAL-run4-20261120-1519-signal_history.db` (integrity ok).
- **Position #20** (futures SELL, opened 11-19) was open. It stays run 4's and closes on
  its own levels.
- **Windows** (prereg amendments; both were under two days old, nothing computed):
  - H-VG: `veto_gate_eval.FROM` → 2026-11-20 15:19:44, scored from 2027-02-18 15:19:44.
  - H-VR/H-BS: `run4b_eval.FROM` → 2026-11-20 15:19:44, END 2027-01-19 15:19:44.
- **Not restarted:** H-SC, H-SC2, H-DR and H-SCD. The scanner never sees gold/VIX.

---

## 2026-11-20 — fix: gold and VIX blank on weekends and at the daily rollover

**On `develop`, not deployed.** `gold_vix` is scored (ceiling 0.50 both modes), so this
is a trading-path change: deploying it means a bot restart and a decision on which test
windows it cuts.

- **Symptom:** `cycle_log.gold` is NULL in 740 of 2,493 cycles since 2026-08-30, and
  `vix` in 191. Since 10-20 that is 209 of 760 futures cycles (27%) for gold and 45 for
  VIX.
- **Pattern:** gold is blank at 05:01 UTC every day and for most of every Sunday and
  Monday. VIX is blank at 08:01 UTC every weekday; weekends are never blank.
- **Cause:** both fetchers asked Yahoo for `range=2d`. Yahoo opens each daily bar with a
  null close (gold 05:00, VIX 08:00 UTC) and serves no weekend bar, so the window often
  held a single close. `len(closes) < 2` then returned 0, and history stored NULL. So
  `gold_vix` scored nothing in those cycles. In the backtest it was already NEUTRAL.
- **Fix:** `range=5d` for both (`signals/market_data.py`), so the last two real closes
  are always in the window. Same semantics: latest close against the one before.
- **Test:** `test_gold_and_vix_survive_a_weekend_and_the_daily_rollover` fakes Yahoo on
  Monday at the rollover. It fails on the old code (returns 0) and passes on the new.
  Suite 346/346.
- **History:** the missing values are not lost. Gold and VIX daily closes can be fetched
  again from Yahoo for any past date.

---

## 2026-11-20 — H-VG window restarts at the resting-orders restart

The bot restarted at 2026-11-20 03:22:51 UTC (`f7310d5`, PRs #63 + #64, pid 413608).
Position #20 was open; it has no back-walk. The resting orders change exits, so H-VG's
window restarts under its prereg: 2026-11-20 03:22:51 to 2027-02-18 03:22:51
(`scripts/veto_gate_eval.FROM`, the dashboard board, prereg amendment). H-VR/H-BS and
H-FLP-C are unchanged. The old window was about 11 hours old, with nothing computed.

---

## 2026-11-19 — fix: resting stops and targets for the bot; scanner book enters at the answer's price

Two design decisions (owner: "siapkan sekarang dan perbaiki, sekalian yg scanner"), for a
paper book that fills like a real one. Neither is a test result.

1. **Bot: stops and targets rest like exchange orders** (`trading/paper.py`,
   `_apply_resting_orders`).
   - **Before:** the bot looked at the price only at :01 and :31 and closed at that price.
     Runs 1–3's trailing-stop exits filled 0.05–0.65% past the stop (mean ~0.28%), and a
     target touched between checks was simply missed. Every replay
     (`backtest._simulate_forward`) fills both at their level.
   - **Now:** before anything else in a check, the closed BTC/USDT 1m bars since the last
     check are walked with the levels as they stood at that check.
   - **Fill rules, the backtest's own order:**
     - the first level touched fills at the level;
     - a bar that opens past the stop fills at its open (a gap);
     - when one bar touches both, the stop goes first;
     - after TP1 the moved stop can still fill in the same bar.
   - **The trail** still moves only at a check.
   - **Coverage:** all modes are walked in every call, so one mode's macro close cannot
     pre-empt a stop the other mode already hit.
   - **New column `paper_positions.last_checked_at`,** stamped at open. Positions opened
     before it (#20) start their walk at the first check after deploy, never backwards.
   - **Fallbacks:** a failed fetch falls back to the price check. More than ~7 days of
     outage also falls back.
2. **Scanner book: entry at the answer's price** (`agents/scanner.py`, `fill_prices`,
   `_first_hour`).
   - **Before:** the entry was the bar close, about 5 minutes stale.
   - **Now:** the perp price is fetched once the picks are in, and the first hour is
     judged on the 1m bars after the fill.
   - **Fallbacks:** a failed fetch falls back to the old rule; old positions keep it.
   - **Windows:** H-SC, H-SC2 and H-SCD are unchanged (prereg addendum 3).
   - Verified on the VPS: the ticker and 1m kline endpoints return the expected shape.

**Deploy:** item 1 is a trading-path change and needs a bot restart, which ends H-VG's
window (exits). Record the amendment at deploy. H-VR/H-BS (signals) and H-FLP-C (scored by
replay) are unaffected. Item 2 needs no restart.

Tests 345/345 (new: 9-case resting-order test, scanner fill test).

---

## 2026-11-19 — H-SCD instrument built and wired; finding: live stops fill past their level

1. **`scripts/scanner_diag.py`** (H-SCD).
   - **Phases:** discovery gives Parts A, C, D, E, F and Part B's candidates; confirm checks
     the candidates on the second half.
   - **Locks:** the discovery file is SHA-256 locked, discovery runs once, and confirm is
     refused on a missing file, a hash mismatch or a different split.
   - **Wired into `agents/scoring_day.py`:**
     - H-SCD-1 runs right after H-SC is scored and sent (`run_due` now passes the set of
       scored tests);
     - H-SCD-2 waits at least 20 h after discovery.
   - **Prereg amendment:** the Telegram result message is the hash record.
   - **Test:** synthetic 80 days with a planted funding effect, which discovery finds and
     confirmation confirms. Mutation-checked: breaking the day minimum or the A1 threshold
     fails the test.
   - **Never run on real data.** Dry run: H-SCD-1 and H-SCD-2 listed as "not yet".
2. **Finding, no change: live stops fill past the stop; every replay fills at it.**
   - **Live:** checks at :01 and :31 and closes at the price then.
   - **Replay:** `backtest._simulate_forward` fills a trailing stop exactly at `trail`.
   - **Measured:** over the 8 trailing-stop closes of runs 1–3, the fill was 0.05–0.65%
     past the stop, mean ~0.28%. #10's trail was above entry and still closed at −0.54%.
   - **Consequence:** the exit tests (09-21, H-TPF, H-TRL) priced stops better than live.
   - **Remedies** are in `run4-backlog.md`, each needing its own prereg or design decision.
   - **Scanner books:** fill at the level exactly and are equally idealised. Their stop
     losses come from geometry (1.5 × ATR(1h) + 0.2pp on 1h-scale levels), already
     changed for new positions.

Tests 343/343.

---

## 2026-11-19 — prereg H-SCD (why the scanner's picks win or lose); Mac pull runs at boot

1. **H-SCD prereg** (`docs/superpowers/specs/2026-11-19-scanner-diagnosis-prereg.md`). Owner:
   90 days must yield more than a yes or no. It diagnoses H-SC's own window on H-SC's scoring
   date, after H-SC is scored, and changes nothing in H-SC or H-SC2.
   - **A, path anatomy:** losses split into never right / right then reversed / chop, in
     ATR24 units, against the random arm, plus a horizon curve.
   - **B, conditions:** 14 fixed features per side. Tercile edges come from all coin-hours.
     Candidates come from the first half of days and are confirmed (Holm) on the second,
     with the discovery file hash-locked.
   - **C, momentum mimics:** M24 and M7 as baselines. The stored reasons are almost all
     relative momentum, and H-SC compares Claude only with random.
   - **D, episodes:** how many independent bets 300 picks really are.
   - **E, execution gaps:** the 5-minute fill, spot vs perp, book vs picks.
   - **F, data health.**

   Instrument `scripts/scanner_diag.py` is due before 2027-01-01, built on synthetic data
   only. Written with about 2 days and 55 picks in the window and no figure computed.
2. **Mac pull runs at boot** (`deploy/com.spotsignal.pullbackups.plist`, `RunAtLoad`).
   - **The gap:** launchd had run the job **0 times** since it was installed at 05:24 WIB.
     The Mac was shut down 10:58–22:00 WIB, and launchd does not replay a calendar run
     missed while the machine is off. So both of 2026-11-19's pulls and their watchdog
     checks never ran.
   - **What still worked:** the VPS alarm flags an off-site copy older than 72 h, so this
     was a delay, not a silent loss.
   - **The fix:** every boot and login now pulls as well. Reinstalled on the Mac, and a pull
     ran at once: 187M, integrity ok.

---

## 2026-11-19 — H-VG window restarts at the re-entry run-anchor restart

The bot restarted at 2026-11-19 16:34:53 UTC (`8ca245a`, PR #61, pid 406603) with no
position open. The re-entry gate change ends H-VG's window under its prereg (§ Window and
restarts), so the window restarts: 2026-11-19 16:34:53 to 2027-02-17 16:34:53.
- **Where:** `scripts/veto_gate_eval.FROM`, the dashboard's board and prereg amendment 2.
- **Not changed:** H-VR/H-BS, whose signals are the same.
- **Nothing lost:** the old window was about 15 hours old, with nothing computed.

Tests 342/342.

---

## 2026-11-19 — fix: re-entry anchor from the current run only; scanner book levels on the 24h scale

Two design decisions (owner, 2026-11-19), for data yield and for a book that measures what
was asked. Neither is a test result, and neither licenses a profit claim.

1. **Re-entry anchor from the current run** (`run_bot._check_reentry_quality`).
   - **The case:** run 3's SHORT WIN at $68,900 (#19, strength 6.5) blocked every futures
     SHORT from 2026-11-16 23:01 on: 25 in all, 18 of them inside run 4. BTC was at ~$63k.
     A SHORT passes only at a higher price, a tier upgrade, or +0.3 strength, and the best
     was 6.5. In a falling market a winning short locks out its own trend until the
     168 h age limit (here 2026-11-22 03:06).
   - **The change:** an anchor opened before the manifest's `started_at` is ignored.
     `run_start=None` keeps the old behaviour. A missing manifest means no boundary.
   - **Spot too:** the same function gates spot first entries, so spot anchors reset per
     run as well. No effect today: the last spot anchor (#9, BUY at $82,716) is above
     price, so a spot BUY already passes on price. It is still a spot trading-path change.
   - **Replay (descriptive):** the 26 blocked SHORTs through the later gates
     (`backtest._failing_gates`, same 1H bars, closes equal live's entries): 15 pass,
     11 stay blocked (fakeout + trend_confluence 7, sr_first 3, psy_sl_first 1). The
     first run-4 pass, 11-17 19:01 at $63,775, would still be open (~+1%) as of
     11-19 16:00. The fakeout check is the backtest's own formula, so 15/26 is approximate.
   - **Backtest:** unchanged. Its anchors come from its own replay, which has no run
     boundary.
   - **Deploy:** a gate change. Per `2026-11-18-claude-veto-gate-prereg.md` § Window and
     restarts, the bot restart that ships it ends H-VG's window. Record the amendment at
     deploy. H-VR/H-BS read the signal stream, which this does not change.
2. **Scanner paper book levels on the 24h scale** (`agents/scanner.book_levels`).
   - **The problem:** stop 1.5 × ATR(1h) and target 3 × ATR(1h) sat inside one day's
     noise. One day is about √24 ≈ 4.9 × ATR(1h). Over 2026-11-16..19, stops closed
     positions after 6–10 h on average, and only 2 of 32 reached the 24h exit.
   - **What that meant:** a pick made for 24h was booked on a few hours' path. With
     random-walk odds of 1.5/4.5 = 33% against a breakeven of ~37% after costs, the book
     lost by construction.
   - **The change:** the ATR is scaled by `BOOK_ATR_SCALE = √24`. Open positions keep the
     levels they were opened with.
   - **Tests:** H-SC and H-SC2 score `scan_picks` on close-to-close 24h returns, never the
     book, so no window changes. Addendum in `2026-11-17-claude-scanner-prereg.md`.

Not changed: entry at the decision bar's close with exits walked from that bar. It was named
as a "5-minute" bug in the session that found the above. It is not one: the entry price and
the exit window both start at the bar close, which the existing test pins. The scanner runs
5 minutes later, so the fill is idealised by 5 minutes, but no information leaks.

Tests 342/342.

---

## 2026-11-19 — feat(ops): watch the watchers (Mac watchdog, daily-job heartbeats, macro calendar, exit/flip opinions)

The owner asked what else could be missed "like before". These were the places that could
fail in silence, found by checking the host. Restarts, services enabled with linger, and NTP
sync were already fine.

1. **The VPS dying took the alarm with it.** `scripts/pull_backups.sh` (launchd, twice a day)
   is now also a watchdog. It checks that the VPS answers, that the bot ran a cycle in the
   last 3 h, and that the alarm wrote its new heartbeat (`data/alarm.ok`, every run) in the
   last 3 h. On a failure, or on a failed pull, it raises a macOS notification and sends
   Telegram from the Mac, with the token read from the repo's `.env` and never printed. A
   labelled test message was sent.
2. **Daily jobs had no watch.** `ops_report` now writes `data/ops_report.ok` after a sent
   report. The alarm flags a report not sent, or scoring day not run (its log), in 26 h. A
   dead scoring day would have meant January's and February's verdicts never arrive.
3. **The macro calendar could go stale with only a WARNING in the log,** which leaves the
   macro rule (51% of futures signals) blind. The alarm now flags `macro_events.csv` older
   than 6 h.
5. **Exit and flip opinions** (H-FLP-C's data) are now watched like entry opinions: the alarm
   fires when a provider's last 3 all errored.

All three new checks also have rows on the dashboard's Sistem tab. Item 4 (an LLM budget) was
not chosen. Tests 341/341.

---

## 2026-11-19 — H-VG and H-VR/H-BS windows restart at the F&G-greed restart

The bot restarted at 2026-11-19 01:13:53 UTC (`9a3d271`, PRs #57 + #58) without the greed BUY
penalty. That changed signals, so the two windows that read the bot's stream restart.
- H-VG: to 2027-02-17 01:13:53.
- H-VR/H-BS: to 2027-01-18 01:13:53.

Both were about 1.5 days old and nothing in them was computed. The prereg amendments, the
instruments' `FROM`, the dashboard meters and the tests all follow; scoring day reads the
new dates from the instruments. The manifest is unchanged (still run 4). Tests 340/340.

---

## 2026-11-19 — feat(engine): no Fear & Greed penalty on a BUY in greed (H-FG2 FAIL)

The owner chose to ship the licensed change now, rather than bundle it with run 4 part B.
`integrate_news_with_signal` no longer subtracts 0.5 from a BUY when F&G ≥ 70. In
2018–2026, greed days came before +0.69 pp better 72 h returns (CI above 0, both halves), so
the penalty bet the wrong way and could drop a BUY just over the bar.

- **The fear leg stays** (H-FG1 INCONCLUSIVE; owner kept it): +1.5 on a BUY at ≤ 20, −0.5 on a
  SELL at ≤ 30, and +1.5 on a SELL at ≥ 80.
- **Consequence:** a BUY in greed now gets the news-sentiment adjustment (+0.5 BULLISH /
  −0.35 BEARISH) like any other F&G day, because that path runs only when F&G did not act.
- **Signal change:** it needs a bot restart. H-VG and H-VR/H-BS, both about 1.5 days old,
  restart their windows at that moment (prereg amendments in the deploy commit).
- A failing test came first. Tests 340/340.

---

## 2026-11-19 — results: H-MC INCONCLUSIVE, H-FG1 INCONCLUSIVE, H-FG2 FAIL

The owner asked whether the backtest accounts for macro events and news. It does not, so the
two live behaviours with history available were pre-registered and scored. The prereg was
committed at `ac3b7c0`, before either test ran.

- **H-MC, the macro rule** (hold and force-close 0–2 h before a High USD event): INCONCLUSIVE.
  - Replayed on 521 BTC futures signals, 2022-01 to 2025-03 (run-4 engine).
  - Mean +0.221 pp per affected signal, 90% CI [−0.066, +0.500], 268 signals and 243 episodes.
  - The rule acts on 51% of signals.
  - It stays.
- **Event times:** the ForexFactory archive (HF `Tropstan/Forex_Factory_Calendar`, MIT, to
  2025-04-04) lost its times after 2012. Each event takes the archive's date and the official
  New York release time, with DST applied.
- **H-FG2, greed before falls:** FAIL. F&G ≥ 70 days came before +0.69 pp *better* 72 h
  returns, CI [+0.07, +1.32], both halves positive. The overlay's −0.5 BUY penalty bets the
  wrong way. Removing it is licensed for run 4 part B.
- **H-FG1, fear before rises:** INCONCLUSIVE, +0.20 pp, CI across 0. The fear leg is an owner
  decision.
- `scripts/macro_rule_ic.py` and `scripts/fng_ic.py`, with tests. Results in
  `2026-11-19-macro-fng-results.md`. Data under `data/macro_hist/` (not committed). Tests
  339/339.

---

## 2026-11-19 — fix(ops): the Mac pull takes everything that changes on the host

The owner: "jangan ada yg terlewat lagi". I audited every non-code file that changes on the
VPS (`git status --ignored`) and classified each one:
- **Already copied:** the databases, derivs, news, scoring, manifests and ledger.
- **Recoverable without a copy:** the caches' values are in `cycle_log`, and prices and
  funding can be fetched again.
- **Missing:** the bot's state (`threshold_state.json` and the spot one, alarm and Q&A state)
  and every log (`paper_run.log`, `spotsignal.log`, scanner, alarm, report).

`scripts/pull_backups.sh` now also pulls `data/*.json` into `state/`, `data/*.log` and the
two bot logs into `logs/`, and `signal_history.csv`. `.env` is deliberately left behind: it
holds secrets and the owner keeps it.

Ran on the Mac: 180 MB, all databases `ok`.

---

## 2026-11-19 — feat(ops): archive the news the bot reads; Mac pull takes it and the cost ledger

The owner asked whether news was backed up. It was not, and worse, it was not kept at all:
`news_scraper.py` overwrites `crypto_news_sentiment.csv` (about 50 headlines) and
`macro_events.csv` every cycle, and `cycle_log` stores only the resulting label and Fear &
Greed. Testing the news overlay later needs the headlines, and they cannot be fetched again.

- **`scripts/archive_news.py`** runs from cron at `3 * * * *`, two minutes after the bot
  writes. It appends new headlines to `data/news/news-YYYY-MM.csv`, unique on link + title
  (CoinGecko's trending row keeps its link and changes its title). It appends calendar rows to
  `macro-YYYY-MM.csv`, unique on the whole row, so a filled-in `actual` is kept again. Every
  row is stamped `archived_at`, and keys are checked against the previous month too. It never
  writes the files the bot reads, and needs no restart.
- **Alarm and Sistem tab:** "Arsip berita" flags an archive that has not grown in 26 h, which
  means a dead news feed.
- **`scripts/pull_backups.sh`** also pulls `data/news/` and `llm_usage.jsonl`.
- **Tried on copies of the live files:** 51 headlines and 8 events archived; the second run
  added 0.

Tests 337/337.

---

## 2026-11-19 — feat(ops): off-site backup to the Mac, watched from the VPS

The owner chose the Mac as the off-site copy. Until now the VPS's backups shared a disk
with the data they protect.

- **`scripts/pull_backups.sh`:**
  - rsyncs `data/backups/`, `data/derivs/`, `data/scoring/` and the run manifests into
    `~/Backups/SpotSignal/`, without `--delete`;
  - runs `integrity_check` on the newest copy of every database;
  - prunes dated copies after 90 days, keeping each month's 1st;
  - stamps `data/backups/.offsite_ok` on the VPS. A failure leaves no stamp and exits 1.
- **Scheduling:** `deploy/com.spotsignal.pullbackups.plist` and
  `scripts/install_pull_backups.sh` run it from launchd at 11:00 and 20:00 Mac time. A run
  missed while the Mac sleeps happens at wake.
- **Watch:** the alarm (`offsite`) and the dashboard's Sistem tab ("Backup ke Mac") flag a
  stamp older than 72 h, or none. A weekend off is not an alarm.
- **First pull:** 15 s, 165 MB, all four databases `ok`; the launchd run exited 0.

Tests 336/336.

---

## 2026-11-18 — feat: sizing and reasons on Telegram; dashboard adds market, position detail, stats, run history

The owner asked for leverage back in the messages, with more information there and on the
dashboard. They chose all four dashboard additions and 3 reasons per signal.

- **Telegram, for a signal that can open (hourly card and open card):**
  - Futures: "Leverage Nx · margin M% modal" and "Likuidasi $X · rugi maks R% modal kalau kena
    stop", from `signals/sizing.py` on the levels the position opens with.
  - Spot: "Ukuran M% modal" and the loss at the stop.
  - Margin and risk are in % of the account, because the sizing balances ($500 futures,
    $1,000 spot) are examples, not the demo accounts.
  - The 3 strongest engine reasons on the signal's own side (✓ for BUY, ✗ for SELL), markers
    stripped, escaped.
  - A HOLD or an unopenable signal shows neither.
- **Dashboard, Ringkasan:**
  - **Market strip:** BTC price, 4h and daily trend, funding, long/short, Fear & Greed, and
    the next high-impact event with a countdown.
  - **Running positions:** full width, adding stop, target (T2 after TP1) and time left before
    the automatic close, plus a detail row with leverage, margin and liquidation for BTC
    futures. A note explains which stops trail and that leverage is an estimate.
  - **Account statistics:** per account (BTC futures and spot, the six scanner books): closed,
    win %, average win and loss, profit factor, drawdown, total, in % per position.
- **Dashboard, Bot BTC tab: run history.** Every archived run (`paper_run_manifest.runN.json`)
  and the current one, each with the $1,000 account over the positions opened in its window:
  run 1 3 positions +0.37%, run 2 none, run 3 16 positions +0.18%, run 4 running. The
  scoreboard's Bot BTC row reads "run 4 sejak 17 Nov; run 3 berakhir $1.001,81", so the
  restarted $1,000 has context.
- Checked by screenshot (desktop, 390 px) on the VPS's live data. Tests 336/336 (new: sizing
  and reasons on the card; runs, market, position detail and stats).

---

## 2026-11-18 — fix(ops): only real failures count as log errors

The 2026-11-18 daily report flagged "1 baris error di paper_run.log". It was this warning:
`WARNING urllib3 … ReadTimeoutError(…financialjuice…)`. A news feed timed out, the retry
recovered, and Phase 1 completed. The check matched "error" anywhere in a line, case-blind.

`agents/ops_report.LOG_ERROR` now counts only real failures:
- a logged `ERROR`/`CRITICAL` (the console handler prints `LEVEL name — msg`);
- a `Traceback (most recent call last)`;
- a phase `run_bot._err()` marks failed: `  ✗  Phase …`, with two spaces after ✗.

The engine's bearish reasons print `  ✗ Price …` with one space and do not count. A first
looser pattern matched 27 of them in the last 400 lines; that was caught on the live log
before shipping. The daily report, the dashboard's Sistem tab (`count_log_errors`) and
`scripts/morning_check.sh` share the rule.

On the live log: 0 in the last 400 lines and 0 in all 243k. The bot has never logged a
real failure. A test covers both the false positives and the real ones. Tests 334/334.

---

## 2026-11-18 — feat(telegram): every message reformatted; hourly scanner digest added

The owner found the Telegram messages hard to read and BTC-only. They approved a mockup for
all four kinds and chose an hourly scanner message.

- **Hourly BTC card** (`notifier/telegram.py`):
  - Indonesian numbers ($63.912, 7,0) and UTC time; futures before spot.
  - Per mode: what it did ("tahan", "LONG", "sinyal SHORT diblokir"), the leading score
    against the bar, and why. Engine vetoes and Phase 3 gates are translated into plain
    words (`_VETO_PLAIN`, `_GATE_PLAIN`); an unknown one is quoted, escaped.
  - Entry, stop and both targets only for a signal that can open.
  - Then the open BTC positions and the BTC bot's $1,000 account, counted as the dashboard
    counts it (`db_facts`, run window).
  - Dropped: sizing, leverage, top reasons and context lines.
- **Open/close cards:** "Bot BTC buka SHORT futures #20" with levels; "✅/❌ Bot BTC tutup
  …: ±x%" with the price move and the reason in words, then the account. A TP1-only close
  says half the position was taken.
- **Scanner digest** (`agents/scanner.py`, `send_digest`), sent at :05 only when a position
  opened or closed. It lists opens and closes per arm (spot marked) with $ results, then a
  `<pre>` table of every book's realised balance. A quiet hour sends nothing.
- **Daily report** (`agents/ops_report.py`), in five parts:
  - status;
  - Bot BTC: cycles, signals, opens and closes in words, how many signals the safety checks
    held, and the account;
  - scanner: closed and open counts, the balance table, Claude murni vs acak, error cycles;
  - Claude cost (24h, month, projection, budget);
  - the AI summary.

  Variant, gate and threshold jargon left the message; it stays in the facts the summary
  reads.
- **Alarm:** "🚨 Ada masalah · HH:MM UTC" with bullets, "(sudah N jam)" on a reminder,
  "Cek dashboard, tab Sistem.", and "✅ Sudah normal lagi". A stuck scanner reads
  "macet".
- **Tests:** Telegram, ops and alarm format tests rewritten to the approved wording, with
  the same intent. `_tg_db` also pins the account line, and `_assert_html_safe` accepts
  `<pre>`. New: scanner digest per arm, silent when quiet. Tests 333/333; previewed on the
  VPS's live data.

---

## 2026-11-18 — fix(paper): a live TP2 exit pays a full round trip and records its price

Review of `trading/paper.py` and the `run_bot.py` gates (owner's request).

- **Bug fixed.** The TP2 branch charged the remainder one cost side ("entry counted at TP1").
  That is the 1.5-side blend fixed in `_calc_pnl` and `backtest._net_pnl`, missed in this
  branch, so every live TP2 win was booked about 0.05pp (futures) / 0.075pp (spot) too good,
  and the live book disagreed with the replay. It now uses `_calc_pnl`. The TP2 close also
  recorded no `exit_price`; it does now.
- **Test:** a test that failed first drives a position through TP1 and TP2 with
  `check_and_close_positions`, for futures and spot BUY and futures SELL. It booked 1.35
  against the backtest's 1.30.
- **Run-4 part B notes** (`PAPER_RUN.md`): exits are checked on the hourly close only (the
  backtest uses intrabar high/low), and spot positions are checked at the perp price.
- **Observation:** the re-entry gate holds futures SELLs below $68,900 until 2026-11-22, by
  design.
- **Trading path:** booking only, so no signal changes and no test window is cut. It needs
  a bot restart to take effect.

Tests 332/332.

---

## 2026-11-18 — feat(ops): scoring day runs each pre-registered test once, when due

`agents/scoring_day.py`, cron daily at 04:20 UTC. The scoring dates are months away and a chat
session does not last that long, so each test is scored by machine, on time and once. For
each test it checks a count or a date, both taken from the instruments themselves:
- H-SC2: 60 paired days.
- H-SC: 90 days and 300 picks.
- H-VR/H-BS: `run4b_eval.END`.
- H-DR: `hdr_eval.RETURN_BY`.
- H-VG: `veto_gate_eval.SCORE_BY`.
- H-FLP-C: 20 error-free flip events since run 4 started.

When a test is due, it runs that test's committed instrument, keeps the full output in
`data/scoring/`, and sends the tail to Telegram. The test is recorded in
`data/scoring_state.json` only after the instrument exited 0 and the message was sent. A
failure is reported and retried the next day. The runner computes no statistic and reads no
return; `--dry-run` lists what is due.

`scanner_eval.py --only hsc|hsc2`: H-SC2 falls due about a month before H-SC, and scoring it
must not print H-SC's figure early.

Dry run on the VPS: everything is "not yet", with live counts (1 paired day, 3 v2 picks,
0 flips). Tests 331/331.

---

## 2026-11-18 — prereg: run-4 part B on run 4's own cycles (H-VR, H-BS)

`docs/superpowers/specs/2026-11-18-run4b-prereg.md` and `scripts/run4b_eval.py`. Window: run 4's
first 60 days, scored on or after 2027-01-16 18:44:50 UTC with `live_ic` statistics. Written
with about a day in the window and nothing computed.

- **H-VR (`rel_ic_dir`):**
  - PASS needs both a positive gap to base (replicating H-V1) and a positive IC of its own.
  - H-V1 passed only by being less wrong than base; its own IC was +0.023.
  - Beating base alone is INCONCLUSIVE.
- **H-BS (basis direction):** two-sided, BULLISH / BEARISH / INCONCLUSIVE.
  - Basis has been disabled since 2026-10-15. H-F (history, bearish) and H-L1 (run 3 live,
    bullish) conflict.
  - A correction: the 2026-11-18 engine review called basis "read backwards". The condition
    does not score live, so that finding was stale.
- **Plan and dashboard:** the run-4 plan's candidates now point at these tests. The
  dashboard's progress meters gain "Perbaikan engine", due 16 Jan 2027.

Tests 330/330.

---

## 2026-11-18 — feat(run 4, part A): engine fixes, futures fee 0.05%, flip shadow; H-VG restarts

The owner moved run 4's decided items forward rather than wait for 2027-02-15. Every item
changes signals or booking, so this needs one bot restart. Each engine fix has a test that
failed first.

- **HTF conflict penalty applied last** (`signals/engine.py`, new checkpoint
  `htf_conflict_penalty`, `CONDITION_MAX` row 0/0). It used to hit whichever side led after
  6 of ~22 conditions. Measured on the test case: an uptrend with bearish market structure
  scored BUY −1.0 while a SELL fired at 7.0 unpenalised. It now lands on the side that leads
  once everything has scored.
- **Session bump at the bar's close hour.** `df.index` is the open time, so a 4h spot bar
  opened 04:00 (decided 08:01) took the Asia +0.5; it now takes 0. Futures 1h bars shift by
  one hour.
- **Macro-forced HOLD** clears `stop_loss`, `take_profit`, `tp2` and `confidence`.
- **`futures_fee_pct` 0.04 → 0.05** (Binance USD-M VIP0 taker).
- **Stop before flip** (`0cfcd0c`) and the **flip shadow** (`agents/flip_shadow.py`,
  `shadow_flip_opinions`, for H-FLP-C) ship with this. They were on develop only.
- **H-VG restarts** at the run-4 restart (prereg amendment). Its one-day-old window held 5
  opinions, none scored.
- The PR branch merges main into develop's line. Develop's CHANGELOG and tests were verified
  as supersets. The research scripts and results docs that were develop-only reach main too.

Tests 329/329.

---

## 2026-11-18 — docs(PAPER_RUN): engine review findings added to the run-4 plan

The owner asked whether the engine's logic is sound. A review of `signals/engine.py` found
these mechanics correct:
- SL/TP geometry: TP 3.75 ATR against SL ≤ 2.5 ATR, so R:R is at least 1.5;
- closed bars only;
- threshold layering;
- ablation rollback.

It found three fixable defects, all signal-changing, now run-4 items 4–6:
- the HTF conflict penalty is applied mid-scoring, to the side leading then;
- the session bump reads the bar's open hour (spot up to 4 h off);
- a macro-forced HOLD keeps its levels and confidence.

The known backwards basis reading stays a prereg candidate. No code changed. The engine's
problem is the lack of edge (STEP 1), not these bugs.

---

## 2026-11-18 — feat(dashboard): light / dark theme toggle

The owner asked to choose between light and dark. A button at the top right switches theme,
and the choice is kept per browser (`localStorage`, `dash-theme`). Dark stays the default,
since it is the owner's original pick.

- **Light tokens** (`:root[data-theme=light]`): paper `#F5F7FA`, surface white, ink `#1F2328`.
  Gain and loss are darkened (`#14935F` / `#D1293F`) to keep contrast on white. Chart lines
  are `#2F6FDB` / `#A86A12`, validated for colour-blind separation on white.
- **No flash:** a tiny script in `<head>` applies a saved theme before the stylesheet paints,
  so a light page does not flash dark on each 5-minute refresh.

Checked by screenshot (light, both main tabs). Tests 326/326.

---

## 2026-11-18 — feat(dashboard): reorganised around the owner's questions

The owner found the page confusing and asked for a revamp of the position, grouping, tabs and
design. The causes found on the live page:
- five unrelated cards with no grouping;
- running positions shown twice, under inconsistent account names;
- the question that matters, whether Claude beats random, buried at the bottom of a tab;
- nothing saying when any figure becomes a result.

The dark trading look stays (the owner's choice); the structure changes.

- **Tabs:** Ringkasan (default) | Pilih koin | Bot BTC | Sistem.
- **Scoreboard:** strategies are rows (Claude murni, Claude + engine, Acak) and account kinds
  are columns (futures, spot), so the random baseline sits directly under what it judges.
  Each Claude cell shows "vs acak", the gap to the random account in the same column. Bot BTC
  is its own group, with "BTC + saran Claude" shown against the bot. Every account appears,
  hybrid spot and Acak included.
- **"Kapan hasilnya bisa dipercaya?":** a day-count meter per running test (H-SC, H-SC2, H-DR,
  H-VG) with its scoring date. These are counts only (`test_progress`, v2 cycles for the
  scanner); no statistic is read.
- **Posisi berjalan:** one table grouped by account, with a P&L subtotal per account. The
  activity feed covers every account.
- **Pilih koin:** a coin × account matrix for this hour's picks, Claude's reasons, one balance
  chart per account kind with three lines (blue `#4C8DF6`, amber `#C0812A`, dashed gray for
  Acak; validated for colour-blind separation), and the latest closed positions across
  accounts.
- An open position in the random or hybrid book is priced from the pure arm's prices when its
  own cycle did not price that coin. Before this, the % column was empty.

Removed: `_cards`, `_open_all`, `_arms`, `_scanner_tab`, and the unused `_card`/`_events`.
Checked by screenshot at 1280 px and in a 390 px frame. Tests 326/326.

---

## 2026-11-18 — feat(scanner): prompt v2, ~55% cheaper, same model and cadence; H-SC/H-SC2 restart

The owner found the API cost high: about $36 a month for 48 Opus calls a day. They asked for a
better prompt while keeping Opus and the hourly cadence, without losing performance.

- **Input:** the same numbers as a CSV table (column names once) instead of indented JSON
  with every key repeated per coin, rounded to 2 decimals (funding 4, basis 3).
  `render_table()`; the stored `context` holds the rounded values plus `"prompt": "v2"`.
- **Reply:** only the coins picked LONG/SHORT, each with confidence and a reason. A coin left
  out, or `{}`, means NONE. About 72% of answers were NONE, and their reasons were never used.
- **Measured live on one bar (temporary DBs):** pure $0.0243 → $0.0099 (input 2,998 → 1,349
  tokens, output 614 → 225), hybrid $0.0269 → $0.0134. Both arms together go from about $36
  to about $17 a month.
- **Tests restart:** the H-SC prereg treats a new prompt as a new test, so H-SC and H-SC2 count
  only v2 cycles (`scanner_eval.load(prompt="v2")`). The demo books carry on. See the
  addendum in `2026-11-17-claude-scanner-prereg.md`.

Tests 326/326.

---

## 2026-11-18 — prereg: H-VG Claude veto gate (by episode); run-4 plan

The owner asked for improvement ideas and chose two.

- **H-VG** (`docs/superpowers/specs/2026-11-18-claude-veto-gate-prereg.md`,
  `scripts/veto_gate_eval.py`).
  - H-S passed by opinion, but its 20 AGREE opinions were four to six episodes. H-VG tests
    the gate itself: open only when Claude's opinion is not DISAGREE, with errors failing
    open.
  - The unit is the episode (same mode and direction, gap < 12h). The effect per episode is
    the gated trade minus the ungated trade, under the bot's own exits.
  - Window: opinions from 2026-11-17 00:00 to 2027-02-15. PASS needs a mean > 0 and a 90% CI
    above 0. It is INCONCLUSIVE below 30 episodes, below 10 episodes where the gate acted, or
    above 20% errors.
  - A PASS licenses only an owner decision; the run-3 rule that an LLM never gates a live
    trade stands until then. The instrument refuses to score before 2027-02-15.
  - It was written with 5 opinions in the window, counted only.
- **Run-4 plan** in `PAPER_RUN.md`. All trading-path changes ship in one restart, on or after
  2027-02-15:
  - decided: futures fee 0.04 → 0.05 (VIP0 taker), stop-before-flip booking, flip shadow;
  - candidates, each needing its own result or prereg: veto gate, L/S momentum, the
    `rel_ic_dir` bias rule, neutralising the bullish basis reading.

  Includes the scoring calendar. Verified while writing: the stop-before-flip fix can move
  signals, because the adaptive threshold's win rate counts WIN/LOSS and excludes FLIP.

Nothing is deployed; nothing changes on the VPS. Tests 326/326.

---

## 2026-11-17 — feat(ops): data-collection safety net, random book, H-DR prereg

The owner asked what to improve in the data collection. Four parts; none touches the BTC bot
or needs a restart.

- **Backups cover the scanner.** `deploy/backup_db.sh` copied only `signal_history.db`. Now
  it also copies `scanner.db`, `scanner_hybrid.db` and `scanner_random.db` (when present),
  as `<name>-YYYYMMDD.db`, with an integrity check and 30-day retention per prefix. The bot's
  copy keeps its `db-` name for `morning_check.sh`. Forward-only opinions cannot be
  regenerated, so before this a lost disk ended H-SC and H-SC2.
- **Alarm.** It had sent "nakhoda-alloc inactive" every 6 hours since that bot was removed
  on 2026-11-11, which is noise that hides real alerts. That check is gone from
  `agents/alarm.py` and `agents/ops_report.py`; `qa_knowledge.md` is updated to match. New
  checks:
  - each scanner arm: newest cycle more than 75 min old, or its last 3 cycles all errored.
    An arm that is not deployed is not an alarm; a missing pure DB is.
  - each backup prefix: newest copy more than 26 h old, or none at all.
  - the derivatives archive: no write in 26 h.

  H-SC turns INCONCLUSIVE when more than 20% of cycles error, so a silent outage can cost
  the whole window.
- **Random book** (`agents/scanner.py`, `data/scanner_random.db`). Each hour it deals the pure
  arm's LONG/SHORT picks (same count, sides and confidences) to random coins, seeded by the
  bar, and trades its own futures and spot books under the same rules. It asks no model and
  costs nothing. It is a design decision for reading the books, recorded in the H-SC prereg
  addendum; H-SC and H-SC2 are unchanged. The dashboard shows it beside the two Claude arms.
  The ask step moved into `_ask()`; behaviour is unchanged.
- **H-DR prereg + instrument.**
  - H-D was INCONCLUSIVE (ls_global pooled +0.047 [-0.060, +0.165]), so H-DR re-tests global
    L/S as momentum on hours H-D never saw: stamps from 2026-11-08, returns by 2027-02-06,
    8 alts plus BTC alone, H-D's statistics.
  - The power statement is written in advance.
  - `scripts/hdr_eval.py` refuses to score before 2027-02-06.
  - `archive_binance_derivs.py` gains ADA, LINK and AVAX. Additions are allowed by H-D, and
    H-D's six are unchanged.

  `docs/superpowers/specs/2026-11-17-derivs-replication-prereg.md`.

Same day, owner: "update juga untuk dashboardnya sama notif ke telegram".
- **Dashboard, Sistem tab**: one row per deployed scanner arm (age of newest cycle, or "error
  3x"), one per backup (bot BTC, Claude murni, Claude + engine, acak), and one for the
  derivatives archive. The rules are the alarm's own (`_side_conditions` calls
  `alarm.conditions`), so the page's health pill and Telegram never disagree.
- **Telegram, daily 03:30 report**: a "Scanner" section. Per arm it shows cycles, errors and
  picks in 24h, and each $1,000 book's realised balance with open and 24h-closed counts. New
  anomalies: an arm with no cycle in 24h, or more than 20% errored cycles, which is the share
  that turns H-SC/H-SC2 INCONCLUSIVE.

Tests 325/325 (new: random arm, alarm watch, H-DR window and verdicts, report + dashboard rows).

---

## 2026-11-17 — feat(dashboard): dark trading-app design (owner rejected the passbook)

Owner: "jelek banget"; asked, they chose a dark trading-app look and named the problems as
old-fashioned, colours, too much text and layout. Now: a top bar (brand, DEMO badge, health
pill linking to Sistem, time); one card per demo account with the balance, change and a
sparkline of its balance; below, "Posisi berjalan" across all books and a compact
"Aktivitas" feed; the detail tabs follow. Trading colour convention: green = LONG / gain, red =
SHORT / loss, as badges. Plus Jakarta Sans. Negative zero no longer printed. Checked by
screenshot on desktop and in a 390 px frame (two-column cards, scrolling tables). The passbook
version of the same day is replaced. Tests 321/321.

---

## 2026-11-17 — feat(dashboard): passbook design (owner asked for the frontend-design skill)

The page now reads like a bank passbook, the owner's own frame for demo money. Header rule
and "buku kas demo"; one status sentence; the hero "Uang demo, modal $1.000 per akun" draws
every account (BTC bot, BTC + Claude filter, scanner futures, scanner spot, and the hybrid arm
when present) as a bar growing right (gain) or left (loss) from one 1,000 USD line on a
shared scale, with the balance beside it; it replaces four identical cards. "Mutasi terakhir"
is a passbook ledger across the BTC bot and both scanner books: date, account, description,
amount, balance after the close, alternating tint rows (`usd_account` and `scan_book` now
record their entries). Palette: security-tint paper #EEF2EE, blue-black ink, stamp red for
losses, deep green for gains, BUY blue / SELL orange unchanged; dark mode is ink-blue, not
black. One typeface, Public Sans, 800 for balances. Middle-dot separators removed. Checked by
screenshot in light, dark and at phone width. Tests 321/321.

---

## 2026-11-16 — feat: hybrid scanner arm (H-SC2): Claude + the engine's score, concurrent

Pre-registered first (`2026-11-17-claude-scanner-hybrid-prereg.md`). The scanner process now
fetches the nine coins once per hour and asks Claude twice: the pure arm (unchanged prompt,
input, DB) and a hybrid arm whose input adds, per coin, the engine's futures-mode score on the
same closed 1h bar (`engine_buy_score`, `engine_sell_score`, `engine_threshold`,
`engine_signal`; `generate_signals` on the coin's last 499 perp bars with live S/R and 4h/1d HTF
from its own klines, no market-structure inputs). The hybrid prompt says the engine's altcoin
record is poor. Own DB `data/scanner_hybrid.db` with its own futures and spot demo books; cost
logged as `scanner_hybrid` (about +$17/month). A hybrid failure never costs the pure arm.
`scanner_eval.py --hybrid-db` scores H-SC2: hybrid minus pure per paired day, 60 paired days.
Dashboard: "Claude murni vs Claude + skor engine" in the scanner tab. Measured on the VPS from
`/tmp`: engine for nine coins 4.1 s, peak RSS 144 MB. Cron unchanged. Tests 321/321.

---

## 2026-11-16 — feat: scanner paper book (design decision for data, not a test)

Owner: "kenapa tidak dicoba sekalian, ini hanya uang demo". Every LONG/SHORT scanner pick
now opens a demo position in `scan_positions` (`data/scanner.db`): one per coin (a pick for a
held coin is ignored, opposite or not), entry at the bar close, stop 1.5 x ATR(1h), target
3 x ATR, closed at the close 24h after entry, a bar touching both counted as the stop,
0.20pp round trip, on a 1,000 USD demo account (each position 10% of realised equity, opened
only if free cash covers it). `run_once` walks open positions through the newly
closed bars before asking, and opens after storing the picks; a book failure is logged and
never costs a scan. The model never sees the book, so H-SC is unchanged (prereg addendum).
Fourth book (owner): "Claude pilih koin, spot", an independent book in `scan_positions`
(`book = 'spot'`): every LONG pick opens a spot position (SHORT skipped, spot cannot short),
with its own 1,000 USD, its own one-position-per-coin slots and exits, 0.30pp round trip
(futures 0.20pp). Same picks, one model call, no extra cost. A first draft derived it from
the futures book's LONG positions and so missed a LONG pick on a coin held SHORT in futures;
replaced before merge at the owner's request.
Dashboard also rewritten in plain language (owner: "masih bingung"): one status line, money
cards, an activity feed in sentences, LONG ↑ / SHORT ↓, "kena stop/target", technical detail
folded away, a glossary.
Third book (owner): "BTC + filter Claude", the same BTC positions with Claude's entry opinion
as a veto (`dashboard.claude_filter`): DISAGREE dropped, AGREE / no opinion / errored kept, as
a fail-open gate would. Display only. Live at the time: 1,010.87 USD (+1.09%) vs 1,001.81
unfiltered; 5 kept (+10.84 pp), 11 dropped (-8.99 pp). All 16 were already read when H-S was
scored (in-sample), so the panel counts positions opened from 2026-11-16 20:00 UTC separately
as fresh evidence; it also says a vetoed slot could have gone to another signal.
The BTC bot is also shown as a 1,000 USD account (owner's choice: the scanner's rule), display
only: its run-3 positions, spot and futures in one account, each sized at 10% of realised
equity when it opened (`dashboard.usd_account`). Live at the time: 1,001.81 USD (+0.18%), 16
closed positions. The bot, its sizing and its percent P&L are unchanged.
Dashboard in tabs (owner: "urutannya kacau, gunakan tab"): status, health and a two-book
summary stay on top; below, tabs "Scanner 9 koin" (demo account, open positions, nine coins,
account history, H-SC progress), "Bot BTC" (distance to signal, positions, market, macro,
gates, Claude's BTC opinions) and "Sistem & biaya". The chosen tab survives the 5-minute
reload (URL hash, then localStorage), arrow keys move between tabs. Earlier draft, same day:
it opened with "Dua buku" (BTC bot in pp beside the
scanner account's equity, realised, floating, free cash), then "Sembilan koin" (price,
1h/24h/7d return, vs universe, funding, OI, L/S, Claude's latest pick and reason, the demo
position per coin, all from the context Claude saw), then the demo account (stats, open
positions with size and floating USD, equity curve, recent closes); the BTC sections follow,
headed "Bot BTC". Separate from `paper_positions`: the BTC bot and its hypotheses are
untouched. One test (320/320).

---

## 2026-11-17 — feat: dashboard redesign, more information (owner: "jelek sekali, lengkapi")

`agents/dashboard.py` rewritten around one question per section. Opens with a plain-words
verdict ("Semua berjalan normal." or the list of what needs a look) and a status strip
(bot uptime, Q&A, cycle age, futures data, RAM, disk, backup age, log errors). Hero: BUY and
SELL score against the threshold per mode, with a sentence saying why nothing fired, plus 72h
score charts. Added: book statistics since the run started (profit factor, drawdown, average
win/loss, hold time, outcomes), P&L curves from zero, BTC 7-day price with entries and exits,
the market fields the engine read (funding, basis, L/S, OI, taker, F&G, RSI, EMA200 distance,
HTF, DXY, S&P, VIX, gold, BTC.D, stablecoins, news), the score reasons, the macro agenda with
countdown (flags the 2h close window), gate blocks 24h/7d, Claude 7-day verdict counts,
run facts (start, futures restart, running commit vs run commit). Colour encodes direction
(BUY blue, SELL orange, validated for colour-vision deficiency in light and dark), charts have
a hover crosshair, Barlow / Barlow Condensed type, responsive to phone width. Still read-only,
localhost-only, no trading-path import. Test updated (319/319).

---

## 2026-11-17 — feat: read-only VPS dashboard (not deployed)

`agents/dashboard.py`, standard library only, bound to 127.0.0.1:8080 and reached through an
SSH tunnel (`ssh -N -L 8080:localhost:8080 dmonk@<vps>`). One page, reloads every 5 minutes:
services, last-cycle age, blind futures cycles, RAM, disk, DB size, latest backup; last cycle
per mode (score vs threshold, funding, basis); open positions with their raw move; cumulative
closed P&L per mode (inline SVG); recent closes; gate blocks over 24h; latest Claude entry,
exit and flip opinions; the scanner's newest picks and its progress toward H-SC's 90 days /
300 picks; LLM cost (same figures as the ops report). Every DB is opened `mode=ro`, a failing
panel shows an error box instead of blanking the page, nothing from the trading path is
imported, so it restarts no window. User unit `deploy/spotsignal-dash.service` (150 MB cap).
Rendered once on the VPS from `/tmp` against the live DB. One test (319/319).

---

## 2026-11-17 — feat: Claude multi-coin scanner (H-SC), log-only, not deployed

Pre-registered first (`2026-11-17-claude-scanner-prereg.md`, `72b218e`). `agents/scanner.py`:
once an hour (cron `:05`) Claude Opus 5.5 gets numbers only for nine USD-M perps (BTC, ETH,
SOL, BNB, XRP, DOGE, ADA, LINK, AVAX: returns, ATR, volume, EMA50/200, 24h range, funding,
basis, OI change, L/S, taker ratio, return vs universe) on closed 1h bars and answers
LONG/SHORT/NONE per coin. Stored in its own `data/scanner.db` (exact prompt kept per cycle,
one row per bar, a model failure is an error row); cost into `data/llm_usage.jsonl` so the
ops report's budget counts it. Separate process: run_bot and the trading path never import
it, so deploying it restarts no window. `scripts/scanner_eval.py` scores H-SC: excess return
vs the universe mean in the chosen direction, day as the unit, 7-day block bootstrap,
PASS needs 90 days and 300 picks. Three tests (318/318). Smoke on the VPS from `/tmp` (bot,
repo and DB untouched): all nine coins and every field fetched; one real call, 7.8 s,
2,994 in / 558 out tokens, $0.023 (about $17/month hourly, half the prereg's estimate).

---

## 2026-11-17 — results: H-FLP INCONCLUSIVE (flip too rare to test); flip shadow built, not deployed

`docs/superpowers/specs/2026-11-16-futures-flip-results.md`. Scored once from `165d34b`.
Fidelity 8/10, identity 0 differences. Arm D had **2 flips** in 4.5 years of ETH/BNB/XRP/LINK
(30 required) and Arm C had 0 on BTC: only 2.7% of signals have an opposite one within 72
bars, and none of 372 BTC trades saw one during its hold. Arm D pooled mean monthly diff
-0.023pp, CI [-0.068, +0.015], ahead in 0/4 assets. The instrument printed FAIL because
`verdict()` tests the sign before the flip count; the prereg's Inert clause makes it
INCONCLUSIVE, which is what is reported (instrument not edited after the run). The live flip
stays; nothing licensed. Also committed, **not deployed** (touches `run_bot.py`, restart needs
the owner's go): `agents/flip_shadow.py` (FLIP/HOLD opinion before the close, background
thread, logged only), table `shadow_flip_opinions` + `history.log_flip_opinion`, the
`run_bot.py` hook, `scripts/flip_shadow_eval.py` (H-FLP-C scorer, 20 events minimum). Tests
315/315.

---

## 2026-11-16 — feat: flip_at simulator knob and the H-FLP instrument (not yet run)

`backtest._simulate_forward` gains `exit_params["flip_at"]` (default absent = off): a position
still open after bar `flip_at`'s own stop/target/trail checks is closed at that bar's close,
outcome `FLIP`, priced by `_net_pnl`. Identity check against the pre-knob simulator, 18,900
simulations (BUY and SELL, three `exit_params`), 0 differences
(`2026-11-16-futures-flip-run/identity.txt`). `scripts/flip_ic.py` scores every bar once and
replays the same signal stream under the live flip and under flip-off, compared by calendar
month; includes the fidelity check against the live book. Three tests added (312/312). Default-off
research plumbing: no live code, config or trading change; `backtest.py` shows in the PAPER_RUN
diff check.

---

## 2026-11-16 — docs: pre-registration H-FLP (futures close-and-flip), with a Claude arm

`docs/superpowers/specs/2026-11-16-futures-flip-prereg.md`, written before any figure or
instrument. One candidate, **flip off** (an opposite signal is skipped while a position
is open, as same-direction ones already are), parameter-free. Baseline = the live flip,
which the replay never modelled: needs a default-off `exit_params["flip_at"]` in
`_simulate_forward` plus a flip-aware sequencer. Arms: BTC primary/confirmation (guard) and
ETH, BNB, XRP, LINK 2022-2026 (fresh); monthly-sum criterion with a month-block CI;
fidelity vs the 10 run-3 live positions as a discard. States that only #15 and #16 are
genuine flip decisions (#14 was a stop breach mislabelled). Claude arm: log-only forward
`FLIP`/`HOLD` shadow (not backtestable, training-data contamination), scoring pre-registered
at >=20 events (about 6 months). No code, config or trading change yet.

---

## 2026-11-16 — results: H-V1 rel_ic_dir PASS, H-S PASS (thin), H-X INCONCLUSIVE, H-V2 descriptive

`docs/superpowers/specs/2026-11-16-run3-futures-results.md`, scored after the futures
gate (2026-11-16 00:00 UTC) from a fresh VPS snapshot. H-V1: `rel_ic_dir` +0.126
[+0.046, +0.211] PASS, `rel_engine_dir` -0.090 FAIL; the passing variant's own IC is +0.023
(CI spans 0), so "less wrong than base", not predictive. H-V2: 7 trades per book,
descriptive, fidelity 5/10 unmatched annotated (3 flip artefacts under the 11-10 amendment,
2 macro-close by my reading, stated in the doc). H-S: +3.206pp [+2.015, +4.425] PASS by the
registered rule, but the 20 AGREE opinions are about 4-6 episodes and the 24h descriptive
statistic does not show it. H-X: 12 positions, +0.761pp [-0.577, +1.916] INCONCLUSIVE.
Descriptive follow-up `scripts/shadow_cluster.py`: with episodes as the unit the H-S CI lower
bound is -0.004 to +0.36 (not +2.02), dropping one episode cuts +3.2 to +0.5, and within one
episode AGREE vs DISAGREE is +0.11pp (p 0.36); the pooled gap is partly shorts-in-a-drop vs
longs. Verdict unchanged. No config or live code change; `rel_ic_dir` and a Claude veto gate become run-4 backlog
candidates needing their own pre-registrations.

---

## 2026-11-10 — docs: pre-registration H-TRL (futures trail)

`docs/superpowers/specs/2026-11-10-futures-trail-prereg.md`, written before any figure.
One candidate, `trailing_atr_factor` 2.5 (live 3.5), through the simulator's existing
`exit_params`. Same arms, criteria and discard rules as H-TPF. The prereg states that the
prior is against it (the 10-09 test and its monotone grid favoured a wider trail) and
that the live give-back observation is n=7. A profit-lock trail is deferred. No
instrument yet, no result, no config or trading change.

---

## 2026-11-10 — docs: run-3 prereg amendment, H-V2 fidelity may annotate flip artefacts

`2026-10-09-run3-prereg.md`. Two of seven futures positions (#15, #16) are unmatched in
the H-V2 replay because it has no close-and-flip and applies a cooldown live did not.
New annotation category with two explicit tests and a one-third cap. Written after a
descriptive look at the books, which the amendment discloses. No criterion, code or
config change.

---

## 2026-11-15 — results: H-RGL and H-D, both INCONCLUSIVE

The two run-3 hypotheses already due. H-RGL: 6 regime-blocked spot BUYs at -1.066pp vs
random bearish-regime -1.060pp, 90% CI on the blocked arm [-1.79, -0.15]; the gate neither
visibly helps nor hurts. H-D: `ls_global` pooled IC +0.047 [-0.060, +0.165] over 5 alts
(INCONCLUSIVE), other stats no lead; BTC alone +0.282 is a lead, not a criterion. Futures
hypotheses (H-V1, H-V2 futures, H-S, H-X) wait for 2026-11-16. Nothing changes in config
or code. `docs/superpowers/specs/2026-11-15-run3-due-results.md`.

---

## 2026-11-12 — chore(scripts): Arm C recordings are cached on disk

`scripts/trail_futures_ic.py::record_window` (used by `trail_futures_ic.py` and
`lock_futures_ic.py`) now caches each window's recorded signals in `data/cache/armc/`,
keyed by the window and a hash of `backtest.py`, `config.py`, `signals/`, `trading/` and
`tp1_futures_ic.py`, so a changed engine, simulator or config re-records instead of
reusing. Windows ending in the future are never cached, and a damaged cache file is
re-recorded. Every exit test used to replay the same two multi-year backtests (about 50
minutes) for the same 625 + 178 signals; later runs reuse them. Speed only, no computed
value changes. `scripts/tp1_futures_ic.py` (H-TPF's scored instrument) is untouched. The
cache is empty until the next run fills it. One new test (309/309).

---

## 2026-11-12 — results: H-PLK FAIL (futures breakeven lock)

Scored from `08327fb`, smoke at `50a9ed0`; a first run was stopped by hand before any
verdict (archived). Arm A 6/10 cells, pooled +0.003pp; Arm B 7/20, -0.015pp; Arm C
-0.020 / -0.011pp, SELL -0.040pp. Effect near zero, not harmful: the lock arms on ~38% of
entries but only ~10% exit at the floor, and give-back is unchanged (3.84 to 3.81pp).
Nothing changes in config or live code; the `be_lock_r` knob stays, default off. With
H-TPF and H-TRL this closes the exit-side candidates.
`docs/superpowers/specs/2026-11-11-futures-profit-lock-results.md`.

---

## 2026-11-11 — feat: be_lock_r simulator knob and the H-PLK instrument (not yet run)

`backtest._simulate_forward` gains `exit_params["be_lock_r"]` (default absent = off): a
bar's close favourable by that multiple of the initial stop distance raises the trail to
entry from the NEXT bar, one-way, either direction. With the knob absent the output is
identical to before (0 differences over 18,900 simulated entries; check kept in
`2026-11-11-futures-profit-lock-run/`). `scripts/lock_futures_ic.py` is the H-PLK
instrument, built on H-TPF's and H-TRL's helpers. The prereg gains a same-day amendment
narrowing where the identity is shown. Three new tests (308/308). `backtest.py` shows in
the PAPER_RUN trading-path diff check; it is default-off research plumbing and
`trading/paper.py` is untouched. No config or live-code change.

---

## 2026-11-11 — docs: pre-registration H-PLK (futures breakeven lock)

`docs/superpowers/specs/2026-11-11-futures-profit-lock-prereg.md`, written before any
figure. One candidate: after a close favourable by 1.0R (R = the position's stop
distance) the trail is raised to entry, effective the next bar; nothing else changes.
Same arms, criteria and discard rules as H-TPF and H-TRL, plus an identity check that the
new default-off simulator knob (`exit_params["be_lock_r"]`) leaves the current output
byte-identical. The prereg states the prior is against it. No knob, no instrument, no
result, no config or live-code change yet.

---

## 2026-11-11 — results: H-TRL FAIL (futures trail width)

Instrument `scripts/trail_futures_ic.py` (`69025ee`), scored after its smoke commit and a
retry fix (`fcff53d`) following two network-failed attempts (archived). Arm A 2/10 cells,
pooled -0.148pp; Arm B 3/20, -0.271pp; Arm C -0.228 / -0.098pp, BUY -0.169, SELL -0.235.
A 2.5 trail gives back less (3.84 -> 3.29pp) and earns less. Nothing changes in config or
trading. `docs/superpowers/specs/2026-11-10-futures-trail-results.md`.

---

## 2026-11-11 — chore: nakhoda-alloc removed from the VPS; morning_check and docs follow

The owner had `nakhoda-alloc` (service, user unit and `~/playground/Nakhoda`) removed from
the VPS. `scripts/morning_check.sh` drops the allocbot service and journal checks (they
would have read "needs checking" every morning, and its "daily decision" check was
already a likely false alarm). `PAPER_RUN.md` records the removal and marks its two-bot
text as history; the CLAUDE.md banner says the second bot is gone. No signal, gate,
config or trading change. The morning check ran clean against the VPS afterwards.

---

## 2026-11-10 — results: H-TPF FAIL (futures TP1 distance)

Instrument `scripts/tp1_futures_ic.py` (`7b62ece`), scored run after its smoke commit.
Arm A 2/10 cells, pooled -0.072pp; Arm B 9/20, -0.113pp; Arm C +0.012 / +0.048pp, SELL
-0.013pp. A nearer TP1 is hit 16% -> 45% of the time and loses money. Nothing changes in
config or trading. `docs/superpowers/specs/2026-11-10-futures-tp1-results.md`.

---

## 2026-11-10 — docs: pre-registration H-TPF (futures TP1 distance)

`docs/superpowers/specs/2026-11-10-futures-tp1-prereg.md`, written before any figure.
Prompted by 0 of 7 closed run-3 futures positions reaching TP1. One candidate (TP1 at
1.0 × stop distance, applied at open), arms A/B synthetic and C engine-entry guard,
criteria and discard rules fixed. The trail is explicitly not tested. No instrument yet,
so no result and no change to config or trading.

---

## 2026-11-10 — fix(run_bot): futures stops are checked before a flip closes the opposite position

Phase 3's flip block closed the opposite position before the end-of-cycle
`check_and_close_positions` ran, so a position already through its stop was booked as
FLIP instead of LOSS. Seen on #14 (2026-11-08 22:01): SL 75,281, price 74,136, labelled
FLIP −2.56%. The stop check now runs first, when an opposite position is open, and its
closes go to `phase3_closed` (so they still reach the Telegram close card).

- **Fill price and P&L are unchanged**: both paths close at the current price. This fixes
  the outcome label, and with it every FLIP-vs-LOSS statistic.
- **Behaviour change to note:** a position stopped this way is gone before the flip logic
  runs, so the new signal opens through the first-entry gates, not the flip gates
  (`flip_unprofitable` and the other `flip_*` blocks). On #14 the SELL at 22:01 would have
  been considered as a first entry instead of being blocked.
- A recorded fix, not a test result; no profit claim. Trading path (`run_bot.py`) touched,
  so this belongs to the next deploy of `main` and the owner decides whether it restarts
  the futures window.
- Test: `test_futures_stops_are_checked_before_the_flip_closes_the_opposite_position`
  (304/304 pass).

---

## 2026-10-17 — docs: PAPER_RUN futures veto restart

Deployed `d1d490b` to the VPS at 14:39:46 UTC. Manifest `futures_restart_at` moved to it;
futures-scored hypotheses' day 30 is now 2026-11-16. First cycle at 15:01 clean.

---

## 2026-10-17 — feat(config): futures runs without the three anti-chase vetoes (design decision)

Owner design decision for data yield, not a test result. `config.VETOES_DISABLED["futures"]`
now matches spot: `no_chase`, `anti_fomo` and `entry_wick` off; `counter_trend` (H-CT)
and `short_term` stay on.

- **Why:** since the 2026-10-14 futures restart the bot fired 0 futures signals. Of 10
  cycles over threshold, 5 SELLs died on counter_trend, 4 BUYs on no_chase (price
  +0.9 to +1.8×ATR above VWAP) and 1 on short_term. Recomputed on the closed 1H bars, 3 of
  those 4 BUYs pass every later engine veto with no_chase off; anti_fomo would have
  stopped the fourth, which is why futures takes the whole spot set rather than no_chase
  alone.
- **Evidence:** none for futures, either way. H-B (2026-09-24) measured spot 4h only and
  found no evidence the three vetoes pay. Futures has no Phase 3 `breakout_chase`, so it
  now runs with no chase limit at all.
- `backtest.py` and the variant books read the same config, so replay follows.
- New test `test_futures_default_runs_without_no_chase`; Q&A knowledge corrected (it still
  described all five vetoes as active, stale for spot since 10-09).
- Recorded as the 2026-10-17 amendment to `2026-10-09-run3-prereg.md`: the futures-scored
  hypotheses (H-V1, H-V2 futures, H-S, H-X) restart at the deploy via
  `futures_restart_at`; spot, H-L, H-B, H-D and H-RGL keep their windows.

---

## 2026-10-15 — fix(scripts): run-3 scoring rehearsal; H-V2 spot fidelity counted no positions

Rehearsed scoring day without computing any hypothesis figure: health on a pulled DB,
then every scorer end to end on blinded inputs (permuted DB fields, random-walk and
bootstrapped prices, synthetic perp klines). All nine paths ran.

- **Fixed `scripts/variant_books.py`:** `pyramid_entry` is the pyramid level (1 = initial
  spot entry), so `if not pyr` excluded every spot entry and H-V2 spot fidelity read
  "0/0" and always held. Only level > 1 is now a pyramid (`split_live`, new test).
- `score_run3.py` now warns that H-L is read from `H-L.txt`, not from the H-L lines
  `H-V1.txt` also prints on the futures window.
- Recorded as the third 2026-10-15 amendment to `2026-10-09-run3-prereg.md`.

---

## 2026-10-14 — docs: H-RT results — range-top spot BUYs INCONCLUSIVE, nothing changes

Scored as pre-registered (`2026-10-14-range-top-results.md`, instrument
`scripts/range_top_ic.py`). Fidelity passed: H-SR's kept arm reproduced exactly (347 /
43). H-RT1: range-top trades worse in both windows (+0.19pp [−0.73, +1.15], +0.96pp
[−1.17, +3.16]), intervals span zero, so INCONCLUSIVE. H-RT2: 6 trades in 8 years, so
INCONCLUSIVE. 61% of kept spot entries are range-top: the engine buys there by
construction, and a gate would remove most entries. TP1 is hit on only 8–21% of spot
trades in every arm, noted as an untested exit question.

---

## 2026-10-14 — docs: H-RT pre-registered — do spot BUYs at the top of their range lose?

Run 3's three spot losses (#5–#7, Oct 11–14) all bought the upper 72–90% of a 72h chop
range on a "BB squeeze" breakout coil, with TP1 above the range's high. Three trades in
one week are a lead, not a finding, so the question is pre-registered before any figure
(`2026-10-14-range-top-prereg.md`): H-RT1 (range position ≥ 0.70) and H-RT2 (+ squeeze +
volume < 0.7×) within H-SR's `kept` universe, on Nakhoda's OKX cache, which ends before
those trades. Fidelity check: reproduce H-SR's kept arm exactly. Nothing changes live.

---

## 2026-10-15 — docs: H-TP results — nearer spot TP1 INCONCLUSIVE, nothing changes

Scored as pre-registered (`2026-10-15-tp1-distance-results.md`, instrument
`scripts/tp1_ic.py`). Fidelity passed: H-SR's kept arm was reproduced exactly.

- **Synthetic entries both pass.** A (2024–25): 9/10 cells, +0.0995pp per entry.
  B (09-21 grid): 18/20 cells, +0.1025pp. TP1 hit rate ~13% → 32%.
- **Engine entries (the guard) are negative in both windows:** −0.02pp (n=347) and
  −0.08pp (n=43). That makes the verdict INCONCLUSIVE.
- **Reading:** a nearer TP1 helps on price itself, but not on the range-top breakout
  entries this engine takes, whose winners run.
- **Outcome:** spot TP1 stays at 2.5R. Recorded as a lead in the run-4 backlog, tied to
  H-B.

---

## 2026-10-15 — docs: H-TP pre-registered — is spot's TP1 too far away?

Spot TP1 sits at +3.75 ATR and was hit on only 8–21% of spot trades in H-RT's
descriptives, while mean best excursion was 1.9–2.3 ATR. The question is pre-registered
before any figure (`2026-10-15-tp1-distance-prereg.md`).

- **One candidate:** TP1 at 1.5 × risk (+2.25 ATR), TP2 at twice that.
- **Applied at open**, like futures' exit geometry, so entries and the R:R veto are
  untouched.
- **Paired test on three arms, all of which must hold:**
  - A: synthetic entries on fresh 2024–2025 data, ≥ 8 of 10 cells, ≥ +0.05pp per entry;
  - B: the 09-21 grid, ≥ 16 of 20 cells, ≥ +0.05pp;
  - C: engine entries, disclosed as contaminated, so a guard only.
- No R-multiple sweep. Nothing changes live.

---

## 2026-10-15 — feat: clearer Telegram cards in Indonesian; shadow agents on Claude only

**Telegram (notifier only).** The owner found the hourly card too terse ("⏸ SPOT 4H ·
HOLD · bearish 6.00 · BUY-only"). Every card is now in Indonesian, and the hourly one
gives each mode a short block:
- what it decided (TAHAN / SINYAL BUY / DIBLOKIR);
- both scores against the bar, with how much is missing (`kurang 0.66`);
- one sentence on why ("Pasar condong turun; spot hanya bisa beli, jadi menunggu.");
- one context line: trend for spot, funding / L/S / OI for futures.

Open positions show the move since entry at this cycle's price, and a first entry is no
longer labelled "pyr1". Open, close, TP1, macro-banner and circuit-breaker messages are
translated, and the close card's total reads "Total semua trade". Setup, sizing and top
reasons still appear only for a signal that can open. A HOLD card is ~10 lines.

**Shadow agents: Claude only.** `SHADOW_PROVIDERS` now defaults to `anthropic`. The
DeepSeek adapter stays, so `SHADOW_PROVIDERS=anthropic,deepseek` brings it back.
Prereg amendment: H-S/H-X score Claude only, and DeepSeek's earlier opinions are
descriptive.

Tests: the Telegram format tests now assert the Indonesian text, and two were added
(`test_tg_a_hold_cycle_explains_each_mode_in_a_short_block`,
`test_shadow_agents_default_to_claude_only`). Suite 301/301.

---

## 2026-10-15 — fix: futures basis + taker pruned; FLIP/BREAKER priced with costs (mid-run)

Correctness fixes from the run-4 backlog, shipped mid-run by owner decision. They are
not a profit claim. Amendment in `2026-10-09-run3-prereg.md`.

- **Basis and taker leave the active set** (`DISABLED_CONDITIONS = {"basis", "taker"}`).
  Basis reads backwards (H-F/H-F2) and taker carries nothing (H-F). Basis gets its own
  `_mark('basis')` checkpoint and `CONDITION_MAX` row (0.00, 0.50); `market_structure`
  drops to (3.00, 4.75). Both are futures-only: **spot's 22.50 ceiling and 4.30 threshold
  do not move.** Futures: 26.50 → 25.00, threshold 5.20 → 4.91, band 3.77–7.55.
- **A disabled condition's reasons are dropped with its score**, so Telegram and the
  shadow agents no longer read "✓ Taker ratio …" for a condition that scored nothing.
- **FLIP and BREAKER_CLOSE P&L go through `_calc_pnl`**: costs deducted and a taken TP1
  blended in, like every other close. BREAKER also covers spot, but only below 50%
  combined equity.
- **`score_run3.py` reads `futures_restart_at`** from the manifest. H-V1, H-V2 futures,
  H-S and H-X count from it and wait 30 days. H-L, H-V2 spot, H-B, H-D and H-RGL keep
  their windows.
- The Q&A bot's knowledge says basis and taker are logged, not scored.

Tests (written first, failing): `test_basis_and_taker_are_pruned_from_futures_and_spot_is_untouched`,
`test_basis_has_its_own_checkpoint_and_a_disabled_condition_leaves_no_reason`,
`test_flip_and_breaker_pnl_carry_execution_costs`,
`test_score_run3_scores_futures_hypotheses_from_the_futures_restart`. Suite 300/300. A
live local cycle gave spot HOLD at threshold 4.30, and futures basis/taker
contributions (0, 0) with no reason line.

---

## 2026-10-14 — fix: FLIP and BREAKER_CLOSE now reach the Telegram close card

Both close a position inside `run_cycle` itself rather than through
`check_and_close_positions`, so they never joined `all_closed` and the owner was never
told a futures position had flipped or a breaker had force-closed everything. They now
append to `phase3_closed`, which feeds the Phase 4 close card. Notification only: the
close itself, its P&L and every trading decision are unchanged, and nothing in
`signals/`, `trading/`, `config.py` or `backtest.py` moved, so this can ship mid-run
without restarting run 3's window. Test: `test_every_phase3_close_reaches_the_close_card`
(fails without the fix). Found while doing it: both closes record P&L without execution
costs. That changes recorded P&L and the breaker, so it goes to the run-4 backlog.

---

## 2026-10-10 — docs: run-4 backlog — today's findings

Added: FLIP/BREAKER_CLOSE send no Telegram close (correctness, Phase 3 so run 4);
`psy_sl_first`'s fixed $1,000 step; spot `sr_first` as a data-yield candidate (H-SR
INCONCLUSIVE, ~+1–1.5 BTC trades/month, not worth a run-3 restart); `psy_sl_first` stays;
H-RGL pending 2026-11-11.

---

## 2026-10-10 — docs: H-SR / H-PSY results — both spot gates INCONCLUSIVE, both stay

Scored as pre-registered (`2026-10-10-sr-psy-gates-results.md`). `sr_first`: primary
kept − only +0.26pp [−0.53, +1.08]; confirmation flips (n=12, only +1.02 vs kept −0.52).
`psy_sl_first`: primary +0.32pp [−0.69, +1.34], blocked BUYs no better than random;
confirmation n=6. Neither fails overall, so both stay. Removing `sr_first` would add
~50% spot entries and remains an owner data-yield decision (restarts run 3's window).

---

## 2026-10-11 — fix: Telegram message format (notifier + agents only)

An audit of every message the system sends, rendered from the test fixtures. Nothing in
`signals/`, `trading/`, `config.py`, `backtest.py` or `run_bot.py` changed.

- **Truncation could get a message rejected.** `ops_report.render` and
  `qa_bot.render_status` cut at `text[:3999] + "…"`, which can end inside an entity
  (`…harga &a…`) or a tag, or leave `<i>` open; Telegram answers 400 and the whole
  message is lost. New `ops_report.fit_html` cuts, drops a partial entity/tag and closes
  open tags. The Q&A answer escaped AFTER cutting to 3,800 characters, so `&` and quotes
  could push it past the limit; it now escapes first, fits, and keeps its model/quota
  footer.
- **No more "None".** `siklus terakhir None jam lalu` → `tidak ada siklus tercatat di
  cycle_log`; `terbaru: None` → `terbaru: tidak ada`; `/status` `terakhir None jam lalu`
  → `terakhir tidak diketahui`, and `0.15 jam lalu` → `9 menit lalu` under two hours.
- **Consistent numbers and dates.** Thresholds print with two decimals everywhere
  (`spot 4.7` sat under `HOLD 2.00/4.70`); the daily report header reads `2026-11-05`,
  not `20261105`; `/status` open positions no longer show ISO `T` timestamps.
- **Hourly card:** a low-confidence BUY/SELL read `BUY WEAK 4.50 — below the bar` next
  to lines saying `bar 4.30`. It now shows the bar it cleared and names what refused
  it: `· bar 4.30 — confidence too low, no position will open`.
- **Close card:** coloured by result, not side (`🔴 FUTURES SELL +3.10%` read as a
  loss); a TP1-only update is headed `Partial take-profit`, not `Position closed`.
- **`send_signal_alert` no longer raises.** A formatter error propagated into
  run_bot's Phase 4 and skipped the position-open/close messages queued behind the
  hourly card; it now logs and returns 0.

Section 44, 7 tests. 295/295 pass. Takes effect on `spotsignal` restart (notifier) and
`spotsignal-qa` restart (Q&A); the cron-run report picks it up on its next run.

---

## 2026-10-10 — feat: pre-register H-SR and H-PSY, the spot S/R and psychology-SL gates

- **`docs/superpowers/specs/2026-10-10-sr-psy-gates-prereg.md`**: `sr_first` and
  `psy_sl_first` had never been tested on spot, and refused 3 of the 6 NORMAL+ spot BUYs
  on 2026-10-10. Same design as H-RG (kept − only_G, random arm where G's condition
  holds, two windows, power guards), but scored as live through
  `backtest._score_candle`: H-RG's harness passed `sr=None`, so `sr_first` could not fire
  there. The $1,000 psychology step stays for BTC and scales with price elsewhere.
- **`scripts/spot_gates_ic.py`**, committed before the smoke (`571b024`). Smoke, BTC 400
  candles: `sr_first` fires on 3 of 6 BUYs, 0 BTC psychology mismatches. 2 tests;
  288/288 pass.

---

## 2026-10-10 — feat: Q&A facts list each gate block, one row per signal

The Q&A bot could say "regime_bearish 2, sr_first 2" but not which gate refused the
16:01 signal. `build_facts` now adds `recent_blocks`: the last 24h of `signal_blocks`
(stale_cache excluded, max 40), each with that hour's threshold and price from
`cycle_log`, strength/threshold ratio, confidence and `run_bot._block`'s own text as
`detail`. `qa_knowledge.md` explains it, including that only the FIRST failing gate is
recorded. ~1k extra characters of facts. 286/286 pass.

---

## 2026-10-10 — feat: pre-register H-RGL, the live regime gate priced against chance

- **`docs/superpowers/specs/2026-10-10-regime-live-prereg.md`**: the spot BUYs that
  `regime_bearish` blocks live (run 3, start → day 30), priced through the live spot
  exit, against random bearish-regime bars. SUPPORTS / CONTRADICTS / INCONCLUSIVE, power
  guard n ≥ 10, discard above 10% replay mismatch. Scored from 2026-11-11 (day 30 + 72h
  hold). Neither verdict changes the gate during run 3.
- **`scripts/regime_live_ic.py`**: refuses before 2026-11-11 except `--smoke` (counts
  only). Committed before the smoke run (`96f5921`).
- **Amendment after the smoke (counts only):** 3 of the window's 4 bearish bars were
  blocked ones, so the random arm now draws only unblocked bearish bars, with a pool
  guard. The smoke also caught a pool off by one bar, fixed before any outcome existed.
- `score_run3.py` prints the H-RGL command. 4 tests; 286/286 pass.

---

## 2026-10-10 — fix: Q&A bot misread three facts about the 0-position spot day

Asked "should there have been a position?", the Q&A bot named `stale_cache` and
`regime_bearish` as suspect causes and reported a missing backup. Checked on the VPS,
none of the three held up:

- **Fix: false "backup hari ini tidak ada" between 00:00 and 03:00 UTC.**
  `ops_report.anomalies` demanded today's `db-YYYYMMDD.db` from midnight, but cron writes
  it at 03:00. New `backup_due` fact: yesterday's until 03:15 UTC, today's after. The
  03:30 daily report was never affected; every Q&A answer in that window was.
- **`agents/qa_knowledge.md`**: `stale_cache` is the 2nd–4th hourly replay of a 4H
  analysis. One spot signal = 1 real gate block + up to 3 stale ones (24h to 01:01:
  5 fresh signals, 4 `regime_bearish`, 1 `fakeout_first`, 8 stale). `regime_bearish`
  reads ADX/DI on the signal's own timeframe (4H for spot), not EMA200 or HTF 1D/1W.
  Backup timing and "today = UTC day" are noted too.
- 1 test; 282/282 pass.

---

## 2026-10-10 — feat: run-3 scoring instruments committed before day 30

- **`scripts/score_run3.py`**: one command from a pulled DB and manifest. Before
  2026-11-08 it prints health only (counts, discard conditions, shadow error rates).
  From day 30 it runs every scorer and writes all outputs to one folder.
- **`scripts/hb_eval.py`** (H-B): BTCUSDT 4h since 2018 from the Binance spot mirror;
  engine vs count-matched random over 2026-08-30 → 2026-11-08.
- **`scripts/hd_eval.py`** (H-D): perp-kline fetch on the VPS, then pooled Spearman IC
  with joint calendar block bootstrap. Refuses before 2026-11-08.
- **H-V2 fidelity check** added to `variant_books.py`, as the prereg requires.
  `reentry_ic.simulate_sequence` now also returns `opened_i`.
- **Fix: `--start` filters mixed two timestamp forms** (`2026-10-09 17:01:03` vs
  `…T…+00:00`). With the manifest's ISO start, `live_ic` and `variant_books` would have
  dropped all of 2026-10-09; with the other form, `shadow_eval` would have admitted
  earlier opinions. All filters now use `live_ic.norm_ts` / `ts_sql`.
- Run-3 prereg amendment (instruments plus the fix, no criteria changed). 6 tests;
  281/281 pass.

---

## 2026-10-10 — feat: archive Binance's 30-day derivatives stats; pre-register H-D

Binance serves L/S ratios, open-interest history and taker ratios for 30 days only, so
the one untested lead (BTC global L/S, IC +0.15/+0.26 in the exploratory scan) could
never be backtested.

- `scripts/archive_binance_derivs.py` appends the hourly `ls_global`, `ls_top_account`,
  `ls_top_position`, `oi` and `taker` stats for BTC, ETH, SOL, BNB, XRP and DOGE to
  `data/derivs/` (gitignored). It resumes after the newest row, never rewrites one, and its
  first run backfills 29 days. It runs daily from cron on the VPS (03:40 UTC) and touches
  nothing the bot reads, so run 3 is not affected.
- `docs/superpowers/specs/2026-10-10-derivs-archive-prereg.md` (H-D) tests L/S momentum
  across the five alts, with two screened fields (top-trader position L/S, OI 24h change).
  BTC is scored only from run 3's start, because earlier BTC rows are in-design.
  Scoring is on or after 2026-11-08.
- Two tests (pages without gaps or overlap; never rewrites, resumes after the newest).

---

## 2026-10-10 — research: H-LO — limit-order futures entries INCONCLUSIVE; market entries stay

Pre-registered (`cec377f`). The instrument `scripts/limit_ic.py` was committed (`df2f9e2`)
before the scored run. BTC perp 1h, engine as deployed. Each market entry is paired with a
post-only limit at the signal price, resting for one bar.

- **Primary 2021–2024:** n=352, fill 96%, d̄ **+0.014pp [−0.041, +0.059]**,
  INCONCLUSIVE. The 13 missed entries were runaway winners (+1.44pp on market), which
  ate most of the 0.07pp saving.
- **Confirmation:** +0.089pp [+0.070, +0.117], PASS, but on only 2 misses.
- **Overall INCONCLUSIVE, so market entries stay.** The best case saves less than the
  futures per-trade loss; costs are not what makes futures lose.
- Results: `docs/superpowers/specs/2026-10-10-limit-entry-results.md`. Run-4 backlog
  updated.

---

## 2026-10-09 — research: H-RG — the spot regime gate selects (primary PASS); it stays

Pre-registered (`e18840f`). The instrument `scripts/regime_ic.py` was committed
(`1a3d488`) before the scored run. 10 OKX 4h symbols, engine as deployed.

- **Primary window:** BUYs blocked by `regime_bearish` alone lost **−1.367pp**
  (n=82), against −0.359pp for kept trades. The difference is **+1.009pp
  [+0.201, +1.850]**: PASS. They were also worse than random entries in the same
  regime (−0.379pp).
- **Confirmation:** n=4, below the guard, so INCONCLUSIVE, and INCONCLUSIVE overall per
  the rule.
- **The gate stays.** It is the first Phase 3 gate here with a measured selection effect.
  The 13:01 block of today's spot BUY was very likely correct.
- Results: `docs/superpowers/specs/2026-10-09-regime-gate-results.md`. The run-4 backlog
  is updated.

---

## 2026-10-09 — fix(notifier): a signal blocked at an entry gate no longer looks like a trade

At 13:01 a spot BUY NORMAL (5.25 vs 4.05) cleared the confidence bar, and the card
showed entry, SL, TP and size under a 🔔 header. `regime_bearish` blocked it in Phase 3,
and nothing opened. The card only checked confidence (`will_open`). The gates run
before Phase 4 sends it, but the card never saw their verdict.

- `run_bot._block()` now annotates the signal with `_phase3_block = (gate, reason)`.
  Nothing in Phase 3 reads it back.
- `notifier.telegram._verdict_line` renders such a signal as
  `⛔ SPOT · BUY NORMAL 5.25 · bar 4.05 — blocked by regime_bearish, no position: …`,
  with no setup, sizing or 🔔.
- Trading-path diff from `316e0dc` (`signals/ config.py trading/paper.py backtest.py`)
  is empty, so run 3's window is unaffected. Suite 272 → 273.

---

## 2026-10-09 — design decision: spot runs without the anti-chase vetoes; fix: R:R gate rejected exact 1.5

**Not a test result** for the veto change. It is an owner decision so spot yields
trades.

### Changed
- New `config.VETOES_DISABLED` per mode. `generate_signals(gates_disabled=None)` now
  applies it, as `disabled=None` applies `DISABLED_CONDITIONS`, so live, variants and
  `backtest.py` agree. An explicit `()` still disables nothing.
- **spot: `no_chase`, `anti_fomo`, `entry_wick` OFF.** Futures is unchanged.
  - Evidence they do not pay: `2026-09-24-entry-results.md` H-B FAILED. Removing them
    was 0.069pp per entry *less* bad, with more than 2× the entries.
  - Live, 2026-10-04 → 10-09: 23 spot cycles cleared the threshold, 1 fired, and 13
    were killed by `no_chase`/`entry_wick`.
  - `short_term` (untested) and `counter_trend` (H-CT) stay. The Phase 3
    `breakout_chase` gate still blocks entries more than 1 ATR above VWAP.
- Research scripts that pass `gates_disabled=None` (e.g. `entry_ic.py`'s `spotsignal`
  arm) now see the configured set. Pass `()` to reproduce a pre-2026-10-09 figure.

### Fixed
- **The R:R ≥ 1.5 gate rejected geometries of exactly 1.5.** With the SL at its 2.5×ATR
  cap and TP uncapped, R:R is 3.75/2.5 = 1.5 exactly, but float subtraction on ~$80k
  prices gave 1.4999… on ~34% of prices ("⛔ R:R 1.50 below 1.5 minimum"). It now
  compares against `1.5 − 1e-9`.

### Verified
- Isolated full cycle on a fresh copy of the VPS database: today's spot setup (5.25 vs
  4.05) was HOLD by the R:R float veto. After the fix it fires as BUY NORMAL, reaches
  Phase 3, and is held by `regime_bearish` (ADX trend bearish), a legitimate gate.
  Suite 270 → 272.
- Scoring effect: this is a `signals/` + `config.py` change, so run 3's window restarts
  again at the deploy, recorded in PAPER_RUN.md.

---

## 2026-10-09 — research: H-CT — counter-trend veto: INCONCLUSIVE (under-powered); the veto stays

Pre-registered (`c70edf7`). The instrument `scripts/veto_ic.py` was committed (`dc27a21`)
before the scored run. BTC perp 1h, 2021 → 2026-08, through the live futures exit.

- **SELL in a 1D-bullish trend (why futures never shorts):** 73 vetoed shorts in
  2021–24 at −0.535pp against random −0.132pp, and 24 in 2025–26 at −0.199pp against
  −0.122pp. Both are under the power guard, so INCONCLUSIVE, but every point estimate
  says they are worse than random and lose money. 74 of 97 would also fail
  `regime_counter`/`trend_confluence`.
- **BUY in a 1D-bearish trend:** PASS in 2025–26 (+1.14pp, n=32), but −1.12pp in
  2021–24. The sign flips, so it is not passed.
- **The veto stays.** Opening counter-trend shorts for data is not recommended.
- Results: `docs/superpowers/specs/2026-10-09-counter-trend-results.md`.

---

## 2026-10-09 — research: H-F2/H-F3 — basis/funding in five other perps: INCONCLUSIVE

Pre-registered (`6ed4d46`) before any non-BTC data was fetched. ETH, SOL, BNB, XRP and
DOGE perps, 2020 → 2026-08.

- **H-F2 (full window):** basis CI below 0 in 3/5, funding in 2/5. PASS needed ≥ 4, so
  both are **INCONCLUSIVE**. No interval is above 0.
- **H-F3 (2025–26):** basis negative in 3/5, funding in 4/5 but with only 1 CI below 0.
  Both **INCONCLUSIVE**.
- Together with BTC, the effect is real but weak and patchy: clearest in majors, absent
  in SOL, |IC| 0.01–0.06. **The run-4 z-score condition is not licensed.** Supported
  without an edge claim: stop scoring a high basis as BULLISH, and neutralise it in
  run 4.
- `hist_futures_ic.py` gains `--recent` (90% CI, 2025-01 →) and starts each symbol at
  its listing hour. BTC output is unchanged. Results:
  `docs/superpowers/specs/2026-10-09-hist-futures-ic-alts-results.md`.

---

## 2026-10-09 — design decision: futures opens from WEAK (the 1.0–1.2× dead zone)

**Not a test result.** Owner decision, so run 3 yields futures trades. Futures opened 0
positions in runs 1, 2 and 3 so far. In the 7 days before this, 12 of 15 futures blocks
were `confidence_first`.

- `FUTURES_CONFIG["entry"]["min_confidence"]`: `NORMAL` → **`WEAK`**. It covers first
  entries and flips. Spot keeps NORMAL, and pyramiding keeps STRONG.
- Evidence it does not throw away selection: `2026-10-04-deadzone-results.md`. Tiers do
  not order P&L in either window, and the dead zone (−0.56pp) was no worse than NORMAL
  (−0.79pp). H1 found no profit in the dead zone either, so this buys data, not edge.
- `backtest._failing_gates` hard-coded `NORMAL`. It now reads the same per-mode minimum
  Phase 3 reads, so replays keep mirroring live.
- Verified on an isolated worktree with a copy of the VPS database (Telegram and LLM
  keys removed). A futures BUY forced into the band (5.35 vs threshold 4.95, WEAK)
  passed `confidence_first`, reached the remaining gates, and with them satisfied
  opened #4 at $82,658 with the ×2 exit geometry. Suite 269 → 270.
- Scoring effect on run 3 (to record at restart): H-L and H-V1 are per-cycle and
  unaffected. H-B is offline at a fixed threshold. H-V2's fidelity check must apply the
  WEAK minimum to futures from the restart onward. The adaptive controller now sees
  futures opens, so the futures threshold may rise.

---

## 2026-10-09 — tooling: project Claude skills `backtest-expert` and `residual-edge-analyzer`

Two skills from `tradermonty/claude-trading-skills` (MIT, commit `eab8d5c`) are now in
`.claude/skills/`. Upstream content is copied unchanged. Each `SKILL.md` ends with a
"SpotSignal notes" section that ties it to this repo's discipline: pre-registration, the
count-matched random baseline, the ~12–15 fires/year ceiling and the threshold-sweep trap.

- **backtest-expert**: stress-test and bias methodology, plus a stdlib evaluator. Its
  verdict has no baseline, so the notes say to use it as a checklist, never as a pass.
- **residual-edge-analyzer**: regresses a dated return stream on declared baselines (BTC
  buy-and-hold, a matched random book), with HAC errors and rolling stability. It answers
  whether the paper book is more than BTC beta.
- Both scripts were read in full before install. Neither makes network calls, needs keys,
  or places orders. The other ~70 skills were rejected, one line each with the reason in
  `.claude/skills/README.md`: equity-only, built for discretionary human journals, need an
  FMP key, or are unvalidated regime heuristics.
- No bot code, config or run is touched.

---

## 2026-10-09 — research: H-F — basis and funding predict BTC 24h (bearish when high); taker does not

Pre-registered (`4271d44`) before any data was fetched. Binance does serve years of mark,
index, funding and taker-buy history, contrary to the backtest note, so three of the
"live-only" fields were testable on 2020-01 → 2026-08 (58,392 hours) without waiting
for run 3.

- **basis_pct PASS, sign opposite to the engine**: z168 IC −0.048 [−0.072, −0.026],
  5/7 years. The engine scores a high basis as bullish.
- **funding_rate PASS**: IC −0.056 [−0.085, −0.030], 6/7 years. Contrarian, as the
  engine reads it, but its absolute bands rarely fire.
- **taker_ratio FAIL**: IC +0.002.
- **Caveat that matters**: both passing fields flipped or faded in 2025–2026, and the
  quintile spread is about one round trip's cost. This licenses designing a z-score
  condition {funding −1, basis −1} for run 4, tested on post-2026-08-29 data. It is not
  an edge yet. Neither live variant uses that sign set.
- Added `scripts/fetch_futures_history.py` and `scripts/hist_futures_ic.py`. The CSVs
  are gitignored and verified by `sha256.txt`.
- Results: `docs/superpowers/specs/2026-10-09-hist-futures-ic-results.md`.

---

## 2026-10-09 — feat: Q&A bot gets project knowledge, chat memory and engine reasons; Sonnet 5.5

The owner reported that the Q&A bot did not understand context. It had none: a 12-line
system prompt, a facts snapshot with every engine reason line dropped except the ⛔ veto,
no memory of the previous question, and no view of a message the owner replied to.
Follow-ups like "kenapa?" arrived with no referent, and "why HOLD?" could only be answered
with `strength < threshold`.

### Added
- **`agents/qa_knowledge.md`**: how the bot works, in Indonesian. Covers the pipeline,
  threshold and confidence (including the 1.0–1.2× dead zone), what every gate name
  means, exits, what STEP 1 found, the run-3 lock and how to read each FAKTA field.
  It is appended to the system prompt, which stays fixed text and is never built from
  input.
- **Engine reason lines** for the newest 3 cycles per mode (16 lines, 160 chars each),
  plus `buy`, `sell`, `price` and `gap` (threshold − strength) on all 24 recent cycles.
  News/RSS headlines never reach `reasons`. Contributions, variants and verdicts stay out
  until 2026-11-08, and the tripwire is unchanged.
- **Chat memory**: the last 6 exchanges within 60 minutes (`data/qa_history.json`,
  gitignored) are quoted as RIWAYAT.
- **Reply context**: when the owner replies to a bot message, its text is quoted as
  PESAN YANG DIBALAS. Quoted data has `<<<`/`>>>` neutralised so it cannot close its own
  quote.

### Changed
- `QA_LLM_MODEL` default: `claude-haiku-4-5` → **`claude-sonnet-5-5`** (owner, 2026-10-09).
  It goes through the existing non-Haiku path (effort low, server-side fallback). Its
  price ($2/$10) is added to `PRICES_USD_PER_MTOK`. The shadow agents' model is untouched.
- The answer limit was relaxed from 150 words to "usually under 200, longer when asked".
- Live check on a copy of the VPS database with a follow-up question: Sonnet named the
  0.2-point gap, the reason lines on each side, and the `confidence_first` /
  `fakeout_first` blocks, and used the previous exchange. 11.4k input tokens, about
  $0.03 per question.
- Suite 267 → 269.

---

## 2026-10-09 — fix: shadow prompt crashed on real (numpy) signals; outages sent as null

### Fixed
- **The 09:15 context fix broke the shadow agents on real signals.**
  `price_above_ema200` / `price_above_vwap` compared numpy floats and produced
  `numpy.bool_`, which `json.dumps` refuses. The prompt is built outside the per-provider
  guard, so on the first real BUY/SELL the background thread would have died and
  recorded nothing. Every test and live probe had used Python floats. The owner's
  question "what data is sent to the agents?" exposed it. Both flags are now `bool()`,
  and a test builds the prompt from numpy values. No signal fired in between
  (production shadow tables 0 / 0), so nothing was lost.
- **A Binance futures outage was shown to the agents as a calm market.** The
  placeholders (funding 0, L/S 1.0, basis 0, OI 0, taker 1.0) went out as numbers. They
  now go out as `null`, the same rule `signals/variants.py` applies. Suite 265 → 267.

---

## 2026-10-09 — fix: shadow agents could misread levels against price

A live probe on the VPS: price 2% above EMA200, and Claude answered "harga di bawah
EMA200". The context field `ema200_pct` held (EMA − price)/price and reads either way.
The agents now get `<level>_vs_price_pct` names (entry and exit contexts), the sign
convention stated in both prompts, and `price_above_ema200` / `price_above_vwap`. Re-run
on the same scenario: Claude "tren bullish", DeepSeek "harga di atas EMA200/VWAP".
Production shadow tables held 0 rows, so H-S/H-X cut-offs move to this deploy with no
data lost (prereg amendment). Suite 264 → 265.

---

## 2026-10-09 — feat: the Q&A bot answers with Claude Haiku 4.5 (owner's choice)

- `agents/qa_bot.qa_model()`: the Q&A bot's own model, `QA_LLM_MODEL`, default
  `claude-haiku-4-5`. It is deliberately separate from `LLM_MODEL_ANTHROPIC`, which the
  shadow agents and the daily summary read, so changing the Q&A model cannot change the
  model under test in H-S / H-X.
- `agents/llm.py`: Haiku 4.5 rejects `effort` and has no server-side fallback, so a
  `claude-haiku*` request sends neither. The test caught the old adapter sending both,
  which would have been a 400. Opus 5.5 requests are unchanged.
- Price table: Haiku 4.5 at $1 / $5 per MTok, under both the alias and the snapshot id
  the API reports back (`claude-haiku-4-5-20251001`). A live call cost $0.0004.
  Suite 261 → 264.

---

## 2026-10-09 — docs: futures gates test — INCONCLUSIVE, no gate removed

`2026-10-09-futures-gates-results.md`. All five gates are INCONCLUSIVE by the power
guard: the gates overlap so completely that only 11 of 265 blocked signals had a single
tested gate as their sole reason. The "only-blocked" design cannot resolve this stack,
and a joint/ordered removal test would have to be pre-registered separately.
Descriptive: on 2022-01 → 2025-10 the stack separates correctly (kept +0.497pp, n=25,
vs blocked −0.071pp, n=265), so the 2025–26 "gates hurt" lead did not replicate.
`disabled_gates` stays empty.

---

## 2026-10-09 — feat: futures entry gates can be disabled by config (empty: no change)

On `develop`, ready for the futures-gates prereg result. `FUTURES_CONFIG["entry"]
["disabled_gates"]`, default `[]`, switches gates off for futures first entries **and**
flips. `run_bot._fut_gate_on(name)` guards each of the five tested gates in both chains,
and `backtest._failing_gates` drops the same names for futures, so replay and live stay
equal. Spot never reads the list. The list is filled only by a pre-registered FAIL.
Suite 259 → 261.

---

## 2026-10-09 — fix: backtest scores each candle exactly as live would

On `develop`. Local only: `backtest.py` is never run on the server.

### Fixed
- **Spot backtests used a 96h VWAP.** `run_backtest` called `fetch_ohlcv_df` without
  `vwap_period`, so 4h replays got the 24-bar default (96h), while live spot uses 6 bars
  (24h). VWAP feeds the score and the no-chase, trend-confluence and breakout-chase
  gates. **Every `backtest.py --mode spot` figure before this described a different
  system.** That includes this session's "2 trades a year, +0.02%". The research
  instruments (`entry_ic`, `reentry_ic`) already used 6 and are unaffected.
- **Indicators depended on how much history was loaded.** Live scores the last 499
  closed base bars and the last 250 HTF bars, each with indicators computed over that
  window alone. EMA200 has not converged in either. The backtest computed every series
  once over all loaded history, so the same candle scored 6.5 or 6.8 depending on the
  window. `_score_candle` / `_live_indicators` / `_live_htf_series` now reproduce live's
  windows exactly. Tests pin `_live_indicators` against `fetch_ohlcv_df` and
  `LIVE_HTF_BARS` against `signals/htf.py`. Measured HTF drift before the fix: trend
  label different on 1.1–2.9% of bars, close-vs-EMA200 up to 7.4pp apart (1w).
- **Result:** spot 2026-08-30→10-08 and 2025-10→2026-10 now produce identical trades
  (both 5.5, +0.99%). Before, the windows disagreed, and both disagreed with live. A 1y
  spot replay takes ~160 s instead of ~60 s. Suite 254 → 258.

### Not changed
- `signals/` is untouched (frozen during run 3). Running live on a converged EMA200 (more
  bars fetched) is a design change for run 4, not a fidelity fix.

---

## 2026-10-09 — docs: run-3 prereg amendment, the discard clause as meant

The prereg's discard clause ("any change to `signals/`, `trading/`, `config.py` or
`run_bot.py` on the server") was breached in letter by the 06:15 and 07:15 restarts,
which added guarded agent hooks to `run_bot.py` and agent tables to `trading/history.py`.
The trading path (`signals/`, `config.py`, `trading/paper.py`, `backtest.py`) is
unchanged since `c0e8764`, which is evidenced in the amendment. The clause now names its
purpose (signal, gate, exit, sizing, config changes discard the run) and the diff check
to run before any restart. It was recorded before any hypothesis figure existed.

---

## 2026-10-09 — fix: the futures card shows the levels the position opens with

For the next restart, on `develop` (notifier only). The hourly card rendered the
engine's futures stop and targets, but positions open with them widened ×2
(`apply_futures_exit_geometry`). SL, TP, size, liquidation price and risk all described
a trade the bot would never hold. `_detail_lines` now applies the same geometry before
rendering. Spot is unchanged. Suite 252 → 254.

---

## 2026-10-09 — integration: alarm, richer ops report, Q&A bot, exit shadow merged

### Fixed (found by the merged test suite)
- **The Q&A bot would have leaked variant names to the model.** The richer ops report
  added per-variant divergence counts to `collect_db_facts`. `agents/qa_bot.py` reuses
  that function, and its locked-figure guard test caught `rel_ic_dir` in the facts.
  `build_facts` now drops `variant_diff_24h`. It stays in the daily report as a health
  line.

### Changed
- `.gitignore`: the new run-state files (`alarm_state.json`, `llm_usage.jsonl`,
  `qa_offset.json`, `qa_usage.json`), archived run manifests and `data/*.log`, so the
  VPS checkout stays clean. Suite after all merges: 252/252.

---

## 2026-10-09 — feat: exit shadow — the agents judge open positions, CLOSE or HOLD

For **run 3**, on `develop`. Never acted on.

### Added
- **`agents/exit_shadow.py`**: once per full cycle, for each open position, Claude and
  DeepSeek answer CLOSE (now) or HOLD (let the bot's exits run), from numbers only. The
  inputs are the position as the bot holds it (P&L if closed now by the bot's
  `_calc_pnl`, hours held and left before the 72h cap, the trailing stop and targets
  from the current price), the market now, and the mode's exit rules. It runs in a
  background thread like the entry shadow and reuses `agents/shadow.py` helpers without
  editing them, because that module is frozen for H-S. Stored in the new
  `shadow_exit_opinions` table.
- `run_bot.run_cycle` calls it after the entry shadow, inside its own guard.
- **`scripts/exit_shadow_eval.py`** scores the new prereg addendum **H-X**. Each opinion
  is valued as close-now P&L against the position's final P&L, signed by the verdict,
  with a cluster bootstrap over positions and a guard of ≥ 8 positions and ≥ 30 opinions.
- Live test on the Mac (a SELL 1.2% in profit after 10h): Claude said CLOSE (64),
  DeepSeek HOLD (70). Disagreements like this are what H-X will score. Suite 220 → 225.

## 2026-10-09 — feat: hourly real-time alarm (`agents/alarm.py`, no LLM)

The daily ops report at 03:30 UTC is up to a day late for a dead bot. `agents/alarm.py`
runs hourly from the user crontab (`10 * * * *`, ten minutes after the :01 cycle) and
sends a short Indonesian Telegram message the moment a rule fires: `spotsignal` or
`nakhoda-alloc` (user scope, so cron sets `XDG_RUNTIME_DIR`) not `active`; the last
`cycle_log` row older than 75 min; the newest futures cycle with `funding_rate = 0`;
`MemAvailable` under 120 MB; home filesystem over 90%; a shadow provider whose last 3
opinions all errored; or an unreadable database. Rules only — no LLM, and health only:
nothing here reads forward returns or variant/shadow performance.

De-duplication through `data/alarm_state.json`, keyed per condition: alert when it
first appears, remind at most every 6 h while it persists, one "✅ pulih" when it
clears. State is written only after Telegram accepts the message, so an outage retries
next hour. Exit 1 while anything is active; `--dry-run` prints and leaves state alone.
Not installed on the VPS by this commit — the crontab line is in the module docstring.
Suite 220 → 227.

## 2026-10-09 — feat: ops report shows trade activity, agent health and LLM cost

The daily report (`agents/ops_report.py`) now lists each position opened or closed in
the last 24h with mode, side and entry (closes add outcome and P&L, five lines each at
most), signals fired per mode, and per mode how many cycles each score variant's `type`
differed from `base`'s. Variant JSON that is unreadable or missing a variant counts as
broken and is an anomaly. Shadow agents get their median latency (answered calls only,
since a timeout's latency is just the cap).

LLM cost: `agents/llm.PRICES_USD_PER_MTOK` is the one price table, in USD per 1M tokens:
`claude-opus-5-5` 4.00 / 20.00 and `deepseek-v4-pro` 1.32 / 3.96. DeepSeek is priced at
its peak rate, so its figure is an upper bound (off-peak is half). A model missing from
the table is priced `None` and raised as an anomaly, never guessed. The report adds up
tokens and USD per provider for the last 24h and month to date from `shadow_opinions`
plus `data/llm_usage.jsonl`, where `run_report` now appends one line per summary call.
The projection to month end is month-to-date spend plus the last 24h's rate for the
days left. A month average would understate a run that began mid-month and blow up on
the 1st. `LLM_MONTHLY_BUDGET_USD` (unset by default, meaning no check) raises an
anomaly when spend or the projection exceeds it.

This is health and spend only. The run-3 prereg forbids any hypothesis figure before day
30, so the report computes no IC, no variant P&L and no verdict-against-outcome, and a
comment in the module says so. Suite 220 → 230.

## 2026-10-09 — feat: owner Q&A over Telegram (`agents/qa_bot.py`)

The owner can now ask the bot a question in its Telegram chat ("kenapa tidak ada posisi
hari ini?") and get a short Indonesian answer, at most 150 words, written by an LLM from
the bot's own database. It is a separate long-poll process (`getUpdates`, 50 s) and
never touches trading: nothing it does opens, closes or sizes a position.

- **Only the owner's chat.** Messages from any chat id other than `TELEGRAM_CHAT_ID`
  are dropped silently. The model never writes SQL or code that gets executed.
- **Facts built by code, read-only.** `collect_db_facts`/`anomalies` from
  `agents/ops_report.py`, plus the last 24 cycles per mode (type, strength,
  threshold, and the engine's own `⛔` veto line only), open positions, the last 10
  closed ones, and `signal_blocks` by mode and gate over 24h and 7d. No news or RSS
  text.
- **Pre-registration guard.** The facts carry no shadow verdicts, variant scores,
  contributions or IC figures (`build_facts` raises if one of those keys ever gets
  in). Until 2026-11-08 (day 30), the fixed system prompt tells the model to say
  they are locked.
- **Limits.** 30 LLM questions per UTC day (`data/qa_usage.json`), 500 characters per
  question, and backlog messages older than an hour are skipped. Any `LLMError`
  becomes a short apology, and the answer is HTML-escaped. Token usage is logged to
  stdout (the journal).
- **Commands.** `/status` gives a deterministic status with no LLM; `/help` shows usage.
- **Offset** persisted in `data/qa_offset.json` *before* the message is handled, so a
  restart never re-answers and a crashing message is not retried forever.
- **Deploy:** `deploy/spotsignal-qa.service`, a **user** unit (`systemctl --user`, no
  sudo, `Restart=always`, `MemoryMax=200M`). Install steps are in the module docstring.
  Not deployed. Measured RSS: ~25 MB idle, ~90 MB once the Anthropic SDK is loaded.

Suite 220 → 230.

---

## 2026-10-09 — fix: shadow agents run in a background thread

A live retest in DeepSeek's peak hours (06:08 UTC, Friday) timed out at the new 90 s
cap. `deepseek-v4-pro` thinks for longer than that when busy. Raising the cap while the
cycle waited would have delayed every cycle by minutes, so the cycle no longer waits:
`run_bot` calls `run_shadow(..., background=True)`, which deep-copies the signals,
starts a non-daemon thread and returns immediately. The thread writes through its own
SQLite connection (`log_shadow_opinion(rec, conn=...)`) after making sure the schema
exists. Caps: 600 s per opinion, 620 s HTTP. Suite 218 → 220.

---

## 2026-10-09 — fix: give a thinking DeepSeek enough tokens to answer

A live test on a spot signal: `deepseek-v4-pro` thought for 68 s, used its whole
4,000-token `max_tokens` on reasoning, and returned an empty answer. Thinking tokens
count against the limit. Shadow now allows 16,000 (only tokens used are billed), and
`agents/llm.py` reports a length-truncated empty reply as "hit max_tokens while
thinking", so the ops report shows the cause instead of "empty reply". Suite 216 → 218.

---

## 2026-10-09 — fix: shadow agents judge the trade the bot will actually run

For **run 3**, on `develop`. Raised by the owner: "untung 24 jam itu untuk spot atau
futures?"

### Changed
- **The question.** The agents were asked whether a trade would be profitable "over
  the next 24 hours" after ~0.2% costs. That fits neither mode: both exit on stops,
  targets and trailing stops within a 72h cap. Futures levels are widened ×2 at open, so
  the agents saw levels the bot never uses. Spot is long-only and costs ~0.30%. The
  prompt now carries an `exit_rules` block per mode (`agents/shadow.exit_terms`, read from
  the same config and helpers the bot uses) and asks whether *that managed trade* closes
  at a net profit.
- **What is stored.** `shadow_opinions` now records the stop, target(s) and ATR each
  opinion was judged on. `_migrate_shadow_opinions` adds the columns to a table that
  predates them, and creates its index only after they exist.
- **How H-S is scored.** `scripts/shadow_eval.py` replays each opinion's trade through
  `backtest._simulate_forward` with the bot's exits. That is the primary metric. The
  24h signed return is now descriptive. The run-3 prereg carries a dated amendment, and
  only opinions recorded after this deploy count. Suite 211 → 216.

---

## 2026-10-09 — fix: shadow timeout 45 s → 90 s for a thinking DeepSeek

`deepseek-v4-pro` thinks by default. One opinion measured on the Mac took 31.7 s and
2,294 output tokens, against 3.9 s for Claude. A 45 s cap would have turned its slow
hours into timeouts, and the run-3 prereg discards a provider above 20% errors. The
shadow cap is now 90 s and the HTTP timeout 100 s (it must outlast the cap). Thinking is
left on for both models, so the comparison stays like for like. Shadow runs after
Phase 3, so the only cost is a later Telegram message. Shipped in run 3's first hour,
before any shadow opinion had been recorded.

---

## 2026-10-09 — feat: compact Telegram messages (notifier only)

On `develop`. Formatting only: what is sent, and when, is unchanged.

### Changed
- **The hourly card is now a few lines unless something can open.** It used to carry
  technicals for both modes, HTF, headlines, performance, hypothetical sizing and a
  verdict section on every cycle, 3,175 to 3,468 characters whatever happened. Now a
  HOLD cycle is the price plus one line per mode, giving the leading side's score and
  that mode's bar (`⏸ SPOT 4H · HOLD · BUY 3.00 · bar 4.30`): **127 characters**.
  Setup (entry, SL, TP1/TP2, R/R), sizing (spot size or futures leverage, margin and
  liquidation), the top 3 reasons and one or two context lines (trend, RSI, regime,
  F&G, plus funding/L/S/OI for futures) appear only under a signal that clears the
  confidence bar. Open positions are listed one line each.
- **The hourly card now respects `will_open`.** The single-mode card already marked a
  sub-bar BUY/SELL as unopenable, but the combined card the bot actually sends every
  cycle still showed a WEAK BUY as `🟢 BUY` with `▶ ENTER BUY`. Both cards now share
  one layout, and such a signal reads `🔇 … below the bar, no position will open`, with
  no setup.
- **Position opened** card: four lines (header, entry and R/R, SL, TP1/TP2).
- **Position closed** card: the mode now prints in full (`SPOT`, not `SPO`), and the
  running total for each mode that closed is added below the trades. Performance changes
  only when a trade closes, so it lives here instead of in every hourly card. If the DB
  read fails, the total is dropped and the close is still sent.
- Dropped from the hourly card: decorative `━━━` headers, the full technicals and HTF
  blocks, headlines, the per-hour performance block, SL/TP *estimates* for HOLDs, and the
  disclaimer footer. `cycle_log` still records all of it.

### Tests
- Suite 194 → 205. Section 35 pins the new layout: length ceilings per case, required
  fields, below-the-bar wording, HTML safety (balanced tags, escaped dynamic text) and
  the close running total.
- Rewritten deliberately because they pinned the old layout: `Gap`/`gap`, `TECHNICALS —`,
  `Stop SL`/`TP1 50%`, `PERFORMANCE` and `OPEN POSITIONS` assertions in sections 2, 3 and 6.

### Fixed (review)
- A HOLD whose leading score cleared the bar was always labelled `held back (news/macro)`.
  Usually it is a veto gate instead (no-chase, anti-FOMO, entry wick, short-term
  momentum, counter-trend), which leaves a `⛔` reason. The line now quotes the first
  such reason, trimmed to 45 characters and escaped:
  `BUY 5.00 ≥ bar 3.80 · vetoed: Short-term down: 5-SMA slope -1.24×ATR (need`.
  The news/macro wording remains only for when there is no `⛔` reason. Suite 205 → 207.

---

## 2026-10-09 — fix: ops report — run-scoped checks, backup by time

Found by the first dry run on the VPS, minutes before run 3 started. The bot is not
affected: the report runs from cron as its own process.

### Fixed
- **Variants-NULL share and "no new positions" now start at the run's `started_at`**
  (from the manifest), as `morning_check.sh` already does for contributions. Over a
  flat 24h window, run 2's rows (which have no variants) read as a fault for a whole day
  after the restart. "No new positions" now fires only once the run is ≥ 48h old and
  names how long it has been.
- **The newest backup is chosen by modification time, among `db-YYYYMMDD.db` only.**
  By name, the VPS's old `db-26-08-30-0503.db` sorted after today's backup and was
  reported as the latest. Suite 194 → 197.

---

## 2026-10-09 — feat: shadow agents (Claude + DeepSeek), logged and never traded

For **run 3**, on `develop`.

### Added
- **`agents/shadow.py`**: for every non-HOLD, non-cached signal, Claude
  (`claude-opus-5-5`) and DeepSeek (`deepseek-v4-pro`) are asked in parallel, under
  one 45s timeout, whether the trade is likely profitable over 24h. The answer is
  AGREE/DISAGREE plus confidence and a short reason, stored per provider in the new
  `shadow_opinions` table. **No gate reads it, and no position depends on it.** The
  models see numbers and whitelisted labels only. Engine reasons and news are not sent,
  because they can carry outside text into the prompt. A failing or hanging provider is
  recorded as an error and costs the cycle nothing. Configured by `SHADOW_PROVIDERS`.
- Called from `run_bot.run_cycle` after Phase 3, inside its own guard.
- **`scripts/shadow_eval.py`** scores the new run-3 prereg addendum H-S: per provider,
  the forward 24h return of AGREE signals minus DISAGREE signals, in the signal's
  direction, with a 20-per-group power guard.
- `agents/ops_report.py` reports opinions per provider and flags a provider that failed
  every call in 24h (key or balance).
- Isolated cycle check: a forced futures signal reached both providers, both were
  recorded as `API_KEY is not set` (no keys on the Mac), the cycle completed in 12s, and
  the ops report flagged both. Suite 185 → 194.

---

## 2026-10-09 — feat: daily operations agent (agents/ops_report.py)

For **run 3**, on `develop`. Never touches trading.

### Added
- **`agents/llm.py`**: one `ask()` for Claude (`anthropic` SDK, `claude-opus-5-5`,
  low effort, server-side refusal fallbacks `"default"`) and DeepSeek (`openai` SDK at
  `https://api.deepseek.com`, `deepseek-v4-pro`, as DeepSeek's docs recommend). It is
  environment-configured, and every failure, refusals included, raises `LLMError`.
- **`agents/ops_report.py`**: `scripts/morning_check.sh`, automated on the VPS from
  cron. It covers both bots plus run-3 checks (variants NULL share, positions opened in
  7 days, top blocking gates, thresholds). **Rules in code decide anomalies. The LLM
  only writes the summary.** If the model fails, the deterministic report still goes
  out. The DB is opened read-only, no RSS text enters the prompt, model output is
  HTML-escaped, and the exit code is 1 on any anomaly.
- `requirements.txt`: `anthropic==1.12.1`, `openai==3.26.1`. `.env.example`: the
  `LLM_*` and API-key entries. Suite 177 → 185.

Ships with the run-3 promotion: the VPS has one checkout, and pulling this means pulling
everything on `develop`.

---

## 2026-10-09 — feat: wider futures exit (PASSED its pre-registered test)

For **run 3**, on `develop`.

### Changed
- **Futures `trailing_atr_factor` 1.5 → 3.5, and stop/target distance × 2.0.** It passed
  every criterion of `2026-10-09-futures-exit-prereg.md` on BTC futures 1h,
  2022-01 → 2025-10, 417 paired signals: +0.243pp per trade, 90% CI [+0.054, +0.436],
  4/4 windows, SELL +0.311, BUY +0.197. The base replay matched the backtest on all
  417 signals. Why: futures shorts were not late (they entered into bounces), but a
  1.5×ATR trail from entry, about 1.1% on 1h bars, sat inside BTC's normal ~2.4% adverse
  move. The 09-21 exit tests only covered trailing after TP1.
- **Absolute result:** −0.296pp → **−0.053pp** per trade. Better, and still not
  profitable.
- `trading/paper.apply_futures_exit_geometry` widens at both futures open sites in
  `run_bot.py`, after every gate, as tested. On a fresh open it runs before the
  aggregate-risk cap. `backtest.py` (`_exit_signal`) and `scripts/variant_books.py`
  simulate futures through it. Spot is untouched. Suite 174 → 177.

---

## 2026-10-09 — fix: the adaptive controller could never lower a mode that never opened

For **run 3**, on `develop`. Found while reviewing `develop` before promoting it.

### Fixed
- **The lower-the-bar branch required a recorded event** (`len(all_ts) > 0`). Once the
  controller counts opens instead of fires (2026-10-04), a mode that has never opened a
  position (futures, across runs 1 and 2) has no events, so its threshold could never
  come down. The 10-04 entry's expectation that counting opens would lower the futures
  bar held only by accident, through stale timestamps left in the state file. The state
  now records `since`, when observation began, and the bar is lowered after a full 72h
  window with no opens.
- **The state file from runs 1/2 holds FIRED-signal timestamps.** Read as opens, they
  would have raised the bar on run 3's first day. The state is now versioned
  (`version: 2`). An unversioned file is discarded and observation restarts.
- Same base ± step arithmetic, and still no ratchet. No threshold, step or window
  moved. Suite 167 → 171.

---

## 2026-10-09 — feat: scripts/live_ic.py (run 3 H-L / H-V1) and variant books

For **run 3**, on `develop`. Instruments only, no change to the bot's behaviour.

### Added
- **`scripts/live_ic.py`** scores `2026-10-09-run3-prereg.md` H-L (basis_pct and
  ls_ratio IC vs the forward 24h return) and H-V1 (each variant's net score against
  base's, paired). Per hourly futures cycle, with a 24h moving-block bootstrap, the
  500-observation power guard and the discard-condition health check. It also prints a
  descriptive IC table for every field: the weekly edge scan. It reads databases from
  before the `variants` column as all-NULL.
- **`scripts/variant_books.py`**: offline paper book per logged variant, plus a
  random-long baseline (H-V2).
- Suite 158 → 167.

On the run 1+2 snapshot it reproduces the exploratory scan (basis +0.135, L/S +0.260)
and flags the data as unusable for H-V. That data is where the hypotheses came from and
it is not a result.

---

## 2026-10-09 — feat: live score variants, logged and never traded

For **run 3**, on `develop`.

### Found
- **The futures-only market-structure conditions almost never score.** In run 2's 92
  futures cycles: funding 0, L/S 0, basis 0, stablecoin 0, BTC.D 1, OI 4. Their
  absolute bands (basis ±0.10%, L/S < 0.8 / > 2.0, funding ±0.01%) lie outside
  everything the market printed in 40 days (basis −0.083…+0.011%, L/S 0.77…1.86). About 7
  of the 26.5-point futures ceiling cannot be earned, while the threshold is still derived
  from all 26.5. That is a structural reason futures scores cluster at 1.0–1.17× and
  never reach the 1.2× open bar.

### Added
- **`signals/variants.py`.** Each cycle re-scores the SAME engine with funding, L/S and
  basis biases read against their own trailing 168h (z-score ±1) instead of absolute
  bands, through the same news overlay. Two variants: `rel_engine_dir` (the engine's own
  semantics) and `rel_ic_dir` (direction from the 40-day live IC sign). On run 1+2 data
  the relative biases would be active 29–62% of hours, against ~0%.
- `cycle_log.variants` (JSON, NULL before run 3); `history.get_market_history()` reads
  the trailing futures rows and drops fetch-failure placeholders (0 / 1.0 / 0).
- Wired into `signals/futures.py` and `signals/spot.py` just before `log_cycle`.
  `attach_variants` cannot raise into a cycle. The real signal is untouched (tested).
  Suite 150 → 158.

---

## 2026-10-09 — design decision: re-entry anchor ages out after 7 days

For **run 3**, on `develop`.

### Changed
- **`RISK_CONFIG["pyramid"]["reentry_max_age_hours"]`: `None` → `168`.** A design
  decision by the owner so the paper run yields trades. It is **not** a test result: the
  pre-registered test (`2026-10-09-reentry-age-results.md`) was INCONCLUSIVE by its
  power guard (kept n = 54). In run 2 a single 09-12 anchor at $77,361 blocked every
  spot signal for three weeks. Descriptively, on the test data both settings lose, and
  168h trades ~3× as often. The paper run's goal is now data plus iterative improvement
  (CLAUDE.md, 2026-10-09). Pinned by `test_reentry_age_limit_is_on_for_run_3`.
  `backtest.py` reads the same key, so its default replay now applies the limit too.

---

## 2026-10-09 — fix: a NameError waiting in the re-entry guard; anchor age limit (off)

For **run 3**, on `develop`. Run 2 is pinned and untouched.

### Fixed
- **`run_bot._check_reentry_quality` referenced `_CONFIDENCE_LEVEL`, which no longer
  existed.** The 2026-10-04 refactor (`3906f7b`) moved the comparator to
  `market_data` and left this one reference behind. On `develop`, every re-entry check
  where price had not improved would have raised `NameError` and killed Phase 3 for that
  cycle — in run 2's data, that is every spot signal since 2026-09-19. `main` and the
  running bot are unaffected; it would have shipped with run 3. Now imported as
  `market_data.CONFIDENCE_LEVEL`. Found by the age-limit test below, which exercises that
  line; nothing tested it before.

### Added
- **`RISK_CONFIG["pyramid"]["reentry_max_age_hours"]`, default `None` — no behaviour
  change.** The re-entry anchor is the last WIN/LOSS in that direction and never ages:
  one WIN at $77,361 on 2026-09-12 blocked all 11 spot signals from 09-19 to 10-07 as BTC
  sat at $84k (`docs/superpowers/specs/2026-10-09-no-positions-diagnosis.md`). With a
  value set, an anchor closed longer ago than that is ignored. Live and `backtest.py`
  read the same key; `_failing_gates` stores the anchor's exit time to apply it.
  The value stays `None` unless `2026-10-09-reentry-age-prereg.md` passes.

---

## 2026-10-04 — fix: two correctness defects the dead-zone experiment exposed

Both for a **future** run. Paper run 2 started 2026-10-04 07:37 UTC and is pinned; these
land on `develop`. Neither moves a threshold, a weight, a gate or a risk parameter, and
neither is a route to profit — `2026-10-04-deadzone-results.md` H1 failed, so there is
none here to recover.

### Fixed
- **A signal that cannot open no longer reads as tradeable.** A scored BUY below the
  confidence bar is refused by Phase 3 unconditionally, and was still announced as
  `🟢 BUY · SPOT · WEAK`. Across paper run 1 that was **25 of 29 futures signals**, while
  futures opened nothing in 35 days. The `cycle_log` row still goes in — that is data;
  what stops is the alert claiming something will happen.

  The bar is read from the same config Phase 3 reads, via a new
  `market_data.will_open()`. `run_bot._confidence_at_least` moved to
  `market_data.confidence_at_least` so there is **one comparator with two consumers** —
  a literal copied into the formatter is how the alert and the gate drift apart again.
  `will_open` is deliberately asymmetric and says so: False means the position definitely
  will not open; True means it clears *this* gate, and fakeout, regime, S/R, re-entry and
  aggregate-risk checks can still refuse it.

- **The adaptive controller counts positions that OPEN, not signals that FIRE.**
  `_update_threshold_state` counted every fire. Futures fired 29 and opened 0, and the
  controller raised the bar in response to activity that never happened — while its other
  arm already read closed positions for the win rate, so the frequency half and the
  quality half were measuring different populations.

  The call moved out of `signals/spot.py` and `signals/futures.py`, which run in Phase 2
  and cannot know whether Phase 3 opened anything — that is how it came to count fires —
  and into `run_bot.py` after Phase 3, fed by a per-cycle flag set at all four
  `open_paper_position` sites.

  **Measured before changing it**, on run 1's own data: counting opens would have held
  the futures threshold in **4.95–5.20** where counting fires pushed it to **5.70**. It
  cannot run away — `_get_adaptive_threshold` recomputes `base ± step` from the config
  constant on every call, so there is no ratchet and no path to the floor. An earlier
  worry that this would drive the threshold down was wrong, and the simulation is what
  showed it.

### Tests
- 133 → **141**. Five cover the unopenable signal, including that the notifier and Phase 3
  resolve the bar from config rather than a literal. Three cover the controller, one of
  them checking every `open_paper_position` call site is followed by the flag — mutation
  tested by deleting the pyramid site's marker, which fails it. A missed site would
  silently revert the fix for one path and nothing else would notice.

---

## 2026-10-04 — fix: the engine was scoring a bar that had not closed

Completes the four items queued for the next run. The running bot is untouched — it
tracks `main`, this is on `develop`, and the live run stays pinned.

### Fixed
- **`fetch_ohlcv_df` now drops the forming bar before computing any indicator**
  (`closed_only=True`, the default; `drop_unclosed()` is the pure, tested helper). The
  exchange serves the current incomplete bar as the last row and the engine scores
  `df.iloc[-1]`. Running at `:01`, that bar was **one minute old** — open, high, low and
  close within a few dollars, every rolling window ending on a stub, and the entry-wick
  gate dividing by a range of a few dollars, measuring the first minute's noise rather
  than a rejection.

  Measured first, over 1,200 candles on BTC/ETH/SOL: it changes the verdict on **13.6%**
  and the score by up to **3.75 of SPOT_MAX_SCORE 22.50**. The mean is negative, so the
  old behaviour made the system quieter — consistent with how rarely the live run fires.

  The default is on because every caller wants it: the live paths must not score a stub,
  and `backtest.py` and `scripts/` were already written around closed bars. **This is the
  change that makes backtest and live comparable for the first time.**

  Running at `:01` means the newest closed bar is one minute old, so its close is the
  live price for every purpose here — nothing needed injecting to replace it.

### Notes
- **This is a strategy change, not a bug fix in the usual sense**, and it was put to the
  owner with the measurement before being made. It belongs to the next run; the manifest
  for that run should record it.
- The three preceding items — the 1.5-side cost defect, `contributions` on `cycle_log`,
  and the `reasons[:10]` truncation — are also on `develop` awaiting that run.

### Tests
- 128 → **133**. The helper is pinned on the exact close instant (a bar is closed when
  its period elapses, not a tick later — an off-by-one there would silently discard the
  freshest complete bar every cycle), on a one-row frame (the engine indexes `iloc[-2]`,
  so an empty frame turns stale data into a crash), and on an unknown timeframe raising
  rather than guessing a duration.

---

## 2026-09-25 — fix: a partial exit was charged 1.5 round-trip sides, not 2

Two changes for the **next** paper run. The running bot is untouched: it tracks `main`,
this lands on `develop`, and the live run stays pinned to the version it started on.

### Fixed
- **`trading/paper.py::_calc_pnl` and `backtest.py::_net_pnl` undercharged every trade
  that hit TP1.** A position taking TP1 is bought once and sold twice — weighted by size,
  entry 1.0 + exit 0.5 + exit 0.5 = **2.0 sides**, the same round trip as a trade that
  never partials. The TP1 half is charged 2 sides where it is booked, covering its own
  entry and exit; the remainder was charged `1 if partial else 2`, covering only ITS exit
  and leaving its entry leg unpaid. The blend came to 0.5×2 + 0.5×1 = **1.5**.

  Every trade that hit TP1 recorded **~0.075pp (spot) / ~0.045pp (futures)** better than
  it should have — a cost discount for hitting a target, which no exchange gives. Both
  the live path and its backtest mirror carried it identically, so no comparison between
  them ever revealed it.

  Of the paper run's three closed spot positions, one hit TP1.

### Added
- **`contributions` column on `cycle_log`** — the engine's per-condition `(buy, sell)`
  deltas as JSON, which it has always computed and this table always discarded. Without
  them a live-vs-replay comparison can only be made on the summed `buy_score`, where the
  3.50 of `SPOT_MAX_SCORE` no replay can see (`market_structure` 3.00 + `gold_vix` 0.50)
  swamps any drift smaller than itself — see the item #5 finding. Stored per condition,
  technical conditions can be compared directly and the blind ones subtracted rather than
  tolerated. `NULL` when the engine produced none, never `{}`: "not recorded" and "every
  condition scored zero" are different facts. Existing databases gain the column in place.
- **`scripts/forming_bar_impact.py`** — measures what scoring the unclosed bar does to the
  verdict, by simulating it against closed bars on historical data.

### Tests
- 121 → **128**. Four pin the cost accounting, including the one-line statement of the
  defect: taking TP1 must never cost less than not taking it. Three cover the new column,
  its NULL case, and in-place migration of a database that predates it.

---

## 2026-09-24 — research: the gate holdout reverses the tuning result

Confirmatory test of H-B on data the tuning run never touched, with a sharper statistic:
the gated arm is a strict subset of the ungated one, so `kept − rejected` measures the
question directly — the gates earn their place only if what they throw away is worse than
what they keep.

| run | kept − rejected | 90% CI |
|---|---:|---|
| tuning (2018–2025) | −0.128pp | [−0.365, **+0.122**] |
| **primary** — time holdout (2025–2026, 9 symbols) | **+0.108pp** | [−0.627, +0.760] |
| secondary — market holdout (10 new symbols) | +0.901pp | [+0.125, +1.672] |

- **PRIMARY: INCONCLUSIVE.** Direction favours the gates, interval contains zero — the
  case the pre-registration named. Both arms cleared the n≥100 guard; one year of nine
  symbols cannot resolve 0.1pp.
- **SECONDARY: PASS** on its own rule, pre-registered as unable to overturn the primary
  because its 1D-only warmup zeroes the HTF condition throughout.

### Withdrawn
- **"H-B FAILED — remove `no_chase`, `anti_fomo`, `entry_wick`."** That conclusion rested
  on a bare comparison of two overlapping pooled means. With the paired statistic the
  tuning difference is −0.128pp on an interval that **contains zero**, and both holdouts
  point the other way. There is no version of this evidence that supports removing them.

### Also reversed (post-hoc, not a pre-registered criterion)
- H-A. The entry lost to random by 0.203pp on tuning and **beat** it by 0.727pp on the
  holdout year, intervals disjoint both times. The engine barely moved (−0.646 → −0.080);
  random entry fell from −0.443 to −0.807. The holdout year punished indiscriminate entry
  far harder.

### What reproduces
Only this: the sign of every headline flips with the period. That is STEP 1's finding —
*no component's predictive power survived a change of market or period* — arriving for the
five veto gates and for the assembled entry, neither of which STEP 1 tested.

### Added
- `scripts/entry_ic.py` — `rejected` arm via `split_by_gates()`, which asserts the subset
  property rather than assuming it; `--start` and `--htf-warmup` for the two holdout
  windows; a bootstrap interval on `kept − rejected`.

### Notes
- **No production file changed.** An INCONCLUSIVE primary licenses no edit in either
  direction.
- Breadth figures exclude symbols with fewer than 20 entries in either arm. Counting every
  symbol inflates them to 6/9 on both holdouts on the strength of symbols with one trade.

### Tests
- 116 → **121**: the kept/rejected partition and its failure mode, the daily-warmup rule
  admitting a symbol the strict rule rejects, and `--start` never cutting the warmup short.

---

## 2026-09-24 — research: the assembled entry loses to random entry

A pre-registered test of the one question this repository had never asked: does the
entry — 22 conditions, an adaptive threshold and five veto gates — pick better points
than a dart? Run on the sibling project's OKX 4h cache (10 tuning symbols, 39,762
candles from 2018, never touched here), four arms over identical candles, exits and
costs.

| arm | n | mean | 90% CI | PF | vs random |
|---|---:|---:|---|---:|---:|
| spotsignal | 1,872 | **−0.646pp** | [−0.805, −0.492] | 0.66 | **−0.203** |
| no_antichase | 4,060 | −0.577pp | [−0.696, −0.459] | 0.71 | −0.134 |
| donchian 20/10 | 133 | −0.058pp | [−0.675, +0.606] | 0.97 | +0.384 |
| random | 37,495 | −0.443pp | [−0.481, −0.406] | 0.76 | — |

- **H-A FAILED.** The interval lies entirely below random's mean, so the entry is not
  merely uninformative — it is worse than chance by 0.203pp per trade. Beat random on
  1 of 8 symbols.
- **H-B FAILED.** Ablating no_chase / anti_fomo / entry_wick improves the mean by
  0.069pp and more than doubles the entry count. Intervals overlap, so the honest claim
  is that there is no evidence the anti-chase gates pay for themselves.
- **H-C descriptive only.** Donchian 20/10 is the best arm on every statistic with two
  parameters, but n=133 and these are its own tuning symbols. A lead, not a finding.

### Added
- `scripts/entry_ic.py` — four-arm entry comparison against a count-matched random
  baseline over 20 seeds, reusing `backtest._simulate_forward` so no arm can drift from
  the shipped exit logic. Committed before it produced a figure.
- `signals/engine.py` — `gates_disabled`, mirroring the existing `disabled` and
  `threshold_override` knobs. No gate logic, weight or threshold changed.

### Fixed
- **The ablation knob was a no-op on first release.** Its `_off` collided with the name
  line 71 already binds to the condition-ablation set, so every gate guard read the wrong
  variable and the ablated arm came back a byte-identical copy of its control. Renamed to
  `_gates_off`. The first run was killed, not scored; the re-run reproduces the original
  figures for the three unaffected arms exactly.

### Notes
- **No production file changed as a result of this run** — `config.py`, `signals/`
  (beyond the additive knob), `trading/` and `run_bot.py` are untouched, and nothing
  should change on this evidence alone.
- Limits are recorded in the results document: one asset class, spot only, fixed
  threshold 4.3 against a live controller that moves 3.0–7.0, entries simulated
  independently so this measures an entry POINT and not portfolio sequencing.

### Tests
- 112 → **116**. Four cover the ablation knob, the first walking all five gates and
  asserting each both fires on a fixture and stops firing when ablated; one pins the
  exact name collision by passing `disabled` and `gates_disabled` together.

---

## 2026-09-24 — fix: cycle_log discarded every reason that explained a HOLD

`log_cycle()` stored `reasons[:10]`. The engine appends its veto lines *after*
the ~10 condition lines, so the slice dropped all of them — the one field that
says why the bot stood down never reached the database.

Measured on the live paper run (2026-08-30 → 2026-09-23, 586 futures + 151 spot
cycles): **195 cycles cleared the score bar and were then vetoed by an engine
gate. The stored veto reason survived for 3.** The string `No-chase` appears 0 times
in the VPS's 3.4 MB `paper_run.log` as well — the veto reasons existed only in
the terminal display, which nothing reads on an unattended host.

This matters more than an ordinary logging gap. CLAUDE.md keeps this run alive
for the database it produces ("worth more than the strategy that generated it"),
and the discarded field is the one that explains the bot's dominant behaviour:
across those 24 days the engine vetoed 127 of 139 scored futures cycles and 68
of 90 spot cycles.

### Fixed
- **`trading/history.py` — `_select_reasons()` replaces the flat slice.** Every
  decisive reason is kept unconditionally; the 10-line budget is now spent on
  the descriptive ones, and the engine's original ordering is preserved so a
  stored row reads the same as the terminal output. Decisive means a line
  carrying the `⛔` veto marker, or one of the two gates that force HOLD through
  a warning line instead (`forced HOLD` — macro; `downgraded to HOLD` —
  post-news re-validation).

### Notes
- **No decision logic changed.** `config.py`, `signals/`, `trading/paper.py` and
  `run_bot.py` are untouched. This changes what is written down, not what the
  bot does — no threshold, weight or gate moved.
- **`analyze.py` reports are unaffected.** Both of its `reasons` consumers
  filter `type != 'HOLD'`, and every veto forces HOLD, so the rescued lines
  cannot enter its condition-frequency histograms.
- **Phase 3 blocks were never affected by this bug** — they are logged
  separately to the `signal_blocks` table and are complete (`confidence_first`
  10×, `stale_cache` 63×, and so on). The gap was only ever the engine-level
  veto gates, which have no persistence of their own.
- **Rows already written cannot be recovered.** The fix applies from the next
  cycle after deployment; the first 24 days keep their truncated reasons.

### Tests
- 106 → **112**. Three of the six fail against the pre-fix code (veto past the
  budget, several vetoes at once, a forced HOLD carrying no marker); the other
  three pin invariants the fix must not break — the descriptive cap still holds
  at 10, engine ordering is preserved, and `_HOLD_PHRASES` is checked against
  `signals/engine.py` so a reword there fails loudly instead of silently
  dropping the reason from the log again.
- Verified end to end on real 4H data at the 2026-09-21 candle the live bot
  vetoed: the engine emits 13 reasons, the stored row now carries 11 — the
  10 descriptive lines plus `⛔ No-chase: price $85,928 > VWAP+0.5×ATR
  ($84,248)`, which the old slice discarded.

---

## 2026-09-22 — fix: final whole-branch review — exit_ic.py denominator integrity, hold/hour coupling pinned, doc corrections

Robustness and documentation fixes from the review that approved this branch
to merge. `config.py` is untouched, `backtest.py`'s exit logic is unchanged,
and no scored result above moves — the exit-mechanics experiment stays closed
and rejected.

### Fixed
- **`scripts/exit_ic.py` could not tell a complete grid from an incomplete
  one.** `main()`'s `except Exception` around `run_cell` caught a fetch
  failure and an internal bug (e.g. a lost `Pnls.time_exit` attribute)
  identically, logging both as "cell failed — skipped"; `AttributeError` and
  `KeyError` now re-raise instead of being swallowed. `rows_printed == 0` only
  ever caught *total* failure — 37 of 40 cells missing still exited 0 and
  printed nothing unusual; `main()` now computes `expected_rows` from years ×
  symbols × rules and `sys.exit(1)`s on any shortfall, per the
  pre-registration's fixed-denominator rule (§2: a failed cell "must be
  retried until it produces a row, not dropped"). `run_cell` now raises when
  `synth_entries` returns `[]` (frame too short for the rule table's warmup +
  tail) instead of letting an `n=0 mean_diff=+0.0000` row silently count
  against criterion 1 while contributing zero weight to the pooled mean.
- **`--only H1` was not restricted to `--mode spot`.** H1 has no futures cells
  (prereg §2/§5); running it against `--mode`'s default (futures) produced
  plausible-looking rows for a comparison the pre-registration never defines.
  Now rejected explicitly.
- **`rule.get("max_hold") or MAX_HOLD_CANDLES[timeframe]`** (`exit_ic.py`)
  silently substituted the timeframe default for an explicit `max_hold: 0`.
  Changed to an `is None` check.
- **`backtest.py`'s `TIME_EXIT` reachability rests on an unasserted
  invariant** — the `+2` loop-bound trick (see `6d085cd` above) is reachable
  only because `MAX_HOLD_CANDLES[tf] * hours_per_candle ==
  max_position_hours*` EXACTLY, for both modes. Added
  `test_max_hold_candles_matches_max_position_hours`, and softened the
  in-code comment at the loop bound from stating the coupling as though it
  were a guarantee to naming it as a dependency the test now enforces.

### Docs
- This file: the `_compute_stats` fix is a separate commit (`a63c3ca`) from
  the `TIME_EXIT` fix (`6d085cd`) in the entry below, not "the same commit";
  noted that the `TIME_EXIT` fix moves `open_until` for a position that now
  resolves one candle later than before — exact per-trade, not guaranteed
  per-sequence.
- `docs/superpowers/specs/2026-09-21-exit-results.md`: added a Limitations
  section (BUY-only entries, synthetic entries have no edge, stride-6
  overlapping windows — all already disclosed in the design spec §4.2, now
  stated in the document that actually gets quoted); committed the five
  confirmatory run logs and `confirmatory.sh` to
  `docs/superpowers/specs/2026-09-21-exit-run/` (~16 KB) since
  `.superpowers/sdd/.gitignore` is `*` and the local copies do not ship.
- `docs/superpowers/specs/2026-09-21-exit-mechanics-design.md`: corrected
  §4.2's claim that `exit_ic.py` mirrors `condition_ic.py`'s CLI including
  `--start/--end` and `--matrix` — it has neither, and per YAGNI should not
  gain them; the pre-registration pins calendar years.

### Tests
Six new tests cover the `exit_ic.py` fixes directly, each proving the failure
mode it closes rather than just the line changed — fetch is monkeypatched to
local fixtures, so none touches network/DB/exchange: an internal
`AttributeError` propagates instead of being logged as a fetch failure; an
intentionally incomplete grid (1 of 2 cells) exits 1; an empty entry set
raises instead of printing a row; `--only H1` without `--mode spot` is
rejected; `max_hold: 0` is honoured instead of silently defaulting. Suite:
**106/106**.

---

## 2026-09-22 — EXIT MECHANICS CLOSED: all three hypotheses rejected. Nothing ships.

Task 6 of the exit-mechanics plan. The confirmatory grid pre-registered in
`docs/superpowers/specs/2026-09-21-exit-prereg.md` was run and scored. Three
hypotheses, all registered before any cell of their grid was seen, **all three
rejected by their own criteria**. Full working:
`docs/superpowers/specs/2026-09-21-exit-results.md`.

### Result

| hypothesis | criterion | required | got |
|---|---|---|---|
| `H1` spot cap in candles | positive sign across cells | ≥ 16 of 20 | **6 of 20** |
| `H1` | pooled effect, all 6,405 entries | ≥ +0.05 pp | **−0.0957 pp** |
| `H1` | §5 additional criterion — **one conjunction**: `TIME_EXIT` share falls **and** per-trade P&L does not fall | ≥ 10 pp fall **and** `cand ≥ base` | **FAILED** — share fell 25.42 pp (that half met); P&L fell, **−0.6310 vs −0.5354 pp** (that half missed) |
| `H2` no post-TP1 tighten | positive sign across cells | ≥ 32 of 40 | **22 of 40** |
| `H2` | pooled effect, all 34,880 entries | ≥ +0.05 pp | **+0.0036 pp** |
| `H2` | both mode subtotals favour candidate | spot & futures > 0 | +0.0179 / +0.0003 pp — PASS by a hair |
| `H3` drop the 50/50 partial | positive sign across cells | ≥ 32 of 40 | **3 of 40** |
| `H3` | pooled effect, all 34,880 entries | ≥ +0.05 pp | **−0.0619 pp** |
| `H3` | both mode subtotals favour candidate | spot & futures > 0 | **−0.0812 / −0.0574 pp** |

100 cells across 5 assets × 4 years × 2 modes (BTC, ETH, BNB, XRP, LINK;
2020–2023), every cell producing a row, `unresolved=0/0` on all of them. BTC
2024–2025 was excluded as burned exploratory data; the non-BTC 2024–2025 reserve
holdout **was not read** and stays available.

### Nothing ships
No hypothesis met every applicable criterion, so **no value changes**.
`MAX_HOLD_CANDLES["4h"]` stays `18`, `max_position_hours_spot` stays `72`,
`trailing_post_tp1_factor` stays `0.8`, and the 50/50 partial at TP1 stays
enabled. `config.py` and `backtest.py` are untouched by this task;
`test_pipelines.py` stands at 100/100.

### The finding worth keeping
H1 split cleanly, and that is the useful part. Giving spot the same 72-candle
allowance futures already has does exactly what it was designed to do — the
`TIME_EXIT` share collapses from 25.5% of entries to 0.05%, clearing its
10-point bar by 15.4 — and per-trade P&L gets **worse** by 0.096 pp. Over the
1,631 pairs that differ, the candidate loses 0.376 pp each. The positions the
cap was cutting short were, on average, positions worth cutting short. The
spot/futures unit asymmetry is real; removing it costs money on 20 untouched
cells.

That is not a licence to try 36 candles. Every criterion was fixed before any
cell ran, and picking a new cap after seeing 72 fail is the move the
pre-registration exists to prevent.

H3's failure is evidence about a **three-part bundle** — the split, the inert
post-TP1 tighten, and the lost TP1 breakeven snap — not about the split alone
(prereg §7). Its registered execution-cost asymmetry (§7.1) biases *against* the
candidate by 0.075 pp on spot and 0.045 pp on futures, and was not corrected for:
the observed per-differing-pair deficit is ~0.58–0.62 pp, an order of magnitude
larger than the bias could explain.

---

## 2026-09-22 — feat: `partial_enabled` exit knob; pre-register exit-mechanics hypotheses

Task 5 of the exit-mechanics plan. Kept H3 ("the 50/50 partial beats a single
exit at TP2") rather than dropping it: the partial is a core exit mechanic
that had never been tested, the cost of testing it is a few lines plus one
test, and the repo's own answer to the multiple-comparison problem — `--only`,
reading a single committed row — already covers the concern that dropping a
hypothesis would address.

### Added
`_simulate_forward` (`backtest.py`) takes `partial_enabled` in `exit_params`,
defaulting to `True`. Guards the TP1/partial block on **both** the BUY
(`high >= tp1`) and SELL (`low <= tp1`) sides. When `False`, TP1 never fires —
`trailing_post_tp1_factor` goes inert on its own, since the trail factor is
already keyed off `partial_closed`, which then never becomes `True` — and the
TP2 check no longer waits on a partial that will never happen, so the position
still closes WIN at TP2 (100% of size, not 50%), or via the trailing stop, a
vol exit, or the time cap. `exit_params=None` and
`exit_params={"partial_enabled": True}` are both byte-identical to today's
behaviour; three new tests in `test_pipelines.py` (BUY, SELL, explicit-True)
cover it, on top of the existing suite staying green untouched.

`scripts/exit_ic.py` registers `H3` in `KNOWN` and the rule table as
`{"exit_params": {"partial_enabled": False}}` — the **candidate** arm is the
one with the partial disabled, so a pass means the partial does not earn its
place and a failure means it stands.

### Docs
`docs/superpowers/specs/2026-09-21-exit-prereg.md` — the pre-registration for
H1/H2/H3, committed before any confirmatory cell is run: exact rule dicts,
the 40-cell grid (20 for H1), the shared adoption criteria verbatim from the
design doc (sign consistency, effect size measured over all entries not
`n_eff`, no mode reversal), and the closing rule that criteria are not
revised after results are seen.

### Harness (review round 2, same day)
`scripts/exit_ic.py`'s `Pnls` gains a `.time_exit` counter alongside
`.unresolved`, incremented by `run_rule` whenever a trade resolves
`TIME_EXIT`. `run_cell` turns each arm's count into `time_exit_pct_base` /
`time_exit_pct_cand` — the share of ALL entries in the cell, the same
denominator already used for effect size — and `main()` prints both on every
row as `time_exit%=base/cand`. This is the field H1's registered "TIME_EXIT
share falls by ≥10pp" criterion is read from; it didn't exist when that
criterion was first written down, so it had to be added before any cell runs
rather than after. Covered by a new test
(`test_run_rule_counts_time_exit_share`) asserting the counter is per-entry,
not "TIME_EXIT appeared anywhere in the dataframe."

### Docs (review round 2, same day)
The pre-registration also picked up, all before any confirmatory cell: H2's
sign direction corrected (the rule dict already had the right candidate; the
prose didn't); H3 disclosed as a three-part bundle — the 50/50 split, the
post-TP1 tighten going inert, and, first missed, the TP1 breakeven snap also
disappearing — rather than a single clean variable; the execution-cost
asymmetry between H3's arms registered (the partial-taking baseline pays an
effective 1.5 sides of cost via its 50/50 blend, the candidate always pays
2.0 — 0.075pp spot / 0.045pp futures, biasing against the candidate, and
`_net_pnl` is deliberately left unchanged); `--stride` pinned alongside
`--symbols`/`--years`; every `RISK_CONFIG`/`FUTURES_CONFIG`/
`EXECUTION_CONFIG` value each hypothesis moves against pinned numerically to
a commit; the per-cell `mean_diff` criterion separated from the per-entry
`diff`/`win_share` it was easy to conflate with; and the unresolved-entries
rule (stay in the sample at 0.0, unconditionally, no threshold) registered.

### No behaviour change
`partial_enabled` is opt-in and off by default in the sense that omitting it
(or passing `True`) reproduces today's trades exactly — nothing the running
bot does changes.

---

## 2026-09-21 — fix: TIME_EXIT was unreachable — the backtest discarded slow trades

Task 3 of the exit-mechanics plan. Deliberate behaviour change, isolated in
its own commit so the before/after is reviewable — unlike Tasks 1 and 2,
which only added test coverage around `_simulate_forward`.

### Fixed
`_simulate_forward` iterated `age` from 1 to `max_hold` candles, while its own
time-exit check needs `age * mult > max_hours` to fire. Because
`max_hold * mult` equals `max_hours` exactly (18 × 4h = 72h, matching
`RISK_CONFIG["max_position_hours_spot"]`), the loop always ended one candle
before the branch could ever be true. `TIME_EXIT` was dead code in **both**
modes: every position still alive at the cap fell through to the `OPEN` row at
`pnl_pct = 0.00`, and `RESOLVED` excludes `OPEN` rows from every statistic —
so the backtest was discarding slow trades rather than measuring them.

The loop bound now extends by one candle
(`min(entry_idx + 2 + max_hold, len(df))`) so the age at which the time-exit
check first evaluates true is reachable. Every earlier iteration (ages
`1..max_hold`) is unchanged, so a trade that already exited on TP1/TP2/trailing
stop/vol-expansion still exits at exactly the same candle it did before this
fix — only a position that survived all of them gets the one extra candle
needed to close as `TIME_EXIT` instead of falling off the end.

That is exact **per trade**, not per sequence: a position that used to fall
through to `OPEN` at `candles_held == max_hold` now closes `TIME_EXIT` one
candle later, at `max_hold + 1`. In `run_backtest`'s walk that moves
`open_until` for that direction by one candle, which can admit or block a
different later signal — so a full backtest run is not guaranteed to reproduce
its pre-fix trade sequence beyond the position this fix directly resolves.

Measured on spot 2025 (`--start 2025-01-01 --end 2025-12-31`):

| | Before | After |
|---|---|---|
| Closed Trades | 2 | 4 |
| Open (max hold) | 2 | 0 |
| Total P&L | +1.37% | +2.56% |
| Win Rate | 50.0% (of 2 closed) | 75.0% (of 4 closed) |
| Profit Factor | 6.26 | 10.83 |

The "before" total is the two closed rows only (`-0.26%` LOSS, `+1.64%` WIN);
the two OPEN rows were excluded from it, but the total itself existed. Both
formerly-open positions now close `TIME_EXIT` at 19 candles with real P&L
(+0.95%, +0.24%) — exactly the +1.19% delta between the two totals, and the
reason Win Rate moves from 1-of-2 to 3-of-4 rather than climbing.

A pre-existing `_compute_stats` bug surfaced by this same run is fixed in the
same task, in a separate commit (`a63c3ca`, distinct from this fix's
`6d085cd`): it bucketed `losses` by `outcome != "WIN"` rather than by P&L
sign, which was equivalent while `TIME_EXIT` was dead code (every non-WIN row
had `pnl_pct <= 0`) but silently misfiled a profitable `TIME_EXIT` as a loss
the moment this fix made the branch reachable — an unpatched first run of this
backtest read Win Rate 25.0% and Avg Loss +0.31% for a run where 3 of 4 trades
made money. It also closed a live `ZeroDivisionError`: `profit_factor`'s guard
tested `sum(abs(...)) > 0` while the denominator divided by `abs(sum(...))` —
a bucket where positive and negative P&L cancel passes the former and zeros
the latter. `wins`/`losses` now split on `pnl_pct` sign and the guard tests
the same expression the denominator uses.

This moves the baseline that every exit hypothesis is judged against, which is
why it lands before the exit-mechanics test harness rather than after.

### Tests
`test_exit_time_cap_is_unreachable_today`, which pinned the defect, is
replaced by `test_exit_time_cap_fires_at_the_cap` (a position alive at the cap
must close `TIME_EXIT` at exactly `candles_held == 19`, with nonzero P&L) and
`test_exit_open_row_still_used_when_candles_run_out` (a frame that runs out of
candles — a data limit, not a hold limit — must still produce `OPEN`, not be
mislabelled `TIME_EXIT`).

`test_compute_stats_buckets_by_pnl_sign_not_outcome_label` covers the
`_compute_stats` bug directly, with fake trade dicts (no signal, no exchange,
no DB): a profitable `TIME_EXIT` alongside a real `LOSS` and `WIN` must bucket
as a win, and a loss bucket whose P&L sums to exactly zero must not raise
`ZeroDivisionError`. Suite: 90/90.

---

## 2026-08-30 — feat: cycle_log records the taker ratio, gold and VIX

Closes the gap noted when step 1 was closed. With development stopped, the
running bot's only remaining value is the record it builds — so a field fetched
and discarded is the one kind of loss that cannot be repaired later.

### Added
`taker_ratio`, `gold`, `gold_change`, `vix`, `vix_change` on `cycle_log`. All
five were fetched every cycle and thrown away.

They matter more than the average column. `backtest.py` must score funding,
long/short ratio, open interest, basis, taker ratio, gold and VIX as NEUTRAL
because **no free historical API serves them** — 7.5 of the 26.5-point futures
ceiling, permanently untestable against history. This log is the only place
that record can come from, and an hour that passes unrecorded is gone.

`_migrate_cycle_log()` adds the columns to databases that predate them, which
includes the one already running on the server. Spot rows leave `taker_ratio`
NULL rather than 0 — spot never fetches it, and a zero would read as a real
measurement to whatever analyses this data later.

### Tests
Values are written and read back; an absent taker ratio lands as NULL rather
than 0; and a database created without the columns gains them without
disturbing the rows already collected, twice in a row. Suite: 82/82.

---

## 2026-08-30 — STEP 1 CLOSED: no component survived. Development stops here.

### Result
Two hypotheses, both pre-registered before their data was seen, both rejected by
their own criteria:

| hypothesis | criterion | required | got |
|---|---|---|---|
| `macd` | positive sign across cells | ≥ 8 of 10 | **6 of 10** |
| `htf` | negative sign @ horizon 6 | ≥ 9 of 10 | **7 of 10** |
| `htf` | negative sign @ horizons 3 / 12 / 24 | ≥ 8 of 10 each | **7 / 6 / 8** |

17 conditions were examined across **29 cells** spanning 8 assets and 7 years
(BTC, ETH, SOL, BNB, XRP, ADA, LINK, DOGE, LTC, TRX, ETC, XLM, EOS; 2019–2025).
**Nothing held.**

The `htf` result was tempting to rescue: the effect strengthens with horizon
(|t| ≥ 2 in 2 cells at 3 bars, 6 cells at 24) and concentrates in TRX, ETC and
EOS. Moving the goalposts to horizon 24 after seeing that would be picking a
pattern, not testing one — the same error already made twice with this exact
condition. The pre-registration said failure on any criterion ends the search,
and it does.

### What this does and does not mean
It does **not** mean systematic trading cannot work, or that crypto has no
inefficiencies.

It means the 22 conditions in `signals/engine.py` contain no component whose
predictive power survives a change of market or period. Directional prediction
from public indicators is the most crowded version of the problem: the data is
free, the indicators are decades old, and there is no structural advantage on
this side of the trade. A null result here is the expected outcome, not bad luck.

Reaching it took one day and a few hours of compute. The alternative was a
multi-year paper run accumulating 15 trades a year toward the same conclusion
around 2031 — if the sample ever became large enough, which it would not.

### Project status
**Active development stops.** No parameter will be retuned; retuning weights
against noise is what produced the current `config.py`, and every one of those
values is now known to rest on 2–8 closed trades from mutually blocking
sequences.

**The paper run continues**, with a different purpose — see below.

### The run's remaining value: it is building a dataset that does not exist
`backtest.py` scores funding, long/short ratio, open interest, basis, taker
ratio, gold, VIX and the news overlay as NEUTRAL, because **no free historical
API serves them**. That is 7.5 of the 26.5-point futures ceiling and 3.5 of
22.5 on spot — permanently untestable against history.

Every cycle, the live bot fetches all of it. `cycle_log` already persists 37
fields hourly: funding rate, L/S ratio, OI change, basis, DXY, S&P 500,
stablecoin supply, BTC dominance, Fear & Greed, news sentiment, plus the full
technical snapshot.

A year of that is ~8,760 hourly observations of precisely the data no backtest
in this repository could ever use. For any future project — funding-rate
arbitrage among them — that record is worth more than the strategy that
generated it.

**Gap worth closing:** taker buy/sell ratio, gold and VIX are fetched every
cycle and discarded; `cycle_log` has no column for them. Every hour without
those columns is an hour of data that cannot be recovered later.

---

## 2026-08-30 — PRE-REGISTRATION: the final test, for `htf`

Recorded before the tool that runs it is finished, and before any of the data is
seen. **If this fails, the search ends — there is no third candidate.**

### Why there is a test at all
`macd` was rejected by its own pre-registered criteria (positive in 6 of 10
cells, needed 8; and −2.7 on LINK 2021). In the same output `htf` held a
negative sign in 10 of 10 fresh cells, which combined with the first matrix is
18 of 19 — the single exception being SOL 2023, the year SOL went from roughly
$10 to $100.

Announcing that would be exactly the error pre-registration exists to prevent:
picking a new winner from 17 candidates *after* the registered one failed. The
only legitimate way to use it is as a hypothesis for a fresh test, on data that
has never been looked at, with criteria fixed first.

Two honest caveats. We have now examined 17 conditions across 19 cells; with
that many looks, eventually finding *something* that appears to hold is close to
certain. And the same claim about `htf` was made and retracted yesterday, on a
sample that happened to exclude any violent trend.

### Hypothesis
The `htf` condition's contribution is **negatively** correlated with forward
returns — the HTF-alignment score points the wrong way.

### Data — untouched in asset and year
`LTC, TRX, ETC, XLM, EOS` × `2019, 2020`. None of these five assets and neither
year has been used in any measurement in this project.

### Pass criteria, all three required
1. Negative sign in **≥ 9 of 10** cells at horizon 6.
2. `|t| ≥ 2` in **≥ 3** cells.
3. Negative sign in **≥ 8 of 10** cells at **each** of horizons 3, 12 and 24 —
   a real effect keeps its sign as the holding period changes. `macd` was never
   put to this test; it is the discriminator that matters most.

Failure on any one criterion ends the search. No re-selection, no adjusted
thresholds, no fourth candidate.

---

## 2026-08-30 — search: 1 of 17 conditions held its sign across 9 markets

Step 1 of finding out whether there is any component worth building on. The bar:
a condition must hold its **sign** in every cell of BTC/ETH/SOL × 2023/2024/2025,
with |t| ≥ 2 in at least two. Spot 4H, 6-bar forward, ~2,180 candles per cell.

### Result: `macd`, and only `macd`
```
              BTC23  BTC24  BTC25  ETH23  ETH24  ETH25  SOL23  SOL24  SOL25
macd           +2.3   +2.8   +1.3   +1.3   +2.5   +2.1   +1.1   -0.2   +2.3
```
The weakest cell, SOL 2024 at −0.2, is effectively zero and passes only because
the filter treats |t| < 0.5 as no signal rather than as a negative one.

### Retraction: `htf` is not universally inverted
```
htf            -2.5   -3.1   -2.2   -4.9   -2.1   -2.8   +4.1   -2.4   -2.8
                                                          ↑
```
Eight of nine negative — then SOL 2023 at **+4.1**, strongly positive. 2023 is
the year SOL went from roughly $10 to $100; in a trend that violent, HTF
alignment does exactly what it was designed to do.

So `htf` is negative *except in a strong trend*, and the four BTC samples that
produced the earlier claim happened to contain none. The statement that it is
"inverted in every sample", repeated several times on 2026-08-29, is withdrawn.

### Why one survivor is close to meaningless
17 conditions were tested. Expected survivors from pure noise, by how
independent the cells really are:

| assumption | P(a condition holds sign) | expected survivors |
|---|---|---|
| 9 independent cells | 0.4% | 0.1 |
| effectively ~4 (correlated assets) | 12.5% | **2.1** |
| effectively ~3 | 25.0% | **4.2** |

BTC, ETH and SOL move together and the years are contiguous, so nine cells are
nowhere near nine independent samples. Under any realistic assumption, **one
survivor is fewer than chance alone would produce.** This search cannot
distinguish `macd` from a false positive.

### Next
`macd` is pre-registered as a single hypothesis and tested on data not used to
find it — BNB, XRP, ADA, LINK, DOGE × 2021, 2022 — with pass criteria fixed in
advance: positive sign in ≥8 of 10 cells, |t| ≥ 2 in ≥3, and sign stable across
horizons 6, 12 and 24. Testing one pre-registered hypothesis removes the
multiple-comparison problem entirely. Failure on any criterion ends the search.

---

## 2026-08-30 — finding: a threshold sweep does not measure selectivity

Investigating why the best threshold for 2024 was the worst for 2025. It is not
regime, and it is not noise in the usual sense. Two mechanisms, both structural.

### Lowering the threshold replaces trades, it does not add them

`spot 2024`, same window, two thresholds:

```
thr 4.3    $43,242 → LOSS  −2.62%
thr 2.8    $43,672 → WIN   +5.03%     ← the $43,242 trade is absent entirely
           $43,099 → WIN   +3.52%
```

`run_backtest` blocks a same-direction signal while a position is open
(`open_until`). A lower threshold fires an **earlier** signal, that position
stays open for 14 candles, and the trade the higher threshold would have taken
falls inside that window and never happens.

So a threshold sweep is not a selectivity dial along one fixed sequence of
trades. **Each value samples a different sequence.** "More selective" and "less
selective" are not what is being compared, and the results are non-monotonic by
construction rather than by chance — `spot 2024` gives −4.79% at 4.3, +0.35% at
3.5, and +3.71% at both 2.8 and 2.2.

### The samples are smaller than the signal count suggests

`⚪ OPEN` rows — positions still alive at `max_hold` — are recorded with 0.00%
and excluded from every statistic:

| run | signals | actually closed |
|---|---|---|
| spot 2024 @ 4.3 | 3 | **2** |
| spot 2024 @ 2.8 | 8 | **5** |

`−4.79%` is two trades. `+3.71%` is five. The "threshold inversion across years"
recorded an hour earlier in this session was a comparison of 2 trades against 5,
and is withdrawn.

### Consequence
Every threshold comparison in this project so far — including the original
5.2 / 4.3 calibration and yesterday's pruning experiment — compares samples of
2 to 8 closed trades drawn from mutually exclusive trade sequences. **No
threshold can be calibrated from a backtest this short**: the value that wins is
the one that happened to select a particular sequence, and that sequence will
not recur.

This is a better explanation than "the indicators are unstable" for why nothing
held across years today — conditions, weights and thresholds alike. The
measuring instrument produces samples that are both tiny and mutually blocking.

---

## 2026-08-30 — CORRECTION: the "profitable" backtest numbers were measured at the wrong threshold

Three entries below, the v2.9.0 release summary, and the v2.9.0/v2.9.1 tag
messages all report the system as profitable on spot in 2024 and 2025 and on
futures 2024 H1. **Those numbers were produced at thresholds roughly half the
configured ones**, and the claim does not survive re-measurement.

### How it happened
The figures came from the pruning experiment. `DISABLED_CONDITIONS` was
populated at the time, so `SPOT_MAX_SCORE` was 12.50 and the threshold derived
from it was **2.39**, not 4.3; futures likewise ran at **3.24**, not 5.2.
`--all-conditions` restores the condition set but **not** the threshold — the
threshold is computed in `config.py` at import, before any flag is read. So the
runs labelled "full set" scored every condition against a bar built for a pruned
one.

That made the comparison inside the pruning experiment self-consistent — both
arms used the same bar — but it made the absolute figures wrong, and those were
the ones quoted as the system's performance.

### The corrected picture, at the configured thresholds

| window | reported | actual |
|---|---|---|
| spot 2024 | +3.71%, PF 1.58, 8 trades | **−4.79%, PF 0.00, 3 trades** |
| spot 2025 | +0.55%, PF 1.23, 7 trades | +1.37%, PF 6.26, 4 trades |
| futures 2024 H1 | +0.64%, PF 1.39, 5 trades | **−2.49%, PF 0.00, 3 trades** |
| futures 180d 2026 | −2.40%, PF 0.00, 3 trades | unchanged |

**One of four windows is profitable, not three.** Confirmed by reproduction: a
threshold sweep reproduces `+3.71%, PF 1.58, 8 trades` at 2.8 and 2.2, and
`SIGNAL_THRESHOLD=3.24` reproduces `+0.64%, PF 1.39, 5 trades` exactly.

### What the sweep also showed
```
spot 2024   thr 4.3 → −4.79%   3.5 → +0.35%   2.8 → +3.71%   2.2 → +3.71%
spot 2025   thr 4.3 → +1.37%   3.5 → +0.92%   2.8 → +1.33%   2.2 → −1.39%
```
The best threshold for 2024 is the second-worst for 2025, and the best for 2025
is the worst for 2024. That is the same instability the cross-year condition
sweep found: no value holds. Choosing a threshold from one year selects close to
the opposite of what the next year needs.

### Consequence
The recommendation to lower the bar and add assets is withdrawn. It assumed an
edge that needed more samples; these numbers do not support that premise.
Multiplying an unproven system across five assets yields five times the data
about the same uncertainty.

Earlier entries are left as written rather than edited, with this correction
above them — the same convention used for the two conclusions overturned on
2026-08-29.

---

## 2026-08-30 — fix: the run log was hard to read, in two ways

Both surfaced from the deployed log itself. Neither affects trading; both affect
whether weeks of that log can be read.

### Fixed
- **A normal stop printed a traceback.** systemd sends SIGINT (`KillSignal` in
  the unit) and it lands in the loop's `time.sleep()`, so `systemctl stop` ended
  in `KeyboardInterrupt` with a full traceback. Under `Restart=always` that is
  one fake traceback per restart, in the file whose entire purpose is that a
  real one stands out. `_run()` now treats an interrupt as what it is; `atexit`
  still closes the database.

- **Terminal progress output garbled the file.** Under systemd stdout is a file,
  and a file is not a terminal: ANSI escapes are stored verbatim and `\r`
  overwrites nothing, so each spinner line piled onto the line that followed it
  — `Phase 4  Telegram sent  (1 message)ions...` in the deployed log. Colour is
  now conditional on `sys.stdout.isatty()` in both `run_bot.py` and
  `signals/terminal.py`, and `_loading()` is dropped entirely off a terminal
  since the `_ok()`/`_err()` that follows carries the same information plus the
  outcome. Verified: 0 escape sequences and 0 carriage returns in piped output.

### Tests
An interrupt must return rather than raise; piped output must contain no
escapes, no carriage returns and no spinner text while keeping the real lines;
and the stripping must be conditional rather than a removal. Suite: 79/79.

---

## 2026-08-30 — fix: the news layer ran on 17% of its own data

Found while checking for more of what the macro-timezone bug turned out to be:
an assumption about external data that nothing ever tested.

### Fixed
- **RSS timestamps were parsed order-dependently.** `pd.to_datetime(errors=
  'coerce')` infers one format from the first non-null element and coerces
  everything that does not match to `NaT`. The feeds mix RFC 2822 spellings —
  FinancialJuice ends in `GMT`, CoinTelegraph, CoinDesk, BeInCrypto and Decrypt
  in `+0000` — so whichever scraper happened to be written first decided which
  rows survived. On the live CSV: **3 of 18 rows parsed, and reversing the row
  order flipped which 3.** After the fix, 18 of 18 parse and the rows passing
  the 24-hour freshness filter go from 2 to 15.

  `crypto_score` was therefore computed from a fraction of the headlines that
  had been collected, selected by ordering rather than content — and since
  FinancialJuice carries macro and geopolitical wires rather than crypto ones,
  the surviving subset was systematically the wrong one. `news_scraper.py`
  already used `email.utils.parsedate_to_datetime` for its own staleness
  filter; `sentiment.py` now uses the same parser.

- **Four handlers that changed trading behaviour said nothing.** Each returned a
  default that reads as neutral and is not:
  - regime classification failure → `UNKNOWN`, which zeroes the threshold bump
    **and** makes `_is_counter_trend_regime()` return False, so the
    counter-trend gate stops blocking anything;
  - ADX pre-compute failure → `0.0`, halving the MACD crossover weight
    (1.5 → 0.75) for the whole cycle;
  - news CSV failure → the entire sentiment layer absent;
  - unparseable `opened_at` → the time exit disabled for that position, which
    can then never age out.

  All four now log. `signals/engine.py` had no `logger` at all, so the two
  warnings added there would have raised `NameError` inside an except block —
  visible only once something else had already gone wrong.

### Tests
Failures are injected into `classify_regime`, `calculate_adx` and the news
reader; each must both survive and log. Order-independence of the timestamp
parser is asserted across three orderings, since that is the actual invariant
the old code broke. Suite: 76/76.

---

## 2026-08-30 — fix: the macro calendar is UTC, not Eastern Time

### Fixed
`check_upcoming_macro_events()` parsed ForexFactory timestamps as
`America/New_York`. The feed publishes in **UTC**. Verified against five events
whose release times never move:

```
Non-Farm Payrolls      08:30 ET   feed says 12:30pm  = 12:30 UTC
Unemployment Claims    08:30 ET   feed says 12:30pm  = 12:30 UTC
ADP Non-Farm           08:15 ET   feed says 12:15pm  = 12:15 UTC
ISM Manufacturing PMI  10:00 ET   feed says  2:00pm  = 14:00 UTC
JP Industrial Prod.    08:50 JST  feed says 11:50pm  = 23:50 UTC (prev day)
```

Under an Eastern reading NFP would print as 8:30am. It does not.

Every event was therefore placed **four hours late** in summer and five in
winter, and both halves of that were harmful. For the 12 September NFP:

```
real gate window   10:30 – 12:30 UTC
window used        14:30 – 16:30 UTC
```

The gate stayed **open through the actual release**, so the bot traded straight
into it unprotected — and then fired two hours after the event had passed,
forcing HOLD and MACRO_CLOSE on every open position for nothing. A protection
that was simultaneously absent when needed and destructive when not.

This was flagged as unverified on 2026-08-29 and carried into the v2.9.0 paper
run before anyone fetched the feed to check.

### Tests
Four fixed-time events pin the mapping without needing the network, plus an AST
guard that the parser uses no named timezone — a regression here is silent, the
gate keeps firing, just at the wrong hours. Suite: 71/71.

---

## 2026-08-30 — feat: `analyze.py --db`

The paper run lives on a server; analysis runs on a workstation. `DB_PATH` was
hard-coded, so the only way to read the run's data locally was to `scp` over the
local database — destroying the only copy of whatever it held, and making two
hosts' reports indistinguishable afterwards.

`--db PATH` points the report anywhere. Every non-JSON run now opens with its
source file, size, and the span of cycles it covers, so a report can be
attributed after the fact.

Tests: `--db` redirects the connection and the report names the file; the flag
still defaults to the local database. Suite: 69/69.

---

## v2.9.0 — 2026-08-30

24 commits since v2.8.0. The theme is measurement: most of this release is
about finding out that the tools used to judge the strategy were themselves
wrong, fixing them, and then honouring what they said afterwards — including
when that overturned a conclusion recorded earlier in the same release.

### The backtest was not measuring what it claimed
Ten defects in the harness every tuned parameter had been measured against:

- The futures backtest simulated **~30 days and reported 90**. Binance caps a
  single `fetch_ohlcv()` at 1000 rows without signalling truncation.
- **HTF was structurally disabled.** Resampling the base timeframe cannot
  produce 200 daily bars from 90 days, so spot's 1W trend was NEUTRAL at every
  index and `aligned` was permanently False — zeroing the largest weight after
  divergence. The daily "EMA200" was an EMA50.
- The 24-hour wick window was **swapped between modes** (96h on spot, 6h on
  futures).
- Execution costs were charged **once on TP2 and twice on trailing exits** —
  precisely the trade-off the trailing factors were tuned on.
- Two entry gates live applies were missing, making the harness *looser* than
  live rather than conservative.

### Risk controls that did not control
- **The circuit breaker never measured drawdown.** It read
  `max(0, -cumulative_pnl)`, which reports 0% for an account 18% below its peak
  but still net positive.
- `.env.example` shipped threshold overrides uncommented, so any deployment
  that copied it ran with the adaptive controller switched off entirely, at a
  looser bar than the tuned defaults.
- The spot cache stored its entry by reference, so Phase 3 edits — a
  breaker-forced HOLD, a pyramid's tightened stop — became the base signal
  replayed for the rest of the 4H candle.

### New measurement tooling
`--walk-forward N`, `--costs`, `--gates`, `--disable`, `--all-conditions`,
`--start/--end`, and `scripts/condition_ic.py` with a horizon sweep. Every
condition now emits its own contribution through a read-only checkpoint,
verified inert against 63 candles.

### What the tooling then said
- **Almost nothing in the scoring stack is stable across years.** Tested on
  2024 against 2025 in both modes, `ema200` runs +3.5 then −2.2, `macd` +1.4
  then −4.7; `mfi` and `rsi` flip sign *significantly in both directions*. Only
  `htf` keeps its sign — negative in all four samples.
- **The gates thin rather than select.** Trades they let through are worse per
  trade (−0.799%) than the ones they reject (−0.557%); total loss falls only
  because count does.
- **The pruning experiment failed.** Dropping the nine conditions with no stable
  predictive power made results worse out-of-sample, so `DISABLED_CONDITIONS` is
  empty and scoring is unchanged. The machinery stays for the next attempt.

### Two conclusions recorded in this release were later overturned by it
"The gates are carrying the system" came from comparing sums over unequal trade
counts. "Trend-following works, mean-reversion doesn't" came from two
overlapping 2026 samples and did not survive a genuine out-of-sample test. Both
retractions are in the entries above rather than edited away.

### Deployment
`deploy/setup.sh` and a systemd unit, both written for an unattended
multi-week run: it refuses to proceed unless Binance answers 200 from the host,
installs Python 3.14 through uv without touching the distro interpreter, adds
swap below 2 GB of RAM, records a run manifest **before** anything writes to the
database, and enables the service only after a full verification cycle passes.

### Validation status
**Unvalidated.** The paper run this release exists to enable has not produced a
sample yet. Over 2024 and 2025 the unmodified system is profitable on spot in
both years (+3.71% PF 1.58, +0.55% PF 1.23) and on futures 2024 H1 (+0.64% PF
1.39) — roughly 15 trades in total, far too few to call an edge.

Tests: 67/67, up from 39.

---

## 2026-08-30 — fix: session/regime bumps apply in full again

Closes the fifteenth review finding, the one held back for a decision.

### Fixed
`market_data._get_adaptive_threshold()` already ends with
`max(base - step, t_min)`, so the base it hands the engine is never below the
mode minimum. Re-applying that same floor after the session and regime bumps
therefore discarded every negative one whenever the controller had walked the
base down to its floor — `max(4.0 − 0.25 − 0.25, 4.0)` — which is exactly the
state a lower bar is meant to answer. Only the +0.5 Asia bump ever survived,
leaving the mechanism one-directional.

The mode minimum governs the adaptive **base**. The bumps are a transient layer
above it and now move the effective bar past it:

```
futures  base 4.00  regime −0.25  session −0.25  →  effective 3.50
spot     base 3.00  regime −0.25  session −0.25  →  effective 2.50
```

What remains in the engine is a single absolute sanity floor
(`_ABS_MIN_THRESHOLD = 0.5`): below that a threshold stops being a bar and
becomes an off switch.

This supersedes the per-mode floor added earlier in this branch. That change
fixed a real bug — the floor was hard-coded to 3.0, the *spot* minimum, applied
to both modes — but fixed it in the wrong place, duplicating a clamp the
controller already owns.

### Tests
The three tests that encoded the old contract are replaced by four that encode
the new one: bumps apply in full in both modes, the effective bar is allowed
below the base floor, the sanity floor holds against a pathological override,
and an AST check that the engine no longer references either mode minimum —
text search would trip on the comment explaining why. Suite: 67/67.

---

## 2026-08-30 — fix: remaining code-review findings

Second pass on the 15-finding review. Fourteen are now closed; the fifteenth is
a behavioural question recorded below rather than changed unilaterally.

### Fixed — measurement correctness
- **The gate counterfactual compared a filtered numerator with an unfiltered
  count.** `taken_pnl` excluded OPEN rows while `n_taken` counted them, and
  every OPEN shadow (`_simulate_forward` never returns None — it falls through
  to an `"OPEN"` row at max_hold) padded the blocked denominator with a zero.
  Both sides now filter on a single `RESOLVED` tuple. **Re-measured: the
  earlier conclusion survives** — taken −0.799%/trade vs blocked −0.557%/trade,
  so the gates still thin rather than select. The figures moved (blocked 46 → 47,
  −26.76% → −26.16%) because the trailing fix below changed some outcomes.
- **The backtest trailed futures wider than the bot does.** After TP1 it pulled
  the trail to `entry − 0.5×ATR` in both modes; `trading/paper.py` does that for
  spot only and snaps futures to breakeven. Futures win rate and profit factor
  were systematically overstated, and the trailing factors were tuned against
  those numbers.
- **Per-gate verdict called a gate "COSTS money" before checking redundancy.**
  A gate with `only == 0` changes no trade if removed; that is the more
  actionable fact and now wins the label.
- **`analyze.py` counted infrastructure skips as trading gates.** The rewrite
  dropped the old explicit exclusion while this branch added a `stale_cache`
  block that fires on up to 3 of every 4 cycles. On sample data it took 82% of
  the histogram, pushing both real gates under the display threshold and
  deflating entry conversion. Infrastructure skips are now excluded and
  reported separately.

### Fixed — robustness
- **`--gates` crashed on the period it exists to investigate.** With no taken
  trades `run_backtest` returned `{"blocked": [...]}`, which is truthy, so
  `print_backtest_results` fell past `if not stats` and raised `KeyError:
  'start_price'`. It now guards on a key real stats always carry.
- **A failed HTF fetch aborted the whole backtest.** `_load_htf_series` sits
  outside any try and indexed `d.index[0]` unguarded, so a transient error, a
  geo-block, or a span the exchange has no bars for killed the run — where the
  per-candle try/except it replaced degraded to `htf=None` and continued. It now
  degrades with a warning, which also un-breaks `scripts/backtest_offline.py`:
  that script patches `fetch_ohlcv_df`, and the HTF loader bypasses it by design.

### Changed
- `_htf_at` binary-searches precomputed bar close times instead of rebuilding a
  DatetimeIndex, a boolean mask and a DataFrame slice per candle. The old form
  was O(candles × htf_bars); `scripts/condition_ic.py` pays it once per candle
  across 180–400 days.
- Removed `_simulate_forward`'s dead `ec` parameter — it implied a per-call cost
  model that stopped existing when `_costs()` moved to module scope — and an
  unused `datetime` import left by `_candle_utc_hour`'s deletion.
- `CLAUDE.md`: the documented `generate_signals` signature was missing
  `disabled`; the "thresholds should be ~25–30% of max" rule contradicted
  `config.py`, which now pins 19.6% / 19.1%; `CONDITION_MAX`,
  `DISABLED_CONDITIONS`, `_contributions` and the six new backtest flags were
  undocumented.

### Recorded, not changed
**The per-mode threshold floor makes the negative session/regime bumps inert on
futures.** `get_adaptive_threshold()` already clamps the base at
`THRESHOLD_MIN`, so `mode_min = min(THRESHOLD_MIN, threshold)` is 4.0 whenever
the controller has walked the base down to its floor — and
`max(4.0 − 0.25 − 0.25, 4.0)` discards both the US-session and TRENDING bumps.
Only the +0.5 Asia bump ever survives, so the mechanism became one-directional
at exactly the moment a lower bar is the point. This is a consequence of the
floor fix earlier in this branch; changing it again alters live scoring, so it
waits for a decision rather than being reverted mid-stream.

### Tests
Suite: 66/66. The `_htf_at` tests were updated to the new
`(series, close_times)` frame contract and now also assert that an empty frame
set returns `None` instead of raising.

---

## 2026-08-29 — feat: condition-set machinery; the pruning experiment failed

Option (a) from the review — prune the scoring stack — was implemented,
measured, and **rejected on the evidence**. The machinery stays, the pruning
does not.

### Added
- **`config.CONDITION_MAX`** — the per-condition BUY-side ceiling, keyed by the
  engine's attribution names. It was a comment table; it is data now because the
  ceiling and the thresholds have to move together when the condition set does.
  Verified to reproduce the documented 22.50 / 26.50 exactly.
- **`config.DISABLED_CONDITIONS`** — the active set, honoured by
  `generate_signals(disabled=None)`. `--disable a,b` adds to it for one run;
  `--all-conditions` ignores it.
- **Thresholds derived as a fraction of the ceiling** rather than absolute
  numbers. Pruning lowers the ceiling, and an absolute bar would silently become
  a stricter one — an experiment that changed the condition set would then be
  measuring two changes at once. The fractions reproduce 5.2 / 4.3 / 4.0 / 8.0 /
  3.0 / 7.0 exactly at the pre-pruning maxima, so the mechanism itself moves
  nothing.
- **`backtest.py --start / --end`** so one period can be tested against another.

### The experiment
Hypothesis: the nine conditions with no stable candle-level predictive power
(`htf`, `cmf`, `vwap`, `rsi_divergence`, `support_resistance`,
`effort_vs_result`, `volume`, `candlestick`, `obv`) are dead weight, and
dropping them leaves the same result with far fewer parameters.

First attempt confounded two changes — a smaller condition set *and* a bar that
had moved relative to the score distribution. Signals fell 8 → 2 and the result
looked catastrophic. Isolating it by calibrating the pruned threshold on 2024 to
match the full set's signal count, then applying that threshold unchanged to
2025:

| window | full set | pruned set |
|---|---|---|
| spot 2024 (calibration) | +3.71%, PF 1.58, 8 signals | +2.84%, PF 1.75, 6 signals |
| spot 2025 (out-of-sample) | **+0.55%, PF 1.23**, 7 signals | **−1.33%, PF 0.51**, 5 signals |
| futures 2024 H1 | **+0.64%, PF 1.39**, 5 signals | **−0.82%, PF 0.00**, 1 signal |

The full set wins in all three windows. `DISABLED_CONDITIONS` is therefore
empty and scoring is unchanged.

### What this says
The candle-level measurement and the trade-level one disagree, and both can be
right. Marginal IC asks whether a condition predicts the next N bars *across
every candle*; this system trades on the thin tail where the combined score
clears a bar. A weak, weakly-correlated component can contribute nothing on
average and still improve the ranking at that tail. Ablation over all candles
does not measure the thing the system actually uses.

With ~15 trades across both years, neither result is conclusive — which is the
reason to keep the mechanism and act on neither.

### Correction
Earlier entries described this system as loss-making in every test. That was
drawn from the trailing 2026 window, where it produces almost no signals. Over
2024 and 2025 the unmodified system is **profitable on spot in both years**
(+3.71% PF 1.58, +0.55% PF 1.23) and on futures 2024 H1 (+0.64% PF 1.39). The
sample is far too small to call an edge, but "every test is negative" was wrong
and came from generalising one window.

### Tests
- Thresholds track the active set; `CONDITION_MAX` covers every condition the
  engine scores; `disabled=None` applies the configured set while an empty
  collection scores everything. Suite: 65/65.

---

## 2026-08-29 — fix: gate counterfactual reports per-trade, not just totals

### Fixed
- **The counterfactual's headline number was misleading.** It reported that the
  gates turn a −29.16% ungated result into −2.40%, which reads as the gates
  carrying the system. Comparing totals across different trade counts cannot
  show that. Per trade:

```
             trades     total   per trade
  Taken           3    -2.40%     -0.799%
  Blocked        46   -26.76%     -0.582%
  Ungated        49   -29.16%     -0.595%
```

  **The trades the gates let through are worse per trade than the ones they
  reject.** Total loss fell only because count fell from 49 to 3 — the effect
  any filter of that severity produces on a negative-expectancy system,
  including a random one. The gate set has negative selection value on this
  window, not positive.

  The report now prints per-trade P&L per gate and for each bucket, and says
  explicitly whether the gates are selecting or merely thinning.

### Correction
This retracts the second reading recorded under "feat: entry-gate
counterfactual" — *"the gates are carrying the system, not the score"*. They are
not carrying it. That conclusion came from comparing sums over unequal counts,
which is exactly the error the per-trade column now makes impossible to repeat.

Note also that `confidence_first`, the gate with the most unique blocks, is
itself a threshold on the score (`strength >= threshold × 1.2`), so "keep the
gates, drop the scoring stack" was never a coherent split to begin with.

---

## 2026-08-29 — feat: explicit date ranges + 2024 vs 2025 replication

### Added
- **`signals/ohlcv.py:_fetch_ohlcv_range()`** and `fetch_ohlcv_df(since=, until=)`
  — page *forward* through an explicit span. `_fetch_ohlcv_paged()` walks
  backwards from now, so every sample it can produce ends today and overlaps
  every other one; independent replication was not available at all.
- **`scripts/condition_ic.py --start / --end`**, with HTF warmed from before the
  window opens so the opening weeks are not scored on half-formed indicators.
- `backtest.py:_load_htf_series(start=, end=)` for the same reason.

### Measured — 2024 vs 2025, two modes, non-overlapping years
t-statistic range across horizons; **bold** = |t| ≥ 2 somewhere in the sweep.

| condition | fut 2024 | fut 2025 | spot 2024 | spot 2025 |
|---|---|---|---|---|
| `htf` | **−3.7 → −5.9** | −1.0 → −1.7 | **−2.5 → −3.6** | −0.7 → **−3.8** |
| `cmf` | **−3.1 → −3.0** | **−2.5 → −3.5** | flat | −0.3 → −1.9 |
| `ema200` | +1.8 → **+3.5** | **−2.6 → −2.2** | +0.6 → +1.9 | +0.5 → +1.8 |
| `macd` | +1.5 → +1.4 | **−2.8 → −4.7** | **+2.9 → +2.4** | +0.1 → +1.8 |
| `mfi` | **−2.0 → −5.6** | **+3.2 → +2.1** | **−3.6 → −3.0** | +0.4 → +1.5 |
| `rsi` | −0.8 → **−3.8** | **+2.4 → +2.6** | **−2.1 → −0.9** | +1.2 → +0.6 |
| `adx` | +0.7 → **+5.8** | −1.5 → +0.9 | +1.2 → +1.7 | **−2.5 → −3.6** |
| `extreme_cluster_penalty` | +1.8 → **+3.4** | +0.3 → −1.2 | **+3.0 → +2.2** | **−2.0 → −2.8** |
| `rsi_divergence` | +1.0 → **−3.3** | +0.8 → **−3.0** | −1.1 → **−3.2** | +1.0 → **+3.5** |

**This overturns the reading recorded in the previous commit.** That entry
concluded "the trend-following conditions point the right way and the
mean-reversion conditions point the wrong way", from two overlapping 2026
samples. Across separate years it does not hold: `ema200` runs **+3.5 in 2024
and −2.2 in 2025**, `macd` **+1.4 then −4.7**, and `mfi` and `rsi` flip sign
*significantly in both directions*. The earlier pattern was a property of the
2026 window, not of the indicators. Overlapping samples produced a confident
conclusion that a genuine out-of-sample test destroyed.

What survives:
1. **`htf` is negative in all four samples** (significant in three). It is the
   only condition that never changes sign, and it carries the largest weight in
   the engine after divergence.
2. **`cmf` is significantly negative in both futures years.**
3. **Everything else is regime-dependent.** Several conditions clear |t| ≥ 2 in
   *opposite directions* between years — `extreme_cluster_penalty` +3.0 then
   −2.8 on spot, `rsi_divergence` −3.2 then +3.5. A fixed weight cannot serve
   both years; the question is not what weight to pick but whether a fixed
   weight is the right structure at all.

### Not changed
Still no weight touched. The finding that matters is not "invert `htf`" — it is
that the scoring stack's parameters are being asked to hold constant across
regimes in which the underlying relationships reverse.

### Tests
- Range fetch walks a requested span past the exchange cap without overlap or
  reorder, and terminates at the end of history. Suite: 62/62.

---

## 2026-08-29 — feat: horizon sweep + condition ablation

### Added
- **`scripts/condition_ic.py --horizons 3,6,12,24,48,72`** — every horizon from
  one pass (the engine loop is the cost; forward returns are a shift). A
  condition that predicts something keeps its sign as the holding period moves;
  one that flips is reading a different phenomenon at each scale and a fixed
  weight cannot serve both.
- **`backtest.py --disable htf,mfi,rsi`** — exact condition ablation. It reuses
  the attribution checkpoints: a disabled condition has the accumulators rolled
  back to their pre-condition values, so an ablation run cannot drift from the
  real scoring path and no condition body was touched. Flags a condition sets
  for later blocks (`_rsi_os` and friends) are deliberately *not* unset.

### Measured — the sweep replicates across two samples
FUTURES 1H / 180d and SPOT 4H / 400d, t-statistic by forward horizon:

| condition | futures (3→72b) | spot (3→18b) | reading |
|---|---|---|---|
| `ema200` | +0.4 → **+5.0** | +0.9 → **+2.4** | correct, strengthens with horizon |
| `cmf` | −0.6 → **+5.0** | −0.1 → **+3.3** | correct at longer horizons |
| `adx` | −0.1 → **+3.9** | +1.3 → +1.8 | correct |
| `macd` | +0.7 → **+4.1** | **+2.2** → +0.3 | correct |
| `htf` | **−3.1 → −4.9** | **−2.3 → −6.1** | **inverted at every horizon, both samples** |
| `mfi` | −0.7 → **−4.4** | −1.1 → **−3.0** | **inverted** |
| `rsi` | +0.3 → **−2.4** | −1.3 → **−2.2** | **inverted** |
| `bollinger` | −0.3 → **−4.0** | flat | inverted in futures |

The pattern is coherent: **the trend-following conditions point the right way
and the mean-reversion conditions point the wrong way.** On these samples an
oversold reading was followed by more downside, not a bounce. `htf` is the
outlier — a trend condition that reads backwards, and the most consistently
anti-predictive thing in the engine while carrying the largest weight after
divergence.

Three of the largest weights in the scoring stack — `htf` (2.0), `rsi` (1.5),
`mfi` (1.5) — are anti-predictive on both samples. That is a plausible
mechanism for the counterfactual result in the previous commit, where the
ungated engine produced 49 signals worth −29.65%.

### Ablation, 180-day futures
```
baseline            3 trades   -2.40%
--disable htf       1 trade    -1.14%
--disable htf,mfi,rsi   no signals at all
```
Directionally consistent with the sweep, but n=3→1 settles nothing. That is the
point: the trade-level test cannot resolve this question at 12 signals a year,
which is why the candle-level measurement exists.

### Not changed
No weight was touched. Both samples are BTC and overlap in time, the
observations are autocorrelated, and the era is one regime. The evidence is
strong enough to investigate and not strong enough to re-weight on.

### Tests
- Section 14 — contributions sum to the scores, ablation subtracts exactly one
  condition and nothing else, empty ablation is a no-op. Suite: 60/60.

---

## 2026-08-29 — feat: per-condition predictive power (scripts/condition_ic.py)

### Added
- **`signals/engine.py` per-condition attribution.** `generate_signals()` now
  emits `signal['_contributions']` — the buy/sell delta each numbered condition
  contributed. Implemented as checkpoints that only *read* the accumulators, so
  it cannot alter a score: verified across 63 candles against the previous
  commit with zero differences in `buy_score`, `sell_score` or signal type, and
  the contributions summing exactly to the final scores.
- **`scripts/condition_ic.py`.** The full system fires ~12 times a year and can
  never be validated on its own trade count; its components are evaluated on
  every candle. This scores each condition's contribution against the forward
  return over thousands of observations and reports fire rate, rank IC, mean
  forward return when bullish vs bearish, the spread between them, and a Welch
  t-statistic.

### Measured
FUTURES 1H, 180 days, 6-bar horizon — 4314 candles, baseline drift +0.027%:
```
htf                       100%  IC -0.013   edge -0.138%   t -3.5
obv                       100%  IC -0.052   edge -0.057%   t -1.8
stoch_rsi                  51%  IC +0.039   edge +0.074%   t +1.8
… 13 more, all |t| < 2
Distinguishable from noise: 1/16 — and it is inverted
```
SPOT 4H, 400 days, 3-bar horizon:
```
htf                       100%  IC -0.053   edge -0.142%   t -2.3
macd                      100%  IC +0.017   edge +0.131%   t +2.1
Distinguishable from noise: 2/16
```
Two findings, stated as findings and not acted on:
1. **The HTF condition scores backwards in both runs** — different mode,
   timeframe, period and horizon, same sign, both |t| ≥ 2. It carries the
   largest weight in the engine after divergence (up to +2.0).
2. **Almost nothing else separates from noise.** 14 of 16 measurable conditions
   in futures, 14 of 16 in spot.

The report prints its own caveat: consecutive candles share overlapping forward
windows, so the observations are autocorrelated and these t-statistics are
optimistic. `|t| ≥ 2` means "worth investigating", not "proven".

### Found, not fixed
- **Condition 16 (S/R proximity) can never fire.** `detect_support_resistance()`
  only returns levels at least `tolerance` = 0.5% away from the close, while the
  condition scores only when a level is within 0.2×ATR. Measured over 300
  candles per timeframe: nearest level is ≥0.504% away, the proximity window
  reaches at most 0.270% (1H) / 0.373% (4H). The ranges cannot overlap, in
  either mode — so `✓ Bouncing off support` has never once been printed, and
  both MAX_SCORE constants overstate by 0.75. Fixing it means choosing a new
  parameter (widen the window, lower the detector tolerance, or delete the
  condition); that choice should be measured, not guessed.

---

## 2026-08-29 — feat: entry-gate counterfactual

### Added
- **`backtest.py --gates`** — every signal an entry gate rejects is also
  simulated forward, so each gate can be judged on what it *threw away* beside
  what it saved. Each of these gates was added to erase one specific losing
  trade; that is easy after the fact, and nothing had ever measured the winners
  that went with it.
- `_passes_entry_gates()` became `_failing_gates()`, returning **every** gate
  that rejects a signal rather than the first. With an early return whichever
  gate is checked first absorbs all the credit and the ones behind it look
  inert — useless for deciding what to prune. The report separates `blocked`
  (any gate would have caught it) from `only` (no other gate would have).
  Counterfactual entries obey the same one-position-per-direction rule as real
  trades, so a setup that re-fires for ten candles is counted once.

### Measured — 180-day futures run
```
gate                 blocked  only   won    net P&L  verdict
confidence_first          36     3     5    -22.16%  saves money
trend_confluence          31     0     4    -17.65%  redundant
fakeout_first             32     0     4    -16.77%  redundant
regime_counter            23     1     3    -12.77%  saves money
reentry_first             17     0     1     -9.71%  redundant
psy_sl_first               7     0     0     -4.21%  redundant
sr_first                   1     0     0     -2.00%  redundant

Taken     :   3 trades    -2.89%
Blocked   :  46 trades   -26.76%
Ungated   :  49 trades   -29.65%
```
Two readings worth recording:
1. **Five of seven gates are fully redundant on this window** — 0 unique blocks.
   Removing them would not change a single trade taken. Only
   `confidence_first` (3 unique) and `regime_counter` (1) do work nothing else
   does.
2. **The gates are carrying the system, not the score.** The engine produced 49
   signals; 46 were losers the gates caught. A −29.65% ungated result becomes
   −2.89%. That points at the scoring stack, not the filters, as the part that
   is not earning its complexity.

Neither reading is acted on here — one 180-day window is not enough to prune
on. It is the first evidence either way.

### Tests
- Gate attribution lists every failing gate, with no duplicates. Suite: 57/57.

---

## 2026-08-29 — feat: walk-forward windows + execution-cost sensitivity

Validation tooling, not tuning. Nothing about the strategy changed.

### Added
- **`backtest.py --walk-forward N`** — splits the evaluated period into N
  sequential windows and stats each with the parameters held fixed. A single
  90-day number cannot distinguish an edge from a lucky window; a profit factor
  that crosses 1.0 between windows is noise wearing a result's clothes. Windows
  span the **tested period**, not the first-to-last-trade range, so a stretch
  that produced no signal is reported as `no signal` rather than silently
  dropped — with this system that is most of them.
- **`backtest.py --costs`** — re-prices every trade at other execution-cost
  levels and shows what the current setting consumes. Exact rather than
  approximate: since costs stopped shifting entry/stop/target prices, trade
  selection and exit points no longer depend on them, so a plain trade carries
  2 legs of cost and one that took TP1 carries 1.5.

### Fixed
- **HTF data ran out on longer backtests.** `_HTF_LIMIT` was pinned at 1000
  bars — 166 days of 4H — so a 180-day run lost its 4H trend for the first two
  weeks, the same quiet degradation that made the resampled HTF useless.
  `_htf_bars_needed()` now scales the fetch to the window plus 250 bars of
  EMA200 warmup. On a 180-day futures run this recovered a trade the harness
  had been skipping.
- `print_backtest_results()` printed the `LOOKBACK_DAYS` constant as the period
  regardless of `--days`.

### Measured
180-day futures run, parameters fixed: **3 trades, 0 wins, −2.88%**, spread
across 3 of 6 windows; the other 3 produced no signal at all. Cost sensitivity
on that run: −1.86% gross → −2.40% net at the configured 0.18% round trip.

### Tests
- `test_pipelines.py` section 13 — window span (including empty windows) and
  exactness of the cost re-pricing. Suite: 56/56.

---

## 2026-08-29 — fix: backtest fidelity (10 findings) + real drawdown breaker

A full re-audit of the modules not covered by the earlier passes — persistence,
the loop, notifiers, scraper and the backtest harness — turned up ten defects.
Most of them sit in `backtest.py`, the tool every tuned parameter in this repo
was measured against.

### Fixed
- **The futures backtest simulated ~30 days and called it 90.** Binance caps a
  single `fetch_ohlcv()` at 1000 rows and does not signal truncation, so the
  request for `90 × 24 + 200 = 2360` hourly candles quietly returned 1000
  (42 days of data, ~30 days of simulation after warmup and the max-hold
  margin). `signals/ohlcv.py:_fetch_ohlcv_paged()` now pages backwards through
  the cap. Verified: 2360 candles / 98 days, sorted, no overlap.
- **The backtest's HTF was structurally disabled.** `_compute_htf_from_df()`
  resampled the base timeframe, which cannot hold enough bars: 90 days of 4H is
  ~18 weekly bars against a 50-bar minimum, so the spot backtest's 1W trend was
  NEUTRAL at *every* index and `aligned` was permanently False — condition 6 is
  worth up to +2.0, the largest weight after divergence. The daily "EMA200" was
  an EMA50 for the same reason, and futures' 1D was NEUTRAL for the first half
  of every run. The harness now fetches the same 1D/1W (spot) and 4H/1D
  (futures) series live uses and reads per-bar indicators from
  `signals/htf.py:htf_indicator_series()` — one implementation for both paths,
  verified byte-identical to the previous live output on fixed data. Only bars
  that had already **closed** are read, so the replay cannot see into a forming
  bar.
- **The 24-hour wick window was swapped between modes.** `_passes_entry_gates()`
  used 24 bars on spot (= 96 hours) and 6 on futures (= 6 hours); live uses 6
  and 24 respectively, both meaning 24 hours.
- **Execution costs were charged inconsistently per exit path.** Entry/SL/TP
  prices were shifted by the round-trip cost *and* an exit cost was deducted
  again on the trailing/time/vol paths, while TP2 was charged nothing. That
  flattered every TP2 win and double-charged every trailed exit — precisely the
  trade-off the trailing factors were tuned on. One model now, `_net_pnl()`,
  asserted equal to `trading/paper.py::_calc_pnl` across modes, directions and
  partial states.
- **The backtest skipped two gates live applies.** S/R entry proximity and
  re-entry quality were missing, so the harness passed trades live rejects —
  the opposite direction from the "conservative" disclaimer.
- **The circuit breaker never measured drawdown.** It read
  `max(0, -get_closed_pnl())`, which is cumulative net P&L: an account up 30%
  that gives back 18% reported a 0% drawdown and kept trading through a
  `max_drawdown_pct` of 15. `trading/history.get_drawdown()` walks the
  closed-trade equity curve and returns (current, max) peak-to-trough. The
  equity check is now expressed directly as `100 + total < min_equity_pct`
  rather than via the same conflated quantity.
- **The mid-cycle check could not fire a funding exit.** `run_position_check()`
  called `check_and_close_positions()` without `funding_rate`, so the gate was
  dead outside full cycles and a position could sit through an expensive
  funding window.
- **MACRO_CLOSE left `exit_price` NULL** — the only close path that did not
  record the fill.

### Removed
- `backtest.py:_candle_utc_hour()` — dead since the engine started reading
  `df.index[-1].hour` itself. The indicator import block went with it; every
  name in it was already unused because `fetch_ohlcv_df()` computes the columns.

### Changed
- `trading/history.partial_close_position()` docstring claimed the trail moves
  to breakeven; spot moves it to entry − 0.5×ATR and the caller decides.
- `CLAUDE.md` backtest-limitations section rewritten — it documented the
  resampling approach that caused the HTF defect.

### Effect
Before this commit both backtests produced **zero** signals on the current
window. After it, futures runs a real 90-day window and produces 3 trades
(0W/3L, −2.40%, all SELL). Spot still produces none — consistent with the
stacked-filter question raised in the previous audit, which needs the paper run
to answer.

### Tests
- `test_pipelines.py` section 12 — six regression tests: the per-mode wick
  window, cost parity with the live P&L function, peak-to-trough drawdown, the
  closed-bar-only HTF read, the HTF alignment rule, and pagination past a
  stubbed exchange cap. All six verified to fail against the pre-fix tree.
  Suite: 54/54.

---

## 2026-08-29 — fix: cancelled RSI extreme no longer penalised as a cluster member

### Fixed
- **The diminishing-returns penalty charged for a score that had been
  removed.** The correlated-extreme block ran before condition 7, so when a
  divergence cancelled the RSI OS/OB score (`sell_conditions -= 1.5` /
  `buy_conditions -= 1.5`, "divergence takes precedence") the penalty had
  already counted that RSI flag as a cluster member. The side lost 0.75 for a
  component contributing nothing. Condition 7 now runs ahead of the block and
  clears `_rsi_os` / `_rsi_ob` when it cancels them, so only extremes still
  contributing are counted. Divergence itself is never a cluster member, so
  the reorder does not expose it to the penalty — the reason the block used to
  sit first. Measured on a synthetic bearish-divergence flush (RSI 19.7, MFI
  7.5): spot buy score 1.35 → 2.10, the unwarranted −0.75 removed.

### Tests
- `test_pipelines.py` — `test_cancelled_rsi_extreme_leaves_the_cluster`, on a
  fixture that prints a higher high on weaker RSI and then flushes into
  oversold. Verified to fail against the pre-fix source. Suite: 48/48.

---

## 2026-08-29 — fix: dead config, scoring double-count, stale spot cache, gate analytics

### Fixed
- **`.env` was switching the adaptive threshold off.** `.env.example` shipped
  `SIGNAL_THRESHOLD=5.0` / `SPOT_THRESHOLD=4.0` uncommented, and
  `_get_adaptive_threshold()` returns any env value immediately — so every
  deployment that copied the example ran with a pinned threshold and no
  frequency or win-rate control at all, at a *looser* bar than the tuned
  defaults (5.2 / 4.3). Both lines are now commented out in `.env.example`
  (with the consequence spelled out) and in this repo's `.env`. Also dropped
  `DISCORD_WEBHOOK_URL` from the example — Discord support was deleted in
  2026-05 and nothing reads it.
- **MFI double-counted the price extreme.** The diminishing-returns block
  discounts RSI OS/OB, BB lower/upper and the StochRSI crossover because they
  all fire off the same extreme, but MFI ≤20 / ≥80 (±1.5) sat outside the
  cluster and stacked on top. Condition 20 now runs ahead of the block and
  contributes `_mfi_os` / `_mfi_ob`; the penalty scales to 4 members
  (2→−0.75, 3→−1.5, 4→−2.25). Measured on a synthetic flush with RSI 6.2 and
  MFI 0.0: spot buy score 3.60 → 2.85. **This changes scoring** — fewer and
  later entries at extremes — and wants re-validation on fresh data.
- **Spot entries could open at a 3h-old price.** `analyze_spot_signal()` caches
  its result per 4H candle, so with `--loop 60` three of every four cycles
  replayed a stale `entry_price` and stale gate inputs into Phase 3. Cached
  results are now flagged `_cached` and Phase 3 records a `stale_cache` block
  instead of opening; display, notifications and exit management are unaffected
  (exits already run off the live price fetched in `run_cycle()`).

### Changed
- **`analyze.py` entry-gate analysis reads the database.** `section_skip_gates()`
  regex-matched `spotsignal.log` against a hand-maintained pattern table, while
  `run_bot._block()` has been writing structured rows to `signal_blocks` (indexed
  on `gate` and `(mode, gate)`) that nothing queried. It now groups that table by
  gate, respects `--mode`, shows a representative reason for each gate above 10%,
  and derives entry conversion from `paper_positions`. New gates appear
  automatically instead of falling into "other:".
- **`SIGNAL_MAX_SCORE` 25.75 → 26.50, `SPOT_MAX_SCORE` 21.75 → 22.50.** These are
  display denominators only (the "score X / max" line). Both had drifted from the
  weights actually in `generate_signals()`. `config.py` now carries the per-block
  derivation table so the next condition change can be checked against it.

### Removed
- **`RISK_CONFIG["max_positions"]` and `FUTURES_CONFIG["max_positions"]`** — never
  read by any module, and both descriptions were wrong. Spot is capped by
  `pyramid.max_entries` (3); futures holds at most **one** position at a time,
  because `run_bot.py` closes an opposite position before opening (close-and-flip)
  and skips a same-direction one. `CLAUDE.md` corrected — it claimed 2 futures
  positions (1 LONG + 1 SHORT), a state the code cannot reach.
- **Unused `SPOT_THRESHOLD` / `SPOT_MAX_SCORE` import** in `signals/spot.py`.

### Tests
- `test_pipelines.py` section 11 — MFI joining the correlated-extreme cluster,
  the stale-cache flag on a replayed spot analysis (and that the stored copy
  stays unflagged), and a guard that Phase 3 consults the flag. Verified to fail
  against the pre-fix sources. Suite: 47/47.

---

## 2026-08-29 — fix: threshold propagation, HTF confidence, per-mode floor

### Fixed
- **The threshold the engine gated on was thrown away.** `generate_signals()`
  stores the *effective* threshold in `signal['_threshold']` — adaptive base
  plus the regime bump and the session bump. `signals/spot.py` and
  `signals/futures.py` then overwrote that key with the raw adaptive base
  immediately after the news overlay, so every downstream consumer measured
  strength against a number the engine never used:
  `sizing._compute_confidence()` (factor 1 is `strength / _threshold`, and it
  drives leverage), `run_bot._check_reentry_quality()` (confidence-tier
  comparison), the Telegram/terminal "≥ thr" line, and the `threshold` column
  of `cycle_log`. In a RANGING regime during the Asia session the two values
  differ by up to 1.0. Both pipelines now leave the engine's value alone.
  Note for analysis: `cycle_log.threshold` (and therefore `analyze.py`'s
  ADAPTIVE THRESHOLD DRIFT section) now records the effective threshold, so
  drift includes session/regime bumps, not just adaptive movement.
- **The news overlay silently promoted signals back to STRONG.**
  `get_signal_confidence()` takes `htf` / `signal_type` so that STRONG requires
  the 1D timeframe to agree with the direction (audit #9 — STRONG scored 12.5%
  WR vs NORMAL 40% because top-of-move signals score highest).
  `integrate_news_with_signal()` recalculates confidence after adjusting
  strength but called it with two arguments, dropping the HTF rule and
  re-upgrading a signal the engine had deliberately downgraded to NORMAL. The
  counter-trend block already rejects directions that oppose a non-NEUTRAL 1D,
  so the live exposure was the HTF-fetch-failure path (`1d = NEUTRAL`) — where
  a promoted STRONG unlocks spot pyramiding, whose `min_confidence` is STRONG.
  `integrate_news_with_signal(signal, news_data, htf=None)` now accepts the HTF
  dict and forwards it; both pipelines pass it.
- **Futures could gate below `THRESHOLD_MIN`.** The floor applied after the
  regime and session bumps was hard-coded to `3.0` — the *spot* minimum —
  for both modes, so futures in a TRENDING regime during the US session gated
  at 3.5 (4.0 − 0.25 − 0.25) despite `THRESHOLD_MIN = 4.0`. The floor is now
  per-mode (`SPOT_THRESHOLD_MIN` / `THRESHOLD_MIN`). An explicit env override
  that already sits below its mode minimum is still honoured — the floor
  guards the bumps, not the operator's chosen base. No effect on the default
  config (5.2 − 0.5 = 4.7, already above the floor); it only bites when the
  adaptive threshold has walked down toward the minimum.

### Tests
- `test_pipelines.py` section 10 — 5 regression tests: per-mode floors for both
  modes, sub-minimum override respected, HTF downgrade surviving the news
  overlay, and a source guard against re-adding the `_threshold` overwrite.
  Verified to fail against the pre-fix sources (4/5; the spot-floor test passes
  in both, guarding the path that was already correct). Suite: 44/44.

---

## 2026-08-29 — fix: Phase 2 and Phase 4 error reporting

### Fixed
- **Phase 2 reported the wrong error.** `analyze_spot_signal()` /
  `analyze_futures_signal()` caught every exception, logged it, and returned
  `None`; `run_bot.py` then did `spot_signal["type"]` on that `None`, so the
  terminal showed `'NoneType' object is not subscriptable` while the real
  cause — a ccxt `NetworkError` from the Binance 403 — only appeared in the
  log. Both pipelines now `logger.exception(...)` (full traceback to
  `spotsignal.log`) and re-raise. `run_bot.py` is the only caller, and it
  already wraps both calls and keeps the cycle alive, so the swallow bought
  nothing. Phase 2 also guards against a `None` return and prefixes the
  exception class, so the message reads
  `SPOT failed (NetworkError: binance GET https://api.binance.com/...)`.
- **Phase 4 announced sends that never happened.** `send_signal_alert()`
  returns early when both signals are `None`, but `run_bot.py` printed
  "✓ Telegram sent" unconditionally — including on a cycle where Phases 2 and
  3 had all failed and nothing was transmitted. `send_signal_alert()` and
  `_send_combined_telegram()` now return the number of messages actually
  delivered (0 when credentials are missing, rather than a bare `None`), and
  Phase 4 reports one of three honest outcomes: `Telegram sent (N messages)`,
  `Skipped — no signal to report`, or `Nothing delivered — check TELEGRAM_* in
  .env / spotsignal.log`. The third case did not exist before: a Telegram
  transport failure (bad token, bad chat_id, HTTP error) also read as "sent".
- **4 regression tests** (`test_pipelines.py` §9) covering the pipeline
  re-raise, the zero-delivery count, an honest delivered count, and the
  no-credentials path. Suite 35 → 39.

### Known gap
- Phase 3 still reports without the exception class
  (`Phase 3 Failed (binance GET https://...)`), the same pattern fixed above
  for Phases 2 and 4.

---

## 2026-08-29 — feat: Binance public-data-mirror fallback

### Added
- **Mirror fallback for spot reads** (`signals/market_data.py`). The bare
  `exchange = ccxt.binance()` had no fallback, and a full cycle lost Phase 2
  *and* Phase 3 when api.binance.com answered 403 at the Cloudflare edge
  (geo-restriction; confirmed a genuine Binance response via `cf-ray`, not a
  local network issue). `_BinanceWithMirror` now retries the spot reads in
  `_MIRRORABLE` (`fetch_ohlcv`, `fetch_ticker`, `fetch_tickers`,
  `fetch_order_book`) against `data-api.binance.vision`, which serves the same
  public spot endpoints unrestricted. Call sites are unchanged — the proxy
  delegates by attribute.
  - `fetchMarkets=['spot']` on the mirror client keeps `load_markets()` off
    fapi.binance.com, which has no mirror and is blocked alongside the primary.
  - Futures-only reads (funding, open interest, L/S ratio, basis) deliberately
    stay on the primary and degrade to NEUTRAL as before — the mirror cannot
    serve them, so routing them there would swap one failure for another.
  - The fallback is sticky so a tripped cycle does not pay the timeout twice,
    and expires after 30 min (`_MIRROR_RETRY_AFTER_S`) so a long `--loop` run
    returns to the primary, and its futures data, once the block lifts.
- **6 tests** (`test_pipelines.py` §8) — mirror URL/spot-only config,
  NetworkError retry, stickiness, cooldown re-probe, futures reads never
  leaking to the mirror, and `__setattr__` reaching both clients. Offline,
  matching the suite's no-network contract. Suite 29 → 35.

---

## 2026-08-29 — docs: merge PAPER_TRADE_PLAN into TODO_PLAN

### Changed
- **`PAPER_TRADE_PLAN.md` merged into `TODO_PLAN.md` and deleted.** The two
  documents described the same paper-trade validation with conflicting
  numbers (2 weeks vs 1 week; WR > 35% futures / > 45% spot vs WR ≥ 50%).
  `TODO_PLAN.md` is the newer, post-audit-#12 document, so its targets win;
  the older bar is recorded inline as a deliberate fallback, not deleted.
  Carried over: weekly analysis queries (frequency, gate-block distribution,
  WR/PF, PnL by F&G zone, daily P&L curve), the red-flag table, and the five
  tuning levers — all five verified still present in `config.py` / `run_bot.py`.
  Dropped as obsolete: the never-filled `<start-date>` period, the decision
  matrix, and "Promote to v2.8.0" — `v2.8.0` (`0f0c2c7`) was tagged
  2026-05-14, the same day as `v2.8.0-rc1` (`e0a7d08`), so the 2-week
  validation it gated on never ran.

### Fixed
- **Wrong rollback target in the retired plan.** It named `cd1f378` as "the
  `v2.7.0` state"; `v2.7.0` is actually `09f0ba6`, and `cd1f378` is merely an
  ancestor of it. The merged rollback section points at the tags instead.
- **`TODO_PLAN.md` drift corrected** — BE-cushion line refs `~236`/`~311` →
  actual `247`/`330` in `trading/paper.py`; Phase 1 now creates `logs/`, which
  never existed and would have failed the `nohup` redirect; the "push develop"
  checklist item marked done (`origin/develop` == `ce85bc1`); adaptive-threshold
  cold start upgraded from possible to certain (both threshold state files are
  gone); new Phase 0 pre-flight covering the current empty-DB state.

---

## 2026-08-29 — chore: remove dead code, trim CLAUDE.md to non-derivable guidance

`/doctor` cleanup pass. Removed files nothing could reach, plus documentation a
session can read straight from the code, and corrected constants that had
drifted out of date.

### Removed
- **`notifier.py` shim deleted** — dead code. A `notifier/` package and a
  `notifier.py` module sat side by side, and Python resolves the package
  first, so the shim could never be imported. Verified: `import notifier`
  resolves to `notifier/__init__.py`, and the suite passes without it.
- **`core_analysis.py` shim deleted** — no module imported it, and it had no
  `__main__` block, so the documented `python3 core_analysis.py` command was
  a silent no-op. Removed the command from `CLAUDE.md` and `README.md`.
- **`test_telegram.py` deleted** — unreferenced one-off credential check.
- **`spotsignal.log`, `.DS_Store`, and all `__pycache__/` removed** (~1.6 MB),
  including 14 orphaned `.pyc` files for modules that no longer exist
  (`signal_engine`, `paper_trader`, `guwek_oracle_v1`, `notifier/discord`, …).

### Fixed
- **Stale max-score constants** — CLAUDE.md documented `SPOT_MAX_SCORE` as
  17.25 and `SIGNAL_MAX_SCORE` as 21.25; `config.py` has 21.75 and 25.75.
  Dropped the hardcoded numbers rather than re-pinning them.
- **Stale condition count** — the 18-row condition table predated conditions
  19 (candlestick patterns), 20 (MFI), 21 (CMF) and 22 (taker ratio) in
  `signals/engine.py`.

### Changed
- **CLAUDE.md 9,580 → 5,572 chars** (~2,395 → ~1,393 est. context tokens).
  Cut the config-variable table (superset lives in `.env.example` and
  `README.md`), the `signals/` module table (each row was that module's own
  docstring), the 18-row condition table, the "Useful SQL queries" block
  (identical copy in `README.md`), and the "Adaptive threshold" section
  (documented in `README.md`, constants in `config.py:111-118`).
  Kept the run commands, phase behaviour contracts, the `mode=` query
  convention, the scoring-convention rules, and the backtest caveats.
- Docstrings in `news_scraper.py` and `trading/history.py` no longer name the
  deleted `core_analysis` shim.

---

## 2026-06-13 — audit #12: entry-quality triple — structural SL, R:R floor, entry-wick gate

User-requested follow-up to minimise losses on opening signals. Three
geometry-and-quality gates added at the entry point — not more filters, but
better mechanics for the signals that do fire.

| Mode    | Sigs (11→12) | WR (11→12)  | PnL (11→12)        | PF (11→12) |
|---------|--------------|-------------|--------------------|------------|
| Futures | 2 → 1        | 100% → 100% | +1.17% → +0.05%    | ∞ → ∞      |
| Spot    | 1 → 1        | 100% → 100% | +3.18% → +3.18%    | ∞ → ∞      |

One STRONG futures winner (+1.13%) was filtered by the entry-wick gate
(82% upper wick at resistance $76,241). It happened to win because the
broader trend pushed through, but an 82% upper wick *is* a real rejection;
filtering it is the correct trade-off for "minimise losses" — we sacrifice
a marginal winner to systematically avoid in-the-moment-rejected entries.

### Changed

- **Structural SL placement** (`signals/engine.py`): replaced the fixed
  `entry ± ATR × 1.5` with `max(swing_low_20 − 0.25×ATR, entry − 2.5×ATR)`
  for BUY (mirror for SELL). The tighter of the two wins — structure if
  close enough, ATR cap otherwise. Stops the SL from sitting at obvious
  liquidity zones that get hunted on normal pullbacks. Reason cited in
  signal: 🔧 SL at swing low … / SL capped at entry − 2.5×ATR.

### Added

- **Entry-candle wick rejection gate** (`signals/engine.py`): if the entry
  candle's own upper wick is > 50% of its range, reject BUY (mirror for
  SELL on lower wick). This is different from the 24-candle fakeout gate
  in `_passes_entry_gates` — that one looks at range extremes; this catches
  single-candle reversals at the entry point itself.

- **Minimum realised R:R gate** (`signals/engine.py`): after every SL/TP/SR
  cap has run, require `(TP − entry) / (entry − SL) ≥ 1.5`. Even 60% WR
  loses money at R:R 0.8; this floor makes the geometry alone profitable
  at break-even WR. Stored as `signal['rr']` for diagnostic visibility.

---

## 2026-06-13 — audit #11: per-loss forensics → anti-FOMO + short-term momentum gates

Ran `scripts/loss_forensics.py` against the two remaining losses in audit #10's
backtest and found two distinct signatures that the engine had no protection
against. Implemented one targeted gate per pattern.

| Mode    | Sigs (10→11) | WR (10→11)   | PnL (10→11)         | PF (10→11)   |
|---------|--------------|--------------|---------------------|--------------|
| Futures | 3 → 2        | 67% → **100%** | −0.04% → **+1.17%**  | 0.97 → **∞** |
| Spot    | 2 → 1        | 50% → **100%** | +1.02% → **+3.18%** | 1.47 → **∞** |

### Added

- **Anti-impulse (FOMO) gate** (`signals/engine.py`): block BUY if the
  *previous* candle's body is ≥ +1.25×ATR up (mirror −1.25×ATR for SELL).
  Forensic: 2026-04-23 15:00 BUY $78,447 entered right after a +1.36×ATR
  green candle — engine scored bullish on the breakout but price reverted
  in 2 candles for −1.21%. The 1.25 threshold caught it; 1.0 was too tight
  (killed winners), 1.5 was too loose (missed this case).

- **Short-term momentum gate** (`signals/engine.py`): block BUY if the
  5-candle SMA slope (over the last 5 candles) is < −0.5×ATR. Mirror +0.5
  for SELL. Forensic: 2026-04-19 12:00 BUY $75,960 entered on the third
  green candle of a 4-day downtrend; engine cited "EMA200 still rising"
  but the 5-SMA had dropped −0.61×ATR. EMA200 sees the long trend; the
  5-SMA gate sees the immediate one. Result: −2.16% loss filtered.

### Caveat — overfit risk

The gates were tuned to the two specific losses in a 90-day sample. With
only 3 surviving trades after the gates, this is **plausibly overfit**.
Recommended next steps before promoting to live:
1. Re-run on a 180+-day dataset spanning a non-bullish regime.
2. Forward-paper-trade for 1–2 weeks with the new gates enabled.
3. If those losses come back, the gates may be too tight — relax the
   thresholds back toward 1.5×ATR / −1.0×ATR.

The thresholds are concentrated in `signals/engine.py` (search "audit #11")
for easy reversion. The Python engineering is sound; the parameter values
need more data to validate.

### Added (tooling)

- `scripts/loss_forensics.py` — for each LOSS in the offline backtest,
  prints the 10 pre-entry candles, post-entry path, indicator state, all
  engine reasons, plus structural diagnostics (close vs EMA200/VWAP in ATR
  units, BB position, recent pullback room). This is how the two patterns
  above were identified; rerun it any time a new loss appears.

---

## 2026-06-13 — audit #10: tuned no-chase to 0.5×ATR + ported BE-cushion to live spot

Two-step follow-up to audit #9.

1. **Empirically tuned the no-chase gate width.** Recommended a loosening to
   1.0×ATR for more volume; the data on `data/btc_*_90d.csv` disagreed:

   | Width    | Futures sigs | PF   | PnL    | Spot PF |
   |----------|--------------|------|--------|---------|
   | 0.5×ATR  | 3            | 0.97 | −0.04% | 1.47    |
   | 0.75×ATR | 4            | 0.76 | −0.37% | 1.47    |
   | 1.0×ATR  | 7            | 0.38 | −1.87% | 0.52    |

   Settled at 0.5×ATR. The marginal entries added by loosening were the
   exact paper-cut setups the gate is designed to catch. Tested values
   documented inline in `signals/engine.py` so the choice is auditable and
   the user can revisit if a wider, two-sided sample disagrees.

2. **Ported the TP1 BE-cushion to live `trading/paper.py` spot path.**
   Per the agreed "PF ≥ 1 before porting" gate, spot cleared 1.47. When a
   spot position partial-closes at TP1, the trail now goes to
   `entry − 0.5×current_atr` instead of exact entry. SELL path mirrored
   for completeness even though spot is BUY-only by design. Futures path
   untouched — futures PF is still 0.97, just under the gate. The
   `partial_close_position(new_sl=…)` call now passes the cushioned SL so
   DB state matches the in-memory trail.

---

## 2026-06-13 — audit #9: timing + confidence — STRONG no longer fires at tops

After audit #8 the remaining leak was signal *timing*: STRONG signals kept
firing at LOCAL TOPS in bull legs (everything aligns most strongly at price
extremes), and the engine had no protection against re-entering the exact
setup that just stopped out.

Results vs audit #8:

| Mode    | Sigs (8→9) | WR (8→9) | PnL (8→9)    | PF (8→9)  |
|---------|------------|----------|--------------|-----------|
| Futures | 33 → 3     | 33% → **67%** | −10.79% → **−0.04%** | 0.34 → **0.97** |
| Spot    | 6 → 2      | 17% → **50%** | −3.98% → **+1.02%**  | 0.44 → **1.47** |

Spot PF cleared 1.0 (eligible to port BE-cushion to `trading/paper.py`).
Futures PF essentially breakeven — a couple of percentage points of trail
tuning would put it above 1.0. Volume is now low (3 / 2 signals) — the next
round is about loosening selectively without re-introducing the paper cuts.

### Added

- **No-chase gate** (`signals/engine.py`): after type set, if entry is more
  than 0.5×ATR away from VWAP_24, force HOLD. The 2026-05-10 BUY at $82,118
  (within $1 of the local high in a leg that ended at $77,188 — STRONG
  confidence, score 9.8) was the canonical case: every condition aligned
  *because* price was extended. Symmetric BUY/SELL.

- **Same-side cooldown after exit** (`backtest.py:run_backtest`): 5 candles
  on 1H, 2 on 4H. Stops the loop from re-entering the same losing setup
  immediately after the trail fires. Mirrors live behaviour somewhat — live
  is naturally cadence-gated by `--loop 60`, but post-exit re-entry was a
  real overcounting source in backtest.

### Changed

- **`get_signal_confidence` now requires HTF agreement for STRONG**
  (`signals/market_data.py`): a score ≥1.5×threshold *plus* `htf['1d']`
  matching the direction. If the score is in STRONG zone but the daily HTF
  disagrees, downgrade to NORMAL. In audit #8 STRONG WR was 12.5% vs NORMAL
  40% (inverted); after this change the only STRONG signal that fired in 90
  days was the +1.13% win on 2026-04-20.

### Fixed

- **Engine session-bump used wall-clock instead of candle time**
  (`signals/engine.py`): `datetime.now(UTC).hour` evaluated every historical
  candle as if it were the hour the backtest was launched (so every bar got
  the same +0.5/−0.25 bump, dictated by when you ran the script). Now reads
  the latest candle's index hour with wall-clock fallback. This was a silent
  consistency bug that made backtest threshold behaviour deterministic-but-
  wrong; live wasn't affected.

---

## 2026-06-13 — audit #8: offline backtest on data/ + 5-pack improvements

Ran the offline pipeline against `data/btc_1h_90d.csv` / `btc_4h_90d.csv`
(BTC +15.5% over the 90-day window). Result before changes:

| Mode    | Sigs | WR    | PnL     | PF   | Avg Hold |
|---------|------|-------|---------|------|----------|
| Futures | 21   | 14.3% | −11.24% | 0.09 | 4 candles |
| Spot    | 6    | 16.7% | −6.79%  | 0.06 | 2 candles |

After P1–P3 + two latent-bug fixes uncovered during validation:

| Mode    | Sigs | WR    | PnL     | PF   | Avg Hold |
|---------|------|-------|---------|------|----------|
| Futures | 33   | 33.3% | −10.79% | 0.34 | 9 candles |
| Spot    | 6    | 16.7% | −3.98%  | 0.44 | 6 candles |

WR doubled (futures), PF improved 4×, avg hold doubled. PnL still negative —
signal *timing* is the remaining issue (BUYs firing at local tops in bull legs).

### Fixed

- **HTF computation in backtest silently dead** (`backtest.py:_compute_htf_from_df`):
  the helper called `.set_index("timestamp")` on a DataFrame whose timestamp
  was *already* the index, so it raised KeyError on every call. The outer
  `try/except` swallowed the exception, set `htf=None`, and Condition 6
  (HTF alignment, 2.0 max points) never contributed anything in 90 days of
  backtest. Made every backtest look quieter than live for months. Removed
  the redundant `set_index`.

- **Backtest fired same-direction signals while a position was still open**
  (`backtest.py:run_backtest`): live caps at 1 BUY + 1 SELL via
  `max_positions`, but the backtest loop treated each candle independently.
  Once the HTF bug was fixed and BUY signals started firing at every hourly
  alignment, the loop generated 65 BUY trades in 90 days — none of which
  would have been entered live. Added `open_until` per-direction state so a
  new signal is skipped if a same-side trade is still active.

### Changed (P1)

- **Trail ATR factor loosened**: futures `0.9 → 1.5`, spot `1.0 → 2.0`
  (`config.py:RISK_CONFIG`, `FUTURES_CONFIG`). Backtest showed multiple
  directionally-correct SELLs (e.g. 2026-05-10 short at $80,662 in a leg
  that closed at $77,188) trailed out in 2 candles for tiny losses. The old
  multipliers were below typical BTC noise.

### Changed (P2)

- **TP1 no longer snaps trail to entry** (`backtest.py:_simulate_forward`):
  after partial close, trail is now pulled to `entry − 0.5×ATR_now` (BUY)
  or `entry + 0.5×ATR_now` (SELL) instead of entry exactly. At true BE, exit
  fees made every remainder a fee-tax LOSS even when TP1 hit. Half-ATR
  cushion preserves the locked partial while letting normal noise breathe.
  Live path in `trading/paper.py` still snaps to entry — pending PF ≥ 1.0
  before porting per the agreed gating.

### Added (P3)

- **Hard counter-trend block** (`signals/engine.py:generate_signals`):
  if `htf['1d']` is BULLISH and the signal is SELL → force HOLD. Mirror for
  BEARISH + BUY. Only fires when 1D HTF is non-NEUTRAL (i.e. we actually
  have higher-TF context). Backtest had 12 counter-trend SELLs in a +15.5%
  uptrend with 8.3% WR; new block drops that to 5 SELLs with the worst
  trend-fighters filtered out.

---

## 2026-05-14 — fix: 4 audit pass — macro race, trail ATR, csv silent, signal outcome semantics

### Fixed

- **MACRO open-then-immediately-close in same cycle** (`signals/engine.py:integrate_news_with_signal`): The old code reduced strength by 2.0 on macro detection — if strength still cleared threshold, the signal fired → position opened in Phase 3 step 2 → `check_and_close_positions` at step 4 detected the same macro and MACRO_CLOSE'd it. Entry fee + exit fee + slippage burned for a zero-duration trade every macro window. Now forces type='HOLD' on macro detection regardless of strength.

- **Live trail used ENTRY ATR but backtest used CURRENT ATR** (`trading/paper.py`): In expanding-vol regimes the live trail stayed at the (smaller) entry-ATR width while backtest correctly widened with current vol — live got whipsawed out of trades that backtest holds onto, so backtest overstated live performance. Live now uses `current_atr` from `check_and_close_positions` for the trail-width calculation, falling back to entry ATR when unavailable. Symmetric BUY/SELL.

- **`check_upcoming_macro_events` silent fallback** (`signals/sentiment.py`): A blanket try/except returned `(False, None)` on any error. A missing or corrupt MACRO_CSV silently disabled macro protection — bot would trade through high-impact news with no force-close. Now logs WARNING on CSV-level failures so the operator can see protection is offline; per-row parse errors still skip at DEBUG.

- **`signals.outcome` polluted with cut-short close labels** (`trading/history.py`): `close_paper_position` propagated every outcome label (VOL_EXIT, TIME_EXIT, FUNDING_EXIT, MACRO_CLOSE, FLIP, BREAKER_CLOSE) to the linked signals row. These don't reflect signal quality — they're "we force-closed for unrelated reasons". A retrospective query mixing them with WIN/LOSS drags the analysis. Now only WIN/LOSS propagates; cut-short closes leave `signals.outcome` NULL (unresolved). `paper_positions` still records the full outcome detail.

---

## 2026-05-14 — fix: backtest alignment + pyramid TP min-distance

### Fixed

- **Backtest VOL_EXIT diverged from live** (`backtest.py:238`): live just changed to only fire VOL_EXIT when underwater; backtest still closed any position on vol expansion. Backtest would underreport win rate vs what live now achieves. Now mirrors the underwater-only gate.

- **Backtest trade timestamps always empty** (`backtest.py`): `fetch_ohlcv_df` sets `timestamp` as the DataFrame INDEX, but `_make_trade` and `_candle_utc_hour` accessed it as a COLUMN (`df.iloc[i]["timestamp"]` → KeyError → silently empty). Trades had blank entry_time/exit_time, and the US-session bump in classify_regime always saw hour=0. Now reads `df.index[i]`.

- **Arbitrary 12% "funding exit proxy" in backtest** (`backtest.py`): With no historical funding data, the backtest invented a 12% unrealised-PnL cap and called the exit FUNDING_EXIT. This wasn't modelling funding — it was just capping winners, biasing avg P&L down and creating a phantom exit type. Removed cleanly; module docstring already disclaims that market-structure exits don't apply in backtest.

- **Backtest entry gates asymmetric** (`backtest.py:_passes_entry_gates`): only checked fakeout on BUY upper-wick (not SELL lower-wick); quality gates (regime, confluence, breakout, psy_sl) applied to spot BUY only — futures SHORT skipped all of them. After the recent live changes that added counter-trend regime + confluence + psy_sl + sr to futures first-entry, backtest SHORT would over-report performance vs live. Now mirrors live: symmetric BUY/SELL fakeout, symmetric regime/confluence/psy_sl for both spot and futures.

- **Pyramid TP cap could land just above entry** (`run_bot.py:618`): the recent S/R cap fix on the pyramid TP recompute lacked the engine's "min 1× ATR distance" check. If resistance was very close to entry (e.g. entry 80000, resistance 80050), TP1 would be capped to 80050 — pyramid would TP1 for negligible profit then trail-to-BE the other half, netting essentially zero. Now requires `ceiling - entry >= 1× ATR` before capping.

---

## 2026-05-14 — fix: 4 strategy bugs that bias toward losing money

### Fixed

- **Trail/SL exit P&L computed off trigger, fill reported as current** (`trading/paper.py`): When price gaps through the trail or original SL, the actual fill price is `current_price` (worse than the trigger). The old code computed `exit_pnl = _calc_pnl(pos, trail)` but reported `exit = current_price` in the close record — paper P&L systematically overstated wins (or understated losses) by the slippage gap on every trail/SL exit. False confidence in strategy performance. Now uses `current_price` for both the P&L and the recorded exit; `_check_slippage` warning still logs the trail-to-fill discrepancy.

- **F&G double/triple-counted in news integration** (`signals/engine.py:integrate_news_with_signal`): `news_data['sentiment']` is computed as `combined = fng_score*0.50 + crypto_score*0.35 + geo_score*0.15` (see `sentiment.py:69`), so Fear & Greed is already weighted 50% INTO the news sentiment. The old code then applied a SECOND independent bump on F&G value (±1.5 / ±0.5). A BUY at F&G=15 with BULLISH sentiment got +1.5 (F&G direct) + 0.75 (sentiment) = +2.25, but 50% of that 0.75 was F&G being re-counted. Inflated scores promoted weak signals past the NORMAL confidence floor and into STRONG tier, bypassing entry gates. Now: F&G has its own tier check; news-sentiment only fires when F&G didn't trigger; news-sentiment weights reduced (0.75→0.5, 0.5→0.35) to reflect the remaining non-F&G signal.

- **VOL_EXIT force-closed profitable positions** (`trading/paper.py`): When current ATR exceeded `entry_atr × vol_mult`, ALL open positions in that mode were closed regardless of P&L. A trade at +5% in expanding volatility got force-closed — throwing away winners. Now VOL_EXIT only fires when unrealised P&L is ≤ 0. Profitable positions in expanding vol keep running; the trailing stop logic naturally widens to current ATR on every cycle, so risk is still capped.

- **Quadruple-dampened position size in high vol** (`signals/sizing.py:calculate_futures_position`): `vol_cap` multiplied BOTH `effective_risk = risk_pct × conf_mult × vol_cap` AND `effective_max = max_leverage × vol_cap`. Combined with `_compute_confidence` separately deducting 0.15 from `mult` when `atr_pct > 0.85`, position size collapsed to ~10% of base in extreme vol — missing the high-vol periods that often contain the best setups. Now `vol_cap` applies only to the leverage ceiling; risk-side dampening lives entirely in `_compute_confidence`. Position value across regimes smooths from $700 (low vol) → $300 (extreme vol) instead of collapsing.

---

## 2026-05-14 — fix: 7 audit pass (terminal pd scope, telegram SL sign, double-icon, cycle resilience, OHLCV validation, import cleanup)

### Fixed

- **`_pd` import scope in MFI/CMF display** (`signals/terminal.py`): `import pandas as _pd` was inside the `if mfi is not None:` branch, so a signal with `mfi=None` but `cmf` present would `NameError` when computing `_pd.isna(cmf)`. In practice MFI and CMF are computed together so it never tripped live, but the coupling was wrong. Hoisted import above both branches.

- **SL displayed as `+5.00%` in compact Telegram** (`notifier/telegram.py`): `_format_compact_signal_telegram` used `{sl_pct:+.2f}%` where `sl_pct` is `abs(entry - sl)/entry * 100` (always positive). The `:+.2f` rendered "+5.00%" for a stop loss — implies a gain. Consolidated and open-notification formatters already used `-{sl_pct:.2f}%` correctly; compact card now aligned.

- **Phase 3 actions printed with double-icon** (`run_bot.py`): The summary loop unconditionally prepended "✓" or "⏭" to every action, but breaker/emergency entries already carry their own icon ("⛔" / "🚨"), producing "⏭ ⛔ SPOT drawdown ...". Now detects self-iconed entries and prints them as-is in a colour matching the icon family.

- **Phase 4 + main loop unguarded against exceptions** (`run_bot.py`): A malformed signal that crashed a Telegram formatter would propagate out of `run_cycle()` and stop the whole `while True` loop. Both the Phase 4 send block and the loop's cycle dispatch now wrap in try/except (KeyboardInterrupt still propagates so Ctrl+C works). One bad cycle no longer kills the bot.

- **`_validate_ohlcv` was dead code** (`signals/ohlcv.py`): Function defined but never invoked. Empty bars or NaN in close/high/low/volume would silently flow into indicator calcs and produce nonsense EMA/RSI/MACD the engine would happily score from. `fetch_ohlcv_df` now calls the validator and raises `ValueError` on failure; the per-mode orchestrators already catch exceptions → bad fetch becomes HOLD rather than corrupt signal.

### Changed

- **notifier/telegram.py imports sizing directly** instead of through the `core_analysis` legacy shim. Removes coupling to the shim's continued existence.

---

## 2026-05-14 — fix: 5 post-audit issues (flip-path gates, display order, pyramid TP cap, pyramid size order, loop scheduling)

### Fixed

- **Flip path skipped 4 of the new quality gates** (`run_bot.py`): The futures FIRST-entry path got psy_sl + sr_entry + counter-trend regime + trend-confluence gates in the previous commit, but the FLIP path (signal reversed, opposite position auto-closed, new direction opened) ran only profitability + confidence + fakeout — bypassing the regime/structure protection. A SHORT flipping a LONG in TRENDING_BULLISH would open anyway. All four gates now mirror to the flip path with `flip_*` tags so `signal_blocks` distinguishes them.

- **VERDICT box rendered before circuit breaker mutated signal type** (`run_bot.py`): Terminal showed "STRONG BUY" while Telegram (sent later) showed HOLD because `display_combined()` ran before the per-mode drawdown breaker. Display moved to after the breaker so VERDICT reflects the blocked state.

- **Pyramid TP recompute ignored engine's resistance cap** (`run_bot.py`): When SL was tightened for pyramid entries, TP1 and TP2 were rebuilt from `entry + new_sl_dist × RR`, discarding the resistance cap the engine had applied to the original TP. A pyramid opened near resistance could land TP past it. Now caps recomputed TPs at `resistance × 0.995` when resistance sits between entry and the raw TP.

- **Pyramid sized against wide SL then opened with tight SL** (`run_bot.py`): `calculate_position_size()` was called BEFORE SL tightening. Position size scales inversely with SL distance, so sizing for a wider SL gave a smaller position than warranted by the tighter SL — capital-at-risk per pyramid entry came in below the configured 2%. Currently masked by max_position_size cap at 10%, but the order was logically wrong. Reordered: tighten SL → compute size → check min_size → check aggregate risk → open.

- **`--loop ≥ 120` collapsed mid-cycle check onto full-cycle minute** (`run_bot.py`): `half = args.loop // 2` then `check_minute = (full_minute + half) % 60` — for `loop=120` this gave `(1 + 60) % 60 = 1`, same as `full_minute`. Mid-cycle position check never ran for long intervals. Now sets `check_minute = None` (and skips the mid-cycle leg cleanly) when `half ≥ 60` or when the wrap collides.

---

## 2026-05-14 — feat: 4 entry-strategy improvements (psy_sl SHORT, regime/confluence for futures, reentry tier)

### Fixed

- **`_check_psychology_sl_risk` was BUY-only logic** (`run_bot.py`): The function checked "distance from SL up to the next round number ABOVE it" — correct for BUY (SL below entry, vulnerable to a push down through the round). For SHORT, SL is above entry and the relevant magnet is the round number BELOW the SL (push up through it triggers the stop). Now accepts `direction=` and uses the right side: `dist = sl_above - sl` for BUY, `dist = sl - sl_below` for SELL.

### Added

- **Counter-trend regime block, symmetric BUY/SELL** (`run_bot.py`): New `_is_counter_trend_regime(signal, direction)` blocks BUY in TRENDING/VOLATILE BEARISH AND SELL in TRENDING/VOLATILE BULLISH. Spot already had `_is_bearish_regime` for BUY; futures had **no equivalent for SHORT**, which meant a SELL hitting NORMAL confidence (≥1.2× threshold) could open into a strong bull. Now applied to futures first entry; spot continues to use the back-compat wrapper.

- **Trend confluence for both directions** (`run_bot.py`): `_trend_confluence_for_direction(signal, direction)` requires ≥2/3 confirmations (price vs EMA200, ADX trend_dir, price vs VWAP) MATCHING the signal direction. Applied to futures first entry as a `trend_confluence` gate — previously only spot had a bullish confluence check; now SHORT also needs ≥2/3 bearish confirmations.

- **psy_sl + sr_entry gates added to futures first entry** (`run_bot.py`): These existed only on the spot path. Now mirrored for futures, with `direction=` passed through correctly so SHORT SL checks use the round-number-below logic.

### Changed

- **Re-entry quality: confidence tier OR strength +0.3** (`run_bot.py:_check_reentry_quality`): Was `new_strength >= last_strength + 0.5`. With threshold 5.0 and typical scores 5.0–6.5, +0.5 was effectively unreachable without an explicit STRONG-tier jump. Now allows re-entry on any of (1) better price, (2) confidence tier upgrade (WEAK → NORMAL → STRONG), or (3) raw strength +0.3 fallback. Uses `get_signal_confidence(strength, threshold)` to compute the tier of the historical signal — current threshold is used as proxy (adaptive drifts slowly enough).

---

## 2026-05-14 — feat: 5 strategy improvements (sample size, signal outcome, per-mode breaker, reentry filter, gate tracking)

### Changed

- **Win-rate min sample raised 3 → 5** (`signals/market_data.py`): 3 trades = ±33% standard error; far too noisy to base ±0.5–1.0 threshold moves on. Adaptive threshold now waits until 5 resolved WIN/LOSS trades are in the window before reacting. (Wilson lower-bound smoothing was prototyped and rejected — too conservative for the "lower threshold" path at small n.)

- **`signals.outcome` now updated when paper position closes** (`trading/history.py`): Previously dead code. `close_paper_position()` now propagates the outcome and timestamp to the linked `signals` row via its `signal_id` FK. Enables retrospective queries like "score 6.5 STRONG → WIN/LOSS distribution" that were impossible before because every `signals.outcome` was an empty string.

- **Drawdown circuit breaker is per-mode** (`run_bot.py`): Previously combined spot+futures into `total_dd`. A 12% futures collapse was masked by a 5% spot gain. Spot and futures now block independently — only the offending mode pauses new entries. Daily-loss check is also per-mode (`get_daily_pnl("spot")` and `get_daily_pnl("futures")` separately). Telegram circuit-breaker card shows both modes' DD and daily P&L for transparency.

- **Re-entry quality benchmark = last RESOLVED WIN/LOSS in same direction** (`run_bot.py:_check_reentry_quality`): Previously compared against the most recent close of any kind in the mode — a quick FLIP at +0.1% or a VOL_EXIT at −0.3% would set an arbitrary baseline for the next BUY entry. Now filtered to `outcome IN ('WIN','LOSS') AND type = ?` so the benchmark is a meaningful executed trade in the same direction.

### Added

- **`signal_blocks` table for gate-block tracking** (`trading/history.py`, `run_bot.py`): New table records every Phase 3 gate rejection — mode, signal type, gate tag (e.g. `confidence_first`, `fakeout_pyramid`, `regime_bearish`), reason, strength, confidence, and FK to the signal. 29 block sites in `run_bot.py` instrumented via a single `_block(phase3_actions, mode, signal, gate, reason)` helper that writes to DB, logger, and phase3 status in one call. Lets us answer "which gate blocks the most signals" so the strictest gates can be tuned.

  Suggested SQL:
  ```sql
  SELECT gate, COUNT(*) FROM signal_blocks
   WHERE timestamp >= date('now','-7 days')
   GROUP BY gate ORDER BY 2 DESC;
  ```

---

## 2026-05-14 — feat: complete outcome labels in Telegram + terminal display

### Changed

- **Telegram close notification labels** (`notifier/telegram.py`): Added human-readable labels for the four exit outcomes that previously fell through to raw `outcome` text: `TIME_EXIT` → "max hold time", `VOL_EXIT` → "volatility expansion", `FUNDING_EXIT` → "funding cost exit", `BREAKER_CLOSE` → "circuit breaker · equity".
- **Terminal performance breakdown** (`trading/paper.py`): `print_open_status()` and `print_paper_summary()` now report counts for VOL/TIME/FUNDING exits and BREAKER_CLOSE in addition to W/L/MC/BE. Short labels in the open-status one-liner (`VX`/`TX`/`FX`/`BR`), long labels in the paper summary block (`N Vol`/`N Time`/`N Fund`/`N Breaker`).
- **Telegram consolidated performance section** (`notifier/telegram.py`): Same outcome breakdown for spot/futures performance line — no more silent drops.

---

## 2026-05-14 — fix: closed_at corruption + recent win-rate denominator

### Fixed

- **`closed_at` column corrupted with price strings** (`trading/history.py`, `trading/paper.py`, `run_bot.py`): Five call sites (`TIME_EXIT`, `VOL_EXIT`, two `FUNDING_EXIT`, `FLIP`, plus the newly added `BREAKER_CLOSE`) were passing the exit *price* as the `closed_at` argument to `close_paper_position()`. Because SQLite stores TEXT columns as-is, rows ended up with `closed_at = "80938.53"` instead of an ISO timestamp. This silently broke two queries that compare `closed_at` lexicographically:
  1. `get_daily_pnl()` — daily-loss circuit breaker filter `closed_at >= "2026-05-14 00:00:00"`. Any numeric string starting with a digit `>= '2'` lexicographically wins, so historical VOL/TIME exits where BTC traded in the $30k–$99k range were always counted as "today's" P&L. The circuit breaker could fire incorrectly or fail to fire when it should.
  2. `_get_recent_win_rate()` — adaptive threshold cutoff `closed_at >= cutoff_iso`. Same lexicographic trap → over-counted stale closes in the recent window, dragging win rate down and pushing the threshold up.

  Fixes:
  - Added `exit_price REAL` column to `paper_positions`.
  - `close_paper_position()` now accepts `exit_price=` explicitly; numeric `closed_at` is auto-routed into `exit_price` and `closed_at` defaults to the ISO timestamp.
  - Migration repairs historical rows: any `closed_at` that parses as a float is moved into `exit_price` and `closed_at` is set to NULL.
  - All five call sites updated to pass `exit_price=` instead of `closed_at=`.

- **`_get_recent_win_rate()` over-counted non-WIN/LOSS outcomes** (`signals/market_data.py`): The denominator included VOL_EXIT, TIME_EXIT, FUNDING_EXIT, MACRO_CLOSE, BREAKER_CLOSE, FLIP — so a flurry of VOL_EXITs at small losses (caused by the prior ATR-scale bug) dragged the win rate down and triggered aggressive +1.0 threshold raises in the 24h fast-window logic. Filter changed to `outcome IN ('WIN','LOSS')` matching `get_win_rate()`.

---

## 2026-05-14 — fix: per-mode ATR + emergency-close P&L + trail outcome labels

### Fixed

- **Wrong ATR scale passed to futures positions** (`run_bot.py`, `trading/paper.py`): `check_and_close_positions()` for `mode='futures'` was being called with `current_atr` taken from the SPOT signal (4H scale) whenever a spot signal existed. Live data shows spot 4H ATR (~700) is roughly 2× futures 1H ATR (~330), so the VOL_EXIT check `current_atr > entry_atr × 2.0` triggered on essentially every cycle for futures positions opened at 1H ATR. This was the root cause behind every futures position closing via VOL_EXIT in the May 9–13 live run — raising `vol_expansion_exit_mult` to 2.0 helped but did not address the underlying mismatch. Fixed by computing `spot_atr` and `fut_atr` separately and passing each mode its own ATR. Mid-cycle position check now caches per-mode (`_last_atr_spot`, `_last_atr_fut`).

- **EMERGENCY close used `pnl=0`** (`run_bot.py:351-365`): When equity drops below `min_equity_pct` (50%), `close_paper_position()` was called with hard-coded `pnl=0`, masking the actual realised loss in the breaker. Fixed to compute P&L at the latest signal price (futures entry preferred, then spot) with direction-aware sign, and pass `closed_at` for accurate exit records.

- **Trail outcome mislabelled "WIN" when net P&L negative** (`trading/paper.py`): When a trailing stop hit exactly at breakeven (trail = entry) with no partial taken, outcome was labelled `WIN` because the check was `trail >= entry`, but the net P&L after entry+exit fees (~0.18%) and slippage was actually negative. Outcome now labels by `exit_pnl > 0` (post-fee P&L) for both BUY and SELL exits.

- **Candlestick pattern `KeyError` if dict malformed** (`signals/engine.py:530-537`): Direct `cs['bullish']` access would crash if `detect_candlestick_pattern()` ever returned a dict missing those keys. Defensive `.get()` used instead.

---

## 2026-05-14 — fix: VOL_EXIT too aggressive + HTF conflict penalty

### Fixed

- **VOL_EXIT multiplier too low** (`config.py`): `vol_expansion_exit_mult` raised 1.5 → 2.0. At 1.5×, futures positions were closed within 1–2 cycles whenever volatility expanded slightly (ATR 1.5× entry ATR), preventing trades from reaching TP1. All 3 futures positions in live data were VOL_EXIT at small losses. At 2.0× the threshold is more realistic — requires a true volatility spike (doubled ATR) before force-closing.

- **HTF conflict no penalty** (`signals/engine.py`): When both HTF timeframes actively oppose each other (4H BULLISH vs 1D BEARISH or vice versa), the engine previously showed a "caution" note but did not reduce the signal score. In live data, 100% of signals fired with HTF misalignment. Fixed: when `aligned=False` and the two timeframes are directly opposing (BULLISH vs BEARISH — not just NEUTRAL), the dominant side (buy or sell) is penalised −1.0. This makes borderline signals drop below threshold rather than firing against the longer-term trend.

---

## 2026-05-12 — fix: 2 paper-trading position bugs (gap-through P&L, return type)

### Fixed

- **Gap-through TP1+TP2 same-cycle P&L understatement** (`trading/paper.py`): When price gaps through both TP1 and TP2 in a single bot cycle, `pos.get("partial_pnl")` was returning the stale value from the loop-start snapshot (0 for fresh positions) because the `pos` dict was never updated after `sh.partial_close_position()`. Combined P&L was calculated as `0 × 0.5 + remaining_pnl × 0.5` instead of the correct blend. Fixed by adding `pos['partial_pnl'] = pnl` immediately after `sh.partial_close_position()` in both BUY (line 223) and SELL (line 290) TP1 blocks.
- **`check_and_close_positions()` returns `None` instead of `[]`** (`trading/paper.py:117`): When no open positions exist, the function returned `None` implicitly. Callers used `or []` defensively so no crash occurred, but the implicit `None` was a latent bug. Fixed to `return []`.

---

## 2026-05-12 — fix: misleading "pyramid eligible" label in VERDICT display

### Fixed

- **"pyramid eligible" shown when no positions exist** (`signals/terminal.py`): The label `🧩 pyramid eligible` appeared in the VERDICT box for every SPOT STRONG signal, regardless of whether any positions were open. This was confusing because it implies pyramiding happened or should have happened, even when the first-entry gates (fakeout, trend confluence, S/R proximity, etc.) blocked the entry. Fixed: now checks `get_open_position_count_by_direction()` — if open positions exist, shows `🧩 pyramid eligible`; if none, shows `⭐ entry grade: STRONG` instead.

---

## 2026-05-12 — feat: 3 new analysis conditions (MFI, CMF, Taker Ratio) + MACD ADX gate

### Added

- **Condition 20 — MFI (Money Flow Index)** (`signals/engine.py`, `signals/indicators.py`, `signals/ohlcv.py`): Volume-weighted RSI combining price direction + volume to detect institutional flow. Oversold ≤20 → +1.5, buy zone 21–40 → +0.75, sell zone 60–79 → +0.75, overbought ≥80 → +1.5. Applies to both spot and futures.
- **Condition 21 — CMF (Chaikin Money Flow)** (`signals/engine.py`, `signals/indicators.py`, `signals/ohlcv.py`): 20-period accumulation/distribution oscillator measuring institutional buying vs. selling pressure. Strong accumulation ≥+0.25 → +1.0, mild ≥+0.10 → +0.5, mild distribution ≤−0.10 → +0.5, strong ≤−0.25 → +1.0. Applies to both spot and futures.
- **Condition 22 — Taker Buy/Sell Ratio** (`signals/engine.py`, `signals/market_data.py`, `signals/futures.py`): Binance futures aggressive order-flow metric. Ratio ≥1.2 (buyers dominant) → +1.0, ≤0.8 (sellers dominant) → +1.0 against. Futures-only condition.
- **`compute_mfi()`** (`signals/indicators.py`): Money Flow Index calculation (14-period default).
- **`compute_cmf()`** (`signals/indicators.py`): Chaikin Money Flow calculation (20-period default).
- **`fetch_taker_buy_sell_ratio()`** (`signals/market_data.py`): Fetches Binance `/futures/data/takerlongshortRatio` and returns `{ratio, bias}` dict.
- **MFI/CMF in terminal display** (`signals/terminal.py`): Both indicators shown in TECHNICALS section with color-coded oversold/overbought/accumulation tags.
- **MFI/CMF in `_last` dict** (`signals/spot.py`, `signals/futures.py`): Added `mfi` and `cmf` keys for downstream display.

### Improved

- **MACD ADX gate** (`signals/engine.py`): MACD crossover now awards full 1.5 weight only when ADX ≥ 20 (trending market); reduced to 0.75 in ranging markets (ADX < 20) to suppress false signals. Reason appended: "(ADX N — reduced)".
- **ADX pre-computation** (`signals/engine.py`): ADX computed once at the start of `generate_signals()` into `_adx_pre` so condition 3 (MACD) can use it before condition 18 (ADX) executes.

### Config

- **`SIGNAL_MAX_SCORE`** (`config.py`): Updated 22.25 → 25.75 (+1.5 MFI +1.0 CMF +1.0 taker ratio).
- **`SPOT_MAX_SCORE`** (`config.py`): Updated 19.25 → 21.75 (+1.5 MFI +1.0 CMF).

---

## 2026-05-12 — fix: Telegram SELL signal missing confidence label and action guidance

### Fixed

- **SELL header missing confidence tier** (`notifier/telegram.py`): `_format_consolidated_telegram()` SELL branch did not include the confidence label (STRONG/WEAK/NORMAL) in the header line, unlike BUY. Fixed: `conf_str` now appended for SELL too.
- **SELL action guidance not confidence-aware** (`notifier/telegram.py`): BUY has 3 action variants (STRONG/WEAK/NORMAL), SELL always showed the same generic message. Fixed: SELL now shows "strong signal · full size", "weak signal · reduce size", or "signal confirmed" based on confidence tier.

---

## 2026-05-12 — fix: terminal display bugs for FUTURES SHORT

### Fixed

- **VERDICT emoji always 🟢** (`signals/terminal.py`): `display_analysis()` VERDICT section used a hardcoded `🟢` for all active signals including SELL. Fixed: now `🔴` for SELL, `🟢` for BUY.
- **SL percentage missing minus sign** (`signals/terminal.py`): `display_combined()` showed SL as `(2.00%)` without the leading `-`. Fixed to `(-2.00%)` for consistency with `display_analysis()`.

---

## 2026-05-12 — fix: 5 strategy bugs (HTF alignment, RSI bias, cache, liquidation, sizing)

### Fixed

- **HTF NEUTRAL-NEUTRAL falsely aligned** (`signals/htf.py`): When both timeframes returned NEUTRAL, `trend_match = True` because NEUTRAL == NEUTRAL, incorrectly awarding +2.0 HTF alignment score in flat markets. Fixed: alignment requires at least one non-NEUTRAL trend (`htf['4h'] != 'NEUTRAL'`). Same fix applied to spot HTF (`1d != NEUTRAL` before comparing `1d == 1w`).
- **RSI asymmetric scoring** (`signals/engine.py`): BUY zone (RSI 30–50) scored +1.0 while SELL elevated (RSI 55–70) only scored +0.5 — a systematic long bias. Fixed: sell zone broadened to 50–70 and raised to +1.0, matching buy zone weight symmetrically.
- **Spot cache shallow copy** (`signals/spot.py`): Cache hit returned `dict(signal)` which only copied top-level keys; nested dicts (`_market`, `_htf`, `_news_data`) were shared references. Mutation by caller between cache hits could corrupt the cached value. Fixed: `copy.deepcopy()` ensures full isolation.
- **Liquidation price formula** (`signals/sizing.py`): Previous formula `entry * (1 - (1 - mm_rate) / leverage)` gave near-zero values at leverage=1. Fixed: Binance isolated-margin formula `entry * (1 - 1/leverage) / (1 - mm_rate)` with explicit 0/inf guard when leverage=1.
- **Division by zero in leverage calculation** (`signals/sizing.py`): `int(needed_position / max_margin)` could divide by zero if `balance = 0`. Fixed: falls back to `effective_max` when `max_margin <= 0`.

---

## 2026-05-12 — fix: TP2 < TP1 bug + "CrySignal" header in run_bot.py

### Fixed

- **TP2 below TP1 for BUY (and above TP1 for SELL)** (`signals/engine.py`): The resistance/support cap on TP2 did not check whether the capped value would still be beyond TP1. When resistance fell between entry and TP1 (e.g., resistance=$82,479, TP1=$84,220), TP2 was capped at resistance×0.995=$82,067 — less than TP1. Fixed: cap is only applied if the capped value still exceeds TP1 (BUY) or is still below TP1 (SELL). 4 new TP2 unit tests added.
- **"CrySignal" header** (`run_bot.py`): The `run_cycle()` status header displayed "CrySignal · BTC/USDT" at the start of each cycle. Fixed to "SpotSignal · BTC/USDT".

---

## 2026-05-12 — test: pipeline dummy-data test suite (25 cases, all pass)

### Added

- **`test_pipelines.py`**: 25 dummy-data tests covering all pipeline combinations without network or DB. Tests `_mode_label()`, compact formatter, consolidated formatter, terminal `display_combined()`, absence of `_conflict` in codebase, and edge cases (SHORT SL direction, HOLD gap display, None signal handling).

### Fixed

- **VERDICT section label in consolidated Telegram** (`notifier/telegram.py`): The VERDICT section used `"FUTURES"` regardless of direction. Updated to `"FUTURES LONG"` / `"FUTURES SHORT"` / `"FUTURES"` for consistency with the rest of the message.

---

## 2026-05-11 — feat: remove conflict detection — spot/futures/long/short pipelines fully independent

### Changed

- **Conflict detection removed** (`run_bot.py`): Deleted the cross-pipeline suppression block that forced both signals to HOLD when SPOT 4H and FUTURES 1H disagreed in direction. SPOT 4H and FUTURES 1H are different timeframes by design — a 1H bearish signal during a 4H bullish trend is a normal pullback, not a contradiction. Each pipeline now fires independently.
- **Pipeline labels direction-aware** (`notifier/common.py`, `signals/terminal.py`): Futures signals now show as "FUTURES LONG 1H" or "FUTURES SHORT 1H" (instead of generic "FUTURES 1H") making the three independent pipelines explicit: SPOT 4H · FUTURES LONG 1H · FUTURES SHORT 1H.
- **`_conflict` display code removed** (`signals/terminal.py`, `notifier/telegram.py`): All `_conflict` key checks and CONFLICT display branches cleaned up from `_signal_box()`, `_combined_box()`, `display_combined()`, `_format_compact_signal_telegram()`, and `_format_consolidated_telegram()`.

---

## 2026-05-11 — fix: terminal/Telegram display — conflict label, wrong app name, hardcoded count

### Fixed

- **"CrySignal" wrong app name** (`signals/terminal.py`, `notifier/telegram.py`): `display_combined()` header and Telegram consolidated message header showed "CrySignal · BTC/USDT" instead of "SpotSignal · BTC/USDT". Fixed in both places.
- **`_signal_box()` conflict HOLD shows wrong reason** (`signals/terminal.py`): When both pipelines conflict (BUY vs SELL), the HOLD verdict in the single-pipeline display showed "news downgrade → HOLD" (gap < 0 branch) instead of "⚠ CONFLICT". Fixed: `_conflict` key checked first in `_signal_box()`, `_combined_box()`, and the per-mode HOLD section of `display_combined()`.
- **`_format_compact_signal_telegram()` conflict HOLD** (`notifier/telegram.py`): The compact card used as fallback (when only one pipeline runs) showed a negative gap and no conflict context. Fixed: HOLD header now shows "⚠️ CONFLICT" and score line shows "opposing signals cancel".
- **Hardcoded "17" in SIGNAL REASONS label** (`signals/terminal.py`): Changed "of 17" to "active" since condition count has grown past 17.

---

## 2026-05-11 — fix: divergence pivots used close price, cache writes non-atomic, bearish regime incomplete

### Fixed

- **RSI divergence using close instead of high/low** (`signals/indicators.py`): `detect_rsi_divergence` stored `closes[i]` when building swing pivot lists but was comparing them against actual `lows[i]`/`highs[i]` for the lower-low / higher-high check. A hammer candle (close near top, wick near bottom) would fail the bearish lower-low test even though the actual low was lower. Fixed: pivots now store `lows[i]` for swing lows and `highs[i]` for swing highs.
- **Cache writes non-atomic** (`signals/market_data.py`): OI, stablecoin, and BTC dominance cache files were written via raw `open()` instead of the shared `save_cache()` helper, risking corrupt JSON if the process was killed mid-write. Fixed: all three use `save_cache()` which writes to `.tmp` then `os.replace()`.
- **OHLCV staleness check always bypassed** (`signals/ohlcv.py`): `_validate_ohlcv` checked `df.index[-1].timestamp()` to detect stale data, but the DataFrame had an integer index (timestamp was a column), so `.timestamp()` raised `AttributeError` and `last_ts` was always 0. Fixed: `df.set_index('timestamp')` now called before indicators are computed, converting the index to `DatetimeIndex`.
- **`_is_bearish_regime` missed VOLATILE bearish** (`run_bot.py`): The function guarding spot BUY entries only blocked in `TRENDING` + `BEARISH` regimes. A `VOLATILE` + `BEARISH` regime (extreme ATR percentile, DI− dominant) would pass through and allow a spot BUY entry against a confirmed bearish trend. Fixed: added `"VOLATILE"` to the allowed blocking regimes.

---

## 2026-05-11 — fix: strategy review — fees, threshold floor, sizing, config

### Fixed

- **TP1/TP2 exits missing fees** (`trading/paper.py`): TP1 and TP2 exits were computing raw P&L without deducting fees or slippage. Paper trading WIN results were overstated by ~0.18% per futures trade (0.09% spot). Fixed: TP1 deducts entry+exit costs (×2 sides); TP2 deducts exit cost only (entry was counted at TP1).
- **Session threshold bump could fall below floor** (`signals/engine.py`): US session bump (−0.25) applied to an already-floored adaptive threshold (e.g. 4.0) would produce 3.75 — below `SPOT_THRESHOLD_MIN`. Fixed with `max(..., 3.0)` floor after all adjustments.
- **`max_position_hours_spot` too tight** (`config.py`): 48h = 12 candles on 4H, forcing TIME_EXIT before a typical swing trade resolves. Raised to 72h (18 candles) — same as futures.
- **Funding exit thresholds not symmetric** (`config.py`): `close_short_rate` was −0.08 while `close_long_rate` is +0.10. Comment claimed symmetry. Fixed to −0.10.
- **`SIGNAL_MAX_SCORE` / `SPOT_MAX_SCORE` too low** (`config.py`): Gold/VIX bonus conditions (+0.25 each) added since initial calibration were not reflected in the max score constants, causing display to show >100% in extreme conditions. Updated: 22.25→22.75 (futures), 18.75→19.25 (spot).

---

## 2026-05-11 — fix: HTF scoring ignores direction — SELL signals systematically suppressed

### Fixed

- **`_htf_score` ignores HTF direction** (`signals/engine.py`): When HTF was bearish-aligned (4H=BEARISH, 1D=BEARISH), `_htf_score('BUY')` still returned 1.0–1.5 because the function only checked `htf['aligned']` without verifying the aligned direction matched the signal direction. Fixed: aligned bonus is now only granted when `aligned_dir == 'BULLISH'` for BUY or `aligned_dir == 'BEARISH'` for SELL.
- **`elif sell_add > 0` silently discards SELL HTF score** (`signals/engine.py`): Because `buy_add` was always > 0 in bearish HTF (due to the bug above), the `elif` branch for sell was never reached. Combined effect: in bearish-aligned HTF, `buy_conditions` incorrectly received +1.0–1.5 and `sell_conditions` received +0 instead of +1.75–2.0. Fixed: the `elif` is now a dominant-side comparison (`buy_add > sell_add` vs `sell_add > buy_add`).

---

## 2026-05-11 — fix: Telegram misleading "news downgrade" label on directional conflict

### Fixed

- **Telegram conflict display** (`run_bot.py`, `notifier/telegram.py`): When SPOT and FUTURES signals are opposing (BUY vs SELL), both are suppressed to HOLD. Previously the HOLD header in Telegram incorrectly showed "news downgrade" or "gap 0.00 READY" because the `gap < 0` branch fired (score already exceeded threshold). Now both compact and detailed HOLD formatters check for `signal["_conflict"]` and display `⚠️ CONFLICT` with the actual conflicting directions.

---

## 2026-05-10 — feat: Telegram detail — technicals, HTF, reasons, Gold/VIX

### Added

- **Technicals section per pipeline** (`notifier/telegram.py`): New `━━━ 🔬 TECHNICALS ━━━` block for both SPOT 4H and FUTURES 1H showing RSI (with OB/OS tag), MACD + signal, StochRSI, VWAP, ATR, OBV slope, RSI divergence, candlestick pattern, and Regime/ADX.
- **HTF Alignment section** (`notifier/telegram.py`): New `━━━ ⏱ HTF ALIGNMENT ━━━` block showing per-timeframe trend, RSI, MACD direction, volume trend, and aligned/diverging status for each pipeline.
- **Reasons list in VERDICT** (`notifier/telegram.py`): Up to 12 scoring reasons per mode now shown under the verdict (✅/❌/⚠️ icons). Previously reasons were absent from the consolidated message.
- **Gold & VIX in Market Structure** (`notifier/telegram.py`, `signals/futures.py`, `signals/spot.py`): Gold price (GC=F) and CBOE VIX now fetched in parallel and displayed in the Market Structure section. Both pipelines add `gold` and `vix` keys to `market_structure`.

---

## 2026-05-10 — fix: Gold & VIX data sources + Gold risk-on scoring

### Fixed

- **Gold data source** (`signals/market_data.py`): Replaced PAXG (PAX Gold crypto token) with Yahoo Finance `GC=F` (gold futures). PAXG had crypto-market noise independent of actual gold prices.
- **VIX data source** (`signals/market_data.py`): Replaced `volatility-index-token` (invalid CoinGecko crypto token) with Yahoo Finance `^VIX` (CBOE VIX). Previous implementation returned crypto token price, not the actual equity volatility index.

### Added

- **Gold falling = risk-on buy signal** (`signals/engine.py`): Gold price dropping >0.5% now adds `buy_conditions += 0.25` with reason note. Previously only Gold rising + BTC falling was scored (sell side) — the bullish counterpart was missing.

---

## 2026-05-10 — feat: Condition #19 — Candlestick Pattern Recognition

### Added

- **Candlestick pattern recognition — Condition #19** (`signals/indicators.py`, `signals/engine.py`): New `detect_candlestick_pattern(df)` detects 4 bullish and 4 bearish reversal patterns from the last 3 OHLCV candles. Only the highest-weight pattern per direction is counted (no stacking). Bearish patterns are only scored in futures mode (spot is BUY-only).
  - Bullish: ENGULFING (+1.0), MORNING_STAR (+1.0), HAMMER (+0.75), HARAMI (+0.5)
  - Bearish: ENGULFING (+1.0), EVENING_STAR (+1.0), SHOOTING_STAR (+0.75), HARAMI (+0.5)
- **Max scores updated** (`config.py`): `SPOT_MAX_SCORE` 17.75 → 18.75, `SIGNAL_MAX_SCORE` 21.25 → 22.25

---

## 2026-05-10 — Low Priority Fixes: Backtest Parity, Adaptive Threshold, Wyckoff, S/R Recency

### Changed

- **Backtest trail now matches live paper.py behavior** (`backtest.py`): `_simulate_forward()` reads `trailing_post_tp1_factor` (0.8) and `trailing_advance_min_ratio` (0.5) from `RISK_CONFIG`, applying the same minimum-advance gate and post-TP1 tightening as `paper.py`. Previously backtest trail was always identical to paper.py from before the critical fixes — results were now diverging.
- **Backtest futures funding exit proxy** (`backtest.py`): Simulates a FUNDING_EXIT when unrealized gain exceeds 12% on a futures position (proxy for crowded funding regime). Historical funding data is unavailable in backtest, but extreme sustained moves strongly correlate with positive funding. Applies to both BUY and SELL directions before partial TP.
- **Adaptive threshold: 24h fast window added** (`signals/market_data.py`): `_get_adaptive_threshold()` now checks a 24h window first: if ≥4 signals fired AND win rate < 30%, threshold raises +1.0 immediately (vs the slow 72h raise of +0.5/0.75). Addresses lag where a losing streak on day 1-2 wasn't reflected until day 4. 72h standard window unchanged.
- **Wyckoff Effort vs Result thresholds relaxed** (`signals/engine.py`): Volume climax threshold lowered from `2.0×` → `1.5×` avg and range threshold from `< 0.5×` → `< 0.75×` ATR, making the pattern fire more often. Added directional confirmation: accumulation requires green close (close ≥ open), distribution requires red close. Close position thresholds widened to 0.40/0.60 from 0.35/0.65.
- **S/R detection returns nearest level (not farthest) + recency preference** (`signals/indicators.py`): Previous code sorted resistance descending and returned the highest (furthest) level — now returns the lowest resistance above close (nearest). Among pivots within one ATR band of the nearest level, the most recent pivot is preferred. Same logic applied to support. This corrects both the direction bug and stale-pivot preference.

---

## 2026-05-10 — Medium Quality Fixes: Daily Limit, HTF Volume, TP2 Resistance, Sentiment Freshness, Divergence ATR

### Fixed

- **Daily loss limit circuit breaker now enforced** (`trading/history.py`, `run_bot.py`): Added `get_daily_pnl()` to history.py (sums closed P&L since UTC midnight). `run_bot.py` now checks `daily_pnl < -daily_loss_limit` (default 5%) alongside the existing drawdown check. Both conditions block new entries and send a Telegram alert. Previously `RISK_LIMITS["daily_loss_limit"]` was defined but never used.
- **HTF volume trend uses EWM instead of SMA** (`signals/htf.py`): `_htf_indicators()` now computes `vol_ema5` and `vol_ema20` via `ewm(span=…, adjust=False)`. The previous `rolling(20).mean()` and `tail(5).mean()` gave equal weight to candles 20 weeks ago (on 1W) and last week — EWM weights recent volume higher, making trend detection more responsive.
- **TP2 capped below nearest resistance (BUY) / above support (SELL)** (`signals/engine.py`): If `support_resistance` contains a level between entry and the raw TP2, TP2 is set to `resistance × 0.995` (or `support × 1.005` for shorts). Prevents setting aggressive TP2 targets past a strong structure level that typically absorbs price.
- **News sentiment ignores articles older than 24h** (`signals/sentiment.py`): CSV is now filtered to rows with `timestamp >= now - 24h` before the `head(7)` selection. If scraper stalled, stale headlines no longer bias the combined sentiment score. Rows are sorted newest-first so the 7 freshest articles are always used.
- **RSI divergence threshold scales with ATR** (`signals/indicators.py`): Fixed `threshold = 0.002` replaced with `max(0.002, ATR / price)`. At BTC $100k with ATR $200 (0.2%), threshold stays at 0.2%. At high volatility with ATR $500 (0.5%), threshold rises to 0.5% — preventing noise pivots from triggering false divergence signals.

---

## 2026-05-10 — Critical Quality Fixes: Trail Noise, HTF False Positives, Confidence Staleness, Regime Filter

### Fixed

- **Trailing stop no longer ratchets on micro-moves** (`trading/paper.py`, `config.py`): Trail only advances when the new level is at least `ATR × trail_factor × 0.5` above the current trail. Previously, any single-candle close slightly above trail would update it, causing gradual ratcheting in sideways markets and premature stop-outs on normal pullbacks. Added `trailing_advance_min_ratio: 0.5` to `RISK_CONFIG`.
- **Trailing stop tightens 20% after TP1 hit** (`trading/paper.py`, `config.py`): After the first 50% partial close, the remaining position uses `trail_factor × 0.8` instead of the full factor. At half position size the risk profile is lower, so a tighter trail protects the accumulated gain more aggressively. Added `trailing_post_tp1_factor: 0.8` to `RISK_CONFIG`.
- **HTF aligned flag no longer false-positive on momentum exhaustion** (`signals/htf.py`): `aligned=True` now requires that the two HTF timeframes are NOT both in an extreme counter-trend RSI zone. Example: 4H BULLISH + 1D BULLISH both overbought → `aligned=False` (impending reversal, not a safe buy setup). Both `get_htf_trend()` (futures) and `get_spot_htf_trend()` (spot) updated via shared `_htf_aligned()` helper.
- **Confidence recalculated after news integration** (`signals/engine.py`): `integrate_news_with_signal()` now calls `get_signal_confidence()` at the end to reflect post-news strength. Previously a signal that dropped from strength 6.5 → 4.2 after news was still labeled "STRONG", allowing pyramid entries to open on stale confidence.
- **Regime filter only blocks TRENDING + BEARISH entries** (`run_bot.py`): `_is_bearish_regime()` now requires `regime == "TRENDING"` in addition to `trend_dir == "BEARISH"`. In ranging/transition markets (ADX < 20-25), DI- > DI+ is normal oscillation — blocking spot BUY in these conditions was incorrectly rejecting valid pullback entries.

---

## 2026-05-10 — Strategy Tuning: 10 Parameter Fixes (Vol Exit, Trail, OBV, S&P, VWAP, Funding, Time Exit, EMA Slope, BB Squeeze, Pyramid SL)

### Changed

- **EMA 200 condition now includes slope** (`signals/engine.py`): Condition #1 differentiates between price above a rising EMA (full 1.0 pt) vs price above a flat/falling EMA (0.5 pt). Previously, a bullish position in a months-long uptrend always scored 1.0 regardless of EMA momentum. Uses a 5-candle slope to avoid single-candle noise.
- **Bollinger Band middle zone replaced with squeeze detection** (`signals/engine.py`): The unconditional ±0.25 "price above/below BB middle" score is replaced with a volatility compression check. Score only awarded when the current BB width is in the bottom 30th percentile of the past 20+ candles (squeeze), combined with price direction vs middle. This was previously firing on almost every non-extreme candle.
- **Pyramid SL tightening: multiplicative → additive ATR-based** (`run_bot.py`, `config.py`): SL per pyramid level now uses `entry - atr × max(1.0, 1.5 - 0.25 × (n-1))` instead of `sl_dist × 0.8^(n-1)`. Results: Entry #2 = 1.25× ATR (was 0.8×), Entry #3 = 1.0× ATR (was 0.64×). The multiplicative formula compounded to below-wick levels at entry #3; the additive formula has a hard 1.0× ATR floor. Added `tighten_sl_atr_step: 0.25` to pyramid config.

---

## 2026-05-10 — Strategy Tuning: 7 Parameter Fixes (Vol Exit, Futures Trail, OBV, S&P, VWAP, Funding, Time Exit)

### Changed

- **S&P500 weight halved for spot mode** (`signals/engine.py`): S&P500 bias now scores 0.5 (spot) vs 1.0 (futures). BTC-SPX correlation weakens during crypto-driven cycles; 1.0 was equivalent to a MACD crossover — too high for an external macro factor. `SPOT_MAX_SCORE` updated 18.25 → 17.75.
- **VWAP requires recent crossover** (`signals/engine.py`): Condition #17 now only scores when price crossed the VWAP in the last 5 candles (was below/above within lookback window). Pure "price above VWAP" in a sustained trend no longer awards 0.75 automatically — that was effectively a free score in any uptrend.
- **Funding exit short threshold symmetric** (`config.py`): `close_short_rate` raised from `-0.05%` → `-0.08%`. The previous asymmetry (long closed at >0.10%, short closed at <-0.05%) was treating shorts as far more sensitive than longs. `-0.08%` is more proportional.
- **Spot time exit reduced to 48h** (`config.py`, `trading/paper.py`, `backtest.py`): Added `max_position_hours_spot: 48`. BTC 4H signals typically materialize within 12-15 candles (48-60h); holding to 72h locks capital in declining-quality setups. Futures unchanged at 72h. Both paper.py and backtest.py now read mode-aware values.

---

## 2026-05-10 — Strategy Tuning: 3 Parameter Fixes (Vol Exit, Futures Trail, OBV Filter)

### Changed

- **Vol expansion exit threshold tightened** (`config.py`): `vol_expansion_exit_mult` reduced from `2.0` → `1.5`. BTC 4H ATR can spike 1.8-2.0× in a single candle during news events, meaning the 2.0× exit was triggering *after* damage already occurred. 1.5× catches exhaustion earlier while still filtering noise.
- **Futures trailing stop loosened** (`config.py`): `FUTURES_CONFIG["trailing_atr_factor"]` raised from `0.7` → `0.9`. At 0.7× ATR on 1H candles, normal wicks frequently triggered premature trail exits — the tighter trail was intended to reflect leverage amplification, but 0.7× is below typical wick size on BTC 1H. Spot trail unchanged at 1.0×.
- **OBV activation threshold tightened** (`signals/engine.py`): OBV signal threshold raised from `obv_rel >= 0.001` → `>= 0.002`. The 0.001 threshold fired on nearly every candle with any volume, making the 0.75-point OBV condition a near-automatic score contribution. 0.002 requires meaningful net OBV flow relative to 5-candle volume.

---

## 2026-05-10 — Pyramid Strategy Review: 2 Bug Fixes (Cache Mutation, P&L Weighting)

### Fixed

- **Spot signal cache no longer mutated by run_bot** (`signals/spot.py`): `analyze_spot_signal()` was returning the cached dict reference directly. `run_bot.py` mutates `spot_signal["type"]`, `stop_loss`, `take_profit`, and `tp2` at multiple points (HOLD forcing, SL tightening for pyramid entries). Subsequent bot cycles within the same 4H candle received a corrupted cached signal — e.g. a forced HOLD would suppress valid signals for the rest of the candle, and pyramid SL tightening would compound on itself each cycle. Fixed by returning `dict(_spot_cache["signal"])` (shallow copy) on cache hit.
- **Pyramid P&L now weighted by size_factor** (`trading/history.py`): `close_paper_position()` was storing raw `pnl_pct` for all positions regardless of pyramid size. Entry #3 (25% of base size) was reporting the same percentage contribution as Entry #1 (100%), inflating aggregate P&L stats and win-rate calculations. Fixed in `close_paper_position()` by multiplying `pnl_pct` by the position's stored `size_factor` (1.0 for initial entries, 0.5/0.25 for pyramid entries) before storing.

---

## 2026-05-10 — Full Codebase Review: 3 Bug Fixes (Paper Trail Fee, Sizing Threshold, Docstring)

### Fixed

- **`paper.py` trailing stop exits now apply exit fees** (`trading/paper.py`): BUY and SELL trailing stop exits were computing P&L directly (`(trail - entry) / entry`) without fees. All other exit types (MACRO_CLOSE, TIME_EXIT, VOL_EXIT, FUNDING_EXIT) use `_calc_pnl()` which subtracts `(fee + slippage)`. Both trail branches now call `_calc_pnl(pos, trail)` for consistency — trail exits were overstating P&L by ~0.15% (futures) or ~0.30% (spot) per trade.
- **Spot position sizing ATR percentile thresholds use `>=` consistently** (`signals/sizing.py`): spot used strict `>` while futures used `>=`, causing a one-position edge-case discrepancy at exactly `atr_pct = 0.90` and `0.75`. Both now use `>=`.
- **`spot.py` docstring updated to match actual behavior** (`signals/spot.py`): docstring claimed "15 conditions (no funding/L/S/OI/basis)" but the pipeline fetches funding rate and L/S ratio, which engine.py uses at ½-weight (0.25 each) for spot. Docstring now accurately describes behavior; OI and basis remain excluded.

---

## 2026-05-10 — Technical Indicator Review: 4 Correctness Fixes (ADX, Backtest HTF)

### Fixed

- **ADX minus DM formula corrected** (`signals/indicators.py`): was using `low.diff().abs()` (always positive) causing false -DM readings on gap-up days. Fixed to `-low.diff()` so -DM only fires when price actually moves down, matching Wilder's canonical definition.
- **Backtest HTF MACD now uses actual MACD** (`backtest.py`): was comparing `ohlc[-1] > ohlc[-2]` (price direction) instead of EMA12−EMA26 vs signal line EMA9. Now calls `calculate_macd()` from `signals/indicators.py` — same function used by the live engine.
- **Backtest HTF RSI now uses 5-zone classification** (`backtest.py`): was using 3 zones (oversold/neutral/overbought) while live `htf.py` uses 5 (oversold/low/neutral/elevated/overbought). Unified to match live behavior.
- **Backtest HTF RSI now uses Wilder's algorithm** (`backtest.py`): was using EWM approximation directly on gain/loss. Now calls `calculate_rsi()` from `signals/indicators.py` — same Wilder's iterative smoothing used by the live engine.

---

## 2026-05-10 — Futures Strategy Review: 3 Bug Fixes (Backtest Double-Bump, OI Asymmetry)

### Fixed

- **Backtest no longer double-applies regime + session threshold bumps** (`backtest.py`): `effective_threshold` was computed as `base + regime_bump + session_bump` before being passed to `generate_signals()`, which then added them again internally (regime from same window = identical value; session from `datetime.now()` = wrong historical time). Backtest now passes just the base adaptive threshold; the engine applies both adjustments exactly once.
- **OI×Price bear case now symmetric with bull case** (`signals/engine.py`): `OI↑+Price↓` (new shorts opening as price falls = confirmed distribution) was scored `+0.5` sell while the mirror condition `OI↑+Price↑` scored `+0.75` buy. Updated to `+0.75` — equal information strength in opposite directions.
- **`SIGNAL_MAX_SCORE` comment updated** (`config.py`): replaced stale calculation comment with accurate description (practical max ~21.25 after diminishing-returns penalty; theoretical ceiling ~22).

---

## 2026-05-10 — Spot Strategy Review: 5 Bug Fixes (Scoring, Backtest Fees, Gates)

### Fixed

- **RSI divergence no longer double-inflates scores** (`signals/engine.py`): when bullish divergence fires against an overbought RSI, the OB sell score is now cancelled (−1.5) before adding to buy; previously only the buy side increased, leaving sell inflated. Same fix applied for bearish divergence + oversold RSI.
- **RSI divergence now immune to diminishing-returns penalty** (`signals/engine.py`): divergence scoring block moved to after the correlated-extremes penalty block. Divergence measures price-RSI momentum — structurally independent from RSI/BB/StochRSI price extremes — so it should not be discounted when 3 extremes cluster. Both old blocks (early scoring + override) replaced with a single consolidated post-penalty block.
- **Backtest trailing stop exits now deduct exit fees** (`backtest.py`): trailing stop P&L was computed inline without any exit cost. Now applies `(fee_pct + slippage)` to the trail price before computing P&L, consistent with how TP targets are fee-adjusted.
- **Backtest TIME_EXIT / VOL_EXIT now use mode-aware taker fee** (`backtest.py`): `_calc_backtest_pnl` was applying slippage-only on exit (comment read "fee already in entry"). Updated to apply the correct taker fee per mode (0.10% spot, 0.04% futures) plus slippage on exit, matching the live `trading/paper.py` cost model.
- **Backtest spot entry gates now include psychology SL check** (`backtest.py`): added gate matching live `run_bot.py` behavior — skips entry if SL is within 0.15% below a $1,000 round number (stop-hunt zone).
- **`SPOT_MAX_SCORE` comment updated** (`config.py`): updated value to 18.25 and corrected comment; previous value (17.25) was an underestimate from an older condition set.

---

## 2026-05-09 — Strategy Overhaul: Signal Quality, Risk Gates, Exit Conditions, Formula Fixes

### Added

- **5 signal quality improvements** (`signals/engine.py`, `signals/spot.py`, `signals/market_data.py`):
  - **Diminishing returns** on correlated OS/OB conditions (RSI+BB+StochRSI): 1st full weight, 2nd −0.75, 3rd −1.5
  - **RSI divergence priority** — suppresses contradictory RSI zone score (divergence is stronger)
  - **Spot vs Futures directional conflict** — when spot=BUY and futures=SELL, both downgraded to HOLD
  - **4H candle caching** (`signals/spot.py`) — returns cached result within same candle, saves 75% API calls
  - **Quality-aware adaptive threshold** (`signals/market_data.py`) — win rate <35% → +0.75 raise; ≥60% → −0.5 drop
- **6 medium-impact strategy improvements**:
  - **Time-based exit** (`trading/paper.py`) — force-close positions older than `max_position_hours` (72h)
  - **Vol-expansion exit** — close if current ATR > entry ATR × `vol_expansion_exit_mult` (2.0×)
  - **First-entry TA gates** (`run_bot.py`) — added psychology SL + S/R proximity to first entry (was 3, now 5 gates)
  - **S/R proximity ATR-scaled** (`signals/engine.py`) — 0.2× ATR replaces hardcoded 0.3%
  - **F&G contradiction** — BUY into GREED (≥70) or SELL into FEAR (≤30) penalized −0.5
  - **HTF scoring** — aligned ≥1.0, diverging ≤0.5 (was both 0.75)
  - **Funding vs L/S tie-breaking** — net weight to dominant side on conflict
- **Futures entry safety gates** (`run_bot.py`) — confidence floor (NORMAL), fakeout rejection, re-entry quality, aggregate risk cap (8%). Flip path also gated.
- **Funding-based exit** (`trading/paper.py`) — close LONG if funding >0.10%, close SHORT if ←0.05%
- **ADX/DI trend strength** (`signals/indicators.py`, `signals/engine.py`) — condition #18: ADX >25 trending +0.5, DI+/DI- crossover +0.75. Replaces binary EMA200 with proper trend quantification.
- **Regime classifier** (`signals/indicators.py`) — TRENDING (ADX>25, threshold −0.25), RANGING (ADX<20, +0.5), VOLATILE (ATR>90th, +0.25, size×0.75), TRANSITION (normal)
- **OI×Price directional** (`signals/engine.py`) — OI↑+Price↑ = healthy uptrend (+0.75), OI↑+Price↓ = distribution (+0.5), OI↓+Price↑ = short squeeze (+0.25), OI↓+Price↓ = liquidation cascade (+0.5)
- **Session-based threshold** (`signals/engine.py`) — Asia (0-7 UTC) +0.5, US (13-22 UTC) −0.25
- **4 futures strategy improvements**:
  - **F&G symmetry** (`signals/sizing.py`) — SELL at extreme greed (≥80) gets +0.15 (was BUY-only)
  - **Flip profitability gate** (`run_bot.py`) — block flip if total loss > expected reward
  - **Proper liquidation formula** — `entry × (1 - (1 - mm_rate) / leverage)` replaces 0.95 fudge
  - **Futures trailing stop** — 0.7× ATR (was 1.0× shared with spot)
- **News improvements** (`news_scraper.py`):
  - **Freshness filter** — drop headlines older than 24h via RSS pubDate parsing (~40% reduction)
  - **Sentiment normalization** — `score / √word_count` bounds raw keyword count by headline length
- **Spot improvements**:
  - **Volatility-adjusted sizing** (`signals/sizing.py`) — max_position_size scaled by ATR percentile (matching futures)
  - **ATR percentile in spot signal** (`signals/spot.py`) — was futures-only
  - **Futures sentiment into spot** (`signals/spot.py`, `signals/engine.py`) — funding + L/S as lightweight sentiment (0.25 weight each)
- **Max scores updated**: Futures 19.25→21.25, Spot 15.5→17.25

### Fixed

- **Wilder's RSI formula** (`signals/indicators.py`) — replaced Cutler's SMA (`rolling(window).mean()`) with proper Wilder's EMA (`avg = (prev × 13 + current) / 14`). Affects RSI, StochRSI, divergence detection.
- **Wilder's ATR formula** (`signals/indicators.py`) — replaced SMA with `ewm(alpha=1/period)`. Now consistent with ADX smoothing.
- **3 code bugs**: `_CURRENT_ATR` NameError (crash on vol-exit), `_last_atr` missing `global` (mid-cycle vol-exit disabled), `threshold=None` TypeError
- **Undefined `last_entry`**, KeyError risk in gate messages, redundant re-imports

### Removed

- **Post-pyramid 12h cooldown** — redundant with TA-driven `_check_reentry_quality()` which already blocks re-entry when price is worse with no confidence upgrade

---

## 2026-05-09 — Dynamic Leverage + Bug Fixes + Polish

### Added

- **Spot pyramiding** (`run_bot.py`, `config.py`, `signals/sizing.py`, `trading/history.py`, `trading/paper.py`, `notifier/telegram.py`) — when a spot BUY signal fires with STRONG confidence and a BUY position is already open, opens an additional pyramid entry instead of skipping. **8 safety gates**: (1) max entries, (2) ordinal confidence ≥STRONG, (3) min ATR distance from last entry, (4) max % distance from 1st entry, (5a) SL near psychology level, (5b) entry just above round number, (6) entry near S/R, (7) fakeout/rejection wick, (8) aggregate risk cap. Each pyramid entry gets progressively tighter SL (0.8× per level) and its own TP/trailing stop. DB columns `pyramid_entry` + `size_factor`. Terminal shows `[pyramid #N ×50%]` tag; Telegram uses 🧩 icon.
- **`get_open_position_count_by_direction()`** (`trading/history.py`) — returns count of open positions for a given direction and mode.
- **`get_pyramid_size_factor()`** (`signals/sizing.py`) — returns exponential size multiplier for pyramid entry N (1.0 → 0.5 → 0.25 → …).
- **`_get_entry_prices_by_direction()`** (`run_bot.py`) — returns ordered entry prices for open positions, used by distance guards.
- **TA-based pyramid risk gates** (`run_bot.py`) — five new risk checks before pyramiding: (5a) SL near psychology number → stop-hunt risk, (5b) entry just above psychology level → false breakout risk, (6) entry within 1× ATR of resistance (BUY) / support (SELL) → rejection risk, (7) fakeout detection via 24H wick ratio > 60% → reversal signal, (8) aggregate risk cap across all entries (default 5% of account).
- **`_check_psychology_sl_risk()` / `_check_psychology_entry_risk()`** — round-thousand proximity checks.
- **`_check_sr_entry_risk()`** — S/R proximity risk scoring (within 1× ATR = elevated rejection risk).
- **`_detect_fakeout_rejection()`** — 24H wick analysis: if upper wick > 60% of range for BUY, flags fake bullish breakout.
- **`_calc_aggregate_risk()`** — sums risk % weighted by size_factor across all open + new positions.
- **Conviction-based dynamic leverage** (`signals/sizing.py`) — 6-factor model replaces static leverage formula. Leverage now scales with signal confidence: strength ratio vs threshold, HTF alignment, RSI zone confirmation, funding rate, Fear & Greed contrarian, and volatility regime. `_compute_confidence()` returns 0.25–1.5 multiplier. ATR percentile caps max leverage in high-vol regimes (0.33x–1.0x). Effective risk = base_risk × confidence × vol_cap. Tier labels: CONSERVATIVE (≤3x), MODERATE (≤6x), AGGRESSIVE (≤10x).
- **ATR percentile** (`signals/indicators.py`) — `compute_atr_percentile()` ranks current ATR in 100-period history. Used by dynamic leverage.
- **LEVERAGE_CONFIG** (`config.py`) — new config dict for base_max_leverage, atr_lookback, fractional_kelly, confidence bounds.

### Fixed

- **Pyramid confidence check used exact match** (`run_bot.py`) — `!=` comparison meant `min_confidence: "NORMAL"` would skip STRONG signals. Replaced with ordinal ranking (`_CONFIDENCE_LEVEL` + `_confidence_at_least()`): STRONG > NORMAL > WEAK.
- **Post-news strength below threshold still fired** (`signals/engine.py`) — `integrate_news_with_signal()` drains strength (macro -2.0, contradictory news -0.5) but never re-validated against threshold. Now stores `_threshold` in `generate_signals()` and downgrades to HOLD if post-news `strength < threshold`.
- **Futures leverage always 1x** (`signals/sizing.py`) — broken formula `int(1 / (sl_pct * 100))` always returned 0 for realistic stops (>0.5%), clamped to 1x. Replaced with risk-based calculation: `needed_position = risk_amount / sl_distance_pct`.
- **Backtest crash** (`backtest.py`) — `generate_signals()` called without `threshold_override=None`, causing `float >= None` TypeError. Now passes `SIGNAL_THRESHOLD`.
- **Per-mode stats were global** (`trading/history.py`) — `get_outcome_breakdown()`, `get_win_rate()`, `get_profit_factor()` now accept optional `mode` parameter. `print_paper_summary()`, `print_open_status()`, Telegram PERFORMANCE, and combined display all pass per-mode filtering. Previously SPOT and FUTURES showed identical global W/L counts.
- **Negative gap display** — when news downgraded a signal, gap showed as negative (`-2.10 to fire`). Now displays "news downgrade → HOLD" in both terminal and Telegram.

### Changed

- **Telegram notification order** (`run_bot.py`) — main signal alert now sent first, position open/close/warning follow. Previously position notifications fired during Phase 3 before the main signal.
- **Position open gets dedicated Telegram card** (`notifier/telegram.py`) — `_format_open_notification()` sends vertical card with entry, SL%, TP1, TP2, R/R when position opens. Separate from main signal.

### Removed

- **Discord** — `notifier/discord.py` deleted. All Discord references removed from `config.py`, `notifier/common.py`, `notifier/__init__.py`, `notifier.py` shim. Discord webhook logic was unused and added maintenance burden.

---

## 2026-05-08 — Combined Terminal Display + Per-Mode Cleanup

### Added

- **Combined SPOT + FUTURES terminal display** (`signals/terminal.py`) — `display_combined()` replaces two separate `display_analysis()` calls with a single narrow (52-char), fully vertical output. Shared sections (market structure, sentiment, performance) appear once. Mode-specific sections (technicals, HTF, trade setup, reasons) stack vertically per mode. Old `display_analysis()` kept for backward compat with `display=True` kwarg.
- **Mid-cycle check header** (`run_bot.py`) — `run_position_check()` now prints clean separator with BTC price.

### Changed

- **VERDICT section** — terminal and Telegram both use 🔥 (FIRED) / ❄️ (HOLD) icons, buy/sell score breakdown (`B:7.10 · S:2.80`), threshold comparison. Replaced old bar charts and verbose NOTE format.
- **_signal_box()** — boxed verdict now includes buy/sell scores, 🔥/❄️ icons, per-mode max scores.
- **Phase 3 summary** (console) — cleaner header, 🚀 icon for opens, structured block.
- **print_open_status()** — multi-line per position format with SL, TP1, TP2, Trail, Opened.
- **Label consistency** — `FUT 1H` standardized to `FUTURES 1H` across all display sections.

---

## 2026-05-08 — Cron-scheduling fix + heartbeat logs

### Fixed

- **Cron loop skipped cycles after first hour** (`run_bot.py`) — `fired` set was never cleared between hours. After `:01` and `:31` fired, the next hour's `:01` was incorrectly skipped (`1 in fired`). Fixed by clearing `fired` on every wall-clock minute change using a `last_minute` tracker.
- **No heartbeat during wait** — added log messages: "=== Full cycle starting ===" before run_cycle, and "Next run at :XX (~Y min)" after each cycle/check so the log shows the bot is alive between scheduled runs.

---

## 2026-05-07 — SPOT BUY-Only + Clean Vertical Telegram Format

### Changed

- **Consolidated Telegram notifications into single message** (`notifier.py`) — new `_format_consolidated_telegram()` builds one comprehensive message per cycle (was 3-5 separate messages). Sections: Signal Verdicts (both SPOT + FUTURES), Price & Trend, Market Structure, Top Headlines, Performance (all-time paper, per-mode P&L + WR), Position Sizing (SPOT & FUTURES with active trade details or hypothetical SL/TP), NOTE (per-mode verdict summary). Only macro risk banner and position close alerts remain as separate messages.
- **Removed `_format_position_telegram()`** — position/performance summary merged into consolidated message.
- **`_send_combined_telegram()` simplified** — now sends 1 main message + optional macro banner instead of 3-5 separate messages.
- **SPOT pipeline now BUY-only** (`core_analysis.py`) — `generate_signals()` prevents SELL signals when `mode='spot'`. Spot trading cannot short-sell; SELL conditions still show in analysis for informational purposes but are forced to HOLD. A note "SPOT is BUY-only — bearish bias, no SELL opened" appears in signal reasons when bearish conditions dominate.
- **Terminal NOTE section updated** (`core_analysis.py`) — SPOT HOLD with bearish bias now shows "BEARISH" instead of "SELL" as direction, "SPOT is BUY-only" instead of "sell side overrides". WHAT THIS MEANS section clarifies no action is taken on bearish spot signals.
- **Telegram format redesigned — clean vertical layout** (`notifier.py`) — `_format_compact_signal_telegram()` rewritten: every indicator on its own line (`Label    Value`), separate sections for Price & Trend, Technicals, HTF, Market, Sentiment, and Reasons. HTF reads raw indicator dicts for accurate RSI/MACD/Volume per timeframe. Previously all crammed horizontally with `·` separators — now scannable on mobile.
- **Telegram HOLD cards** (`notifier.py`) — spot HOLD shows "BEARISH" as direction (not "SELL"). Futures HOLD unchanged.
- **`run_bot.py`** — comment updated from "max 1 BUY + 1 SELL" to "BUY-only (no short selling on spot)".
- **README** — SPOT BUY-only documented in architecture diagram, position management, and position sizing sections.
- **Local timezone** (`core_analysis.py`) — analysis header now uses system local time (e.g. WIB) instead of hardcoded UTC. `datetime.now().astimezone().strftime(...)`.

### Fixed

- **Telegram not updating** — `send_signal_alert()` was calling `_format_compact_signal_telegram()` (the actual sending function), but the initial rewrite only touched `_format_section_telegram()` which was unused. Second pass rewrote the correct function.

---

## 2026-05-06 — HTF Analysis Strengthened + Cycle Logging + SPOT HOLD Notifications

### Added

- **Enhanced HTF multi-timeframe analysis** (`core_analysis.py`) — each higher timeframe now computes 4 indicators (not just EMA200): RSI with zone classification, MACD direction, volume trend vs 20-period avg, and price distance from EMA200. `_htf_indicator()` helper extracts all indicators from OHLCV data. HTF scoring is now nuanced: full weight when aligned + RSI confirms, reduced when RSI warns, MACD bonus +0.25, volume bonus +0.25, and diverging HTFs with extreme RSI contribute reversal signals (+0.75). Max HTF score: 2.0 (was 1.5).
- **`cycle_log` table** (`signal_history.py`) — new SQLite table recording every analysis cycle (including HOLD) with 35+ fields: scores, all technical indicators, full market structure snapshot, HTF data as JSON, sentiment, top reasons, and open position count. `log_cycle()` called after each `analyze_*_signal()`. Enables post-hoc analysis of signal quality and threshold tuning.
- **SPOT HOLD notifications** (`notifier.py`) — HOLD signals are now sent to Telegram (previously silent). HOLD cards include gap-to-fire info showing how close the signal is to firing and which direction leads.
- **Position limit clarified** (`config.py`, `run_bot.py`) — log messages now say "max 1 BUY + 1 SELL per mode" instead of generic "max positions reached".

### Changed

- **HTF terminal display** (`core_analysis.py`) — MULTI-TIMEFRAME section now shows RSI value/zone, MACD direction, and volume trend per timeframe alongside trend bias.
- **HTF in notifications** (`notifier.py`) — compact signal card includes RSI + MACD per HTF in the technicals section.
- **Max scores updated** — `SIGNAL_MAX_SCORE`: 18.75 → 19.25, `SPOT_MAX_SCORE`: 15.0 → 15.5 (enhanced HTF adds 0.5).

### Config

- **README rewritten** — full architecture flow diagram, 18 conditions table, HTF analysis detail, macro handling, position management, notification structure, cycle_log documentation with SQL queries, testing guide.

---

## 2026-05-06 — Clean Notification Sections + Position Close Alerts

### Changed

- **Signal card redesigned with section headers** (`notifier.py`) — sections now grouped under emoji headers: 📊 Trade, 📈 Technicals, 🏦 Market, 📰 Sentiment, ✅ Reasons. Each section on its own line group for easy scanning.
- **Position close notifications** (`notifier.py`, `paper_trader.py`, `run_bot.py`) — when positions exit (TP1/TP2/trailing stop/SL/macro force-close), a dedicated Telegram message is sent showing: type, entry→exit, P&L%, and outcome label.
  - `check_and_close_positions()` now returns list of close-event dicts
  - `_format_close_notification()` renders them as compact close cards
  - Phase 3 in `run_bot.py` collects close events and sends notification

---

## 2026-05-06 — Compact Telegram Notifications (Split per Mode)

### Changed

- **Redesigned Telegram format** (`notifier.py`) — single long combined message (~3200 chars) replaced by 2-3 compact separate messages:
  - **Signal card** (~600 chars) per mode (SPOT / FUTURES): verdict, trade setup in code block, technicals one-liner, HTF, market structure, sentiment, top 7 reasons
  - **Position + Performance** (~400 chars): open positions with entry/trail/TP1, closed P&L, outcome breakdown (W/L/MC)
  - **Macro warning** sent as standalone banner when active
- **HOLD signals are silent** — no Telegram message sent when signal is HOLD *(changed 2026-05-06 — HOLD messages now sent)*
- **`_send_telegram_message()`** helper extracted for reusable single-message delivery with label logging
- **`_threshold`** added to signal dict in `core_analysis.py` for compact card display

---

## 2026-05-06 — Terminal Display & Output Improvements

### Changed

- **`print_open_status()`** (`paper_trader.py`) — now shows mode label `[SPOT]` / `[FUTURES]`, outcome breakdown in closed-trades line (`1MC`, `2W · 1L`), and win rate percentage.
- **`print_paper_summary()`** (`paper_trader.py`) — now shows mode label and Outcomes line with WIN/LOSS/MACRO_CLOSE/BREAKEVEN counts.
- **`check_and_close_positions()`** (`paper_trader.py`) — prints a visible terminal banner when macro event force-closes positions (not just log-level).
- **Phase 3 summary** (`run_bot.py`) — all position-management actions are tracked and printed as a summary line at the end of the cycle: `✅ SPOT BUY opened (#N) @ $XX` or `⏭ FUT: Duplicate BUY direction — skipping futures`.

---

## 2026-05-06 — Notifikasi Diperkaya & Position Safety

### Added

- **Open position status in notifications** (`notifier.py`) — Telegram/Discord messages now include a section showing all open positions with entry, trailing stop, and TP1 progress. Also added `_format_position_status()` / `_format_position_status_discord()` helpers.
- **Macro risk warning banner** (`notifier.py`) — when a signal is penalized for an upcoming HIGH impact event, a prominent "MACRO RISK" banner appears at the top of the notification.
- **Outcome breakdown in performance footer** (`notifier.py`) — format `0W · 0L · 1MC` showing WIN / LOSS / MACRO_CLOSE / BREAKEVEN counts plus win rate. `get_outcome_breakdown()` added to `signal_history.py`.
- **Macro-driven position force-close** (`paper_trader.py`) — `check_and_close_positions()` now gates on `check_upcoming_macro_events()`. If a HIGH impact USD event is <2h away, ALL open positions are force-closed at market price with outcome `MACRO_CLOSE`, regardless of mode. Macro risk trumps technical setups.
- **Slippage warnings** (`paper_trader.py`) — `_check_slippage()` logs a warning when fill price is >1% past the trailing stop trigger, making 60-min cycle lag visible in logs.
- **Duplicate same-direction position prevention** (`run_bot.py`, `signal_history.py`) — `has_open_position_same_direction()` checks whether an open position already exists with the same direction before opening a new one. This prevents stacking nearly identical entries when the same signal fires on consecutive cycles.

### Fixed

- **Win rate always None** (`signal_history.py`) — `get_win_rate()` was querying the `signals` table (never populated with outcomes) instead of `paper_positions`. Now queries `paper_positions WHERE outcome IN ('WIN','LOSS')`.

---

## 2026-05-06 — Signal Quality & Performance Metrics Fixes

### Changed

- **RSI Divergence — pivot-based detection** (`core_analysis.py`) — replaced 5-candle lookback with swing pivot detection (50-candle window, 3-candle pivot neighbourhood). The two most recent swing lows/highs are compared; requires >0.2% price difference to filter noise. This is the highest-weight condition (2.0) and was previously prone to false signals from minor price wiggles.
- **Volume climax / Effort-vs-Result** (`core_analysis.py`) — new condition #4b: when volume >2× average AND candle range <50% of ATR, the candle close position determines direction. Close in lower third = accumulation (+0.75 buy), upper third = distribution (+0.75 sell). Classic Wyckoff concept now captured.
- **Macro force HOLD → strength penalty** (`core_analysis.py`) — HIGH impact event within 2h now applies -2.0 strength reduction instead of completely zeroing the signal. Very strong technical setups can still fire with a warning; weak signals that drop to ≤0 are still forced to HOLD.

### Fixed

- **Profit factor now uses actual P&L** (`signal_history.py`) — `get_profit_factor()` was querying theoretical TP/SL distances from the `signals` table instead of realised P&L from `paper_positions`. The displayed profit factor was misleading — a signal with wide TP and tight SL would show high PF even if never reached. Now uses `SUM(pnl_pct)` from actual closed paper positions.
- **Per-mode P&L tracking** (`core_analysis.py`) — `display_analysis()` was splitting total P&L 60/40 (spot/futures) arbitrarily. Now queries `get_closed_pnl(mode='spot')` and `get_closed_pnl(mode='futures')` separately, showing actual per-mode balance changes.
- **Gap to fire shows correct base threshold** (`core_analysis.py`) — NOTE section always referenced `SIGNAL_THRESHOLD` (5.2) even for spot mode (base 4.3). Now uses `SPOT_THRESHOLD` for spot and `SIGNAL_THRESHOLD` for futures.

### Config

- **Max scores updated** — `SIGNAL_MAX_SCORE`: 18.0 → 18.75, `SPOT_MAX_SCORE`: 14.25 → 15.0 (new volume climax condition adds 0.75).

---

## 2026-05-06 — Full-Detail Combined Telegram & Discord Notifications

### Changed

- **`_format_section_telegram()` / `_format_section_discord()`** — Redesigned from compact one-liner to full-detail sections matching terminal output. Both HOLD and non-HOLD signals now show: Price & Trend (price, EMA200, 24h range, S/R), HTF alignment, Technicals (RSI, StochRSI, MACD, VWAP, ATR, OBV, divergence), Market Structure (mode-appropriate fields), Sentiment (F&G, news, top 3 headlines), and Signal Reasons (up to 10). Trade Setup (Entry/SL/TP/RR) only shown for BUY/SELL.
- **Combined message char count** — ~3200 chars for two full sections (SPOT + FUTURES) plus open positions and performance footer, still well under the 4096-char Telegram limit.

---

## 2026-05-06 — Separate Spot & Futures Signal Pipelines

### Added

- **`analyze_spot_signal()`** (`core_analysis.py`) — 4H OHLCV pipeline. Fetches 1D + 1W HTF trend (`get_spot_htf_trend()`), skips futures-only conditions (Funding Rate, L/S Ratio, Open Interest, Futures Basis), uses `VWAP_24` over 6 × 4H candles (= 24H). Adaptive threshold starts at 4.3 (`SPOT_THRESHOLD`), max score 14.25 (`SPOT_MAX_SCORE`).
- **`analyze_futures_signal()`** — renamed from `analyze_btc_signal()` (kept as backward-compat shim). 1H pipeline unchanged: 19 conditions, threshold 5.2, max score 18.0.
- **`get_spot_htf_trend()`** — fetches 1D + 1W EMA200 bias (spot trades on 4H so HTF = daily + weekly).
- **Adaptive threshold per mode** — `get_spot_adaptive_threshold()` / `update_spot_threshold_state()` backed by `spot_threshold_state.json`. Futures uses existing `threshold_state.json`. Both share `_get_adaptive_threshold()` / `_update_threshold_state()` helpers to eliminate duplication.
- **`mode` column in `paper_positions`** — auto-migrated. `open_paper_position(signal, mode='futures')` stores `'spot'` or `'futures'`.
- **Mode-filtered DB queries** — `get_open_positions(mode=None)`, `get_closed_pnl(mode=None)` accept optional mode so spot/futures performance is tracked separately.
- **Combined notifications** — `send_signal_alert(spot_signal, futures_signal)` sends one Telegram/Discord message with both sections. HOLD section shows score only; non-HOLD shows full trade setup. Paper performance footer broken out per mode.
- **Config additions** — `SPOT_THRESHOLD=4.3`, `SPOT_MAX_SCORE=14.25`, `SPOT_THRESHOLD_MIN/MAX`, `SPOT_THRESHOLD_STATE_FILE`, `FUTURES_CONFIG["max_positions"]=2`, `RISK_CONFIG["max_positions"]` reduced 3→2.

### Changed

- **`generate_signals()`** — new params `mode='futures'` and `threshold_override=None`; futures-only conditions wrapped with `if mode == 'futures':`; HTF condition now key-agnostic (works with `{4h,1d}` or `{1d,1w}`).
- **`fetch_ohlcv_df()`** — added `vwap_period=24` param; spot passes `vwap_period=6` for equivalent 24H VWAP on 4H candles.
- **`display_analysis()`** — accepts `timeframe` and `mode`; header shows mode label; MARKET STRUCTURE hides funding/L/S/OI/basis for spot mode; HTF rows rendered dynamically from dict keys.
- **`_signal_box()`** — selects `SPOT_MAX_SCORE` or `SIGNAL_MAX_SCORE` based on `signal['mode']`.
- **`run_bot.py`** — Phase 2 runs spot then futures. Phase 3 manages positions per mode against separate `max_positions` limits. Phase 4 calls combined `send_signal_alert(spot_signal, futures_signal)`.
- **`paper_trader.py`** — `check_and_close_positions`, `print_open_status`, `print_paper_summary` accept `mode=None` and filter accordingly.

---

## 2026-05-06 — Full-Detail Telegram & Discord Notifications

### Changed

- **Telegram & Discord now send complete analysis** — message matches terminal output with all sections: Trade Setup, Price & Trend, Multi-Timeframe, Technicals, Market Structure, Sentiment + headlines, Signal Reasons, and Paper Performance. Previously only basic entry/SL/TP was sent.
- **`analyze_btc_signal()`** now attaches `_htf`, `_market`, `_news_data`, and `_last` (last candle technicals) to the signal dict before returning. These underscore-prefixed keys are ignored by `log_signal()` but consumed by `notifier.py`.
- **Telegram uses HTML parse mode** (tidak lagi Markdown) agar karakter seperti `&`, `<`, `>`, `-`, `.` di judul berita tidak membreak formatting. HTML di-escape otomatis via `_esc()`.
- **Discord uses code block** untuk trade setup agar angka ter-align dengan font monospace.
- **Message size: ~1200 chars** (well within the 4096-char limit).

---

## 2026-05-06 — Critical Deadlock Fix

### Fixed

- **SQLite deadlock causing bot to freeze** (`signal_history.py`) — `_DB_LOCK` was a non-reentrant `threading.Lock()`. On the first DB access in a new process, `_conn()` acquired the lock then called `_init_tables()`, which called `_conn()` again trying to re-acquire the same lock → deadlock. The bot would hang silently after printing "Computing combined sentiment..." (the PERFORMANCE section in `display_analysis` is the first `_conn()` call when `signal_history.csv` doesn't exist). Fixed by changing to `threading.RLock()` (reentrant lock), which allows the same thread to re-enter without deadlocking while still blocking other threads.

---

## 2026-05-06 — Risk & Signal Quality Fixes

### Fixed

- **Paper P&L blended return** (`paper_trader.py`) — combined P&L was averaging two percentages (`(a+b)/2`) instead of weighting each half equally (`a*0.5 + b*0.5`). These are mathematically equivalent when both exits are exactly 50%, but the old formula implied equal sizing which wasn't the intent. Now uses explicit 50/50 blend for clarity and correctness.
- **StochRSI weight inverted** (`core_analysis.py`) — crossover signals were scored at 0.25 when RSI *confirmed* the same zone, suppressing the strongest signals. Fixed: RSI confirmation now adds a bonus (1.25 vs 1.0 for crossover; 0.6 vs 0.5 for zone-only). Strongest signals now score higher.
- **Cache staleness ignored** (`core_analysis.py`) — stablecoin supply, BTC dominance, and open interest caches were compared against any stored value regardless of age. Added `_cache_fresh()` helper (6-hour TTL): stale previous values are now skipped so trend comparison only uses recent data.
- **Max positions not enforced** (`run_bot.py`) — `RISK_CONFIG["max_positions"]` (3) was set in config but never checked before opening a paper position. Now checked against `get_open_positions()` count before every `open_paper_position()` call.

---

## 2026-05-06 — Signal Confidence Label

### Added

- **Signal confidence label** — `get_signal_confidence(strength, threshold)` returns `STRONG` (≥1.5× threshold), `NORMAL` (≥1.2× threshold), or `WEAK` (≥threshold). Stored as `signal['confidence']` in every non-HOLD signal dict.
- **Terminal display** — `_signal_box()` now shows confidence next to strength: green for STRONG, yellow for NORMAL, dim for WEAK.
- **Notifications** — Telegram and Discord alerts include a `Confidence` line showing STRONG/NORMAL/WEAK.

---

## 2026-05-05 — Sumber Berita & Backtest Slippage

### Added

- **BeInCrypto, CoinDesk, Bitcoinist RSS** — tiga sumber berita gratis ditambahkan ke `news_scraper.py` (`fetch_beincrypto`, `fetch_coindesk`, `fetch_bitcoinist`). Setiap sumber diparsing via XML RSS tanpa API key. Total sumber berita naik dari 3 → 6.
- **Slippage model di backtest** — `backtest.py` sekarang mensimulasikan market impact 0.1% per side (`SLIPPAGE_PCT = 0.001`): BUY entry dibayar lebih mahal, TP dan SL diisi lebih buruk. Membuat hasil backtest lebih mendekati live trading.

### Removed

- **Reddit scraper** (`fetch_reddit_sentiment`) — dihapus karena endpoint JSON unofficial (`reddit.com/*.json`) sering return 429 dan tidak reliable. Digantikan oleh 3 sumber RSS di atas.

---

## 2026-05-05 — Notifikasi Telegram & Discord Diperbarui

### Changed

- **Format pesan Telegram & Discord** — notifikasi BUY/SELL sekarang mencantumkan `Trail SL`, `TP1 (50%)`, dan `TP2 (50%)` sesuai mekanisme partial exit yang baru. TP2 hanya muncul jika tersedia di signal dict. Label `Stop Loss` dan `Take Profit` lama diganti dengan terminologi yang mencerminkan trailing stop dan split exit.

---

## 2026-05-05 — Trailing Stop + Partial Take Profit

### Added

- **Trailing stop loss** — `paper_trader.py` now advances the stop loss every cycle as price moves in our favour. For BUY: `trail = price − ATR × trailing_atr_factor`; for SELL: `trail = price + ATR × trailing_atr_factor`. Trail only moves forward (never against the position). Configured via `RISK_CONFIG["trailing_atr_factor"]` (default `1.0`).
- **Partial take profit (TP1 / TP2)** — positions now exit in two halves:
  - **TP1** (first 50%) = original ATR-based TP. When hit, trailing stop moves to breakeven (entry price), locking in no-loss on the remainder.
  - **TP2** (remaining 50%) = 2× the TP1 distance from entry. Closes when TP2 is hit or trailing stop is triggered.
  - Combined P&L = average of both exits.
- **`signal['atr']`** and **`signal['tp2']`** added to signal dict in `generate_signals()`.
- **`update_trailing_stop(pos_id, new_sl)`** and **`partial_close_position(pos_id, pnl_pct, new_sl)`** added to `signal_history.py`.
- **`paper_positions` schema extended** with: `atr`, `trailing_stop`, `tp1`, `tp2`, `partial_closed`, `partial_pnl`. Existing DBs auto-migrated via `_migrate_paper_positions()`.
- Display (`print_open_status`) now shows `Trail` and `TP2` instead of static `SL` and `TP`, plus `[½ taken]` tag after partial exit.

---

## 2026-05-05 — Bug Fixes Round 2

### Fixed

- **CSV fallback dead code** — `log_signal()` had `return cur.lastrowid` placed before the CSV write block, making the backup CSV never update after the SQLite migration. `return` moved to after the CSV write.
- **RSI divergence index mismatch** — `detect_rsi_divergence()` used `.idxmin()` / `.idxmax()` + `.loc[]` to look up RSI at price extremes. On a datetime-indexed DataFrame, label-based lookup can silently return wrong values on duplicate timestamps. Replaced with `tail['close'].values.argmin()` + `.iloc[]` (position-based), which is always correct regardless of index type.
- **Macro event timezone off by 4–5 hours** — ForexFactory exports timestamps in US Eastern Time (ET), but `check_upcoming_macro_events()` was treating them as UTC after the previous fix (`.replace(tzinfo=UTC)`). Events would be shifted 4–5 hours, causing the 2-hour hedge window to fire at wrong times or miss events. Now parsed as ET then converted: `.replace(tzinfo=ZoneInfo("America/New_York")).astimezone(UTC)`.
- **Funding rate missing moderate-positive zone** — Funding rates between +0.01% and +0.05% fell through all conditions and scored as NEUTRAL. Added `VERY NEGATIVE` label for rates below -0.05% and confirmed the symmetric coverage now matches positive and negative zones.
- **SQLite connection not thread-safe** — `_conn()` used a bare global `DB` variable without locking. Added `threading.Lock()` (`_DB_LOCK`) and `check_same_thread=False` to prevent "database is locked" errors when scraper and analyzer run concurrently.

---

## 2026-05-05 — Bug Fixes & Signal Integrity

### Fixed

- **Adaptive threshold non-functional** — `generate_signals()` was comparing against the hardcoded `SIGNAL_THRESHOLD` constant instead of calling `get_adaptive_threshold()`. The adaptive mechanism now actually controls signal firing.
- **Duplicate `log_signal()` definition** — `core_analysis.py` had its own CSV-only `log_signal()` that shadowed the SQLite+CSV version in `signal_history.py`. The local definition was removed; `core_analysis` now imports from `signal_history`, ensuring every signal is written to both SQLite and CSV exactly once.
- **Macro event datetime crash** — `check_upcoming_macro_events()` compared a naive `datetime.strptime()` result against `datetime.now(UTC)` (aware), raising `TypeError`. Fixed by appending `.replace(tzinfo=UTC)` to the parsed timestamp.
- **Paper positions not linked to signals** — `paper_positions.signal_id` was never populated (FK defined but unused). `log_signal()` now returns the SQLite `lastrowid`; `analyze_btc_signal()` stores it as `signal['db_id']`; `open_paper_position()` inserts it into the `signal_id` column. Paper trades can now be correlated to their triggering signal.
- **Win rate diluted by BREAKEVEN** — `get_win_rate()` included BREAKEVEN trades in the denominator, making a 10W/10L/20BE record appear as 25% instead of 50%. Denominator is now `WIN + LOSS` only.
- **Profit factor silent on perfect records** — `get_profit_factor()` returned `None` when there were zero losses, making a flawless record indistinguishable from no data. Now returns `float('inf')`; display shows `∞`.
- **OBV denominator unstable near zero** — OBV slope was normalised against `abs(OBV[-5])`, which becomes erratic when OBV crosses zero. Replaced with `volume[-5:].sum()` — a stable, always-positive reference proportional to recent trading activity.
- **Sentiment double-counting** — `analyze_sentiment()` could award two points for the same signal when a short word token (e.g. `bull`) appeared standalone in text that also contained a longer substring match (`bullish`). Word tokens that are prefixes of an already-matched substring are now excluded from the word-match count.

---

## 2026-05-03 — Major Overhaul

### Added

#### New Modules
- **`signal_history.py`** — SQLite-backed signal and paper position storage. Auto-migrates from legacy CSV on first import. Query helpers: `get_recent_signals()`, `get_win_rate()`, `get_profit_factor()`, `get_closed_pnl()`.
- **`paper_trader.py`** — Auto-close open paper positions when TP or SL is hit. Prints open position status and cumulative P&L summary.
- **`backtest.py`** — 90-day replay of 1H BTC/USDT data through `generate_signals()`. Tracks signal outcomes (WIN/LOSS/OPEN), computes win rate, profit factor, max drawdown. Technical conditions only (market structure data unavailable historically).

#### New Signal Conditions
- **#12 BTC Dominance** — CoinGecko `/global` (free). Rising BTC.D = capital rotating into BTC. Weight: 0.75.
- **#13 Open Interest** — Binance Futures `/openInterest` (free). Rising OI = trend confirmation. Weight: 0.50.
- **#14 Futures Basis** — Mark vs index price spread from `premiumIndex`. Premium = long demand, discount = weak demand. Weight: 0.50. (Replaced broken liquidation heatmap — Binance `/allForceOrders` permanently deprecated.)

#### New Data Sources
- **CoinGecko Trending** — `/search/trending` appended to news CSV. BTC in top trending = retail FOMO signal.
- **Reddit Sentiment** — Scrapes `r/Bitcoin` and `r/CryptoCurrency` hot posts, scores with same keyword engine. Free, no key.

#### Features
- **Discord webhook alerts** — `notifier.py` sends to both Telegram and Discord (if `DISCORD_WEBHOOK_URL` is set).
- **Adaptive threshold** — `SIGNAL_THRESHOLD` auto-raises (+0.50) after >8 signals in 72h, lowers (−0.25) after 0 signals. Bounds: 4.0–8.0. Override with env var (any non-zero value disables adaptation).
- **OBV neutral zone** — Only scores OBV when `|slope| / OBV[-5] ≥ 0.001`. Flat OBV no longer contributes noise.
- **TP capped at S/R** — Take-profit clamped to nearest resistance/support when within 85% of ATR-based TP. Minimum 1.0 R:R maintained.
- **StochRSI weight reduction** — When RSI already in extreme zone (<30 or >70), StochRSI crossover weight drops from 1.0 → 0.25, zone weight from 0.5 → 0.15. Eliminates double-counting of correlated oscillators.

### Changed

#### Code Cleanup (all files)
- **Removed duplicate `_make_session()`** — both `news_scraper.py` and `core_analysis.py` now use shared `HTTP_SESSION` from `config.py`.
- **Fixed `datetime.utcnow()` deprecation** — all occurrences replaced with `datetime.now(UTC)`.
- **Fixed redundant `import os`** — `core_analysis.py:960` (line-level duplicate of top-level import).
- **Renumbered conditions** — `generate_signals()` comments now consistent #1–#17 (was #1–#14 with a misnumbered #12 after #14).
- **Added `load_cache()` / `save_cache()`** helpers to `config.py` for atomic JSON cache writes.
- **Added docstrings** to all public functions.
- **Standardized imports** — alphabetized, grouped stdlib → third-party → local.

#### Sentiment Engine
- **Word-boundary matching** — short/ambiguous tokens (`bull`, `ban`, `rise`, `sell`, `buy`) now matched as whole words, avoiding false positives like `bulldozer`, `urban`, `surprise`.
- **Removed `risk` from negatives** — too contextual ("risk-on" is bullish for BTC).
- Extended positive/negative keyword lists with `soar`, `breakout`, `adoption`, `accumulat`, `exploit`, `lawsuit`, `crackdown`, `downturn`, `liquidat`.

#### Configuration
- `SIGNAL_MAX_SCORE`: 15.0 → 18.0
- `SIGNAL_THRESHOLD`: 4.5 → 5.2 (adaptive)
- `ThreadPoolExecutor max_workers`: 5 → 9
- New env var: `DISCORD_WEBHOOK_URL`
- New cache files: `btc_dom_cache.json`, `oi_cache.json`, `threshold_state.json`
- New SQLite DB: `signal_history.db` (auto-created)

#### Pipeline
- **`run_bot.py`** now has a 4-phase cycle: scrape → analyze → paper trade → notify.
- **`analyze_btc_signal()`** calls `update_threshold_state()` after signal generation.
- **`display_analysis()`** shows BTC Dominance, Open Interest, and Futures Basis sections.

### Removed
- **Liquidation heatmap** (`fetch_liquidation_clusters()`) — Binance `/fapi/v1/allForceOrders` permanently deprecated (400 Bad Request). Replaced with futures basis signal that uses existing `premiumIndex` data.

### Fixed
- **`data/` directory not found** — `os.makedirs(DATA_DIR, exist_ok=True)` added to `config.py` on import, so scraping/analysis work even if `data/` was deleted.
