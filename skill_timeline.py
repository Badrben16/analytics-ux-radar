"""Curated historical landmarks, not a reconstruction of vacancy or adoption rates."""
from dataclasses import dataclass

YEARS = tuple(range(2017, 2027))
WEB = "Web Analyst"
UX = "UX/UI Designer"
ROLES = (WEB, UX)
STAGES = {
    "Socle attesté": "Socle",
    "Émergence / lancement": "Nouveau",
    "Adoption documentée": "Adoption",
    "Transformation": "Mutation",
    "Norme / réglementation": "Norme",
}

# Dates are dates of evidence, not necessarily the invention of a skill.
# For a pre-2017 baseline, the year is 2017 but the source is explicitly dated earlier.
@dataclass(frozen=True)
class Source:
    title: str
    date: str
    kind: str
    url: str

SOURCES = {
    "job15": Source("Clémentine — offre Web Analyst", "04/11/2015", "Offre d'emploi française (exemple)", "https://www.clementine.jobs/blog/offres-emploi/web-analyst-hf/"),
    "opt17": Source("Google — Optimize accessible gratuitement", "30/03/2017", "Annonce éditeur", "https://blog.google/products/marketingplatform/analytics/this-is-not-a-test-google-optimize-now-free-for-everyone/"),
    "gmp18": Source("Google — lancement Google Marketing Platform", "27/06/2018", "Annonce éditeur", "https://blog.google/products/marketingplatform/360/introducing-google-marketing-platform/"),
    "rgpd18": Source("CNIL — entrée en application du RGPD", "25/05/2018 (date d’application)", "Autorité publique", "https://www.cnil.fr/fr/les-formalites-prealables-accomplies-aupres-de-la-cnil-avant-le-25-mai-2018"),
    "app19": Source("Google — mesure unifiée App + Web", "31/07/2019", "Annonce éditeur", "https://blog.google/products/marketingplatform/analytics/new-way-unify-app-and-website-measurement-google-analytics/"),
    "ga20": Source("Google — lancement GA4", "14/10/2020", "Annonce éditeur", "https://blog.google/products/marketingplatform/analytics/new_google_analytics/"),
    "sst20": Source("Google — Server-side tagging", "13/08/2020", "Annonce éditeur", "https://blog.google/products/marketingplatform/360/improve-performance-and-security-server-side-tagging/"),
    "cnil20": Source("CNIL — lignes directrices cookies et traceurs", "17/09/2020", "Autorité publique", "https://www.cnil.fr/sites/default/files/atoms/files/lignes_directrices_de_la_cnil_sur_les_cookies_et_autres_traceurs.pdf"),
    "study22": Source("Trakken — Digital Analytics & Marketing Trend Study 2022", "2022 (comparaison 2021–2022)", "Enquête d’entreprises (intentions déclarées)", "https://www.analytics-trends.de/data/trakken_trendstudy2022_en.pdf#page=28"),
    "poll23": Source("MarTech — sondage de préparation à GA4", "30/06/2023", "Sondage lecteurs (environ 400 réponses)", "https://martech.org/most-of-you-have-google-analytics-4-set-up-but-are-still-learning-how-to-use-it/"),
    "piano21": Source("Piano — rapprochement avec AT Internet", "01/03/2021", "Annonce éditeur", "https://resources.piano.io/resources/at-internet-joins-piano/"),
    "looker22": Source("Google Cloud — notes de version Data Studio 2022", "11/10/2022", "Notes de version", "https://docs.cloud.google.com/data-studio/release-notes-2022"),
    "chat22": Source("OpenAI — lancement ChatGPT", "30/11/2022", "Annonce éditeur", "https://openai.com/index/chatgpt/"),
    "ua23": Source("Google — calendrier de fin d'Universal Analytics", "01/07/2023 (arrêt du traitement standard)", "Documentation éditeur", "https://support.google.com/firebase/answer/9167112?hl=en"),
    "opt23": Source("Google — fermeture d'Optimize", "30/09/2023", "Documentation éditeur", "https://support.google.com/analytics/answer/12979939?hl=en-GB"),
    "bq23": Source("Google — mise à jour GA4 360 et export BigQuery", "19/10/2023 (annonce)", "Annonce éditeur", "https://blog.google/products/ads-commerce/google-analytics-360-ga4-update/"),
    "ua24": Source("Google — questions sur la migration et l’arrêt UA", "01/07/2024 (fin d’accès)", "Documentation éditeur", "https://support.google.com/analytics/answer/14196937?hl=en"),
    "ga24": Source("Google — nouvelles capacités GA4", "26/06/2024", "Annonce éditeur", "https://blog.google/products/marketingplatform/analytics/four-ways-google-analytics-delivers-actionable-insights-for-your-business/"),
    "ai24": Source("Google — AI Overviews", "14/05/2024", "Annonce éditeur", "https://blog.google/products-and-platforms/products/search/generative-ai-google-search-may-2024/"),
    "mcp24": Source("Anthropic — Model Context Protocol", "25/11/2024", "Annonce éditeur", "https://www.anthropic.com/news/model-context-protocol"),
    "search25": Source("Google — AI Mode et recherche multimodale", "20/05/2025", "Annonce éditeur", "https://blog.google/products-and-platforms/products/search/google-search-ai-mode-update/"),
    "advisor25": Source("Google — annonce Analytics Advisor", "12/11/2025", "Annonce éditeur", "https://blog.google/products/ads-commerce/ads-advisor-and-analytics-advisor/"),
    "ga26": Source("Google Analytics — notes de version 2026", "10/12/2026 (rapport IA Search)", "Notes de version", "https://support.google.com/analytics/answer/9164320?hl=en"),
    "advisor26": Source("Google — Ask Advisor en bêta", "08/12/2026", "Annonce éditeur", "https://blog.google/products/marketingplatform/analytics/end-of-year-analytics/"),
    "ds26": Source("Google Cloud — retour du nom Data Studio", "04/2026", "Documentation éditeur", "https://docs.cloud.google.com/data-studio/welcome?hl=fr"),
    "ux17": Source("NN/g — UX Research Cheat Sheet", "12/02/2017", "Guide de pratique", "https://www.nngroup.com/articles/ux-research-cheat-sheet/"),
    "test17": Source("NN/g — scénarios de tests d'utilisabilité", "17/09/2017", "Guide de pratique", "https://www.nngroup.com/articles/ux-research-goals-to-scenarios/"),
    "fig17": Source("Figma — design systems et collaboration", "2017", "Annonce / article éditeur", "https://www.figma.com/blog/introducing-designsystems-com/"),
    "fig18": Source("Figma — rétrospective des fonctionnalités 2018", "2018", "Annonce / article éditeur", "https://www.figma.com/blog/figma-year-in-review-2018/"),
    "wcag": Source("W3C — historique des versions WCAG", "2008–2026", "Norme internationale", "https://www.w3.org/WAI/standards-guidelines/wcag/fr"),
    "fig19": Source("Figma — Auto Layout", "12/2019", "Annonce éditeur", "https://www.figma.com/blog/announcing-auto-layout/"),
    "eaa": Source("UE — directive 2019/882", "17/04/2019 ; application à partir du 28/06/2025", "Texte réglementaire UE", "https://eur-lex.europa.eu/legal-content/FR/TXT/?uri=CELEX%3A32019L0882"),
    "remote20": Source("NN/g — tests à distance en 2020", "12/04/2020", "Guide / observation de pratique", "https://www.nngroup.com/articles/moderated-remote-usability-test-why/"),
    "figjam21": Source("Figma — lancement FigJam", "21/04/2021", "Annonce éditeur", "https://www.figma.com/blog/introducing-figjam/"),
    "branch21": Source("Figma — branching en bêta", "27/04/2021", "Annonce éditeur", "https://www.figma.com/blog/introducing-branching-space-to-iterate-and-explore-freely/"),
    "ops22": Source("State of DesignOps 2022", "2022", "Enquête (444 répondants, 45 pays)", "https://designops.report/"),
    "config23": Source("Figma — Config 2023 : variables, prototypes, Dev Mode", "2023", "Annonce éditeur", "https://www.figma.com/blog/config-2023-recap/"),
    "dev23": Source("Figma — introduction Dev Mode", "2023", "Annonce éditeur", "https://www.figma.com/blog/introducing-dev-mode/"),
    "figai24": Source("Figma — First Draft", "2024", "Annonce éditeur", "https://www.figma.com/blog/figma-ai-first-draft/"),
    "survey24": Source("UX Tools — Design Tools Survey 2024", "2024 (année de l’enquête)", "Enquête professionnelle", "https://www.uxtools.co/survey/design-tools-awards/overview"),
    "make25": Source("Figma — lancement Figma Make", "07/05/2025", "Annonce éditeur", "https://www.figma.com/blog/introducing-figma-make/"),
    "searchux25": Source("Google — conception de l'interface AI Mode", "05/06/2025", "Retour d'expérience éditeur", "https://blog.google/products-and-platforms/products/search/ai-mode-development/"),
    "survey26": Source("UX Tools — State of Prototyping, Spring 2026", "03–04/2026", "Enquête (1 478 répondants, échantillon volontaire)", "https://www.uxtools.co/survey/2026/state-of-prototyping"),
    "fig26": Source("Figma — notes de version du 10/12/2026", "10/12/2026", "Notes de version", "https://www.figma.com/fr-fr/release-notes/"),
    "wcag26": Source("W3C — traductions françaises autorisées de WCAG 2.1 / 2.2", "22/09/2026", "Norme / traduction", "https://www.w3.org/WAI/news/2026-09-22/wcag-french/"),
}

