# Formation PDF Studio - Runbook

## Environnement cible

- Ubuntu / WSL2
- Python 3.12
- Node.js
- Playwright Chromium

## Installation

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
npm install
python -m playwright install chromium
python manage.py migrate
```

## Lancement

```bash
. .venv/bin/activate
python manage.py runserver 0.0.0.0:8000
```

Pages utiles :

- `http://127.0.0.1:8000/catalogue/`
- `http://127.0.0.1:8000/master/`

## Commandes de reprise

### Synchroniser le Sheet

```bash
python manage.py sync_sheet
```

Attendu :

- mises a jour massives ;
- groupes multi-lignes agregees ;
- champs barres ignores.

### Figer un snapshot local du Sheet

```bash
python manage.py snapshot_sheet
```

Attendu :

- creation d'un fichier `.xlsx` local dans `data/sheet_snapshots/` ;
- usage one-shot sans dependance a une synchro continue ;
- aucun snapshot versionne dans git.

### Produire toutes les fiches en batch

```bash
python manage.py build_program_batch --file data/sheet_snapshots/google-sheet-YYYYMMDD-HHMMSS.xlsx
```

Options utiles :

- `--only <slug>` pour une fiche ;
- `--limit N` pour un petit lot ;
- `--skip-rncp`, `--skip-ai`, `--skip-export` selon le besoin ;
- `--download-snapshot` pour telecharger puis lancer le batch en une commande.

### Resynchroniser une fiche RNCP

```bash
python manage.py sync_rncp tp-animateur-loisir-tourisme
```

Attendu :

- `rncp_raw` mis a jour ;
- `evaluation_blocks` reconstruits.

### Regenerer les brouillons IA

```bash
python manage.py generate_ai_drafts tp-animateur-loisir-tourisme
```

Attendu :

- `ai_drafts.summary`
- `ai_drafts.job_summary`
- `ai_drafts.aptitudes`
- `evaluation_blocks[*].criteria`

### Export PDF

```bash
python manage.py export_pdf tp-animateur-loisir-tourisme
```

Sortie :

- fichier dans `media/exports/`

## Smoke test recommande

1. `python manage.py check`
2. `python manage.py snapshot_sheet`
3. `python manage.py build_program_batch --file data/sheet_snapshots/google-sheet-YYYYMMDD-HHMMSS.xlsx --only tp-animateur-loisir-tourisme`
4. ouvrir :
   - `/formations/tp-animateur-loisir-tourisme/`
   - `/formations/tp-animateur-loisir-tourisme/document/`
   - `/master/`
5. verifier le PDF genere dans `media/exports/`

## Ou regarder selon le besoin

### Import Sheet

- `apps/formations/services/sheet.py`

### Normalisation metier

- `apps/formations/services/normalization.py`

### RNCP

- `apps/formations/services/rncp.py`

### IA

- `apps/formations/services/ai.py`

### Contexte de document

- `apps/formations/services/document.py`

### Layout master / local

- `apps/formations/services/layout.py`

### UI

- `apps/formations/views.py`
- `templates/formations/studio.html`
- `templates/formations/master.html`
- `templates/formations/export/document.html`

## Fichier de reference pour la suite

- spec : `docs/superpowers/specs/2026-04-15-formation-pdf-studio-design.md`
- plan : `docs/superpowers/plans/2026-04-15-formation-pdf-studio-implementation-plan.md`
- handoff : `docs/superpowers/handoffs/2026-04-15-formation-pdf-studio-handoff.md`

## Axes de continuation recommandes

### 1. Assets visuels

- logo CFA global ;
- image hero par fiche ;
- eventuelle gestion d'upload plus simple en studio/admin.

### 2. Qualite editoriale IA

- objectifs : longueur stricte ;
- aptitudes : format `mot - mot - mot` ;
- competences : `Competence · nom` + bullets ;
- debouches : ton plus editorial et moins administratif.

### 3. PDF premium

- meilleur travail de hierarchie visuelle ;
- densite page 1 / page 2 ;
- gestion du debordement ;
- integration des images.

### 4. Robustesse parsing

- cas atypiques du champ `competences` dans le Sheet ;
- cas atypiques `site_formation` / `UFA`.

## Points d'attention

- ne pas revenir au `.csv` pour l'import Sheet ;
- ne pas ecraser les overrides manuels lors des synchros ;
- rester non destructif vis-a-vis des donnees locales ;
- garder une voie de correction visuelle simple.
- privilegier le workflow snapshot + batch tant que la priorite est la production one-shot.
