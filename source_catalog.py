from __future__ import annotations

from urllib.parse import quote_plus

GOOGLE_NEWS_BASE = "https://news.google.com/rss/search?q={query}&hl=en-US&gl=US&ceid=US:en"

# RadarV369 follows only two professions and the space where they overlap:
# 1) Web Analytics
# 2) UX / UI
# 3) Convergence UX × Analytics
#
# GEO / AI Search is deliberately treated as an evolution of Web Analytics,
# not as a standalone profession lane.
SOURCE_WATCHES = {
    "Web Analytics": [
        {"name": "Google Analytics", "query": "site:blog.google/products/marketingplatform Google Analytics GA4 measurement", "brand": "google analytics"},
        {"name": "Google Analytics Help", "query": "site:support.google.com/analytics GA4 measurement analytics", "brand": "google analytics"},
        {"name": "Contentsquare", "query": "site:contentsquare.com/blog OR site:contentsquare.com/fr-fr/blog", "brand": "contentsquare"},
        {"name": "Air360", "query": "site:air360.io", "brand": "air360"},
        {"name": "Amplitude", "query": "site:amplitude.com/blog product analytics agent analytics AI analytics", "brand": "amplitude"},
        {"name": "Mixpanel", "query": "site:mixpanel.com/blog", "brand": "mixpanel"},
        {"name": "Tealium", "query": "site:tealium.com/blog analytics measurement server-side tagging", "brand": "tealium"},
        {"name": "Adobe Analytics", "query": "site:experienceleague.adobe.com Adobe Analytics customer journey analytics AI", "brand": "adobe analytics"},
        {"name": "Piano Analytics", "query": "site:piano.io analytics product analytics measurement", "brand": "piano"},
        {"name": "Matomo", "query": "site:matomo.org/blog analytics privacy measurement", "brand": "matomo"},
        {"name": "Google Search Central", "query": "site:developers.google.com/search/blog AI Overviews AI Mode Search Console trends", "brand": "google search"},
        {"name": "Google Search", "query": "site:blog.google/products/search AI Overviews AI Mode search", "brand": "google"},
        {"name": "OpenAI Search", "query": "site:openai.com ChatGPT Search citations publishers search", "brand": "openai"},
        {"name": "Perplexity", "query": "site:perplexity.ai/hub/blog search citations publishers", "brand": "perplexity"},
        {"name": "Ahrefs AI Search", "query": "site:ahrefs.com/blog AI search GEO LLM citations analytics", "brand": "ahrefs"},
        {"name": "Semrush AI Search", "query": "site:semrush.com/blog AI search generative engine optimization analytics", "brand": "semrush"},
    ],
    "UX / UI": [
        {"name": "Figma", "query": "site:figma.com/blog", "brand": "figma"},
        {"name": "Figma Research", "query": "site:figma.com/reports designer AI UX 2026", "brand": "figma"},
        {"name": "Nielsen Norman Group", "query": "site:nngroup.com/articles AI UX research usability interaction design", "brand": "nielsen norman"},
        {"name": "Baymard", "query": "site:baymard.com/blog UX usability ecommerce research", "brand": "baymard"},
        {"name": "Smashing Magazine", "query": "site:smashingmagazine.com UX design AI accessibility design systems", "brand": "smashing magazine"},
        {"name": "W3C WAI", "query": "site:w3.org/WAI accessibility WCAG UX emerging technology", "brand": "w3c"},
        {"name": "Deque", "query": "site:deque.com/blog accessibility AI UX axe", "brand": "deque"},
    ],
    "Convergence": [
        {"name": "Contentsquare Experience", "query": "site:contentsquare.com experience analytics AI human agent journeys experimentation", "brand": "contentsquare"},
        {"name": "Kameleoon", "query": "site:kameleoon.com/blog AI experimentation CRO prompt based experimentation", "brand": "kameleoon"},
        {"name": "AB Tasty", "query": "site:abtasty.com/blog AI experimentation CRO personalization UX analytics", "brand": "ab tasty"},
        {"name": "Optimizely", "query": "site:optimizely.com experimentation personalization analytics UX AI", "brand": "optimizely"},
        {"name": "Qualtrics", "query": "site:qualtrics.com/blog digital experience customer feedback AI UX analytics", "brand": "qualtrics"},
        {"name": "GrowthBook", "query": "site:growthbook.io/blog experimentation product analytics AI", "brand": "growthbook"},
        {"name": "PostHog", "query": "site:posthog.com/blog product analytics experimentation session replay AI", "brand": "posthog"},
    ],
}

