from __future__ import annotations

import html
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from urllib.parse import urlencode
import hashlib
import base64
from pathlib import Path
from snapshots import snapshot
from langdetect import detect, DetectorFactory
DetectorFactory.seed = 0

import pandas as pd
import streamlit as st

from insights import (
    WORLD_TREND_BASKETS,
    google_trends_compare_url,
    google_trends_explore_url,
    load_history,
    profession_evolution,
    save_history_snapshot,
    skill_mentions,
    topic_momentum,
    user_skill_gaps,
)
from learning import modules_for_lane
from radar import items_for_lane, lane_counts, load_news, save_news, scan_all
from source_catalog import (
    GITHUB_RELEASE_WATCHES,
    LINKEDIN_WATCH_TERMS,
    REDDIT_FEEDS,
    SKILL_VOCAB,
    SOURCE_WATCHES,
    linkedin_search_url,
)
from translation import translate_to_french

st.set_page_config(
    page_title="RadarV369 · UX × Web Analytics",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded",
)

LANES = ["Web Analytics", "UX / UI", "Convergence"]

st.markdown(
    """
    <style>
      :root{--orange:#ff7900;--black:#111;--grey:#69707a;--soft:#f6f6f6;--line:#e7e7e7;--white:#fff;}
      html,body,[class*="css"]{font-family:"Helvetica Neue",Arial,sans-serif;}
      .stApp{background:#fff;color:#111;}
      .block-container{padding-top:3rem;padding-bottom:4rem;max-width:1180px;}
      [data-testid="stSidebar"]{background:#f7f7f7;border-right:1px solid #e7e7e7;}
      [data-testid="stSidebar"] *{color:#222;}
      [data-testid="stSidebar"] hr{border-color:#333;}
      [data-testid="stSidebar"] .stButton>button{background:#ff7900;color:#111;border:0;font-weight:850;}
      .brand-title{font-size:2.45rem;font-weight:900;letter-spacing:-.05em;line-height:1;margin:0;}
      .brand-title span{color:#ff7900;}
      .brand-sub{color:#6b7280;margin-top:7px;font-size:.94rem;}
      .kicker{font-size:.7rem;letter-spacing:.14em;text-transform:uppercase;color:#ff7900;font-weight:900;margin-bottom:5px;}
      .hero{background:#111;color:#fff;border-radius:22px;padding:32px 34px;margin:18px 0;position:relative;overflow:hidden;}
      .hero:after{content:"";position:absolute;width:220px;height:220px;border:42px solid #ff7900;border-radius:50%;right:-95px;top:-105px;}
      .hero h2{font-size:1.8rem;letter-spacing:-.035em;max-width:940px;margin:0 0 8px;font-weight:900;}
      .hero p{color:#d5d5d5;max-width:980px;margin:0;font-size:.98rem;line-height:1.55;}
      .scope-grid{display:grid;grid-template-columns:1fr .72fr 1fr;gap:10px;margin:0 0 22px;}
      .scope-card{border:1px solid #e7e7e7;border-radius:16px;padding:16px;background:#fff;min-height:112px;}
      .scope-card.center{background:#fff7ef;border-color:#ffd3ae;}
      .scope-card b{display:block;font-size:.72rem;text-transform:uppercase;letter-spacing:.1em;color:#ff7900;margin-bottom:6px;}
      .scope-card strong{font-size:1.05rem;}
      .scope-card p{font-size:.82rem;color:#6b7280;line-height:1.42;margin:7px 0 0;}
      .section-title{font-size:1.55rem;font-weight:900;letter-spacing:-.035em;margin:0 0 5px;}
      .section-desc{color:#6b7280;font-size:.92rem;margin:0 0 18px;}
      .signal-card,.future-card,.evo-card{border:1px solid #e7e7e7;border-radius:16px;padding:17px 18px;background:#fff;margin-bottom:10px;box-shadow:0 4px 15px rgba(0,0,0,.025);}
      .signal-card:hover,.future-card:hover{border-color:#cfcfcf;}
      .source-label{font-size:.69rem;font-weight:900;text-transform:uppercase;letter-spacing:.085em;color:#6b7280;margin-bottom:6px;}
      .signal-title{font-size:1rem;font-weight:850;line-height:1.3;margin:0 0 8px;}
      .muted{color:#6b7280;font-size:.84rem;line-height:1.45;}
      .pill{display:inline-block;border-radius:999px;padding:4px 9px;margin:2px 4px 2px 0;font-size:.71rem;font-weight:800;background:#f1f1f1;}
      .pill.orange{background:#fff0e2;color:#934500;}
      .orange-line{border-left:5px solid #ff7900;background:#fff7ef;border-radius:10px;padding:13px 15px;margin:10px 0;}
      .future-score{font-weight:900;color:#ff7900;}
      div[data-testid="stMetric"]{border:1px solid #e7e7e7;border-radius:15px;padding:10px 14px;background:#fff;}
      div[data-testid="stMetricValue"]{font-weight:900;letter-spacing:-.035em;}
      .stTabs [data-baseweb="tab-list"]{gap:3px;border-bottom:1px solid #e7e7e7;overflow-x:auto;}
      .stTabs [data-baseweb="tab"]{height:46px;font-size:.87rem;font-weight:850;white-space:nowrap;}
      .stButton>button,.stLinkButton>a{border-radius:10px;font-weight:800;}
      @media(max-width:900px){.scope-grid{grid-template-columns:1fr}.brand-title{font-size:2rem}.hero{padding:24px}}
    </style>
    """,
    unsafe_allow_html=True,
)

