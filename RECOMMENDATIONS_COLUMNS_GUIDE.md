# Recommendations Output CSV - Column Guide

This document explains each column in the `recommendations_output.csv` file and what high/low values indicate.

## File Overview

The `recommendations_output.csv` file contains personalized URL recommendations for users based on their engagement history, session data, and URL popularity metrics.

---

## Column Descriptions

### 1. `user_pseudo_id`
**Type:** String  
**Description:** Unique identifier for each user (anonymized by GA4)

**What it indicates:**
- **High/Low:** Not applicable - this is an identifier
- **Usage:** Use this to filter recommendations for specific users or group recommendations by user segments

---

### 2. `page_url`
**Type:** String  
**Description:** The recommended URL/page that the system suggests the user should visit

**What it indicates:**
- **High/Low:** Not applicable - this is a URL string
- **Usage:** The actual page path that should be recommended to the user

---

### 3. `page_title`
**Type:** String  
**Description:** The title of the recommended page (if available)

**What it indicates:**
- **High/Low:** Not applicable - this is descriptive text
- **Usage:** Human-readable page name for easier understanding of recommendations

---

### 4. `engaged_sessions`
**Type:** Integer  
**Description:** Number of engaged sessions this user has had with this specific URL

**What it indicates:**
- **HIGH values:** 
  - User has shown strong interest in this URL
  - Multiple meaningful interactions (sessions >10 seconds, conversions, or high scroll depth)
  - Strong signal that this URL is relevant to the user
- **LOW values:**
  - User has minimal engagement with this URL
  - May indicate the URL is less relevant or the user hasn't discovered it yet
  - For recommendations, low values might mean it's a new discovery opportunity

**Interpretation:**
- **For existing URLs (user has visited):** High = strong preference, Low = weak interest
- **For new recommendations:** Low = opportunity to introduce new content

---

### 5. `total_sessions`
**Type:** Integer  
**Description:** Total number of sessions this user has had with this URL (both engaged and non-engaged)

**What it indicates:**
- **HIGH values:**
  - User frequently visits this URL
  - High familiarity with the content
  - Could indicate a favorite or frequently accessed page
- **LOW values:**
  - User rarely or never visits this URL
  - Low familiarity
  - For recommendations, this might indicate a new discovery

**Key Metric:**
- Compare with `engaged_sessions` to understand engagement quality
- **Engagement Rate = engaged_sessions / total_sessions**

---

### 6. `total_revenue`
**Type:** Float/Decimal  
**Description:** Total revenue generated from this user's interactions with this URL

**What it indicates:**
- **HIGH values:**
  - This URL has generated significant revenue from this user
  - High commercial value for this user-URL combination
  - Strong indicator of purchase intent or conversion potential
- **LOW values:**
  - Minimal or no revenue from this URL for this user
  - May be informational content or early in the customer journey
  - Could indicate untapped monetization potential

**Business Impact:**
- High revenue URLs are critical for user retention and upselling
- Low revenue URLs might need optimization or better conversion paths

---

### 7. `user_type`
**Type:** String  
**Values:** `'new'` or `'active'`

**Description:** Classification of the user based on their session history

**What it indicates:**
- **'new':**
  - User's first session (session_number = 1)
  - New visitor to the site
  - Recommendations should focus on onboarding and discovery
- **'active':**
  - Returning user (session_number > 1)
  - Familiar with the site
  - Recommendations can be more personalized and advanced

**Recommendation Strategy:**
- **New users:** Focus on popular, high-engagement URLs for discovery
- **Active users:** Use personalized recommendations based on their history

---

### 8. `engagement_rate`
**Type:** Float (0.0 to 1.0, often displayed as percentage)  
**Description:** Percentage of sessions that were engaged sessions for this user-URL combination

**Formula:** `engaged_sessions / total_sessions`

**What it indicates:**
- **HIGH values (e.g., >0.5 or 50%):**
  - User finds this URL highly engaging
  - Strong content relevance
  - High-quality interactions
  - Good candidate for similar content recommendations
- **LOW values (e.g., <0.2 or 20%):**
  - User visits but doesn't engage deeply
  - Content may not match user's interests
  - Bounce risk or low relevance
  - May need content optimization

**Interpretation:**
- **>70%:** Excellent engagement - highly relevant content
- **50-70%:** Good engagement - relevant content
- **30-50%:** Moderate engagement - some interest
- **<30%:** Low engagement - may need reconsideration

---

