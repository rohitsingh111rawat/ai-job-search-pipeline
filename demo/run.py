"""One-minute demo. No accounts, no internet, nothing is sent.

  python demo/run.py

Everything it shows is INVENTED sample data (the files in this folder). The lists come from the
real tracker and scanner code run on that data. The three drafts are saved examples of what
Claude writes in a real run; the demo itself does not call any AI.
"""
import csv, datetime as dt, json, os, shutil, sys, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(ROOT, "sourcing"), os.path.join(ROOT, "tools")]
import scan, tracker  # noqa: E402

NOW = dt.datetime(2026, 1, 15, 12, 0)  # the demo pretends today is 15 January 2026
COMPANIES = [("ashby", "northwind"), ("greenhouse", "harborledger"), ("lever", "pinecrest"),
             ("greenhouse", "closedco")]  # closedco has no feed, to show that one dead feed does not stop the rest


def sample_feeds():
    """Make the scanner read demo/feeds.json instead of the internet."""
    with open(os.path.join(HERE, "feeds.json"), encoding="utf-8") as f:
        feeds = {k: v for k, v in json.load(f).items() if not k.startswith("_")}

    def get(url, timeout=0):
        for key in sorted(feeds, key=len, reverse=True):
            if key in url:
                return feeds[key] if isinstance(feeds[key], str) else json.dumps(feeds[key])
        raise urllib.error.URLError("no such board")
    scan.get = get


def scan_with(preset):
    settings = scan.Settings(os.path.join(ROOT, "sourcing", "presets", preset + ".ini"))
    results = scan.collect(settings, COMPANIES)
    fresh, left_out, total = scan.select(results, settings, days=3, now=NOW)
    return results, fresh, left_out, total


def sample_tracker():
    folder = os.path.join(HERE, "out", "tracker")
    shutil.rmtree(os.path.join(HERE, "out"), ignore_errors=True)
    tracker.init(folder)
    shutil.copyfile(os.path.join(HERE, "leads.csv"), tracker.file_for(folder, "Leads"))
    with open(tracker.file_for(folder, "Daily Log"), "a", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow(["2026-01-15", "morning run", 0, 0, 1, 2, "morning run 07:45, Manual: 2 replies handled, 3 drafts written, nothing sent"])
    return folder


def show(name):
    with open(os.path.join(HERE, "drafts", name), encoding="utf-8") as f:
        print("\n".join("    | " + line for line in f.read().strip().splitlines()))


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sample_feeds()
    folder = sample_tracker()
    lists = tracker.today(folder, NOW.date())
    results, fresh, left_out, total = scan_with("finance")

    def title(text):
        print("\n" + "=" * 74 + "\n" + text + "\n" + "=" * 74)

    print("INVENTED SAMPLE DATA. The demo pretends today is Thursday 15 January 2026.")
    print("Nothing here is sent, and no account or internet is used.")

    title("1. WHO IS WAITING FOR YOU (always first)")
    for lead, company, what in lists["waiting_on_you"]:
        print(f"  {company} ({lead}): {what.split(' | ')[0]}")
    print("\n  Harbor Ledger asked a factual question, so the answer is drafted for you:")
    show("1_reply_harbor_ledger.md")
    print("\n  Tidewater AI proposed a call. A run never accepts or books a call: that one is yours.")

    title("2. FOLLOW-UPS THAT ARE DUE")
    for lead, company, what in lists["follow_ups_due"]:
        print(f"  {company} ({lead}): {what}")
    show("2_followup_lumen_freight.md")

    title("3. COLD EMAILS, drafted and waiting")
    for lead, company, what in lists["drafts_ready"]:
        print(f"  {company} ({lead}): {what}")
    show("3_cold_email_quillstone.md")

    title("4. NEW JOBS from the scanner (finance settings, country India)")
    print(f"  Read {total} postings from {len(results)} sample feeds. {len(fresh)} fit. Why each was kept is on the right.")
    for j in fresh:
        print(f"    {j['company'][:16]:<17}{j['title'][:44]:<45}{j['why']}")
    print("  Left out: " + ", ".join(f"{n} {why}" for why, n in left_out.most_common()))
    print("  One sample board (closedco) is broken on purpose: the scan reports it and reads the rest.")
    print("  The same feeds with other settings files:")
    for preset in ("software", "marketing", "data"):
        print(f"    {preset:<10}" + ", ".join(j["title"] for j in scan_with(preset)[1]))

    title("5. THE SAFETY SWITCH")
    print(f"  Approval mode is {tracker.settings(folder)['Approval mode']}. Every run reads this first.")
    print("  Manual means nothing is sent and no form is touched: drafts wait for you.")
    print("  Only you change it to Auto, by editing the tracker yourself.")
    print("  Tracker check: " + ("; ".join(tracker.check(folder)) or "no problems found") + f" ({os.path.relpath(folder, ROOT)})")

    title("6. THE UPDATE you would get after the morning run")
    print(f"""  [Job update] 7:45 am morning run: 2 replies need you, 2 drafts ready

  Do this now
    Tidewater AI: Asha asked if you can talk Thursday. Answer today. 2 minutes.
    Harbor Ledger: Priya asked where you are based. Your answer is drafted: read it and send.

  What I did
    Found {len(lists['waiting_on_you'])} replies and drafted the factual answer.
    Drafted {len(lists['follow_ups_due'])} follow-up that was due (Lumen Freight).
    Drafted a first email to Quillstone.

  Today so far
    Sent today: 0 (Approval mode is Manual)
    Replies waiting: {len(lists['waiting_on_you'])}
    Waiting on you: {len(lists['waiting_on_you']) + len(lists['drafts_ready']) + len(lists['follow_ups_due'])}""")
    print("\nNext step: open this folder in Claude Code and type /setup")


if __name__ == "__main__":
    main()
