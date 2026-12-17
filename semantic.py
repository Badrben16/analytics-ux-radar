"""Explainable bilingual job classification and skill extraction.

Local analysis never calls an external model. The optional generative layer is
separate and cannot modify verified skill statistics.
"""
from __future__ import annotations
import re
import hashlib
import unicodedata
from collections import Counter
from math import sqrt

VERSION = "9.3"
ROLE_PROTOTYPES = {
    "UX / UI / Design": ("design interface expérience utilisateur", "user experience research usability interaction design", "figma wireframe prototype design system accessibilité recherche utilisateur"),
    "Analytics / Tracking": ("web digital product analyst analytics tracking tagging measurement", "mesure audience plan marquage collecte événements analyse parcours", "analytics implementation analytics engineer instrumentation digital performance"),
    "CRO": ("conversion optimisation taux transformation expérience test ab", "conversion rate optimization experimentation testing funnel optimisation"),
    "Product": ("product manager owner discovery roadmap backlog stratégie produit", "product management user stories product discovery"),
    "Data / IA": ("data analyst scientist engineer consultant intelligence artificielle", "business intelligence power bi data warehouse analyse données modélisation", "machine learning artificial intelligence ai engineer data governance"),
    "MarTech / CRM / GEO": ("marketing technology crm customer data platform seo geo", "marketing automation personnalisation campagnes search optimisation référencement"),
}
# New technologies explicitly tracked. Abbreviations with unrelated meanings
# require surrounding context; candidates remain proposals, not inferred skills.
EXTRA_SKILLS = {
    "Google Analytics (version non précisée)": r"\bgoogle analytics\b(?!\s*4)",
    "Data layer": r"data[ -]?layer|couche de donn[ée]es",
    "Plan de marquage": r"plan(?:s)? de (?:marquage|taggage)|tracking plan|tagging plan",
    "Reporting / dashboards": r"\b(?:dashboards?|reporting|tableaux de bord)\b",
    "Analyse de parcours / funnels": r"\bfunnels?\b|analyse (?:des? )?parcours|(?:customer|user) journey analysis",
    "Tag management": r"tag management|gestion des tags|\btag manager\b",
    "Product Analytics": r"product analytics|analytics produit",
    "Tests utilisateurs": r"tests? utilisateurs?|tests? d['’]utilisabilit[ée]|usability testing|user testing",
    "Wireframing": r"wireframes?|wireframing",
    "UI / interaction design": r"interaction design|design d['’]interaction|design d['’]interface|user interface design",
    "UX writing": r"ux writing|content design|r[ée]daction ux",
    "HTML / CSS": r"\bhtml5?\b|\bcss3?\b",
    "Ateliers UX": r"ateliers? (?:de co.conception|ux|design)|design workshops?|co.design workshops?",
    "Personas": r"\bpersonas?\b",
    "Adobe Analytics": r"adobe analytics|omniture",
    "Matomo": r"\bmatomo\b",
    "Piano / AT Internet": r"\bat internet\b|\banalytics suite\b",
    "Commanders Act": r"commanders act|tagcommander",
    "Consent Mode": r"consent mode|mode consentement",
    "Didomi": r"\bdidomi\b",
    "Qualtrics": r"\bqualtrics\b",
    "Salesforce": r"\bsalesforce\b",
    "CDP": r"customer data platform|plateforme de données clients|\bcdp\b",
    "Snowflake": r"\bsnowflake\b", "dbt": r"\bdbt\b",
    "Data governance": r"data governance|gouvernance (?:des données|data)",
    "RAG": r"retrieval.augmented generation|\brag\b(?=.{0,50}(?:llm|ia|ai|retrieval|embedding))|(?:llm|agent|embedding).{0,50}\brag\b",
    "MCP (Model Context Protocol)": r"model context protocol|\bmcp\b(?=.{0,50}(?:llm|ia|ai|agent|protocol))|(?:llm|agent).{0,50}\bmcp\b",
    "LLMOps": r"\bllmops\b|llm ops",
    "Prompt engineering": r"prompt engineering|ingénierie des prompts",
    "Évaluation LLM": r"llm eval(?:uation|s)?|évaluation (?:des )?llm|evaluation of llms",
    "AI Search / LLM visibility": r"ai search|recherche générative|llm visibility|ai overviews|answer engine optimization",
    "Agents IA / orchestration": r"orchestration (?:d['’]agents|agentique)|multi.agent systems|agent orchestration",
    "Observabilité IA": r"ai observability|llm observability|observabilité (?:ia|llm)",
    "Looker Studio": r"looker studio|\bdata studio\b",
    "Qlik": r"\bqlik(?:view| sense)?\b",
    "Tableau": r"\btableau (?:desktop|server|software|prep)\b",
}
STOP = set("de des du la le les un une et en pour dans avec au aux the a an and of for in to with on you your nous vous notre chez sur par experience expérience consultant senior junior h f poste role emploi job".split())


