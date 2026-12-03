# SchemeSetu — Personalised Government Scheme Discovery Platform

> **Hackathon-Ready Full-Stack Web Application** built with **Python Flask**, **Supabase (Auth + PostgreSQL + Row-Level Security)**, **HTML5/CSS3**, and **Vanilla JavaScript** with a **Bilingual English & Kannada (`ಕನ್ನಡ`)** interface.

---

## 1. Executive Summary (For PPT Slide 1–2)

### Problem Statement
Millions of eligible citizens—especially **farmers**, **students**, **senior citizens**, and **low-income households**—miss Central and State Government welfare benefits because:
- Eligibility rules are scattered across dozens of department notifications and portals.
- Citizens cannot easily verify *why* they qualify or *which* documents they need before visiting a CSC / Grama One center.
- Existing aggregators often lack transparent condition-level reasoning or mix up household members' eligibility.

### Solution — SchemeSetu
**SchemeSetu** ("Bridge to Schemes") is a trustworthy civic discovery platform that:
1. **Registers & Authenticates Citizens** via **Supabase Auth**, capturing complete citizen profile details during onboarding so existing users can log in directly anytime.
2. **Evaluates Eligibility Transparently** using a **deterministic Python rule-based engine** (never inventing conditions or treating missing information as a match).
3. **Supports Family Benefit Discovery**, allowing one account to maintain separate profiles for family members (Self, Mother, Father, Son/Daughter) without mixing eligibility rules.
4. **Prepares Citizens to Apply** with per-scheme and consolidated **Document Readiness Checklists** (zero sensitive file uploads) and direct links to verified official portals.

---

## 2. System Architecture (For PPT Architecture Slide)

```text
+-------------------------------------------------------------------+
|                     Frontend (HTML5 / CSS3 / JS)                  |
|  - Auth Gateway (/login, /register 3-step onboarding)             |
|  - Dashboard, Family Profile Wizard, Recommendations, Checklist   |
|  - Bilingual EN / ಕನ್ನಡ Switcher (i18n.js + scheme JSONB fields)  |
+---------------------------------+---------------------------------+
                                  | HTTPS / JSON (Fetch API)
                                  v
+-------------------------------------------------------------------+
|                   Backend (Python Flask Modular App)              |
|  - app/routes.py          : Auth gateway, SSR pages, REST APIs    |
|  - app/scheme_engine.py   : Deterministic rule matching & scoring |
|  - app/utils/validators.py: Input normalization & completeness    |
|  - app/services/          : SchemeService + SupabaseUserData      |
+-----------------+---------------------------------+---------------+
                  |                                 |
                  | Publishable Key + User JWT      | Fallback
                  v                                 v
+-----------------------------------+   +---------------------------+
| Supabase Cloud (PostgreSQL + Auth)|   | Local JSON Catalog        |
| - Supabase Auth (email/password)  |   | app/data/schemes.json     |
| - public.schemes (14 verified)    |   | (offline & test safety)   |
| - public.citizen_family_profiles  |   +---------------------------+
| - public.saved_schemes            |
| - public.document_checklist_items |
| (All protected by Postgres RLS)   |
+-----------------------------------+
```

---

## 3. Database Schema & Security Design (For PPT Technical Slide)

All tables live in Supabase PostgreSQL (`public` schema) with **explicit role `GRANT`s** and **Row-Level Security (RLS)** enforced via `auth.uid() = user_id`:

| Table | Purpose | Access Control (RLS + Grants) |
|---|---|---|
| `public.schemes` | Stores 14 verified Central & Karnataka schemes with bilingual EN/KN metadata, JSONB conditions, documents, steps, and official URLs | `SELECT` granted to `anon` & `authenticated`; RLS allows public read |
| `public.citizen_family_profiles` | Stores user-owned citizen & family member profiles (age, income, state/district, category, conditional farmer/student/senior fields) | `SELECT, INSERT, UPDATE, DELETE` for `authenticated` where `(select auth.uid()) = user_id` |
| `public.saved_schemes` | Stores user-bookmarked schemes (`unique(user_id, scheme_id)`) | `SELECT, INSERT, DELETE` for `authenticated` where `(select auth.uid()) = user_id` |
| `public.document_checklist_items` | Tracks `Available` vs `Missing` document readiness per `(user_id, family_profile_id, scheme_id, doc_key)` | `SELECT, INSERT, UPDATE, DELETE` for `authenticated` verifying both `user_id` and profile ownership |

**Key Security Highlights:**
- Backend uses the **Supabase Publishable Key** (`sb_publishable_...`) paired with each signed-in user's **JWT access token** (`postgrest.auth(access_token)`). No `service_role` secret key is exposed or required in the app.
- Flask session cookies use `HttpOnly` and `SameSite=Lax`.
- Sensitive identity documents (Aadhaar, RTC, Ration Cards) are **never uploaded**; users only check readiness checkboxes.

---

## 4. Eligibility Matching Engine (For PPT Innovation / Core Logic Slide)

Implemented in `app/scheme_engine.py`:
- **Condition Weights**: Mandatory conditions carry weight `2.0`; optional conditions carry weight `1.0`.
- **Condition Outcomes**: Each rule evaluates to `satisfied`, `failed`, or `unknown` (`None` / missing fields are **never** converted to `False` or `0`).
- **Transparent Match Score**: `(earned_weight / total_weight) * 100`, paired with exact `mandatory_satisfied / mandatory_total` breakdown.
- **Four Explicit Result Statuses**:
  1. **Likely Eligible**: All mandatory conditions are satisfied (`0` failed, `0` unknown).
  2. **Potential Match**: All core mandatory criteria match, while secondary confirmation criteria (e.g., non-taxpayer declaration, BPL verification) are unconfirmed.
  3. **Insufficient Information**: One or more core mandatory profile fields (e.g., age, income, land ownership) are missing.
  4. **Not Eligible**: At least one mandatory condition is explicitly not satisfied.

