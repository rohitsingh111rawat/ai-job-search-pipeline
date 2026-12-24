# The tracker Sheet

One Google Sheet is the single source of truth. Every run reads it first and writes what it did.

## Tabs

| Tab | What it holds |
|---|---|
| Leads | One row per role or person contacted |
| Daily Log | One row per run: date, counts, a note |
| Settings | Targets, limits and modes (below) |
| Email Style | Your voice: words to use, words to avoid, example emails |
| Sources | Firms whose careers pages the morning run checks |
| Learnings | What the weekly review proposes; you approve or reject |

## Leads columns

| Col | Name | Notes |
|---|---|---|
| A | ID | L001, L002, ... |
| B | Date found | |
| C | Channel | Company job board, Remote board, Cold email, Startup cold email, Portal |
| D | Source detail | Which feed or page, and the date |
| E | Company | |
| F | Role | |
| G | Location | |
| H | Work mode | Remote, hybrid, onsite |
| I | Visa sponsorship | For roles abroad |
| J | Job link | |
| K | Contact name | |
| L | Contact email | Published or verified only |
| M | Fit | 1 to 5 |
| N | Status | New, Drafted, Sent, Applied, Replied, Interview, Rejected, Bounced, Closed, Offer |
| O | Sent date | |
| P | Reply date | |
| Q | Gmail thread ID | Used to find replies |
| R | Next follow-up | A formula. The pipeline never writes here. |
| S | Follow-ups sent | |
| T | Notes | Email source, hook, holds, what the reply said |
| U | Draft email | Starts with "Subject:" or "FOLLOW-UP" |

A formula for column R, with a 4-working-day gap: `=IF(AND(N2="Sent",O2<>""),WORKDAY(O2,4),"")`

## Settings rows

| Setting | Example |
|---|---|
| Pay floor (private, never quoted) | your number |
| Approval mode | Manual or Auto |
| Portal submit mode | Review or Auto |
| Reply mode | Draft or Auto |
| Applications per sourcing run (minimum) | 5 |
| Cold emails per day (minimum) | 10 |
| Follow-up gap in working days | 4 |
| Maximum follow-ups per lead | 2 |
| Skip rules | Years of experience, required qualifications, countries |
| Blocked companies or senders | |
| Send-from address | |
| Review folder (Google Drive ID) | |

Start with Approval mode Manual, Portal submit mode Review and Reply mode Draft.