REDDIT_FEEDS = [
    {"name": "r/webanalytics", "url": "https://www.reddit.com/r/webanalytics/new/.rss", "lane": "Web Analytics"},
    {"name": "r/analytics", "url": "https://www.reddit.com/r/analytics/new/.rss", "lane": "Web Analytics"},
    {"name": "r/TechSEO", "url": "https://www.reddit.com/r/TechSEO/new/.rss", "lane": "Web Analytics"},
    {"name": "r/UXDesign", "url": "https://www.reddit.com/r/UXDesign/new/.rss", "lane": "UX / UI"},
    {"name": "r/userexperience", "url": "https://www.reddit.com/r/userexperience/new/.rss", "lane": "UX / UI"},
    {"name": "r/ProductManagement", "url": "https://www.reddit.com/r/ProductManagement/new/.rss", "lane": "Convergence"},
]

GITHUB_RELEASE_WATCHES = [
    {"repo": "matomo-org/matomo", "name": "Matomo", "lane": "Web Analytics"},
    {"repo": "PostHog/posthog", "name": "PostHog", "lane": "Web Analytics"},
    {"repo": "GoogleChrome/web-vitals", "name": "web-vitals", "lane": "UX / UI"},
    {"repo": "GoogleChrome/lighthouse", "name": "Lighthouse", "lane": "UX / UI"},
    {"repo": "dequelabs/axe-core", "name": "axe-core", "lane": "UX / UI"},
    {"repo": "growthbook/growthbook", "name": "GrowthBook", "lane": "Convergence"},
]

LINKEDIN_WATCH_TERMS = [
    "Web Analytics AI", "Product Analytics", "Agent Analytics", "GA4", "Contentsquare",
    "AI Search Analytics", "GEO Analytics", "UX Research AI", "Figma AI", "AI UX",
    "Design Systems AI", "Experimentation AI", "CRO", "Experience Analytics",
]

LANE_TERMS = {
    "Web Analytics": [
        "web analytics", "digital analytics", "product analytics", "ga4", "google analytics",
        "contentsquare", "air360", "amplitude", "mixpanel", "tealium", "piano analytics",
        "adobe analytics", "matomo", "posthog", "bigquery", "sql", "tracking", "tagging",
        "datalayer", "data layer", "measurement", "funnel", "cohort", "retention", "activation",
        "session replay", "heatmap", "data quality", "attribution", "analytics data",
        "measurement plan", "server-side tagging", "privacy", "consent mode",
        "agent analytics", "analytics agent", "analytics copilot", "conversational analytics",
        "generative engine optimization", "llmo", "aeo", "ai search", "ai overviews",
        "ai overview", "ai mode", "chatgpt search", "perplexity", "llm citations",
        "ai citations", "answer engine optimization", "generative search", "ai referrals",
        "ai traffic", "search console", "zero-click", "zero click", "ai visibility",
        "human and agent journeys", "agent journeys",
    ],
    "UX / UI": [
        "ux research", "user research", "user experience", "ux design", "ui design",
        "product design", "figma", "usability", "prototype", "prototyping", "wireframe",
        "design system", "accessibility", "accessibilite", "wcag", "rgaa", "journey map",
        "service design", "interaction design", "user testing", "usability testing",
        "design research", "web vitals", "lighthouse", "axe-core", "ai ux",
        "ai design", "ai prototyping", "multimodal", "conversational interface",
        "conversational ux", "agentic ux", "adaptive interface", "human ai interaction",
        "design to code", "code to canvas",
    ],
    "Convergence": [
        "cro", "conversion rate optimization", "conversion optimisation", "a/b testing",
        "ab testing", "experimentation", "kameleoon", "ab tasty", "optimizely", "growthbook",
        "personalization", "personnalisation", "customer journey", "digital experience",
        "experience analytics", "friction", "conversion", "ux analytics", "behavior analytics",
        "behaviour analytics", "qualtrics", "voice of customer", "customer feedback", "nps",
        "continuous discovery", "hypothesis", "causal inference", "decisioning",
        "prompt based experimentation", "ai experimentation", "experience optimization",
        "human and agent experience",
    ],
}

