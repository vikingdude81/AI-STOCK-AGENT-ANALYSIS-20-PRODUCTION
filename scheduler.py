#!/usr/bin/env python3
"""
Automated Scheduler for AI Stock Agent Analysis
Runs daily scans and sends alerts for buy signals
"""

import schedule
import time
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
import json
import os
from ai_stock_agent_analysis import run_avengers_pipeline, get_growth_stocks

# ==============================================================================
# CONFIGURATION
# ==============================================================================
CONFIG = {
    'schedule': {
        'daily_scan_time': '09:35',  # After market open (EST)
        'weekly_scan_day': 'monday',
        'weekly_scan_time': '06:00',  # Before market open
    },
    'alerts': {
        'enabled': True,
        'email': {
            'enabled': False,  # Set to True to enable email alerts
            'smtp_server': 'smtp.gmail.com',
            'smtp_port': 587,
            'sender_email': 'your_email@gmail.com',
            'sender_password': 'your_app_password',  # Use app-specific password
            'recipient_email': 'your_email@gmail.com',
        },
        'slack': {
            'enabled': False,  # Set to True to enable Slack alerts
            'webhook_url': 'https://hooks.slack.com/services/YOUR/WEBHOOK/URL',
        },
        'discord': {
            'enabled': False,  # Set to True to enable Discord alerts
            'webhook_url': 'https://discord.com/api/webhooks/YOUR/WEBHOOK/URL',
        },
    },
    'output': {
        'save_to_file': True,
        'output_dir': './analysis_results',
        'keep_history_days': 30,
    },
}

# ==============================================================================
# ALERT FUNCTIONS
# ==============================================================================
def send_email_alert(subject, body, html_body=None):
    """Send email alert with buy signals"""
    if not CONFIG['alerts']['email']['enabled']:
        return
    
    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = CONFIG['alerts']['email']['sender_email']
        msg['To'] = CONFIG['alerts']['email']['recipient_email']
        
        # Attach plain text and HTML versions
        msg.attach(MIMEText(body, 'plain'))
        if html_body:
            msg.attach(MIMEText(html_body, 'html'))
        
        # Send email
        with smtplib.SMTP(CONFIG['alerts']['email']['smtp_server'], 
                         CONFIG['alerts']['email']['smtp_port']) as server:
            server.starttls()
            server.login(CONFIG['alerts']['email']['sender_email'],
                        CONFIG['alerts']['email']['sender_password'])
            server.send_message(msg)
        
        print(f"[✓] Email alert sent to {CONFIG['alerts']['email']['recipient_email']}")
    except Exception as e:
        print(f"[✗] Email alert failed: {e}")


def send_slack_alert(message):
    """Send Slack alert via webhook"""
    if not CONFIG['alerts']['slack']['enabled']:
        return
    
    try:
        import requests
        payload = {
            'text': message,
            'username': 'Stock Analysis Bot',
            'icon_emoji': ':chart_with_upwards_trend:'
        }
        response = requests.post(
            CONFIG['alerts']['slack']['webhook_url'],
            json=payload
        )
        if response.status_code == 200:
            print("[✓] Slack alert sent")
        else:
            print(f"[✗] Slack alert failed: {response.status_code}")
    except Exception as e:
        print(f"[✗] Slack alert failed: {e}")


def send_discord_alert(message):
    """Send Discord alert via webhook"""
    if not CONFIG['alerts']['discord']['enabled']:
        return
    
    try:
        import requests
        payload = {
            'content': message,
            'username': 'Stock Analysis Bot'
        }
        response = requests.post(
            CONFIG['alerts']['discord']['webhook_url'],
            json=payload
        )
        if response.status_code == 204:
            print("[✓] Discord alert sent")
        else:
            print(f"[✗] Discord alert failed: {response.status_code}")
    except Exception as e:
        print(f"[✗] Discord alert failed: {e}")


