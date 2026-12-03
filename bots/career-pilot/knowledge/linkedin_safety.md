# LinkedIn Safety & Rate Limit Guidelines

> **Status (v0.4.0):** Career Pilot no longer sends connection requests, messages or
> engagement on LinkedIn, and does not use the owner's logged-in session for discovery or
> referral search. The rate-limit and ban-avoidance material below is kept as background
> for owners who run their own tooling; the bot itself follows `guardrails.md`.

Based on 2025-2026 industry research and LinkedIn Terms of Service.

## Rate Limits (Safe Thresholds)

### Connection Requests

- **Free accounts:** 15-25 requests per day (safe zone)
- **Premium accounts:** 20-30 requests per day
- **Weekly cap:** ~100-150 connections per week
- **DANGER ZONE:** 40+ requests/day = high risk of throttling
- **Acceptance rate threshold:** <20-25% triggers progressive limits

### Messages

- **Free accounts:** 20-40 direct messages per day
- **Premium accounts:** 50-75 messages per day
- **InMail (Premium):** Varies by subscription tier

### Profile Views

- **Safe limit:** 50-100 profile views per day
- **Danger zone:** 200+ views/day

### Search & Discovery

- **Guest search:** 3-5 searches per session, rate-limited by IP
- **Logged-in search:** More permissive but still monitored
- **Avoid:** Rapid-fire searches, bot-like patterns

## Warm-Up Protocol

**New accounts or inactive accounts need gradual ramp-up:**

### Week 1-2: 30-40% of maximum

- 10 connections/day
- 15 messages/day
- 30 profile views/day

### Week 3-4: 50-60% of maximum

- 15 connections/day
- 25 messages/day
- 50 profile views/day

### Week 5+: 70-80% of maximum (NEVER 100%)

- 20 connections/day
- 35 messages/day
- 70 profile views/day

**Established accounts (>6 months active):** Can start at 70% of max

## Human Behavior Mimicry

### Business Hours Only

- **Active hours:** Mon-Fri, 9am-6pm in account holder's timezone
- **NO activity:** Sat-Sun, holidays, 11pm-7am
- **Lunch break:** Reduce activity 12pm-1pm

### Randomization

- **Timing:** Vary send times ±30 minutes
- **Volume:** Don't send exactly N items every day (vary 15-25, not always 20)
- **Intervals:** 5-15 minute gaps between actions, not instant

### Natural Patterns

- **Morning burst:** 30% of daily activity 9-11am
- **Afternoon lull:** 20% of activity 1-3pm
- **Late afternoon:** 50% of activity 3-6pm

## Acceptance Rate Monitoring

**Critical metric:** LinkedIn throttles accounts with low acceptance rates

### Thresholds

- **Healthy:** >30% acceptance rate
- **Warning:** 20-25% acceptance rate (may see limits)
- **Danger:** <20% acceptance (progressive throttling)

### Recovery Strategy

If acceptance drops below 25%:

1. **STOP** sending new connection requests for 7 days
2. Only connect with 1st-degree mutual connections
3. Personalize ALL requests (no generic templates)
4. Focus on warm leads (engaged with your content, same groups)

## LinkedIn Easy Apply

**Default: DISABLED** unless owner explicitly enables

### Risks

- High volume applications = account flagged as bot
- Less targeted applications = poor response rates
- Many job seekers report bans after using Easy Apply automation

### Safe Usage (if enabled)

- Max 10 Easy Apply per day
- Only for roles >80% match
- Always customize the application

## Detection & Bans

### What Gets Flagged

- Same action repeated at exact intervals
- Activity outside normal hours or on weekends
- Very high volume in short time
- Using known automation tool signatures (browser extensions)
- Multiple accounts from same IP

### Warning Signs

- "You're viewing profiles too fast" message
- Weekly invitation limit reduced unexpectedly
- Invitation button grayed out before hitting normal limits
- Account temporarily restricted

### If Restricted

1. **STOP** all automation immediately
2. Wait 7-14 days (cooldown period)
3. Verify identity (may need to provide ID)
4. Resume at 20% of previous volume
5. Gradually increase over 4 weeks

## Safe Automation Checklist

✅ **DO:**

- Respect daily limits (stay at 70-80% of max)
- Restrict to business hours
- Randomize timing and volume
- Monitor acceptance rate weekly
- Take weekends off
- Warm up new accounts gradually
- Use guest search for read-only discovery
- Personalize connection requests

❌ **DON'T:**

- Send exactly N requests every day at same time
- Automate on weekends or late night
- Ignore low acceptance rates
- Use LinkedIn Easy Apply automation without limits
- Run automation 24/7
- Use same message template for all connections
- Scrape profiles aggressively
- Create multiple accounts from same device

## Recommended Limits for Job Search Bot

**Conservative (default):**

- LinkedIn guest search: OK (read-only, no login)
- Profile updates: Max 1 per week (manual review)
- Connection requests: 0 (not automated)
- Messages: Draft only (owner approval)
- Easy Apply: Disabled

**Moderate (opt-in):**

- Guest search: OK
- Connection requests: 15/day, Mon-Fri, 9am-5pm, >80% personalized
- Messages: 20/day drafts for owner review
- Easy Apply: 5/day, >85% match threshold

**Aggressive (high risk, not recommended):**

- Connection requests: 25/day
- Messages: 40/day
- Easy Apply: 15/day
- **WARNING:** Account suspension risk >10%

## Sources & References

- LinkedIn Community Policy (2025)
- [LinkedIn Automation Without Getting Banned: 2026 Guide](https://expandi.io/blog/generate-leads-through-linkedin-automation-tools-without-getting-banned/)
- [LinkedIn Automation Limits 2026: Safe Daily & Weekly Caps](https://www.linkedhelper.com/blog/linkedin-automation-limits)
- [Navigating LinkedIn's 2025 Automation Rate Limits](https://ec2-18-217-23-157.us-east-2.compute.amazonaws.com/blog/automation-rate-limits/)

---

**Updated:** 2025-01-15
**Next review:** 2025-04-15 (quarterly check for policy changes)
