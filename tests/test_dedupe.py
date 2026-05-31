"""Tests for the deduplication utility."""

import os
import sys
import csv
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "scripts"))


class TestDedupe(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()

    def _write_csv(self, filename, rows):
        path = os.path.join(self.temp_dir, filename)
        with open(path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["first_name","last_name","email","linkedin_url","company"])
            w.writeheader()
            w.writerows(rows)
        return path

    def test_dedupe_by_email(self):
        rows = [
            {"first_name":"Jane","last_name":"Doe","email":"jane@acme.com","linkedin_url":"","company":"Acme"},
            {"first_name":"Jane","last_name":"Doe","email":"jane@acme.com","linkedin_url":"","company":"Acme"},
        ]
        path = self._write_csv("test.csv", rows)
        from dedupe_leads import find_duplicates, load_csvs
        loaded = load_csvs([path])
        unique, dups = find_duplicates(loaded)
        self.assertEqual(len(unique), 1)
        self.assertEqual(len(dups), 1)

    def test_dedupe_by_linkedin(self):
        rows = [
            {"first_name":"John","last_name":"Smith","email":"john@beta.com","linkedin_url":"https://linkedin.com/in/johnsmith","company":"Beta"},
            {"first_name":"John","last_name":"Smith","email":"john.other@beta.com","linkedin_url":"https://linkedin.com/in/johnsmith","company":"Beta"},
        ]
        path = self._write_csv("test2.csv", rows)
        from dedupe_leads import find_duplicates, load_csvs
        loaded = load_csvs([path])
        unique, dups = find_duplicates(loaded)
        self.assertEqual(len(unique), 1)

    def test_unique_emails_preserved(self):
        rows = [
            {"first_name":"A","last_name":"1","email":"a@a.com","linkedin_url":"","company":"A"},
            {"first_name":"B","last_name":"2","email":"b@b.com","linkedin_url":"","company":"B"},
            {"first_name":"C","last_name":"3","email":"c@c.com","linkedin_url":"","company":"C"},
        ]
        path = self._write_csv("test3.csv", rows)
        from dedupe_leads import find_duplicates, load_csvs
        loaded = load_csvs([path])
        unique, dups = find_duplicates(loaded)
        self.assertEqual(len(unique), 3)
        self.assertEqual(len(dups), 0)


if __name__ == "__main__":
    unittest.main()
