"""Role summaries, current verified demand and evidence behind the overview."""
import pandas as pd
import streamlit as st
from radar_core import decision_metrics, parse_stamp
from insights import skill_mentions, news_window
from overview_metrics import overview_scope, SCOPES, NEWS_MAP
from skill_demand import eligible, ranking, normalize_skills
from radar_ui import stamp, news_card, rank_list


def _open_news(lane):
    st.session_state["navigation"] = "Actualités"
    st.session_state["news_section"] = lane


def render_overview(news, jobs, history, news_origin, jobs_origin, history_origin):
    st.title("Radar 369 · Vue d’ensemble")
    st.caption(f"Veille du {stamp(news.get('generated_at'))}   ·   Offres du {stamp(jobs.get('generated_at'))} (Paris)")
    scope=st.radio("Filtrer par métier", SCOPES, horizontal=True, key="overview_role", label_visibility="collapsed")
    related=st.checkbox("Inclure les profils proches du métier", value=True, key="overview_related") if scope!="Tous les métiers" else True
    news, jobs, rows = overview_scope(news, jobs, history, scope, related)
    metrics=decision_metrics(news,jobs)
    described=[j for j in metrics["evidence_jobs"] if eligible(j)]
    ranked=ranking(described)
    a,b,c,d=st.columns(4)
    a.metric("Publications", metrics["articles"])
    b.metric("Offres vérifiées", metrics["verified_jobs"])
    c.metric("Recruteurs actifs", len(metrics["companies"]))
    d.metric("Compétences citées", len(ranked))

    date = parse_stamp(news.get("generated_at"))
    end = date.date() if date else None
    scopes = [scope] if scope in NEWS_MAP else list(NEWS_MAP)
    digest = ["# Radar 369 — Synthèse", f"Périmètre métier · {scope}",
              f"Veille · {stamp(news.get('generated_at'))} (Paris)", f"Offres · {stamp(jobs.get('generated_at'))} (Paris)",
              f"{metrics['articles']} publications, {metrics['verified_jobs']} offres vérifiées dont {len(described)} avec description.",
              f"Profils proches inclus · {'oui' if related else 'non'}", "", "Actualités sur les 30 jours précédant la fin du relevé, jour de collecte compris.", ""]
    st.subheader("Les deux métiers en bref" if len(scopes)==2 else "L’essentiel du métier")
    for col, sub in zip(st.columns(len(scopes)),scopes):
        with col:
            lane = NEWS_MAP[sub]
            n, j, _ = overview_scope(news,jobs,[],sub,related)
            window = news_window(n["items"],lane,today=end)
            sample = [r for r in decision_metrics({},j)["evidence_jobs"] if eligible(r)]
            digest.extend(news_card("Résumé " + sub, window, ranking(sample)))
            st.button("Actualités " + lane + "  →", key="read_"+sub, on_click=_open_news, args=(lane,))
    st.caption("Veille sur 30 jours et offres vérifiées, profils proches inclus. Les totaux du Radar couvrent tous les métiers. "
               "Un profil peut relever des deux métiers." if len(scopes)>1 else
               "Résumé des 30 derniers jours de veille et des offres du dernier relevé vérifié.")
    if metrics["jobs_age"] is None or metrics["jobs_age"] > 48:
        st.warning("Collecte des offres absente ou ancienne. Les chiffres d’offres actives sont indisponibles.")
    if metrics["news_age"] is None or metrics["news_age"] > 48:
        st.warning("La dernière collecte d’actualités manque ou date de plus de 48 heures.")
    if metrics["news_errors"] or metrics["ats_ok"] < metrics["ats_total"]:
        st.caption(f"Couverture partielle · {metrics['ats_ok']} sources d’emploi sur {metrics['ats_total']} ont répondu. Détail en bas de page.")

    left, right=st.columns(2)
    with left:
        st.subheader("Compétences dans les offres")
        rank_list([(r["Compétence"],r["Offres"]) for r in ranked[:8]],len(described))
        st.caption(f"Base de {len(described)} fiches décrites sur {metrics['verified_jobs']} offres vérifiées.")
    with right:
        st.subheader("Compétences dans la veille")
        observed=skill_mentions(news.get("items",[]), top_n=8)
        rank_list([(r["skill"],r["mentions"]) for r in observed], metrics["articles"],"ux")
        st.caption("Mentions dans les publications du relevé complet, toutes dates confondues.")

    if ranked:
        with st.expander("Offres associées aux trois premières compétences"):
            for entry in ranked[:3]:
                skill=entry["Compétence"]
                st.markdown(f"**{skill}** · {entry['Offres']} offres")
                examples=[j for j in described if skill in normalize_skills(j.get("skills"))]
                for job in examples[:2]:
                    st.link_button(f"{job.get('company','')} · {job.get('title','')}",job["url"])
            st.caption("Une mention dans une annonce ne suffit pas à établir le niveau demandé.")

    with st.expander("Évolution de la couverture et qualité des données"):
        if len(rows)>=2:
            frame=pd.DataFrame(rows).drop_duplicates("Date", keep="last")
            frame["Date"]=pd.to_datetime(frame["Date"],errors="coerce")
            frame=frame.dropna(subset=["Date"]).sort_values("Date")
            if len(frame)>1:
                st.line_chart(frame.set_index("Date")["Publications"],color="#115f94")
            st.caption("Publications présentes à chaque collecte. La couverture des sources peut varier.")
        else:
            st.caption("La courbe nécessite deux dates de collecte.")
        st.write(f"Veille · {metrics['news_ok']} réponses réussies, {metrics['news_errors']} erreurs · {news_origin}")
        st.write(f"Offres · {metrics['ats_ok']}/{metrics['ats_total']} sources ont répondu · {jobs_origin}")
        st.caption(f"{metrics['unverified_jobs']} offres non vérifiées. Historique · {history_origin}")
        st.caption("Les offres vérifiées ont été signalées actives par une source disponible lors d’une collecte de moins de 48 h. Le Radar ne contrôle pas chaque annonce en direct.")
        if jobs.get("sources"):
            st.dataframe(pd.DataFrame(jobs["sources"]),hide_index=True,use_container_width=True)
    digest.extend(["## Compétences dans les offres", *[f"- {r['Compétence']} · {r['Offres']}/{len(described)}" for r in ranked[:10]],
                   f"Couverture · {metrics['ats_ok']}/{metrics['ats_total']} sources d’emploi. Les résultats décrivent les sources suivies."])
    st.download_button("Exporter la synthèse (Markdown)", "\n".join(digest), file_name="radar369-synthese.md", mime="text/markdown")
