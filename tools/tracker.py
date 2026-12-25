"""The tracker: the one place that records every lead, every run and every setting.

Keep it either way:
  Google Sheet   /setup builds it from the layout in this file
  local files    plain CSV files in tracker/ on your computer (no Google account needed)

  python tools/tracker.py init       create tracker/ with headers and safe settings
  python tools/tracker.py layout     print tabs, headers and settings as JSON (used by /setup)
  python tools/tracker.py check      find mistakes: duplicate IDs, unknown statuses, missing email source
  python tools/tracker.py today      who is waiting for you, follow-ups due, drafts and forms ready
  python tools/tracker.py add "Company=Acme" "Role=Analyst" "Channel=Company job board"
  python tools/tracker.py update L003 "Status=Applied" "Sent date=2026-01-15" "Note=ANSWERED 2026-01-15"
                                     ("Note" goes in front of the existing Notes; "Notes" replaces them)
  python tools/tracker.py due        follow-ups that are due today
  python tools/tracker.py summary    what was sent and what came back, by channel

Add --dir <folder> to use a folder other than tracker/.
"""
import argparse, collections, csv, datetime as dt, json, os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

STATUSES = ["New", "Drafted", "Sent", "Applied", "Replied", "Interview", "Rejected", "Bounced", "Closed", "Offer"]

# Column letters A to U are the same in the Google Sheet and in leads.csv.
LEADS = ["ID", "Date found", "Channel", "Source detail", "Company", "Role", "Location", "Work mode",
         "Visa sponsorship", "Job link", "Contact name", "Contact email", "Fit", "Status", "Sent date",
         "Reply date", "Thread ID", "Next follow-up", "Follow-ups sent", "Notes", "Draft email"]

# Every safety-relevant setting starts in its safest position.
SETTINGS = [
    ["Approval mode", "Manual", "Manual = nothing is sent or submitted; everything waits as a draft for you. Auto = runs may send."],
    ["Portal submit mode", "Review", "Review = forms are filled and wait for your Submit click. Auto = the run submits. Only counts when Approval mode is Auto."],
    ["Reply mode", "Draft", "Draft = every reply waits for you. Auto = factual answers from your answer sheet are sent. Only counts when Approval mode is Auto."],
    ["Pay floor (private, never quoted)", "", "Used only to choose roles."],
    ["Applications per sourcing run (minimum)", "5", "A minimum, never a cap."],
    ["Cold emails per day (minimum)", "5", "A minimum, never a cap."],
    ["Follow-up gap in working days", "4", ""],
    ["Maximum follow-ups per lead", "2", ""],
    ["Skip rules", "", "Years of experience, required qualifications, countries."],
    ["Blocked companies", "", "Never contact these."],
    ["Send-from address", "", "Your own email address."],
    ["Review folder", "", "Optional Google Drive folder ID for the daily list of sent emails."],
    ["Runs scheduled", "", "The commands you have scheduled, for the nightly check. Empty = none."],
]

TABS = {
    "Leads": LEADS,
    "Daily Log": ["Date", "Run", "Applications", "Cold emails", "Follow-ups", "Replies", "Note"],
    "Settings": ["Setting", "Value", "What it means"],
    "Email Style": ["Rule", "Example"],
    "Sources": ["Firm", "Careers page", "Notes"],
    "Learnings": ["Date", "Learning", "Status"],
}

# Goes in Leads cell R2 of a Google Sheet and fills the whole column (4 = the follow-up gap).
# Local files use "tracker.py due" instead.
FOLLOW_UP_FORMULA = '=ARRAYFORMULA(IF((N2:N="Sent")*(O2:O<>""),WORKDAY(O2:O,4*(S2:S+1)),""))'

CONTACTED = {"Sent", "Applied", "Replied", "Interview", "Rejected", "Bounced", "Offer"}


def file_for(folder, tab):
    return os.path.join(folder, tab.lower().replace(" ", "_") + ".csv")


