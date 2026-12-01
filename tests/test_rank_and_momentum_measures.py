# SPDX-License-Identifier: MIT
# Copyright (c) 2025-2026 Tom Stephenson (Teev-dev)

"""Overall satisfaction is left out of the Rank and Momentum averages.

Stdlib unittest only. Run from the repo root with:

    python -m unittest tests.test_rank_and_momentum_measures
"""

import unittest

import pandas as pd

from analytics_refactored import TSMAnalytics
from data_processor_enhanced import EnhancedTSMDataProcessor
from tsm_measures import TP_CODES, applicable_measures, ranking_measures

WEST_KENT = "LH3827"  # current in both LCRA and LCHO
ACIS = "L4229"        # current, LCRA only


class RankingMeasuresTests(unittest.TestCase):
    def test_overall_satisfaction_is_excluded(self):
        for dataset_type in ("LCRA", "LCHO", "COMBINED"):
            self.assertNotIn("TP01", ranking_measures(dataset_type))

    def test_counts_by_dataset(self):
        self.assertEqual(len(ranking_measures("LCRA")), 11)
        self.assertEqual(len(ranking_measures("COMBINED")), 11)
        self.assertEqual(len(ranking_measures("LCHO")), 8)

    def test_lcho_still_has_no_repairs_measures(self):
        self.assertFalse({"TP02", "TP03", "TP04"} & set(ranking_measures("LCHO")))

    def test_other_measure_lists_are_untouched(self):
        self.assertEqual(len(TP_CODES), 12)
        self.assertIn("TP01", applicable_measures("LCRA"))
        self.assertIn("TP01", applicable_measures("LCHO"))


class RankAverageTests(unittest.TestCase):
    def setUp(self):
        self.dp = EnhancedTSMDataProcessor()
        self.analytics = TSMAnalytics(self.dp)

    def tearDown(self):
        self.dp.close()

    def _expected_average(self, provider_code, dataset_type):
        scores = self.dp.get_provider_scores(provider_code, dataset_type=dataset_type)
        scores = scores[scores["tp_measure"] != "TP01"]
        return scores["score"].mean(), len(scores)

    def test_average_is_the_mean_of_the_other_measures(self):
        for dataset_type, possible in (("LCRA", 11), ("LCHO", 8)):
            ranking = self.analytics.calculate_rankings(None, dataset_type=dataset_type)[WEST_KENT]
            expected, count = self._expected_average(WEST_KENT, dataset_type)
            self.assertAlmostEqual(ranking["score"], expected, places=9, msg=dataset_type)
            self.assertEqual(ranking["measures_count"], count, dataset_type)
            self.assertEqual(ranking["measures_possible"], possible, dataset_type)

    def test_no_provider_averages_more_than_the_ranking_measures(self):
        for dataset_type in ("LCRA", "LCHO"):
            rankings = self.analytics.calculate_rankings(None, dataset_type=dataset_type)
            limit = len(ranking_measures(dataset_type))
            self.assertTrue(all(r["measures_count"] <= limit for r in rankings.values()), dataset_type)

    def test_every_scored_provider_is_still_ranked(self):
        for dataset_type in ("LCRA", "LCHO"):
            rankings = self.analytics.calculate_rankings(None, dataset_type=dataset_type)
            scored = self.dp.get_all_providers_with_scores(dataset_type)
            self.assertEqual(len(rankings), scored["provider_code"].nunique(), dataset_type)

    def test_datasets_stay_isolated(self):
        lcra = self.analytics.calculate_rankings(None, dataset_type="LCRA")
        lcho = self.analytics.calculate_rankings(None, dataset_type="LCHO")
        self.assertNotEqual(lcra[WEST_KENT]["total_providers"], lcho[WEST_KENT]["total_providers"])
        self.assertNotIn(ACIS, lcho)


class _OverallOnlyProcessor:
    """One provider with every measure, one with overall satisfaction alone."""

    def get_all_providers_with_scores(self, dataset_type=None, **kwargs):
        full = {"provider_code": "FULL", **{tp: 70.0 for tp in applicable_measures("LCRA")}}
        only = {"provider_code": "ONLY", **{tp: None for tp in applicable_measures("LCRA")}}
        only["TP01"] = 95.0
        return pd.DataFrame([full, only])


