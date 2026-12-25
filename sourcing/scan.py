"""Find new job postings that fit you, from public job feeds.

What it reads (all public, no login needed):
  company job boards   the Ashby, Greenhouse and Lever boards listed in sourcing/companies.txt
  remote-job sites     We Work Remotely, Remotive, Remote OK, Himalayas
  Hacker News          the latest "Who is hiring?" thread

What you edit: sourcing/settings.ini (copy one from sourcing/presets/). No Python needed.

  python sourcing/scan.py                 matches from the last 30 days that it has not shown you before
  python sourcing/scan.py --days 7        look back 7 days instead
  python sourcing/scan.py --all           also show matches from earlier runs
  python sourcing/scan.py --preset data   try a ready-made preset without copying it
  python sourcing/scan.py --check greenhouse:gitlab    test one company board before adding it

It only reads. It never applies, emails or logs in. The result is also saved to sourcing/latest.md.
"""
import argparse, collections, configparser, datetime as dt, email.utils, html, json, os, re, sys
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "Mozilla/5.0 (job-feed-reader)", "Accept": "application/json, text/xml, */*"}
WORLDWIDE = ["anywhere", "worldwide", "world wide", "global", "globally", "international",
             "all countries", "any country", "any location"]
PLAIN_REMOTE = re.compile(r"remote|full[\s-]?time|part[\s-]?time|contract|work from home|wfh|distributed|home[\s-]?based", re.I)
REMOTE_WORD = re.compile(r"remote|home[\s-]?based|work from home|wfh|anywhere|distributed", re.I)
KNOWN_SITES = ("weworkremotely", "remotive", "remoteok", "himalayas")


# ---------- settings ----------

def words(text):
    """'analyst, chief of staff' -> ['analyst', 'chief of staff']"""
    return [w.strip().lower() for w in re.split(r"[,\n]", text or "") if w.strip()]


def matcher(items, places=False):
    """Whole-word matcher for a list of words or phrases.

    'research' matches "Research Analyst" but not "Researcher". 'financ*' matches any ending.
    A plural "s" is allowed, and a space in a phrase also matches a hyphen.
    For places, short codes must be in capitals: "US" is the country, "us" is the pronoun.
    """
    items = sorted(set(items), key=len, reverse=True)
    if not items:
        return None

    def one(w):
        if places and len(w) <= 3 and w.isalpha():
            return "(?-i:%s)" % w.upper()
        stem = re.escape(w.rstrip("*")).replace("\\ ", r"[\s-]+")
        return stem + (r"\w*" if w.endswith("*") else "s?")
    return re.compile(r"(?<!\w)(?:%s)(?!\w)" % "|".join(one(w) for w in items), re.I)


def hit(m, text):
    return bool(m and m.search(text))


