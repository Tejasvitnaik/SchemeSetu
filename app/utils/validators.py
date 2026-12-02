"""Input validation and normalization helpers for SchemeSetu citizen profiles."""

from __future__ import annotations

from typing import Any

VALID_CATEGORIES = {
    "Farmer",
    "Student",
    "Senior Citizen",
    "General Citizen",
}

VALID_GENDERS = {"Male", "Female", "Other", "Prefer not to say"}

BOOLEAN_FIELDS = (
    "owns_land",
    "is_bpl",
    "is_ration_card_head",
    "is_income_tax_payer",
    "is_govt_employee",
    "grows_notified_crop",
    "above_80_percentile",
    "has_govt_hostel_seat",
    "receives_govt_pension",
    "uses_cghs_echs",
)

NUMERIC_INT_BOUNDS = {
    "age": (0, 120),
    "annual_income": (0, 100_000_000),
    "disability_percentage": (0, 100),
    "unemployed_months": (0, 600),
}

NUMERIC_FLOAT_BOUNDS = {
    "land_acres": (0.0, 10_000.0),
}

STRING_FIELDS = (
    "profile_name",
    "relation",
    "beneficiary_category",
    "gender",
    "state",
    "district",
    "occupation",
    "education_level",
    "social_category",
)


def _parse_optional_bool(value: Any, field: str, errors: dict[str, str]) -> bool | None:
    """Parse an optional boolean without treating missing/unknown values as False."""
    if value is None or value == "" or value == "unknown":
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in {"true", "yes", "1"}:
            return True
        if lowered in {"false", "no", "0"}:
            return False
    errors[field] = f"Invalid boolean value for {field}."
    return None


def _parse_optional_number(
    value: Any,
    field: str,
    low: float,
    high: float,
    as_int: bool,
    errors: dict[str, str],
) -> int | float | None:
    """Parse an optional numeric value within inclusive bounds."""
    if value is None or value == "" or value == "unknown":
        return None
    if isinstance(value, bool):
        errors[field] = f"{field} must be a valid number."
        return None
    try:
        parsed = int(float(value)) if as_int else float(value)
    except (TypeError, ValueError):
        errors[field] = f"{field} must be a valid number."
        return None

    if parsed < low or parsed > high:
        errors[field] = f"{field} must be between {low} and {high}."
        return None
    return parsed


def validate_profile_payload(
    payload: Any, *, allow_partial: bool = True
) -> tuple[dict[str, Any], dict[str, str]]:
    """Validate and normalize a citizen profile payload.

    Returns `(normalized_profile, errors)`. Missing fields are kept as `None`
    so the matching engine never mistakes missing data for a match or denial.
    """
    if not isinstance(payload, dict):
        return {}, {"_payload": "Request body must be a JSON object."}

    errors: dict[str, str] = {}
    normalized: dict[str, Any] = {}

    for field in STRING_FIELDS:
        raw = payload.get(field)
        if raw is None:
            normalized[field] = None
        elif isinstance(raw, str):
            cleaned = raw.strip()
            normalized[field] = cleaned if cleaned and cleaned.lower() != "unknown" else None
        else:
            errors[field] = f"{field} must be text."

    category = normalized.get("beneficiary_category")
    if category is not None and category not in VALID_CATEGORIES:
        errors["beneficiary_category"] = (
            f"Beneficiary category must be one of: {', '.join(sorted(VALID_CATEGORIES))}."
        )

    gender = normalized.get("gender")
    if gender is not None and gender not in VALID_GENDERS:
        errors["gender"] = f"Gender must be one of: {', '.join(sorted(VALID_GENDERS))}."

    for field, (low, high) in NUMERIC_INT_BOUNDS.items():
        normalized[field] = _parse_optional_number(
            payload.get(field), field, low, high, True, errors
        )

    for field, (low, high) in NUMERIC_FLOAT_BOUNDS.items():
        normalized[field] = _parse_optional_number(
            payload.get(field), field, low, high, False, errors
        )

    for field in BOOLEAN_FIELDS:
        normalized[field] = _parse_optional_bool(payload.get(field), field, errors)

    if not allow_partial:
        if not normalized.get("beneficiary_category"):
            errors["beneficiary_category"] = "Please select a beneficiary category."
        if normalized.get("age") is None:
            errors["age"] = "Please provide age."
        if not normalized.get("state"):
            errors["state"] = "Please select your state."

    # Guardrail: if farmer does not own land, land_acres is cleared to None unless explicitly > 0
    if normalized.get("owns_land") is False:
        normalized["land_acres"] = 0.0

    return normalized, errors


def profile_completeness_summary(profile: dict[str, Any]) -> dict[str, Any]:
    """Return a concise completeness summary for UI guidance."""
    core_fields = ["beneficiary_category", "age", "state", "annual_income"]
    category = profile.get("beneficiary_category")
    if category == "Farmer":
        core_fields.append("owns_land")
    elif category == "Student":
        core_fields.extend(["education_level", "social_category"])

    provided = [f for f in core_fields if profile.get(f) is not None]
    missing = [f for f in core_fields if profile.get(f) is None]
    pct = round((len(provided) / len(core_fields)) * 100) if core_fields else 0

    return {
        "core_fields": core_fields,
        "provided_count": len(provided),
        "total_core_count": len(core_fields),
        "missing_core_fields": missing,
        "completeness_percent": pct,
    }
