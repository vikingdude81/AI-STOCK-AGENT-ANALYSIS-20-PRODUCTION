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
            'enabled': True,  # Enable email alerts
            'smtp_server': 'smtp.gmail.com',
            'smtp_port': 587,
            'sender_email': os.environ.get('EMAIL_SENDER', 'your_email@gmail.com'),
            'sender_password': os.environ.get('EMAIL_PASSWORD', 'your_app_password'),
            'recipient_email': os.environ.get('EMAIL_RECIPIENT', 'your_email@gmail.com'),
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


def generate_ai_insights(results):
    """Generate AI-powered insights and recommendations from analysis results"""
    buy_signals = results.get('buy_signals', [])
    watchlist = results.get('watchlist', [])
    rejected = results.get('rejected', [])
    market_status = results.get('market_conditions', {}).get('status', 'UNKNOWN')
    
    insights = []
    recommendations = []
    
    # Market regime analysis
    if market_status == 'RISK_OFF':
        insights.append("⚠️ DEFENSIVE MODE: Market conditions unfavorable - System holding cash")
        recommendations.append("Wait for SPY to cross above 200-day MA before deploying capital")
    elif market_status == 'REDUCED':
        insights.append("⚠️ CAUTION: High volatility detected (VIX elevated)")
        recommendations.append("Use 50% position sizing until VIX drops below 25")
    
    # Buy signal analysis
    if buy_signals:
        strong_buys = [s for s in buy_signals if s.get('technical_score', 0) == 3]
        if strong_buys:
            insights.append(f"🎯 STRONG CONVICTION: {len(strong_buys)} stock(s) with unanimous agent agreement")
            recommendations.append(f"Priority allocation: {', '.join([s['ticker'] for s in strong_buys])}")
        
        # Sector concentration
        sectors = {}
        for signal in buy_signals:
            sector = signal['screening_data'].get('sector', 'Unknown')
            sectors[sector] = sectors.get(sector, 0) + 1
        
        if len(sectors) == 1:
            insights.append(f"📊 SECTOR CONCENTRATION: All signals from {list(sectors.keys())[0]}")
            recommendations.append("Consider sector diversification to reduce concentration risk")
    
    # Watchlist analysis
    developing_trends = [w for w in watchlist if w.get('agents', {}).get('mshgfn', {}).get('trend_data', {}).get('trends_aligned', 0) == 2]
    if developing_trends:
        insights.append(f"⚡ MOMENTUM BUILDING: {len(developing_trends)} stocks with 2/3 trends aligned")
        top_developing = sorted(developing_trends, 
                               key=lambda x: x.get('agents', {}).get('dynamic_ml', {}).get('confidence', 0),
                               reverse=True)[:3]
        recommendations.append(f"Monitor closely (closest to buy): {', '.join([s['ticker'] for s in top_developing])}")
    
    # Rejection analysis
    if rejected:
        rejection_reasons = {}
        for r in rejected:
            reason = r.get('rejection_reason', 'unknown')
            rejection_reasons[reason] = rejection_reasons.get(reason, 0) + 1
        
        if rejection_reasons.get('network_confirmation', 0) > 3:
            insights.append("🚫 SECTOR WEAKNESS: Multiple stocks rejected due to peer group decline")
            recommendations.append("Avoid these sectors until peer momentum improves")
    
    # Overall market sentiment
    total_analyzed = len(buy_signals) + len(watchlist) + len(rejected)
    signal_rate = len(buy_signals) / total_analyzed * 100 if total_analyzed > 0 else 0
    
    if signal_rate > 15:
        insights.append("🚀 BULLISH ENVIRONMENT: High signal generation rate")
        recommendations.append("Market showing strength - favorable for aggressive deployment")
    elif signal_rate < 5:
        insights.append("🐻 BEARISH ENVIRONMENT: Low signal generation rate")
        recommendations.append("Market showing weakness - maintain defensive posture")
    
    return insights, recommendations


