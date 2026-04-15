# Implementation Plan - Studio de fiches PDF premium

Date: 2026-04-15
Source spec: `docs/superpowers/specs/2026-04-15-formation-pdf-studio-design.md`

## Objectif MVP

Livrer une application Django mono-utilisateur qui permet:

- d'importer des formations depuis un Google Sheet
- d'enrichir les fiches via France Compétences
- de générer des brouillons IA
- d'éditer visuellement un master et des fiches
- d'exporter un PDF A4 fidèle à l'aperçu

## Ordre d'exécution

### 1. Bootstrap projet

- initialiser le projet Django
- configurer Tailwind, Alpine.js et HTMX
- préparer SQLite, media, static et settings de base
- ajouter Playwright et l'outillage front minimal

### 2. Modèle de données

- créer les modèles `Formation`, `FormationSourceData`, `FormationOverride`, `MasterTemplate`, `FormationAsset`, `ExportRecord`
- ajouter les champs JSON et statuts nécessaires
- créer un master par défaut à la migration ou via management command

### 3. Ingestion

- implémenter un importeur Google Sheet
- implémenter un fetcher RNCP
- normaliser les données RNCP dans une structure `evaluation_blocks`
- marquer les fiches à vérifier quand les sources changent

### 4. Service IA

- ajouter une interface de service pour la synthèse de blocs
- prévoir un mode stub si la clé IA n'est pas encore configurée
- générer des brouillons séparés des overrides manuels

### 5. Back-office et catalogue

- liste des formations
- actions de synchro
- accès studio fiche
- accès studio master

### 6. Studio visuel

- canevas A4
- composants de blocs standards
- drag/resize
- panneau d'édition de contenu
- upload et remplacement d'image
- persistance des overrides de contenu et de layout

### 7. Master builder

- édition du template global
- propagation contrôlée aux fiches
- protection des overrides locaux

### 8. Export PDF

- rendu HTML imprimable
- export Playwright
- nommage des fichiers et historique d'export

### 9. Tests et finition

- tests modèle / priorité / synchro
- test RNCP
- test export PDF
- test propagation master
- passe visuelle sur une ou deux vraies formations

## Découpage fichier par fichier

### Backend Django

- `manage.py`
- `config/settings.py`
- `config/urls.py`
- `apps/formations/models.py`
- `apps/formations/services/sheet.py`
- `apps/formations/services/rncp.py`
- `apps/formations/services/ai.py`
- `apps/formations/services/export.py`
- `apps/formations/views/catalog.py`
- `apps/formations/views/studio.py`
- `apps/formations/views/master.py`
- `apps/formations/urls.py`

### Front

- `templates/base.html`
- `templates/formations/catalog.html`
- `templates/formations/studio.html`
- `templates/formations/partials/*.html`
- `static/js/studio.js`
- `static/css/app.css`

## Séquence de livraison

### Milestone 1

Projet Django qui démarre avec catalogue vide et modèles migrés.

### Milestone 2

Import Google Sheet + récupération RNCP + données visibles dans le catalogue.

### Milestone 3

Studio fiche fonctionnel avec édition texte, image et layout.

### Milestone 4

Studio master + propagation contrôlée.

### Milestone 5

Export PDF + page 2 structurée + tests du flux principal.

## Risques de build

- accès Google Sheet pas encore finalisé
- structure HTML RNCP variable
- fidélité CSS écran / PDF
- complexité du drag/resize si on dépasse le MVP

## Garde-fous

- démarrer avec import local/fallback si besoin pour ne pas bloquer le reste
- stocker les données brutes RNCP en cache
- utiliser le même template HTML pour aperçu et export
- limiter le set de blocs à la V1