class OverallOnlyProviderTests(unittest.TestCase):
    def test_provider_with_only_overall_satisfaction_is_not_ranked(self):
        rankings = TSMAnalytics(_OverallOnlyProcessor()).calculate_rankings(None, dataset_type="LCRA")
        self.assertNotIn("error", rankings)
        self.assertEqual(list(rankings), ["FULL"])
        self.assertEqual(rankings["FULL"]["total_providers"], 1)


class _TwoYearProcessor:
    """Scores for one provider in two years, set per test."""

    def __init__(self, prior, latest):
        self._scores = {2025: prior, 2026: latest}

    def get_provider_scores(self, provider_code, year=None, dataset_type=None):
        scores = self._scores[year]
        return pd.DataFrame({"tp_measure": list(scores), "score": list(scores.values())})


def _momentum(prior, latest, dataset_type="LCRA"):
    return TSMAnalytics(_TwoYearProcessor(prior, latest)).calculate_momentum(
        None, "X", dataset_type=dataset_type)


class MomentumTests(unittest.TestCase):
    def test_headline_is_overall_satisfaction_and_average_is_the_rest(self):
        momentum = _momentum({"TP01": 70.0, "TP02": 60.0, "TP05": 50.0},
                             {"TP01": 67.0, "TP02": 64.0, "TP05": 52.0})
        self.assertEqual(momentum["headline_basis"], "overall_satisfaction")
        self.assertAlmostEqual(momentum["overall_satisfaction_change"], -3.0)
        self.assertAlmostEqual(momentum["headline_change"], -3.0)
        self.assertAlmostEqual(momentum["year_over_year_change"], 3.0)
        self.assertEqual(momentum["total_measures_compared"], 2)
        # Direction follows overall satisfaction even though the rest rose.
        self.assertEqual(momentum["direction"], "down")
        self.assertIn("Lower than last year", momentum["momentum_text"])

    def test_overall_satisfaction_is_not_in_the_highlight_lists(self):
        momentum = _momentum({"TP01": 60.0, "TP02": 60.0, "TP05": 60.0},
                             {"TP01": 70.0, "TP02": 65.0, "TP05": 55.0})
        self.assertEqual([m["code"] for m in momentum["improved_measures"]], ["TP02"])
        self.assertEqual([m["code"] for m in momentum["declined_measures"]], ["TP05"])

    def test_small_change_reads_as_about_the_same(self):
        momentum = _momentum({"TP01": 70.0, "TP02": 60.0}, {"TP01": 70.4, "TP02": 69.0})
        self.assertEqual(momentum["direction"], "stable")
        self.assertEqual(momentum["momentum_text"], "About the same as last year")

    def test_falls_back_to_other_measures_without_overall_satisfaction(self):
        momentum = _momentum({"TP02": 60.0, "TP05": 50.0},
                             {"TP01": 67.0, "TP02": 64.0, "TP05": 52.0})
        self.assertEqual(momentum["headline_basis"], "other_measures")
        self.assertIsNone(momentum["overall_satisfaction_change"])
        self.assertAlmostEqual(momentum["headline_change"], 3.0)
        self.assertEqual(momentum["direction"], "up")

    def test_lcho_average_ignores_repairs_measures(self):
        momentum = _momentum({"TP01": 70.0, "TP02": 10.0, "TP05": 50.0},
                             {"TP01": 70.0, "TP02": 90.0, "TP05": 51.0}, dataset_type="LCHO")
        self.assertEqual(momentum["total_measures_compared"], 1)
        self.assertAlmostEqual(momentum["year_over_year_change"], 1.0)

    def test_real_provider_matches_published_scores(self):
        dp = EnhancedTSMDataProcessor()
        try:
            momentum = TSMAnalytics(dp).calculate_momentum(None, WEST_KENT, dataset_type="LCRA")
            latest = dp.get_provider_scores(WEST_KENT, year=2026, dataset_type="LCRA").set_index("tp_measure")["score"]
            prior = dp.get_provider_scores(WEST_KENT, year=2025, dataset_type="LCRA").set_index("tp_measure")["score"]
        finally:
            dp.close()
        self.assertAlmostEqual(momentum["overall_satisfaction_change"], latest["TP01"] - prior["TP01"], places=9)
        change = (latest - prior).drop("TP01").dropna()
        self.assertAlmostEqual(momentum["year_over_year_change"], change.mean(), places=9)
        self.assertEqual(momentum["total_measures_compared"], len(change))


if __name__ == "__main__":
    unittest.main()
