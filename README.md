# HAILIE Insights Engine

A Streamlit web application that transforms UK government TSM (Tenant Satisfaction Measures) data into actionable executive insights for social housing providers.

**Live:** https://insights.housingai.org

## Overview

HAILIE Insights Engine delivers instant analytics from pre-processed TSM government data for 2024 to 2026, supporting both LCRA (Low Cost Rental Accommodation) and LCHO (Low Cost Home Ownership) providers with dataset-specific peer comparisons.

## Key Features

- **Your Rank**: Position among peers, from the plain average of a provider's scores on the individual satisfaction measures (TP02-TP12 for LCRA, TP05-TP12 for LCHO). Overall satisfaction (TP01) is not part of the average
- **Your Momentum**: The change in overall satisfaction (TP01) from 2025 to 2026, with the average change across the other measures beneath it, where a provider has results for both years
- **Your Priority**: The measure to look at first. Each measure is scored 60% on room to improve (100 minus the provider's percentile among peers) and 40% on how closely it moves with overall satisfaction across providers. A link is not a cause: the result is a prompt to investigate, not a prediction

## Dataset Support

- **LCRA Providers**: 349 providers in the 2026 data, with full TP01-TP12 satisfaction measures
- **LCHO Providers**: 60 providers in the 2026 data, with TP01, TP05-TP12 measures (repairs metrics TP02-TP04 not applicable)
- **Distinct landlords**: 356 in the 2026 data. Some report in both datasets and are compared within each separately
- **Automatic Detection**: System automatically identifies provider type and compares within appropriate peer group
- **Isolated Analytics**: Rankings and percentiles calculated within dataset type only

## Quick Start

### Local Development

```bash
git clone https://github.com/Teev-dev/HAILIE_Insights_Engine.git
cd HAILIE_Insights_Engine
python -m venv .venv && source .venv/bin/activate
pip install .
streamlit run app.py
```

### Pre-commit hooks (one-time setup per clone)

This repo uses [pre-commit](https://pre-commit.com/) with [gitleaks](https://github.com/gitleaks/gitleaks) to block accidental commits of API keys, tokens, and private keys. Install once after cloning:

```bash
source .venv/bin/activate           # if not already active
pip install pre-commit
pre-commit install                  # wires the hook into .git/hooks/pre-commit
pre-commit run --all-files          # optional: scan the whole repo now
```

From this point on, `git commit` runs gitleaks automatically on staged content.

**Notes:**
- If you install `pre-commit` inside the project venv (recommended), the `pre-commit` command is only on PATH when the venv is activated. For a global install, use `brew install pre-commit` on macOS.
- If a genuine false positive fires, add an allowlist rule to `.gitleaks.toml` — never bypass the hook with `git commit --no-verify`.
- If you delete and recreate the venv, re-run `pre-commit install`.

### Docker

```bash
docker build -t hailie-insights .
docker run -p 8501:8501 -e PORT=8501 hailie-insights
```

Open http://localhost:8501, select your provider code, and view your dashboard.

### Dependency versions

The Docker image installs the exact versions recorded in `uv.lock`, with hashes checked, so every build gets the same packages until the lock file changes. `pyproject.toml` lists the direct dependencies and their minimum versions.

To update dependencies ([uv](https://docs.astral.sh/uv/) required, e.g. `pip install uv`):

```bash
uv lock --upgrade                                   # move every package to its newest allowed version
uv export --frozen --no-dev --no-emit-project --no-hashes -o /tmp/requirements.txt
pip install -r /tmp/requirements.txt                # bring your local environment in line with the lock
python -m unittest discover tests                   # then run the app and check the pages
```

After adding or changing a dependency in `pyproject.toml`, run `uv lock` and commit `uv.lock` with it. The Docker build fails if the two are out of step.

`pip install .` for local development installs the newest versions allowed by `pyproject.toml`, which can be ahead of the lock. Use the commands above to match production exactly.

## Deployment on Railway

1. Connect your GitHub repo to [Railway](https://railway.app)
2. Railway auto-detects the `Dockerfile` and `railway.toml`
3. The app binds to Railway's injected `$PORT` automatically

**Production with persistent storage:**

Set the `DATA_PATH` environment variable to a Railway persistent volume mount to store the DuckDB database independently of the container image. Without this, the baked-in database from the Docker image is used (suitable for demos and open-source use).

For full deployment instructions including persistent disk setup, see [DEPLOYMENT.md](DEPLOYMENT.md).

## Usage

1. Select your provider code from the dropdown (auto-detects LCRA/LCHO)
2. View your executive dashboard with three key performance insights
3. Explore detailed analytics and visualizations

## Technical Architecture

- **Database**: DuckDB analytics database with pre-calculated metrics
- **ETL Pipeline**: Pre-processes government TSM data into optimized format
- **Analytics Engine**: Statistical ranking, correlation analysis, and percentile calculations
- **Dashboard**: Executive-friendly Streamlit interface with responsive design
- **Performance**: Sub-second query response from pre-calculated analytics

## Data Processing

The system uses pre-processed TSM data stored in `data/hailie_analytics_v2.duckdb`:

- **Raw Scores**: All provider satisfaction measures
- **Calculated Percentiles**: Pre-computed rankings for instant retrieval
- **Correlations**: Pre-calculated Spearman correlations with overall satisfaction (TP01)

To rebuild the database from source data:
```bash
python build_analytics_db_v2.py
```

## Diagnostic Tools

- **Database Viewer**: `python db_view_script.py` - Inspect database contents
- **Duplicate Diagnosis**: `python diagnose_duplicates.py` - Check for data integrity issues
- **P-Value Analysis**: `python review_pvalues.py` - Review statistical significance of correlations

## TSM Measures

| Code | Description |
|------|-------------|
| TP01 | Overall satisfaction with the service |
| TP02 | Satisfaction with the overall repairs service (LCRA only) |
| TP03 | Satisfaction with the time taken to complete most recent repair (LCRA only) |
| TP04 | Satisfaction that the home is well maintained (LCRA only) |
| TP05 | Satisfaction that the home is safe |
| TP06 | Satisfaction that the landlord listens to tenant views and acts upon them |
| TP07 | Satisfaction that the landlord keeps tenants informed |
| TP08 | Agreement that the landlord treats tenants fairly and with respect |
| TP09 | Satisfaction with the landlord's approach to complaints handling |
| TP10 | Satisfaction that communal areas are kept clean and well maintained |
| TP11 | Satisfaction that the landlord makes a positive contribution to the neighbourhood |
| TP12 | Satisfaction with the landlord's approach to handling anti-social behaviour |

## Color Scheme

- Primary: #2E5BBA (professional blue)
- Success: #22C55E (green for top quartile)
- Warning: #F59E0B (amber for middle quartiles)
- Danger: #EF4444 (red for bottom quartile)
- Background: #F8FAFC (light grey)
- Text: #1E293B (dark slate)

## Mobile Support

The application includes responsive design features:
- Adaptive layouts for mobile and tablet screens
- Touch-friendly interface elements
- Optimized chart rendering for smaller displays

## Contributing

See [guides/collaboration-protocol.md](guides/collaboration-protocol.md) for contributor guidelines, including paths for domain experts, developers, and AI agents.

## License

- **Code:** MIT License — see [LICENSE-CODE](LICENSE-CODE)
- **Documentation and data:** CC-BY 4.0 — see [LICENSE-DOCS](LICENSE-DOCS)

## Project Structure

```
├── app.py                    # Streamlit entry point
├── dashboard.py              # Executive dashboard rendering
├── analytics_refactored.py   # Core analytics engine
├── data_processor_enhanced.py # DuckDB data access layer
├── config.py                 # Data path configuration
├── data/                     # Runtime data (DuckDB)
│   └── source/               # Source xlsx files
├── Dockerfile                # Container build
├── railway.toml              # Railway deployment config
└── MASTERPLAN.md             # Project vision & principles
```

## Support

For issues with the application, please verify:
1. Database file exists at `data/hailie_analytics_v2.duckdb`
2. Your provider code is in the current TSM dataset
3. Python dependencies are correctly installed