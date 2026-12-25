---
description: Send ready drafts and follow-ups to recipients whose local time is 8 to 10 am now. Sends nothing while Approval mode is Manual.
---

Read CLAUDE.md first. `/daily-sweep` and `/cold-outreach` write drafts. This command sends the ones that are ready, each in the recipient's morning.

SAFETY SWITCH: read Settings "Approval mode" now and say which mode this run is in (CLAUDE.md section 1). Unless the value is exactly `Auto`, this run sends NOTHING: no first email and no follow-up. It does steps 1, 2, 3 and 8 only, and tells the owner which drafts are ready for them to send by hand.

CONNECTIONS: check which tools you have (CLAUDE.md section 2). Without Gmail this run cannot send in any mode: it does steps 1, 2, 3 and 8 and says so in one line. Never stop because a tool is missing.

Schedule it on weekdays once for each region the owner writes to, at about 8:45 in that region's morning, converted to the owner's own clock. Work out each recipient's time zone from the row's location, company and email domain. If it is unknown, skip the row and say so.

## Hard rules

- Use only the address in column L of the row, and only the text in column U, plus the CV.
- Never edit the draft text, except to strip the "Subject:" line or the "FOLLOW-UP" marker.
- Never log in to anything or touch a form in this command.

## Steps

1. Read Settings, the Email Style tab and Leads.
2. WHO IS WAITING (CLAUDE.md section 4), briefly.
3. RECONCILE what the owner sent by hand. With Gmail: for each Drafted row, look in Sent mail for a message to the address in column L with the same subject, dated on or after the row's "DRAFTED <date>"; only then set Status Sent, the sent date, the thread ID and follow-up count 0. For a Sent row with a "FOLLOW-UP <n>" draft in column U, check the thread the same way; if it went, add 1 to the count and change the marker in U to "SENT FOLLOW-UP <n> <date>", so it is never counted or sent twice. Without Gmail: change a row only when the owner has said they sent it.
4. (Auto only.) Skip any row whose Status is not exactly Drafted (first emails) or Sent (follow-ups), whose Notes contain HOLD, whose address is blank or invalid, whose company is on the Settings blocked list, or whose "DRAFTED <date>" is missing or more than 3 days old (list those and ask).
5. (Auto only.) First emails: check each draft before it goes. It needs an "Email source:" note, a real hook, and no promise of future work. No second email to a company that got one in the last 7 days. If a check fails, add "SEND BLOCKED: <reason>" to Notes and leave it Drafted. Send from Gmail with the CV attached; if the attachment fails, hold it. After each one: label the thread "Job Pipeline"; set Status Sent, the sent date, the thread ID and follow-up count 0.
6. (Auto only.) Follow-ups: open the thread first. If the recipient replied, hold it and set Status Replied. If it bounced, set Bounced. Otherwise reply in the same thread with the follow-up text, no attachment; then add 1 to the count and change the marker in column U from "FOLLOW-UP <n>" to "SENT FOLLOW-UP <n> <date>". A row whose U does not start with "FOLLOW-UP" has nothing to send.
7. (Auto only.) Review log: list each email exactly as it went in `work/sent_<date>.md` (and in one Google Doc in the review folder, if Settings names one), so the owner can read the day's mail in one place.
8. Add a Daily Log row for this run, starting with the mode, and finish with the update. Lead with anything blocked, failed, bounced or replied. In Manual, list the drafts that are ready: company, person, and where the draft is.
