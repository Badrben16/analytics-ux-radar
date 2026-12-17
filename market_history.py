"""Versioned daily observations + reproducible normalized SQLite export."""
from __future__ import annotations
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
import json
import sqlite3

from radar_core import atomic_json, parse_stamp
from semantic import VERSION as SKILL_SCHEMA

VERSION=1
EMPTY={"schema_version":VERSION,"generated_at":None,"days":[]}
MIN_DAYS=3
MIN_NEW_JOBS=10

def read_ledger(path):
    if not Path(path).exists(): return {"schema_version":VERSION,"generated_at":None,"days":[]}
    v=json.loads(Path(path).read_text(encoding="utf-8"))
    if not valid_ledger(v): raise ValueError("Invalid market_history.json; preserve and inspect")
    return v

def valid_ledger(v):
    return isinstance(v,dict) and v.get("schema_version")==VERSION and isinstance(v.get("days"),list) and all(isinstance(d,dict) and parse_stamp(d.get("date")) and isinstance(d.get("sources"),list) for d in v["days"])

def update_ledger(path, payload):
    """One day per UTC date. Preserve prior same-day discoveries and failed-source state."""
    # Local import keeps the reader and the skill classifier independent at import time.
    from career_profiles import coverage_counts
    ledger=read_ledger(path)
    stamp=parse_stamp(payload.get("generated_at"))
    if stamp is None: raise ValueError("Missing real collection date")
    day=stamp.date().isoformat()
    days=ledger["days"]
    same=next((x for x in days if x["date"]==day),None)
    prior_success={x["company"] for d in days if d["date"]<day for x in d["sources"] if x.get("status")=="OK"}
    old_by_company={s["company"]:s for s in (same or {}).get("sources",[])}
    observed={}
    for source in payload.get("sources",[]):
        company=source["company"]; status=source.get("status")
        baseline=company not in prior_success
        # A same-day successful snapshot followed by a failed request is still
        # an observed successful day; retain it and flag its latest attempt.
        previous=old_by_company.get(company)
        if status!="OK" and previous and previous.get("status")=="OK":
            observed[company]={**previous,"latest_attempt":status}
            continue
        row={"company":company,"status":status,"latest_attempt":status,"baseline":baseline,"skill_schema":SKILL_SCHEMA}
        if status=="OK":
            jobs=[j for j in payload.get("jobs",[]) if j.get("company")==company and j.get("active") and j.get("verification")!="listed_unconfirmed"]
            described=[j for j in jobs if j.get("description_available")]
            counts=Counter(skill for j in described for skill in set(j.get("skills") or []))
            new={j["id"]:j for j in (previous or {}).get("new_jobs",[]) if (previous or {}).get("skill_schema")==SKILL_SCHEMA}
            if not baseline:
                for j in described:
                    if str(j.get("first_seen") or "")[:10]==day:
                        new[j["id"]]={"id":j["id"],"skills":sorted(set(j.get("skills") or []))}
            row.update(verified=len(jobs),described=len(described),profiles=coverage_counts(described),skills=dict(sorted(counts.items())),new_jobs=list(new.values()) if not baseline else [])
        observed[company]=row
    # Retain companies from a prior same-day run absent in current config.
    for company,row in old_by_company.items(): observed.setdefault(company,row)
    days=[d for d in days if d["date"]!=day]
    days.append({"date":day,"collected_at":stamp.isoformat(),"sources":list(observed.values())})
    result={"schema_version":VERSION,"generated_at":max(stamp,parse_stamp(ledger.get("generated_at")) or stamp).isoformat(),
            "days":sorted(days,key=lambda d:d["date"])}
    atomic_json(path,result)
    return result

def emerging(ledger, days=30, today=None, min_days=MIN_DAYS, min_jobs=MIN_NEW_JOBS):
    """Compare equal periods, same continuously observed companies, unique new jobs."""
    today=today or datetime.now(timezone.utc).date()
    recent_start=today-timedelta(days=days-1)
    previous_start=recent_start-timedelta(days=days)
    coverage=[defaultdict(set),defaultdict(set)]
    groups=[defaultdict(dict),defaultdict(dict)]
    for day in ledger.get("days",[]):
        date=parse_stamp(day.get("date"))
        if date is None or not previous_start<=date.date()<=today: continue
        period=1 if date.date()>=recent_start else 0
        for row in day.get("sources",[]):
            if row.get("status")!="OK" or row.get("baseline"): continue
            company=row["company"]
            coverage[period][company].add(date.date())
            for j in row.get("new_jobs",[]):
                groups[period][company][j["id"]]=set(j.get("skills",[]))
    common=sorted(c for c,n in coverage[0].items() if len(n)>=min_days and len(coverage[1][c])>=min_days)
    jobs=[{(c,key):skills for c in common for key,skills in period[c].items()} for period in groups]
    # Source ID is unique; remove repeat/reappearance from recent group.
    jobs[1]={key:skills for key,skills in jobs[1].items() if key not in jobs[0]}
    n0,n1=map(len,jobs)
    result={"companies":common,"previous_n":n0,"recent_n":n1,"ready":bool(common and n0>=min_jobs and n1>=min_jobs),
            "previous_start":str(previous_start),"recent_start":str(recent_start),"end":str(today),"signals":[],"movements":[],
            "observed_days":[len({day for dates in group.values() for day in dates}) for group in coverage],
            "covered_companies":[sum(len(dates)>=min_days for dates in group.values()) for group in coverage],
            "min_days":min_days,"min_jobs":min_jobs}
    if not result["ready"]: return result
    counts=[Counter(s for skillset in period.values() for s in skillset) for period in jobs]
    for skill in sorted(counts[0].keys() | counts[1].keys()):
        n=counts[1][skill]
        old=counts[0][skill]
        delta=100*(n/n1-old/n0)
        row={"skill":skill,"previous_count":old,"recent_count":n,"previous_share":round(100*old/n0,1),
             "recent_share":round(100*n/n1,1),"delta_pp":round(delta,1)}
        result["movements"].append(row)
        if n>=3 and delta>=5-1e-10:
            result["signals"].append({**row,"label":"Nouvellement observée" if old==0 else "En progression",
                "evidence_ids":[key[1] for key,ss in jobs[1].items() if skill in ss][:5]})
    result["movements"].sort(key=lambda s:-abs(s["delta_pp"]))
    result["signals"].sort(key=lambda s:(s["delta_pp"],s["recent_count"]),reverse=True)
    return result

