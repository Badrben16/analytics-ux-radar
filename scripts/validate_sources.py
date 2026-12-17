"""Read-only live smoke test; transient source failures are distinct from zero."""
import json
from jobs_radar import collect, get, workable_description, workable_jobs
from sources_v9 import collect_hubsales, collect_department

def sia_probe():
    value=get("https://api.smartrecruiters.com/v1/companies/Sia/postings",limit=5,offset=0)
    if not isinstance(value.get("content"),list) or not isinstance(value.get("totalFound"),int):
        raise ValueError("Unexpected API schema")
    return value["content"]

def workable_probe():
    sample=[j for j in workable_jobs("fifty-five") if j.get("shortcode") and "analytics" in j.get("title","").lower()][:3]
    return [j for j in sample if workable_description("fifty-five",j["shortcode"]," ".join(str(j.get(key) or "") for key in ("description","requirements")).strip())]

def main():
    report=[]
    for label, fn in [
        ("Hub’Sales (références, non-confirmées)",lambda:list(collect_hubsales())),
        ("UX-Republic",lambda:list(collect_department())),
        ("Ekimetrics",lambda:list(collect("lever","ekimetrics"))),
        ("Sia (probe API, non exhaustif)",sia_probe),
        ("fifty-five (fiches avec description, max 3)",workable_probe),
    ]:
        try:
            rows=fn()
            report.append({"source":label,"status":"reachable","records":len(rows)})
        except Exception as e:
            report.append({"source":label,"status":"unavailable","error":type(e).__name__})
    print("SOURCE_SMOKE "+json.dumps(report,ensure_ascii=False))
if __name__=="__main__": main()
