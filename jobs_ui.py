import streamlit as st
import pandas as pd
from collections import Counter
from datetime import datetime, timezone, timedelta
from jobs_radar import load, WATCH, SOURCES, ROLES
from learning import recommend_modules

def render_jobs():
    st.header("Competitive Intelligence · Jobs Radar")
    st.caption("Offres publiques observées chez les concurrents. Les dates de première observation ne sont pas les dates de publication.")
    data=load()
    st.caption("Dernière collecte : "+str(data.get("generated_at") or "Pas encore exécutée"))
    companies=st.multiselect("Concurrents",sorted([s[0] for s in SOURCES]),key="jobs_company")
    lanes=st.multiselect("Métiers",list(ROLES),key="jobs_lanes")
    days=st.selectbox("Période de première observation",[7,30,60,90,365],index=1,key="jobs_days")
    active=st.checkbox("Offres encore présentes uniquement",value=True,key="jobs_active")
    cutoff=(datetime.now(timezone.utc)-timedelta(days=days)).isoformat()
    rows=[j for j in data["jobs"] if j["first_seen"]>=cutoff and (not companies or j["company"] in companies) and (not lanes or set(lanes)&set(j["lanes"])) and (not active or j["active"])]
    rows.sort(key=lambda j:j["first_seen"],reverse=True)
    counts=Counter(s for j in rows for s in j["skills"])
    c1,c2,c3=st.columns(3)
    c1.metric("Offres observées",len(rows))
    c2.metric("Entreprises",len({j["company"] for j in rows}))
    c3.metric("Compétences détectées",len(counts))
    if rows:
        df=pd.DataFrame([{"Entreprise":j["company"],"Poste":j["title"],"Métiers":", ".join(j["lanes"]),"Lieu":j["location"],"Publication":str(j["published_at"] or "Non fournie"),"Observée le":j["first_seen"][:10],"Compétences":", ".join(j["skills"]),"Lien":j["url"]} for j in rows])
        st.dataframe(df,column_config={"Lien":st.column_config.LinkColumn("Offre originale")},hide_index=True)
        st.download_button("Exporter CSV",df.to_csv(index=False).encode("utf-8-sig"),"jobs-radar.csv","text/csv")
        st.subheader("Compétences recherchées")
        if counts:
            st.bar_chart(pd.DataFrame(counts.most_common(20),columns=["Compétence","Offres"]).set_index("Compétence"))
            st.caption("Mentions explicites par offre ; pas une mesure de maîtrise ni une statistique exhaustive du marché.")
        st.subheader("Évolution des profils observés")
        trend=pd.DataFrame([{"Semaine":pd.Timestamp(j["first_seen"]).tz_localize(None).to_period("W").start_time,"Métier":lane} for j in rows for lane in j["lanes"]])
        st.line_chart(trend.groupby(["Semaine","Métier"]).size().unstack(fill_value=0))
        st.caption("Historique à partir de la première collecte ; une offre peut appartenir à plusieurs métiers.")
        st.subheader("Formations proposées selon les offres")
        for m in recommend_modules([s for s,n in counts.most_common()],limit=10):
            with st.expander(m["skill"]+" · "+m.get("duration","")):
                st.write(m.get("why",""))
                st.write(m.get("project",""))
                for label,url in m.get("resources",[]): st.markdown(f"[{label}]({url})")
        for skill,n in counts.most_common(10):
            st.write(f"{skill} — {n} offre(s) : axe de formation à évaluer.")
    else: st.info("Aucune offre pour ces filtres. Consultez le statut des sources.")
    st.subheader("Couverture et santé des sources")
    if data["sources"]: st.dataframe(pd.DataFrame(data["sources"]),hide_index=True)
    st.caption("Entreprises à connecter (non collectées automatiquement) : "+", ".join(WATCH))
