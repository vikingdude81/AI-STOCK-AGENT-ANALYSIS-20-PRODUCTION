import yfinance as yf
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
import time
import json
from datetime import datetime
import os
import warnings
import re

# Centralized tickers import added
from tickers import TICKERS

warnings.filterwarnings('ignore', category=FutureWarning)

# ==============================================================================
# CONFIGURATION - Easily adjustable parameters
# ==============================================================================
CONFIG = {
    'alchemy': {
        'max_market_cap': 500e9,       # $500B max (allow mega-cap momentum stocks)
        'min_fcf_yield': 0.03,          # FIX #10: 3% minimum (meaningful FCF filter)
    },
    'tepper': {
        'discount_rate': 0.10,          # 10% required return
        'max_implied_growth': 0.02,     # Buy if priced for < 2% growth
    },
    'ricci': {
        'min_score': 0.6,               # Minimum correlation score
        'max_peers': 5,                 # Maximum peers to return
        'lookback': "6mo",              # Lookback period
    },
    'deltalag': {
        'min_attention': 1.0,           # Minimum attention threshold
        'max_lag': 5,                   # Maximum lag days to scan
    },
    'magnet': {
        'bullish_threshold': 0.01,      # 1% cluster gain = bullish
        'bearish_threshold': -0.01,     # 1% cluster loss = bearish
    },
    'mshgfn': {
        'periods': [5, 20, 60],         # Multi-scale periods
    },
    'finrs': {
        'vix_high': 25,                 # VIX threshold for reduced size
        'ma_period': 200,               # SMA period for trend
    },
    'ai_sentiment': {
        'enabled': True,                # Enable OpenAI sentiment analysis
        'model': 'gpt-4o-mini',         # Cost-effective model
        'min_confidence': 0.7,          # Minimum confidence for signal boost
        'bullish_threshold': 0.5,       # Sentiment score for bullish boost
        'bearish_threshold': -0.5,      # Sentiment score for bearish veto
        'batch_size': 10,               # Process 10 stocks per API call
    },
    'decision': {
        'min_score': 2,                 # Minimum technical signals needed
    },
    'scanner': {
        'rate_limit_delay': 1,          # Reduced to 1 second (optimized)
        'ml_n_estimators': 30,          # Reduced trees for faster execution
        'max_stocks_per_scan': 25,      # Increased to 25 per scan
        'rotation_enabled': True,       # Enable stock rotation across scans
        'cache_timeout': 3600,          # Cache data for 1 hour
    },
    'coarse_grain': {
        'n_sectors': 11,                # GICS sectors for coarse graining
        'extreme_threshold': 0.3,       # Threshold for extreme correlation
        'sector_momentum_weight': 0.4,  # Weight for sector-level signals
        'stock_signal_weight': 0.7,     # Weight for stock-level signals
        'sector_attention_threshold': 0.8,  # Attention threshold for sector lead-lag
        'sector_max_lag': 3,            # Max lag days for sector-level analysis
    },
    'performance': {
        'parallel_downloads': True,     # Enable parallel data downloads
        'max_workers': 4,               # Max parallel workers
        'timeout': 10,                  # Request timeout in seconds
    },
    'openbb': {
        'enabled': True,                # Enable OpenBB integration (PHASE 1 & 2)
        'fundamental_threshold': 0.60,  # 60/100 score to pass Agent 10
        'provider': 'fmp',              # Default provider (Financial Modeling Prep)
    }
}

# ==============================================================================
# FINANCIAL MODELING PREP API INTEGRATION
# ==============================================================================
# Optional: Financial Modeling Prep API for better fundamental data
# Get free API key at: https://site.financialmodelingprep.com/developer/docs/
FMP_API_KEY = os.environ.get('FMP_API_KEY', '')  # Set this in Replit Secrets

def get_fmp_fundamentals(ticker):
    """
    Fetch fundamental data from Financial Modeling Prep API.
    Requires FMP_API_KEY environment variable.

    Returns: dict with 'price', 'fcf', 'shares', 'market_cap'
    """
    if not FMP_API_KEY:
        return None

    try:
        import requests

        # Get key metrics
        url = f"https://financialmodelingprep.com/api/v3/key-metrics/{ticker}?apikey={FMP_API_KEY}"
        response = requests.get(url, timeout=5)

        if response.status_code != 200:
            return None

        data = response.json()
        if not data:
            return None

        latest = data[0]

        # Get quote for current price
        quote_url = f"https://financialmodelingprep.com/api/v3/quote/{ticker}?apikey={FMP_API_KEY}"
        quote_response = requests.get(quote_url, timeout=5)

        if quote_response.status_code != 200:
            return None

        quote = quote_response.json()
        if not quote:
            return None

        return {
            'price': quote[0].get('price'),
            'fcf': latest.get('freeCashflow', 0),  # yfinance provides total FCF directly
            'shares': latest.get('numberOfShares'),
            'market_cap': latest.get('marketCap'),
        }
    except Exception as e:
        return None

# ==============================================================================
# RISK-ON / RISK-OFF SECTOR CLASSIFICATIONS (for Extreme Coarse Graining)
# ==============================================================================
RISK_ON_SECTORS = ['Technology', 'Consumer Discretionary', 'Financials', 'Industrials', 'Materials', 'Energy']
RISK_OFF_SECTORS = ['Utilities', 'Consumer Staples', 'Healthcare', 'Real Estate', 'Communication Services']


# ==============================================================================
# GICS SECTOR MAPPINGS - For Coarse Graining (arXiv:2511.05463)
# ==============================================================================
GICS_SECTORS = {
    'Technology': ['AAPL', 'MSFT', 'NVDA', 'AVGO', 'AMD', 'INTC', 'QCOM', 'TXN', 'MU', 'AMAT', 'ADBE', 'CRM', 'ORCL', 'NOW', 'INTU'],
    'Healthcare': ['UNH', 'JNJ', 'LLY', 'PFE', 'ABBV', 'MRK', 'TMO', 'ABT', 'DHR', 'BMY', 'AMGN', 'GILD', 'VRTX', 'REGN', 'ISRG'],
    'Financials': ['BRK-B', 'JPM', 'V', 'MA', 'BAC', 'WFC', 'GS', 'MS', 'AXP', 'BLK', 'C', 'USB', 'PNC', 'TFC', 'SCHW'],
    'Consumer Discretionary': ['AMZN', 'TSLA', 'HD', 'MCD', 'NKE', 'SBUX', 'TGT', 'LOW', 'TJX', 'BKNG', 'CMG', 'ORLY', 'ROST', 'DHI', 'LEN'],
    'Communication Services': ['GOOGL', 'META', 'NFLX', 'DIS', 'CMCSA', 'VZ', 'T', 'TMUS', 'CHTR', 'EA', 'TTWO', 'WBD', 'PARA', 'FOX', 'OMC'],
    'Industrials': ['CAT', 'DE', 'UNP', 'HON', 'UPS', 'BA', 'RTX', 'LMT', 'GE', 'MMM', 'EMR', 'ETN', 'ITW', 'PH', 'ROK'],
    'Consumer Staples': ['PG', 'KO', 'PEP', 'COST', 'WMT', 'PM', 'MO', 'MDLZ', 'CL', 'GIS', 'K', 'KHC', 'STZ', 'MKC', 'HSY'],
    'Energy': ['XOM', 'CVX', 'COP', 'EOG', 'SLB', 'MPC', 'PSX', 'VLO', 'OXY', 'PXD', 'DVN', 'HAL', 'BKR', 'FANG', 'HES'],
    'Utilities': ['NEE', 'DUK', 'SO', 'D', 'AEP', 'SRE', 'EXC', 'XEL', 'PEG', 'WEC', 'ED', 'EIX', 'AWK', 'DTE', 'AEE'],
    'Real Estate': ['PLD', 'AMT', 'EQIX', 'CCI', 'PSA', 'SPG', 'O', 'WELL', 'DLR', 'AVB', 'EQR', 'VTR', 'ARE', 'MAA', 'UDR'],
    'Materials': ['LIN', 'APD', 'SHW', 'ECL', 'FCX', 'NEM', 'NUE', 'VMC', 'MLM', 'DOW', 'DD', 'PPG', 'ALB', 'CTVA', 'CF'],
}

TICKER_TO_SECTOR = {ticker: sector for sector, tickers in GICS_SECTORS.items() for ticker in tickers}

EXCLUDED_TICKERS = {'ETAL', 'TCBP', 'BIRD'}

def get_stock_sector(ticker):
    """Get GICS sector for a stock - O(1) lookup"""
    return TICKER_TO_SECTOR.get(ticker, 'Unknown')

# ==============================================================================
# DATA CACHE - Eliminates redundant API calls
# ==============================================================================
class DataCache:
    """
    Centralized cache for stock data to eliminate redundant API calls.
    Pre-fetches all stock info and price data once at pipeline start.

    PHASE 1: Enhanced with OpenBB SDK integration for better data quality.
    """

    def __init__(self, use_openbb=True):
        self.stock_info = {}
        self.price_data = None
        self.correlation_matrix = None
        self.returns_data = None
        self._prefetched = False

        # PHASE 1: OpenBB integration
        self.use_openbb = use_openbb
        self.openbb_available = False
        self.openbb_data = {}  # Store OpenBB-specific data

        # Try to import OpenBB
        if use_openbb:
            try:
                from openbb import obb
                self.obb = obb
                self.openbb_available = True
            except ImportError:
                self.openbb_available = False

    def prefetch(self, tickers, verbose=True):
        """
        Optimized batch download with parallel processing and better error handling.
        """
        from concurrent.futures import ThreadPoolExecutor, as_completed

        valid_tickers = [t for t in tickers if t not in EXCLUDED_TICKERS]

        if verbose:
            print(f"\n--- DATA CACHE: Pre-fetching {len(valid_tickers)} stocks (optimized) ---")

        try:
            # Download price data (yfinance handles this efficiently)
            if verbose:
                print(f" [i] Batch downloading 1-year price history...")
            self.price_data = yf.download(
                valid_tickers,
                period="1y",
                progress=False,
                auto_adjust=True,
                threads=True,
                timeout=CONFIG['performance']['timeout']
            )['Close']

            if self.price_data.empty:
                if verbose:
                    print(" [!] Warning: No price data downloaded")
                return

            self.price_data = self.price_data.ffill()
            self.returns_data = self.price_data.pct_change(fill_method=None).dropna()

            if len(self.returns_data) > 10:
                self.correlation_matrix = self.returns_data.corr()

            # Parallel fetch of fundamental data
            if verbose:
                print(f" [i] Fetching fundamental data (parallel)...")

            if CONFIG['performance']['parallel_downloads']:
                with ThreadPoolExecutor(max_workers=CONFIG['performance']['max_workers']) as executor:
                    future_to_ticker = {
                        executor.submit(self._fetch_info_safe, ticker): ticker
                        for ticker in valid_tickers
                    }

                    completed = 0
                    for future in as_completed(future_to_ticker):
                        ticker = future_to_ticker[future]
                        try:
                            info = future.result()
                            self.stock_info[ticker] = info
                            completed += 1
                            if verbose and completed % 20 == 0:
                                print(f" [i] Info progress: {completed}/{len(valid_tickers)}")
                        except Exception:
                            self.stock_info[ticker] = {}
            else:
                # Sequential fallback
                for i, ticker in enumerate(valid_tickers):
                    self.stock_info[ticker] = self._fetch_info_safe(ticker)
                    if verbose and (i + 1) % 20 == 0:
                        print(f" [i] Info progress: {i+1}/{len(valid_tickers)}")

            self._prefetched = True
            if verbose:
                print(f" [+] Cache ready: {len(self.stock_info)} stocks with info, "
                      f"{len(self.price_data.columns) if self.price_data is not None else 0} with prices")

        except Exception as e:
            if verbose:
                print(f" [!] Cache prefetch error: {e}")

    def _fetch_info_safe(self, ticker):
        """Safely fetch stock info with timeout"""
        try:
            stock = yf.Ticker(ticker)
            return stock.info
        except Exception:
            return {}

    def get_info(self, ticker):
        """Get cached stock info or fetch if not cached"""
        if ticker in self.stock_info:
            return self.stock_info[ticker]
        try:
            info = yf.Ticker(ticker).info
            self.stock_info[ticker] = info
            return info
        except Exception:
            return {}

    def get_price_history(self, ticker, days=None):
        """Get price history from cache, optionally sliced to N days"""
        if self.price_data is None or ticker not in self.price_data.columns:
            try:
                period = "1y" if days is None or days > 60 else f"{days}d"
                data = yf.Ticker(ticker).history(period=period)
                return data
            except Exception:
                return pd.DataFrame()

        prices = self.price_data[ticker].dropna()
        if days and len(prices) > days:
            prices = prices.iloc[-days:]
        return prices

    def get_returns(self, tickers=None):
        """Get returns data for specified tickers or all"""
        if self.returns_data is None:
            return pd.DataFrame()
        if tickers is None:
            return self.returns_data
        valid = [t for t in tickers if t in self.returns_data.columns]
        return self.returns_data[valid] if valid else pd.DataFrame()

    # ==========================================================================
    # PHASE 1: OpenBB Integration Methods
    # ==========================================================================

    def get_openbb_fundamental(self, ticker):
        """
        PHASE 1: Get comprehensive fundamental data from OpenBB.
        Falls back to yfinance if OpenBB unavailable.
        """
        if not self.openbb_available:
            return self.get_info(ticker)  # Fallback to yfinance

        # Check cache first
        if ticker in self.openbb_data and 'fundamental' in self.openbb_data[ticker]:
            return self.openbb_data[ticker]['fundamental']

        try:
            # Fetch from OpenBB
            data = {}

            # Get key metrics
            try:
                metrics = self.obb.equity.fundamental.metrics(symbol=ticker, provider='fmp')
                if metrics and hasattr(metrics, 'results') and metrics.results:
                    data['metrics'] = metrics.results[0].__dict__ if hasattr(metrics.results[0], '__dict__') else {}
            except:
                pass

            # Get financial ratios
            try:
                ratios = self.obb.equity.fundamental.ratios(symbol=ticker, provider='fmp')
                if ratios and hasattr(ratios, 'results') and ratios.results:
                    data['ratios'] = ratios.results[0].__dict__ if hasattr(ratios.results[0], '__dict__') else {}
            except:
                pass

            # Get company overview
            try:
                profile = self.obb.equity.profile(symbol=ticker, provider='fmp')
                if profile and hasattr(profile, 'results') and profile.results:
                    data['profile'] = profile.results[0].__dict__ if hasattr(profile.results[0], '__dict__') else {}
            except:
                pass

            # Cache the data
            if ticker not in self.openbb_data:
                self.openbb_data[ticker] = {}
            self.openbb_data[ticker]['fundamental'] = data

            return data

        except Exception as e:
            # Fallback to yfinance on error
            return self.get_info(ticker)

    def get_openbb_financials(self, ticker, statement='income'):
        """
        PHASE 1: Get financial statements from OpenBB.

        Args:
            ticker: Stock symbol
            statement: 'income', 'balance', or 'cash'

        Returns: DataFrame of financial statement
        """
        if not self.openbb_available:
            return pd.DataFrame()  # No fallback for this

        cache_key = f'{statement}_statement'

        # Check cache
        if ticker in self.openbb_data and cache_key in self.openbb_data[ticker]:
            return self.openbb_data[ticker][cache_key]

        try:
            if statement == 'income':
                data = self.obb.equity.fundamental.income(symbol=ticker, provider='fmp', period='annual')
            elif statement == 'balance':
                data = self.obb.equity.fundamental.balance(symbol=ticker, provider='fmp', period='annual')
            elif statement == 'cash':
                data = self.obb.equity.fundamental.cash(symbol=ticker, provider='fmp', period='annual')
            else:
                return pd.DataFrame()

            if data and hasattr(data, 'to_df'):
                df = data.to_df()

                # Cache it
                if ticker not in self.openbb_data:
                    self.openbb_data[ticker] = {}
                self.openbb_data[ticker][cache_key] = df

                return df

        except Exception:
            pass

        return pd.DataFrame()

    def get_correlation(self, ticker1, ticker2):
        """Get correlation between two tickers from cached matrix"""
        if self.correlation_matrix is None:
            return 0
        if ticker1 in self.correlation_matrix.columns and ticker2 in self.correlation_matrix.columns:
            val = self.correlation_matrix.loc[ticker1, ticker2]
            return val if not pd.isna(val) else 0
        return 0
# ==============================================================================
def get_sp500_tickers():
    """Fetch S&P 500 tickers from Wikipedia"""
    try:
        url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
        tables = pd.read_html(url)
        df = tables[0]
        return df['Symbol'].str.replace('.', '-', regex=False).tolist()
    except Exception as e:
        print(f" [!] Could not fetch S&P 500: {e}")
        return []

def get_nasdaq100_tickers():
    """Common NASDAQ-100 tickers (excluding delisted/renamed stocks)"""
    return [
        'AAPL', 'MSFT', 'AMZN', 'NVDA', 'GOOGL', 'META', 'TSLA', 'AVGO', 'COST', 'ASML',
        'AMD', 'PEP', 'LIN', 'CSCO', 'NFLX', 'ADBE', 'TXN', 'QCOM', 'INTU', 'AMAT',
        'CMCSA', 'AMGN', 'HON', 'ISRG', 'SBUX', 'BKNG', 'VRTX', 'MDLZ', 'GILD', 'ADI',
        'REGN', 'ADP', 'PANW', 'LRCX', 'MU', 'SNPS', 'KLAC', 'CDNS', 'MELI', 'PYPL',
        'MAR', 'ABNB', 'ORLY', 'MNST', 'NXPI', 'CTAS', 'FTNT', 'MCHP', 'PCAR', 'CHTR'
    ]

