"""Scheme data service layer.

Supports both Supabase Postgres (`public.schemes`) and the local JSON catalog
(`app/data/schemes.json`) behind the shared `SchemeRepository` interface.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, Protocol

from app.services.supabase_client import create_anon_client, is_supabase_configured


class SchemeRepository(Protocol):
    """Abstract repository interface for scheme catalog backends."""

    backend_name: str

    def get_metadata(self) -> dict[str, Any]: ...
    def list_schemes(self) -> list[dict[str, Any]]: ...
    def get_scheme_by_id(self, scheme_id: str) -> dict[str, Any] | None: ...


class JSONSchemeRepository:
    """Loads structured scheme definitions from a local JSON file."""

    backend_name = "json"

    def __init__(self, data_path: Path) -> None:
        self._data_path = data_path
        self._cache: dict[str, Any] | None = None

    def _load(self) -> dict[str, Any]:
        if self._cache is None:
            with self._data_path.open("r", encoding="utf-8") as fh:
                self._cache = json.load(fh)
        return self._cache

    def get_metadata(self) -> dict[str, Any]:
        data = self._load()
        return dict(data.get("metadata", {}))

    def list_schemes(self) -> list[dict[str, Any]]:
        data = self._load()
        return list(data.get("schemes", []))

    def get_scheme_by_id(self, scheme_id: str) -> dict[str, Any] | None:
        for scheme in self.list_schemes():
            if scheme.get("id") == scheme_id:
                return scheme
        return None


class SupabaseSchemeRepository:
    """Loads verified scheme definitions from Supabase Postgres (`public.schemes`)."""

    backend_name = "supabase"

    def __init__(self, fallback_json_path: Path, cache_ttl_seconds: int = 60) -> None:
        self._fallback = JSONSchemeRepository(fallback_json_path)
        self._cache_ttl = cache_ttl_seconds
        self._cached_schemes: list[dict[str, Any]] | None = None
        self._cache_expires_at = 0.0

    def get_metadata(self) -> dict[str, Any]:
        meta = self._fallback.get_metadata()
        meta["storage_backend"] = "supabase"
        return meta

    def list_schemes(self) -> list[dict[str, Any]]:
        now = time.monotonic()
        if self._cached_schemes is not None and now < self._cache_expires_at:
            return list(self._cached_schemes)

        try:
            client = create_anon_client()
            resp = (
                client.table("schemes")
                .select("*")
                .order("government_level", desc=False)
                .order("name", desc=False)
                .execute()
            )
            rows = list(resp.data or [])
            if rows:
                self._cached_schemes = rows
                self._cache_expires_at = now + self._cache_ttl
                return list(rows)
        except Exception:
            if self._cached_schemes is not None:
                return list(self._cached_schemes)
            return self._fallback.list_schemes()

        return self._fallback.list_schemes()

    def get_scheme_by_id(self, scheme_id: str) -> dict[str, Any] | None:
        for scheme in self.list_schemes():
            if scheme.get("id") == scheme_id:
                return scheme
        return None


class SchemeService:
    """Application service for querying and filtering government schemes."""

    def __init__(self, repository: SchemeRepository) -> None:
        self.repository = repository

    def get_catalog_summary(self) -> dict[str, Any]:
        schemes = self.repository.list_schemes()
        metadata = self.repository.get_metadata()

        by_level: dict[str, int] = {}
        by_category: dict[str, int] = {}
        for scheme in schemes:
            level = scheme.get("government_level", "Other")
            cat = scheme.get("beneficiary_category", "General Citizen")
            by_level[level] = by_level.get(level, 0) + 1
            by_category[cat] = by_category.get(cat, 0) + 1

        return {
            "metadata": metadata,
            "total_schemes": len(schemes),
            "by_government_level": by_level,
            "by_beneficiary_category": by_category,
            "backend": getattr(self.repository, "backend_name", "json"),
        }

    def list_schemes(
        self,
        *,
        category: str | None = None,
        government_level: str | None = None,
        query: str | None = None,
    ) -> list[dict[str, Any]]:
        schemes = self.repository.list_schemes()

        if category and category != "All":
            schemes = [
                s for s in schemes
                if s.get("beneficiary_category", "").lower() == category.lower()
            ]
        if government_level and government_level != "All":
            schemes = [
                s for s in schemes
                if s.get("government_level", "").lower() == government_level.lower()
            ]
        if query and query.strip():
            q = query.strip().lower()
            schemes = [
                s for s in schemes
                if q in s.get("name", "").lower()
                or q in (s.get("name_kn") or "").lower()
                or q in s.get("description", "").lower()
                or q in s.get("short_tagline", "").lower()
            ]
        return schemes

    def get_scheme(self, scheme_id: str) -> dict[str, Any] | None:
        return self.repository.get_scheme_by_id(scheme_id)


def build_default_scheme_service(*, force_json: bool = False) -> SchemeService:
    """Construct the active SchemeService (Supabase when configured, else JSON)."""
    data_file = Path(__file__).resolve().parent.parent / "data" / "schemes.json"
    preferred = os.environ.get("SCHEME_DATA_BACKEND", "").strip().lower()
    if not force_json and preferred != "json" and is_supabase_configured():
        return SchemeService(SupabaseSchemeRepository(data_file))
    return SchemeService(JSONSchemeRepository(data_file))
