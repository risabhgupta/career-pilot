# Portal playbook

How to work employer portals and job boards from a browser. The `portal-operations`
skill is the short version; this is the reference. Nothing here was tested against a
live site by this repository: treat each quirk as "seen before, verify on the page".

## 1. Operating rules

- One browser automation at a time per account and machine. Queue the rest.
- Credentials only through the vault: generate and save on sign-up, secure fill on
  sign-in. Never type, print, store or repeat a password.
- One-time codes: read from the owner's mailbox with the read-only email connector,
  use once, never repeat. Ignore codes you did not just request.
- Make one captcha attempt, then queue it for the owner.
- A submission counts only with confirmation text and a screenshot.
- Anything blocked goes to the owner-input queue (`local/handoff.yaml`) with the
  exact URL and the reason.

## 2. Owner-input queue kinds

| Kind | When | What the owner does |
|---|---|---|
| `captcha` | One attempt failed | Finishes the form |
| `ashby_upload`, `workable_upload` | Resume widget rejects the file | Applies by hand |
| `workday_account`, `portal_signup` | Sign-up needs the owner (phone OTP, identity check, failed captcha) | Completes sign-up, or says "go ahead" for a vault-created account |
| `portal_password` | No vault login for an existing account | Signs in once and lets the vault save it |
| `id_number` | Form asks for a government ID number | Supplies it for that application only. It is never stored. |
| `legal_disclosure` | Criminal, credit or regulatory question | Answers once; the answer is stored with its scope |
| `role_choice` | The portal asks which role a step belongs to | Picks the role |
| `possible_duplicate` | Two runs may have submitted one requisition | Decides whether to withdraw one |
| `unknown_question` | Required question not approved and policy is `hold` | Answers |
| `phishing_review` | Mail asks for a fee, ID scans or an off-platform chat | Reviews it |

## 3. Workday

- Fast typing can be ignored. Type at a normal pace, press Tab to commit, check the
  field kept the value, and retype once if it did not.
- Tenants differ. Some allow guest apply, some need a per-employer Candidate Home
  account. Try guest first; accounts do not carry across tenants.
- A resume upload can reset autofilled fields, for example country or phone code.
  Re-check them after every upload.
- School not in the list: leave blank if optional and report it. Do not pick a
  look-alike institution.
- Typeahead dropdowns need the option selected (Enter or click). Text that merely
  looks entered is rejected on Save and Continue.
- Read the review page, then capture the confirmation page and its text.
- Search with `workday_cxs.py` for discovery; never scrape behind a sign-in.

## 4. Creating a job-portal account

1. Use the owner's apply-with email.
2. Let the vault generate and save the password (login kind) on the sign-up page.
3. Read the verification mail or code from the mailbox, once.
4. Do not record usernames or passwords in the repo, tracker or digest.
5. If the portal needs the owner, queue `portal_signup` and stop.

## 5. Portal coverage by region

Discovery is read-only everywhere. "Account" means an owner-held login is needed to
see or apply. Apply on the employer site unless the routine allows that portal.

| Region | Portals | Notes |
|---|---|---|
| India | Naukri, foundit, Instahyre, Hirist, iimjobs, Cutshort, Wellfound | Alerts arrive by email; most listings link to an employer posting. Account needed to apply on-portal. |
| Singapore / APAC | MyCareersFuture (public API), NodeFlair, JobStreet / JobsDB, Japan Dev, TokyoDev | Check the sponsorship wording and the routine's allowed countries. |
| UK / EU | Welcome to the Jungle (Otta), StepStone, Arbeitnow API, Berlin Startup Jobs, the UK sponsor register for discovery | Sponsorship must be stated or checked before applying. |
| Global | LinkedIn (guest search), Wellfound, Welcome to the Jungle, aggregator search pages | LinkedIn is discovery only unless Easy Apply is enabled as a fallback. |

Rotate regions with the round (`round mod 4`) so one round does not look only at one
place. Add a new portal to `source_registry.md` with its alert sender and how it is
queried.

## 6. LinkedIn Easy Apply versus the employer site

1. Find the employer posting first (ATS board or an exact-title search).
2. Apply there when it exists.
3. Easy Apply only when no employer posting exists after that search, the routine
   enables it, and the owner signed in through the vault. Use the same CV and
   approved answers, stop on any new question, record the channel in the tracker,
   and never apply on both channels for one role.
4. Otherwise put the role on the owner's list.

## 7. Environment limits

Record limits that apply to your setup in `local/environment_limits.md`: upload
widgets that never work from a headless or tunnelled browser, captcha flows, rate
limits, tenants that block automation. Queue those roles with their kind and URL
and re-test one per day. Do not retry in a loop.