def normalize(text):
    return "".join(c for c in unicodedata.normalize("NFKD", str(text or "").casefold()) if not unicodedata.combining(c))


def tokens(text):
    return [word for word in re.findall(r"[a-z0-9]+", normalize(text)) if len(word) > 1 and word not in STOP]


def vector(text):
    words = tokens(text)
    return Counter(words + [" ".join(words[i:i+2]) for i in range(len(words)-1)])


def similarity(a, b):
    common = a.keys() & b.keys()
    return sum(a[k]*b[k] for k in common)/(sqrt(sum(v*v for v in a.values()))*sqrt(sum(v*v for v in b.values()))) if a and b else 0.0


def role_patterns(title, description, patterns):
    """Title-first classification; ambiguous titles require multiple contextual cues."""
    title = str(title or "")
    description = str(description or "")
    direct = [role for role, pattern in patterns.items() if re.search(pattern,title,re.I)]
    # Only use a description-driven fallback for plausibly relevant, ambiguous
    # titles, not HR/finance/legal/sales admin roles with a stray tool mention.
    ambiguous = bool(re.search(r"digital|data|performance|experience|expérience|consultant|consulting|product|produit|analyst|designer|bi\b|expert|marketing|research", title, re.I))
    unrelated = bool(re.search(r"recrutement|talent acquisition|ressources humaines|human resources|\bhr\b|finance|juridique|legal|accountant|comptable|payroll|office manager",title,re.I))
    tv, dv = vector(title), vector(description[:12000])
    scored=[]
    for role, prototypes in ROLE_PROTOTYPES.items():
        scores=[(similarity(tv,vector(p)),similarity(dv,vector(p))) for p in prototypes]
        score=max((0.7*t+0.3*d for t,d in scores),default=0)
        # Evidence from distinct domain words, not just "data" or "product".
        words=set(tokens(" ".join(prototypes))) & set(tokens(description))
        if role in direct:
            scored.append({"role":role,"score":round(max(score,.75),3),"method":"titre explicite","evidence":sorted(words)[:6]})
        elif ambiguous and not unrelated and len(words)>=3 and score>=.105 and (not direct or score>=.20):
            scored.append({"role":role,"score":round(score,3),"method":"similarité contextuelle","evidence":sorted(words)[:6]})
    return sorted(scored,key=lambda x:(x["score"],x["role"]),reverse=True)


def extract_skills(title, description, patterns):
    combined=(str(title or "")+"\n"+str(description or ""))[:18000]
    result={}
    for skill,pattern in {**patterns,**EXTRA_SKILLS}.items():
        if skill=="GA4":
            pattern=r"\bga4\b|google analytics\s*4\b"
        if skill=="GEO":
            pattern=r"generative engine optimi[sz]ation|\bgeo\b(?=.{0,45}(?:llm|seo|search|recherche))|(?:llm|seo|search).{0,45}\bgeo\b"
        match=re.search(pattern,combined,re.I)
        if match:
            start=max(0,match.start()-16); end=min(len(combined),match.end()+30)
            result[skill]={"skill":skill,"mention":match.group(0)[:80],"excerpt":re.sub(r"\s+"," ",combined[start:end]).strip()[:100]}
    return result


def discover_candidates(text, known):
    """Review candidates only; never included in the quantitative skill ledger."""
    text=str(text or "")
    known_normalized={normalize(x) for x in known}
    results=[]
    # Restrict to explicit competence clauses and capitalized compound terms.
    for m in re.finditer(r"(?:ma[iî]trise de|expérience (?:avec|sur)|experience with|proficiency in|knowledge of)\s+([A-Z][A-Za-z0-9.+#-]*(?:\s+[A-Z][A-Za-z0-9.+#-]*){0,2})",text):
        term=m.group(1).strip()
        if 3<=len(term)<=60 and normalize(term) not in known_normalized and len(results)<8 and term not in results:
            results.append(term)
    return results


def analyze(title, description, roles, skills):
    role=role_patterns(title,description,roles)
    evidence=extract_skills(title,description,skills)
    return {"version":VERSION,"method":"classifieur local contextualisé (prototypes textuels + règles)",
            "role_evidence":role,"skill_evidence":list(evidence.values()),
            "candidate_skills":discover_candidates(description,evidence),
            "fingerprint":hashlib.sha256((str(title)+"\n"+str(description)).encode()).hexdigest()}
