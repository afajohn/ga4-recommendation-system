"""
Recommendation Generation Script for GA4 Recommendation System
Generates personalized recommendations using trained BigQuery ML model
"""

from utils.bigquery_client import BigQueryClient
from typing import Dict, Any, List, Optional
import pandas as pd


class RecommendationGenerator:
    """Handles recommendation generation using trained model"""
    
    def __init__(self, config: Dict[str, Any], bq_client: BigQueryClient):
        """
        Initialize recommendation generator
        
        Args:
            config: Configuration dictionary
            bq_client: BigQueryClient instance
        """
        self.config = config
        self.bq_client = bq_client
        self.project_id = config["PROJECT_ID"]
        self.dataset_id = config["DATASET_ID"]
        self.model_name = config["MODEL_NAME"]
        self.user_item_table = config["USER_ITEM_TABLE"]
        self.recommendations_table = config["RECOMMENDATIONS_TABLE"]
        self.top_n = config.get("TOP_N_RECOMMENDATIONS", 10)
    
    def generate_recommendations(self, user_ids: Optional[List[str]] = None, limit: int = None, use_ml_model: bool = False) -> pd.DataFrame:
        """
        Generate recommendations for users
        
        Args:
            user_ids: List of specific user IDs to generate recommendations for (None = all users)
            limit: Limit number of users to process (None = all)
            use_ml_model: If True, use ML.RECOMMEND (requires ML model with reservation)
                         If False, use SQL-based collaborative filtering (works with on-demand)
            
        Returns:
            DataFrame containing recommendations
        """
        if limit is None:
            limit = self.top_n
        
        print(f"Generating recommendations (top {limit} per user)...")
        if use_ml_model:
            print("  Using ML.RECOMMEND (requires BigQuery reservation)")
        else:
            print("  Using SQL-based collaborative filtering (on-demand compatible)")
        
        # Build user filter
        user_filter = ""
        if user_ids:
            user_ids_str = "', '".join(user_ids)
            user_filter = f"AND user_pseudo_id IN ('{user_ids_str}')"
        
        if use_ml_model:
            # Use ML.RECOMMEND (requires reservation)
            recommendations_query = f"""
            WITH user_list AS (
                SELECT DISTINCT user_pseudo_id
                FROM `{self.project_id}.{self.dataset_id}.{self.user_item_table}`
                WHERE 1=1 {user_filter}
                LIMIT 1000
            )
            SELECT
                user_pseudo_id,
                page_url,
                predicted_rating,
                ROW_NUMBER() OVER (PARTITION BY user_pseudo_id ORDER BY predicted_rating DESC) as rank
            FROM ML.RECOMMEND(MODEL `{self.project_id}.{self.dataset_id}.{self.model_name}`,
                (SELECT user_pseudo_id FROM user_list))
            """
        else:
            # Use SQL-based collaborative filtering
            recommendations_query = f"""
            WITH user_list AS (
                SELECT DISTINCT user_pseudo_id
                FROM `{self.project_id}.{self.dataset_id}.{self.user_item_table}`
                WHERE 1=1 {user_filter}
                LIMIT 1000
            ),
            -- Get similarity scores for recommendations
            similarity_scores AS (
                SELECT
                    user_pseudo_id,
                    page_url,
                    recommendation_score as predicted_rating
                FROM `{self.project_id}.{self.dataset_id}.{self.model_name}_similarity`
                WHERE user_pseudo_id IN (SELECT user_pseudo_id FROM user_list)
            )
            SELECT
                user_pseudo_id,
                page_url,
                predicted_rating,
                ROW_NUMBER() OVER (
                    PARTITION BY user_pseudo_id 
                    ORDER BY predicted_rating DESC
                ) as rank
            FROM similarity_scores
            """
        
        # SQL query to generate recommendations
        query = f"""
        CREATE OR REPLACE TABLE `{self.project_id}.{self.dataset_id}.{self.recommendations_table}` AS
        WITH recommendations_raw AS (
            {recommendations_query}
        ),
        recommendations_with_details AS (
            SELECT
                r.user_pseudo_id,
                r.page_url,
                u.page_title,
                u.engaged_sessions,
                u.total_sessions,
                u.total_revenue,
                u.user_type,
                u.engagement_rate,
                r.predicted_rating,
                r.rank
            FROM recommendations_raw r
            LEFT JOIN (
                SELECT DISTINCT 
                    user_pseudo_id,
                    page_url,
                    page_title,
                    engaged_sessions,
                    total_sessions,
                    total_revenue,
                    user_type,
                    engagement_rate
                FROM `{self.project_id}.{self.dataset_id}.{self.user_item_table}`
            ) u ON r.user_pseudo_id = u.user_pseudo_id AND r.page_url = u.page_url
            WHERE r.rank <= {limit}
        )
        SELECT
            user_pseudo_id,
            page_url,
            page_title,
            engaged_sessions,
            total_sessions,
            total_revenue,
            user_type,
            engagement_rate,
            predicted_rating,
            rank
        FROM recommendations_with_details
        ORDER BY user_pseudo_id, rank
        """
        
        print("Executing recommendation generation query...")
        self.bq_client.execute_query(query)
        print(f"✓ Recommendations table created: {self.recommendations_table}")
        
        # Fetch results as DataFrame
        fetch_query = f"""
        SELECT *
        FROM `{self.project_id}.{self.dataset_id}.{self.recommendations_table}`
        ORDER BY user_pseudo_id, rank
        """
        
        results = self.bq_client.get_query_results(fetch_query)
        df = pd.DataFrame(results)
        
        print(f"✓ Generated {len(df)} recommendations for {df['user_pseudo_id'].nunique()} users")
        
        return df
    
    def get_user_recommendations(self, user_id: str, top_n: int = None) -> pd.DataFrame:
        """
        Get recommendations for a specific user
        
        Args:
            user_id: User pseudo ID
            top_n: Number of recommendations to return (default: self.top_n)
            
        Returns:
            DataFrame containing recommendations for the user
        """
        if top_n is None:
            top_n = self.top_n
        
        query = f"""
        SELECT
            page_url,
            page_title,
            engaged_sessions,
            total_sessions,
            total_revenue,
            user_type,
            engagement_rate,
            predicted_rating,
            rank
        FROM `{self.project_id}.{self.dataset_id}.{self.recommendations_table}`
        WHERE user_pseudo_id = '{user_id}'
        ORDER BY rank
        LIMIT {top_n}
        """
        
        results = self.bq_client.get_query_results(query)
        return pd.DataFrame(results)
    
    def get_recommendation_stats(self) -> Dict[str, Any]:
        """
        Get statistics about generated recommendations
        
        Returns:
            Dictionary containing recommendation statistics
        """
        query = f"""
        SELECT
            COUNT(DISTINCT user_pseudo_id) as users_with_recommendations,
            COUNT(DISTINCT page_url) as unique_urls_recommended,
            COUNT(*) as total_recommendations,
            AVG(predicted_rating) as avg_predicted_rating,
            MIN(predicted_rating) as min_predicted_rating,
            MAX(predicted_rating) as max_predicted_rating,
            AVG(rank) as avg_rank,
            SUM(total_revenue) as total_recommended_revenue,
            SUM(engaged_sessions) as total_engaged_sessions
        FROM `{self.project_id}.{self.dataset_id}.{self.recommendations_table}`
        """
        
        results = self.bq_client.get_query_results(query)
        return results[0] if results else {}

