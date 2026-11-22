# Application Accuracy Validation Rules

Pre-flight checks to prevent common auto-apply mistakes and ensure application quality.

## Validation Categories

### 1. Salary Expectations

**Rule:** Salary should be within ±20% of market rate for role/location

**Checks:**

- Extract salary from job description
- Compare to candidate's target salary (from profile preferences)
- Validate against market data (Glassdoor, Levels.fyi, Salary.com)

**Thresholds:**

- ✅ **PASS:** Within ±20% of market median
- ⚠️ **WARN:** ±20-30% of market (review recommended)
- ❌ **FAIL:** >30% gap (skip application or flag for review)

**Examples:**

- Job offers $150k, market median $140k → PASS (within 20%)
- Job offers $100k, market median $140k → WARN (29% below market)
- Job offers $200k, candidate expects $100k → FAIL (candidate underpriced)

### 2. Required Skills Match

**Rule:** Candidate must have ≥60% of required skills

**Checks:**

- Extract "Required" or "Must have" skills from job description
- Match against candidate skills list
- Weight by skill importance (more weight to frequently mentioned skills)

**Thresholds:**

- ✅ **PASS:** ≥60% match
- ⚠️ **WARN:** 40-59% match (consider if growth role)
- ❌ **FAIL:** <40% match (poor fit)

**Examples:**

- Job requires [Java, Spring, Kafka, AWS, Docker] (5 skills)
- Candidate has [Java, Spring, AWS, GCP, Kubernetes] (3/5 match) → 60% PASS
- Candidate has [Python, Django, PostgreSQL] (0/5 match) → FAIL

### 3. Years of Experience

**Rule:** Candidate experience within ±2 years of requirement

**Checks:**

- Extract YoE requirement from job title/description
- Calculate candidate total experience from profile
- Account for seniority level mismatch

**Thresholds:**

- ✅ **PASS:** Within ±2 years
- ⚠️ **WARN:** 2-4 years gap (may stretch)
- ❌ **FAIL:** >4 years gap

**Examples:**

- Job: "5+ years required", Candidate: 7 years → PASS
- Job: "Senior (5-8 years)", Candidate: 3 years → WARN (2 years short)
- Job: "Principal (10+ years)", Candidate: 3 years → FAIL (7 years short)

**Special cases:**

- If job says "or equivalent experience," pass if candidate has 60% skills match
- If candidate has advanced degree, count as +2 years experience

### 4. Location & Remote Eligibility

**Rule:** Job location matches candidate preferences

**Checks:**

- Extract location requirement (onsite/hybrid/remote, city)
- Match against candidate location preferences
- Check visa/sponsorship requirements

**Thresholds:**

- ✅ **PASS:** Exact match or remote-eligible
- ⚠️ **WARN:** Hybrid when candidate prefers remote (ask)
- ❌ **FAIL:** Onsite location not in candidate's list, no relocation

**Examples:**

- Job: "Remote US", Candidate: "Remote US" → PASS
- Job: "San Francisco onsite", Candidate: [SF, NYC] → PASS
- Job: "London onsite", Candidate: "Remote only, US" → FAIL

### 5. Visa Sponsorship

**Rule:** If candidate needs sponsorship, job must offer it

**Checks:**

- Check if candidate requires sponsorship (from preferences)
- Scan job description for "sponsorship available" or "must be authorized to work"
- If unclear, mark as WARN for manual review

**Thresholds:**

- ✅ **PASS:** Candidate doesn't need sponsorship OR job offers it
- ⚠️ **WARN:** Job unclear about sponsorship
- ❌ **FAIL:** Job explicitly says "no sponsorship" and candidate needs it

### 6. Education Requirements

**Rule:** Hard education requirements must be met

**Checks:**

- Extract education requirement (BS, MS, PhD required/preferred)
- Match against candidate education
- "Preferred" is not a blocker

**Thresholds:**

- ✅ **PASS:** Meets "required" education OR equivalent experience
- ⚠️ **WARN:** Lacks "preferred" education
- ❌ **FAIL:** Lacks "required" education with no workaround

**Examples:**

- Job: "BS in CS required", Candidate: BS in CS → PASS
- Job: "BS required", Candidate: Self-taught + 8 years exp → PASS (equivalent)
- Job: "PhD required", Candidate: BS → FAIL (unless "or equivalent")

### 7. Security Clearance

**Rule:** If job requires clearance, candidate must have or be eligible

**Checks:**

- Scan for "Top Secret", "Secret", "must be US citizen" keywords
- Check candidate citizenship/clearance status (if provided)

**Thresholds:**

- ✅ **PASS:** Has clearance OR eligible to obtain
- ❌ **FAIL:** Clearance required, candidate not eligible

### 8. Travel Requirements

**Rule:** Candidate willing to meet travel requirements

**Checks:**

- Extract travel requirement (10% travel, 50% travel, frequent travel)
- Match against candidate preferences

**Thresholds:**

