"""
Invoice Generator for Client Billing
Creates professional PDF/HTML invoices for client retainer billing.

Usage:
    python scripts/invoice_generator.py --client "AcmeCorp" --month 2026-05
    python scripts/invoice_generator.py --client "AcmeCorp" --month 2026-05 --send
"""

import os
import json
import argparse
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
INVOICES_DIR = os.path.join(BASE_DIR, "invoices")

TIER_PRICES = {
    "starter": 1000,
    "growth": 2000,
    "scale": 3000,
}


def get_campaign_data(client: str) -> dict:
    path = os.path.join(DATA_DIR, "campaigns.json")
    if not os.path.exists(path):
        return None
    with open(path, "r") as f:
        campaigns = json.load(f)
    return campaigns.get(client)


def get_leads_count_for_month(client: str, month: str) -> int:
    safe = client.lower().replace(" ", "_").replace("'", "")
    path = os.path.join(DATA_DIR, f"{safe}_leads.csv")
    if not os.path.exists(path):
        return 0
    count = 0
    with open(path, "r", encoding="utf-8") as f:
        import csv
        for row in csv.DictReader(f):
            date_added = row.get("date_added", "")
            if date_added and date_added.startswith(month):
                count += 1
    return count


def get_replies_for_month(client: str, month: str) -> int:
    safe = client.lower().replace(" ", "_").replace("'", "")
    path = os.path.join(DATA_DIR, f"{safe}_outreach_log.csv")
    if not os.path.exists(path):
        return 0
    count = 0
    with open(path, "r", encoding="utf-8") as f:
        import csv
        for row in csv.DictReader(f):
            date = row.get("date", "")
            action = row.get("action", "")
            if action == "replied" and date and date.startswith(month):
                count += 1
    return count


def generate_invoice(client: str, month: str) -> str:
    campaign = get_campaign_data(client)
    if not campaign:
        print(f"[!] No campaign found for {client}")
        return

    tier = campaign.get("tier", "growth")
    price = TIER_PRICES.get(tier, 2000)
    leads_delivered = get_leads_count_for_month(client, month) or campaign.get("leads_delivered_this_month", 0)
    replies = get_replies_for_month(client, month) or campaign.get("replies_received", 0)
    meetings = campaign.get("meetings_booked", 0)

    invoice_num = f"INV-{client[:3].upper()}-{month.replace('-','')}"
    due_date = datetime.now().replace(day=15)
    if datetime.now().day > 15:
        due_date = due_date.replace(month=due_date.month + 1)
    due_str = due_date.strftime("%B %d, %Y")

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Invoice {invoice_num}</title>
    <style>
        body {{ font-family: 'Segoe UI', -apple-system, sans-serif; max-width: 800px; margin: 40px auto; padding: 40px; color: #1a1a1a; background: white; }}
        .header {{ display: flex; justify-content: space-between; align-items: start; margin-bottom: 40px; }}
        .header .agency {{ font-size: 24px; font-weight: 700; color: #2563eb; }}
        .header .invoice-details {{ text-align: right; }}
        .header .invoice-details .num {{ font-size: 20px; font-weight: 600; }}
        .header .invoice-details .status {{ display: inline-block; background: #dcfce7; color: #16a34a; padding: 2px 12px; border-radius: 12px; font-size: 13px; margin-top: 4px; }}
        table {{ width: 100%; border-collapse: collapse; margin: 30px 0; }}
        th {{ text-align: left; padding: 12px; border-bottom: 2px solid #e2e8f0; color: #64748b; font-size: 13px; text-transform: uppercase; }}
        td {{ padding: 12px; border-bottom: 1px solid #f1f5f9; }}
        .total {{ text-align: right; margin-top: 20px; padding-top: 20px; border-top: 2px solid #e2e8f0; }}
        .total .label {{ font-size: 14px; color: #64748b; }}
        .total .amount {{ font-size: 32px; font-weight: 700; color: #2563eb; }}
        .breakdown {{ margin: 20px 0; padding: 20px; background: #f8fafc; border-radius: 8px; }}
        .breakdown h3 {{ margin-bottom: 12px; font-size: 14px; color: #64748b; }}
        .footer {{ margin-top: 50px; font-size: 13px; color: #94a3b8; text-align: center; border-top: 1px solid #e2e8f0; padding-top: 20px; }}
    </style>
</head>
<body>
    <div class="header">
        <div>
            <div class="agency">LeadGen Agency</div>
            <div style="color:#64748b;font-size:14px;margin-top:4px;">Lead Generation Services</div>
        </div>
        <div class="invoice-details">
            <div class="num">{invoice_num}</div>
            <div style="color:#64748b;font-size:14px;">{month}</div>
            <div class="status">Due {due_str}</div>
        </div>
    </div>

    <div style="margin-bottom:30px;">
        <div style="font-weight:600;">Bill To:</div>
        <div style="font-size:18px;font-weight:700;margin-top:4px;">{client}</div>
    </div>

    <table>
        <thead>
            <tr><th>Service</th><th>Details</th><th>Amount</th></tr>
        </thead>
        <tbody>
            <tr>
                <td><strong>{tier.title()} Tier</strong></td>
                <td>Monthly retainer — lead generation services</td>
                <td><strong>${price:,}.00</strong></td>
            </tr>
        </tbody>
    </table>

    <div class="breakdown">
        <h3>MONTHLY PERFORMANCE</h3>
        <table style="margin:0;">
            <tr><td style="border:none;padding:4px 0;">Leads Delivered</td><td style="border:none;padding:4px 0;text-align:right;font-weight:600;">{leads_delivered}</td></tr>
            <tr><td style="border:none;padding:4px 0;">Replies Received</td><td style="border:none;padding:4px 0;text-align:right;">{replies}</td></tr>
            <tr><td style="border:none;padding:4px 0;">Meetings Booked</td><td style="border:none;padding:4px 0;text-align:right;">{meetings}</td></tr>
            <tr><td style="border:none;padding:4px 0;">Reply Rate</td><td style="border:none;padding:4px 0;text-align:right;">{round(replies/max(leads_delivered,1)*100,1) if leads_delivered else 0}%</td></tr>
        </table>
    </div>

    <div class="total">
        <div class="label">Total Due</div>
        <div class="amount">${price:,}.00</div>
        <div style="color:#64748b;font-size:13px;">Due by {due_str}</div>
    </div>

    <div class="footer">
        LeadGen Agency &bull; {datetime.now().strftime('%Y')}<br>
        Payment: ACH / Wire / Credit Card &bull; Net 15
    </div>
</body>
</html>"""

    os.makedirs(INVOICES_DIR, exist_ok=True)
    filename = f"{invoice_num}.html"
    filepath = os.path.join(INVOICES_DIR, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"[v] Invoice generated: {filepath}")
    print(f"    Client: {client} | Month: {month} | Amount: ${price:,}")
    print(f"    Leads: {leads_delivered} | Replies: {replies} | Meetings: {meetings}")

    return filepath


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Invoice Generator")
    parser.add_argument("--client", required=True, help="Client name")
    parser.add_argument("--month", default=datetime.now().strftime("%Y-%m"), help="Billing month (YYYY-MM)")
    parser.add_argument("--send", action="store_true", help="Open invoice in browser")
    args = parser.parse_args()

    path = generate_invoice(args.client, args.month)
    if args.send and path:
        import webbrowser
        webbrowser.open(f"file://{os.path.abspath(path)}")
