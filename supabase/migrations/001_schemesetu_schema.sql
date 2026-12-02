-- SchemeSetu Database Schema with Explicit Grants & RLS

create table if not exists public.schemes (
  id text primary key,
  name text not null,
  name_kn text,
  government_level text not null check (government_level in ('Central', 'Karnataka')),
  beneficiary_category text not null check (beneficiary_category in ('Farmer', 'Student', 'Senior Citizen', 'General Citizen')),
  short_tagline text not null,
  short_tagline_kn text,
  description text not null,
  description_kn text,
  benefits jsonb not null default '[]'::jsonb,
  benefits_kn jsonb not null default '[]'::jsonb,
  conditions jsonb not null default '[]'::jsonb,
  required_documents jsonb not null default '[]'::jsonb,
  required_documents_kn jsonb not null default '[]'::jsonb,
  application_steps jsonb not null default '[]'::jsonb,
  application_steps_kn jsonb not null default '[]'::jsonb,
  official_source_url text not null,
  application_url text not null,
  last_verified_date date not null,
  verification_status text not null default 'verified',
  verification_note text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

grant select on table public.schemes to anon, authenticated;
grant select, insert, update, delete on table public.schemes to service_role;
alter table public.schemes enable row level security;

create policy "Public read access to schemes"
  on public.schemes for select
  to anon, authenticated
  using (true);

create table if not exists public.citizen_family_profiles (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  profile_name text not null check (char_length(profile_name) >= 1 and char_length(profile_name) <= 120),
  relation text not null default 'Self',
  beneficiary_category text check (beneficiary_category is null or beneficiary_category in ('Farmer', 'Student', 'Senior Citizen', 'General Citizen')),
  age integer check (age is null or (age >= 0 and age <= 120)),
  gender text,
  state text,
  district text,
  annual_income bigint check (annual_income is null or annual_income >= 0),
  occupation text,
  education_level text,
  social_category text,
  disability_percentage integer check (disability_percentage is null or (disability_percentage >= 0 and disability_percentage <= 100)),
  owns_land boolean,
  land_acres numeric(10, 2),
  grows_notified_crop boolean,
  is_bpl boolean,
  above_80_percentile boolean,
  has_govt_hostel_seat boolean,
  unemployed_months integer check (unemployed_months is null or unemployed_months >= 0),
  receives_govt_pension boolean,
  uses_cghs_echs boolean,
  is_ration_card_head boolean,
  is_income_tax_payer boolean,
  is_govt_employee boolean,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists citizen_family_profiles_user_id_idx
  on public.citizen_family_profiles (user_id);

grant select, insert, update, delete on table public.citizen_family_profiles to authenticated;
grant select, insert, update, delete on table public.citizen_family_profiles to service_role;
alter table public.citizen_family_profiles enable row level security;

create policy "Users can select own family profiles"
  on public.citizen_family_profiles for select
  to authenticated
  using ((select auth.uid()) = user_id);

create policy "Users can insert own family profiles"
  on public.citizen_family_profiles for insert
  to authenticated
  with check ((select auth.uid()) = user_id);

create policy "Users can update own family profiles"
  on public.citizen_family_profiles for update
  to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);

create policy "Users can delete own family profiles"
  on public.citizen_family_profiles for delete
  to authenticated
  using ((select auth.uid()) = user_id);

create table if not exists public.saved_schemes (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  scheme_id text not null references public.schemes(id) on delete cascade,
  created_at timestamptz not null default now(),
  unique (user_id, scheme_id)
);

create index if not exists saved_schemes_user_id_idx
  on public.saved_schemes (user_id);

grant select, insert, delete on table public.saved_schemes to authenticated;
grant select, insert, update, delete on table public.saved_schemes to service_role;
alter table public.saved_schemes enable row level security;

create policy "Users can select own saved schemes"
  on public.saved_schemes for select
  to authenticated
  using ((select auth.uid()) = user_id);

create policy "Users can insert own saved schemes"
  on public.saved_schemes for insert
  to authenticated
  with check ((select auth.uid()) = user_id);

create policy "Users can delete own saved schemes"
  on public.saved_schemes for delete
  to authenticated
  using ((select auth.uid()) = user_id);

create table if not exists public.document_checklist_items (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  family_profile_id uuid not null references public.citizen_family_profiles(id) on delete cascade,
  scheme_id text not null references public.schemes(id) on delete cascade,
  doc_key text not null,
  is_available boolean not null default false,
  updated_at timestamptz not null default now(),
  unique (user_id, family_profile_id, scheme_id, doc_key)
);

create index if not exists document_checklist_items_user_profile_idx
  on public.document_checklist_items (user_id, family_profile_id);

grant select, insert, update, delete on table public.document_checklist_items to authenticated;
grant select, insert, update, delete on table public.document_checklist_items to service_role;
alter table public.document_checklist_items enable row level security;

create policy "Users can select own checklist items"
  on public.document_checklist_items for select
  to authenticated
  using ((select auth.uid()) = user_id);

create policy "Users can insert own checklist items"
  on public.document_checklist_items for insert
  to authenticated
  with check (
    (select auth.uid()) = user_id
    and exists (
      select 1 from public.citizen_family_profiles p
      where p.id = family_profile_id and p.user_id = (select auth.uid())
    )
  );

create policy "Users can update own checklist items"
  on public.document_checklist_items for update
  to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);

create policy "Users can delete own checklist items"
  on public.document_checklist_items for delete
  to authenticated
  using ((select auth.uid()) = user_id);
