# SPDX-License-Identifier: MIT
# Copyright (c) 2025-2026 Tom Stephenson (Teev-dev)

"""
Enhanced Data Processor for HAILIE Analytics with LCRA/LCHO Dataset Separation
Handles automatic dataset detection and isolated peer comparisons
"""

import os
import pandas as pd
import duckdb
import numpy as np
from typing import Any, Optional, Dict, List, Tuple
from config import DB_PATH
from tsm_measures import TP_CODES, TP_DESCRIPTIONS, LCHO_EXCLUDED

# Regulator size bands (homes owned, LCRA and LCHO combined), smallest first.
SIZE_BAND_ORDER = ['<5,000', '5,000-40,000', '>40,000']


def _report_internal_error(context: str, payload: Any = None) -> None:
    """Route error details to Sentry/stdout only — never to the UI.

    The data layer must not render Streamlit UI; callers in app.py / dashboard.py
    decide what the user sees. See CLAUDE.md "Layer Boundaries".
    """
    if payload is not None:
        print(f"[ERROR] {context}: {payload!r}")
    else:
        print(f"[ERROR] {context}")
    if os.environ.get("SENTRY_DSN") and isinstance(payload, BaseException):
        import sentry_sdk
        sentry_sdk.capture_exception(payload)


class EnhancedTSMDataProcessor:
    """Enhanced processor for TSM data with dataset isolation"""

    def __init__(self, silent_mode=False):
        # silent_mode is accepted for API compatibility but is now a no-op:
        # the data layer never renders UI or emits console noise regardless.
        # All diagnostics route through _report_internal_error.
        self.tp_codes = list(TP_CODES)
        self.tp_descriptions = dict(TP_DESCRIPTIONS)
        self.db_path = DB_PATH
        self.silent_mode = silent_mode
        self._connection = None
        self._connect_to_db()

    def _connect_to_db(self):
        """Connect to the enhanced DuckDB database"""
        try:
            self._connection = duckdb.connect(self.db_path, read_only=True)
        except Exception as e:
            _report_internal_error("db connect failed", e)
            self._connection = None
            raise ConnectionError("Database connection failed") from e

    def _ensure_connection(self):
        """Ensure database connection is active, reconnect if needed"""
        if self._connection is None:
            self._connect_to_db()
        else:
            # Test if connection is still alive
            try:
                self._connection.execute("SELECT 1").fetchone()
            except Exception as e:
                _report_internal_error("db connection lost, reconnecting", e)
                self._connection = None
                self._connect_to_db()

    def _log_info(self, message):
        """Deprecated no-op — kept for internal call-site stability."""
        return

    def _log_error(self, message):
        """Route internal diagnostics to the stdout/Sentry pipeline."""
        _report_internal_error(str(message))

    def get_provider_dataset_type(self, provider_name: str) -> Optional[str]:
        """
        Get the dataset type for a specific provider (LCRA, LCHO, or COMBINED)

        Args: 
            provider_name: Name of the provider. The dataset type is included in this string as a suffix.
        Returns:
            The dataset type of the passed provider (LCRA, LCHO, or COMBINED)
        """
        self._ensure_connection()
        if not self._connection:
            return None

        # If provider_name has a suffix, extract dataset type from it (all names should be formatted like this)
        if ' - ' in provider_name:
            suffix = provider_name.split(' - ')[-1]
            if suffix in ['LCRA', 'LCHO', 'COMBINED']:
                return suffix
        else:
            self._log_error(f"Error fetching dataset type - provider name not formatted correctly")
            return None

    def get_provider_percentiles(self, provider_code: str, year: int = 2026, dataset_type: Optional[str] = None) -> pd.DataFrame:
        """
        Get pre-calculated percentile ranks for a specific provider
        within their appropriate peer group (LCRA or LCHO).

        When the provider is listed under both datasets, pass dataset_type to
        filter the correct peer group.
        """
        self._ensure_connection()
        if not self._connection:
            return pd.DataFrame()

        query = """
        SELECT
            tp_measure,
            percentile_rank,
            peer_group_size,
            dataset_type
        FROM calculated_percentiles
        WHERE provider_code = ? AND year = ?
        """
        params: List = [provider_code, year]
        if dataset_type:
            query += " AND dataset_type = ?"
            params.append(dataset_type)

        try:
            result = self._connection.execute(query, params).df()
            return result
        except Exception as e:
            self._log_error(f"Error fetching percentiles: {str(e)}")
            return pd.DataFrame()

    def get_dataset_correlations(self, dataset_type: str, year: int = 2026) -> pd.DataFrame:
        """
        Get correlations for a specific dataset type
        Defaults to year 2026 (latest data)
        """
        self._ensure_connection()
        if not self._connection:
            return pd.DataFrame()

        query = """
        SELECT 
            tp_measure,
            correlation_with_tp01,
            p_value,
            sample_size
        FROM calculated_correlations
        WHERE dataset_type = ? AND year = ?
        ORDER BY ABS(correlation_with_tp01) DESC
        """

        try:
            result = self._connection.execute(query, [dataset_type, year]).df()
            return result
        except Exception as e:
            self._log_error(f"Error fetching correlations: {str(e)}")
            return pd.DataFrame()

    def get_provider_exists(self, provider_code: str) -> bool:
        """Check if a provider exists in the database"""
        try:
            self._ensure_connection()

            result = self._connection.execute("""
                SELECT COUNT(*) as count 
                FROM raw_scores 
                WHERE provider_code = ?
            """, [provider_code]).fetchone()

            return result[0] > 0 if result else False
        except Exception as e:
            _report_internal_error("checking provider existence", e)
            return False

    def get_latest_year(self, provider_code: str, dataset_type: str) -> Optional[int]:
        """
        Most recent year a provider has scores for within one dataset type.

        Some providers stop appearing in the regulator's data (usually after a
        merger) but stay selectable. Callers pass this year to every other
        query so such a provider is compared with the peers of its own latest
        year. Always per dataset type: a provider can lapse in one dataset and
        continue in the other. Returns None when there are no scores at all.
        """
        self._ensure_connection()
        if not self._connection:
            return None

        try:
            row = self._connection.execute(
                "SELECT MAX(year) FROM raw_scores WHERE provider_code = ? AND dataset_type = ?",
                [provider_code, dataset_type]).fetchone()
            return int(row[0]) if row and row[0] is not None else None
        except Exception as e:
            self._log_error(f"Error fetching latest year: {str(e)}")
            return None

    def get_provider_history(self) -> Dict[Tuple[str, str], Dict]:
        """
        Latest year and name history for every (provider_code, dataset_type).

        Returns {(code, dataset_type): {'latest_year': int, 'names': [...]}}
        where names are oldest first, each {'name', 'first_year', 'last_year'}
        with the ' - LCRA' style dataset suffix removed. A provider code that
        the regulator kept through a rename has more than one name.
        """
        self._ensure_connection()
        if not self._connection:
            return {}

        query = """
        SELECT
            provider_code,
            dataset_type,
            regexp_replace(provider_name, ' - (LCRA|LCHO|COMBINED)$', '') AS name,
            MIN(year) AS first_year,
            MAX(year) AS last_year
        FROM raw_scores
        GROUP BY 1, 2, 3
        ORDER BY provider_code, dataset_type, first_year, last_year
        """
        try:
            rows = self._connection.execute(query).fetchall()
        except Exception as e:
            self._log_error(f"Error fetching provider history: {str(e)}")
            return {}

        history: Dict[Tuple[str, str], Dict] = {}
        for code, dataset_type, name, first_year, last_year in rows:
            entry = history.setdefault((code, dataset_type), {'latest_year': int(last_year), 'names': []})
            entry['latest_year'] = max(entry['latest_year'], int(last_year))
            entry['names'].append(
                {'name': name, 'first_year': int(first_year), 'last_year': int(last_year)})
        return history

    def get_all_provider_codes(self) -> List[Dict[str, str]]:
        """Get all unique provider codes and names with dataset info"""
        self._ensure_connection()
        if not self._connection:
            return []

        query = """
        SELECT DISTINCT 
            provider_code,
            provider_name,
            dataset_type,
            provider_type
        FROM provider_dataset_mapping
        ORDER BY provider_name
        """

        try:
            result = self._connection.execute(query).df()
            if not result.empty:
                return result.to_dict('records')
            return []
        except Exception as e:
            self._log_error(f"Error fetching provider codes: {str(e)}")
            return []

    def get_provider_options(self) -> List[str]:
        """
        Get list of provider names for dropdown options
        Includes all providers from both LCRA and LCHO datasets
        """
        providers = self.get_all_provider_codes()

        options = []
        for provider in providers:
            name = provider.get('provider_name', 'Unknown')
            code = provider.get('provider_code', '')
            dataset = provider.get('dataset_type', '')
            # Format: "Provider Name (CODE)" - dataset type is hidden from user
            if name and name.strip():
                options.append(f"{name.strip()} ({code})")
            else:
                options.append(f"Provider {code}")

        return options

    def get_provider_scores(self, provider_code: str, year: int = 2026, dataset_type: Optional[str] = None) -> pd.DataFrame:
        """
        Get raw scores for a specific provider for a given year.

        When the provider exists in both LCRA and LCHO datasets under the same
        provider_code, pass dataset_type to isolate the correct peer group.
        """
        self._ensure_connection()
        if not self._connection:
            return pd.DataFrame()

        query = """
        SELECT
            tp_measure,
            score,
            dataset_type,
            year
        FROM raw_scores
        WHERE provider_code = ? AND year = ?
        """
        params: List = [provider_code, year]
        if dataset_type:
            query += " AND dataset_type = ?"
            params.append(dataset_type)

        try:
            result = self._connection.execute(query, params).df()
            return result
        except Exception as e:
            self._log_error(f"Error fetching provider scores: {str(e)}")
            return pd.DataFrame()

    def get_peer_comparison_data(self, provider_code: str, provider_name: str, tp_measure: str, year: int = 2026) -> pd.DataFrame:
        """
        Get comparison data for a specific measure within the same dataset
        Defaults to year 2026 (latest data)
        """
        self._ensure_connection()
        if not self._connection:
            return pd.DataFrame()
            
        # Get provider's dataset type
        dataset_type = self.get_provider_dataset_type(provider_name)
        if not dataset_type:
            return pd.DataFrame()

        query = """
        SELECT 
            RANK() OVER (ORDER BY rs.score DESC) AS Rank,
            rs.provider_code,
            rs.provider_name,
            rs.score,
            cp.percentile_rank,
            rs.dataset_type
        FROM raw_scores rs
        JOIN calculated_percentiles cp
            ON rs.provider_code = cp.provider_code 
            AND rs.tp_measure = cp.tp_measure
            AND rs.year = cp.year
            AND rs.dataset_type = cp.dataset_type
        WHERE rs.tp_measure = ?
            AND rs.dataset_type = ?
            AND rs.year = ?
        ORDER BY rs.score DESC
        """

        try:
            result = self._connection.execute(query, [tp_measure, dataset_type, year]).df()
            return result
        except Exception as e:
            self._log_error(f"Error fetching peer comparison data: {str(e)}")
            return pd.DataFrame()

    def get_dataset_summary_stats(self, dataset_type: str, year: int = 2026) -> Dict:
        """
        Get summary statistics for a specific dataset
        Defaults to year 2026 (latest data)
        """
        self._ensure_connection()
        if not self._connection:
            return {}

        query = """
        SELECT 
            COUNT(DISTINCT provider_code) as provider_count,
            COUNT(DISTINCT tp_measure) as measure_count,
            AVG(score) as avg_score
        FROM raw_scores
        WHERE dataset_type = ? AND year = ?
        """

        try:
            result = self._connection.execute(query, [dataset_type, year]).fetchone()
            if result:
                return {
                    'provider_count': result[0],
                    'measure_count': result[1],
                    'avg_score': result[2]
                }
            return {}
        except Exception as e:
            self._log_error(f"Error fetching summary stats: {str(e)}")
            return {}

    def get_measure_distribution(self, tp_measure: str, dataset_type: str, year: int = 2026) -> pd.DataFrame:
        """
        Get the distribution of scores for a specific measure within a dataset
        Defaults to year 2026 (latest data)
        """
        self._ensure_connection()
        if not self._connection:
            return pd.DataFrame()

        query = """
        SELECT 
            score,
            COUNT(*) as count
        FROM raw_scores
        WHERE tp_measure = ?
            AND dataset_type = ?
            AND year = ?
            AND score IS NOT NULL
        GROUP BY score
        ORDER BY score
        """

        try:
            result = self._connection.execute(query, [tp_measure, dataset_type, year]).df()
            return result
        except Exception as e:
            self._log_error(f"Error fetching measure distribution: {str(e)}")
            return pd.DataFrame()

    def get_all_providers_with_scores(self, dataset_type: Optional[str] = None, year: int = 2026,
                                      size_band: Optional[str] = None, region: Optional[str] = None,
                                      include_provider_codes: Optional[List[str]] = None) -> pd.DataFrame:
        """
        Get all providers with their scores in wide format
        Needed for TSMAnalytics rankings calculation
        Now supports filtering by dataset type for isolated peer comparisons
        Defaults to year 2026 (latest data)

        size_band / region narrow the peer group within dataset_type (see
        _peer_group_clause); they are ignored when dataset_type is not given.
        """
        self._ensure_connection()
        if not self._connection:
            return pd.DataFrame()

        try:
            if dataset_type:
                # Use a simpler approach - manual pivot with conditional aggregation
                # Get the distinct TP measures for the dataset
                tp_cols = self.get_applicable_measures(dataset_type)

                # Build the pivot columns dynamically
                pivot_cols = []
                for tp in tp_cols:
                    pivot_cols.append(f"MAX(CASE WHEN tp_measure = '{tp}' THEN score END) AS {tp}")

                peer_clause, peer_params = self._peer_group_clause(
                    dataset_type, year, size_band, region, include_provider_codes)

                query = f"""
                    SELECT 
                        provider_code,
                        provider_name,
                        {', '.join(pivot_cols)}
                    FROM raw_scores
                    WHERE dataset_type = ? AND year = ?
                    {peer_clause}
                    GROUP BY provider_code, provider_name
                """

                df = self._connection.execute(query, [dataset_type, year] + peer_params).df()
            else:
                # Legacy behavior - get all providers
                query = """
                    PIVOT raw_scores 
                    ON tp_measure 
                    USING first(score) 
                    GROUP BY provider_code, provider_name
                    WHERE year = ?
                """
                df = self._connection.execute(query, [year]).df()

            # Ensure it's a DataFrame
            if not isinstance(df, pd.DataFrame):
                return pd.DataFrame()

            return df

        except Exception as e:
            _report_internal_error("fetching providers with scores", e)
            return pd.DataFrame()

    def _peer_group_clause(self, dataset_type: str, year: int,
                           size_band: Optional[str] = None, region: Optional[str] = None,
                           include_provider_codes: Optional[List[str]] = None) -> Tuple[str, List]:
        """
        Build a SQL fragment narrowing raw_scores to a size-band / region peer group.

        Returns ("", []) when no filter is requested, so unfiltered queries are
        byte-for-byte what they were before peer filtering existed. The
        sub-select is always scoped to dataset_type, so a filter can never pull
        in providers of another type (LCRA/LCHO isolation). Providers listed in
        include_provider_codes stay in the group even if they fall outside the
        filter, so a provider is always benchmarked against the chosen peers
        plus itself.
        """
        if not size_band and not region:
            return "", []

        sub = "SELECT provider_code FROM provider_metadata WHERE dataset_type = ? AND year = ?"
        params: List = [dataset_type, year]
        if size_band:
            sub += " AND size_band = ?"
            params.append(size_band)
        if region:
            sub += " AND region = ?"
            params.append(region)

        clause = f"provider_code IN ({sub})"
        if include_provider_codes:
            placeholders = ", ".join("?" for _ in include_provider_codes)
            clause += f" OR provider_code IN ({placeholders})"
            params.extend(include_provider_codes)
        return f" AND ({clause})", params

    def get_provider_metadata(self, provider_code: str, dataset_type: str, year: int = 2026) -> Dict:
        """
        Get the regulator-published landlord type, size band, predominant
        region, predominant collection method and achieved margin of error
        for a provider. Defaults to year 2026 (latest data).
        Values are None where the regulator records none.
        """
        self._ensure_connection()
        if not self._connection:
            return {}

        query = """
        SELECT landlord_type, size_band, region, collection_method, margin_of_error
        FROM provider_metadata
        WHERE provider_code = ? AND dataset_type = ? AND year = ?
        """
        try:
            row = self._connection.execute(query, [provider_code, dataset_type, year]).fetchone()
            if row:
                return {'landlord_type': row[0], 'size_band': row[1], 'region': row[2],
                        'collection_method': row[3], 'margin_of_error': row[4]}
            return {}
        except Exception as e:
            self._log_error(f"Error fetching provider metadata: {str(e)}")
            return {}

    def get_peer_filter_options(self, dataset_type: str, year: int = 2026) -> Dict[str, List[Dict]]:
        """
        Get the size bands and regions available within a dataset, with the
        number of providers that have scores in each. Defaults to year 2026
        (latest data). Size bands are ordered smallest to largest; regions
        alphabetically with 'Mixed' last.
        """
        self._ensure_connection()
        empty = {'size_bands': [], 'regions': []}
        if not self._connection:
            return empty

        query = """
        SELECT pm.{column} AS value, COUNT(DISTINCT pm.provider_code) AS provider_count
        FROM provider_metadata pm
        WHERE pm.dataset_type = ? AND pm.year = ? AND pm.{column} IS NOT NULL
            AND pm.provider_code IN (
                SELECT provider_code FROM raw_scores
                WHERE dataset_type = ? AND year = ? AND score IS NOT NULL
            )
        GROUP BY pm.{column}
        """
        params = [dataset_type, year, dataset_type, year]
        try:
            bands = self._connection.execute(query.format(column='size_band'), params).fetchall()
            regions = self._connection.execute(query.format(column='region'), params).fetchall()
        except Exception as e:
            self._log_error(f"Error fetching peer filter options: {str(e)}")
            return empty

        band_order = {band: i for i, band in enumerate(SIZE_BAND_ORDER)}
        bands = sorted(bands, key=lambda r: (band_order.get(r[0], len(band_order)), r[0]))
        regions = sorted(regions, key=lambda r: (r[0] == 'Mixed', r[0]))
        return {
            'size_bands': [{'value': v, 'provider_count': int(n)} for v, n in bands],
            'regions': [{'value': v, 'provider_count': int(n)} for v, n in regions],
        }

    def get_peer_group_scores(self, dataset_type: str, year: int = 2026,
                              size_band: Optional[str] = None, region: Optional[str] = None,
                              include_provider_codes: Optional[List[str]] = None) -> pd.DataFrame:
        """
        Get long-format scores (provider_code, tp_measure, score) for every
        provider in a peer group: the whole dataset, or the subset matching
        size_band / region. Defaults to year 2026 (latest data).
        """
        self._ensure_connection()
        if not self._connection:
            return pd.DataFrame()

        query = """
        SELECT provider_code, tp_measure, score
        FROM raw_scores
        WHERE dataset_type = ? AND year = ? AND score IS NOT NULL
        """
        peer_clause, peer_params = self._peer_group_clause(
            dataset_type, year, size_band, region, include_provider_codes)
        try:
            return self._connection.execute(query + peer_clause, [dataset_type, year] + peer_params).df()
        except Exception as e:
            self._log_error(f"Error fetching peer group scores: {str(e)}")
            return pd.DataFrame()

    def get_applicable_measures(self, dataset_type: str) -> List[str]:
        """
        Get the list of applicable TP measures for a dataset type
        LCHO doesn't have TP02-TP04 (repairs metrics)
        """
        if dataset_type == 'LCHO':
            return [tp for tp in self.tp_codes if tp not in LCHO_EXCLUDED]
        else:
            return self.tp_codes

    def load_default_data(self, provider_code: str, provider_name: str, year: int = 2026) -> Optional[pd.DataFrame]:
        """
        Load data for a specific provider with automatic dataset detection

        Args:
            provider_code: Code for the selected provider
            provider_name: Name of the selected provider
            year: Year of results to load. Defaults to year 2026 (latest data)
        Returns:
            A DataFrame containing a summary of the selected provider
        """
        self._ensure_connection()
        if not self._connection:
            return None

        # Get provider's dataset type
        dataset_type = self.get_provider_dataset_type(provider_name)
        if not dataset_type:
            self._log_error(f"Provider {provider_code} not found in database")
            return None

        # Get provider summary data for the specific dataset and year
        query = """
        SELECT *
        FROM provider_summary
        WHERE provider_code = ? AND dataset_type = ? AND year = ?
        """

        try:
            result = self._connection.execute(query, [provider_code, dataset_type, year]).df()
            if not result.empty:
                # Add metadata
                result['loaded_dataset'] = dataset_type
                result['applicable_measures'] = [self.get_applicable_measures(dataset_type)]

                return result
            return None
        except Exception as e:
            _report_internal_error("loading provider data", e)
            return None

    def close(self):
        """Close the database connection safely"""
        if self._connection:
            try:
                self._connection.close()
            except Exception as e:
                _report_internal_error("closing database connection", e)
            finally:
                self._connection = None


    def get_measure_statistics(self, tp_measure: str, dataset_type: Optional[str] = None, year: int = 2026,
                               size_band: Optional[str] = None, region: Optional[str] = None,
                               include_provider_codes: Optional[List[str]] = None) -> Optional[Dict]:
        """
        Get statistical summary for a specific measure
        Optionally filtered by dataset type, and within it by size band / region
        Defaults to year 2026 (latest data)
        """
        self._ensure_connection()
        if not self._connection:
            return None

        if dataset_type:
            query = """
            SELECT 
                AVG(score) as mean_score,
                MEDIAN(score) as median_score,
                STDDEV(score) as std_dev,
                MIN(score) as min_score,
                MAX(score) as max_score,
                COUNT(*) as sample_size
            FROM raw_scores
            WHERE tp_measure = ? AND dataset_type = ? AND year = ? AND score IS NOT NULL
            """
            params = [tp_measure, dataset_type, year]
            peer_clause, peer_params = self._peer_group_clause(
                dataset_type, year, size_band, region, include_provider_codes)
            query += peer_clause
            params += peer_params
        else:
            query = """
            SELECT 
                AVG(score) as mean_score,
                MEDIAN(score) as median_score,
                STDDEV(score) as std_dev,
                MIN(score) as min_score,
                MAX(score) as max_score,
                COUNT(*) as sample_size
            FROM raw_scores
            WHERE tp_measure = ? AND year = ? AND score IS NOT NULL
            """
            params = [tp_measure, year]

        try:
            result = self._connection.execute(query, params).fetchone()
            if result:
                return {
                    'mean_score': result[0] if result[0] is not None else 0,
                    'median_score': result[1] if result[1] is not None else 0,
                    'std_dev': result[2] if result[2] is not None else 0,
                    'min_score': result[3] if result[3] is not None else 0,
                    'max_score': result[4] if result[4] is not None else 0,
                    'sample_size': result[5] if result[5] is not None else 0
                }
            return None
        except Exception as e:
            self._log_error(f"Error fetching measure statistics: {str(e)}")
            return None