@st.cache_data(ttl=1800, show_spinner=False)
def live_scan(max_per_feed: int, include_reddit: bool, include_releases: bool) -> list[dict]:
    return scan_all(
        use_gdelt=False,
        max_per_feed=max_per_feed,
        include_reddit=include_reddit,
        include_releases=include_releases,
    )


def fmt_date(value: str) -> str:
    try:
        return datetime.fromisoformat((value or "").replace("Z", "+00:00")).strftime("%d/%m/%Y")
    except Exception:
        return ""


def clean(value: str) -> str:
    return html.escape(value or "", quote=False)


def paris_stamp(value):
    try:
        dt=datetime.fromisoformat(value.replace("Z","+00:00"))
        if dt.tzinfo is None: dt=dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(ZoneInfo("Europe/Paris")).strftime("%d/%m/%Y à %H:%M")
    except (ValueError,TypeError,AttributeError):
        return "Non renseignée"

@st.cache_data(show_spinner=False)
def article_language(title,summary):
    try:
        return {"fr":"FR","en":"EN"}.get(detect(title+" "+summary[:500]),"Autre")
    except Exception:
        return "Non déterminée"

def render_feed(rows: list[dict], translate: bool = False, limit: int = 15, key: str = "feed") -> None:
    kinds={"Sites & blogs":"official-watch","Tous":"","Forums Reddit":"reddit","GitHub Releases":"github-release"}
    col1,col2,col3=st.columns([1,1,1.3])
    kind=col1.selectbox("Type de source",list(kinds),key=key+"_kind")
    language=col2.selectbox("Langue originale",["Toutes","FR","EN","Autre","Non déterminée"],key=key+"_lang")
    eligible=[i for i in rows if not kinds[kind] or i.get("source_type")==kinds[kind]]
    sources=sorted({i.get("watch") or i.get("source") or "Source" for i in eligible})
    source=col3.selectbox("Source",["Toutes"]+sources,key=key+"_source")
    query=st.text_input("Rechercher un sujet ou un outil",placeholder="GA4, Figma, Contentsquare…",key=key+"_query").casefold()
    filtered=[]
    for item in eligible:
        name=item.get("watch") or item.get("source") or "Source"
        if source!="Toutes" and source!=name: continue
        title=item.get("title") or "Sans titre"
        summary=item.get("summary") or ""
        if query and query not in (title+" "+summary+" "+name).casefold(): continue
        lang=article_language(title,summary)
        if language!="Toutes" and language!=lang: continue
        filtered.append((item,lang,name))
    filtered.sort(key=lambda row:row[0].get("published_at") or "",reverse=True)
    st.caption(f"{len(filtered)} publications · plus récentes en premier")
    if not filtered:
        st.info("Aucune publication pour ces filtres. Consulte la page Sources pour connaître les éventuelles erreurs de collecte.")
        return
    total_pages=(len(filtered)+limit-1)//limit
    page=st.selectbox("Page",list(range(1,total_pages+1)),key=key+"_page") if total_pages>1 else 1
    for idx,(item,lang,name) in enumerate(filtered[(page-1)*limit:page*limit]):
        title=item.get("title") or "Sans titre"
        summary=item.get("summary") or ""
        token=hashlib.sha256((title+summary).encode()).hexdigest()[:20]
        widget_key=f"{key}_{page}_{idx}_{token}"
        state_key="fr_"+token
        url=item.get("url") or ""
        with st.container(border=True):
            st.caption(f"{name} · {lang} · {paris_stamp(item.get('published_at'))}")
            translated=st.session_state.get(state_key)
            st.subheader(translated[0] if translated else title,anchor=False)
            if summary: st.write((translated[1] if translated else summary)[:450])
            if translated: st.caption("Traduction automatique · résumé du flux")
            cols=st.columns(3)
            if url.startswith(("https://","http://")):
                cols[0].link_button("Ouvrir l’article source",url,use_container_width=True)
            if lang!="FR":
                if translated:
                    if cols[1].button("Original",key=widget_key+"_original"):
                        del st.session_state[state_key]
                        st.rerun()
                elif cols[1].button("Traduire en français",key=widget_key+"_translate"):
                    try:
                        with st.spinner("Traduction…"):
                            st.session_state[state_key]=(translate_to_french(title),translate_to_french(summary[:450]))
                        st.rerun()
                    except Exception:
                        st.warning("Service indisponible : ouvre le lien de traduction ou utilise la traduction de ton navigateur.")
                if url.startswith(("https://","http://")):
                    # Google News redirects may not work in a translation proxy.
                    if "news.google.com/rss/" in url:
                        cols[2].link_button("Traduire le texte","https://translate.google.com/?"+urlencode({"sl":"auto","tl":"fr","text":title+"\\n"+summary[:450],"op":"translate"}))
                    else:
                        cols[2].link_button("Article en français","https://translate.google.com/translate?"+urlencode({"sl":"auto","tl":"fr","u":url}))
            with st.expander("Détails et référence"):
                st.write("Publication : "+paris_stamp(item.get("published_at")))
                st.write("Source : "+str(item.get("source") or name))
                st.write("Thèmes : "+", ".join(item.get("categories",[])))
                if url.startswith(("https://","http://")): st.code(url,language=None)
                st.caption("Le résumé provient du flux de veille, pas nécessairement du texte intégral de l’article.")