# Skill names are stable row keys; recommendations are editorial (not measurements).
SKILLS = {
    WEB: {
        "Mesure d’audience & GA": "GA4, événements, conversions et cohérence des KPI.",
        "Tracking / TMS / plan de marquage": "GTM / Tealium, data layer, QA, client-side et server-side.",
        "Reporting & datavisualisation": "Data Studio / Looker, restitution actionnable et qualité des indicateurs.",
        "SQL & data warehouse": "SQL, BigQuery, jointures, contrôles et modèles de données.",
        "CRO & A/B testing": "Hypothèses, design expérimental, AB Tasty / Kameleoon et décision.",
        "Consentement & privacy": "CMP (Didomi / équivalent), gouvernance, collecte minimisée et conformité.",
        "Product & Experience Analytics": "Funnels web/app, parcours, feedback et signaux de friction.",
        "IA & automatisation": "Interroger, automatiser et vérifier les résultats d'agents ; garder une validation humaine.",
        "AI Search / GEO": "Mesure des parcours et de la visibilité depuis les moteurs IA.",
    },
    UX: {
        "UX Research & tests utilisateurs": "Recherche qualitative, tests modérés et synthèse de besoins.",
        "UI Design & Figma": "Figma, UI responsive, composition et cohérence visuelle.",
        "Prototypage & interaction": "Prototypes interactifs, scénarios, validation avec de vrais utilisateurs.",
        "Design systems & DesignOps": "Composants, tokens, gouvernance et partage des bibliothèques.",
        "Collaboration / ateliers": "Ateliers, co-conception, découverte et décisions avec produit / dev.",
        "Accessibilité & inclusion": "WCAG / RGAA selon le contexte, tests clavier et technologies d’assistance.",
        "Design-to-dev / handoff": "Dev Mode, spécifications, variables, échanges avec les développeurs.",
        "CRO & UX data-driven": "Lire parcours et funnels, tester hypothèses, associer qualitatif et quantitatif.",
        "IA & Human–AI Interaction": "Prototypage prompt-to-app, interfaces agentiques, validation de l’IA.",
    },
}

