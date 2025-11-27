
#!/usr/bin/env python3
"""
Quick Setup Script for Automated Daily Stock Scanning
Run this to configure and test your automated scanner
"""

import os
import sys
from datetime import datetime

def setup_email_config():
    """Interactive email configuration"""
    print("\n" + "="*70)
    print("EMAIL CONFIGURATION SETUP")
    print("="*70)
    
    print("\nTo enable email alerts, you'll need:")
    print("1. A Gmail account")
    print("2. An App Password (not your regular Gmail password)")
    print("\nHow to get Gmail App Password:")
    print("   1. Go to: https://myaccount.google.com/apppasswords")
    print("   2. Select 'Mail' and 'Other (Custom name)'")
    print("   3. Name it 'Replit Stock Scanner'")
    print("   4. Copy the 16-character password")
    
    print("\n" + "-"*70)
    sender = input("Enter your Gmail address: ").strip()
    password = input("Enter your Gmail App Password: ").strip()
    recipient = input("Enter recipient email (press Enter to use sender): ").strip()
    
    if not recipient:
        recipient = sender
    
    # Store in environment (for current session)
    os.environ['EMAIL_SENDER'] = sender
    os.environ['EMAIL_PASSWORD'] = password
    os.environ['EMAIL_RECIPIENT'] = recipient
    
    print("\n✅ Email configuration saved to environment")
    print("\nTo make this permanent on Replit:")
    print("1. Open the 'Secrets' tool (lock icon in sidebar)")
    print("2. Add these secrets:")
    print(f"   EMAIL_SENDER = {sender}")
    print(f"   EMAIL_PASSWORD = {password}")
    print(f"   EMAIL_RECIPIENT = {recipient}")
    
    return sender, password, recipient


def test_email():
    """Send a test email"""
    print("\n" + "="*70)
    print("TESTING EMAIL CONFIGURATION")
    print("="*70)
    
    try:
        from scheduler import send_email_alert, CONFIG
        
        # Update config with environment variables
        CONFIG['alerts']['email']['enabled'] = True
        CONFIG['alerts']['email']['sender_email'] = os.environ.get('EMAIL_SENDER')
        CONFIG['alerts']['email']['sender_password'] = os.environ.get('EMAIL_PASSWORD')
        CONFIG['alerts']['email']['recipient_email'] = os.environ.get('EMAIL_RECIPIENT')
        
        test_message = f"""
        🧪 TEST EMAIL - Stock Scanner Setup
        
        This is a test message from your AI Stock Analysis system.
        
        If you're reading this, email alerts are working correctly!
        
        Next steps:
        1. Run a test analysis: python scheduler.py test
        2. Start the scheduler: python scheduler.py
        3. Check your email daily at the scheduled time
        
        Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        """
        
        send_email_alert(
            "✅ Stock Scanner Test - Setup Complete",
            test_message,
            f"<html><body><pre>{test_message}</pre></body></html>"
        )
        
        print("✅ Test email sent successfully!")
        print(f"Check your inbox: {os.environ.get('EMAIL_RECIPIENT')}")
        
    except Exception as e:
        print(f"❌ Email test failed: {e}")
        print("\nTroubleshooting:")
        print("1. Verify Gmail App Password is correct (16 characters, no spaces)")
        print("2. Make sure 'Less secure app access' is enabled (if needed)")
        print("3. Check your internet connection")
        return False
    
    return True


def run_test_analysis():
    """Run a quick test analysis"""
    print("\n" + "="*70)
    print("RUNNING TEST ANALYSIS")
    print("="*70)
    
    try:
        from scheduler import daily_analysis_job
        
        print("\nRunning analysis with email alert...")
        daily_analysis_job()
        
        print("\n✅ Test analysis complete!")
        print("Check your email for the detailed report.")
        
    except Exception as e:
        print(f"❌ Test analysis failed: {e}")
        import traceback
        traceback.print_exc()


def show_scheduler_options():
    """Display scheduler usage options"""
    print("\n" + "="*70)
    print("SCHEDULER OPTIONS")
    print("="*70)
    
    print("\nTo start automated daily scanning:")
    print("  python scheduler.py              # Start continuous scheduler")
    print("  python scheduler.py test         # Run one-time test scan")
    print("  python scheduler.py weekly       # Run weekly deep scan")
    print("  python scheduler.py config       # Show current configuration")
    
    print("\nSchedule (configured in scheduler.py):")
    print("  Daily Scan: 9:35 AM EST (after market open)")
    print("  Weekly Scan: Monday 6:00 AM EST")
    
    print("\nTo run in background (Linux/Mac):")
    print("  nohup python scheduler.py > scanner.log 2>&1 &")
    
    print("\nOn Replit:")
    print("  Use the 'Run' button to keep it running 24/7")
    print("  Consider upgrading to Replit Core for 'Always On' feature")


def main():
    print("\n" + "="*70)
    print("AI STOCK SCANNER - AUTOMATED SETUP")
    print("="*70)
    
    print("\nThis wizard will help you set up automated daily stock scanning")
    print("with email alerts containing AI-generated insights.\n")
    
    # Step 1: Email configuration
    choice = input("Do you want to configure email alerts? (y/n): ").lower()
    if choice == 'y':
        sender, password, recipient = setup_email_config()
        
        # Step 2: Test email
        choice = input("\nSend test email? (y/n): ").lower()
        if choice == 'y':
            if test_email():
                # Step 3: Run test analysis
                choice = input("\nRun full test analysis with email? (y/n): ").lower()
                if choice == 'y':
                    run_test_analysis()
    
    # Show next steps
    show_scheduler_options()
    
    print("\n" + "="*70)
    print("SETUP COMPLETE!")
    print("="*70)
    print("\n✅ Your automated stock scanner is ready!")
    print("\nNext: Run 'python scheduler.py' to start continuous scanning")
    print("Or use Replit's Run button for 24/7 operation\n")


if __name__ == "__main__":
    main()