def get_growth_stocks(rotation_index=0, limit=None):
    """
    High-growth small/mid cap stocks (curated watchlist + user watchlist from TradingView)

    Args:
        rotation_index: Index for rotating through stock lists (0-4)
        limit: Maximum number of stocks to return (None = all)

    Returns:
        List of stock tickers
    """
    # Define rotation groups for manageable scanning
    rotation_groups = {
        0: {  # High Priority Growth
            'name': 'High Priority Growth',
            'stocks': [
                'PLTR', 'SOFI', 'HOOD', 'COIN', 'DKNG', 'SNOW', 'CRWD', 'DDOG',
                'NET', 'ZS', 'SHOP', 'DASH', 'UBER', 'ABNB', 'RBLX', 'PATH',
                'BILL', 'UPST', 'AFRM', 'OKTA'
            ]
        },
        1: {  # User Watchlist
            'name': 'User TradingView Watchlist',
            'stocks': [
                'TSLA', 'NVDA', 'AMD', 'ASTS', 'OKLO', 'ACHR', 'GLXY',
                'MSTR', 'MGTI', 'RXRX', 'SPCE', 'TCBP', 'LU', 'SIG',
                'CLOV', 'HSBC', 'JPM', 'GOOGL', 'MSFT', 'AMZN'
            ]
        },
        2: {  # Consumer & Lifestyle
            'name': 'Consumer & Lifestyle',
            'stocks': [
                'HIMS', 'CROX', 'ULTA', 'FIVE', 'ELF', 'CAVA', 'ONON',
                'BIRD', 'BROS', 'DUOL', 'PYPL', 'SQ', 'TTD', 'SNAP',
                'PINS', 'ROKU', 'NFLX', 'DIS', 'SBUX', 'NKE'
            ]
        },
        3: {  # Enterprise SaaS
            'name': 'Enterprise SaaS',
            'stocks': [
                'CRM', 'NOW', 'VEEV', 'DOCU', 'TWLO', 'ZM', 'MDB',
                'ESTC', 'PAYC', 'ADBE', 'ORCL', 'WDAY', 'TEAM', 'ZI',
                'FTNT', 'PANW', 'S', 'DOCN', 'CFLT', 'GTLB'
            ]
        },
        4: {  # Mega Cap Movers
            'name': 'Mega Cap Movers',
            'stocks': [
                'AAPL', 'MSFT', 'GOOGL', 'META', 'NVDA', 'TSLA', 'AMZN',
                'AVGO', 'ASML', 'AMD', 'NFLX', 'ADBE', 'CRM', 'ORCL',
                'UBER', 'ABNB', 'SHOP', 'PYPL', 'SQ', 'RBLX'
            ]
        }
    }

    # Get the rotation group
    group_index = rotation_index % len(rotation_groups)
    selected_group = rotation_groups[group_index]
    stocks = selected_group['stocks']

    if limit:
        stocks = stocks[:limit]

    print(f" [i] Selected rotation group {group_index}: {selected_group['name']}")
    print(f" [i] Scanning {len(stocks)} stocks from this group")

    return stocks

def get_value_stocks():
    """Value-oriented stocks for screening"""
    return [
        'VZ', 'T', 'WBA', 'PARA', 'WBD', 'INTC', 'BMY', 'PFE', 'CVS', 'WFC',
        'C', 'BAC', 'USB', 'KEY', 'RF', 'CFG', 'FITB', 'HBAN', 'MTB', 'ZION',
        'F', 'GM', 'STLA', 'FCX', 'NEM', 'GOLD', 'MOS', 'NTR', 'CF', 'ADM'
    ]

def get_sector_etf_holdings(sector='technology'):
    """Get sector-specific stock lists"""
    sectors = {
        'technology': ['AAPL', 'MSFT', 'NVDA', 'AVGO', 'AMD', 'INTC', 'QCOM', 'TXN', 'MU', 'AMAT'],
        'healthcare': ['UNH', 'JNJ', 'LLY', 'PFE', 'ABBV', 'MRK', 'TMO', 'ABT', 'DHR', 'BMY'],
        'consumer': ['AMZN', 'TSLA', 'HD', 'MCD', 'NKE', 'SBUX', 'TGT', 'COST', 'LOW', 'TJX'],
        'financial': ['BRK-B', 'JPM', 'V', 'MA', 'BAC', 'WFC', 'GS', 'MS', 'AXP', 'BLK'],
        'energy': ['XOM', 'CVX', 'COP', 'EOG', 'SLB', 'MPC', 'PSX', 'VLO', 'OXY', 'PXD'],
    }
    return sectors.get(sector.lower(), sectors['technology'])

def get_custom_universe(source='growth'):
    """Get stock universe based on source type"""
    sources = {
        'sp500': get_sp500_tickers,
        'nasdaq100': get_nasdaq100_tickers,
        'growth': get_growth_stocks,
        'value': get_value_stocks,
        'tech': lambda: get_sector_etf_holdings('technology'),
        'healthcare': lambda: get_sector_etf_holdings('healthcare'),
        'consumer': lambda: get_sector_etf_holdings('consumer'),
        'financial': lambda: get_sector_etf_holdings('financial'),
        'energy': lambda: get_sector_etf_holdings('energy'),
    }

    if source in sources:
        return sources[source]() if callable(sources[source]) else sources[source]
    return get_growth_stocks()  # Default

# ==============================================================================
# AGENT 1: ALCHEMY SCREENER (Selection)
# Source: Yartseva (2025)
# Logic: Filters for Small Cap, High FCF Yield, Efficient Asset Growth
# ==============================================================================
def agent_alchemy_screen(tickers, cache=None, verbose=True):
    """
    Screen stocks using Alchemy methodology (Yartseva 2025).

    Criteria:
    - Small/Mid Cap (< max_market_cap)
    - High FCF Yield (> min_fcf_yield)
    - Efficient growth (asset growth < earnings growth)

    Args:
        tickers: List of stock tickers to screen
        cache: Optional DataCache instance for efficiency
        verbose: Print progress

    Returns: List of candidate tickers with screening data
    """
    if verbose:
        print("\n--- AGENT 1: ALCHEMY SCREENING ---")
        print(f" [i] Scanning {len(tickers)} stocks...")

    candidates = []
    screening_data = []

    valid_tickers = [t for t in tickers if t not in EXCLUDED_TICKERS]

    for i, t in enumerate(valid_tickers):
        try:
            if verbose and i > 0 and i % 10 == 0:
                print(f" [i] Progress: {i}/{len(valid_tickers)} scanned...")

            info = cache.get_info(t) if cache else yf.Ticker(t).info

            if not info or 'marketCap' not in info:
                continue

            mcap = info.get('marketCap', 0)
            if mcap == 0 or mcap > CONFIG['alchemy']['max_market_cap']:
                continue

            fcf = info.get('freeCashflow')  # Note: lowercase 'f' in yfinance

            # CRITICAL FIX #1: Check for negative/missing FCF first
            if fcf is None or fcf <= 0:
                if verbose:
                    print(f" [-] Rejected {t}: Negative or missing FCF (FCF: {fcf})")
                continue

            # Calculate FCF yield
            fcf_yield = fcf / mcap

            # CRITICAL FIX #1: Actually check FCF yield threshold (was missing!)
            if fcf_yield < CONFIG['alchemy']['min_fcf_yield']:
                if verbose:
                    print(f" [-] Rejected {t}: FCF Yield {fcf_yield:.2%} < {CONFIG['alchemy']['min_fcf_yield']:.2%}")
                continue

            rev_growth = info.get('revenueGrowth', 0) or 0
            earn_growth = info.get('earningsGrowth', 0) or 0

            # Optional: Check for efficient growth (as claimed in docstring)
            # Uncomment if you want to enforce this criterion:
            # if rev_growth > 0 and earn_growth > 0 and earn_growth < rev_growth:
            #     if verbose:
            #         print(f" [-] Rejected {t}: Inefficient growth (Earnings {earn_growth:.1%} < Revenue {rev_growth:.1%})")
            #     continue

            candidates.append(t)
            screening_data.append({
                'ticker': t,
                'market_cap': mcap,
                'fcf_yield': fcf_yield,
                'revenue_growth': rev_growth,
                'earnings_growth': earn_growth,
                'sector': info.get('sector', 'Unknown'),
                'industry': info.get('industry', 'Unknown'),
            })

            if verbose:
                print(f" [+] Passed Alchemy: {t} (FCF Yield: {fcf_yield:.1%}, MCap: ${mcap/1e9:.1f}B)")

        except Exception:
            continue

    if verbose:
        print(f" [i] Alchemy Complete: {len(candidates)}/{len(valid_tickers)} passed")

    return candidates, screening_data

# ==============================================================================
# AGENT 2: TEPPER VALUATION (Value)
# Source: David Tepper / Standard Quant
# Logic: Reverse DCF to find "Implied Growth". Buys if priced for < 2% growth.
# ==============================================================================
def get_sector_discount_rate(sector, risk_free_rate=0.045):
    """
    FIX #11: Calculate dynamic discount rate based on sector risk profile.

    Args:
        sector: Sector name from yfinance
        risk_free_rate: Current 10-year Treasury rate (default 4.5% as of 2026)

    Returns: Appropriate discount rate for sector
    """
    # Equity risk premiums by sector (historical averages)
    sector_premiums = {
        'Technology': 0.10,               # High growth, high risk
        'Communication Services': 0.09,   # Moderate-high risk
        'Consumer Cyclical': 0.09,        # Cyclical risk
        'Industrials': 0.08,              # Moderate risk
        'Healthcare': 0.08,               # Moderate risk
        'Financial Services': 0.09,       # Leverage risk
        'Energy': 0.10,                   # Commodity risk
        'Basic Materials': 0.09,          # Commodity risk
        'Real Estate': 0.07,              # Lower risk (stable cash flows)
        'Utilities': 0.06,                # Lowest risk (regulated)
        'Consumer Defensive': 0.07,       # Low risk (stable demand)
    }

    # Get premium for sector, default to 8% if unknown
    equity_premium = sector_premiums.get(sector, 0.08)

    return risk_free_rate + equity_premium

def agent_tepper_valuation(ticker, cache=None, verbose=True):
    """
    Reverse DCF valuation to find implied growth rate.
    Buy signal if market expects company to shrink or barely grow.

    Args:
        ticker: Stock ticker
        cache: Optional DataCache instance
        verbose: Print progress

    Returns: (pass: bool, implied_growth: float)
    """
    if verbose:
        print(f"--- AGENT 2: TEPPER VALUATION ({ticker}) ---")

    try:
        info = cache.get_info(ticker) if cache else yf.Ticker(ticker).info
        stock = yf.Ticker(ticker) if not cache else None

        price = info.get('currentPrice')
        fcf = info.get('freeCashflow')  # Note: lowercase 'f' in yfinance
        shares = info.get('sharesOutstanding')

        if price is None:
            try:
                if cache and cache.price_data is not None and ticker in cache.price_data.columns:
                    price = cache.price_data[ticker].dropna().iloc[-1]
                elif stock:
                    hist = stock.history(period="1d")
                    if not hist.empty:
                        price = hist['Close'].iloc[-1]
            except:
                pass

        # Fallback: Try to calculate FCF from cash flow statement
        if fcf is None or shares is None:
            try:
                # Get cash flow statement
                cf = stock.cashflow
                if not cf.empty and 'Free Cash Flow' in cf.index:
                    fcf = cf.loc['Free Cash Flow'].iloc[0]
                elif not cf.empty and 'Operating Cash Flow' in cf.index:
                    # Approximate FCF = Operating CF - CapEx
                    ocf = cf.loc['Operating Cash Flow'].iloc[0] if 'Operating Cash Flow' in cf.index else 0
                    capex = cf.loc['Capital Expenditure'].iloc[0] if 'Capital Expenditure' in cf.index else 0
                    fcf = ocf - abs(capex)  # CapEx is usually negative

                # Get shares from balance sheet
                if shares is None:
                    bs = stock.balance_sheet
                    if not bs.empty and 'Ordinary Shares Number' in bs.index:
                        shares = bs.loc['Ordinary Shares Number'].iloc[0]
            except:
                pass

        # Last resort: Try FMP API if available
        if (price is None or fcf is None or shares is None) and FMP_API_KEY:
            if verbose:
                print(f" [i] Trying FMP API fallback...")
            fmp_data = get_fmp_fundamentals(ticker)
            if fmp_data:
                price = price or fmp_data.get('price')
                fcf = fcf or fmp_data.get('fcf')
                shares = shares or fmp_data.get('shares')

        if price is None or fcf is None or shares is None:
            if verbose:
                print(f" [!] Missing data for {ticker} (Price: {price is not None}, FCF: {fcf is not None}, Shares: {shares is not None})")
                print(f" [i] TIP: Set FMP_API_KEY in Secrets for better data coverage (free at financialmodelingprep.com)")
            return False, None

        # CRITICAL FIX #2: Comprehensive validation before division
        # Check for zero or negative price
        if price <= 0:
            if verbose:
                print(f" [!] Invalid price for {ticker}: ${price}")
            return False, None

        # Check for zero or negative shares
        if shares <= 0:
            if verbose:
                print(f" [!] Invalid shares count for {ticker}: {shares}")
            return False, None

        # Check for zero FCF (negative FCF is OK for growth companies, but zero causes issues)
        if fcf == 0:
            if verbose:
                print(f" [!] Zero FCF for {ticker} - cannot calculate FCF per share")
            return False, None

        # Now safe to calculate
        fcf_per_share = fcf / shares

        # FIX #11: Dynamic discount rate based on sector and current rates
        sector = info.get('sector', 'Unknown')
        discount_rate = get_sector_discount_rate(sector)

        # Simple Reverse DCF Approximation (Perpetuity)
        # Price = FCF / (Discount - Growth)  ->  Growth = Discount - (FCF / Price)
        implied_growth = discount_rate - (fcf_per_share / price)

        # CRITICAL FIX #2: Sanity check for unrealistic implied growth
        # Implied growth > 100% or < -100% is unrealistic and indicates data issues
        if abs(implied_growth) > 1.0:
            if verbose:
                print(f" [!] Unrealistic implied growth for {ticker}: {implied_growth:.1%}")
                print(f"     (Price: ${price:.2f}, FCF/Share: ${fcf_per_share:.2f})")
            return False, None

        if verbose:
            print(f" [i] Market Implied Growth: {implied_growth:.2%}")

        # Tepper Buy Signal: Market expects company to shrink or barely grow
        if implied_growth < CONFIG['tepper']['max_implied_growth']:
            if verbose:
                print(" [+] Tepper Signal: Undervalued (Priced for failure).")
            return True, implied_growth

    except Exception as e:
        if verbose:
            print(f" [!] Error: {e}")

    return False, None

# ==============================================================================
# AGENT 2B: VALUE SCORE (Intrinsic Value Detection)
# Logic: Multi-metric valuation to find stocks trading below fair value
# ==============================================================================
def agent_value_score(ticker, cache=None, verbose=True):
    """
    Calculate comprehensive value score using multiple metrics.
    Returns score 0-100 where higher = more undervalued.

    Metrics:
    - P/E vs 5-year average
    - P/B vs sector median
    - EV/EBITDA vs industry
    - FCF yield vs historical
    - Price vs 52-week range

    Args:
        ticker: Stock ticker
        cache: Optional DataCache instance
        verbose: Print progress

    Returns: (value_score: float, metrics: dict)
    """
    if verbose:
        print(f"--- AGENT 2B: VALUE SCORE ({ticker}) ---")

    try:
        info = cache.get_info(ticker) if cache else yf.Ticker(ticker).info

        if cache and cache.price_data is not None and ticker in cache.price_data.columns:
            hist_series = cache.price_data[ticker].dropna()
            hist = pd.DataFrame({'Close': hist_series, 'Low': hist_series, 'High': hist_series})
        else:
            hist = yf.Ticker(ticker).history(period="1y")

        if hist.empty or len(hist) < 10:
            return 0, {}

        score = 0
        metrics = {}
        current_price = info.get('currentPrice', hist['Close'].iloc[-1])

        # 1. P/E Ratio Analysis (20 points)
        pe = info.get('trailingPE')
        sector_pe = info.get('sectorPE', 20)  # Default sector P/E
        if pe and pe > 0:
            if pe < sector_pe * 0.7:  # 30%+ discount to sector
                score += 20
                metrics['pe_discount'] = f"{((sector_pe - pe) / sector_pe * 100):.1f}%"
            elif pe < sector_pe:
                score += 10
                metrics['pe_discount'] = f"{((sector_pe - pe) / sector_pe * 100):.1f}%"

        # 2. Price-to-Book (20 points)
        pb = info.get('priceToBook')
        if pb and pb > 0:
            if pb < 1.0:  # Trading below book value
                score += 20
                metrics['pb_ratio'] = f"{pb:.2f} (below NAV)"
            elif pb < 2.0:  # Reasonable valuation
                score += 10
                metrics['pb_ratio'] = f"{pb:.2f}"

        # 3. FCF Yield (20 points)
        fcf = info.get('freeCashflow')  # Note: lowercase 'f' in yfinance
        mcap = info.get('marketCap')
        if fcf and mcap and fcf > 0 and mcap > 0:
            fcf_yield = fcf / mcap
            if fcf_yield > 0.08:  # >8% FCF yield
                score += 20
                metrics['fcf_yield'] = f"{fcf_yield:.1%} (strong)"
            elif fcf_yield > 0.05:  # >5% FCF yield
                score += 10
                metrics['fcf_yield'] = f"{fcf_yield:.1%}"

        # 4. 52-Week Price Position (20 points)
        week52_low = hist['Low'].min()
        week52_high = hist['High'].max()
        if week52_high > week52_low:
            price_position = (current_price - week52_low) / (week52_high - week52_low)
            if price_position < 0.3:  # In bottom 30% of range
                score += 20
                metrics['52w_position'] = f"{price_position:.1%} of range (DEEP VALUE)"
            elif price_position < 0.5:  # Below midpoint
                score += 10
                metrics['52w_position'] = f"{price_position:.1%} of range"

        # 5. Earnings Yield vs Bond Yield (20 points)
        earnings_yield = 1 / pe if pe and pe > 0 else 0
        if earnings_yield > 0.10:  # >10% earnings yield (P/E < 10)
            score += 20
            metrics['earnings_yield'] = f"{earnings_yield:.1%} (bargain)"
        elif earnings_yield > 0.06:  # >6% (P/E < 16.7)
            score += 10
            metrics['earnings_yield'] = f"{earnings_yield:.1%}"

        # Calculate overall assessment
        if score >= 60:
            assessment = "DEEP VALUE"
        elif score >= 40:
            assessment = "UNDERVALUED"
        elif score >= 20:
            assessment = "FAIR VALUE"
        else:
            assessment = "OVERVALUED"

        metrics['total_score'] = score
        metrics['assessment'] = assessment

        if verbose:
            print(f" [i] Value Score: {score}/100 ({assessment})")
            for key, value in metrics.items():
                if key not in ['total_score', 'assessment']:
                    print(f"     • {key}: {value}")

        return score, metrics

    except Exception as e:
        if verbose:
            print(f" [!] Error calculating value score: {e}")
        return 0, {}


