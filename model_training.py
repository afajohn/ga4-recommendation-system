"""
Model Training Script for GA4 Recommendation System
Trains a matrix factorization model using BigQuery ML
"""

from utils.bigquery_client import BigQueryClient
from typing import Dict, Any, Optional


class ModelTraining:
    """Handles model training using BigQuery ML"""
    
    def __init__(self, config: Dict[str, Any], bq_client: BigQueryClient):
        """
        Initialize model training
        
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
    
    def train_model(self, num_factors: int = 10, max_iterations: int = 20, use_reservation: bool = False) -> None:
        """
        Train a recommendation model using BigQuery ML or SQL-based approach
        
        Args:
            num_factors: Number of latent factors (default: 10) - only used for ML model
            max_iterations: Maximum training iterations (default: 20) - only used for ML model
            use_reservation: If True, use Matrix Factorization ML model (requires reservation)
                           If False, use SQL-based collaborative filtering (works with on-demand)
        """
        if use_reservation:
            # Matrix Factorization requires BigQuery reservation
            print(f"Training ML model (requires reservation): {self.model_name}")
            print(f"  Factors: {num_factors}, Max Iterations: {max_iterations}")
            
            query = f"""
            CREATE OR REPLACE MODEL `{self.project_id}.{self.dataset_id}.{self.model_name}`
            OPTIONS(
                MODEL_TYPE='MATRIX_FACTORIZATION',
                USER_COL='user_pseudo_id',
                ITEM_COL='page_url',
                RATING_COL='weighted_score',
                NUM_FACTORS={num_factors},
                MAX_ITERATIONS={max_iterations},
                L2_REG=0.1,
                FEEDBACK_TYPE='IMPLICIT'
            )
            AS
            SELECT
                user_pseudo_id,
                page_url,
                weighted_score
            FROM `{self.project_id}.{self.dataset_id}.{self.user_item_table}`
            """
            
            print("Executing model training query (this may take several minutes)...")
            job = self.bq_client.execute_query(query)
            print(f"✓ Model training completed: {self.model_name}")
            self.evaluate_model()
        else:
            # SQL-based collaborative filtering (no ML model needed)
            print(f"Creating recommendation model using SQL-based collaborative filtering")
            print("  (This works with on-demand pricing, no reservation required)")
            
            # Create a similarity/preference table instead of ML model
            query = f"""
            CREATE OR REPLACE TABLE `{self.project_id}.{self.dataset_id}.{self.model_name}_similarity` AS
            WITH user_url_scores AS (
                SELECT
                    user_pseudo_id,
                    page_url,
                    weighted_score,
                    engaged_sessions,
                    total_sessions,
                    engagement_rate
                FROM `{self.project_id}.{self.dataset_id}.{self.user_item_table}`
            ),
            -- Calculate URL popularity scores
            url_popularity AS (
                SELECT
                    page_url,
                    COUNT(DISTINCT user_pseudo_id) as user_count,
                    SUM(weighted_score) as total_score,
                    AVG(engagement_rate) as avg_engagement_rate,
                    SUM(engaged_sessions) as total_engaged_sessions
                FROM user_url_scores
                GROUP BY page_url
            ),
            -- Calculate user preferences
            user_preferences AS (
                SELECT
                    user_pseudo_id,
                    page_url,
                    weighted_score,
                    engaged_sessions,
                    engagement_rate,
                    ROW_NUMBER() OVER (PARTITION BY user_pseudo_id ORDER BY weighted_score DESC) as user_rank
                FROM user_url_scores
            )
            SELECT
                up.user_pseudo_id,
                up.page_url,
                up.weighted_score as user_score,
                up.engaged_sessions,
                up.engagement_rate,
                up.user_rank,
                url_p.user_count as url_popularity,
                url_p.total_score as url_total_score,
                url_p.avg_engagement_rate as url_avg_engagement,
                url_p.total_engaged_sessions as url_total_engaged,
                -- Combined recommendation score
                (up.weighted_score * 0.6 + (url_p.total_score / NULLIF(url_p.user_count, 0)) * 0.4) as recommendation_score
            FROM user_preferences up
            LEFT JOIN url_popularity url_p ON up.page_url = url_p.page_url
            """
            
            print("Executing SQL-based recommendation model creation...")
            job = self.bq_client.execute_query(query)
            print(f"✓ Recommendation similarity table created: {self.model_name}_similarity")
            print("  (This table will be used for generating recommendations)")
    
    def evaluate_model(self) -> Optional[Dict[str, Any]]:
        """
        Evaluate the trained model and display metrics
        
        Returns:
            Dictionary containing evaluation metrics
        """
        print("\nEvaluating model performance...")
        
        eval_query = f"""
        SELECT
            *
        FROM ML.EVALUATE(MODEL `{self.project_id}.{self.dataset_id}.{self.model_name}`)
        """
        
        try:
            eval_results = self.bq_client.get_query_results(eval_query)
            if eval_results:
                metrics = eval_results[0]
                print("\nModel Evaluation Metrics:")
                for key, value in metrics.items():
                    if value is not None:
                        print(f"  {key}: {value:.6f}" if isinstance(value, float) else f"  {key}: {value}")
                return metrics
        except Exception as e:
            print(f"  Note: Evaluation metrics not available: {str(e)}")
            return None
    
    def get_model_info(self) -> Optional[Dict[str, Any]]:
        """
        Get information about the trained model
        
        Returns:
            Dictionary containing model information
        """
        info_query = f"""
        SELECT
            *
        FROM ML.INFORMATION_SCHEMA.MODELS
        WHERE model_name = '{self.model_name}'
        AND model_schema = '{self.dataset_id}'
        """
        
        try:
            info = self.bq_client.get_query_results(info_query)
            return info[0] if info else None
        except Exception as e:
            print(f"Error retrieving model info: {str(e)}")
            return None