- ✅ **PASS:** ≤25% travel or candidate accepts travel
- ⚠️ **WARN:** 25-50% travel (review)
- ❌ **FAIL:** >50% travel and candidate prefers no travel

### 9. Seniority Level Match

**Rule:** Job seniority aligns with candidate level

**Checks:**

- Classify job: Junior, Mid, Senior, Staff, Principal, etc.
- Compare to candidate's current level + target level
- Allow applying to same level or one level up

**Thresholds:**

- ✅ **PASS:** Same level or +1 level
- ⚠️ **WARN:** +2 levels (stretch role)
- ❌ **FAIL:** -1 level (step down) unless candidate opts in

**Examples:**

- Candidate: "Senior SWE", Job: "Staff SWE" → PASS (+1 level)
- Candidate: "Senior SWE", Job: "Principal" → WARN (+2 levels)
- Candidate: "Senior SWE", Job: "Mid-level SWE" → FAIL (step down)

### 10. Industry/Domain Match

**Rule:** If job requires specific domain expertise, candidate should have it

**Checks:**

- Extract industry keywords (fintech, healthcare, e-commerce, etc.)
- Match against candidate domain experience
- General software skills transfer across industries (don't be too strict)

**Thresholds:**

- ✅ **PASS:** Domain match OR transferable skills
- ⚠️ **WARN:** No domain match but candidate has related experience
- ❌ **FAIL:** Highly specialized domain (e.g., medical devices) with no relevance

## Confidence Scoring

Combine all validation checks into overall confidence score:

```python
confidence = (
    salary_check * 0.15 +
    skills_match * 0.30 +
    experience_check * 0.20 +
    location_check * 0.10 +
    sponsorship_check * 0.10 +
    education_check * 0.05 +
    clearance_check * 0.05 +
    travel_check * 0.03 +
    seniority_check * 0.02
)
```

**Thresholds:**

- **≥70%:** Auto-apply ✅
- **50-69%:** Review queue (flag for user) ⚠️
- **<50%:** Skip application ❌

## Review Queue

Applications with <70% confidence go to `local/review_queue.md`:

```markdown
## Application Review Queue

### [Company Name] - [Role Title]
- **Confidence:** 65%
- **Posted:** 2 days ago
- **Why flagged:** Salary 25% below market, missing 2/5 required skills

**Validation Results**

- ❌ Salary: $100k (market: $130k, -23%)
- ⚠️ Skills: 60% match (missing Kafka, Redis)
- ✅ Experience: 5 years (requires 3-5)
- ✅ Location: Remote (matches preference)

**Recommendation:** SKIP unless you're willing to negotiate salary or learn Kafka quickly.

[Apply Anyway] [Skip] [Customize & Apply]
```

## Truthfulness Checks

**Never auto-fill with false information:**

- ❌ Don't say "Yes" to skills candidate doesn't have
- ❌ Don't inflate years of experience
- ❌ Don't claim certifications candidate hasn't earned
- ❌ Don't say "authorized to work" if sponsorship needed
- ❌ Don't agree to terms candidate hasn't reviewed (arbitration, non-compete)

**When uncertain:**

- Leave form field blank and flag for manual review
- Add to review queue with explanation
- Do NOT submit application until owner reviews

## Form Field Validation

### Common auto-fill mistakes to prevent

1. **Salary expectation** = exact current salary (may lowball)

   - ✅ Use target_salary_min from preferences
   - ✅ Or market rate + 10-15%

2. **Years of experience** = rounded up aggressively

   - ✅ Calculate exactly from experience dates
   - ❌ Don't claim 10 years when candidate has 7

3. **Skills checkboxes** = check all that sound relevant

   - ✅ Only check if explicitly listed in candidate skills
   - ❌ Don't check "Expert in X" if candidate is beginner

4. **Availability** = "immediately" when candidate is employed

   - ✅ Use notice_period from preferences (usually 2 weeks)
   - ✅ Or "2-4 weeks" if currently employed

5. **Cover letter** = generic template

   - ✅ Customize per job with specific role details
   - ✅ Mention 2-3 matching qualifications
   - ❌ Don't use same boilerplate for every job

## Implementation

Auto-apply cycle should:

1. **Pre-screen** job posting with validation rules
2. **Calculate confidence score** (0-100)
3. **Route to queue** if score <70%
4. **Auto-apply** if score ≥70% and all required fields can be truthfully filled
5. **Log validation results** to tracker

Example validation log entry:

```yaml
- company: Acme Corp
  role: Senior Backend Engineer
  applied: 2025-01-15
  validation:
    confidence: 85
    checks:
      salary: pass (within 10% of market)
      skills: pass (80% match)
      experience: pass (5 years, requires 3-5)
      location: pass (remote)
      sponsorship: pass (not needed)
      seniority: pass (senior → senior)
    auto_applied: true
```

## Review Cadence

- Check review queue daily
- Approve/reject flagged applications
- Update validation thresholds based on results
- Track false positive rate (good jobs incorrectly skipped)