def init(folder):
    """Create the CSV files. Never overwrites a file that already exists."""
    os.makedirs(folder, exist_ok=True)
    made = []
    for tab, header in TABS.items():
        path = file_for(folder, tab)
        if os.path.exists(path):
            continue
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(header)
            if tab == "Settings":
                w.writerows(SETTINGS)
        made.append(path)
    return made


def read(folder, tab):
    path = file_for(folder, tab)
    if not os.path.exists(path):
        raise SystemExit(f"{path} not found. Run: python tools/tracker.py init")
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def settings(folder):
    return {r["Setting"]: (r["Value"] or "").strip() for r in read(folder, "Settings")}


def check(folder):
    """Return a list of problems in plain words. An empty list means the tracker is clean."""
    problems, seen = [], set()
    for n, r in enumerate(read(folder, "Leads"), start=2):
        where = f"Leads row {n} ({r.get('ID') or 'no ID'})"
        if r.get("ID") in seen:
            problems.append(f"{where}: this ID is used twice")
        seen.add(r.get("ID"))
        status = (r.get("Status") or "").strip()
        if status not in STATUSES:
            problems.append(f"{where}: status '{status}' is not one of {', '.join(STATUSES)}")
        if status == "Sent" and not r.get("Sent date"):
            problems.append(f"{where}: marked Sent but has no sent date")
        if not str(r.get("Follow-ups sent") or "0").strip().isdigit():
            problems.append(f"{where}: Follow-ups sent '{r.get('Follow-ups sent')}' must be a whole number")
        for col in ("Date found", "Sent date", "Reply date"):
            try:
                dt.date.fromisoformat(r.get(col) or "2000-01-01")
            except ValueError:
                problems.append(f"{where}: {col} '{r.get(col)}' must be written as yyyy-mm-dd, or follow-ups are missed")
        if status in ("Drafted", "Sent") and r.get("Contact email") and "email source:" not in (r.get("Notes") or "").lower():
            problems.append(f"{where}: has an email address but the Notes do not say where it came from")
    s = settings(folder)
    for name, allowed in (("Approval mode", ("Manual", "Auto")), ("Portal submit mode", ("Review", "Auto")),
                          ("Reply mode", ("Draft", "Auto"))):
        if s.get(name) not in allowed:
            problems.append(f"Settings: {name} is '{s.get(name)}'. Runs will treat it as the safe choice, {allowed[0]}.")
    return problems


def number(text, default=0):
    """A whole number from a cell; the default if the cell is empty or not a number."""
    try:
        return int(str(text or "").strip() or default)
    except ValueError:
        return default


def add_working_days(day, n):
    while n > 0:
        day += dt.timedelta(days=1)
        if day.weekday() < 5:
            n -= 1
    return day


def due(folder, today=None):
    """Leads whose follow-up is due: status Sent, the gap has passed, and the maximum is not reached."""
    today = today or dt.date.today()
    s = settings(folder)
    gap, most = number(s.get("Follow-up gap in working days"), 4), number(s.get("Maximum follow-ups per lead"), 2)
    out = []
    for r in read(folder, "Leads"):
        if (r.get("Status") or "").strip() != "Sent" or number(r.get("Follow-ups sent")) >= most:
            continue
        try:
            sent = dt.date.fromisoformat((r.get("Sent date") or "")[:10])
        except ValueError:
            continue
        when = add_working_days(sent, gap * (number(r.get("Follow-ups sent")) + 1))
        if when <= today:
            out.append((r["ID"], r["Company"], r["Role"], when.isoformat()))
    return out


def summary(folder):
    """Per channel: how many were contacted, how many replied, how many reached an interview."""
    rows = collections.OrderedDict()
    for r in read(folder, "Leads"):
        status = (r.get("Status") or "").strip()
        if status not in CONTACTED:
            continue
        c = rows.setdefault(r.get("Channel") or "(no channel)", [0, 0, 0])
        c[0] += 1
        c[1] += 1 if r.get("Reply date") else 0
        c[2] += 1 if status in ("Interview", "Offer") else 0
    return rows


