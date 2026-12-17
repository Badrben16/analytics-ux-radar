"""Transparent competitive benchmark; missing/failed sources remain unknown."""
from collections import Counter
import altair as alt
import pandas as pd
import streamlit as st
from radar_core import decision_metrics
from jobs_radar import SOURCES, WATCH
from sources_v9 import LISTED_STATUS, SOURCE_URLS
from benchmark_metrics import SCOPES, unique_offers, filter_offers, skill_stats, matrix_stats


def benchmark_rows(jobs, now=None, scope="Tous les métiers du radar"):
    m = decision_metrics({}, jobs, now=now)
    evidence = filter_offers(m["evidence_jobs"],scope)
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
            "Offres distinctes": len(subset) if confirmed else None,
            "Source": source.get("url") or SOURCE_URLS.get(name,""),
            "Compétences dominantes": ", ".join(f"{s} ({n} offres)" for s, n in skills.most_common(5)),
        })
    return rows, evidence


def render_benchmark(jobs):
    st.title("Benchmark concurrence")
    st.caption("Offres publiques vérifiées dans un périmètre commun ; pas de classement par taille d'entreprise ni chiffre d’affaires.")
    scope=st.selectbox("Périmètre métier",list(SCOPES),index=0)
    rows, evidence = benchmark_rows(jobs,scope=scope)
    frame = pd.DataFrame(rows)
    selected = st.multiselect("Entreprises", list(frame["Entreprise"]), default=[])
    if selected:
        frame = frame[frame["Entreprise"].isin(selected)]
        evidence = [j for j in evidence if j.get("company") in selected]
    verified = frame[frame["Couverture"] == "Vérifiée"].sort_values("Offres distinctes", ascending=False)
    m1,m2,m3=st.columns(3)
    m1.metric("Base d'offres distinctes",len(evidence))
    m2.metric("Entreprises avec offres",len({j.get("company") for j in evidence}))
    m3.metric("Compétences mentionnées",len({s for j in evidence for s in set(j.get("skills") or [])}))
    if not verified.empty:
        st.subheader("Offres actives observées")
        st.bar_chart(verified.set_index("Entreprise")["Offres distinctes"], horizontal=True, color="#ff7900")
    else:
        st.info("Aucune entreprise avec collecte récente et réussie dans ce filtre.")
    st.dataframe(frame, hide_index=True, use_container_width=True)
    st.caption("Une cellule vide signifie donnée inconnue, pas zéro offre. Un zéro vérifié est limité au métier filtré.")

    st.subheader("Compétences demandées · toutes entreprises sélectionnées")
    stats=skill_stats(evidence)
    if not stats:
        st.info("Aucune compétence documentée dans les offres vérifiées de ce périmètre.")
    else:
        table=pd.DataFrame(stats)
        st.info("Un nombre d'offres peut dépasser 100. Une part ne dépasse jamais 100 %. Exemple : 120 offres sur une base de 250 = 48 %. Une même offre peut mentionner plusieurs compétences : les pourcentages ne s'additionnent pas.")
        mode=st.radio("Indicateur du graphique",["Part des offres (%)","Nombre d'offres distinctes"],horizontal=True)
        metric="Part (%)" if mode=="Part des offres (%)" else "Offres distinctes"
        scale=alt.Scale(domain=[0,100]) if metric=="Part (%)" else alt.Scale(zero=True)
        bars=alt.Chart(table.head(15)).mark_bar(color="#ff7900",cornerRadiusEnd=4).encode(
            y=alt.Y("Compétence:N",sort="-x",title=None),
            x=alt.X(metric+":Q",scale=scale,title=mode),
            tooltip=["Compétence","Offres distinctes","Base (offres)",alt.Tooltip("Part (%):Q",format=".1f")]
        ).properties(height=max(220,28*min(15,len(stats))))
        st.altair_chart(bars,use_container_width=True)
        # Numeric percentages already scaled by 100. Never apply percent
        # formatting which can rescale or render them ambiguously.
        st.dataframe(table,hide_index=True,use_container_width=True,column_config={"Part (%)":st.column_config.NumberColumn("Part des offres (%)",format="%.1f")})
        st.download_button("Exporter les compétences (nombre + part)",table.to_csv(index=False).encode("utf-8-sig"),"radar369-competences.csv","text/csv")

        st.subheader("Matrice entreprise × compétence")
        chosen=st.multiselect("Compétences à comparer",[row["Compétence"] for row in stats],default=[row["Compétence"] for row in stats[:6]])
        if chosen:
            long=pd.DataFrame(matrix_stats(evidence,chosen))
            heat=alt.Chart(long).mark_rect().encode(
                x=alt.X("Compétence:N",sort=chosen,axis=alt.Axis(labelAngle=-30,title=None)),
                y=alt.Y("Entreprise:N",title=None),
                color=alt.Color("Part (%):Q",scale=alt.Scale(domain=[0,100],scheme="oranges"),title="Part (%)"),
                tooltip=["Entreprise","Compétence","Offres distinctes","Base (offres)",alt.Tooltip("Part (%):Q",format=".1f")]
            ).properties(height=max(180,32*long["Entreprise"].nunique()))
            st.altair_chart(heat,use_container_width=True)
            matrix=long.pivot(index="Entreprise",columns="Compétence",values="Cellule").reindex(columns=chosen)
            st.dataframe(matrix,use_container_width=True)
            st.caption("Chaque case : offres mentionnant la compétence / base des offres de cette entreprise · part en %. Une offre est comptée une seule fois par compétence.")
    st.download_button("Exporter le benchmark entreprises CSV", frame.to_csv(index=False).encode("utf-8-sig"), file_name="radar369-benchmark.csv", mime="text/csv")
