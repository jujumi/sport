# TODO - Realignement bloc par bloc

Date: 2026-04-15
Statut: ouvert
Priorite: P0

## Intention

Les PDF actuellement generes servent de preuve de flux, pas de resultat final.
La priorite n'est plus de relire les exports existants, mais de realigner l'outil sur la fiche cible definie avec l'utilisateur.

Objectif de cette TODO :

- repartir de la structure cible validee ;
- lister les ecarts reels entre le code et cette cible ;
- ordonner les chantiers pour une reprise efficace par un autre outil/dev ;
- conserver le workflow `snapshot local du Sheet -> batch export PDF` comme base de production rapide.

## Ce qui est deja en place et doit etre conserve

- import du Google Sheet en `.xlsx`
- propagation des cellules fusionnees
- detection des champs barres
- agregation des lignes multi-sites / `UFA`
- synchronisation RNCP
- generation de brouillons IA
- export PDF
- workflow one-shot :
  - `python manage.py snapshot_sheet`
  - `python manage.py build_program_batch --file ...`

## Constat

Le code actuel couvre une partie du mapping defini ensemble, mais pas tout.
Les plus gros manques sont :

- hero incomplet ;
- images non branchees ;
- formatting editorial encore trop brut sur plusieurs blocs ;
- parsing `UFA / lieux` encore insuffisant pour le rendu cible ;
- bloc competences seulement partiellement conforme ;
- master encore trop technique et pas assez visuel ;
- rendu PDF premium encore intermediaire.

## TODO priorisee

## P0 - Recaler le fond sur la fiche cible

### 1. Hero

- [ ] brancher un vrai `logo CFA` global
- [ ] brancher une `image de formation` par fiche
- [ ] conserver le `H1` depuis France Competences / RNCP
- [ ] afficher le `niveau diplome` comme H3 propre
- [ ] afficher la ligne RNCP au format cible :
  - `Titre inscrit au RNCP (fiche XXXX)`
- [ ] verifier que le code RNCP visible et le libelle final sont conformes sur toutes les fiches

### 2. Bloc objectifs / aptitudes / competences

- [ ] garder `OBJECTIFS DE LA FORMATION` comme titre fixe
- [ ] utiliser `sheet.objectifs` en source principale, fallback RNCP + IA
- [ ] imposer un format editorial court et propre aux objectifs
- [ ] produire `Aptitudes a l'emploi · ...` dans le format exact attendu
- [ ] fiabiliser la detection du nombre de competences depuis `sheet.competences`
- [ ] si le Sheet n'est pas exploitable, basculer proprement sur France Competences
- [ ] afficher chaque entree sous la forme :
  - `Competence · <nom>`
  - puis bullets synthese
- [ ] permettre une edition manuelle bloc par bloc des competences dans le studio

### 3. Bloc formation

- [ ] normaliser `duree` dans le ton attendu
- [ ] garder le libelle `Dates de rentree`
- [ ] reconstruire `Lieux de formation possible` avec un vrai format cible :
  - `Organisme - Ville (CP), Ville (CP)`
- [ ] fiabiliser l'exploitation des lignes `UFA`
- [ ] nettoyer `conditions tarifaires`

### 4. Bloc pre-requis

- [ ] garder `PRE-REQUIS` comme titre fixe
- [ ] nettoyer le texte Sheet pour obtenir une version directement diffusable

### 5. Bloc modalite de recrutement et delais d'acces

- [ ] garder le titre fixe exact
- [ ] nettoyer et condenser le texte Sheet

### 6. Bloc debouches

- [ ] produire un vrai bloc `Que fait le titulaire de la formation ?` a partir du RNCP
- [ ] sortir `Postes :` avec nettoyage avant `Code(s) ROME`
- [ ] sortir `Divers secteurs :` avec mise en forme propre
- [ ] afficher `Poursuite d'etudes`
- [ ] conserver `Equivalences / Passerelles` en texte statique
- [ ] rendre ce bloc plus editorial et moins administratif

### 7. Bloc accessibilite

- [ ] conserver le texte statique valide
- [ ] verifier la forme finale dans le PDF

### 8. Bloc modalites d'evaluation

- [ ] garder `MODALITES D'EVALUATION` comme titre fixe
- [ ] reprendre les `blocs` exacts depuis France Competences
- [ ] reformuler les `modalites` de maniere lisible
- [ ] generer des `criteres d'evaluation` plus solides et plus homogenes
- [ ] permettre l'edition manuelle bloc par bloc dans le studio
- [ ] verifier la densite et la lisibilite de la page 2

## P0 - Recaler l'outil d'edition

### 9. Studio fiche

- [ ] verifier que tous les champs de la fiche cible sont editables sans JSON
- [ ] ajouter les champs manquants encore absents de l'edition
- [ ] permettre une edition claire des competences
- [ ] permettre une edition claire des blocs d'evaluation
- [ ] ajouter la gestion des images
- [ ] simplifier la correction fiche par fiche

### 10. Master

- [ ] faire de l'edition du master un vrai outil de composition
- [ ] eviter que le master ressemble a un simple formulaire technique
- [ ] permettre de modifier les blocs des pages 1 et 2 plus visuellement
- [ ] verifier la propagation master -> fiches sans casser les overrides locaux

## P1 - Recaler la forme

### 11. Design PDF

- [ ] pousser une direction graphique plus premium
- [ ] sortir du rendu intermediaire actuel
- [ ] retravailler la hierarchie typo
- [ ] integrer logo et image dans le hero
- [ ] mieux equilibrer la densite page 1 / page 2
- [ ] traiter les debordements de texte
- [ ] verifier le footer legal sur toutes les pages

### 12. Style system

- [ ] remplacer les polices `system-ui` par un choix plus intentionnel
- [ ] definir des tokens plus premium
- [ ] stabiliser couleurs, surfaces et accents

## P1 - Recaler l'IA

### 13. Guidelines editoriales a encoder

- [ ] `Objectifs` :
  - quelques lignes seulement
  - ton clair, premium, non administratif
- [ ] `Aptitudes` :
  - adjectifs / expressions courtes separes par ` - `
- [ ] `Competences` :
  - titre `Competence · <nom>`
  - bullets synthetiques
- [ ] `Que fait le titulaire ?` :
  - reponse courte a la question
- [ ] `Modalites / criteres d'evaluation` :
  - structure stable
  - sortie exploitable manuellement

## P2 - Stabilisation

### 14. Jeu d'essai

- [ ] definir un petit lot de fiches de reference pour regression :
  - `tp-animateur-loisir-tourisme`
  - 1 cas BPJEPS
  - 1 cas DEJEPS / DESJEPS
  - 1 cas avec `UFA` sale

### 15. Batch final

- [ ] une fois les blocs realignes, relancer un batch complet
- [ ] verifier les exports lot par lot
- [ ] ne pas lancer de relecture massive avant ce realignement

## Ordre de reprise recommande

1. realigner le mapping bloc par bloc dans `normalization.py` et `document.html`
2. brancher logo + image
3. fiabiliser `competences` et `UFA / lieux`
4. encoder les guidelines IA bloc par bloc
5. nettoyer le studio fiche
6. ameliorer le master
7. pousser le rendu PDF premium
8. relancer le batch complet

## Definition de succes

On considerera que la V1 est recalee quand :

- la fiche generee correspond enfin a la structure validee ensemble ;
- chaque bloc important est editable facilement ;
- les `UFA / lieux` sortent proprement ;
- les images sont branchees ;
- la page 2 RNCP est lisible et exploitable ;
- le batch complet produit des PDF presentables sans refonte manuelle lourde de chaque export.
