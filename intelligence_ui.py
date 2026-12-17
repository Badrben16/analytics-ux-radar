"""Radar V9 market intelligence workspace."""
from collections import Counter
import tempfile
from pathlib import Path
import pandas as pd
import streamlit as st
from radar_core import decision_metrics
from market_history import emerging, build_db
from sources_v9 import SOURCE_URLS, LISTED_STATUS
from jobs_radar import SOURCES, WATCH

def show_sources(jobs):
    status={r.get("company"):r for r in jobs.get("sources",[])}
    names=sorted({s[0] for s in SOURCES}|set(WATCH)|set(status))
    rows=[]
    for name in names:
        row=status.get(name,{})
        rows.append({"Entreprise":name,"Collecte":row.get("status","Non collectée / à surveiller"),"Offres au relevé":row.get("count"),"Dernier succès":row.get("last_success"),"Source":row.get("url") or SOURCE_URLS.get(name,""),"Méthode":row.get("method",""),"Diagnostic":row.get("detail","")})
    st.dataframe(pd.DataFrame(rows),hide_index=True,use_container_width=True,column_config={"Source":st.column_config.LinkColumn("Source officielle")})
    st.caption("Hub’Sales : référencement historique, activité non confirmée. Elevate et Equancy : liens officiels de veille, pas de scraping LinkedIn. Une erreur ou une source non couverte n’est jamais un zéro.")

def render_intelligence(jobs, ledger, news_history, origin):
    st.title("369 Market Intelligence")
    st.caption("Compétences, preuves et évolution des recrutements surveillés")
    m=decision_metrics({},jobs)
    active=m["evidence_jobs"]
    analyzed=[j for j in active if j.get("analysis")]
    k1,k2,k3,k4=st.columns(4)
    k1.metric("Offres vérifiées",len(active))
    k2.metric("Analyses contextualisées",len(analyzed))
    k3.metric("Collectes historisées",len(ledger.get("days",[])))
    k4.metric("Entreprises avec collecte OK",m["ats_ok"])
    st.caption(origin)
    tab1,tab2,tab3,tab4=st.tabs(["Compétences émergentes","Analyse des offres","Couverture des recruteurs","Base historique"])
    with tab1:
        st.subheader("Signaux observés et comparaison historique")
        st.caption("Nouvelles offres uniques avec description, mêmes entreprises, deux fenêtres de durée égale ; aucun zéro créé à partir d'une source indisponible.")
        period=st.selectbox("Fenêtre de comparaison", [7,14,30,60],index=2,format_func=lambda n:f"{n} jours vs {n} jours précédents")
        result=emerging(ledger,period)
        st.caption(f"Période précédente : {result['previous_start']} → veille du {result['recent_start']}. Période récente : {result['recent_start']} → {result['end']}.")
        a,b,c=st.columns(3)
        a.metric("Entreprises comparables",len(result["companies"]))
        b.metric("Nouvelles offres, avant",result["previous_n"])
        c.metric("Nouvelles offres, récent",result["recent_n"])
        if not result["ready"]:
            st.info("Historique insuffisant pour mesurer une émergence : au moins 3 journées réussies par entreprise dans chaque fenêtre et 10 nouvelles offres décrites par fenêtre. Les collectes commenceront à alimenter ces indicateurs, sans reconstituer artificiellement le passé.")
        elif result["signals"]:
            frame=pd.DataFrame(result["signals"])
            st.bar_chart(frame.set_index("skill")["delta_pp"],horizontal=True,color="#ff7900")
            st.dataframe(frame.rename(columns={"skill":"Compétence","previous_count":"Avant (offres)","recent_count":"Récent (offres)","previous_share":"Avant (%)","recent_share":"Récent (%)","delta_pp":"Variation (pts)","label":"Signal","evidence_ids":"Références"}),hide_index=True)
            st.caption("Seuil : 3 nouvelles offres et +5 points de pourcentage. Signal descriptif, non test statistique de significativité.")
        else:
            st.info("Aucune compétence ne franchit les seuils descriptifs dans les périodes comparées.")
        st.subheader("Compétences visibles maintenant")
        counts=Counter(s for j in active for s in set(j.get("skills") or []))
        if counts:
            st.bar_chart(pd.DataFrame(counts.most_common(15),columns=["Compétence","Offres"]).set_index("Compétence"),horizontal=True,color="#475569")
            st.caption(" mentions dans les offres vérifiées actuelles ; ne constitue pas un signal de croissance.")
        else: st.info("Aucune offre récente vérifiée.")
        candidates=Counter(s for j in analyzed for s in set(j["analysis"].get("candidate_skills",[])))
        st.subheader("Nouveaux termes à qualifier")
        if candidates: st.dataframe(pd.DataFrame(candidates.most_common(),columns=["Terme candidat","Offres"]),hide_index=True)
        else: st.caption("Aucun terme candidat détecté. Les suggestions IA sont consultables sur chaque offre enrichie.")
        st.caption("Candidats non validés, exclus des statistiques jusqu'à intégration contrôlée au dictionnaire.")
    with tab2:
        st.subheader("Analyse contextualisée par fiche")
        all_jobs=[j for j in jobs.get("jobs",[]) if j.get("id")]
        if not all_jobs:
            st.info("Aucune fiche disponible.")
        else:
            options={str(j["id"]):j for j in all_jobs}
            chosen=st.selectbox("Offre",list(options),format_func=lambda key:f"{options[key].get('company','')} · {options[key].get('title','')}")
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
        show_sources(jobs)
    with tab4:
        st.subheader("Historique et export SQL")
        rows=[{"Date":d["date"],"Sources OK":sum(r.get("status")=="OK" for r in d["sources"]),"Offres décrites":sum(r.get("described") or 0 for r in d["sources"] if r.get("status")=="OK"),"Nouvelles offres":sum(len(r.get("new_jobs",[])) for r in d["sources"] if r.get("status")=="OK")} for d in ledger.get("days",[])]
        if rows:
            frame=pd.DataFrame(rows)
            st.line_chart(frame.set_index("Date")[["Offres décrites","Nouvelles offres"]])
            st.dataframe(frame,hide_index=True)
        else: st.info("Historique V9 à remplir à la prochaine collecte.")
        st.caption("L'archive quotidienne versionnée est durable. L'export SQLite normalise les collectes, entreprises, métiers, offres, mentions de compétences et preuves sans fabriquer d'historique.")
        if st.button("Préparer l’export SQLite"):
            with tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp)/"radar369.sqlite"
                if build_db(path,ledger,jobs,news_history)!="ok": raise RuntimeError("Échec du contrôle d'intégrité SQLite")
                st.session_state["market_db"]=path.read_bytes()
        if st.session_state.get("market_db"):
            st.download_button("Télécharger la base SQLite",st.session_state["market_db"],"radar369.sqlite",mime="application/vnd.sqlite3")