---

## 5. End-to-End User Flow (For Live Project Demonstration)

1. **Start at Login / Register Gateway (`/login`, `/register`)**:
   - **New User (Register)**: Completes a 3-step onboarding wizard collecting account email/password + full citizen details (Name, Category, Age, Gender, Karnataka District, Income, Education, Social Category, and category-specific criteria). Account is created in **Supabase Auth** and profile is saved directly into **`citizen_family_profiles`**.
   - **Existing User (Sign In)**: Logs in directly with email and password; all family profiles, saved schemes, and document checklists load automatically from Supabase.
2. **Dashboard (`/`)**: Displays genuine catalog counts (Central vs Karnataka), beneficiary category shortcuts, and featured verified schemes.
3. **Family Benefit Discovery (`/profile`)**: Add/switch between family members (e.g., Father as Farmer, Daughter as Student, Mother as Senior Citizen) without mixing their criteria.
4. **Personalised Recommendations (`/results`)**: View schemes ranked by status & match score, filter by Category, Government Level (`Central` / `Karnataka`), Eligibility Status, or keyword search.
5. **Scheme Details & Readiness (`/schemes/<id>`, `/checklist`, `/saved`)**: Inspect satisfied vs unmet conditions, mark required documents Available/Missing, bookmark schemes, toggle **EN / ಕನ್ನಡ**, and jump directly to the official government application portal.

---

## 6. Verified Scheme Catalog (14 Schemes)

- **Farmers (5)**: PM-KISAN *(Central)*, PMFBY Crop Insurance *(Central)*, Kisan Credit Card *(Central)*, Karnataka Raitha Siri *(Karnataka)*, Karnataka Krishi Bhagya *(Karnataka)*
- **Students (4)**: PM-USP Central Sector Scholarship *(Central)*, Karnataka SSP Post-Matric Scholarship *(Karnataka)*, Karnataka Vidyasiri *(Karnataka)*, Karnataka Yuva Nidhi *(Karnataka)*
- **Senior Citizens (3)**: IGNOAPS Old Age Pension *(Central)*, Karnataka Sandhya Suraksha Yojana *(Karnataka)*, Ayushman Bharat PM-JAY Vay Vandana 70+ *(Central)*
- **General Citizens (2)**: Karnataka Gruha Lakshmi *(Karnataka)*, IGNDPS Disability Pension *(Central)*

---

## 7. Tech Stack & Project Structure

- **Backend**: Python 3.13, Flask 3.0.0, `supabase-py` 2.34.1, `python-dotenv`
- **Database & Auth**: Supabase PostgreSQL 17 + Supabase Auth + Row-Level Security
- **Frontend**: HTML5, CSS3 (Civic Green `#176B45`, Soft Green `#E8F3EC`, Off-White `#F8FAF8`), Vanilla JavaScript (`i18n.js` + `main.js`)
- **Testing**: `pytest` (engine scenarios + Flask routes + Auth gateway tests)

```text
SchemeSetu/
├── app/
│   ├── __init__.py                 # Flask app factory & auth template context
│   ├── routes.py                   # Auth, page routes, user-data & matching APIs
│   ├── scheme_engine.py            # Rule-based eligibility engine
│   ├── data/schemes.json           # Verified fallback & seed catalog (14 schemes)
│   ├── services/
│   │   ├── supabase_client.py      # Anon & JWT-scoped Supabase client helpers
│   │   ├── scheme_service.py       # SupabaseSchemeRepository & JSONSchemeRepository
│   │   └── user_data_service.py    # Profiles, bookmarks & checklists under RLS
│   └── utils/validators.py         # Profile normalization & completeness checks
├── supabase/
│   ├── migrations/001_schemesetu_schema.sql
│   ├── generate_seed.py
│   └── seed.sql
├── templates/                      # auth.html, base.html, dashboard.html, etc.
├── static/                         # style.css, i18n.js, main.js
├── tests/                          # test_scheme_engine.py, test_routes.py
├── .env.example
├── requirements.txt
└── run.py
```

---

## 8. Installation & Running Instructions

1. Navigate to the project folder:
   ```powershell
   cd C:\Users\naikt\.gemini\antigravity\scratch\SchemeSetu
   ```
2. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
3. Configure `.env` (already pre-configured for the connected Supabase project, or copy `.env.example` to `.env`):
   ```env
   SUPABASE_URL=https://hlomqafscomnmzuxbhch.supabase.co
   SUPABASE_PUBLISHABLE_KEY=sb_publishable_...
   SCHEME_DATA_BACKEND=supabase
   ```
4. **Recommended for Live Hackathon Demo (Supabase Dashboard)**:
   - Open **Supabase Dashboard → Authentication → Providers → Email**.
   - Toggle **Confirm email** OFF if you want newly registered demo users to sign in immediately without clicking an email confirmation link.
5. Start the application:
   ```powershell
   python run.py
   ```
6. Open `http://127.0.0.1:5000` in your browser (starts at the **Login / Register** screen).
7. Run tests:
   ```powershell
   python -m pytest -v
   ```

---

## 9. Limitations & Disclaimer

- **Informational Guidance Only**: SchemeSetu does not issue benefits or guarantee official government approval. Always verify final rules and deadlines on the linked official portals (`pmkisan.gov.in`, `ssp.karnataka.gov.in`, `sevasindhu.karnataka.gov.in`, `scholarships.gov.in`, `nsap.nic.in`, `pmjay.gov.in`).
- **No AI Hallucination**: Eligibility is strictly rule-based; missing user fields never count toward a match.
