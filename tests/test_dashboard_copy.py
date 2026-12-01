# SPDX-License-Identifier: MIT
# Copyright (c) 2025-2026 Tom Stephenson (Teev-dev)

"""Unit tests for executive-summary help copy and card markup.

Stdlib unittest only - no pytest dependency. Run from the repo root with:

    python -m unittest tests.test_dashboard_copy

app.py, dashboard.py and styles.py are read as text only.
"""

import os
import unittest

from tooltip_definitions import TooltipDefinitions

ROOT = os.path.join(os.path.dirname(__file__), "..")


def _read(name):
    with open(os.path.join(ROOT, name), encoding="utf-8") as f:
        return f.read()


class DashboardOverviewTests(unittest.TestCase):
    def setUp(self):
        self.text = TooltipDefinitions.get_dashboard_overview()

    def test_points_to_dropdown_under_each_card(self):
        self.assertIn("dropdown underneath each card", self.text)

    def test_no_longer_mentions_help_icons(self):
        self.assertNotIn("help icons", self.text)
        self.assertNotIn("(?)", self.text)
        self.assertNotIn("help icons", _read("dashboard.py"))

    def test_names_all_three_insights(self):
        for name in ("Your Rank", "Your Momentum", "Your Priority"):
            self.assertIn(name, self.text)


class CardMarkupTests(unittest.TestCase):
    def test_feature_card_titles_are_not_headings(self):
        # Streamlit attaches an anchor-link icon to every heading element.
        self.assertNotIn('<h3 class="feature-title">', _read("app.py"))

    def test_cards_have_no_hover_effect(self):
        css = _read("styles.py")
        self.assertNotIn(".metric-card:hover", css)
        self.assertNotIn(".feature-card:hover", css)

    def test_heading_anchor_icons_are_hidden(self):
        css = _read("styles.py")
        rule = css.split('[data-testid="stHeaderActionElements"] {', 1)
        self.assertEqual(len(rule), 2)
        self.assertIn("display: none", rule[1].split("}", 1)[0])


class CausalLanguageTests(unittest.TestCase):
    """The method measures a link between measures, not what causes what."""

    def test_no_impact_wording_in_shipped_copy(self):
        for name in ("app.py", "dashboard.py", "tooltip_definitions.py"):
            self.assertNotIn("impact", _read(name).lower(), name)

    def test_significance_note_denies_cause(self):
        note = TooltipDefinitions.get_significance_note()
        self.assertIn("does not mean one measure causes the other", note)
        self.assertIn("get_significance_note()", _read("dashboard.py"))

    def test_priority_card_says_what_to_do_next(self):
        text = TooltipDefinitions.get_priority_explanation()
        self.assertIn("What to do next", text)
        self.assertIn("trust your evidence", text)
        self.assertIn("get_priority_explanation()", _read("dashboard.py"))


class FairReadingNotesTests(unittest.TestCase):
    def setUp(self):
        self.text = TooltipDefinitions.get_fair_reading_notes()

    def test_covers_the_reviewers_points(self):
        for phrase in ("collection method", "margin of error", "starting point",
                       "A link is not a cause", "does not adjust"):
            self.assertIn(phrase, self.text)

    def test_shown_in_single_and_comparison_views(self):
        self.assertEqual(_read("dashboard.py").count("get_fair_reading_notes()"), 2)

    def test_peer_group_help_names_what_filters_do_not_cover(self):
        self.assertIn("Size and region are the only filters at present",
                      TooltipDefinitions.get_peer_group_help())


class UsePolicyTests(unittest.TestCase):
    def test_policy_page_has_responsible_use_section(self):
        page = _read(os.path.join("pages", "privacy_policy.py"))
        self.assertIn("Using these insights responsibly", page)
        self.assertLess(page.index("Using these insights responsibly"),
                        page.index("Data Insights Disclaimer"))

    def test_page_is_named_privacy_and_use_policy_everywhere(self):
        for name in ("app.py", os.path.join("pages", "privacy_policy.py"),
                     os.path.join(".streamlit", "pages.toml")):
            self.assertIn("Privacy and Use Policy", _read(name), name)


if __name__ == "__main__":
    unittest.main()
