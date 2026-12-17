"""Official source registry and conservative adapters for public careers pages."""
from datetime import datetime
import re
from urllib.parse import urljoin,urlparse

HUB_URL="https://www.hubsales.fr/carriere"
UX_URL="https://jobs.smile.eu/departments/ux-republic"
SOURCE_URLS={
    "Hub’Sales":HUB_URL,
    "UX-Republic":UX_URL,
    "Ekimetrics":"https://jobs.lever.co/ekimetrics/",
    "Sia (France)":"https://jobs.smartrecruiters.com/Sia",
    "Elevate":"https://www.elevate-agency.com/carrieres",
    "Equancy / DigitaLinkers":"https://www.equancy.com/nous-rejoindre",
    "Converteo":"https://jobs.converteo.com/jobs",
    "fifty-five":"https://apply.workable.com/fifty-five/",
    "Niji":"https://carrieres.niji.fr/jobs",
    "Cosmo5 / Labelium":"https://jobs.smartrecruiters.com/Labelium",
    "CITECH":"https://jobs.smartrecruiters.com/CITECH",
    "Coface":"https://jobs.smartrecruiters.com/Coface",
    "Inetum":"https://jobs.smartrecruiters.com/Inetum2",
    "EcoVadis":"https://jobs.smartrecruiters.com/ecovadis",
    "Contentsquare":"https://jobs.lever.co/contentsquare/",
    "Equativ":"https://jobs.lever.co/equativ/",
}
LISTED_STATUS="Référencée · activité non confirmée"

def fetch_page(url):
    import requests
    from bs4 import BeautifulSoup
    r=requests.get(url,timeout=(5,15),headers={"User-Agent":"RadarV369/9 (public career watch)"})
    r.raise_for_status()
    return BeautifulSoup(r.text,"html.parser")

def hubsales_listing(soup):
    found={}
    for a in soup.select("a[href]"):
        u=urljoin(HUB_URL,a["href"])
        parsed=urlparse(u)
        if parsed.netloc=="www.hubsales.fr" and re.fullmatch(r"/posts/[a-zA-Z0-9-]+/?",parsed.path):
            t=" ".join(a.stripped_strings)
            found[u.split("?")[0].rstrip("/")]=t
    if not found:
        raise ValueError("Aucune fiche détectée : vérifier la structure, pas de zéro implicite.")
    return found

def collect_hubsales(page=fetch_page):
    for url,label in hubsales_listing(page(HUB_URL)).items():
        detail=page(url)
        title=detail.find("h1")
        if title is None or not title.get_text(strip=True):
            raise ValueError("Titre de fiche manquant : collecte partielle")
        # Strip nav/footer/contact; limit body to the job section before join-us.
        body=[]
        for node in title.find_all_next(["h1","h2","h3","h4","p","li"]):
            line=node.get_text(" ",strip=True)
            if re.search(r"^(être un collaborateur|rejoignez-nous|navigation|à propos|hub'sales)",line,re.I):
                break
            if line and "@" not in line: body.append(line)
        match=re.search(r"\b[A-Z][a-z]{2}\s+\d{1,2},\s+\d{4}\b",label)
        date=None
        if match:
            try: date=datetime.strptime(match.group(),"%b %d, %Y").date().isoformat()
            except ValueError: pass
        yield urlparse(url).path.split("/")[-1],title.get_text(" ",strip=True),url," ".join(body),date,"Paris" if re.search(r"\bParis\b",label,re.I) else ""

def collect_department(page=fetch_page):
    import json
    from urllib.parse import urljoin
    soup=page(UX_URL)
    links={}
    for a in soup.select("a[href]"):
        url=urljoin(UX_URL,a["href"])
        parsed=urlparse(url)
        match=re.fullmatch(r"/jobs/(\d+)(?:-[^/]+)?/?",parsed.path)
        if parsed.netloc=="jobs.smile.eu" and match: links[match.group(1)]=url.split("?")[0]
    if not links:
        if re.search(r"aucune offre correspondante|no matching jobs",soup.get_text(" ",strip=True),re.I):
            return
        raise ValueError("Aucune offre ni état vide explicite trouvé")
    for ident,url in sorted(links.items()):
        valid=False
        for tag in page(url).select('script[type="application/ld+json"]'):
            try: obj=json.loads(tag.string or tag.get_text())
            except ValueError: continue
            candidates=obj if isinstance(obj,list) else obj.get("@graph",[obj]) if isinstance(obj,dict) else []
            for item in candidates:
                if isinstance(item,dict) and item.get("@type")=="JobPosting":
                    valid=True
                    yield ident,item["title"],url,item.get("description"),item.get("datePosted"),item.get("jobLocation")
        if not valid: raise ValueError("JobPosting manquant : collecte partielle")
