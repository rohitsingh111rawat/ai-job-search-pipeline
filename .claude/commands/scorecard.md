---
description: Night - daily scorecard. What was sent, what came back, who is still waiting, and which runs did not happen.
---

Read CLAUDE.md and Settings. This run only reads, except for its own Daily Log row. It sends nothing but its own update, in either Approval mode; say which mode the day ran in.

CONNECTIONS: check which tools you have and use the stand-ins in CLAUDE.md section 2 for the rest. Never stop because a tool is missing.

1. Count today's numbers from the tracker (and Gmail, if connected), never from memory: replies received, replies still waiting for the owner, follow-ups, cold emails, applications by source. Count today's rows by their dates; `python tools/tracker.py summary` gives all-time totals by channel, and `python tools/tracker.py today` gives what is still open. In Manual, count "drafted and waiting for the owner" separately from "sent".

2. Add one new Daily Log row named "scorecard" with the day's totals. Never rewrite another run's row.

3. RUN CHECK. Settings "Runs scheduled" lists the commands the owner has scheduled. For each one, is there a Daily Log row from it today? If a scheduled run did not happen, or more than 70% of today's applications came from one source, the update starts with one plain line saying so, with the reason from the log. If there is no log row, say "the scheduled task may be off or the app was closed". If "Runs scheduled" is empty, skip this check. Never hide a zero.

4. Write the scorecard in plain words, one number per line:
   - Replies received: n, with the company names
   - Still waiting on you: the top 3
   - Follow-ups sent or drafted: n
   - Cold emails sent or drafted: n
   - Applications sent or prepared: n, by source
   - Tomorrow: the plan in one line

5. On Sundays add a weekly review:
   - Sends, replies and positive replies for each kind of outreach.
   - Reply rate split by firm type and by subject style.
   - Count only leads at least 5 days old. With fewer than 10 sends in a group, say "too few to judge".
   - Three lines: what is working, what is not, one concrete change for next week. Write it in the Learnings tab marked "PROPOSED". The owner decides.

6. Finish with the update (CLAUDE.md section 7).
