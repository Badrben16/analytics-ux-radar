"""Employer demand measured from actual monitored job descriptions.

This is not a labour-market census. Historic cells without a documented
publication date and retained description remain unknown, not zero.
"""
from collections import Counter, defaultdict
from datetime import datetime, timezone
import re
import unicodedata
from benchmark_metrics import unique_offers
from radar_core import decision_metrics, parse_stamp
from market_history import emerging
from semantic import VERSION as SKILL_SCHEMA

ROLES = ("Web Analyst", "UX/UI Designer")
YEARS = tuple(range(2017, 2027))
LANES = {"Web Analyst": "Analytics / Tracking", "UX/UI Designer": "UX / UI / Design"}
STRICT = {
    "Web Analyst": r"\b(?:web|digital|product)\s+(?:analytics|analyst)\b|\banalytics\s+(?:web|digital)\b|\btracking\b|\btagging\b|mesure d.audience|digital\s+(?:media\s+)?measurement|webanalyst|analyste (?:web|digital|produit)|web performance|web analyse",
    "UX/UI Designer": r"\b(?:ux|ui)\b|\b(?:product|service|interaction|experience)\s+design(?:er)?\b|\bdesign\s+system(?:s)?\b|\buser\s+research(?:er)?\b|\bergonome\b",
}
ALIASES = {
    "GA4": "Google Analytics (dont GA4)",
    "Google Analytics": "Google Analytics (dont GA4)",
    "Google Analytics (version non précisée)": "Google Analytics (dont GA4)",
    "Piano / AT Internet": "Piano Analytics / AT Internet",
    "Piano Analytics": "Piano Analytics / AT Internet",
    "AT Internet": "Piano Analytics / AT Internet",
    "Looker Studio": "Looker Studio / Data Studio",
    "Data Studio": "Looker Studio / Data Studio",
    "Expérimentation": "A/B Testing",
}

def normalize_skills(values):
    return {ALIASES.get(s, s) for s in (values or []) if isinstance(s, str) and s.strip()}

def role_match(job, role, related=False):
    if role not in ROLES:
        raise ValueError("Métier inconnu")
    title = "".join(c for c in unicodedata.normalize("NFKD", str(job.get("title") or "").lower())
                    if not unicodedata.combining(c))
    direct=bool(re.search(STRICT[role],title))
    if direct:
        return True
    if role=="Web Analyst":
        # Explicit web-analytics stack supports a generic consultant title.
        # Generic SQL/Python/data mentions alone are not web-analytics proof.
        stack=normalize_skills(job.get("skills"))
        anchors={"Google Analytics (dont GA4)","GTM","Adobe Analytics","Piano Analytics / AT Internet",
                 "Tracking","Plan de marquage","Data layer","Tealium","Matomo","Contentsquare",
                 "Server-side","Tag management","Amplitude","Mixpanel"}
        contextual=bool(re.search(r"analytics|analyst|analyste|consultant|measurement|performance|cro",title)
                        and len(stack & anchors)>=2)
        if contextual:
            return True
    return bool(related and LANES[role] in (job.get("lanes") or []))

def eligible(job):
    return bool(job.get("description_available") and job.get("company") and
                isinstance(job.get("url"), str) and job["url"].startswith("https://") and
                job.get("verification") != "listed_unconfirmed")

def current_sample(payload, role, companies=None, related=False, now=None):
    """Match titles first; denominator includes all described eligible offers,
    including valid descriptions in which no tracked skill was detected."""
    m = decision_metrics({}, payload, now=now)
    rows = [j for j in unique_offers(m["evidence_jobs"])
            if role_match(j, role, related) and (not companies or j.get("company") in companies)]
    return rows, [j for j in rows if eligible(j)], m

def ranking(rows):
    rows = unique_offers(rows)
    n = len(rows)
    counts = Counter()
    employer_sets = defaultdict(set)
    for job in rows:
        for skill in normalize_skills(job.get("skills")):
            counts[skill] += 1
            employer_sets[skill].add(job["company"])
    return [{"Compétence": s, "Offres": count, "Base": n, "Part (%)": round(100*count/n, 1),
             "Entreprises": len(employer_sets[s]), "Recruteurs": ", ".join(sorted(employer_sets[s]))}
            for s, count in sorted(counts.items(), key=lambda p: (-p[1], -len(employer_sets[p[0]]), p[0].casefold()))]

def evidence(rows, skill=None, role=None):
    result=[]
    for job in unique_offers(rows):
        normalized=normalize_skills(job.get("skills"))
        if skill and skill not in normalized:
            continue
        hits=(job.get("analysis") or {}).get("skill_evidence") or []
        snippets=[h.get("excerpt") for h in hits
                  if h.get("excerpt") and (not skill or ALIASES.get(h.get("skill"),h.get("skill")) == skill)]
        result.append({"Entreprise":job["company"], "Périmètre":("Métier ciblé" if role and role_match(job,role,False) else "Profil proche" if role else ""), "Offre":str(job.get("title") or ""),
                       "Lieu":str(job.get("location") or ""),
                       "Date de publication":job.get("published_at") or "Non renseignée",
                       "Compétences":", ".join(sorted(normalized)),
                       "Extrait de la mention": " • ".join(snippets) if snippets else "Extrait ciblé non conservé : consulter l’annonce.",
                       "Lien":job["url"]})
    return result

