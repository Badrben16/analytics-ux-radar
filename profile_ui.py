"""One career selection and the same evidence in both decision pages."""
from collections import Counter
import altair as alt
import pandas as pd
import streamlit as st

from career_profiles import (ALL, BOTH, WEB, UX, CRO, HYBRID, FOCUSES, DESIGN, MEASURE,
                             anchors, archive_series, current, observations, pair_counts)
from radar_core import age_hours
from radar_ui import panel, rank_list, stamp
from skill_demand import ranking, evidence


def _remember(widget, memory):
    st.session_state[memory]=st.session_state[widget]


def profile_filter(page):
    choices=FOCUSES + ((ALL,) if page=="market" else ())
    key=page+"_focus"
    last=st.session_state.get("career_choice",BOTH)
    if key not in st.session_state:
        st.session_state[key]=last if last in choices else BOTH
    focus=st.radio("Filtrer par métier",choices,horizontal=True,key=key,
                   on_change=_remember,args=(key,"career_choice"))
    related=True
    if focus in (BOTH,WEB,UX):
        box=page+"_related"
        if box not in st.session_state:
            st.session_state[box]=st.session_state.get("career_related",True)
        related=st.checkbox("Inclure les profils proches (data, produit, conseil)",key=box,
                            on_change=_remember,args=(box,"career_related"))
    if focus==HYBRID:
        st.caption("Le profil hybride regroupe les annonces qui citent à la fois la mesure web et la conception UX/UI, quel que soit le titre du poste.")
    if focus==CRO:
        st.caption("Optimisation de la conversion · postes CRO, tests A/B explicites et outils d’expérimentation.")
    return focus,related


def _links(frame):
    st.dataframe(frame,hide_index=True,use_container_width=True,
                 column_config={"Lien":st.column_config.LinkColumn("Offre",display_text="Consulter ↗")})


def hybrid_evidence(rows,key):
    pairs=pair_counts(rows)
    if not pairs:
        st.info("Aucune offre exploitable ne réunit les deux familles dans cette sélection.")
        return
    top=pairs[0]
    employer,n=Counter(r["company"] for r in rows).most_common(1)[0]
    employers=len({r["company"] for r in rows})
    panel("Profil cible · mesure et conception",f"{len(rows)} offres hybrides chez {employers} recruteurs",
          [f"Le binôme {top['Mesure web']} et {top['UX/UI']} figure dans {top['Offres']} des {len(rows)} fiches hybrides, chez {top['Recruteurs']} recruteurs.",
           f"{employer} fournit {n} des {len(rows)} fiches. Ces résultats reflètent les entreprises suivies."],
          note="Exemple à présenter en entretien · repérer une étape bloquante, mener un test utilisateur, prototyper une correction et comparer la conversion avant et après le test.")
    with st.expander("Quelles compétences travailler pour réunir les deux métiers ?"):
        for col,side,title,tone in zip(st.columns(2),[1,0],["Si tu viens du Web Analytics","Si tu viens de l’UX/UI"],["ux","web"]):
            with col:
                st.markdown("**"+title+"**")
                counts=Counter(s for job in rows for s in anchors(job)[side])
                rank_list(sorted(counts.items(), key=lambda p:(-p[1],p[0]))[:5],len(rows),tone)
        st.caption("Fréquence des compétences de l’autre métier dans les offres hybrides. Choisis ensuite les compétences à approfondir selon ton expérience.")
    st.subheader("Compétences réunies dans une même offre")
    st.caption("Classement par nombre de recruteurs, puis par nombre de fiches. Une annonce peut citer plusieurs combinaisons.")
    st.dataframe(pd.DataFrame(pairs),hide_index=True,use_container_width=True)
    labels={f"{p['Mesure web']} + {p['UX/UI']}":p for p in pairs}
    selection=st.selectbox("Voir les offres associées",["Toutes les combinaisons",*labels],key=key+"_pair")
    selected=labels.get(selection)
    proof=[]
    for job in rows:
        web,ux=anchors(job)
        if selected and (selected["Mesure web"] not in web or selected["UX/UI"] not in ux):
            continue
        proof.append({"Recruteur":job["company"],"Poste":job["title"],"Mesure web":", ".join(sorted(web)),
                      "UX/UI":", ".join(sorted(ux)), "Lien":job["url"]})
    _links(pd.DataFrame(proof))
    with st.expander("Comment le Radar repère un profil hybride"):
        st.write("Chaque annonce doit avoir une description exploitable et une mention de chaque famille dans son titre ou sa description.")
        st.write("**Mesure** · "+", ".join(sorted(MEASURE))+", Google Tag Manager en toutes lettres.")
        st.write("**Conception** · "+", ".join(sorted(DESIGN))+".")
        st.caption("SQL, reporting ou l’acronyme GTM seuls ne suffisent pas. Une mention peut décrire l’équipe ou l’environnement technique. Les annonces permettent de vérifier le niveau demandé.")


