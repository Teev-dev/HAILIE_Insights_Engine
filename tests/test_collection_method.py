# SPDX-License-Identifier: MIT
# Copyright (c) 2025-2026 Tom Stephenson (Teev-dev)

"""Survey collection method: ingested into provider_metadata and shown as a
badge beside each landlord (ADR-005, Part B, decisions 10 and 11).

Stdlib unittest, run against the baked-in analytics database:

    python -m unittest tests.test_collection_method
"""

import unittest
from collections import Counter

import duckdb

from analytics_refactored import TSMAnalytics
from build_analytics_db_v2 import normalise_collection_method
from config import DB_PATH
from dashboard import ExecutiveDashboard
from data_processor_enhanced import EnhancedTSMDataProcessor
from tooltip_definitions import TooltipDefinitions
from tsm_measures import COLLECTION_METHODS

LCRA_CODE = "L4229"


class NormaliseTests(unittest.TestCase):
    def test_spellings_are_normalised(self):
        self.assertEqual(normalise_collection_method("FacetoFace"), "Face to face")
        self.assertEqual(normalise_collection_method("Face to Face"), "Face to face")
        self.assertEqual(normalise_collection_method(" Telephone "), "Telephone")
        self.assertEqual(normalise_collection_method("No predominant method"), "No predominant method")

    def test_unknown_value_fails_loudly(self):
        with self.assertRaises(ValueError):
            normalise_collection_method("Carrier pigeon")

    def test_every_canonical_method_normalises_to_itself(self):
        for method in COLLECTION_METHODS:
            self.assertEqual(normalise_collection_method(method), method)


class DatabaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.con = duckdb.connect(DB_PATH, read_only=True)

    @classmethod
    def tearDownClass(cls):
        cls.con.close()

    def test_every_row_has_a_known_method_and_a_margin_of_error(self):
        rows = self.con.execute(
            "SELECT collection_method, margin_of_error FROM provider_metadata").fetchall()
        self.assertGreater(len(rows), 0)
        for method, moe in rows:
            self.assertIn(method, COLLECTION_METHODS)
            self.assertIsNotNone(moe)
            self.assertTrue(0 < moe < 20, moe)

    def test_every_year_is_loaded(self):
        years = {y for (y,) in self.con.execute(
            "SELECT DISTINCT year FROM provider_metadata WHERE collection_method IS NOT NULL").fetchall()}
        self.assertTrue({2024, 2025, 2026} <= years)

    def test_2026_group_sizes_match_the_published_data(self):
        def counts(dataset_type):
            return Counter(m for (m,) in self.con.execute(
                "SELECT collection_method FROM provider_metadata WHERE year = 2026 AND dataset_type = ?",
                [dataset_type]).fetchall())
        self.assertEqual(counts("LCRA"), Counter({
            "Telephone": 252, "Internet": 39, "Postal": 26, "No predominant method": 16,
            "Face to face": 14, "SMS": 2}))
        self.assertEqual(counts("LCHO"), Counter({
            "Telephone": 48, "Internet": 9, "Face to face": 2, "Postal": 1}))

    def test_2024_face_to_face_spelling_is_normalised(self):
        values = {m for (m,) in self.con.execute(
            "SELECT DISTINCT collection_method FROM provider_metadata").fetchall()}
        self.assertNotIn("FacetoFace", values)
        self.assertNotIn("Face to Face", values)
        self.assertIn("Other", values)  # 2024 only


class AppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dp = EnhancedTSMDataProcessor()

    @classmethod
    def tearDownClass(cls):
        cls.dp.close()

    def test_provider_metadata_includes_method(self):
        meta = self.dp.get_provider_metadata(LCRA_CODE, "LCRA")
        self.assertIn(meta["collection_method"], COLLECTION_METHODS)
        self.assertIsInstance(meta["margin_of_error"], float)

    def test_every_label_is_the_regulators_own_term(self):
        labels = TooltipDefinitions.COLLECTION_METHOD_LABELS
        self.assertEqual(set(labels), set(COLLECTION_METHODS))
        for method, label in labels.items():
            self.assertEqual(label, method)

    def test_badge_shows_the_plain_label(self):
        badge = ExecutiveDashboard.collection_method_badge("Face to face")
        self.assertIn(">Face to face</span>", badge)
        self.assertIn("method-badge", badge)
        self.assertEqual(ExecutiveDashboard.collection_method_badge(None), "")

    def test_no_predominant_method_keeps_the_regulators_wording(self):
        badge = ExecutiveDashboard.collection_method_badge("No predominant method")
        self.assertIn(">No predominant method</span>", badge)

    def test_badge_escapes_unexpected_values(self):
        badge = ExecutiveDashboard.collection_method_badge("<script>x</script>")
        self.assertNotIn("<script>", badge)
        self.assertIn("&lt;script&gt;", badge)

    def test_comparison_includes_each_providers_method(self):
        analytics = TSMAnalytics(self.dp)
        comparison = analytics.compare_providers([
            {"provider_code": LCRA_CODE, "provider_name": "A", "dataset_type": "LCRA"},
            {"provider_code": "L4240", "provider_name": "B", "dataset_type": "LCRA"},
        ])
        self.assertNotIn("error", comparison)
        for provider in comparison["providers"]:
            self.assertIn(provider["collection_method"], COLLECTION_METHODS)


if __name__ == "__main__":
    unittest.main()
