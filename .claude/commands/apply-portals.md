---
description: Fill application forms for open roles in the Leads tab, in the owner's signed-in browser.
---

Read CLAUDE.md first. `profile/application_answers.md` is the only source for form answers beyond the CV facts. If the browser is not connected, stop and say so.

Settings "Portal submit mode" decides the last click:
- **Review** (default): fill everything, stop before Submit, and list the tab for the owner.
- **Auto**: click Submit once every check below passes.

BATCH RULE: never pause the run to ask a question. Fill every eligible form in its own tab, one after another. Anything that needs the owner gets a note and its tab left open, and the run moves on. At the end give one review list.

## Which roles

Leads rows with Status New whose job link points to an employer's careers site or application system. Skip rows marked HOLD, roles that fail the Settings skip rules, anything older than 60 days, and a second application to the same company within 7 days.

## For each role

1. Open the posting. Confirm it is open; read the full description. If closed, set Status Closed.
2. Sign in with the saved session only. If the site needs a login or new account, note "NEEDS LOGIN" and move on. Never type or choose a password.
3. Fill the form from the CV facts and the answer sheet only:
   - Upload the CV. If the site parses it into fields, check every field.
   - Free-text questions: 80 to 150 plain words tied to this role and two CV facts with numbers. Save each answer under `work/applications/`.
   - Diversity questions: use the answer sheet; otherwise "Prefer not to say".
   - A question the answer sheet does not cover: leave it blank, note "NEEDS ANSWER: <question>", move on.
   - Declarations and consents: tick only if the answer sheet authorises it.
   - Online tests that start immediately: never start them. Note "TEST INVITE".
4. Captcha or bot check: never solve it. Note "NEEDS CAPTCHA" and move on.
5. Final check: every field matches the CV or answer sheet, the right CV is attached, nothing is inflated, and the role matches the Leads row.
6. Submit (Auto) or stop at the review page (Review).
7. Record in Leads: Applied with the date and reference, or "READY TO SUBMIT" with the site name.

## End of run

Add a Daily Log row: roles checked, applied, ready for the owner, skipped with reasons. Lead the summary with what needs the owner.