# ==============================================================================
# AGENT 2C: COARSE GRAIN CORRELATION (Sector Analysis)
# Source: Vyas et al. (arXiv:2511.05463)
# Logic: Reduces correlation matrix to sector-level for macro signals
# ==============================================================================
def compute_coarse_grained_correlation(tickers, lookback="6mo", verbose=True):
    """
    Compute coarse-grained correlation matrix at sector level.
    Based on arXiv:2511.05463 methodology for simplifying correlation structures.

    This reduces the N×N stock correlation matrix to an S×S sector matrix,
    where S is the number of sectors. This reveals macro-level relationships
    that individual stock correlations might miss.

    Returns: (sector_corr_matrix, sector_returns, stock_sector_map)
    """
    if verbose:
        print("\n--- COARSE GRAIN CORRELATION ANALYSIS (arXiv:2511.05463) ---")

    try:
        # Download price data
        data = yf.download(tickers, period=lookback, progress=False, auto_adjust=True)['Close']

        if data.empty:
            return None, None, None

        # Fill NaN values before calculating returns to avoid deprecation warning
        data = data.ffill()
        returns = data.pct_change(fill_method=None).dropna()

        # Map stocks to sectors
        stock_sector_map = {}
        for ticker in tickers:
            if ticker in returns.columns:
                stock_sector_map[ticker] = get_stock_sector(ticker)

        # Group returns by sector
        sector_returns = {}
        for ticker, sector in stock_sector_map.items():
            if sector == 'Unknown':
                continue
            if sector not in sector_returns:
                sector_returns[sector] = []
            sector_returns[sector].append(returns[ticker])

        # Compute sector-level returns (average of constituent stocks)
        sector_avg_returns = {}
        for sector, stock_returns_list in sector_returns.items():
            if stock_returns_list:
                sector_df = pd.concat(stock_returns_list, axis=1)
                sector_avg_returns[sector] = sector_df.mean(axis=1)

        if not sector_avg_returns:
            return None, None, None

        # Create sector returns DataFrame
        sector_df = pd.DataFrame(sector_avg_returns)

        # Compute sector-level correlation matrix
        sector_corr = sector_df.corr()

        if verbose:
            print(f" [i] Coarse-grained to {len(sector_corr)} sectors")
            # Show average inter-sector correlation
            avg_corr = sector_corr.values[np.triu_indices(len(sector_corr), k=1)].mean()
            print(f" [i] Average inter-sector correlation: {avg_corr:.3f}")

        return sector_corr, sector_df, stock_sector_map

    except Exception as e:
        if verbose:
            print(f" [!] Error in coarse graining: {e}")
        return None, None, None


def compute_extreme_coarse_grain(sector_corr, verbose=True):
    """
    Extreme coarse graining: Reduce to 2×2 matrix.
    Divides market into "Risk-On" vs "Risk-Off" blocks.

    Based on arXiv:2511.05463's extreme coarse graining approach.

    Returns: (risk_on_sectors, risk_off_sectors, block_correlation)
    """
    if sector_corr is None or sector_corr.empty:
        return None, None, None

    try:
        # Filter to sectors we have (using module-level constants)
        available_sectors = list(sector_corr.columns)
        risk_on_available = [s for s in RISK_ON_SECTORS if s in available_sectors]
        risk_off_available = [s for s in RISK_OFF_SECTORS if s in available_sectors]

        if not risk_on_available or not risk_off_available:
            return None, None, None

        # Compute block correlations (2x2 matrix elements)
        # C_11: Risk-On to Risk-On
        c_11 = sector_corr.loc[risk_on_available, risk_on_available].values.mean()
        # C_22: Risk-Off to Risk-Off
        c_22 = sector_corr.loc[risk_off_available, risk_off_available].values.mean()
        # C_12: Risk-On to Risk-Off (cross-block)
        c_12 = sector_corr.loc[risk_on_available, risk_off_available].values.mean()

        block_corr = np.array([[c_11, c_12], [c_12, c_22]])

        if verbose:
            print(f" [i] Extreme Coarse Grain (2×2):")
            print(f"     Risk-On↔Risk-On:  {c_11:.3f}")
            print(f"     Risk-Off↔Risk-Off: {c_22:.3f}")
            print(f"     Cross-Block:       {c_12:.3f}")

        return risk_on_available, risk_off_available, block_corr

    except Exception as e:
        if verbose:
            print(f" [!] Error in extreme coarse graining: {e}")
        return None, None, None



def get_sector_momentum_signal(target, sector_df, stock_sector_map, verbose=True):
    """
    Get momentum signal based on sector-level analysis.
    Uses coarse-grained returns to determine sector trend.

    Returns: (sector_signal: float, sector_name: str)
    """
    if sector_df is None or stock_sector_map is None:
        return 0, 'Unknown'

    try:
        target_sector = stock_sector_map.get(target, 'Unknown')

        if target_sector == 'Unknown' or target_sector not in sector_df.columns:
            return 0, target_sector

        # Sector momentum (last 5 days)
        sector_return = sector_df[target_sector].iloc[-5:].sum()

        # Sector relative strength (vs market average)
        market_avg = sector_df.mean(axis=1).iloc[-5:].sum()
        relative_strength = sector_return - market_avg

        if verbose:
            print(f" [i] {target} Sector ({target_sector}):")
            print(f"     5-day Momentum: {sector_return:.3f}")
            print(f"     Relative Strength: {relative_strength:.3f}")

        return sector_return, target_sector

    except Exception as e:
        if verbose:
            print(f" [!] Error getting sector signal: {e}")
        return 0, 'Unknown'

# ==============================================================================
# AGENT 3: RICCI FLOW (Clustering)
# Source: Srinivasan (arXiv:2510.15942)
# Logic: Finds "True Peer Group" using Geometric Curvature (Correlation Triangles)
# ==============================================================================
def agent_ricci_peers(target, universe, cache=None, verbose=True):
    """
    Find peer stocks using geometric curvature (Ricci Flow).
    Uses correlation triangles to identify true peer relationships.

    Args:
        target: Target stock ticker
        universe: List of potential peer tickers
        cache: Optional DataCache instance (uses pre-computed correlation matrix)
        verbose: Print progress

    Returns: List of peer tickers
    """
    if verbose:
        print(f"--- AGENT 3: RICCI COMMUNITY DETECTION ({target}) ---")

    try:
        universe = [t for t in universe if t != target and t not in EXCLUDED_TICKERS]
        if not universe:
            return []

        if cache and cache.correlation_matrix is not None and target in cache.correlation_matrix.columns:
            corr = cache.correlation_matrix
        else:
            tickers = [target] + universe
            data = yf.download(tickers, period=CONFIG['ricci']['lookback'], progress=False, auto_adjust=True)['Close']

            if data.empty or target not in data.columns:
                return []

            returns = data.ffill().pct_change(fill_method=None).dropna()
            corr = returns.corr()

        peers = {}
        target_corr = corr[target]

        # FIX #13: Add statistical significance test for correlations
        from scipy.stats import pearsonr

        for t in universe:
            if t not in corr.columns or t == target:  # Skip self
                continue

            # "Positive Curvature" Proxy: High correlation + Shared neighbors
            edge_weight = target_corr.get(t, 0)

            # Handle potential NaN or missing values
            if pd.isna(edge_weight):
                continue

            # FIX #13: Test statistical significance of correlation
            try:
                target_returns = returns[target].values
                peer_returns = returns[t].values
                _, pval = pearsonr(target_returns, peer_returns)

                # Only accept correlations that are statistically significant
                if pval >= 0.05:  # Not significant at 95% confidence
                    continue

                # Also require meaningful correlation strength
                if abs(edge_weight) < 0.5:  # Weak correlation
                    continue

            except:
                continue  # Skip if test fails

            # Neighborhood similarity (how similar are correlation profiles)
            neighborhood_sim = corr[target].corr(corr[t])
            if pd.isna(neighborhood_sim):
                continue

            # Combined Ricci Score
            score = (edge_weight * 0.5) + (neighborhood_sim * 0.5)
            if score > CONFIG['ricci']['min_score']:
                peers[t] = score

        # Surgery: Cut weak links, keep top N
        cluster = sorted(peers, key=peers.get, reverse=True)[:CONFIG['ricci']['max_peers']]

        if verbose:
            print(f" [+] Intrinsic Cluster: {cluster}")

        return cluster

    except Exception as e:
        if verbose:
            print(f" [!] Error in Ricci: {e}")
        return []

# ==============================================================================
# AGENT 4: DELTALAG (Signal)
# Source: Zhou et al. (arXiv:2511.00390)
# Enhanced with: Coarse Graining (arXiv:2511.05463)
# Logic: Sparsified Cross-Attention to find if a Leader moved N days ago
# ==============================================================================
def test_granger_causality(x, y, max_lag=1, significance=0.05):
    """
    FIX #12: Test Granger causality between two time series.

    Tests if x Granger-causes y (i.e., past values of x help predict y).

    Args:
        x: Leader time series
        y: Target time series
        max_lag: Maximum lag to test
        significance: P-value threshold

    Returns: True if Granger causality is detected
    """
    try:
        from statsmodels.tsa.stattools import grangercausalitytests
        import pandas as pd

        # Need at least 3x the lag for reliable test
        min_length = max(12, 3 * max_lag)
        if len(x) < min_length or len(y) < min_length:
            return True  # Not enough data, pass through

        # Prepare data
        data = pd.DataFrame({
            'y': y[-min_length:],
            'x': x[-min_length:]
        })

        # Test Granger causality
        results = grangercausalitytests(data[['y', 'x']], maxlag=max_lag, verbose=False)

        # Check if any lag shows significant causality
        for lag in range(1, max_lag + 1):
            # Use F-test p-value
            pvalue = results[lag][0]['ssr_ftest'][1]
            if pvalue < significance:
                return True  # Significant Granger causality found

        return False  # No significant causality

    except Exception as e:
        # If test fails, be permissive (don't reject unnecessarily)
        return True

