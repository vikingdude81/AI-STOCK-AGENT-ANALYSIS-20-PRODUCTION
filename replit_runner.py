"""
Replit Runner - Keep-Alive Web Server + AI Stock Agent Scheduler
================================================================
This script runs on Replit's always-on deployment to:
1. Serve a simple web endpoint (keeps Replit alive)
2. Run the AI Stock Agent Analysis on schedule
3. Save results automatically to JSON files

How to use on Replit:
1. Add secrets in Replit Secrets panel:
   - EMAIL_USER: your_email@gmail.com
   - EMAIL_PASSWORD: your_app_password
   - SLACK_WEBHOOK: https://hooks.slack.com/...
   - DISCORD_WEBHOOK: https://discord.com/api/webhooks/...

2. Click "Run" button - it will start and keep running 24/7

3. Optional: Use Replit's "Always On" feature for zero-downtime
"""

import os
import json
import threading
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
import schedule
import time
from ai_stock_agent_analysis import run_avengers_pipeline, run_full_market_scan

# ============================================================================
# CONFIGURATION (uses Replit Secrets)
# ============================================================================
CONFIG = {
    'email': {
        'enabled': bool(os.environ.get('EMAIL_USER')),
        'smtp_server': 'smtp.gmail.com',
        'smtp_port': 587,
        'user': os.environ.get('EMAIL_USER', ''),
        'password': os.environ.get('EMAIL_PASSWORD', ''),
        'recipients': os.environ.get('EMAIL_RECIPIENTS', '').split(',') if os.environ.get('EMAIL_RECIPIENTS') else []
    },
    'slack': {
        'enabled': bool(os.environ.get('SLACK_WEBHOOK')),
        'webhook_url': os.environ.get('SLACK_WEBHOOK', '')
    },
    'discord': {
        'enabled': bool(os.environ.get('DISCORD_WEBHOOK')),
        'webhook_url': os.environ.get('DISCORD_WEBHOOK', '')
    },
    'schedule': {
        'daily_scan_time': '09:35',  # Daily at 9:35 AM
        'weekly_scan_day': 'sunday',
        'weekly_scan_time': '10:00'
    }
}

