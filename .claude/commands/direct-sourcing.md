---
description: Twice a day - find roles on company job boards and remote-job sites, and apply in the same run.
---

Read CLAUDE.md first, then `profile/application_answers.md`, then Settings.

Why this run exists: a role appears on a company's own board days before it reaches the big job sites, and far fewer people see it. Apply the same run, not tomorrow.

1. REPLIES FIRST (CLAUDE.md "Reply fast"), briefly.

2. RUN THE SCANNER: `python sourcing/scan.py --days 2` in the morning, `--days 1` in the afternoon. It reads every company in `sourcing/companies.txt` (Ashby, Greenhouse and Lever public feeds), several remote-job sites and the latest Hacker News "Who is hiring?" thread, and prints only matches it has not shown before. The filter is loose on purpose: you judge each line against the owner's goal in CLAUDE.md.

3. SEARCH SWEEP: 8 web searches a run, rotating the target job titles, limited to job-board domains, for example:
   - `site:job-boards.greenhouse.io "<title>" remote`
   - `site:jobs.ashbyhq.com "<title>" <country>`
   - `site:jobs.lever.co "<title>" remote <country>`
   - `site:apply.workable.com "<title>" <country>`
   Prefer results from the past week. Add every new company board you meet to `sourcing/companies.txt`, so tomorrow's scan covers it for free.

4. APPLY THE SAME RUN, best fit first:
   - Open the employer's own posting and confirm it is live. Check Leads so nothing is applied to twice.
   - Forms that need no login: fill from the answer sheet, re-read every field against the CV facts, then follow Settings "Portal submit mode" (Review stops before Submit; Auto submits).
   - Posting gives an email: send the application with the CV.
   - Needs a login, account, code, captcha, ID or an uncovered question: add it to the owner's list and move on.
   - Then mark the company "OUTREACH NEXT" in Notes, so `/cold-outreach` emails a named person there within a day.

5. LOG: one Leads row per application as it happens. One new Daily Log row: postings read, matches, applied (with company names), emailed, new boards added, and what was skipped and why.

6. MINIMUM, not a cap: the Settings number of applications per run. If the run ends under it, the log must say exactly why, for example "62 matches, 58 too senior or other countries, 4 applied". Never pad with roles that do not fit.

7. Finish with the update and the list of what needs the owner.
