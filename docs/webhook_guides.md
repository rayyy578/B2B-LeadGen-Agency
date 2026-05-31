# Webhook Integration Guides

## Overview

The webhook server receives real-time events from email platforms.
It logs replies, bounces, and unsubscribes to the client's outreach log.

```bash
python scripts/webhook_server.py --port 8080
```

---

## 1. Instantly Setup

1. Go to **Settings > Webhooks** in Instantly
2. Click **Add Webhook**
3. Configure each event:

| Event | URL |
|-------|-----|
| Reply | `http://your-server:8080/instantly/reply` |
| Bounce | `http://your-server:8080/instantly/bounce` |
| Unsubscribe | `http://your-server:8080/instantly/unsubscribe` |
| Complaint | `http://your-server:8080/instantly/complaint` |

4. If using ngrok: `http://xxxx.ngrok.io/instantly/reply`
5. Click **Save**

### Instantly Payload Format
```json
{
  "email": "lead@company.com",
  "campaign_id": "camp_123",
  "type": "reply",
  "subject": "Re: Quick idea for Acme",
  "body": "I'm interested...",
  "timestamp": "2026-05-31T10:00:00Z"
}
```

---

## 2. SendGrid (Twilio)

1. Go to **Settings > Mail Settings > Event Webhook**
2. Set **HTTP Post URL**: `http://your-server:8080/sendgrid/event`
3. Select events:
   - [x] Opened
   - [x] Clicked
   - [x] Bounced
   - [x] Dropped
   - [x] Unsubscribed
4. Click **Save**

### SendGrid Payload
```json
[
  {
    "email": "lead@company.com",
    "event": "bounce",
    "category": ["leadgen"],
    "timestamp": 1717150000
  }
]
```

---

## 3. Google Workspace / Gmail

Gmail does not support webhooks natively. Use one of:

### Option A: Google Cloud Pub/Sub
1. Create a topic in Google Cloud Pub/Sub
2. Set up Gmail API watch on your inbox
3. Create a push subscription to: `http://your-server:8080/gmail/watch`
4. Requires Gmail API setup

### Option B: IMAP Polling
Use the built-in IMAP checker:

```python
# scripts/gmail_poller.py (included)
python scripts/gmail_poller.py --email you@gmail.com --password YOUR_APP_PASSWORD --interval 120
```

---

## 4. Outlook / Microsoft 365

Use Microsoft Graph API webhooks:

1. Register app in Azure AD
2. Grant `Mail.Read` permission
3. Create subscription to: `http://your-server:8080/outlook/notification`
4. See: https://learn.microsoft.com/en-us/graph/webhooks

---

## 5. Exposing Local Server (ngrok)

```bash
# Install ngrok: https://ngrok.com/download
ngrok http 8080
# Output: https://xxxx.ngrok.io -> http://localhost:8080
```

Then use `https://xxxx.ngrok.io/instantly/reply` in your webhook configs.

---

## 6. Auto-Start Webhook Server

### Windows (Task Scheduler)
```powershell
# Create scheduled task to start on boot
$action = New-ScheduledTaskAction -Execute "python" -Argument "scripts\webhook_server.py --port 8080" -WorkingDirectory "C:\Users\Rayen\Downloads\B2B-LeadGen-Agency"
$trigger = New-ScheduledTaskTrigger -AtStartup
Register-ScheduledTask -TaskName "LeadGenWebhook" -Action $action -Trigger $trigger -RunLevel Highest
```

### Linux (systemd)
```ini
[Unit]
Description=LeadGen Webhook Server
After=network.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/home/ubuntu/leadgen
ExecStart=/usr/bin/python3 scripts/webhook_server.py --port 8080
Restart=always

[Install]
WantedBy=multi-user.target
```

### Docker
```bash
docker-compose up -d leadgen-webhook
```

---

## 7. Testing Webhooks

```bash
# Test with curl
curl -X POST http://localhost:8080/instantly/reply \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","type":"reply","client":"AcmeCorp"}'

# Check health
curl http://localhost:8080/health
```