@dataclass(frozen=True)
class Event:
    role: str
    skill: str
    year: int
    stage: str
    label: str
    fact: str
    source_id: str

S, N, A, T, R = STAGES.keys()
EVENTS = []

def _add(role, skill, *landmarks):
    EVENTS.extend(Event(role, skill, *landmark) for landmark in landmarks)

_add(WEB, "Mesure d’audience & GA",
     (2017,S,"Web Analytics","Une offre française de 2015 atteste déjà le métier, la mesure et l’analyse des usages. Ce repère de départ ne date pas la naissance du métier.","job15"),
     (2018,T,"GMP","Google regroupe ses solutions publicitaires et Analytics 360 dans Google Marketing Platform.","gmp18"),
     (2019,N,"App + Web","Google propose une propriété réunissant mesures application et site.","app19"),
     (2020,T,"GA4","Google annonce GA4 et développe une mesure centrée sur les événements et les parcours multi-plateformes.","ga20"),
     (2023,T,"Fin UA standard","Les propriétés Universal Analytics standard cessent de traiter les nouvelles données à partir du 1er juillet.","ua23"),
     (2023,A,"GA4 (sondage)","Le sondage MarTech (environ 400 réponses) indique que près d’un quart des répondants utilisent déjà GA4 et plus de la moitié l’ont installé mais apprennent encore à l’utiliser. Sondage volontaire, pas taux mondial.","poll23"),
     (2024,T,"Fin UA 360","Google met fin à l’accès aux propriétés Universal Analytics, y compris 360, à partir de juillet.","ua24"))
