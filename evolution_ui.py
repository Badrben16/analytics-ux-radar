"""Career landmarks and dated publication comparisons are distinct evidence."""
from datetime import timedelta
import pandas as pd
import streamlit as st
from insights import news_window
from radar_core import parse_stamp
from radar_ui import news_card, panel, stamp
from skill_timeline import ROLES, SKILLS, SOURCES, selected_events

from career_profiles import BOTH, WEB, UX, CRO, HYBRID, NEWS, ROLE, current
from profile_ui import profile_filter, demand_today, archive_chart, observed_history

# Editorial interpretation of the existing, sourced timeline, not a census.
STORIES={
    WEB: ("Des rapports d’audience aux décisions produit",
          "Dès 2017, le métier couvre le marquage, les tableaux de bord et l’analyse des visites. Le passage à la mesure par événements permet de relier les étapes d’un parcours web ou mobile.",
          "Aujourd’hui, l’analyste peut vérifier la qualité des événements, identifier une rupture de parcours et mesurer l’effet d’une correction avec l’équipe produit.",
          ("job15","ga20","ga24")),
    UX: ("Des maquettes aux parcours testés",
         "En 2017, les tests utilisateurs et les bibliothèques de composants sont déjà documentés. Les prototypes interactifs et le partage avec les développeurs ont ensuite gagné en précision.",
         "Aujourd’hui, le designer peut tester une hypothèse avec des utilisateurs, la traduire en composants accessibles et vérifier le résultat après livraison.",
         ("test17","fig17","config23","make25")),
    CRO: ("Du test de variantes à l’analyse des freins",
          "Les outils de test A/B se sont diversifiés depuis 2017. La fin de Google Optimize en 2023 illustre cette évolution.",
          "Le travail consiste à identifier un frein, proposer une expérience et mesurer la conversion sans dégrader le reste du parcours.",
          ("opt17","opt23","piano21")),
    HYBRID: ("Mesurer le problème, concevoir la réponse",
             "L’analyse quantifie les abandons. La recherche UX aide à comprendre les blocages. La mesure par événements et les prototypes interactifs permettent de réunir ces deux lectures sur un même parcours.",
             "Le profil cible sait formuler une hypothèse, instrumenter le parcours, tester une maquette et expliquer l’effet mesuré. Les annonces ci-dessous montrent quelles compétences les recruteurs associent réellement.",
             ("test17","ga20","config23","piano21")),
}


def _stories(focus):
    subjects=[WEB,UX] if focus==BOTH else [focus]
    st.subheader("Ce que les métiers sont devenus" if focus==BOTH else "Ce que le métier est devenu")
    for col,name in zip(st.columns(len(subjects)),subjects):
        with col:
            title,then,now,refs=STORIES[name]
            panel("Lecture métier · "+name,title,[then],note=now,
                  tone="web" if name==WEB else "ux" if name==UX else "ink")
            with st.expander("Repères et sources · "+name):
                for ref in refs:
                    source=SOURCES[ref]
                    st.markdown(f"[{source.title}]({source.url}) · {source.date}")


def _milestones(focus):
    st.subheader("Repères par compétence")
    st.caption("2017–2026 · Évolution des pratiques et des outils. Ces dates ne mesurent pas la demande des recruteurs.")
    roles=[ROLE[focus]] if focus in ROLE else ROLES
    choices={role:list(SKILLS[role]) for role in roles}
    if focus==CRO:
        choices={role:[name for name in SKILLS[role] if name.startswith("CRO")] for role in roles}
    if focus==HYBRID:
        choices={ROLES[0]:["Product & Experience Analytics","CRO & A/B testing","Tracking / TMS / plan de marquage","Mesure d’audience & GA"],
                 ROLES[1]:["CRO & UX data-driven","UX Research & tests utilisateurs","Prototypage & interaction","UI Design & Figma"]}
    for col,role in zip(st.columns(len(roles)),roles):
        with col:
            web = role == ROLES[0]
            options=choices[role]
            skill=st.selectbox(role,options,index=2 if not web and focus in (BOTH,UX) else 0,key="timeline_"+role+focus)
            rows=selected_events(role,skills=[skill])
            if not rows:
                st.info("Aucun repère documenté pour cette compétence.")
                continue
            first,last=rows[0],rows[-1]
            dates=f"{first.year} → {last.year}" if first!=last else str(first.year)
            panel("Synthèse · "+role,dates,[f"{r.year} · {r.fact}" for r in dict.fromkeys([first,last])],
                  tone="web" if web else "ux",note="À travailler · "+SKILLS[role][skill])
            with st.expander(f"Les {len(rows)} repères et leurs sources"):
                for r in rows:
                    st.markdown(f"**{r.year} · {r.label}**")
                    st.write(r.fact)
                    src=SOURCES[r.source_id]
                    st.markdown(f"[{src.title}]({src.url}) · {src.date}")
    events=[e for role in roles for e in selected_events(role,skills=choices[role])]
    flat=pd.DataFrame([{"Métier":e.role,"Compétence":e.skill,"Année":str(e.year),"Évolution":e.fact,
                        "Source":SOURCES[e.source_id].url} for e in events])
    st.subheader("Tous les repères par année")
    st.dataframe(flat.sort_values(["Année","Métier"]),hide_index=True,use_container_width=True,
                 column_config={"Source":st.column_config.LinkColumn("Source",display_text="Consulter ↗"),
                                "Évolution":st.column_config.TextColumn(width="large")})
    st.download_button("Exporter la chronologie (CSV)",flat.to_csv(index=False,sep=";").encode("utf-8-sig"),
                       file_name="radar369-chronologie.csv",mime="text/csv")


