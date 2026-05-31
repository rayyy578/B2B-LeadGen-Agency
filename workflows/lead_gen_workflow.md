# Lead Generation Workflow

## End-to-End Pipeline

```mermaid
flowchart TD
    A[Define ICP with Client] --> B[Build Prospect List]
    B --> C[Apollo.io Search]
    C --> D[Export to CSV]
    D --> E[Enrich with Clay]
    E --> F[Score & Segment Leads]
    F --> G{Score >= 40?}
    G -->|Yes| H[Upload to Instantly]
    G -->|No| I[Archive or Recycle]
    H --> J[Email Warmup 2 Weeks]
    J --> K[Launch Campaign]
    K --> L[Monitor Replies]
    L --> M{Reply?}
    M -->|Yes| N[Qualify Lead]
    M -->|No| O[Send Follow-ups]
    O --> P[4-email sequence]
    P --> L
    N --> Q[Handoff to Client]
    Q --> R[Client Books Meeting]
    R --> S[Log Outcome]
    S --> T[Report Weekly]
```

## Weekly Schedule (Per Client)

### Monday — List Building (3h)
- Apollo search with updated filters
- Export 100–200 prospects
- Run Clay enrichment

### Tuesday — List Processing (2h)
- Score leads with `score_leads.py`
- Segment into Hot/Warm/Cold
- Remove duplicates from previous weeks

### Wednesday — Campaign Ops (2h)
- Upload new leads to Instantly
- Rotate subject lines (A/B test)
- Check warmup status

### Thursday — Engagement (2h)
- Reply to LinkedIn DMs
- Respond to email replies
- Forward hot leads to client

### Friday — Reporting (1h)
- Compile weekly report
- Send to client
- Plan next week's ICP adjustments

## Monthly Cycle

| Week | Activity |
|------|----------|
| Week 1 | Fresh list building + new campaign |
| Week 2 | Nurture + LinkedIn outreach |
| Week 3 | Optimize subject lines + offers |
| Week 4 | Close loops + plan next month |

## ICP Refinement Loop

After each 100 prospects:
1. Review which titles replied most
2. Review which industries converted best
3. Review which email subjects got opens
4. Adjust ICP filters accordingly
5. Rinse and repeat