# Editorial implications for the observed topics, never measured adoption.
def _topic(title, terms, why, horizon="Aujourd’hui"):
    return {"topic": title, "terms": terms.split("|"), "why": why, "horizon": horizon}


EVOLUTION_TOPICS = {
    "Web Analytics": [
        _topic("Mesure et collecte web", "ga4|google analytics|analytics 4|tracking|tagging|gtm|measurement protocol|tealium|matomo|adobe analytics|piano analytics|plan de marquage",
               "Comparer les événements reçus aux actions réelles, en particulier lors des changements de domaine."),
        _topic("Recherche IA et visibilité", "ai search|generative engine optimization|ai referrals|llm citations|ai overview|ai overviews|chatgpt search|ai mode|generative ai performance|recherche générative",
               "Isoler les visites issues des moteurs IA et suivre les conversions de ce canal."),
        _topic("Analyse assistée par IA", "agent analytics|analytics agent|analytics copilot|conversational analytics|analytics advisor|ai analytics|assistant analytics",
               "Tester les réponses d’un assistant sur des indicateurs dont le calcul est connu."),
        _topic("Parcours humains et agents", "human and agent journeys|agent journeys|human and agent experience|agent traffic",
               "Séparer les visites humaines du trafic automatisé avant d’interpréter un taux de conversion."),
        _topic("Qualité et confidentialité", "server-side tagging|consent mode|privacy|data quality|consentement|qualité des données|gdpr|rgpd",
               "Vérifier les événements après acceptation, refus et retrait du consentement."),
        _topic("Analyse produit", "product analytics|retention|activation|cohort|cohorts|feature adoption|rétention|analyse produit",
               "Suivre les utilisateurs de la première activation jusqu’au retour sur le produit."),
    ],
    "UX / UI": [
        _topic("Figma et prototypage", "figma|prototype|prototypes|prototyping|prototypage|design to code|code to canvas",
               "Tester le parcours sur un prototype, puis vérifier sa cohérence avec les composants livrés."),
        _topic("Design assisté par IA", "ai design|ai prototyping|figma agent|figma make|ai-assisted design|design with ai|design assisté",
               "Comparer les variantes générées avec les besoins exprimés pendant les tests."),
        _topic("Interaction avec les assistants", "human ai interaction|human-ai interaction|ai ux|conversational ux|conversational interface|chatgpt|agentic ux|adaptive interface|multimodal",
               "Prévoir comment corriger une réponse et reprendre la main après une erreur de l’assistant."),
        _topic("Accessibilité", "accessibility|accessible|accessibilité|wcag|rgaa|axe-core",
               "Intégrer un test au clavier et une vérification des contrastes dès la maquette."),
        _topic("Recherche utilisateur", "ux research|user research|design research|usability|user testing|tests utilisateurs|recherche utilisateur",
               "Relier les observations en entretien aux difficultés constatées sur le parcours."),
        _topic("Systèmes de design", "design system|design systems|design tokens|component library",
               "Vérifier que les composants réutilisables couvrent les erreurs et les états vides."),
    ],
    "Convergence": [
        _topic("Analyse des parcours", "experience analytics|ux analytics|session replay|friction|heatmap|frictions",
               "Rapprocher un abandon mesuré des difficultés observées pendant les tests."),
        _topic("Expérimentation", "experimentation|a/b testing|ab testing|a/b test|expérimentation|guardrail metrics|experiments",
               "Définir un critère de réussite et un indicateur à protéger avant chaque test."),
        _topic("Conversion et personnalisation", "cro|conversion|personalization|decisioning|continuous discovery|personnalisation",
               "Confronter chaque variante à un objectif mesurable sur le parcours."),
        _topic("Voix du client", "qualtrics|voice of customer|customer feedback|behavior analytics|verbatims",
               "Relier les retours clients aux étapes où le taux d’abandon est élevé."),
        _topic("Expérience et agents IA", "human and agent experience|agent journeys|digital experience|agent performance|agent opportunity|ai teammate",
               "Vérifier si l’assistant résout le problème ou déplace le contact vers un autre canal."),
    ],
}

