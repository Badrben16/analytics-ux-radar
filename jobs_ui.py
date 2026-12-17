import streamlit as st
import pandas as pd
import altair as alt
from collections import Counter
from pathlib import Path
import json
from urllib.parse import quote_plus
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from jobs_radar import WATCH, SOURCES, ROLES
from snapshots import snapshot
from radar_core import decision_metrics
import html, re
from learning import recommend_modules

def render_jobs():
    st.header("Jobs & Concurrents")
    st.caption("Offres actives et historique documenté. Les annonces retirées avant le début de la veille ne sont pas toutes accessibles.")
    data,origin=snapshot("jobs.json",{"jobs":[],"sources":[],"generated_at":None})
    st.caption(origin)
    stamp=data.get("generated_at")
    st.caption("Dernière collecte : "+(datetime.fromisoformat(stamp).astimezone(ZoneInfo("Europe/Paris")).strftime("%d/%m/%Y à %H:%M (Paris)") if stamp else "Pas encore exécutée"))
    coverage=decision_metrics({},data)
    verified_ids={j.get("id") for j in coverage["evidence_jobs"]}
    st.caption(f"{coverage['ats_ok']}/{coverage['ats_total']} entreprises avec collecte réussie · {coverage['verified_jobs']} offres actives vérifiées · {coverage['unverified_jobs']} offres actives au dernier relevé mais non vérifiées.")
    if coverage["unverified_jobs"]:
        st.warning("Certaines offres référencées sont non confirmées, proviennent d’une source en erreur ou d’un snapshot ancien.")
    history_jobs=list(data.get("jobs",[]))
    archive_path=Path(__file__).resolve().parent/"data"/"job_archive.json"
    try:
        archived=json.loads(archive_path.read_text(encoding="utf-8"))
    except (OSError,ValueError):
        archived=[]
    # Archives externes séparées : pas de doublon avec une offre de carrière portant le même identifiant.
    seen_urls={j["url"] for j in history_jobs}
    seen_ids={j["id"] for j in history_jobs}
    history_jobs.extend(j for j in archived if j["url"] not in seen_urls and j["id"] not in seen_ids)
    all_seen=[j.get("first_seen","")[:10] for j in data.get("jobs",[]) if j.get("first_seen")]
    st.caption("Début de l'historique automatique : "+(min(all_seen) if all_seen else "non disponible")+" · archives externes : couverture partielle.")
    with st.expander("Filtres des offres",expanded=True):
        companies=st.multiselect("Concurrents",sorted([s[0] for s in SOURCES]),key="jobs_company")
        lanes=st.multiselect("Métiers",list(ROLES),key="jobs_lanes")
        period=st.selectbox("Période",["Offres actuellement disponibles","30 derniers jours","90 derniers jours","12 derniers mois","Tout l’historique disponible"],key="jobs_period_v7")
        date_basis=st.radio("Date utilisée",["Publication connue","Première observation"],horizontal=True,key="jobs_date_basis") if period not in ("Offres actuellement disponibles","Tout l’historique disponible") else "Publication connue"
        verified_only=st.checkbox("Offres vérifiées uniquement (collecte OK et moins de 48 h)",value=True,key="jobs_verified_only") if period=="Offres actuellement disponibles" else False
        related=st.checkbox("Inclure les métiers proches (MarTech, CRO, Product, Data) si des compétences concordent",value=True,key="jobs_related")
    days={"30 derniers jours":30,"90 derniers jours":90,"12 derniers mois":365}.get(period)
    search=st.text_input("Rechercher un poste, une entreprise ou une compétence",placeholder="Product Designer, Converteo, Figma…").casefold()
    cutoff=(datetime.now(timezone.utc)-timedelta(days=days)) if days else None
    affinity={
        "Analytics / Tracking":{"GA4","BigQuery","Server-side","Tracking","Data Quality","Tealium","GTM","Piano Analytics","Contentsquare","Amplitude","Mixpanel","MMM","GEO","MarTech","CRO","A/B Testing","Expérimentation","Google Analytics","Adobe Analytics"},
        "UX / UI / Design":{"Figma","Design System","UX Research","Accessibilité","Prototypage","Service Design"},
        "CRO":{"CRO","A/B Testing","Kameleoon","AB Tasty"},
        "Product":{"Product Discovery","Amplitude","Mixpanel"},
        "MarTech / CRM / GEO":{"MarTech","CRM","GEO","SEO"},
        "Data / IA":{"Python","SQL","IA générative","IA agentique"}
    }
    def included(j):
        if companies and j["company"] not in companies: return False
        exact=not lanes or bool(set(lanes)&set(j["lanes"]))
        adjacent=related and any(affinity.get(lane,set())&set(j["skills"]) for lane in lanes)
        if not exact and not adjacent: return False
        if period=="Offres actuellement disponibles" and not j.get("active"): return False
        if verified_only and j.get("id") not in verified_ids: return False
        if cutoff:
            raw=j.get("published_at") if date_basis=="Publication connue" else j.get("first_seen")
            dt=pd.to_datetime(raw,utc=True,errors="coerce")
            if pd.isna(dt) or dt < cutoff: return False
        return True
    rows=[j for j in history_jobs if included(j)]
    unknown_dates=sum(1 for j in history_jobs if (not companies or j["company"] in companies) and not j.get("published_at"))
    if cutoff and date_basis=="Publication connue":
        st.caption(f"Les offres sans date de publication ne sont pas incluses ({unknown_dates} dans les entreprises sélectionnées).")
    rows=[j for j in rows if not search or search in " ".join([j["title"],j["company"],j["location"],*j["skills"]]).casefold()]
    rows.sort(key=lambda j:(j.get("published_at") or j["first_seen"]),reverse=True)
    counts=Counter(s for j in rows for s in set(j["skills"]))
    c1,c2,c3=st.columns(3)
    c1.metric("Offres observées",len(rows))
    c2.metric("Entreprises",len({j["company"] for j in rows}))
    c3.metric("Compétences détectées",len(counts))
    if rows:
        st.caption(f"{sum(bool(j.get('active')) for j in rows)} actives · {sum(not j.get('active') for j in rows)} archivées ou statut non confirmé.")
        section=st.radio("Consulter",["Offres & fiches de poste","Compétences recherchées","Évolution des profils","Formations recommandées"],horizontal=True,label_visibility="collapsed",key="job_section")
        selected="Toutes les compétences"
        if section in ("Offres & fiches de poste","Compétences recherchées","Formations recommandées"):
            selected=st.selectbox("Compétence",["Toutes les compétences"]+[s for s,n in counts.most_common()],format_func=lambda s:s if s=="Toutes les compétences" else f"{s} · {counts[s]} offre(s)",key="jobs_skill")
        matched=rows if selected=="Toutes les compétences" else [j for j in rows if selected in j["skills"]]
        if section in ("Offres & fiches de poste","Compétences recherchées"):
            st.subheader("Compétences recherchées")
            if counts:
                skills_df=pd.DataFrame([{"Compétence":s,"Offres":n,"Part":n/len(rows)} for s,n in counts.most_common(15)])
                bars=alt.Chart(skills_df).mark_bar(color="#FF7900",cornerRadiusEnd=4).encode(y=alt.Y("Compétence:N",sort="-x",title=None),x=alt.X("Offres:Q",title="Nombre d’offres",axis=alt.Axis(tickMinStep=1)),tooltip=["Compétence:N","Offres:Q",alt.Tooltip("Part:Q",format=".0%")]).properties(height=max(160,len(skills_df)*26))
                st.altair_chart(bars,use_container_width=True)
            st.caption(f"Base : {len(rows)} offres filtrées. Nombre et part des offres mentionnant chaque compétence ; chaque compétence compte au plus une fois par offre.")
            if counts:
                st.download_button("Exporter les compétences (CSV)",skills_df.to_csv(index=False).encode("utf-8-sig"),"jobs-competences.csv","text/csv")
        if section in ("Offres & fiches de poste","Compétences recherchées"):
            st.subheader(f"Offres associées · {len(matched)}")
            df=pd.DataFrame([{"Entreprise":j["company"],"Poste":j["title"],"Lieu":j["location"],"Publication":str(j["published_at"] or "Non fournie"),"Compétences":", ".join(j["skills"]),"Lien":j["url"]} for j in matched])
            st.download_button("Exporter les résultats (CSV)",df.to_csv(index=False).encode("utf-8-sig"),"jobs-radar.csv","text/csv")
            page_size=12
            pages=(len(matched)+page_size-1)//page_size
            page=st.selectbox("Page",list(range(1,pages+1)),key="job_page") if pages>1 else 1
            for job in matched[(page-1)*page_size:page*page_size]:
                with st.container(border=True):
                    st.caption(job["company"]+" · "+job["location"]+" · "+("Référencée · activité non confirmée" if job.get("verification")=="listed_unconfirmed" else "Vérifiée au relevé" if job.get("id") in verified_ids else "Dernier statut actif non confirmé" if job.get("active") else "Archive / statut non confirmé"))
                    if lanes and not set(lanes)&set(job["lanes"]): st.caption("Métier proche · compétences communes")
                    st.subheader(job["title"],anchor=False)
                    st.write("**Compétences :** "+(", ".join(job["skills"]) or "Non renseignées"))
                    st.caption("Publication : "+str(job.get("published_at") or "Non renseignée")+" · Référencée le "+job["first_seen"][:10]+(" · "+job["source"] if job.get("source") else ""))
                    excerpt=html.unescape(job.get("description_excerpt") or "")
                    excerpt=re.sub(r"<[^>]*>"," ",excerpt)
                    excerpt=re.sub(r"\\s+"," ",excerpt).strip()
                    if excerpt: st.write(excerpt)
                    else: st.caption("Extrait non fourni par la source. Fiche complète disponible via le lien.")
                    st.link_button("Consulter la fiche de poste originale" if job.get("active") else "Consulter la référence externe",job["url"],type="primary")
        if section=="Évolution des profils":
            st.subheader("Évolution des profils observés")
            basis=st.radio("Axe temporel",["Date de publication connue","Première observation automatique"],horizontal=True,key="trend_basis")
            field="published_at" if basis=="Date de publication connue" else "first_seen"
            dated=[(j,pd.to_datetime(j.get(field),utc=True,errors="coerce")) for j in rows if field=="published_at" or not j.get("source")]
            trend=pd.DataFrame([{"Date":dt.tz_convert("Europe/Paris").tz_localize(None).normalize(),"Métier":lane} for j,dt in dated if not pd.isna(dt) for lane in j["lanes"]],columns=["Date","Métier"])
            daily=trend.groupby(["Date","Métier"]).size().reset_index(name="Nouvelles offres")
            dates=sorted(daily["Date"].unique())
            if len(dates)<2:
                st.info("Moins de deux dates connues pour ces filtres. Une courbe nécessite au moins deux dates réelles.")
                st.dataframe(daily,hide_index=True)
            else:
                grid=pd.MultiIndex.from_product([dates,sorted(daily["Métier"].unique())],names=["Date","Métier"])
                daily=daily.set_index(["Date","Métier"]).reindex(grid,fill_value=0).reset_index()
                chart=alt.Chart(daily).mark_line(point=False,strokeWidth=3).encode(x=alt.X("Date:T",title=basis),y=alt.Y("Nouvelles offres:Q",title="Nouvelles offres",scale=alt.Scale(zero=True)),color=alt.Color("Métier:N"),tooltip=["Date:T","Métier:N","Nouvelles offres:Q"]).interactive()
                st.altair_chart(chart,use_container_width=True)
            st.caption("Les courbes représentent uniquement les annonces connues dans le corpus, pas le volume exhaustif de recrutements. Les dates absentes ne sont pas inventées. Une offre peut relever de plusieurs métiers.")
        if section=="Formations recommandées":
            st.subheader("Formations proposées selon les offres")
            for m in recommend_modules([selected] if counts and selected!="Toutes les compétences" else [s for s,n in counts.most_common()],limit=6):
                with st.expander(m["skill"]+" · "+m.get("duration","")):
                    st.write(m.get("why",""))
                    st.write(m.get("project",""))
                    for label,url in m.get("resources",[]): st.markdown(f"[{label}]({url})")

    else: st.info("Aucune offre pour ces filtres. Consultez le statut des sources.")
    with st.expander("Rechercher d’autres annonces historiques"):
        st.caption("Recherche externe manuelle : les résultats ne sont pas automatiquement ajoutés ni comptés. Les annonces expirées peuvent être supprimées des plateformes.")
        for company in companies or ["Converteo"]:
            query=quote_plus(company+" recrutement web analytics UX CRO tracking after:"+(datetime.now(timezone.utc)-timedelta(days=365)).date().isoformat())
            st.link_button("Rechercher les annonces de "+company,"https://www.google.com/search?q="+query)
        if not companies or "Converteo" in companies:
            st.link_button("Site carrière Converteo","https://jobs.converteo.com/jobs")
    with st.expander("Couverture et santé des sources"):
        if data["sources"]: st.dataframe(pd.DataFrame(data["sources"]),hide_index=True)
        st.caption("Entreprises à connecter (non collectées automatiquement) : "+", ".join(WATCH))
