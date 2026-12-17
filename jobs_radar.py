"""Public ATS collection, daily history and skill evidence. No API key."""
import json, re, html
from pathlib import Path
from datetime import datetime, timezone, timedelta
from collections import Counter
import requests
from concurrent.futures import ThreadPoolExecutor
from radar_core import atomic_json
from semantic import analyze, role_patterns
from sources_v9 import SOURCE_URLS, LISTED_STATUS, collect_hubsales, collect_department
import ai_enrichment
from market_sources import BOARDS

PATH = Path(__file__).resolve().parent / "data" / "jobs.json"
# Candidate ATS identifiers: status is reported separately for each source.
SOURCES = [
    *((name,kind,slug) for name,kind,slug,_,_ in BOARDS),
    ("Artefact", "greenhouse", "artefactjobs"),
    ("fifty-five", "workable", "fifty-five"),
    ("Converteo", "teamtailor", "jobs.converteo.com"),
    ("Keyrus", "teamtailor", "jobs.keyrus.fr"),
    ("Hubvisory", "recruitee", "hubvisory"),
    ("NEXTON", "smartrecruiters", "NEXTON"),
    ("Talan", "smartrecruiters", "Talan"),
    ("VO2 Group", "lever", "vo2group"),
    ("Dashlane", "greenhouse", "dashlane"),
    ("Hub’Sales", "official_reference", "hubsales"),
    ("UX-Republic", "department", "smile"),
    ("Ekimetrics", "lever", "ekimetrics"),
    ("Sia (France)", "smartrecruiters_fr", "Sia"),
    ("Niji", "teamtailor_focused", "carrieres.niji.fr"),
    ("Cosmo5 / Labelium", "smartrecruiters_targeted", "Labelium"),
    ("CITECH", "smartrecruiters_targeted", "CITECH"),
    ("Coface", "smartrecruiters_targeted", "Coface"),
    ("Inetum", "smartrecruiters_targeted", "Inetum2"),
    ("EcoVadis", "smartrecruiters_targeted", "ecovadis"),
    ("Contentsquare", "lever", "contentsquare"),
    ("Equativ", "lever", "equativ"),
]
WATCH = ["Hub’Sales","Elevate","Equancy / DigitaLinkers","Cartelis","Optimal Ways","UX-Republic","Usabilis","Niji","frog","Accenture Song","Sia Experience","LunaWeb","Scalian"]
ROLES = {
    "UX / UI / Design": r"\bux\b|\bui\b|product design|service design|design system|user research|designer|ergonom|product builder",
    "Analytics / Tracking": r"analytics|web analyst|digital analyst|tracking|tagging|measurement|product analyst|mesure d.audience|web analyse|web performance|analyste web|analyste digital|analyste produit",
    "CRO": r"\bcro\b|conversion|experiment|expériment",
    "Product": r"product manager|product owner|product lead|product builder|chef de produit",
    "Data / IA": r"data analyst|data engineer|data scientist|power bi|conseil data|analytics engineer|ai engineer|ia engineer|machine learning|consultant data|consultant ia|modélisation|marketing mix modeling|\bmmm\b",
    "MarTech / CRM / GEO": r"martech|\bcrm\b|\bgeo\b|\bseo\b|digital marketing|marketing automation",
}
SKILLS = {
    "MarTech": r"martech|marketing technolog", "CRM": r"\bcrm\b", "MMM": r"marketing mix modeling|\bmmm\b|modélisation marketing", "Air360": r"air360", "SEO": r"\bseo\b",
    "GA4": r"\bga4\b|google analytics", "SQL": r"\bsql\b", "BigQuery": r"\bbigquery\b",
    "Server-side": r"server.side|côté serveur", "Tracking": r"\btracking\b|tagging|plan de marquage",
    "Data Quality": r"data quality|qualité des données", "Privacy": r"rgpd|gdpr|privacy|first.party",
    "Tealium": r"\btealium\b", "GTM": r"\bgtm\b|google tag manager", "Piano Analytics": r"piano analytics",
    "Contentsquare": r"contentsquare", "Python": r"\bpython\b", "JavaScript": r"javascript",
    "Figma": r"\bfigma\b", "Design System": r"design systems?", "UX Research": r"ux research|user research|recherche utilisateur",
    "Accessibilité": r"accessibilit|accessibility|\brgaa\b|\bwcag\b",
    "Prototypage": r"prototyp", "Product Discovery": r"\bdiscovery\b", "CRO": r"\bcro\b|conversion rate",
    "A/B Testing": r"a/b test|ab testing|expérimentation|experimentation", "Kameleoon": r"kameleoon",
    "AB Tasty": r"ab tasty", "IA générative": r"generative ai|ia générative|genai|\bllm\b",
    "IA agentique": r"agentic|agents? ia|ai agents?", "GEO": r"generative engine optimization|\bgeo\b",
    "Design Ops": r"designops|design ops", "Service Design": r"service design", "Éco-conception": r"éco.conception|eco.design",
    "Amplitude": r"\bamplitude\b", "Mixpanel": r"mixpanel", "Power BI": r"power bi",
}
def plain(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]*>", " ", html.unescape(str(s or "")))).strip()
def get(url, **params):
    r=requests.get(url, params=params, timeout=20, headers={"User-Agent":"RadarV369/3.0"})
    r.raise_for_status()
    return r.json()
