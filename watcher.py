"""Veille des offres en animation 3D. Lance par GitHub Actions toutes les 5 min."""
import json, os, re, time, urllib.request, urllib.parse, xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from html import unescape

D = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "Mozilla/5.0 (veille-studios)"}

def load(name, default):
    try:
        return json.load(open(os.path.join(D, name), encoding="utf-8"))
    except FileNotFoundError:
        return default

def save(name, data):  # n'ecrit que si le contenu change (evite les commits inutiles)
    path, txt = os.path.join(D, name), json.dumps(data, ensure_ascii=False, indent=1)
    if os.path.exists(path) and open(path, encoding="utf-8").read() == txt:
        return
    open(path, "w", encoding="utf-8").write(txt)

def get(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers={**UA, **(headers or {})})
    return urllib.request.urlopen(req, timeout=25).read().decode("utf-8", "replace")

def fetch_jobs(s):
    t = s["type"]
    if t == "smartrecruiters":
        j = json.loads(get(f"https://api.smartrecruiters.com/v1/companies/{s['id']}/postings?limit=100"))
        return [(p["name"], (p.get("location") or {}).get("city", ""),
                 f"https://jobs.smartrecruiters.com/{s['id']}/{p['id']}") for p in j.get("content", [])]
    if t == "greenhouse":
        j = json.loads(get(f"https://boards-api.greenhouse.io/v1/boards/{s['id']}/jobs"))
        return [(p["title"], p["location"]["name"], p["absolute_url"]) for p in j["jobs"]]
    if t == "lever":
        j = json.loads(get(f"https://api.lever.co/v0/postings/{s['id']}?mode=json"))
        return [(p["text"], p.get("categories", {}).get("location", ""), p["hostedUrl"]) for p in j]
    if t == "recruitee":
        j = json.loads(get(f"https://{s['id']}.recruitee.com/api/offers/"))
        return [(o["title"], o.get("city", ""), o["careers_url"]) for o in j["offers"]]
    if t == "workable":
        j = json.loads(get(f"https://apply.workable.com/api/v1/widget/accounts/{s['id']}"))
        return [(o["title"], o.get("city", ""), o["url"]) for o in j["jobs"]]
    if t == "bamboohr":
        j = json.loads(get(f"https://{s['id']}.bamboohr.com/careers/list", headers={"Accept": "application/json"}))
        return [(o["jobOpeningName"], ", ".join(x for x in ((o.get("location") or {}).get("city"), (o.get("location") or {}).get("state")) if x),
                 f"https://{s['id']}.bamboohr.com/careers/{o['id']}") for o in j.get("result", [])]
    if t == "html" and s.get("url"):  # pages statiques uniquement
        page, out = get(s["url"]), []
        for href, label in re.findall(r'<a [^>]*href="([^"]+)"[^>]*>(.*?)</a>', page, re.S):
            label = unescape(re.sub(r"<[^>]+>|\s+", " ", label)).strip()
            if label:
                out.append((label, "", urllib.parse.urljoin(s["url"], href)))
        return out
    return []

def notify(job):
    msg = f"{job['studio']} — {job['title']}" + (f" ({job['location']})" if job["location"] else "")
    topic = os.environ.get("NTFY_TOPIC")
    if topic:
        body = json.dumps({"topic": topic, "title": "Nouvelle offre animation 3D", "message": msg,
                           "click": job["url"], "priority": 4, "tags": ["clapper"]}).encode()
        get("https://ntfy.sh/", data=body)
    tok, chat = os.environ.get("TELEGRAM_TOKEN"), os.environ.get("TELEGRAM_CHAT")
    if tok and chat:
        q = urllib.parse.urlencode({"chat_id": chat, "text": f"{msg}\n{job['url']}"})
        get(f"https://api.telegram.org/bot{tok}/sendMessage?" + q)

def fetch_news(name):
    q = urllib.parse.quote(f'"{name}" (animation OR film OR projet OR jeu OR série)')
    root = ET.fromstring(get(f"https://news.google.com/rss/search?q={q}&hl=fr-CA&gl=CA&ceid=CA:fr"))
    return [{"studio": name, "title": i.findtext("title"), "url": i.findtext("link"),
             "date": i.findtext("pubDate")} for i in root.iter("item")][:5]

def main():
    cfg = load("studios.json", {})
    inc, exc = re.compile(cfg["keywords_include"], re.I), re.compile(cfg["keywords_exclude"], re.I)
    loc_re = re.compile(cfg["locations_include"], re.I) if cfg.get("locations_include") else None
    state = load("state.json", None)
    first_run = state is None
    seen = {} if first_run else state.get("seen", {})
    now = datetime.now(timezone.utc)
    jobs, new = [], []
    for s in cfg["studios"]:
        if not s.get("enabled"):
            continue
        try:
            found = fetch_jobs(s)
        except Exception as e:
            print("ERREUR", s["name"], e)
            for k, v in seen.items():  # garde les offres connues si le site est en panne
                if v["studio"] == s["name"]:
                    jobs.append(v)
            continue
        for title, loc, url in found:
            if not inc.search(title) or exc.search(title):
                continue
            if loc_re and loc and not loc_re.search(loc):
                continue
            job = {"studio": s["name"], "title": title, "location": loc, "url": url,
                   "first_seen": seen.get(url, {}).get("first_seen", now.isoformat(timespec="seconds"))}
            if url not in seen:
                new.append(job)
            seen[url] = job
            jobs.append(job)
    open_urls = {j["url"] for j in jobs}
    seen = {u: v for u, v in seen.items() if u in open_urls}
    if not first_run:  # 1er passage: on memorise sans notifier
        for j in new:
            try:
                notify(j)
            except Exception as e:
                print("Notif echouee", e)
    save("jobs.json", sorted(jobs, key=lambda j: j["first_seen"], reverse=True))
    save("state.json", {"seen": seen})
    meta = load("news.json", {"updated": "2000-01-01T00:00:00+00:00", "items": []})
    if now - datetime.fromisoformat(meta["updated"]) > timedelta(hours=6):
        items = []
        for s in cfg["studios"]:
            if not s.get("news"):
                continue
            try:
                items += fetch_news(s["name"])
                time.sleep(0.7)
            except Exception as e:
                print("News KO", s["name"], e)
        save("news.json", {"updated": now.isoformat(timespec="seconds"), "items": items})
    print(f"{len(jobs)} offres, {len(new)} nouvelles")

if __name__ == "__main__":
    main()
