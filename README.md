# RadarV369

**ACE by Orange Business · UX, Analytics, GEO & Skills Intelligence Platform**

RadarV369 est une plateforme de veille métier conçue pour un squad **UX + Analytics**.

> Les usages changent → les technologies accélèrent → les métiers évoluent → les frontières se rapprochent → le squad s’adapte.

## Radar 369 · V9.6

**369 Market Intelligence** et **Évolution métiers** partagent un filtre métier. Choisir les deux métiers, Web Analytics, UX/UI, CRO ou le profil hybride. Le choix reste actif quand on passe d’une page à l’autre.

- **Profil hybride** retient chaque annonce décrite qui mentionne au moins une compétence de mesure web et une pratique UX/UI. Les deux familles sont explicites dans `career_profiles.py`. Le nombre de recruteurs permet de voir si une combinaison dépend d’une entreprise.
- **Métiers et recrutement** distingue une synthèse éditoriale appuyée par des repères sourcés et les compétences des annonces actuelles. Les pistes de formation sont indicatives.
- **Évolution des offres** montre douze mois de publications conservées. Les offres sans date ou avec un dictionnaire incompatible restent exclues. Une seconde série conserve les effectifs par profil lors de chaque collecte V9.6. Aucun chiffre n’est reconstitué pour les anciens relevés.
- Sur la branche de test, lancer si besoin **Actions → Refresh competitive Jobs Radar → Run workflow** en sélectionnant `radar-v9-market-intelligence`. Le calendrier automatique utilise la branche par défaut. Le bouton d’actualisation de l’application recharge les fichiers disponibles.

## Démarrage dans Codespaces

Depuis le terminal GitHub Codespaces, ouvrir le dépôt, sélectionner la branche de la PR 7, puis lancer le serveur.

```bash
git fetch origin
git switch radar-v9-market-intelligence
bash start.sh
```

Ouvrir le port **8501** dans le navigateur. Si le serveur tourne déjà dans le terminal, le fermer d’abord avec **Ctrl+C**.

- **Vue d’ensemble** présente les résumés Web Analytics et UX/UI sur les 30 jours du relevé. Les chiffres d’emploi viennent des annonces vérifiées depuis moins de 48 heures. Les chiffres globaux incluent tous les métiers suivis.
- **Actualités** regroupe Web Analytics, UX / UI et CRO & Convergence. Les filtres par langue, source et texte restent disponibles.
- **369 Market Intelligence** compare deux métiers, deux recruteurs ou deux périodes de 7, 14, 30 ou 60 jours. L’écart en points est la part du deuxième groupe moins celle du premier. Les deux bases et les fiches sources sont accessibles.
- **Dates de publication** utilise les annonces datées conservées, y compris les annonces closes, analysées avec la version courante du dictionnaire. Par défaut, les employeurs sont présents sur les deux périodes. La sélection des annonces conservées favorise les annonces encore actives.
- **Premières observations** écarte le premier relevé de chaque recruteur et demande trois jours distincts exploitables par entreprise et dix nouvelles annonces par période. La couverture, les hausses et les baisses sont affichées séparément des alertes de progression.
- **Compétences demandées** distingue les mentions, les cooccurrences et les exemples d’usage métier. Les raisons proposées sont éditoriales et les extraits permettent de vérifier chaque annonce.
- **Évolution métiers** compare la part des publications par thème sur deux périodes identiques. Les titres et résumés sont classés par mots-clés. La chronologie documentée 2017–2026 est indépendante des statistiques de recrutement et des recherches Google.

Les périodes se terminent le jour de la dernière collecte correspondante, selon le calendrier UTC. Les résultats décrivent les sources suivies. Les résumés sont calculés localement, sans clé API.

## Fonctionnalités historiques de la V8

### Web Analytics
Veille ciblée sur GA4, Contentsquare, Air360, Amplitude, Mixpanel, Tealium, Adobe Analytics, Piano Analytics, Matomo, Product Analytics, tracking et data quality.

### UX / UI
Veille Figma, UX Research, usability, Product Design, accessibilité, design systems et tests utilisateurs.

### Convergence UX × Analytics
CRO, experimentation, A/B testing, Kameleoon, AB Tasty, Optimizely, Qualtrics, Experience Analytics et Voice of Customer.

### GEO / AI Search
Generative Engine Optimization, AI Overviews, AI Mode, ChatGPT Search, Perplexity, citations LLM, AI referrals et visibilité de marque dans les moteurs génératifs.

