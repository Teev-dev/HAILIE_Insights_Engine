# Architecture Decision Record: Survey Collection Method in Peer Comparison

**ADR Number:** 005
**Date:** December 2026
**Status:** Accepted (1 December 2026). Not yet implemented.
**Authors:** TS

## Title
Ingest the Regulator's predominant collection method, show it for every landlord, and offer it as a peer group filter

## Context

The Regulator of Social Housing and HQN reviewed the tool and said that survey collection method changes scores and that the tool neither shows it nor accounts for it. The Regulator's [2025/26 headline report](https://www.gov.uk/government/statistics/tenant-satisfaction-measures-202526/tenant-satisfaction-measures-202526-headline-report) reports average overall satisfaction of 84.5% for postal surveys, 79.8% face to face, 71.2% telephone and 62.5% internet, and describes the method used as "fundamental context to assessing each landlord's satisfaction scores". It also says it is reasonable to compare landlords that used a similar mix of methods.

What the published data holds (checked against the 2024, 2025 and 2026 workbooks):

- "Predominant collection method" is published for every LCRA and LCHO landlord in all three years, with no blanks. The Regulator defines it as the method with more than half of responses, otherwise "No predominant method of collection". Recomputing it from the per-method response counts reproduces the published label for every landlord.
- The ETL discards it today. The column's position changes between years, and 2024 spells one value "FacetoFace".
- "Estimated margin of error achieved %" is published alongside it (2026 LCRA median 2.95, range 0.36 to 6.82).
- Of the 55 landlords in both datasets in 2026, 9 have a different predominant method in each.

2026 group sizes against the existing 10-landlord minimum:

| Method | LCRA (349) | LCHO (60) |
|---|---|---|
| Telephone | 252 | 48 |
| Internet | 39 | 9 |
| Postal | 26 | 1 |
| No predominant method | 16 | 0 |
| Face to face | 14 | 2 |
| SMS | 2 | 0 |

Combined with size or region, almost only telephone groups reach 10: 8 of 18 method-by-size cells and 11 of 60 method-by-region cells for LCRA; 2 and 1 for LCHO.

## Decision(s)

1. **Ingest the Regulator's published label** into `provider_metadata` (see ADR-006) as a new column, `collection_method`, keyed by `(provider_code, dataset_type, year)`, in `extract_provider_metadata()`. Find the column by its header text, not its position. Normalise "FacetoFace" to "Face to face". Ingest the achieved margin of error in the same pass as a second new column, `margin_of_error`.
2. **Show a collection method badge** for each landlord wherever its results are shown: beside the landlord name in the single-provider view and on each card in the comparison view. Small colour-coded text label, one tint per method, with the text carrying the meaning. Display only.
3. **Add collection method as a third peer group filter**, alongside size and region, through the existing `_peer_group_clause()` and `resolve_peer_group()` path. Rank, percentiles and Priority are then worked out within the chosen group, exactly as they are for size and region today.
4. **Keep the existing small-group rule.** A group under 10 falls back to all landlords in the dataset, with the existing notice.
5. **Do not adjust scores.** The filter changes who a landlord is compared with. Published scores are shown as they are.

Delivered as two PRs: the badge first, the filter second.

## Consequences

**Positive**

- Answers the reviewers' first point with the Regulator's own classification.
- No new ranking logic: the filter reuses the tested size and region path.
- The badge puts the context in front of the reader even when no filter is applied.

**Negative and limits**

- **LCHO**: only telephone reaches 10 landlords. Every other LCHO selection falls back to all landlords. Internet has 9.
- **SMS** (LCRA) always falls back.
- **Stacked filters** mostly fall back unless the method is telephone.
- **"Predominant" hides mixed-mode surveying.** 229 of 349 LCRA landlords used more than one method, and 106 have no method at 75% or more of responses.
- **Method is tied up with other differences.** Internet and postal landlords mostly ran a census (31 of 39 and 21 of 26) while telephone landlords mostly sampled (234 of 252). Postal is mostly local authorities (19 of 26). A method group is not a like-for-like group.
- **Correlations** behind Priority stay calculated across the whole dataset, as now.
- The database file must be rebuilt (`--metadata-only`) and recommitted, and `validate_etl.py` extended.

## Alternatives considered

- **Derive our own grouping from response counts** (for example 75% or more by one method). Fewer mixed landlords in each group, but groups shrink below 10 for everything except telephone, and the label would no longer be the Regulator's.
- **Badge only, no filter.** Lowest risk. Kept as step one.
- **Adjust scores for method.** Not proposed. It needs a model the Regulator has not published and would be contestable.

## Open questions

- Should the UI state that LCHO has only one usable method group, or hide the filter for LCHO?
- Should the margin of error be shown next to scores in a later step?
- Wording for the "No predominant method" badge.
- When this ships, the peer group help sentence "Size and region are the only filters at present" (added in #57) must change.

## References

- Issue #59 (draft and data findings)
- ADR-006 (peer group filtering and `provider_metadata`)
- Regulator of Social Housing, Tenant Satisfaction Measures 2025/26: Headline Report
