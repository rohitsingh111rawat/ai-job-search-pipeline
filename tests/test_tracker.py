"""Tracker and pop-up tests. Offline; they write only to a temporary folder."""
import csv, datetime as dt, os, shutil, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tools")]
import notify, tracker  # noqa: E402


class Tracker(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        tracker.init(self.dir)
        shutil.copyfile(os.path.join(ROOT, "demo", "leads.csv"), tracker.file_for(self.dir, "Leads"))

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def add(self, **fields):
        row = dict.fromkeys(tracker.LEADS, "")
        row.update({"ID": "L900", "Status": "New", "Follow-ups sent": "0"}, **fields)
        with open(tracker.file_for(self.dir, "Leads"), "a", newline="", encoding="utf-8") as f:
            csv.DictWriter(f, tracker.LEADS).writerow(row)

    def test_starts_in_the_safest_position(self):
        s = tracker.settings(self.dir)
        self.assertEqual((s["Approval mode"], s["Portal submit mode"], s["Reply mode"]), ("Manual", "Review", "Draft"))

    def test_init_never_overwrites(self):
        self.add(Company="Keep Me")
        self.assertEqual(tracker.init(self.dir), [])
        self.assertIn("Keep Me", [r["Company"] for r in tracker.read(self.dir, "Leads")])

    def test_layout_matches_the_sample_leads_and_the_docs(self):
        with open(os.path.join(ROOT, "demo", "leads.csv"), encoding="utf-8") as f:
            self.assertEqual(next(csv.reader(f)), tracker.LEADS)
        self.assertEqual(len(tracker.LEADS), 21)  # columns A to U
        self.assertEqual(tracker.LEADS[17], "Next follow-up")  # column R
        with open(os.path.join(ROOT, "docs", "tracker.md"), encoding="utf-8") as f:
            doc = f.read()
        for name in tracker.LEADS + list(tracker.TABS) + tracker.STATUSES:
            self.assertIn(name, doc, name)

    def test_sample_tracker_is_clean(self):
        self.assertEqual(tracker.check(self.dir), [])

    def test_check_finds_mistakes(self):
        self.add(ID="L001", Status="Sent", **{"Contact email": "a@invented.example"})
        self.add(ID="L901", Status="Maybe")
        text = " | ".join(tracker.check(self.dir))
        for expected in ("used twice", "no sent date", "do not say where it came from", "'Maybe' is not one of"):
            self.assertIn(expected, text)

    def test_a_misspelt_mode_is_reported_as_manual(self):
        path = tracker.file_for(self.dir, "Settings")
        with open(path, encoding="utf-8") as f:
            text = f.read().replace("Approval mode,Manual", "Approval mode,auto ok")
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        self.assertIn("treat it as the safe choice, Manual", " ".join(tracker.check(self.dir)))

    def test_follow_ups_due_skip_weekends(self):
        self.assertEqual(tracker.add_working_days(dt.date(2026, 1, 7), 4), dt.date(2026, 1, 13))  # Wed -> next Tue
        self.assertEqual(tracker.due(self.dir, dt.date(2026, 1, 12)), [])
        self.assertEqual([r[0] for r in tracker.due(self.dir, dt.date(2026, 1, 13))], ["L003"])
        # L004 already had one follow-up, so its second is due after two gaps; the maximum is two.
        self.assertEqual([r[0] for r in tracker.due(self.dir, dt.date(2026, 1, 19))], ["L003", "L004"])

    def test_summary_by_channel(self):
        s = tracker.summary(self.dir)
        self.assertEqual(s["Startup cold email"], [2, 1, 1])
        self.assertEqual(s["Firm cold email"], [2, 0, 0])
        self.assertEqual(s["Company job board"], [2, 2, 0])
        self.assertNotIn("Remote job site", s)  # that lead is still New, so nobody was contacted

    def test_today_puts_people_waiting_first(self):
        t = tracker.today(self.dir, dt.date(2026, 1, 15))
        self.assertEqual(list(t), ["waiting_on_you", "follow_ups_due", "drafts_ready", "forms_ready"])
        self.assertEqual([i[0] for i in t["waiting_on_you"]], ["L002", "L001"])  # the one waiting longest is first
        self.assertEqual([i[0] for i in t["follow_ups_due"]], ["L003"])
        self.assertEqual([i[0] for i in t["drafts_ready"]], ["L007"])
        tracker.update_lead(self.dir, "L001", {"Note": "ANSWERED 2026-01-15"})
        self.assertEqual([i[0] for i in tracker.today(self.dir, dt.date(2026, 1, 15))["waiting_on_you"]], ["L002"])
        notes = tracker.read(self.dir, "Leads")[0]["Notes"]
        self.assertTrue(notes.startswith("ANSWERED 2026-01-15 | REPLY 14 Jan (Priya)"), notes)  # the old note is kept

    def test_a_second_reply_puts_the_lead_back_on_the_list(self):
        tracker.update_lead(self.dir, "L001", {"Note": "ANSWERED 2026-01-15"})
        tracker.update_lead(self.dir, "L001", {"Note": "REPLY 2026-01-16 (Priya): 'Can you share your CV again? You have not ANSWERED my last mail.'"})
        self.assertIn("L001", [i[0] for i in tracker.today(self.dir, dt.date(2026, 1, 16))["waiting_on_you"]])

    def test_an_offer_and_prepared_answers_are_listed(self):
        tracker.update_lead(self.dir, "L002", {"Status": "Offer"})
        tracker.update_lead(self.dir, "L006", {"Note": "ANSWERS READY work/applications/L006-orchard-pay.md"})
        t = tracker.today(self.dir, dt.date(2026, 1, 15))
        self.assertIn("L002", [i[0] for i in t["waiting_on_you"]])
        self.assertEqual([i[0] for i in t["forms_ready"]], ["L006"])

    def test_a_file_resaved_with_another_separator_is_not_overwritten(self):
        path = tracker.file_for(self.dir, "Leads")
        with open(path, encoding="utf-8") as f:
            text = f.read().replace(",", ";")
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        with self.assertRaises((ValueError, KeyError)):
            tracker.add_lead(self.dir, {"Company": "X"})
        with open(path, encoding="utf-8") as f:
            self.assertEqual(f.read(), text)  # untouched
        self.assertFalse(os.path.exists(path + ".tmp"))

    def test_columns_the_owner_added_are_kept_and_a_backup_is_made(self):
        path = tracker.file_for(self.dir, "Leads")
        with open(path, encoding="utf-8", newline="") as f:
            rows = list(csv.reader(f))
        with open(path, "w", encoding="utf-8", newline="") as f:
            csv.writer(f).writerows([r + (["My column"] if i == 0 else ["mine"]) for i, r in enumerate(rows)])
        tracker.add_lead(self.dir, {"Company": "X"})
        after = tracker.read(self.dir, "Leads")
        self.assertEqual((after[0]["My column"], len(after)), ("mine", 9))
        self.assertTrue(os.path.exists(path + ".bak"))

    def test_text_that_looks_like_a_formula_is_stored_as_text(self):
        row = tracker.add_lead(self.dir, {"Company": "=HYPERLINK(1)", "Role": "+1", "Notes": "@SUM(1)", "Location": "-x"})
        self.assertEqual((row["Company"], row["Role"], row["Notes"], row["Location"]), ("'=HYPERLINK(1)", "'+1", "'@SUM(1)", "'-x"))

    def test_a_cell_that_is_not_a_number_is_reported_and_does_not_crash(self):
        self.add(ID="L901", Status="Sent", **{"Sent date": "2026-01-02", "Follow-ups sent": "one"})
        tracker.today(self.dir, dt.date(2026, 1, 15))
        self.assertIn("must be a whole number", " ".join(tracker.check(self.dir)))

    def test_add_and_update_from_the_command_line(self):
        import contextlib, io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(tracker.main(["add", "Company=Cmd Co (invented)", "Role=Analyst", "--dir", self.dir]), 0)
            self.assertEqual(tracker.main(["update", "L009", "Status=Applied", "Note=ANSWERS pasted", "--dir", self.dir]), 0)
            self.assertEqual(tracker.main(["update", "Status=Applied", "--dir", self.dir]), 1)
            self.assertEqual(tracker.main(["update", "L009", "Status=Hired", "--dir", self.dir]), 1)
        self.assertIn("L009 | Cmd Co (invented) | Applied", out.getvalue())

    def test_add_and_update_rows(self):
        row = tracker.add_lead(self.dir, {"Company": "New Co (invented)", "Role": "Analyst"}, dt.date(2026, 1, 15))
        self.assertEqual((row["ID"], row["Status"], row["Date found"]), ("L009", "New", "2026-01-15"))
        tracker.update_lead(self.dir, "L009", {"Status": "Applied", "Sent date": "2026-01-15"})
        self.assertEqual(tracker.read(self.dir, "Leads")[-1]["Status"], "Applied")
        self.assertEqual(len(tracker.read(self.dir, "Leads")), 9)
        self.assertEqual(tracker.check(self.dir), [])

    def test_bad_writes_are_refused(self):
        for fields in ({"Status": "Maybe"}, {"ID": "L001"}, {"Next follow-up": "2026-01-01"}, {"Colour": "red"},
                       {"Sent date": "01/12/2026"}, {"Notes": ["a"]}, {}):
            with self.assertRaises(ValueError, msg=str(fields)):
                tracker.update_lead(self.dir, "L003", fields)
        with self.assertRaises(ValueError):
            tracker.update_lead(self.dir, "L999", {"Notes": "x"})
        with self.assertRaises(ValueError):
            tracker.add_lead(self.dir, {"Role": "no company"})
        self.assertEqual(len(tracker.read(self.dir, "Leads")), 8)

    def test_a_date_in_another_format_is_reported_not_silently_skipped(self):
        self.add(ID="L901", Status="Sent", **{"Sent date": "01/12/2026"})
        self.assertIn("must be written as yyyy-mm-dd", " ".join(tracker.check(self.dir)))

    def test_init_reports_the_real_mode(self):
        import contextlib, io
        path = tracker.file_for(self.dir, "Settings")
        with open(path, encoding="utf-8") as f:
            text = f.read().replace("Approval mode,Manual", "Approval mode,Auto")
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            tracker.main(["init", "--dir", self.dir])
        self.assertIn("WARNING: Approval mode in this tracker is 'Auto'", out.getvalue())
        self.assertNotIn("Approval mode is Manual", out.getvalue())


class PopUp(unittest.TestCase):
    def test_text_is_passed_as_data_on_every_system(self):
        nasty = '"; rm -rf ~ $(whoami) `id`'
        self.assertNotIn(nasty, " ".join(notify.command("t", nasty, "win32")))
        for platform in ("darwin", "linux"):
            cmd = notify.command("title", nasty, platform)
            if cmd:  # the tool exists on this machine
                self.assertEqual(cmd[-1], nasty)
                self.assertNotIn(nasty, " ".join(cmd[:-1]))

    def test_no_tool_means_print_not_fail(self):
        which, notify.shutil.which = notify.shutil.which, lambda name: None
        try:
            self.assertIsNone(notify.command("t", "m", "linux"))
            self.assertIsNone(notify.command("t", "m", "darwin"))
        finally:
            notify.shutil.which = which


if __name__ == "__main__":
    unittest.main()
