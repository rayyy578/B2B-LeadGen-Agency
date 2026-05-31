"""Tests for the lead scoring engine."""

import os
import sys
import csv
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "scripts"))


class TestScoring(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.input_file = os.path.join(self.temp_dir, "test_input.csv")
        self.output_file = os.path.join(self.temp_dir, "test_output.csv")

    def _write_input(self, rows):
        with open(self.input_file, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["first_name","last_name","title","company","email","linkedin_url","industry","location","company_size","phone"])
            w.writeheader()
            w.writerows(rows)

    def _read_output(self):
        with open(self.output_file, "r") as f:
            return list(csv.DictReader(f))

    def test_ceo_scores_high(self):
        self._write_input([{
            "first_name": "Jane", "last_name": "Doe",
            "title": "CEO", "company": "Acme",
            "email": "jane@acme.com", "linkedin_url": "",
            "industry": "software", "location": "United States",
            "company_size": "51-200", "phone": "+1234567890",
        }])
        from score_leads import score_prospect
        with open(self.input_file, "r") as f:
            row = list(csv.DictReader(f))[0]
        result = score_prospect(row)
        self.assertGreaterEqual(result["score"], 70)
        self.assertEqual(result["segment"], "Hot")
        self.assertIn("decision_maker", result["signals"])

    def test_unknown_title_scores_lower(self):
        self._write_input([{
            "first_name": "Bob", "last_name": "Smith",
            "title": "Intern", "company": "SmallCo",
            "email": "bob@smallco.com", "linkedin_url": "",
            "industry": "retail", "location": "Unknown",
            "company_size": "1-10", "phone": "",
        }])
        from score_leads import score_prospect
        with open(self.input_file, "r") as f:
            row = list(csv.DictReader(f))[0]
        result = score_prospect(row)
        self.assertLess(result["score"], 40)
        self.assertEqual(result["segment"], "Cold")

    def test_no_email_reduces_score(self):
        self._write_input([{
            "first_name": "Alice", "last_name": "Jones",
            "title": "CEO", "company": "TechCo",
            "email": "", "linkedin_url": "",
            "industry": "software", "location": "United States",
            "company_size": "51-200", "phone": "",
        }])
        from score_leads import score_prospect
        with open(self.input_file, "r") as f:
            row = list(csv.DictReader(f))[0]
        result = score_prospect(row)
        self.assertLess(result["score"], 70)
        self.assertNotIn("has_email", result["signals"])

    def test_full_score_distribution(self):
        rows = [
            {"first_name":"A","last_name":"1","title":"CEO","company":"Acme","email":"a@acme.com","linkedin_url":"","industry":"software","location":"United States","company_size":"51-200","phone":"+1"},
            {"first_name":"B","last_name":"2","title":"Manager","company":"Beta","email":"b@beta.com","linkedin_url":"","industry":"retail","location":"Canada","company_size":"201-500","phone":""},
            {"first_name":"C","last_name":"3","title":"Intern","company":"Gamma","email":"","linkedin_url":"","industry":"hospitality","location":"Unknown","company_size":"1-10","phone":""},
        ]
        self._write_input(rows)
        from score_leads import score_prospect
        results = []
        with open(self.input_file, "r") as f:
            for row in csv.DictReader(f):
                results.append(score_prospect(row))
        segments = [r["segment"] for r in results]
        self.assertEqual(segments, ["Hot", "Warm", "Cold"])
        scores = [r["score"] for r in results]
        self.assertGreater(scores[0], scores[1])
        self.assertGreater(scores[1], scores[2])


if __name__ == "__main__":
    unittest.main()
