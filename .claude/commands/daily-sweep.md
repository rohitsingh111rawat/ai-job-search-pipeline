---
description: Morning run - who is waiting for you, follow-up drafts, new roles from firms' own careers pages, email drafts, Daily Log. Drafts only.
---

Read CLAUDE.md first, then `profile/my_facts.md`, `profile/application_answers.md` and the tracker's Settings.

SAFETY SWITCH: read Settings "Approval mode" now and say which mode this run is in (CLAUDE.md section 1). This run drafts in both modes: it never sends a first email or a follow-up and never submits a form. The only thing it may ever send, besides its own update, is a factual reply in step 1, and only when Approval mode is Auto AND Reply mode is Auto. Unless Approval mode is exactly `Auto`, every reply is a draft too.

CONNECTIONS: check which tools you have and use the stand-ins in CLAUDE.md section 2 for the rest. Never stop because a tool is missing.

1. WHO IS WAITING (CLAUDE.md section 4). With Gmail: open every thread in Leads column Q from the last 14 days, then check for replies to "[Job update]" emails. Without Gmail: read every file in `work/inbox/`. Handle each new message in this run and draft the answer.

2. BOUNCES. For any bounce: Status Bounced, note it, never reuse that address.

3. FOLLOW-UPS. For rows with Status Sent whose follow-up date has passed and whose follow-up count is under the Settings maximum (local files: `python tools/tracker.py due`): check for a reply first. If column U already holds an unsent "FOLLOW-UP" draft, leave it. Otherwise write a short follow-up in column U starting with "FOLLOW-UP <n>" (the earlier email stays in the thread or in `work/drafts/`), and add "DRAFTED <date>" to Notes. Under 60 words. It adds one new fact or simply asks if the note reached the right person. Also save it as a draft (in the Gmail thread, or a file in `work/drafts/`).

4. NEW ROLES FROM FIRMS' OWN PAGES. For each firm in the Sources tab, open its own careers page (never a job site's copy of it). Add each fitting open role to Leads with Status New, the job link and the date. Skip roles that fail the Settings skip rules: too senior, a required qualification the owner lacks, stated pay under the floor, wrong country without sponsorship. An empty Sources tab is fine: say so and move on.

5. EMAIL DRAFTS for roles and firms that give a contact address:
   - Find the address on the firm's own site. Note "Email source: <URL>". No address, no draft.
   - Subject: the role plus what the owner brings.
   - Body under 130 words: one line on why this firm, three facts with numbers chosen for the role, one plain ask.
   - Fact check every sentence against `profile/my_facts.md`.
   - Put the text in column U starting with "Subject:" and set Status Drafted. If anything is uncertain, start Notes with "HOLD: <reason>".
   - Also save it as a draft the owner can read: a Gmail draft with the CV attached, or a file in `work/drafts/`. Add "DRAFTED <date>" to Notes.

6. LEARNING. If a reply or rejection today teaches something (a subject line that worked, a firm type that never answers), add one row to the Learnings tab marked "PROPOSED". The owner decides.

7. DAILY LOG. Add one new row for this run: date, counts, and a note starting with the run name, the time and the mode. Say which steps were skipped and why.

8. Finish with the update and the list of what needs the owner (CLAUDE.md sections 7 and 8).
