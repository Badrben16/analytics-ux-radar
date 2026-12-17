"""Recruitment dashboard; no product-launch timeline in the primary view."""
import altair as alt
import pandas as pd
import streamlit as st
from briefings import demand_brief, skill_context
from comparison_ui import periods
from radar_ui import panel, stamp, rank_list
from skill_demand import (ROLES, YEARS, annual_matrix, candidates, current_sample,
                          evidence, historical_sample, ranking,
                          coverage_rows, heatmap_rows, role_match)

def _csv(frame):
    return frame.to_csv(index=False,sep=";").encode("utf-8-sig")

def _style_cell(value):
    return "color:#9ca3af" if value=="—" else "background-color:#fff1e5;color:#8f4300;font-weight:600"

def render_skill_demand(jobs, ledger, origin):
    st.title("Compétences demandées par les recruteurs")
    st.caption(f"Offres du {stamp(jobs.get('generated_at'))} (Paris) · {origin}")
    left, right=st.columns([1.2,1])
    role=left.radio("Métier",ROLES,horizontal=True,key="demand_role")
    company_options=sorted({j["company"] for j in jobs.get("jobs",[]) if j.get("company")}|{s["company"] for s in jobs.get("sources",[]) if s.get("company")})
    companies=right.multiselect("Recruteurs",company_options,key="demand_companies",placeholder="Tous les recruteurs")
    related=st.checkbox("Inclure les profils proches (data, produit, conseil)",value=True,key="demand_related",
                        help="Décoche cette option pour cibler les intitulés explicites et les fonctions qui citent plusieurs outils de Web Analytics.")
    all_rows, described, metrics=current_sample(jobs,role,companies,related)
    stats=ranking(described)
    current, changes, years=st.tabs(["Compétences aujourd’hui","Progression et écarts","Historique 2017–2026"])
    with current:
        a,b,c,d=st.columns(4)
        a.metric("Offres vérifiées",len(all_rows))
        b.metric("Descriptions analysées",f"{len(described)}/{len(all_rows)}")
        c.metric("Recruteurs analysés",len({j["company"] for j in described}))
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
            tone="web" if role==ROLES[0] else "ux"
            title,lines=demand_brief(described,role)
            panel("Synthèse · "+role, title,lines,tone=tone)
            st.subheader("Pourquoi ces compétences ?")
            st.caption("Les usages ci-dessous sont des exemples métier. Les chiffres indiquent les mentions dans les annonces. Un recruteur peut citer un outil sans l’exiger.")
            for col,entry in zip(st.columns(min(3,len(stats))),stats[:3]):
                with col:
                    skill=entry["Compétence"]
                    ctx=skill_context(described,skill)
                    use=ctx["use"] or "Consulte le contexte de la mention dans les offres associées."
                    note=(f"Avec {ctx['partner']} dans {ctx['also']} des {ctx['count']} fiches." if ctx["partner"] else "")
                    panel(f"{entry['Offres']}/{entry['Base']} offres · {entry['Part (%)']:g} %".replace(".",","),
                          skill,[use],tone=tone,note=note)
            st.subheader("Top compétences dans les offres")
            rank_list([(r["Compétence"],r["Offres"]) for r in stats[:15]],len(described),tone)
            st.caption("Chaque compétence compte une fois par annonce. Une annonce peut en citer plusieurs.")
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
                        alt.Color("Part (%):Q",scale=alt.Scale(domain=[0,100],scheme="blues" if tone=="web" else "tealblues"),title="Part (%)"),
                        alt.value("#e5e7eb")))
                labels=base.mark_text(fontSize=10).encode(text="Cellule:N",
                    color=alt.condition("datum.Base > 0 && datum['Part (%)'] >= 65",alt.value("#ffffff"),alt.value("#344054")))
                st.altair_chart((cell+labels).properties(height=max(200,28*len(top_skills))),use_container_width=True)
                st.caption("Chaque case : offres mentionnant la compétence / descriptions analysées de l’entreprise. Une teinte foncée indique une part élevée. Le gris « — » indique une description indisponible. Un 0/n signifie aucune mention dans les n fiches analysées.")
                st.download_button("Exporter la carte de chaleur (CSV)",_csv(heat),"radar369-heatmap-recruteurs.csv","text/csv",key="demand_heat_export")
            table=pd.DataFrame(stats)
            st.dataframe(table,hide_index=True,use_container_width=True,column_config={
                "Base":st.column_config.NumberColumn("Descriptions analysées"),
                "Part (%)":st.column_config.NumberColumn("Part (%)",format="%.1f"),
                "Recruteurs":st.column_config.TextColumn(width="large")})
            st.download_button("Exporter les compétences (CSV)",_csv(table),"radar369-demande-competences.csv","text/csv",key="demand_export")
            st.subheader("Quelles entreprises recherchent cette compétence ?")
            selected=st.selectbox("Compétence à explorer",[r["Compétence"] for r in stats],key="demand_evidence")
            ctx=skill_context(described,selected)
            if ctx["use"]:
                st.write("**Exemple d’usage** · "+ctx["use"])
            if ctx["partner"]:
                st.caption(f"{ctx['also']} fiches sur {ctx['count']} citent aussi {ctx['partner']}.")
            ev=pd.DataFrame(evidence(described,selected,role))
            excerpt=next((r for r in ev.to_dict("records") if not r["Extrait de la mention"].startswith("Extrait ciblé non conservé")),None)
            if excerpt:
                panel("Extrait de l’annonce",excerpt["Entreprise"],["… "+excerpt["Extrait de la mention"]+" …"],
                      tone=tone,link={"url":excerpt["Lien"],"title":excerpt["Offre"]})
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
        periods(jobs,ledger,"demand",role,related,companies)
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
        covered=[year for year in YEARS if bases[year]]
        if covered:
            panel("Synthèse des archives", f"{sum(bases.values())} fiches datées",
                  ["Années documentées · "+", ".join(map(str,covered))+".",
                   "Un tiret indique qu’aucune fiche datée n’a été conservée pour l’année."])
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
            st.warning("Une comparaison annuelle demande au moins deux années avec des annonces datées.")
        else:
            st.caption("Les variations annuelles peuvent refléter la couverture des sources plutôt que la demande du marché.")
        with st.expander("Consulter la chronologie documentée des outils et pratiques (contexte uniquement)"):
            from skill_timeline import selected_events, SOURCES, ROLES as TIMELINE_ROLES
            timeline_role=TIMELINE_ROLES[ROLES.index(role)]
            events=selected_events(timeline_role)
            chronological=pd.DataFrame([{"Année":e.year,"Compétence":e.skill,"Évolution documentée":e.label,"Explication":e.fact,"Source":SOURCES[e.source_id].url} for e in events])
            st.caption("Les dates de lancement ou de changement réglementaire ne démontrent pas une demande des recruteurs.")
            st.dataframe(chronological,hide_index=True,use_container_width=True,column_config={"Source":st.column_config.LinkColumn("Lire la source",display_text="Source")})
