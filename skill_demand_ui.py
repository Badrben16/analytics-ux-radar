"""Recruitment dashboard; no product-launch timeline in the primary view."""
import altair as alt
import pandas as pd
import streamlit as st
from skill_demand import (ROLES, YEARS, annual_matrix, candidates, current_sample,
                          evidence, historical_sample, ranking, role_emerging,
                          coverage_rows, heatmap_rows, role_match)

def _csv(frame):
    return frame.to_csv(index=False,sep=";").encode("utf-8-sig")

def _style_cell(value):
    return "color:#9ca3af" if value=="—" else "background-color:#fff1e5;color:#8f4300;font-weight:600"

def render_skill_demand(jobs, ledger, origin):
    st.title("Compétences demandées par les recruteurs")
    st.caption("Ce que les offres d’emploi mentionnent réellement · Web Analytics / UX-UI")
    st.caption(f"Dernière collecte : {jobs.get('generated_at') or 'inconnue'} · {origin}")
    role=st.radio("Métier",ROLES,horizontal=True,key="demand_role")
    related=st.checkbox("Inclure aussi les métiers proches (data, produit, conseil)",value=True,key="demand_related",
                        help="Sans cette option, seuls les intitulés explicites ou les profils présentant plusieurs compétences Web Analytics spécifiques sont retenus.")
    company_options=sorted({j["company"] for j in jobs.get("jobs",[]) if j.get("company")}|{s["company"] for s in jobs.get("sources",[]) if s.get("company")})
    companies=st.multiselect("Recruteurs (vide = tous)",company_options,key="demand_companies")
    all_rows, described, metrics=current_sample(jobs,role,companies,related)
    stats=ranking(described)
    current, changes, years=st.tabs(["Compétences aujourd’hui","Compétences en progression","Historique 2017–2026"])
    with current:
        a,b,c,d=st.columns(4)
        a.metric("Offres actives vérifiées",len(all_rows))
        b.metric("Descriptions analysées",f"{len(described)}/{len(all_rows)}")
        c.metric("Entreprises avec description",len({j["company"] for j in described}))
        d.metric("Compétences repérées",len(stats))
        if metrics["jobs_age"] is None or metrics["jobs_age"]>48:
            st.warning("Collecte absente ou datant de plus de 48 heures : aucune offre ne sera présentée comme active vérifiée. Actualiser la collecte.")
        elif len(described)<10:
            st.warning("Petit échantillon de descriptions : les résultats sont utiles pour lire les offres, mais ne représentent pas tout le marché.")
        if len(all_rows)>len(described):
            st.caption(f"{len(all_rows)-len(described)} offre(s) sans description exploitable ou preuve suffisante : exclues des pourcentages.")
        core=sum(role_match(j,role,False) for j in described)
        st.caption(f"{core} fiche(s) du métier ciblé · {len(described)-core} profil(s) proche(s) avec description.")
        if len({j["company"] for j in described})<2 and described:
            st.warning("Un seul recruteur fournit des descriptions exploitables dans ce filtre : ne pas généraliser ces compétences au marché.")
        if not stats:
            st.info("Aucune compétence documentée dans ce périmètre. Modifier les filtres ou actualiser la collecte.")
        else:
            top=pd.DataFrame(stats[:15])
            chart=alt.Chart(top).mark_bar(color="#ff7900",cornerRadiusEnd=4).encode(
                y=alt.Y("Compétence:N",sort="-x",title=None),
                x=alt.X("Part (%):Q",scale=alt.Scale(domain=[0,100]),title="Part des descriptions analysées (%)"),
                tooltip=["Compétence","Offres","Base",alt.Tooltip("Part (%):Q",format=".1f"),"Recruteurs"]
            )
            st.subheader("Top compétences dans les offres")
            st.altair_chart(chart.properties(height=max(200,27*len(top))),use_container_width=True)
            st.caption("Exemple : 3 offres sur 10 = 30 %. Une compétence est comptée une seule fois par offre, et une offre peut citer plusieurs compétences.")
            st.subheader("Carte de chaleur · compétences × entreprises")
            limit=st.selectbox("Nombre de compétences dans la carte",[10,15,25,40],index=1,key="demand_heat_limit")
            top_skills=[r["Compétence"] for r in stats[:limit]]
            heat=pd.DataFrame(heatmap_rows(all_rows,described,top_skills))
            if not heat.empty:
                order=list(dict.fromkeys(heat["Entreprise"]))
                base=alt.Chart(heat).encode(
                    x=alt.X("Entreprise:N",sort=order,axis=alt.Axis(labelAngle=-40,title=None,labelLimit=150)),
                    y=alt.Y("Compétence:N",sort=top_skills,axis=alt.Axis(title=None,labelLimit=260)),
                    tooltip=["Entreprise","Compétence","Offres","Base",alt.Tooltip("Part (%):Q",format=".1f")]
                )
                cell=base.mark_rect(stroke="#ffffff",strokeWidth=1).encode(
                    color=alt.condition("datum.Base > 0",
                        alt.Color("Part (%):Q",scale=alt.Scale(domain=[0,100],scheme="oranges"),title="Part (%)"),
                        alt.value("#e5e7eb")))
                labels=base.mark_text(fontSize=10).encode(text="Cellule:N",
                    color=alt.condition("datum.Base > 0 && datum['Part (%)'] >= 65",alt.value("#ffffff"),alt.value("#344054")))
                st.altair_chart((cell+labels).properties(height=max(200,28*len(top_skills))),use_container_width=True)
                st.caption("Chaque case : offres mentionnant la compétence / descriptions analysées de l’entreprise. Orange foncé = part plus élevée ; gris « — » = aucune description disponible. Un 0/n signifie aucune mention dans les n fiches analysées.")
                st.download_button("Exporter la carte de chaleur (CSV)",_csv(heat),"radar369-heatmap-recruteurs.csv","text/csv",key="demand_heat_export")
            table=pd.DataFrame(stats)
            st.dataframe(table,hide_index=True,use_container_width=True,column_config={
                "Base":st.column_config.NumberColumn("Descriptions analysées"),
                "Part (%)":st.column_config.NumberColumn("Part (%)",format="%.1f"),
                "Recruteurs":st.column_config.TextColumn(width="large")})
            st.download_button("Exporter les compétences (CSV)",_csv(table),"radar369-demande-competences.csv","text/csv",key="demand_export")
            st.subheader("Quelles entreprises recherchent cette compétence ?")
            selected=st.selectbox("Compétence à explorer",[r["Compétence"] for r in stats],key="demand_evidence")
            ev=pd.DataFrame(evidence(described,selected,role))
            st.dataframe(ev,hide_index=True,use_container_width=True,column_config={
                "Lien":st.column_config.LinkColumn("Offre originale",display_text="Voir l’offre"),
                "Extrait de la mention":st.column_config.TextColumn(width="large")})
            st.download_button("Exporter les offres sources (CSV)",_csv(ev),"radar369-offres-sources.csv","text/csv",key="demand_ev_export")
        st.subheader("Couverture des recruteurs")
        coverage=pd.DataFrame(coverage_rows(jobs,role,companies,related))
        if not coverage.empty:
            st.dataframe(coverage,hide_index=True,use_container_width=True)
            st.caption("Une entreprise peut ne pas avoir d’offre pour le métier, être indisponible ou publier des annonces sans description. Ces cas ne sont pas assimilés à une compétence non demandée.")
        st.caption("Les détections sont des mentions textuelles (outil ou pratique), pas une garantie qu’il s’agit d’un prérequis obligatoire. Les liens permettent de contrôler le contexte. Google Analytics regroupe les versions, sans présumer GA4.")
    with changes:
        st.subheader("Qu’est-ce qui ressort davantage qu’avant ?")
        period=st.selectbox("Comparer deux périodes de", [7,14,30,60],index=2,format_func=lambda n:f"{n} jours",key="demand_period")
        result=role_emerging(ledger,jobs,role,companies,related,period)
        a,b,c=st.columns(3)
        a.metric("Recruteurs comparables",len(result["companies"]))
        b.metric("Nouvelles offres — avant",result["previous_n"])
        c.metric("Nouvelles offres — récemment",result["recent_n"])
        if not result["ready"]:
            st.info("Pas assez d’historique comparable pour affirmer qu’une compétence progresse. Il faut au moins 3 collectes réussies par recruteur dans chaque période et 10 nouvelles offres décrites par métier dans chacune.")
        elif result["signals"]:
            frame=pd.DataFrame(result["signals"]).rename(columns={"skill":"Compétence","previous_count":"Offres avant","recent_count":"Offres récentes","previous_share":"Avant (%)","recent_share":"Récent (%)","delta_pp":"Écart (points)","label":"Évolution","evidence_ids":"Références"})
            st.bar_chart(frame.set_index("Compétence")["Écart (points)"],horizontal=True,color="#ff7900")
            st.dataframe(frame,hide_index=True,use_container_width=True)
        else:
            st.info("Aucune hausse ne franchit le seuil de 3 offres récentes et +5 points de pourcentage.")
        st.caption("Comparaison des nouvelles offres distinctes observées auprès des mêmes recruteurs, avec la même version du dictionnaire de compétences. Une absence de données n’est pas assimilée à une baisse. Le signal est descriptif.")
        st.subheader("Nouveaux termes détectés dans les offres")
        cand=candidates(described)
        if cand:
            st.dataframe(pd.DataFrame(cand),hide_index=True,use_container_width=True)
        else:
            st.caption("Aucun terme à vérifier dans les analyses disponibles.")
        st.caption("Termes candidats, à vérifier dans les annonces avant de les inclure dans les compétences comptabilisées.")
    with years:
        st.subheader("Compétences par année de publication des offres")
        historic=historical_sample(jobs,role,companies,related)
        bases, rows=annual_matrix(historic)
        summary=pd.DataFrame([{"Année":str(y),"Offres archivées avec description":bases[y] if bases[y] else None} for y in YEARS])
        st.dataframe(summary.set_index("Année").T,use_container_width=True)
        st.caption("Offres publiées, conservées et décrites dans le Radar (actives ou closes). La date de première collecte ne remplace jamais la date de publication.")
        if rows:
            frame=pd.DataFrame(rows,columns=["Compétence",*map(str,YEARS)])
            st.dataframe(frame.style.map(_style_cell,subset=list(map(str,YEARS))),hide_index=True,use_container_width=True,
                         column_config={"Compétence":st.column_config.TextColumn(width="large",pinned=True),
                                        **{str(y):st.column_config.TextColumn(width="medium") for y in YEARS}})
            st.download_button("Exporter le tableau historique (CSV)",_csv(frame),"radar369-demande-historique.csv","text/csv",key="demand_hist_export")
            st.caption("Case = offres mentionnant la compétence / base annuelle · part en %. « — » = aucune offre exploitable pour cette année. Les années couvertes constituent un échantillon conservé, non une archive exhaustive.")
        else:
            st.info("Aucune offre historique avec une date de publication exploitable dans ce périmètre.")
        if sum(bases[y]>0 for y in YEARS)<2:
            st.warning("Impossible de tracer une évolution fiable sur dix ans : les archives 2017–2025 ne sont pas encore disponibles dans le Radar.")
        else:
            st.caption("Les variations annuelles peuvent refléter la couverture des sources plutôt que la demande du marché.")
        with st.expander("Consulter la chronologie documentée des outils et pratiques (contexte uniquement)"):
            from skill_timeline import selected_events, SOURCES, ROLES as TIMELINE_ROLES
            timeline_role=TIMELINE_ROLES[ROLES.index(role)]
            events=selected_events(timeline_role)
            chronological=pd.DataFrame([{"Année":e.year,"Compétence":e.skill,"Évolution documentée":e.label,"Explication":e.fact,"Source":SOURCES[e.source_id].url} for e in events])
            st.caption("Les dates de lancement ou de changement réglementaire ne démontrent pas une demande des recruteurs.")
            st.dataframe(chronological,hide_index=True,use_container_width=True,column_config={"Source":st.column_config.LinkColumn("Lire la source",display_text="Source")})
