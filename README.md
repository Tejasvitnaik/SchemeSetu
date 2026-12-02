# SchemeSetu — Government Scheme Discovery Platform

SchemeSetu is a personalised Central and Karnataka Government welfare scheme discovery platform built with Python Flask, HTML5, CSS3, and Vanilla JavaScript. It analyses citizen and family member profiles using a transparent rule-based Python engine, explains why each scheme applies or needs confirmation, tracks required documents, and directs citizens to verified official portals.

## Problem Statement

Citizens—especially farmers, students, senior citizens, and low-income households—frequently miss government benefits because eligibility rules, required documents, and application portals are fragmented across multiple departments. SchemeSetu consolidates verified Central and Karnataka schemes into a single guided experience without inventing eligibility criteria or requiring sensitive document uploads.

## Key Features

- **Landing Dashboard (`/`)**: Genuine catalog counts from `schemes.json`, beneficiary category entry cards, workflow explanation, and featured schemes.
- **Multi-Step Citizen Profile (`/profile`)**: Conditional fields based on beneficiary category (`Farmer`, `Student`, `Senior Citizen`, `General Citizen`), Karnataka district dropdown, validation, progress indicator, and quick demo profile presets.
- **Family Benefit Discovery**: Create and switch between separate family member profiles in `localStorage` without mixing eligibility details.
- **Rule-Based Eligibility Engine (`app/scheme_engine.py`)**:
  - Evaluates mandatory (`weight = 2.0`) and optional (`weight = 1.0`) conditions.
  - Classifies each condition as `satisfied`, `failed`, or `unknown`.
  - Assigns one of four transparent statuses: `Likely Eligible`, `Potential Match`, `Insufficient Information`, or `Not Eligible`.
  - Never treats missing information as a match and never claims official government approval.
- **Personalised Recommendations (`/results`)**: Filter by category, government level (`Central` / `Karnataka`), eligibility status, and search query.
- **Scheme Details (`/schemes/<scheme_id>`)**: Overview, benefits, live condition-by-condition breakdown for the active family profile, application steps, official source URL, application URL, and last verified date.
- **Document Readiness Checklist (`/checklist` & Scheme Details)**: Mark required documents as Available or Missing per family member without uploading sensitive files.
- **Saved Schemes (`/saved`)**: Bookmark schemes in `localStorage` and evaluate them against the active profile.
- **Bilingual Interface**: English and Kannada (`EN` / `ಕನ್ನಡ`) toggle across UI and scheme records.

## Technology Stack

- **Backend**: Python 3, Flask 3.0.0
- **Frontend**: HTML5, CSS3, Vanilla JavaScript (`localStorage` for demo profiles, bookmarks, and checklists)
- **Database**: Structured JSON catalog (`app/data/schemes.json`), abstracted behind `SchemeRepository` in `app/services/scheme_service.py` for future Supabase PostgreSQL integration
- **Testing**: `pytest`

## Installation & Running Instructions

1. Navigate to the `SchemeSetu` directory:
   ```powershell
   cd C:\Users\naikt\.gemini\antigravity\scratch\SchemeSetu
   ```
2. (Optional) Create and activate a virtual environment:
   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```
3. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
4. Run the Flask development server:
   ```powershell
   python run.py
   ```
5. Open `http://127.0.0.1:5000` in your browser.
6. Run the automated test suite:
   ```powershell
   python -m pytest -v
   ```

## Project Architecture

```text
SchemeSetu/
├── app/
│   ├── __init__.py              # Flask app factory and error handlers
│   ├── routes.py                # Page routes and JSON APIs
│   ├── scheme_engine.py         # Deterministic rule-based eligibility engine
│   ├── data/
│   │   └── schemes.json         # Verified Central & Karnataka scheme records (EN + KN)
│   ├── services/
│   │   └── scheme_service.py    # Repository abstraction (JSON now, Supabase-ready)
│   └── utils/
│       └── validators.py        # Input validation & profile completeness summary
├── templates/                   # Jinja2 HTML5 templates
├── static/
│   ├── css/style.css            # Responsive civic design system
│   └── js/
│       ├── i18n.js              # English & Kannada UI strings
│       └── main.js              # Wizard, family profiles, bookmarks, checklists, API calls
├── tests/
│   ├── test_scheme_engine.py    # Farmer, Student, Senior Citizen & Incomplete tests
│   └── test_routes.py           # Flask route and REST API tests
├── requirements.txt
├── run.py
├── README.md
├── PROJECT_STATUS.md
└── AI_HANDOFF.md
```

## API Endpoints

- `GET /` — Dashboard
- `GET /api/health` — Service health and catalog count
- `GET /api/schemes` — List schemes with optional `category`, `government_level`, and `q` filters
- `GET /api/schemes/<scheme_id>` — Fetch a single scheme record
- `POST /api/profile` — Validate and normalize a citizen profile payload
- `POST /api/match` — Evaluate a citizen profile against all schemes or a single `scheme_id`

## Limitations & Disclaimer

- **Guidance Only**: SchemeSetu provides informational eligibility guidance based on summarized public criteria. Official sanction and eligibility verification rest solely with the respective Central or Karnataka Government department.
- **Seasonal / Cohort Rules**: Certain scheme details (such as annual Krishi Bhagya taluk selections, Raitha Siri per-hectare rates, or Yuva Nidhi qualifying graduation years) depend on periodic government notifications. Citizens should verify active notices on the linked official portals.
- **Persistence**: Citizen profiles, bookmarks, and document checklists are stored locally in browser `localStorage` for hackathon/MVP privacy. Server-side persistence (Supabase) is prepared architecturally but intentionally not enabled yet.