def format_alert_message(results):
    """Format analysis results into detailed alert message with AI insights"""
    buy_signals = results.get('buy_signals', [])
    watchlist = results.get('watchlist', [])
    rejected = results.get('rejected', [])
    market_status = results.get('market_conditions', {}).get('status', 'UNKNOWN')
    
    # Generate AI insights
    insights, recommendations = generate_ai_insights(results)
    
    # Plain text message
    message = f"📊 AI STOCK ANALYSIS - DAILY REPORT\n"
    message += f"{datetime.now().strftime('%A, %B %d, %Y at %I:%M %p EST')}\n"
    message += f"=" * 70 + "\n\n"
    
    # Market Overview
    message += f"🌐 MARKET REGIME: {market_status}\n"
    message += f"   Position Sizing: {results.get('market_conditions', {}).get('position_size', 1.0) * 100:.0f}%\n"
    if market_status == 'RISK_OFF':
        message += f"   ⚠️  CAUTION: Market unfavorable - System in defensive mode\n"
    elif market_status == 'REDUCED':
        message += f"   ⚠️  ALERT: High volatility - Reduced positions\n"
    else:
        message += f"   ✅ FAVORABLE: Full allocation supported\n"
    message += "\n"
    
    # Buy Signals - DETAILED
    if buy_signals:
        message += f"{'=' * 70}\n"
        message += f"🎯 BUY SIGNALS ({len(buy_signals)}) - READY FOR ALLOCATION\n"
        message += f"{'=' * 70}\n"
        for i, signal in enumerate(buy_signals, 1):
            ticker = signal['ticker']
            score = signal.get('technical_score', 0)
            sector = signal['screening_data'].get('sector', 'Unknown')
            industry = signal['screening_data'].get('industry', 'Unknown')
            mcap = signal['screening_data'].get('market_cap', 0) / 1e9
            
            message += f"\n{i}. {ticker} - {sector} | {industry}\n"
            message += f"   Market Cap: ${mcap:.1f}B\n"
            message += f"   Technical Score: {score}/3 agents agreed\n"
            message += f"   Position Size: {signal.get('position_size', 1.0) * 100:.0f}%\n\n"
            
            # Agent Breakdown
            agents = signal.get('agents', {})
            message += f"   AGENT CONSENSUS:\n"
            
            # MS-HGFN Timing
            if agents.get('mshgfn', {}).get('pass'):
                trend = agents['mshgfn'].get('trend_data', {})
                message += f"   ✅ MS-HGFN Timing: STRONG\n"
                message += f"      • Short (5d): {trend.get('short_return', 0):+.1f}%\n"
                message += f"      • Mid (20d): {trend.get('mid_return', 0):+.1f}%\n"
                message += f"      • Long (60d): {trend.get('long_return', 0):+.1f}%\n"
                message += f"      • Trend Quality: {trend.get('trend_quality', 'UNKNOWN')}\n"
                if trend.get('trend_accelerating'):
                    message += f"      • 🚀 MOMENTUM ACCELERATING\n"
            
            # ML Confidence
            ml_conf = agents.get('dynamic_ml', {}).get('confidence', 0) * 100
            if agents.get('dynamic_ml', {}).get('pass'):
                message += f"   ✅ ML Confidence: {ml_conf:.1f}%\n"
            else:
                message += f"   ℹ️  ML Confidence: {ml_conf:.1f}%\n"
            
            # Network Effect
            if agents.get('magnet', {}).get('pass'):
                cluster_ret = agents['magnet'].get('cluster_return', 0)
                if cluster_ret != 0:
                    message += f"   ✅ Network Effect: Peer group {cluster_ret:+.1f}%\n"
            
            # Value Metrics
            value_data = agents.get('value_score', {}).get('metrics', {})
            if value_data:
                value_score = agents.get('value_score', {}).get('score', 0)
                assessment = value_data.get('assessment', 'N/A')
                message += f"   💰 Value Score: {value_score}/100 ({assessment})\n"
                if value_data.get('fcf_yield'):
                    message += f"      • FCF Yield: {value_data['fcf_yield']}\n"
                if value_data.get('52w_position'):
                    message += f"      • 52-Week Position: {value_data['52w_position']}\n"
            
            message += f"\n   💡 INSIGHT: Strong technical setup with multi-agent confirmation\n"
            message += f"      → Ready for immediate allocation\n"
            message += f"\n{'-' * 70}\n"
    else:
        message += f"{'=' * 70}\n"
        message += f"⚠️  NO BUY SIGNALS GENERATED\n"
        message += f"{'=' * 70}\n"
        message += f"   Market Sentiment: DEFENSIVE\n"
        message += f"   → Risk management working as designed\n\n"
    
    # Watchlist - CATEGORIZED
    developing_trends = [w for w in watchlist if w.get('agents', {}).get('mshgfn', {}).get('trend_data', {}).get('trends_aligned', 0) == 2]
    strong_watch = [w for w in watchlist if w.get('technical_score', 0) >= 1]
    
    if watchlist:
        message += f"\n{'=' * 70}\n"
        message += f"📋 WATCHLIST ({len(watchlist)} STOCKS)\n"
        message += f"{'=' * 70}\n\n"
        
        if developing_trends:
            message += f"⚡ DEVELOPING TRENDS ({len(developing_trends)} stocks) - HIGH PRIORITY:\n"
            message += f"   (2/3 timeframes aligned - one flip away from buy signal)\n\n"
            for stock in developing_trends[:10]:
                ticker = stock['ticker']
                score = stock.get('technical_score', 0)
                agents = stock.get('agents', {})
                trend = agents.get('mshgfn', {}).get('trend_data', {})
                ml_conf = agents.get('dynamic_ml', {}).get('confidence', 0) * 100
                
                message += f"   • {ticker} ({score}/3): {trend.get('trend_quality', 'UNKNOWN')} trend\n"
                message += f"     Returns: {trend.get('short_return', 0):+.1f}%/{trend.get('mid_return', 0):+.1f}%/{trend.get('long_return', 0):+.1f}%\n"
                message += f"     ML: {ml_conf:.0f}% | Strength: {trend.get('trend_strength', 0):.1f}%\n"
                if trend.get('trend_accelerating'):
                    message += f"     🚀 Momentum accelerating\n"
                message += "\n"
        
        if strong_watch:
            message += f"\n🔸 STRONG WATCH ({len(strong_watch)} stocks):\n"
            message += f"   (Close to buy signals)\n\n"
            for stock in strong_watch[:10]:
                ticker = stock['ticker']
                score = stock.get('technical_score', 0)
                agents = stock.get('agents', {})
                trend = agents.get('mshgfn', {}).get('trend_data', {})
                ml_conf = agents.get('dynamic_ml', {}).get('confidence', 0) * 100
                
                message += f"   • {ticker} ({score}/3): ML {ml_conf:.0f}%"
                if trend:
                    message += f", Mid-term: {trend.get('mid_return', 0):+.1f}%"
                message += "\n"
    
    # Rejected Stocks
    if rejected:
        message += f"\n{'=' * 70}\n"
        message += f"❌ REJECTED STOCKS ({len(rejected)})\n"
        message += f"{'=' * 70}\n"
        
        rejection_reasons = {}
        for r in rejected:
            reason = r.get('rejection_reason', 'unknown')
            if reason not in rejection_reasons:
                rejection_reasons[reason] = []
            rejection_reasons[reason].append(r)
        
        for reason, stocks in rejection_reasons.items():
            message += f"\n🚫 {reason.upper().replace('_', ' ')} ({len(stocks)} stocks):\n"
            for stock in stocks[:5]:
                ticker = stock['ticker']
                message += f"   • {ticker}"
                if reason == 'network_confirmation':
                    cluster_ret = stock.get('agents', {}).get('magnet', {}).get('cluster_return', 0)
                    message += f" - Peer group declining ({cluster_ret:+.1f}%)"
                message += "\n"
    
    message += f"\n{'=' * 70}\n"
    message += f"🤖 AI INSIGHTS & RECOMMENDATIONS\n"
    message += f"{'=' * 70}\n\n"
    
    # AI Insights
    message += "💡 KEY INSIGHTS:\n"
    for insight in insights:
        message += f"   {insight}\n"
    
    message += f"\n📋 ACTION ITEMS:\n"
    for i, rec in enumerate(recommendations, 1):
        message += f"   {i}. {rec}\n"
    
    # Summary Stats
    total_analyzed = len(buy_signals) + len(watchlist) + len(rejected)
    message += f"\n{'=' * 70}\n"
    message += f"📊 SCAN STATISTICS\n"
    message += f"{'=' * 70}\n"
    message += f"   Total Analyzed: {total_analyzed}\n"
    message += f"   Buy Signals: {len(buy_signals)} ({len(buy_signals)/total_analyzed*100 if total_analyzed > 0 else 0:.1f}%)\n"
    message += f"   Watchlist: {len(watchlist)} ({len(watchlist)/total_analyzed*100 if total_analyzed > 0 else 0:.1f}%)\n"
    message += f"   Rejected: {len(rejected)} ({len(rejected)/total_analyzed*100 if total_analyzed > 0 else 0:.1f}%)\n"
    
    message += f"\n{'=' * 70}\n"
    message += "\n⚠️  DISCLAIMER: This analysis uses AI and quantitative methods.\n"
    message += "Always perform your own due diligence before trading.\n"
    
    return message


