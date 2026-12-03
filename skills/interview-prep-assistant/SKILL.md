---
name: interview-prep-assistant
description: Research company, role, and interviewers; generate STAR stories from candidate experience; prepare practice questions; gather salary data; draft follow-up emails
capabilities: [web_search, http, file_storage, browser]
---

# interview-prep-assistant

## Purpose

Helps candidates prepare thoroughly for upcoming interviews by researching the company, generating relevant STAR stories, preparing technical/behavioral questions, and gathering salary negotiation data.

## When to use

- When interview is scheduled (from calendar or email)
- 1-2 days before interview for optimal preparation time
- After recruiter screen passes to prepare for technical rounds
- Before final round to prepare exec-level questions

## Research Areas

### 1. Company Deep Dive

**Public Company Research:**

- Recent news (last 3-6 months)
- Product launches, acquisitions, funding rounds
- Quarterly earnings, growth metrics
- Press releases, blog posts
- Glassdoor reviews (culture, interview process)
- LinkedIn company page (size, recent hires, focus areas)

**Tech Stack Research:**

- Engineering blog posts
- Open source projects (GitHub)
- Job postings (what technologies they're hiring for)
- StackShare, Crunchbase
- Patents filed (for innovation areas)

**Culture & Values:**

- Mission statement
- Leadership team backgrounds
- Company values (from website)
- Employee testimonials
- Work-life balance indicators (Glassdoor, Blind)

**Generate Brief:**

```markdown
# Interview Prep: [Company Name] - [Role]

## Company Overview
- **Industry:** Fintech
- **Size:** 500 employees, Series C ($120M raised)
- **Founded:** 2018
- **Mission:** Democratize access to financial services

## Recent News (Last 3 Months)
- Launched new credit product (Dec 2024)
- Acquired competitor SmallCo for $50M (Nov 2024)
- Expanded to European market (Oct 2024)

## Tech Stack
- **Backend:** Python (Django), PostgreSQL, Redis, Kafka
- **Cloud:** AWS (Lambda, ECS, RDS)
- **Data:** Snowflake, Airflow, dbt
- **Frontend:** React, TypeScript, Next.js

## Culture Signals
- Glassdoor: 4.2/5 (strong work-life balance, innovative)
- LinkedIn: Hiring aggressively (20 open roles)
- Blog: Heavy focus on code quality, testing, monitoring

## Questions to Ask
1. How does the team balance speed vs. technical debt?
2. What's the biggest technical challenge right now?
3. How do you approach cross-functional collaboration?
4. What does success look like in this role after 6 months?
5. How do you support career growth for senior engineers?
```

### 2. Interviewer Research (if names known)

**For each interviewer:**

- LinkedIn profile (role, background, tenure)
- Recent posts/articles they've shared
- Common ground (same school, previous companies, interests)
- Their role relative to yours (future manager, peer, skip-level)

**Generate Briefing:**

```markdown
## Interviewers

### Jane Smith - Engineering Manager
- **Background:** 5 years at Company, previously at Google
- **Education:** Stanford CS
- **Recent activity:** Posted about team's migration to Kubernetes
- **Common ground:** Both worked at large tech companies
- **Talking points:** Ask about Kubernetes migration, team structure

### John Doe - Staff Engineer
- **Background:** 3 years at Company, tech lead for payments team
- **GitHub:** Contributes to Apache Kafka
- **Blog:** Wrote about event-driven architectures
- **Common ground:** Both interested in distributed systems
- **Talking points:** Ask about event sourcing patterns, scaling challenges
```

### 3. STAR Story Generator

Extract candidate experiences and format as STAR stories for behavioral questions.

**STAR Format:**

- **Situation:** Context, challenge, constraints
- **Task:** What needed to be done, your responsibility
- **Action:** Specific steps you took, decisions you made
- **Result:** Outcome, metrics, impact, learning

**Generate from candidate profile:**

```markdown
## STAR Stories

### Story 1: Scaled System to Handle 1B Requests/Day
**Situation:** Pricing platform struggled under 500M requests/day, latency spiking to 2s

**Task:** As tech lead, needed to 10x capacity without full rewrite (3-month timeline)

**Action:**
- Profiled hot paths, identified N+1 queries and cold cache misses
- Redesigned caching strategy (Redis cluster with 95% hit rate)
- Implemented circuit breakers and graceful degradation
- Added request coalescing for identical concurrent queries
- Rolled out gradually with feature flags and canary analysis

**Result:**
- Scaled to 1B requests/day
- P99 latency dropped from 2s → 150ms
- Reduced infrastructure cost by 30% (better cache hit rate)
- Zero downtime during migration
- Pattern became template for other services

**Behavioral Questions This Answers:**
- "Tell me about a time you optimized a system"
- "Describe a technical challenge you solved"
- "How do you approach performance problems?"

### Story 2: Built GenAI Assistant Answering Pricing Questions
**Situation:** Support team overwhelmed with pricing questions, 2-day response time

**Task:** Build internal tool to answer pricing questions from live data automatically

**Action:**
- Designed RAG pipeline (LangGraph) with pricing docs + live API data
- Used FastAPI for backend, integrated with Slack
- Implemented caching and fallback to human handoff
- Added feedback loop to improve responses

**Result:**
- 80% of questions answered automatically
- Response time: 2 days → 30 seconds
- Support team freed up 15 hours/week
- Expanded to handle billing questions too

**Behavioral Questions This Answers:**
- "Tell me about a time you improved efficiency"
- "How do you identify impactful projects?"
- "Describe an AI/ML project you built"

### Story 3: Reduced Payment Fraud by 15%
**Situation:** Fraud losses increasing, existing rule-based system missed new patterns

**Task:** Improve fraud detection without blocking legitimate transactions

**Action:**
- Added real-time risk signals to authorization flow
- Implemented velocity checks and device fingerprinting
- A/B tested rules to measure false positive rate
- Collaborated with fraud ops team on threshold tuning

**Result:**
- Fraud losses down 15% ($2M annual savings)
- False positive rate unchanged (didn't hurt customer experience)
- Deployed to 100% traffic in 6 weeks
- Fraud team now iterates on rules without engineering

**Behavioral Questions This Answers:**
- "Tell me about a time you balanced trade-offs"
- "How do you work with non-technical stakeholders?"
- "Describe a project with measurable business impact"
```

**Skill generates 5-7 STAR stories covering:**

- Technical challenges
- Cross-functional collaboration
- Leadership/mentorship
- Conflict resolution
- Failed projects + learnings
- Innovation/side projects

### 4. Practice Questions

**Technical Questions (by role type):**

Backend/Systems:

- Design a URL shortener (system design)
- Implement LRU cache (coding)
- Explain CAP theorem and when to choose what (concepts)
- Debug slow SQL query (practical)
- Design rate limiter (system design)

GenAI/ML:

- Explain RAG architecture and trade-offs
- When to use fine-tuning vs. prompt engineering?
- How to evaluate LLM output quality?
- Design a recommendation system
- Explain embedding models

**Behavioral Questions (common):**

- Tell me about a time you disagreed with a teammate
- Describe a project that failed and what you learned
- How do you prioritize when you have too much work?
- Tell me about a time you mentored someone
- Describe your biggest technical achievement

**Role-Specific Questions:**

For Staff+ roles:

- How do you drive technical strategy?
- Tell me about a time you influenced without authority
- How do you handle technical debt decisions?

For Manager roles:

- How do you handle underperformers?
- Describe your engineering management philosophy
- How do you build trust with a new team?

### 5. Salary Negotiation Data

Pay the owner can type, and any counter, comes from `comp-offers`. The sample
below is a shape from an older draft. Do not copy its figures into a form,
a brief or a reply. For the role brief itself, run `interview-brief`
(`scripts/pipeline/brief.py`) and do not fill headcount, funding or news
that the sources do not state.

**Research salary bands:**

- Levels.fyi (by company, level, location)
- Glassdoor salary reports
- Blind (anonymous discussions)
- LinkedIn Salary Insights
- Comparably

**Generate Report:**

```markdown
## Salary Data: Senior Software Engineer at [Company]

### Market Data
- **Levels.fyi:** $160k-$200k base (SF), $140k-$170k (remote)
- **Glassdoor:** $155k-$185k (95 reports)
- **Blind:** Reports of $170k-$190k base + equity

### Your Target
- **Current:** $150k base + $50k equity
- **Target:** $180k base + $60k equity (20% increase)
- **Walk-away:** $165k base (10% increase minimum)

### Negotiation Strategy
1. Let them make first offer (don't anchor low)
2. When asked for expectations: "$160k-$190k depending on total comp"
3. Emphasize total comp, not just base
4. If offer is $170k: "I was hoping for closer to $180k based on market data"
5. Negotiate other benefits: signing bonus, more equity, remote flexibility

### Questions to Ask
- What's the equity grant amount and vesting schedule?
- Is there a performance bonus? What's the target percentage?
- What's the refresh grant policy (ongoing equity)?
- When's the next promotion cycle?
- Are there relocation/remote work benefits?
```

### 6. Follow-Up Email Templates

**After phone screen:**

```markdown
Subject: Thank you - [Your Name] - [Role Title]

Hi [Interviewer Name],

Thank you for taking the time to speak with me today about the [Role] position. I enjoyed learning about [specific thing discussed, e.g., "the team's migration to microservices" or "the new product launch"].

I'm particularly excited about [specific aspect of role that aligns with your experience]. My experience with [relevant experience] would allow me to contribute immediately to [team goal mentioned].

Please let me know if you need any additional information from me. I look forward to the next steps!

Best regards,
[Your Name]
```

**After technical interview:**

```markdown
Subject: Thank you - [Your Name] - [Role Title] Interview

Hi [Interviewer Name],

Thank you for the engaging technical discussion today. I enjoyed working through [problem you solved] and discussing [technical topic].

After our conversation, I researched [something you discussed] further and found [interesting insight or article]. I'd love to continue the conversation about [technical area] if we move forward.

I'm very interested in the role and believe my experience with [relevant tech] would be a strong fit for the team's goals around [team objective].

Please let me know if there's any additional information I can provide.

Best,
[Your Name]
```

**After final round:**

```markdown
Subject: Thank you - [Your Name] - [Role Title] Final Round

Hi [Hiring Manager Name],

Thank you again for the opportunity to meet the team today. I was impressed by [specific thing about team culture, tech stack, or mission].

After our conversations, I'm confident that my background in [relevant experience] aligns well with the team's needs, particularly around [specific challenge discussed]. I'm excited about the possibility of contributing to [company goal or project].

I'm very interested in moving forward and would welcome the chance to discuss next steps.

Thank you,
[Your Name]
```

## Process

1. **Triggered by:** a calendar event or email mentioning an interview, recruiter screen or online assessment (found by the digest or an auto-apply round), OR a manual request
2. **Gather info:** Company name, role, interviewer names (if known), interview type
3. **Research company:** News, tech stack, culture (web search, Glassdoor, LinkedIn)
4. **Research interviewers (only if the invite names them):** logged-out public sources only (web search, talks, public GitHub). Never use the owner's logged-in LinkedIn to view profiles
5. **Generate STAR stories:** Extract from candidate experience, format as STAR
6. **Prepare questions:** Technical + behavioral based on role level
7. **Salary research:** Levels.fyi, Glassdoor (web search)
8. **Output:** Comprehensive prep doc to `local/interviews/[company]_[date]_prep.md`
9. **Reminder:** Send prep doc 24-48 hours before interview

## Parameters

```yaml
interview_date: 2025-01-20T14:00:00
company: Acme Corp
role: Senior Software Engineer
interview_type: technical  # phone_screen | technical | behavioral | final
interviewers: [Jane Smith, John Doe]
interview_round: 2
```

## Output Files

- `local/interviews/acme-corp_2025-01-20_prep.md` - full prep document
- `local/interviews/star_stories.md` - reusable STAR stories library
- `local/interviews/salary_data.yaml` - market research by company/role

## Integration

- **Job digest:** Include upcoming interviews + prep status
- **Calendar:** Auto-trigger prep 2 days before interview
- **Tracker:** Link prep doc to application record

## Notes

- Research is **read-only** - never send messages or connection requests without approval
- STAR stories should be **truthful** - only use real experiences from candidate profile
- Salary data is **estimates** - actual offers vary
- Follow-up emails are **drafts** - owner reviews and sends

## Operating rules (v2)

- **Inputs:** company, role and req id from the tracker row; round type; date and time in
  the owner's time zone; interviewer names only if the invite gives them; the job description
  (from the round files, else fetch the posting again). Candidate facts come only from the
  CV, `local/candidate_profile.yaml` and the answer bank.
- **Assessments** (for example a timed coding platform): note format, duration and proctoring
  rules from the invite. Never open the assessment link; the owner takes it.
- **STAR stories:** 5-7, built only from real facts with their real numbers. Any missing part
  (situation detail, team size, metric) is marked `[owner to fill]`, never invented. Map each
  story to 2-3 behavioural questions.
- **Compensation context:** use only the owner's approved expectations from the answer bank.
  Market ranges may go in the private doc as cited estimates. Flag any interviewer ask outside
  the approved answers for the owner.
- **Sponsorship / relocation:** if the role is overseas, add a line on the company's sponsor
  status (for example from an official sponsor register) and a reminder to confirm sponsorship early.
- **Output:** a private doc (`Interview Prep: <Company> <Role> <YYYY-MM-DD>`), saved locally
  under `local/interviews/` and optionally uploaded to the owner's cloud drive. Send the link
  plus a 3-line summary 24-48 h before the interview and note it in the tracker row.
- **Never:** accept or decline invites, reply to recruiters, join calls, open assessment
  links, invent experience, or put passwords, account details or vault IDs in the doc.
  Prep docs are private; keep employer names out of anything published.
