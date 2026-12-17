"""Local two-series chart from Google Trends export; never synthesize history."""
from datetime import datetime
from zoneinfo import ZoneInfo
import altair as alt
import pandas as pd
import streamlit as st
from trends_history import comparison_url, parse_csv, START, TERMS

def render_historical_trends():
    st.subheader("Évolution des deux métiers — depuis 2017")
    st.caption("Google Trends · intérêt relatif des recherches (0–100), et non nombre d'offres d'emploi.")
    today=datetime.now(ZoneInfo("Europe/Paris")).date()
    a,b=st.columns(2)
    a.markdown("**Web Analytics**")
    a.caption("Web analyst · Digital analyst · Analyste web")
    b.markdown("**UX / UI**")
    b.caption("UX designer · UI designer · UX UI designer")
    geo=st.segmented_control("Périmètre géographique",["France","Monde"],default="France",key="trend_geo_v91")
    url=comparison_url("FR" if geo=="France" else "",today)
    st.link_button("Ouvrir les deux courbes Google Trends (2017–aujourd'hui)",url,use_container_width=True)
    st.caption("Les deux groupes sont calculés dans la même requête et partagent la même échelle Google Trends. Pour les importer, télécharge le CSV depuis le graphique « Évolution de l'intérêt pour cette recherche ».")
    file=st.file_uploader("Importer le CSV Google Trends des deux métiers",type=["csv"],key="google_trends_history_csv")
    if file:
        try:
            parsed=parse_csv(file.getvalue())
        except (ValueError,UnicodeDecodeError) as error:
            st.error(str(error))
            return
        frame=pd.DataFrame(parsed["rows"])
        frame["Date"]=pd.to_datetime(frame["Date"])
        first=frame.Date.min().date(); last=frame.Date.max().date()
        if first.year>2017 or last.year<today.year or (last.year==today.year and last.month<today.month):
            st.warning("L'export ne couvre pas toute la période 2017–aujourd'hui. La courbe représente seulement les dates présentes.")
        st.caption(f"Période de l'export : {first.strftime('%d/%m/%Y')} – {last.strftime('%d/%m/%Y')}. Séries : {parsed['series']['Web Analytics']} | {parsed['series']['UX / UI']}.")
        long=frame.melt(id_vars=["Date"],value_vars=["Web Analytics","UX / UI"],var_name="Métier",value_name="Indice")
        chart=alt.Chart(long).mark_line(point=False,strokeWidth=2.8).encode(
            x=alt.X("Date:T",title="Année",axis=alt.Axis(format="%Y")),
            y=alt.Y("Indice:Q",title="Intérêt relatif (0–100)",scale=alt.Scale(domain=[0,100])),
            color=alt.Color("Métier:N",scale=alt.Scale(domain=["Web Analytics","UX / UI"],range=["#ff7900","#2563eb"])),
            tooltip=[alt.Tooltip("Date:T",format="%b %Y"),"Métier",alt.Tooltip("Indice:Q",format=".1f")]
        ).properties(height=340)
        st.altair_chart(chart,use_container_width=True)
        st.caption("Les valeurs < 1 et les cellules vides sont conservées dans le CSV mais non tracées comme valeurs exactes. Un indice 0 peut signaler un volume de recherche trop faible. Aucun chiffre n'est extrapolé.")
        st.download_button("Exporter les séries importées",frame.to_csv(index=False).encode("utf-8-sig"),"radar369-trends-2017.csv","text/csv")
    else:
        st.info("Aucune donnée Google Trends importée. Ouvre la comparaison officielle ci-dessus pour voir immédiatement les courbes historiques, ou importe son CSV pour les afficher dans Radar 369.")
    st.caption("Source : Google Trends, recherche Web. Les indices reflètent une popularité relative des termes retenus, pas l'évolution des effectifs ou du marché de l'emploi. Les périodes récentes peuvent être partielles.")
