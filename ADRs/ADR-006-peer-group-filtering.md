# Architecture Decision Record: Peer Group Filtering and Provider Metadata

**ADR Number:** 006
**Date:** December 2026 (retrospective; the change was merged on 25 November 2026)
**Status:** Implemented
**Authors:** TS

## Title
Store the Regulator's landlord categories in a `provider_metadata` table and use them to narrow the peer group

## Why this record is retrospective

Peer group filtering by size and region, and the multi-provider comparison view, were merged in commit `213bb47` (25 November 2026) and shipped in PR #56. The change added a new database table and a new stage to the ETL pipeline without an ADR. This record documents the decision as built. It is numbered after ADR-005 because it was written later, although ADR-005 builds on the table described here.

Where the reasoning below comes from comments in the code and not from a recorded discussion, it says so. The points under "To confirm" need the owner's confirmation.

## Context

Until November 2026 every landlord was compared with every other landlord in its dataset (LCRA or LCHO). Landlords of very different size and location were ranked together, which users and reviewers said was not a fair benchmark.

The Regulator of Social Housing publishes three categories for each landlord on the leading columns of every Perception sheet in the TSM workbook: landlord type, group size band and predominant region. The ETL read only the landlord code, name and measure scores and discarded these.

## Decision(s)

1. **New table `provider_metadata`**, one row per landlord per dataset per year:

   | Column | Content |
   |---|---|
   | `provider_code` | Regulator's landlord code |
   | `dataset_type` | LCRA, LCHO or COMBINED |
   | `year` | Year of the TSM release |
   | `landlord_type` | Regulator's category: LA, PRP or LARP |
   | `size_band` | Regulator's group size band: `<5,000`, `5,000-40,000`, `>40,000` |
   | `region` | Regulator's predominant region, or `Mixed` |

   The key is `(provider_code, dataset_type, year)`, because a landlord can report in both datasets under one code.

2. **The categories are the Regulator's own and are never derived or re-banded.** `extract_provider_metadata()` in `build_analytics_db_v2.py` finds the header row by its labels and asserts the expected column headings, so a column shift in a future release fails the ETL instead of loading the wrong column. Placeholder values (`Not applicable`, `[X]`, `Merged during year`, blank) are stored as NULL. The 2024 spelling `>40000` is normalised to `>40,000`.

3. **`--metadata-only` ETL mode** refreshes this table without recalculating scores or percentiles.

4. **Size band and region are offered as peer group filters.** `_peer_group_clause()` in `data_processor_enhanced.py` narrows queries to landlords matching the filter within the same `dataset_type` and `year`, and always keeps the selected landlord in the group. LCRA and LCHO are never mixed.

5. **Rank, percentiles and Priority are recalculated within the chosen group.** Per-measure percentiles for a filtered group are computed at query time (`_peer_percentiles()`); the pre-calculated `calculated_percentiles` table is still used when no filter is applied.

6. **Minimum group of 10 landlords** (`MIN_PEER_GROUP_SIZE`), counting the selected landlord. A smaller group falls back to the whole dataset and the dashboard says so. The code comment gives the reason for having a minimum: below it, percentiles and quartiles move too far on a single landlord's result to support board reporting. **The value 10 itself has no recorded source.** It first appears in commit `213bb47`, written in an AI-assisted session, and no document, ADR, test rationale or Regulator publication in this repository gives a basis for 10 over any other number. Treat it as a judgement made during implementation until it is confirmed or replaced.

7. **Correlations stay dataset-wide.** The link between each measure and overall satisfaction is not recalculated for a filtered group, because a small group is not enough to measure it reliably. The dashboard says so.

8. **Multi-provider comparison** of two or three landlords from the same dataset, all ranked within the same peer group.

9. **`landlord_type` is stored but is not a filter.** It is returned by `get_provider_metadata()` and not used to narrow the peer group.

## Consequences

**Positive**

- Landlords can be benchmarked against others of similar size or region using the Regulator's own classification.
- The table is the natural home for further published categories (see ADR-005, collection method).
- Unfiltered results are unchanged: with no filter the queries are identical to what they were before.

**Negative and limits**

- **Small groups.** In the 2026 LCRA data the size bands hold 208, 121 and 19 landlords and the regions between 16 and 50. Combining size and region often falls below 10 and falls back. LCHO has 60 landlords in total, so most LCHO filters fall back.
- **Missing categories.** A few landlords have no size band or region in the published data (2026: 1 LCRA landlord without a size band, 2 without a region; 1 and 2 for LCHO). They cannot be selected by that filter but stay in the unfiltered group.
- **Two code paths for percentiles**: pre-calculated when unfiltered, computed at query time when filtered.
- **The database file must be rebuilt and recommitted** whenever the metadata changes, and `validate_etl.py` checks it.
- The filters group landlords. They do not adjust scores for size, region, collection method, stock type or tenant demographics.

## Alternatives considered

Not recorded at the time. Reconstructed from the code:

- **Deriving size bands from tenant population counts** in the workbook was not done; the Regulator's published bands are used as they are.
- **Recalculating correlations per group** was rejected for the reason in decision 7.

## To confirm

- **The minimum group size.** Whether 10 is the right number, on what basis, and whether it should be the same for LCHO, where it rules out most filters.
- Whether `landlord_type` should become a filter. RSH and HQN's review in December 2026 raised landlord type and supported housing as partial answers to "degree of difficulty".
- That the reasoning quoted from code comments reflects the decision made at the time.

## References

- Commit `213bb47`, PR #56
- `build_analytics_db_v2.py` (`extract_provider_metadata`, `run_metadata_only`)
- `data_processor_enhanced.py` (`_peer_group_clause`, `get_provider_metadata`, `get_peer_filter_options`, `get_peer_group_scores`)
- `analytics_refactored.py` (`MIN_PEER_GROUP_SIZE`, `resolve_peer_group`, `_peer_percentiles`, `compare_providers`)
- `tests/test_peer_groups.py`, `tests/test_provider_comparison.py`
- ADR-002 (LCRA and LCHO isolation), ADR-005 (collection method)
