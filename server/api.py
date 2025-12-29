import os
import sys
import json
import glob
import subprocess
from datetime import datetime
from flask import Flask, jsonify, request
from flask_cors import CORS
from threading import Thread
import yfinance as yf

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from signal_tracker import SignalTracker
from finrs_portfolio_manager import FinRSPortfolioManager

price_cache = {}
price_cache_time = None

def get_current_prices(tickers):
    """Fetch current prices for a list of tickers with caching (5 min)"""
    global price_cache, price_cache_time
    
    if not tickers:
        return {}
    
    now = datetime.now()
    cache_valid = price_cache_time and (now - price_cache_time).seconds < 300
    
    missing = [t for t in tickers if t not in price_cache] if cache_valid else tickers
    
    if missing:
        try:
            data = yf.download(missing, period='1d', progress=False, threads=True)
            if len(data) > 0:
                if len(missing) == 1:
                    if 'Close' in data.columns:
                        price_cache[missing[0]] = float(data['Close'].iloc[-1])
                else:
                    if 'Close' in data.columns:
                        close_data = data['Close']
                        for ticker in missing:
                            try:
                                if ticker in close_data.columns:
                                    val = close_data[ticker].dropna()
                                    if len(val) > 0:
                                        price_cache[ticker] = float(val.iloc[-1])
                            except:
                                pass
            price_cache_time = now
        except Exception as e:
            print(f"Price fetch error: {e}")
    
    return {t: price_cache.get(t) for t in tickers}

app = Flask(__name__)
CORS(app)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

running_workflows = {}

def get_portfolio_manager():
    return FinRSPortfolioManager(
        initial_cash=10000,
        portfolio_file=os.path.join(BASE_DIR, 'finrs_portfolio.json'),
        trade_history_file=os.path.join(BASE_DIR, 'finrs_trade_history.json'),
        performance_file=os.path.join(BASE_DIR, 'finrs_performance.json')
    )

def get_signal_tracker():
    return SignalTracker(
        signals_dir=BASE_DIR,
        portfolio_file=os.path.join(BASE_DIR, 'finrs_portfolio.json'),
        tracker_file=os.path.join(BASE_DIR, 'signal_tracker.json')
    )

def get_latest_scan_file(pattern="stock_analysis_*.json"):
    files = glob.glob(os.path.join(BASE_DIR, pattern))
    if not files:
        return None
    return max(files, key=os.path.getctime)

def get_full_market_scan():
    files = glob.glob(os.path.join(BASE_DIR, "full_market_scan_*.json"))
    if not files:
        return None
    return max(files, key=os.path.getctime)

@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({"status": "ok", "timestamp": datetime.now().isoformat()})

@app.route('/api/scans', methods=['GET'])
def list_scans():
    files = glob.glob(os.path.join(BASE_DIR, "stock_analysis_*.json"))
    scans = []
    for f in sorted(files, key=os.path.getctime, reverse=True)[:20]:
        try:
            with open(f, 'r') as file:
                data = json.load(file)
                scans.append({
                    "filename": os.path.basename(f),
                    "timestamp": data.get("timestamp", ""),
                    "buy_signals": len(data.get("buy_signals", [])),
                    "watchlist": len(data.get("watchlist", [])),
                    "rejected": len(data.get("rejected", [])),
                })
        except Exception:
            pass
    return jsonify(scans)