def historical_sample(payload, role, companies=None, related=False):
    """Retained records only, active or closed, with explicit publication year.
    Missing publication dates are not imputed from first_seen."""
    return [j for j in unique_offers(payload.get("jobs", []))
            if eligible(j) and role_match(j, role, related)
            and (not companies or j.get("company") in companies)
            and parse_stamp(j.get("published_at")) is not None
            and parse_stamp(j["published_at"]).year in YEARS]

def annual_matrix(rows):
    year_rows={year:[] for year in YEARS}
    for job in unique_offers(rows):
        date=parse_stamp(job.get("published_at"))
        if date and date.year in year_rows:
            year_rows[date.year].append(job)
    bases={y:len(r) for y,r in year_rows.items()}
    ranked=ranking([j for rows in year_rows.values() for j in rows])
    counts={y:Counter(s for j in r for s in normalize_skills(j.get("skills"))) for y,r in year_rows.items()}
    result=[]
    for entry in ranked:
        skill=entry["Compétence"]
        row={"Compétence":skill}
        for year in YEARS:
            n=bases[year]
            row[str(year)]=f"{counts[year][skill]}/{n} · {100*counts[year][skill]/n:.0f} %" if n else "—"
        result.append(row)
    return bases,result

def role_emerging(ledger, payload, role, companies=None, related=False, days=30, today=None):
    """Historic new-job IDs are linked to retained role titles. Unmatched IDs
    do not create evidence or enter the denominator. Preserve period coverage."""
    mapping={(j.get("company"), j.get("id")):j for j in unique_offers(payload.get("jobs",[]))
             if j.get("id") and (role is None or role_match(j,role,related))}
    filtered={"days":[]}
    for day in ledger.get("days", []):
        sources=[]
        for source in day.get("sources", []):
            company=source.get("company")
            if (companies and company not in companies) or source.get("skill_schema")!=SKILL_SCHEMA or not source.get("described"):
                continue
            new=[{**job,"skills":sorted(normalize_skills(job.get("skills")))}
                 for job in source.get("new_jobs",[]) if (company,job.get("id")) in mapping]
            sources.append({**source,"new_jobs":new})
        filtered["days"].append({**day,"sources":sources})
    return emerging(filtered, days=days, today=today)

def candidates(rows):
    """Terms from real offers, not validated or counted as required skills."""
    co=defaultdict(set)
    counts=Counter()
    for job in unique_offers(rows):
        for skill in set((job.get("analysis") or {}).get("candidate_skills") or []):
            if skill and skill not in normalize_skills(job.get("skills")):
                counts[skill]+=1
                co[skill].add(job["company"])
    return [{"Terme à vérifier":s,"Offres":n,"Recruteurs":", ".join(sorted(co[s]))}
            for s,n in sorted(counts.items(),key=lambda x:(-x[1],x[0]))]


def coverage_rows(payload, role, companies=None, related=False, now=None):
    """Distinguish no relevant vacancy, missing descriptions, and failed or
    stale sources. Never turn unobserved companies into zero demand."""
    active, described, metrics=current_sample(payload,role,companies,related,now)
    source_status={s.get("company"):s.get("status") for s in payload.get("sources",[]) if s.get("company")}
    names=set(source_status)|{j["company"] for j in payload.get("jobs",[]) if j.get("company")}
    if companies:
        names=names.intersection(companies)
    active_counts=Counter(j["company"] for j in active)
    described_counts=Counter(j["company"] for j in described)
    fresh=metrics["jobs_age"] is not None and metrics["jobs_age"]<=48
    output=[]
    for company in sorted(names):
        status=source_status.get(company,"Non collectée")
        verified=fresh and status=="OK"
        n=active_counts[company] if verified else None
        d=described_counts[company] if verified else None
        label=("Collecte ancienne" if status=="OK" and not fresh else status if not verified else
               "Aucune offre pour ce métier" if not n else "Descriptions manquantes" if not d else
               "Descriptions partielles" if d<n else "Descriptions disponibles")
        output.append({"Entreprise":company,"État":label,"Offres du métier":n,"Descriptions":d})
    return sorted(output,key=lambda r:(-(r["Descriptions"] or 0),-(r["Offres du métier"] or 0),r["Entreprise"].casefold()))


def heatmap_rows(active,described,skills):
    """Each distinct described offer contributes at most one mention per skill.
    Companies with title-only offers are visible, with null counts and ratios."""
    active=unique_offers(active)
    described=unique_offers(described)
    names=sorted({j["company"] for j in active if j.get("company")})
    counts=Counter(j["company"] for j in described)
    hits=Counter((j["company"],s) for j in described for s in normalize_skills(j.get("skills")))
    ordered=sorted(names,key=lambda c:(-counts[c],c.casefold()))
    result=[]
    for company in ordered:
        n=counts[company]
        for skill in skills:
            k=hits[(company,skill)] if n else None
            result.append({"Entreprise":company,"Compétence":skill,"Offres":k,"Base":n,
                           "Part (%)":round(100*k/n,1) if n else None,
                           "Cellule":f"{k}/{n}" if n else "—"})
    return result
