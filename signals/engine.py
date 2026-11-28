"""Signal engine — generate_signals() scoring all 18 conditions, and
integrate_news_with_signal() for macro/sentiment overlay.
"""

import logging

import pandas as pd

from config import DISABLED_CONDITIONS, RISK_CONFIG, VETOES_DISABLED

# Below this a threshold stops being a bar and becomes an off switch — the
# per-mode minimums live in config.py and are enforced on the adaptive base.
_ABS_MIN_THRESHOLD = 0.5
from signals.indicators import (calculate_adx, classify_regime, detect_candlestick_pattern,
                                detect_rsi_divergence, detect_sr_zones,
                                detect_support_resistance)
from signals.market_data import get_signal_confidence
from signals.sentiment import check_upcoming_macro_events

logger = logging.getLogger(__name__)


_VETO_GATES = ('counter_trend', 'no_chase', 'anti_fomo', 'entry_wick', 'short_term')


def generate_signals(df, htf=None, market_structure=None, sr=None, mode='futures',
                     threshold_override=None, disabled=None, gates_disabled=None):
    """`gates_disabled` ablates named VETO gates — research only.

    The five gates in `_VETO_GATES` reject an entry the scoring already accepted,
    and three of them (no_chase, anti_fomo, entry_wick) are what make this a
    pullback-only system. Their widths were tuned on one 90-day BTC file and have
    never been tested out of sample, so an experiment needs to run with and
    without them over the same candles. None (the default) applies
    `config.VETOES_DISABLED[mode]`, as `disabled=None` applies DISABLED_CONDITIONS;
    `()` disables nothing. An unknown name raises rather than silently ablating nothing.
    """
    if gates_disabled is None:
        gates_disabled = VETOES_DISABLED.get(mode, frozenset())
    if gates_disabled:
        unknown = set(gates_disabled) - set(_VETO_GATES)
        if unknown:
            raise ValueError(f"unknown gate(s): {sorted(unknown)}; known: {_VETO_GATES}")
    _gates_off = frozenset(gates_disabled or ())

    current = df.iloc[-1]
    previous = df.iloc[-2]

    atr_stop = current['ATR_14'] * RISK_CONFIG['atr_multiplier']
    threshold = threshold_override if threshold_override is not None else 0

    signal = {
        'type': 'HOLD',
        'strength': 0,
        'reasons': [],
        'entry_price': current['close'],
        'stop_loss': None,
        'take_profit': None,
        'atr': current['ATR_14'],
        'support_resistance': sr or {},
    }

    buy_conditions = 0.0
    sell_conditions = 0.0

    # Per-condition attribution. _mark() only READS the accumulators and records
    # the delta since the previous mark, so it cannot change a single score —
    # verified by asserting buy_score/sell_score are unchanged across a full
    # backtest. scripts/condition_ic.py correlates these against forward returns
    # to answer which of the 22 conditions actually carry predictive power.
    _contrib = {}
    _disabled = {}          # what each disabled condition WOULD have added; never scored
    _seen = [0.0, 0.0]
    _seen_reasons = [len(signal['reasons'])]
    # None = the configured active set; pass an empty collection to score
    # everything, which is what backtest.py --all-conditions does.
    _off = set(DISABLED_CONDITIONS if disabled is None else disabled)

    def _mark(name):
        """Close out one condition's contribution.

        With *name* in `disabled`, the accumulators are rolled back to their
        pre-condition values — exact ablation with no edits to any condition
        body, so an ablation run cannot drift from the real scoring path. Note
        that flags a condition sets for later blocks (``_rsi_os`` and friends)
        are NOT unset; ablate a flag-setting condition only when that is
        understood.
        """
        nonlocal buy_conditions, sell_conditions
        if name in _off:
            # Recorded before the rollback, so a pruned condition keeps a live record
            # (cycle_log.disabled_contributions) without touching a score (H-SR, 2026-11-20).
            _disabled[name] = (round(buy_conditions - _seen[0], 4),
                               round(sell_conditions - _seen[1], 4))
            buy_conditions, sell_conditions = _seen[0], _seen[1]
            # Its reason lines go too: a condition that scored nothing must not tell
            # Telegram or the shadow agents that it fired.
            del signal['reasons'][_seen_reasons[0]:]
            _contrib[name] = (0.0, 0.0)
            return
        _contrib[name] = (round(buy_conditions - _seen[0], 4),
                          round(sell_conditions - _seen[1], 4))
        _seen[0], _seen[1] = buy_conditions, sell_conditions
        _seen_reasons[0] = len(signal['reasons'])

    # Pre-compute ADX once — used in condition 3 (MACD gate) and condition 18
    try:
        _adx_df_pre = calculate_adx(df)
        _adx_pre = float(_adx_df_pre['ADX'].iloc[-1])
    except Exception as exc:
        # 0.0 is not a neutral default — it halves the MACD crossover weight
        # (1.5 → 0.75) for the rest of this cycle.
        logger.warning("ADX pre-compute failed (%s) — MACD scored at reduced weight", exc)
        _adx_pre = 0.0

    # 1 — EMA 200 trend + slope (rising EMA = strengthening trend)
    ema200_now  = current['EMA_200']
    ema200_prev = df['EMA_200'].iloc[-6]  # 5-candle slope avoids single-candle noise
    ema_rising  = ema200_now > ema200_prev
    if current['close'] > ema200_now:
        buy_conditions += 1.0 if ema_rising else 0.5
        label = "rising ✓" if ema_rising else "flat/falling ⚠️"
        signal['reasons'].append(f"✓ Price above EMA 200 ({label})")
    else:
        sell_conditions += 1.0 if not ema_rising else 0.5
        label = "falling ✓" if not ema_rising else "flat/rising ⚠️"
        signal['reasons'].append(f"✗ Price below EMA 200 ({label})")

    _mark('ema200')

    # 2 — RSI
    rsi = current['RSI_14']
    _rsi_os = False  # track for diminishing-returns check later
    _rsi_ob = False
    if 30 < rsi < 50:
        buy_conditions += 1
        signal['reasons'].append("✓ RSI in buy zone (30–50)")
    elif rsi <= 30:
        buy_conditions += 1.5
        _rsi_os = True
        signal['reasons'].append("✓ RSI OVERSOLD (<30) — strong buy signal")
    elif rsi > 70:
        sell_conditions += 1.5
        _rsi_ob = True
        signal['reasons'].append("✗ RSI OVERBOUGHT (>70) — strong sell signal")
    elif 50 < rsi < 70:
        sell_conditions += 1.0
        signal['reasons'].append("✗ RSI in sell zone (50–70)")

    _mark('rsi')

    # 3 — MACD crossover / position (ADX-gated: full weight only in trending markets)
    _macd_cross_w = 1.5 if _adx_pre >= 20 else 0.75
    _macd_low_adx = "" if _adx_pre >= 20 else f" (ADX {_adx_pre:.0f} — reduced)"
    if current['MACD'] > current['MACD_Signal'] and previous['MACD'] <= previous['MACD_Signal']:
        buy_conditions += _macd_cross_w
        signal['reasons'].append(f"✓ MACD bullish crossover{_macd_low_adx}")
    elif current['MACD'] > current['MACD_Signal']:
        buy_conditions += 0.5
        signal['reasons'].append("✓ MACD above signal line")
    elif current['MACD'] < current['MACD_Signal'] and previous['MACD'] >= previous['MACD_Signal']:
        sell_conditions += _macd_cross_w
        signal['reasons'].append(f"✗ MACD bearish crossover{_macd_low_adx}")
    elif current['MACD'] < current['MACD_Signal']:
        sell_conditions += 0.5
        signal['reasons'].append("✗ MACD below signal line")

    _mark('macd')

    # 4 — Volume confirmation
    vol_avg = df['volume'].rolling(20).mean().iloc[-1]
    vol_ratio = current['volume'] / vol_avg if vol_avg > 0 else 1
    if vol_ratio >= 1.3:
        if current['close'] > previous['close']:
            buy_conditions += 1
            signal['reasons'].append(f"✓ Volume confirms UP move ({vol_ratio:.1f}x avg)")
        else:
            sell_conditions += 1
            signal['reasons'].append(f"✗ Volume confirms DOWN move ({vol_ratio:.1f}x avg)")
    elif vol_ratio < 0.7:
        signal['reasons'].append(f"⚠️  Low volume ({vol_ratio:.1f}x avg) — weak conviction")

    _mark('volume')

    # 4b — Volume climax / Effort vs Result (Wyckoff)
    candle_range = current['high'] - current['low']
    range_vs_atr = candle_range / current['ATR_14'] if current['ATR_14'] > 0 else 1
    if vol_ratio >= 1.5 and range_vs_atr < 0.75:
        close_pos = (current['close'] - current['low']) / candle_range if candle_range > 0 else 0.5
        if close_pos < 0.40 and current['close'] >= current['open']:  # green close near low = accumulation
            buy_conditions += 0.75
            signal['reasons'].append(f"✓ Effort vs Result ({vol_ratio:.1f}x vol, narrow range) — accumulation")
        elif close_pos > 0.60 and current['close'] <= current['open']:  # red close near high = distribution
            sell_conditions += 0.75
            signal['reasons'].append(f"✗ Effort vs Result ({vol_ratio:.1f}x vol, narrow range) — distribution")

    _mark('effort_vs_result')

    # 5 — Bollinger Bands
    _bb_lower = False
    _bb_upper = False
    if current['close'] <= current['BB_Lower']:
        buy_conditions += 1
        _bb_lower = True
        signal['reasons'].append("✓ Price at/below BB Lower — oversold")
    elif current['close'] >= current['BB_Upper']:
        sell_conditions += 1
        _bb_upper = True
        signal['reasons'].append("✗ Price at/above BB Upper — overbought")
    else:
        # BB middle zone — only score on volatility compression (squeeze)
        bb_mid = current['BB_Middle']
        if bb_mid and bb_mid > 0:
            bb_width_series = (df['BB_Upper'] - df['BB_Lower']) / df['BB_Middle'].replace(0, float('nan'))
            bb_width_now = bb_width_series.iloc[-1]
            valid = bb_width_series.dropna()
            if not pd.isna(bb_width_now) and len(valid) >= 20:
                squeeze = (valid < bb_width_now).mean() <= 0.30  # bottom 30% — compressed
                if squeeze:
                    if current['close'] > bb_mid:
                        buy_conditions += 0.25
                        signal['reasons'].append("✓ BB squeeze + above middle — breakout coil")
                    else:
                        sell_conditions += 0.25
                        signal['reasons'].append("✗ BB squeeze + below middle — breakdown coil")

    _mark('bollinger')

    # 6 — Multi-timeframe alignment
    if htf:
        htf_keys = [k for k in htf if k != 'aligned' and not k.endswith('_indicators')]
        htf_label = '  '.join(f"{k.upper()}: {htf[k]}" for k in htf_keys)

        ind_keys = [f'{k}_indicators' for k in htf_keys]
        indicators_list = [htf.get(ik, {}) for ik in ind_keys if htf.get(ik)]

        def _htf_score(direction, indicators):
            score = 0.0
            rsi_all_ok = all(
                (direction == 'BUY' and ind.get('rsi_zone') in ('oversold', 'low', 'neutral')) or
                (direction == 'SELL' and ind.get('rsi_zone') in ('overbought', 'elevated', 'neutral'))
                for ind in indicators
            )
            macd_all_ok = all(ind.get('macd') == ('BULLISH' if direction == 'BUY' else 'BEARISH')
                             for ind in indicators)
            vol_rising = any(ind.get('vol_trend') == 'RISING' for ind in indicators)

            if htf['aligned']:
                # Only give the aligned bonus when HTF direction matches the signal direction.
                # Without this check, a bearish-aligned HTF would give buy_add=1.0 just because
                # htf['aligned'] is True, silently suppressing the SELL score via the elif below.
                aligned_dir = htf.get(htf_keys[0], 'NEUTRAL') if htf_keys else 'NEUTRAL'
                dir_matches = (direction == 'BUY' and aligned_dir == 'BULLISH') or \
                              (direction == 'SELL' and aligned_dir == 'BEARISH')
                if dir_matches:
                    if rsi_all_ok:
                        score = 1.5
                    else:
                        score = 1.0
                    if macd_all_ok:
                        score += 0.25
            else:
                # Diverging: structure is weak, only score if RSI is extreme
                for ind in indicators:
                    if direction == 'BUY' and ind.get('rsi_zone') == 'oversold':
                        score += 0.5
                    elif direction == 'SELL' and ind.get('rsi_zone') == 'overbought':
                        score += 0.5

            if vol_rising:
                score += 0.25

            return min(score, 2.0)

        buy_add = _htf_score('BUY', indicators_list)
        sell_add = _htf_score('SELL', indicators_list)

        # Pick the dominant side. The old `elif` caused sell_add to be silently discarded
        # whenever buy_add > 0 (which happened even in bearish HTF due to Bug 1 above).
        if buy_add > sell_add and buy_add > 0:
            buy_conditions += buy_add
            detail = f"HTF{' aligned' if htf['aligned'] else ''}"
            if any(ind.get('rsi_zone') in ('oversold', 'low') for ind in indicators_list):
                detail += " + RSI supports"
            if any(ind.get('macd') == 'BULLISH' for ind in indicators_list):
                detail += " + MACD confirms"
            if any(ind.get('vol_trend') == 'RISING' for ind in indicators_list):
                detail += " + Vol rising"
            signal['reasons'].append(f"✓ {detail} ({htf_label})")
        elif sell_add > buy_add and sell_add > 0:
            sell_conditions += sell_add
            detail = f"HTF{' aligned' if htf['aligned'] else ''}"
            if any(ind.get('rsi_zone') in ('overbought', 'elevated') for ind in indicators_list):
                detail += " + RSI supports"
            if any(ind.get('macd') == 'BEARISH' for ind in indicators_list):
                detail += " + MACD confirms"
            if any(ind.get('vol_trend') == 'RISING' for ind in indicators_list):
                detail += " + Vol rising"
            signal['reasons'].append(f"✗ {detail} ({htf_label})")
        else:
            signal['reasons'].append(f"⚠️  HTF Disagreement ({htf_label}) — caution")

        # A true HTF conflict (one timeframe BULLISH, the other BEARISH) is penalised
        # after every condition has scored (see `htf_conflict_penalty`). NEUTRAL vs
        # anything is ambiguous — no penalty.
        htf_dirs = [htf.get(k) for k in htf_keys]
        _htf_conflict = not htf['aligned'] and 'BULLISH' in htf_dirs and 'BEARISH' in htf_dirs
    else:
        _htf_conflict = False

    _mark('htf')

    # 8 — OBV slope (5-candle)
    obv_slope = df['OBV'].iloc[-1] - df['OBV'].iloc[-5]
    obv_denom = df['volume'].iloc[-5:].sum()
    obv_rel = abs(obv_slope) / obv_denom if obv_denom > 0 else 0
    if obv_rel >= 0.002:
        if obv_slope > 0:
            buy_conditions += 0.75
            signal['reasons'].append("✓ OBV rising — accumulation detected")
        else:
            sell_conditions += 0.75
            signal['reasons'].append("✗ OBV falling — distribution detected")

    _mark('obv')

    # 9 — Market structure (funding + L/S + DXY)
    if market_structure:
        funding = market_structure.get('funding', {})
        ls = market_structure.get('long_short', {})
        dxy = market_structure.get('dxy', {})

        if mode == 'futures':
            _fund_buy = _fund_sell = _ls_buy = _ls_sell = 0
            if funding.get('bias') == 'BULLISH':
                _fund_buy = 0.5
                buy_conditions += _fund_buy
                signal['reasons'].append(f"✓ Funding negative ({funding.get('rate_pct', 0):.4f}%) — shorts dominant")
            elif funding.get('bias') == 'BEARISH':
                _fund_sell = 1.0
                sell_conditions += _fund_sell
                signal['reasons'].append(f"✗ Funding VERY HIGH ({funding.get('rate_pct', 0):.4f}%) — longs overleveraged")
            elif funding.get('bias') == 'SLIGHTLY_BEARISH':
                _fund_sell = 0.25
                sell_conditions += _fund_sell
                signal['reasons'].append(f"✗ Funding elevated ({funding.get('rate_pct', 0):.4f}%)")

            if ls.get('bias') == 'BULLISH':
                _ls_buy = 0.75
                buy_conditions += _ls_buy
                signal['reasons'].append(f"✓ L/S Ratio {ls.get('ratio', 1):.2f} — shorts crowded, squeeze risk")
            elif ls.get('bias') == 'BEARISH':
                _ls_sell = 0.75
                sell_conditions += _ls_sell
                signal['reasons'].append(f"✗ L/S Ratio {ls.get('ratio', 1):.2f} — longs crowded")

            # Tie-breaking: funding vs L/S conflict → net weight to dominant side
            if (_fund_buy and _ls_sell) or (_fund_sell and _ls_buy):
                if (_fund_buy + _ls_buy) > (_fund_sell + _ls_sell):
                    # Buy dominance: remove sell contribution
                    sell_conditions -= (_fund_sell + _ls_sell)
                    signal['reasons'].append(f"⚠️  Funding/LS conflict — buying pressure dominates, sell signals removed")
                elif (_fund_sell + _ls_sell) > (_fund_buy + _ls_buy):
                    buy_conditions -= (_fund_buy + _ls_buy)
                    signal['reasons'].append(f"⚠️  Funding/LS conflict — selling pressure dominates, buy signals removed")

        elif mode == 'spot':
            # Lightweight futures sentiment for spot (informational, half weight)
            if funding.get('bias') == 'BULLISH':
                buy_conditions += 0.25
                signal['reasons'].append(f"✓ Funding negative ({funding.get('rate_pct',0):.4f}%) — bullish futures sentiment")
            elif funding.get('bias') == 'BEARISH':
                sell_conditions += 0.25
                signal['reasons'].append(f"✗ Funding elevated ({funding.get('rate_pct',0):.4f}%) — bearish futures sentiment")

            ls = market_structure.get('long_short', {})
            if ls.get('bias') == 'BULLISH':
                buy_conditions += 0.25
                signal['reasons'].append(f"✓ L/S {ls.get('ratio',1):.2f} — shorts crowded (futures sentiment)")
            elif ls.get('bias') == 'BEARISH':
                sell_conditions += 0.25
                signal['reasons'].append(f"✗ L/S {ls.get('ratio',1):.2f} — longs crowded (futures sentiment)")

        if dxy.get('bias') == 'BULLISH':
            buy_conditions += 0.5
            signal['reasons'].append(f"✓ DXY FALLING ({dxy.get('change_pct', 0):+.2f}%) — weak USD")
        elif dxy.get('bias') == 'BEARISH':
            sell_conditions += 0.5
            signal['reasons'].append(f"✗ DXY RISING ({dxy.get('change_pct', 0):+.2f}%) — strong USD")

    # 10 — S&P 500: scored after the market_structure checkpoint, under its own (run 6).
    if market_structure:
        # 11 — Stablecoin supply
        stable = market_structure.get('stablecoin', {})
        if stable.get('bias') == 'BULLISH':
            buy_conditions += 0.75
            signal['reasons'].append(f"✓ Stablecoin supply RISING (${stable.get('total_b',0):.0f}B) — dry powder")
        elif stable.get('bias') == 'BEARISH':
            sell_conditions += 0.75
            signal['reasons'].append(f"✗ Stablecoin supply FALLING (${stable.get('total_b',0):.0f}B) — capital leaving")

        # 12 — BTC Dominance
        btc_dom = market_structure.get('btc_dom', {})
        if btc_dom.get('bias') == 'BULLISH':
            buy_conditions += 0.75
            signal['reasons'].append(f"✓ BTC Dominance RISING ({btc_dom.get('current',0):.1f}%) — BTC inflow")
        elif btc_dom.get('bias') == 'BEARISH':
            sell_conditions += 0.75
            signal['reasons'].append(f"✗ BTC Dominance FALLING ({btc_dom.get('current',0):.1f}%) — BTC outflow")

        # 13 — Open Interest (futures only)
        if mode == 'futures':
            oi = market_structure.get('open_interest', {})
            if oi.get('bias') == 'BULLISH':
                buy_conditions += 0.5
                signal['reasons'].append(f"✓ Open Interest RISING ({oi.get('change_pct',0):+.2f}%) — trend confirmation")
            elif oi.get('bias') == 'BEARISH':
                sell_conditions += 0.5
                signal['reasons'].append(f"✗ Open Interest FALLING ({oi.get('change_pct',0):+.2f}%) — positions closing")

    _mark('market_structure')

    # 10 — S&P 500 trend (0.5 for spot). Its own checkpoint since run 6 (prereg
    # 2026-11-28-run6-engine): H-MK found it WRONG-WAY (a falling S&P comes before a better
    # BTC day), so it is in DISABLED_CONDITIONS and only keeps a live record.
    if market_structure:
        sp500 = market_structure.get('sp500', {})
        sp500_weight = 0.5 if mode == 'spot' else 1.0
        if sp500.get('bias') == 'BULLISH':
            buy_conditions += sp500_weight
            signal['reasons'].append(f"✓ S&P500 RISING ({sp500.get('change_pct',0):+.2f}%) — risk-on")
        elif sp500.get('bias') == 'BEARISH':
            sell_conditions += sp500_weight
            signal['reasons'].append(f"✗ S&P500 FALLING ({sp500.get('change_pct',0):+.2f}%) — risk-off")
    _mark('sp500')

    # 14 — Futures basis (futures only). Its own checkpoint, so it can be disabled
    # without touching the rest of market structure.
    if mode == 'futures' and market_structure:
        funding = market_structure.get('funding', {})
        basis_pct = funding.get('basis_pct', 0)
        basis_bias = funding.get('basis_bias', 'NEUTRAL')
        if basis_bias == 'BULLISH':
            buy_conditions += 0.5
            signal['reasons'].append(f"✓ Futures premium ({basis_pct:+.3f}%) — long demand")
        elif basis_bias == 'BEARISH':
            sell_conditions += 0.5
            signal['reasons'].append(f"✗ Futures discount ({basis_pct:+.3f}%) — weak demand")

    _mark('basis')

    # 15 — Stochastic RSI
    sk, sd = current.get('StochRSI_K'), current.get('StochRSI_D')
    psk, psd = previous.get('StochRSI_K'), previous.get('StochRSI_D')
    rsi_now = current.get('RSI_14', 50)
    _stoch_os_cross = False
    _stoch_ob_cross = False
    if all(pd.notna(v) for v in [sk, sd, psk, psd]):
        if sk < 20 and sk > sd and psk <= psd:
            weight = 1.25 if rsi_now < 30 else 1.0
            buy_conditions += weight
            _stoch_os_cross = True
            signal['reasons'].append(f"✓ StochRSI oversold crossover K={sk:.1f} — bullish momentum"
                                     + (" (RSI confirms)" if rsi_now < 30 else ""))
        elif sk > 80 and sk < sd and psk >= psd:
            weight = 1.25 if rsi_now > 70 else 1.0
            sell_conditions += weight
            _stoch_ob_cross = True
            signal['reasons'].append(f"✗ StochRSI overbought crossover K={sk:.1f} — bearish momentum"
                                     + (" (RSI confirms)" if rsi_now > 70 else ""))
        elif sk < 20:
            weight = 0.6 if rsi_now < 30 else 0.5
            buy_conditions += weight
            signal['reasons'].append(f"✓ StochRSI oversold (K={sk:.1f})"
                                     + (" (RSI confirms)" if rsi_now < 30 else ""))
        elif sk > 80:
            weight = 0.6 if rsi_now > 70 else 0.5
            sell_conditions += weight
            signal['reasons'].append(f"✗ StochRSI overbought (K={sk:.1f})"
                                     + (" (RSI confirms)" if rsi_now > 70 else ""))

    _mark('stoch_rsi')

    # 16 — Support/Resistance proximity (ATR-scaled)
    # Its own levels, with no minimum distance (H-SR, 2026-11-20). `sr` keeps the detector's
    # 0.5% exclusion for the TP caps and gates, so it never held a level within 0.2×ATR and
    # this condition could not fire: 0 of 1,297 live cycles.
    if sr is not None:
        near = detect_support_resistance(df, tolerance=0.0)
        support = near.get('support')
        resistance = near.get('resistance')
        price = current['close']
        atr = current.get('ATR_14', 0)
        # Use 0.2× ATR as proximity threshold (~$135 at $80k BTC) instead of hardcoded 0.3%
        prox_pct = (atr * 0.2) / price if atr > 0 and price > 0 else 0.003
        if support and abs(price - support) / price <= prox_pct and current['close'] >= previous['close']:
            buy_conditions += 0.75
            signal['reasons'].append(f"✓ Bouncing off support ${support:,.0f} (within {prox_pct*100:.2f}%)")
        elif resistance and abs(price - resistance) / price <= prox_pct and current['close'] <= previous['close']:
            sell_conditions += 0.75
            signal['reasons'].append(f"✗ Rejected at resistance ${resistance:,.0f} (within {prox_pct*100:.2f}%)")

    _mark('support_resistance')

    # 16b — S/R zones the way a trader draws them (H-SR2, 2026-11-20-sr-zone-prereg.md):
    # higher-timeframe fractal pivots clustered into zones tested >= 2 times, scored only on
    # a rejection bar. Disabled from its first commit: recorded, never scored, until tested.
    try:
        rule, per = ("1D", 6) if mode == 'spot' else ("4h", 4)
        atr_b = float(current.get('ATR_14', 0) or 0)
        zones = detect_sr_zones(df, rule, per) if atr_b > 0 else []
        z_buy = [z for z, _ in zones if abs(current['low'] - z) <= 0.5 * atr_b
                 and current['close'] > z and current['close'] > current['open']]
        z_sell = [z for z, _ in zones if abs(current['high'] - z) <= 0.5 * atr_b
                  and current['close'] < z and current['close'] < current['open']]
        if z_buy and not z_sell:
            buy_conditions += 0.75
            signal['reasons'].append(f"✓ Rejected off S/R zone ${max(z_buy):,.0f} (tested 2+ times)")
        elif z_sell and not z_buy:
            sell_conditions += 0.75
            signal['reasons'].append(f"✗ Rejected at S/R zone ${min(z_sell):,.0f} (tested 2+ times)")
    except Exception as exc:  # noqa: BLE001 - an experiment must never cost the cycle
        logger.warning("S/R zone failed (%s) — sr_zone scores nothing this cycle", exc)

    _mark('sr_zone')

    # 17 — VWAP crossover (require recent cross — pure position scores nothing in a trending market)
    vwap = current.get('VWAP_24')
    if vwap and not pd.isna(vwap) and len(df) >= 6:
        lookback_close = df['close'].iloc[-6:-1]
        lookback_vwap  = df['VWAP_24'].iloc[-6:-1]
        if current['close'] > vwap:
            if lookback_close.lt(lookback_vwap).any():  # was below VWAP in last 5 candles
                buy_conditions += 0.75
                signal['reasons'].append(f"✓ Price crossed above VWAP ${vwap:,.2f} — institutional buying")
        else:
            if lookback_close.gt(lookback_vwap).any():  # was above VWAP in last 5 candles
                sell_conditions += 0.75
                signal['reasons'].append(f"✗ Price crossed below VWAP ${vwap:,.2f} — institutional selling")

    _mark('vwap')

    # 18 — ADX trend strength + DI crossover
    try:
        adx_df = calculate_adx(df)
        adx_val = adx_df['ADX'].iloc[-1]
        di_plus = adx_df['DI+'].iloc[-1]
        di_minus = adx_df['DI-'].iloc[-1]
        prev_di_plus = adx_df['DI+'].iloc[-2]
        prev_di_minus = adx_df['DI-'].iloc[-2]

        if adx_val > 25:
            if di_plus > di_minus:
                buy_conditions += 0.5
                signal['reasons'].append(f"✓ ADX {adx_val:.0f} — trending, DI+/DI- bullish")
            else:
                sell_conditions += 0.5
                signal['reasons'].append(f"✗ ADX {adx_val:.0f} — trending, DI+/DI- bearish")

        # DI crossover (independent trigger)
        if di_plus > di_minus and prev_di_plus <= prev_di_minus:
            buy_conditions += 0.75
            signal['reasons'].append(f"✓ DI+ crossed above DI- — bullish momentum (ADX {adx_val:.0f})")
        elif di_minus > di_plus and prev_di_minus <= prev_di_plus:
            sell_conditions += 0.75
            signal['reasons'].append(f"✗ DI- crossed above DI+ — bearish momentum (ADX {adx_val:.0f})")

        # Regime classifier
        regime = classify_regime(df, adx_df)
        signal['regime'] = regime['regime']
        signal['adx'] = regime['adx']
        signal['_regime'] = regime
    except Exception as exc:
        # UNKNOWN is not neutral: it zeroes the threshold bump AND makes
        # run_bot._is_counter_trend_regime() return False, so the counter-trend
        # gate stops blocking anything. Silently.
        logger.warning("Regime classification failed (%s) — counter-trend gate inert this cycle", exc)
        regime = {"regime": "UNKNOWN", "threshold_bump": 0, "size_adj": 1.0, "trend_dir": "NEUTRAL"}
        signal['regime'] = "UNKNOWN"

    _mark('adx')

    # ── Gold & VIX correlation ──
    if market_structure:
        gold = market_structure.get("gold", {})
        vix = market_structure.get("vix", {})
        if gold.get("change_pct", 0) > 0.5:
            signal['reasons'].append(f"📊 Gold rising ({gold['change_pct']:+.1f}%) — safe-haven demand")
            if current['close'] < df['close'].iloc[-5]:
                sell_conditions += 0.25  # Gold up + BTC down = risk-off
        elif gold.get("change_pct", 0) < -0.5:
            buy_conditions += 0.25
            signal['reasons'].append(f"📊 Gold falling ({gold['change_pct']:+.1f}%) — risk-on, capital rotating to crypto")
        if vix.get("change_pct", 0) > 3:
            buy_conditions += 0.25
            signal['reasons'].append(f"📊 VIX spiking ({vix['change_pct']:+.1f}%) — fear gauge, contrarian BTC bid")

    _mark('gold_vix')

    # ── Session-based threshold adjustment ──
    # Use the LATEST CANDLE's hour, not wall-clock. The old datetime.now(UTC)
    # made the backtest evaluate every historical candle as if it were the hour
    # the script was launched (always one session, regardless of when the bar
    # actually occurred). Falls back to wall-clock if the index isn't datetime.
    # The index is the bar's OPEN time (ccxt), so the hour is taken at its CLOSE,
    # when the decision is made (run 4, item 5): a 4h spot bar opened 04:00 is
    # decided at 08:01, not in the Asia session.
    from datetime import UTC, datetime
    try:
        last_ts = df.index[-1]
        if hasattr(last_ts, 'hour'):
            step = last_ts - df.index[-2] if len(df) >= 2 else pd.Timedelta(0)
            if not pd.Timedelta(0) < step <= pd.Timedelta(days=1):
                step = pd.Timedelta(0)
            utc_hour = (last_ts + step).hour
        else:
            utc_hour = datetime.now(UTC).hour
    except Exception:
        utc_hour = datetime.now(UTC).hour
    if utc_hour < 8:
        session_bump = 0.5    # Asia session: low liquidity, raise threshold
    elif 13 <= utc_hour < 22:
        session_bump = -0.25  # US session: highest volume, lower threshold
    else:
        session_bump = 0.0
    # The session and regime bumps apply IN FULL, on top of a base the adaptive
    # controller has already floored (market_data._get_adaptive_threshold ends
    # with `max(base - step, t_min)`).
    #
    # Re-applying that same per-mode floor here — as this line did briefly —
    # made the negative bumps inert: once the controller had walked the base
    # down to THRESHOLD_MIN, `max(4.0 - 0.25 - 0.25, 4.0)` discarded both of
    # them, precisely when a lower bar was the controller's intent. Only the
    # +0.5 Asia bump ever survived, so the mechanism became one-directional.
    #
    # The mode minimum governs the adaptive BASE; the bumps are a transient
    # layer above it and are allowed to move the effective bar past it. What
    # remains here is only a sanity floor: below this a "threshold" is an off
    # switch, not a bar.
    threshold = max(threshold + regime.get("threshold_bump", 0) + session_bump,
                    _ABS_MIN_THRESHOLD)

    # ── OI × Price directional analysis ──
    if mode == 'futures' and market_structure:
        oi = market_structure.get('open_interest', {})
        oi_change = oi.get('change_pct', 0)
        price_change = (current['close'] - df['close'].iloc[-5]) / df['close'].iloc[-5] * 100
        if oi_change > 1 and price_change > 0.5:
            buy_conditions += 0.75
            signal['reasons'].append(f"✓ OI↑ ({oi_change:+.1f}%) + Price↑ — healthy uptrend")
        elif oi_change > 1 and price_change < -0.5:
            sell_conditions += 0.75
            signal['reasons'].append(f"✗ OI↑ ({oi_change:+.1f}%) + Price↓ — distribution")
        elif oi_change < -1 and price_change > 0.5:
            buy_conditions += 0.25
            signal['reasons'].append(f"⚠️  OI↓ ({oi_change:+.1f}%) + Price↑ — short squeeze")
        elif oi_change < -1 and price_change < -0.5:
            sell_conditions += 0.5
            signal['reasons'].append(f"✓ OI↓ ({oi_change:+.1f}%) + Price↓ — liquidation cascade")

    _mark('oi_price')

    # 20 — MFI (Money Flow Index) — volume-weighted RSI, detects institutional flow.
    # Scored here, ahead of the diminishing-returns block, because an MFI extreme
    # reads the SAME price extreme as RSI / BB / StochRSI: left below the block it
    # stacked a full +1.5 on top of conditions that had already been discounted.
    mfi = current.get('MFI_14')
    _mfi_os = False
    _mfi_ob = False
    if mfi is not None and not pd.isna(mfi):
        if mfi <= 20:
            buy_conditions += 1.5
            _mfi_os = True
            signal['reasons'].append(f"✓ MFI OVERSOLD ({mfi:.0f}) — strong buying pressure")
        elif mfi <= 40:
            buy_conditions += 0.75
            signal['reasons'].append(f"✓ MFI in buy zone ({mfi:.0f}) — accumulation building")
        elif mfi >= 80:
            sell_conditions += 1.5
            _mfi_ob = True
            signal['reasons'].append(f"✗ MFI OVERBOUGHT ({mfi:.0f}) — strong selling pressure")
        elif mfi >= 60:
            sell_conditions += 0.75
            signal['reasons'].append(f"✗ MFI in sell zone ({mfi:.0f}) — distribution detected")

    _mark('mfi')

    # 7 — RSI Divergence. Divergence is structurally independent of the price
    # extremes below — it is never a cluster member itself — but it must be
    # scored BEFORE the diminishing-returns block: when it cancels the RSI
    # OS/OB score it also clears that flag, so the penalty no longer counts a
    # component that is no longer contributing.
    divergence = detect_rsi_divergence(df)
    signal['rsi_divergence'] = divergence
    if divergence == 'BULLISH' and _rsi_ob:
        sell_conditions -= 1.5  # cancel OB sell score
        buy_conditions += 1.5   # restore divergence advantage
        _rsi_ob = False         # cancelled — no longer a clustered overbought extreme
        signal['reasons'].append("⚠️  RSI OB cancelled by BULLISH divergence — divergence takes precedence")
    elif divergence == 'BEARISH' and _rsi_os:
        buy_conditions -= 1.5   # cancel OS buy score
        sell_conditions += 1.5
        _rsi_os = False         # cancelled — no longer a clustered oversold extreme
        signal['reasons'].append("⚠️  RSI OS cancelled by BEARISH divergence — divergence takes precedence")
    elif divergence == 'BULLISH':
        buy_conditions += 2.0
        signal['reasons'].append("✓ RSI BULLISH DIVERGENCE — price lower low, RSI higher low")
    elif divergence == 'BEARISH':
        sell_conditions += 2.0
        signal['reasons'].append("✗ RSI BEARISH DIVERGENCE — price higher high, RSI lower high")

    _mark('rsi_divergence')

    # ── Diminishing returns on correlated oversold/overbought conditions ──
    # RSI OS/OB, BB lower/upper, StochRSI OS/OB crossover and MFI OS/OB all fire
    # from the same price extreme.  First condition = full weight, each further
    # one is discounted.
    buy_extremes = sum([_rsi_os, _bb_lower, _stoch_os_cross, _mfi_os])
    sell_extremes = sum([_rsi_ob, _bb_upper, _stoch_ob_cross, _mfi_ob])
    if buy_extremes >= 2:
        penalty = (buy_extremes - 1) * 0.75  # 2→-0.75, 3→-1.5, 4→-2.25
        buy_conditions -= penalty
        signal['reasons'].append(f"⚠️  {buy_extremes} oversold conditions clustered — diminishing returns applied (-{penalty:.2f})")
    if sell_extremes >= 2:
        penalty = (sell_extremes - 1) * 0.75
        sell_conditions -= penalty
        signal['reasons'].append(f"⚠️  {sell_extremes} overbought conditions clustered — diminishing returns applied (-{penalty:.2f})")

    _mark('extreme_cluster_penalty')

    # 19 — Candlestick pattern recognition
    cs = detect_candlestick_pattern(df) or {}
    signal['candlestick'] = cs
    _cs_weights = {'ENGULFING': 1.0, 'MORNING_STAR': 1.0, 'EVENING_STAR': 1.0,
                   'HAMMER': 0.75, 'SHOOTING_STAR': 0.75, 'HARAMI': 0.5}
    bullish_cs = cs.get('bullish')
    bearish_cs = cs.get('bearish')
    if bullish_cs:
        w = _cs_weights.get(bullish_cs, 0.5)
        buy_conditions += w
        signal['reasons'].append(f"✓ {bullish_cs.replace('_', ' ')} pattern — bullish reversal")
    if bearish_cs and mode == 'futures':
        w = _cs_weights.get(bearish_cs, 0.5)
        sell_conditions += w
        signal['reasons'].append(f"✗ {bearish_cs.replace('_', ' ')} pattern — bearish reversal")

    _mark('candlestick')

    # 21 — CMF (Chaikin Money Flow) — accumulation/distribution pressure
    cmf = current.get('CMF_20')
    if cmf is not None and not pd.isna(cmf):
        if cmf >= 0.25:
            buy_conditions += 1.0
            signal['reasons'].append(f"✓ CMF strong accumulation ({cmf:+.3f}) — institutional buying")
        elif cmf >= 0.10:
            buy_conditions += 0.5
            signal['reasons'].append(f"✓ CMF mild accumulation ({cmf:+.3f})")
        elif cmf <= -0.25:
            sell_conditions += 1.0
            signal['reasons'].append(f"✗ CMF strong distribution ({cmf:+.3f}) — institutional selling")
        elif cmf <= -0.10:
            sell_conditions += 0.5
            signal['reasons'].append(f"✗ CMF mild distribution ({cmf:+.3f})")

    _mark('cmf')

    # 22 — Taker buy/sell ratio (futures only) — aggressive order flow dominance
    if mode == 'futures' and market_structure:
        taker = market_structure.get('taker', {})
        if taker.get('bias') == 'BULLISH':
            buy_conditions += 1.0
            signal['reasons'].append(f"✓ Taker ratio {taker.get('ratio', 0):.2f} — aggressive buyers dominant")
        elif taker.get('bias') == 'BEARISH':
            sell_conditions += 1.0
            signal['reasons'].append(f"✗ Taker ratio {taker.get('ratio', 0):.2f} — aggressive sellers dominant")

    _mark('taker')

    # HTF conflict penalty (run 4, item 4). It used to be applied inside the HTF block,
    # to whichever side led after conditions 1-6 of ~22. When the other side won on the
    # later conditions, the signal that fired was never penalised. Now it is applied
    # once every condition has scored, to the side that leads and would fire, so a
    # borderline signal against the longer-term split does not fire.
    if _htf_conflict:
        if buy_conditions >= sell_conditions:
            buy_conditions = max(0, buy_conditions - 1.0)
        else:
            sell_conditions = max(0, sell_conditions - 1.0)
        signal['reasons'].append("⬇ HTF conflict penalty −1.0 (4H vs 1D opposing)")

    _mark('htf_conflict_penalty')

    # Structural SL helper (audit #12): place SL beyond the most recent
    # 20-candle swing low/high with a small buffer, but cap at 2.5×ATR so risk
    # doesn't explode in high-vol regimes. The tighter of the two wins for
    # BUY (SL closest to entry); the wider — i.e. price-cap — applies when
    # structure is too far. Mirror for SELL.
    _atr_now = current['ATR_14']
    _sl_buffer = 0.25 * _atr_now
    _sl_atr_cap = 2.5 * _atr_now  # max distance from entry
    _swing_low_20 = df['low'].tail(20).min()
    _swing_high_20 = df['high'].tail(20).max()

    # Determine final signal
    if buy_conditions >= threshold and buy_conditions > sell_conditions:
        signal['type'] = 'BUY'
        signal['strength'] = buy_conditions
        # SL: below 20c swing low with buffer, but not more than 2.5×ATR away.
        sl_struct = _swing_low_20 - _sl_buffer
        sl_cap = current['close'] - _sl_atr_cap
        # max() picks the SL closest to entry (tighter risk) when structure is
        # within the cap; otherwise the cap holds.
        signal['stop_loss'] = max(sl_struct, sl_cap)
        if sl_struct >= sl_cap:
            signal['reasons'].append(
                f"🔧 SL at swing low ${_swing_low_20:,.0f} − 0.25×ATR"
            )
        else:
            signal['reasons'].append(
                f"🔧 SL capped at entry − 2.5×ATR (structure too far)"
            )
        raw_tp = current['close'] + (atr_stop * RISK_CONFIG['take_profit_rr'])
        if sr and sr.get('resistance'):
            dist_sr = sr['resistance'] - current['close']
            if dist_sr > 0 and dist_sr < (raw_tp - current['close']) * 0.85:
                capped_tp = sr['resistance'] * 0.995
                if (capped_tp - current['close']) / atr_stop >= 1.0:
                    signal['reasons'].append(f"⚠️  TP capped at resistance ${sr['resistance']:,.0f}")
                    raw_tp = capped_tp
        signal['take_profit'] = raw_tp
    elif mode != 'spot' and sell_conditions >= threshold and sell_conditions > buy_conditions:
        signal['type'] = 'SELL'
        signal['strength'] = sell_conditions
        # SL: above 20c swing high with buffer, but not more than 2.5×ATR away.
        sl_struct = _swing_high_20 + _sl_buffer
        sl_cap = current['close'] + _sl_atr_cap
        signal['stop_loss'] = min(sl_struct, sl_cap)  # tighter for SELL = lower price
        if sl_struct <= sl_cap:
            signal['reasons'].append(
                f"🔧 SL at swing high ${_swing_high_20:,.0f} + 0.25×ATR"
            )
        else:
            signal['reasons'].append(
                f"🔧 SL capped at entry + 2.5×ATR (structure too far)"
            )
        raw_tp = current['close'] - (atr_stop * RISK_CONFIG['take_profit_rr'])
        if sr and sr.get('support'):
            dist_sr = current['close'] - sr['support']
            if dist_sr > 0 and dist_sr < (current['close'] - raw_tp) * 0.85:
                capped_tp = sr['support'] * 1.005
                if (current['close'] - capped_tp) / atr_stop >= 1.0:
                    signal['reasons'].append(f"⚠️  TP capped at support ${sr['support']:,.0f}")
                    raw_tp = capped_tp
        signal['take_profit'] = raw_tp
    else:
        signal['type'] = 'HOLD'
        signal['strength'] = max(buy_conditions, sell_conditions)
        if mode == 'spot' and sell_conditions > buy_conditions:
            signal['reasons'].append("ℹ️  SPOT is BUY-only — bearish bias, no SELL opened")

    # ── Hard counter-trend block (audit #8) ──
    # 90-day backtest: 12 futures SELLs in a +15.5% bull leg, 8.3% WR. The 2/3
    # confluence gate in run_bot/backtest let normal pullbacks satisfy
    # EMA200+VWAP on 1H even when 1D was unambiguously bullish. Force HOLD
    # when the daily HTF disagrees with the proposed direction — only when
    # 1D trend is non-NEUTRAL (i.e. we actually have HTF context).
    if htf and signal['type'] in ('BUY', 'SELL') and 'counter_trend' not in _gates_off:
        d1 = htf.get('1d')
        if d1 == 'BULLISH' and signal['type'] == 'SELL':
            signal['reasons'].append("⛔ Counter-trend block: 1D BULLISH, SELL rejected")
            signal['type'] = 'HOLD'
            signal['stop_loss'] = None
            signal['take_profit'] = None
        elif d1 == 'BEARISH' and signal['type'] == 'BUY':
            signal['reasons'].append("⛔ Counter-trend block: 1D BEARISH, BUY rejected")
            signal['type'] = 'HOLD'
            signal['stop_loss'] = None
            signal['take_profit'] = None

    # ── No-chase gate (audit #9) ──
    # STRONG signals fired at LOCAL TOPS in backtest (e.g. 2026-05-10 BUY
    # $82,118 was $1 from the local high; period ended at $77,188). When
    # everything aligns, price is overextended from mean. Reject entries
    # >0.5×ATR away from VWAP — those need a pullback first.
    #
    # Width was tuned empirically on data/btc_*_90d.csv (BTC +15.5%):
    #   0.5 × ATR → 3 sigs, PF 0.97, futures PnL −0.04%
    #   0.75× ATR → 4 sigs, PF 0.76, futures PnL −0.37%
    #   1.0 × ATR → 7 sigs, PF 0.38, futures PnL −1.87%
    # 0.5× wins on PF and PnL; revisit if a wider, two-sided sample disagrees.
    vwap = current.get('VWAP_24', 0)
    atr_now = current.get('ATR_14', 0)
    if signal['type'] in ('BUY', 'SELL') and vwap > 0 and atr_now > 0 and 'no_chase' not in _gates_off:
        chase_dist = 0.5 * atr_now
        if signal['type'] == 'BUY' and current['close'] > vwap + chase_dist:
            signal['reasons'].append(
                f"⛔ No-chase: price ${current['close']:.0f} > VWAP+0.5×ATR (${vwap + chase_dist:.0f})"
            )
            signal['type'] = 'HOLD'
            signal['stop_loss'] = None
            signal['take_profit'] = None
        elif signal['type'] == 'SELL' and current['close'] < vwap - chase_dist:
            signal['reasons'].append(
                f"⛔ No-chase: price ${current['close']:.0f} < VWAP−0.5×ATR (${vwap - chase_dist:.0f})"
            )
            signal['type'] = 'HOLD'
            signal['stop_loss'] = None
            signal['take_profit'] = None

    # ── Anti-impulse / FOMO gate (audit #11) ──
    # Loss forensics on 2026-04-23 BUY $78,447: entry came RIGHT AFTER a
    # +1.31×ATR up-candle. Engine scored bullish on the breakout but the
    # impulsive move had already eaten the easy R; price reverted in 2 candles
    # for a −1.21% loss. Reject entries that come on the heels of an impulsive
    # candle in the SAME direction (BUY after big green, SELL after big red).
    # 1.5×ATR catches truly impulsive moves; 1.0 was too tight (killed winners).
    if signal['type'] in ('BUY', 'SELL') and atr_now > 0 and len(df) >= 2 and 'anti_fomo' not in _gates_off:
        prev = df.iloc[-2]
        prev_body = prev['close'] - prev['open']
        body_atr = prev_body / atr_now
        if signal['type'] == 'BUY' and body_atr >= 1.25:
            signal['reasons'].append(
                f"⛔ Anti-FOMO: prev candle +{body_atr:.2f}×ATR up — chasing impulse"
            )
            signal['type'] = 'HOLD'
            signal['stop_loss'] = None
            signal['take_profit'] = None
        elif signal['type'] == 'SELL' and body_atr <= -1.25:
            signal['reasons'].append(
                f"⛔ Anti-FOMO: prev candle {body_atr:.2f}×ATR down — chasing impulse"
            )
            signal['type'] = 'HOLD'
            signal['stop_loss'] = None
            signal['take_profit'] = None

    # ── Entry-candle wick rejection gate (audit #12) ──
    # If the entry candle's own upper wick is >50% of its range, sellers have
    # rejected this price level in real time — buying right under that
    # rejection is asking to get stopped. Mirror for SELL on lower wicks.
    # Separate from the 24-candle fakeout gate (which looks at range extremes);
    # this catches single-candle reversals at the entry point itself.
    if signal['type'] in ('BUY', 'SELL') and 'entry_wick' not in _gates_off:
        c_range = current['high'] - current['low']
        if c_range > 0:
            body_top = max(current['open'], current['close'])
            body_bot = min(current['open'], current['close'])
            upper_wick_pct = (current['high'] - body_top) / c_range
            lower_wick_pct = (body_bot - current['low']) / c_range
            if signal['type'] == 'BUY' and upper_wick_pct > 0.5:
                signal['reasons'].append(
                    f"⛔ Entry wick: upper wick {upper_wick_pct:.0%} of candle — sellers rejected"
                )
                signal['type'] = 'HOLD'
                signal['stop_loss'] = None
                signal['take_profit'] = None
            elif signal['type'] == 'SELL' and lower_wick_pct > 0.5:
                signal['reasons'].append(
                    f"⛔ Entry wick: lower wick {lower_wick_pct:.0%} of candle — buyers rejected"
                )
                signal['type'] = 'HOLD'
                signal['stop_loss'] = None
                signal['take_profit'] = None

    # ── Short-term momentum gate (audit #11) ──
    # Loss forensics on 2026-04-19 BUY $75,960: a 4-day downtrend with a small
    # bounce in the final candle. EMA200 condition still scored BUY (price > 200
    # ema), but the 5-candle SMA had dropped −1.23×ATR over the last 5 candles.
    # Engine had no check that the immediate trend agreed with the signal.
    # −1.0×ATR threshold catches established downtrends without killing pullback
    # buys (which typically have slope between −0.3 and +0.3 ATR).
    if signal['type'] in ('BUY', 'SELL') and len(df) >= 10 and 'short_term' not in _gates_off:
        sma5 = df['close'].rolling(5).mean()
        sma5_now = sma5.iloc[-1]
        sma5_prev = sma5.iloc[-5]
        sma5_delta = sma5_now - sma5_prev
        sma5_atr = sma5_delta / atr_now if atr_now > 0 else 0
        if signal['type'] == 'BUY' and sma5_atr < -0.5:
            signal['reasons'].append(
                f"⛔ Short-term down: 5-SMA slope {sma5_atr:.2f}×ATR (need ≥ −0.5 for BUY)"
            )
            signal['type'] = 'HOLD'
            signal['stop_loss'] = None
            signal['take_profit'] = None
        elif signal['type'] == 'SELL' and sma5_atr > 0.5:
            signal['reasons'].append(
                f"⛔ Short-term up: 5-SMA slope {sma5_atr:+.2f}×ATR (need ≤ +0.5 for SELL)"
            )
            signal['type'] = 'HOLD'
            signal['stop_loss'] = None
            signal['take_profit'] = None

    signal['buy_score'] = round(buy_conditions, 2)
    signal['sell_score'] = round(sell_conditions, 2)
    signal['_contributions'] = _contrib
    signal['_disabled_contributions'] = _disabled
    signal['atr'] = current['ATR_14']
    signal['_threshold'] = threshold

    # TP2 = 2× the TP1 distance, capped below nearest resistance (BUY) or above support (SELL)
    if signal['type'] != 'HOLD' and signal['take_profit'] is not None:
        tp1_dist = abs(signal['take_profit'] - signal['entry_price'])
        sr_levels = signal.get('support_resistance') or {}
        if signal['type'] == 'BUY':
            tp2_raw = signal['entry_price'] + tp1_dist * 2
            resistance = sr_levels.get('resistance')
            if resistance and signal['entry_price'] < resistance < tp2_raw:
                capped = resistance * 0.995
                if capped > signal['take_profit']:  # only cap if capped value still exceeds TP1
                    tp2_raw = capped
            signal['tp2'] = round(tp2_raw, 2)
        else:
            tp2_raw = signal['entry_price'] - tp1_dist * 2
            support = sr_levels.get('support')
            if support and signal['entry_price'] > support > tp2_raw:
                capped = support * 1.005
                if capped < signal['take_profit']:  # only cap if capped value still exceeds TP1
                    tp2_raw = capped
            signal['tp2'] = round(tp2_raw, 2)

    # ── Minimum realised R:R gate (audit #12) ──
    # After all SL/TP/SR caps, compute the actual reward-to-risk. If TP1 was
    # clipped near resistance (or SL is wide because structure is far), the
    # practical R:R can collapse to <1. Even 60% WR loses money at R:R 0.8;
    # require ≥1.5 so the geometry alone is profitable at break-even WR.
    if signal['type'] in ('BUY', 'SELL') and signal.get('stop_loss') and signal.get('take_profit'):
        entry = signal['entry_price']
        sl = signal['stop_loss']
        tp = signal['take_profit']
        if signal['type'] == 'BUY':
            risk = entry - sl
            reward = tp - entry
        else:
            risk = sl - entry
            reward = entry - tp
        rr = reward / risk if risk > 0 else 0
        # Tolerance, not a looser bar: with the SL at its 2.5×ATR cap and TP uncapped, R:R
        # is exactly 1.5 (3.75 / 2.5 ATR), but float subtraction on ~$80k prices lands at
        # 1.4999… about a third of the time and vetoed a valid geometry.
        if rr < 1.5 - 1e-9:
            signal['reasons'].append(
                f"⛔ R:R {rr:.2f} below 1.5 minimum — geometry unfavourable"
            )
            signal['type'] = 'HOLD'
            signal['stop_loss'] = None
            signal['take_profit'] = None
        else:
            signal['rr'] = round(rr, 2)

    if signal['type'] != 'HOLD':
        signal['confidence'] = get_signal_confidence(
            signal['strength'], threshold, htf=htf, signal_type=signal['type']
        )
    else:
        signal['confidence'] = None

    return signal


