# CLAUDE.md

## Project Overview

HAILIE Insights Engine is a Streamlit web application that transforms UK government TSM (Tenant Satisfaction Measures) data into executive-level insights for social housing providers. It delivers three answers: your rank among peers, your momentum over time, and your single highest-priority improvement area.

**Tech stack:** Python 3.11, Streamlit, DuckDB, Pandas, SciPy, Plotly
**Deployment:** Docker on Railway (`$PORT` env var, `DATA_PATH` for persistent volumes)
**Data:** Public UK Government TSM datasets (annual, no PII)

## Domain Context (UK Social Housing)

This is not generic analytics software. Understand these domain facts before making changes:

- **TSM data** is published annually by the Regulator of Social Housing. It measures tenant satisfaction across 12 standardised measures (TP01-TP12).
- **Two provider types exist:**
  - **LCRA** (Low Cost Rental Accommodation) — 349 providers in the 2026 data, all 12 measures
  - **LCHO** (Low Cost Home Ownership) — 60 providers in the 2026 data, TP01 + TP05-TP12 only (TP02-TP04 repairs measures do not apply)
  - Counts change each year (355 and 56 in 2024). A further 2 providers per year report a single COMBINED return; these are not ranked (see Edge Cases).
- **Peer comparisons must be isolated by type.** Never mix LCRA and LCHO providers in rankings or percentiles. The one exception is COMBINED providers (see Edge Cases), which are shown an indicative position against LCRA and LCHO but are never added to either ranking.
- **A narrowed peer group is never smaller than 5 landlords** (`MIN_PEER_GROUP_SIZE`, ADR-005 decision 6). 5 is a floor and must not be lowered: below 5, one landlord's result moves every percentile and quartile too far for the comparison to be dependable. Groups of 5 to 9 are used, and the dashboard and use policy state their instability as an expected limitation.
- **Providers use these insights for board reporting and regulatory compliance.** Accuracy is not optional.
- **The data is public.** No personal data is collected, stored, or processed. However, treat provider performance data with care — it informs real organisational decisions.

## Repository Structure

```
├── app.py                       # Streamlit entry point
├── dashboard.py                 # Executive dashboard rendering (presentation only)
├── analytics_refactored.py      # Analytics engine (business logic)
├── data_processor_enhanced.py   # DuckDB data access layer (all database queries)
├── tsm_measures.py              # Measure codes, descriptions and which measures apply or count towards rank
├── config.py                    # Data path resolution (DATA_PATH env var)
├── styles.py                    # CSS styling and theme
├── tooltip_definitions.py       # UI help text definitions
├── mobile_utils.py              # Responsive layout detection and utilities
├── feedback_service.py          # In-app feedback form delivery
├── pages/
│   └── privacy_policy.py        # Privacy and Use Policy page
├── build_analytics_db_v2.py     # ETL pipeline (offline, development only)
├── validate_etl.py              # Post-ETL database checks (offline, development only)
├── tests/                       # Unit tests (stdlib unittest)
├── data/
│   ├── hailie_analytics_v2.duckdb  # Pre-built analytics database (runtime)
│   └── source/                     # Source .xlsx files (not in Docker image)
├── Dockerfile                   # Container build (python:3.11-slim, non-root)
├── entrypoint.sh                # Container start script (fixes volume permissions, runs Streamlit)
├── railway.toml                 # Railway deployment config
├── MASTERPLAN.md                # Project vision and principles
├── ADRs/                        # Architecture Decision Records
└── guides/                      # Collaboration protocol, setup guide
```

## Layer Boundaries

| Adding...                | Put in...                    | Not in...                         |
|--------------------------|------------------------------|-----------------------------------|
| Database query           | `data_processor_enhanced.py` | `dashboard.py`, `app.py`          |
| Analytics / business logic | `analytics_refactored.py`  | `dashboard.py`, `data_processor_enhanced.py` |
| Dashboard rendering / HTML | `dashboard.py`             | `analytics_refactored.py`         |
| Data path resolution     | `config.py`                  | Hardcoded strings anywhere        |
| CSS / styling            | `styles.py`                  | Inline in `dashboard.py`          |
| UI help text             | `tooltip_definitions.py`     | Inline in `dashboard.py`          |

## Critical Guardrails

### Data paths — CRITICAL

Always use `config.py`. Never hardcode paths.

```python
# WRONG
conn = duckdb.connect("data/hailie_analytics_v2.duckdb")

# RIGHT
from config import DB_PATH
conn = duckdb.connect(DB_PATH)
```

