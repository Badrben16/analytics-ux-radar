"""Build a traceable briefing from the latest radar snapshots."""
from radar_core import decision_metrics


def make_digest(news, jobs):
    m = decision_metrics(news, jobs)
    lines = [
        "# Radar 369 — Briefing métier", "",
        f"Veille : {news.get('generated_at') or 'non renseigné'}",
        f"Offres : {jobs.get('generated_at') or 'non renseigné'}", "",
        "## Chiffres clés",
        f"- {m['articles']} publications dans le snapshot",
        f"- {m['verified_jobs']} offres actives vérifiées selon les critères du radar",
        f"- {m['unverified_jobs']} offres précédemment actives non vérifiées",
        f"- {m['ats_ok']}/{m['ats_total']} entreprises collectées avec succès",
        f"- Veille : {m['news_ok']} flux OK, {m['news_errors']} erreurs", "",
        "## Compétences demandées (offres vérifiées)",
    ]
    if m["skills"]:
        for skill, count in m["skills"].most_common(8):
            lines.append(f"- {skill} : {count} offre(s) / {m['verified_jobs']}")
    else:
        lines.append("- Données vérifiées insuffisantes.")
    lines.extend(["", "## Benchmark — offres vérifiées par entreprise"])
    lines.extend(f"- {company} : {count}" for company, count in m["companies"].most_common())
    if not m["companies"]:
        lines.append("- Non disponible.")
    lines.extend(["", "## Signaux de veille à lire"])
    relevant = sorted(news.get("items", []), key=lambda x: (x.get("published_at") or "", x.get("score") or 0), reverse=True)
    seen = set()
    for item in relevant:
        url = item.get("url") or ""
        if url in seen or not url.startswith(("https://", "http://")):
            continue
        seen.add(url)
        title = " ".join(str(item.get("title") or "Article").split())
        lines += [f"- {title} ({item.get('lane') or 'Autre'})", f"  {url}"]
        if len(seen) == 5:
            break
    if not seen:
        lines.append("- Aucun lien disponible.")
    lines.extend(["", "## Limites", "Les chiffres portent sur les sources surveillées, pas sur tout le marché. "
                  "Les compétences sont détectées par mots-clés. Une offre est vérifiée ici si sa source a réussi "
                  "la dernière collecte et si le snapshot a moins de 48 heures. "
                  "Une source en erreur ne signifie pas une absence de recrutement. Aucun chiffre n’est extrapolé."])
    return "\n".join(lines) + "\n"
