---
name: referral-finder
description: Identify mutual connections at target companies via LinkedIn; draft personalized referral request messages; track referral asks and outcomes; suggest alumni networks to join
capabilities: [browser, web_search, file_storage]
---

# referral-finder

## Purpose

Find warm introductions and referral opportunities at target companies. Referrals have 10-20x higher response rates than cold applications, making this one of the highest-ROI job search activities.

## Key Statistics

- **Referral response rate:** 30-50% (vs. 2-5% for cold applications)
- **Referral interview rate:** 20-30% (vs. 5-10% for cold)
- **Time-to-response:** 2-3 days (vs. 7-14 days for cold)
- **Hire rate:** Referrals 4x more likely to be hired

## When to use

- Before applying to a company (find referral first)
- When application hasn't received response in 7+ days (find insider contact)
- For target companies (dream companies list)
- Quarterly to expand network proactively

## Process

### 1. Identify Target Companies

From:

- `local/tracker.md` - companies you're interested in
- `local/target_companies.yaml` - dream companies list
- Job search results - companies with matching roles

### 2. Find Connections (Read-Only)

**1st-degree LinkedIn connections:**

- Search candidate's LinkedIn connections for people at target company
- Filter by relevant departments (Engineering, Product, Hiring)
- Prioritize: same team > same function > same company

**2nd-degree connections (mutual connections):**

- Find mutual friends who know someone at target company
- Alumni from same school
- Former colleagues from previous companies

**Alumni networks:**

- University alumni working at target company
- Bootcamp/program alumni
- Professional association members

**GitHub/Open Source:**

- Developers who contribute to same projects
- People who star/fork your repositories
- Conference co-speakers/attendees

### 3. Connection Assessment

**Strong connections (ask directly):**

- Worked together previously
- Interacted recently (last 6 months)
- Strong professional relationship
- Same team/project experience

**Moderate connections (warm intro via mutual):**

- 2nd-degree via strong mutual connection
- Alumni from same program
- Same interest group/community
- Interacted occasionally

**Weak connections (network building first):**

- 2nd-degree via weak mutual
- Same school but different years/majors
- Just connected, no interaction
- **Don't ask for referral yet** - build relationship first

### 4. Generate Referral Request Messages

**Principles:**

- **Personalize:** Mention specific connection (how you know them, common experience)
- **Be specific:** Which role, why you're interested, what you bring
- **Make it easy:** Provide resume, offer to send info they need
- **Respect their time:** Keep it short, give them an out
- **Follow up:** Thank them regardless of outcome

**Template for Strong Connection:**

```markdown
Subject: Catching up + asking for a favor

Hi [Name],

Hope you're doing well! I saw you're at [Company] now - congrats! I remember you mentioning you were interested in [related topic from past conversation].

I'm currently exploring opportunities and came across the [Role] opening at [Company]. Given my experience with [relevant experience that matches role], I think it could be a great fit. The work your team is doing on [specific project/tech] really aligns with my interests.

Would you be open to referring me or introducing me to the hiring manager? I'd be happy to send over my resume and any other info that would be helpful. No pressure if the timing isn't right!

Would love to catch up either way - how's [specific thing about their life/work]?

Thanks!
[Your Name]
```

**Template for Alumni Connection:**

```markdown
Subject: Fellow [University] alum interested in [Company]

Hi [Name],

I hope this message finds you well. I'm a fellow [University] [program] alum (class of [year]) and saw you're currently at [Company] as a [their role].

I'm exploring opportunities in [field] and came across the [Role] opening at [Company]. I'm particularly interested because of [specific reason related to company mission/tech/product].

My background is in [brief relevant experience]. I'd love to learn more about your experience at [Company] and, if you think I'd be a good fit, would greatly appreciate a referral.

I'm happy to share my resume or hop on a quick call if that would be helpful.

Thanks for considering!

Go [school mascot]!
[Your Name]
```

**Template for 2nd-Degree (via mutual friend):**

```markdown
To mutual friend:

Subject: Quick favor - intro to [Person] at [Company]?

Hi [Friend Name],

Hope all is well! I saw you're connected with [Person] at [Company] on LinkedIn. I'm currently looking for roles in [field] and [Company] has a [Role] opening that seems like a great match.

Would you be comfortable making an intro? I know [Person] is in [their department] - happy to send you a blurb about my background if that would help.

Totally understand if the timing isn't right. Thanks for considering!

[Your Name]
```

### 5. Track Referral Pipeline

Track in `local/referrals.md`:

