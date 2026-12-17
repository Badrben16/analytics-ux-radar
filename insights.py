from __future__ import annotations

import json
import re
from radar_core import atomic_json, parse_stamp
from benchmark_metrics import canonical_url
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote_plus

from source_catalog import EVOLUTION_TOPICS, LANE_TERMS, SKILL_VOCAB

HISTORY_PATH = Path(__file__).resolve().parent / "data" / "history.json"

WORLD_TREND_BASKETS = {
    "Web Analytics": ["Web Analytics", "Product Analytics", "GA4", "AI Search", "Generative Engine Optimization"],
    "UX / UI": ["UX Research", "Figma", "AI UX", "Design Systems", "Accessibility"],
    "Convergence": ["CRO", "A/B Testing", "Experimentation", "Experience Analytics", "Personalization"],
}


def google_trends_explore_url(term: str) -> str:
    return f"https://trends.google.com/trends/explore?date=today%205-y&q={quote_plus(term)}"


def google_trends_compare_url(terms: list[str]) -> str:
    selected = [t for t in terms if t][:5]
    query = ",".join(quote_plus(t) for t in selected)
    return f"https://trends.google.com/trends/explore?date=today%205-y&q={query}"


def _contains(text: str, term: str) -> bool:
    term = term.lower().strip()
    if not term: return False
    if len(term) <= 4:
        return re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", text.lower()) is not None
    return term in text.lower()


def _published_age_days(item: dict) -> int:
    try:
        dt = datetime.fromisoformat((item.get("published_at") or "").replace("Z", "+00:00"))
        if not dt.tzinfo:
            dt = dt.replace(tzinfo=timezone.utc)
        return max(0, (datetime.now(timezone.utc) - dt.astimezone(timezone.utc)).days)
    except Exception:
        return 30


def skill_mentions(items: list[dict], top_n: int = 30, lane: str | None = None) -> list[dict]:
    counts: Counter[str] = Counter()
    families: dict[str, str] = {}
    for family, skills in SKILL_VOCAB.items():
        for skill in skills:
            families[skill.lower()] = family
    scoped = [item for item in items if not lane or item.get("lane") == lane]
    for item in scoped:
        text = f" {item.get('title','')} {item.get('summary','')} ".lower()
        for family, skills in SKILL_VOCAB.items():
            for skill in skills:
                if _contains(text, skill):
                    counts[skill] += 1
    return [{"skill": skill, "mentions": count, "family": families.get(skill.lower(), "Autre")} for skill, count in counts.most_common(top_n)]


def user_skill_gaps(items: list[dict], current_skills: list[str], top_n: int = 15, lane: str | None = None) -> list[dict]:
    current = {s.lower() for s in current_skills}
    market = skill_mentions(items, top_n=80, lane=lane)
    return [row for row in market if row["skill"].lower() not in current][:top_n]


def topic_momentum(items: list[dict], top_n: int = 20, lane: str | None = None) -> list[dict]:
    vocabulary = sorted({term for values in LANE_TERMS.values() for term in values}, key=len, reverse=True)
    scores: Counter[str] = Counter()
    raw: Counter[str] = Counter()
    scoped = [item for item in items if not lane or item.get("lane") == lane]
    for item in scoped:
        text = f" {item.get('title','')} {item.get('summary','')} ".lower()
        age_days = _published_age_days(item)
        weight = 5 if age_days <= 7 else 4 if age_days <= 30 else 2 if age_days <= 90 else 1
        for term in vocabulary:
            if _contains(text, term):
                scores[term] += weight
                raw[term] += 1
    if not scores:
        return []
    max_score = max(scores.values()) or 1
    return [{"term": term, "mentions": raw[term], "momentum": round(100 * score / max_score), "google_trends_url": google_trends_explore_url(term)} for term, score in scores.most_common(top_n)]


