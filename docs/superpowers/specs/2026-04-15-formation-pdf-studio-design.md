# Design Spec - Studio de fiches PDF premium

Date: 2026-04-15
Statut: valide en atelier de conception
Périmètre: MVP livrable en 3 jours

## 1. Objectif

Construire une application web interne, mono-utilisateur, qui permet de transformer automatiquement un Google Sheet de formations en fiches PDF premium, synthétiques et facilement corrigeables à la main.

L'application doit:

- importer les données du Google Sheet
- enrichir les fiches depuis France Compétences via `https://www.francecompetences.fr/recherche/rncp/<numero>`
- proposer des reformulations et synthèses IA
- permettre d'éditer le master global utilisé par toutes les fiches
- offrir un studio visuel pour corriger les contenus, masquer des blocs, déplacer/redimensionner les éléments et gérer les images
- exporter un PDF propre et réexportable à volonté

## 2. Contraintes produit

- délai de réalisation maximal: 3 jours
- usage interne, par une seule personne
- priorité à la rapidité d'édition et à la fidélité du rendu PDF
- les corrections manuelles ne doivent jamais être écrasées par une resynchronisation
- l'éditeur doit donner une sensation de liberté visuelle, sans devenir un moteur complet de PAO type Canva/InDesign

## 3. Hors périmètre MVP

- multi-utilisateur
- authentification complexe
- workflow de validation avancé
- versioning complet des layouts
- éditeur de PAO totalement libre
- moteur de templates multi-marques
- automatisation de publication externe

## 4. Résultat attendu

Pour chaque formation, l'application produit une fiche premium au format A4 portrait, avec une base de design commune et des ajustements par fiche.

Le MVP supporte jusqu'à 2 pages par fiche:

- page 1: fiche premium synthétique
- page 2: page complémentaire optionnelle pour les modalités d'évaluation ou les contenus trop denses

## 5. Expérience utilisateur

### 5.1 Catalogue

Vue liste des formations synchronisées avec:

- nom de la formation
- numéro RNCP
- statut: `a_relire`, `enrichie`, `prete`, `exportee`
- date de dernière synchro
- date de dernier export
- accès direct au studio

Actions disponibles:

- synchroniser le Google Sheet
- relancer l'enrichissement RNCP
- relancer les suggestions IA
- ouvrir l'éditeur du master
- dupliquer une fiche
- exporter en PDF

### 5.2 Studio de fiche

Le studio est l'écran principal.

Structure:

- centre: canevas A4 affichant la page en cours
- gauche: navigateur de pages et liste des blocs
- droite: panneau d'édition du bloc ou des données brutes

Modes:

- `mode fiche`: correction d'une formation précise
- `mode master`: modification du template commun appliqué par défaut aux fiches

Capacités du studio:

- déplacer un bloc sur le canevas
- redimensionner un bloc
- masquer/afficher un bloc
- changer l'ordre visuel des blocs
- modifier texte, titre, accent, image, source affichée
- verrouiller un bloc pour le protéger des resynchronisations
- basculer entre données brutes, texte IA et texte manuel

En `mode master`, l'utilisateur peut:

- ajouter ou retirer des blocs standards du template
- déplacer et redimensionner les blocs communs
- modifier les styles communs: couleurs, typo, espacements, accents
- définir les zones réservées aux images et aux encarts
- enregistrer un nouveau master sans écraser les overrides déjà posés sur certaines fiches

### 5.3 Correction rapide

L'utilisateur doit pouvoir corriger:

- une donnée précise
- une reformulation IA
- la visibilité d'un bloc
- une image
- la hiérarchie de l'information

Sans quitter le studio.

### 5.4 Edition du master

Le master est la matrice de base commune à toutes les fiches.

Le MVP doit permettre:

- de modifier visuellement la composition par défaut de la page 1
- de modifier visuellement la composition par défaut de la page 2
- de définir quels blocs sont présents par défaut
- de définir les styles communs
- de republier le master sur les fiches non verrouillées

Règle de propagation:

- un changement de master met à jour les fiches qui n'ont pas d'override local sur les blocs concernés
- une fiche déjà ajustée manuellement conserve ses overrides de contenu et de layout
- l'utilisateur peut forcer une fiche à se réaligner sur le master

## 6. Décisions de design

### 6.1 Niveau de liberté

Le studio est semi-libre:

- blocs déplaçables et redimensionnables librement dans une page A4
- pas de création arbitraire de centaines de blocs ni d'outils de dessin avancés
- nombre de blocs limité à un set standard réutilisable

Cette décision garantit la tenue du délai et la stabilité du PDF.

### 6.2 Modèle éditorial

Le template premium V1 utilise un ensemble de blocs standards:

- hero formation
- accroche courte
- infos clés
- objectifs
- compétences / blocs de compétences
- débouchés
- infos pratiques
- modalités d'évaluation
- image principale
- encart contact / source / mentions

Chaque bloc peut être:

- vide
- alimenté depuis les sources
- enrichi par IA
- surchargé manuellement
- masqué

