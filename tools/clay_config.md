# Clay Setup Guide

## Free Tier: 100 credits/month

### Step 1: Account
1. Go to https://www.clay.com
2. Sign up (free tier available)
3. Complete onboarding

### Step 2: API Key
1. Settings → API
2. Create API key
3. Set as env var:
   ```
   $env:CLAY_API_KEY = "your_api_key_here"
   ```

### Step 3: First Waterfall (Enrichment)

**Recommended Waterfall:**
1. **Email verification** — verify email deliverability
2. **Company enrichment** — size, revenue, industry
3. **Tech detection** — what software they use
4. **Phone finder** — if available
5. **LinkedIn URL** — find/verify profile

### Step 4: Usage Strategy (Free Tier)
- 100 credits/mo = ~50 enriched people
- Prioritize: email verification + tech detection
- Skip phone (expensive credits)
- Only enrich prospects that pass initial filter

### Step 5: Integrations
- **Apollo → Clay**: Export from Apollo, enrich in Clay
- **Clay → CSV**: Download enriched data
- **CSV → Instantly**: Upload to campaign

### Credit Efficiency Tips
- Run email verification first (cheap) before full enrichment
- Batch enrich in groups of 10–20
- Use "if email valid" condition to gate expensive lookups
