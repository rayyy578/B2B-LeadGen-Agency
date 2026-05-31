"""
End-to-End Integration Tests
Tests the full lead generation pipeline end-to-end using sample data.

Run with: python -m pytest tests/test_integration.py -v
Or:       python tests/run_tests.py
"""

import os
import sys
import json
import csv
import tempfile
import unittest
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))


class TestIntegration(unittest.TestCase):
    """Full pipeline integration test."""

    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.mkdtemp()
        cls.data_dir = cls.temp_dir

        cls.campaigns_file = os.path.join(cls.data_dir, "campaigns.json")
        cls.leads_file = os.path.join(cls.data_dir, "test_client_leads.csv")
        cls.outreach_file = os.path.join(cls.data_dir, "test_client_outreach_log.csv")

        # Mock DATA_DIR
        cls.patchers = []

    def setUp(self):
        # Patch data directories for each test
        import campaign_manager as cm
        self.cm_patcher = unittest.mock.patch.object(cm, "DATA_DIR", self.data_dir)
        self.cm_patcher.start()
        self.addCleanup(self.cm_patcher.stop)

    def _write_campaigns(self, campaigns):
        with open(self.campaigns_file, "w") as f:
            json.dump(campaigns, f, indent=2)

    def _write_leads(self, leads):
        fieldnames = ["first_name","last_name","title","company","email","linkedin_url","score","segment","status","date_added"]
        with open(self.leads_file, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fieldnames)
            w.writeheader()
            w.writerows(leads)

    def _write_outreach(self, entries):
        fieldnames = ["date","email","action","status","notes"]
        with open(self.outreach_file, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fieldnames)
            w.writeheader()
            w.writerows(entries)

    def test_01_full_pipeline_flow(self):
        """Test: init campaign -> add leads -> score -> log outreach -> check metrics."""
        import campaign_manager as cm

        # Init campaign
        cm.init_campaign("TestClient", "growth")
        campaigns = cm.load_campaigns()
        self.assertIn("TestClient", campaigns)
        self.assertEqual(campaigns["TestClient"]["tier"], "growth")

        # Add leads
        temp_leads = os.path.join(self.temp_dir, "import_leads.csv")
        with open(temp_leads, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["first_name","last_name","title","company","email","score","segment"])
            w.writerow(["Jane","Doe","CEO","Acme","jane@acme.com","85","Hot"])
            w.writerow(["John","Smith","VP","Beta","john@beta.com","72","Hot"])
            w.writerow(["Bob","Wilson","Intern","Gamma","bob@gamma.com","25","Cold"])

        cm.add_leads("TestClient", temp_leads)
        campaigns = cm.load_campaigns()
        self.assertEqual(campaigns["TestClient"]["leads_delivered_this_month"], 3)

        # Score leads
        from score_leads import score_prospect
        scores = []
        with open(campaigns["TestClient"]["leads_file"], "r") as f:
            for row in csv.DictReader(f):
                result = score_prospect(row)
                scores.append(result)
        self.assertEqual(len(scores), 3)
        self.assertEqual(scores[0]["segment"], "Hot")
        self.assertEqual(scores[2]["segment"], "Cold")

        # Log outreach
        cm.log_reply("TestClient", "jane@acme.com", "replied", "Interested")
        cm.log_reply("TestClient", "john@beta.com", "meeting_booked", "Booked for Friday")
        campaigns = cm.load_campaigns()
        self.assertEqual(campaigns["TestClient"]["replies_received"], 1)
        self.assertEqual(campaigns["TestClient"]["meetings_booked"], 1)

        print("  [v] Full pipeline test passed")

    def test_02_scoring_consistency(self):
        """Test that scoring is deterministic and consistent."""
        from score_leads import score_prospect

        test_cases = [
            ({"title": "CEO", "company_size": "51-200", "industry": "software",
              "location": "United States", "email": "a@b.com", "phone": "+1",
              "company_funding": "series a"}, "Hot"),
            ({"title": "Intern", "company_size": "1-10", "industry": "retail",
              "location": "Unknown", "email": "", "phone": "",
              "company_funding": ""}, "Cold"),
        ]

        for row, expected_segment in test_cases:
            result = score_prospect(row)
            self.assertEqual(result["segment"], expected_segment,
                             f"Expected {expected_segment} for {row['title']}, got {result['segment']}")
        print("  [v] Scoring consistency test passed")

    def test_03_deduplication(self):
        """Test deduplication logic."""
        from dedupe_leads import find_duplicates

        rows = [
            {"first_name":"A","last_name":"1","email":"a@a.com","linkedin_url":"","company":"A"},
            {"first_name":"A","last_name":"1","email":"a@a.com","linkedin_url":"","company":"A"},
            {"first_name":"B","last_name":"2","email":"b@b.com","linkedin_url":"","company":"B"},
        ]
        unique, dups = find_duplicates(rows)
        self.assertEqual(len(unique), 2)
        self.assertEqual(len(dups), 1)
        print("  [v] Deduplication test passed")

    def test_04_campaign_persistence(self):
        """Test that campaign data persists across reloads."""
        import campaign_manager as cm

        cm.init_campaign("PersistTest", "scale")
        campaigns = cm.load_campaigns()
        campaigns["PersistTest"]["replies_received"] = 10
        campaigns["PersistTest"]["meetings_booked"] = 3
        cm.save_campaigns(campaigns)

        reloaded = cm.load_campaigns()
        self.assertEqual(reloaded["PersistTest"]["replies_received"], 10)
        self.assertEqual(reloaded["PersistTest"]["meetings_booked"], 3)
        self.assertEqual(reloaded["PersistTest"]["lead_limit"], 300)
        print("  [v] Persistence test passed")

    def test_05_notification_system(self):
        """Test notification creation and retrieval."""
        from notification_center import send, list_notifications, unread_count, mark_read

        send("TestClient", "reply", "Test reply", "Test message")
        send("TestClient", "meeting", "Test meeting", "Test meeting msg")

        notifs = list_notifications("TestClient")
        self.assertEqual(len(notifs), 2)

        count = unread_count("TestClient")
        self.assertEqual(count, 2)

        mark_read(notifs[0]["id"])
        count = unread_count("TestClient")
        self.assertEqual(count, 1)
        print("  [v] Notification system test passed")

    def test_06_auth_system(self):
        """Test authentication basics."""
        from auth import create_api_key, validate_api_key, revoke_api_key

        key_data = create_api_key("test_key", "admin")
        self.assertEqual(key_data["role"], "admin")
        self.assertTrue(key_data["key"].startswith("lg_"))

        validation = validate_api_key(key_data["key"])
        self.assertTrue(validation["valid"])
        self.assertEqual(validation["role"], "admin")

        revoke_api_key(key_data["key"][:12])
        validation = validate_api_key(key_data["key"])
        self.assertFalse(validation["valid"])
        print("  [v] Auth system test passed")

    def test_07_db_migration_and_query(self):
        """Test SQLite database operations."""
        from database import init_db, query, migrate_client

        # Point to temp dir
        import database as db
        original_db = db.DB_PATH
        db.DB_PATH = os.path.join(self.temp_dir, "test_leadgen.db")

        try:
            init_db()

            # Write a leads file then migrate
            self._write_leads([
                {"first_name":"Jane","last_name":"Doe","title":"CEO","company":"Acme",
                 "email":"jane@acme.com","linkedin_url":"","score":"85","segment":"Hot",
                 "status":"added","date_added":"2026-05-01"},
            ])

            migrate_client("TestClient")

            result = query("SELECT COUNT(*) as c FROM leads")
            self.assertGreater(result[0]["c"], 0)

            result = query("SELECT segment, COUNT(*) as c FROM leads GROUP BY segment")
            self.assertTrue(len(result) > 0)
        finally:
            db.DB_PATH = original_db

        print("  [v] Database test passed")


if __name__ == "__main__":
    import unittest.mock
    unittest.main()
