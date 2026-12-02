"""Rule-based eligibility matching engine for SchemeSetu.

This module is strictly deterministic and decoupled from storage.
It never invents eligibility criteria and never treats missing information as a match.
"""

from __future__ import annotations

from typing import Any

STATUS_LIKELY_ELIGIBLE = "Likely Eligible"
STATUS_POTENTIAL_MATCH = "Potential Match"
STATUS_NOT_ELIGIBLE = "Not Eligible"
STATUS_INSUFFICIENT_INFO = "Insufficient Information"

STATUS_PRIORITY = {
    STATUS_LIKELY_ELIGIBLE: 0,
    STATUS_POTENTIAL_MATCH: 1,
    STATUS_INSUFFICIENT_INFO: 2,
    STATUS_NOT_ELIGIBLE: 3,
}

MANDATORY_WEIGHT = 2.0
OPTIONAL_WEIGHT = 1.0


def _compare_value(actual: Any, operator: str, expected: Any) -> bool:
    """Evaluate a single condition operator on a non-missing profile value."""
    if operator == "eq":
        if isinstance(actual, str) and isinstance(expected, str):
            return actual.strip().lower() == expected.strip().lower()
        return actual == expected
    if operator == "neq":
        if isinstance(actual, str) and isinstance(expected, str):
            return actual.strip().lower() != expected.strip().lower()
        return actual != expected
    if operator == "in":
        if not isinstance(expected, list):
            return False
        if isinstance(actual, str):
            lowered = actual.strip().lower()
            return any(
                isinstance(item, str) and item.strip().lower() == lowered
                for item in expected
            )
        return actual in expected
    if operator == "not_in":
        if not isinstance(expected, list):
            return True
        if isinstance(actual, str):
            lowered = actual.strip().lower()
            return all(
                not (isinstance(item, str) and item.strip().lower() == lowered)
                for item in expected
            )
        return actual not in expected
    if operator == "gte":
        return float(actual) >= float(expected)
    if operator == "lte":
        return float(actual) <= float(expected)
    if operator == "gt":
        return float(actual) > float(expected)
    if operator == "lt":
        return float(actual) < float(expected)
    if operator == "bool_true":
        return actual is True
    if operator == "bool_false":
        return actual is False
    if operator == "exists":
        return actual is not None and actual != ""
    raise ValueError(f"Unsupported condition operator: {operator}")


def evaluate_condition(condition: dict[str, Any], profile: dict[str, Any]) -> dict[str, Any]:
    """Evaluate one scheme condition against a citizen profile."""
    field = condition["field"]
    actual = profile.get(field)
    is_missing = actual is None or actual == "" or actual == "unknown"

    if is_missing:
        outcome = "unknown"
    else:
        passed = _compare_value(actual, condition["operator"], condition.get("value"))
        outcome = "satisfied" if passed else "failed"

    return {
        "id": condition["id"],
        "field": field,
        "mandatory": bool(condition.get("mandatory", True)),
        "importance": condition.get("importance", "core"),
        "outcome": outcome,
        "actual_value": None if is_missing else actual,
        "label": condition.get("label", ""),
        "label_kn": condition.get("label_kn", condition.get("label", "")),
        "match_reason": condition.get("match_reason", ""),
    }


def _determine_status(evaluated: list[dict[str, Any]]) -> str:
    """Derive one of the four official guidance statuses from evaluated conditions."""
    mandatory_items = [c for c in evaluated if c["mandatory"]]

    failed_mandatory = [c for c in mandatory_items if c["outcome"] == "failed"]
    if failed_mandatory:
        return STATUS_NOT_ELIGIBLE

    unknown_core_mandatory = [
        c for c in mandatory_items
        if c["outcome"] == "unknown" and c["importance"] == "core"
    ]
    if unknown_core_mandatory:
        return STATUS_INSUFFICIENT_INFO

    unknown_confirmation = [
        c for c in evaluated
        if c["outcome"] == "unknown"
        and (c["mandatory"] or c["importance"] == "confirmation")
    ]
    if unknown_confirmation:
        return STATUS_POTENTIAL_MATCH

    return STATUS_LIKELY_ELIGIBLE


