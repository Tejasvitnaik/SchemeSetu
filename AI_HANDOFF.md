# AI Handoff Guide — SchemeSetu

Follow these rules before making any modifications to this repository:

1. **Read Documentation First**:
   - Read `README.md` and `PROJECT_STATUS.md` before modifying code or adding features.
2. **Inspect Existing Code Before Changing It**:
   - Inspect `app/scheme_engine.py`, `app/services/scheme_service.py`, `app/utils/validators.py`, `app/routes.py`, and `static/js/main.js` before introducing changes.
3. **Preserve Working Features**:
   - Do not break existing routes (`/`, `/profile`, `/results`, `/schemes/<scheme_id>`, `/saved`, `/checklist`, `/about`), API endpoints (`/api/health`, `/api/schemes`, `/api/schemes/<scheme_id>`, `/api/profile`, `/api/match`), bilingual EN/KN switching, family member profiles, or document checklists.
4. **Avoid Duplicate Implementations**:
   - Reuse `validate_profile_payload` in `app/utils/validators.py`, `evaluate_scheme` / `match_schemes` in `app/scheme_engine.py`, and `SchemeService` in `app/services/scheme_service.py`.
   - Keep scheme data strictly separated from matching logic (`app/data/schemes.json` vs `app/scheme_engine.py`).
5. **Never Fabricate Scheme Data or Matching Results**:
   - Never invent government schemes, benefit amounts, eligibility rules, or official URLs.
   - Never modify the engine to treat missing (`None` / `"unknown"`) profile fields as satisfied conditions.
   - Never allow AI/LLM features (if added later) to invent or alter eligibility rules; AI may only simplify already verified scheme text.
6. **Update Status & Verify**:
   - Run `python -m pytest -v` after any changes and update `PROJECT_STATUS.md` honestly with observed test results and any pending work.