def skill_options() -> list[str]:
    return sorted({skill for values in SKILL_VOCAB.values() for skill in values}, key=str.lower)


def evolution_table(lane: str, items: list[dict]) -> pd.DataFrame:
    rows = profession_evolution(items, lane)
    return pd.DataFrame(
        [
            {
                "Mutation": row["topic"],
                "Signal": row["status"],
                "Score Radar": row["score"],
                "30 jours": row["recent"],
                "vs période précédente": row["delta"],
                "Horizon": row["horizon"],
            }
            for row in rows
        ]
    )


stored,news_origin=snapshot("news.json",{"items":[],"generated_at":None})
items=[i for i in stored.get("items",[]) if i.get("lane") in LANES]
history,history_origin=snapshot("history.json",[])
min_score=1
translate_default=False
cross_items=[i for i in items if i.get("lane")=="Convergence" or len(set(i.get("categories",[])) & set(LANES))>=2]
with st.sidebar:
    logo=Path(__file__).resolve().parent/"assets"/"ace_logo.svg"
    st.markdown('<img alt="ACE by Orange Business" style="width:100%;height:auto;max-width:290px;display:block;margin:0 0 16px" src="data:image/svg+xml;base64,'+base64.b64encode(logo.read_bytes()).decode()+'">',unsafe_allow_html=True)
    st.markdown("## RadarV369")
    st.caption("Veille & Upskilling · V9.4")
    page=st.radio("Navigation",["Vue d’ensemble","Jobs & Concurrents","Compétences demandées","Benchmark concurrence","369 Market Intelligence","Digest Teams / email","Web Analytics","UX / UI","CRO & Convergence","Formations","Évolution métiers","Trends","Sources & mises à jour","À propos du Radar"],label_visibility="collapsed")
    st.divider()
    if st.button("Actualiser les données",use_container_width=True):
        snapshot.clear()
        st.rerun()
    st.link_button("Collectes automatiques", "https://github.com/Badrben16/analytics-ux-radar/actions")
    st.caption("V9.4 · données actualisées au rechargement, cache 5 min.")
