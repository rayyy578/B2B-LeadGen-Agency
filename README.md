# B2B Lead Generation Agency

> A production-ready lead generation system for running a B2B lead gen agency — built to find prospects, enrich data, run email campaigns, and track results.

## Quick Start

```powershell
# 1. Set up API keys
$env:APOLLO_API_KEY = "your_key"
$env:CLAY_API_KEY = "your_key"

# 2. Initialize a client campaign
python outreach\campaign_manager.py --init --client "AcmeCorp" --tier growth

# 3. Scrape prospects
python scripts\scrape_apollo.py --industry "software" --title "CEO" --limit 100

# 4. Enrich and score
python scripts\enrich_clay.py --input data\prospects_apollo_*.csv
python scripts\score_leads.py --input data\enriched.csv

# 5. Add to campaign and start outreach
python outreach\campaign_manager.py --add-leads --client "AcmeCorp" --file data\scored.csv
```

## Directory Structure

```
B2B-LeadGen-Agency/
├── README.md
├── .env.example
├── requirements.txt
├── docs/
│   ├── business-plan.md       # Full business plan
│   ├── strategy.md            # ICP, channels, scoring
│   └── sop.md                 # Standard operating procedures
├── scripts/
│   ├── scrape_apollo.py       # Prospect discovery via Apollo API
│   ├── enrich_clay.py         # Data enrichment via Clay API
│   └── score_leads.py         # Lead scoring + segmentation
├── templates/
│   ├── email/
│   │   ├── 01_cold_email.md
│   │   ├── 02_follow_up_social_proof.md
│   │   ├── 03_direct_offer.md
│   │   ├── 04_breakup.md
│   │   └── 05_linkedin_dm.md
│   └── proposals/
│       └── client_proposal.md
├── tools/
│   ├── apollo_config.md       # Apollo.io setup guide
│   ├── instantly_config.md    # Instantly setup guide
│   └── clay_config.md         # Clay setup guide
├── workflows/
│   └── lead_gen_workflow.md   # End-to-end pipeline + schedule
├── outreach/
│   └── campaign_manager.py    # Campaign orchestration & tracking
└── data/
    ├── campaigns.json         # Campaign state
    ├── prospects.csv          # Sample structure
    └── leads_tracker.csv      # Sample tracking
```

## Pricing Model

| Tier    | Price    | Leads/Mo | Outreach          |
|---------|----------|----------|-------------------|
| Starter | $1,000   | 50       | Email only        |
| Growth  | $2,000   | 150      | Email + LinkedIn   |
| Scale   | $3,000   | 300+     | Full multi-channel |

## Tool Stack (Free Tiers Available)

- **Apollo.io** — 10k credits/mo (lead database + sequencing)
- **Instantly** — 1 warmup slot free (cold email delivery)
- **Clay** — 100 credits/mo (data enrichment)
- **Make.com / n8n** — 1k ops/mo (automation)

## Requirements

- Python 3.8+
- API keys for Apollo.io, Clay (optional for enrichment)
- A domain with proper SPF/DKIM/DMARC for email sending