_add(WEB, "Tracking / TMS / plan de marquage",
     (2017,S,"Tag management","Un plan de marquage et Tag Commander figurent déjà dans l’offre française de 2015.","job15"),
     (2020,N,"Server-side GTM","Google présente le tagging côté serveur, une nouvelle architecture pour gérer la transmission des données.","sst20"),
     (2021,T,"Server-side : intentions","Dans la comparaison 2021–2022 publiée par Trakken, 55 % des entreprises interrogées en 2021 envisageaient des modifications de tracking server-side. Il s’agit d’intentions, pas d’implémentations.","study22"),
     (2022,T,"Server-side : intentions","Dans l’enquête Trakken 2022, 69 % des entreprises interrogées prévoient des changements server-side, contre 55 % en 2021 ; mesure d’intention uniquement.","study22"),
     (2023,T,"Migration events","La fin du traitement UA standard impose aux utilisateurs concernés de revoir leur collecte s’ils migrent vers GA4.","ua23"))
_add(WEB, "Reporting & datavisualisation",
     (2017,S,"Dashboards / KPI","L’offre de 2015 mentionne les rapports, tableaux de bord et analyse de performance.","job15"),
     (2022,T,"Looker Studio","Google unifie sa gamme BI sous Looker et renomme Data Studio.","looker22"),
     (2024,T,"Insights IA","Google annonce des fonctions d’insights générés par IA dans GA4.","ga24"),
     (2026,T,"Data Studio","Google indique que Looker Studio reprend le nom Data Studio en avril ; il s’agit d’un changement de produit, non d’une nouvelle compétence.","ds26"))
_add(WEB, "SQL & data warehouse",
     (2017,S,"SQL","SQL figure déjà dans l’offre française publiée en 2015.","job15"),
     (2020,T,"GA4 360 / BigQuery","Google annonce une bêta de GA4 360 qui prévoit notamment des intégrations BigQuery.","ga20"),
     (2023,T,"Export BigQuery 360","Google annonce des améliorations prévues de l’export BigQuery pour GA4 360.","bq23"))
_add(WEB, "CRO & A/B testing",
     (2017,T,"Optimize gratuit","L’A/B testing est déjà attesté dans l’offre de 2015 ; la version gratuite d’Optimize sort de bêta en 2017.","opt17"),
     (2023,T,"Fin Optimize","Google arrête Optimize et cite des intégrations avec AB Tasty, Optimizely et VWO.","opt23"))
_add(WEB, "Consentement & privacy",
     (2018,R,"RGPD","Le RGPD devient applicable dans l’UE en mai 2018.","rgpd18"),
     (2020,R,"Cookies / CNIL","La CNIL adopte de nouvelles lignes directrices sur les cookies et autres traceurs.","cnil20"),
     (2024,T,"Mesure privacy-first","Google annonce des évolutions de mesure GA4 tenant compte de la confidentialité.","ga24"))
_add(WEB, "Product & Experience Analytics",
     (2017,S,"Analyse parcours","Une offre Web Analyst de 2015 atteste déjà l’analyse des comportements et de la performance.","job15"),
     (2019,T,"Parcours web + app","La propriété App + Web vise à réunir l’analyse des parcours multi-plateformes.","app19"),
     (2021,T,"AT Internet + Piano","Piano annonce le rapprochement avec AT Internet, reliant analytics et orchestration de l’expérience client.","piano21"),
     (2024,T,"Full-funnel","Google annonce des améliorations de mesure multi-canal et du funnel dans GA4.","ga24"))
