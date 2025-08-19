# Full-Stack Flip Strategy for 2x Long/Inverse Pair (e.g., MSTX / MSTZ)
# - Always 100% in one leg (MSTX in uptrends, MSTZ in downtrends)
# - Entries/exits occur on different days (PDT-safe cadence)
# - Uses either a specified underlying or an auto-built proxy from the pair
# - Prints concrete BUY/SELL orders, share counts (full-stack ~$1k), stops, and a trade log
#
# Requirements: pandas, numpy, yfinance
#   pip install pandas numpy yfinance
#
# Notes:
# - This script uses DAILY data. It trades at NEXT DAY'S OPEN after confirmations.
# - Stops: initial = 1.25 * ATR(14); breakeven after +1*ATR; trailing = 2*ATR from highest close.
# - Volatility filter: trade only if the underlying's 10D ATR% > 6M median ATR%.
# - By default, we auto-build an "underlying proxy" from the pair. If you know the true underlying, set UNDERLYING_TICKER.

import math
import pandas as pd
import numpy as np
import datetime as dt
import yfinance as yf

# =====================
# ---- CONFIG ---------
# =====================
PLUS2_TICKER = "MSTX"   # +2x long
MINUS2_TICKER = "MSTZ"  # -2x inverse
UNDERLYING_TICKER = None # e.g., "^GSPC" or "QQQ". If None, build proxy from the pair.

START_EQUITY = 1000.0
FRACTIONAL_SHARES = False   # set True if your broker supports fractional; otherwise uses floor()
CASH_BUFFER = 0.005         # keep ~0.5% cash buffer so we can buy at next open w/o rejection

EMA_FAST = 20
EMA_SLOW = 50
RSI_LEN = 14
ATR_LEN = 14
ATR_INIT_MULT = 1.25   # initial stop multiple
ATR_TRAIL_MULT = 2.0   # trailing stop multiple
ATR_BREAKEVEN_MULT = 1.0

LOOKBACK_YEARS = 3      # yfinance history period

# =====================
# ---- HELPERS --------
# =====================

def _download(tickers, years=3):
    period = f"{years}y"
    data = yf.download(tickers, period=period, auto_adjust=True, progress=False)
    if isinstance(tickers, str) or len(tickers) == 1:
        # Single ticker -> ensure a consistent column format
        if isinstance(tickers, list):
            t = tickers[0]
        else:
            t = tickers
        data.columns = pd.MultiIndex.from_product([data.columns, [t]])
    return data


def _col(df, field, ticker):
    return df[(field, ticker)].rename(ticker)


def ema(series, span):
    return series.ewm(span=span, adjust=False).mean()


def rsi(series, length=14):
    delta = series.diff()
    up = np.where(delta > 0, delta, 0.0)
    down = np.where(delta < 0, -delta, 0.0)
    roll_up = pd.Series(up, index=series.index).ewm(alpha=1/length, adjust=False).mean()
    roll_down = pd.Series(down, index=series.index).ewm(alpha=1/length, adjust=False).mean()
    rs = roll_up / (roll_down.replace(0, np.nan))
    rsi = 100 - (100 / (1 + rs))
    return rsi.fillna(50)


def atr(high, low, close, length=14):
    prev_close = close.shift(1)
    tr1 = high - low
    tr2 = (high - prev_close).abs()
    tr3 = (low - prev_close).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    return tr.rolling(length).mean()


def build_underlying_proxy(px_plus2, px_minus2):
    """
    Build a proxy for the unlevered underlying using both legs' daily returns.
    If r_plus2 ≈ +2 * r_U and r_minus2 ≈ -2 * r_U, then:
    r_U ≈ (r_plus2 - r_minus2) / 4
    """
    r_plus = px_plus2.pct_change()
    r_minus = px_minus2.pct_change()
    r_u = (r_plus - r_minus) / 4.0
    proxy = (1.0 + r_u.fillna(0)).cumprod() * 100.0
    proxy.name = "UNDERLYING_PROXY"
    return proxy


