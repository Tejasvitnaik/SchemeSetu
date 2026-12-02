"""Generate supabase/seed.sql from app/data/schemes.json."""

import json
from pathlib import Path


def sql_str(value):
    if value is None:
        return "NULL"
    return "'" + str(value).replace("'", "''") + "'"


def sql_jsonb(value):
    dumped = json.dumps(value or [], ensure_ascii=False).replace("'", "''")
    return "'" + dumped + "'::jsonb"


def main():
    root = Path(__file__).resolve().parent.parent
    data = json.loads((root / "app" / "data" / "schemes.json").read_text(encoding="utf-8"))

    rows = []
    for s in data["schemes"]:
        row = ", ".join(
            [
                sql_str(s["id"]),
                sql_str(s["name"]),
                sql_str(s.get("name_kn")),
                sql_str(s["government_level"]),
                sql_str(s["beneficiary_category"]),
                sql_str(s["short_tagline"]),
                sql_str(s.get("short_tagline_kn")),
                sql_str(s["description"]),
                sql_str(s.get("description_kn")),
                sql_jsonb(s.get("benefits")),
                sql_jsonb(s.get("benefits_kn")),
                sql_jsonb(s.get("conditions")),
                sql_jsonb(s.get("required_documents")),
                sql_jsonb(s.get("required_documents_kn")),
                sql_jsonb(s.get("application_steps")),
                sql_jsonb(s.get("application_steps_kn")),
                sql_str(s["official_source_url"]),
                sql_str(s["application_url"]),
                sql_str(s["last_verified_date"]) + "::date",
                sql_str(s.get("verification_status", "verified")),
                sql_str(s.get("verification_note")),
            ]
        )
        rows.append(f"({row})")

    sql = (
        "insert into public.schemes (\n"
        "  id, name, name_kn, government_level, beneficiary_category,\n"
        "  short_tagline, short_tagline_kn, description, description_kn,\n"
        "  benefits, benefits_kn, conditions, required_documents, required_documents_kn,\n"
        "  application_steps, application_steps_kn, official_source_url, application_url,\n"
        "  last_verified_date, verification_status, verification_note\n"
        ") values\n"
        + ",\n".join(rows)
        + "\non conflict (id) do update set\n"
        "  name = excluded.name,\n"
        "  name_kn = excluded.name_kn,\n"
        "  government_level = excluded.government_level,\n"
        "  beneficiary_category = excluded.beneficiary_category,\n"
        "  short_tagline = excluded.short_tagline,\n"
        "  short_tagline_kn = excluded.short_tagline_kn,\n"
        "  description = excluded.description,\n"
        "  description_kn = excluded.description_kn,\n"
        "  benefits = excluded.benefits,\n"
        "  benefits_kn = excluded.benefits_kn,\n"
        "  conditions = excluded.conditions,\n"
        "  required_documents = excluded.required_documents,\n"
        "  required_documents_kn = excluded.required_documents_kn,\n"
        "  application_steps = excluded.application_steps,\n"
        "  application_steps_kn = excluded.application_steps_kn,\n"
        "  official_source_url = excluded.official_source_url,\n"
        "  application_url = excluded.application_url,\n"
        "  last_verified_date = excluded.last_verified_date,\n"
        "  verification_status = excluded.verification_status,\n"
        "  verification_note = excluded.verification_note,\n"
        "  updated_at = now();\n"
    )

    out_path = root / "supabase" / "seed.sql"
    out_path.write_text(sql, encoding="utf-8")
    print(f"Wrote {out_path} ({len(sql.encode('utf-8'))} bytes, {len(rows)} rows)")


if __name__ == "__main__":
    main()
