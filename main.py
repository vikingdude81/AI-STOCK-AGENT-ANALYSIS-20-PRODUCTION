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
UNDERLYING_TICKER = "MSTR" # MicroStrategy - the actual underlying stock

START_EQUITY = 1000.0
FRACTIONAL_SHARES = False   # set True if your broker supports fractional; otherwise uses floor()
CASH_BUFFER = 0.005         # keep ~0.5% cash buffer so we can buy at next open w/o rejection

# Adjusted for hourly/4h data to capture weekly swings (1-2 trades/week)
EMA_FAST = 10           # Faster for intraday trends (was 20 for daily)
EMA_SLOW = 25           # Faster long-term confirmation (was 50 for daily)
RSI_LEN = 9             # More responsive to short-term momentum (was 14)
ATR_LEN = 9             # Volatility measure for shorter swings (was 14)
# Stop loss removed - holding positions until flip signals

LOOKBACK_DAYS = 60      # yfinance history period for hourly data
DATA_INTERVAL = '1h'    # '1h' for hourly, '4h' for 4-hour bars

# =====================
# ---- HELPERS --------
# =====================

def _download(tickers, interval='1h', days=60):
    """
    Download intraday data for higher-frequency trading.
    YFinance supports up to 60-730 days of 1h/30min data depending on ticker.
    """
    period = f"{days}d"
    data = yf.download(tickers, interval=interval, period=period, auto_adjust=True, progress=False)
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

    # Simplified volatility filter for short-term trading
    # 10-period ATR% > 50-period median ATR% (adapted for hourly data)
    u_atr = atr(under_high, under_low, under_close, ATR_LEN)
    atrpct = (u_atr / under_close).rolling(10).mean()
    median_short = (u_atr / under_close).rolling(50).median()
    df['vol_ok'] = atrpct > median_short

    return df


def kelly_fraction(trades, default=0.5):
    """
    Calculate Kelly Criterion fraction based on historical trades.
    Kelly = (win_rate * avg_win - loss_rate * avg_loss) / avg_win
    Returns conservative half-Kelly to reduce variance.
    """
    if len(trades) < 10:
        return default  # Not enough data, use conservative default

    wins = [t['pnl'] for t in trades if t['pnl'] > 0]
    losses = [abs(t['pnl']) for t in trades if t['pnl'] < 0]

    if not wins or not losses:
        return default

    win_rate = len(wins) / len(trades)
    avg_win = np.mean(wins)
    avg_loss = np.mean(losses)

    kelly = (win_rate * avg_win - (1 - win_rate) * avg_loss) / avg_win
    kelly = max(0.1, min(kelly, 1.0))  # Clamp between 10% and 100%

    return kelly * 0.5  # Half-Kelly for safety


def shares_to_buy(equity, price, fractional=False, kelly_frac=1.0):
    """
    Position sizing with Kelly Criterion support.
    kelly_frac = 1.0 means full-stack (original behavior)
    kelly_frac < 1.0 reduces position size based on edge
    """
    if fractional:
        return (equity * kelly_frac * (1 - CASH_BUFFER)) / price
    return math.floor(equity * kelly_frac * (1 - CASH_BUFFER) / price)