def compute_signals(under_close, under_high, under_low):
    df = pd.DataFrame({
        'u_close': under_close,
        'u_high': under_high,
        'u_low': under_low,
    })
    df['ema_fast'] = ema(df['u_close'], EMA_FAST)
    df['ema_slow'] = ema(df['u_close'], EMA_SLOW)
    df['rsi'] = rsi(df['u_close'], RSI_LEN)

    # Trend regimes
    df['bull'] = (df['u_close'] > df['ema_fast']) & (df['ema_fast'] > df['ema_slow']) & (df['rsi'] > 50)
    df['bear'] = (df['u_close'] < df['ema_fast']) & (df['ema_fast'] < df['ema_slow']) & (df['rsi'] < 50)

    # Confirmation: higher high (bull) / lower low (bear)
    df['hh_confirm'] = df['u_high'] > df['u_high'].shift(1)
    df['ll_confirm'] = df['u_low'] < df['u_low'].shift(1)

    # Flip triggers on close of day t; we will enter at next day's open
    df['flip_to_bull'] = df['bull'] & df['hh_confirm']
    df['flip_to_bear'] = df['bear'] & df['ll_confirm']

    # Volatility filter: 10D ATR% above 6M median
    u_atr = atr(under_high, under_low, under_close, ATR_LEN)
    atrpct = (u_atr / under_close).rolling(10).mean()
    median_6m = (u_atr / under_close).rolling(126).median()
    df['vol_ok'] = atrpct > median_6m

    return df


def shares_to_buy(equity, price, fractional=False):
    if fractional:
        return (equity * (1 - CASH_BUFFER)) / price
    return math.floor(equity * (1 - CASH_BUFFER) / price)


def simulate_trading(mpx, signals, plus2_ohlc, minus2_ohlc):
    """
    mpx: DataFrame with market calendar index
    signals: DataFrame from compute_signals
    plus2_ohlc, minus2_ohlc: dicts with 'Open','High','Low','Close' Series
    """
    idx = mpx.index

    equity = START_EQUITY
    position = None  # dict: {'ticker','entry_date','entry_px','shares','stop','atr_entry','highest_close'}
    trades = []

    # Precompute ATR for each ETF for stops/trails
    p_atr = atr(plus2_ohlc['High'], plus2_ohlc['Low'], plus2_ohlc['Close'], ATR_LEN)
    m_atr = atr(minus2_ohlc['High'], minus2_ohlc['Low'], minus2_ohlc['Close'], ATR_LEN)

    # "Pending flip" means we saw a flip signal yesterday and will act today at open
    pending = None  # 'bull' -> buy PLUS2; 'bear' -> buy MINUS2; 'exit' -> flat

    for i in range(1, len(idx)):
        d_prev = idx[i-1]
        d = idx[i]

        # 1) If a stop was hit intraday on d, we exit at open of d (gap-aware handling on daily data)
        if position is not None:
            if position['ticker'] == PLUS2_TICKER:
                stop_level = position['stop']
                o = plus2_ohlc['Open'].loc[d]
                l = plus2_ohlc['Low'].loc[d]
                if not np.isnan(stop_level) and (o <= stop_level or l <= stop_level):
                    exit_px = o  # conservative gap handling
                    pnl = (exit_px - position['entry_px']) * position['shares']
                    equity += pnl
                    trades.append({
                        'enter_date': position['entry_date'], 'enter_ticker': position['ticker'], 'enter_px': position['entry_px'], 'shares': position['shares'],
                        'exit_date': d, 'exit_px': exit_px, 'pnl': pnl, 'reason': 'STOP'
                    })
                    position = None
                    pending = None  # clear
            else:
                stop_level = position['stop']
                o = minus2_ohlc['Open'].loc[d]
                l = minus2_ohlc['Low'].loc[d]
                if not np.isnan(stop_level) and (o <= stop_level or l <= stop_level):
                    exit_px = o
                    pnl = (exit_px - position['entry_px']) * position['shares']
                    equity += pnl
                    trades.append({
                        'enter_date': position['entry_date'], 'enter_ticker': position['ticker'], 'enter_px': position['entry_px'], 'shares': position['shares'],
                        'exit_date': d, 'exit_px': exit_px, 'pnl': pnl, 'reason': 'STOP'
                    })
                    position = None
                    pending = None

        # 2) Act on pending flip (from yesterday), if any, and only if vol filter was true on the signal day
        # Determine if we had a flip signal yesterday
        flip_bull_yday = bool(signals['flip_to_bull'].loc[d_prev] and signals['vol_ok'].loc[d_prev])
        flip_bear_yday = bool(signals['flip_to_bear'].loc[d_prev] and signals['vol_ok'].loc[d_prev])

        # Decide today at open: close any existing position and open new one
        if flip_bull_yday or flip_bear_yday:
            # Exit current at open of d (if any)
            if position is not None:
                if position['ticker'] == PLUS2_TICKER:
                    exit_px = plus2_ohlc['Open'].loc[d]
                else:
                    exit_px = minus2_ohlc['Open'].loc[d]
                pnl = (exit_px - position['entry_px']) * position['shares']
                equity += pnl
                trades.append({
                    'enter_date': position['entry_date'], 'enter_ticker': position['ticker'], 'enter_px': position['entry_px'], 'shares': position['shares'],
                    'exit_date': d, 'exit_px': exit_px, 'pnl': pnl, 'reason': 'FLIP'
                })
                position = None

            # Enter new position at today's open
            if flip_bull_yday:
                o = plus2_ohlc['Open'].loc[d]
                shares = shares_to_buy(equity, o, FRACTIONAL_SHARES)
                if shares > 0:
                    atr_here = p_atr.loc[d]
                    stop = o - ATR_INIT_MULT * atr_here
                    position = {
                        'ticker': PLUS2_TICKER,
                        'entry_date': d,
                        'entry_px': o,
                        'shares': shares,
                        'stop': stop,
                        'atr_entry': atr_here,
                        'highest_close': plus2_ohlc['Close'].loc[d]
                    }
            elif flip_bear_yday:
                o = minus2_ohlc['Open'].loc[d]
                shares = shares_to_buy(equity, o, FRACTIONAL_SHARES)
                if shares > 0:
                    atr_here = m_atr.loc[d]
                    stop = o - ATR_INIT_MULT * atr_here
                    position = {
                        'ticker': MINUS2_TICKER,
                        'entry_date': d,
                        'entry_px': o,
                        'shares': shares,
                        'stop': stop,
                        'atr_entry': atr_here,
                        'highest_close': minus2_ohlc['Close'].loc[d]
                    }

        # 3) While in position, update trailing/breakeven stops end-of-day
        if position is not None:
            if position['ticker'] == PLUS2_TICKER:
                c = plus2_ohlc['Close'].loc[d]
                a = p_atr.loc[d]
                # move highest close
                position['highest_close'] = max(position['highest_close'], c)
                trail = position['highest_close'] - ATR_TRAIL_MULT * a
                # breakeven if +1*ATR from entry
                if c >= position['entry_px'] + ATR_BREAKEVEN_MULT * position['atr_entry']:
                    position['stop'] = max(position['stop'], position['entry_px'])
                position['stop'] = max(position['stop'], trail)
            else:
                c = minus2_ohlc['Close'].loc[d]
                a = m_atr.loc[d]
                position['highest_close'] = max(position['highest_close'], c)
                trail = position['highest_close'] - ATR_TRAIL_MULT * a
                if c >= position['entry_px'] + ATR_BREAKEVEN_MULT * position['atr_entry']:
                    position['stop'] = max(position['stop'], position['entry_px'])
                position['stop'] = max(position['stop'], trail)

    return equity, trades, position