### 9. `predicted_rating` (or `recommendation_score`)
**Type:** Float  
**Description:** The recommendation system's predicted score for how likely the user is to engage with this URL

**What it indicates:**
- **HIGH values:**
  - Strong recommendation confidence
  - High likelihood of user engagement
  - Top priority recommendations
  - Should be prominently featured
- **LOW values:**
  - Lower recommendation confidence
  - May still be relevant but less prioritized
  - Consider for secondary recommendation slots

**Scoring Components:**
- User's historical engagement with similar URLs
- URL popularity across all users
- Engagement patterns and preferences
- Weighted combination of multiple signals

**Usage:**
- Sort recommendations by this value (descending) for best results
- Use as confidence metric for recommendation placement

---

### 10. `rank`
**Type:** Integer  
**Description:** Ranking position of this recommendation for the user (1 = best recommendation, higher = lower priority)

**What it indicates:**
- **LOW values (1-5):**
  - Top recommendations
  - Highest priority suggestions
  - Should be displayed first/prominently
- **HIGH values (6-10+):**
  - Lower priority recommendations
  - Secondary suggestions
  - Can be used for "More Recommendations" sections

**Best Practice:**
- Display top 3-5 recommendations (rank 1-5) prominently
- Use rank 6-10 for additional suggestions or "You might also like" sections

---

## Additional Columns (If Present)

### `first_visit_datetime`
**Type:** Timestamp  
**Description:** When the user first visited this URL

**What it indicates:**
- **Recent dates:** New discovery, fresh interest
- **Older dates:** Long-term interest, established preference

---

### `last_visit_datetime`
**Type:** Timestamp  
**Description:** When the user last visited this URL

**What it indicates:**
- **Recent dates:** Active interest, current relevance
- **Older dates:** May indicate waning interest or need for re-engagement

---

### `weighted_score`
**Type:** Float  
**Description:** Combined score based on engaged sessions, views, and revenue

**Formula:** `(engaged_sessions * 2) + (total_views * 0.1) + (total_revenue / 10)`

**What it indicates:**
- **HIGH values:** Strong overall performance across multiple metrics
- **LOW values:** Lower overall performance

---

## How to Use This Data

### For Recommendation Display:
1. **Sort by `rank`** (ascending) or `predicted_rating` (descending)
2. **Filter by `user_type`** to customize messaging (new vs. active users)
3. **Prioritize high `engagement_rate`** URLs for similar content suggestions

### For Business Analysis:
1. **High `total_revenue`** URLs: Focus on retention and upselling
2. **High `engagement_rate`** URLs: Identify content that resonates
3. **Low `engagement_rate`** URLs: Opportunities for content optimization

### For Personalization:
1. Use `user_type` to adjust recommendation strategy
2. Consider `engaged_sessions` to understand user preferences
3. Leverage `predicted_rating` for recommendation confidence

---

## Example Interpretation

### Example Row 1:
```
user_pseudo_id: "abc123"
page_url: "/products/laptop"
engaged_sessions: 5
total_sessions: 6
total_revenue: 1200.00
user_type: "active"
engagement_rate: 0.83
predicted_rating: 8.5
rank: 1
```

**Interpretation:**
- **Strong recommendation** (rank 1, high predicted_rating)
- **High engagement** (83% engagement rate, 5/6 sessions engaged)
- **High value** ($1,200 revenue)
- **Active user** (returning customer)
- **Action:** This is a top priority recommendation - user has strong interest and purchase history

### Example Row 2:
```
user_pseudo_id: "xyz789"
page_url: "/blog/article"
engaged_sessions: 1
total_sessions: 3
total_revenue: 0.00
user_type: "new"
engagement_rate: 0.33
predicted_rating: 4.2
rank: 8
```

**Interpretation:**
- **Lower priority** (rank 8, moderate predicted_rating)
- **Moderate engagement** (33% engagement rate)
- **No revenue** (informational content)
- **New user** (first-time visitor)
- **Action:** Secondary recommendation - good for discovery but not top priority

---

## Key Takeaways

1. **`rank` and `predicted_rating`** are the primary sorting/filtering fields
2. **`engagement_rate`** indicates content quality and relevance
3. **`total_revenue`** shows commercial value
4. **`user_type`** helps customize recommendation strategy
5. **`engaged_sessions`** shows depth of interest

---

## Questions?

For more information about the recommendation system, see:
- `README.md` - System overview and setup
- `CHANGELOG.md` - Recent changes and updates

