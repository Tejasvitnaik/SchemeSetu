# SchemeSetu — Project Status

Last Updated: 2026-12-02

## Completed Features

1. **Supabase Cloud Integration (`supabase/migrations/001_schemesetu_schema.sql`, `app/services/`)**:
   - Connected to Supabase project `hlomqafscomnmzuxbhch` (`https://hlomqafscomnmzuxbhch.supabase.co`).
   - Created and RLS-secured 4 Postgres tables: `public.schemes`, `public.citizen_family_profiles`, `public.saved_schemes`, and `public.document_checklist_items` with explicit role `GRANT`s.
   - Seeded all 14 verified Central and Karnataka Government schemes into `public.schemes`.
   - `SupabaseSchemeRepository` reads schemes from Supabase Postgres with automatic fallback to `app/data/schemes.json`.
   - `SupabaseUserDataService` persists family profiles, saved schemes, and document checklists per authenticated user using their Supabase JWT under Postgres RLS.

2. **Starting Login & Full Registration Gateway (`/login`, `/register`, `templates/auth.html`)**:
   - Unauthenticated visitors to `/` or protected pages are directed to `/login`.
   - **Register** collects email/password plus complete 3-step citizen details (Category, Age, Gender, State/District, Annual Income, Occupation, Education, BPL, Social Category, Disability %, and category-specific criteria) and creates both the Supabase Auth account and primary `citizen_family_profiles` row.
   - **Sign In** authenticates existing users via `supabase.auth.sign_in_with_password` and hydrates their cloud data.

3. **Core Application & Matching Engine**:
   - Deterministic rule-based engine (`app/scheme_engine.py`) supporting `Likely Eligible`, `Potential Match`, `Insufficient Information`, and `Not Eligible`.
   - Bilingual English and Kannada (`EN` / `ಕನ್ನಡ`) toggle across UI and scheme content.
   - Multi-member Family Benefit Discovery, Saved Schemes, and Document Readiness Checklists.

## Pending Features

- **Optional AI Simplifier**: Intentionally omitted in MVP; all verified text is served directly in English and Kannada.
- **Headless Browser UI Tests**: Automated `pytest` suite tests engine logic, validation, auth gateway redirects, and API routes with stubs; full live browser click-through tests remain manual.

## Known Bugs / Limitations

- If Supabase Auth **Confirm email** is enabled on the Supabase project, newly registered users must confirm their email before logging in (handled gracefully in UI; recommended to toggle OFF in Supabase Auth Providers for instant live hackathon demos).

## Testing Results

- `python -m pytest -v`: **9 passed** (engine scenarios for Farmer, Student, Senior Citizen, Incomplete Profile, filtering/ranking; Flask route rendering in offline & auth gateway modes; profile validation, auth redirects, and stubbed cloud family-profile/saved-scheme/checklist endpoints).
- Live Supabase Postgres check (`create_anon_client().table('schemes').select('id').execute()`): **14 rows** verified in `public.schemes`.
- Live `run.py` smoke test: `GET /api/health` returned HTTP `200` (`"auth_enabled": true`, `"data_backend": "supabase"`, `"total_schemes": 14`); `GET /login` and `GET /register` both returned HTTP `200`.