def main():
    tickers = [PLUS2_TICKER, MINUS2_TICKER]
    if UNDERLYING_TICKER:
        tickers.append(UNDERLYING_TICKER)

    raw = _download(tickers, years=LOOKBACK_YEARS)

    # Unpack OHLC
    p_open = _col(raw, 'Open', PLUS2_TICKER)
    p_high = _col(raw, 'High', PLUS2_TICKER)
    p_low  = _col(raw, 'Low',  PLUS2_TICKER)
    p_close= _col(raw, 'Close',PLUS2_TICKER)

    m_open = _col(raw, 'Open', MINUS2_TICKER)
    m_high = _col(raw, 'High', MINUS2_TICKER)
    m_low  = _col(raw, 'Low',  MINUS2_TICKER)
    m_close= _col(raw, 'Close',MINUS2_TICKER)

    # Build underlying series
    if UNDERLYING_TICKER:
        u_close = _col(raw, 'Close', UNDERLYING_TICKER)
        u_high  = _col(raw, 'High',  UNDERLYING_TICKER)
        u_low   = _col(raw, 'Low',   UNDERLYING_TICKER)
    else:
        proxy = build_underlying_proxy(p_close, m_close)
        # For high/low, approximate using +/- daily range proportions from +2x leg (simple but effective)
        # We'll back out a synthetic high/low around the proxy close.
        # Compute proxy daily range as average of scaled ranges.
        p_range_pct = (p_high - p_low) / p_close.replace(0, np.nan)
        m_range_pct = (m_high - m_low) / m_close.replace(0, np.nan)
        avg_range_pct = (p_range_pct.fillna(0) + m_range_pct.fillna(0)) / 2.0
        u_close = proxy
        u_high = u_close * (1 + avg_range_pct.fillna(0)/2)
        u_low  = u_close * (1 - avg_range_pct.fillna(0)/2)

    # Align index
    mpx = pd.DataFrame(index=u_close.dropna().index).join(p_close, how='inner').join(m_close, how='inner')
    # Reindex all series to mpx
    def align(s):
        return s.reindex(mpx.index).dropna()

    p_ohlc = {
        'Open': align(p_open), 'High': align(p_high), 'Low': align(p_low), 'Close': align(p_close)
    }
    m_ohlc = {
        'Open': align(m_open), 'High': align(m_high), 'Low': align(m_low), 'Close': align(m_close)
    }
    u_c = align(u_close); u_h = align(u_high); u_l = align(u_low)

    sig = compute_signals(u_c, u_h, u_l)

    # Run simulation to produce orders and trade log
    final_equity, trades, open_pos = simulate_trading(mpx, sig, p_ohlc, m_ohlc)

    # -------- OUTPUTS ---------
    print("\n==============================")
    print("Full-Stack Flip — Summary")
    print("==============================")
    print(f"Start equity: ${START_EQUITY:,.2f}")
    print(f"Final equity: ${final_equity:,.2f}")
    print(f"Total trades: {len(trades)}")
    if len(trades):
        pnl = sum(t['pnl'] for t in trades)
        wins = sum(1 for t in trades if t['pnl'] > 0)
        print(f"Total PnL: ${pnl:,.2f} | Win rate: {wins}/{len(trades)} = {100*wins/len(trades):.1f}%")

    # Trade log (last 10)
    if len(trades):
        print("\nLast 10 closed trades:")
        df_tr = pd.DataFrame(trades)
        df_tr['hold_days'] = (df_tr['exit_date'] - df_tr['enter_date']).dt.days
        print(df_tr.tail(10).to_string(index=False))

    # NEXT ACTION (based on latest completed day)
    last_day = mpx.index[-1]
    prior_day = mpx.index[-2]

    flip_bull_yday = bool(sig['flip_to_bull'].loc[last_day] and sig['vol_ok'].loc[last_day])
    flip_bear_yday = bool(sig['flip_to_bear'].loc[last_day] and sig['vol_ok'].loc[last_day])

    print("\n==============================")
    print("NEXT-DAY PLAN (place at next open)")
    print("==============================")
    if flip_bull_yday:
        price = p_ohlc['Open'].iloc[-1]
        shares = shares_to_buy(final_equity, price, FRACTIONAL_SHARES)
        stop  = price - ATR_INIT_MULT * atr(p_ohlc['High'], p_ohlc['Low'], p_ohlc['Close'], ATR_LEN).iloc[-1]
        print(f"BUY {PLUS2_TICKER} at next open | Shares: {shares:.4f}" if FRACTIONAL_SHARES else f"BUY {PLUS2_TICKER} at next open | Shares: {int(shares)}")
        print(f"Initial stop: {stop:.2f} (1.25x ATR)")
        print(f"Breakeven after +{ATR_BREAKEVEN_MULT:.1f}*ATR; trail at {ATR_TRAIL_MULT:.1f}*ATR from highest close")
    elif flip_bear_yday:
        price = m_ohlc['Open'].iloc[-1]
        shares = shares_to_buy(final_equity, price, FRACTIONAL_SHARES)
        stop  = price - ATR_INIT_MULT * atr(m_ohlc['High'], m_ohlc['Low'], m_ohlc['Close'], ATR_LEN).iloc[-1]
        print(f"BUY {MINUS2_TICKER} at next open | Shares: {shares:.4f}" if FRACTIONAL_SHARES else f"BUY {MINUS2_TICKER} at next open | Shares: {int(shares)}")
        print(f"Initial stop: {stop:.2f} (1.25x ATR)")
        print(f"Breakeven after +{ATR_BREAKEVEN_MULT:.1f}*ATR; trail at {ATR_TRAIL_MULT:.1f}*ATR from highest close")
    else:
        if open_pos is None:
            print("No new entry — stand by (either neutral or vol filter not met).")
        else:
            # In-position management guidance
            tkr = open_pos['ticker']
            if tkr == PLUS2_TICKER:
                a = atr(p_ohlc['High'], p_ohlc['Low'], p_ohlc['Close'], ATR_LEN).iloc[-1]
                c = p_ohlc['Close'].iloc[-1]
            else:
                a = atr(m_ohlc['High'], m_ohlc['Low'], m_ohlc['Close'], ATR_LEN).iloc[-1]
                c = m_ohlc['Close'].iloc[-1]
            trail_now = open_pos['highest_close'] - ATR_TRAIL_MULT * a
            print(f"HOLD {tkr} — update stop to max(current stop, breakeven if +1*ATR hit, trail={trail_now:.2f}).")

if __name__ == "__main__":
    main()
