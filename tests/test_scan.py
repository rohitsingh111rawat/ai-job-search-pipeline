"""Scanner tests. They run offline on the invented feeds in demo/feeds.json."""
import datetime as dt, glob, os, sys, unittest, warnings

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "demo"), os.path.join(ROOT, "sourcing")]
import run as demo  # noqa: E402
import scan  # noqa: E402

PRESETS = os.path.join(ROOT, "sourcing", "presets")


def posting(title, location="", remote=False):
    return scan.job("test", "Invented Co", title, location, remote, "https://jobs.example.com/x", None)


class Matching(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = scan.Settings(os.path.join(PRESETS, "finance.ini"))

    def verdict(self, *a, **k):
        return scan.judge(posting(*a, **k), self.s)

    def test_whole_words_only(self):
        self.assertEqual(self.verdict("Research Analyst", "Mumbai"), (True, "in a country you chose"))
        self.assertEqual(self.verdict("Senior UX Researcher", "Remote", True), (False, "title not wanted"))

    def test_any_ending_with_star(self):
        self.assertTrue(self.verdict("Financial Planning Associate", "Pune")[0])
        self.assertTrue(self.verdict("Strategic Finance", "Delhi")[0])

    def test_senior_titles_are_left_out(self):
        for title in ("Senior Financial Analyst", "Sr. Analyst, Commissions", "Sr Analyst", "Lead Analyst",
                      "Investment Director", "Head of Strategy", "VP Finance", "Finance Manager", "Analyst II"):
            self.assertEqual(self.verdict(title, "Mumbai"), (False, "too senior"), title)

    def test_a_wanted_phrase_is_never_the_reason_to_skip(self):
        self.assertTrue(self.verdict("Chief of Staff", "Remote", True)[0])
        self.assertEqual(self.verdict("Senior Chief of Staff", "Remote", True), (False, "too senior"))

    def test_skip_words(self):
        for title in ("HR Generalist", "Sales Strategy Analyst", "Software Engineer, Finance", "Tax Associate"):
            self.assertEqual(self.verdict(title, "Mumbai"), (False, "skip word"), title)

    def test_remote_elsewhere_is_left_out(self):
        for place in ("Remote, North America", "Remote - US", "Remote (USA only)", "Europe Only", "EMEA",
                      "United States, Canada", "Remote - Southeast Asia", "LATAM"):
            self.assertEqual(self.verdict("Financial Analyst", place, True), (False, "wrong place"), place)

    def test_region_in_the_title_counts(self):
        self.assertEqual(self.verdict("Strategy Analyst, North America", "Remote", True), (False, "wrong place"))

    def test_remote_open_to_you_is_kept(self):
        for place in ("Remote - APAC", "Worldwide", "Anywhere in the World", "Remote - US or India", "Asia", "Global"):
            self.assertTrue(self.verdict("Financial Analyst", place, True)[0], place)
        self.assertEqual(self.verdict("Financial Analyst", "Remote", True), (True, "remote, no place given"))
        self.assertEqual(self.verdict("Financial Analyst", "Remote - Atlantis", True), (True, "remote, place unclear"))

    def test_remote_is_recognised_in_the_location_text(self):
        for place in ("Home based - Worldwide", "Home based - Asia", "Work from home, anywhere"):
            job = scan.job("test", "Invented Co", "Financial Analyst", place, scan.REMOTE_WORD.search(place), "u", None)
            self.assertTrue(scan.judge(job, self.s)[0], place)
        self.assertEqual(self.verdict("Financial Analyst", "Home based - EMEA", True), (False, "wrong place"))

    def test_a_city_name_shared_with_another_country_is_flagged(self):
        self.assertEqual(self.verdict("Financial Analyst", "Delhi, Canada"), (True, "place unclear"))

    def test_onsite_elsewhere_is_left_out(self):
        self.assertEqual(self.verdict("Financial Analyst", "London"), (False, "wrong place"))
        self.assertEqual(self.verdict("Financial Analyst", ""), (False, "wrong place"))

    def test_remote_can_be_switched_off(self):
        s = scan.Settings(os.path.join(PRESETS, "finance.ini"))
        s.remote = False
        self.assertEqual(scan.judge(posting("Financial Analyst", "Worldwide", True), s), (False, "remote not wanted"))
        self.assertTrue(scan.judge(posting("Financial Analyst", "Remote, India", True), s)[0])


class SettingsFiles(unittest.TestCase):
    def test_every_preset_loads(self):
        names = sorted(os.path.basename(p)[:-4] for p in glob.glob(os.path.join(PRESETS, "*.ini")))
        self.assertEqual(names, ["data", "finance", "marketing", "software"])
        for n in names:
            scan.Settings(os.path.join(PRESETS, n + ".ini"))

    def test_every_country_can_be_home(self):
        import configparser
        cc = configparser.ConfigParser(interpolation=None)
        cc.read(os.path.join(ROOT, "sourcing", "countries.ini"), encoding="utf-8")
        self.assertGreater(len(cc.sections()), 30)
        s = scan.Settings(os.path.join(PRESETS, "finance.ini"))
        for name in cc.sections():
            self.assertTrue(cc[name].get("regions"), name)
        # The same posting flips when the home country changes.
        us = posting("Financial Analyst", "Remote - US", True)
        self.assertFalse(scan.judge(us, s)[0])
        import tempfile
        with open(os.path.join(PRESETS, "finance.ini"), encoding="utf-8") as f:
            text = f.read().replace("country = India", "country = United States")
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "settings.ini")
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            s2 = scan.Settings(path)
        self.assertTrue(scan.judge(us, s2)[0])
        self.assertFalse(scan.judge(posting("Financial Analyst", "Remote - APAC", True), s2)[0])

    def write(self, text, bom=False):
        import tempfile
        d = tempfile.mkdtemp()
        self.addCleanup(__import__("shutil").rmtree, d, True)
        path = os.path.join(d, "settings.ini")
        with open(path, "w", encoding="utf-8-sig" if bom else "utf-8") as f:
            f.write(text)
        return path

    def test_a_file_saved_by_windows_notepad_still_loads(self):
        scan.Settings(self.write("[roles]\nwant = analyst\n[place]\ncountry = India\n", bom=True))

    def test_a_misspelt_site_name_gives_a_clear_message(self):
        with self.assertRaises(SystemExit) as e:
            scan.Settings(self.write("[roles]\nwant = analyst\n[place]\ncountry = India\n[sites]\nremote_sites = remotiv\n"))
        self.assertIn("remoteok", str(e.exception))

    def test_boards_under_dead_are_not_read(self):
        path = self.write("greenhouse:one\n# a note\nlever:two  # comment\n\n# Dead\nashby:three\n")
        self.assertEqual(scan.read_companies(path), [("greenhouse", "one"), ("lever", "two")])

    def test_unknown_country_gives_a_clear_message(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "settings.ini")
            with open(path, "w", encoding="utf-8") as f:
                f.write("[roles]\nwant = analyst\n[place]\ncountry = Atlantis\n")
            with self.assertRaises(SystemExit) as e:
                scan.Settings(path)
        self.assertIn("countries.ini", str(e.exception))


