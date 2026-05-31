# Instantly Setup Guide

## Free Tier: 1 warmup slot, limited sending

### Step 1: Account
1. Go to https://instantly.ai
2. Sign up (free tier available)
3. Verify email

### Step 2: Domain Setup
1. Settings → Domains → Add Domain
2. Configure SPF, DKIM, DMARC records
   - Add CNAME and TXT records in your DNS provider
   - Wait for verification (24–48h)

### Step 3: Inbox Setup
1. Add sending email address (or use subdomain)
2. Connect via SMTP or Google/Outlook OAuth

### Step 4: Warmup (Critical!)
1. Go to Warmup → Add Inbox
2. Set warmup: 1–2 weeks minimum before campaigns
3. Start with 5 emails/day → ramp to 20/day
4. Reply to warmup emails (AI handles this)

### Step 5: Campaign Creation
1. Campaigns → New Campaign
2. Upload CSV with: First Name, Last Name, Email, Company, Title
3. Create sequence:
   - Email 1: Day 0 (use template 01)
   - Email 2: Day 3 (use template 02)
   - Email 3: Day 7 (use template 03)
   - Email 4: Day 12 (use template 04)
4. Set daily limit: 20–30/day (per inbox)
5. Enable open tracking

### Step 6: Campaign Settings
- Send window: 8am–11am, 1pm–4pm (recipient timezone)
- Delay between emails: 30–90 seconds
- Max per day per inbox: 30
- Bounce handling: auto-pause if >5% bounce

### Lead Routing
- Replies → forward to client
- Bounces → remove from list
- Unsubscribes → auto-removed
- Interested → tag as "Hot" in CRM