def today(folder, day=None):
    """The owner's list for today, most urgent first. Each item: (lead ID, company, what is waiting).

    waiting_on_you  someone replied and the Notes do not yet say ANSWERED
    follow_ups_due  sent, no reply, and the gap has passed
    drafts_ready    written and waiting to be sent
    forms_ready     form answers are written, or a form is filled, and wait for the owner
    """
    leads = read(folder, "Leads")
    out = {"waiting_on_you": [], "follow_ups_due": [], "drafts_ready": [], "forms_ready": []}
    for r in leads:
        status, notes = (r.get("Status") or "").strip(), (r.get("Notes") or "").strip()
        item = (r["ID"], r["Company"], notes[:140] or r["Role"])
        # The newest note comes first. A lead stops waiting only while its Notes START with ANSWERED,
        # so a second reply (a new "REPLY ..." in front) puts it straight back on the list.
        if status in ("Replied", "Interview", "Offer") and not notes.upper().startswith("ANSWERED"):
            out["waiting_on_you"].append(item)
        elif status == "Drafted":
            out["drafts_ready"].append((r["ID"], r["Company"], r["Role"]))
        elif status == "New" and ("READY TO SUBMIT" in notes or "ANSWERS READY" in notes):
            out["forms_ready"].append((r["ID"], r["Company"], r["Role"]))
    by_id = {r["ID"]: r.get("Reply date") or "" for r in leads}
    out["waiting_on_you"].sort(key=lambda item: by_id[item[0]] or "9")  # whoever has waited longest comes first
    out["follow_ups_due"] = [(i, c, f"{role}, due {when}") for i, c, role, when in due(folder, day)]
    return out


def next_id(leads):
    numbers = [int(r["ID"][1:]) for r in leads if (r.get("ID") or "")[:1] == "L" and r["ID"][1:].isdigit()]
    return "L%03d" % (max(numbers, default=0) + 1)


def clean(fields):
    """Check a row's fields before they are written. Returns the cleaned fields or raises ValueError."""
    unknown = sorted(set(fields) - set(LEADS))
    if unknown:
        raise ValueError(f"Unknown column: {', '.join(unknown)}. Columns are: {', '.join(LEADS)}")
    for locked in ("ID", "Next follow-up"):
        if locked in fields:
            raise ValueError(f"'{locked}' cannot be written.")
    out = {}
    for k, v in fields.items():
        if isinstance(v, (dict, list)) or v is None:
            raise ValueError(f"'{k}' must be text or a number.")
        text = str(v).replace("\r", " ").strip()[:5000]
        # A spreadsheet would run a cell that starts like a formula. A leading ' keeps it as text.
        out[k] = "'" + text if text[:1] in ("=", "+", "-", "@", "\t") else text
    if "Status" in out and out["Status"] not in STATUSES:
        raise ValueError(f"Status must be one of: {', '.join(STATUSES)}")
    for k in ("Date found", "Sent date", "Reply date"):
        if out.get(k):
            dt.date.fromisoformat(out[k])  # ValueError if it is not yyyy-mm-dd
    return out


def write_leads(folder, leads):
    """Rewrite leads.csv safely: refuse a file whose shape has changed, keep columns the owner
    added, and keep the previous version as leads.csv.bak."""
    path = file_for(folder, "Leads")
    with open(path, newline="", encoding="utf-8-sig") as f:
        header = next(csv.reader(f), [])
    missing = [c for c in LEADS if c not in header]
    if missing or any(None in r or None in r.values() for r in leads):
        raise ValueError(f"{path} does not have the expected columns ({', '.join(missing) or 'a row has extra or missing cells'}). "
                         "It may have been re-saved with a different separator. Nothing was written. Fix the file or restore leads.csv.bak.")
    try:
        with open(path + ".tmp", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, header, restval="")
            w.writeheader()
            w.writerows(leads)
        shutil.copyfile(path, path + ".bak")
        os.replace(path + ".tmp", path)
    finally:
        if os.path.exists(path + ".tmp"):
            os.remove(path + ".tmp")


