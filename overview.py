"""Executive overview built on the same snapshots as the other radar pages."""
import pandas as pd
import streamlit as st

from radar_core import decision_metrics
from insights import skill_mentions


def _age(hours):
    return "non renseignée" if hours is None else f"{hours:.0f} h"


def render_overview(news, jobs, history, news_origin, jobs_origin, history_origin):
    metrics = decision_metrics(news, jobs)
    st.title("Radar 369 · Vue d’ensemble")
    st.caption("Intelligence métier • UX/UI, Web Analytics, CRO, IA et compétences")
    st.write("Identifier les signaux utiles, les vérifier à la source et décider des priorités de veille et d’upskilling.")

    a, b, c, d = st.columns(4)
    a.metric("Publications du snapshot", metrics["articles"])
    b.metric("Offres vérifiées*", metrics["verified_jobs"])
    c.metric("Entreprises avec offres vérifiées", len(metrics["companies"]))
    d.metric("Compétences dans ces offres", len(metrics["skills"]))
    st.caption("* Offres déclarées actives par une source ATS ayant réussi la dernière collecte, snapshot âgé de 48 h maximum. Aucun contrôle individuel en temps réel.")

    if metrics["jobs_age"] is None or metrics["jobs_age"] > 48:
        st.warning("Collecte des offres absente ou ancienne. Les dernières offres vues ne sont pas assimilées à des offres vérifiées.")
    if metrics["news_age"] is None or metrics["news_age"] > 48:
        st.warning("Veille absente ou ancienne. Les tendances doivent être interprétées avec prudence.")
    if metrics["news_errors"] or metrics["ats_ok"] < metrics["ats_total"]:
        st.warning("Couverture partielle des sources : les volumes peuvent sous-estimer les signaux.")
    if metrics["unverified_jobs"]:
        st.caption(f"{metrics['unverified_jobs']} offre(s) précédemment active(s), non vérifiée(s) dans les conditions ci-dessus.")

    left, right = st.columns(2)
    with left:
        st.subheader("Compétences demandées")
        if metrics["skills"]:
            top = pd.DataFrame(metrics["skills"].most_common(10), columns=["Compétence", "Offres"]).set_index("Compétence")
            st.bar_chart(top, horizontal=True, color="#ff7900")
        else:
            st.info("Aucune offre vérifiée exploitable dans ce snapshot.")
        st.caption("Une compétence est comptée une fois par offre vérifiée.")
    with right:
        st.subheader("Compétences dans la veille")
        observed = skill_mentions(news.get("items", []), top_n=10)
        if observed:
            frame = pd.DataFrame(observed).rename(columns={"skill": "Compétence", "mentions": "Publications"})
            st.bar_chart(frame.set_index("Compétence")["Publications"], horizontal=True, color="#475569")
        else:
            st.info("Aucune compétence détectée.")
        st.caption("Mentions dans les publications surveillées, et non estimation de la demande du marché.")

    st.subheader("Évolution de la couverture")
    rows = [{"Date": row.get("date"), "Publications": row.get("count", 0)}
            for row in history if row.get("date")]
    if len(rows) >= 2:
        frame = pd.DataFrame(rows).drop_duplicates("Date", keep="last")
        frame["Date"] = pd.to_datetime(frame["Date"], errors="coerce")
        frame = frame.dropna(subset=["Date"]).sort_values("Date")
        if len(frame) >= 2:
            st.line_chart(frame.set_index("Date")["Publications"], color="#ff7900")
        else:
            st.info("Historique insuffisant.")
    else:
        st.info("Deux journées de collecte minimum sont nécessaires pour une courbe.")
    st.caption("Volume enregistré par snapshot, non nombre total d’articles publiés chaque jour. Les variations peuvent refléter une couverture différente.")

    st.subheader("Priorités à examiner")
    if metrics["skills"]:
        for skill, count in metrics["skills"].most_common(3):
            with st.container(border=True):
                st.markdown(f"**{skill}** — {count} offre(s) vérifiée(s)")
                evidence = [j for j in metrics["evidence_jobs"] if skill in (j.get("skills") or [])]
                for job in evidence[:2]:
                    st.write(f"{job.get('company', '')} · {job.get('title', '')}")
                    url = job.get("url") or ""
                    if url.startswith(("https://", "http://")):
                        st.link_button(f"Consulter l’offre · {skill} · {job.get('company', '')}", url)
    else:
        st.info("Les priorités d’upskilling fondées sur les offres seront calculées après une collecte vérifiée.")
    st.caption("Priorités indicatives à partir des offres observées : une mention n’est pas une preuve de niveau attendu.")

    with st.expander("Qualité et fraîcheur des données", expanded=True):
        st.write(f"Veille : {metrics['news_ok']} réponses réussies, {metrics['news_errors']} erreurs · âge : {_age(metrics['news_age'])}")
        st.caption(news_origin)
        st.write(f"Offres : {metrics['ats_ok']}/{metrics['ats_total']} entreprises collectées avec succès · âge : {_age(metrics['jobs_age'])}")
        st.caption(jobs_origin)
        st.caption("Historique : " + history_origin)
        if jobs.get("sources"):
            st.dataframe(pd.DataFrame(jobs["sources"]), hide_index=True, use_container_width=True)

    digest = ["# Radar 369 — Synthèse", f"Snapshot veille : {news.get('generated_at') or 'non renseigné'}",
              f"Snapshot offres : {jobs.get('generated_at') or 'non renseigné'}",
              f"Publications : {metrics['articles']}", f"Offres vérifiées selon les critères du radar : {metrics['verified_jobs']}",
              f"Offres non vérifiées : {metrics['unverified_jobs']}",
              f"Couverture ATS : {metrics['ats_ok']}/{metrics['ats_total']}", "", "## Compétences dans les offres"]
    digest.extend(f"- {skill} : {count} offre(s)" for skill, count in metrics["skills"].most_common(10))
    digest += ["", "Périmètre : sources surveillées ; résultats non représentatifs de tout le marché."]
    st.download_button("Exporter la synthèse (Markdown)", "\n".join(digest), file_name="radar369-synthese.md", mime="text/markdown")
