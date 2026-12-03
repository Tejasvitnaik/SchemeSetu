"""User-owned Supabase persistence service for family profiles, bookmarks, and checklists."""

from __future__ import annotations

from typing import Any

from app.services.supabase_client import create_authed_client

PROFILE_DB_FIELDS = (
    "profile_name",
    "relation",
    "beneficiary_category",
    "age",
    "gender",
    "state",
    "district",
    "annual_income",
    "occupation",
    "education_level",
    "social_category",
    "disability_percentage",
    "owns_land",
    "land_acres",
    "grows_notified_crop",
    "is_bpl",
    "above_80_percentile",
    "has_govt_hostel_seat",
    "unemployed_months",
    "receives_govt_pension",
    "uses_cghs_echs",
    "is_ration_card_head",
    "is_income_tax_payer",
    "is_govt_employee",
)


def _extract_db_profile_row(
    user_id: str, profile: dict[str, Any]
) -> dict[str, Any]:
    row: dict[str, Any] = {"user_id": user_id}
    for field in PROFILE_DB_FIELDS:
        if field in profile:
            row[field] = profile[field]
    if not row.get("profile_name"):
        row["profile_name"] = "Self (Primary)"
    if not row.get("relation"):
        row["relation"] = "Self"
    return row


class SupabaseUserDataService:
    """Manages authenticated user data in Supabase Postgres under RLS."""

    def list_family_profiles(
        self, access_token: str, user_id: str
    ) -> list[dict[str, Any]]:
        client = create_authed_client(access_token)
        resp = (
            client.table("citizen_family_profiles")
            .select("*")
            .eq("user_id", user_id)
            .order("created_at", desc=False)
            .execute()
        )
        return list(resp.data or [])

    def create_family_profile(
        self, access_token: str, user_id: str, profile: dict[str, Any]
    ) -> dict[str, Any]:
        client = create_authed_client(access_token)
        row = _extract_db_profile_row(user_id, profile)
        resp = client.table("citizen_family_profiles").insert(row).execute()
        rows = resp.data or []
        return rows[0] if rows else row

    def update_family_profile(
        self,
        access_token: str,
        user_id: str,
        profile_id: str,
        profile: dict[str, Any],
    ) -> dict[str, Any] | None:
        client = create_authed_client(access_token)
        row = _extract_db_profile_row(user_id, profile)
        row.pop("user_id", None)
        resp = (
            client.table("citizen_family_profiles")
            .update(row)
            .eq("id", profile_id)
            .eq("user_id", user_id)
            .execute()
        )
        rows = resp.data or []
        return rows[0] if rows else None

    def delete_family_profile(
        self, access_token: str, user_id: str, profile_id: str
    ) -> bool:
        client = create_authed_client(access_token)
        resp = (
            client.table("citizen_family_profiles")
            .delete()
            .eq("id", profile_id)
            .eq("user_id", user_id)
            .execute()
        )
        return bool(resp.data)

    def ensure_initial_profile_from_metadata(
        self,
        access_token: str,
        user_id: str,
        user_metadata: dict[str, Any] | None,
    ) -> list[dict[str, Any]]:
        """Seed the user's primary profile from Auth user_metadata on first login."""
        existing = self.list_family_profiles(access_token, user_id)
        if existing:
            return existing
        initial = (user_metadata or {}).get("initial_profile")
        if isinstance(initial, dict) and initial:
            created = self.create_family_profile(access_token, user_id, initial)
            return [created]
        return []

    def list_saved_schemes(self, access_token: str, user_id: str) -> list[str]:
        client = create_authed_client(access_token)
        resp = (
            client.table("saved_schemes")
            .select("scheme_id")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .execute()
        )
        return [row["scheme_id"] for row in (resp.data or [])]

    def toggle_saved_scheme(
        self, access_token: str, user_id: str, scheme_id: str
    ) -> tuple[bool, list[str]]:
        client = create_authed_client(access_token)
        existing = (
            client.table("saved_schemes")
            .select("id")
            .eq("user_id", user_id)
            .eq("scheme_id", scheme_id)
            .execute()
        )
        if existing.data:
            client.table("saved_schemes").delete().eq("user_id", user_id).eq(
                "scheme_id", scheme_id
            ).execute()
            saved = False
        else:
            client.table("saved_schemes").insert(
                {"user_id": user_id, "scheme_id": scheme_id}
            ).execute()
            saved = True
        return saved, self.list_saved_schemes(access_token, user_id)

    def get_checklist_map(
        self, access_token: str, user_id: str
    ) -> dict[str, dict[str, dict[str, bool]]]:
        client = create_authed_client(access_token)
        resp = (
            client.table("document_checklist_items")
            .select("family_profile_id, scheme_id, doc_key, is_available")
            .eq("user_id", user_id)
            .execute()
        )
        result: dict[str, dict[str, dict[str, bool]]] = {}
        for row in resp.data or []:
            pid = str(row["family_profile_id"])
            sid = str(row["scheme_id"])
            dkey = str(row["doc_key"])
            result.setdefault(pid, {}).setdefault(sid, {})[dkey] = bool(
                row["is_available"]
            )
        return result

    def upsert_checklist_item(
        self,
        access_token: str,
        user_id: str,
        family_profile_id: str,
        scheme_id: str,
        doc_key: str,
        is_available: bool,
    ) -> dict[str, Any]:
        client = create_authed_client(access_token)
        payload = {
            "user_id": user_id,
            "family_profile_id": family_profile_id,
            "scheme_id": scheme_id,
            "doc_key": doc_key,
            "is_available": bool(is_available),
        }
        resp = (
            client.table("document_checklist_items")
            .upsert(
                payload,
                on_conflict="user_id,family_profile_id,scheme_id,doc_key",
            )
            .execute()
        )
        rows = resp.data or []
        return rows[0] if rows else payload
