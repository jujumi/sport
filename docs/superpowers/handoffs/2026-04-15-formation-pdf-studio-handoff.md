# Formation PDF Studio - Handoff

## Objectif produit

Construire un outil interne single-user qui permet de :

1. synchroniser un Google Sheet de formations ;
2. enrichir chaque fiche via France Competences a partir du numero RNCP ;
3. pre-synthetiser certains blocs via IA ;
4. corriger les donnees visuellement et champ par champ ;
5. exporter une fiche PDF premium A4.

Le besoin principal n'est pas l'automatisation pure, mais la rapidite de production avec correction manuelle facile.
Le besoin immediat evolue vers un mode one-shot : figer un snapshot local du Google Sheet puis produire rapidement toutes les fiches programmes en batch.

## Perimetre valide avec l'utilisateur

- application interne simple ;
- pas de multi-utilisateur ;
- pas de workflow complexe ;
- editeur semi-libre A4 ;
- master editable pour les blocs et styles globaux ;
- fiche editable pour les contenus et ajustements locaux ;
- page 2 construite a partir de France Competences + IA ;
- conservation des retouches manuelles ;
- support des lignes UFA / multi-sites dans le Google Sheet.

## Etat actuel

### Ce qui fonctionne deja

- projet Django operationnel sous Linux / WSL ;
- catalogue, studio fiche, master, preview HTML et export PDF ;
- import du Google Sheet via `.xlsx` ;
- detection des champs barres ;
- gestion des cellules fusionnees ;
- regroupement des lignes multi-sites en une seule formation logique ;
- stockage des lignes UFA agregees dans `sheet_raw["ufa"]` ;
- resynchronisation RNCP par fiche ;
- extraction des blocs d'evaluation RNCP depuis les tableaux France Competences ;
- generation heuristique de :
  - resume ;
  - aptitudes a l'emploi ;
  - "que fait le titulaire ?" ;
  - criteres d'evaluation ;
- support optionnel de l'API OpenAI si `OPENAI_API_KEY` est defini ;
- sauvegarde des overrides manuels ;
- sauvegarde du layout local du canevas ;
- export PDF Playwright ;
- workflow snapshot local `.xlsx` + batch de production complet.

### Flux verifies

- `python manage.py check`
- `python manage.py sync_sheet`
- `python manage.py snapshot_sheet`
- `python manage.py build_program_batch --file data/sheet_snapshots/google-sheet-YYYYMMDD-HHMMSS.xlsx --only tp-animateur-loisir-tourisme`
- `python manage.py sync_rncp tp-animateur-loisir-tourisme`
- `python manage.py generate_ai_drafts tp-animateur-loisir-tourisme`
- ouverture de :
  - `/catalogue/`
  - `/formations/<slug>/`
  - `/formations/<slug>/document/`
  - `/master/`
- `python manage.py export_pdf tp-animateur-loisir-tourisme`

## Architecture utile a connaitre

### Apps / points d'entree

- `config/` : config Django
- `apps/formations/` : coeur fonctionnel
- `templates/formations/` : studio, master, rendu HTML/PDF
- `static/` : CSS et JS du studio

### Modeles principaux

- `Formation` : entite principale
- `FormationSourceData` : donnees brutes Sheet / RNCP / IA
- `FormationOverride` : corrections locales et layout overrides
- `MasterTemplate` : template global blocs + styles
- `ExportRecord` : historique minimal des exports

### Services importants

- `apps/formations/services/sheet.py`
  - telecharge le Google Sheet ;
  - peut aussi travailler depuis un snapshot `.xlsx` local ;
  - propage les cellules fusionnees ;
  - detecte les champs barres ;
  - regroupe les lignes par formation ;
  - agrege `ufa[]`.

- `apps/formations/management/commands/snapshot_sheet.py`
  - fige le Google Sheet dans `data/sheet_snapshots/`.

- `apps/formations/management/commands/build_program_batch.py`
  - pipeline one-shot :
    - import Sheet ;
    - sync RNCP ;
    - enrichissement IA ;
    - export PDF ;
    - recapitulatif de lot.