def simulate_trading(mpx, signals, plus2_ohlc, minus2_ohlc):
    """
    mpx: DataFrame with market calendar index
    signals: DataFrame from compute_signals
    plus2_ohlc, minus2_ohlc: dicts with 'Open','High','Low','Close' Series

    Includes realistic slippage and transaction costs for hourly trading.
    """
    idx = mpx.index

    # Transaction cost model (basis points)
    COMMISSION_BPS = 0.0  # Most brokers are zero commission now
    SLIPPAGE_BPS = 5.0    # ~0.05% slippage on leveraged ETFs (wider spreads)
    TOTAL_COST_BPS = COMMISSION_BPS + SLIPPAGE_BPS

    equity = START_EQUITY
    position = None  # dict: {'ticker','entry_date','entry_px','shares'}
    trades = []

    for i in range(1, len(idx)):
        d_prev = idx[i-1]
        d = idx[i]

        # Determine if we had a flip signal yesterday
        flip_bull_yday = bool(signals['flip_to_bull'].loc[d_prev] and signals['vol_ok'].loc[d_prev])
        flip_bear_yday = bool(signals['flip_to_bear'].loc[d_prev] and signals['vol_ok'].loc[d_prev])

        # Act on flip signals: close any existing position and open new one
        if flip_bull_yday or flip_bear_yday:
            # Exit current at open of d (if any)
            if position is not None:
                exit_px = None
                if position['ticker'] == PLUS2_TICKER:
                    if d in plus2_ohlc['Open'].index:
                        exit_px = plus2_ohlc['Open'].loc[d]
                    else:
                        print(f"Warning: Date {d} not found in {PLUS2_TICKER} OHLC data for exit")
                else:
                    if d in minus2_ohlc['Open'].index:
                        exit_px = minus2_ohlc['Open'].loc[d]
                    else:
                        print(f"Warning: Date {d} not found in {MINUS2_TICKER} OHLC data for exit")

                if exit_px is not None:
                    # Apply slippage on exit (assume we cross the spread)
                    exit_px_adjusted = exit_px * (1 - TOTAL_COST_BPS / 10000)
                    pnl = (exit_px_adjusted - position['entry_px']) * position['shares']
                    equity += pnl
                    trades.append({
                        'enter_date': position['entry_date'], 'enter_ticker': position['ticker'], 'entry_px': position['entry_px'], 'shares': position['shares'],
                        'exit_date': d, 'exit_px': exit_px_adjusted, 'pnl': pnl, 'reason': 'FLIP'
                    })
                    position = None
                else:
                    # Skip this exit if we can't find the price data
                    continue

            # Enter new position at today's open with Kelly sizing
            kelly_frac = kelly_fraction(trades, default=1.0)  # Use full-stack until enough trades

            if flip_bull_yday:
                if d in plus2_ohlc['Open'].index:
                    o = plus2_ohlc['Open'].loc[d]
                    # Apply slippage on entry
                    o_adjusted = o * (1 + TOTAL_COST_BPS / 10000)
                    shares = shares_to_buy(equity, o_adjusted, FRACTIONAL_SHARES, kelly_frac)
                    if shares > 0:
                        position = {
                            'ticker': PLUS2_TICKER,
                            'entry_date': d,
                            'entry_px': o_adjusted,
                            'shares': shares
                        }
                else:
                    print(f"Warning: Date {d} not found in {PLUS2_TICKER} OHLC data, skipping entry")
            elif flip_bear_yday:
                if d in minus2_ohlc['Open'].index:
                    o = minus2_ohlc['Open'].loc[d]
                    # Apply slippage on entry
                    o_adjusted = o * (1 + TOTAL_COST_BPS / 10000)
                    shares = shares_to_buy(equity, o_adjusted, FRACTIONAL_SHARES, kelly_frac)
                    if shares > 0:
                        position = {
                            'ticker': MINUS2_TICKER,
                            'entry_date': d,
                            'entry_px': o_adjusted,
                            'shares': shares
                        }
                else:
                    print(f"Warning: Date {d} not found in {MINUS2_TICKER} OHLC data, skipping entry")

    return equity, trades, position


