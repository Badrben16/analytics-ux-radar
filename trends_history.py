"""Google Trends history: link to official comparison + validated CSV import."""
import csv
import io
import re
from datetime import date
from urllib.parse import urlencode, quote

START=date(2017,1,1)
TERMS=('"web analyst" + "digital analyst" + "analyste web"',
       '"ux designer" + "ui designer" + "ux ui designer"')

def comparison_url(region="FR", end=None):
    if region not in ("FR",""):
        raise ValueError("Region must be France or world")
    end=end or date.today()
    params={"date":f"{START.isoformat()} {end.isoformat()}","q":",".join(TERMS),"hl":"fr"}
    if region: params["geo"]=region
    return "https://trends.google.com/trends/explore?"+urlencode(params,quote_via=quote)

def _role(header):
    text=header.casefold()
    if any(t in text for t in ("web analyst","digital analyst","analyste web","web analytics")):
        return "Web Analytics"
    if any(t in text for t in ("ux designer","ui designer","ux ui designer","ux/ui","ux design")):
        return "UX / UI"
    return None

def _date(value):
    value=value.strip()
    match=re.match(r"^(\d{4}-\d{2})(?:-(\d{2}))?(?:\s|$)",value)
    if not match:
        raise ValueError("Date non reconnue dans l'export Google Trends")
    return date.fromisoformat(match.group(1)+"-"+(match.group(2) or "01"))

def _value(value):
    raw=value.strip().replace(",",".")
    if raw in ("<1","< 1"):
        return None,"<1"
    if not raw:
        return None,""
    try: number=float(raw)
    except ValueError: raise ValueError("Indice non numérique dans l'export") from None
    if not 0<=number<=100:
        raise ValueError("Indice Google Trends hors de l'échelle 0–100")
    return number,raw

def parse_csv(raw):
    """Read both terms from the SAME CSV so indices share one normalization."""
    if len(raw)>2_000_000: raise ValueError("Fichier CSV trop volumineux")
    content=raw.decode("utf-8-sig")
    for delimiter in (",",";","\t"):
        rows=list(csv.reader(io.StringIO(content),delimiter=delimiter))
        header_index=None
        cols={}
        for i,row in enumerate(rows[:12]):
            if len(row)<3:
                continue
            if row[0].strip().lower() not in ("month","mois","week","semaine","day","jour","date","année","year"):
                continue
            pairs=[(idx,_role(header)) for idx,header in enumerate(row[1:],1)]
            for idx,role in pairs:
                if role and role not in cols: cols[role]=idx
                elif role: raise ValueError("Plusieurs séries d'un même métier : comparez deux groupes, pas des exports séparés.")
            if set(cols)=={"Web Analytics","UX / UI"}:
                header_index=i
                break
        if header_index is None:
            continue
        result=[]
        seen=set()
        for row in rows[header_index+1:]:
            if not row or not any(cell.strip() for cell in row): continue
            if len(row)<=max(cols.values()): raise ValueError("Ligne de données incomplète")
            d=_date(row[0])
            if d in seen: raise ValueError("Date en double dans l'export")
            seen.add(d)
            a,ar=_value(row[cols["Web Analytics"]]);b,br=_value(row[cols["UX / UI"]])
            result.append({"Date":d.isoformat(),"Web Analytics":a,"UX / UI":b,"Web Analytics (source)":ar,"UX / UI (source)":br})
        if len(result)<2: raise ValueError("Deux points datés au minimum sont nécessaires")
        result.sort(key=lambda x:x["Date"])
        return {"rows":result,"series":{role:rows[header_index][idx] for role,idx in cols.items()},"period":rows[header_index][0]}
    raise ValueError("CSV Google Trends attendu : date, groupe Web Analyst et groupe UX/UI Designer comparés ensemble.")