def _build_explanation(
    scheme: dict[str, Any],
    status: str,
    satisfied: list[dict[str, Any]],
    failed: list[dict[str, Any]],
    unknown: list[dict[str, Any]],
) -> tuple[str, str]:
    """Create clear English and Kannada recommendation explanations."""
    if status == STATUS_LIKELY_ELIGIBLE:
        reasons = [c["match_reason"] for c in satisfied if c["match_reason"]]
        summary_en = (
            f"All evaluated mandatory conditions for {scheme['name']} match your profile"
            + (f" ({'; '.join(reasons[:3])})." if reasons else ".")
            + " Verify official documents and guidelines before applying."
        )
        summary_kn = (
            f"{scheme.get('name_kn', scheme['name'])} ಯೋಜನೆಯ ಎಲ್ಲಾ ಕಡ್ಡಾಯ ಅರ್ಹತಾ ನಿಯಮಗಳು ನಿಮ್ಮ ವಿವರಗಳಿಗೆ ಹೊಂದಿಕೆಯಾಗುತ್ತವೆ. "
            "ಅರ್ಜಿ ಸಲ್ಲಿಸುವ ಮೊದಲು ಅಧಿಕೃತ ಪೋರ್ಟಲ್ ಮತ್ತು ದಾಖಲೆಗಳನ್ನು ದೃಢೀಕರಿಸಿ."
        )
        return summary_en, summary_kn

    if status == STATUS_POTENTIAL_MATCH:
        pending_labels = [c["label"] for c in unknown[:2]]
        summary_en = (
            "Core criteria match, but confirmation is needed for: "
            + "; ".join(pending_labels)
            + "."
        )
        summary_kn = (
            "ಪ್ರಮುಖ ಅರ್ಹತಾ ನಿಯಮಗಳು ಹೊಂದಿಕೆಯಾಗುತ್ತವೆ, ಆದರೆ ಹೆಚ್ಚುವರಿ ದೃಢೀಕರಣ ಅಗತ್ಯವಿದೆ: "
            + "; ".join([c["label_kn"] for c in unknown[:2]])
            + "."
        )
        return summary_en, summary_kn

    if status == STATUS_INSUFFICIENT_INFO:
        missing_labels = [c["label"] for c in unknown if c["mandatory"]][:2]
        summary_en = (
            "Important profile details are missing to evaluate eligibility: "
            + "; ".join(missing_labels)
            + "."
        )
        summary_kn = (
            "ಅರ್ಹತೆಯನ್ನು ಪರಿಶೀಲಿಸಲು ಪ್ರಮುಖ ವಿವರಗಳು ಲಭ್ಯವಿಲ್ಲ: "
            + "; ".join([c["label_kn"] for c in unknown if c["mandatory"]][:2])
            + "."
        )
        return summary_en, summary_kn

    failed_labels = [c["label"] for c in failed if c["mandatory"]][:2]
    summary_en = (
        "Not eligible based on your current profile because: "
        + "; ".join(failed_labels)
        + "."
    )
    summary_kn = (
        "ಪ್ರಸ್ತುತ ವಿವರಗಳ ಪ್ರಕಾರ ಅರ್ಹತೆ ಹೊಂದಿಲ್ಲ ಏಕೆಂದರೆ: "
        + "; ".join([c["label_kn"] for c in failed if c["mandatory"]][:2])
        + "."
    )
    return summary_en, summary_kn


def evaluate_scheme(scheme: dict[str, Any], profile: dict[str, Any]) -> dict[str, Any]:
    """Evaluate a single scheme against a citizen profile and return full breakdown."""
    conditions = scheme.get("conditions", [])
    evaluated = [evaluate_condition(cond, profile) for cond in conditions]

    satisfied = [c for c in evaluated if c["outcome"] == "satisfied"]
    failed = [c for c in evaluated if c["outcome"] == "failed"]
    unknown = [c for c in evaluated if c["outcome"] == "unknown"]

    total_weight = sum(
        MANDATORY_WEIGHT if c["mandatory"] else OPTIONAL_WEIGHT for c in evaluated
    )
    earned_weight = sum(
        MANDATORY_WEIGHT if c["mandatory"] else OPTIONAL_WEIGHT for c in satisfied
    )
    match_score = round((earned_weight / total_weight) * 100) if total_weight > 0 else 0

    status = _determine_status(evaluated)
    why_en, why_kn = _build_explanation(scheme, status, satisfied, failed, unknown)

    mandatory_total = sum(1 for c in evaluated if c["mandatory"])
    mandatory_satisfied = sum(1 for c in satisfied if c["mandatory"])
    mandatory_failed = sum(1 for c in failed if c["mandatory"])
    mandatory_unknown = sum(1 for c in unknown if c["mandatory"])

    return {
        "scheme_id": scheme["id"],
        "scheme": scheme,
        "status": status,
        "match_score": match_score,
        "score_breakdown": {
            "earned_weight": earned_weight,
            "total_weight": total_weight,
            "mandatory_satisfied": mandatory_satisfied,
            "mandatory_total": mandatory_total,
            "mandatory_failed": mandatory_failed,
            "mandatory_unknown": mandatory_unknown,
            "optional_satisfied": len(satisfied) - mandatory_satisfied,
            "optional_total": len(evaluated) - mandatory_total,
        },
        "satisfied_conditions": satisfied,
        "failed_conditions": failed,
        "unknown_conditions": unknown,
        "why_recommended": why_en,
        "why_recommended_kn": why_kn,
        "advisory_notice": (
            "Guidance only: Official eligibility and benefit sanction are determined solely "
            "by the concerned Central or Karnataka Government authority."
        ),
    }


def match_schemes(
    schemes: list[dict[str, Any]],
    profile: dict[str, Any],
    *,
    category_filter: str | None = None,
    government_filter: str | None = None,
    status_filter: str | None = None,
) -> dict[str, Any]:
    """Evaluate and rank all schemes against a profile with optional filters."""
    results = [evaluate_scheme(scheme, profile) for scheme in schemes]

    if category_filter and category_filter != "All":
        results = [
            r for r in results
            if r["scheme"]["beneficiary_category"].lower() == category_filter.lower()
        ]
    if government_filter and government_filter != "All":
        results = [
            r for r in results
            if r["scheme"]["government_level"].lower() == government_filter.lower()
        ]
    if status_filter and status_filter != "All":
        results = [
            r for r in results
            if r["status"].lower() == status_filter.lower()
        ]

    results.sort(
        key=lambda r: (
            STATUS_PRIORITY.get(r["status"], 99),
            -r["match_score"],
            r["scheme"]["name"],
        )
    )

    counts = {
        STATUS_LIKELY_ELIGIBLE: 0,
        STATUS_POTENTIAL_MATCH: 0,
        STATUS_INSUFFICIENT_INFO: 0,
        STATUS_NOT_ELIGIBLE: 0,
    }
    for item in results:
        counts[item["status"]] = counts.get(item["status"], 0) + 1

    return {
        "results": results,
        "total_evaluated": len(results),
        "status_counts": counts,
    }
