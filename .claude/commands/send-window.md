---
description: Send ready drafts and follow-ups to recipients whose local time is 8 to 10 am now.
---

Read CLAUDE.md first. `/daily-sweep` writes drafts into the Leads tab. This command sends the ones that are ready, each in the recipient's morning.

Schedule it on weekdays at several times so each region gets its own window, for example (times in IST): 05:47 for East Asia, 08:47 for India, 10:47 for the Gulf, 13:47 for the UK and Europe, 19:47 for the US east coast. Work out each recipient's time zone from the row's location, company and email domain. If it is unknown, skip the row and say so.

## Hard rules

- Send only to the address in column L of the row. Send only the text in column U, plus the CV.
- Never edit the draft text, except to strip the "Subject:" line or the "FOLLOW-UP" marker.
- If Settings "Approval mode" is Manual, send nothing except follow-ups on rows without HOLD.
- Never log in to anything or submit a form in this command.

## Steps

1. Read Settings, the Email Style tab and Leads.
2. Skip any row whose Status is not exactly Drafted (first emails) or Sent (follow-ups), whose Notes contain HOLD, whose address is blank or invalid, or whose company is on the Settings block list.
3. First emails: check each draft before sending. It needs an "Email source:" note, a real hook, and no promise of future work. Do not send to a company that got an email in the last 7 days. If a check fails, add "SEND BLOCKED: <reason>" to Notes and leave it Drafted.
4. Send from Gmail with the CV attached. If the attachment fails, do not send.
5. After each send: label the thread "Job Pipeline"; set Status Sent, the sent date, the Gmail thread ID and follow-up count 0.
6. Follow-ups: open the thread first. If the recipient replied, do not send; set Status Replied. If it bounced, set Bounced. Otherwise reply in the same thread with the follow-up text, no attachment, and add 1 to the count.
7. Review log: if anything was sent, create one Google Doc in the review folder listing each email exactly as sent, so the owner can read the day's mail in one place.
8. Add a Daily Log row for this run and finish with a summary. Lead with anything blocked, failed, bounced or replied.