@app.route('/api/scan/<filename>', methods=['GET'])
def get_scan(filename):
    filepath = os.path.join(BASE_DIR, filename)
    if not os.path.exists(filepath):
        return jsonify({"error": "File not found"}), 404
    try:
        with open(filepath, 'r') as f:
            return jsonify(json.load(f))
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/latest', methods=['GET'])
def get_latest():
    scan_file = get_latest_scan_file()
    if not scan_file:
        return jsonify({"error": "No scans found"}), 404
    try:
        with open(scan_file, 'r') as f:
            data = json.load(f)
            data["_filename"] = os.path.basename(scan_file)
            return jsonify(data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/full-market-scan', methods=['GET'])
def get_full_scan():
    scan_file = get_full_market_scan()
    if not scan_file:
        return jsonify({"error": "No full market scan found"}), 404
    try:
        with open(scan_file, 'r') as f:
            data = json.load(f)
            data["_filename"] = os.path.basename(scan_file)
            return jsonify(data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/all-signals', methods=['GET'])
def get_all_signals():
    """Aggregate all signals from all scan files (deduplicated by ticker, keeping most recent)"""
    files = glob.glob(os.path.join(BASE_DIR, "stock_analysis_*.json"))
    if not files:
        return jsonify({"buy_signals": [], "watchlist": [], "timestamp": None})
    
    all_buy_signals = {}
    all_watchlist = {}
    latest_timestamp = None
    
    for f in sorted(files, key=os.path.getctime):
        try:
            with open(f, 'r') as file:
                data = json.load(file)
                timestamp = data.get("timestamp")
                if timestamp:
                    latest_timestamp = timestamp
                
                for signal in data.get("buy_signals", []):
                    ticker = signal.get("ticker")
                    if ticker:
                        all_buy_signals[ticker] = signal
                        if ticker in all_watchlist:
                            del all_watchlist[ticker]
                
                for stock in data.get("watchlist", []):
                    ticker = stock.get("ticker")
                    if ticker and ticker not in all_buy_signals:
                        all_watchlist[ticker] = stock
        except Exception:
            pass
    
    return jsonify({
        "buy_signals": list(all_buy_signals.values()),
        "watchlist": list(all_watchlist.values()),
        "timestamp": latest_timestamp,
        "total_scans": len(files)
    })

@app.route('/api/portfolio', methods=['GET'])
def get_portfolio():
    portfolio_file = os.path.join(BASE_DIR, "finrs_portfolio.json")
    trade_history_file = os.path.join(BASE_DIR, "finrs_trade_history.json")
    performance_file = os.path.join(BASE_DIR, "finrs_performance.json")
    
    portfolio = {"positions": {}, "cash": 10000, "total_value": 10000}
    trade_history = []
    performance = {"equity_curve": [], "sharpe_ratio": 0, "max_drawdown": 0, "win_rate": 0, "total_trades": 0}
    
    if os.path.exists(portfolio_file):
        try:
            with open(portfolio_file, 'r') as f:
                portfolio = json.load(f)
        except: pass
    
    if os.path.exists(trade_history_file):
        try:
            with open(trade_history_file, 'r') as f:
                trade_history = json.load(f)
        except: pass
    
    if os.path.exists(performance_file):
        try:
            with open(performance_file, 'r') as f:
                performance = json.load(f)
        except: pass
    
    positions = portfolio.get('positions', {})
    positions_list = []
    total_position_value = 0
    total_pnl = 0
    
    tickers = list(positions.keys())
    current_prices = get_current_prices(tickers) if tickers else {}
    
    for ticker, pos in positions.items():
        entry_price = pos.get('entry_price', 0)
        shares = pos.get('shares', 0)
        current_price = current_prices.get(ticker) or entry_price
        
        cost_basis = shares * entry_price
        current_value = shares * current_price
        pnl = current_value - cost_basis
        pnl_pct = ((current_price / entry_price) - 1) * 100 if entry_price > 0 else 0
        
        total_position_value += current_value
        total_pnl += pnl
        
        positions_list.append({
            "ticker": ticker,
            "shares": shares,
            "entry_price": entry_price,
            "current_price": current_price,
            "cost_basis": cost_basis,
            "current_value": current_value,
            "pnl": pnl,
            "pnl_pct": pnl_pct,
            "entry_date": pos.get('entry_date', ''),
            "stop_loss": pos.get('stop_loss', 0),
            "profit_target": pos.get('profit_target', 0),
            "entry_reason": pos.get('entry_reason', '')
        })
    
    cash = portfolio.get('cash', 10000)
    total_value = cash + total_position_value
    initial_cash = 10000
    total_return = ((total_value / initial_cash) - 1) * 100 if initial_cash > 0 else 0
    
    return jsonify({
        "positions": positions_list,
        "cash": cash,
        "total_value": total_value,
        "total_position_value": total_position_value,
        "total_pnl": total_pnl,
        "total_return": total_return,
        "trade_history": trade_history[-20:],
        "performance": performance,
        "last_updated": portfolio.get('last_updated', '')
    })

@app.route('/api/signal-history', methods=['GET'])
def get_signal_history():
    tracker_file = os.path.join(BASE_DIR, "signal_tracker.json")
    if not os.path.exists(tracker_file):
        return jsonify({
            "signals_history": [],
            "signal_chains": {},
            "missed_signals": [],
            "execution_log": []
        })
    try:
        with open(tracker_file, 'r') as f:
            data = json.load(f)
            return jsonify(data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/apply-signals', methods=['POST'])
def apply_signals():
    try:
        tracker = get_signal_tracker()
        tracker_stats = tracker.update_from_latest_scan()
        
        manager = get_portfolio_manager()
        manager.process_buy_signals()
        manager.update_portfolio_value()
        manager.update_performance_metrics()
        
        return jsonify({
            "success": True,
            "tracker_stats": tracker_stats,
            "message": "Signals applied to portfolio"
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/trade-history', methods=['GET'])
def get_trade_history():
    trade_history_file = os.path.join(BASE_DIR, "finrs_trade_history.json")
    if not os.path.exists(trade_history_file):
        return jsonify([])
    try:
        with open(trade_history_file, 'r') as f:
            return jsonify(json.load(f))
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/performance', methods=['GET'])
def get_performance():
    performance_file = os.path.join(BASE_DIR, "finrs_performance.json")
    if not os.path.exists(performance_file):
        return jsonify({
            "equity_curve": [],
            "sharpe_ratio": 0,
            "max_drawdown": 0,
            "win_rate": 0,
            "total_trades": 0
        })
    try:
        with open(performance_file, 'r') as f:
            return jsonify(json.load(f))
    except Exception as e:
        return jsonify({"error": str(e)}), 500

def run_workflow(scan_type, workflow_id):
    global running_workflows
    
    universes = {
        'growth': ['HIMS', 'CAVA', 'DDOG', 'SNOW', 'CRWD', 'NET', 'ZS', 'OKTA', 'MDB', 'CFLT'],
        'value': ['VZ', 'T', 'WBA', 'PARA', 'INTC', 'F', 'GM', 'WBD', 'KEY', 'ZION'],
        'tech': ['AAPL', 'MSFT', 'GOOGL', 'META', 'NVDA', 'AMD', 'AVGO', 'CRM', 'ADBE', 'ORCL'],
        'consumer': ['AMZN', 'TSLA', 'HD', 'MCD', 'NKE', 'SBUX', 'TGT', 'COST', 'LOW', 'TJX'],
        'healthcare': ['UNH', 'JNJ', 'PFE', 'ABBV', 'MRK', 'LLY', 'TMO', 'ABT', 'DHR', 'BMY']
    }
    tickers = universes.get(scan_type, universes['growth'])
    
    running_workflows[workflow_id] = {
        "status": "running", 
        "started": datetime.now().isoformat(),
        "current_ticker": tickers[0] if tickers else "",
        "current_index": 0,
        "total_tickers": len(tickers),
        "tickers": tickers
    }
    
    try:
        cmd = ["python", os.path.join(BASE_DIR, "main.py"), scan_type]
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, 
                                   text=True, cwd=BASE_DIR, bufsize=1)
        
        output_lines = []
        while True:
            line = process.stdout.readline()
            if not line and process.poll() is not None:
                break
            if line:
                output_lines.append(line)
                for i, ticker in enumerate(tickers):
                    if f"Analyzing {ticker}" in line or f"--- {ticker} ---" in line or ticker in line[:20]:
                        running_workflows[workflow_id].update({
                            "current_ticker": ticker,
                            "current_index": i + 1,
                            "progress": int((i + 1) / len(tickers) * 100)
                        })
                        break
        
        returncode = process.wait(timeout=300)
        stderr = process.stderr.read()
        
        if returncode == 0:
            try:
                tracker = get_signal_tracker()
                tracker_stats = tracker.update_from_latest_scan()
                print(f"Signal tracker updated: {tracker_stats}")
            except Exception as e:
                print(f"Signal tracker error: {e}")
            
            try:
                manager = get_portfolio_manager()
                manager.process_buy_signals()
                manager.update_portfolio_value()
                manager.update_performance_metrics()
                print("Portfolio manager updated")
            except Exception as e:
                print(f"Portfolio manager error: {e}")
        
        running_workflows[workflow_id] = {
            "status": "completed",
            "finished": datetime.now().isoformat(),
            "returncode": returncode,
            "output": "".join(output_lines[-50:]),
            "error": stderr[-500:] if stderr else ""
        }
    except subprocess.TimeoutExpired:
        running_workflows[workflow_id] = {"status": "timeout", "finished": datetime.now().isoformat()}
    except Exception as e:
        running_workflows[workflow_id] = {"status": "error", "error": str(e), "finished": datetime.now().isoformat()}

def run_all_sectors(workflow_id):
    """Run all sector scans sequentially"""
    running_workflows[workflow_id] = {"status": "running", "started": datetime.now().isoformat()}
    sectors = ["growth", "value", "tech", "consumer", "healthcare"]
    
    try:
        for sector in sectors:
            cmd = ["python", os.path.join(BASE_DIR, "main.py"), sector]
            result = subprocess.run(cmd, cwd=BASE_DIR, capture_output=True, text=True, timeout=600)
            if result.returncode != 0:
                print(f"Warning: {sector} scan had issues: {result.stderr[:200]}")
        
        try:
            tracker = get_signal_tracker()
            tracker_stats = tracker.update_from_latest_scan()
            print(f"Signal tracker updated: {tracker_stats}")
        except Exception as e:
            print(f"Signal tracker error: {e}")
        
        try:
            manager = get_portfolio_manager()
            manager.process_buy_signals()
            manager.update_portfolio_value()
            manager.update_performance_metrics()
            print("Portfolio manager updated")
        except Exception as e:
            print(f"Portfolio manager error: {e}")
        
        running_workflows[workflow_id] = {
            "status": "completed",
            "finished": datetime.now().isoformat(),
            "sectors_scanned": sectors
        }
    except Exception as e:
        running_workflows[workflow_id] = {"status": "error", "error": str(e), "finished": datetime.now().isoformat()}

@app.route('/api/run-scan', methods=['POST'])
def run_scan():
    data = request.get_json() or {}
    scan_type = data.get("type", "growth")
    
    workflow_id = f"{scan_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    if scan_type == "all":
        thread = Thread(target=run_all_sectors, args=(workflow_id,))
        thread.start()
        return jsonify({"workflow_id": workflow_id, "status": "started", "type": "all", "sectors": ["growth", "value", "tech", "consumer", "healthcare"]})
    
    if scan_type not in ["growth", "value", "tech", "consumer", "healthcare", "sp500", "nasdaq100"]:
        scan_type = "growth"
    
    thread = Thread(target=run_workflow, args=(scan_type, workflow_id))
    thread.start()
    
    return jsonify({"workflow_id": workflow_id, "status": "started", "type": scan_type})

@app.route('/api/workflow-status/<workflow_id>', methods=['GET'])
def workflow_status(workflow_id):
    if workflow_id in running_workflows:
        return jsonify(running_workflows[workflow_id])
    return jsonify({"status": "unknown"}), 404

@app.route('/api/stats', methods=['GET'])
def get_stats():
    scan_files = glob.glob(os.path.join(BASE_DIR, "stock_analysis_*.json"))
    
    total_buy_signals = 0
    total_watchlist = 0
    sectors = {}
    
    for f in scan_files[-10:]:
        try:
            with open(f, 'r') as file:
                data = json.load(file)
                buy_signals = data.get("buy_signals", [])
                total_buy_signals += len(buy_signals)
                total_watchlist += len(data.get("watchlist", []))
                
                for stock in buy_signals:
                    sector = stock.get("screening_data", {}).get("sector", "Unknown")
                    sectors[sector] = sectors.get(sector, 0) + 1
        except Exception:
            pass
    
    return jsonify({
        "total_scans": len(scan_files),
        "recent_buy_signals": total_buy_signals,
        "recent_watchlist": total_watchlist,
        "sectors": sectors
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000, debug=True)
