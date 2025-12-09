"""
Main Orchestration Script for GA4 Recommendation System
Coordinates data preparation, model training, and recommendation generation
"""

import json
import argparse
import sys
from datetime import datetime
from utils.bigquery_client import BigQueryClient
from data_preparation import DataPreparation
from model_training import ModelTraining
from recommendation_generation import RecommendationGenerator


def load_config(config_path: str = "config.json") -> dict:
    """Load configuration from JSON file"""
    try:
        with open(config_path, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Error: Configuration file '{config_path}' not found.")
        print("Please create a config.json file based on config.sample.json")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in configuration file: {e}")
        sys.exit(1)


def main():
    """Main execution function"""
    parser = argparse.ArgumentParser(
        description="GA4 Recommendation System - End-to-End Pipeline"
    )
    parser.add_argument(
        "--config",
        type=str,
        default="config.json",
        help="Path to configuration file (default: config.json)"
    )
    parser.add_argument(
        "--step",
        type=str,
        choices=["prepare", "train", "recommend", "all"],
        default="all",
        help="Which step to execute (default: all)"
    )
    parser.add_argument(
        "--start-date",
        type=str,
        help="Start date for data preparation (YYYY-MM-DD)"
    )
    parser.add_argument(
        "--end-date",
        type=str,
        help="End date for data preparation (YYYY-MM-DD)"
    )
    parser.add_argument(
        "--num-factors",
        type=int,
        default=10,
        help="Number of latent factors for matrix factorization (default: 10)"
    )
    parser.add_argument(
        "--max-iterations",
        type=int,
        default=20,
        help="Maximum training iterations (default: 20)"
    )
    parser.add_argument(
        "--top-n",
        type=int,
        default=10,
        help="Number of recommendations per user (default: 10)"
    )
    
    args = parser.parse_args()
    
    # Load configuration
    config = load_config(args.config)
    config["TOP_N_RECOMMENDATIONS"] = args.top_n
    
    # Initialize BigQuery client
    print("Initializing BigQuery client...")
    bq_client = BigQueryClient(
        project_id=config["PROJECT_ID"],
        service_account_path=config.get("SERVICE_ACCOUNT_FILE")
    )
    
    # Ensure dataset exists
    bq_client.create_dataset_if_not_exists(config["DATASET_ID"])
    
    # Execute requested steps
    stats = {}
    
    if args.step in ["prepare", "all"]:
        print("\n" + "="*60)
        print("STEP 1: DATA PREPARATION")
        print("="*60)
        prep = DataPreparation(config, bq_client)
        stats["data_prep"] = prep.prepare_user_url_interactions(
            start_date=args.start_date,
            end_date=args.end_date
        )
        
        # Check if data preparation was successful
        if stats["data_prep"] is None or stats["data_prep"].get("total_users", 0) == 0:
            print("\n❌ Data preparation failed or no data found.")
            print("   Cannot proceed with model training without data.")
            print("\n   Troubleshooting steps:")
            print("   1. Verify GA4 data export is enabled in Google Analytics")
            print("   2. Check that date range contains actual data")
            print("   3. Ensure e-commerce events (view_item, purchase, add_to_cart) exist")
            print("   4. Verify items array contains item_id values")
            print("   5. Try adjusting DATE_RANGE_DAYS in config.json")
            sys.exit(1)
    
    if args.step in ["train", "all"]:
        print("\n" + "="*60)
        print("STEP 2: MODEL TRAINING")
        print("="*60)
        trainer = ModelTraining(config, bq_client)
        # Use SQL-based approach by default (works with on-demand pricing)
        # Set use_reservation=True if you have a BigQuery reservation
        trainer.train_model(
            num_factors=args.num_factors,
            max_iterations=args.max_iterations,
            use_reservation=False  # Set to True if you have BigQuery reservation
        )
        stats["model_info"] = trainer.get_model_info()
    
    if args.step in ["recommend", "all"]:
        print("\n" + "="*60)
        print("STEP 3: RECOMMENDATION GENERATION")
        print("="*60)
        generator = RecommendationGenerator(config, bq_client)
        # Use SQL-based recommendations (works with on-demand pricing)
        # Set use_ml_model=True if you trained an ML model with reservation
        recommendations_df = generator.generate_recommendations(
            limit=args.top_n,
            use_ml_model=False  # Set to True if using ML model with reservation
        )
        stats["recommendations"] = generator.get_recommendation_stats()
        
        # Save recommendations to CSV
        output_file = "recommendations_output.csv"
        recommendations_df.to_csv(output_file, index=False)
        print(f"\n✓ Recommendations saved to: {output_file}")
    
    # Print summary
    print("\n" + "="*60)
    print("PIPELINE SUMMARY")
    print("="*60)
    if "data_prep" in stats and stats["data_prep"]:
        print(f"Users: {stats['data_prep'].get('total_users', 0):,}")
        print(f"URLs: {stats['data_prep'].get('total_urls', 0):,}")
        print(f"Interactions: {stats['data_prep'].get('total_interactions', 0):,}")
        print(f"Sessions: {stats['data_prep'].get('total_sessions', 0):,}")
        print(f"Engaged Sessions: {stats['data_prep'].get('total_engaged_sessions', 0):,}")
        print(f"Total Revenue: ${stats['data_prep'].get('total_revenue', 0):,.2f}")
    if "recommendations" in stats and stats["recommendations"]:
        print(f"\nRecommendations:")
        print(f"  Users with Recommendations: {stats['recommendations'].get('users_with_recommendations', 0):,}")
        print(f"  Total Recommendations: {stats['recommendations'].get('total_recommendations', 0):,}")
        if stats['recommendations'].get('avg_predicted_rating'):
            print(f"  Avg Predicted Rating: {stats['recommendations']['avg_predicted_rating']:.4f}")
    
    print("\n✓ Pipeline execution completed successfully!")
    print("\nNext steps:")
    print("  1. Review recommendations_output.csv")
    print("  2. Run generate_dashboard.py to create HTML dashboard")
    print("  3. Open dashboard.html in your browser")


if __name__ == "__main__":
    main()