def news_window(items, lane, days=30, today=None):
    """Count distinct dated publications in adjacent equal UTC windows."""
    today = today or datetime.now(timezone.utc).date()
    if days <= 0:
        raise ValueError("Durée positive requise")
    windows = [[], []]
    seen_urls, seen_titles = set(), set()
    dated = [(parse_stamp(i.get("published_at")), i) for i in items if i.get("lane") == lane]
    for date, item in sorted(((dt, i) for dt, i in dated if dt), key=lambda x:x[0], reverse=True):
        age = (today-date.date()).days
        if not 0 <= age < 2*days:
            continue
        title = " ".join((item.get("title") or "").casefold().split())
        try:
            url = canonical_url(item.get("url"))
        except ValueError:
            url = None
        if not title or title in seen_titles or (url and url in seen_urls):
            continue
        seen_titles.add(title)
        if url:
            seen_urls.add(url)
        windows[int(age < days)].append(item)
    before, recent = map(len, windows)
    rows = []
    for cfg in EVOLUTION_TOPICS.get(lane, []):
        pattern = re.compile(r"(?<!\w)(?:" + "|".join(map(re.escape, cfg["terms"])) + r")(?!\w)", re.I)
        matches = [[item for item in group if pattern.search(
            f"{item.get('title','')} {item.get('summary','')}")] for group in windows]
        prev, count = map(len, matches)
        if not count and not prev:
            continue
        delta = round(100*(count/recent-prev/before),1) if before and recent else None
        rows.append({"topic": cfg["topic"], "recent": count, "previous": prev,
                     "recent_base": recent, "previous_base": before, "delta_pp": delta,
                     "why": cfg["why"], "examples": sorted(matches[1],key=lambda item:item.get("source_type")!="official-watch")[:3],
                     "google_trends_url": google_trends_explore_url(cfg["topic"])})
    rows.sort(key=lambda r: (-r["recent"], -r["previous"], r["topic"]))
    return {"rows": rows, "before": before, "recent": recent, "days": days, "end": today,
            "latest": windows[1][:1]}


def profession_evolution(items: list[dict], lane: str) -> list[dict]:
    # Preserve the snapshot format for other consumers without storing feed bodies.
    results = []
    for row in news_window(items, lane)["rows"]:
        diff = row["delta_pp"]
        status = "Base absente" if diff is None else "Plus cité" if diff > 0 else "Moins cité" if diff < 0 else "Part stable"
        results.append({**row, "examples": [i["title"] for i in row["examples"]],
                        "status": status, "previous_monthly": row["previous"],
                        "delta": row["recent"]-row["previous"] if diff is not None else None,
                        "score": round(100*row["recent"]/row["recent_base"]) if row["recent_base"] else None,
                        "horizon": "30 jours"})
    return results


def save_history_snapshot(items: list[dict], path: Path = HISTORY_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        history = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    except Exception:
        history = []
    today = datetime.now(timezone.utc).date().isoformat()
    lanes = ("Web Analytics", "UX / UI", "Convergence")
    snapshot = {
        "date": today,
        "count": len(items),
        "lanes": {lane: {"count": sum(1 for item in items if item.get("lane") == lane), "skills": skill_mentions(items, 25, lane=lane), "topics": topic_momentum(items, 25, lane=lane), "evolution": profession_evolution(items, lane)} for lane in lanes},
        "skills": skill_mentions(items, 35),
        "topics": topic_momentum(items, 35),
    }
    history = [h for h in history if h.get("date") != today]
    history.append(snapshot)
    history = history[-365:]
    atomic_json(path, history)


def load_history(path: Path = HISTORY_PATH) -> list[dict]:
    if not path.exists():
        return []
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return []


def history_skill_series(history: list[dict], skill: str) -> list[dict]:
    rows: list[dict] = []
    for snapshot in history:
        mentions = 0
        for row in snapshot.get("skills", []):
            if row.get("skill", "").lower() == skill.lower():
                mentions = row.get("mentions", 0)
                break
        rows.append({"date": snapshot.get("date"), "mentions": mentions})
    return rows
