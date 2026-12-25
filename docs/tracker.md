# The tracker

The tracker is the single source of truth. Every run reads it first and writes what it did.

Keep it as plain CSV files in `tracker/` (the default) or as a Google Sheet. The columns are the same either way. `/setup` creates it for you. The exact layout lives in one place, `tools/tracker.py`; print it with `python tools/tracker.py layout`.

## Tabs (or files)

| Tab | Local file | What it holds |
|---|---|---|
| Leads | `leads.csv` | One row per role or person contacted |
| Daily Log | `daily_log.csv` | One row per run: date, counts, a note |
| Settings | `settings.csv` | The safety switch, targets and limits |
| Email Style | `email_style.csv` | Your voice: rules and example lines |
| Sources | `sources.csv` | Firms whose careers pages the morning run checks |
| Learnings | `learnings.csv` | What the weekly review proposes; you approve or reject |

## Leads columns

| Col | Name | Notes |
|---|---|---|
| A | ID | L001, L002, ... Never reused |
| B | Date found | |
| C | Channel | Company job board, Remote job site, Startup cold email, Firm cold email, Portal |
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
| O | Sent date | yyyy-mm-dd |
| P | Reply date | yyyy-mm-dd |
| Q | Thread ID | The Gmail thread, used to find replies |
| R | Next follow-up | A formula in the Sheet. No run writes here. Local files: `python tools/tracker.py due` |
| S | Follow-ups sent | |
| T | Notes | "Email source: ...", the hook, holds, what the reply said |
| U | Draft email | Starts with "Subject:" or "FOLLOW-UP" |

## Settings

| Setting | Starts as | Meaning |
|---|---|---|
| Approval mode | Manual | Manual: nothing is sent, no form is touched; everything waits as a draft. Auto: runs may send. |
| Portal submit mode | Review | Review: forms wait for your Submit click. Auto counts only when Approval mode is Auto. |
| Reply mode | Draft | Draft: every reply waits for you. Auto counts only when Approval mode is Auto. |
| Pay floor | empty | Private. Used to choose roles, never quoted. |
| Applications per sourcing run | 5 | A minimum, never a cap |
| Cold emails per day | 5 | A minimum, never a cap |
| Follow-up gap in working days | 4 | |
| Maximum follow-ups per lead | 2 | |
| Skip rules | empty | Years of experience, required qualifications, countries |
| Blocked companies | empty | Never contacted |
| Send-from address | empty | Your own address; the daily update goes here |
| Review folder | empty | Optional Google Drive folder for the day's sent mail |
| Runs scheduled | empty | The commands you have scheduled, for the nightly check |

Only you change the three modes. A value that is missing or misspelt is treated as the safe one.

## Useful commands for local files

```
python tools/tracker.py today     who is waiting for you, follow-ups due, drafts and forms ready
python tools/tracker.py check     duplicate IDs, unknown statuses, an address with no source
python tools/tracker.py due       follow-ups due today
python tools/tracker.py summary   contacted, replied and interviews, by channel
```