### Tendances
- momentum des sujets dans les sources surveillées ;
- Google Trends séparé du scoring métier ;
- historique quotidien jusqu’à 365 snapshots.

### Skills Radar
Détecte les compétences visibles dans la veille et permet de comparer avec les compétences déjà maîtrisées.

### Learning Hub
Parcours courts, ressources officielles et mini-projets autour de GA4, SQL/BigQuery, Contentsquare, CRO, Product Analytics, UX Research, Figma, accessibilité et GEO.

### CV Lab
Compare un CV avec une fiche de poste pour détecter les compétences explicites couvertes, les gaps et les axes de repositionnement.

## Sources

La veille est **curated-first** : pas de recherche web générique.

- blogs et sites officiels / spécialisés ciblés ;
- Google News uniquement avec requêtes `site:` et marque ;
- Reddit sur communautés métier sélectionnées ;
- GitHub Releases sur outils publics suivis ;
- Google Trends ;
- LinkedIn Watch via liens de recherche ciblés, sans scraping.

GDELT n’est plus utilisé car il générait trop de bruit hors sujet.

## Lancer dans GitHub Codespaces

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Ouvrir ensuite le port **8501** proposé par Codespaces.

## Refresh automatique

Le workflow GitHub Actions `.github/workflows/refresh.yml` exécute un refresh quotidien, met à jour :

- `data/news.json`
- `data/history.json`

et conserve l’historique pour suivre l’évolution des sujets et compétences.

## Principes de scoring

La pertinence 1–5 est une aide au tri, pas un score de vérité.

Elle tient compte de :

- présence réelle de termes métier dans le contenu ;
- appartenance à une source professionnelle surveillée ;
- convergence avec plusieurs domaines ;
- nature de la source (curated watch, Reddit métier, GitHub Release).

## Roadmap

- [x] Flux séparés Web Analytics / UX / Convergence / GEO
- [x] Sources curated-first
- [x] Reddit ciblé
- [x] GitHub Releases
- [x] Google Trends
- [x] Skills Radar
- [x] Learning Hub
- [x] CV Lab
- [x] Jobs Radar avec statistiques de compétences demandées
- [ ] Connecteur LinkedIn officiel si accès Community Management approuvé
- [x] Digest exportable + livraison Teams / email configurable (désactivée par défaut)
- [x] Benchmark concurrence (offres et compétences, couverture explicite)


## V8 — Intelligence décisionnelle

- **Vue d’ensemble** : indicateurs de freshness, offres vérifiées selon les critères du radar, compétences demandées versus mentions dans la veille et évolution des snapshots.
- **Benchmark** : volume d’offres actives observées par entreprise, matrice des compétences (part des offres), bases et couverture visibles. Les concurrents non collectés apparaissent comme inconnus, jamais comme zéro offre.
- **Digest** : prévisualisation et téléchargement dans l’application ; génération en ligne de commande et livraison facultative Teams/email.

### Qualité et périmètre

Les offres vérifiées sont celles déclarées actives dans un snapshot de moins de 48 heures pour une entreprise dont la dernière collecte a réussi. Ce n’est pas une vérification individuelle en temps réel. Les offres précédemment actives d’une source en erreur restent dans l’historique mais sont exclues des statistiques vérifiées. Les compétences sont des mentions détectées, pas des niveaux de maîtrise ni une représentativité du marché. Les tendances de veille dépendent du périmètre et de la disponibilité des sources.

Les snapshots sont écrits atomiquement et validés lors de la synchronisation GitHub. Les offres d’une source échouée restent inchangées. Les données existantes et l’historique restent compatibles.

### Digest et configuration

```bash
python -m scripts.digest
```

Le fichier `radar369-digest.md` est généré sans envoi. Le workflow `Radar 369 weekly digest` génère un artefact le lundi à 07:30 UTC (08:30 ou 09:30 à Paris). L'envoi n'est activé que si la variable GitHub Actions `RADAR_DIGEST_ENABLED` vaut `true`, à définir **après** validation des destinataires et des autorisations Orange Business.

Pour Teams, configurer un workflow autorisé capable de recevoir un webhook Adaptive Card et enregistrer son URL dans le secret `RADAR_TEAMS_WEBHOOK`. Pour email (SMTP STARTTLS), configurer les secrets `RADAR_SMTP_HOST`, `RADAR_SMTP_FROM`, `RADAR_SMTP_TO` (destinataires séparés par des virgules), `RADAR_SMTP_USER` et `RADAR_SMTP_PASSWORD` si authentification. La variable facultative `RADAR_SMTP_PORT` utilise 587 par défaut. Ne pas inscrire d'URL privée, de mot de passe ou de destinataire dans le code ou les issues d'un dépôt public. L'envoi réel dépend du fournisseur, des droits et de sa configuration.