_add(WEB, "IA & automatisation",
     (2020,T,"Insights prédictifs","Google annonce que GA4 utilise notamment le machine learning pour les insights et certaines prédictions.","ga20"),
     (2022,N,"ChatGPT","Lancement public de ChatGPT : jalon de l’écosystème IA, pas preuve d’adoption par les analystes.","chat22"),
     (2024,N,"MCP","Anthropic introduit un protocole ouvert pour connecter des applications IA à des sources et outils.","mcp24"),
     (2025,N,"Analytics Advisor","Google annonce un assistant agentique Analytics Advisor, initialement pour les comptes en anglais.","advisor25"),
     (2026,T,"Ask Advisor bêta","Google présente Ask Advisor en bêta pour les propriétés en anglais, avec des questions d’analyse conversationnelle.","advisor26"))
_add(WEB, "AI Search / GEO",
     (2024,N,"AI Overviews","Google annonce AI Overviews dans la recherche ; cela ouvre de nouveaux enjeux de mesure, sans établir l’apparition du GEO à cette date.","ai24"),
     (2025,T,"AI Mode","Google élargit ses expériences de recherche par IA et annonce AI Mode aux États-Unis.","search25"),
     (2026,T,"Rapport Search IA","Google annonce un rapport de performance des fonctionnalités génératives de Search dans GA4 avec Search Console connectée ; disponibilité selon propriété.","ga26"))

_add(UX, "UX Research & tests utilisateurs",
     (2017,S,"Research / tests","NN/g documente les méthodes de recherche et les scénarios de tests d’utilisabilité.","test17"),
     (2020,A,"Tests à distance","NN/g observe le recours de nombreuses équipes aux tests à distance dans le contexte sanitaire. Observation qualitative, sans taux global.","remote20"))
_add(UX, "UI Design & Figma",
     (2017,S,"Figma collaboratif","Figma, lancé publiquement en 2016, documente ses bibliothèques et la collaboration autour des systèmes de design en 2017.","fig17"),
     (2019,T,"Auto Layout","Auto Layout facilite la composition dynamique des interfaces.","fig19"),
     (2024,A,"Figma (enquête)","Dans l’enquête UX Tools 2024, Figma est utilisé par 82,3 % des répondants de la catégorie UI Design. Résultat de l’échantillon, non part de marché mondiale.","survey24"))
_add(UX, "Prototypage & interaction",
     (2017,S,"Prototypage","NN/g répertorie les méthodes de recherche et d’évaluation utilisées pendant le cycle de design.","ux17"),
     (2018,T,"Interactions Figma","Figma ajoute des options de défilement, transitions et interactions de prototype.","fig18"),
     (2023,T,"Prototypes avancés","Figma annonce des variables et des capacités de prototypage plus avancées.","config23"),
     (2025,T,"Make / prompt-to-app","Figma Make ouvre la création et l’itération de prototypes par prompt et code.","make25"),
     (2026,A,"Prototypage + IA","Dans l’enquête UX Tools Spring 2026 (1 478 designers et builders), 71,1 % déclarent avoir ajouté des outils IA à leur workflow ou avoir placé l’IA au centre depuis fin 2025. Échantillon volontaire, non représentatif du marché.","survey26"))
_add(UX, "Design systems & DesignOps",
     (2017,S,"Bibliothèques","Figma parle de design systems et de bibliothèques d’équipe en 2017.","fig17"),
     (2021,T,"Branching","Figma annonce le branching en bêta pour mieux gérer les modifications partagées.","branch21"),
     (2022,A,"DesignOps (enquête)","L’enquête State of DesignOps décrit les responsabilités et outils de 444 personnes dans 45 pays.","ops22"),
     (2023,T,"Variables","Les variables Figma renforcent la gestion des valeurs réutilisables dans les composants et thèmes.","config23"))