def workable_jobs(slug):
    """Use Workable's documented public published-jobs feed with details=true.
    Fall back to the public widget if the first route is unavailable.
    See https://help.workable.com/hc/en-us/articles/115012771647
    """
    from urllib.parse import quote
    slug=quote(str(slug),safe="")
    for url in (f"https://www.workable.com/api/accounts/{slug}",
                f"https://apply.workable.com/api/v1/widget/accounts/{slug}"):
        try:
            data=get(url,details="true")
            rows=data["jobs"]
            if isinstance(rows,list):
                return rows
        except (requests.RequestException,ValueError,TypeError,KeyError):
            continue
    raise ValueError("Workable public job feed unavailable")

def workable_description(slug, ident, fallback=""):
    """Read the publicly accessible job detail page rather than treating a
    widget listing with no description as an analysed job. No credentials."""
    if fallback:
        return fallback
    from bs4 import BeautifulSoup
    from urllib.parse import quote
    url=f"https://apply.workable.com/{quote(str(slug),safe='')}/j/{quote(str(ident),safe='')}/"
    try:
        response=requests.get(url,timeout=12,headers={"User-Agent":"RadarV369/3.0"})
        response.raise_for_status()
        soup=BeautifulSoup(response.text,"html.parser")
        for tag in soup.select('script[type="application/ld+json"]'):
            try:
                data=json.loads(tag.string or tag.get_text())
            except (TypeError,ValueError):
                continue
            objects=data if isinstance(data,list) else data.get("@graph",[data]) if isinstance(data,dict) else []
            for item in objects:
                if isinstance(item,dict) and item.get("@type")=="JobPosting" and item.get("description"):
                    return item["description"]
        # Some public postings expose the job description as a rendered
        # element rather than JSON-LD. Avoid extracting the whole web page.
        chunks=soup.select('[data-ui="job-description"], [data-ui="job-requirements"]')
        if chunks:
            return " ".join(block.get_text(" ",strip=True) for block in chunks)
    except requests.RequestException:
        pass
    return ""