```markdown
# Referral Pipeline

## Active Referral Asks

### Acme Corp - Senior SWE
- **Asked:** Jane Smith (1st-degree, former teammate) on 2025-01-15
- **Status:** Awaiting response
- **Follow-up:** 2025-01-18 (3 days)
- **Outcome:** TBD

### StartupXYZ - Staff Engineer
- **Asked:** John Doe (alumni, CS 2016) on 2025-01-12
- **Status:** Agreed to refer, submitted 2025-01-13
- **Internal tracking ID:** REF-12345
- **Outcome:** Phone screen scheduled 2025-01-17 ✅

## Warm Network Building

### MegaCorp Inc
- **Target role:** Principal Engineer
- **Connections found:** 3 (2nd-degree via Sarah Chen)
- **Action:** Engage with their content, comment on posts
- **Target ask date:** 2025-02-01 (after 2 weeks of engagement)

## Completed Referrals

### TechCo - Backend Engineer
- **Referrer:** Bob Wilson
- **Date:** 2024-12-20
- **Outcome:** Interview → Offer → Declined (chose another company)
- **Thank you sent:** 2025-01-05

## Referral Success Metrics
- **Total asks:** 15
- **Agreed to refer:** 12 (80%)
- **Led to interview:** 7 (58% of referrals)
- **Led to offer:** 2 (29% of interviews)
- **Conversion rate:** 13% (referral ask → offer)
```

### 6. Network Building Activities

**For target companies where you don't have connections:**

1. **Alumni search:** LinkedIn Alumni tool for your school
2. **GitHub:** Search "company:target-company location:city" on GitHub
3. **Conferences:** Attend industry conferences where they present
4. **Content engagement:**
   - Follow their engineering blog
   - Comment thoughtfully on their posts
   - Share their content with your takes
5. **Open source:** Contribute to their OSS projects
6. **Meetups:** Attend local meetups where their engineers speak

**Timeline for cold → warm:**

- Engage with content: 2-4 weeks
- Comment on 3-5 posts meaningfully
- Share one of their articles with your perspective
- **Then** send connection request with personalized note
- **Wait 2 weeks** after connecting
- **Then** ask for referral or informational chat

### 7. Informational Interview Requests

**When to use:**

- No open role, but want to learn about company
- Building relationship before asking for referral
- Career advice from someone in target role

**Template:**

```markdown
Subject: Informational chat about [Company/Role]?

Hi [Name],

I'm exploring opportunities in [field] and came across your profile. I'm really impressed by your work on [specific project/post/achievement].

I'd love to learn more about your experience at [Company] and your perspective on [technical area or career path]. Would you be open to a brief 20-minute call sometime in the next few weeks?

I'm particularly interested in [specific question about their work/company]. I know your time is valuable, so happy to work around your schedule.

Thanks for considering!

[Your Name]
```

## Referral Etiquette

### DO

- ✅ Personalize every request
- ✅ Make it easy for them (provide resume, talking points)
- ✅ Give them an out ("No pressure if timing isn't right")
- ✅ Thank them regardless of outcome
- ✅ Update them on results
- ✅ Offer to return the favor in the future
- ✅ Respect their time (keep initial ask short)

### DON'T

- ❌ Mass message 20 people at same company
- ❌ Ask for referral immediately after connecting (cold)
- ❌ Send generic copy-paste messages
- ❌ Ghost them after they help you
- ❌ Ask for multiple roles at once
- ❌ Pressure them or make them uncomfortable
- ❌ Lie about your connection (don't pretend you're close if you're not)

## Follow-Up Strategy

**After referral request:**

- Day 3-4: Gentle follow-up if no response
- Day 7: Final follow-up, then move on
- After 2 no-responses: Don't ask again

**After referral submitted:**

- Week 1: "Any updates from your side?"
- Week 2: "Still in process, will keep you posted"
- After interview: "Had interview, went well! Thanks again"
- After outcome: "Got offer/rejection - appreciate your help!"

**Keep them updated:**

- Referrers want to know outcome (reflects on them)
- Brief updates: "Phone screen scheduled", "Moving to final round"
- Always close the loop: "Accepted offer" or "Decided to go elsewhere"

## Output

**Generated files:**

- `local/referrals.md` - tracking all referral asks
- `local/referral_messages_[company].md` - draft messages per company
- `local/network_map.yaml` - connections at target companies

**Metrics to track:**

- Referral ask success rate (% who agree to refer)
- Referral → interview rate
- Referral → offer rate
- Average time from referral to interview

## Integration

- **Auto-apply cycle:** Before applying, check if referral exists
- **Company research:** Automatically find connections at new target companies
- **Tracker:** Link referral to application record
- **Analytics:** Compare referral vs. cold application success rates

## Safety

- **Read-only by default:** Don't send messages without owner approval
- **Respect LinkedIn limits:** Don't scrape aggressively
- **Privacy:** Don't share candidate info without permission
- **No spam:** Don't mass message connections

## Expected ROI

**Scenario:** Candidate has 500 LinkedIn connections

- **Target companies:** 20
- **1st-degree connections found:** 15 (across 12 companies)
- **Referral asks sent:** 15
- **Agree to refer:** 12 (80%)
- **Lead to interview:** 7 (58%)
- **Lead to offer:** 2 (29%)

**Effort:** 2-3 hours to identify connections + write personalized messages
**Outcome:** 2 offers from 15 referrals (13% conversion)

**Compare to cold applications:**

- 100 cold applications
- 5 interviews (5%)
- 1-2 offers (20-40% interview → offer)

**Conclusion:** 15 referrals ≈ 100 cold applications, but WAY less time
