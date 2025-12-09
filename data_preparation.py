"""
Data Preparation Script for GA4 Recommendation System
Transforms raw GA4 event data into user-URL interactions with engaged sessions,
user type, and revenue metrics
"""

import json
from datetime import datetime, timedelta
from utils.bigquery_client import BigQueryClient
from typing import Dict, Any


class DataPreparation:
    """Handles data preparation for recommendation system"""
    
    def __init__(self, config: Dict[str, Any], bq_client: BigQueryClient):
        """
        Initialize data preparation
        
        Args:
            config: Configuration dictionary
            bq_client: BigQueryClient instance
        """
        self.config = config
        self.bq_client = bq_client
        self.project_id = config["PROJECT_ID"]
        self.dataset_id = config["DATASET_ID"]
        self.ga4_table_prefix = config["GA4_TABLE_PREFIX"]
        self.user_item_table = config["USER_ITEM_TABLE"]  # Note: Still using this config key for backward compatibility
        self.min_user_interactions = config.get("MIN_INTERACTIONS_PER_USER", 1)  # Lowered default to 1
        self.min_item_interactions = config.get("MIN_INTERACTIONS_PER_ITEM", 1)  # Lowered default to 1
        self.date_range_days = config.get("DATE_RANGE_DAYS", 90)
    
    def prepare_user_url_interactions(self, start_date: str = None, end_date: str = None) -> None:
        """
        Create user-URL interaction table from GA4 events with engaged sessions,
        user type, and revenue metrics
        
        Args:
            start_date: Start date in YYYY-MM-DD format (default: date_range_days ago)
            end_date: End date in YYYY-MM-DD format (default: today)
        """
        if not start_date:
            start_date = (datetime.now() - timedelta(days=self.date_range_days)).strftime("%Y-%m-%d")
        if not end_date:
            end_date = datetime.now().strftime("%Y-%m-%d")
        
        print(f"Preparing user-URL interactions from {start_date} to {end_date}")
        
        # First, check if GA4 tables exist and have data
        start_suffix = start_date.replace("-", "")
        end_suffix = end_date.replace("-", "")
        
        check_tables_query = f"""
        SELECT
            _TABLE_SUFFIX as table_suffix,
            COUNT(*) as event_count,
            COUNT(DISTINCT user_pseudo_id) as unique_users,
            COUNTIF(event_name = 'page_view') as page_views,
            COUNTIF((SELECT value.string_value FROM UNNEST(event_params) WHERE key = 'page_location') IS NOT NULL) as events_with_url
        FROM `{self.project_id}.{self.dataset_id}.{self.ga4_table_prefix}*`
        WHERE _TABLE_SUFFIX BETWEEN '{start_suffix}' AND '{end_suffix}'
        GROUP BY _TABLE_SUFFIX
        ORDER BY _TABLE_SUFFIX DESC
        LIMIT 5
        """
        
        try:
            table_info = self.bq_client.get_query_results(check_tables_query)
            if table_info:
                print(f"\nFound {len(table_info)} GA4 event tables in date range:")
                total_events = 0
                total_pageviews = 0
                total_with_url = 0
                for table in table_info:
                    print(f"  {table['table_suffix']}: {table['event_count']:,} events ({table['page_views']:,} page views, {table['events_with_url']:,} with URLs)")
                    total_events += table['event_count']
                    total_pageviews += table['page_views']
                    total_with_url += table['events_with_url']
                print(f"\n  Total events: {total_events:,}")
                print(f"  Total page views: {total_pageviews:,}")
                print(f"  Events with URLs: {total_with_url:,}")
            else:
                print(f"\n⚠ Warning: No GA4 event tables found in date range {start_date} to {end_date}")
                print(f"  Looking for tables matching: {self.ga4_table_prefix}*")
                print(f"  With suffix between: {start_suffix} and {end_suffix}")
        except Exception as e:
            print(f"\n⚠ Warning: Could not check GA4 tables: {e}")
            print("  Continuing with data preparation query...")
        
        # SQL query to extract user-URL interactions with engaged sessions, user type, and revenue
        # Simplified to focus on: user_pseudo_id, URLs, views, engaged sessions, user type, revenue
        query = f"""
        CREATE OR REPLACE TABLE `{self.project_id}.{self.dataset_id}.{self.user_item_table}` AS
        WITH events_with_url AS (
            SELECT
                user_pseudo_id,
                (SELECT value.string_value FROM UNNEST(event_params) WHERE key = 'page_location') as page_url,
                (SELECT value.string_value FROM UNNEST(event_params) WHERE key = 'page_title') as page_title,
                event_name,
                TIMESTAMP_MICROS(event_timestamp) as event_datetime,
                event_timestamp,
                COALESCE(
                    (SELECT value.string_value FROM UNNEST(event_params) WHERE key = 'ga_session_id'),
                    CONCAT(user_pseudo_id, '_', CAST(event_timestamp AS STRING))
                ) as session_id,
                -- Extract revenue from ecommerce or event_params
                COALESCE(
                    ecommerce.purchase_revenue,
                    ecommerce.purchase_revenue_in_usd,
                    (SELECT value.double_value FROM UNNEST(event_params) WHERE key = 'value'),
                    0
                ) as revenue,
                -- Check if this is user's first session (session_number = 1 means new user)
                (SELECT value.int_value FROM UNNEST(event_params) WHERE key = 'ga_session_number') as session_number,
                -- Check for engagement indicators
                (SELECT value.int_value FROM UNNEST(event_params) WHERE key = 'engagement_time_msec') as engagement_time_msec,
                -- Check if event indicates engagement
                CASE 
                    WHEN (SELECT value.int_value FROM UNNEST(event_params) WHERE key = 'engagement_time_msec') > 10000 THEN 1
                    WHEN event_name IN ('purchase', 'sign_up', 'generate_lead', 'add_to_cart', 'file_download') THEN 1
                    WHEN (SELECT value.int_value FROM UNNEST(event_params) WHERE key = 'scroll_depth') >= 90 THEN 1
                    WHEN event_name = 'page_view' AND (SELECT value.int_value FROM UNNEST(event_params) WHERE key = 'engagement_time_msec') IS NOT NULL THEN 1
                    ELSE 0
                END as is_engaged_event
            FROM
                `{self.project_id}.{self.dataset_id}.{self.ga4_table_prefix}*`
            WHERE
                _TABLE_SUFFIX BETWEEN '{start_suffix}' AND '{end_suffix}'
                AND user_pseudo_id IS NOT NULL
                AND (SELECT value.string_value FROM UNNEST(event_params) WHERE key = 'page_location') IS NOT NULL
        ),
        -- Aggregate by user, URL, and session
        user_url_sessions AS (
            SELECT
                user_pseudo_id,
                page_url,
                COALESCE(MAX(page_title), '') as page_title,
                session_id,
                -- Session is engaged if any event in the session was engaged
                MAX(is_engaged_event) > 0 as is_engaged_session,
                SUM(revenue) as session_revenue,
                MIN(session_number) as first_session_number,
                COUNT(*) as views_in_session,
                MIN(event_datetime) as first_event_datetime,
                MAX(event_datetime) as last_event_datetime
            FROM events_with_url
            WHERE page_url IS NOT NULL 
                AND session_id IS NOT NULL
            GROUP BY
                user_pseudo_id,
                page_url,
                session_id
        ),
        -- Aggregate by user and URL (across all sessions)
        user_url_aggregated AS (
            SELECT
                user_pseudo_id,
                page_url,
                MAX(page_title) as page_title,
                COUNT(DISTINCT session_id) as total_sessions,
                COUNTIF(is_engaged_session) as engaged_sessions,
                SUM(session_revenue) as total_revenue,
                MIN(first_session_number) as first_session,
                SUM(views_in_session) as total_views,
                MIN(first_event_datetime) as first_visit_datetime,
                MAX(last_event_datetime) as last_visit_datetime
            FROM user_url_sessions
            GROUP BY
                user_pseudo_id,
                page_url
        ),
        -- Calculate user-level and URL-level stats for filtering
        user_stats AS (
            SELECT
                user_pseudo_id,
                SUM(total_sessions) as total_user_sessions,
                SUM(engaged_sessions) as total_user_engaged_sessions,
                SUM(total_views) as total_user_views
            FROM user_url_aggregated
            GROUP BY user_pseudo_id
        ),
        url_stats AS (
            SELECT
                page_url,
                SUM(total_sessions) as total_url_sessions,
                SUM(engaged_sessions) as total_url_engaged_sessions,
                SUM(total_views) as total_url_views
            FROM user_url_aggregated
            GROUP BY page_url
        ),
        -- Add user type, engagement rate, and filter
        user_url_with_metrics AS (
            SELECT
                uua.user_pseudo_id,
                uua.page_url,
                uua.page_title,
                uua.total_sessions,
                uua.engaged_sessions,
                uua.total_revenue,
                uua.total_views,
                uua.first_visit_datetime,
                uua.last_visit_datetime,
                -- User type: 'new' if first_session = 1, otherwise 'active' (returning)
                CASE 
                    WHEN uua.first_session = 1 THEN 'new'
                    ELSE 'active'
                END as user_type,
                -- Engagement rate
                SAFE_DIVIDE(uua.engaged_sessions, uua.total_sessions) as engagement_rate,
                -- Weighted score based on engaged sessions, views, and revenue
                (uua.engaged_sessions * 2 + uua.total_views * 0.1 + SAFE_DIVIDE(uua.total_revenue, 10)) as weighted_score,
                us.total_user_sessions,
                us.total_user_engaged_sessions,
                us.total_user_views,
                url_s.total_url_sessions,
                url_s.total_url_engaged_sessions,
                url_s.total_url_views
            FROM user_url_aggregated uua
            LEFT JOIN user_stats us ON uua.user_pseudo_id = us.user_pseudo_id
            LEFT JOIN url_stats url_s ON uua.page_url = url_s.page_url
            WHERE uua.total_sessions > 0
                AND (us.total_user_sessions IS NULL OR us.total_user_sessions >= {self.min_user_interactions})
                AND (url_s.total_url_sessions IS NULL OR url_s.total_url_sessions >= {self.min_item_interactions})
        )
        SELECT
            user_pseudo_id,
            page_url,
            page_title,
            total_sessions,
            engaged_sessions,
            total_views,
            total_revenue,
            user_type,
            engagement_rate,
            first_visit_datetime,
            last_visit_datetime,
            weighted_score,
            total_user_sessions,
            total_user_engaged_sessions,
            total_user_views,
            total_url_sessions,
            total_url_engaged_sessions,
            total_url_views
        FROM user_url_with_metrics
        ORDER BY
            user_pseudo_id,
            engaged_sessions DESC,
            total_views DESC
        """
        
        print("Executing data preparation query...")
        print(f"  Using minimum thresholds: {self.min_user_interactions} sessions per user, {self.min_item_interactions} sessions per URL")
        
        # First, let's check if we have any data before filtering
        debug_query = f"""
        SELECT
            COUNT(DISTINCT user_pseudo_id) as total_users_raw,
            COUNT(DISTINCT (SELECT value.string_value FROM UNNEST(event_params) WHERE key = 'page_location')) as total_urls_raw,
            COUNT(*) as total_events_raw
        FROM `{self.project_id}.{self.dataset_id}.{self.ga4_table_prefix}*`
        WHERE
            _TABLE_SUFFIX BETWEEN '{start_suffix}' AND '{end_suffix}'
            AND user_pseudo_id IS NOT NULL
            AND (SELECT value.string_value FROM UNNEST(event_params) WHERE key = 'page_location') IS NOT NULL
        """
        
        try:
            debug_stats = self.bq_client.get_query_results(debug_query)
            if debug_stats and debug_stats[0]:
                print(f"\n  Raw data before processing:")
                print(f"    Users: {debug_stats[0].get('total_users_raw', 0):,}")
                print(f"    URLs: {debug_stats[0].get('total_urls_raw', 0):,}")
                print(f"    Events: {debug_stats[0].get('total_events_raw', 0):,}")
        except Exception as e:
            print(f"  Warning: Could not get debug stats: {e}")
        
        # Validate query doesn't have obvious syntax errors
        if 'f.user_pseudo_id' in query or 'f.engaged_sessions' in query or 'f.total_views' in query:
            print("\n⚠ Warning: Query contains invalid alias references. Fixing...")
            query = query.replace('f.user_pseudo_id', 'user_pseudo_id')
            query = query.replace('f.engaged_sessions', 'engaged_sessions')
            query = query.replace('f.total_views', 'total_views')
        
        try:
            self.bq_client.execute_query(query)
            print(f"✓ User-URL interactions table created: {self.user_item_table}")
        except Exception as e:
            error_msg = str(e)
            print(f"\n❌ Error executing query: {error_msg}")
            if "Unrecognized name: f" in error_msg:
                print("\n⚠ This error suggests the query has an invalid alias 'f'.")
                print("  The fix has been applied. Please:")
                print("  1. Save the file (Ctrl+S)")
                print("  2. Restart Python/terminal")
                print("  3. Run again")
            print("\nTroubleshooting:")
            print("  1. Check if the query syntax is correct")
            print("  2. Verify BigQuery permissions")
            print("  3. Check if the date range has data")
            raise
        
        # First, check if table has any rows
        print("\n  Verifying table contents...")
        try:
            row_count_query = f"""
            SELECT COUNT(*) as row_count
            FROM `{self.project_id}.{self.dataset_id}.{self.user_item_table}`
            """
            row_count_result = self.bq_client.get_query_results(row_count_query)
            if row_count_result and row_count_result[0]:
                row_count = row_count_result[0].get('row_count', 0)
                print(f"    Rows in final table: {row_count:,}")
                
                if row_count == 0:
                    print("\n⚠ Warning: Table was created but contains no rows.")
                    print("  This might be due to:")
                    print("    - Filtering thresholds too high (try lowering MIN_INTERACTIONS_PER_USER/ITEM)")
                    print("    - Session grouping issues")
                    print("    - Data not meeting engagement criteria")
                    return None
        except Exception as e:
            print(f"    Warning: Could not verify table contents: {e}")
        
        # Get statistics
        stats_query = f"""
        SELECT
            COUNT(DISTINCT user_pseudo_id) as total_users,
            COUNT(DISTINCT page_url) as total_urls,
            COUNT(*) as total_interactions,
            SUM(total_sessions) as total_sessions,
            SUM(engaged_sessions) as total_engaged_sessions,
            SUM(total_views) as total_views,
            SUM(total_revenue) as total_revenue,
            AVG(engagement_rate) as avg_engagement_rate,
            COUNTIF(user_type = 'new') as new_user_interactions,
            COUNTIF(user_type = 'active') as active_user_interactions,
            COUNT(DISTINCT CASE WHEN user_type = 'new' THEN user_pseudo_id END) as new_users,
            COUNT(DISTINCT CASE WHEN user_type = 'active' THEN user_pseudo_id END) as active_users,
            SUM(weighted_score) as total_weighted_score
        FROM `{self.project_id}.{self.dataset_id}.{self.user_item_table}`
        """
        
        stats = self.bq_client.get_query_results(stats_query)
        if stats and stats[0]:
            stat = stats[0]
            print("\nData Preparation Statistics:")
            print(f"  Total Users: {stat.get('total_users', 0) or 0:,}")
            print(f"    - New Users: {stat.get('new_users', 0) or 0:,}")
            print(f"    - Active Users: {stat.get('active_users', 0) or 0:,}")
            print(f"  Total URLs: {stat.get('total_urls', 0) or 0:,}")
            print(f"  Total User-URL Interactions: {stat.get('total_interactions', 0) or 0:,}")
            print(f"  Total Sessions: {stat.get('total_sessions', 0) or 0:,}")
            print(f"  Total Engaged Sessions: {stat.get('total_engaged_sessions', 0) or 0:,}")
            print(f"  Total Views: {stat.get('total_views', 0) or 0:,}")
            print(f"  Total Revenue: ${stat.get('total_revenue', 0) or 0:,.2f}")
            
            avg_engagement = stat.get('avg_engagement_rate')
            if avg_engagement is not None:
                print(f"  Avg Engagement Rate: {avg_engagement:.2%}")
            else:
                print(f"  Avg Engagement Rate: 0.00%")
            
            new_interactions = stat.get('new_user_interactions', 0) or 0
            active_interactions = stat.get('active_user_interactions', 0) or 0
            print(f"  New User Interactions: {new_interactions:,}")
            print(f"  Active User Interactions: {active_interactions:,}")
            
            weighted_score = stat.get('total_weighted_score')
            if weighted_score is not None:
                print(f"  Total Weighted Score: {weighted_score:.2f}")
            else:
                print(f"  Total Weighted Score: 0.00")
        else:
            print("\n⚠ Warning: No data found in the specified date range.")
            print("  Please check:")
            print("    - GA4 data export is enabled")
            print("    - Date range contains data")
            print("    - Events contain page_location parameter")
            print("    - User_pseudo_id is present in events")
            return None
        
        return stats[0] if stats else None