def collect(kind, slug):
    if kind=="official_reference":
        yield from collect_hubsales()
    elif kind=="department":
        yield from collect_department()
    elif kind=="market_greenhouse":
        for j in get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs",content="true")["jobs"]:
            if not re.search(r"\b(?:ux|ui|cro|analytics|tracking|tagging|measurement|researcher|designer|design systems?|product analyst|digital analyst|web analyst|experiment(?:ation)?)\b",j["title"],re.I):
                continue
            yield j["id"],j["title"],j["absolute_url"],html.unescape(j.get("content") or ""),j.get("first_published"),(j.get("location") or {}).get("name")
    elif kind=="greenhouse":
        for j in get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs", content="true")["jobs"]:
            yield j["id"],j["title"],j["absolute_url"],j.get("content"),None,j.get("location",{}).get("name")
    elif kind=="workable":
        for j in workable_jobs(slug):
            ident=j.get("shortcode") or j["url"]
            desc=" ".join(str(j.get(key) or "") for key in ("description","requirements")).strip()
            # Fetch details for relevant titles only. A missing detail remains
            # explicitly description_available=False; no zero is imputed.
            if j.get("shortcode") and any(re.search(p,j["title"],re.I) for p in ROLES.values()):
                desc=workable_description(slug,j["shortcode"],desc)
            yield ident,j["title"],j["url"],desc,j.get("published_on"),j.get("city")
    elif kind=="recruitee":
        for j in get(f"https://{slug}.recruitee.com/api/offers/")["offers"]:
            yield j["id"],j["title"],j["careers_url"],str(j.get("description",""))+" "+str(j.get("requirements","")),j.get("published_at"),j.get("city")
    elif kind=="lever":
        for j in get(f"https://api.lever.co/v0/postings/{slug}",mode="json"):
            yield j["id"],j["text"],j["hostedUrl"],j.get("descriptionPlain","")+" "+ " ".join(x.get("content","") for x in j.get("lists",[])),None,j.get("categories",{}).get("location")
    elif kind=="smartrecruiters_targeted":
        # Public Posting API: title/location keyword queries, including every
        # page of each search; deduplicate IDs across queries.
        # https://developers.smartrecruiters.com/docs/endpoints
        postings={}
        for query in ("analytics","tracking","web analyst","digital analyst","product analyst",
                      "analyste web","UX","UI designer","product designer","design system","CRO"):
            offset=0
            while True:
                result=get(f"https://api.smartrecruiters.com/v1/companies/{slug}/postings",
                           q=query,limit=100,offset=offset)
                content=result["content"]
                for j in content:
                    if any(re.search(p,j["name"],re.I) for p in ROLES.values()):
                        postings[j["id"]]=j
                offset+=len(content)
                if offset>=result["totalFound"]: break
                if not content or offset>=5000: raise ValueError("Pagination recherche incomplète")
        for j in postings.values():
            if not str(j.get("ref","")).startswith("https://api.smartrecruiters.com/"):
                raise ValueError("URL détail non reconnue")
            d=get(j["ref"])
            loc=j.get("location") or {}
            location=", ".join(str(loc[k]) for k in ("city","country") if loc.get(k))
            yield j["id"],j["name"],f"https://jobs.smartrecruiters.com/{slug}/{j['id']}", " ".join(v.get("text","") for v in d.get("jobAd",{}).get("sections",{}).values()),j.get("releasedDate"),location
    elif kind in ("smartrecruiters","smartrecruiters_fr"):
        offset=0
        while True:
            page=get(f"https://api.smartrecruiters.com/v1/companies/{slug}/postings",limit=100,offset=offset)
            for j in page["content"]:
                if kind=="smartrecruiters_fr":
                    country=str(j.get("location",{}).get("country") or "").lower()
                    if not country: raise ValueError("Pays manquant : périmètre France non vérifiable")
                    if country not in ("fr","france"): continue
                if not any(re.search(p,j["name"],re.I) for p in ROLES.values()) and not re.search(r"digital|data|performance|experience|marketing",j["name"],re.I): continue
                if not str(j.get("ref","")).startswith("https://api.smartrecruiters.com/"): raise ValueError("URL détail non reconnue")
                d=get(j["ref"])
                yield j["id"],j["name"],f"https://jobs.smartrecruiters.com/{slug}/{j['id']}", " ".join(v.get("text","") for v in d.get("jobAd",{}).get("sections",{}).values()),j.get("releasedDate"),j.get("location",{}).get("city")
            offset+=len(page["content"])
            if offset>=page["totalFound"]: break
            if not page["content"] or offset>=5000: raise ValueError("Pagination incomplète")
    elif kind in ("teamtailor","teamtailor_focused"):
        # Public career pages expose structured JobPosting JSON-LD, no private API.
        from bs4 import BeautifulSoup
        from urllib.parse import urljoin,urlparse
        base=f"https://{slug}"
        def page(url):
            r=requests.get(url,timeout=20,headers={"User-Agent":"RadarV369/3.0"})
            r.raise_for_status()
            return BeautifulSoup(r.text,"html.parser")
        links=set()
        # Follow listing pagination and canonicalize localized links by job ID.
        listing=base+"/jobs"
        by_id={}
        for number in range(1,21):
            before=len(by_id)
            try:
                soup=page(listing if number==1 else listing+"?page="+str(number))
            except requests.HTTPError as error:
                if number>1 and error.response is not None and error.response.status_code==404: break
                raise
            for a in soup.select("a[href]"):
                u=urljoin(base,a["href"])
                match=re.search(r"/jobs/(\d+)(?:-[^/]+)?$",urlparse(u).path.rstrip("/"))
                if urlparse(u).netloc==slug and match:
                    canonical=base+urlparse(u).path.rstrip("/")
                    if match.group(1) not in by_id or urlparse(canonical).path.startswith("/jobs/"):
                        by_id[match.group(1)]=canonical
            if len(by_id)==before: break
        links=set(by_id.values())
        if not links: raise ValueError("No job links detected; source requires review")
        # Focused sources can expose hundreds of unrelated openings. The URL
        # slug is used only as a prefilter; description/title still verified.
        if kind=="teamtailor_focused":
            links={u for u in links if re.search(r"analytics|analyst|tracking|tagging|data|design|\bux\b|\bui\b|digital|marketing|cro|product|produit|ergonom|measurement|research|conversion|performance",urlparse(u).path,re.I)}
        for u in sorted(links):
            parsed=False
            for tag in page(u).select('script[type="application/ld+json"]'):
                try: obj=json.loads(tag.string or tag.get_text())
                except ValueError: continue
                for j in (obj if isinstance(obj,list) else obj.get("@graph",[obj]) if isinstance(obj,dict) else []):
                    if j.get("@type")!="JobPosting": continue
                    parsed=True
                    loc=j.get("jobLocation",{})
                    yield re.search(r"/jobs/(\d+)",u).group(1),j.get("title",""),u,j.get("description"),j.get("datePosted"),plain(loc)
            if not parsed: raise ValueError("JobPosting missing; collection may be incomplete")
