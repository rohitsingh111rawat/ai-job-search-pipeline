---
description: Prepare and fill application forms for open roles in the Leads tab. In Manual it writes the answers to a file and touches no form.
---

Read CLAUDE.md first, then `profile/my_facts.md`. `profile/application_answers.md` is the only source for form answers beyond those facts.

SAFETY SWITCH: read Settings "Approval mode" and "Portal submit mode" now and say what you found (CLAUDE.md section 1).
- Unless Approval mode is exactly `Auto`: touch no live form. Type nothing into it, attach no CV, press no Next or Continue. Write the answers to `work/applications/<lead ID>-<company>.md` for the owner to paste, and note "ANSWERS READY, DRAFTED <date>".
- Approval mode Auto, Portal submit mode Review: fill the form, stop before the final button, and list the tab for the owner. Tell the owner once that a site may already keep what was entered.
- Submit yourself only if Approval mode is Auto AND Portal submit mode is Auto, once every check below passes.

CONNECTIONS: check which tools you have (CLAUDE.md section 2). Without the browser extension, do the "answers to a file" route for every role, in any mode. Never stop because a tool is missing.

BATCH RULE: never pause the run to ask a question. Work through every eligible role, one after another. Anything that needs the owner gets a note, and the run moves on. At the end give one review list.

## Which roles

Leads rows with Status New whose job link points to an employer's careers site or application system. Skip rows marked HOLD, rows already marked "ANSWERS READY" or "READY TO SUBMIT" (in Auto, take those up again only if their "DRAFTED <date>" is within 3 days; otherwise list them and ask, because the owner may have submitted by hand), companies on the Settings blocked list, roles that fail the Settings skip rules, anything older than 60 days, and a second application to the same company within 7 days.

## For each role

1. Open the posting. Confirm it is open; read the full description. If closed, set Status Closed.
2. Write the answers to `work/applications/<lead ID>-<company>.md`, from the facts and the answer sheet only (if the form's questions cannot be read, write the usual ones and mark the rest "NEEDS ANSWER"):
   - Free-text questions: 80 to 150 plain words tied to this role and two facts with numbers.
   - Diversity questions: use the answer sheet; otherwise "Prefer not to say".
   - A question the answer sheet does not cover: leave it blank, note "NEEDS ANSWER: <question>", move on.
3. In Manual, or without a browser: stop here for this role.
4. (Auto only.) Sign in with the saved session only. If the site needs a login or new account, note "NEEDS LOGIN" and move on. Never type or choose a password.
5. (Auto only.) Fill the form from the file. Upload the CV; if the site parses it into fields, check every field. Declarations and consents: tick only if the answer sheet authorises it. Online tests that start immediately: never start them; note "TEST INVITE". Captcha or bot check: never solve it; note "NEEDS CAPTCHA" and move on.
6. (Auto only.) Final check: every field matches the facts or the answer sheet, the right CV is attached, nothing is inflated, and the role matches the Leads row.
7. (Auto only.) Submit only if both settings are Auto; in every other case stop at the review page.
8. Record in Leads: Applied with the date and reference, "READY TO SUBMIT" with the site name, or "ANSWERS READY" with the file name.

## End of run

Add a Daily Log row: the mode, roles checked, applied, ready for the owner, skipped with reasons. Finish with the update; lead with what needs the owner.