def integrate_news_with_signal(signal, news_data, htf=None):
    enhanced = signal.copy()

    # MACRO block — always force HOLD when a HIGH-impact event is <2h away.
    # The old code only deducted 2.0 from strength; if strength stayed above
    # threshold the signal still fired, then trading/paper.py would
    # immediately MACRO_CLOSE the new position in the same cycle. Wasted
    # entry fees + slippage on every macro window. Force HOLD so the signal
    # never opens a position that's about to be force-closed.
    has_macro, event_name = check_upcoming_macro_events()
    if has_macro:
        enhanced['strength'] = max(0, enhanced['strength'] - 2.0)
        enhanced['reasons'].append(
            f"⚠️  MACRO CAUTION: HIGH impact event in <2h ({event_name}) — forced HOLD"
        )
        enhanced['type'] = 'HOLD'
        # Like every other gate (run 4, item 6): a HOLD carries no levels or tier, or
        # cycle_log records a HOLD with confidence NORMAL.
        enhanced['stop_loss'] = enhanced['take_profit'] = enhanced['confidence'] = None
        enhanced.pop('tp2', None)

    fng = news_data.get('fear_greed', {})
    fng_val = fng.get('value', 50)
    stype = enhanced['type']
    sentiment = news_data.get('sentiment')

    # F&G adjustment — independent from news sentiment.
    # F&G is ALREADY weighted 50% into news_data['sentiment'] (see
    # sentiment.py: combined = fng_score*0.50 + crypto*0.35 + geo*0.15),
    # so applying both was triple-counting F&G influence.
    fng_applied = False
    if fng_val <= 20 and stype == 'BUY':
        enhanced['strength'] += 1.5
        enhanced['reasons'].append(f"🔴 EXTREME FEAR ({fng_val}) — contrarian BUY confirmed")
        fng_applied = True
    # No contrarian SELL bonus at F&G >= 80 since run 6 (prereg 2026-11-28-run6-engine, A2):
    # H-FG2 found greed before BETTER returns (>= 80: +2.20 pp, descriptive), so it bet the
    # wrong way, on the same evidence that removed the >= 70 BUY penalty.
    # No penalty on a BUY in greed (F&G >= 70) since 2026-11-19: H-FG2 FAILed, greed days
    # came before +0.69 pp BETTER 72 h returns (CI above 0, both halves), so the -0.5 bet the
    # wrong way (2026-11-19-macro-fng-results.md). The fear leg stays: H-FG1 was
    # INCONCLUSIVE and the owner kept it.
    elif fng_val <= 30 and stype == 'SELL':
        enhanced['strength'] = max(0, enhanced['strength'] - 0.5)
        enhanced['reasons'].append(f"⚠️  F&G FEAR ({fng_val}) contradicts SELL — panic risk")
        fng_applied = True

    # News-sentiment adjustment — independent path; only fires when F&G didn't.
    # Reduced weight (0.75 → 0.5 / 0.5 → 0.35) because half of news_data['sentiment']
    # is F&G — if F&G didn't trigger a tier, its contribution is weaker.
    if not fng_applied:
        if sentiment == 'BULLISH' and stype == 'BUY':
            enhanced['strength'] += 0.5
            enhanced['reasons'].append(f"📰 News sentiment BULLISH (F&G: {fng_val})")
        elif sentiment == 'BEARISH' and stype == 'SELL':
            enhanced['strength'] += 0.5
            enhanced['reasons'].append(f"📰 News sentiment BEARISH (F&G: {fng_val})")
        elif sentiment == 'BEARISH' and stype == 'BUY':
            enhanced['strength'] = max(0, enhanced['strength'] - 0.35)
            enhanced['reasons'].append(f"⚠️  News contradicts (BEARISH, F&G: {fng_val})")
        elif sentiment == 'BULLISH' and stype == 'SELL':
            enhanced['strength'] = max(0, enhanced['strength'] - 0.35)
            enhanced['reasons'].append(f"⚠️  News contradicts (BULLISH, F&G: {fng_val})")

    enhanced['news_sentiment'] = news_data.get('sentiment', 'NEUTRAL')
    enhanced['news_confidence'] = news_data.get('confidence', 0)
    enhanced['fear_greed_value'] = fng_val
    enhanced['fear_greed_label'] = fng.get('label', 'Neutral')

    # Re-validate: if post-news strength dropped below threshold, downgrade to HOLD
    thr = enhanced.get('_threshold', 0)
    if enhanced['type'] != 'HOLD' and enhanced['strength'] < thr:
        enhanced['type'] = 'HOLD'
        enhanced['confidence'] = None
        enhanced['reasons'].append(
            f"⚠️  Post-news strength ({enhanced['strength']:.2f}) below threshold ({thr:.2f}) — downgraded to HOLD"
        )

    # Always recalculate confidence after news adjustments — strength may have
    # changed. htf/signal_type must be passed so the STRONG-requires-HTF-agreement
    # rule (audit #9) survives the recalculation: without them, a signal the
    # engine had deliberately downgraded to NORMAL was promoted back to STRONG,
    # which unlocks spot pyramiding (min_confidence = STRONG).
    if enhanced['type'] != 'HOLD':
        enhanced['confidence'] = get_signal_confidence(
            enhanced['strength'], thr, htf=htf, signal_type=enhanced['type']
        )

    return enhanced
