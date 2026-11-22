---
name: analytics-optimizer
description: Analyze application metrics, track success rates by source/resume version, identify optimization opportunities, and provide data-driven recommendations for improving interview conversion rates
capabilities: [file_storage, http]
---

# analytics-optimizer

## Purpose

Tracks and analyzes job application performance metrics to identify what's working and what needs adjustment. Monitors response rates, interview conversion, source quality, and provides actionable recommendations.

## When to use

- After every 25-50 applications to check performance
- Weekly for trend analysis
- When response rate drops below 5%
- Before making strategy changes
- To identify top-performing resume versions or sources

## Key metrics tracked

1. **Response Rate** (North Star): (Responses ÷ Applications) × 100%
   - Target: 5-10% is strong, <5% needs immediate attention
   - Track by: source, resume version, company size, role type, time period

2. **Application-to-Interview Rate**
   - Benchmark: Most job seekers get 1 interview per 6 applications (~17%)
   - Your target: 5-10%+ shows strong materials

3. **Interview-to-Offer Rate**
   - Benchmark: ~37% of candidates with ≥1 interview receive an offer
   - Track conversion through each stage

4. **Source Quality Scores**
   - Response rate by source (LinkedIn, job boards, referrals, ATS APIs)
   - Time-to-response by source
   - Interview rate by source

5. **Resume Version Performance**
   - Which version gets most responses
   - Version effectiveness by role type
   - ATS match scores

6. **Drop-off Analysis**
   - Applied → No Response
   - Recruiter Screen → Rejected
   - Interview → Rejected
   - Offer → Declined

7. **Time-Based Patterns**
   - Best days/times to apply
   - Response time distribution
   - Application velocity vs. quality trade-off

## Data sources

- `local/tracker.md` - primary application log
- `local/analytics.yaml` - computed metrics and historical trends
- `local/company_history.yaml` - per-company application records
- Email reconciliation data from job-digest skill

## Process

### 1. Data collection

```yaml
# Read tracker entries
- Parse application records (company, role, source, date, status, resume_version)
- Extract email response timestamps
- Calculate time-to-response for each application
- Categorize by source, version, company attributes
```

### 2. Metric computation

```python
# Core calculations
response_rate = (num_responses / num_applications) * 100
interview_rate = (num_interviews / num_applications) * 100
offer_rate = (num_offers / num_interviews) * 100

# By dimension
response_by_source = group_by(applications, 'source')
response_by_version = group_by(applications, 'resume_version')
response_by_role_type = group_by(applications, 'role_type')

# Time trends
weekly_response_rate = compute_rolling_average(7_days)
monthly_trend = compare_to_previous_period()
```

### 3. Anomaly detection

- Alert if response rate drops >30% from baseline
- Flag sources with 0% response after 20+ applications
- Identify resume versions underperforming by >50%
- Detect if interview-to-offer rate drops below 20%

### 4. Recommendations

**If response rate < 5%:**

- Resume needs optimization (keywords, ATS formatting)
- May be applying to mismatched roles
- Cover letter/application answers need work
- Consider narrowing target criteria

**If interview rate low but response rate OK:**

- Recruiter screening issues
- Phone screen preparation needed
- Salary expectations may be misaligned

**If offer rate low but interview rate OK:**

- Interview preparation needs work
- Technical skills gap
- Behavioral interview training
- May be interviewing for wrong level

**Source optimization:**

- Double down on sources with >10% response rate
- Reduce or stop sources with <2% after 30+ applications
- Prioritize referrals (typically 10-20x higher response)

**Resume version optimization:**

- Use version with highest response rate for similar roles
- A/B test versions on similar companies
- Retire underperforming versions after 50 applications

### 5. Output format

Create `local/analytics_report_{date}.md`:

