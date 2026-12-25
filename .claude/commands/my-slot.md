---
description: Evening - the owner's 20-minute slot. One short list of everything only they can do, rebuilt from the tracker.
---

Read CLAUDE.md first. Rebuild the list from the tracker (local files: `python tools/tracker.py today`) and from Gmail if it is connected, not from memory.

SAFETY SWITCH: read Settings "Approval mode" now and say which mode this run is in (CLAUDE.md section 1). This run sends no first email and no follow-up in either mode. Unless the value is exactly `Auto`, it also sends no reply, touches no live form and submits nothing.

CONNECTIONS: check which tools you have and use the stand-ins in CLAUDE.md section 2 for the rest. Never stop because a tool is missing.

1. WHO IS WAITING first (CLAUDE.md section 4).

2. Build one list, most urgent first, of things only the owner can do:
   - Deadlines within 48 hours: tests, assignments, forms that close.
   - Replies and interview invitations waiting for their answer. The draft is already written; say where.
   - Emails drafted and waiting for them to send, as one line with the count and where they are.
   - Form answers ready to paste, and forms filled and waiting for their final click.
   - Logins, new accounts, one-time codes, captchas and ID fields.
   - Questions the answer sheet does not cover. Once answered, add the answer to the sheet so it is never asked again.

3. Before listing anything, do it yourself if the rules allow. Leave out routine progress and anything a later run will handle.

4. One line each: company first, what to do in one plain sentence, how long it takes, the link or file.

5. Ask what the owner has done by hand since the last run, and mark those rows:
   - a first email sent: Status Sent with the date
   - a follow-up sent: add 1 to the follow-up count, and change the marker in column U to "SENT FOLLOW-UP <n> <date>"
   - a reply answered: "ANSWERED <date>" at the start of Notes
   - a form submitted: Status Applied with the date (never Sent, which would start follow-ups)

6. While the owner is at the computer, and only if Approval mode is Auto: fill any forms that were waiting on a login they have just done. Click Submit only if Approval mode is Auto AND Portal submit mode is Auto; otherwise the owner clicks it.

7. Add a Daily Log row for this run, then finish with the update. If nothing is open, say "Nothing needs you today."
