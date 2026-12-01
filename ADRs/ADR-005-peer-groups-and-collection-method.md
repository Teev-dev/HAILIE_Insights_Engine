# Architecture Decision Record: Peer Groups, Provider Metadata and Survey Collection Method

**ADR Number:** 005
**Date:** December 2026 (Part A is retrospective; that change was merged on 25 November 2026)
**Status:** Part A implemented (25 November 2026, recorded retrospectively; minimum group size changed from 10 to 5 on 1 December 2026). Part B accepted (1 December 2026), not yet implemented.
**Authors:** TS

## Title
Store the Regulator's landlord categories in a `provider_metadata` table, use them to narrow the peer group, and add survey collection method to that table as a badge and a filter

## Scope of this record

This record covers two linked decisions:

- **Part A** (implemented): the `provider_metadata` table and peer group filtering by size and region, merged in commit `213bb47` (25 November 2026) and shipped in PR #56 without an ADR. Part A documents the decision as built. Where the reasoning comes from comments in the code and not from a recorded discussion, it says so.
- **Part B** (accepted, not built): survey collection method, ingested into the same table and used as a badge and a third filter. Part B builds directly on Part A.

They are one record because Part B adds columns to the table Part A introduces and reuses its filter path.

## Context

### Before November 2026

Until November 2026 every landlord was compared with every other landlord in its dataset (LCRA or LCHO). Landlords of very different size and location were ranked together, which users and reviewers said was not a fair benchmark.

The Regulator of Social Housing publishes categories for each landlord on the leading columns of every Perception sheet in the TSM workbook: landlord type, group size band and predominant region. The ETL read only the landlord code, name and measure scores and discarded these.

### The December 2026 review

The Regulator of Social Housing and HQN reviewed the tool and said that survey collection method changes scores and that the tool neither shows it nor accounts for it. The Regulator's [2025/26 headline report](https://www.gov.uk/government/statistics/tenant-satisfaction-measures-202526/tenant-satisfaction-measures-202526-headline-report) reports average overall satisfaction of 84.5% for postal surveys, 79.8% face to face, 71.2% telephone and 62.5% internet, and describes the method used as "fundamental context to assessing each landlord's satisfaction scores". It also says it is reasonable to compare landlords that used a similar mix of methods.

What the published data holds (checked against the 2024, 2025 and 2026 workbooks):

- "Predominant collection method" is published for every LCRA and LCHO landlord in all three years, with no blanks. The Regulator defines it as the method with more than half of responses, otherwise "No predominant method of collection". Recomputing it from the per-method response counts reproduces the published label for every landlord.
- The ETL discards it today. The column's position changes between years, and 2024 spells one value "FacetoFace".
- "Estimated margin of error achieved %" is published alongside it (2026 LCRA median 2.95, range 0.36 to 6.82).
- Of the 55 landlords in both datasets in 2026, 9 have a different predominant method in each.

2026 group sizes against the 5-landlord minimum (Part A, decision 6):

| Method | LCRA (349) | LCHO (60) |
|---|---|---|
| Telephone | 252 | 48 |
| Internet | 39 | 9 |
| Postal | 26 | 1 |
| No predominant method | 16 | 0 |
| Face to face | 14 | 2 |
| SMS | 2 | 0 |

At the minimum of 5, every method group is usable except LCRA SMS (2) and LCHO face to face (2) and postal (1). LCHO internet (9) is usable at 5 and was not at the previous minimum of 10. Combined with size or region, most cells outside telephone remain small. At the previous minimum of 10, 8 of 18 method-by-size cells and 11 of 60 method-by-region cells reached 10 for LCRA, and 2 and 1 for LCHO; these have not been recounted at 5.

## Decision(s)

### Part A: provider metadata and peer group filtering (implemented)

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

6. **Minimum group of 5 landlords** (`MIN_PEER_GROUP_SIZE`), counting the selected landlord, for every filter and every dataset. A smaller group falls back to the whole dataset and the dashboard says so. **5 is a floor and must not be lowered**, for statistical reliability: below 5, one landlord's result moves every percentile and quartile too far for the comparison to be dependable. A narrowed peer group of fewer than 5 landlords is never used.

   *Known exception, not yet resolved.* The COMBINED dataset has only 2 providers in each year (2024 to 2026). With no filter, they are ranked against each other, which is a comparison below the floor. This predates the decision and is an open question below.

   *History.* The minimum shipped as 10 in commit `213bb47` (25 November 2026), written in an AI-assisted session. No document, ADR, test rationale or Regulator publication gave a basis for 10. On 1 December 2026 the owner set it to 5, so that more narrowed groups can be used, particularly for LCHO, where 10 ruled out almost every filter.

   *Expected limitation.* In a group of 5 to 9 landlords, one landlord's result moves every position noticeably: in a group of 5 each place is worth 20 percentile points. This is accepted as an expected limitation of comparing within small groups, not treated as an error. It is stated to users in three places: the banner shown whenever a narrowed peer group is in use, the "How peer groups work" help, and the "Limits you should know about" section of the use policy.

   Effect in the 2026 data (groups usable at 10, then at 5): LCRA size 3 and 3, region 10 and 10, size by region 17 and 20 of 27; LCHO size 2 and 3, region 1 and 4 of 10, size by region 0 and 5 of 17.

7. **Correlations stay dataset-wide.** The link between each measure and overall satisfaction is not recalculated for a filtered group, because a small group is not enough to measure it reliably. The dashboard says so.