```markdown
# Job Search Analytics Report
Generated: {{date}}
Period: {{start_date}} to {{end_date}}

## Summary
- Total Applications: 150
- Response Rate: 7.3% ⬆ (+1.2% from last period)
- Interview Rate: 4.7%
- Offers: 2
- Active Interviews: 5

## North Star Metric: Response Rate
Current: 7.3% (Target: 5-10%) ✅ STRONG
Trend: ⬆ Improving (+1.2% week-over-week)

## Performance by Source
| Source | Apps | Responses | Rate | Trend |
|--------|------|-----------|------|-------|
| Referrals | 10 | 4 | 40.0% | ⬆ |
| LinkedIn Guest | 45 | 5 | 11.1% | ➡ |
| Greenhouse Jobs | 30 | 2 | 6.7% | ⬇ |
| Indeed | 40 | 1 | 2.5% | ⬇ STOP |
| Job Board X | 25 | 0 | 0.0% | ❌ STOP |

## Resume Version Performance
| Version | Apps | Responses | Rate | Use For |
|---------|------|-----------|------|---------|
| technical-v2 | 70 | 8 | 11.4% | Backend/Infrastructure |
| leadership-v1 | 30 | 3 | 10.0% | Staff+ roles |
| generalist-v1 | 50 | 2 | 4.0% | Retire ❌ |

## Conversion Funnel
Applied (150) → Responded (11) → Screened (7) → Interviewed (5) → Offer (2)
   100%          7.3%              4.7%            3.3%           1.3%

Drop-off points:
1. Applied → Response: 139 lost (93% drop) - **FOCUS HERE**
2. Response → Screen: 4 lost (36% conversion OK)
3. Interview → Offer: 3 lost (40% conversion OK)

## Time Analysis
- Best days to apply: Tuesday (12% response), Wednesday (10%)
- Worst days: Friday (3%), Sunday (1%)
- Optimal time: 6-10am candidate timezone
- Average time-to-response: 5.2 days

## Actionable Recommendations

### URGENT (Do This Week)
1. ❌ STOP applying via Indeed and Job Board X (0-2.5% response)
2. ⬆ INCREASE referral asks (40% response rate!)
3. ✅ USE technical-v2 resume for all backend roles
4. 🗑 RETIRE generalist-v1 resume (underperforming)

### HIGH PRIORITY
1. Response rate is strong (7.3%) - keep current approach
2. Focus applications Tue-Thu mornings for best results
3. LinkedIn guest search performing well - continue
4. Interview prep is working (40% offer rate is excellent)

### EXPERIMENTS TO TRY
1. Test leadership-v1 on 20 more Staff+ roles
2. Try applying within 24h of job posting (freshness test)
3. Add quantified achievements to generalist resume and retest
4. Request 5 more referrals this week (highest ROI)

## Pipeline Health
- Need 3x interviews in pipeline for 1 offer (benchmark)
- Current: 5 active interviews → Expect 1-2 offers ✅
- Keep applying to maintain 10+ active opportunities

---
*Track your next 25 applications and re-run this analysis to measure improvement.*
```

## Parameters

```yaml
# From candidate_profile preferences
analysis_window: 30  # days to analyze
min_sample_size: 20  # minimum applications before recommending changes
alert_threshold: 0.05  # response rate below this triggers urgent alert
```

## Output

- Updated `local/analytics.yaml` with computed metrics
- Generated `local/analytics_report_{date}.md` for user review
- Alerts/recommendations logged to tracker or digest

## Integration

The job-digest skill should include analytics summary in weekly reports:

- Current response rate + trend
- Top 3 recommendations
- Pipeline health check

The auto-apply-job-cycle skill should:

- Avoid sources flagged as "STOP"
- Prefer sources with >10% response rate
- Use best-performing resume version for each role type
- Apply during optimal time windows

## Notes

- Requires at least 20-30 applications before meaningful analysis
- Compare to benchmarks: 5-10% response, 17% interview, 37% offer
- Quality > Quantity: 20-30 targeted apps often outperform 200 spray-and-pray
- Update metrics after each digest run (daily)
- Run full report weekly or after every 50 applications
