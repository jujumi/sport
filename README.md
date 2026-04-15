# Sport PDF Studio

MVP Django pour transformer des fiches de formation en PDF premium.

## Stack

- Django
- SQLite
- Alpine.js
- Interact.js
- Playwright

## Installation

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
npm install
python -m playwright install chromium
python manage.py migrate
python manage.py bootstrap_demo
python manage.py sync_rncp tp-animateur-loisir-tourisme
```

## Lancer le projet

```bash
. .venv/bin/activate
python manage.py runserver
```

Puis ouvrir:

- `http://127.0.0.1:8000/catalogue/`
- `http://127.0.0.1:8000/master/`

## Commandes utiles

```bash
python manage.py bootstrap_demo
python manage.py sync_sheet
python manage.py snapshot_sheet
python manage.py sync_sheet --file data/sheet_snapshots/google-sheet-YYYYMMDD-HHMMSS.xlsx
python manage.py sync_rncp tp-animateur-loisir-tourisme
python manage.py generate_ai_drafts tp-animateur-loisir-tourisme
python manage.py export_pdf tp-animateur-loisir-tourisme
python manage.py build_program_batch --file data/sheet_snapshots/google-sheet-YYYYMMDD-HHMMSS.xlsx
```

## Workflow rapide de production

Pour figer le Google Sheet localement puis produire toutes les fiches d'un coup :

```bash
python manage.py snapshot_sheet
python manage.py build_program_batch --file data/sheet_snapshots/google-sheet-YYYYMMDD-HHMMSS.xlsx
```

Le snapshot `.xlsx` reste local et n'est pas versionne.

## Documentation

- spec : `docs/superpowers/specs/2026-04-15-formation-pdf-studio-design.md`
- plan : `docs/superpowers/plans/2026-04-15-formation-pdf-studio-implementation-plan.md`
- todo : `docs/superpowers/plans/2026-04-15-formation-pdf-studio-todo.md`
- handoff : `docs/superpowers/handoffs/2026-04-15-formation-pdf-studio-handoff.md`
- runbook : `docs/superpowers/handoffs/2026-04-15-formation-pdf-studio-runbook.md`
