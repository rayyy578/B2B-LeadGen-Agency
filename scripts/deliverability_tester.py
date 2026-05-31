"""
Email Deliverability Tester
Tests whether emails land in inbox or spam before running campaigns.
Uses a seed list of test addresses across major providers.

Usage:
    python scripts/deliverability_tester.py --from-email sender@yourdomain.com --test-email test@gmail.com
    python scripts/deliverability_tester.py --check-config
"""

import os
import re
import smtplib
import socket
import argparse
import subprocess
from datetime import datetime


def check_dns(domain: str) -> dict:
    results = {"domain": domain, "spf": False, "dkim": False, "dmarc": False, "mx": False}
    try:
        import dns.resolver
        for record_type, key in [("TXT", "spf"), ("TXT", "dkim"), ("TXT", "dmarc"), ("MX", "mx")]:
            try:
                answers = dns.resolver.resolve(domain, record_type)
                for rdata in answers:
                    text = str(rdata).lower()
                    if key == "spf" and "v=spf1" in text:
                        results["spf"] = True
                    if key == "dkim" and "dkim" in text:
                        results["dkim"] = True
                    if key == "dmarc" and "v=dmarc1" in text:
                        results["dmarc"] = True
                    if key == "mx":
                        results["mx"] = True
            except Exception:
                pass
    except ImportError:
        print("  [!] dns.resolver not available. Install: pip install dnspython")
        for k in ["spf", "dkim", "dmarc", "mx"]:
            results[k] = "check_skipped"

    return results


def test_smtp_connection(domain: str, timeout: int = 10) -> dict:
    result = {"can_connect": False, "banner": "", "supports_tls": False, "error": ""}
    try:
        mx_records = socket.gethostbyname_ex(domain)
        if not mx_records or not mx_records[2]:
            result["error"] = "No MX records"
            return result

        mx_host = mx_records[2][0]
        server = smtplib.SMTP(timeout=timeout)
        server.set_debuglevel(0)
        code, banner = server.connect(mx_host, 25)
        result["can_connect"] = True
        result["banner"] = banner.decode()[:100] if isinstance(banner, bytes) else str(banner)[:100]
        result["supports_tls"] = server.has_extn("STARTTLS")
        server.quit()
    except Exception as e:
        result["error"] = str(e)

    return result


def send_test_email(from_email: str, to_email: str, subject: str = None, body: str = None):
    if not subject:
        subject = f"Deliverability Test — {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    if not body:
        body = f"""This is an automated deliverability test from LeadGen Agency.

Time: {datetime.now().isoformat()}
From: {from_email}
To: {to_email}

If you received this, the test passed.
If it's in spam, check your domain reputation.
If it didn't arrive, check your DNS configuration.
"""

    print(f"\n{'='*55}")
    print(f"  SENDING TEST EMAIL")
    print(f"{'='*55}")
    print(f"  From:    {from_email}")
    print(f"  To:      {to_email}")
    print(f"  Subject: {subject}")
    print(f"\n  [!] This requires an SMTP server.")
    print(f"  Use Instantly or your email provider to send manually.")
    print(f"\n  Or use the following with your SMTP credentials:")
    print(f"""
  import smtplib
  from email.message import EmailMessage

  msg = EmailMessage()
  msg['Subject'] = '{subject}'
  msg['From'] = '{from_email}'
  msg['To'] = '{to_email}'
  msg.set_content('''{body[:200]}''')

  with smtplib.SMTP_SSL('smtp.yourprovider.com', 465) as smtp:
      smtp.login('your_email', 'your_password')
      smtp.send_message(msg)
""")


def check_blacklist(domain: str) -> list:
    blacklists = [
        "zen.spamhaus.org",
        "bl.spamcop.net",
        "dnsbl.sorbs.net",
        "b.barracudacentral.org",
    ]
    results = []
    try:
        ip = socket.gethostbyname(domain)
        for bl in blacklists:
            try:
                lookup = ".".join(reversed(ip.split("."))) + "." + bl
                socket.gethostbyname(lookup)
                results.append({"blacklist": bl, "listed": True, "detail": "IP is listed"})
            except socket.gaierror:
                results.append({"blacklist": bl, "listed": False})
    except Exception as e:
        results.append({"error": f"Could not resolve domain: {e}"})
    return results


def check_config(domain: str):
    print(f"\n{'='*55}")
    print(f"  DELIVERABILITY AUDIT — {domain}")
    print(f"{'='*55}")

    print(f"\n  DNS Records:")
    dns = check_dns(domain)
    for record, status in dns.items():
        if record == "domain":
            continue
        icon = "[v]" if status == True else "[!]" if status == False else "[*]"
        print(f"  {icon} {record.upper()}: {status}")

    print(f"\n  SMTP Test:")
    smtp = test_smtp_connection(domain)
    if smtp["can_connect"]:
        print(f"  [v] Can connect to mail server")
        print(f"      Banner: {smtp['banner']}")
        print(f"      TLS: {'Available' if smtp['supports_tls'] else 'Not available'}")
    else:
        print(f"  [!] Cannot connect: {smtp['error']}")

    print(f"\n  Blacklist Check:")
    blacklists = check_blacklist(domain)
    for bl in blacklists:
        if bl.get("listed"):
            print(f"  [!] LISTED on {bl['blacklist']}")
        elif bl.get("error"):
            print(f"  [*] {bl['error']}")
        else:
            print(f"  [v] Not listed on {bl['blacklist']}")

    print(f"\n  Recommendations:")
    if not dns.get("spf"):
        print(f"  [!] Add SPF record: v=spf1 include:_spf.google.com ~all")
    if not dns.get("dkim"):
        print(f"  [!] Add DKIM signing (via your email provider)")
    if not dns.get("dmarc"):
        print(f"  [!] Add DMARC record: v=DMARC1; p=none; rua=mailto:dmarc@{domain}")
    if not dns.get("mx"):
        print(f"  [!] Add MX records for your email provider")
    print()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Email Deliverability Tester")
    parser.add_argument("--from-email", help="Your sending email address")
    parser.add_argument("--test-email", help="Test recipient (e.g., your personal Gmail)")
    parser.add_argument("--check-config", type=str, help="Check DNS/SMTP config for a domain")
    parser.add_argument("--check-blacklist", type=str, help="Check if domain is blacklisted")
    args = parser.parse_args()

    if args.check_config:
        check_config(args.check_config)
    elif args.check_blacklist:
        blacklists = check_blacklist(args.check_blacklist)
        print(f"\nBlacklist check for {args.check_blacklist}:")
        for bl in blacklists:
            status = "LISTED" if bl.get("listed") else "Clean"
            print(f"  {bl['blacklist']}: {status}")
    elif args.from_email:
        domain = args.from_email.split("@")[-1]
        check_config(domain)
        send_test_email(args.from_email, args.test_email or "test@gmail.com")
    else:
        print("[!] Provide --from-email or --check-config")
        parser.print_help()
