"""Checks on the instruction files themselves: the safety switch, the no-accounts promise,
and nothing private in the repo.

Be clear about what these prove. They prove the safety sentences are present and the old unsafe
ones are gone. They cannot prove that an AI model obeys them, or that no other sentence
contradicts them. Read your first week's drafts.
"""
import os, re, subprocess, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COMMANDS = os.path.join(ROOT, ".claude", "commands")
SKIP_DIRS = {".git", "__pycache__", "work", "tracker", "out"}
# The owner's own files, which /setup creates and .gitignore keeps out of the repo.
OWNERS_FILES = {"my_facts.md", "application_answers.md", "settings.ini", "companies.txt", "seen.json",
                "latest.md", "feed_health.json"}


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def repo_files():
    for folder, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            if name not in OWNERS_FILES and not name.endswith((".pyc", ".png", ".jpg")):
                yield os.path.relpath(os.path.join(folder, name), ROOT)


class SafetySwitch(unittest.TestCase):
    def test_rules_define_manual_as_nothing_leaves(self):
        rules = read("CLAUDE.md")
        for line in ("nothing leaves the owner's hands", "No email is sent", "No form is submitted",
                     "no live application form is touched",
                     "Unless the value is exactly `Auto`, the mode is Manual",
                     "A run never changes them",
                     '"Submit" means any button that completes or sends',
                     "No CC, no BCC, no attachment",
                     "This never covers sending or submitting",
                     "is never sent or submitted automatically, even in Auto",
                     "never the modes",
                     "Never contact or apply to a company on the Settings blocked list"):
            self.assertIn(line, rules)

    def test_every_command_reads_the_switch_first(self):
        names = sorted(os.listdir(COMMANDS))
        self.assertEqual(names, ["apply-portals.md", "cold-outreach.md", "daily-sweep.md", "direct-sourcing.md",
                                 "my-slot.md", "scorecard.md", "send-window.md", "setup.md"])
        for name in names:
            text = read(".claude", "commands", name)
            if name == "setup.md":
                self.assertIn("never sends an email, never touches a form", text)
                continue
            self.assertIn("Approval mode", text, name)
            if name != "scorecard.md":
                self.assertIn("SAFETY SWITCH:", text, name)
                self.assertLess(text.index("SAFETY SWITCH:"), text.index("\n1. "), name)
                self.assertIn("exactly `Auto`", text, name)

    def test_every_send_and_submit_is_tied_to_auto(self):
        needed = {
            "cold-outreach.md": ["this run sends nothing", "Approval mode Manual: save a draft", "Do not send."],
            "direct-sourcing.md": ["this run sends no email and submits no form, and does not touch a live form at all",
                                   "Send it only if Approval mode is Auto",
                                   "Fill the live form only if Approval mode is Auto",
                                   "Click Submit only if Approval mode is Auto AND Portal submit mode is Auto"],
            "send-window.md": ["this run sends NOTHING: no first email and no follow-up"],
            "apply-portals.md": ["touch no live form", "Submit yourself only if Approval mode is Auto AND Portal submit mode is Auto"],
            "my-slot.md": ["sends no first email and no follow-up in either mode",
                           "Click Submit only if Approval mode is Auto AND Portal submit mode is Auto"],
            "daily-sweep.md": ["never sends a first email or a follow-up and never submits a form",
                               "only when Approval mode is Auto AND Reply mode is Auto"],
        }
        for name, lines in needed.items():
            text = read(".claude", "commands", name)
            for line in lines:
                self.assertIn(line, text, name)

    def test_steps_that_send_or_fill_are_marked_auto_only(self):
        def auto_steps(name):
            return [n for n, body in re.findall(r"^(\d)\. (.*)$", read(".claude", "commands", name), re.M)
                    if body.startswith("(Auto only.)")]
        self.assertEqual(auto_steps("send-window.md"), ["4", "5", "6", "7"])
        self.assertEqual(auto_steps("apply-portals.md"), ["4", "5", "6", "7"])

    def test_the_old_unsafe_wording_is_gone(self):
        for name in os.listdir(COMMANDS):
            text = read(".claude", "commands", name)
            self.assertNotIn("This run sends.", text, name)
            self.assertNotIn("send nothing except follow-ups", text, name)

    def test_tracker_and_docs_start_manual(self):
        self.assertIn("| Approval mode | Manual |", read("docs", "tracker.md"))
        self.assertIn('["Approval mode", "Manual"', read("tools", "tracker.py"))