SKILL_VOCAB = {
    "Web Analytics · Measurement & Data": ["GA4", "Google Analytics", "Adobe Analytics", "Piano Analytics", "SQL", "BigQuery", "Looker", "Looker Studio", "Matomo", "Tealium", "GTM", "Google Tag Manager", "DataLayer", "tracking", "data quality", "attribution", "measurement plan", "server-side tagging", "consent mode"],
    "Web Analytics · Product & AI": ["Amplitude", "Mixpanel", "PostHog", "product analytics", "funnel", "cohort", "retention", "activation", "feature adoption", "Agent Analytics", "AI Search", "GEO", "Generative Engine Optimization", "AI Overviews", "ChatGPT Search", "LLM citations", "AI referrals", "Search Console", "conversational analytics"],
    "UX / UI · Research & Craft": ["Figma", "UX Research", "user research", "usability testing", "wireframe", "prototype", "design system", "accessibility", "RGAA", "WCAG", "service design", "journey map", "interaction design", "product design", "Lighthouse", "web-vitals", "axe-core"],
    "UX / UI · AI & Future Interfaces": ["AI UX", "AI prototyping", "Human-AI Interaction", "conversational UX", "multimodal", "agentic UX", "adaptive interface", "design to code"],
    "Convergence UX × Analytics": ["CRO", "A/B testing", "AB Tasty", "Kameleoon", "Optimizely", "GrowthBook", "Contentsquare", "Air360", "Qualtrics", "NPS", "customer feedback", "session replay", "heatmap", "voice of customer", "friction", "experimentation", "personalization", "causal inference"],
    "Tech transverse": ["Python", "JavaScript", "HTML", "CSS", "API", "AI", "LLM", "GenAI", "automation", "GitHub", "Git", "prompt engineering"],
}


# Professional publishers, both French and English.
SOURCE_WATCHES["Web Analytics"].extend([
    {"name":"Converteo","query":"site:converteo.com analytics OR tracking OR data","brand":"converteo"},
    {"name":"Analytics Mania","query":"site:analyticsmania.com/post/","brand":"analytics mania"},
    {"name":"Simo Ahava","query":"site:simoahava.com analytics OR tagging","brand":"simo ahava"},
    {"name":"MeasureSchool","query":"site:measureschool.com analytics OR tracking","brand":"measureschool"},
    {"name":"Air360 FR","query":"site:air360.io/fr/blog/","brand":"air360"},
    {"name":"Air360 EN","query":"site:air360.io/en/blog/","brand":"air360"},
    {"name":"Contentsquare FR","query":"site:contentsquare.com/fr-fr/blog/","brand":"contentsquare"},
])
SOURCE_WATCHES["UX / UI"].extend([
    {"name":"UX-Republic","query":"site:ux-republic.com UX OR design OR Figma","brand":"ux-republic"},
    {"name":"Usabilis","query":"site:usabilis.com UX OR ergonomie OR design","brand":"usabilis"},
    {"name":"UX Collective","query":"site:uxdesign.cc","brand":"ux collective"},
    {"name":"Design Systems","query":"site:designsystems.com","brand":"design systems"},
])
LANE_TERMS["Web Analytics"].extend(["analyse web","analyse digitale","plan de marquage","qualité des données","mesure d’audience","analyse de parcours"])
LANE_TERMS["UX / UI"].extend(["recherche utilisateur","accessibilité","ergonomie","expérience utilisateur","test utilisateur","prototypage","conception d’interface"])
LANE_TERMS["Convergence"].extend(["expérimentation","optimisation de la conversion","parcours client"])

def source_query_urls() -> list[tuple[str, str, str, str]]:
    rows: list[tuple[str, str, str, str]] = []
    for lane, watches in SOURCE_WATCHES.items():
        for watch in watches:
            query = watch["query"]
            for edition in ("en", "fr"):
                base = GOOGLE_NEWS_BASE if edition == "en" else "https://news.google.com/rss/search?q={query}&hl=fr&gl=FR&ceid=FR:fr"
                rows.append((lane, watch["name"], watch["brand"], base.format(query=quote_plus(query+" when:90d"))))
    return rows


def linkedin_search_url(term: str) -> str:
    return "https://www.linkedin.com/search/results/content/?keywords=" + quote_plus(term)
