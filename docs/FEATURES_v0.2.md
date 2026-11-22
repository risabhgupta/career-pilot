# Feature Overview - Version 0.2.0

**LinkedIn Job Manager Bot** - Your data-driven job search automation assistant.

---

## 🎯 Core Philosophy

**Quality over Quantity:** 20-30 targeted, well-matched applications outperform 200 spray-and-pray submissions.

**Data-Driven:** Track what works (response rates, top sources, best resume versions) and optimize continuously.

**Safety First:** Respect LinkedIn rate limits, never misrepresent, always truthful.

---

## 📊 Analytics & Metrics

### What You Get

- **Response rate tracking** (north-star metric: 5-10%)
- **Performance by source** (LinkedIn, referrals, boards)
- **Resume version comparison** (which performs best)
- **Conversion funnel** (applied → response → interview → offer)
- **Time analysis** (best days/times to apply)
- **Actionable recommendations** (stop/continue/increase)

### Key Insights

```text
✅ Your response rate: 7.3% (target: 5-10%) - STRONG
⚠️ STOP: Indeed (2.5% response after 40 apps)
⬆️ INCREASE: Referrals (40% response rate!)
📊 USE: technical-v2 resume (11.4% response vs 4.0% generalist)
```

### How It Works

1. Parses your tracker markdown into structured data
2. Computes metrics by dimensions (source, version, day, role type)
3. Compares to benchmarks (industry averages)
4. Generates weekly reports with specific actions

**Benchmark:** 20-30 targeted applications → 1 offer (37% interview-to-offer rate)

---

## 📄 Resume Optimization

### A/B Testing System

Create multiple targeted resume versions:

- **Technical:** Backend/systems roles (emphasizes scale, architecture, Kafka/Redis)
- **Leadership:** Staff+/management (emphasizes team building, strategy, delivery)
- **GenAI Specialist:** AI/LLM roles (emphasizes LangChain, RAG, prompt engineering)
- **Full Stack:** Balanced frontend/backend
- **Startup-Focused:** Early stage (emphasizes 0-to-1, velocity, ownership)

### Version Selection

Bot automatically picks best version for each job based on:

- Role keywords
- Historical performance (tracked in analytics)
- Target company type

### Performance Tracking

```yaml
technical-v2:
  applications: 70
  responses: 8
  response_rate: 11.4%  # Winner!

generalist-v1:
  applications: 50
  responses: 2
  response_rate: 4.0%   # Retire this
```

---

## 🎯 ATS Optimization

### Keyword Analysis

- Extracts 1-3 word phrases from job descriptions
- Compares to your resume keywords
- Identifies missing high-priority keywords
- Checks keyword density (target: 2-3 occurrences)

### Match Score (0-100)

```text
85+  = Excellent match (auto-apply)
70-84 = Good match (apply)
60-69 = Moderate (review)
<60  = Poor fit (skip or customize heavily)
```

### Acronym Expansion

Automatically suggests expansions:

- API → API (Application Programming Interface)
- ML → ML (Machine Learning)
- AWS → AWS (Amazon Web Services)

**Why:** 98% of Fortune 500 use ATS. Optimization is critical.

---

## 🛡️ LinkedIn Safety

### Rate Limits (2025-2026 Safe Thresholds)

- **Connection requests:** 15-25/day (free), 20-30/day (premium)
- **Messages:** 20-40/day (free), 50-75/day (premium)
- **Profile views:** 50-100/day
- **Weekly cap:** ~100-150 connections

### DANGER ZONES

- ❌ 40+ connections/day = ban risk
- ❌ <20-25% acceptance rate = throttling
- ❌ Weekend/night activity = bot detection
- ❌ Exact same schedule = pattern detection

### Warm-Up Protocol (New/Inactive Accounts)

```text
Weeks 1-2: 30-40% of max (10 connections/day)
Weeks 3-4: 50-60% of max (15 connections/day)
Week 5+:   70-80% of max (20 connections/day)
```

### Business Hours Only

- **Active:** Mon-Fri, 9am-6pm in your timezone
- **Inactive:** Weekends, holidays, nights
- **Randomization:** ±30 min variance, vary daily volume

### Acceptance Rate Monitoring

```text
>30%:  Healthy ✅
20-25%: Warning (reduce volume) ⚠️
<20%:  Danger (STOP, 7-day cooldown) ❌
```

**Result:** Safe, sustainable automation that won't get banned.

---

## ✅ Application Validation

### Pre-Flight Checks (10 Categories)

1. **Salary:** Within ±20% of market rate
2. **Skills:** ≥60% match to required skills
3. **Experience:** Within ±2 years of requirement
4. **Location:** Matches preferences (remote/hybrid/onsite)
5. **Sponsorship:** Job offers if you need it
6. **Education:** Meets hard requirements
7. **Clearance:** Has or eligible for required clearance
8. **Travel:** Willing to meet requirement (≤25% OK)
9. **Seniority:** Same level or +1 (not step-down)
10. **Domain:** Industry match or transferable