if page=="Vue d’ensemble":
    from overview import render_overview
    job_data,job_origin=snapshot("jobs.json",{"jobs":[],"sources":[],"generated_at":None})
    render_overview(stored,job_data,history,news_origin,job_origin,history_origin)
elif page=="369 Market Intelligence":
    from intelligence_ui import render_intelligence
    from market_history import EMPTY
    job_data,_=snapshot("jobs.json",{"jobs":[],"sources":[],"generated_at":None})
    ledger,ledger_origin=snapshot("market_history.json",EMPTY)
    render_intelligence(job_data,ledger,history,ledger_origin)
elif page=="Compétences demandées":
    from skill_demand_ui import render_skill_demand
    from market_history import EMPTY
    job_data,job_origin=snapshot("jobs.json",{"jobs":[],"sources":[],"generated_at":None})
    ledger,_=snapshot("market_history.json",EMPTY)
    render_skill_demand(job_data,ledger,job_origin)
elif page=="Benchmark concurrence":
    from benchmark import render_benchmark
    job_data,_=snapshot("jobs.json",{"jobs":[],"sources":[],"generated_at":None})
    render_benchmark(job_data)
elif page=="Digest Teams / email":
    from digest import make_digest
    job_data,_=snapshot("jobs.json",{"jobs":[],"sources":[],"generated_at":None})
    digest_text=make_digest(stored,job_data)
    st.title("Digest Teams / email")
    st.caption("Prévisualisation du briefing. Livraison automatique désactivée par défaut ; configuration via GitHub Actions.")
    st.download_button("Télécharger le digest",digest_text,file_name="radar369-digest.md",mime="text/markdown")
    st.markdown(digest_text)
elif page=="Jobs & Concurrents":
    from jobs_ui import render_jobs
    render_jobs()
elif page=="À propos du Radar":
    st.title("À propos du Radar")
    st.subheader("Suivre comment UX/UI et Web Analytics évoluent — et où les deux métiers se rejoignent")
    st.write("RadarV369 observe les sources professionnelles mondiales, détecte les mutations de compétences et relie UX, Analytics, IA, expérimentation et mesure d’expérience. GEO / AI Search est intégré au Web Analytics.")
    for title,body in [
        ("01 · Web Analytics","Measurement, GA4, Product Analytics, data quality, IA agentique, GEO / AI Search et nouveaux parcours humains + agents."),
        ("02 · UX / UI","Recherche utilisateur, Product Design, Figma, accessibilité, design assisté par IA et interaction humain–IA."),
        ("Zone commune · Convergence","Experience Analytics, CRO, expérimentation, voix du client, friction, personnalisation et boucle insight → design → test → mesure.")]:
        with st.container(border=True):
            st.subheader(title)
            st.write(body)
    st.subheader("De la veille à la formation")
    st.write("Les offres publiques et articles métiers alimentent le radar des compétences. Les offres associées permettent de vérifier chaque signal ; les parcours de formation proposent des ressources pour réduire les écarts.")
    st.caption("Les offres et sources surveillées ne représentent pas tout le marché. Les compétences sont détectées par mots-clés.")
elif page=="Web Analytics":
    st.markdown("<div class='kicker'>Métier 01</div>", unsafe_allow_html=True)
    st.markdown("<div class='section-title'>Web Analytics</div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='section-desc'>Measurement, Product Analytics, qualité des données, IA/agents, AI Search/GEO et mesure des nouveaux parcours.</div>",
        unsafe_allow_html=True,
    )
    st.caption("Collecte : "+paris_stamp(stored.get("generated_at"))+" · "+news_origin)
    render_feed([i for i in items if i.get("lane")=="Web Analytics"], translate_default, key="analytics")

elif page=="UX / UI":
    st.markdown("<div class='kicker'>Métier 02</div>", unsafe_allow_html=True)
    st.markdown("<div class='section-title'>UX / UI</div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='section-desc'>Research, design, accessibilité, Figma, AI-assisted design, Human–AI Interaction et nouvelles interfaces.</div>",
        unsafe_allow_html=True,
    )
    st.caption("Collecte : "+paris_stamp(stored.get("generated_at"))+" · "+news_origin)
    render_feed([i for i in items if i.get("lane")=="UX / UI"], translate_default, key="ux")

