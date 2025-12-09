"""
Dashboard Generation Script
Creates an HTML dashboard displaying recommendation system metrics and results
"""

import json
from utils.bigquery_client import BigQueryClient
from recommendation_generation import RecommendationGenerator
from model_training import ModelTraining
from data_preparation import DataPreparation
from jinja2 import Template, Environment
from datetime import datetime


def load_config(config_path: str = "config.json") -> dict:
    """Load configuration from JSON file"""
    with open(config_path, 'r') as f:
        return json.load(f)


def generate_dashboard():
    """Generate HTML dashboard with recommendation system data"""
    print("Generating recommendation system dashboard...")
    
    # Load configuration
    config = load_config()
    
    # Initialize BigQuery client
    bq_client = BigQueryClient(
        project_id=config["PROJECT_ID"],
        service_account_path=config.get("SERVICE_ACCOUNT_FILE")
    )
    
    # Initialize components
    prep = DataPreparation(config, bq_client)
    trainer = ModelTraining(config, bq_client)
    generator = RecommendationGenerator(config, bq_client)
    
    # Collect data for dashboard
    dashboard_data = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "project_id": config["PROJECT_ID"],
        "dataset_id": config["DATASET_ID"],
        "model_name": config["MODEL_NAME"]
    }
    
    # Get data preparation statistics
    print("Fetching data preparation statistics...")
    try:
        stats_query = f"""
        SELECT
            COUNT(DISTINCT user_pseudo_id) as total_users,
            COUNT(DISTINCT item_id) as total_items,
            COUNT(*) as total_interactions,
            AVG(interaction_count) as avg_interactions,
            SUM(weighted_score) as total_weighted_score,
            COUNT(DISTINCT item_category) as total_categories
        FROM `{config['PROJECT_ID']}.{config['DATASET_ID']}.{config['USER_ITEM_TABLE']}`
        """
        stats = bq_client.get_query_results(stats_query)
        dashboard_data["data_stats"] = stats[0] if stats else {}
    except Exception as e:
        print(f"Warning: Could not fetch data stats: {e}")
        dashboard_data["data_stats"] = {}
    
    # Get model information
    print("Fetching model information...")
    try:
        model_info = trainer.get_model_info()
        dashboard_data["model_info"] = model_info if model_info else {}
    except Exception as e:
        print(f"Warning: Could not fetch model info: {e}")
        dashboard_data["model_info"] = {}
    
    # Get recommendation statistics
    print("Fetching recommendation statistics...")
    try:
        rec_stats = generator.get_recommendation_stats()
        dashboard_data["recommendation_stats"] = rec_stats
    except Exception as e:
        print(f"Warning: Could not fetch recommendation stats: {e}")
        dashboard_data["recommendation_stats"] = {}
    
    # Get top recommended items
    print("Fetching top recommended items...")
    try:
        top_items_query = f"""
        SELECT
            item_id,
            item_name,
            item_category,
            COUNT(*) as recommendation_count,
            AVG(predicted_rating) as avg_rating
        FROM `{config['PROJECT_ID']}.{config['DATASET_ID']}.{config['RECOMMENDATIONS_TABLE']}`
        GROUP BY item_id, item_name, item_category
        ORDER BY recommendation_count DESC, avg_rating DESC
        LIMIT 20
        """
        top_items = bq_client.get_query_results(top_items_query)
        dashboard_data["top_items"] = top_items
    except Exception as e:
        print(f"Warning: Could not fetch top items: {e}")
        dashboard_data["top_items"] = []
    
    # Get sample recommendations
    print("Fetching sample recommendations...")
    try:
        sample_query = f"""
        SELECT
            user_pseudo_id,
            item_id,
            item_name,
            item_category,
            predicted_rating,
            rank
        FROM `{config['PROJECT_ID']}.{config['DATASET_ID']}.{config['RECOMMENDATIONS_TABLE']}`
        WHERE rank <= 5
        ORDER BY user_pseudo_id, rank
        LIMIT 50
        """
        sample_recs = bq_client.get_query_results(sample_query)
        dashboard_data["sample_recommendations"] = sample_recs
    except Exception as e:
        print(f"Warning: Could not fetch sample recommendations: {e}")
        dashboard_data["sample_recommendations"] = []
    
    # Get category distribution
    print("Fetching category distribution...")
    try:
        category_query = f"""
        SELECT
            item_category,
            COUNT(DISTINCT item_id) as item_count,
            COUNT(*) as recommendation_count
        FROM `{config['PROJECT_ID']}.{config['DATASET_ID']}.{config['RECOMMENDATIONS_TABLE']}`
        WHERE item_category IS NOT NULL
        GROUP BY item_category
        ORDER BY recommendation_count DESC
        LIMIT 15
        """
        categories = bq_client.get_query_results(category_query)
        dashboard_data["category_distribution"] = categories
    except Exception as e:
        print(f"Warning: Could not fetch category distribution: {e}")
        dashboard_data["category_distribution"] = []
    
    # Custom Jinja2 filters
    def format_number(value):
        if value is None:
            return "0"
        return f"{int(value):,}"
    
    def round_filter(value, decimals=2):
        if value is None:
            return 0
        return round(float(value), decimals)
    
    # Create environment with custom filters
    env = Environment()
    env.filters['format_number'] = format_number
    env.filters['round'] = round_filter
    
    # Generate HTML dashboard
    html_template_string = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>GA4 Recommendation System Dashboard</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
            color: #333;
        }
        
        .container {
            max-width: 1400px;
            margin: 0 auto;
        }
        
        .header {
            background: white;
            border-radius: 12px;
            padding: 30px;
            margin-bottom: 30px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.1);
        }
        
        .header h1 {
            color: #667eea;
            font-size: 2.5em;
            margin-bottom: 10px;
        }
        
        .header .subtitle {
            color: #666;
            font-size: 1.1em;
        }
        
        .header .timestamp {
            color: #999;
            font-size: 0.9em;
            margin-top: 10px;
        }
        
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        
        .stat-card {
            background: white;
            border-radius: 12px;
            padding: 25px;
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
            transition: transform 0.3s ease;
        }
        
        .stat-card:hover {
            transform: translateY(-5px);
        }
        
        .stat-card h3 {
            color: #667eea;
            font-size: 0.9em;
            text-transform: uppercase;
            letter-spacing: 1px;
            margin-bottom: 10px;
        }
        
        .stat-card .value {
            font-size: 2.5em;
            font-weight: bold;
            color: #333;
            margin-bottom: 5px;
        }
        
        .stat-card .label {
            color: #999;
            font-size: 0.9em;
        }
        
        .section {
            background: white;
            border-radius: 12px;
            padding: 30px;
            margin-bottom: 30px;
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
        }
        
        .section h2 {
            color: #667eea;
            font-size: 1.8em;
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 2px solid #f0f0f0;
        }
        
        table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 15px;
        }
        
        th {
            background: #f8f9fa;
            padding: 12px;
            text-align: left;
            font-weight: 600;
            color: #667eea;
            border-bottom: 2px solid #e0e0e0;
        }
        
        td {
            padding: 12px;
            border-bottom: 1px solid #f0f0f0;
        }
        
        tr:hover {
            background: #f8f9fa;
        }
        
        .badge {
            display: inline-block;
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 0.85em;
            font-weight: 600;
        }
        
        .badge-primary {
            background: #667eea;
            color: white;
        }
        
        .badge-success {
            background: #10b981;
            color: white;
        }
        
        .chart-container {
            position: relative;
            height: 400px;
            margin-top: 20px;
        }
        
        .two-column {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 30px;
        }
        
        @media (max-width: 768px) {
            .two-column {
                grid-template-columns: 1fr;
            }
            
            .stats-grid {
                grid-template-columns: 1fr;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🎯 GA4 Recommendation System Dashboard</h1>
            <div class="subtitle">BigQuery ML Matrix Factorization Model</div>
            <div class="timestamp">Last Updated: {{ timestamp }}</div>
            <div class="timestamp">Project: {{ project_id }} | Dataset: {{ dataset_id }} | Model: {{ model_name }}</div>
        </div>
        
        <div class="stats-grid">
            <div class="stat-card">
                <h3>Total Users</h3>
                <div class="value">{{ data_stats.total_users | default(0) | int | format_number }}</div>
                <div class="label">Users in system</div>
            </div>
            
            <div class="stat-card">
                <h3>Total Items</h3>
                <div class="value">{{ data_stats.total_items | default(0) | int | format_number }}</div>
                <div class="label">Items catalog</div>
            </div>
            
            <div class="stat-card">
                <h3>Total Interactions</h3>
                <div class="value">{{ data_stats.total_interactions | default(0) | int | format_number }}</div>
                <div class="label">User-item interactions</div>
            </div>
            
            <div class="stat-card">
                <h3>Recommendations</h3>
                <div class="value">{{ recommendation_stats.total_recommendations | default(0) | int | format_number }}</div>
                <div class="label">Generated recommendations</div>
            </div>
            
            <div class="stat-card">
                <h3>Avg Rating</h3>
                <div class="value">{{ recommendation_stats.avg_predicted_rating | default(0) | float | round(3) }}</div>
                <div class="label">Average predicted rating</div>
            </div>
            
            <div class="stat-card">
                <h3>Categories</h3>
                <div class="value">{{ data_stats.total_categories | default(0) | int }}</div>
                <div class="label">Item categories</div>
            </div>
        </div>
        
        <div class="two-column">
            <div class="section">
                <h2>📊 Top Recommended Items</h2>
                <table>
                    <thead>
                        <tr>
                            <th>Rank</th>
                            <th>Item Name</th>
                            <th>Category</th>
                            <th>Recommendations</th>
                            <th>Avg Rating</th>
                        </tr>
                    </thead>
                    <tbody>
                        {% for item in top_items[:10] %}
                        <tr>
                            <td><span class="badge badge-primary">{{ loop.index }}</span></td>
                            <td><strong>{{ item.item_name or item.item_id }}</strong></td>
                            <td>{{ item.item_category or 'N/A' }}</td>
                            <td>{{ item.recommendation_count | int }}</td>
                            <td>{{ item.avg_rating | float | round(3) }}</td>
                        </tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
            
            <div class="section">
                <h2>📈 Category Distribution</h2>
                <div class="chart-container">
                    <canvas id="categoryChart"></canvas>
                </div>
            </div>
        </div>
        
        <div class="section">
            <h2>👤 Sample Recommendations</h2>
            <table>
                <thead>
                    <tr>
                        <th>User ID</th>
                        <th>Rank</th>
                        <th>Item Name</th>
                        <th>Category</th>
                        <th>Predicted Rating</th>
                    </tr>
                </thead>
                <tbody>
                    {% for rec in sample_recommendations[:30] %}
                    <tr>
                        <td><code>{{ rec.user_pseudo_id[:8] }}...</code></td>
                        <td><span class="badge badge-success">{{ rec.rank }}</span></td>
                        <td><strong>{{ rec.item_name or rec.item_id }}</strong></td>
                        <td>{{ rec.item_category or 'N/A' }}</td>
                        <td>{{ rec.predicted_rating | float | round(4) }}</td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
        
        <div class="section">
            <h2>⚙️ Model Information</h2>
            <table>
                <tbody>
                    {% if model_info %}
                    {% for key, value in model_info.items() %}
                    <tr>
                        <th style="width: 30%;">{{ key }}</th>
                        <td>{{ value }}</td>
                    </tr>
                    {% endfor %}
                    {% else %}
                    <tr>
                        <td colspan="2" style="text-align: center; color: #999;">Model information not available</td>
                    </tr>
                    {% endif %}
                </tbody>
            </table>
        </div>
    </div>
    
    <script>
        // Category Distribution Chart
        const categoryData = {{ category_distribution | tojson }};
        
        const ctx = document.getElementById('categoryChart').getContext('2d');
        new Chart(ctx, {
            type: 'bar',
            data: {
                labels: categoryData.map(c => c.item_category || 'Unknown'),
                datasets: [{
                    label: 'Recommendations',
                    data: categoryData.map(c => c.recommendation_count),
                    backgroundColor: 'rgba(102, 126, 234, 0.8)',
                    borderColor: 'rgba(102, 126, 234, 1)',
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: false
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            stepSize: 1
                        }
                    }
                }
            }
        });
    </script>
</body>
    </html>
    """
    
    # Create template from string with environment (filters already registered)
    html_template = env.from_string(html_template_string)
    
    # Render HTML
    html_content = html_template.render(**dashboard_data)
    
    # Save to file
    output_file = "dashboard.html"
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    print(f"\n✓ Dashboard generated successfully: {output_file}")
    print(f"  Open {output_file} in your browser to view the dashboard")


if __name__ == "__main__":
    generate_dashboard()