class Settings:
    """Everything the scanner needs to know about you, read from two plain text files."""

    def __init__(self, path, countries=os.path.join(HERE, "countries.ini")):
        cp = configparser.ConfigParser(interpolation=None)
        if not cp.read(path, encoding="utf-8-sig"):
            raise SystemExit(f"Cannot read {path}. /setup creates sourcing/settings.ini for you, or copy a file from "
                             "sourcing/presets/ to that name. To try one now: python sourcing/scan.py --preset finance")
        roles = cp["roles"] if "roles" in cp else {}
        place = cp["place"] if "place" in cp else {}
        sites = cp["sites"] if "sites" in cp else {}

        want = words(roles.get("want"))
        if not want:
            raise SystemExit(f"{path}: 'want' under [roles] is empty. List the job-title words you are looking for.")
        self.want = matcher(want)
        self.phrases = matcher([w for w in want if " " in w])
        self.skip = matcher(words(roles.get("skip")))
        self.senior = matcher(words(roles.get("too_senior")))

        self.country = (place.get("country") or "").strip()
        self.remote = (place.get("remote") or "yes").strip().lower() in ("yes", "true", "1", "on")
        self.sites = words(sites.get("remote_sites", ", ".join(KNOWN_SITES)))
        wrong = sorted(set(self.sites) - set(KNOWN_SITES))
        if wrong:
            raise SystemExit(f"{path}: remote_sites has {wrong}. The names are: {', '.join(KNOWN_SITES)}")
        self.hn = matcher(words(sites.get("hackernews")))

        cc = configparser.ConfigParser(interpolation=None)
        cc.read(countries, encoding="utf-8-sig")
        mine = {self.country.lower()} | set(words(place.get("also")))
        missing = sorted(mine - {n.lower() for n in cc.sections()})
        if not self.country or missing:
            raise SystemExit(f"{path}: country {missing or ''} is not in sourcing/countries.ini. "
                             "Use a name from that file, or add a section for yours.")
        home, other, home_regions, regions = [], [], set(), set()
        for name in cc.sections():
            regs = words(cc[name].get("regions"))
            regions |= set(regs)
            names = [name.lower()] + words(cc[name].get("places"))
            if name.lower() in mine:
                home += names
                home_regions |= set(regs)
            else:
                other += names
        other += sorted(regions - home_regions)
        self.home, self.other = matcher(home, places=True), matcher(other, places=True)
        self.open = matcher(sorted(home_regions) + WORLDWIDE, places=True)


# ---------- the decision ----------

def norm(text):
    return (text or "").replace("\u2019", "'").strip()


def judge(job, s):
    """Return (keep, reason) for one posting."""
    if job["source"] == "hackernews":
        text = norm(job.get("text"))
        if not hit(s.hn, text):
            return False, "title not wanted"
        return remote_place(text[:400], s)

    title = norm(job["title"])
    if not hit(s.want, title):
        return False, "title not wanted"
    # A phrase you asked for ("chief of staff") is never itself the reason to skip ("staff").
    bare = s.phrases.sub(" ", title) if s.phrases else title
    if hit(s.skip, bare):
        return False, "skip word"
    if hit(s.senior, bare):
        return False, "too senior"

    loc = norm(job["location"])
    if hit(s.home, loc) or hit(s.home, title):
        # "London, Ontario" names your place and another one: keep it, but say it needs a look.
        return True, ("place unclear" if hit(s.other, loc) and not job["remote"] else "in a country you chose")
    if hit(s.other, title) or not job["remote"]:
        return False, "wrong place"
    if not s.remote:
        return False, "remote not wanted"
    if not PLAIN_REMOTE.sub(" ", loc).strip(" ,;:-()/|."):
        return True, "remote, no place given"
    return remote_place(loc, s)


def remote_place(text, s):
    """A remote role: is it open to you? Other places are removed first, so that
    "Southeast Asia" is not read as "Asia"."""
    rest = s.other.sub(" ", text) if s.other else text
    if hit(s.home, rest) or hit(s.open, rest):
        return True, "remote, open to your region"
    if rest != text:
        return False, "wrong place"
    return True, "remote, place unclear"


# ---------- reading the feeds ----------

def get(url, timeout=25):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def utcnow():
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


def parse_date(v):
    """Any date a feed gives -> a UTC datetime without a time zone, or None."""
    if v in (None, ""):
        return None
    try:
        if isinstance(v, (int, float)):
            d = dt.datetime.fromtimestamp(v / 1000 if v > 1e11 else v, dt.timezone.utc)
        else:
            v = str(v).strip()
            try:
                d = dt.datetime.fromisoformat(v.replace("Z", "+00:00"))
            except ValueError:
                try:
                    d = email.utils.parsedate_to_datetime(v)
                except (TypeError, ValueError):
                    m = re.search(r"\d{4}-\d{2}-\d{2}", v)
                    if not m:
                        return None
                    d = dt.datetime.strptime(m.group(0), "%Y-%m-%d")
        return d.astimezone(dt.timezone.utc).replace(tzinfo=None) if d.tzinfo else d
    except (ValueError, OverflowError, OSError):
        return None


