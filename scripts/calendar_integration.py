"""
Calendar Integration
Syncs with Calendly, Cal.com, or Google Calendar to automate meeting scheduling.
Provides a unified API for creating availability links and checking schedules.

Usage:
    python scripts/calendar_integration.py --calendly --token TOKEN --check "2026-06-01"
    python scripts/calendar_integration.py --ical --url https://calendar.google.com/.../basic.ics
    python scripts/calendar_integration.py --available --start 2026-06-01 --days 7
"""

import os
import json
import argparse
from datetime import datetime, timedelta, timezone
from urllib.request import Request, urlopen
from urllib.parse import urlencode

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def check_calendly(api_token: str, date: str = None) -> list:
    """Get scheduled events from Calendly."""
    url = "https://api.calendly.com/scheduled_events"
    headers = {
        "Authorization": f"Bearer {api_token}",
        "Content-Type": "application/json",
    }

    params = {}
    if date:
        params["min_start_time"] = f"{date}T00:00:00Z"
        params["max_start_time"] = f"{date}T23:59:59Z"

    if params:
        url += "?" + urlencode(params)

    try:
        req = Request(url, headers=headers)
        resp = urlopen(req, timeout=15)
        data = json.loads(resp.read().decode())
        events = []
        for event in data.get("collection", []):
            events.append({
                "name": event.get("name", "Meeting"),
                "start": event.get("start_time", ""),
                "end": event.get("end_time", ""),
                "status": event.get("status", ""),
                "location": event.get("location", {}).get("location", "") if isinstance(event.get("location"), dict) else "",
                "invitee": (event.get("invitees_counter", {}) or {}).get("total", 0),
            })
        return events
    except Exception as e:
        print(f"  [!] Calendly error: {e}")
        return []


def check_ical(ical_url: str, days: int = 7) -> list:
    """Parse iCal feed and return upcoming events."""
    import re
    try:
        req = Request(ical_url)
        resp = urlopen(req, timeout=15)
        content = resp.read().decode("utf-8")
    except Exception as e:
        print(f"  [!] iCal error: {e}")
        return []

    events = []
    current_event = {}
    lines = content.split("\n")

    for line in lines:
        line = line.strip()
        if line == "BEGIN:VEVENT":
            current_event = {}
        elif line == "END:VEVENT":
            if current_event:
                events.append(current_event)
                current_event = {}
        elif ":" in line:
            key, _, value = line.partition(":")
            key = key.split(";")[0]
            if key in ("SUMMARY", "DTSTART", "DTEND", "DESCRIPTION", "LOCATION"):
                if key == "DTSTART":
                    try:
                        value = datetime.strptime(value[:8], "%Y%m%d").strftime("%Y-%m-%d")
                    except ValueError:
                        pass
                current_event[key.lower()] = value

    return events


def calculate_availability(events: list, start_date: str, days: int = 7) -> list:
    """Calculate available time slots from busy events."""
    start = datetime.strptime(start_date, "%Y-%m-%d")
    busy_times = []

    for event in events:
        if event.get("dtstart") and event.get("dtend"):
            try:
                busy_start = datetime.fromisoformat(event["dtstart"].replace("Z", "+00:00"))
                busy_end = datetime.fromisoformat(event["dtend"].replace("Z", "+00:00"))
                busy_times.append((busy_start, busy_end))
            except (ValueError, TypeError):
                pass

    available_slots = []
    day_start_hour = 9
    day_end_hour = 17
    slot_duration = timedelta(minutes=30)

    for d in range(days):
        current_day = start + timedelta(days=d)
        if current_day.weekday() >= 5:
            continue

        slot_start = current_day.replace(hour=day_start_hour, minute=0, second=0, microsecond=0)
        day_end = current_day.replace(hour=day_end_hour, minute=0, second=0, microsecond=0)

        while slot_start + slot_duration <= day_end:
            slot_end = slot_start + slot_duration
            is_busy = any(
                bs < slot_end and be > slot_start
                for bs, be in busy_times
            )
            if not is_busy:
                available_slots.append({
                    "date": current_day.strftime("%Y-%m-%d"),
                    "start": slot_start.strftime("%H:%M"),
                    "end": slot_end.strftime("%H:%M"),
                })
            slot_start += slot_duration

    return available_slots


def generate_meeting_link(service: str = "calendly", username: str = None, event_type: str = None) -> str:
    """Generate a meeting booking link."""
    links = {
        "calendly": f"https://calendly.com/{username or 'yourusername'}/{event_type or '30min'}",
        "cal.com": f"https://cal.com/{username or 'yourusername'}/{event_type or '30min'}",
        "google": "https://calendar.app.google/yourlink",
    }
    return links.get(service, links["calendly"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Calendar Integration")
    parser.add_argument("--calendly", action="store_true", help="Check Calendly events")
    parser.add_argument("--token", help="Calendly API token", default=os.environ.get("CALENDLY_TOKEN", ""))
    parser.add_argument("--ical", help="iCal URL to parse")
    parser.add_argument("--check", help="Check calendar for a specific date (YYYY-MM-DD)")
    parser.add_argument("--available", action="store_true", help="Show available time slots")
    parser.add_argument("--start", default=datetime.now().strftime("%Y-%m-%d"), help="Start date")
    parser.add_argument("--days", type=int, default=7, help="Number of days to check")
    parser.add_argument("--link", help="Generate booking link (calendly, cal.com)")
    args = parser.parse_args()

    if args.calendly:
        events = check_calendly(args.token, args.check)
        if events:
            print(f"\nCalendly Events ({args.check or 'upcoming'}):")
            for e in events:
                print(f"  {e['start'][:19]} | {e['name'][:40]} | Status: {e['status']}")
        else:
            print("No events found")

    elif args.ical:
        events = check_ical(args.ical, args.days)
        print(f"\niCal Events ({len(events)} found):")
        for e in events[:10]:
            print(f"  {e.get('dtstart', '?')} | {e.get('summary', 'No title')[:50]}")

    elif args.available:
        ical_url = args.ical or os.environ.get("ICAL_URL", "")
        if ical_url:
            events = check_ical(ical_url, args.days)
        else:
            events = check_calendly(args.token, "")
        slots = calculate_availability(events, args.start, args.days)
        print(f"\nAvailable Slots ({len(slots)} found):")
        for s in slots[:20]:
            print(f"  {s['date']} | {s['start']} - {s['end']}")
        if len(slots) > 20:
            print(f"  ... and {len(slots) - 20} more")

    elif args.link:
        link = generate_meeting_link(args.link)
        print(f"\nBooking link: {link}")
        print("Add this to your email templates as {calendar_link}")

    else:
        parser.print_help()
