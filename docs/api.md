# LeadGen Agency REST API

## Overview

The API provides programmatic access to all system functions.
Start the server with:

```bash
python api/server.py
python api/server.py --port 5000 --debug
```

Or with Docker:

```bash
docker-compose up leadgen-api
```

## Endpoints

### Health Check

```
GET /health
```

Response:
```json
{
  "service": "LeadGen Agency API",
  "version": "1.0.0",
  "status": "running"
}
```

### List Campaigns

```
GET /campaigns
```

Response:
```json
{
  "AcmeCorp": { "tier": "growth", "status": "active", "leads": 87, "replies": 14, "meetings": 5 }
}
```

### Get Campaign

```
GET /campaigns/<client>
```

### Create Campaign

```
POST /campaigns
Content-Type: application/json

{
  "client": "NewClient",
  "tier": "growth"
}
```

### Get Leads

```
GET /campaigns/<client>/leads
```

### Add Leads

```
POST /campaigns/<client>/leads
Content-Type: application/json

{
  "leads": [
    {
      "first_name": "Jane",
      "last_name": "Doe",
      "title": "CEO",
      "company": "Acme",
      "email": "jane@acme.com"
    }
  ]
}
```

### Get Metrics

```
GET /campaigns/<client>/metrics
```

Response:
```json
{
  "client": "AcmeCorp",
  "total_leads": 87,
  "emails_sent": 312,
  "replies": 14,
  "reply_rate_pct": 4.5,
  "leads_by_segment": { "Hot": 12, "Warm": 45, "Cold": 30 }
}
```

### Webhook Receiver

```
POST /webhook
Content-Type: application/json

{
  "event": "reply",
  "email": "lead@example.com",
  "client": "AcmeCorp"
}
```

## cURL Examples

```bash
# Health check
curl http://localhost:5000/health

# List campaigns
curl http://localhost:5000/campaigns

# Create campaign
curl -X POST http://localhost:5000/campaigns \
  -H "Content-Type: application/json" \
  -d '{"client":"NewClient","tier":"growth"}'

# Get leads
curl http://localhost:5000/campaigns/NewClient/leads

# Add leads
curl -X POST http://localhost:5000/campaigns/NewClient/leads \
  -H "Content-Type: application/json" \
  -d '{"leads":[{"first_name":"Jane","last_name":"Doe","email":"jane@acme.com"}]}'

# Get metrics
curl http://localhost:5000/campaigns/NewClient/metrics
```