class NothingConnected(unittest.TestCase):
    def test_rules_give_a_stand_in_for_every_tool(self):
        rules = read("CLAUDE.md")
        for line in ("Nothing needs to be connected", "No command fails or stops because a tool is missing",
                     "There is no LinkedIn connection", "work/inbox/", "work/drafts/", "work/applications/"):
            self.assertIn(line, rules)

    def test_every_command_checks_connections_and_never_stops(self):
        for name in os.listdir(COMMANDS):
            text = read(".claude", "commands", name)
            if name == "setup.md":
                self.assertIn("Nothing needs to be connected", text)
                self.assertIn("Skip is fine", text)
                self.assertLess(text.index("## 6. Prove it works"), text.index("## 8. Optional connections"))
            else:
                self.assertIn("CONNECTIONS:", text, name)
                self.assertIn("Never stop because a tool is missing", text, name)

    def test_setup_keeps_the_owners_facts_out_of_tracked_files(self):
        setup = read(".claude", "commands", "setup.md")
        self.assertIn("Never edit `CLAUDE.md`", setup)
        self.assertIn("profile/my_facts.md", read(".gitignore"))
        self.assertIn("Everything about the owner lives in `profile/my_facts.md`", read("CLAUDE.md"))


class NothingPrivate(unittest.TestCase):
    def test_no_addresses_numbers_or_ids(self):
        email = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
        phone = re.compile(r"\+\d[\d\s-]{8,}\d|(?<!\d)[6-9]\d{9}(?!\d)|\(\d{3}\)\s?\d{3}-\d{4}")
        long_id = re.compile(r"\b(?=[\w-]*\d)(?=[\w-]*[a-z])(?=[\w-]*[A-Z])[A-Za-z0-9_-]{25,}\b")
        for path in repo_files():
            text = read(path)
            for m in email.findall(text):
                self.assertTrue(m.endswith(".example") or m.endswith("example.com"), f"{path}: {m}")
            if not path.endswith(("feeds.json", ".svg")):
                self.assertFalse(phone.search(text), f"{path}: looks like a phone number")
            self.assertFalse(long_id.search(text), f"{path}: looks like a private ID or key")
            if os.path.basename(path) != "test_repo.py":
                self.assertNotRegex(text, r"[A-Za-z]:\\Users\\|/Users/|/home/\w", f"{path}: a personal file path")

    def test_sample_data_is_labelled_invented(self):
        for path in (("demo", "feeds.json"), ("demo", "run.py"), ("demo", "leads.csv"),
                     ("docs", "sample-update.svg"), ("docs", "sample-tracker.svg")):
            self.assertIn("invented", read(*path).lower(), path)
        for name in os.listdir(os.path.join(ROOT, "demo", "drafts")):
            self.assertTrue(read("demo", "drafts", name).startswith("INVENTED SAMPLE"), name)
        for line in read("demo", "leads.csv").splitlines()[1:]:
            for link in re.findall(r"https?://[^\s,\"|]+", line):
                self.assertIn(".example", link.replace("example.com", ".example"), link)

    def test_private_files_are_ignored_by_git(self):
        ignored = read(".gitignore")
        for path in ("work/", "tracker/", "profile/my_facts.md", "profile/application_answers.md",
                     "sourcing/settings.ini", "sourcing/companies.txt", "sourcing/seen.json",
                     "sourcing/feed_health.json", "demo/out/"):
            self.assertIn(path, ignored)


class Demo(unittest.TestCase):
    def test_demo_runs_with_no_accounts_and_leads_with_people_waiting(self):
        out = subprocess.run([sys.executable, "-W", "error", os.path.join(ROOT, "demo", "run.py")],
                             capture_output=True, text=True, encoding="utf-8", timeout=120)
        self.assertEqual(out.returncode, 0, out.stderr)
        order = ["INVENTED SAMPLE DATA", "1. WHO IS WAITING FOR YOU", "Harbor Ledger (L001)", "2. FOLLOW-UPS THAT ARE DUE",
                 "Lumen Freight (L003)", "3. COLD EMAILS", "4. NEW JOBS", "5. THE SAFETY SWITCH",
                 "Approval mode is Manual", "no problems found", "6. THE UPDATE"]
        places = [out.stdout.find(part) for part in order]
        self.assertNotIn(-1, places, order[places.index(-1)] if -1 in places else "")
        self.assertEqual(places, sorted(places))


if __name__ == "__main__":
    unittest.main()
