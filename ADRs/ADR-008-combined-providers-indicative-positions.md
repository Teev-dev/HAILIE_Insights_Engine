# Architecture Decision Record: COMBINED Providers Get Indicative Positions, Not a Rank

**ADR Number:** 008
**Date:** December 2026
**Status:** Proposed (decision made by the owner on 1 December 2026; awaiting acceptance of this record)
**Authors:** TS

## Title
Keep providers that sent one combined return out of every ranking, and show where they would rank among LCRA and LCHO providers instead

## Context

Each year a small number of landlords send the Regulator of Social Housing one combined return covering both their low cost rental (LCRA) homes and their low cost home ownership (LCHO) homes. The ETL loads these as a third dataset, COMBINED. It has held 2 providers in every year loaded (2024, 2025 and 2026), and the two are not the same pair each year. Each reports all 12 measures, the same set as LCRA.

Until this change a COMBINED provider was ranked, given percentiles and given a Priority against the one other COMBINED provider: "1 of 2" or "2 of 2". That is below the minimum peer group of 5 that ADR-005 (decision 6) sets as a floor for reliability. ADR-005 recorded it as a known exception.

How comparable a combined return is with an LCRA-only or LCHO-only return has not been investigated. A combined return mixes two tenant populations in proportions the published data does not give.

## Decision(s)

1. **COMBINED providers are not ranked.** They are kept out of every ranking and percentile calculation, including LCRA's and LCHO's, so no other provider's results change. This holds until comparability has been investigated.
2. **Indicative positions are shown instead**: where the provider would rank if it were counted among LCRA providers, and among LCHO providers. For each comparator its average is taken over that dataset's ranking measures (11 for LCRA, 8 for LCHO; overall satisfaction excluded, per ADR-006) and placed among that dataset's providers with the same tie rule as the real ranking. The total shown is the comparator's providers plus one.
3. **Percentiles, peer averages, correlations and Priority are indicative against LCRA**, the comparator that reports the same 12 measures. Per-measure percentiles place the provider's score among LCRA scores with its own score added.
4. **The page says so.** A note at the top of a COMBINED provider's page explains why it is not ranked and that every position shown is indicative. The rank card reads "Indicative position" and names the comparator; the Priority Matrix and correlations are labelled as indicative.
5. **No peer group filter for COMBINED providers.** Indicative positions use the whole comparator dataset.
6. **COMBINED providers cannot be compared side by side** in the comparison view; the view explains why.
7. The datasets this applies to, and their comparators, are held in one place: `INDICATIVE_COMPARATORS` in `analytics_refactored.py`.

## Consequences

**Positive**

- No comparison is made within fewer than 5 providers, consistent with ADR-005.
- A COMBINED provider still sees where it stands, with the basis stated.
- No LCRA or LCHO provider's rank, percentile or Priority changes.

**Negative and limits**

- **This is a deliberate, labelled exception to LCRA and LCHO isolation** (ADR-002). A COMBINED provider is placed among LCRA and among LCHO providers. It is never added to their rankings, and the placement is always shown as indicative.
- **The two indicative positions can differ a lot.** In the 2026 data provider 4743 would be 187th of 350 among LCRA providers (Mid quartile) and 4th of 61 among LCHO (Top); provider 4634 would be 220th of 350 and 7th of 61. The gap is itself a sign the comparison is uncertain.
- **Priority moves for these providers.** Against the one other COMBINED provider, 4743's Priority was rated Low; against LCRA it is Critical. The new reading has a real peer group behind it, but readers who saw the old one will see a change.
- The comparator correlations (LCRA) describe a rental-only population.

## Alternatives considered

- **Keep ranking COMBINED providers against each other.** Rejected: below the floor of 5.
- **Rank COMBINED providers within LCRA.** Rejected: it would change LCRA providers' ranks on the strength of an untested comparison.
- **Show scores only, with no position.** Considered. Rejected by the owner, who wanted an indication of where these providers would stand.
- **Indicative Priority against LCHO as well.** Not adopted: LCHO lacks the repairs measures and would give a second, partial Priority.

## Open questions

- How comparable a combined return is with LCRA and LCHO returns, and whether these providers can be ranked once that is known.
- Whether peer group filters should apply to the indicative positions.

## References

- ADR-002 (LCRA and LCHO isolation)
- ADR-005 (minimum peer group of 5, decision 6)
- ADR-006 (ranking measures exclude overall satisfaction)
- `analytics_refactored.py` (`INDICATIVE_COMPARATORS`, `is_ranked_dataset`, `comparison_dataset`, `indicative_rankings`, `_indicative_percentiles`)
- `tests/test_combined_indicative.py`