# ============================================================================
# KEEP-ALIVE WEB SERVER
# ============================================================================
class HealthCheckHandler(BaseHTTPRequestHandler):
    """Simple HTTP handler to keep Replit alive"""
    
    def do_GET(self):
        if self.path == '/':
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            
            status = {
                'status': 'running',
                'service': 'AI Stock Agent Analysis',
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'alerts_configured': {
                    'email': CONFIG['email']['enabled'],
                    'slack': CONFIG['slack']['enabled'],
                    'discord': CONFIG['discord']['enabled']
                }
            }
            
            html = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <title>AI Stock Agent Analysis</title>
                <style>
                    body {{ font-family: Arial; padding: 20px; background: #1a1a1a; color: #fff; }}
                    .status {{ background: #2d2d2d; padding: 20px; border-radius: 8px; }}
                    .active {{ color: #4CAF50; }}
                    .inactive {{ color: #f44336; }}
                </style>
            </head>
            <body>
                <div class="status">
                    <h1>🤖 AI Stock Agent Analysis</h1>
                    <p><strong>Status:</strong> <span class="active">● RUNNING</span></p>
                    <p><strong>Time:</strong> {status['timestamp']}</p>
                    <h3>Alert Configuration:</h3>
                    <ul>
                        <li>Email: <span class="{'active' if status['alerts_configured']['email'] else 'inactive'}">
                            {'✓ Enabled' if status['alerts_configured']['email'] else '✗ Disabled'}</span></li>
                        <li>Slack: <span class="{'active' if status['alerts_configured']['slack'] else 'inactive'}">
                            {'✓ Enabled' if status['alerts_configured']['slack'] else '✗ Disabled'}</span></li>
                        <li>Discord: <span class="{'active' if status['alerts_configured']['discord'] else 'inactive'}">
                            {'✓ Enabled' if status['alerts_configured']['discord'] else '✗ Disabled'}</span></li>
                    </ul>
                    <h3>Schedule:</h3>
                    <ul>
                        <li>Daily Scan: {CONFIG['schedule']['daily_scan_time']}</li>
                        <li>Weekly Deep Scan: {CONFIG['schedule']['weekly_scan_day'].title()} at {CONFIG['schedule']['weekly_scan_time']}</li>
                    </ul>
                </div>
            </body>
            </html>
            """
            self.wfile.write(html.encode())
        elif self.path == '/status':
            # JSON endpoint for monitoring
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            
            status = {
                'status': 'running',
                'timestamp': datetime.now().isoformat(),
                'alerts': {
                    'email': CONFIG['email']['enabled'],
                    'slack': CONFIG['slack']['enabled'],
                    'discord': CONFIG['discord']['enabled']
                }
            }
            self.wfile.write(json.dumps(status).encode())
    
    def log_message(self, format, *args):
        """Suppress HTTP logs"""
        pass

def run_web_server():
    """Run the keep-alive web server"""
    port = int(os.environ.get('PORT', 8080))
    server = HTTPServer(('0.0.0.0', port), HealthCheckHandler)
    print(f"🌐 Web server running on port {port}")
    server.serve_forever()

# ============================================================================
# ALERT FUNCTIONS
# ============================================================================
def send_email_alert(subject, body):
    """Send email alert"""
    if not CONFIG['email']['enabled']:
        return
    
    try:
        import smtplib
        from email.mime.text import MIMEText
        from email.mime.multipart import MIMEMultipart
        
        msg = MIMEMultipart()
        msg['From'] = CONFIG['email']['user']
        msg['To'] = ', '.join(CONFIG['email']['recipients'])
        msg['Subject'] = subject
        
        msg.attach(MIMEText(body, 'plain'))
        
        with smtplib.SMTP(CONFIG['email']['smtp_server'], CONFIG['email']['smtp_port']) as server:
            server.starttls()
            server.login(CONFIG['email']['user'], CONFIG['email']['password'])
            server.send_message(msg)
        
        print(f"📧 Email sent: {subject}")
    except Exception as e:
        print(f"❌ Email error: {e}")

def send_slack_alert(message):
    """Send Slack alert"""
    if not CONFIG['slack']['enabled']:
        return
    
    try:
        import requests
        payload = {'text': message}
        response = requests.post(CONFIG['slack']['webhook_url'], json=payload)
        if response.status_code == 200:
            print("💬 Slack notification sent")
    except Exception as e:
        print(f"❌ Slack error: {e}")

def send_discord_alert(message):
    """Send Discord alert"""
    if not CONFIG['discord']['enabled']:
        return
    
    try:
        import requests
        payload = {'content': message}
        response = requests.post(CONFIG['discord']['webhook_url'], json=payload)
        if response.status_code in [200, 204]:
            print("💬 Discord notification sent")
    except Exception as e:
        print(f"❌ Discord error: {e}")

def send_alerts(subject, message):
    """Send alerts to all configured channels"""
    send_email_alert(subject, message)
    send_slack_alert(message)
    send_discord_alert(message)

# ============================================================================
# SCHEDULED JOBS
# ============================================================================
def daily_analysis_job():
    """Run daily stock analysis"""
    print(f"\n{'='*60}")
    print(f"🚀 Starting Daily Analysis - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}\n")
    
    try:
        # Run analysis on a small watchlist
        symbols = ['AAPL', 'MSFT', 'GOOGL', 'TSLA', 'NVDA']
        
        for symbol in symbols:
            print(f"\n📊 Analyzing {symbol}...")
            results = run_avengers_pipeline(symbol, save_results=True)
            
            # Check for strong buy signals
            if results['final_decision']['action'] == 'BUY':
                confidence = results['final_decision']['confidence']
                if confidence >= 0.7:
                    alert_msg = f"""
🔔 STRONG BUY SIGNAL: {symbol}
Confidence: {confidence:.1%}
Consensus Score: {results['final_decision']['consensus_score']:.2f}

Agent Votes:
- Buy: {results['final_decision']['buy_votes']}
- Hold: {results['final_decision']['hold_votes']}
- Sell: {results['final_decision']['sell_votes']}

Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
                    """
                    send_alerts(f"🚨 BUY Alert: {symbol}", alert_msg)
        
        print(f"\n✅ Daily analysis complete!")
        
    except Exception as e:
        error_msg = f"Daily analysis error: {str(e)}"
        print(f"❌ {error_msg}")
        send_alerts("❌ Daily Analysis Failed", error_msg)

def weekly_deep_scan_job():
    """Run comprehensive weekly market scan"""
    print(f"\n{'='*60}")
    print(f"🔬 Starting Weekly Deep Scan - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}\n")
    
    try:
        # Run full market scan
        results = run_full_market_scan()
        
        # Summarize results
        summary = f"""
📊 WEEKLY MARKET SCAN COMPLETE

Total Stocks Analyzed: {results['total_analyzed']}
Strong Buy Signals: {results['strong_buys']}
Buy Signals: {results['buys']}
Hold Signals: {results['holds']}
Sell Signals: {results['sells']}

Top Opportunities:
{chr(10).join([f"  • {s['symbol']}: {s['confidence']:.1%} confidence" 
               for s in results['top_opportunities'][:5]])}

Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        """
        
        send_alerts("📈 Weekly Market Scan Results", summary)
        print(f"\n✅ Weekly scan complete!")
        
    except Exception as e:
        error_msg = f"Weekly scan error: {str(e)}"
        print(f"❌ {error_msg}")
        send_alerts("❌ Weekly Scan Failed", error_msg)

def setup_scheduler():
    """Set up the scheduled jobs"""
    print("\n⏰ Setting up scheduler...")
    
    # Daily analysis
    schedule.every().day.at(CONFIG['schedule']['daily_scan_time']).do(daily_analysis_job)
    print(f"  ✓ Daily scan at {CONFIG['schedule']['daily_scan_time']}")
    
    # Weekly deep scan
    if CONFIG['schedule']['weekly_scan_day'] == 'monday':
        schedule.every().monday.at(CONFIG['schedule']['weekly_scan_time']).do(weekly_deep_scan_job)
    elif CONFIG['schedule']['weekly_scan_day'] == 'sunday':
        schedule.every().sunday.at(CONFIG['schedule']['weekly_scan_time']).do(weekly_deep_scan_job)
    
    print(f"  ✓ Weekly scan on {CONFIG['schedule']['weekly_scan_day'].title()} at {CONFIG['schedule']['weekly_scan_time']}")
    print("\n✅ Scheduler ready!\n")

def run_scheduler():
    """Run the scheduler loop"""
    setup_scheduler()
    
    # Send startup notification
    startup_msg = f"""
🚀 AI Stock Agent Analysis Started on Replit

Configuration:
- Daily Scan: {CONFIG['schedule']['daily_scan_time']}
- Weekly Scan: {CONFIG['schedule']['weekly_scan_day'].title()} at {CONFIG['schedule']['weekly_scan_time']}
- Alerts: {'Email, ' if CONFIG['email']['enabled'] else ''}{'Slack, ' if CONFIG['slack']['enabled'] else ''}{'Discord' if CONFIG['discord']['enabled'] else ''}

Status: Running 24/7
Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
    """
    send_alerts("🚀 System Started", startup_msg)
    
    # Run the scheduler
    while True:
        schedule.run_pending()
        time.sleep(60)  # Check every minute

# ============================================================================
# MAIN ENTRY POINT
# ============================================================================
if __name__ == '__main__':
    print(f"\n{'='*60}")
    print("🤖 AI STOCK AGENT ANALYSIS - REPLIT EDITION")
    print(f"{'='*60}\n")
    
    # Start web server in background thread
    web_thread = threading.Thread(target=run_web_server, daemon=True)
    web_thread.start()
    
    # Start scheduler in main thread
    run_scheduler()