def job(source, company, title, location, remote, url, posted, pay=""):
    def tidy(text):  # posting text is untrusted: one line, no characters that cannot be saved
        return " ".join(str(text or "").encode("utf-8", "replace").decode("utf-8").split())
    return {"source": source, "company": tidy(company), "title": tidy(title),
            "location": tidy(location), "remote": bool(remote), "url": tidy(url),
            "posted": parse_date(posted), "pay": pay or ""}


def ashby(slug):
    d = json.loads(get(f"https://api.ashbyhq.com/posting-api/job-board/{slug}?includeCompensation=true"))
    out = []
    for j in d.get("jobs", []):
        extra = ", ".join(x.get("location", "") for x in (j.get("secondaryLocations") or []))
        pay = (j.get("compensation") or {}).get("compensationTierSummary") or ""
        loc = f"{j.get('location') or ''} {extra}"
        out.append(job("ashby", slug, j.get("title"), loc, j.get("isRemote") or REMOTE_WORD.search(loc),
                       j.get("jobUrl") or j.get("applyUrl"), j.get("publishedAt"), pay))
    return out


def greenhouse(slug):
    d = json.loads(get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs"))
    out = []
    for j in d.get("jobs", []):
        loc = (j.get("location") or {}).get("name", "")
        out.append(job("greenhouse", slug, j.get("title"), loc, REMOTE_WORD.search(loc),
                       j.get("absolute_url"), j.get("first_published") or j.get("updated_at")))
    return out


def lever(slug):
    out = []
    for j in json.loads(get(f"https://api.lever.co/v0/postings/{slug}?mode=json")):
        loc = (j.get("categories") or {}).get("location") or ""
        out.append(job("lever", slug, j.get("text"), loc,
                       j.get("workplaceType") == "remote" or REMOTE_WORD.search(loc),
                       j.get("hostedUrl"), j.get("createdAt")))
    return out


def wwr():
    out = []
    for it in ET.fromstring(get("https://weworkremotely.com/remote-jobs.rss")).iter("item"):
        t = it.findtext("title") or ""
        company, _, title = t.partition(": ")
        out.append(job("weworkremotely", company, title or t, it.findtext("region") or "Anywhere", True,
                       it.findtext("link"), it.findtext("pubDate")))
    return out


def remotive():
    d = json.loads(get("https://remotive.com/api/remote-jobs"))
    return [job("remotive", j.get("company_name"), j.get("title"),
                j.get("candidate_required_location") or "Anywhere", True, j.get("url"),
                j.get("publication_date"), j.get("salary")) for j in d.get("jobs", [])]


def remoteok():
    out = []
    for j in json.loads(get("https://remoteok.com/api")):
        if isinstance(j, dict) and j.get("position"):
            pay = f"USD {j.get('salary_min')}-{j.get('salary_max')}" if j.get("salary_max") else ""
            out.append(job("remoteok", j.get("company"), j.get("position"), j.get("location") or "Anywhere",
                           True, j.get("url"), j.get("date"), pay))
    return out


def himalayas():
    out = []
    for off in (0, 20, 40, 60, 80):
        d = json.loads(get(f"https://himalayas.app/jobs/api?limit=20&offset={off}"))
        if not d.get("jobs"):
            break
        for j in d["jobs"]:
            locs = ", ".join(j.get("locationRestrictions") or []) or "Anywhere"
            pay = f"{j.get('minSalary')}-{j.get('maxSalary')} {j.get('currency') or ''}" if j.get("maxSalary") else ""
            out.append(job("himalayas", j.get("companyName"), j.get("title"), locs, True,
                           j.get("applicationLink") or j.get("guid"), j.get("pubDate"), pay))
    return out


def hackernews():
    """Top-level comments that mention remote in the latest 'Ask HN: Who is hiring?' thread."""
    s = json.loads(get("https://hn.algolia.com/api/v1/search_by_date?tags=story,author_whoishiring&hitsPerPage=6"))
    story = next((h for h in s.get("hits", []) if "who is hiring" in (h.get("title") or "").lower()), None)
    if not story:
        return []
    sid, out = story["objectID"], []
    for page in range(4):
        hits = json.loads(get(f"https://hn.algolia.com/api/v1/search_by_date?tags=comment,story_{sid}"
                              f"&query=remote&hitsPerPage=100&page={page}")).get("hits", [])
        for h in hits:
            if str(h.get("parent_id")) != str(sid):
                continue
            text = re.sub(r"<[^>]+>", " ", html.unescape((h.get("comment_text") or "").replace("<p>", "\n")))
            company, _, rest = text.strip().split("\n")[0][:160].partition("|")
            j = job("hackernews", company[:60], rest or company, "see post", True,
                    f"https://news.ycombinator.com/item?id={h.get('objectID')}", h.get("created_at"))
            j["text"] = text
            out.append(j)
        if len(hits) < 100:
            break
    return out


BOARDS = {"ashby": ashby, "greenhouse": greenhouse, "lever": lever}
SITES = {"weworkremotely": wwr, "remotive": remotive, "remoteok": remoteok, "himalayas": himalayas}


def read_companies(path):
    out = []
    if os.path.exists(path):
        with open(path, encoding="utf-8-sig") as f:
            for line in f:
                if line.strip().lower().startswith("# dead"):
                    break  # boards below this heading are kept for the record, not read
                kind, _, slug = line.split("#")[0].strip().partition(":")
                if kind.strip().lower() in BOARDS and slug.strip():
                    out.append((kind.strip().lower(), slug.strip()))
    return out


def collect(settings, companies):
    """Read every feed at once. A feed that fails is reported; the rest carry on."""
    tasks = [(f"{kind}:{slug}", BOARDS[kind], (slug,)) for kind, slug in companies]
    tasks += [(name, SITES[name], ()) for name in settings.sites if name in SITES]
    if settings.hn:
        tasks.append(("hackernews", hackernews, ()))

    def run(task):
        name, fn, args = task
        try:
            return name, fn(*args), None
        except Exception as e:  # one dead feed must never stop the others
            return name, [], f"{type(e).__name__}: {str(e)[:80]}"
    with ThreadPoolExecutor(max_workers=12) as ex:
        return list(ex.map(run, tasks))


def select(results, settings, days, seen=(), now=None):
    """Judge every posting. Returns (new matches, newest first; a count of why the rest were left out)."""
    cutoff = (now or utcnow()) - dt.timedelta(days=days)
    left_out, picked, total = collections.Counter(), {}, 0
    for _, jobs, _ in results:
        for j in jobs:
            total += 1
            ok, why = judge(j, settings)
            if ok and not j["url"]:
                ok, why = False, "no link"
            if ok and j["posted"] and j["posted"] < cutoff:
                ok, why = False, "older than asked"
            if ok and j["url"] in seen:
                ok, why = False, "shown before"
            if not ok:
                left_out[why] += 1
                continue
            j["why"] = why
            picked.setdefault(j["company"].lower() + "|" + j["title"].lower(), j)
    fresh = sorted(picked.values(), key=lambda j: j["posted"] or dt.datetime(2000, 1, 1), reverse=True)
    return fresh, left_out, total


def report(results, fresh, left_out, total, days):
    lines = [f"# Job scan, {dt.datetime.now():%Y-%m-%d %H:%M} (last {days} days)",
             f"Read {total} postings from {len(results)} feeds. {len(fresh)} new matches.", ""]
    for j in fresh:
        date = j["posted"].strftime("%d %b") if j["posted"] else "no date"
        bits = [j["company"], j["title"], j["location"] or "n/a", j["why"], j["pay"], date, j["url"]]
        lines.append(f"- [{j['source']}] " + " | ".join(b for b in bits if b))
    lines += ["",
              "Left out: " + (", ".join(f"{n} {why}" for why, n in collections.Counter(left_out).most_common()) or "nothing"),
              "Feeds with no postings: " + (", ".join(n for n, jobs, err in results if not jobs and not err) or "none"),
              "Feeds that failed (the rest still ran): " + ("; ".join(f"{n} ({err})" for n, _, err in results if err) or "none")]
    if not fresh:
        lines += ["", "No matches. Things to try: look further back (--all --days 90); add boards of companies that hire in your",
                  "country to sourcing/companies.txt; loosen the word lists in sourcing/settings.ini."]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Find new job postings that fit sourcing/settings.ini.")
    ap.add_argument("--days", type=int, default=30, help="how far back to look (default 30)")
    ap.add_argument("--check", metavar="KIND:NAME", help="test one company board, for example greenhouse:gitlab")
    ap.add_argument("--all", action="store_true", help="also show matches from earlier runs")
    ap.add_argument("--preset", help="use sourcing/presets/<name>.ini instead of sourcing/settings.ini")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if a.check:
        kind, _, name = a.check.partition(":")
        if kind not in BOARDS or not name:
            raise SystemExit("Write it as ashby:<name>, greenhouse:<name> or lever:<name>.")
        try:
            print(f"{a.check}: works, {len(BOARDS[kind](name))} postings.")
        except Exception as e:
            raise SystemExit(f"{a.check}: did not load ({type(e).__name__}: {str(e)[:80]}). Do not add it.")
        return
    text, _ = run(a.days, a.all, a.preset)
    print(text)


def saved(path, default):
    """Read one of the scanner's own small state files. A missing or damaged file is treated as empty."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, type(default)) else default
    except (OSError, ValueError):
        return default


def failing_again(results):
    """Remember which feeds failed, so a board that is down two runs in a row is named."""
    path = os.path.join(HERE, "feed_health.json")
    failed = [name for name, _, err in results if err and ":" in name]  # company boards only
    if len(failed) > len([r for r in results if ":" in r[0]]) / 2:
        return ""  # most boards failing at once is the internet, not the boards
    before = saved(path, {})
    now = {name: before.get(name, 0) + 1 for name in failed}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(now, f)
    again = sorted(n for n, count in now.items() if count >= 2)
    return ("\nFailed two or more runs in a row (move under \"# Dead\" in companies.txt): " + ", ".join(again)) if again else ""


def run(days=30, include_seen=False, preset=None):
    """One full scan. Returns (the report as text, the list of new matches).
    Used by the command line above and by tools/mcp_server.py."""
    path = os.path.join(HERE, "presets", preset + ".ini") if preset else os.path.join(HERE, "settings.ini")
    settings = Settings(path)
    companies = read_companies(os.path.join(HERE, "companies.txt"))
    starter = not companies
    if starter:  # no list of your own yet: read the starter list so the first run finds something
        companies = read_companies(os.path.join(HERE, "companies.example.txt"))
    seen_path = os.path.join(HERE, "seen.json")
    seen = set() if include_seen else set(saved(seen_path, []))

    results = collect(settings, companies)
    fresh, left_out, total = select(results, settings, days, seen)
    text = report(results, fresh, left_out, total, days)
    if starter:
        text += ("\nNo sourcing/companies.txt yet, so the starter list (companies.example.txt: large international firms) was read"
                 if companies else "\nNo company list was found, so ONLY the remote-job sites were read")
        text += ". Add boards of companies that hire where you live to sourcing/companies.txt."
    text += failing_again(results)
    with open(os.path.join(HERE, "latest.md"), "w", encoding="utf-8") as f:
        f.write(text)
    if not include_seen and not preset:
        with open(seen_path, "w", encoding="utf-8") as f:
            json.dump(sorted(seen | {j["url"] for j in fresh}), f)
    return text, fresh


if __name__ == "__main__":
    main()
