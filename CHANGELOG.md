# Changelog

## Version 2.0 - URL-Based Recommendations with Engaged Sessions & Revenue

### Major Changes

**Data Model Transformation:**
- Changed from item-based recommendations to URL-based recommendations
- Now tracks user interactions with URLs/pages instead of products/items
- Added engaged sessions tracking per user-URL combination
- Added user type classification (new vs active/returning users)
- Added total revenue tracking per user-URL interaction

### New Features

1. **Engaged Sessions Tracking**
   - Counts engaged sessions per user-URL combination
   - Calculates engagement rate (engaged_sessions / total_sessions)
   - Uses `engaged_session_event` field from GA4 events

2. **User Type Classification**
   - Identifies new users (first session) vs active users (returning)
   - Based on `ga_session_number` parameter
   - Stored as 'new' or 'active' in user_type field

3. **Revenue Tracking**
   - Extracts revenue from ecommerce events
   - Sums total revenue per user-URL interaction
   - Includes both purchase revenue and item values

4. **Enhanced Metrics**
   - Total sessions per user-URL
   - Engaged sessions per user-URL
   - Engagement rate calculation
   - Revenue per interaction
   - Weighted score based on engaged sessions and revenue

### Updated Components

- **data_preparation.py**: Completely rewritten to extract URL-based interactions
- **model_training.py**: Updated to use `page_url` instead of `item_id`
- **recommendation_generation.py**: Updated to recommend URLs with engagement and revenue metrics
- **main.py**: Updated function call to `prepare_user_url_interactions()`

### Data Schema Changes

**Old Schema (Item-based):**
- user_pseudo_id
- item_id
- item_name
- item_category
- interaction_count
- purchase_count
- view_count
- cart_count

**New Schema (URL-based):**
- user_pseudo_id
- page_url
- page_title
- total_sessions
- engaged_sessions
- total_revenue
- total_events
- user_type (new/active)
- engagement_rate
- weighted_score

### Migration Notes

- Existing models trained on item-based data will need to be retrained
- The `USER_ITEM_TABLE` config key is still used for backward compatibility but now stores URL interactions
- Recommendations now return URLs instead of items
- Dashboard will show URL recommendations with engagement metrics

### Breaking Changes

- Model training requires new data preparation
- Recommendation output format changed
- Dashboard metrics updated to reflect URL-based data

---

## Version 1.0 - Initial Release

- Item-based recommendation system
- BigQuery ML matrix factorization
- E-commerce event tracking
- Basic HTML dashboard

