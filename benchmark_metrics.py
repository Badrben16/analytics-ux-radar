"""Pure benchmark statistics: one distinct offer per numerator and denominator."""
from collections import Counter
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

SCOPES = {
    "Web Analytics + UX/UI": {"Analytics / Tracking", "UX / UI / Design"},
    "Web Analytics / Tracking": {"Analytics / Tracking"},
    "UX / UI / Design": {"UX / UI / Design"},
    "Tous les métiers du radar": None,
}

def canonical_url(value):
    if not isinstance(value, str) or not value:
        return None
    parts=urlsplit(value)
    if not parts.netloc:
        return None
    query=urlencode([(k,v) for k,v in parse_qsl(parts.query,keep_blank_values=True) if not k.lower().startswith("utm_")])
    return urlunsplit((parts.scheme.lower(),parts.netloc.lower(),parts.path.rstrip("/"),query,""))

def unique_offers(rows):
    ids=set(); urls=set(); result=[]
    for row in rows:
        company=row.get("company")
        ident=(company,row.get("id")) if row.get("id") else None
        url=canonical_url(row.get("url"))
        link=(company,url) if url else None
        if (ident is not None and ident in ids) or (link is not None and link in urls):
            continue
        if ident is not None: ids.add(ident)
        if link is not None: urls.add(link)
        result.append(row)
    return result

def filter_offers(rows, scope, companies=None):
    lanes=SCOPES[scope]
    return [r for r in unique_offers(rows) if (not companies or r.get("company") in companies)
            and (lanes is None or bool(lanes & set(r.get("lanes") or [])))]

def skill_stats(rows):
    offers=unique_offers(rows)
    total=len(offers)
    counts=Counter(s for j in offers for s in set(j.get("skills") or []) if s)
    return [{"Compétence":s,"Offres distinctes":n,"Base (offres)":total,
             "Part (%)":round(100*n/total,1)} for s,n in counts.most_common()]

def matrix_stats(rows, skills):
    offers=unique_offers(rows)
    companies=sorted({j.get("company") for j in offers if j.get("company")})
    result=[]
    for company in companies:
        subset=[j for j in offers if j.get("company")==company]
        base=len(subset)
        c=Counter(s for j in subset for s in set(j.get("skills") or []) if s)
        for skill in skills:
            n=c[skill]
            result.append({"Entreprise":company,"Compétence":skill,"Offres distinctes":n,
                           "Base (offres)":base,"Part (%)":round(100*n/base,1),
                           "Cellule":f"{n}/{base} · {100*n/base:.1f} %"})
    return result
