"""Radar V9 market intelligence workspace."""
from collections import Counter
import tempfile
from pathlib import Path
import pandas as pd
import streamlit as st
from radar_core import decision_metrics
from market_history import build_db
from career_profiles import scoped
from profile_ui import profile_filter, observed_history
from comparison_ui import render_comparator
from radar_ui import stamp
from sources_v9 import SOURCE_URLS, LISTED_STATUS
from jobs_radar import SOURCES, WATCH

def show_sources(jobs,active,fresh):
    counts=Counter(r["company"] for r in active)
    status={r.get("company"):r for r in jobs.get("sources",[])}
    names=sorted({s[0] for s in SOURCES}|set(WATCH)|set(status))
    rows=[]
    for name in names:
        row=status.get(name,{})
        rows.append({"Entreprise":name,"Collecte":row.get("status","Non collectée / à surveiller"),"Offres du filtre":counts[name] if row.get("status")=="OK" and fresh else None,"Toutes offres au relevé":row.get("count"),"Dernier succès":row.get("last_success"),"Source":row.get("url") or SOURCE_URLS.get(name,""),"Méthode":row.get("method",""),"Diagnostic":row.get("detail","")})
    st.dataframe(pd.DataFrame(rows),hide_index=True,use_container_width=True,column_config={"Source":st.column_config.LinkColumn("Source officielle")})
    st.caption("Hub’Sales : référencement historique, activité non confirmée. Elevate et Equancy : liens officiels de veille, pas de scraping LinkedIn. Une erreur ou une source non couverte n’est jamais un zéro.")

def render_intelligence(jobs, ledger, news_history, origin, jobs_origin=""):
    st.title("369 Market Intelligence")
    st.caption(f"Comparaison des compétences citées dans les annonces · Offres du {stamp(jobs.get('generated_at'))} (Paris) · {jobs_origin}")
    focus,related=profile_filter("market")
    full_snapshot=jobs
    jobs=scoped(jobs,focus,related)
    m=decision_metrics({},jobs)
    active=m["evidence_jobs"]
    analyzed=[j for j in active if j.get("analysis")]
    if m["jobs_age"] is None or m["jobs_age"]>48:
        st.warning("Collecte des offres absente ou ancienne. Les comparaisons d’offres actives nécessitent une collecte de moins de 48 h. Les archives restent consultables dans Périodes.")
    tab1,tab2,tab3,tab4=st.tabs(["Comparaisons","Analyse des offres","Couverture des recruteurs","Base historique"])
    with tab1:
        render_comparator(jobs,ledger,focus,related)
    with tab2:
        candidates=Counter(s for j in analyzed for s in set(j["analysis"].get("candidate_skills",[])))
        st.subheader("Nouveaux termes à qualifier")
        if candidates: st.dataframe(pd.DataFrame(candidates.most_common(),columns=["Terme candidat","Offres"]),hide_index=True)
        else: st.caption("Aucun terme candidat détecté. Les suggestions IA sont consultables sur chaque offre enrichie.")
        st.caption("Candidats non validés, exclus des statistiques jusqu'à intégration contrôlée au dictionnaire.")
        st.subheader("Analyse contextualisée par fiche")
        all_jobs=[j for j in jobs.get("jobs",[]) if j.get("id")]
        if not all_jobs:
            st.info("Aucune fiche disponible.")
        else:
            options={str(j["id"]):j for j in all_jobs}
            chosen=st.selectbox("Offre",list(options),key="job_"+focus,format_func=lambda key:f"{options[key].get('company','')} · {options[key].get('title','')}")
            job=options[chosen]
            analysis=job.get("analysis") or {}
            st.write(f"**{job.get('title')}** · {job.get('company')}")
            if job.get("url","").startswith("https://"): st.link_button("Fiche d’origine",job["url"])
            if job.get("verification")=="listed_unconfirmed": st.warning("Fiche répertoriée sur un site public ; activité non confirmée.")
            if not analysis: st.info("Offre antérieure à V9 : les résultats historiques sont conservés. Une prochaine collecte réanalysera sa description si elle est encore disponible.")
            else:
                st.caption(analysis.get("method","Analyse locale"))
                st.dataframe(pd.DataFrame(analysis.get("role_evidence",[])),hide_index=True)
                st.dataframe(pd.DataFrame(analysis.get("skill_evidence",[])),hide_index=True)
                ai=analysis.get("ai")
                if ai:
                    st.markdown("**Enrichissement IA — à valider**")
                    st.text(ai.get("summary",""))
                    st.text(ai.get("role_assessment",""))
                    st.dataframe(pd.DataFrame(ai.get("suggestions",[])),hide_index=True)
                elif analysis.get("ai_status"): st.caption(analysis["ai_status"])
                else: st.caption("IA générative optionnelle non exécutée pour cette fiche.")
    with tab3:
        st.subheader("État des sources")
        k1,k2,k3=st.columns(3)
        k1.metric("Offres vérifiées",len(active))
        k2.metric("Fiches contextualisées",len(analyzed))
        k3.metric("Sources disponibles",f"{m['ats_ok']}/{m['ats_total']}")
        show_sources(jobs,active,m["jobs_age"] is not None and m["jobs_age"]<=48)
    with tab4:
        observed_history(ledger,focus,related)
        st.subheader("Collectes et export SQL · tous les métiers")
        st.caption(f"{len(ledger.get('days',[]))} journées enregistrées · {origin}")
        rows=[{"Date":d["date"],"Sources OK":sum(r.get("status")=="OK" for r in d["sources"]),"Offres décrites":sum(r.get("described") or 0 for r in d["sources"] if r.get("status")=="OK"),"Nouvelles offres":sum(len(r.get("new_jobs",[])) for r in d["sources"] if r.get("status")=="OK")} for d in ledger.get("days",[])]
        if rows:
            frame=pd.DataFrame(rows)
            st.line_chart(frame.set_index("Date")[["Offres décrites","Nouvelles offres"]])
            st.dataframe(frame,hide_index=True)
        else: st.info("Historique V9 à remplir à la prochaine collecte.")
        st.caption("L'archive quotidienne versionnée est durable. L'export SQLite normalise les collectes, entreprises, métiers, offres, mentions de compétences et preuves sans fabriquer d'historique.")
        if st.button("Préparer l’export SQLite complet"):
            with tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp)/"radar369.sqlite"
                if build_db(path,ledger,full_snapshot,news_history)!="ok": raise RuntimeError("Échec du contrôle d'intégrité SQLite")
                st.session_state["market_db"]=path.read_bytes()
        if st.session_state.get("market_db"):
            st.download_button("Télécharger la base SQLite",st.session_state["market_db"],"radar369.sqlite",mime="application/vnd.sqlite3")
