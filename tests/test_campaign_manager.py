"""Tests for the campaign manager."""

import os
import sys
import json
import csv
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "scripts"))


class TestCampaignManager(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.data_dir = os.path.join(self.temp_dir, "data")
        os.makedirs(self.data_dir, exist_ok=True)

        self.patcher = patch("campaign_manager.DATA_DIR", self.data_dir)
        self.patcher.start()

    def tearDown(self):
        self.patcher.stop()

    def test_init_campaign_creates_entry(self):
        from campaign_manager import init_campaign, load_campaigns
        init_campaign("TestClient", "growth")

        campaigns = load_campaigns()
        self.assertIn("TestClient", campaigns)
        self.assertEqual(campaigns["TestClient"]["tier"], "growth")
        self.assertEqual(campaigns["TestClient"]["status"], "active")
        self.assertEqual(campaigns["TestClient"]["lead_limit"], 150)

    def test_init_campaign_creates_csv_files(self):
        from campaign_manager import init_campaign, load_campaigns
        init_campaign("My Agency", "scale")

        campaigns = load_campaigns()
        leads_file = campaigns["My Agency"]["leads_file"]
        outreach_file = campaigns["My Agency"]["outreach_log"]

        self.assertTrue(os.path.exists(leads_file))
        self.assertTrue(os.path.exists(outreach_file))

        with open(leads_file, "r") as f:
            headers = f.readline().strip().split(",")
            self.assertIn("email", headers)
            self.assertIn("score", headers)

    def test_add_leads_updates_count(self):
        from campaign_manager import init_campaign, add_leads, load_campaigns
        init_campaign("TestCo", "growth")

        leads_csv = os.path.join(self.data_dir, "test_leads.csv")
        with open(leads_csv, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["first_name","last_name","title","company","email","score","segment"])
            w.writerow(["Jane","Doe","CEO","Acme","jane@acme.com","85","Hot"])
            w.writerow(["John","Smith","VP","Beta","john@beta.com","72","Hot"])

        add_leads("TestCo", leads_csv)

        campaigns = load_campaigns()
        self.assertEqual(campaigns["TestCo"]["leads_delivered_this_month"], 2)

    def test_duplicate_leads_skipped(self):
        from campaign_manager import init_campaign, add_leads, load_campaigns
        init_campaign("DupTest", "growth")

        leads_csv = os.path.join(self.data_dir, "dup.csv")
        with open(leads_csv, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["first_name","last_name","title","company","email","score","segment"])
            w.writerow(["Jane","Doe","CEO","Acme","jane@acme.com","85","Hot"])

        add_leads("DupTest", leads_csv)
        add_leads("DupTest", leads_csv)

        campaigns = load_campaigns()
        self.assertEqual(campaigns["DupTest"]["leads_delivered_this_month"], 1)

    def test_campaign_persistence(self):
        from campaign_manager import init_campaign, load_campaigns, save_campaigns
        init_campaign("PersistTest", "starter")

        campaigns = load_campaigns()
        campaigns["PersistTest"]["replies_received"] = 5
        campaigns["PersistTest"]["meetings_booked"] = 2
        save_campaigns(campaigns)

        loaded = load_campaigns()
        self.assertEqual(loaded["PersistTest"]["replies_received"], 5)
        self.assertEqual(loaded["PersistTest"]["meetings_booked"], 2)
        self.assertEqual(loaded["PersistTest"]["tier"], "starter")
        self.assertEqual(loaded["PersistTest"]["lead_limit"], 50)


if __name__ == "__main__":
    unittest.main()
