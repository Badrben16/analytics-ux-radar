"""Role filters and joint skills. Observed co-mentions are not job titles."""
from collections import Counter, defaultdict
from datetime import date
import re

from benchmark_metrics import unique_offers
from radar_core import decision_metrics, parse_stamp
from skill_demand import ROLES, eligible, normalize_skills, role_match, SKILL_SCHEMA

BOTH, WEB, UX, CRO, HYBRID, ALL = (
    "Les deux métiers", "Web Analytics", "UX/UI", "CRO", "Profil hybride", "Tout le Radar")
FOCUSES = (BOTH, WEB, UX, CRO, HYBRID)
ROLE = {WEB: ROLES[0], UX: ROLES[1]}
NEWS = {BOTH: ["Web Analytics","UX / UI","Convergence"], WEB:["Web Analytics"],
        UX:["UX / UI"], CRO:["Convergence"], HYBRID:["Convergence"]}

# Deliberately disjoint. SQL, reporting, generic tracking, bare GTM and
# server-side rendering are too broad to establish web measurement alone.
MEASURE = {"Google Analytics (dont GA4)", "Adobe Analytics", "Piano Analytics / AT Internet",
           "Matomo", "Amplitude", "Mixpanel", "Product Analytics", "Tealium", "Tag management",
           "Plan de marquage", "Data layer", "Contentsquare", "Air360", "Analyse de parcours / funnels"}
DESIGN = {"Figma", "UX Research", "Tests utilisateurs", "Design System", "Wireframing",
          "UI / interaction design", "Prototypage", "UX writing", "Ateliers UX", "Design Ops",
          "Accessibilité", "Service Design"}
EXPERIMENT = {"CRO", "Kameleoon", "AB Tasty"}
PROFILE_VERSION = 1


def anchors(job):
    skills=normalize_skills(job.get("skills"))
    web, ux=skills & MEASURE, skills & DESIGN
    # An employer name can appear in the company description.
    company=str(job.get("company") or "").casefold()
    web={s for s in web if s.casefold()!=company}
    ux={s for s in ux if s.casefold()!=company}
    hits=(job.get("analysis") or {}).get("skill_evidence") or []
    if "GTM" in skills and any("google tag manager" in str(h.get("excerpt") or "").casefold() for h in hits):
        web.add("GTM")
    return web,ux


def is_cro(job):
    skills=normalize_skills(job.get("skills"))
    title=job.get("title") or ""
    if skills & EXPERIMENT or re.search(r"\b(?:cro|conversion rate|exp[ée]rimentation|a/b test(?:ing)?)\b",title,re.I):
        return True
    # The legacy extractor labels "expérimentation" in any context as A/B.
    hits=(job.get("analysis") or {}).get("skill_evidence") or []
    return "A/B Testing" in skills and any(re.search(r"\b(?:a/b|ab) test",h.get("excerpt") or "",re.I) for h in hits)


def matches(job, focus, related=True):
    if focus==ALL:
        return True
    if focus in ROLE:
        return role_match(job, ROLE[focus], related)
    if focus==BOTH:
        return any(role_match(job,role,related) for role in ROLES)
    if focus==CRO:
        return is_cro(job)
    if focus==HYBRID:
        web,ux=anchors(job)
        return bool(web and ux)
    raise ValueError("Périmètre inconnu")


def scoped(payload, focus, related=True):
    return {**payload, "jobs":[r for r in payload.get("jobs",[]) if matches(r,focus,related)]}


def current(payload, focus, related=True, now=None):
    rows=decision_metrics({},payload,now=now)["evidence_jobs"]
    return [r for r in unique_offers(rows) if eligible(r) and matches(r,focus,related)]


def pair_counts(rows):
    counts=Counter()
    recruiters=defaultdict(set)
    for job in unique_offers(rows):
        web,ux=anchors(job)
        for a in web:
            for b in ux:
                counts[a,b]+=1
                recruiters[a,b].add(job["company"])
    return [{"Mesure web":a,"UX/UI":b,"Offres":counts[a,b],"Recruteurs":len(recruiters[a,b])}
            for a,b in sorted(counts, key=lambda p:(-len(recruiters[p]),-counts[p],p))]


def archive_series(payload, focus, related=True, months=12):
    """Proportion of a profile within its dated reference set. No carried values."""
    end=parse_stamp(payload.get("generated_at"))
    if not end:
        return []
    # Same reference pool for all job types, including adjacent titles with dual evidence.
    reference = (BOTH, HYBRID, CRO)
    bins=defaultdict(list)
    for r in unique_offers(payload.get("jobs",[])):
        dt=parse_stamp(r.get("published_at"))
        if not eligible(r) or not dt or dt.date()>end.date() or (r.get("analysis") or {}).get("version")!=SKILL_SCHEMA:
            continue
        if any(matches(r,s,related) for s in reference):
            bins[dt.year,dt.month].append(r)
    result=[]
    for offset in reversed(range(months)):
        year,m=divmod(end.year*12+end.month-1-offset,12)
        group=bins[year,m+1]
        sub=[r for r in group if matches(r,focus,related)]
        result.append({"Mois":date(year,m+1,1).strftime("%Y-%m"),
                       "Fiches du profil":len(sub) if group else None,
                       "Base":len(group) or None,"Part (%)":round(100*len(sub)/len(group),1) if group else None,
                       "Recruteurs":len({r["company"] for r in sub}) if group else None})
    return result


def coverage_counts(rows):
    """One day's totals for a single successful employer. Freeze at collection."""
    rows=[r for r in unique_offers(rows) if eligible(r)]
    profiles = {f:sum(matches(r,f) for r in rows) for f in (*FOCUSES,ALL)}
    for f in (BOTH, WEB, UX):
        profiles[f+" · ciblé"]=sum(matches(r,f,False) for r in rows)
    return {"version":PROFILE_VERSION, "counts":profiles}


def observations(ledger,focus,related=True):
    """Do not reconstruct historic headcounts from today's vacancies."""
    key=focus+" · ciblé" if focus in (BOTH,WEB,UX) and not related else focus
    daily=[]
    for d in sorted(ledger.get("days",[]),key=lambda d:d["date"]):
        observed={}
        for s in d.get("sources",[]):
            p=s.get("profiles") or {}
            if s.get("status")!="OK" or p.get("version")!=PROFILE_VERSION or s.get("skill_schema")!=SKILL_SCHEMA:
                continue
            n=(p.get("counts") or {}).get(key)
            if isinstance(n,int):
                observed[s["company"]]=n
        daily.append({"Date":d["date"],"Fiches actives":sum(observed.values()) if observed else None,
                      "Recruteurs":sum(n>0 for n in observed.values()) if observed else None,
                      "Sources suivies":len(observed) or None})
    return daily