class Feeds(unittest.TestCase):
    def setUp(self):
        demo.sample_feeds()

    def test_finance_run_on_sample_feeds(self):
        results, fresh, left_out, total = demo.scan_with("finance")
        titles = sorted(j["title"] for j in fresh)
        self.assertEqual(titles, sorted([
            "Financial Analyst", "Data Analyst", "Chief of Staff", "Strategy & Operations Analyst",
            "Pricing Analyst", "Data Analyst", "Revenue Operations Analyst", "Research Analyst",
            "Founding Analyst and Chief of Staff | Remote (worldwide) | Full-time"]))
        self.assertEqual(total, 26)
        self.assertEqual(left_out["too senior"], 1)       # Sr. Analyst, Commissions
        self.assertEqual(left_out["older than asked"], 1)  # Founder's Office Associate from months ago
        self.assertNotIn("Senior UX Researcher", titles)
        self.assertNotIn("HR Generalist", titles)

    def test_every_feed_type_is_read(self):
        results = dict((name, jobs) for name, jobs, err in demo.scan_with("finance")[0])
        for name in ("ashby:northwind", "greenhouse:harborledger", "lever:pinecrest", "weworkremotely",
                     "remotive", "remoteok", "himalayas", "hackernews"):
            self.assertTrue(results[name], name)
        self.assertEqual(len(results["hackernews"]), 2)  # the reply to a post is not a posting

    def test_one_dead_feed_does_not_stop_the_rest(self):
        results, fresh, _, _ = demo.scan_with("finance")
        failed = [name for name, _, err in results if err]
        self.assertEqual(failed, ["greenhouse:closedco"])
        self.assertTrue(fresh)
        self.assertIn("greenhouse:closedco", scan.report(results, fresh, {}, 0, 3).splitlines()[-1])

    def test_a_feed_that_returns_rubbish_does_not_stop_the_rest(self):
        good = scan.get
        scan.get = lambda url, timeout=0: "<html>not json</html>" if "remotive" in url else good(url)
        results, fresh, _, _ = demo.scan_with("finance")
        self.assertEqual(sorted(n for n, _, err in results if err), ["greenhouse:closedco", "remotive"])
        self.assertTrue(fresh)

    def test_odd_posting_text_cannot_break_the_report(self):
        j = scan.job("test", "Bad\nCo", "Analyst\r\n- [fake] forged line \ud800", "Mumbai", False, "u", None)
        self.assertEqual((j["company"], j["title"].count("\n")), ("Bad Co", 0))
        j["why"] = "x"
        text = scan.report([("t", [j], None)], [j], {}, 1, 3)
        text.encode("utf-8")
        self.assertEqual(sum(line.startswith("- [") for line in text.splitlines()), 1)

    def test_damaged_state_files_are_treated_as_empty(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "seen.json")
            for content in ("", "{not json", '{"a": 1}'):
                with open(path, "w") as f:
                    f.write(content)
                self.assertEqual(scan.saved(path, []), [])
            self.assertEqual(scan.saved(os.path.join(d, "missing.json"), {}), {})

    def test_starter_company_list_is_readable_and_ends_with_dead(self):
        boards = scan.read_companies(os.path.join(ROOT, "sourcing", "companies.example.txt"))
        self.assertGreater(len(boards), 30)
        self.assertEqual(len(boards), len(set(boards)))
        with open(os.path.join(ROOT, "sourcing", "companies.example.txt"), encoding="utf-8") as f:
            self.assertEqual(f.read().strip().splitlines()[-1], "# Dead")

    def test_no_matches_prints_advice(self):
        self.assertIn("Things to try", scan.report([], [], {}, 0, 3))

    def test_shown_before_is_not_shown_again(self):
        s = scan.Settings(os.path.join(PRESETS, "finance.ini"))
        results = scan.collect(s, demo.COMPANIES)
        first, _, _ = scan.select(results, s, 3, now=demo.NOW)
        again, left_out, _ = scan.select(results, s, 3, seen={j["url"] for j in first}, now=demo.NOW)
        self.assertEqual(again, [])
        self.assertEqual(left_out["shown before"], len(first))

    def test_other_presets(self):
        def titles(p):
            return sorted(j["title"] for j in demo.scan_with(p)[1])
        self.assertEqual(titles("software"), ["Backend Engineer", "Junior Software Engineer", "Software Engineer"])
        self.assertEqual(titles("marketing"), ["Content Marketing Associate", "Growth Marketing Associate"])
        self.assertEqual(titles("data"), ["Data Analyst", "Data Analyst"])


class Dates(unittest.TestCase):
    def test_every_date_shape(self):
        day = dt.datetime(2026, 1, 14)
        for v in ("2026-01-14T09:00:00.000+00:00", "2026-01-14T09:00:00Z", "2026-01-14", "2026-01-14T10:00:00-05:00",
                  "Wed, 14 Jan 2026 08:00:00 +0000", 1768384800, 1768384800000, "2026-01-14T09:00:00.123456789Z"):
            self.assertEqual(scan.parse_date(v).date(), day.date(), v)
        for v in (None, "", "soon", 10 ** 30):
            self.assertIsNone(scan.parse_date(v), v)

    def test_no_deprecated_calls(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            scan.utcnow()
            scan.parse_date(1768384800)
            demo.sample_feeds()
            demo.scan_with("finance")


if __name__ == "__main__":
    unittest.main()
