"""Small, auditable French summaries computed only from the displayed samples."""
from collections import Counter

from skill_demand import normalize_skills, ranking, role_match

# Editorial use cases. Keep separate from quotations and from measured counts.
USES = {
    "Reporting / dashboards": "Repérer où un parcours perd des clients et choisir l’étape à améliorer en premier.",
    "Tracking": "Définir les événements à collecter et vérifier qu’un clic ou une commande remonte une seule fois.",
    "Plan de marquage": "Traduire chaque question métier en événements, propriétés et critères de recette.",
    "GTM": "Déployer les balises et tester leurs conditions de déclenchement avant la mise en ligne.",
    "Tealium": "Distribuer les événements du site aux outils autorisés et contrôler les doublons.",
    "Google Analytics (dont GA4)": "Relier acquisition et conversions pour identifier les canaux qui apportent des clients.",
    "SQL": "Croiser les événements et les commandes pour expliquer un écart de conversion.",
    "BigQuery": "Reconstituer les parcours à partir des événements bruts et vérifier les indicateurs du tableau de bord.",
    "Python": "Automatiser les contrôles de qualité et détecter les ruptures dans la collecte.",
    "Data Quality": "Détecter les événements manquants ou incohérents avant de publier des indicateurs.",
    "Privacy": "Contrôler les données envoyées selon les choix de consentement de la personne.",
    "Power BI": "Permettre aux équipes de suivre un indicateur et d’en explorer les écarts par segment.",
    "IA générative": "Préparer une première synthèse et confronter chaque conclusion aux données sources.",
    "JavaScript": "Vérifier les interactions sur une page dynamique et corriger les événements dupliqués.",
    "Server-side": "Garder la maîtrise des données transmises aux partenaires depuis le serveur.",
    "A/B Testing": "Comparer deux variantes sur un objectif mesurable avant de généraliser une modification.",
    "CRO": "Identifier un frein à la conversion et mesurer l’effet d’une amélioration ciblée.",
    "Prototypage": "Tester le parcours avec des utilisateurs avant d’engager le développement.",
    "Figma": "Concevoir les écrans à plusieurs et partager avec les développeurs les états et les composants attendus.",
    "Design System": "Réutiliser les composants pour garder des interfaces cohérentes d’un produit à l’autre.",
    "UX Research": "Observer les usages et comprendre ce qui bloque les utilisateurs avant de choisir une solution.",
    "Wireframing": "Valider l’ordre des informations et les étapes du parcours avant de travailler le visuel.",
    "Accessibilité": "Vérifier qu’un parcours reste utilisable au clavier et avec un lecteur d’écran.",
    "Tests utilisateurs": "Repérer les hésitations sur une tâche réelle et vérifier que la correction les réduit.",
    "Product Discovery": "Confronter les hypothèses produit aux besoins observés avant de prioriser les fonctionnalités.",
    "UI / interaction design": "Définir les états de chargement, d’erreur et de confirmation pour guider les utilisateurs.",
}


def skill_context(rows, skill):
    """What is observed together, without assuming the employer's intentions."""
    matches = [r for r in rows if skill in normalize_skills(r.get("skills"))]
    others = Counter(s for r in matches for s in normalize_skills(r.get("skills")) if s != skill)
    partner = min(others, key=lambda s: (-others[s], s)) if others else None
    return {"use": USES.get(skill), "partner": partner, "also": others[partner] if partner else 0,
            "count": len(matches), "companies": len({r["company"] for r in matches})}


def demand_brief(rows, role):
    ranked = ranking(rows)
    if not ranked:
        return "Aucune compétence détectée" if rows else "Aucune fiche exploitable", []
    top = ranked[0]
    name = top["Compétence"]
    n = top["Base"]
    lines = [f"{top['Offres']} fiches sur {n} mentionnent {name}, chez {top['Entreprises']} "
             + ("recruteurs." if top["Entreprises"] > 1 else "recruteur.")]
    if len(ranked) > 1:
        lines.append("Autres mentions fréquentes · " + " et ".join(
            f"{r['Compétence']} ({r['Offres']}/{n})" for r in ranked[1:3]) + ".")
    core = [r for r in rows if role_match(r, role, False)]
    if 0 < len(core) < n:
        leaders = ranking(core)
        if leaders:
            first = leaders[0]
            lines.append(f"Sur les seuls postes ciblés, {first['Compétence']} arrive en tête "
                         f"({first['Offres']}/{len(core)}).")
    elif not core:
        lines.append("Toutes les fiches de cette sélection concernent des métiers proches.")
    return name, lines


def comparison_brief(result, left, right):
    """Describe the biggest observed difference with both bases and direction."""
    if not result["a"] or not result["b"]:
        return "Comparaison indisponible", ["Il manque des fiches dans au moins un groupe. Aucun écart calculé."]
    if not result["rows"]:
        return "Aucune compétence commune au dictionnaire", ["Les fiches disponibles ne contiennent aucun terme suivi."]
    row = max(result["rows"], key=lambda r: abs(r["delta"]))
    if not row["delta"]:
        return "Les parts sont identiques", ["Les compétences suivies ont la même fréquence dans les deux groupes, à l’arrondi près."]
    gap = f"{abs(row['delta']):.1f}".replace(".", ",")
    left_pct = f"{row['left_pct']:.1f}".replace(".", ",")
    right_pct = f"{row['right_pct']:.1f}".replace(".", ",")
    lines = [f"La mention « {row['skill']} » distingue le plus les deux groupes. "
             f"Elle apparaît dans {left_pct} % des annonces du premier groupe et {right_pct} % du second."]
    for name, group, leaders in zip((left, right), (result["a"], result["b"]), result["leaders"]):
        if leaders:
            lines.append(name + " · " + " et ".join(
                f"{r['Compétence']} ({r['Offres']}/{len(group)})" for r in leaders) + ".")
    return f"{row['skill']} · {gap} points d’écart", lines


def news_brief(window, include_change=False):
    """The leading current topic, plus the same topic's previous frequency."""
    n = window["recent"]
    topics = [r for r in window["rows"] if r["recent"]]
    if not n:
        return "Aucune publication récente", ["Aucune publication datée dans cette période."], []
    if not topics:
        return "Dernières publications", [f"Aucun thème suivi repéré dans les {n} publications."], window["latest"]
    top = topics[0]
    lines = [f"Le thème « {top['topic']} » apparaît dans {top['recent']} des {n} publications de la période."]
    if include_change:
        if top["delta_pp"] is None:
            lines.append("Aucune publication datée dans la période précédente. Écart indisponible.")
        else:
            delta = f"{top['delta_pp']:+.1f}".replace(".", ",")
            lines.append(f"Période précédente · {top['previous']} sur {window['before']}. Écart de {delta} points.")
    elif len(topics) > 1:
        lines.append(f"Autre sujet suivi · {topics[1]['topic']} ({topics[1]['recent']}/{n}).")
    return top["topic"], lines, top["examples"]
