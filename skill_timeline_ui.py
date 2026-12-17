"""Dedicated, source-linked skill history page."""
import pandas as pd
import streamlit as st
from skill_timeline import EVENTS, ROLES, SKILLS, SOURCES, STAGES, YEARS, evidence_rows, matrix_rows, selected_events

COLORS = {
    "Socle": ("#e5e7eb", "#374151"),
    "Nouveau": ("#e0f2fe", "#075985"),
    "Adoption": ("#dcfce7", "#166534"),
    "Mutation": ("#ffedd5", "#9a3412"),
    "Norme": ("#ede9fe", "#5b21b6"),
}


def _style_cell(value):
    prefix = value.split(" · ", 1)[0]
    if " / " in value:
        return "background-color: #f3f4f6; color: #374151; font-weight: 600;"
    if prefix not in COLORS:
        return "color: #9ca3af;"
    background, foreground = COLORS[prefix]
    return f"background-color: {background}; color: {foreground}; font-weight: 600;"


def _csv(frame):
    # BOM and semi-colon ease opening the export in French Excel.
    return frame.to_csv(index=False, sep=";").encode("utf-8-sig")


def render_skill_timeline():
    st.title("Évolution des compétences · 2017–2026")
    st.caption("10 années de repères métier documentés : historique qualitatif, distinct des offres collectées et de Google Trends.")
    a, b, c = st.columns(3)
    a.metric("Années", len(YEARS))
    b.metric("Compétences suivies", sum(map(len, SKILLS.values())))
    c.metric("Jalons sourcés", len(EVENTS))
    st.info("Le Web Analyst n’est pas né en 2017 : une offre française de 2015 demandait déjà du tracking, de la data viz, du SQL et de l’A/B testing. 2017 est ici le point de départ de la comparaison.")
    st.caption("Périmètre : France/UE pour le cadre réglementaire et exemples internationaux pour les outils, pratiques et enquêtes. Sélection éditoriale arrêtée au 17/12/2026, non exhaustive.")
    types = st.multiselect("Types de jalons", list(STAGES), default=list(STAGES), key="timeline_types")
    legend = "  ".join(
        f'<span style="display:inline-block;margin:2px 6px 6px 0;padding:4px 9px;border-radius:6px;'
        f'background:{COLORS[short][0]};color:{COLORS[short][1]};font-weight:600">{short}</span>'
        for short in STAGES.values()
    )
    st.markdown(legend, unsafe_allow_html=True)
    st.caption("Socle = compétence déjà attestée · Nouveau = lancement / émergence documentée · Adoption = usage observé dans une enquête ou une observation de pratique · Mutation = évolution d’outil ou de pratique · Norme = standard / réglementation.")
    st.caption("« — » = aucun jalon sélectionné pour cette année, pas une absence de compétence. Une cellule grise peut contenir plusieurs types de jalons. Les dates de lancement ne sont pas des taux d’adoption ; les chiffres d’enquête ne décrivent que leurs répondants.")

    for index, (role, tab) in enumerate(zip(ROLES, st.tabs(list(ROLES)))):
        with tab:
            st.subheader(role + " — compétences par année")
            skills = st.multiselect("Compétences affichées", list(SKILLS[role]),
                                    default=list(SKILLS[role]), key=f"timeline_skills_{index}")
            events = selected_events(role, types, skills)
            matrix = pd.DataFrame(matrix_rows(role, types, skills),
                                  columns=["Compétence", *map(str, YEARS)])
            if matrix.empty:
                st.warning("Sélectionnez au moins une compétence pour afficher le tableau.")
            else:
                config = {"Compétence": st.column_config.TextColumn("Compétence", width="large", pinned=True)}
                config.update({str(y): st.column_config.TextColumn(str(y), width="medium") for y in YEARS})
                styled = matrix.style.map(_style_cell, subset=list(map(str, YEARS)))
                st.dataframe(styled, hide_index=True, column_config=config,
                             use_container_width=True, height=min(460, 38 + 37 * len(matrix)),
                             key=f"timeline_matrix_{index}")
                st.caption("Faire défiler horizontalement pour parcourir les années jusqu'en 2026 ; les libellés complets et les sources sont ci-dessous.")
                st.download_button("Exporter le tableau 2017–2026 (CSV)", _csv(matrix),
                                   f"radar369-competences-{index+1}-2017-2026.csv", "text/csv",
                                   key=f"timeline_download_matrix_{index}")

            st.subheader("Faits documentés & sources")
            st.caption(f"{len(events)} jalon(s) dans la sélection · chaque ligne décrit un fait et sa source.")
            if events:
                evidence = pd.DataFrame(evidence_rows(events))
                year_filter = st.selectbox("Année des sources", ["Toutes les années", *YEARS],
                                           key=f"timeline_evidence_year_{index}")
                if year_filter != "Toutes les années":
                    evidence = evidence[evidence["Année"] == year_filter]
                if evidence.empty:
                    st.info("Pas de source pour cette sélection.")
                else:
                    st.dataframe(evidence, hide_index=True, use_container_width=True, height=355,
                                 column_config={
                                     "Année": st.column_config.NumberColumn(format="%d", pinned=True),
                                     "Compétence": st.column_config.TextColumn(width="medium"),
                                     "Jalon": st.column_config.TextColumn(width="medium"),
                                     "Fait documenté": st.column_config.TextColumn(width="large"),
                                     "Lien": st.column_config.LinkColumn("Source originale", display_text="Ouvrir ↗"),
                                 }, key=f"timeline_evidence_{index}")
                    # Accessible, readable prose for long facts that may be truncated in the grid.
                    with st.expander("Lire les faits et ouvrir les sources"):
                        for row in evidence.to_dict("records"):
                            st.markdown(f"**{row['Année']} · {row['Compétence']} — {row['Jalon']}**")
                            st.write(row["Fait documenté"])
                            st.caption(f"{row['Nature de la source']} · {row['Date de la source / du jalon']}")
                            st.markdown(f"[{row['Source']}]({row['Lien']})")
                    st.download_button("Exporter les jalons et sources (CSV)", _csv(evidence),
                                       f"radar369-sources-{index+1}-2017-2026.csv", "text/csv",
                                       key=f"timeline_download_evidence_{index}")
            else:
                st.info("Aucun jalon avec ces filtres.")

            st.subheader("Compétences à travailler aujourd’hui")
            st.caption("Lecture éditoriale du Radar pour l’upskilling en 2026 ; pas un classement statistique de la demande.")
            st.dataframe(pd.DataFrame([{"Compétence": skill, "Axes de travail": SKILLS[role][skill]} for skill in skills],
                                     columns=["Compétence", "Axes de travail"]),
                         hide_index=True, use_container_width=True,
                         column_config={"Axes de travail": st.column_config.TextColumn(width="large")},
                         key=f"timeline_skills_today_{index}")

    with st.expander("Méthodologie et limites"):
        st.write(f"La base contient {len(SOURCES)} références distinctes : annonces et documentations d’éditeurs, textes réglementaires, guides métiers, enquêtes et un exemple d’offre antérieure à 2017. Certains jalons concernent les deux métiers ; ils ne sont pas des observations indépendantes.")
        st.write("Un repère de départ peut provenir d’une source antérieure à 2017. L’année est celle du fait retenu, pas forcément celle de publication de la source. Une annonce prouve une annonce, une enquête décrit les répondants, et aucune source ne suffit à estimer une part de marché annuelle.")
        st.write("Cette chronologie est maintenue manuellement et complète les données du Jobs Radar. L’actualisation des flux ne fabrique pas de nouvelles dates historiques.")