elif page=="CRO & Convergence":
    st.markdown("<div class='kicker'>Zone commune</div>", unsafe_allow_html=True)
    st.markdown("<div class='section-title'>UX × Web Analytics</div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='section-desc'>Là où les deux métiers se croisent : Experience Analytics, friction, VoC, CRO, expérimentation, personnalisation et décision produit.</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        """<div class="orange-line"><b>Modèle de convergence RadarV369</b><br>
        Signal quantitatif → compréhension de la friction → hypothèse UX → prototype/variante → expérimentation → mesure → apprentissage.</div>""",
        unsafe_allow_html=True,
    )
    conv_rows = [i for i in cross_items if i.get("score", 0) >= min_score]
    conv_rows = sorted(conv_rows, key=lambda x: (x.get("score", 0), x.get("published_at", "")), reverse=True)
    render_feed(conv_rows, translate_default, key="cro")

elif page=="Évolution métiers":
    st.markdown("<div class='kicker'>Métier intelligence</div>", unsafe_allow_html=True)
    st.markdown("<div class='section-title'>Suivi de l’évolution des deux métiers</div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='section-desc'>Le score Radar compare les signaux récents aux semaines précédentes dans le corpus métier. Ce n’est pas un score Google Trends.</div>",
        unsafe_allow_html=True,
    )

    for lane in LANES:
        st.markdown(f"### {lane}")
        rows = profession_evolution(items, lane)
        if rows:
            df = evolution_table(lane, items)
            st.dataframe(df, hide_index=True, use_container_width=True)
            top_rows = rows[:3]
            cols = st.columns(len(top_rows))
            for idx, row in enumerate(top_rows):
                with cols[idx]:
                    st.markdown(
                        f"""
                        <div class="evo-card">
                          <div class="source-label">{clean(row['status'])} · {clean(row['horizon'])}</div>
                          <div class="signal-title">{clean(row['topic'])}</div>
                          <div class="future-score">Radar {row['score']}/100</div>
                          <div class="muted" style="margin-top:7px">{clean(row['why'])}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    st.link_button("Voir dans Google Trends Monde", row["google_trends_url"], use_container_width=True)
        else:
            st.info("Lance un scan pour alimenter le suivi.")

    if history:
        st.markdown("### Historique du radar")
        hist_rows = []
        for snap in history:
            row = {"Date": snap.get("date")}
            for lane in LANES:
                row[lane] = snap.get("lanes", {}).get(lane, {}).get("count", 0)
            hist_rows.append(row)
        hist_df = pd.DataFrame(hist_rows)
        if not hist_df.empty:
            st.line_chart(hist_df.set_index("Date"))

elif page=="Trends":
    from trends_history_ui import render_historical_trends
    render_historical_trends()
    st.divider()
    st.markdown("<div class='kicker'>Worldwide · métier uniquement</div>", unsafe_allow_html=True)
    st.markdown("<div class='section-title'>Google Trends Monde — UX/UI, Web Analytics et Convergence</div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='section-desc'>Aucun Trending Now grand public. En complément de la comparaison historique depuis 2017, ces paniers comparent des thèmes structurants sur 5 ans, à l’échelle mondiale.</div>",
        unsafe_allow_html=True,
    )

    for lane in LANES:
        terms = WORLD_TREND_BASKETS[lane]
        st.markdown(f"### {lane}")
        st.write(" · ".join(f"**{term}**" for term in terms))
        st.link_button(
            f"Comparer ces 5 termes dans Google Trends Monde",
            google_trends_compare_url(terms),
            use_container_width=True,
        )

        momentum = topic_momentum(items, 12, lane=lane) if items else []
        if momentum:
            df = pd.DataFrame(momentum[:10])[["term", "mentions", "momentum"]]
            df.columns = ["Sujet détecté", "Mentions", "Momentum Radar"]
            st.dataframe(df, hide_index=True, use_container_width=True)
            cols = st.columns(5)
            for idx, row in enumerate(momentum[:5]):
                with cols[idx]:
                    st.link_button(
                        row["term"][:28],
                        google_trends_explore_url(row["term"]),
                        use_container_width=True,
                    )
        st.divider()

    st.caption(
        "Google Trends mesure l’intérêt de recherche mondial. Le Momentum Radar mesure la présence récente du sujet dans les sources professionnelles surveillées : les deux signaux sont complémentaires."
    )

elif page=="Formations":
    st.markdown("<div class='kicker'>Future skills</div>", unsafe_allow_html=True)
    st.markdown("<div class='section-title'>Skills & formations récentes / futures</div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='section-desc'>Priorité aux transformations 2026–2029 et aux ressources officielles : IA, agents, Human–AI Interaction, experimentation et mesure d’expérience.</div>",
        unsafe_allow_html=True,
    )

    selected_lane = st.selectbox("Domaine", ["Tous"] + LANES, index=0)
    modules = modules_for_lane(selected_lane)
    for module in modules:
        stars = "★" * int(module.get("future_score", 0))
        st.markdown(
            f"""
            <div class="future-card">
              <div class="source-label">{clean(module['lane'])} · {clean(module['level'])} · {clean(module['horizon'])}</div>
              <div class="signal-title">{clean(module['skill'])}</div>
              <div class="future-score">{stars}</div>
              <div class="muted" style="margin-top:7px"><b>Pourquoi maintenant :</b> {clean(module['why'])}</div>
              <div class="muted" style="margin-top:7px"><b>Mini-projet :</b> {clean(module['project'])}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        resource_cols = st.columns(min(3, max(1, len(module["resources"]))))
        for idx, (label, url) in enumerate(module["resources"]):
            with resource_cols[idx % len(resource_cols)]:
                st.link_button(label, url, use_container_width=True)

    st.markdown("### Gap de compétences du squad / profil")
    current_skills = st.multiselect(
        "Compétences déjà maîtrisées",
        skill_options(),
        default=[],
        placeholder="GA4, Figma, Contentsquare, SQL, UX Research...",
    )
    gaps = user_skill_gaps(items, current_skills, 15) if items else []
    if gaps:
        gap_df = pd.DataFrame(gaps).rename(columns={"skill": "Compétence", "mentions": "Signaux", "family": "Famille"})
        st.dataframe(gap_df, hide_index=True, use_container_width=True)

elif page=="Sources & mises à jour":
    st.markdown("<div class='kicker'>Transparence</div>", unsafe_allow_html=True)
    st.markdown("<div class='section-title'>Sources surveillées</div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='section-desc'>Curated-first : blogs officiels, Google News ultra ciblé, Reddit métier et GitHub Releases. Pas de GDELT ni de Trending Now généraliste.</div>",
        unsafe_allow_html=True,
    )

    for lane in LANES:
        st.markdown(f"### {lane}")
        st.write(" · ".join(w["name"] for w in SOURCE_WATCHES.get(lane, [])))

    st.markdown("### Dernière collecte et dernières publications")
    st.caption(news_origin)
    st.caption("Date du snapshot commun : "+paris_stamp(stored.get("generated_at"))+" (Paris). La dernière publication ne prouve pas que toutes les sources ont répondu.")
    source_rows=[]
    for kind,label in [("official-watch","Sites & blogs"),("reddit","Forums Reddit"),("github-release","GitHub Releases")]:
        subset=[i for i in items if i.get("source_type")==kind]
        last=max((i.get("published_at") or "" for i in subset),default="")
        health=stored.get("source_status",{}).get(kind,{})
        source_rows.append({"Type":label,"Publications":len(subset),"Dernière réponse OK (Paris)":paris_stamp(health.get("last_success")),"Sources OK":health.get("ok"),"Erreurs":health.get("errors"),"Plus récente (Paris)":paris_stamp(last)})
    st.dataframe(pd.DataFrame(source_rows),hide_index=True)
    st.markdown("### Reddit métier")
    st.write(" · ".join(row["name"] for row in REDDIT_FEEDS))

    st.markdown("### GitHub Releases")
    st.write(" · ".join(row["name"] for row in GITHUB_RELEASE_WATCHES))

    st.markdown("### LinkedIn Watch")
    st.caption("Pas de scraping : liens de recherche ciblés uniquement.")
    cols = st.columns(4)
    for idx, term in enumerate(LINKEDIN_WATCH_TERMS):
        with cols[idx % 4]:
            st.link_button(term, linkedin_search_url(term), use_container_width=True)

