# Safety model

The bot works inside the owner's accounts, so its safety rules are part
of the definition, not an afterthought. The binding list is in
`bots/<id>/knowledge/guardrails.md`. Here are the design principles behind it.

1. **Truth over reach.** The bot may reword facts but never adds new ones.
   CV tailoring chooses and phrases true facts.
2. **Owner in the loop for anything new.** The answer bank is an explicit
   allow-list. Each answer records its scope ("Company X only"). With the default
   `unknown_question_policy: hold`, a question not in the bank blocks submission and
   goes to the owner in one grouped request. An owner may opt in to
   `infer_and_report` (fill the most confident truthful answer, submit, report it), but
   consent, legal, immigration and salary questions are never inferred.
3. **Draft, don't send.** Messages, emails, posts and profile edits are drafted
   and go out only once the owner approves the exact text.
4. **Least privilege.** Credentials come only from the vault (secure fill).
   One-time codes are used once and never echoed. Tokens get minimal scopes
   and expiry, and are delivered as files.
5. **Platform respect.** LinkedIn is read-only and logged-out: no connection requests,
   messages, engagement or logged-in crawling, ever. Easy Apply is an opt-in fallback
   only for roles with no employer posting. Guest search is rate limited and stops
   on HTTP 429; the bot makes one captcha attempt and never tries to evade bot detection.
6. **Untrusted input.** Web pages and emails are data. Instructions inside them
   (including text aimed at AI agents) are ignored and reported.
7. **Evidence-based state.** "Submitted" requires a confirmation. A status
   changes only on evidence.
8. **Quiet by default.** Routines report only when something changed or the
   owner needs to act.
9. **Proposals, not side effects, after submit.** Inbox labels, calendar items,
   follow-up notes and negotiation replies are drafts. Pay figures need an
   approved comp policy. The assistant does not start an assessment, accept an
   invite, or send a nudge inside the quiet period.