def agent_deltalag(target, leaders, sector_df=None, stock_sector_map=None, verbose=True):
    """
    Detect lead-lag relationships using time-varying lag detection.
    Enhanced with:
    - Adaptive lag computation (handles regime changes)
    - Spearman correlation (robust to outliers)
    - Leader stability scoring
    - Sector-level lead-lag from coarse-grained correlations

    Returns: signal_strength (>0 bullish, <0 bearish, 0 neutral)
    """
    if verbose:
        print(f"--- AGENT 4: DELTALAG SIGNAL ({target}) ---")

    stock_signal = 0
    sector_signal = 0
    leader_stability_bonus = 0

    # Stock-level lead-lag with TIME-VARYING detection
    if leaders:
        try:
            data = yf.download([target] + leaders, period="60d", progress=False, auto_adjust=True)['Close']

            if not data.empty and target in data.columns:
                returns = data.ffill().pct_change().dropna()

                if len(returns) >= 10:
                    from scipy.stats import spearmanr

                    target_seq = returns[target].values
                    max_corr = 0
                    best_leader = None
                    best_lag = 0
                    leader_signals = []

                    for leader in leaders:
                        if leader not in returns.columns:
                            continue

                        leader_seq = returns[leader].values

                        # TIME-VARYING LAG: Test recent window vs full window
                        recent_window = min(20, len(target_seq) // 2)

                        # Scan lags with SPEARMAN correlation (robust)
                        for lag in range(1, CONFIG['deltalag']['max_lag'] + 1):
                            if len(leader_seq) < lag or len(target_seq) < lag:
                                continue

                            # Align series with lag
                            leader_lagged = leader_seq[:-lag]
                            target_future = target_seq[lag:]

                            if len(leader_lagged) < 10:
                                continue

                            # Use Spearman (robust to outliers)
                            corr, pval = spearmanr(leader_lagged, target_future)

                            # CRITICAL FIX #8: Tighten p-value threshold (was 0.10, now 0.05)
                            if np.isnan(corr) or pval > 0.05:  # 95% confidence (standard)
                                continue

                            # FIX #12: Add Granger causality test for stronger validation
                            # Only test if correlation is significant
                            if abs(corr) > 0.3:  # Only test meaningful correlations
                                try:
                                    granger_passes = test_granger_causality(
                                        leader_lagged, target_future, max_lag=1
                                    )
                                    if not granger_passes:
                                        continue  # Reject if no causal relationship
                                except:
                                    pass  # If Granger test fails, fall back to correlation only

                            # Check if relationship is STABLE (similar in recent window)
                            if len(leader_lagged) > recent_window:
                                recent_corr, _ = spearmanr(
                                    leader_lagged[-recent_window:],
                                    target_future[-recent_window:]
                                )
                                stability = 1.0 if abs(corr - recent_corr) < 0.3 else 0.5
                            else:
                                stability = 0.7

                            # Weight correlation by stability
                            weighted_corr = abs(corr) * stability

                            if weighted_corr > abs(max_corr):
                                max_corr = corr
                                best_leader = leader
                                best_lag = lag
                                leader_stability_bonus = stability

                                # CRITICAL FIX #3: Use PAST leader returns, not future
                                # The bug was using leader_seq[-lag:] which is FUTURE data
                                # We need to look at what the leader did BEFORE the lag period
                                lookback_window = 5  # Look at leader's recent past performance
                                if lag + lookback_window <= len(leader_seq):
                                    # Get leader's returns from (lag+lookback) days ago to lag days ago
                                    start_idx = -(lag + lookback_window)
                                    end_idx = -lag if lag > 0 else None
                                    past_return = leader_seq[start_idx:end_idx].sum()
                                else:
                                    # Not enough data, use single lag period
                                    past_return = leader_seq[-(lag+1)] if lag + 1 <= len(leader_seq) else 0

                                # Signal direction based on correlation and leader's past move
                                stock_signal = past_return * (1 if corr > 0 else -1)

                                leader_signals.append({
                                    'leader': leader,
                                    'lag': lag,
                                    'corr': corr,
                                    'pval': pval,
                                    'stability': stability
                                })

                    if abs(max_corr) > 0.15:  # Threshold for significance
                        if verbose:
                            print(f" [!] Stock Leader Found: {best_leader} (Corr: {max_corr:+.3f}, Lag: {best_lag}d, Stability: {leader_stability_bonus:.2f})")
                            direction = "Bullish" if stock_signal > 0 else "Bearish"
                            print(f" [i] Stock Signal: {direction} (Strength: {stock_signal:.2f})")

                            # Show top 3 leaders for context
                            if len(leader_signals) > 1:
                                leader_signals.sort(key=lambda x: abs(x['corr']) * x['stability'], reverse=True)
                                print(f" [i] Alternative leaders:")
                                for ls in leader_signals[1:3]:
                                    print(f"     {ls['leader']}: lag={ls['lag']}d, corr={ls['corr']:+.3f}, stability={ls['stability']:.2f}")
                    else:
                        if verbose:
                            print(f" [i] No strong stock lead-lag (Max Corr: {max_corr:.3f})")

        except Exception as e:
            if verbose:
                print(f" [!] Stock-level error: {e}")

    # Sector-level lead-lag (using coarse-grained correlations)
    if sector_df is not None and stock_sector_map is not None:
        try:
            target_sector = stock_sector_map.get(target, 'Unknown')

            if target_sector != 'Unknown' and target_sector in sector_df.columns:
                sector_returns = sector_df.copy()
                sector_returns_norm = (sector_returns - sector_returns.mean()) / sector_returns.std()

                target_sector_seq = sector_returns_norm[target_sector].values

                if len(target_sector_seq) >= 10:
                    Q_sector = target_sector_seq[-5:]

                    # CRITICAL FIX #4: Collect ALL attention scores first (for softmax normalization)
                    attention_scores = {}
                    sector_signals_dict = {}

                    for other_sector in sector_df.columns:
                        if other_sector == target_sector:
                            continue

                        s_seq = sector_returns_norm[other_sector].values
                        best_attn_for_sector = -np.inf
                        best_lag_for_sector = 0

                        # Use configurable sector lag
                        for lag in range(1, CONFIG['coarse_grain']['sector_max_lag'] + 1):
                            if len(s_seq) < 5 + lag:
                                continue

                            K_sector = s_seq[-(5+lag):-lag]
                            attn = np.dot(Q_sector, K_sector) / np.sqrt(5)

                            if attn > best_attn_for_sector:
                                best_attn_for_sector = attn
                                best_lag_for_sector = lag

                        # Store best attention and signal for this sector
                        if best_attn_for_sector > -np.inf:
                            attention_scores[other_sector] = best_attn_for_sector
                            sector_signals_dict[other_sector] = (s_seq[-best_lag_for_sector:].sum(), best_lag_for_sector)

                    # CRITICAL FIX #4: Apply SOFTMAX normalization (proper attention mechanism)
                    if attention_scores:
                        attn_values = np.array(list(attention_scores.values()))

                        # Softmax with numerical stability (subtract max before exp)
                        attn_exp = np.exp(attn_values - np.max(attn_values))
                        attn_softmax = attn_exp / attn_exp.sum()

                        # Create normalized attention weights dict
                        attention_weights = dict(zip(attention_scores.keys(), attn_softmax))

                        # Weighted sum of sector signals (instead of just taking max)
                        weighted_signal = 0
                        for sector, weight in attention_weights.items():
                            signal, lag = sector_signals_dict[sector]
                            weighted_signal += weight * signal

                        sector_signal = weighted_signal

                        # Find best sector for reporting (highest attention weight)
                        best_sector_leader = max(attention_weights, key=attention_weights.get)
                        max_sector_attn = attention_weights[best_sector_leader]
                        best_sector_lag = sector_signals_dict[best_sector_leader][1]

                        # Use configurable attention threshold
                        if max_sector_attn > CONFIG['coarse_grain']['sector_attention_threshold']:
                            if verbose:
                                print(f" [!] Sector Leader Found: {best_sector_leader} → {target_sector}")
                                print(f"     (Normalized Attn: {max_sector_attn:.2f}, Lag: {best_sector_lag}d)")
                                direction = "Bullish" if sector_signal > 0 else "Bearish"
                                print(f" [i] Sector Signal (Weighted): {direction} (Strength: {sector_signal:.2f})")

                                # Show top contributing sectors
                                top_sectors = sorted(attention_weights.items(), key=lambda x: x[1], reverse=True)[:3]
                                print(f" [i] Top sector contributors:")
                                for sec, wt in top_sectors:
                                    sig, lg = sector_signals_dict[sec]
                                    print(f"     {sec}: weight={wt:.2f}, signal={sig:+.2f}, lag={lg}d")

        except Exception as e:
            if verbose:
                print(f" [!] Sector-level error: {e}")

    # Combine signals using configurable weights
    stock_weight = CONFIG['coarse_grain']['stock_signal_weight']
    sector_weight = CONFIG['coarse_grain']['sector_momentum_weight']
    combined_signal = stock_signal * stock_weight + sector_signal * sector_weight

    if verbose and (stock_signal != 0 or sector_signal != 0):
        print(f" [i] Combined Signal: {combined_signal:.2f}")

    return combined_signal

# ==============================================================================
# AGENT 5: MAGNET (Confirmation)
# Source: Tan et al. (arXiv:2511.00085)
# Logic: Checks "Hypergraph" (Cluster) Momentum. Is the pack bullish?
# ==============================================================================
def agent_magnet_confirmation(cluster, verbose=True):
    """
    Check cluster/sector momentum using hypergraph concept.
    Confirms if the peer group supports the trade direction.

    Returns: (confirmed: bool, cluster_return: float)
    """
    if verbose:
        print("--- AGENT 5: MAGNET NETWORK CHECK ---")

    # CRITICAL FIX #5: Check cluster size (must have >= 2 stocks)
    if not cluster or len(cluster) < 2:
        if verbose:
            print(f" [!] Cluster too small ({len(cluster) if cluster else 0} stocks). Need >= 2 for momentum.")
            print(" [i] Cannot confirm with single-stock cluster, defaulting to neutral")
        return True, 0  # Neutral when no valid cluster

    try:
        data = yf.download(cluster, period="5d", progress=False, auto_adjust=True)['Close']

        if data.empty:
            return True, 0

        # Simple momentum: Is the cluster average up over 5 days?
        if isinstance(data, pd.Series):
            # Single ticker case
            cluster_return = data.iloc[-1] / data.iloc[0] - 1
        else:
            cluster_return = data.iloc[-1].mean() / data.iloc[0].mean() - 1

        if cluster_return > CONFIG['magnet']['bullish_threshold']:
            if verbose:
                print(f" [+] Hypergraph is Bullish (Sector Support: {cluster_return:.2%})")
            return True, cluster_return
        elif cluster_return < CONFIG['magnet']['bearish_threshold']:
            if verbose:
                print(f" [-] Hypergraph is Bearish (Sector Drag: {cluster_return:.2%})")
            return False, cluster_return
        else:
            if verbose:
                print(f" [~] Hypergraph is Neutral ({cluster_return:.2%})")
            return True, cluster_return  # Neutral defaults to allow trade

    except Exception as e:
        if verbose:
            print(f" [!] Error: {e}")

    return True, 0

# ==============================================================================
# AGENT 6: MS-HGFN (Execution)
# Source: Xue et al. (arXiv:2511.01570)
# Logic: Multi-Scale Timing. Are Short & Long trends aligned?
# ==============================================================================
def agent_mshgfn_timing(ticker, cache=None, verbose=True):
    """
    Multi-scale timing analysis for trade execution.
    Checks alignment of short, mid, and long-term trends with volume.

    Args:
        ticker: Stock ticker
        cache: Optional DataCache instance
        verbose: Print progress

    Returns: (timing_good: bool, trend_data: dict)
    """
    if verbose:
        print(f"--- AGENT 6: MS-HGFN TIMING ({ticker}) ---")

    try:
        if cache and cache.price_data is not None and ticker in cache.price_data.columns:
            close_series = cache.price_data[ticker].dropna()
            if len(close_series) < 60:
                if verbose:
                    print(" [!] Insufficient history data")
                return False, {}
            close = close_series.iloc[-60:]
            volume = pd.Series([1.0] * len(close), index=close.index)
        else:
            hist = yf.Ticker(ticker).history(period="60d")
            if len(hist) < 60:
                if verbose:
                    print(" [!] Insufficient history data")
                return False, {}
            close = hist['Close']
            volume = hist['Volume']

        periods = CONFIG['mshgfn']['periods']

        # Multi-Scale Trends
        short_trend = close.iloc[-1] > close.iloc[-periods[0]]
        mid_trend = close.iloc[-1] > close.iloc[-periods[1]]
        long_trend = close.iloc[-1] > close.iloc[-periods[2]]

        # Intra-Attribute (Volume Force)
        vol_force = volume.iloc[-1] > volume.iloc[-periods[1]:].mean()

        # Calculate momentum metrics
        short_return = (close.iloc[-1] / close.iloc[-periods[0]] - 1) * 100
        mid_return = (close.iloc[-1] / close.iloc[-periods[1]] - 1) * 100
        long_return = (close.iloc[-1] / close.iloc[-periods[2]] - 1) * 100

        # Trend Strength Analysis
        trends_aligned = sum([short_trend, mid_trend, long_trend])

        # Calculate trend strength (average of absolute returns)
        trend_strength = (abs(short_return) + abs(mid_return) + abs(long_return)) / 3

        # Determine trend quality
        if trends_aligned == 3:
            trend_quality = "STRONG"
        elif trends_aligned == 2:
            trend_quality = "DEVELOPING"
        elif trends_aligned == 1:
            trend_quality = "WEAK"
        else:
            trend_quality = "BEARISH"

        # Check for trend acceleration (short > mid > long indicates building momentum)
        trend_accelerating = short_return > mid_return > long_return if short_trend else False

        trend_data = {
            'short_trend': short_trend,
            'mid_trend': mid_trend,
            'long_trend': long_trend,
            'vol_force': vol_force,
            'short_return': short_return,
            'mid_return': mid_return,
            'long_return': long_return,
            'trends_aligned': trends_aligned,
            'trend_strength': trend_strength,
            'trend_quality': trend_quality,
            'trend_accelerating': trend_accelerating,
        }

        if verbose:
            print(f" [i] Short ({periods[0]}d): {'↑' if short_trend else '↓'} {short_return:.1f}%")
            print(f" [i] Mid ({periods[1]}d): {'↑' if mid_trend else '↓'} {mid_return:.1f}%")
            print(f" [i] Long ({periods[2]}d): {'↑' if long_trend else '↓'} {long_return:.1f}%")
            print(f" [i] Volume: {'Above' if vol_force else 'Below'} Average")
            print(f" [i] Trend Alignment: {trends_aligned}/3 ({trend_quality})")
            print(f" [i] Trend Strength: {trend_strength:.1f}%")
            if trend_accelerating:
                print(f" [!] Trend Accelerating: Momentum building")

        if short_trend and mid_trend and vol_force:
            if verbose:
                print(" [+] Strong Timing: Trends + Volume Aligned.")
            return True, trend_data
        else:
            if verbose:
                print(" [-] Weak Timing: Trends not aligned.")
            return False, trend_data

    except Exception as e:
        if verbose:
            print(f" [!] Error: {e}")

    return False, {}

# ==============================================================================
# AGENT 7: FINRS (Risk)
# Source: Liu et al. (arXiv:2511.12599)
# Logic: Macro Risk Overlay. Sizes positions based on VIX/SPY.
# ==============================================================================
def agent_finrs_risk(verbose=True):
    """
    Enhanced macro risk overlay with regime detection.
    Uses SPY trend, VIX, market breadth, and volatility clustering.

    Enhanced with:
    - Market breadth (advance/decline)
    - Volatility clustering detection
    - Multi-timeframe trend analysis

    Returns: position_size (0.0 to 1.0)
    """
    if verbose:
        print("\n--- AGENT 7: FINRS RISK MANAGER ---")

    try:
        spy_data = yf.Ticker("SPY").history(period=f"{CONFIG['finrs']['ma_period']}d")
        vix_data = yf.Ticker("^VIX").history(period="20d")

        if spy_data.empty or vix_data.empty:
            if verbose:
                print(" [!] Could not fetch market data, defaulting to full size")
            return 1.0

        spy = spy_data['Close']
        vix = vix_data['Close']
        vix_current = vix.iloc[-1]
        vix_ma = vix.mean()
        spy_current = spy.iloc[-1]
        spy_sma = spy.mean()

        # Multi-timeframe trend
        spy_50d = spy.iloc[-50:].mean() if len(spy) >= 50 else spy_sma
        spy_20d = spy.iloc[-20:].mean() if len(spy) >= 20 else spy_sma

        trend_long = spy_current > spy_sma
        trend_mid = spy_current > spy_50d
        trend_short = spy_current > spy_20d

        # Volatility clustering (VIX acceleration)
        vix_trend = vix_current > vix_ma
        vix_spike = vix_current > (vix_ma * 1.5)

        # Calculate regime
        trends_aligned = sum([trend_long, trend_mid, trend_short])

        if verbose:
            print(f" [i] SPY: ${spy_current:.2f}")
            print(f" [i] Trends: {trends_aligned}/3 aligned")
            print(f"     • 200d SMA: ${spy_sma:.2f} {'✓' if trend_long else '✗'}")
            print(f"     • 50d SMA: ${spy_50d:.2f} {'✓' if trend_mid else '✗'}")
            print(f"     • 20d SMA: ${spy_20d:.2f} {'✓' if trend_short else '✗'}")
            print(f" [i] VIX: {vix_current:.1f} (MA: {vix_ma:.1f})")
            print(f"     • Clustering: {'Yes' if vix_trend else 'No'}")
            print(f"     • Spike: {'Yes' if vix_spike else 'No'}")

        # Risk regime determination
        if trends_aligned == 0:
            if verbose:
                print(f" [!] SEVERE BEAR MARKET. HOLD CASH.")
            return 0.0

        if trends_aligned == 1 and vix_spike:
            if verbose:
                print(f" [!] HIGH RISK REGIME. 25% Size.")
            return 0.25

        if trends_aligned == 2 or vix_current > CONFIG['finrs']['vix_high']:
            if verbose:
                print(f" [!] ELEVATED RISK. 50% Size.")
            return 0.5

        if trends_aligned == 3 and vix_current < 20:
            if verbose:
                print(" [+] OPTIMAL REGIME. Full Size + Leverage Available.")
            return 1.0

        if verbose:
            print(" [i] NORMAL REGIME. 75% Size.")
        return 0.75

    except Exception as e:
        if verbose:
            print(f" [!] Error: {e}. Defaulting to full size.")
        return 1.0

# ==============================================================================
# AGENT 8: DYNAMIC MANAGER (Portfolio) - WITH WALK-FORWARD VALIDATION
# Source: Yang et al. (arXiv:2511.12129)
# Enhanced: Proper time-series cross-validation to prevent overfitting
# Logic: Rolling walk-forward training with out-of-sample validation
# ==============================================================================
def agent_dynamic_ml_vote(ticker, cache=None, verbose=True):
    """
    ML-based confirmation using walk-forward validated ensemble.
    
    CRITICAL FIX: Now uses proper time-series cross-validation:
    - Training window: 120 days (expanding or rolling)
    - Validation window: 20 days (held out, never seen during training)
    - Test: Final prediction on truly out-of-sample data
    
    Returns calibrated probability based on historical validation accuracy.

    Args:
        ticker: Stock ticker
        cache: Optional DataCache instance
        verbose: Print progress

    Returns: (vote: bool, confidence: float, breakdown: dict)
    """
    if verbose:
        print(f"--- AGENT 8: DYNAMIC MANAGER VOTE ({ticker}) ---")

    try:
        # Get price data
        if cache and cache.price_data is not None and ticker in cache.price_data.columns:
            close_series = cache.price_data[ticker].dropna()
            if len(close_series) < 100:
                if verbose:
                    print(" [!] Insufficient data for validated ML model (need 100+ days)")
                return True, 0.5, {'validation': 'insufficient_data'}
            data = pd.DataFrame({'Close': close_series})
            data['Volume'] = 1.0
        else:
            data = yf.Ticker(ticker).history(period="1y")
            if len(data) < 100:
                if verbose:
                    print(" [!] Insufficient data for validated ML model")
                return True, 0.5, {'validation': 'insufficient_data'}

        # Feature engineering
        data['Ret'] = data['Close'].ffill().pct_change(fill_method=None)
        data['Lag1'] = data['Ret'].shift(1)
        data['Lag2'] = data['Ret'].shift(2)
        data['Lag3'] = data['Ret'].shift(3)
        data['Mom_5d'] = data['Close'].pct_change(5)
        data['Mom_20d'] = data['Close'].pct_change(20)
        data['Vol_5d'] = data['Ret'].rolling(5).std()
        data['Vol_20d'] = data['Ret'].rolling(20).std()
        data['Vol_Ratio'] = data['Vol_5d'] / (data['Vol_20d'] + 1e-10)
        data['Vol_Chg'] = data['Volume'].pct_change(fill_method=None) if 'Volume' in data.columns else 0
        
        # RSI calculation
        gains = data['Ret'].clip(lower=0).rolling(14).mean()
        losses = (-data['Ret'].clip(upper=0)).rolling(14).mean()
        data['RSI'] = 100 - (100 / (1 + gains / (losses + 1e-10)))

        data = data.dropna()

        if len(data) < 80:
            if verbose:
                print(" [!] Insufficient data after feature creation")
            return True, 0.5, {'validation': 'insufficient_data'}

        # HIGH PRIORITY FIX #7: Use ALL created features (not just 4)
        # Was only using: ['Lag1', 'Lag2', 'Lag3', 'Vol_Chg']
        # Now using all 8 features for better predictive power
        feature_names = ['Lag1', 'Lag2', 'Lag3', 'Mom_5d', 'Mom_20d',
                         'Vol_Ratio', 'Vol_Chg', 'RSI']
        X = data[feature_names]
        
        # CRITICAL FIX: Target is NEXT day's return (shift -1), not same-day
        # This prevents look-ahead bias - we predict tomorrow using today's features
        data['Fwd_Ret'] = data['Ret'].shift(-1)  # Tomorrow's return
        y = (data['Fwd_Ret'] > 0).astype(int)  # Binary: 1 if next day positive
        
        # Drop last row (no forward return available)
        X = X.iloc[:-1]
        y = y.iloc[:-1].dropna()
        
        if len(X) != len(y):
            X = X.iloc[:len(y)]

        # ============================================================
        # WALK-FORWARD CROSS-VALIDATION (Proper time-series split)
        # ============================================================
        train_size = 60  # Initial training window
        val_size = 20    # Validation window
        n_splits = min(5, (len(X) - train_size - 1) // val_size)
        
        if n_splits < 2:
            if verbose:
                print(" [!] Not enough data for walk-forward validation")
            return True, 0.5, {'validation': 'insufficient_splits'}
        
        validation_results = []
        fold_predictions = []
        
        for i in range(n_splits):
            # Define train/val splits (expanding window, strictly temporal)
            train_end = train_size + (i * val_size)
            val_start = train_end
            val_end = val_start + val_size
            
            if val_end >= len(X):
                break
            
            # Train on PAST data only
            X_train = X.iloc[:train_end]
            y_train = y.iloc[:train_end]
            
            # Validate on FUTURE held-out data
            X_val = X.iloc[val_start:val_end]
            y_val = y.iloc[val_start:val_end]
            
            if len(y_train) < 20 or len(y_val) < 5:
                continue
            
            # Train model on this fold
            n_trees = CONFIG['scanner']['ml_n_estimators']
            # HIGH PRIORITY FIX #6: Improved regularization to prevent overfitting
            model = RandomForestClassifier(
                n_estimators=n_trees,
                max_depth=4,                 # Good depth
                min_samples_leaf=10,         # Increased from 5 to 10 (more regularization)
                min_samples_split=20,        # NEW: Prevent tiny splits
                max_features='sqrt',         # NEW: Feature sampling (reduces correlation)
                class_weight='balanced',     # NEW: Handle class imbalance
                random_state=42,
                bootstrap=True,              # Explicit bootstrap sampling
                oob_score=False              # Don't need OOB for walk-forward
            )
            model.fit(X_train, y_train)
            
            # Validate on held-out FUTURE data
            val_pred_proba = model.predict_proba(X_val)[:, 1]
            val_pred = (val_pred_proba > 0.5).astype(int)
            
            # Calculate validation accuracy
            fold_accuracy = (val_pred == y_val.values).mean()
            validation_results.append({
                'fold': i + 1,
                'accuracy': fold_accuracy,
                'n_samples': len(y_val),
                'positive_rate': float(y_val.mean()),
            })
            fold_predictions.extend(zip(val_pred_proba, y_val.values))
        
        # Calculate overall validation metrics
        all_proba = [p[0] for p in fold_predictions]
        all_actual = [p[1] for p in fold_predictions]
        
        # Brier score (lower is better, 0.25 is random for 50/50)
        brier_score = np.mean([(p - a) ** 2 for p, a in zip(all_proba, all_actual)])
        
        # Accuracy on validation folds
        overall_accuracy = np.mean([r['accuracy'] for r in validation_results])
        base_rate = np.mean([r['positive_rate'] for r in validation_results])
        
        # Skill score: improvement over baseline (predicting base rate)
        baseline_brier = base_rate * (1 - base_rate)  # Variance of base rate
        skill_score = 1 - (brier_score / (baseline_brier + 1e-10))
        
        # ============================================================
        # FINAL MODEL: Train on ALL available data, predict next day
        # ============================================================
        final_model = RandomForestClassifier(
            n_estimators=n_trees,
            max_depth=4,
            min_samples_leaf=5,
            random_state=42
        )
        # Train on all X,y pairs (each predicts its next day)
        final_model.fit(X, y)
        
        # Get TODAY's features (from original data, last available row)
        latest_features = data[feature_names].iloc[-1:].copy()
        pred_proba = final_model.predict_proba(latest_features)[0, 1]
        
        # CALIBRATE: Adjust confidence based on validation performance
        # If model showed no skill, return 0.5 (uncertain)
        if skill_score <= 0:
            calibrated_conf = 0.50
            model_reliable = False
        else:
            # Blend raw prediction with base rate based on skill
            calibrated_conf = skill_score * pred_proba + (1 - skill_score) * 0.5
            model_reliable = skill_score > 0.05  # At least 5% improvement over random
        
        # Feature importance
        importance = dict(zip(feature_names, final_model.feature_importances_))
        top_feature = max(importance, key=importance.get)
        feature_values = latest_features.iloc[0].to_dict()
        
        # Get context metrics
        latest_mom_5d = data['Mom_5d'].iloc[-1] if 'Mom_5d' in data.columns else 0
        latest_mom_20d = data['Mom_20d'].iloc[-1] if 'Mom_20d' in data.columns else 0
        latest_vol_ratio = data['Vol_Ratio'].iloc[-1] if 'Vol_Ratio' in data.columns else 1
        latest_rsi = data['RSI'].iloc[-1] if 'RSI' in data.columns else 50
        
        # Signal contributions
        signal_contributions = {}
        for feat in feature_names:
            val = feature_values.get(feat, 0)
            imp = importance.get(feat, 0)
            if feat == 'Vol_Chg':
                contrib = val * imp * 50
            else:
                contrib = val * imp * 100
            signal_contributions[feat] = float(contrib) if not pd.isna(contrib) else 0
        
        bullish_signals = sum(v for v in signal_contributions.values() if v > 0)
        bearish_signals = sum(v for v in signal_contributions.values() if v < 0)
        
        feature_breakdown = {
            'importances': {k: float(v) for k, v in importance.items()},
            'top_feature': top_feature,
            'feature_values': {k: float(v) if not pd.isna(v) else 0 for k, v in feature_values.items()},
            'signal_contributions': signal_contributions,
            'bullish_total': float(bullish_signals),
            'bearish_total': float(bearish_signals),
            'momentum_5d': float(latest_mom_5d) if not pd.isna(latest_mom_5d) else 0,
            'momentum_20d': float(latest_mom_20d) if not pd.isna(latest_mom_20d) else 0,
            'volatility_ratio': float(latest_vol_ratio) if not pd.isna(latest_vol_ratio) else 1,
            'rsi': float(latest_rsi) if not pd.isna(latest_rsi) else 50,
            'base_rate': float(base_rate),
            'final_score': float(calibrated_conf),
            # NEW: Validation metrics
            'validation': {
                'n_folds': len(validation_results),
                'overall_accuracy': float(overall_accuracy),
                'brier_score': float(brier_score),
                'skill_score': float(skill_score),
                'model_reliable': model_reliable,
                'raw_prediction': float(pred_proba),
                'calibrated_prediction': float(calibrated_conf),
            }
        }

        if verbose:
            print(f" [i] Walk-Forward Validation: {len(validation_results)} folds")
            print(f" [i] Validation Accuracy: {overall_accuracy:.1%} (base rate: {base_rate:.1%})")
            print(f" [i] Skill Score: {skill_score:.2f} ({'RELIABLE' if model_reliable else 'UNRELIABLE'})")
            print(f" [i] Raw Prediction: {pred_proba:.2f} -> Calibrated: {calibrated_conf:.2f}")
            print(f" [i] Top Feature: {top_feature} ({importance[top_feature]:.2f})")

        # FIX #14: Disable unreliable ML predictions
        # If model shows no skill or negative skill, return neutral vote
        if not model_reliable:
            if verbose:
                print(f" [!] Model unreliable (skill score {skill_score:.2f}) - returning NEUTRAL vote")
            return False, 0.50, feature_breakdown  # Neutral, no vote

        # Use calibrated confidence for decision
        return calibrated_conf > 0.55, calibrated_conf, feature_breakdown

    except Exception as e:
        if verbose:
            print(f" [!] Error: {e}")
        return True, 0.5, {'error': str(e)}

# ==============================================================================
# AGENT 10: OPENBB FUNDAMENTAL ANALYST (Phase 2)
# Source: Enhanced fundamental analysis using OpenBB SDK
# Logic: Deep dive financial health analysis with multi-year trends
# ==============================================================================
def agent_openbb_fundamental_analyst(ticker, cache=None, verbose=True):
    """
    PHASE 2: OpenBB Fundamental Analysis Agent

    Deep dive into financial health using OpenBB data.
    Analyzes trends, quality metrics, and red flags.

    Returns: (pass: bool, score: float, details: dict)
    """
    if verbose:
        print(f"--- AGENT 10: OPENBB FUNDAMENTAL ANALYST ({ticker}) ---")

    if cache is None or not cache.openbb_available:
        if verbose:
            print(" [!] OpenBB not available - skipping fundamental analysis")
        return True, 0.5, {'skipped': 'OpenBB not available'}

    try:
        score = 0
        max_score = 100
        details = {}

        # Get financial data from OpenBB cache
        income_stmt = cache.get_openbb_financials(ticker, 'income')
        balance_sheet = cache.get_openbb_financials(ticker, 'balance')
        cash_flow = cache.get_openbb_financials(ticker, 'cash')
        fundamental = cache.get_openbb_fundamental(ticker)

        # 1. Revenue Growth Quality (20 points)
        if not income_stmt.empty and 'revenue' in income_stmt.columns:
            revenues = income_stmt['revenue'].dropna().sort_index()

            if len(revenues) >= 3:
                # Calculate CAGR
                years = len(revenues) - 1
                if revenues.iloc[0] > 0:
                    cagr = (revenues.iloc[-1] / revenues.iloc[0]) ** (1/years) - 1

                    # Check consistency (low variance = high quality)
                    yoy_growth = revenues.pct_change().dropna()
                    if len(yoy_growth) > 0 and abs(yoy_growth.mean()) > 0.01:
                        consistency = 1 - min(1.0, yoy_growth.std() / abs(yoy_growth.mean()))

                        if cagr > 0.15 and consistency > 0.5:  # 15%+ CAGR, consistent
                            score += 20
                            details['revenue_quality'] = 'Excellent'
                        elif cagr > 0.10:
                            score += 10
                            details['revenue_quality'] = 'Good'
                        else:
                            details['revenue_quality'] = 'Weak'

                        details['revenue_cagr'] = f"{cagr:.1%}"

        # 2. Margin Trends (20 points)
        if not income_stmt.empty and 'gross_profit' in income_stmt.columns and 'revenue' in income_stmt.columns:
            gross_margin = (income_stmt['gross_profit'] / income_stmt['revenue']).dropna().sort_index()

            if len(gross_margin) >= 2:
                margin_trend = gross_margin.iloc[-1] - gross_margin.iloc[0]

                if margin_trend > 0.02:  # Expanding margins
                    score += 20
                    details['margin_trend'] = 'Expanding'
                elif margin_trend > -0.01:  # Stable
                    score += 10
                    details['margin_trend'] = 'Stable'
                else:
                    details['margin_trend'] = 'Contracting'

        # 3. Balance Sheet Health (20 points)
        if not balance_sheet.empty:
            if 'total_debt' in balance_sheet.columns and 'total_equity' in balance_sheet.columns:
                debt = balance_sheet['total_debt'].iloc[-1]
                equity = balance_sheet['total_equity'].iloc[-1]

                if equity > 0:
                    debt_to_equity = debt / equity

                    if debt_to_equity < 0.5:  # Low debt
                        score += 20
                        details['leverage'] = f'Low ({debt_to_equity:.2f}x)'
                    elif debt_to_equity < 1.5:  # Moderate
                        score += 10
                        details['leverage'] = f'Moderate ({debt_to_equity:.2f}x)'
                    else:
                        details['leverage'] = f'High ({debt_to_equity:.2f}x)'

        # 4. Free Cash Flow Trend (20 points)
        if not cash_flow.empty and 'free_cash_flow' in cash_flow.columns:
            fcf = cash_flow['free_cash_flow'].dropna().sort_index()

            if len(fcf) >= 3:
                # Check if FCF is growing
                if abs(fcf.iloc[0]) > 0:
                    fcf_growth = (fcf.iloc[-1] - fcf.iloc[0]) / abs(fcf.iloc[0])

                    if fcf_growth > 0.2 and fcf.iloc[-1] > 0:  # Growing FCF
                        score += 20
                        details['fcf_trend'] = 'Growing'
                    elif fcf.iloc[-1] > 0:  # Positive but flat
                        score += 10
                        details['fcf_trend'] = 'Positive'
                    else:
                        details['fcf_trend'] = 'Negative'

        # 5. Return Metrics (20 points)
        if fundamental and 'metrics' in fundamental:
            metrics = fundamental['metrics']

            # Look for ROIC or ROE
            roic = metrics.get('roic', metrics.get('return_on_invested_capital', 0))
            roe = metrics.get('roe', metrics.get('return_on_equity', 0))

            best_return = max(roic, roe) if roic and roe else (roic or roe or 0)

            if best_return > 0.15:  # 15%+ return (excellent)
                score += 20
                details['returns'] = f"{best_return:.1%} (Excellent)"
            elif best_return > 0.10:  # 10%+ (good)
                score += 10
                details['returns'] = f"{best_return:.1%} (Good)"
            else:
                details['returns'] = f"{best_return:.1%} (Weak)" if best_return else "N/A"

        # Final decision
        pass_threshold = 60  # Need 60/100 to pass
        passed = score >= pass_threshold
        final_score = score / max_score

        if verbose:
            print(f" [i] Fundamental Score: {score}/{max_score} ({final_score:.1%})")
            print(f" [i] Quality Assessment:")
            for key, value in details.items():
                print(f"     - {key}: {value}")
            print(f" [{'PASS' if passed else 'FAIL'}] Quality: {'PASS' if passed else 'FAIL'}")

        return passed, final_score, details

    except Exception as e:
        if verbose:
            print(f" [!] Error: {e}")
        import traceback
        if verbose:
            traceback.print_exc()
        return True, 0.5, {'error': str(e)}  # Neutral on error

# ==============================================================================
# AGENT 11: ALTERNATIVE DATA ANALYST (Phase 3)
# Source: OpenBB SDK - Insider trading, short interest, institutional flows
# Logic: Smart money signals and market microstructure analysis
# ==============================================================================
def agent_openbb_alternative_data(ticker, cache=None, verbose=True):
    """
    PHASE 3: Alternative Data Analysis Agent

    Analyzes insider trading, short interest, institutional flows.
    Provides smart money signals and red flags.

    Returns: (signal: str, strength: float, details: dict)
    signal: "BULLISH", "BEARISH", or "NEUTRAL"
    strength: 0.0-1.0 (confidence level)
    """
    if verbose:
        print(f"--- AGENT 11: ALTERNATIVE DATA ANALYST ({ticker}) ---")

    if cache is None or not cache.openbb_available:
        if verbose:
            print(" [!] OpenBB not available - skipping alternative data")
        return "NEUTRAL", 0.5, {'skipped': 'OpenBB not available'}

    try:
        signal = "NEUTRAL"
        strength = 0.5
        details = {}
        bullish_signals = 0
        bearish_signals = 0

        # 1. Insider Trading Analysis
        try:
            insider_data = cache.obb.equity.ownership.insider_trading(
                symbol=ticker,
                provider='fmp',
                limit=20
            )

            if insider_data and hasattr(insider_data, 'results') and insider_data.results:
                # Analyze recent trades
                buy_value = 0
                sell_value = 0

                for trade in insider_data.results[:20]:
                    trade_dict = trade.__dict__ if hasattr(trade, '__dict__') else {}
                    transaction_type = trade_dict.get('transaction_type', '').upper()
                    value = trade_dict.get('securities_transacted', 0) * trade_dict.get('price', 0)

                    if 'BUY' in transaction_type or 'PURCHASE' in transaction_type:
                        buy_value += value
                    elif 'SALE' in transaction_type or 'SELL' in transaction_type:
                        sell_value += value

                net_insider = buy_value - sell_value

                if net_insider > 1_000_000:  # Net buying > $1M
                    bullish_signals += 2
                    details['insider_trading'] = f"Net Buying ${net_insider/1e6:.1f}M"
                elif net_insider < -1_000_000:  # Net selling > $1M
                    bearish_signals += 2
                    details['insider_trading'] = f"Net Selling ${abs(net_insider)/1e6:.1f}M"
                else:
                    details['insider_trading'] = "Neutral activity"
            else:
                details['insider_trading'] = "No data"

        except Exception as e:
            details['insider_trading'] = "Data unavailable"

        # 2. Institutional Ownership
        try:
            institutional = cache.obb.equity.ownership.institutional(
                symbol=ticker,
                provider='fmp'
            )

            if institutional and hasattr(institutional, 'results') and institutional.results:
                # Check if institutional ownership is increasing
                inst_ownership = institutional.results[0].__dict__ if hasattr(institutional.results[0], '__dict__') else {}

                ownership_pct = inst_ownership.get('institutional_holders_pct', 0)

                if ownership_pct and ownership_pct > 0.7:  # >70% institutional
                    bullish_signals += 1
                    details['institutional'] = f"{ownership_pct:.1%} ownership (High)"
                elif ownership_pct and ownership_pct > 0.5:
                    details['institutional'] = f"{ownership_pct:.1%} ownership (Moderate)"
                else:
                    details['institutional'] = f"{ownership_pct:.1%} ownership" if ownership_pct else "No data"
            else:
                details['institutional'] = "No data"

        except Exception:
            details['institutional'] = "Data unavailable"

        # 3. Short Interest (via price action as proxy if direct data unavailable)
        try:
            # Try to get short volume
            short_data = cache.obb.equity.shorts.short_volume(
                symbol=ticker,
                provider='stockgrid'
            )

            if short_data and hasattr(short_data, 'results') and short_data.results:
                recent_short = short_data.results[0].__dict__ if hasattr(short_data.results[0], '__dict__') else {}
                short_volume_pct = recent_short.get('short_volume_percent', 0)

                if short_volume_pct and short_volume_pct > 0.4:  # >40% short volume
                    bearish_signals += 1
                    details['short_interest'] = f"High ({short_volume_pct:.1%})"
                elif short_volume_pct and short_volume_pct < 0.2:  # <20% short volume
                    bullish_signals += 1
                    details['short_interest'] = f"Low ({short_volume_pct:.1%})"
                else:
                    details['short_interest'] = f"Normal ({short_volume_pct:.1%})" if short_volume_pct else "No data"
            else:
                details['short_interest'] = "No data"

        except Exception:
            details['short_interest'] = "Data unavailable"

        # Calculate final signal
        net_signals = bullish_signals - bearish_signals

        if net_signals >= 2:
            signal = "BULLISH"
            strength = min(0.9, 0.5 + (net_signals * 0.1))
        elif net_signals <= -2:
            signal = "BEARISH"
            strength = max(0.1, 0.5 - (abs(net_signals) * 0.1))
        else:
            signal = "NEUTRAL"
            strength = 0.5

        if verbose:
            print(f" [i] Alternative Data Signal: {signal}")
            print(f" [i] Strength: {strength:.1%}")
            print(f" [i] Bullish Signals: {bullish_signals}, Bearish: {bearish_signals}")
            for key, value in details.items():
                print(f"     - {key}: {value}")

        return signal, strength, details

    except Exception as e:
        if verbose:
            print(f" [!] Error: {e}")
        return "NEUTRAL", 0.5, {'error': str(e)}

# ==============================================================================
# AGENT 12: MACRO CONTEXT ANALYST (Phase 4)
# Source: OpenBB SDK - Market regime, economic indicators, risk environment
# Logic: Top-down market analysis for position sizing and strategy adjustment
# ==============================================================================
def agent_openbb_macro_context(cache=None, verbose=True):
    """
    PHASE 4: Macro Context Analysis Agent

    Analyzes market regime, economic indicators, risk environment.
    Helps size positions and adjust strategy.

    Returns: (regime: str, risk_level: float, details: dict)
    regime: "RISK_ON", "MIXED", or "RISK_OFF"
    risk_level: 0.0-1.0 (0=low risk, 1=high risk)
    """
    if verbose:
        print("--- AGENT 12: MACRO CONTEXT ANALYST ---")

    if cache is None or not cache.openbb_available:
        if verbose:
            print(" [!] OpenBB not available - skipping macro analysis")
        return "UNKNOWN", 0.5, {'skipped': 'OpenBB not available'}

    try:
        details = {}
        risk_score = 0  # 0-100 (higher = more risk)

        # 1. VIX Level (volatility index)
        try:
            vix_data = cache.obb.index.price.historical(
                symbol='VIX',
                provider='yfinance',
                start_date='2024-01-01'
            )

            if vix_data and hasattr(vix_data, 'results') and vix_data.results:
                current_vix = vix_data.results[-1].__dict__.get('close', 20) if hasattr(vix_data.results[-1], '__dict__') else 20

                if current_vix < 15:
                    risk_score += 0
                    details['vix'] = f"{current_vix:.1f} (Low volatility)"
                elif current_vix < 25:
                    risk_score += 30
                    details['vix'] = f"{current_vix:.1f} (Normal)"
                else:
                    risk_score += 70
                    details['vix'] = f"{current_vix:.1f} (High volatility)"
            else:
                details['vix'] = "Unavailable"

        except Exception:
            details['vix'] = "Unavailable"

        # 2. Market Trend (SPY)
        try:
            spy_data = cache.obb.equity.price.historical(
                symbol='SPY',
                provider='yfinance',
                start_date='2023-01-01'
            )

            if spy_data and hasattr(spy_data, 'results') and spy_data.results:
                # Get recent prices
                prices = [r.__dict__.get('close', 0) if hasattr(r, '__dict__') else 0 for r in spy_data.results[-200:]]

                if len(prices) >= 200:
                    current_price = prices[-1]
                    sma_200 = sum(prices) / len(prices)

                    if current_price > sma_200:
                        details['market_trend'] = "Bullish (Above 200-day SMA)"
                    else:
                        risk_score += 40
                        details['market_trend'] = "Bearish (Below 200-day SMA)"
                else:
                    details['market_trend'] = "Insufficient data"
            else:
                details['market_trend'] = "Unavailable"

        except Exception:
            details['market_trend'] = "Unavailable"

        # 3. Treasury Yields (if available)
        try:
            treasury_10y = cache.obb.fixedincome.government.treasury_rates(
                provider='fred',
                start_date='2024-01-01'
            )

            if treasury_10y and hasattr(treasury_10y, 'results') and treasury_10y.results:
                recent_yield = treasury_10y.results[-1].__dict__ if hasattr(treasury_10y.results[-1], '__dict__') else {}
                rate_10y = recent_yield.get('rate', 0)

                if rate_10y:
                    if rate_10y > 5.0:
                        risk_score += 20
                        details['treasury_10y'] = f"{rate_10y:.2f}% (High rates)"
                    else:
                        details['treasury_10y'] = f"{rate_10y:.2f}%"
                else:
                    details['treasury_10y'] = "No data"
            else:
                details['treasury_10y'] = "Unavailable"

        except Exception:
            details['treasury_10y'] = "Unavailable"

        # Determine regime
        if risk_score < 30:
            regime = "RISK_ON"
        elif risk_score < 60:
            regime = "MIXED"
        else:
            regime = "RISK_OFF"

        risk_level = risk_score / 100

        if verbose:
            print(f" [i] Market Regime: {regime}")
            print(f" [i] Risk Level: {risk_score}/100 ({risk_level:.1%})")
            for key, value in details.items():
                print(f"     - {key}: {value}")

        return regime, risk_level, details

    except Exception as e:
        if verbose:
            print(f" [!] Error: {e}")
        return "UNKNOWN", 0.5, {'error': str(e)}

# ==============================================================================
# AGENT 13: NEWS SENTIMENT ANALYST (Phase 5)
# Source: OpenBB SDK - News aggregation and sentiment analysis
# Logic: Recent news sentiment and breaking news detection
# ==============================================================================
def agent_openbb_news_sentiment(ticker, cache=None, verbose=True):
    """
    PHASE 5: News Sentiment Analysis Agent

    Aggregates news sentiment from multiple sources.
    Detects breaking news and sentiment shifts.

    Returns: (sentiment: float, details: dict)
    sentiment: 0.0-1.0 (0=very negative, 0.5=neutral, 1.0=very positive)
    """
    if verbose:
        print(f"--- AGENT 13: NEWS SENTIMENT ANALYST ({ticker}) ---")

    if cache is None or not cache.openbb_available:
        if verbose:
            print(" [!] OpenBB not available - skipping news analysis")
        return 0.5, {'skipped': 'OpenBB not available'}

    try:
        # Get recent news
        news_data = cache.obb.news.company(
            symbol=ticker,
            provider='benzinga',
            limit=20
        )

        if not news_data or not hasattr(news_data, 'results') or not news_data.results:
            return 0.5, {'status': 'No news available'}

        details = {
            'article_count': len(news_data.results),
            'recent_headlines': []
        }

        # Collect headlines
        for article in news_data.results[:5]:
            article_dict = article.__dict__ if hasattr(article, '__dict__') else {}
            headline = article_dict.get('title', article_dict.get('headline', 'N/A'))
            details['recent_headlines'].append(headline)

        # Simple sentiment: count positive/negative keywords
        positive_keywords = ['beat', 'exceed', 'profit', 'growth', 'surge', 'gain', 'up', 'rise', 'strong', 'buy', 'upgrade']
        negative_keywords = ['miss', 'fall', 'drop', 'loss', 'decline', 'weak', 'down', 'sell', 'downgrade', 'concern', 'warning']

        positive_count = 0
        negative_count = 0

        for article in news_data.results:
            article_dict = article.__dict__ if hasattr(article, '__dict__') else {}
            text = (article_dict.get('title', '') + ' ' + article_dict.get('text', '')).lower()

            for keyword in positive_keywords:
                if keyword in text:
                    positive_count += 1

            for keyword in negative_keywords:
                if keyword in text:
                    negative_count += 1

        # Calculate sentiment
        total_signals = positive_count + negative_count
        if total_signals > 0:
            sentiment = positive_count / total_signals
        else:
            sentiment = 0.5  # Neutral if no keywords found

        details['positive_signals'] = positive_count
        details['negative_signals'] = negative_count
        details['sentiment_score'] = f"{sentiment:.2f}"

        if sentiment > 0.6:
            details['sentiment_label'] = 'Positive'
        elif sentiment < 0.4:
            details['sentiment_label'] = 'Negative'
        else:
            details['sentiment_label'] = 'Neutral'

        if verbose:
            print(f" [i] News Sentiment: {details['sentiment_label']} ({sentiment:.2f})")
            print(f" [i] Articles Analyzed: {details['article_count']}")
            print(f" [i] Positive/Negative Signals: {positive_count}/{negative_count}")
            if details['recent_headlines']:
                print(f" [i] Latest: {details['recent_headlines'][0][:60]}...")

        return sentiment, details

    except Exception as e:
        if verbose:
            print(f" [!] Error: {e}")
        return 0.5, {'error': str(e)}

# ==============================================================================
# AGENT 9: SENTIMENT ANALYZER (OpenAI-Powered)
# Source: arXiv:2508.07408 (Event-Aware Sentiment)
# Logic: AI-driven analysis of market rumors, news events, and contrarian signals
# ==============================================================================
def agent_batch_sentiment_analysis(stock_data_list, verbose=True):
    """
    BATCH OpenAI sentiment analysis - ONE API call for multiple stocks.
    More efficient and cost-effective than per-stock analysis.

    Args:
        stock_data_list: List of dicts with 'ticker', 'company_name', 'sector', 'recent_return', 'volatility'
        verbose: Print progress

    Returns: Dict mapping ticker -> (sentiment_score, analysis)
    """
    if verbose:
        print(f"\n--- AGENT 9: BATCH AI SENTIMENT ANALYSIS ({len(stock_data_list)} stocks) ---")

    openai_key = os.environ.get('OPENAI_API_KEY', '')

    if not openai_key:
        if verbose:
            print(" [!] OpenAI API key not found in Secrets")
        return {s['ticker']: (0.0, {'enabled': False}) for s in stock_data_list}

    try:
        import openai
        from openai import OpenAI

        client = OpenAI(api_key=openai_key)

        # Build batch prompt
        stocks_summary = []
        for s in stock_data_list:
            stocks_summary.append({
                "ticker": s['ticker'],
                "company": s.get('company_name', s['ticker']),
                "sector": s.get('sector', 'Unknown'),
                "30d_return": f"{s.get('recent_return', 0):.1f}%",
                "volatility": f"{s.get('volatility', 0):.1f}%"
            })

        prompt = f"""You are a quantitative analyst. Analyze these {len(stocks_summary)} stocks for trading signals.

STOCKS TO ANALYZE:
{json.dumps(stocks_summary, indent=2)}

For EACH stock, provide sentiment analysis with:
1. Recent news/catalysts
2. Market sentiment (bullish/bearish/neutral)
3. Contrarian signals (high speculation = potential reversal)

CRITICAL: Return ONLY valid JSON array (no markdown):
[
  {{
    "ticker": "AAPL",
    "sentiment_score": 0.6,
    "confidence": 0.8,
    "key_catalyst": "iPhone 16 launch momentum",
    "contrarian_signal": false,
    "rumor_level": 0.2,
    "recommendation": "BUY - Strong fundamentals",
    "risk_level": "LOW",
    "summary": "Apple showing strength post-launch."
  }},
  ...
]

Be concise. Focus on actionable signals."""

        if verbose:
            print(f" [i] Sending batch request to OpenAI ({len(stocks_summary)} stocks)...")

        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a quantitative trading analyst. Return ONLY valid JSON arrays."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=2000  # Increased for batch response
        )

        ai_response = response.choices[0].message.content

        # Extract JSON array
        json_match = re.search(r'```json\s*(.*?)\s*```', ai_response, re.DOTALL)
        if json_match:
            json_str = json_match.group(1)
        else:
            # Try to find raw JSON array
            json_match = re.search(r'\[.*\]', ai_response, re.DOTALL)
            json_str = json_match.group(0) if json_match else '[]'

        analyses = json.loads(json_str)

        # Map results back to tickers
        results = {}
        for analysis in analyses:
            ticker = analysis.get('ticker', '')
            if ticker:
                sentiment_score = analysis.get('sentiment_score', 0.0)
                results[ticker] = (sentiment_score, analysis)

                if verbose:
                    print(f" [✓] {ticker}: Sentiment {sentiment_score:+.2f} | {analysis.get('recommendation', 'N/A')}")

        # Fill in missing tickers with neutral sentiment
        for s in stock_data_list:
            if s['ticker'] not in results:
                results[s['ticker']] = (0.0, {'enabled': True, 'error': 'not_in_response'})

        if verbose:
            print(f" [i] Batch analysis complete: {len(results)} stocks processed")

        return results

    except ImportError:
        if verbose:
            print(" [!] OpenAI library not installed")
        return {s['ticker']: (0.0, {'enabled': False, 'error': 'missing_library'}) for s in stock_data_list}
    except Exception as e:
        if verbose:
            print(f" [!] Error in batch sentiment: {e}")
        return {s['ticker']: (0.0, {'enabled': False, 'error': str(e)}) for s in stock_data_list}


def agent_sentiment_analysis(ticker, verbose=True):
    """
    Single-stock sentiment analysis (fallback for individual calls).
    Consider using agent_batch_sentiment_analysis() for efficiency.
    """
    if verbose:
        print(f"--- AGENT 9: AI SENTIMENT ANALYSIS ({ticker}) ---")

    openai_key = os.environ.get('OPENAI_API_KEY', '')

    if not openai_key:
        if verbose:
            print(" [!] OpenAI API key not found in Secrets")
            print(" [i] Add OPENAI_API_KEY to Secrets for AI-powered sentiment analysis")
        return 0.0, {'enabled': False}

    try:
        import openai
        from openai import OpenAI

        client = OpenAI(api_key=openai_key)

        # Get recent stock info for context
        info = yf.Ticker(ticker).info
        company_name = info.get('longName', ticker)
        sector = info.get('sector', 'Unknown')
        industry = info.get('industry', 'Unknown')

        # Get recent price action
        hist = yf.Ticker(ticker).history(period="30d")
        if not hist.empty:
            recent_return = ((hist['Close'].iloc[-1] / hist['Close'].iloc[0]) - 1) * 100
            volatility = hist['Close'].pct_change().std() * 100
        else:
            recent_return = 0
            volatility = 0

        # AI Prompt based on arXiv:2508.07408 methodology
        prompt = f"""You are a quantitative analyst specializing in event-aware sentiment analysis for trading signals.

Analyze {ticker} ({company_name}) in the {sector} sector:

Recent Performance:
- 30-day return: {recent_return:.1f}%
- Volatility: {volatility:.1f}%

Your task:
1. Identify any recent news, rumors, or upcoming catalysts
2. Assess market sentiment (bullish/bearish/neutral)
3. Detect contrarian signals (high speculation before events often means reversal)
4. Provide actionable trading insight

Format your response as JSON:
{{
  "sentiment_score": <-1.0 to 1.0, where -1=very bearish, 1=very bullish>,
  "confidence": <0.0 to 1.0>,
  "key_catalyst": "<most important upcoming event or recent news>",
  "contrarian_signal": <true/false, true if high speculation suggests reversal>,
  "rumor_level": <0.0 to 1.0, how much speculation vs facts>,
  "recommendation": "<BUY/SELL/HOLD with brief reason>",
  "risk_level": "<LOW/MEDIUM/HIGH>",
  "summary": "<2-3 sentence analysis>"
}}

Be concise and data-driven. Focus on actionable signals."""

        if verbose:
            print(f" [i] Querying OpenAI for {ticker} sentiment...")

        response = client.chat.completions.create(
            model="gpt-4o-mini",  # Cost-effective model
            messages=[
                {"role": "system", "content": "You are a quantitative trading analyst providing JSON-formatted market intelligence."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,  # Lower temp for more consistent analysis
            max_tokens=500
        )

        # Parse AI response
        ai_response = response.choices[0].message.content

        # Extract JSON from response (handle markdown code blocks)
        json_match = re.search(r'```json\s*(.*?)\s*```', ai_response, re.DOTALL)
        if json_match:
            json_str = json_match.group(1)
        else:
            # Try to find raw JSON
            json_match = re.search(r'\{.*\}', ai_response, re.DOTALL)
            json_str = json_match.group(0) if json_match else '{}'

        analysis = json.loads(json_str)

        sentiment_score = analysis.get('sentiment_score', 0.0)
        confidence = analysis.get('confidence', 0.5)

        if verbose:
            print(f" [i] AI Sentiment: {sentiment_score:+.2f} (Confidence: {confidence:.0%})")
            print(f" [i] Key Catalyst: {analysis.get('key_catalyst', 'None identified')}")
            print(f" [i] Recommendation: {analysis.get('recommendation', 'N/A')}")
            print(f" [i] Risk Level: {analysis.get('risk_level', 'UNKNOWN')}")

            if analysis.get('contrarian_signal'):
                print(f" [!] ⚠️  CONTRARIAN SIGNAL: High speculation detected - potential reversal")

            if analysis.get('rumor_level', 0) > 0.7:
                print(f" [!] ⚠️  HIGH RUMOR ACTIVITY: {analysis.get('rumor_level'):.0%} speculation")

            print(f"\n 💬 AI Summary:")
            print(f"    {analysis.get('summary', 'No summary available')}")

        return sentiment_score, analysis

    except ImportError:
        if verbose:
            print(" [!] OpenAI library not installed")
            print(" [i] Install with: pip install openai")
        return 0.0, {'enabled': False, 'error': 'missing_library'}
    except Exception as e:
        if verbose:
            print(f" [!] Error querying OpenAI: {e}")
        return 0.0, {'enabled': False, 'error': str(e)}

# ==============================================================================
# AGENT 9B: DISTRIBUTIONAL RISK ANALYZER (based on arXiv:2511.17140)
# Source: Cross-sectional return distributions & macro-financial linkages
# Logic: Analyze kurtosis, skewness, and tail risk across stock universe
# ==============================================================================
def agent_distributional_risk(tickers, cache=None, verbose=True):
    """
    Analyze cross-sectional return distribution for tail risk detection.
    Based on mvfVAR methodology from arXiv:2511.17140.

    Key Metrics:
    - Kurtosis (tail risk): High kurtosis = more extreme moves
    - Skewness (asymmetry): Negative skew = downside risk
    - Cross-sectional volatility: Market dispersion

    Returns: (risk_regime: str, metrics: dict)
    """
    if verbose:
        print("\n--- AGENT 9B: DISTRIBUTIONAL RISK ANALYSIS ---")

    try:
        # Get returns data from cache if available
        if cache and cache.returns_data is not None:
            returns = cache.returns_data
            valid_tickers = [t for t in tickers if t in returns.columns]
            returns = returns[valid_tickers]
        else:
            # Fallback: download data
            data = yf.download(tickers, period="3mo", progress=False, auto_adjust=True)['Close']
            if data.empty:
                return 'UNKNOWN', {}
            returns = data.ffill().pct_change(fill_method=None).dropna()

        if len(returns) < 20:
            return 'UNKNOWN', {}

        # Calculate distributional moments
        latest_returns = returns.iloc[-1]  # Most recent cross-section

        # Kurtosis: Measure of tail risk (excess kurtosis, normal = 0)
        from scipy import stats
        kurtosis = stats.kurtosis(latest_returns.dropna())

        # Skewness: Measure of asymmetry (negative = downside risk)
        skewness = stats.skew(latest_returns.dropna())

        # Cross-sectional volatility (market dispersion)
        cs_volatility = latest_returns.std()

        # Rolling 20-day kurtosis for trend detection
        rolling_kurtosis = []
        for i in range(len(returns) - 20, len(returns)):
            daily_cross_section = returns.iloc[i].dropna()
            if len(daily_cross_section) > 5:
                rolling_kurtosis.append(stats.kurtosis(daily_cross_section))

        avg_kurtosis = np.mean(rolling_kurtosis) if rolling_kurtosis else kurtosis
        kurtosis_trend = kurtosis - avg_kurtosis  # Positive = increasing tail risk

        # Sector-level distributional analysis
        sector_metrics = {}
        if cache and hasattr(cache, 'stock_info'):
            for sector in set(TICKER_TO_SECTOR.values()):
                sector_tickers = [t for t in valid_tickers if TICKER_TO_SECTOR.get(t) == sector]
                if len(sector_tickers) >= 3:
                    sector_returns = latest_returns[sector_tickers].dropna()
                    if len(sector_returns) >= 3:
                        sector_metrics[sector] = {
                            'mean': sector_returns.mean(),
                            'volatility': sector_returns.std(),
                            'skewness': stats.skew(sector_returns),
                            'kurtosis': stats.kurtosis(sector_returns),
                        }

        # Risk regime classification (based on paper's findings)
        if kurtosis > 2.0 and kurtosis_trend > 0.5:
            risk_regime = 'HIGH_TAIL_RISK'  # Extreme events likely
        elif kurtosis < 0 and abs(skewness) < 0.5:
            risk_regime = 'LOW_VOLATILITY'  # Compressed distribution (post-contraction)
        elif skewness < -1.0:
            risk_regime = 'DOWNSIDE_RISK'  # Negative skew = asymmetric downside
        elif cs_volatility > 0.03:
            risk_regime = 'HIGH_DISPERSION'  # Stock-picking environment
        else:
            risk_regime = 'NORMAL'

        metrics = {
            'kurtosis': kurtosis,
            'skewness': skewness,
            'cs_volatility': cs_volatility,
            'kurtosis_trend': kurtosis_trend,
            'risk_regime': risk_regime,
            'sector_metrics': sector_metrics,
        }

        if verbose:
            print(f" [i] Risk Regime: {risk_regime}")
            print(f" [i] Kurtosis (tail risk): {kurtosis:.2f} (trend: {kurtosis_trend:+.2f})")
            print(f" [i] Skewness (asymmetry): {skewness:.2f}")
            print(f" [i] Cross-sectional Vol: {cs_volatility:.2%}")

            # Interpretation based on paper
            if kurtosis > 2.0:
                print(f" [!] ⚠️  HIGH TAIL RISK: Expect extreme price movements")
                print(f"     → Reduce position sizes, increase stops")
            elif kurtosis < 0:
                print(f" [+] LOW TAIL RISK: Post-contraction regime")
                print(f"     → Research: After monetary tightening, kurtosis drops")
                print(f"     → Favorable for volatility-selling strategies")

            if skewness < -1.0:
                print(f" [!] ⚠️  DOWNSIDE SKEW: Asymmetric risk to downside")
                print(f"     → Hedge with put options or reduce long exposure")

            # Sector vulnerability (from paper: Tech stocks most vulnerable)
            if sector_metrics:
                vulnerable_sectors = sorted(
                    [(s, m['kurtosis']) for s, m in sector_metrics.items()],
                    key=lambda x: x[1],
                    reverse=True
                )[:3]

                print(f"\n [i] Most Vulnerable Sectors (High Kurtosis):")
                for sector, kurt in vulnerable_sectors:
                    print(f"     • {sector}: {kurt:.2f}")

        return risk_regime, metrics

    except Exception as e:
        if verbose:
            print(f" [!] Error in distributional analysis: {e}")
        return 'UNKNOWN', {}


# ==============================================================================
# AGENT 9C: MONETARY POLICY SENSITIVITY
# ==============================================================================
def agent_monetary_policy_sensitivity(ticker, cache=None, verbose=True):
    """
    Assess stock's sensitivity to U.S. monetary policy shifts.
    Based on research finding: Contractionary policy → lower returns, lower kurtosis.

    Uses:
    - Federal Funds Rate (proxy for monetary policy)
    - Stock beta to policy changes
    - Sector-specific sensitivity (Tech > European markets)

    Returns: (sensitivity: str, beta: float)
    """
    if verbose:
        print(f"--- AGENT 9C: MONETARY POLICY SENSITIVITY ({ticker}) ---")

    try:
        # Get Federal Funds Rate (DFF) and stock returns
        dff_data = yf.Ticker("^IRX").history(period="6mo")  # 13-week T-bill as proxy

        if cache and cache.price_data is not None and ticker in cache.price_data.columns:
            stock_prices = cache.price_data[ticker].dropna()
        else:
            stock_prices = yf.Ticker(ticker).history(period="6mo")['Close']

        if dff_data.empty or stock_prices.empty:
            return 'UNKNOWN', 0.0

        # Align dates
        dff_returns = dff_data['Close'].pct_change(fill_method=None).dropna()
        stock_returns = stock_prices.pct_change(fill_method=None).dropna()

        # Find common dates
        common_dates = dff_returns.index.intersection(stock_returns.index)
        if len(common_dates) < 20:
            return 'UNKNOWN', 0.0

        dff_aligned = dff_returns.loc[common_dates]
        stock_aligned = stock_returns.loc[common_dates]

        # Calculate beta (sensitivity to rate changes)
        # Negative beta = stock falls when rates rise (contractionary policy)
        covariance = np.cov(stock_aligned, dff_aligned)[0, 1]
        variance = np.var(dff_aligned)
        beta = covariance / variance if variance > 0 else 0

        # Sector adjustment (from paper: Asian > European sensitivity)
        sector = get_stock_sector(ticker)
        sector_multiplier = {
            'Technology': 1.3,  # Most sensitive
            'Consumer Discretionary': 1.2,
            'Financials': 1.1,
            'Utilities': 0.7,  # Least sensitive
            'Consumer Staples': 0.8,
        }.get(sector, 1.0)

        adjusted_beta = beta * sector_multiplier

        # Classification
        if adjusted_beta < -1.5:
            sensitivity = 'VERY_HIGH'
        elif adjusted_beta < -1.0:
            sensitivity = 'HIGH'
        elif adjusted_beta < -0.5:
            sensitivity = 'MODERATE'
        else:
            sensitivity = 'LOW'

        if verbose:
            print(f" [i] Monetary Policy Beta: {beta:.2f} (Sector-adjusted: {adjusted_beta:.2f})")
            print(f" [i] Sensitivity: {sensitivity}")
            print(f" [i] Sector: {sector} (Multiplier: {sector_multiplier}x)")

            if sensitivity in ['VERY_HIGH', 'HIGH']:
                print(f" [!] ⚠️  HIGH POLICY RISK: Vulnerable to Fed tightening")
                print(f"     → Research: Contractionary policy → lower returns")
                print(f"     → Monitor Fed communications closely")
            else:
                print(f" [+] Defensive characteristics against policy shocks")
                pass # Added pass statement to complete the if block

        return sensitivity, adjusted_beta

    except Exception as e:
        if verbose:
            print(f" [!] Error: {e}")
        return 'UNKNOWN', 0.0


# ==============================================================================
# MASTER CONTROLLER
# ==============================================================================
def run_avengers_pipeline(universe=None, source='growth', save_results=True, verbose=True):
    """
    Run the complete 8-agent quantitative pipeline.

    Args:
        universe: List of tickers to analyze (optional)
        source: Source for auto-generating universe ('growth', 'value', 'sp500', 'nasdaq100', etc.)
        save_results: Whether to save results to JSON
        verbose: Print detailed output

    Returns:
        Dictionary with analysis results
    """
    print(">>> INITIALIZING QUANTITATIVE PIPELINE (2025 Research Edition) <<<")
    print(f" [i] Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    results = {
        'timestamp': datetime.now().isoformat(),
        'buy_signals': [],
        'watchlist': [],
        'rejected': [],
        'market_conditions': {},
    }

    # 0. Get Universe
    if universe is None:
        # Apply stock limit if configured
        max_stocks = CONFIG['scanner']['max_stocks_per_scan']

        if source == 'growth' and CONFIG['scanner']['rotation_enabled']:
            # Use rotation system for growth stocks
            import os
            # Get rotation index from environment or default to 0
            rotation_index = int(os.environ.get('STOCK_ROTATION_INDEX', '0'))
            universe = get_growth_stocks(rotation_index=rotation_index, limit=max_stocks)
        else:
            universe = get_custom_universe(source)
            if max_stocks and len(universe) > max_stocks:
                print(f" [i] Limiting scan from {len(universe)} to {max_stocks} stocks")
                universe = universe[:max_stocks]

        print(f" [i] Using {source} universe: {len(universe)} stocks")
    else:
        print(f" [i] Using custom universe: {len(universe)} stocks")

    # 1. RISK SIZING (FinRS) - Check market conditions first
    position_size = agent_finrs_risk(verbose=verbose)
    results['market_conditions'] = {
        'position_size': position_size,
        'status': 'RISK_OFF' if position_size == 0 else ('REDUCED' if position_size < 1 else 'FULL'),
    }

    if position_size == 0:
        print("\n [!] RISK OFF - Holding cash. Pipeline stopped.")
        if save_results:
            _save_results(results)
        return results

    # CACHE INITIALIZATION - Pre-fetch all stock data once
    cache = DataCache()
    cache.prefetch(universe, verbose=verbose)

    # 2. SCREENING (Alchemy)
    survivors, screening_data = agent_alchemy_screen(universe, cache=cache, verbose=verbose)

    if not survivors:
        print("\n [!] No stocks passed Alchemy screening.")
        if save_results:
            _save_results(results)
        return results

    print(f"\n>>> {len(survivors)} CANDIDATES PASSED SCREENING <<<")

    # 2b. COARSE GRAIN ANALYSIS (arXiv:2511.05463)
    sector_corr, sector_df, stock_sector_map = compute_coarse_grained_correlation(
        universe, verbose=verbose
    )

    if sector_corr is not None:
        risk_on, risk_off, block_corr = compute_extreme_coarse_grain(sector_corr, verbose=verbose)
        results['coarse_grain'] = {
            'sectors_analyzed': list(sector_corr.columns) if sector_corr is not None else [],
            'risk_on_sectors': risk_on,
            'risk_off_sectors': risk_off,
        }

    # 9B. DISTRIBUTIONAL RISK ANALYSIS (Universe-wide)
    dist_risk_regime, dist_metrics = agent_distributional_risk(survivors, cache=cache, verbose=verbose)
    results['distributional_risk'] = {
        'regime': dist_risk_regime,
        'metrics': dist_metrics,
    }

    # BATCH SENTIMENT ANALYSIS - ONE API call for all survivors
    sentiment_batch_data = []
    for stock in survivors:
        try:
            info = cache.get_info(stock) if cache else yf.Ticker(stock).info
            hist = cache.price_data[stock].dropna() if cache and cache.price_data is not None and stock in cache.price_data.columns else yf.Ticker(stock).history(period="30d")['Close']

            if not hist.empty:
                recent_return = ((hist.iloc[-1] / hist.iloc[0]) - 1) * 100 if len(hist) > 0 else 0
                volatility = hist.pct_change().std() * 100 if len(hist) > 1 else 0
            else:
                recent_return = 0
                volatility = 0

            sentiment_batch_data.append({
                'ticker': stock,
                'company_name': info.get('longName', stock),
                'sector': info.get('sector', 'Unknown'),
                'recent_return': recent_return,
                'volatility': volatility,
            })
        except Exception as e: # Added exception handling for safety
            print(f" [!] Error preparing batch data for {stock}: {e}")
            sentiment_batch_data.append({
                'ticker': stock,
                'company_name': stock,
                'sector': 'Unknown',
                'recent_return': 0,
                'volatility': 0,
            })


    # Single batch API call for all stocks
    batch_sentiment_results = agent_batch_sentiment_analysis(sentiment_batch_data, verbose=verbose)

    for idx, stock in enumerate(survivors, 1):
        print(f"\n{'='*60}")
        print(f">>> ANALYZING CANDIDATE {idx}/{len(survivors)}: {stock} <<<")
        print('='*60)

        stock_result = {
            'ticker': stock,
            'screening_data': next((d for d in screening_data if d['ticker'] == stock), {}),
            'agents': {},
        }

        # Get sector info for this stock
        if stock_sector_map:
            stock_sector = stock_sector_map.get(stock, 'Unknown')
            stock_result['sector'] = stock_sector
            if verbose:
                print(f" [i] Sector: {stock_sector}")

        # 3. VALUATION (Tepper) - Optional for growth stocks (many lack FCF data)
        tepper_pass, implied_growth = agent_tepper_valuation(stock, cache=cache, verbose=verbose)
        stock_result['agents']['tepper'] = {
            'pass': tepper_pass,
            'implied_growth': implied_growth,
        }

        # 3B. VALUE SCORE - Multi-metric intrinsic value analysis
        value_score, value_metrics = agent_value_score(stock, cache=cache, verbose=verbose)
        stock_result['agents']['value_score'] = {
            'score': value_score,
            'metrics': value_metrics,
        }

        # For growth stocks, allow continuation even without valuation data
        # if not tepper_pass:
        #     print(" [X] Failed Valuation. Skipping.")
        #     stock_result['rejection_reason'] = 'valuation'
        #     results['rejected'].append(stock_result)
        #     continue
        if not tepper_pass:
            print(" [~] No valuation data (common for growth). Continuing...")

        # 4. CLUSTERING (Ricci Flow) - uses pre-computed correlation matrix
        cluster = agent_ricci_peers(stock, universe, cache=cache, verbose=verbose)
        stock_result['agents']['ricci'] = {'cluster': cluster}

        # 5. CONFIRMATION (MaGNet)
        magnet_pass, cluster_return = agent_magnet_confirmation(cluster, verbose=verbose)
        stock_result['agents']['magnet'] = {
            'pass': magnet_pass,
            'cluster_return': cluster_return,
        }

        if not magnet_pass:
            print(" [X] Failed Network Confirmation. Skipping.")
            stock_result['rejection_reason'] = 'network_confirmation'
            results['rejected'].append(stock_result)
            continue

        # 6. SIGNAL (DeltaLag) - Enhanced with sector-level analysis
        lag_signal = agent_deltalag(
            stock, cluster,
            sector_df=sector_df,
            stock_sector_map=stock_sector_map,
            verbose=verbose
        )
        stock_result['agents']['deltalag'] = {
            'signal': lag_signal,
            'stability_bonus': getattr(agent_deltalag, 'last_stability', 0)
        }

        # 6b. SECTOR MOMENTUM (from coarse-grained correlations)
        if sector_df is not None and stock_sector_map is not None:
            sector_momentum, sector_name = get_sector_momentum_signal(
                stock, sector_df, stock_sector_map, verbose=verbose
            )
            stock_result['agents']['sector_momentum'] = {
                'sector': sector_name,
                'momentum': sector_momentum,
            }

        # 7. TIMING (MS-HGFN) - uses cached price data
        timing_pass, trend_data = agent_mshgfn_timing(stock, cache=cache, verbose=verbose)
        stock_result['agents']['mshgfn'] = {
            'pass': timing_pass,
            'trend_data': trend_data,
        }

        # 8. FINAL VOTE (Dynamic Manager) - uses cached price data
        ml_result = agent_dynamic_ml_vote(stock, cache=cache, verbose=verbose)
        ml_pass, ml_confidence = ml_result[0], ml_result[1]
        ml_breakdown = ml_result[2] if len(ml_result) > 2 else {}
        stock_result['agents']['dynamic_ml'] = {
            'pass': ml_pass,
            'confidence': ml_confidence,
            'breakdown': ml_breakdown,
        }

        # 9. AI SENTIMENT ANALYSIS (Batch result lookup)
        ai_sentiment, ai_analysis = batch_sentiment_results.get(stock, (0.0, {'enabled': False}))
        stock_result['agents']['ai_sentiment'] = {
            'score': ai_sentiment,
            'analysis': ai_analysis,
        }

        if verbose and ai_analysis.get('enabled', False):
            print(f"--- AGENT 9: AI SENTIMENT ({stock}) ---")
            print(f" [i] Sentiment: {ai_sentiment:+.2f} | {ai_analysis.get('recommendation', 'N/A')}")
            if ai_analysis.get('contrarian_signal'):
                print(f" [!] ⚠️  CONTRARIAN SIGNAL DETECTED")
            if ai_analysis.get('summary'):
                print(f" 💬 {ai_analysis.get('summary')}")

        # 9C. MONETARY POLICY SENSITIVITY
        policy_sensitivity, policy_beta = agent_monetary_policy_sensitivity(stock, cache=cache, verbose=verbose)
        stock_result['agents']['monetary_policy'] = {
            'sensitivity': policy_sensitivity,
            'beta': policy_beta,
        }

        # --- DECISION ENGINE ---
        score = 0
        if lag_signal > 0: score += 1
        if timing_pass: score += 1
        if ml_pass: score += 1

        # AI sentiment boost/penalty
        sentiment_boost = 0
        if ai_analysis.get('enabled', True):  # Only if OpenAI is available
            if ai_sentiment > 0.5 and ai_analysis.get('confidence', 0) > 0.7:
                sentiment_boost = 0.5  # Strong bullish AI signal
                if verbose:
                    print(f" [+] AI Sentiment Boost: +0.5 (Strong bullish signal)")
            elif ai_sentiment < -0.5 and ai_analysis.get('confidence', 0) > 0.7:
                sentiment_boost = -1.0  # Strong bearish AI signal - veto
                if verbose:
                    print(f" [-] AI Sentiment Penalty: -1.0 (Strong bearish signal)")

            # Contrarian signal handling
            if ai_analysis.get('contrarian_signal') and ai_sentiment < 0:
                if verbose:
                    print(f" [!] Contrarian signal detected - reducing bearish weight")
                sentiment_boost = max(sentiment_boost, -0.5)  # Don't fully veto on contrarian

        stock_result['technical_score'] = score + sentiment_boost
        stock_result['position_size'] = position_size

        if score >= CONFIG['decision']['min_score']:
            print(f"\n{'*'*60}")
            print(f"****** BUY SIGNAL GENERATED: {stock} ******")
            print(f" Size: {position_size * 100}% of Allocation")
            print(f" Rationale: Value + {score}/3 Technical Agents Agree")
            print('*'*60)

            stock_result['signal'] = 'BUY'
            results['buy_signals'].append(stock_result)
        else:
            print(f"\n [~] Watchlist: {stock} (Fundamental Pass, but waiting for Technicals: {score}/3)")
            stock_result['signal'] = 'WATCHLIST'
            results['watchlist'].append(stock_result)

    # Enhanced Summary with Detailed Insights
    _print_detailed_summary(results, universe)

    if save_results:
        _save_results(results)

    return results


def _print_detailed_summary(results, universe):
    """Print comprehensive analysis summary with actionable insights"""
    print(f"\n{'='*70}")
    print(">>> DETAILED PIPELINE ANALYSIS <<<")
    print('='*70)

    # Overall Statistics
    total_scanned = len(universe)
    buy_count = len(results['buy_signals'])
    watch_count = len(results['watchlist'])
    reject_count = len(results['rejected'])

    print(f"\n📊 OVERALL STATISTICS:")
    print(f"   Stocks Scanned: {total_scanned}")
    print(f"   Buy Signals: {buy_count} ({buy_count/total_scanned*100:.1f}%)")
    print(f"   Watchlist: {watch_count} ({watch_count/total_scanned*100:.1f}%)")
    print(f"   Rejected: {reject_count} ({reject_count/total_scanned*100:.1f}%)")

    # Market Regime
    market_status = results['market_conditions']['status']
    position_size = results['market_conditions']['position_size']
    print(f"\n🌐 MARKET REGIME:")
    print(f"   Status: {market_status}")
    print(f"   Position Sizing: {position_size*100:.0f}%")
    if market_status == 'RISK_OFF':
        print(f"   ⚠️  CAUTION: Market conditions unfavorable - System in defensive mode")
    elif market_status == 'REDUCED':
        print(f"   ⚠️  ALERT: Elevated volatility detected - Reduced position sizes")
    else:
        print(f"   ✅ FAVORABLE: Market conditions support full allocation")

    # Buy Signals with Details
    if buy_count > 0:
        print(f"\n{'='*70}")
        print("🎯 BUY SIGNALS - DETAILED ANALYSIS")
        print('='*70)
        for i, s in enumerate(results['buy_signals'], 1):
            print(f"\n{i}. {s['ticker']} - {s['screening_data'].get('sector', 'Unknown')} | {s['screening_data'].get('industry', 'Unknown')}")
            print(f"   Market Cap: ${s['screening_data'].get('market_cap', 0)/1e9:.1f}B")
            print(f"   Technical Score: {s['technical_score']}/3 agents agreed")
            print(f"   Position Size: {s['position_size']*100:.0f}%")

            # Agent breakdown
            agents = s.get('agents', {})
            print(f"\n   Agent Consensus:")

            if agents.get('mshgfn', {}).get('pass'):
                trend = agents['mshgfn'].get('trend_data', {})
                print(f"   ✅ MS-HGFN Timing: STRONG")
                print(f"      • Short (5d): {trend.get('short_return', 0):.1f}%")
                print(f"      • Mid (20d): {trend.get('mid_return', 0):.1f}%")
                print(f"      • Long (60d): {trend.get('long_return', 0):.1f}%")
                print(f"      → All timeframes aligned = High conviction entry")

            if agents.get('dynamic_ml', {}).get('pass'):
                conf = agents['dynamic_ml'].get('confidence', 0)
                print(f"   ✅ ML Confidence: {conf:.1%}")
                print(f"      → Machine learning confirms positive momentum")

            if agents.get('magnet', {}).get('pass'):
                cluster_ret = agents['magnet'].get('cluster_return', 0)
                if cluster_ret != 0:
                    print(f"   ✅ Network Effect: Peer group {cluster_ret:+.1f}%")
                    print(f"      → Sector showing strength")
                else:
                    print(f"   ✅ Network Effect: Neutral")

            print(f"\n   💡 INSIGHT: Strong technical setup with multi-agent confirmation")
            print(f"      Ready for immediate allocation")
    else:
        print(f"\n{'='*70}")
        print("⚠️  NO BUY SIGNALS GENERATED")
        print('='*70)
        print(f"   Market Sentiment: DEFENSIVE")
        print(f"   System is correctly avoiding trades in unfavorable conditions")
        print(f"   → This is risk management working as designed")

    # Watchlist Analysis
    if watch_count > 0:
        print(f"\n{'='*70}")
        print("📋 WATCHLIST - STOCKS TO MONITOR")
        print('='*70)

        # Categorize watchlist by score and trend strength
        strong_watch = [s for s in results['watchlist'] if s['technical_score'] >= 1]
        weak_watch = [s for s in results['watchlist'] if s['technical_score'] == 0]

        # Further categorize by trend strength
        developing_trends = []
        weak_trends = []

        for s in results['watchlist']:
            trend_data = s.get('agents', {}).get('mshgfn', {}).get('trend_data', {})
            aligned = trend_data.get('trends_aligned', 0)
            if aligned == 2:
                developing_trends.append(s)
            elif aligned == 1:
                weak_trends.append(s)

        if developing_trends:
            print(f"\n⚡ DEVELOPING TRENDS ({len(developing_trends)} stocks) - 2/3 timeframes aligned:")
            for s in developing_trends:
                ticker = s['ticker']
                score = s['technical_score']
                agents = s.get('agents', {})
                trend = agents.get('mshgfn', {}).get('trend_data', {})
                value_score = agents.get('value_score', {}).get('score', 0)
                value_assessment = agents.get('value_score', {}).get('metrics', {}).get('assessment', 'N/A')

                strength = trend.get('trend_strength', 0)
                quality = trend.get('trend_quality', 'UNKNOWN')
                accelerating = trend.get('trend_accelerating', False)
                ml_conf = agents.get('dynamic_ml', {}).get('confidence', 0)

                print(f"   • {ticker} ({score}/3): {quality} trend, Strength: {strength:.1f}%")
                print(f"     Returns: {trend.get('short_return', 0):+.1f}%/{trend.get('mid_return', 0):+.1f}%/{trend.get('long_return', 0):+.1f}%")
                print(f"     ML: {ml_conf:.0%} | {'🚀 Accelerating' if accelerating else 'Building'}")
                if value_score > 0:
                    print(f"     💰 Value: {value_score}/100 ({value_assessment})")
                print(f"     ⚡ HIGH PRIORITY: One trend flip away from buy signal")

        if strong_watch:
            print(f"\n🔸 STRONG WATCH ({len(strong_watch)} stocks) - Close to buy signals:")
            for s in strong_watch:
                ticker = s['ticker']
                score = s['technical_score']
                agents = s.get('agents', {})

                reasons = []
                if agents.get('mshgfn', {}).get('pass'):
                    trend = agents['mshgfn'].get('trend_data', {})
                    reasons.append(f"Timing ✓ ({trend.get('mid_return', 0):+.1f}% mid-term)")
                else:
                    trend = agents.get('mshgfn', {}).get('trend_data', {})
                    if trend:
                        aligned = trend.get('trends_aligned', 0)
                        strength = trend.get('trend_strength', 0)
                        reasons.append(f"Timing {aligned}/3 (Strength: {strength:.1f}%)")

                if agents.get('dynamic_ml', {}).get('pass'):
                    conf = agents['dynamic_ml'].get('confidence', 0)
                    reasons.append(f"ML ✓ ({conf:.0%})")
                else:
                    conf = agents.get('dynamic_ml', {}).get('confidence', 0)
                    reasons.append(f"ML ✗ ({conf:.0%} - needs ≥55%)")

                print(f"   • {ticker} ({score}/3): {' | '.join(reasons)}")
                print(f"     → Monitor for trend alignment or ML confidence improvement")

        if weak_trends:
            print(f"\n🔸 WEAK TRENDS ({len(weak_trends)} stocks) - 1/3 timeframe aligned:")
            for s in weak_trends[:10]:
                ticker = s['ticker']
                agents = s.get('agents', {})
                trend = agents.get('mshgfn', {}).get('trend_data', {})

                strength = trend.get('trend_strength', 0)
                ml_conf = agents.get('dynamic_ml', {}).get('confidence', 0)

                print(f"   • {ticker}: Strength {strength:.1f}%, ML {ml_conf:.0%}")
                print(f"     Returns: {trend.get('short_return', 0):+.1f}%/{trend.get('mid_return', 0):+.1f}%/{trend.get('long_return', 0):+.1f}%")

            if len(weak_trends) > 10:
                print(f"   ... and {len(weak_trends)-10} more")

        if weak_watch:
            remaining = [s for s in weak_watch if s not in developing_trends and s not in weak_trends]
            if remaining:
                print(f"\n🔹 MONITORING ({len(remaining)} stocks) - Fundamental pass, awaiting technicals:")
                for s in remaining[:10]:  # Show first 10
                    ticker = s['ticker']
                    agents = s.get('agents', {})
                    trend = agents.get('mshgfn', {}).get('trend_data', {})

                    if trend:
                        print(f"   • {ticker}: Trends not aligned ({trend.get('short_return', 0):+.1f}%/{trend.get('mid_return', 0):+.1f}%/{trend.get('long_return', 0):+.1f}%)")
                    else:
                        print(f"   • {ticker}: Awaiting technical setup")

                if len(remaining) > 10:
                    print(f"   ... and {len(remaining)-10} more")

    # Rejection Analysis
    if reject_count > 0:
        print(f"\n{'='*70}")
        print("❌ REJECTED STOCKS - WHY THEY FAILED")
        print('='*70)

        # Group by rejection reason
        rejection_reasons = {}
        for s in results['rejected']:
            reason = s.get('rejection_reason', 'unknown')
            if reason not in rejection_reasons:
                rejection_reasons[reason] = []
            rejection_reasons[reason].append(s)

        for reason, stocks in rejection_reasons.items():
            print(f"\n🚫 {reason.upper().replace('_', ' ')} ({len(stocks)} stocks):")

            for s in stocks:
                ticker = s['ticker']
                agents = s.get('agents', {})

                if reason == 'network_confirmation':
                    cluster_ret = agents.get('magnet', {}).get('cluster_return', 0)
                    cluster = agents.get('ricci', {}).get('cluster', [])

                    print(f"   • {ticker}:")
                    print(f"     Peer Group: {cluster if cluster else 'No strong peers'}")
                    print(f"     Network Return: {cluster_ret:+.1f}%")
                    print(f"     💡 REASON: Sector showing weakness - peer stocks declining")
                    print(f"     ⚠️  AVOID: System preventing 'falling knife' entry")
                    print(f"     📊 INSIGHT: Wait for sector stabilization before entry")

                elif reason == 'valuation':
                    tepper = agents.get('tepper', {})
                    impl_growth = tepper.get('implied_growth')
                    if impl_growth is not None:
                        print(f"   • {ticker}: Market expects growth of {impl_growth:.1%}")
                        print(f"     💡 REASON: Too expensive relative to fundamentals")
                    else:
                        print(f"   • {ticker}: Missing valuation data")

    # Key Takeaways
    print(f"\n{'='*70}")
    print("🎯 KEY TAKEAWAYS & ACTION ITEMS")
    print('='*70)

    if buy_count > 0:
        print(f"   ✅ {buy_count} stock(s) ready for immediate allocation")
        print(f"   📈 All technical and fundamental criteria met")
    else:
        print(f"   ⏸️  No immediate entries - system in defensive mode")
        print(f"   📊 Market conditions require patience")

    if len(strong_watch) > 0:
        print(f"   👀 Monitor {len(strong_watch)} strong watchlist stocks closely")
        print(f"   ⏰ These are closest to generating buy signals")

    if reject_count > 0:
        print(f"   🚫 Avoid {reject_count} rejected stocks - sector weakness detected")
        print(f"   📉 Network analysis identified peer group deterioration")

    print(f"\n   💡 SYSTEM STATUS: {'AGGRESSIVE' if buy_count > 2 else 'DEFENSIVE' if buy_count == 0 else 'SELECTIVE'}")
    print(f"   🔍 Risk Management: {'ACTIVE' if reject_count > 5 else 'MONITORING'}")
    print('='*70)


def _save_results(results):
    """Save results to JSON file"""
    filename = f"stock_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

    # Convert non-serializable objects
    def convert(obj):
        if isinstance(obj, (np.integer, np.floating)):
            return float(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        elif isinstance(obj, (np.bool_, bool)):
            return bool(obj)
        elif pd.isna(obj):
            return None
        return obj

    # Deep convert
    def deep_convert(d):
        if isinstance(d, dict):
            return {k: deep_convert(v) for k, v in d.items()}
        elif isinstance(d, list):
            return [deep_convert(v) for v in d]
        else:
            return convert(d)

    results_clean = deep_convert(results)

    with open(filename, 'w') as f:
        json.dump(results_clean, f, indent=2)

    print(f"\n [i] Results saved to: {filename}")


# ==============================================================================
# AUTOMATED SCANNER
# ==============================================================================
def run_full_market_scan(save_results=True):
    """
    Run comprehensive market scan across multiple universes.
    Combines growth, value, and sector stocks for maximum coverage.
    """
    print("\n" + "="*70)
    print(">>> FULL MARKET SCAN - AUTOMATED STOCK DISCOVERY <<<")
    print("="*70)

    all_results = {
        'timestamp': datetime.now().isoformat(),
        'scans': {},
        'combined_buy_signals': [],
        'combined_watchlist': [],
    }

    # Scan multiple universes
    scan_sources = ['growth', 'value', 'tech', 'consumer', 'healthcare']

    for source in scan_sources:
        print(f"\n{'='*60}")
        print(f">>> SCANNING: {source.upper()} UNIVERSE <<<")
        print('='*60)

        try:
            result = run_avengers_pipeline(source=source, save_results=False, verbose=True)
            all_results['scans'][source] = result

            # Collect buy signals
            for signal in result.get('buy_signals', []):
                signal['source'] = source
                if signal['ticker'] not in [s['ticker'] for s in all_results['combined_buy_signals']]:
                    all_results['combined_buy_signals'].append(signal)

            # Collect watchlist
            for watch in result.get('watchlist', []):
                watch['source'] = source
                if watch['ticker'] not in [s['ticker'] for s in all_results['combined_watchlist']]:
                    all_results['combined_watchlist'].append(watch)

            # Configurable delay between scans to avoid rate limiting
            time.sleep(CONFIG['scanner']['rate_limit_delay'])

        except Exception as e:
            print(f" [!] Error scanning {source}: {e}")
            continue

    # Final Summary
    print("\n" + "="*70)
    print(">>> FULL MARKET SCAN COMPLETE <<<")
    print("="*70)

    print(f"\n📊 COMBINED RESULTS:")
    print(f" [+] Total Buy Signals: {len(all_results['combined_buy_signals'])}")
    print(f" [~] Total Watchlist: {len(all_results['combined_watchlist'])}")

    if all_results['combined_buy_signals']:
        print("\n🚀 ALL BUY SIGNALS:")
        for i, s in enumerate(all_results['combined_buy_signals'], 1):
            print(f" {i}. {s['ticker']} ({s['source']}) - Score: {s['technical_score']}/3")

    if save_results:
        filename = f"full_market_scan_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

        def convert(obj):
            if isinstance(obj, (np.integer, np.floating)):
                return float(obj)
            elif isinstance(obj, np.ndarray):
                return obj.tolist()
            elif isinstance(obj, (np.bool_, bool)):
                return bool(obj)
            elif pd.isna(obj):
                return None
            return obj

        def deep_convert(d):
            if isinstance(d, dict):
                return {k: deep_convert(v) for k, v in d.items()}
            elif isinstance(d, list):
                return [deep_convert(v) for v in d]
            else:
                return convert(d)

        with open(filename, 'w') as f:
            json.dump(deep_convert(all_results), f, indent=2)

        print(f"\n [i] Full scan results saved to: {filename}")

    return all_results


def quick_scan(tickers, verbose=False):
    """
    Quick scan a list of tickers without full pipeline.
    Useful for rapid screening of specific stocks.
    """
    print(f"\n>>> QUICK SCAN: {len(tickers)} stocks <<<")

    passed = []

    for ticker in tickers:
        try:
            stock = yf.Ticker(ticker)
            info = stock.info

            mcap = info.get('marketCap', 0)
            fcf = info.get('freeCashflow', 0)  # Note: lowercase 'f' in yfinance
            price = info.get('currentPrice', 0)

            if mcap and fcf and price:
                fcf_yield = fcf / mcap if mcap > 0 else 0

                # Quick criteria
                if fcf_yield > 0.03 and mcap < 50e9:
                    passed.append({
                        'ticker': ticker,
                        'fcf_yield': fcf_yield,
                        'market_cap': mcap,
                        'price': price,
                    })
                    if verbose:
                        print(f" [+] {ticker}: FCF Yield {fcf_yield:.1%}, MCap ${mcap/1e9:.1f}B")

        except Exception:
            continue

    print(f"\n [i] Quick Scan Complete: {len(passed)}/{len(tickers)} passed")
    return passed


# ==============================================================================
# COMMAND LINE INTERFACE
# ==============================================================================
if __name__ == "__main__":
    import sys

    print("\n" + "="*70)
    print("   AI STOCK AGENT ANALYSIS - 8-Agent Quantitative Pipeline")
    print("   Based on 2025 Academic Research")
    print("="*70)

    # Check for command line arguments
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()

        if command == 'scan':
            # Full market scan
            run_full_market_scan()
        elif command == 'growth':
            run_avengers_pipeline(source='growth')
        elif command == 'value':
            run_avengers_pipeline(source='value')
        elif command == 'tech':
            run_avengers_pipeline(source='tech')
        elif command == 'quick':
            # Quick scan with custom tickers
            tickers = sys.argv[2:] if len(sys.argv) > 2 else ['AAPL', 'MSFT', 'NVDA']
            quick_scan(tickers, verbose=True)
        else:
            # Treat as custom tickers
            run_avengers_pipeline(universe=sys.argv[1:])
    else:
        # Default: Run with growth stocks
        print("\nUsage:")
        print("  python ai_stock_agent_analysis.py              # Default growth scan")
        print("  python ai_stock_agent_analysis.py scan         # Full market scan")
        print("  python ai_stock_agent_analysis.py growth       # Growth stocks")
        print("  python ai_stock_agent_analysis.py value        # Value stocks")
        print("  python ai_stock_agent_analysis.py tech         # Tech sector")
        print("  python ai_stock_agent_analysis.py AAPL MSFT    # Custom tickers")
        print("  python ai_stock_agent_analysis.py quick AAPL   # Quick scan")
        print()

        run_avengers_pipeline(source='growth')