### 6.3 Nombre de pages

Décision explicite:

- la page 1 porte toujours la version premium synthétique
- la page 2 est optionnelle et réservée aux contenus détaillés
- pas de page 3 ou plus dans le MVP

### 6.4 Construction de la page 2

La page 2 est dédiée en priorité aux modalités d'évaluation.

Décision explicite:

- la page 2 est générée à partir de France Compétences quand un RNCP est disponible
- la structure cible de la page 2 est un ensemble de blocs répétables par bloc de compétence
- chaque bloc de compétence affiche:
  - `bloc de compétence`
  - `modalités`
  - `critères d'évaluation`

Règle de production:

- l'application extrait le maximum d'éléments directement depuis la page RNCP
- si les `critères d'évaluation` ne sont pas clairement structurés dans la source, l'IA propose une reformulation structurée à partir du texte RNCP
- tout contenu IA sur la page 2 reste éditable et identifiable comme proposition
- l'utilisateur peut supprimer, fusionner, réordonner ou réécrire les blocs de compétence avant export

## 7. Sources de données

### 7.1 Google Sheet

Le Google Sheet reste la source principale métier.

Rôle:

- fournir les données initiales de la formation
- alimenter les champs administratifs, commerciaux ou pédagogiques non présents sur RNCP
- servir de base de synchronisation récurrente

Décision explicite concernant les cellules barrées:

- la détection automatique du barré est best-effort seulement
- le barré ne devient pas une règle métier bloquante dans le MVP
- la règle fiable est le masquage manuel champ par champ ou bloc par bloc dans le studio

### 7.2 France Compétences

Pour chaque numéro RNCP, l'application tente une récupération automatique depuis:

`https://www.francecompetences.fr/recherche/rncp/<numero>`

Sections visées en priorité:

- intitulé
- niveau
- code RNCP
- dates de validité
- résumé de la certification
- activités visées
- compétences attestées
- modalités d'évaluation
- blocs de compétences
- critères d'évaluation si explicitement présents
- secteurs d'activité et types d'emplois
- certificateur

Décision technique:

- extraction HTML best-effort à partir de la page publique
- mise en cache locale du HTML brut et des données extraites
- si l'extraction échoue, la fiche reste éditable avec les autres sources
- les données utiles à la page 2 sont normalisées dans une structure intermédiaire de type `evaluation_blocks`

### 7.3 IA

L'IA sert uniquement à proposer des contenus éditoriaux plus lisibles.

Usages autorisés:

- synthèse premium d'un texte administratif
- version courte d'un bloc trop long
- reformulation marketing sobre
- normalisation de listes ou accroches
- structuration de la page 2 en `bloc de compétence / modalités / critères d'évaluation`

Usages interdits dans le MVP:

- publication sans validation humaine
- écrasement automatique des corrections manuelles
- invention silencieuse d'un critère d'évaluation sans marquage comme proposition IA

## 8. Règles de priorité des données

Pour chaque champ ou bloc:

`valeur affichee = override_manuel > version_ia_validee > valeur_extraite > valeur_sheet`

Conséquences:

- une correction manuelle a toujours priorité
- une nouvelle synchronisation n'efface jamais un override manuel
- si une source change, le bloc concerné passe en état `a_verifier`

## 9. Modèle de données

### 9.1 Entités principales

### Formation

- identifiant interne
- nom
- slug
- numero_rncp
- statut
- date_sync_sheet
- date_sync_rncp
- date_export

### FormationSourceData

- formation_id
- sheet_raw JSON
- rncp_raw JSON
- rncp_html_cache TEXT
- ai_drafts JSON

### FormationOverride

- formation_id
- manual_overrides JSON
- layout_overrides JSON
- hidden_fields JSON
- locked_fields JSON

### MasterTemplate

- identifiant interne
- nom
- is_active
- page_definitions JSON
- style_tokens JSON
- created_at
- updated_at

### FormationAsset

- formation_id
- type d'asset
- fichier
- alt
- recadrage éventuel

### ExportRecord

- formation_id
- chemin du PDF
- date_export
- hash de rendu

### 9.2 Système de layout

Le layout est stocké en coordonnées absolues sur page A4 en millimètres:

- page
- x
- y
- width
- height
- z_index

Ce choix garantit:

- cohérence entre aperçu écran et PDF
- persistance simple
- redimensionnement prévisible

Le master fournit le layout par défaut.
Les fiches stockent uniquement les overrides locaux nécessaires.

## 10. Architecture technique

### 10.1 Stack

- Django
- SQLite
- Tailwind CSS
- HTMX
- Alpine.js
- Interact.js pour le drag/resize
- Playwright pour l'export PDF

### 10.2 Pourquoi ce stack

- une seule application
- vitesse de développement maximale
- faible complexité opérationnelle
- interface moderne sans front séparé
- rendu PDF proche du rendu navigateur

### 10.3 Modules applicatifs

### Import Sheet

- synchronisation du Google Sheet
- mapping ligne -> formation
- mise à jour des données métier

