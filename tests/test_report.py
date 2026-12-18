"""The lineage page tells the truth about the contract and the reports."""
import unittest

from pipeline.contract import load
from pipeline.models import MODELS
from report import lineage, page

CONTRACT = load()


class Lineage(unittest.TestCase):
    def setUp(self):
        self.rows = {n: (p, r, u) for n, p, r, u in lineage(CONTRACT, MODELS)}

    def test_every_field_is_listed(self):
        self.assertEqual(set(self.rows), set(CONTRACT["fields"]))

    def test_a_dropped_field_feeds_no_report(self):
        self.assertEqual(self.rows["fan_name"], (True, "drop", []))

    def test_the_hashed_email_feeds_both_reports(self):
        self.assertEqual(self.rows["fan_email"][2], ["daily_active_fans", "signup_conversion"])

    def test_page_counts_the_personal_fields(self):
        self.assertIn("3 of them are personal", page(lineage(CONTRACT, MODELS), CONTRACT))


if __name__ == "__main__":
    unittest.main()