### HTML escaping — CRITICAL

All dynamic content rendered via `unsafe_allow_html=True` must be escaped with `html.escape()`.

```python
# WRONG
st.markdown(f"<span>{measure_desc}</span>", unsafe_allow_html=True)

# RIGHT
st.markdown(f"<span>{html.escape(measure_desc)}</span>", unsafe_allow_html=True)
```

### LCRA vs LCHO isolation — CRITICAL

Never mix provider types in peer comparisons. All ranking and percentile methods take `dataset_type` — always pass it explicitly from the call site. Providers can exist in both datasets under the same `provider_code` (e.g. West Kent / LH3827); if `dataset_type` is omitted, `get_provider_scores` / `get_provider_percentiles` return rows for both, and any downstream `dict(zip(tp_measure, score))` silently collapses duplicates to the last-returned dataset — a correctness bug with no warning.

```python
# WRONG — may return rows for both datasets; dict collapse picks the wrong one
scores = processor.get_provider_scores(provider_code)

# RIGHT — SQL filters to the caller's known dataset
scores = processor.get_provider_scores(provider_code, dataset_type=dataset_type)
```

### Docker image contents — CRITICAL

`.dockerignore` is **allowlist-shaped**: everything in the repo is excluded from the build context unless explicitly re-included with a `!path` line. Adding a new file does **not** ship it to production by default — you must opt it in. This prevents accidental leaks of docs, credentials, scratch files, or dev scripts.

When adding a new runtime module, add an explicit `!path` entry to `.dockerignore`. Verify with `docker build -t hailie-insights . && docker run --rm --entrypoint find hailie-insights /app -type f` before merging. The `--entrypoint` override is required: the image's `entrypoint.sh` ignores its arguments and starts the app, so `docker run --rm hailie-insights find ...` hangs on a running server instead of listing files.

### Secret scanning — CRITICAL