_add(UX, "Collaboration / ateliers",
     (2017,S,"Recherche en équipe","NN/g décrit différentes activités permettant d’aligner le développement produit sur les besoins des utilisateurs.","ux17"),
     (2021,N,"FigJam","Figma lance un tableau blanc en ligne pour l’idéation collective.","figjam21"))
_add(UX, "Accessibilité & inclusion",
     (2017,S,"WCAG 2.0","WCAG 2.0 est une recommandation W3C depuis 2008 : socle préexistant à 2017.","wcag"),
     (2018,R,"WCAG 2.1","Publication de la recommandation WCAG 2.1.","wcag"),
     (2019,R,"Directive UE","L’UE adopte la directive sur les exigences d’accessibilité de certains produits et services.","eaa"),
     (2023,R,"WCAG 2.2","Le W3C publie WCAG 2.2.","wcag"),
     (2025,R,"Application EAA","Application des mesures nationales de transposition à partir du 28 juin pour les produits et services concernés, sous réserve des exceptions et transitions.","eaa"),
     (2026,T,"WCAG FR mises à jour","Le W3C annonce la mise à jour des traductions françaises autorisées de WCAG 2.1 et 2.2.","wcag26"))
_add(UX, "Design-to-dev / handoff",
     (2018,T,"Handoff + prototype","La rétrospective Figma 2018 décrit le handoff développeur et l’enrichissement des prototypes dans l’outil.","fig18"),
     (2023,N,"Dev Mode","Figma annonce Dev Mode, destiné à faciliter la collaboration entre design et développement.","dev23"),
     (2025,T,"Design + code","Figma Make propose un autre pont entre design, code et prototypes.","make25"),
     (2026,T,"MCP / agents","Figma annonce la création et la modification de prototypes via son protocole MCP et des agents externes.","fig26"))
_add(UX, "CRO & UX data-driven",
     (2017,T,"A/B accessible","La disponibilité gratuite d’Optimize élargit l’accès à l’expérimentation numérique ; ce jalon outil est commun à l’UX et à l’analytics.","opt17"),
     (2021,T,"Experience Analytics","Le rapprochement Piano–AT Internet illustre le lien entre analyse de parcours et expérience client.","piano21"),
     (2023,T,"Intégrations A/B","L’arrêt d’Optimize et les intégrations tierces citées par Google marquent une évolution des outils d’expérimentation.","opt23"))
_add(UX, "IA & Human–AI Interaction",
     (2022,N,"ChatGPT","ChatGPT rend accessible une interface de conversation générative ; repère de l’écosystème, pas date de naissance du design humain–IA.","chat22"),
     (2024,N,"First Draft","Figma présente First Draft, un outil de génération de premières pistes de design.","figai24"),
     (2025,T,"Concevoir AI Mode","Google décrit la conception d’une interface de recherche conversationnelle et ses nouveaux usages.","searchux25"),
     (2026,T,"Agent Figma + MCP","Figma annonce des fonctions de prototypage par agent sur le canvas et par agents externes.","fig26"))

EVENTS = tuple(EVENTS)

def selected_events(role, stages=None, skills=None):
    if role not in ROLES:
        raise ValueError(f"Unknown role: {role}")
    return sorted((e for e in EVENTS if e.role == role
                   and (stages is None or e.stage in stages)
                   and (skills is None or e.skill in skills)),
                  key=lambda e: (e.year, e.skill))


def matrix_rows(role, stages=None, skills=None):
    """One qualitative cell per skill and year. Blank means no selected landmark."""
    events = selected_events(role, stages, skills)
    rows = []
    for skill in SKILLS[role]:
        if skills is not None and skill not in skills:
            continue
        row = {"Compétence": skill}
        for year in YEARS:
            values = [f"{STAGES[e.stage]} · {e.label}" for e in events if e.skill == skill and e.year == year]
            row[str(year)] = " / ".join(values) if values else "—"
        rows.append(row)
    return rows


def evidence_rows(events):
    result = []
    for e in events:
        source = SOURCES[e.source_id]
        result.append({"Année": e.year, "Compétence": e.skill, "Type": e.stage,
                       "Jalon": e.label, "Fait documenté": e.fact,
                       "Source": source.title, "Date de la source / du jalon": source.date,
                       "Nature de la source": source.kind, "Lien": source.url})
    return result
