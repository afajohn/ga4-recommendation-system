# Quick Start Guide

Get your GA4 Recommendation System up and running in 5 steps!

## Prerequisites Checklist

- [ ] GCP project with BigQuery enabled
- [ ] GA4 data exported to BigQuery (daily or streaming)
- [ ] Service account with BigQuery permissions
- [ ] Python 3.8+ installed
- [ ] pip installed

## Step-by-Step Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Your Project

1. Copy the sample configuration:
   ```bash
   cp config.sample.json config.json
   ```

2. Edit `config.json` with your details:
   ```json
   {
       "PROJECT_ID": "your-gcp-project-id",
       "DATASET_ID": "your-bigquery-dataset-id",
       "GA4_TABLE_PREFIX": "events_",
       "SERVICE_ACCOUNT_FILE": "path/to/service-account-key.json"
   }
   ```

### 3. Set Up Authentication

**Option A: Service Account File (Recommended)**
- Download your service account JSON key from GCP Console
- Update `SERVICE_ACCOUNT_FILE` path in `config.json`

**Option B: Environment Variable**
```bash
export GOOGLE_APPLICATION_CREDENTIALS="path/to/service-account-key.json"
```

### 4. Run the Pipeline

**Complete Pipeline (All Steps):**
```bash
python main.py --step all
```

This will:
1. Prepare user-item interactions from GA4 data
2. Train the recommendation model
3. Generate recommendations
4. Save results to `recommendations_output.csv`

### 5. Generate Dashboard

```bash
python generate_dashboard.py
```

Open `dashboard.html` in your browser to view the results!

## Common First-Run Issues

### Issue: "Table not found: events_*"

**Solution**: 
- Verify GA4 export is enabled in Google Analytics
- Check your `DATASET_ID` matches where GA4 data is stored
- Ensure date range in config matches available data

### Issue: "403 Access Denied"

**Solution**:
- Verify service account has these roles:
  - `BigQuery Data Editor`
  - `BigQuery Job User`
  - `BigQuery ML Admin`
- Check service account key file path is correct

### Issue: "No data found"

**Solution**:
- Lower `MIN_INTERACTIONS_PER_USER` and `MIN_INTERACTIONS_PER_ITEM` in config
- Check that GA4 events contain `view_item`, `purchase`, or `add_to_cart` events
- Verify items array contains `item_id` values

## Next Steps

- **Customize Date Range**: Use `--start-date` and `--end-date` flags
- **Adjust Model Parameters**: Try different `--num-factors` and `--max-iterations`
- **Change Recommendation Count**: Use `--top-n` flag
- **Run Individual Steps**: Use `--step prepare`, `--step train`, or `--step recommend`

## Example Commands

```bash
# Prepare data for last 30 days
python main.py --step prepare --start-date 2024-12-01 --end-date 2024-12-31

# Train model with 15 factors
python main.py --step train --num-factors 15 --max-iterations 25

# Generate top 20 recommendations
python main.py --step recommend --top-n 20

# Full pipeline with custom parameters
python main.py --step all \
    --start-date 2024-01-01 \
    --end-date 2024-12-31 \
    --num-factors 15 \
    --top-n 20
```

## Need Help?

- Check the full [README.md](README.md) for detailed documentation
- Review the roadmap section for architecture details
- See troubleshooting section for common issues

---

**Ready to go?** Run `python main.py --step all` and watch the magic happen! 🚀

