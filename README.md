# BA Plattform (Django + PostgreSQL)

Mehrmandanten-SaaS zur Erstellung von Betriebsanweisungen (BA) im Baukastensystem mit Wizard, Freigabe-Workflow, Symbolbibliothek, Branding und PDF-Export.

## Features (MVP)
- Mehrmandantenfaehigkeit mit Rollen: `admin`, `author`, `reader`
- Login/Registrierung via Token Auth
- BA-Dokumente mit Versionierung
- 2-Stufen-Freigabe: Entwurf -> Pruefung -> Freigabe
- Wizard zur BA-Erstellung inkl. KI-Textvorschlag (regelbasiert vorbereitet)
- Symbolsets mit Lizenzmetadaten
- Firmenbranding: Logo-URL, Farben, Kopf-/Fusszeile
- Audit-Events fuer Nachvollziehbarkeit
- PDF-Export pro BA-Version

## Lokale Entwicklung
1. Virtuelle Umgebung anlegen und aktivieren.
2. Abhaengigkeiten installieren:
   - `python -m pip install -r requirements.txt`
3. Env-Datei erstellen:
   - `.env.example` nach `.env` kopieren
4. Fuer lokale Entwicklung ohne PostgreSQL:
   - `set DJANGO_USE_SQLITE=True` (Windows CMD) oder
   - `$env:DJANGO_USE_SQLITE='True'` (PowerShell)
5. Migrationen ausfuehren:
   - `python manage.py migrate`
6. Baseline laden (globale Templates + Symbole):
   - `python manage.py seed_baseline`
7. Starten:
   - `python manage.py runserver`

## Docker Start
- `.env` anlegen
- `docker compose up --build`

## Auth + Tenant Kontext
- Auth Header: `Authorization: Token <token>`
- Mandant Header: `X-Tenant-Slug: <slug>`

## API Einstiegspunkte
- `POST /api/auth/register`
- `POST /api/auth/login`
- `GET /api/auth/me`
- `GET|POST /api/tenants/`
- `GET|PUT /api/tenant-branding/<id>/`
- `GET|POST /api/ba/documents/`
- `POST /api/ba/documents/<id>/submit/`
- `POST /api/ba/documents/<id>/approve/`
- `GET /api/ba/documents/<id>/export_pdf/`
- `GET|POST /api/wizard/sessions/`
- `POST /api/wizard/sessions/<id>/answer/`
- `POST /api/wizard/sessions/<id>/generate_draft/`
- `POST /api/ai/suggest_section/`

## Testen
- `python -m pytest`
