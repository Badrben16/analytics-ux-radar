"""Pure, consistent role-scoped inputs for the executive overview."""
from skill_demand import role_match
from benchmark_metrics import unique_offers

SCOPES=("Tous les métiers","Web Analytics","UX/UI")
ROLE_MAP={"Web Analytics":"Web Analyst","UX/UI":"UX/UI Designer"}
NEWS_MAP={"Web Analytics":"Web Analytics","UX/UI":"UX / UI"}

def overview_scope(news,jobs,history,scope,related=True):
    if scope not in SCOPES:
        raise ValueError("Périmètre inconnu")
    if scope=="Tous les métiers":
        return news,{**jobs,"jobs":unique_offers(jobs.get("jobs",[]))},[
            {"Date":r["date"],"Publications":r.get("count")} for r in history if r.get("date") and isinstance(r.get("count"),int)]
    lane=NEWS_MAP[scope]
    filtered_news={**news,"items":[j for j in news.get("items",[]) if j.get("lane")==lane]}
    filtered_jobs={**jobs,"jobs":[j for j in unique_offers(jobs.get("jobs",[])) if role_match(j,ROLE_MAP[scope],related)]}
    rows=[]
    for r in history:
        count=(r.get("lanes") or {}).get(lane,{}).get("count")
        if r.get("date") and isinstance(count,int):
            rows.append({"Date":r["date"],"Publications":count})
    return filtered_news,filtered_jobs,rows
