# Quick Start Guide - Version 0.2.0 New Features

Get started with the powerful new analytics, optimization, and preparation features in under 10 minutes.

## Prerequisites

- Completed v0.1.0 setup (candidate profile, tracker, CV)
- At least 10-20 applications in your tracker for meaningful analytics
- Python 3.10+ installed

---

## 1. Analytics & Metrics (5 minutes)

### Generate Your First Analytics Report

```bash
# Run analytics on your existing applications
python scripts/analytics_engine.py --local-dir local --window-days 30

# This creates:
# - local/analytics.yaml (metrics data)
# - local/analytics_report_2026-11-23.md (full report)
```

### What You'll Get

- **Response rate** (your north-star metric)
- **Top-performing sources** (LinkedIn, referrals, job boards)
- **Best resume version** (if you've used multiple)
- **Optimal days to apply** (based on response data)
- **Actionable recommendations** (what to stop, what to increase)

### Example Insight

```text
⚠️ URGENT: STOP applying via Indeed (2.5% response rate after 40 apps)
✅ SUCCESS: Referrals performing at 40% - increase referral asks!
```

**Next:** Run analytics weekly or after every 50 applications.

---

## 2. Resume A/B Testing (10 minutes)

### Create Multiple Resume Versions

```bash
# Copy template
cp bots/linkedin-job-manager/templates/cv_versions.example.yaml local/cv_versions.yaml

# Edit to match your background
# Keep 2-3 versions you'll actually use:
# - technical (backend/systems roles)
# - leadership (staff+/management roles)
# - specialist (ML/AI, security, etc.)
```

### Generate Each Version

```bash
# Technical version
python skills/ats-cv-builder/scripts/build_cv.py \
  local/candidate_profile.yaml \
  -o local/cv/cv_technical_v2.docx \
  --theme minimal

# Leadership version
python skills/ats-cv-builder/scripts/build_cv.py \
  local/candidate_profile.yaml \
  -o local/cv/cv_leadership_v1.docx \
  --theme band
```

### Track Performance

In your tracker, add `resume_version` column:

```markdown
| Company | Role | Applied | Status | Source | Resume | Updated |
|---------|------|---------|--------|--------|--------|---------|
| Acme | SWE | 2026-01-15 | screened | linkedin | technical-v2 | 2026-01-18 |
```

**Next:** After 30 applications per version, analytics will tell you which performs best.

---

## 3. ATS Optimization (5 minutes per job)

### Analyze Resume vs Job Description

```bash
# Save job description to a file
# Then run ATS optimizer:

python skills/ats-cv-builder/scripts/optimize_ats.py \
  local/candidate_profile.yaml \
  --job-description job_description.txt \
  --output ats_analysis.md

# Review ats_analysis.md for:
# - Match score (target: 70+)
# - Missing keywords
# - Keyword density issues
# - Acronyms to expand
```

### Quick Wins

1. **Add missing keywords** naturally in your resume
2. **Expand acronyms:** "API" → "API (Application Programming Interface)"
3. **Increase density** of under-represented keywords (aim for 2-3x)
4. **Use .docx format** (better ATS parsing than PDF)

**Next:** Optimize resume for each major job category (backend, frontend, ML, etc.)

---

## 4. LinkedIn Safety Setup (2 minutes)

### Configure Rate Limits

```bash
# Copy template
cp bots/linkedin-job-manager/templates/linkedin_state.example.yaml local/linkedin_state.yaml
```

### Set Your Limits (edit local/linkedin_state.yaml)

```yaml
account_info:
  account_type: free  # or premium
  account_age_days: 180  # your actual account age
  warm_up_phase: false  # true if account inactive >6 months

daily_limits:
  connection_requests:
    limit: 20  # Safe default for free account
  messages:
    limit: 35
  profile_views:
    limit: 70

activity_schedule:
  active_days: [1, 2, 3, 4, 5]  # Mon-Fri only
  active_hours_start: "09:00"
  active_hours_end: "18:00"

safety_mode: conservative  # conservative | moderate | aggressive
```

**Key Rules:**

- **Never exceed 25 connection requests/day** (ban risk)
- **No activity on weekends** (looks like bot)
- **Monitor acceptance rate** (keep above 25%)
- **Warm up gradually** if account is new

---

## 5. Company Blacklist (3 minutes)

### Set Up Tracking

```bash
# Copy template
cp bots/linkedin-job-manager/templates/company_history.example.yaml local/company_history.yaml
```

### Add Your Current Employer

```yaml
manual_blacklist:
  - name: "My Current Employer Inc"
    reason: "Current employer"
    permanent: true
```

### Auto-Blacklist Rules (Already Configured)

- **3 applications, 0 responses** → 1-year cooldown
- **Rejected after final round** → 6-month cooldown
- **Max 2 applications/year per company**

**Next:** Bot will auto-update this file and prevent over-applying.

---

## 6. Application Validation (Automatic)

### Review Queue Setup

```bash
# Create review queue file
touch local/review_queue.md
```

### How It Works (Automatic)

When bot finds a job, it:

1. **Validates** salary, skills match, experience, location, etc.
2. **Calculates confidence score** (0-100)
3. **Routes application:**
   - ≥70%: Auto-apply ✅
   - 50-69%: Review queue ⚠️
   - <50%: Skip ❌

### Check Review Queue

```bash
cat local/review_queue.md

# Review flagged applications:
# - See why flagged (salary too low, missing skills, etc.)
# - Decide: [Apply Anyway] [Skip] [Customize]
```

**Benefit:** Prevents wasting time on poor-fit jobs.

---

## 7. Interview Preparation (30 minutes before interview)

### Trigger Prep (Manual or Calendar-Based)

**Manual:**
Tell your bot: "I have an interview with Acme Corp on 2026-01-20 at 2pm for Senior SWE role"

**Output:**

- `local/interviews/acme-corp_2026-01-20_prep.md`

### What's Included

✅ Company research (news, tech stack, culture)
✅ Interviewer backgrounds (LinkedIn, common ground)
✅ 5-7 STAR stories from your experience
✅ Practice questions (technical + behavioral)
✅ Salary data (Levels.fyi, Glassdoor)
✅ Follow-up email templates

**Timing:** Run 24-48 hours before interview for optimal prep time.

---

## 8. Referral Finding (10 minutes per company)

### Find Connections at Target Company

**Manual trigger:**
Tell your bot: "Find referrals at Acme Corp"

**Bot will:**

1. Search your 1st-degree LinkedIn connections
2. Find 2nd-degree via mutual friends
3. Identify alumni from your school
4. Draft personalized referral request messages

### Output

- `local/referrals.md` - tracking file
- Draft messages (strong/moderate/weak connections)

### Best Practices

- **Strong connections:** Ask directly
- **Moderate (alumni):** Personalized request
- **Weak (just connected):** Build relationship first (2 weeks)

**Key Stats:** Referrals have 30-50% response rate vs. 2-5% cold applications.

---

## Weekly Workflow

### Monday Morning (10 minutes)

1. Review morning digest (action items, interviews, deadlines)
2. Check review queue (approve/skip flagged applications)
3. Send referral requests (5-10/week)

### Friday Afternoon (20 minutes)

1. Run weekly analytics report
2. Review recommendations (what to stop, what to increase)
3. Update resume versions if needed
4. Plan next week's referral outreach

### Before Interviews (30 minutes)

1. Review prep document
2. Practice STAR stories
3. Research interviewers on LinkedIn
4. Prepare questions to ask

---

## Success Metrics to Track

### Weekly

- **Response rate:** Aim for 5-10%
- **Applications submitted:** Quality over quantity
- **Referral asks sent:** 5-10/week
- **Active interviews:** Need 3x interviews for 1 offer

### Monthly

- **Interview conversion:** Target 5-10% of applications
- **Top sources:** Double down on what works
- **Resume version performance:** Use best-performing
- **Company blacklist:** Stop wasting time on ghosters

---

## Troubleshooting

### "Not enough data for analytics"

**Solution:** Need at least 10-20 applications. Keep applying!

### "Low response rate (<5%)"

**Solutions:**

1. Run ATS optimizer on resume
2. Narrow target criteria (apply to better-fit roles)
3. Increase referral asks (10-20x higher response)
4. Use best-performing resume version

### "LinkedIn account restricted"

**Solutions:**

1. STOP all automation immediately
2. Wait 7-14 days (cooldown)
3. Resume at 50% of previous volume
4. Check acceptance rate (need >25%)

### "Too many applications in review queue"

**Solutions:**

1. Lower confidence threshold (60% instead of 70%)
2. Broaden target criteria
3. Improve resume (increase ATS match scores)

---

## Next Steps

1. **Run analytics weekly** to track improvement
2. **Experiment with resume versions** (A/B test)
3. **Ask for 5-10 referrals/week** (highest ROI activity)
4. **Optimize for response rate, not volume** (quality beats quantity)

---

## Support

- **Full documentation:** See `ENHANCEMENTS_v0.2.md`
- **Validation:** Run `python scripts/validate.py`
- **Issues:** Report at your repository's issue tracker

**Goal:** 20-30 targeted, optimized applications → 1 offer (industry benchmark)

Happy job hunting! 🎯