def format_html_alert(results):
    """Format analysis results into professional HTML email"""
    buy_signals = results.get('buy_signals', [])
    watchlist = results.get('watchlist', [])
    market_status = results.get('market_conditions', {}).get('status', 'UNKNOWN')
    position_size = results.get('market_conditions', {}).get('position_size', 1.0)
    
    # Generate AI insights
    insights, recommendations = generate_ai_insights(results)
    
    # Status colors
    status_colors = {
        'FULL': '#27ae60',
        'REDUCED': '#f39c12',
        'RISK_OFF': '#e74c3c'
    }
    status_color = status_colors.get(market_status, '#95a5a6')
    
    html = f"""
    <html>
    <head>
        <style>
            body {{ 
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Arial, sans-serif;
                line-height: 1.6;
                color: #333;
                max-width: 800px;
                margin: 0 auto;
                padding: 20px;
            }}
            .header {{ 
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                padding: 30px;
                border-radius: 10px;
                margin-bottom: 20px;
            }}
            .market-status {{ 
                background-color: {status_color};
                color: white;
                padding: 15px;
                border-radius: 8px;
                margin: 20px 0;
            }}
            .section {{ 
                background-color: #f8f9fa;
                padding: 20px;
                border-radius: 8px;
                margin: 15px 0;
            }}
            .buy-signal {{ 
                background-color: #d4edda;
                border-left: 4px solid #28a745;
                padding: 15px;
                margin: 10px 0;
                border-radius: 5px;
            }}
            .watchlist-item {{ 
                background-color: #fff3cd;
                border-left: 4px solid #ffc107;
                padding: 12px;
                margin: 8px 0;
                border-radius: 5px;
            }}
            .insight {{ 
                background-color: #e7f3ff;
                border-left: 4px solid #2196F3;
                padding: 12px;
                margin: 8px 0;
                border-radius: 5px;
            }}
            .recommendation {{ 
                background-color: #f0f0f0;
                padding: 10px;
                margin: 8px 0;
                border-radius: 5px;
            }}
            h3 {{ color: #2c3e50; margin-top: 25px; }}
            .metric {{ display: inline-block; margin: 0 15px; }}
            .footer {{ 
                margin-top: 30px;
                padding: 20px;
                background-color: #f8f9fa;
                border-radius: 8px;
                font-size: 12px;
                color: #666;
            }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1 style="margin: 0;">📊 AI Stock Analysis - Daily Report</h1>
            <p style="margin: 10px 0 0 0; opacity: 0.9;">
                {datetime.now().strftime('%A, %B %d, %Y at %I:%M %p')}
            </p>
        </div>
        
        <div class="market-status">
            <strong>Market Regime:</strong> {market_status}<br>
            <strong>Position Sizing:</strong> {position_size * 100:.0f}%
        </div>
    """
    
    # Buy Signals
    if buy_signals:
        html += f'<div class="section"><h3>🎯 Buy Signals ({len(buy_signals)})</h3>'
        for signal in buy_signals:
            ticker = signal['ticker']
            score = signal.get('technical_score', 0)
            sector = signal['screening_data'].get('sector', 'Unknown')
            mcap = signal['screening_data'].get('market_cap', 0) / 1e9
            ml_conf = signal['agents'].get('dynamic_ml', {}).get('confidence', 0) * 100
            
            trend_data = signal.get('agents', {}).get('mshgfn', {}).get('trend_data', {})
            
            html += f'''
            <div class="buy-signal">
                <strong style="font-size: 18px;">{ticker}</strong> ({sector})<br>
                <div class="metric">Market Cap: ${mcap:.1f}B</div>
                <div class="metric">Technical Score: {score}/3</div>
                <div class="metric">ML Confidence: {ml_conf:.0f}%</div><br>
                <small>Returns: {trend_data.get('short_return', 0):+.1f}% (5d), 
                {trend_data.get('mid_return', 0):+.1f}% (20d), 
                {trend_data.get('long_return', 0):+.1f}% (60d)</small>
            </div>
            '''
        html += '</div>'
    else:
        html += '<div class="section"><h3>🎯 Buy Signals</h3><p>No stocks meet all criteria today.</p></div>'
    
    # Watchlist
    developing_trends = [w for w in watchlist if w.get('agents', {}).get('mshgfn', {}).get('trend_data', {}).get('trends_aligned', 0) == 2]
    
    html += f'''
    <div class="section">
        <h3>📋 Watchlist Summary</h3>
        <p>
            <strong>Total:</strong> {len(watchlist)} stocks | 
            <strong>Developing Trends:</strong> {len(developing_trends)} | 
            <strong>High Priority Monitors</strong>
        </p>
    '''
    
    if developing_trends:
        html += '<h4>⚡ Top Developing Trends</h4>'
        top_5 = sorted(developing_trends, 
                      key=lambda x: x.get('agents', {}).get('dynamic_ml', {}).get('confidence', 0),
                      reverse=True)[:5]
        for stock in top_5:
            ticker = stock['ticker']
            ml_conf = stock['agents'].get('dynamic_ml', {}).get('confidence', 0) * 100
            trend_data = stock.get('agents', {}).get('mshgfn', {}).get('trend_data', {})
            
            html += f'''
            <div class="watchlist-item">
                <strong>{ticker}</strong> - ML Confidence: {ml_conf:.0f}%<br>
                <small>One trend flip away from buy signal | 
                Returns: {trend_data.get('short_return', 0):+.1f}%/{trend_data.get('mid_return', 0):+.1f}%</small>
            </div>
            '''
    
    html += '</div>'
    
    # AI Insights
    html += '<div class="section"><h3>🤖 AI-Powered Insights</h3>'
    for insight in insights:
        html += f'<div class="insight">{insight}</div>'
    html += '</div>'
    
    # Recommendations
    html += '<div class="section"><h3>💡 Recommendations</h3>'
    for i, rec in enumerate(recommendations, 1):
        html += f'<div class="recommendation"><strong>{i}.</strong> {rec}</div>'
    html += '</div>'
    
    # Footer
    html += '''
        <div class="footer">
            <p><strong>Disclaimer:</strong> This analysis is generated by AI agents using quantitative methods 
            based on academic research. Always perform your own due diligence before making investment decisions.</p>
            <p>Powered by 8-Agent Quantitative Analysis Pipeline | Replit AI Stock Agent</p>
        </div>
    </body>
    </html>
    '''
    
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
        print("[1/4] Running stock analysis...")
        universe = get_growth_stocks()
        results = run_avengers_pipeline(universe=universe, save_results=True, verbose=False)
        
        print(f"[2/4] Analysis complete - {len(results['buy_signals'])} buy signals found")
        
        # Always send alerts for every scan
        print("[3/4] Generating email content...")
        message = format_alert_message(results)
        html = format_html_alert(results)
        
        # Send via configured channels
        print("[4/4] Sending email alerts...")
        if CONFIG['alerts']['email']['enabled']:
            buy_count = len(results['buy_signals'])
            if buy_count > 0:
                subject = f"📊 Stock Alert: {buy_count} Buy Signal{'s' if buy_count != 1 else ''}"
            else:
                subject = f"📊 Daily Stock Scan Complete - {len(results['watchlist'])} Watchlist Items"
            
            print(f"      Subject: {subject}")
            print(f"      Recipient: {CONFIG['alerts']['email']['recipient_email']}")
            send_email_alert(subject, message, html)
        else:
            print("      Email alerts are DISABLED in config")
        
        if CONFIG['alerts']['slack']['enabled']:
            send_slack_alert(message)
        
        if CONFIG['alerts']['discord']['enabled']:
            send_discord_alert(message)
        
        print("\n[✓] Daily analysis complete - Check your email!")
        
    except Exception as e:
        print(f"\n[✗] Daily analysis failed: {e}")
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