def load():
    if PATH.exists(): return json.loads(PATH.read_text(encoding="utf-8"))
    return {"jobs":[],"sources":[],"generated_at":None}
def refresh():
    old=load()
    now=datetime.now(timezone.utc).isoformat()
    jobs={}
    teamtailor_companies={company for company,kind,slug in SOURCES if kind in ("teamtailor","teamtailor_focused")}
    for j in old["jobs"]:
        if j["company"] in teamtailor_companies:
            match=re.search(r"/jobs/(\d+)",j.get("url",""))
            if match: j={**j,"id":j["company"]+":"+match.group(1)}
        jobs[j["id"]]=j
    status=[]
    ai_left=ai_enrichment.budget() if ai_enrichment.enabled() else 0
    prior_status={r.get("company"):r for r in old.get("sources",[])}
    # Network I/O is parallelised conservatively; analysis and writes stay serial.
    with ThreadPoolExecutor(max_workers=4) as executor:
        futures={company:executor.submit(lambda k=kind,s=slug:list(collect(k,s))) for company,kind,slug in SOURCES}
        for company,kind,slug in SOURCES:
            seen=set()
            staged={}
            try:
                rows=futures[company].result()
                for ident,title,url,desc,published,loc in rows:
                    if not isinstance(url,str) or not url.startswith("https://"): raise ValueError("URL de fiche absente ou invalide")
                    if not isinstance(title,str) or not title.strip() or ident is None: raise ValueError("Fiche sans titre ou identifiant")
                    key=f"{company}:{ident}"
                    description=plain(desc)
                    analysis=analyze(title,description,ROLES,SKILLS)
                    lanes=[r["role"] for r in analysis["role_evidence"]]
                    if not lanes: continue
                    skills=[r["skill"] for r in analysis["skill_evidence"]]
                    prior=jobs.get(key,{})
                    existing=prior.get("analysis") or {}
                    if existing.get("fingerprint")==analysis["fingerprint"] and existing.get("ai"):
                        analysis["ai"]=existing["ai"]
                    elif ai_left and description:
                        ai_left-=1
                        try:
                            ai=ai_enrichment.enrich(title,description)
                            if ai: analysis["ai"]=ai
                        except Exception:
                            analysis["ai_status"]="Enrichissement indisponible ; analyse locale conservée"
                    staged[key]={"id":key,"company":company,"title":title,"url":url,"location":plain(loc),"published_at":published,"first_seen":jobs.get(key,{}).get("first_seen",now),"last_seen":now,"active":True,"lanes":lanes,"skills":skills,"description_available":bool(description),"description_excerpt":description[:180],"analysis":analysis,"verification":"listed_unconfirmed" if kind=="official_reference" else "source_verified","source_kind":kind}
                    seen.add(key)
                jobs.update(staged)
                for j in jobs.values():
                    if j["company"]==company and j["id"] not in seen: j["active"]=False
                status.append({"company":company,"status":LISTED_STATUS if kind=="official_reference" else "OK","count":len(seen),"described":sum(bool(j.get("description_available")) for j in staged.values()),"last_success":now,"method":kind,"url":SOURCE_URLS.get(company,"")})
                print(f"{company}: {len(seen)} offre(s), {sum(bool(j.get('description_available')) for j in staged.values())} description(s)",flush=True)
            except Exception as e:
                status.append({"company":company,"status":"Erreur / à vérifier","detail":str(e)[:180],"last_success":prior_status.get(company,{}).get("last_success"),"method":kind,"url":SOURCE_URLS.get(company,"")})
                print(f"{company}: collecte indisponible ({type(e).__name__})",flush=True)
    if not any(s["status"] in ("OK",LISTED_STATUS) for s in status): raise RuntimeError("All sources failed; last good snapshot preserved")
    payload={"generated_at":now,"collector_version":"9.7","sources":status,"jobs":list(jobs.values())}
    from market_history import update_ledger
    update_ledger(PATH.with_name("market_history.json"),payload)
    atomic_json(PATH,payload)
    from skill_demand import ROLES as DEMAND_ROLES, current_sample, ranking
    for role in DEMAND_ROLES:
        active,described,_=current_sample(payload,role,related=True)
        summary={"role":role,"active":len(active),"described":len(described),
                 "companies":sorted({j["company"] for j in described}),
                 "top":ranking(described)[:8]}
        print("DEMAND_SUMMARY "+json.dumps(summary,ensure_ascii=False),flush=True)
if __name__=="__main__": refresh()