`pre-commit` with the `gitleaks` hook runs on every commit. Install once per clone — see [README.md](README.md#pre-commit-hooks-one-time-setup-per-clone) for the full setup (including the venv PATH caveat). The short version:

```bash
source .venv/bin/activate
pip install pre-commit
pre-commit install
```

Never bypass the hook with `--no-verify` to ship a suspected secret. If gitleaks fires on a legitimate false positive, add an allowlist rule to `.gitleaks.toml` — do not suppress the hook.

### No PII logging — CRITICAL

The dataset is public, but never log in ways that could be confused with personal data. Use provider codes, not names.

```python
# WRONG
logger.info(f"Loading data for {provider_name}")

# RIGHT
logger.info(f"Loading data for provider {provider_code}")
```

### Year defaults — IMPORTANT

All query methods in `data_processor_enhanced.py` default to the latest-ingested year (currently `year=2026`), and `analytics_refactored.py` and `app.py` each hold the latest year in a constant. These must be updated when new TSM data is ingested. Line numbers drift as the file evolves — grep is the source of truth:

```bash
grep -rn "year.*=.*2026\|year = 2026\|latest_year.*2026\|prior_year.*2025\|CURRENT_DATA_YEAR\|LATEST_DATA_YEAR" --include="*.py"
```

Sites that change every refresh:

- `data_processor_enhanced.py` — 12 method default parameters (`year: int = YYYY`), plus docstrings and comments. There is no hardcoded year in the SQL itself.
- `analytics_refactored.py` — the `LATEST_DATA_YEAR` constant. `calculate_momentum()` and the provider comparison derive the latest and prior year from it (or from the year bound to `TSMAnalytics(year=...)`), so there are no other year literals to change.
- `dashboard.py` — the `.get('latest_year', YYYY)` / `.get('prior_year', YYYY-1)` fallback literals, in two places.
- `app.py` — `CURRENT_DATA_YEAR` constant.
- `validate_etl.py` — `TEST_PROVIDERS`, the multi-year assertion, and the LCHO count loop.
- `build_analytics_db_v2.py` — a column mapping per year of source workbook (offline ETL only).
- `tooltip_definitions.py` — `PROVIDER_SUCCESSION_NOTES` needs a review each year, not a year edit (see `MAINTENANCE.md`).

See `MAINTENANCE.md` for the full annual update procedure.

## Anti-Patterns

| Anti-Pattern | Why It's Wrong | Do This Instead |
|---|---|---|
| Querying DuckDB from `dashboard.py` | Breaks layer separation | Call `data_processor_enhanced.py` |
| Hardcoding `"data/"` in Python files | Breaks Railway persistent volume override | Import from `config.py` |
| Comparing LCRA and LCHO providers | Statistically invalid (different measures available) | Filter by `dataset_type` first |
| Rendering dynamic strings in `unsafe_allow_html` without `html.escape()` | XSS vulnerability | Always escape dynamic content |
| Putting analytics logic in `data_processor_enhanced.py` | Conflates data access and business logic | Keep analytics in `analytics_refactored.py` |
| Adding `port` to `.streamlit/config.toml` | Breaks Railway's `$PORT` injection | Port is set via Dockerfile CMD only |
| Running ETL scripts in production | They rebuild the database from scratch | ETL is offline/development only |

## Edge Cases

- **LCHO missing TP02-04:** Any code iterating TP01-TP12 must handle missing measures for LCHO providers. Check `dataset_type` before assuming all 12 measures exist.
- **Momentum:** Compares a provider's latest year with the year before (currently 2025→2026). The headline is the change in overall satisfaction (TP01); the average change covers the other measures only. If the provider has no results in either of the two years, momentum returns `disabled: True`.
- **Providers in both datasets:** Some providers report in both LCRA and LCHO under the same `provider_code` (e.g. West Kent / LH3827). They are ranked within each dataset separately; always pass `dataset_type` (see "LCRA vs LCHO isolation").
- **COMBINED providers:** About 2 providers a year send one combined return covering rented and shared ownership homes, loaded as dataset `COMBINED`. They are **not ranked** (ADR-008): two is below the minimum peer group, and how comparable a combined return is with LCRA or LCHO has not been investigated. Their page shows an indicative position among LCRA and among LCHO providers, without adding them to either ranking. Their percentiles, peer averages, correlations and Priority are indicative against LCRA. Use `is_ranked_dataset()` and `comparison_dataset()` in `analytics_refactored.py`; do not special-case `'COMBINED'` elsewhere. They have no peer group filter and cannot be placed side by side in the comparison view.

## Development Workflow

1. Branch from `main` for all changes
2. Write tests before implementation (TDD preferred)
3. Run locally: `streamlit run app.py`
4. Test Docker build: `docker build -t hailie-insights . && docker run -p 8501:8501 -e PORT=8501 hailie-insights`
5. Open draft PRs for all changes — no direct commits to `main`
6. Architectural changes require an ADR **in the same PR as the change** (see `ADRs/` for format). A PR that needs one and does not have one must not be merged. An ADR is always required for:
   - a new or changed database table, column or view
   - a new ETL stage, or reading a new column from the source data
   - a change to how Rank, Momentum or Priority is calculated
   - a new runtime dependency or external service
   - a change to how the app is built or deployed

   `tests/test_adr_coverage.py` fails if the database has a table, view or column that no ADR names, and the `Tests` workflow runs it on every PR. The PR template asks which of the cases above apply. `provider_metadata` shipped without an ADR in November 2026 (recorded afterwards in ADR-005); this rule exists so that does not happen again.

## Autonomous Session Protocol

When working without real-time human supervision:

1. **Plan** — State what you will change and why, referencing this file
2. **Isolate** — Work in a feature branch or git worktree, never on `main`
3. **Test** — Verify changes work (run the app, check Docker build)
4. **PR** — Open a draft PR with clear description
5. **Handoff** — Document what was done and what remains
6. **Clean up** — Update task status, remove temporary files

## What AI Agents Must Never Do

| Action | Why | Instead |
|--------|-----|---------|
| Edit governance docs (MASTERPLAN.md, accepted ADRs, this file) | Require human consensus | Create handoff plan |
| Ship a change that needs an ADR without one | The decision goes unrecorded and unreviewed | Add a new ADR file with `Status: Proposed` to the same PR, for the owner to accept in review |
| Add to the grandfathered lists in `tests/test_adr_coverage.py` | Silences the check that enforces ADRs | Write or extend the ADR |
| Deploy to production | Requires human verification | Document in handoff plan |
| Skip tests or hooks | Undermines quality guarantees | Fix the underlying issue |
| Guess at domain logic | Housing rules have regulatory implications | Flag for domain review |
| Commit to `main` | Bypasses review process | Use feature branch + draft PR |

## References

- `MASTERPLAN.md` — Project vision and principles
- `HAILIE-Insights-Engine-Architecture-v2.md` — Full technical architecture
- `ADRs/` — All architectural decisions
- `DEPLOYMENT.md` — Railway deployment runbook
- `MAINTENANCE.md` — Annual update procedures
- `guides/collaboration-protocol.md` — How to contribute