### Confidence Scoring

```python
confidence = weighted_sum(all_checks)

≥70%: Auto-apply ✅
50-69%: Review queue ⚠️
<50%: Skip ❌
```

### Review Queue

Flagged applications go to `local/review_queue.md`:

```markdown
### Acme Corp - Senior SWE
Confidence: 65%
Why flagged: Salary 25% below market, missing 2/5 skills

Validation:
❌ Salary: $100k (market: $130k, -23%)
⚠️ Skills: 60% match (missing Kafka, Redis)
✅ Experience: 5 years (requires 3-5)

Recommendation: SKIP unless willing to negotiate
```

**Truthfulness Guarantee:** Never auto-fills false info. Leaves uncertain fields blank.

---

## 🏢 Company Intelligence

### Application History

Tracks every application to each company:

- Total applications
- Response rate
- Last application date
- Cooldown period
- Interview history

### Auto-Blacklist Triggers

1. **3 applications, 0 responses** → 1-year cooldown
2. **Rejected after final round** → 6-month cooldown
3. **Low Glassdoor rating** (optional) → skip
4. **Current employer** → permanent blacklist

### Cooldown Policies

```yaml
default: 90 days
after_rejection: 180 days
after_no_response: 90 days
after_interview: 365 days
after_offer_declined: 730 days (2 years)
```

### Per-Company Limits

```yaml
max_lifetime_applications: 5
max_per_year: 2
max_per_quarter: 1
```

**Benefit:** Stop wasting time on companies that never respond.

---

## 🤝 Referral Finding

### Why Referrals Matter

- **Response rate:** 30-50% (vs. 2-5% cold)
- **Interview rate:** 20-30% (vs. 5-10% cold)
- **10-20x higher ROI** than cold applications
- **4x more likely** to be hired

### Connection Identification

Bot finds (read-only):

- 1st-degree LinkedIn connections at target company
- 2nd-degree via mutual friends
- Alumni from your school
- GitHub collaborators
- Same professional associations

### Connection Assessment

```text
Strong (ask directly):
- Worked together previously
- Interacted recently (last 6 months)
- Strong professional relationship

Moderate (warm intro):
- 2nd-degree via strong mutual
- Alumni from same program
- Same interest group

Weak (build relationship first):
- Just connected, no interaction
- DON'T ask yet - engage for 2-4 weeks
```

### Personalized Messages

Bot drafts tailored requests:

- **Strong:** Direct ask with context
- **Alumni:** School connection + career interest
- **2nd-degree:** Intro request to mutual friend

### Referral Pipeline Tracking

```markdown
## Active Referral Asks
- Acme Corp: Asked Jane (1st-degree) on 2026-01-15
  Status: Agreed, submitted → Phone screen scheduled ✅

## Network Building
- MegaCorp: 3 connections found (2nd-degree)
  Action: Engage with content for 2 weeks
  Target ask: 2026-02-01
```

### Expected ROI

```text
15 referral asks
→ 12 agree (80%)
→ 7 interviews (58%)
→ 2 offers (29%)

= 13% conversion (referral ask → offer)

Compare: 100 cold apps → 5 interviews → 1-2 offers
Conclusion: 15 referrals ≈ 100 cold apps, WAY less time
```

---

## 🎤 Interview Preparation

### Generated 24-48h Before Interview

**1. Company Research:**

- Recent news (last 3-6 months)
- Product launches, funding, acquisitions
- Tech stack (blog, GitHub, job posts)
- Culture (Glassdoor, LinkedIn)
- Mission, values, leadership

**2. Interviewer Intel:**

- LinkedIn profiles (role, background, tenure)
- Recent posts they've shared
- Common ground (school, companies)
- Suggested talking points

**3. STAR Stories (5-7):**
Extracted from your experience, formatted as:

```markdown
### Scaled System to Handle 1B Requests/Day

Situation: Platform struggled under 500M req/day
Task: 10x capacity in 3 months
Action:
- Profiled hot paths, found N+1 queries
- Redesigned caching (Redis, 95% hit rate)
- Added circuit breakers, canary rollout

Result:
- 1B requests/day
- Latency: 2s → 150ms
- Cost down 30%
- Zero downtime

Answers: "Optimize system", "Technical challenge"
```

**4. Practice Questions:**

- Technical (system design, coding, debugging)
- Behavioral (STAR format, common questions)
- Role-specific (Staff+, Manager, Specialist)

**5. Salary Data:**

- Levels.fyi research
- Glassdoor reports
- Blind discussions
- Target range, walk-away minimum
- Negotiation scripts

**6. Follow-Up Templates:**

- After phone screen
- After technical round
- After final interview
- Customized with discussion specifics

**Output:** `local/interviews/{company}_{date}_prep.md`

**Key Stat:** 37% of candidates with ≥1 interview receive offer (benchmark)

---

## 📈 Success Metrics

### Response Rate (North Star)

