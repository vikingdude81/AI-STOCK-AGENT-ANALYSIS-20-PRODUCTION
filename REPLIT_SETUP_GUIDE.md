# 🚀 Replit Setup Guide - AI Stock Agent Analysis

## Quick Start (3 Steps)

### 1️⃣ Import to Replit
1. Go to [Replit](https://replit.com)
2. Click "Create Repl" → "Import from GitHub"
3. Paste your repository URL
4. Click "Import from GitHub"

### 2️⃣ Configure Secrets (Optional but Recommended)
Click the 🔒 "Secrets" tab (lock icon) and add:

```
EMAIL_USER = your_email@gmail.com
EMAIL_PASSWORD = your_gmail_app_password
EMAIL_RECIPIENTS = recipient1@email.com,recipient2@email.com

SLACK_WEBHOOK = https://hooks.slack.com/services/YOUR/WEBHOOK/URL
DISCORD_WEBHOOK = https://discord.com/api/webhooks/YOUR/WEBHOOK/URL
```

**Don't have these?** No problem! The system will still run and save results to JSON files.

### 3️⃣ Click "Run" Button
That's it! Your system is now:
- ✅ Running 24/7 in the cloud
- ✅ Analyzing stocks daily at 9:35 AM
- ✅ Running deep scans every Sunday at 10:00 AM
- ✅ Saving all results to timestamped JSON files
- ✅ Sending alerts when configured

---

## 📧 How to Get Gmail App Password

1. Go to Google Account Settings
2. Enable 2-Factor Authentication
3. Go to Security → App Passwords
4. Generate password for "Mail"
5. Copy the 16-character password
6. Add to Replit Secrets as `EMAIL_PASSWORD`

---

## 💬 How to Get Slack Webhook

1. Go to [Slack API](https://api.slack.com/messaging/webhooks)
2. Click "Create your Slack app"
3. Choose "Incoming Webhooks"
4. Activate webhooks and create one
5. Copy the webhook URL
6. Add to Replit Secrets as `SLACK_WEBHOOK`

---

## 🎮 How to Get Discord Webhook

1. Open Discord Server Settings
2. Go to Integrations → Webhooks
3. Click "New Webhook"
4. Copy the webhook URL
5. Add to Replit Secrets as `DISCORD_WEBHOOK`

---

## 🌐 Accessing Your Dashboard

Once running, visit:
```
https://your-repl-name.your-username.repl.co
```

You'll see:
- ✅ System status (running/stopped)
- ✅ Alert configuration
- ✅ Schedule information
- ✅ Real-time timestamp

---

## 💰 Replit Pricing

### Free Tier
- ✅ Good for testing
- ⚠️ Repl sleeps after inactivity
- 🔄 Use "Always On" booster ($7/month) for 24/7

### Hacker Plan ($7/month)
- ✅ "Always On" included
- ✅ More CPU/RAM
- ✅ Faster performance
- ✅ No sleep mode

### Pro Plan ($20/month)
- ✅ Everything in Hacker
- ✅ More resources
- ✅ Priority support

**Recommendation:** Start with Free tier, upgrade to Hacker if you want true 24/7.

---

## 📊 Where Are Results Saved?

All analysis results are saved in the project root:
```
stock_analysis_20251125_093500.json
stock_analysis_20251125_100000.json
stock_analysis_20251126_093500.json
...
```

You can:
1. View files in Replit file browser
2. Download via Replit UI
3. Access via API endpoint (coming soon)

---

## ⏰ Customizing the Schedule

Edit `replit_runner.py`:

```python
CONFIG = {
    'schedule': {
        'daily_scan_time': '09:35',      # Change to your preferred time
        'weekly_scan_day': 'sunday',     # monday, tuesday, etc.
        'weekly_scan_time': '10:00'
    }
}
```

---

## 🎯 Customizing Watch List

Edit the `daily_analysis_job()` function in `replit_runner.py`:

```python
def daily_analysis_job():
    # Change this list to your preferred stocks
    symbols = ['AAPL', 'MSFT', 'GOOGL', 'TSLA', 'NVDA']
    
    # Or analyze just one stock
    symbols = ['AAPL']
    
    # Or analyze many stocks
    symbols = ['AAPL', 'MSFT', 'GOOGL', 'TSLA', 'NVDA', 
               'META', 'AMZN', 'NFLX', 'AMD', 'INTC']
```

---

## 🔧 Troubleshooting

### Problem: Repl keeps sleeping
**Solution:** Upgrade to Hacker plan and enable "Always On"

### Problem: No alerts received
**Solution:** Check Secrets are configured correctly (no extra spaces)

### Problem: Analysis failing
**Solution:** Check the Console tab for error messages

### Problem: Out of memory
**Solution:** Reduce the watch list size or upgrade plan

---

## 📈 Advanced: Using Replit Deployments

For production-grade hosting:

1. Click "Deploy" button
2. Choose "Autoscale Deployment"
3. Configure resources
4. Deploy!

Benefits:
- ✅ Auto-scaling
- ✅ Load balancing
- ✅ Zero downtime
- ✅ Custom domains

---

## 🆚 Replit vs Other Hosting

| Feature | Replit | AWS | DigitalOcean | Local |
|---------|--------|-----|--------------|-------|
| Setup Time | 1 min | 30 min | 15 min | 5 min |
| Always On | $7/mo | $5-20/mo | $6/mo | Free |
| Web IDE | ✅ | ❌ | ❌ | ❌ |
| Collaboration | ✅ | ❌ | ❌ | ❌ |
| Auto-scaling | ✅ | ✅ | ❌ | ❌ |
| Beginner Friendly | ✅ | ❌ | ⚠️ | ⚠️ |

**Best for:** Beginners, rapid prototyping, collaborative work

---

## 🎓 Next Steps

1. ✅ Get it running on Replit (you are here!)
2. 📧 Configure email alerts
3. 💬 Set up Slack/Discord notifications
4. 🎯 Customize your watch list
5. 📊 Analyze the JSON results
6. 🚀 Upgrade to Hacker plan for 24/7

---

## 📞 Support

- **Replit Docs:** https://docs.replit.com
- **Replit Discord:** https://replit.com/discord
- **System Issues:** Check Console tab for errors

---

## ✨ Pro Tips

1. **Monitor the logs:** Check Console tab regularly
2. **Start small:** Test with 1-2 stocks first
3. **Check results:** Review JSON files to see what's being saved
4. **Customize alerts:** Edit thresholds in `replit_runner.py`
5. **Use Secrets:** Never hardcode passwords in code!

---

Happy trading! 🚀📈