8. **Multi-provider comparison** of two or three landlords from the same dataset, all ranked within the same peer group.

9. **`landlord_type` is stored but is not a filter.** It is returned by `get_provider_metadata()` and not used to narrow the peer group.

### Part B: survey collection method (accepted 1 December 2026, not yet implemented)

10. **Ingest the Regulator's published label** into `provider_metadata` as a new column, `collection_method`, in `extract_provider_metadata()`. Find the column by its header text, not its position. Normalise "FacetoFace" to "Face to face". Ingest the achieved margin of error in the same pass as a second new column, `margin_of_error`.
11. **Show a collection method badge** for each landlord wherever its results are shown: beside the landlord name in the single-provider view and on each card in the comparison view. Small colour-coded text label, one tint per method, with the text carrying the meaning. Display only.
12. **Add collection method as a third peer group filter**, alongside size and region, through the existing `_peer_group_clause()` and `resolve_peer_group()` path (decisions 4 and 5). Rank, percentiles and Priority are then worked out within the chosen group, exactly as they are for size and region.
13. **Keep the existing small-group rule** (decision 6). A group under 5 falls back to all landlords in the dataset, with the existing notice.
14. **Do not adjust scores.** The filter changes who a landlord is compared with. Published scores are shown as they are.

Part B is delivered as two PRs: the badge first, the filter second.

## Consequences

**Positive**

- Landlords can be benchmarked against others of similar size, region and (with Part B) collection method using the Regulator's own classification.
- Unfiltered results are unchanged: with no filter the queries are identical to what they were before Part A.
- Part B answers the reviewers' first point with the Regulator's own classification, and needs no new ranking logic: the filter reuses the tested size and region path.
- The badge puts the context in front of the reader even when no filter is applied.

**Negative and limits**

- **Small groups.** In the 2026 LCRA data the size bands hold 208, 121 and 19 landlords and the regions between 16 and 50. Seven of 27 LCRA size-by-region groups are still under 5 and fall back. LCHO has 60 landlords in total: 6 of 10 LCHO regions are under 5. Groups of 5 to 9 are used, with the limitation in decision 6.
- **Collection method groups for LCHO**: only telephone (48) and internet (9) reach 5 landlords. Face to face and postal fall back. SMS (LCRA) always falls back, and stacked filters often fall back unless the method is telephone.
- **Missing categories.** A few landlords have no size band or region in the published data (2026: 1 LCRA landlord without a size band, 2 without a region; 1 and 2 for LCHO). They cannot be selected by that filter but stay in the unfiltered group.
- **"Predominant" hides mixed-mode surveying.** 229 of 349 LCRA landlords used more than one method, and 106 have no method at 75% or more of responses.
- **Method is tied up with other differences.** Internet and postal landlords mostly ran a census (31 of 39 and 21 of 26) while telephone landlords mostly sampled (234 of 252). Postal is mostly local authorities (19 of 26). A method group is not a like-for-like group.
- **Two code paths for percentiles**: pre-calculated when unfiltered, computed at query time when filtered.
- **Correlations** behind Priority stay calculated across the whole dataset.
- **The database file must be rebuilt** (`--metadata-only`) **and recommitted** whenever the metadata changes, and `validate_etl.py` checks it. Part B needs this.
- The filters group landlords. They do not adjust scores for size, region, collection method, stock type or tenant demographics.

## Alternatives considered

Part A alternatives were not recorded at the time. Reconstructed from the code:

- **Deriving size bands from tenant population counts** in the workbook was not done; the Regulator's published bands are used as they are.
- **Recalculating correlations per group** was rejected for the reason in decision 7.

Part B:

- **Derive our own grouping from response counts** (for example 75% or more by one method). Fewer mixed landlords in each group, but groups shrink below the minimum size for most methods, and the label would no longer be the Regulator's.
- **Badge only, no filter.** Lowest risk. Kept as step one.
- **Adjust scores for method.** Not proposed. It needs a model the Regulator has not published and would be contestable.

## Open questions

- **COMBINED providers.** The COMBINED dataset has 2 providers per year, so its unfiltered peer group is below the floor in decision 6. How the tool should show their rank and percentiles is not decided.
- Whether `landlord_type` should become a filter. The December 2026 review raised landlord type and supported housing as partial answers to "degree of difficulty".
- That the Part A reasoning quoted from code comments reflects the decision made at the time.
- Should the UI state that LCHO has only one usable collection method group, or hide that filter for LCHO?
- Should the margin of error be shown next to scores in a later step?
- Wording for the "No predominant method" badge.
- When Part B ships, the peer group help sentence "Size and region are the only filters at present" (added in #57) must change.

## References

- Commit `213bb47`, PR #56 (Part A)
- Issue #59 (Part B draft and data findings)
- `build_analytics_db_v2.py` (`extract_provider_metadata`, `run_metadata_only`)
- `data_processor_enhanced.py` (`_peer_group_clause`, `get_provider_metadata`, `get_peer_filter_options`, `get_peer_group_scores`)
- `analytics_refactored.py` (`MIN_PEER_GROUP_SIZE`, `resolve_peer_group`, `_peer_percentiles`, `compare_providers`)
- `tests/test_peer_groups.py`, `tests/test_provider_comparison.py`
- ADR-002 (LCRA and LCHO isolation)
- Regulator of Social Housing, Tenant Satisfaction Measures 2025/26: Headline Report
