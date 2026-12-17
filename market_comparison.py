"""Descriptive comparisons. Publication dates never replace first observations."""
from collections import Counter
from datetime import timedelta

from benchmark_metrics import unique_offers
from radar_core import parse_stamp
from skill_demand import (SKILL_SCHEMA, eligible, normalize_skills, role_match, ranking)


def compare_samples(left, right):
    """Two distinct denominators. A missing sample cannot produce a delta."""
    a, b = unique_offers(left), unique_offers(right)
    first, second = [Counter(s for j in group for s in normalize_skills(j.get("skills")))
                     for group in (a, b)]
    result = []
    if a and b:
        for skill in first.keys() | second.keys():
            x, y = 100 * first[skill] / len(a), 100 * second[skill] / len(b)
            result.append({"skill": skill, "left": first[skill], "right": second[skill],
                           "left_pct": round(x, 1), "right_pct": round(y, 1), "delta": round(y-x, 1)})
    result.sort(key=lambda r: (-max(r["left_pct"], r["right_pct"]), -abs(r["delta"]), r["skill"]))
    return {"a": a, "b": b, "rows": result,
            "employers": [len({j["company"] for j in s}) for s in (a, b)],
            "leaders": [ranking(group)[:2] for group in (a, b)]}


def publication_comparison(payload, days, role=None, related=True, companies=None, common=True):
    """Dated, retained descriptions only, interpreted with one dictionary.

    Anchor on the collection date, so reopening an older archive cannot turn
    the days since the last successful collection into a drop in vacancies.
    """
    if days <= 0:
        raise ValueError("Durée positive requise")
    stamp = parse_stamp(payload.get("generated_at"))
    end = stamp.date() if stamp else None
    periods = [[], []]
    undated = obsolete = 0
    for job in unique_offers(payload.get("jobs", [])):
        if not eligible(job) or (companies and job["company"] not in companies):
            continue
        if role and not role_match(job, role, related):
            continue
        published = parse_stamp(job.get("published_at"))
        if not published:
            undated += 1
            continue
        if not end:
            continue
        age = (end - published.date()).days
        if not 0 <= age < 2 * days:
            continue
        if (job.get("analysis") or {}).get("version") != SKILL_SCHEMA:
            obsolete += 1
            continue
        periods[int(age < days)].append(job)
    same = {r["company"] for r in periods[0]} & {r["company"] for r in periods[1]}
    groups = [[j for j in group if not common or j["company"] in same] for group in periods]
    return {**compare_samples(*groups), "common": sorted(same),
            "available": [len(group) for group in periods], "undated": undated, "obsolete": obsolete,
            "start": end - timedelta(days=2*days-1) if end else None,
            "middle": end - timedelta(days=days-1) if end else None, "end": end}
