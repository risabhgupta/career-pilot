---
name: profile-presence
description: >-
  Use when the owner wants their LinkedIn, GitHub or Medium/blog profile
  improved, "decorated", aligned with their CV, or wants technical articles
  that build a hiring presence. Covers headline, about, featured, skills,
  GitHub profile README and pinned repos, Medium bio and article ideas drawn
  from real CV projects.
license: MIT
metadata:
  version: "1.0"
  bot: linkedin-job-manager
---

# Profile presence (LinkedIn, GitHub, Medium)

Every claim must match the CV or the candidate profile. Never invent
projects, metrics or employers. Never generate synthetic photos of the owner;
use a real photo they supply. Respect any "do not name employer X" rule in the
answer bank and describe that work generically ("a large FinTech company").

## LinkedIn (default read-only; change only what the owner approves, item by item)

- **Headline (≤220 chars):** title | specialism | domains | 1 proof point.
  For example: `Senior Software Engineer | Distributed Systems & Payments | Scaled platform to 1B req/day | GenAI`.
- **About:** 3 short paragraphs. What you build, 3-4 quantified wins, what you
  want next. End with the stack keywords.
- **Experience:** use the CV bullets, keeping dates and titles identical to the CV.
- **Skills:** pin the top 3 target skills, with ~30-50 total that match target job descriptions.
- **Open to Work:** set titles and locations to the routine criteria. Make it
  visible to recruiters only if the owner is currently employed.
- **Featured:** articles, talks, GitHub repos.
- Hand the owner a ready-to-paste text file rather than editing it yourself,
  unless they ask you to edit.

## GitHub

- Profile README in the repo named after the username: a one-line headline,
  an About section with 4-6 quantified bullets, a tech-stack badge row, links
  (LinkedIn, blog), and optional stats cards. Keep the visuals light.
- Pin 4-6 repos that show the target stack, each with a README, a description and topics.
- Bio, location, website and social links should match the CV.
- Archive or delete clutter only with the owner's explicit approval, naming each repo.
- Personal access tokens: create them only on request, with the narrowest
  scopes and an expiry. Deliver the token as a file, never in chat or a repo.

## Medium / blog

- Bio of 160 characters or fewer, aligned to the headline. Write an About page.
  Use a custom handle when available.
- Articles: pick CV projects with a design story (replay testing,
  retries/idempotency, migrations, scaling). Structure each as problem →
  constraints → design (with a diagram) → trade-offs → results → lessons.
  Use generic employer wording if the owner asks for it. Add 5 tags and an
  original cover image or diagram.
- Publish only after the owner approves the final draft.

## Deliverables

A short change list for each platform (before → after), the links, and
anything still waiting on the owner.