def format_alert_message(results):
    """Format analysis results into alert message"""
    buy_signals = results.get('buy_signals', [])
    watchlist = results.get('watchlist', [])
    market_status = results.get('market_conditions', {}).get('status', 'UNKNOWN')
    
    # Plain text message
    message = f"📊 Stock Analysis Alert - {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n"
    message += f"Market Status: {market_status}\n"
    message += f"=" * 50 + "\n\n"
    
    if buy_signals:
        message += f"🎯 BUY SIGNALS ({len(buy_signals)}):\n"
        for signal in buy_signals:
            ticker = signal['ticker']
            score = signal.get('technical_score', 0)
            mcap = signal['screening_data'].get('market_cap', 0) / 1e9
            message += f"  • {ticker} - Technical Score: {score}/3, MCap: ${mcap:.1f}B\n"
    else:
        message += "No buy signals today.\n"
    
    message += f"\n📋 Watchlist: {len(watchlist)} stocks\n"
    
    # High-confidence watchlist stocks
    strong_watch = [w for w in watchlist if w.get('technical_score', 0) >= 1]
    if strong_watch:
        message += f"\n🔸 Strong Watch ({len(strong_watch)}):\n"
        for stock in strong_watch[:5]:  # Top 5
            ticker = stock['ticker']
            ml_conf = stock['agents'].get('dynamic_ml', {}).get('confidence', 0) * 100
            message += f"  • {ticker} - ML Confidence: {ml_conf:.0f}%\n"
    
    return message


def format_html_alert(results):
    """Format analysis results into HTML email"""
    buy_signals = results.get('buy_signals', [])
    market_status = results.get('market_conditions', {}).get('status', 'UNKNOWN')
    
    html = f"""
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; }}
            .header {{ background-color: #2c3e50; color: white; padding: 20px; }}
            .signal {{ background-color: #27ae60; color: white; padding: 10px; margin: 10px 0; }}
            .watchlist {{ background-color: #3498db; color: white; padding: 10px; margin: 10px 0; }}
            .market-status {{ font-size: 18px; font-weight: bold; }}
        </style>
    </head>
    <body>
        <div class="header">
            <h2>📊 AI Stock Agent Analysis</h2>
            <p>{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
            <p class="market-status">Market Status: {market_status}</p>
        </div>
    """
    
    if buy_signals:
        html += f"<h3>🎯 Buy Signals ({len(buy_signals)})</h3>"
        for signal in buy_signals:
            ticker = signal['ticker']
            score = signal.get('technical_score', 0)
            html += f'<div class="signal">✓ {ticker} - Technical Score: {score}/3</div>'
    else:
        html += "<p>No buy signals today.</p>"
    
    html += "</body></html>"
    return html


