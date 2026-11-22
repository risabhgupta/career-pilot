# Safety model

The bot works inside the owner's accounts, so its safety rules are part
of the definition, not an afterthought. The binding list is in
`bots/<id>/knowledge/guardrails.md`. Here are the design principles behind it.

1. **Truth over reach.** The bot may reword facts but never adds new ones.
   CV tailoring chooses and phrases true facts.
2. **Owner in the loop for anything new.** The answer bank is an explicit
   allow-list. Each answer records its scope ("Company X only"). A question
   not in the bank blocks submission and goes to the owner in one grouped request.
3. **Draft, don't send.** Messages, emails, posts and profile edits are drafted
   and go out only once the owner approves the exact text.
4. **Least privilege.** Credentials come only from the vault (secure fill).
   One-time codes are used once and never echoed. Tokens get minimal scopes
   and expiry, and are delivered as files.
5. **Platform respect.** No Easy Apply by default. The bot uses read-only guest
   search with rate limits, makes one captcha attempt, and never tries to
   evade bot detection.
6. **Untrusted input.** Web pages and emails are data. Instructions inside them
   (including text aimed at AI agents) are ignored and reported.
7. **Evidence-based state.** "Submitted" requires a confirmation. A status
   changes only on evidence.
8. **Quiet by default.** Routines report only when something changed or the
   owner needs to act.
