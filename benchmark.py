"""Transparent competitive benchmark; missing/failed sources remain unknown."""
from collections import Counter
import pandas as pd
import streamlit as st
from radar_core import decision_metrics
from jobs_radar import SOURCES, WATCH
from sources_v9 import LISTED_STATUS, SOURCE_URLS


def benchmark_rows(jobs, now=None):
    m = decision_metrics({}, jobs, now=now)
    evidence = m["evidence_jobs"]
    status = {row.get("company"): row for row in jobs.get("sources", [])}
    names = sorted({s[0] for s in SOURCES} | set(status) | set(WATCH))
    rows = []
    for name in names:
        source = status.get(name, {})
        confirmed = (source.get("status") == "OK" and m["jobs_age"] is not None and m["jobs_age"] <= 48)
        subset = [j for j in evidence if j.get("company") == name]
        skills = Counter(s for j in subset for s in set(j.get("skills") or []))
        rows.append({
            "Entreprise": name,
            "Couverture": ("Vérifiée" if confirmed else
                          "Collecte ancienne" if source.get("status") == "OK" else
                          "Annonce référencée · non confirmée" if source.get("status")==LISTED_STATUS else
                          "Erreur" if source else "À surveiller / non collectée"),
            "Offres": len(subset) if confirmed else None,
            "Source": source.get("url") or SOURCE_URLS.get(name,""),
            "Compétences dominantes": ", ".join(f"{s} ({n})" for s, n in skills.most_common(5)),
        })
    return rows, evidence


def render_benchmark(jobs):
    st.title("Benchmark concurrence")
    st.caption("Comparer les signaux publics de recrutement dans un périmètre commun. Aucun classement ne prétend mesurer la taille ou le chiffre d’affaires des entreprises.")
    rows, evidence = benchmark_rows(jobs)
    frame = pd.DataFrame(rows)
    selected = st.multiselect("Entreprises", list(frame["Entreprise"]), default=[])
    if selected:
        frame = frame[frame["Entreprise"].isin(selected)]
        evidence = [j for j in evidence if j.get("company") in selected]
    verified = frame[frame["Couverture"] == "Vérifiée"].sort_values("Offres", ascending=False)
    if not verified.empty:
        st.subheader("Offres actives observées")
        st.bar_chart(verified.set_index("Entreprise")["Offres"], horizontal=True, color="#ff7900")
    else:
        st.info("Aucune entreprise avec collecte récente et réussie dans ce filtre.")
    st.dataframe(frame, hide_index=True, use_container_width=True)
    st.caption("Une cellule vide signifie donnée inconnue, pas zéro offre.")
    st.subheader("Matrice entreprise × compétence")
    if evidence:
        total = Counter(j.get("company") for j in evidence)
        skills = Counter(s for j in evidence for s in set(j.get("skills") or []))
        chosen = st.multiselect("Compétences", [s for s, _ in skills.most_common()], default=[s for s, _ in skills.most_common(8)])
        if chosen:
            counts = {name: Counter(s for j in evidence if j.get("company") == name for s in set(j.get("skills") or [])) for name in total}
            matrix = pd.DataFrame([{"Entreprise": name, "Base (offres)": n, **{s: round(100 * counts[name][s] / n, 1) for s in chosen}} for name, n in total.items()]).set_index("Entreprise")
            st.dataframe(matrix, column_config={s: st.column_config.ProgressColumn(s, min_value=0, max_value=100, format="%.1f %%") for s in chosen}, use_container_width=True)
            st.caption("Pourcentage des offres vérifiées de chaque entreprise mentionnant la compétence. Les bases faibles sont visibles.")
    else:
        st.info("La matrice nécessite au moins une offre vérifiée.")
    st.download_button("Exporter le benchmark CSV", frame.to_csv(index=False).encode("utf-8-sig"), file_name="radar369-benchmark.csv", mime="text/csv")
