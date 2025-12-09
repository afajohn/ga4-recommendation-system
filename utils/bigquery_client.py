"""
BigQuery client utility for GA4 Recommendation System
Handles authentication and provides helper methods for BigQuery operations
"""

from google.cloud import bigquery
from google.oauth2 import service_account
import json
import os
from typing import Optional, Dict, Any


class BigQueryClient:
    """Wrapper class for BigQuery operations"""
    
    def __init__(self, project_id: str, service_account_path: Optional[str] = None):
        """
        Initialize BigQuery client
        
        Args:
            project_id: GCP project ID
            service_account_path: Path to service account JSON file (optional if using default credentials)
        """
        self.project_id = project_id
        
        if service_account_path and os.path.exists(service_account_path):
            credentials = service_account.Credentials.from_service_account_file(
                service_account_path,
                scopes=["https://www.googleapis.com/auth/bigquery"]
            )
            self.client = bigquery.Client(project=project_id, credentials=credentials)
        else:
            # Use default credentials (e.g., from environment variable)
            self.client = bigquery.Client(project=project_id)
    
    def execute_query(self, query: str, job_config: Optional[bigquery.QueryJobConfig] = None) -> bigquery.QueryJob:
        """
        Execute a SQL query in BigQuery
        
        Args:
            query: SQL query string
            job_config: Optional QueryJobConfig for query settings
            
        Returns:
            QueryJob object
        """
        job = self.client.query(query, job_config=job_config)
        job.result()  # Wait for job to complete
        return job
    
    def get_query_results(self, query: str) -> list:
        """
        Execute query and return results as list of dictionaries
        
        Args:
            query: SQL query string
            
        Returns:
            List of dictionaries containing query results
        """
        query_job = self.client.query(query)
        results = query_job.result()
        return [dict(row) for row in results]
    
    def table_exists(self, dataset_id: str, table_id: str) -> bool:
        """
        Check if a table exists in BigQuery
        
        Args:
            dataset_id: BigQuery dataset ID
            table_id: BigQuery table ID
            
        Returns:
            True if table exists, False otherwise
        """
        try:
            table_ref = self.client.dataset(dataset_id).table(table_id)
            self.client.get_table(table_ref)
            return True
        except Exception:
            return False
    
    def create_dataset_if_not_exists(self, dataset_id: str, location: str = "US") -> None:
        """
        Create a BigQuery dataset if it doesn't exist
        
        Args:
            dataset_id: BigQuery dataset ID (should not include project ID)
            location: Dataset location (default: US)
        """
        # Validate dataset ID format (should not contain dots)
        if '.' in dataset_id:
            raise ValueError(
                f"Invalid dataset ID: '{dataset_id}'. "
                f"Dataset IDs must not contain dots. "
                f"Use only the dataset name (e.g., 'analytics_299583942'), "
                f"not 'project.dataset'. The project ID is already specified separately."
            )
        
        dataset_ref = self.client.dataset(dataset_id)
        try:
            self.client.get_dataset(dataset_ref)
            print(f"✓ Dataset '{dataset_id}' already exists")
        except Exception as e:
            # Dataset doesn't exist, create it
            try:
                dataset = bigquery.Dataset(dataset_ref)
                dataset.location = location
                dataset = self.client.create_dataset(dataset, exists_ok=True)
                print(f"✓ Created dataset '{dataset_id}' in location '{location}'")
            except Exception as create_error:
                print(f"Error creating dataset '{dataset_id}': {create_error}")
                raise
    
    def get_table_schema(self, dataset_id: str, table_id: str) -> list:
        """
        Get schema of a BigQuery table
        
        Args:
            dataset_id: BigQuery dataset ID
            table_id: BigQuery table ID
            
        Returns:
            List of schema fields
        """
        table_ref = self.client.dataset(dataset_id).table(table_id)
        table = self.client.get_table(table_ref)
        return list(table.schema)

