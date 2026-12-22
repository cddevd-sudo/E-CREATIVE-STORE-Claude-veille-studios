"""Usage : python detect.py https://page-carrieres-du-studio
Repère le système de recrutement et affiche la ligne à coller dans studios.json."""
import re, sys, urllib.request
url = sys.argv[1]
html = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=25).read().decode("utf-8", "replace")
for kind, pat in [("lever", r"jobs\.lever\.co/([\w-]+)"), ("greenhouse", r"greenhouse\.io/(?:embed/job_board\?for=)?([\w-]+)"),
                  ("smartrecruiters", r"smartrecruiters\.com/([\w-]+)"), ("recruitee", r"([\w-]+)\.recruitee\.com"),
                  ("workable", r"apply\.workable\.com/([\w-]+)")]:
    m = re.search(pat, html)
    if m:
        print(f'{{"type": "{kind}", "id": "{m.group(1)}", "enabled": true}}'); sys.exit()
print("Aucun système connu détecté (Workday, Dayforce, site maison…). Garde type=html si la page est statique.")
