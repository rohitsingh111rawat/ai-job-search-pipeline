"""Direct job sourcing from public job-board feeds.

Reads public job feeds straight from company job boards and remote-job sites, keeps
roles that could suit an early-career finance / strategy candidate in India or fully remote
(edit WANT, SKIP, INDIA and the Hacker News role list below for your own field and country),
and prints only the ones not seen in an earlier run.

Sources
  ashby:<slug>       https://api.ashbyhq.com/posting-api/job-board/<slug>?includeCompensation=true
  greenhouse:<slug>  https://boards-api.greenhouse.io/v1/boards/<slug>/jobs
  lever:<slug>       https://api.lever.co/v0/postings/<slug>?mode=json
  We Work Remotely (RSS), Remotive (API), Remote OK (API), Himalayas (API)
  Hacker News "Who is hiring?" (Algolia API)

Usage
  python sourcing/scan.py            new matches from the last 3 days
  python sourcing/scan.py --days 1   last 24 hours only
  python sourcing/scan.py --all      ignore the seen list (show everything that matches)
Company slugs live in sourcing/companies.txt (one "ashby:slug" per line; # for comments).
Nothing here applies to anything: it only reads public pages and writes sourcing/latest.md.
"""
import argparse, datetime as dt, html, json, os, re, sys, urllib.request, urllib.error
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
COMPANIES = os.path.join(HERE, "companies.txt")
SEEN = os.path.join(HERE, "seen.json")
LATEST = os.path.join(HERE, "latest.md")
UA = {"User-Agent": "Mozilla/5.0 (job-feed-reader)", "Accept": "application/json, text/xml, */*"}

WANT = re.compile(
    r"analyst|associate|financ|strateg|chief of staff|founder'?s?.? ?(office|associate)|biz ?ops|"
    r"business operations|investment|invest|corporate development|corp dev|m&a|research|"
    r"revenue operations|rev ?ops|deal desk|pricing|fp&a|venture|portfolio|special projects|generalist",
    re.I)
SKIP = re.compile(
    r"director|\bhead\b|\bvp\b|vice president|principal|\bstaff\b|engineer|developer|designer|"
    r"counsel|attorney|paralegal|accountant|payroll|\btax\b|account executive|\bsdr\b|\bbdr\b|"
    r"recruit|customer support|customer success|nurse|physician|clinical|scientist|devops|"
    r"\bqa\b|security analyst|soc analyst|data engineer|machine learning|product designer|"
    r"sales (development|representative|manager)|controller|bookkeep", re.I)
INDIA = re.compile(r"india|bengaluru|bangalore|mumbai|delhi|gurgaon|gurugram|hyderabad|pune|chennai|noida", re.I)
OPEN_REMOTE = re.compile(r"anywhere|worldwide|world wide|global|apac|asia|emea & apac|international|all countries", re.I)
ELSEWHERE = re.compile(
    r"united states|\busa?\b|u\.s\.|canada|united kingdom|\buk\b|europe|\beu\b|latam|latin america|"
    r"americas|australia|germany|france|spain|brazil|mexico|ireland|netherlands|poland|philippines|"
    r"new york|san francisco|london|toronto|berlin|singapore|dubai|nigeria|kenya|argentina|colombia", re.I)


def get(url, timeout=25):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def parse_date(s):
    if not s:
        return None
    if isinstance(s, (int, float)):
        try:
            return dt.datetime.utcfromtimestamp(s / 1000 if s > 1e11 else s)
        except Exception:
            return None
    s = str(s).strip()
    for f in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d", "%a, %d %b %Y %H:%M:%S"):
        try:
            return dt.datetime.strptime(s[:len(dt.datetime.now().strftime(f))], f)
        except Exception:
            pass
    m = re.match(r"(\d{4}-\d{2}-\d{2})", s)
    if m:
        return dt.datetime.strptime(m.group(1), "%Y-%m-%d")
    m = re.search(r"(\d{1,2} \w{3} \d{4})", s)
    if m:
        try:
            return dt.datetime.strptime(m.group(1), "%d %b %Y")
        except Exception:
            return None
    return None


def job(source, company, title, location, remote, url, posted, pay=""):
    return {"source": source, "company": company, "title": (title or "").strip(),
            "location": (location or "").strip(), "remote": bool(remote), "url": url or "",
            "posted": parse_date(posted), "pay": pay or ""}