def profile_demand(rows,focus,key):
    employers=len({j["company"] for j in rows})
    stats=ranking(rows)
    if not rows:
        st.info("Aucune annonce vérifiée avec description pour ce profil. Vérifie la fraîcheur de la collecte ou élargis le filtre.")
        return
    if focus==HYBRID:
        hybrid_evidence(rows,key)
        return
    if not stats:
        st.info("Les fiches ne contiennent aucune des compétences suivies.")
        return
    tone="web" if focus==WEB else "ux" if focus==UX else "ink"
    top=stats[0]
    panel("Recrutement · "+focus, f"{len(rows)} fiches chez {employers} recruteurs",
          [f"La compétence la plus citée est « {top['Compétence']} ». Elle apparaît dans {top['Offres']} fiches, chez {top['Entreprises']} recruteurs."],tone=tone)
    rank_list([(r["Compétence"],r["Offres"]) for r in stats[:8]],len(rows),tone)
    skill=st.selectbox("Retrouver les annonces par compétence",[r["Compétence"] for r in stats],key=key+"_skill")
    if skill:
        _links(pd.DataFrame(evidence(rows,skill))[["Entreprise","Offre","Extrait de la mention","Lien"]])


def observed_history(ledger,focus,related):
    daily=observations(ledger,focus,related)
    valid=[r for r in daily if r["Fiches actives"] is not None]
    st.subheader("Offres actives à chaque collecte")
    if len(valid)>1:
        st.line_chart(pd.DataFrame(daily).set_index("Date")["Fiches actives"],color="#115f94")
    if valid:
        st.dataframe(pd.DataFrame(daily),hide_index=True,use_container_width=True)
    if len(valid)<2:
        st.info("La courbe apparaîtra après deux jours de suivi de ce profil. Les anciennes collectes sans détail métier restent inconnues.")
    st.caption("Chaque relevé compte les annonces actives décrites des sources disponibles. La liste des recruteurs peut varier. Une même offre peut rester active plusieurs jours.")


def archive_chart(jobs,focus,related,key):
    st.subheader("Offres conservées par mois de publication")
    profiles=[WEB,UX,HYBRID] if focus==BOTH else [focus]
    data=[{"Profil":f,**r} for f in profiles for r in archive_series(jobs,f,related)]
    if not any(r["Base"] for r in data):
        st.info("Aucune annonce datée exploitable dans les douze mois du relevé.")
        return
    frame=pd.DataFrame(data)
    colors={WEB:"#115f94", UX:"#00786b", HYBRID:"#b64c12", CRO:"#774c97"}
    field="Fiches du profil"
    st.caption("Douze mois jusqu’au dernier relevé inclus. Le dernier mois peut être incomplet. Les annonces retirées avant le début de la collecte peuvent manquer.")
    if focus==BOTH:
        st.caption("Le profil hybride inclut aussi des postes produit. Une offre peut entrer dans plusieurs séries.")
    main=alt.Chart(frame).encode(
        x=alt.X("Mois:N",sort=sorted(frame["Mois"].unique()),axis=alt.Axis(title=None,labelAngle=-38)),
        y=alt.Y(field+":Q",title="Offres décrites",axis=alt.Axis(tickMinStep=1)),
        color=alt.Color("Profil:N",scale=alt.Scale(domain=profiles,range=[colors[f] for f in profiles]),
                        legend=alt.Legend(orient="top",title=None) if len(profiles)>1 else None),
        xOffset=alt.XOffset("Profil:N",sort=profiles),
        tooltip=["Mois","Profil",field,"Recruteurs","Base",alt.Tooltip("Part (%):Q",format=".1f")])
    bars=main.mark_bar(cornerRadiusTopLeft=3,cornerRadiusTopRight=3)
    labels=main.mark_text(dy=-8,fontSize=11).encode(text=alt.Text(field+":Q",format=".0f"))
    st.altair_chart((bars+labels).properties(height=220).transform_filter("isValid(datum.Base)"),
                     use_container_width=True)
    st.caption("La base compte les fiches distinctes Web Analytics, UX/UI, CRO ou hybrides analysées avec le dictionnaire actuel. Un mois sans fiche dans cette base reste inconnu.")
    with st.expander("Détail des mois et téléchargement"):
        st.dataframe(frame,hide_index=True,use_container_width=True)
        st.download_button("Exporter les mois (CSV)",frame.to_csv(index=False,sep=";").encode("utf-8-sig"),
                           "radar369-profils.csv",mime="text/csv",key=key+"_months")


def demand_today(jobs,focus,related):
    hours=age_hours(jobs.get("generated_at"))
    st.caption("Offres du "+stamp(jobs.get("generated_at"))+" (Paris) · La présence d’une compétence dans une offre ne suffit pas à en faire une exigence.")
    if hours is None or hours>48:
        st.warning("Collecte des offres absente ou ancienne. Les chiffres actuels nécessitent un relevé de moins de 48 heures.")
        return
    if focus==BOTH:
        for col,f in zip(st.columns(2),[WEB,UX]):
            with col:
                rows=current(jobs,f,related)
                stats=ranking(rows)
                st.subheader(f+" · "+str(len(rows))+" fiches")
                rank_list([(r["Compétence"],r["Offres"]) for r in stats[:6]],len(rows),"web" if f==WEB else "ux")
        st.subheader("À la croisée des deux métiers")
        hybrid_evidence(current(jobs,HYBRID),"evo_both")
    else:
        profile_demand(current(jobs,focus,related),focus,"evo_"+focus)
