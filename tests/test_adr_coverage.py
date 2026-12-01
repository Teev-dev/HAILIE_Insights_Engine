# SPDX-License-Identifier: MIT
# Copyright (c) 2025-2026 Tom Stephenson (Teev-dev)

"""Every table, view and column in the analytics database is named in an ADR.

A change to the data model needs an Architecture Decision Record in the same
pull request (see CLAUDE.md, "Development Workflow"). This test fails when the
committed database contains a table, view or column that no file in ADRs/
mentions, which is how the provider_metadata table arrived in November 2026
(recorded afterwards in ADR-006).

If this test fails, do not add the name to the grandfathered lists below.
Write or extend an ADR that describes the new table or column.

Stdlib unittest only. Run from the repo root with:

    python -m unittest tests.test_adr_coverage
"""

import glob
import os
import re
import unittest

import duckdb

from config import DB_PATH

ROOT = os.path.join(os.path.dirname(__file__), "..")
ADR_DIR = os.path.join(ROOT, "ADRs")

# Objects and columns that existed before this check was added on
# 1 December 2026 and are not named in any ADR. Closed lists: never add to them.
GRANDFATHERED_OBJECTS = {"v_provider_scores"}
GRANDFATHERED_COLUMNS = {
    "calculated_correlations": {"correlation_with_tp01", "p_value", "sample_size"},
    "calculated_percentiles": {"percentile_rank", "peer_group_size"},
    "provider_dataset_mapping": {"provider_name", "provider_type"},
    "provider_summary": {"provider_name", "TP03", "TP06", "TP07", "TP08", "TP09", "TP10", "TP11"},
    "raw_scores": {"provider_name"},
    "v_provider_scores": {"provider_name", "percentile_rank", "peer_group_size"},
}


def _adr_text():
    paths = sorted(glob.glob(os.path.join(ADR_DIR, "ADR-*.md")))
    texts = []
    for path in paths:
        with open(path, encoding="utf-8") as handle:
            texts.append(handle.read())
    return paths, "\n".join(texts)


def _named(name, text):
    return re.search(r"(?<![A-Za-z0-9_])" + re.escape(name) + r"(?![A-Za-z0-9_])", text) is not None


class AdrCoverageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.adr_paths, cls.adr_text = _adr_text()
        conn = duckdb.connect(DB_PATH, read_only=True)
        try:
            cls.schema = {}
            for (table,) in conn.execute(
                    "SELECT table_name FROM information_schema.tables "
                    "WHERE table_schema = 'main' ORDER BY table_name").fetchall():
                cls.schema[table] = [row[0] for row in conn.execute(
                    "SELECT column_name FROM information_schema.columns "
                    "WHERE table_schema = 'main' AND table_name = ? ORDER BY ordinal_position",
                    [table]).fetchall()]
        finally:
            conn.close()

    def test_database_has_tables(self):
        self.assertIn("raw_scores", self.schema)

    def test_every_table_and_view_is_named_in_an_adr(self):
        missing = [t for t in self.schema
                   if t not in GRANDFATHERED_OBJECTS and not _named(t, self.adr_text)]
        self.assertEqual(missing, [], "Tables or views with no ADR. Write an ADR for: "
                         + ", ".join(missing))

    def test_every_column_is_named_in_an_adr(self):
        missing = [f"{table}.{column}" for table, columns in self.schema.items()
                   for column in columns
                   if column not in GRANDFATHERED_COLUMNS.get(table, set())
                   and not _named(column, self.adr_text)]
        self.assertEqual(missing, [], "Columns with no ADR. Write or extend an ADR for: "
                         + ", ".join(missing))

    def test_grandfathered_lists_only_name_things_that_exist(self):
        # Keeps the lists from hiding anything: an entry must be removed once
        # the object is dropped or documented.
        for name in GRANDFATHERED_OBJECTS:
            self.assertIn(name, self.schema, name)
            self.assertFalse(_named(name, self.adr_text), f"{name} is now documented; remove it")
        for table, columns in GRANDFATHERED_COLUMNS.items():
            for column in columns:
                self.assertIn(column, self.schema.get(table, []), f"{table}.{column}")
                self.assertFalse(_named(column, self.adr_text),
                                 f"{table}.{column} is now documented; remove it")

    def test_adrs_are_numbered_without_gaps_and_carry_a_status(self):
        numbers = []
        for path in self.adr_paths:
            match = re.match(r"ADR-(\d{3})-", os.path.basename(path))
            self.assertIsNotNone(match, path)
            numbers.append(int(match.group(1)))
            with open(path, encoding="utf-8") as handle:
                text = handle.read()
            self.assertRegex(text, r"\*\*Status:\*\*\s*\S", path)
        self.assertEqual(numbers, list(range(1, len(numbers) + 1)))


if __name__ == "__main__":
    unittest.main()
