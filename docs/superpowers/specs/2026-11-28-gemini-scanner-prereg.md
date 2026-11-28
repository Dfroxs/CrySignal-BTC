# Pre-registration: H-SC3 (Gemini picks coins) and H-SC4 (Claude + Gemini consensus)

Written 2026-11-28, before any Gemini call was made. Owner's decision: "ganti hybrid dengan
gemini", after this session's cost review.

## What stops: H-SC2

The hybrid arm (Claude + the engine's score, `data/scanner_hybrid.db`) stops at this deploy.
H-SC2 is **never scored**. Its window had restarted at 2026-11-29 00:00 UTC (model change), so
it holds at most a few hours of data, and none of it had been computed.

The reason is a prior, not its 8-day figures. H-EA (2026-11-21) closed the engine's rules on
these 8 altcoins as no better than a mirror twin. H-SC2 asked whether Claude improves when it
is handed that input. The database stays, read-only history, and stays in the backups.

## The new arm

- **Model:** `gemini-3.8-flash`, the newest Flash model Google marks Stable (models page,
  2026-11-28), with `thinking_level` `low`, the lowest that model allows. Overridable by
  `GEMINI_SCANNER_MODEL`; a model change splits the test exactly as in H-SC.
- **Input and prompt:** identical to the pure Claude arm. Same bar, same snapshot, same
  9 coins, prompt v2 table, the same system prompt (`SYSTEM`), and no engine fields.
- **Output:** the same JSON contract, parsed by the same `parse_picks`. A reply that does not
  parse is an error row, never re-asked.
- **Books:** its own futures and spot demo books at $1,000, under the same rules as every arm.
- **Database:** `data/scanner_gemini.db`, the same schema.

## Phase 0: trial (health only, never scored)

The arm first runs into `data/scanner_gemini_trial.db`. A cycle goes there whenever
`agents.scanner.GEMINI_FROM` is None or later than the cycle's bar. Trial picks and trial book
positions are never scored and never counted in a balance.

After at least 24 trial cycles, these health gates are read, and only these:

| gate | pass |
|---|---|
| error share (incl. unparsed replies) | ≤ 5% |
| latency | median ≤ 30 s and max ≤ 120 s |
| cost per call | ≤ $0.010 at the 2027 price ($1.50 / $7.50 per MTok) |

The trial does not look at returns.

- **Pass:** `GEMINI_FROM` is set to the next 00:00 UTC after the check, in a commit and an
  addendum written before that midnight.
- **Fail:** the arm is switched off (cron flag), documented, and H-SC3/H-SC4 do not start.
  A retry with another model is a new addendum written before its trial.

## H-SC3: does Gemini pick better coins than random?

Same unit, statistic and criteria as H-SC:
- `excess = d × (r − m)` at 24h;
- the UTC-day mean;
- moving-block bootstrap CI90 (block 7, 5,000 draws, seed 2026);
- error share above 20% → INCONCLUSIVE.

The only change is the cycles, which are Gemini's from `GEMINI_FROM`.
- **Scored** at ≥ 90 days and ≥ 300 picks after `GEMINI_FROM`.
- **PASS:** mean > 0 and CI90 lower bound > 0.
- **FAIL:** mean ≤ 0.
- **INCONCLUSIVE:** anything else.

## H-SC4: is a pick both models agree on better than either alone?

- **Consensus pick:** the same bar, the same coin, and the same side (LONG/LONG or
  SHORT/SHORT) in the Claude pure arm and the Gemini arm, both error-free. Its value is the
  same `excess`.
- **Window:** bars from `GEMINI_FROM`, scored on H-SC3's date.
- **Minimum:** ≥ 60 UTC days carrying a consensus pick, and ≥ 100 consensus picks. Below
  that, INCONCLUSIVE.
- **PASS needs both:**
  1. consensus day-mean excess > 0, with CI90 lower bound > 0;
  2. on the days that hold a consensus pick, the consensus day mean beats Claude-alone's
     day mean on average (paired difference > 0).
- **FAIL:** consensus mean ≤ 0, or the paired difference ≤ 0.
- **Reported, never criteria:** the agreement rate, Gemini-only and Claude-only picks,
  LONG/SHORT split, and 4h/72h.

## 1-month checkpoint (descriptive)

About 30 days after `GEMINI_FROM`, a report covers the following:
- health and cost per arm;
- agreement rate;
- books per arm.

Per-arm return figures are shown, but they **decide nothing**: 30 days cannot separate the
arms from noise. That was shown 2026-11-28, when one squeeze set every arm's 8-day futures
result.

Two outcomes can still act:
- error share above 20% over the last 7 days stops the arm;
- cost above $0.010 per call means a re-decision by the owner.

## What each verdict licenses

- **H-SC3 PASS:** Gemini stays as a scanner arm on fresh days. Nothing else.
- **H-SC4 PASS:** pre-registering a paper book driven by consensus picks, scored against the
  same baseline on fresh days. Not money, and not a gate on the BTC bot.
- **FAIL or INCONCLUSIVE:** nothing changes. A new model or prompt is a new test.
- No profit claim either way.

## Instrument

- `agents/llm.py` gains a `gemini` provider through Google's official `google-genai` SDK.
- `agents/scanner.py` gains the Gemini arm and the `GEMINI_FROM` routing.
- `scripts/scanner_eval.py --only hsc3|hsc4` scores the tests.
- The scoring-day, ops-report, alarm, dashboard and backup scripts swap hybrid for Gemini,
  and the hybrid database stays in the backups.
- Tests are in `test_pipelines.py`.

All of this is committed before the first live Gemini call.

## Addendum 2026-11-28b: prompt v3

The Gemini arm asks the same v3 prompt as the Claude arm (see the H-SC prereg's addendum
2026-11-28b): the same system prompt, the same table, and its own open positions. The trial
and its health gates are unchanged. The longer prompt is measured there.

## Addendum 2026-11-28c: superseded by H-MA

H-SC3 and H-SC4 are replaced by H-MA (`2026-11-28-multiarm-scanner-prereg.md`). There are
now two Gemini 3.8 Flash arms, thinking low and high, and the consensus test pairs the two
high arms. `GEMINI_FROM` is replaced by `ARMS_FROM`, one trial and one window for every arm.
No Gemini call had been made.
