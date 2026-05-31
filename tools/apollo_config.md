# Apollo.io Setup Guide

## Free Tier: 10,000 credits/month

### Step 1: Account Creation
1. Go to https://www.apollo.io
2. Sign up with work email (free tier available)
3. Verify email and complete onboarding

### Step 2: API Key
1. Settings → API Center
2. Create new API key
3. Copy key → set as env var:
   ```
   $env:APOLLO_API_KEY = "your_api_key_here"
   ```

### Step 3: Search Configuration

**Recommended Filters for Lead Gen:**
| Field | Setting |
|-------|---------|
| Title | CEO, Founder, VP Sales, Head of Growth |
| Company Size | 11–50, 51–200, 201–500 |
| Location | United States, United Kingdom, Canada |
| Technology | Salesforce, HubSpot, Shopify (buying signals) |
| Department | C-Level, VP, Director |

### Step 4: Export
1. Search → Select all → Add to list
2. List → Export → CSV
3. Include: Name, Title, Company, Email, LinkedIn, Phone

### Step 5: Sequences (in-app)
1. Go to Sequences → New Sequence
2. Import your CSV
3. Create 4-step sequence using templates in `/templates/email/`
4. Set daily send limit: 30–50/day

### Credit Optimization
- Email found = 1 credit
- Phone found = 5 credits
- Bulk export = 1 credit/contact
- Use filters aggressively to avoid wasted credits