- `apps/formations/services/rncp.py`
  - telecharge France Competences ;
  - extrait l'intitule RNCP ;
  - reconstruit les blocs d'evaluation par table `Liste de competences / Modalites d'evaluation`.

- `apps/formations/services/normalization.py`
  - transforme les donnees brutes en champs metier utilisables dans la fiche ;
  - gere les aptitudes, competences, lieux, debouches, textes statiques et footer.

- `apps/formations/services/ai.py`
  - heuristiques locales ;
  - fallback OpenAI si cle presente ;
  - enrichit `ai_drafts` et `evaluation_blocks`.

- `apps/formations/services/document.py`
  - assemble le contexte final pour preview HTML et PDF.

- `apps/formations/services/layout.py`
  - fusionne layout master + layout local ;
  - injecte les blocs manquants a partir du layout par defaut.

## Mapping metier actuellement encode

### Hero

- titre : RNCP / France Competences ;
- niveau : Sheet ;
- notice RNCP : "Titre inscrit au RNCP (fiche XXXX)" ;
- logo CFA / image formation : pas encore branches, placeholder visuel seulement.

### Objectifs / aptitudes / competences

- objectifs : `sheet.objectifs`, fallback RNCP ;
- aptitudes : derivees par IA/heuristique ;
- competences : essaye d'abord de parser `sheet.competences`, sinon bascule sur les blocs RNCP.

### Formation

- duree : Sheet ;
- dates de rentree : Sheet ;
- lieux : `ufa[]` ou `site_formation` ;
- conditions tarifaires : Sheet.

### Pre-requis / recrutement

- repris du Sheet.

### Debouches

- "que fait le titulaire ?" : IA/heuristique a partir du RNCP ;
- postes : `types_emplois` nettoye avant `Code(s) ROME` ;
- secteurs : `secteurs_activites` ;
- poursuite d'etudes : `poursuite_etudes` ;
- equivalences/passarelles : texte fixe.

### Accessibilite

- texte fixe avec referente H+.

### Modalites d'evaluation

- blocs : RNCP exacts ;
- modalites : RNCP ;
- criteres : IA/heuristique, editable manuellement.

## Decisions design deja prises

- le titre H1 ne prefixe plus le type de diplome ;
- `OBJECTIFS DE LA FORMATION` est un titre fixe ;
- les competences doivent etre affichees sous la forme :
  - `Competence · <nom>`
  - puis bullets ;
- le nombre de competences doit suivre le Sheet si detectable, sinon France Competences ;
- les blocs statiques accesibilite / equivalences / footer restent centralises dans le code.

## Known gaps / sujets non termines

1. les assets visuels ne sont pas encore branches :
   - logo global ;
   - image hero par formation.

2. la mise en page premium est fonctionnelle mais encore intermediaire :
   - le rendu existe ;
   - l'esthetique finale reste a pousser.

3. le parsing des competences Sheet est correct sur plusieurs cas, mais pas encore robuste sur tous les formats sales.

4. les UFA sont agregees et utilisables pour les lieux, mais il faudra peut-etre:
   - distinguer mieux organisme / ville / code postal ;
   - gerer certains formats composites du type "option socioculturelle / option saisonnier".

5. les prompts IA sont encore generiques :
   - il reste a encoder plus finement les guidelines editoriales bloc par bloc.

6. le studio reste partiellement mixte :
   - une partie des champs est bien structuree ;
   - d'autres zones restent encore en override texte libre.

7. la priorite operationnelle actuelle est la production batch one-shot :
   - pas besoin de synchro continue dans l'immediat ;
   - mieux vaut figer un `.xlsx` local pour stabiliser la campagne d'exports.

## Priorites recommandees pour la suite

1. brancher les assets visuels :
   - logo global CFA ;
   - image hero par formation.

2. renforcer les prompts IA selon les guidelines editoriales finales :
   - objectifs ;
   - aptitudes ;
   - resume metier ;
   - competences.

3. fiabiliser la normalisation des competences Sheet sur les cas atypiques.

4. raffiner le rendu PDF premium :
   - hierarchie typo ;
   - densite ;
   - gestion des debordements ;
   - placeholders images.

5. ameliorer l'edition du master :
   - eventuellement avec une edition visuelle plutot que formulaire geometrique.

## Fiches utiles pour smoke test

- `tp-animateur-loisir-tourisme`
  - bon cas pour tester :
    - lignes multiples ;
    - UFA ;
    - blocs RNCP clairs ;
    - debouches ;
    - competences bien decoupables.

- `bpjeps-brevet-professionnel-de-la-jeunesse-de-leducation-populaire-et-du-sport-specialite-animateur-mention-animation-socio-educative-ou-culturelle`
  - bon cas pour tester :
    - extraction RNCP multi-blocs ;
    - criteres heuristiques ;
    - page 2.

## Risques / pieges connus

- le Google Sheet doit etre lu en `.xlsx`, pas en `.csv`, sinon on perd :
  - le barre ;
  - la logique de merges.

- les regroupements multi-lignes reposent sur la continuite des lignes et la cle `(code_rncp, intitule)` ;
- il faut eviter d'ecraser les overrides manuels lors des futures synchros ;
- le PDF doit rester aligne avec le canevas HTML ;
- si OpenAI est branche, il faut conserver des sorties strictement editables, jamais finales d'autorite.

## Intention de passation

Le projet n'est pas en phase de simple exploration. Il dispose deja d'un socle executable et d'un flux coherent. La reprise par un autre outil/dev doit se faire comme une continuation produit :

- consolider le mapping ;
- ameliorer le rendu ;
- brancher les images ;
- durcir les heuristiques et prompts ;
- puis stabiliser la V1.
