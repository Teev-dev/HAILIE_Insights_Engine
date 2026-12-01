# SPDX-License-Identifier: MIT
# Copyright (c) 2025-2026 Tom Stephenson (Teev-dev)

"""COMBINED providers are not ranked among themselves.

The COMBINED dataset holds 2 providers a year, below the minimum peer group
of 5. Their rank, percentiles and Priority are shown as indicative positions
against LCRA (and, for rank, LCHO too), without changing any LCRA or LCHO
provider's results.

Stdlib unittest, run against the baked-in analytics database:

    python -m unittest tests.test_combined_indicative
"""

import unittest

from scipy.stats import percentileofscore

from analytics_refactored import TSMAnalytics, is_ranked_dataset
from data_processor_enhanced import EnhancedTSMDataProcessor
from tsm_measures import ranking_measures

COMBINED_CODE = "4743"        # a COMBINED provider in the 2026 data
OTHER_COMBINED_CODE = "4634"  # the other one


class CombinedIndicativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dp = EnhancedTSMDataProcessor()
        cls.analytics = TSMAnalytics(cls.dp)

    @classmethod
    def tearDownClass(cls):
        cls.dp.close()

    def _own_average(self, comparator):
        scores = self.dp.get_provider_scores(COMBINED_CODE, dataset_type="COMBINED")
        own = dict(zip(scores["tp_measure"], scores["score"]))
        values = [own[tp] for tp in ranking_measures(comparator) if tp in own]
        return sum(values) / len(values), len(values)

    def test_only_combined_is_unranked(self):
        self.assertFalse(is_ranked_dataset("COMBINED"))
        self.assertTrue(is_ranked_dataset("LCRA"))
        self.assertTrue(is_ranked_dataset("LCHO"))

    def test_indicative_rank_against_each_comparator(self):
        result = self.analytics.indicative_rankings(COMBINED_CODE, "COMBINED")
        self.assertEqual(set(result), {"LCRA", "LCHO"})
        for comparator in ("LCRA", "LCHO"):
            position = result[comparator]
            others = self.analytics.calculate_rankings(None, dataset_type=comparator)
            own, count = self._own_average(comparator)
            higher = sum(1 for r in others.values() if round(float(r["score"]), 9) > round(own, 9))
            self.assertTrue(position["indicative"])
            self.assertEqual(position["comparator"], comparator)
            self.assertEqual(position["rank"], higher + 1)
            self.assertEqual(position["total_providers"], len(others) + 1)
            self.assertEqual(position["measures_count"], count)
            self.assertAlmostEqual(position["score"], own, places=9)
            self.assertEqual(position["measures_possible"], len(ranking_measures(comparator)))
        self.assertEqual(result["LCHO"]["measures_possible"], 8)
        self.assertEqual(result["LCRA"]["measures_possible"], 11)

    def test_indicative_rank_does_not_change_comparator_rankings(self):
        before = self.analytics.calculate_rankings(None, dataset_type="LCRA")
        self.analytics.indicative_rankings(COMBINED_CODE, "COMBINED")
        after = self.analytics.calculate_rankings(None, dataset_type="LCRA")
        self.assertEqual(before, after)
        self.assertNotIn(COMBINED_CODE, after)

    def test_indicative_rankings_are_empty_for_ranked_datasets(self):
        self.assertEqual(self.analytics.indicative_rankings("L4229", "LCRA"), {})

    def test_percentiles_are_against_lcra_with_the_provider_inserted(self):
        percentiles = self.analytics._peer_percentiles(COMBINED_CODE, "COMBINED")
        own = self.dp.get_provider_scores(COMBINED_CODE, dataset_type="COMBINED")
        own = dict(zip(own["tp_measure"], own["score"]))
        lcra = self.dp.get_peer_group_scores("LCRA")
        for tp in ("TP01", "TP02", "TP12"):
            peers = list(lcra.loc[lcra["tp_measure"] == tp, "score"]) + [own[tp]]
            self.assertAlmostEqual(percentiles[tp], percentileofscore(peers, own[tp]), places=9)
        # Not the old comparison with the one other COMBINED provider.
        self.assertNotIn(percentiles["TP02"], (0.0, 50.0, 100.0))

    def test_priority_uses_lcra_percentiles_and_correlations(self):
        priority = self.analytics.identify_priority(None, COMBINED_CODE, dataset_type="COMBINED")
        self.assertNotIn("error", priority)
        lcra_corr = self.dp.get_dataset_correlations("LCRA")
        lcra_corr = dict(zip(lcra_corr["tp_measure"], lcra_corr["correlation_with_tp01"]))
        for tp, detail in priority["all_priorities"].items():
            self.assertAlmostEqual(detail["correlation"], lcra_corr[tp], places=9)
        self.assertEqual(priority["comparator"], "LCRA")

    def test_detailed_analysis_peer_averages_are_lcra(self):
        detail = self.analytics.get_detailed_performance_analysis(
            None, COMBINED_CODE, dataset_type="COMBINED")
        stats = self.dp.get_measure_statistics("TP02", "LCRA")
        self.assertAlmostEqual(detail["TP02"]["peer_avg"], stats["mean_score"], places=9)

    def test_combined_providers_cannot_be_compared_with_each_other(self):
        comparison = self.analytics.compare_providers([
            {"provider_code": COMBINED_CODE, "provider_name": "A", "dataset_type": "COMBINED"},
            {"provider_code": OTHER_COMBINED_CODE, "provider_name": "B", "dataset_type": "COMBINED"},
        ])
        self.assertEqual(comparison.get("error"), "unranked_dataset")


if __name__ == "__main__":
    unittest.main()
