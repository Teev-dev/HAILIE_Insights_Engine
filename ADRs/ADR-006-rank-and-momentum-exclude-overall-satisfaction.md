# Architecture Decision Record: Overall Satisfaction Left Out of the Rank and Momentum Averages

**ADR Number:** 006
**Date:** December 2026 (retrospective; the change was merged on 1 December 2026)
**Status:** Proposed (retrospective record of a change already merged in PR #60; awaiting owner acceptance)
**Authors:** TS

## Title
Rank is the plain average of the individual satisfaction measures without overall satisfaction (TP01), and Momentum headlines the change in overall satisfaction on its own

## Why this record is retrospective

The change was reviewed and merged in PR #58 on 1 December 2026. #58 was stacked on #57 and its commits never reached `main`; PR #60 carried them across unchanged. Under the rule added to `CLAUDE.md` alongside this record, a change to how Rank or Momentum is calculated needs an ADR in the same PR. This one did not have one. The decisions below were made by the owner on 1 December 2026 and are recorded in the descriptions of #58 and #60.

## Context

Overall satisfaction (TP01) asks tenants how satisfied they are with the service overall. The other satisfaction measures ask about specific parts of the service (repairs, safety, communication, complaints handling and so on). Before this change, Rank averaged all of a landlord's measures including TP01, and Momentum averaged the year-on-year change across all of them.

The reasoning in this paragraph is reconstructed for this record; #58 and #60 state what changed, not why, and it needs the owner's confirmation. Including TP01 in the average counts overall satisfaction twice: once directly, and again through the specific measures that drive it. It also mixes a summary judgement with the measures it summarises. Priority already left TP01 out, and the correlations behind Priority use TP01 as the outcome being explained, so Rank and Momentum were inconsistent with the rest of the tool.

## Decision(s)

1. **Rank is the plain, equally weighted average of the individual satisfaction measures, excluding TP01.** That is 11 measures for LCRA and COMBINED, and 8 for LCHO (which has no repairs measures, TP02 to TP04). The list of measures that count towards rank is held in `ranking_measures()` in `tsm_measures.py`.
2. **Momentum headlines the change in overall satisfaction (TP01) as its own measure.** Beneath it the card shows the average change across the other measures, then the largest rises and falls among them.
3. **Momentum labels** are "Higher than last year", "Lower than last year" and "About the same as last year".
4. **The half-point threshold stays.** A change of more than 0.5 percentage points either way is higher or lower; anything within it is about the same. This is inside the survey margin of error for most landlords, and the help text says so.
5. **Fall-back when TP01 is missing.** If a landlord has no overall satisfaction score in either of the two years, the Momentum headline uses the average change of the other measures and says so.

## Consequences

**Effect on 2026 results** (from PR #58):

| Dataset | Providers | Rank changed | Mean move | Largest move | Moved 10+ places | Quartile changed |
|---|---|---|---|---|---|---|
| LCRA | 349 | 300 | 3.1 places | 23 | 15 | 11 |
| LCHO | 60 | 30 | 0.8 places | 4 | 0 | 6 |
| COMBINED | 2 | 0 | 0 | 0 | 0 | 0 |

For Momentum, the headline direction now follows overall satisfaction. For 89 of 346 LCRA and 20 of 58 LCHO providers with two years of results, that direction differs from what the average of the other measures alone would show. In the 2026 data every one of those providers has a TP01 score in both years, so the fall-back in decision 5 is not used.

**Positive**

- Rank, Momentum and Priority now treat overall satisfaction the same way: as the outcome, not one input among many.
- Overall satisfaction is no longer counted twice in the Rank average.
- The Momentum headline is the single measure boards and the Regulator look at first.

**Negative and limits**

- Ranks moved for most LCRA landlords between the 2025 and 2026 versions of the tool for a reason other than their own results. A landlord comparing this year's tool with a screenshot from last year will see a different rank on the same 2025 data.
- Equal weighting of the remaining measures is itself a judgement. No measure is weighted by its link to overall satisfaction.
- The half-point threshold is small relative to most landlords' margin of error, so "Higher" and "Lower" can reflect survey noise.

**Unaffected**

- Percentile, quartile, ties, peer group filters and the 10-landlord fall-back all derive from the same average in `calculate_rankings()` and follow it.
- Priority and correlations, per-measure percentiles and score tables.
- The database: nothing stored depends on the average, so no ETL rebuild was needed.

## Alternatives considered

Not recorded at the time. Reconstructed for this record:

- **Keep TP01 in the average.** Rejected for the double counting and inconsistency described above.
- **Weight measures by their correlation with TP01.** Not adopted. It would make Rank depend on a dataset-wide model and on the year's correlations, and would be harder to explain.
- **Rank on TP01 alone.** Not adopted. It discards the specific measures, which are what a landlord can act on.

## References

- PR #58 (reviewed change and effect analysis), PR #60 (carried #58 to `main`)
- `tsm_measures.py` (`ranking_measures`, `applicable_measures`)
- `analytics_refactored.py` (`calculate_rankings`, `calculate_momentum`)
- `tests/test_rank_and_momentum_measures.py`
- `MASTERPLAN.md` (Your Rank and Your Momentum rows)
- ADR-002 (LCRA and LCHO isolation; LCHO has no TP02 to TP04)
