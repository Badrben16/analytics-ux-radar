"""Small, dependency-free data contracts and decision metrics for RadarV369."""
from __future__ import annotations

import json
import os
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


def parse_stamp(value):
    if not isinstance(value, str) or not value:
        return None
    try:
        dt = datetime.fromisoformat(value.removesuffix(" UTC").replace("Z", "+00:00"))
        return dt.astimezone(timezone.utc) if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def valid_snapshot(name, value):
    if name == "market_history.json":
        from market_history import valid_ledger
        return valid_ledger(value)
    if name == "history.json":
        return isinstance(value, list) and all(isinstance(row, dict) and parse_stamp(row.get("date")) for row in value)
    field = {"news.json": "items", "jobs.json": "jobs"}.get(name)
    return bool(field and isinstance(value, dict) and isinstance(value.get(field), list)
                and all(isinstance(row, dict) for row in value[field]))


def snapshot_stamp(name, value):
    epoch = datetime(1970, 1, 1, tzinfo=timezone.utc)
    if name == "history.json":
        return max((parse_stamp(row.get("generated_at") or row.get("date")) or epoch
                    for row in value), default=epoch)
    return parse_stamp(value.get("generated_at")) or epoch


def atomic_json(path, payload):
    """Replace only after serialization and flush; never truncate a good snapshot."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(payload, stream, ensure_ascii=False, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def age_hours(value, now=None):
    dt = parse_stamp(value)
    if dt is None:
        return None
    return max(0, ((now or datetime.now(timezone.utc)) - dt).total_seconds() / 3600)


def decision_metrics(news, jobs, now=None, freshness_hours=48):
    """Counts refer only to monitored snapshots, never to the full job market."""
    now = now or datetime.now(timezone.utc)
    articles = news.get("items", [])
    active = [job for job in jobs.get("jobs", []) if job.get("active")]
    sources = jobs.get("sources", [])
    verified_companies = {row.get("company") for row in sources if row.get("status") == "OK"}
    jobs_age = age_hours(jobs.get("generated_at"), now)
    news_age = age_hours(news.get("generated_at"), now)
    fresh_jobs = jobs_age is not None and jobs_age <= freshness_hours
    verified = [job for job in active if fresh_jobs and job.get("company") in verified_companies and job.get("verification")!="listed_unconfirmed"]
    skills = Counter(skill for job in verified for skill in set(job.get("skills") or []))
    companies = Counter(job.get("company") or "Non renseignée" for job in verified)
    lanes = Counter(article.get("lane") or "Autre" for article in articles)
    news_status = news.get("source_status") or {}
    news_ok = sum(int(row.get("ok") or 0) for row in news_status.values())
    news_errors = sum(int(row.get("errors") or 0) for row in news_status.values())
    return {
        "articles": len(articles), "news_age": news_age, "jobs_age": jobs_age,
        "active_last_seen": len(active), "verified_jobs": len(verified),
        "unverified_jobs": len(active) - len(verified),
        "companies": companies, "skills": skills, "lanes": lanes,
        "news_ok": news_ok, "news_errors": news_errors,
        "ats_ok": len(verified_companies), "ats_total": len(sources),
        "evidence_jobs": verified,
    }
