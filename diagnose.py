"""Teste chaque page carrières de studios.json et dit comment la surveiller.
Lancé à la main depuis GitHub (onglet Actions > diagnostic). Écrit diagnostic.json et diagnostic.md."""
import json, re, time, urllib.request
from watcher import fetch_jobs, D, load
from html import unescape

ATS = [("lever", r"jobs\.lever\.co/([\w-]+)"),
       ("greenhouse", r"greenhouse\.io/(?:embed/job_board\?for=|v1/boards/)?(?!embed)([\w-]+)"),
       ("smartrecruiters", r"(?:jobs|careers)\.smartrecruiters\.com/([\w-]+)"),
       ("recruitee", r"([\w-]+)\.recruitee\.com"), ("workable", r"apply\.workable\.com/([\w-]+)"),
       ("workday", r"([\w-]+\.wd\d+\.myworkdayjobs\.com)"), ("dayforce", r"dayforcehcm\.com/CandidatePortal/[\w-]+/(\w+)"),
       ("teamtailor", r"([\w-]+)\.teamtailor\.com"), ("ashby", r"jobs\.ashbyhq\.com/([\w.-]+)"),
       ("bamboohr", r"([\w-]+)\.bamboohr\.com"), ("icims", r"([\w-]+)\.icims\.com"),
       ("jobvite", r"jobs\.jobvite\.com/([\w-]+)"), ("personio", r"([\w-]+)\.jobs\.personio\.\w+"),
       ("breezy", r"([\w-]+)\.breezy\.hr"), ("comeet", r"comeet\.com/jobs/([\w-]+)")]
SUPPORTED = {"lever", "greenhouse", "smartrecruiters", "recruitee", "workable"}
IGNORE_ID = {"embed", "www", "api", "jobs", "careers", "static", "assets"}

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (veille-studios diagnostic)"})
    r = urllib.request.urlopen(req, timeout=25)
    return r.geturl(), r.read(1_500_000).decode("utf-8", "replace")

def detect(text):
    for kind, pat in ATS:
        for m in re.finditer(pat, text):
            if m.group(1).lower() not in IGNORE_ID:
                return kind, m.group(1)
    return None, None

def main():
    cfg = load("studios.json", {})
    inc, exc = re.compile(cfg["keywords_include"], re.I), re.compile(cfg["keywords_exclude"], re.I)
    rows = []
    for s in cfg["studios"]:
        url = s.get("careers", "")
        if not url.startswith("http"):
            continue
        row = {"studio": s["name"], "url": url}
        try:
            final, html = fetch(url)
            kind, ident = detect(final + "\n" + html)
            row["ats"], row["id"] = kind, ident
            if kind in SUPPORTED:
                jobs = fetch_jobs({"type": kind, "id": ident})
                anim = [j for j in jobs if inc.search(j[0]) and not exc.search(j[0])]
                row.update(verdict="PRÊT", detail=f"{len(jobs)} offres, {len(anim)} en animation",
                           suggestion={"type": kind, "id": ident, "enabled": True})
            elif kind:
                row.update(verdict="ADAPTATEUR", detail=f"système {kind} non pris en charge")
            else:
                links = [unescape(re.sub(r"<[^>]+>|\s+", " ", l)).strip()
                         for l in re.findall(r"<a [^>]*>(.*?)</a>", html, re.S)]
                n = len([l for l in links if inc.search(l) and not exc.search(l)])
                row.update(verdict="HTML?" if n else "JAVASCRIPT", detail=f"{n} liens d'animation visibles" if n else "page chargée par JavaScript ou système inconnu")
        except Exception as e:
            row.update(verdict="ERREUR", detail=str(e)[:80])
        rows.append(row)
        print(row["studio"], "->", row["verdict"], row["detail"])
        time.sleep(1)
    json.dump(rows, open(D + "/diagnostic.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    md = ["# Diagnostic des pages carrières", "", "| Studio | Verdict | Détail |", "|---|---|---|"]
    md += [f"| {r['studio']} | {r['verdict']} | {r['detail']} |" for r in rows]
    open(D + "/diagnostic.md", "w", encoding="utf-8").write("\n".join(md) + "\n")

if __name__ == "__main__":
    main()
