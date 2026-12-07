import streamlit as st
import pandas as pd
import altair as alt
from collections import Counter
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from jobs_radar import WATCH, SOURCES, ROLES
from snapshots import snapshot
import html, re
from learning import recommend_modules

def render_jobs():
    st.header("Jobs & Concurrents")
    st.caption("Offres publiques observées chez les concurrents. Les dates de première observation ne sont pas les dates de publication.")
    data,origin=snapshot("jobs.json",{"jobs":[],"sources":[],"generated_at":None})
    st.caption(origin)
    stamp=data.get("generated_at")
    st.caption("Dernière collecte : "+(datetime.fromisoformat(stamp).astimezone(ZoneInfo("Europe/Paris")).strftime("%d/%m/%Y à %H:%M (Paris)") if stamp else "Pas encore exécutée"))
    with st.expander("Filtres des offres",expanded=True):
        companies=st.multiselect("Concurrents",sorted([s[0] for s in SOURCES]),key="jobs_company")
        lanes=st.multiselect("Métiers",list(ROLES),key="jobs_lanes")
        days=st.selectbox("Période de première observation",[7,30,60,90,365],index=1,key="jobs_days")
        active=st.checkbox("Offres encore présentes uniquement",value=True,key="jobs_active")
    search=st.text_input("Rechercher un poste, une entreprise ou une compétence",placeholder="Product Designer, Converteo, Figma…").casefold()
    cutoff=(datetime.now(timezone.utc)-timedelta(days=days)).isoformat()
    rows=[j for j in data["jobs"] if j["first_seen"]>=cutoff and (not companies or j["company"] in companies) and (not lanes or set(lanes)&set(j["lanes"])) and (not active or j["active"])]
    rows=[j for j in rows if not search or search in " ".join([j["title"],j["company"],j["location"],*j["skills"]]).casefold()]
    rows.sort(key=lambda j:(j.get("published_at") or j["first_seen"]),reverse=True)
    counts=Counter(s for j in rows for s in j["skills"])
    c1,c2,c3=st.columns(3)
    c1.metric("Offres observées",len(rows))
    c2.metric("Entreprises",len({j["company"] for j in rows}))
    c3.metric("Compétences détectées",len(counts))
    if rows:
        section=st.radio("Consulter",["Offres & fiches de poste","Compétences recherchées","Évolution des profils","Formations recommandées"],horizontal=True,label_visibility="collapsed",key="job_section")
        selected="Toutes les compétences"
        if section in ("Offres & fiches de poste","Compétences recherchées","Formations recommandées"):
            selected=st.selectbox("Compétence",["Toutes les compétences"]+[s for s,n in counts.most_common()],format_func=lambda s:s if s=="Toutes les compétences" else f"{s} · {counts[s]} offre(s)",key="jobs_skill")
        matched=rows if selected=="Toutes les compétences" else [j for j in rows if selected in j["skills"]]
        if section=="Compétences recherchées":
            st.subheader("Compétences recherchées")
            if counts: st.bar_chart(pd.DataFrame(counts.most_common(15),columns=["Compétence","Offres"]).set_index("Compétence"),horizontal=True)
            st.caption("Mentions explicites par offre, dans le périmètre sélectionné.")
        if section in ("Offres & fiches de poste","Compétences recherchées"):
            st.subheader(f"Offres associées · {len(matched)}")
            df=pd.DataFrame([{"Entreprise":j["company"],"Poste":j["title"],"Lieu":j["location"],"Publication":str(j["published_at"] or "Non fournie"),"Compétences":", ".join(j["skills"]),"Lien":j["url"]} for j in matched])
            st.download_button("Exporter les résultats (CSV)",df.to_csv(index=False).encode("utf-8-sig"),"jobs-radar.csv","text/csv")
            page_size=12
            pages=(len(matched)+page_size-1)//page_size
            page=st.selectbox("Page",list(range(1,pages+1)),key="job_page") if pages>1 else 1
            for job in matched[(page-1)*page_size:page*page_size]:
                with st.container(border=True):
                    st.caption(job["company"]+" · "+job["location"])
                    st.subheader(job["title"],anchor=False)
                    st.write("**Compétences :** "+(", ".join(job["skills"]) or "Non renseignées"))
                    st.caption("Publication : "+str(job.get("published_at") or "Non renseignée")+" · Observée le "+job["first_seen"][:10])
                    excerpt=html.unescape(job.get("description_excerpt") or "")
                    excerpt=re.sub(r"<[^>]*>"," ",excerpt)
                    excerpt=re.sub(r"\\s+"," ",excerpt).strip()
                    if excerpt: st.write(excerpt)
                    else: st.caption("Extrait non fourni par la source. Fiche complète disponible via le lien.")
                    st.link_button("Consulter la fiche de poste originale",job["url"],type="primary")
        if section=="Évolution des profils":
            st.subheader("Évolution des profils observés")
            trend=pd.DataFrame([{"Date":pd.Timestamp(j["first_seen"]).tz_convert("Europe/Paris").tz_localize(None).normalize(),"Métier":lane} for j in rows for lane in j["lanes"]])
            daily=trend.groupby(["Date","Métier"]).size().reset_index(name="Nouvelles offres")
            dates=sorted(daily["Date"].unique())
            if len(dates)<2:
                st.info("Une seule journée de collecte disponible pour ces filtres. Une courbe nécessite au moins deux dates réelles.")
                st.dataframe(daily,hide_index=True)
            else:
                grid=pd.MultiIndex.from_product([dates,sorted(daily["Métier"].unique())],names=["Date","Métier"])
                daily=daily.set_index(["Date","Métier"]).reindex(grid,fill_value=0).reset_index()
                chart=alt.Chart(daily).mark_line(point=False,strokeWidth=3).encode(x=alt.X("Date:T",title="Première observation"),y=alt.Y("Nouvelles offres:Q",title="Nouvelles offres",scale=alt.Scale(zero=True)),color=alt.Color("Métier:N"),tooltip=["Date:T","Métier:N","Nouvelles offres:Q"]).interactive()
                st.altair_chart(chart,use_container_width=True)
            st.caption("Nouvelles offres par date de première observation, et non par date de publication. Seules les dates avec des offres dans ce périmètre sont tracées. Une offre peut relever de plusieurs métiers. Désactive le filtre des offres actives pour inclure les offres archivées.")
        if section=="Formations recommandées":
            st.subheader("Formations proposées selon les offres")
            for m in recommend_modules([selected] if counts and selected!="Toutes les compétences" else [s for s,n in counts.most_common()],limit=6):
                with st.expander(m["skill"]+" · "+m.get("duration","")):
                    st.write(m.get("why",""))
                    st.write(m.get("project",""))
                    for label,url in m.get("resources",[]): st.markdown(f"[{label}]({url})")

    else: st.info("Aucune offre pour ces filtres. Consultez le statut des sources.")
    with st.expander("Couverture et santé des sources"):
        if data["sources"]: st.dataframe(pd.DataFrame(data["sources"]),hide_index=True)
        st.caption("Entreprises à connecter (non collectées automatiquement) : "+", ".join(WATCH))