### Enrichissement RNCP

- récupération de la page RNCP
- extraction des sections utiles
- mise en cache des données brutes

### Service IA

- génération de synthèses et variantes courtes
- prompts par type de bloc
- stockage des propositions sans publication automatique
- structuration assistée des blocs d'évaluation de la page 2

### Master Builder

- édition du template global
- gestion des styles communs
- publication du master actif
- recalcul des fiches non verrouillées

### Studio

- rendu du canevas
- édition des contenus
- gestion des blocs
- gestion des assets
- bascule fiche/master

### Export

- rendu HTML final
- impression PDF via Playwright
- historisation minimale

### 10.4 Environnement de développement

Décision explicite:

- l'implémentation démarre sous Linux
- recommandation: `WSL2 + Ubuntu` si la machine principale reste sous Windows
- le dépôt et les dépendances doivent vivre côté Linux pour éviter les écarts d'outillage sur Playwright, Python et Node

Windows reste acceptable comme système hôte, mais pas comme environnement principal de dev pour le MVP.

## 11. Rendu PDF

Décision explicite:

- le PDF est généré depuis le même HTML que l'aperçu
- la feuille de style print est intégrée au projet
- l'export cible le format A4 portrait

Règles:

- marges maîtrisées
- polices embarquées
- couleurs cohérentes écran / PDF
- pas de dépendance à un outil bureautique externe
- page 2 rendue depuis la même structure de blocs que le studio, sans recomposition manuelle hors outil

## 12. Gestion des images

Le studio doit permettre:

- upload local
- remplacement
- suppression
- recadrage simple
- choix de l'image principale par fiche

Le MVP n'inclut pas de bibliothèque DAM ni d'édition photo avancée.

## 13. Gestion des erreurs

### Import Sheet

- si une ligne est invalide, la synchronisation continue
- la fiche est marquée `a_verifier`

### RNCP

- si la page ne répond pas ou change de structure, la fiche reste exploitable
- le dernier cache RNCP est conservé
- un message d'erreur ciblé s'affiche dans la fiche
- la page 2 peut rester vide ou partiellement préremplie sans bloquer l'édition

### IA

- si l'IA échoue, aucune donnée existante n'est modifiée
- les blocs restent éditables manuellement

### Export PDF

- en cas d'échec, le rendu HTML reste consultable
- l'historique d'export ne change pas

## 14. Tests

Le MVP doit couvrir au minimum:

- import d'une formation depuis le Google Sheet
- enrichissement RNCP à partir d'un numéro valide
- structuration de la page 2 en blocs `compétence / modalités / critères`
- non-écrasement des overrides manuels après resynchronisation
- édition du master et propagation contrôlée vers une fiche
- déplacement/redimensionnement d'un bloc
- export PDF d'une fiche complète

Approche:

- tests unitaires sur mapping et priorité des données
- tests d'intégration sur synchro + export
- vérification manuelle du rendu sur plusieurs fiches réelles

## 15. Planning de réalisation

### Jour 1

- préparation de l'environnement Linux / WSL
- bootstrap Django
- modèle de données
- import Google Sheet
- récupération RNCP
- stockage brut des sources

### Jour 2

- studio de fiche
- édition du master
- canevas A4
- drag/resize
- édition des champs
- upload image

### Jour 3

- design premium
- synthèses IA
- structuration automatique de la page 2
- export PDF
- corrections de stabilité
- préparation d'un template réutilisable

## 16. Critères d'acceptation

Le MVP est validé si:

- une formation du Google Sheet peut être importée
- son RNCP peut être récupéré à partir du numéro
- la page 2 peut être préconstruite en blocs `bloc de compétence / modalités / critères d'évaluation`
- l'utilisateur peut corriger les données dans le studio
- l'utilisateur peut modifier le master visuellement
- un changement du master peut être propagé sans détruire les overrides locaux
- l'utilisateur peut déplacer et redimensionner les blocs
- l'utilisateur peut ajouter ou remplacer une image
- l'utilisateur peut exporter un PDF A4 propre
- une resynchronisation ne détruit pas les corrections manuelles

## 17. Risques et parades

### Structure instable de France Compétences

Parade:

- extraction best-effort
- cache local
- édition manuelle toujours possible
- page 2 modifiable même si la structuration automatique est incomplète

### Dérive de périmètre vers un vrai Canva

Parade:

- blocs standards
- maximum 2 pages
- pas d'outils de PAO avancés dans le MVP

### Retard sur le PDF

Parade:

- choisir un template premium unique
- utiliser le même HTML pour l'aperçu et l'export

## 18. Décisions finales gelées pour la V1

- application mono-utilisateur
- back-office Django unique
- studio semi-libre sur canevas A4
- 2 pages maximum par fiche
- master global éditable visuellement
- Google Sheet comme source métier principale
- RNCP comme source d'enrichissement externe
- IA comme aide rédactionnelle seulement
- Linux / WSL comme environnement de dev recommandé
- overrides manuels prioritaires
- export PDF via Playwright