```text
<5%:  Needs immediate optimization ❌
5-10%: Strong, maintain approach ✅
>10%: Excellent, 2x industry average 🌟
```

### Conversion Benchmarks (2025)

```text
Application → Response:  5-10%
Application → Interview: 5-10% (~1 per 6 apps)
Interview → Offer:       ~37%
```

### Referral Boost

```text
Cold Application:
- Response: 2-5%
- Interview: 5-10%

Referral:
- Response: 30-50% (10x higher!)
- Interview: 20-30% (4x higher!)
```

### Application Volume

```text
Target: 20-30 targeted apps → 1 offer
Not: 200 spray-and-pray → frustrated
```

---

## 🔄 Weekly Workflow

### Monday Morning (10 min)

1. Review morning digest
2. Check review queue
3. Send 5-10 referral requests

### Throughout Week

- Bot applies to jobs every 2 hours
- Validation filters out poor fits
- Review queue flags borderline cases

### Friday Afternoon (20 min)

1. Run weekly analytics
2. Review recommendations
3. Update resume versions if needed
4. Plan next week's referrals

### Before Interviews (30 min)

1. Review prep document
2. Practice STAR stories
3. Research interviewers
4. Prepare questions

---

## 🎯 Optimization Loop

```mermaid
graph LR
    A[Apply] --> B[Track]
    B --> C[Analyze]
    C --> D[Optimize]
    D --> A
```

1. **Apply:** Bot applies to matched jobs
2. **Track:** Every application logged with metadata
3. **Analyze:** Weekly analytics report
4. **Optimize:** Stop what doesn't work, double down on what does

**Examples:**

- Indeed: 2.5% response → STOP
- Referrals: 40% response → INCREASE
- Technical resume: 11.4% response → USE MORE
- Generalist resume: 4.0% response → RETIRE

---

## 🛠️ Technical Stack

### Scripts

- **analytics_engine.py** (476 lines): Metrics computation, recommendations
- **optimize_ats.py** (564 lines): Keyword analysis, ATS scoring
- **build_cv.py** (354 lines): ATS-safe .docx generation

### Skills (8 total)

- getting-started-job-assistant
- auto-apply-job-cycle
- ats-cv-builder
- profile-presence
- job-digest
- **analytics-optimizer** (new)
- **interview-prep-assistant** (new)
- **referral-finder** (new)

### Knowledge Files

- guardrails.md (truthfulness rules)
- source_registry.md (10+ ATS APIs, 25+ job boards)
- **linkedin_safety.md** (rate limits, warm-up protocol)
- **validation_rules.md** (10-category pre-flight checks)

### State Files (all in git-ignored local/)

- candidate_profile.yaml
- tracker.md
- answer_bank.md
- **analytics.yaml** (metrics)
- **cv_versions.yaml** (resume variants)
- **linkedin_state.yaml** (rate limit tracking)
- **company_history.yaml** (blacklist)
- **referrals.md** (pipeline)
- **interviews/** (prep docs)

---

## 🔐 Privacy & Safety

### Local-Only Data

✅ All personal data in git-ignored `local/` folder
✅ No cloud upload without explicit user action
✅ Resume, tracker, applications never committed to git

### Truthfulness Guarantees

✅ Never invents facts, skills, or experience
✅ Leaves uncertain form fields blank
✅ Flags new questions for user review
✅ Claims must trace back to profile

### LinkedIn Safety

✅ Respects rate limits (conservative by default)
✅ Business hours only (Mon-Fri 9am-6pm)
✅ No weekend/night activity
✅ Monitors acceptance rate
✅ Gradual warm-up for new accounts

### PII & Secret Scanning

✅ CI pipeline scans for personal data
✅ Gitleaks checks for API keys, passwords
✅ Validation prevents committing sensitive info

---

## 📚 Research-Driven

Based on 15+ industry sources (2025-2026):

- LinkedIn automation safety guidelines
- ATS optimization best practices
- Job search success rates and benchmarks
- Application tracking metrics
- Competitive analysis of AI job tools

**Result:** Production-ready system aligned with current industry standards.

---

## 🚀 What's Next

### Version 0.3.0 (Planned)

- MCP server implementations
- Comprehensive test suite
- Configuration wizard CLI
- Rich HTML reports with charts

### Version 0.4.0 (Planned)

- Multi-bot support (GitHub OSS, learning path, portfolio)
- GDPR compliance features
- Platform policy monitor
- Performance optimization

---

## 💡 Key Takeaways

1. **Quality > Quantity:** 20-30 targeted apps beat 200 random
2. **Referrals = 10x ROI:** Highest-value activity
3. **Track & Optimize:** Response rate is your north-star metric
4. **Safety First:** LinkedIn bans are real - respect limits
5. **Truthfulness Matters:** Short-term gain, long-term pain

**Goal:** Get you interviews for roles that match, without misrepresenting you.

---

**Version 0.2.0 delivers a data-driven, safe, effective job search system that works smarter, not harder.**