def add_lead(folder, fields, day=None):
    """Add one row. The ID is given automatically; Status starts as New unless you say otherwise."""
    fields = clean(fields)
    if not fields.get("Company"):
        raise ValueError("'Company' is needed.")
    leads = read(folder, "Leads")
    row = dict.fromkeys(LEADS, "")
    row.update({"Status": "New", "Follow-ups sent": "0", "Date found": (day or dt.date.today()).isoformat()})
    row.update(fields, ID=next_id(leads))
    write_leads(folder, leads + [row])
    return row


def update_lead(folder, lead_id, fields):
    """Change fields of one existing row. Rows are never deleted.
    The extra field "Note" is put IN FRONT of the existing Notes instead of replacing them."""
    fields = dict(fields)
    note = fields.pop("Note", None)
    if note is not None:
        note = clean({"Notes": note})["Notes"]
    fields = clean(fields)
    if note:
        old = next((r.get("Notes") or "" for r in read(folder, "Leads") if r.get("ID") == lead_id), "")
        fields["Notes"] = (note + " | " + fields.get("Notes", old)).rstrip(" |")[:5000]
    if not fields:
        raise ValueError("Nothing to change.")
    leads = read(folder, "Leads")
    rows = [r for r in leads if r.get("ID") == lead_id]
    if len(rows) != 1:
        raise ValueError(f"{len(rows)} rows have the ID '{lead_id}'.")
    rows[0].update(fields)
    write_leads(folder, leads)
    return rows[0]


def main(argv=None):
    ap = argparse.ArgumentParser(description="Create and check the job-search tracker.")
    ap.add_argument("command", choices=["init", "layout", "check", "due", "summary", "today", "add", "update"])
    ap.add_argument("fields", nargs="*", help='for add and update: "Column=value" pairs; update starts with the ID')
    ap.add_argument("--dir", default=os.path.join(ROOT, "tracker"))
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    if a.command == "init":
        made = init(a.dir)
        print("\n".join(f"created {p}" for p in made) or "Nothing to do: the tracker files already exist.")
        mode = settings(a.dir).get("Approval mode")
        print("Approval mode is Manual: nothing will be sent until you change it yourself." if mode == "Manual"
              else f"WARNING: Approval mode in this tracker is '{mode}', not Manual.")
    elif a.command == "layout":
        print(json.dumps({"tabs": TABS, "settings": SETTINGS, "statuses": STATUSES,
                          "follow_up_formula_for_R2": FOLLOW_UP_FORMULA}, indent=1))
    elif a.command == "check":
        problems = check(a.dir)
        print("\n".join(problems) or "No problems found.")
        return 1 if problems else 0
    elif a.command == "due":
        rows = due(a.dir)
        print("\n".join(" | ".join(r) for r in rows) or "No follow-ups are due.")
    elif a.command in ("add", "update"):
        lead_id = a.fields.pop(0) if a.command == "update" and a.fields and "=" not in a.fields[0] else None
        pairs = dict(f.split("=", 1) for f in a.fields if "=" in f)
        try:
            if a.command == "update" and not lead_id:
                raise ValueError("Give the ID first: python tools/tracker.py update L003 Status=Applied")
            row = update_lead(a.dir, lead_id, pairs) if lead_id else add_lead(a.dir, pairs)
        except ValueError as e:
            print(e)
            return 1
        print(f"{row['ID']} | {row['Company']} | {row['Status']}")
    elif a.command == "today":
        names = {"waiting_on_you": "Waiting for your answer", "follow_ups_due": "Follow-ups due",
                 "drafts_ready": "Drafts ready to send", "forms_ready": "Forms ready for you to paste or submit"}
        for key, items in today(a.dir).items():
            print(f"{names[key]}: {len(items)}")
            for item in items:
                print("  " + " | ".join(item))
    elif a.command == "summary":
        print(f"{'Channel':<28}{'Contacted':>10}{'Replied':>9}{'Interview':>11}")
        for channel, (sent, replied, talks) in summary(a.dir).items():
            print(f"{channel:<28}{sent:>10}{replied:>9}{talks:>11}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
