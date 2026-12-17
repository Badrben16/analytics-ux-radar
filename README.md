# RadarV369

**ACE by Orange Business · UX, Analytics, GEO & Skills Intelligence Platform**

RadarV369 est une plateforme de veille métier conçue pour un squad **UX + Analytics**.

> Les usages changent → les technologies accélèrent → les métiers évoluent → les frontières se rapprochent → le squad s’adapte.

## Ce que fait la V8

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