def _recent(items, generated,lanes):
    dt = parse_stamp(generated)
    if not dt:
        st.info("Il manque la date de collecte de la veille. Les repères métier restent accessibles dans la chronologie.")
        return
    days=st.radio("Durée de chaque période",[7,14,30],index=2,format_func=lambda d:f"{d} jours",
                  horizontal=True,key="evolution_days",label_visibility="collapsed")
    end=dt.date()
    middle=end-timedelta(days=days-1)
    start=middle-timedelta(days=days)
    st.caption(f"Du {start:%d/%m/%Y} au {middle-timedelta(days=1):%d/%m/%Y} puis du {middle:%d/%m/%Y} au {end:%d/%m/%Y} · dates UTC")
    windows={lane:news_window(items,lane,days,end) for lane in lanes}
    for col,lane in zip(st.columns(min(2,len(lanes))),lanes[:2]):
        with col:
            news_card("Synthèse "+lane,windows[lane],change=True)
    st.caption("Les écarts indiquent la variation de la part des publications consacrées à un thème. "
               "Un changement de sources peut modifier cette part. Les exemples « À tester » sont des pistes de travail.")
    st.subheader("Quels sujets gagnent ou perdent en visibilité ?")
    lane=st.radio("Domaine",lanes,key="evolution_lane",horizontal=True,label_visibility="collapsed") if len(lanes)>1 else lanes[0]
    w=windows[lane]
    if lane=="Convergence" and len(lanes)>1:
        news_card("Synthèse CRO et convergence",w,change=True)
    if not w["rows"]:
        st.info("Aucun sujet suivi repéré sur les deux périodes.")
        return
    st.caption(f"Base du calcul · {w['before']} publications avant et {w['recent']} récemment. "
               "Une publication peut traiter plusieurs thèmes. Les titres ou liens dupliqués sont écartés.")
    data=pd.DataFrame([{"Sujet":r["topic"],"Avant":f"{r['previous']}/{w['before']}" if w["before"] else "—",
                        "Récent":f"{r['recent']}/{w['recent']}" if w["recent"] else "—",
                        "Écart (points)":r["delta_pp"],"Google Trends":r["google_trends_url"]} for r in w["rows"]])
    st.dataframe(data,hide_index=True,use_container_width=True,column_config={
        "Google Trends":st.column_config.LinkColumn("Recherches Google",display_text="Explorer ↗"),
        "Écart (points)":st.column_config.NumberColumn(format="%.1f")})
    with st.expander("Pourquoi suivre ces sujets ?"):
        for r in w["rows"]:
            st.markdown(f"**{r['topic']}**")
            st.write(r["why"])
            for i in r["examples"]:
                if (i.get("url") or "").startswith(("http://","https://")):
                    st.link_button(i["title"],i["url"])


def render_evolution(items,history,generated,jobs,ledger):
    st.title("Évolution métiers")
    focus,related=profile_filter("evolution")
    lanes=NEWS[focus]
    demand,trend,timeline,recent,coverage=st.tabs(["Métiers et recrutement","Évolution des offres","Chronologie 2017–2026","Synthèse de la veille","Sources"])
    with demand:
        _stories(focus)
        st.subheader("Ce que les recruteurs recherchent aujourd’hui")
        demand_today(jobs,focus,related)
    with trend:
        archive_chart(jobs,focus,related,"evolution")
        observed_history(ledger,focus,related)
    with timeline:
        _milestones(focus)
    with recent:
        st.caption("Veille du "+stamp(generated)+" (Paris) · "+", ".join(lanes))
        _recent(items,generated,lanes)
    with coverage:
        st.subheader("Publications disponibles à chaque collecte")
        series=[{"Date":snap["date"], **{lane:(snap.get("lanes") or {}).get(lane,{}).get("count")
                                         for lane in lanes}} for snap in history if snap.get("date")]
        if len(series)>1:
            frame=pd.DataFrame(series).drop_duplicates("Date",keep="last").sort_values("Date")
            st.line_chart(frame.set_index("Date"),color=[{"Web Analytics":"#115f94","UX / UI":"#00786b","Convergence":"#bc5411"}[l] for l in lanes])
        else:
            st.info("Il faut deux jours de collecte pour afficher l’évolution de la couverture.")
        st.caption("Un même article peut rester présent sur plusieurs jours. Les valeurs manquantes correspondent à une couverture inconnue.")
