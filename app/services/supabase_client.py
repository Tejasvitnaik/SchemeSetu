"""Supabase client factory helpers for SchemeSetu.

Uses the public/publishable key combined with per-user JWT tokens so all
database reads and writes are strictly enforced by Postgres Row-Level Security.
"""

from __future__ import annotations

import os
from typing import Any

from supabase import Client, create_client


def get_supabase_config() -> tuple[str, str]:
    """Return `(supabase_url, supabase_key)` from environment variables."""
    url = os.environ.get("SUPABASE_URL", "").strip()
    key = (
        os.environ.get("SUPABASE_PUBLISHABLE_KEY", "").strip()
        or os.environ.get("SUPABASE_ANON_KEY", "").strip()
    )
    return url, key


def is_supabase_configured() -> bool:
    """Return True when Supabase URL and publishable/anon key are configured."""
    url, key = get_supabase_config()
    return bool(url and key and "your-project-ref" not in url)


def create_anon_client() -> Client:
    """Create a fresh anonymous Supabase client."""
    url, key = get_supabase_config()
    if not url or not key:
        raise RuntimeError("Supabase URL and publishable key must be configured.")
    return create_client(url, key)


def create_authed_client(access_token: str) -> Client:
    """Create a Supabase client scoped to the signed-in user's JWT for RLS."""
    client = create_anon_client()
    client.postgrest.auth(access_token)
    return client


def refresh_auth_session(refresh_token: str) -> dict[str, Any] | None:
    """Attempt to refresh an expired Supabase Auth session."""
    if not refresh_token:
        return None
    try:
        client = create_anon_client()
        response = client.auth.refresh_session(refresh_token)
        if response and response.session and response.user:
            meta = response.user.user_metadata or {}
            email = response.user.email or ""
            return {
                "access_token": response.session.access_token,
                "refresh_token": response.session.refresh_token,
                "user": {
                    "id": response.user.id,
                    "email": response.user.email,
                    "profile_name": meta.get("profile_name")
                    or (email.split("@")[0] if email else "Self"),
                },
            }
    except Exception:
        return None
    return None
