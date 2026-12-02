# SchemeSetu — Project Status

Last Updated: 2026-12-02

## Completed Features

1. **Flask Application & REST APIs (`app/__init__.py`, `app/routes.py`, `run.py`)**:
   - `GET /` — Landing dashboard with genuine JSON catalog counts and featured schemes.
   - `GET /profile` — Multi-step Citizen & Family Profile wizard.
   - `GET /results` — Personalised scheme recommendation results with filters.
   - `GET /schemes/<scheme_id>` — Scheme details with live per-profile evaluation and document checklist.
   - `GET /saved` — Saved/bookmarked schemes view.
   - `GET /checklist` — Consolidated Document Readiness Checklist view.
   - `GET /about` — Methodology, disclaimer, and architecture overview.
   - `GET /api/health`, `GET /api/schemes`, `GET /api/schemes/<scheme_id>`, `POST /api/profile`, `POST /api/match`.

2. **Verified Scheme Database (`app/data/schemes.json`)**:
   - 14 verified schemes across Central Government (7) and Karnataka Government (7).
   - Covers Farmers (PM-KISAN, PMFBY, KCC, Karnataka Raitha Siri, Karnataka Krishi Bhagya), Students (PM-USP CSSS, Karnataka SSP Post-Matric, Karnataka Vidyasiri, Karnataka Yuva Nidhi), Senior Citizens (IGNOAPS, Karnataka Sandhya Suraksha, Ayushman Bharat PM-JAY Vay Vandana 70+), and General Citizens (Karnataka Gruha Lakshmi, IGNDPS).
   - Every record includes English & Kannada text, benefits, structured eligibility conditions, required documents, application steps, official source URL, application URL, and last verified date (`2026-12-02`).

3. **Rule-Based Eligibility Matching Engine (`app/scheme_engine.py`)**:
   - Deterministic evaluation supporting mandatory (`weight=2.0`) and optional (`weight=1.0`) conditions.
   - Classifies every condition into `satisfied`, `failed`, or `unknown`.
   - Produces one of four explicit statuses: `Likely Eligible`, `Potential Match`, `Insufficient Information`, `Not Eligible`.
   - Never treats missing data as a match and never claims official approval.

4. **Frontend UI/UX (`templates/`, `static/css/style.css`, `static/js/i18n.js`, `static/js/main.js`)**:
   - Civic green (`#176B45`), soft green (`#E8F3EC`), off-white (`#F8FAF8`) responsive layout.
   - English & Kannada (`EN` / `ಕನ್ನಡ`) toggle across UI and scheme cards/details.
   - Multi-step profile form with conditional fields by category, Karnataka district selector, validation, and quick demo presets.
   - Family Benefit Discovery (`localStorage` multi-member switcher keeping profiles and document checklists separate).
   - Saved/bookmarked schemes and document readiness tracking without file uploads.

## Pending Features

- **Supabase PostgreSQL Integration**: Intentionally deferred per project scope. `app/services/scheme_service.py` defines `SchemeRepository` so a Supabase adapter can be plugged in later without rewriting routes or the matching engine.
- **Optional AI Plain-Language Simplifier**: Not implemented in MVP; all verified text is served directly in English and Kannada. If added in the future, it must only summarize verified scheme descriptions and never alter eligibility rules.
- **Browser End-to-End UI Automation**: Backend routes, APIs, and matching engine are covered by automated `pytest` tests; interactive browser JS flows (localStorage persistence, modal/DOM interactions) were checked structurally in code rather than via headless browser automation.

## Known Bugs / Limitations

- Several Karnataka schemes (e.g., Krishi Bhagya taluk coverage, Raitha Siri per-hectare rate, Vidyasiri category-specific income caps, Yuva Nidhi graduating cohorts) depend on periodic departmental notifications; verification notes are surfaced on scheme detail pages.
- No server-side user authentication; profiles, bookmarks, and checklists persist per browser via `localStorage`.

## Testing Results

- `python -m pytest -v` (8 tests in `tests/test_routes.py` and `tests/test_scheme_engine.py`): **8 passed** (covers Farmer, Student, Senior Citizen, Incomplete Profile, Not Eligible, filtering/ranking, profile validation API, schemes API, health API, and HTML route rendering).
- Live `run.py` smoke test: `GET /api/health` returned HTTP 200 (`total_schemes: 14`, `data_backend: "json"`) and `GET /` returned HTTP 200.

## Next Development Tasks

1. Add a Supabase-backed `SchemeRepository` implementation in `app/services/scheme_service.py` when ready for cloud persistence.
2. Expand `schemes.json` with additional Karnataka department-specific schemes (e.g., Shakti, Anna Bhagya, state disability pension slabs for 40%–79%).
3. Add Playwright/Selenium browser tests to verify DOM interactions and `localStorage` edge cases end-to-end.