def main():
    tickers = [PLUS2_TICKER, MINUS2_TICKER]
    if UNDERLYING_TICKER:
        tickers.append(UNDERLYING_TICKER)

    raw = _download(tickers, interval=DATA_INTERVAL, days=LOOKBACK_DAYS)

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
    print(f"Full-Stack Flip — Summary ({DATA_INTERVAL} bars)")
    print("==============================")
    print(f"Start equity: ${START_EQUITY:,.2f}")
    print(f"Final equity: ${final_equity:,.2f}")
    print(f"Total trades: {len(trades)}")
    if len(trades):
        pnl = sum(t['pnl'] for t in trades)
        wins = sum(1 for t in trades if t['pnl'] > 0)
        print(f"Total PnL: ${pnl:,.2f} | Win rate: {wins}/{len(trades)} = {100*wins/len(trades):.1f}%")

        # Institutional risk metrics
        df_tr = pd.DataFrame(trades)

        # Sharpe Ratio (annualized, assuming ~6000 trading hours/year)
        # Note: Annualization assumes evenly-spaced returns; actual trades are event-driven
        if len(df_tr) > 1:
            # Calculate returns based on entry value for accuracy
            df_tr['entry_value'] = df_tr['shares'] * df_tr['entry_px']
            returns = df_tr['pnl'] / df_tr['entry_value']
            mean_ret = returns.mean()
            std_ret = returns.std()
            sharpe = (mean_ret / std_ret) * np.sqrt(6000 / len(df_tr)) if std_ret > 0 else 0

            # Sortino Ratio (downside deviation only)
            downside = returns[returns < 0]
            downside_std = downside.std() if len(downside) > 1 else std_ret
            sortino = (mean_ret / downside_std) * np.sqrt(6000 / len(df_tr)) if downside_std > 0 else 0

            # Max Drawdown
            equity_curve = [START_EQUITY]
            for t in trades:
                equity_curve.append(equity_curve[-1] + t['pnl'])
            equity_series = pd.Series(equity_curve)
            running_max = equity_series.expanding().max()
            drawdown = (equity_series - running_max) / running_max
            max_dd = drawdown.min()

            # Profit Factor
            gross_profit = df_tr[df_tr['pnl'] > 0]['pnl'].sum()
            gross_loss = abs(df_tr[df_tr['pnl'] < 0]['pnl'].sum())
            profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')

            print(f"\n--- Risk Metrics ---")
            print(f"Sharpe Ratio: {sharpe:.2f}")
            print(f"Sortino Ratio: {sortino:.2f}")
            print(f"Max Drawdown: {max_dd*100:.2f}%")
            print(f"Profit Factor: {profit_factor:.2f}")
            print(f"Avg Win: ${df_tr[df_tr['pnl'] > 0]['pnl'].mean():.2f} | Avg Loss: ${df_tr[df_tr['pnl'] < 0]['pnl'].mean():.2f}")

    # Monte Carlo simulation for future risk
    if len(trades) >= 20:
        print("\n--- Monte Carlo Simulation (1000 paths, next 50 trades) ---")
        df_tr = pd.DataFrame(trades)
        # Use entry value for returns calculation in Monte Carlo as well
        df_tr['entry_value'] = df_tr['shares'] * df_tr['entry_px']
        returns = (df_tr['pnl'] / df_tr['entry_value']).values

        n_simulations = 1000
        n_future_trades = 50
        final_equities = []

        for _ in range(n_simulations):
            sim_equity = final_equity
            for _ in range(n_future_trades):
                # Bootstrap sample from historical returns
                ret = np.random.choice(returns)
                sim_equity += sim_equity * ret
            final_equities.append(sim_equity)

        final_equities = np.array(final_equities)

        # Risk metrics from Monte Carlo
        var_95 = np.percentile(final_equities, 5)  # 5th percentile
        cvar_95 = final_equities[final_equities <= var_95].mean()  # Expected shortfall
        median_outcome = np.median(final_equities)

        print(f"Expected Equity (median): ${median_outcome:,.2f}")
        print(f"95% VaR (worst 5%): ${var_95:,.2f} ({(var_95/final_equity - 1)*100:.1f}%)")
        print(f"95% CVaR (tail risk): ${cvar_95:,.2f} ({(cvar_95/final_equity - 1)*100:.1f}%)")
        print(f"Best Case (95th percentile): ${np.percentile(final_equities, 95):,.2f}")

    # Trade log (last 10)
    if len(trades):
        print("\nLast 10 closed trades:")
        df_tr = pd.DataFrame(trades)
        df_tr['hold_hours'] = (df_tr['exit_date'] - df_tr['enter_date']).dt.total_seconds() / 3600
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
        print(f"BUY {PLUS2_TICKER} at next open | Shares: {shares:.4f}" if FRACTIONAL_SHARES else f"BUY {PLUS2_TICKER} at next open | Shares: {int(shares)}")
        print("Hold until opposite flip signal (no stop loss)")
    elif flip_bear_yday:
        price = m_ohlc['Open'].iloc[-1]
        shares = shares_to_buy(final_equity, price, FRACTIONAL_SHARES)
        print(f"BUY {MINUS2_TICKER} at next open | Shares: {shares:.4f}" if FRACTIONAL_SHARES else f"BUY {MINUS2_TICKER} at next open | Shares: {int(shares)}")
        print("Hold until opposite flip signal (no stop loss)")
    else:
        if open_pos is None:
            print("No new entry — stand by (either neutral or vol filter not met).")
        else:
            # In-position management guidance
            tkr = open_pos['ticker']
            print(f"HOLD {tkr} — waiting for opposite flip signal (no stop loss).")

if __name__ == "__main__":
    main()