def build_db(path,ledger,jobs,news_history):
    """Build portable SQLite v1 with real observations, no synthetic backfill."""
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists(): raise FileExistsError("Choose a new SQLite export path")
    db=sqlite3.connect(path)
    try:
        db.executescript("""
        PRAGMA foreign_keys=ON;
        PRAGMA user_version=1;
        CREATE TABLE collection_day(date TEXT PRIMARY KEY, collected_at TEXT);
        CREATE TABLE source_daily(date TEXT NOT NULL, company TEXT NOT NULL, status TEXT, latest_attempt TEXT, baseline INTEGER, verified INTEGER, described INTEGER, PRIMARY KEY(date,company), FOREIGN KEY(date) REFERENCES collection_day(date));
        CREATE TABLE skill_daily(date TEXT NOT NULL, company TEXT NOT NULL, skill TEXT NOT NULL, count INTEGER NOT NULL, PRIMARY KEY(date,company,skill), FOREIGN KEY(date,company) REFERENCES source_daily(date,company));
        CREATE TABLE new_job(date TEXT NOT NULL, company TEXT NOT NULL, job_id TEXT NOT NULL, PRIMARY KEY(date,company,job_id), FOREIGN KEY(date,company) REFERENCES source_daily(date,company));
        CREATE TABLE new_job_skill(date TEXT NOT NULL, company TEXT NOT NULL, job_id TEXT NOT NULL, skill TEXT NOT NULL, PRIMARY KEY(date,company,job_id,skill), FOREIGN KEY(date,company,job_id) REFERENCES new_job(date,company,job_id));
        CREATE TABLE job(id TEXT PRIMARY KEY, company TEXT, title TEXT, url TEXT, location TEXT, published_at TEXT, first_seen TEXT, last_seen TEXT, active INTEGER, verification TEXT);
        CREATE TABLE job_skill(job_id TEXT NOT NULL, skill TEXT NOT NULL, excerpt TEXT, PRIMARY KEY(job_id,skill), FOREIGN KEY(job_id) REFERENCES job(id));
        CREATE TABLE news_daily(date TEXT PRIMARY KEY, publication_count INTEGER);
        CREATE INDEX ix_skill_daily_skill ON skill_daily(skill,date);
        CREATE INDEX ix_job_company ON job(company,active);
        """)
        with db:
            for day in ledger.get("days",[]):
                d=day["date"]
                db.execute("INSERT INTO collection_day VALUES (?,?)",(d,day.get("collected_at")))
                for row in day["sources"]:
                    c=row["company"]
                    db.execute("INSERT INTO source_daily VALUES (?,?,?,?,?,?,?)",(d,c,row.get("status"),row.get("latest_attempt"),int(bool(row.get("baseline"))),row.get("verified"),row.get("described")))
                    db.executemany("INSERT INTO skill_daily VALUES (?,?,?,?)",[(d,c,s,n) for s,n in row.get("skills",{}).items()])
                    for j in row.get("new_jobs",[]):
                        db.execute("INSERT INTO new_job VALUES (?,?,?)",(d,c,j["id"]))
                        db.executemany("INSERT INTO new_job_skill VALUES (?,?,?,?)",[(d,c,j["id"],s) for s in set(j.get("skills") or [])])
            for job in jobs.get("jobs",[]):
                if not job.get("id"): continue
                evidence={r["skill"]:r.get("excerpt") for r in (job.get("analysis") or {}).get("skill_evidence",[])}
                db.execute("INSERT OR REPLACE INTO job VALUES (?,?,?,?,?,?,?,?,?,?)",(job["id"],job.get("company"),job.get("title"),job.get("url"),job.get("location"),job.get("published_at"),job.get("first_seen"),job.get("last_seen"),int(bool(job.get("active"))),job.get("verification") or "historique_v8"))
                db.execute("DELETE FROM job_skill WHERE job_id=?",(job["id"],))
                db.executemany("INSERT INTO job_skill VALUES (?,?,?)",[(job["id"],s,evidence.get(s)) for s in set(job.get("skills") or [])])
            for row in news_history:
                if row.get("date"): db.execute("INSERT OR REPLACE INTO news_daily VALUES (?,?)",(row["date"],row.get("count")))
        return db.execute("PRAGMA integrity_check").fetchone()[0]
    finally: db.close()