### Vérification

```bash
python -m unittest discover -s tests -p 'test_*.py'
python -m streamlit run app.py
```

Les tests couvrent les pages, les historiques des offres, les erreurs de source, les dates de snapshots, l'écriture atomique et les dénominateurs des statistiques.

## V9 — Market Intelligence

### Sources et qualité
- Hub’Sales : [page carrière officielle](https://www.hubsales.fr/carriere), fiches référencées (publication parfois ancienne). **Jamais classées comme offres actives vérifiées** ; désactiver le filtre « offres vérifiées uniquement » pour les voir dans Jobs Radar.
- UX-Republic : [département carrière Smile](https://jobs.smile.eu/departments/ux-republic), récupération des fiches JobPosting ; zéro seulement si la page indique explicitement l'absence d'offres.
- Ekimetrics : [offres Lever](https://jobs.lever.co/ekimetrics/).
- Sia (France) : [SmartRecruiters](https://jobs.smartrecruiters.com/Sia), filtre pays France ; ce périmètre ne désigne pas uniquement la division Experience.
- Elevate et Equancy : liens officiels en surveillance ; leurs pages ne donnent pas un inventaire exploitable de postes de manière directe. Pas de scraping LinkedIn.
- Les sources en erreur et les annonces historiques sont visibles sans être assimilées à zéro. Les recruteurs peuvent avoir des périmètres géographiques différents : le benchmark reste descriptif.

### Analyse contextualisée
La collecte utilise un classifieur bilingue transparent à prototypes et similarité de texte, combiné à des règles et à des extraits de preuve. Le score n'est pas une probabilité ni un modèle validé statistiquement. GA4 est distingué des anciennes mentions de Google Analytics, et certains acronymes exigent un contexte. Les notions émergentes (RAG, MCP, LLMOps, agents IA, AI Search, Consent Mode…) figurent au dictionnaire ; les termes nouveaux sont des candidats à examiner.

Un enrichissement **IA générative optionnel** produit une synthèse et des suggestions assorties d'extraits textuels. Par défaut aucune requête facturable. Pour l'activer, définir en variables GitHub Actions `RADAR_AI_ENABLED=true`, `RADAR_AI_MODEL` (modèle autorisé prenant en charge les sorties structurées), `RADAR_AI_MAX_JOBS` (5 par défaut, plafond 20 par exécution) et le secret `OPENAI_API_KEY` ; obtenir préalablement les autorisations relatives à la transmission de textes publics à l'API. Les textes sont traités comme données, aucun plugin ni outil externe n'est donné au modèle. Une erreur conserve l'analyse locale ; les suggestions génératives ne modifient jamais automatiquement les statistiques.

### Archive durable et émergence
`data/market_history.json` est une archive versionnée des observations journalières par source. La première ligne est une **base de référence issue du snapshot du 16 décembre 2026** ; elle ne constitue pas un historique V9 rétroactif. Les collectes suivantes alimentent les comptes, les compétences et les nouvelles offres uniques. La première collecte réussie de chaque nouvelle source est exclue des nouvelles offres (effet de stock initial). Les réexécutions du même jour ne doublent pas les nouvelles offres. Le dashboard compare deux fenêtres de durée égale en retenant les mêmes sociétés avec au moins 3 journées réussies par fenêtre et 10 nouvelles offres décrites par fenêtre. Signal descriptif : au moins 3 mentions récentes et +5 points de part. Aucune conclusion si l'historique est insuffisant.
  
Dans **369 Market Intelligence**, préparer l'export SQLite normalisé (tables collectes, entreprises par jour, compétences par jour, nouvelles offres, offres, preuves et historique de veille). La base est reconstruite depuis les archives JSON ; pas de binaire commité ni de serveur SQL à administrer. Tester l'intégrité avec `PRAGMA integrity_check`. Le catalogue de postes existants et l’historique de veille sont conservés sans reconstitution fictive des dates antérieures.

```bash
python -m unittest discover -s tests -p 'test_*.py'
python -m scripts.validate_sources
```

Le test public en lecture seule rapporte individuellement les sources accessibles, les indisponibilités et les nombres de fiches détectées (pas de fausses confirmations d'activité).

### V9.1 — Tendances historiques et benchmark lisible

Dans **Trends**, la comparaison officielle Google Trends des groupes de termes Web Analyst / Digital Analyst / Analyste Web et UX Designer / UI Designer / UX UI Designer couvre le 1er janvier 2017 jusqu'au jour courant (France par défaut, monde en option). Utiliser le lien direct puis télécharger **un seul CSV contenant les deux séries** ; le déposer dans Radar pour afficher une courbe native et l'exporter. Aucun appel Google externe automatique ni série fictive. L'indice 0–100 mesure l'intérêt de recherche relatif, pas les recrutements ni les effectifs. Les valeurs censurées (< 1) restent identifiées et ne sont pas imputées.

Dans **Benchmark concurrence**, le périmètre par défaut est Web Analytics + UX/UI ; l'ensemble des métiers reste disponible. L'offre est dédupliquée puis chaque compétence est comptée une fois au maximum par offre. Nombre d'offres distinctes, base et part sont affichés séparément. Exemple : 120 offres sur 250 = 48 %. Un nombre d'offres peut dépasser 100 ; une part est bornée à 100 %. Les cellules de la matrice affichent n/N et le pourcentage, avec une carte de chaleur sur la même échelle 0–100. Les compétences ne sont pas mutuellement exclusives et leur somme peut dépasser 100 %.

### V9.2 — Compétences 2017–2026

Nouvelle page **Compétences 2017–2026**, distincte de Trends et du Benchmark :
deux matrices métier (Web Analyst / UX/UI Designer), 10 colonnes annuelles,
jalons qualitatifs colorés, filtres, fiches de preuves et exports CSV.
La base éditoriale versionnée dans `skill_timeline.py` relie chaque fait à
une référence datée : documentation éditeur, enquête, guide, offre ou norme.
Elle couvre les compétences déjà attestées à l'origine de la période, les
lancements, les usages observés et les évolutions, sans interpoler de chiffres.
« — » signifie qu'aucun jalon n'a été sélectionné, pas que la compétence était
absente. Les axes d'upskilling 2026 sont des recommandations éditoriales et non
des fréquences issues des offres. La base doit être enrichie avec des sources
datées ; elle n'est pas alimentée automatiquement par les collectes.

### V9.3 — Compétences demandées par les recruteurs

Remplace la chronologie comme vue principale. Sélectionner Web Analyst ou UX/UI
Designer, avec option métiers proches ; filtrer les recruteurs et consulter
les offres à l'origine de chaque compétence. Les parts sont calculées sur
les offres distinctes actives vérifiées avec description exploitable, et non
sur les fiches sans description. Google Analytics constitue une famille
d'outils distincte des affirmations sur la version GA4. Les termes candidats
restent séparés des compétences validées par règles. La vue évolution utilise
les nouvelles offres réellement observées de recruteurs comparables. Le tableau
2017–2026 n'affiche des valeurs que pour les années où une offre conservée
possède une vraie date de publication et une description. Il n'est pas une
archive représentative des annonces historiques. Les jalons d'outils restent
un contexte optionnel et ne déterminent plus les signaux de recrutement.

### V9.4 — Vue d’ensemble filtrable et couverture des compétences

- Filtrer tous les indicateurs, graphiques et la synthèse de la vue d'ensemble
  par Web Analytics ou UX/UI. L'historique utilise les décomptes de la catégorie
  principale ; les jours non détaillés n'y deviennent pas des zéros.
- La carte de chaleur des compétences compare les mentions dans les
  descriptions réellement disponibles pour chaque recruteur (n/base et %).
  Les entreprises dont les annonces manquent de descriptions restent visibles
  en gris ; la couverture distingue absence d'offre et échec de collecte.
- Les profils proches sont inclus par défaut, avec possibilité de revenir au
  métier ciblé. Un consultant analytics générique n'est reconnu comme cœur
  Web Analytics que s'il présente plusieurs mentions de la pile spécialisée.
- Sources publiques supplémentaires : Niji, Cosmo5/Labelium, CITECH, Coface,
  Inetum, EcoVadis, Contentsquare, Equativ. Les sources SmartRecruiters
  ciblées utilisent les requêtes publiques par intitulé ; toutes les pages
  sont parcourues et les offres dédupliquées. Aucune disponibilité n'est présumée.
- La branche Radar dispose de sa propre collecte au changement du collecteur
  (et via workflow manuel). Les snapshots vérifiés de la branche et de main
  sont comparés aux copies locales ; une collecte enrichie fraîche est préférée
  à un ancien flux V8. Les actualités restent synchronisées depuis main.