# ==============================================================================
# SCHEDULED TASKS
# ==============================================================================
def daily_analysis_job():
    """Run daily analysis and send alerts"""
    print(f"\n{'='*70}")
    print(f"Running Daily Analysis - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print('='*70)
    
    try:
        # Run analysis on growth universe
        universe = get_growth_stocks()
        results = run_avengers_pipeline(universe=universe, save_results=True, verbose=False)
        
        # Send alerts if there are buy signals
        if results['buy_signals'] or len(results['watchlist']) > 0:
            message = format_alert_message(results)
            html = format_html_alert(results)
            
            # Send via configured channels
            if CONFIG['alerts']['email']['enabled']:
                subject = f"📊 Stock Alert: {len(results['buy_signals'])} Buy Signals"
                send_email_alert(subject, message, html)
            
            if CONFIG['alerts']['slack']['enabled']:
                send_slack_alert(message)
            
            if CONFIG['alerts']['discord']['enabled']:
                send_discord_alert(message)
        
        print("[✓] Daily analysis complete")
        
    except Exception as e:
        print(f"[✗] Daily analysis failed: {e}")
        import traceback
        traceback.print_exc()


def weekly_deep_scan_job():
    """Run comprehensive weekly scan across multiple universes"""
    print(f"\n{'='*70}")
    print(f"Running Weekly Deep Scan - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print('='*70)
    
    try:
        from ai_stock_agent_analysis import run_full_market_scan
        results = run_full_market_scan(save_results=True)
        
        # Compile summary
        total_buys = len(results.get('combined_buy_signals', []))
        message = f"📊 Weekly Deep Scan Complete\n\n"
        message += f"Total Buy Signals: {total_buys}\n"
        message += f"Scans Completed: {len(results.get('scans', {}))}\n"
        
        if CONFIG['alerts']['email']['enabled']:
            send_email_alert("📊 Weekly Market Scan Summary", message)
        
        print("[✓] Weekly scan complete")
        
    except Exception as e:
        print(f"[✗] Weekly scan failed: {e}")


def cleanup_old_results():
    """Clean up old analysis result files"""
    if not CONFIG['output']['save_to_file']:
        return
    
    try:
        import glob
        from datetime import timedelta
        
        output_dir = CONFIG['output']['output_dir']
        keep_days = CONFIG['output']['keep_history_days']
        cutoff_date = datetime.now() - timedelta(days=keep_days)
        
        pattern = os.path.join(output_dir, 'stock_analysis_*.json')
        for filepath in glob.glob(pattern):
            file_time = datetime.fromtimestamp(os.path.getmtime(filepath))
            if file_time < cutoff_date:
                os.remove(filepath)
                print(f"[✓] Cleaned up old file: {filepath}")
    
    except Exception as e:
        print(f"[✗] Cleanup failed: {e}")


# ==============================================================================
# SCHEDULER SETUP
# ==============================================================================
def setup_scheduler():
    """Configure and start the scheduler"""
    print("\n" + "="*70)
    print("AI Stock Agent Analysis - Automated Scheduler")
    print("="*70)
    
    # Create output directory
    if CONFIG['output']['save_to_file']:
        os.makedirs(CONFIG['output']['output_dir'], exist_ok=True)
    
    # Schedule daily analysis
    daily_time = CONFIG['schedule']['daily_scan_time']
    schedule.every().day.at(daily_time).do(daily_analysis_job)
    print(f"[✓] Daily analysis scheduled at {daily_time}")
    
    # Schedule weekly deep scan
    weekly_day = CONFIG['schedule']['weekly_scan_day']
    weekly_time = CONFIG['schedule']['weekly_scan_time']
    getattr(schedule.every(), weekly_day).at(weekly_time).do(weekly_deep_scan_job)
    print(f"[✓] Weekly scan scheduled on {weekly_day} at {weekly_time}")
    
    # Schedule cleanup (every Sunday at midnight)
    schedule.every().sunday.at("00:00").do(cleanup_old_results)
    print(f"[✓] Cleanup scheduled for Sundays at 00:00")
    
    # Alert configuration status
    print(f"\nAlert Configuration:")
    print(f"  Email: {'✓ Enabled' if CONFIG['alerts']['email']['enabled'] else '✗ Disabled'}")
    print(f"  Slack: {'✓ Enabled' if CONFIG['alerts']['slack']['enabled'] else '✗ Disabled'}")
    print(f"  Discord: {'✓ Enabled' if CONFIG['alerts']['discord']['enabled'] else '✗ Disabled'}")
    
    print("\n" + "="*70)
    print("Scheduler running. Press Ctrl+C to stop.")
    print("="*70 + "\n")


def run_scheduler():
    """Main scheduler loop"""
    setup_scheduler()
    
    try:
        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute
    except KeyboardInterrupt:
        print("\n[✓] Scheduler stopped")


# ==============================================================================
# COMMAND LINE INTERFACE
# ==============================================================================
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == 'test':
            print("Running test analysis...")
            daily_analysis_job()
        
        elif command == 'weekly':
            print("Running weekly scan...")
            weekly_deep_scan_job()
        
        elif command == 'config':
            print("\nCurrent Configuration:")
            print(json.dumps(CONFIG, indent=2))
        
        else:
            print(f"Unknown command: {command}")
            print("\nUsage:")
            print("  python scheduler.py          - Start scheduler")
            print("  python scheduler.py test     - Run test analysis")
            print("  python scheduler.py weekly   - Run weekly scan")
            print("  python scheduler.py config   - Show configuration")
    else:
        run_scheduler()