def ashby(slug):
    d = json.loads(get(f"https://api.ashbyhq.com/posting-api/job-board/{slug}?includeCompensation=true"))
    out = []
    for j in d.get("jobs", []):
        loc = j.get("location") or ""
        extra = ", ".join(x.get("location", "") for x in (j.get("secondaryLocations") or []))
        pay = ((j.get("compensation") or {}).get("compensationTierSummary")) or ""
        out.append(job("ashby", slug, j.get("title"), f"{loc} {extra}".strip(), j.get("isRemote"),
                       j.get("jobUrl") or j.get("applyUrl"), j.get("publishedAt"), pay))
    return out


def greenhouse(slug):
    d = json.loads(get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs"))
    out = []
    for j in d.get("jobs", []):
        loc = (j.get("location") or {}).get("name", "")
        out.append(job("greenhouse", slug, j.get("title"), loc, re.search("remote", loc, re.I),
                       j.get("absolute_url"), j.get("first_published") or j.get("updated_at")))
    return out


def lever(slug):
    d = json.loads(get(f"https://api.lever.co/v0/postings/{slug}?mode=json"))
    out = []
    for j in d:
        c = j.get("categories") or {}
        loc = c.get("location") or ""
        wp = j.get("workplaceType") or ""
        out.append(job("lever", slug, j.get("text"), f"{loc} {c.get('commitment') or ''}".strip(),
                       wp == "remote" or re.search("remote", loc, re.I), j.get("hostedUrl"), j.get("createdAt")))
    return out


def wwr():
    out = []
    for cat in ("remote-finance-and-legal-jobs", "remote-management-and-finance-jobs",
                "remote-business-exec-management-jobs", "all-other-remote-jobs"):
        try:
            root = ET.fromstring(get(f"https://weworkremotely.com/categories/{cat}.rss"))
        except Exception:
            continue
        for it in root.iter("item"):
            t = it.findtext("title") or ""
            comp, _, title = t.partition(": ")
            out.append(job("weworkremotely", comp, title or t, it.findtext("region") or "Anywhere", True,
                           it.findtext("link"), it.findtext("pubDate")))
    return out


def remotive():
    out = []
    for cat in ("finance-legal", "business", "all-others"):
        try:
            d = json.loads(get(f"https://remotive.com/api/remote-jobs?category={cat}"))
        except Exception:
            continue
        for j in d.get("jobs", []):
            out.append(job("remotive", j.get("company_name"), j.get("title"),
                           j.get("candidate_required_location") or "Anywhere", True, j.get("url"),
                           j.get("publication_date"), j.get("salary")))
    return out


def remoteok():
    d = json.loads(get("https://remoteok.com/api"))
    out = []
    for j in d:
        if not isinstance(j, dict) or not j.get("position"):
            continue
        pay = f"USD {j.get('salary_min')}-{j.get('salary_max')}" if j.get("salary_max") else ""
        out.append(job("remoteok", j.get("company"), j.get("position"), j.get("location") or "Anywhere",
                       True, j.get("url"), j.get("date"), pay))
    return out


def himalayas():
    out = []
    for off in (0, 20, 40, 60, 80):
        try:
            d = json.loads(get(f"https://himalayas.app/jobs/api?limit=20&offset={off}"))
        except Exception:
            break
        for j in d.get("jobs", []):
            locs = ", ".join(j.get("locationRestrictions") or []) or "Anywhere"
            pay = f"{j.get('minSalary')}-{j.get('maxSalary')} {j.get('currency') or ''}" if j.get("maxSalary") else ""
            out.append(job("himalayas", j.get("companyName"), j.get("title"), locs, True,
                           j.get("applicationLink") or j.get("guid"), j.get("pubDate"), pay))
    return out


def hackernews():
    """Top-level comments in the latest 'Ask HN: Who is hiring?' thread that mention remote."""
    s = json.loads(get("https://hn.algolia.com/api/v1/search_by_date?tags=story,author_whoishiring&hitsPerPage=6"))
    story = next((h for h in s.get("hits", []) if "who is hiring" in (h.get("title") or "").lower()), None)
    if not story:
        return []
    sid = story["objectID"]
    out = []
    for page in range(0, 4):
        d = json.loads(get(f"https://hn.algolia.com/api/v1/search_by_date?tags=comment,story_{sid}"
                           f"&query=remote&hitsPerPage=100&page={page}"))
        hits = d.get("hits", [])
        for h in hits:
            if str(h.get("parent_id")) != str(sid):
                continue
            text = re.sub(r"<[^>]+>", " ", html.unescape(h.get("comment_text") or ""))
            head = text.strip().split("  ")[0][:160]
            out.append({"source": "hackernews", "company": head.split("|")[0].strip()[:60], "title": head,
                        "location": "see post", "remote": True,
                        "url": f"https://news.ycombinator.com/item?id={h.get('objectID')}",
                        "posted": parse_date(h.get("created_at")), "pay": "", "_text": text})
        if len(hits) < 100:
            break
    return out


def keep(j):
    title = j["title"]
    if j["source"] == "hackernews":
        t = j.get("_text", "")
        roles = re.search(r"chief of staff|biz ?ops|business operations|strategy (and|&) operations|strategic finance|"
                          r"financial analyst|finance (lead|manager|associate|analyst)|founder'?s? associate|"
                          r"founding (generalist|operator|analyst)|generalist|operations (associate|analyst)|"
                          r"investment (analyst|associate)|research analyst|growth analyst", t, re.I)
        limited = re.search(r"remote\s*\(?\s*(us|usa|u\.s\.|united states|canada|uk|eu|europe|americas|north america)\b|"
                            r"\bus only\b|us-based|us citizens?|onsite only", t[:400], re.I)
        return bool(roles) and not limited
    if not WANT.search(title) or SKIP.search(title):
        return False
    loc = j["location"]
    if INDIA.search(loc) or INDIA.search(title):
        return True
    if j["remote"]:
        if OPEN_REMOTE.search(loc) or not loc.strip() or loc.strip().lower() in ("remote", "remote full-time", "remote full time"):
            return True
        if not ELSEWHERE.search(loc):
            return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=3)
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    cutoff = dt.datetime.utcnow() - dt.timedelta(days=a.days)

    tasks, failed = [], []
    if os.path.exists(COMPANIES):
        for line in open(COMPANIES, encoding="utf-8"):
            line = line.split("#")[0].strip()
            if ":" in line:
                kind, slug = line.split(":", 1)
                fn = {"ashby": ashby, "greenhouse": greenhouse, "lever": lever}.get(kind.strip().lower())
                if fn:
                    tasks.append((f"{kind.strip()}:{slug.strip()}", fn, slug.strip()))
    for name, fn in (("weworkremotely", wwr), ("remotive", remotive), ("remoteok", remoteok),
                     ("himalayas", himalayas), ("hackernews", hackernews)):
        tasks.append((name, fn, None))

    def run(t):
        name, fn, arg = t
        try:
            return name, (fn(arg) if arg else fn()), None
        except Exception as e:
            return name, [], f"{type(e).__name__}: {str(e)[:80]}"

    jobs, counts = [], {}
    with ThreadPoolExecutor(max_workers=12) as ex:
        for name, res, err in ex.map(run, tasks):
            counts[name] = len(res)
            if err:
                failed.append(f"{name} ({err})")
            jobs.extend(res)

    seen = set(json.load(open(SEEN, encoding="utf-8"))) if os.path.exists(SEEN) else set()
    fresh = []
    for j in jobs:
        if not j["url"] or not keep(j):
            continue
        if j["posted"] and j["posted"] < cutoff:
            continue
        if not a.all and j["url"] in seen:
            continue
        fresh.append(j)
    uniq = {}
    for j in fresh:
        uniq.setdefault((j["company"] or "").lower() + "|" + j["title"].lower(), j)
    fresh = sorted(uniq.values(), key=lambda j: j["posted"] or dt.datetime(2000, 1, 1), reverse=True)

    lines = [f"# Direct sourcing scan, {dt.datetime.now():%Y-%m-%d %H:%M} (last {a.days} days, "
             f"{len(jobs)} postings read from {len(tasks)} feeds, {len(fresh)} new matches)", ""]
    for j in fresh:
        d = j["posted"].strftime("%d %b") if j["posted"] else "no date"
        lines.append(f"- [{j['source']}] {j['company']} | {j['title']} | {j['location'] or 'n/a'}"
                     f"{' | remote' if j['remote'] else ''}{' | ' + j['pay'] if j['pay'] else ''} | {d} | {j['url']}")
    lines += ["", "Feeds with zero postings: " + (", ".join(k for k, v in counts.items() if v == 0) or "none"),
              "Feeds that failed: " + ("; ".join(failed) or "none")]
    text = "\n".join(lines)
    open(LATEST, "w", encoding="utf-8").write(text)
    if not a.all:
        seen.update(j["url"] for j in fresh)
        json.dump(sorted(seen), open(SEEN, "w", encoding="utf-8"))
    sys.stdout.reconfigure(encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
