
"""
Centralized ticker list for all analysis scripts.
"""

TICKERS = [
    # Original tickers
    "AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL", "TSLA", "JPM", "XOM", "UNH", "LLY", "AVGO",
    
    # New tickers from Robinhood watchlist
    "GLXY", "OUST", "MSTR", "MSTY", "UPS", "DIS", "COIN", "SKYT", 
    "TSLL", "QQQ", "AMD", "BTAL", "ET", "SOUN", "SOXL", "HOOD", "HIMS", "ASTS", 
    "TIGR", "BTBT", "SPCE", "OKLO", "CODI", "EOSE", "OPEN", "SOFI", "INTC", "GPRO", 
    "NULG", "NFE", "BBAI", "CIFR", "BITF",
    
    # Growth stocks from agent analysis
    "PLTR", "DKNG", "SNOW", "DDOG", "SHOP", "NET", "DASH", "UBER", 
    "ABNB", "RBLX", "PATH", "BILL", "UPST", "AFRM", "OKTA", "ZS", "CRWD"
]

# Deduplicate and sort
TICKERS = sorted(list(set(TICKERS)))
