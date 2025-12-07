import os
import sys
import json
import glob
import subprocess
from datetime import datetime
from flask import Flask, jsonify, request
from flask_cors import CORS
from threading import Thread

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

app = Flask(__name__)
CORS(app)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

running_workflows = {}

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

@app.route('/api/portfolio', methods=['GET'])
def get_portfolio():
    portfolio_file = os.path.join(BASE_DIR, "finrs_portfolio.json")
    if not os.path.exists(portfolio_file):
        return jsonify({"positions": [], "cash": 100000, "total_value": 100000})
    try:
        with open(portfolio_file, 'r') as f:
            return jsonify(json.load(f))
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/signal-history', methods=['GET'])
def get_signal_history():
    tracker_file = os.path.join(BASE_DIR, "signal_tracker.json")
    if not os.path.exists(tracker_file):
        return jsonify({"signals": []})
    try:
        with open(tracker_file, 'r') as f:
            return jsonify(json.load(f))
    except Exception as e:
        return jsonify({"error": str(e)}), 500

def run_workflow(scan_type, workflow_id):
    global running_workflows
    running_workflows[workflow_id] = {"status": "running", "started": datetime.now().isoformat()}
    try:
        cmd = ["python", os.path.join(BASE_DIR, "main.py"), scan_type]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300, cwd=BASE_DIR)
        running_workflows[workflow_id] = {
            "status": "completed",
            "finished": datetime.now().isoformat(),
            "returncode": result.returncode,
            "output": result.stdout[-2000:] if result.stdout else "",
            "error": result.stderr[-500:] if result.stderr else ""
        }
    except subprocess.TimeoutExpired:
        running_workflows[workflow_id] = {"status": "timeout", "finished": datetime.now().isoformat()}
    except Exception as e:
        running_workflows[workflow_id] = {"status": "error", "error": str(e), "finished": datetime.now().isoformat()}

@app.route('/api/run-scan', methods=['POST'])
def run_scan():
    data = request.get_json() or {}
    scan_type = data.get("type", "growth")
    
    if scan_type not in ["growth", "value", "tech", "consumer", "healthcare", "sp500", "nasdaq100"]:
        scan_type = "growth"
    
    workflow_id = f"{scan_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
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
