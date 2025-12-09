# GA4 Recommendation System - End-to-End Implementation

A comprehensive Python-based recommendation system that uses Google Analytics 4 (GA4) data stored in BigQuery to generate personalized product recommendations using BigQuery ML's matrix factorization model.

## 🎯 Overview

This system implements a complete end-to-end recommendation pipeline that:
- Extracts user-item interactions from GA4 event data in BigQuery
- Trains a collaborative filtering model using BigQuery ML
- Generates personalized recommendations for users
- Provides an interactive HTML dashboard to visualize results

**Key Constraint**: Uses **only BigQuery** within GCP (no Cloud Functions, Cloud Run, or other GCP services required).

## 📋 Table of Contents

- [Features](#features)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Roadmap](#roadmap)
- [Usage](#usage)
- [Project Structure](#project-structure)
- [GitHub Resources](#github-resources)
- [Troubleshooting](#troubleshooting)

## ✨ Features

1. **Data Preparation**: Transforms raw GA4 event data into user-item interaction matrix
2. **Model Training**: Trains matrix factorization model using BigQuery ML
3. **Recommendation Generation**: Generates personalized top-N recommendations
4. **Interactive Dashboard**: Beautiful HTML dashboard with metrics and visualizations
5. **Flexible Configuration**: Easy-to-configure JSON-based settings
6. **Scalable**: Leverages BigQuery's serverless infrastructure

## 🏗️ Architecture

```
GA4 Events (BigQuery) 
    ↓
Data Preparation (user-item interactions)
    ↓
Model Training (BigQuery ML Matrix Factorization)
    ↓
Recommendation Generation (ML.RECOMMEND)
    ↓
HTML Dashboard (Visualization)
```

## 📦 Prerequisites

1. **Google Cloud Platform Account** with:
   - BigQuery API enabled
   - GA4 data exported to BigQuery (daily or streaming export)
   - Billing enabled (BigQuery sandbox available for testing)

2. **Service Account** with permissions:
   - `BigQuery Data Editor`
   - `BigQuery Job User`
   - `BigQuery ML Admin` (for model creation)

3. **Python 3.8+**

4. **GA4 Data Structure**:
   - Events table with `user_pseudo_id`
   - E-commerce events: `view_item`, `purchase`, `add_to_cart`
   - Items array with `item_id`, `item_name`, `item_category`

## 🚀 Installation

1. **Clone or download this repository**

2. **Install Python dependencies**:
```bash
pip install -r requirements.txt
```

3. **Set up Google Cloud authentication**:
   - Download your service account JSON key file
   - Set environment variable (optional):
     ```bash
     export GOOGLE_APPLICATION_CREDENTIALS="path/to/service-account-key.json"
     ```

4. **Create configuration file**:
   - Copy `config.sample.json` to `config.json`
   - Fill in your GCP project details

## ⚙️ Configuration

Edit `config.json` with your settings:

```json
{
    "PROJECT_ID": "your-gcp-project-id",
    "DATASET_ID": "your-bigquery-dataset-id",
    "GA4_TABLE_PREFIX": "events_",
    "MODEL_NAME": "ga4_recommendation_model",
    "USER_ITEM_TABLE": "user_item_interactions",
    "RECOMMENDATIONS_TABLE": "user_recommendations",
    "SERVICE_ACCOUNT_FILE": "path/to/service-account-key.json",
    "MIN_INTERACTIONS_PER_USER": 2,
    "MIN_INTERACTIONS_PER_ITEM": 2,
    "DATE_RANGE_DAYS": 90,
    "TOP_N_RECOMMENDATIONS": 10
}
```

### Configuration Parameters

- **PROJECT_ID**: Your GCP project ID
- **DATASET_ID**: BigQuery dataset where GA4 data is stored
- **GA4_TABLE_PREFIX**: Prefix for GA4 events tables (usually `events_`)
- **MODEL_NAME**: Name for the BigQuery ML model
- **USER_ITEM_TABLE**: Table name for prepared user-item interactions
- **RECOMMENDATIONS_TABLE**: Table name for generated recommendations
- **SERVICE_ACCOUNT_FILE**: Path to service account JSON key (optional if using env var)
- **MIN_INTERACTIONS_PER_USER**: Minimum interactions required per user (filters sparse users)
- **MIN_INTERACTIONS_PER_ITEM**: Minimum interactions required per item (filters rare items)
- **DATE_RANGE_DAYS**: Default number of days to look back for data preparation
- **TOP_N_RECOMMENDATIONS**: Number of recommendations to generate per user

## 🗺️ Roadmap

### Phase 1: Setup and Data Preparation ✅

**Objective**: Extract and transform GA4 event data into user-item interaction matrix

**Steps**:
1. ✅ Set up BigQuery client with authentication
2. ✅ Create data preparation script
3. ✅ Extract user-item interactions from GA4 events
4. ✅ Filter sparse users and items
5. ✅ Calculate weighted interaction scores (purchases > cart > views)
6. ✅ Store results in BigQuery table

**Key SQL Operations**:
- Query GA4 events tables with date range filtering
- UNNEST items array from e-commerce events
- Aggregate interactions by user and item
- Apply minimum interaction thresholds

### Phase 2: Model Training ✅

**Objective**: Train collaborative filtering model using BigQuery ML

**Steps**:
1. ✅ Create model training script
2. ✅ Configure matrix factorization model
3. ✅ Train model with user-item interaction data
4. ✅ Evaluate model performance metrics
5. ✅ Store model in BigQuery

**Model Configuration**:
- **Type**: Matrix Factorization (implicit feedback)
- **Features**: user_pseudo_id, item_id
- **Rating**: weighted_score (derived from interaction types)
- **Factors**: Configurable (default: 10)
- **Iterations**: Configurable (default: 20)

### Phase 3: Recommendation Generation ✅

**Objective**: Generate personalized recommendations for users

**Steps**:
1. ✅ Create recommendation generation script
2. ✅ Use ML.RECOMMEND function
3. ✅ Generate top-N recommendations per user
4. ✅ Join with item metadata (name, category)
5. ✅ Store recommendations in BigQuery table
6. ✅ Export to CSV for analysis

**Recommendation Features**:
- Top-N recommendations per user
- Predicted rating scores
- Historical interaction context
- Item metadata enrichment

### Phase 4: Dashboard and Visualization ✅

**Objective**: Create interactive HTML dashboard

**Steps**:
1. ✅ Create dashboard generation script
2. ✅ Fetch system metrics and statistics
3. ✅ Display top recommended items
4. ✅ Show category distribution charts
5. ✅ Display sample recommendations
6. ✅ Include model information

**Dashboard Features**:
- Real-time statistics cards
- Top recommended items table
- Category distribution chart (Chart.js)
- Sample recommendations preview
- Model metadata display

### Phase 5: Monitoring and Retraining (Future)

**Objective**: Set up automated retraining pipeline

**Potential Enhancements**:
- Scheduled retraining scripts (cron jobs)
- Model versioning and comparison
- A/B testing framework
- Performance monitoring
- Alert system for model degradation

## 📖 Usage

### Complete Pipeline (All Steps)

Run the entire pipeline from data preparation to recommendation generation:

```bash
python main.py --step all
```

### Individual Steps

**1. Data Preparation Only**:
```bash
python main.py --step prepare --start-date 2024-01-01 --end-date 2024-12-31
```

**2. Model Training Only**:
```bash
python main.py --step train --num-factors 15 --max-iterations 25
```

**3. Recommendation Generation Only**:
```bash
python main.py --step recommend --top-n 20
```

### Generate Dashboard

After running the pipeline, generate the HTML dashboard:

```bash
python generate_dashboard.py
```

Then open `dashboard.html` in your browser.

### Advanced Options

```bash
# Custom configuration file
python main.py --config custom_config.json

# Full pipeline with custom parameters
python main.py --step all \
    --start-date 2024-01-01 \
    --end-date 2024-12-31 \
    --num-factors 15 \
    --max-iterations 25 \
    --top-n 20
```

## 📁 Project Structure

```
.
├── main.py                      # Main orchestration script
├── data_preparation.py          # Data transformation logic
├── model_training.py            # BigQuery ML model training
├── recommendation_generation.py # Recommendation generation
├── generate_dashboard.py        # HTML dashboard generator
├── config.json                  # Configuration file (create from sample)
├── config.sample.json           # Configuration template
├── requirements.txt             # Python dependencies
├── README.md                    # This file
├── utils/
│   ├── __init__.py
│   └── bigquery_client.py      # BigQuery client wrapper
├── recommendations_output.csv  # Generated recommendations (output)
└── dashboard.html               # Generated dashboard (output)
```

## 🔗 GitHub Resources

This implementation draws inspiration and patterns from the following repositories:

### Direct GA4 & BigQuery Integration

1. **[createit-dev/310-GA4-BigQuery-Integration](https://github.com/createit-dev/310-GA4-BigQuery-Integration)**
   - Python scripts for GA4 data extraction
   - BigQuery integration patterns
   - Authentication setup examples

2. **[aliasoblomov/Bigquery-GA4-Queries](https://github.com/aliasoblomov/Bigquery-GA4-Queries)**
   - Comprehensive SQL queries for GA4 data
   - Data transformation patterns
   - Event analysis examples

3. **[locomotive-agency/GA3toGA4](https://github.com/locomotive-agency/GA3toGA4)**
   - GA4 data structure understanding
   - BigQuery client usage patterns

### BigQuery ML & Python

4. **[googleapis/python-bigquery](https://github.com/googleapis/python-bigquery)**
   - Official BigQuery Python client library
   - Best practices for query execution
   - Job management examples

### Reference Articles

- [Building a GA4-Powered Recommender System with Dataform & BigQuery ML](https://medium.com/@willyzhuang/building-a-ga4-powered-recommender-system-with-dataform-bigquery-ml-187006cca686)
- [Creating a Pageviews-Based Recommendation System Using GA4 Data in BigQuery](https://medium.com/data-on-cloud-genai-data-science-and-data/creating-a-pageviews-based-recommendation-system-using-ga4-data-in-bigquery-265f76dcc113)

## 🔍 How It Works

### 1. Data Preparation

The system extracts e-commerce events (`view_item`, `purchase`, `add_to_cart`) from GA4 data and creates a user-item interaction matrix:

- **User Identification**: Uses `user_pseudo_id` from GA4 events
- **Item Identification**: Extracts `item_id` from the `items` array
- **Interaction Scoring**: 
  - Purchases: 3x weight
  - Cart additions: 2x weight
  - Views: 1x weight
- **Filtering**: Removes users/items with fewer than minimum interactions

### 2. Model Training

Trains a matrix factorization model using BigQuery ML:

- **Algorithm**: Matrix Factorization (collaborative filtering)
- **Input**: User-item interaction matrix with weighted scores
- **Output**: Learned embeddings for users and items
- **Training**: Handled entirely by BigQuery ML (serverless)

### 3. Recommendation Generation

Uses the trained model to generate recommendations:

- **Function**: `ML.RECOMMEND()` in BigQuery
- **Output**: Top-N items per user with predicted ratings
- **Enrichment**: Joins with item metadata (name, category)

### 4. Dashboard

Visualizes system metrics and recommendations:

- Statistics cards (users, items, interactions)
- Top recommended items table
- Category distribution chart
- Sample recommendations preview
- Model information display

## 🐛 Troubleshooting

### Authentication Errors

**Error**: `403 Access Denied`

**Solution**: 
- Verify service account has required BigQuery permissions
- Check that `GOOGLE_APPLICATION_CREDENTIALS` is set correctly
- Ensure service account JSON key file path is correct

### Table Not Found Errors

**Error**: `Table not found: events_*`

**Solution**:
- Verify GA4 data export is enabled in Google Analytics
- Check `DATASET_ID` and `GA4_TABLE_PREFIX` in config.json
- Ensure date range matches available data

### Model Training Errors

**Error**: `Model training failed`

**Solution**:
- Check that user-item interactions table has sufficient data
- Verify minimum interaction thresholds aren't too high
- Ensure `weighted_score` column exists and has valid values

### No Recommendations Generated

**Possible Causes**:
- Model not trained yet (run `--step train` first)
- No users in the system
- All users already have interactions with all items

**Solution**:
- Verify model exists: `SELECT * FROM ML.INFORMATION_SCHEMA.MODELS`
- Check user-item interactions table has data
- Lower minimum interaction thresholds if needed

## 📊 Expected Outputs

### CSV Output (`recommendations_output.csv`)

Columns:
- `user_pseudo_id`: User identifier
- `item_id`: Recommended item ID
- `item_name`: Item name
- `item_category`: Item category
- `predicted_rating`: Model's predicted rating
- `rank`: Recommendation rank (1-N)
- `historical_interactions`: Previous interactions with this item

### HTML Dashboard (`dashboard.html`)

Features:
- Interactive statistics cards
- Top recommended items table
- Category distribution chart
- Sample recommendations
- Model metadata

## 🔄 Retraining Workflow

To retrain the model with fresh data:

1. **Update Data** (optional):
   ```bash
   python main.py --step prepare --start-date 2024-01-01 --end-date 2024-12-31
   ```

2. **Retrain Model**:
   ```bash
   python main.py --step train
   ```

3. **Regenerate Recommendations**:
   ```bash
   python main.py --step recommend
   ```

4. **Update Dashboard**:
   ```bash
   python generate_dashboard.py
   ```

## 📝 Notes

- **BigQuery Costs**: Model training and queries consume BigQuery resources. Monitor usage in GCP Console.
- **Data Freshness**: Recommendations are based on historical data. Consider retraining frequency based on your use case.
- **Scalability**: BigQuery ML handles large datasets efficiently, but model training time increases with data volume.
- **Model Evaluation**: Use `ML.EVALUATE()` to assess model quality before deploying recommendations.

## 🤝 Contributing

This is a reference implementation. Feel free to:
- Add new features (e.g., content-based filtering)
- Improve dashboard visualizations
- Add model evaluation metrics
- Implement A/B testing framework

## 📄 License

This project is provided as-is for educational and reference purposes.

## 🙏 Acknowledgments

- Google Cloud BigQuery ML team
- GA4 community for data structure documentation
- Open-source contributors to referenced repositories

---

**Built with**: Python, BigQuery ML, GA4, HTML/CSS/JavaScript

**Last Updated**: 2025-01-18

