-- Copy the validated registration profile into the user's RLS-protected profile row.
-- The trigger also works when Supabase requires email confirmation and returns no session.
create or replace function public.handle_new_auth_user()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
declare
  profile jsonb := coalesce(new.raw_user_meta_data -> 'profile', '{}'::jsonb);
begin
  insert into public.citizen_family_profiles (
    user_id,
    profile_name,
    relation,
    beneficiary_category,
    age,
    gender,
    state,
    district,
    annual_income,
    occupation,
    education_level,
    social_category,
    disability_percentage,
    owns_land,
    land_acres,
    grows_notified_crop,
    is_bpl,
    above_80_percentile,
    has_govt_hostel_seat,
    unemployed_months,
    receives_govt_pension,
    uses_cghs_echs,
    is_ration_card_head,
    is_income_tax_payer,
    is_govt_employee
  ) values (
    new.id,
    left(coalesce(nullif(profile ->> 'profile_name', ''), 'Self'), 120),
    coalesce(nullif(left(profile ->> 'relation', 120), ''), 'Self'),
    case
      when profile ->> 'beneficiary_category' in ('Farmer', 'Student', 'Senior Citizen', 'General Citizen')
      then profile ->> 'beneficiary_category'
      else null
    end,
    case
      when profile ->> 'age' ~ '^\d{1,3}$'
        and (profile ->> 'age')::integer between 0 and 120
      then (profile ->> 'age')::integer
      else null
    end,
    left(profile ->> 'gender', 120),
    left(profile ->> 'state', 120),
    left(profile ->> 'district', 120),
    case
      when profile ->> 'annual_income' ~ '^\d{1,9}$'
      then (profile ->> 'annual_income')::bigint
      else null
    end,
    left(profile ->> 'occupation', 120),
    left(profile ->> 'education_level', 120),
    left(profile ->> 'social_category', 120),
    case
      when profile ->> 'disability_percentage' ~ '^\d{1,3}$'
        and (profile ->> 'disability_percentage')::integer between 0 and 100
      then (profile ->> 'disability_percentage')::integer
      else null
    end,
    case when profile ->> 'owns_land' in ('true', 'false') then (profile ->> 'owns_land')::boolean end,
    case
      when profile ->> 'land_acres' ~ '^\d{1,5}(\.\d{1,2})?$'
        and (profile ->> 'land_acres')::numeric between 0 and 10000
      then (profile ->> 'land_acres')::numeric
      else null
    end,
    case when profile ->> 'grows_notified_crop' in ('true', 'false') then (profile ->> 'grows_notified_crop')::boolean end,
    case when profile ->> 'is_bpl' in ('true', 'false') then (profile ->> 'is_bpl')::boolean end,
    case when profile ->> 'above_80_percentile' in ('true', 'false') then (profile ->> 'above_80_percentile')::boolean end,
    case when profile ->> 'has_govt_hostel_seat' in ('true', 'false') then (profile ->> 'has_govt_hostel_seat')::boolean end,
    case
      when profile ->> 'unemployed_months' ~ '^\d{1,3}$'
        and (profile ->> 'unemployed_months')::integer between 0 and 600
      then (profile ->> 'unemployed_months')::integer
      else null
    end,
    case when profile ->> 'receives_govt_pension' in ('true', 'false') then (profile ->> 'receives_govt_pension')::boolean end,
    case when profile ->> 'uses_cghs_echs' in ('true', 'false') then (profile ->> 'uses_cghs_echs')::boolean end,
    case when profile ->> 'is_ration_card_head' in ('true', 'false') then (profile ->> 'is_ration_card_head')::boolean end,
    case when profile ->> 'is_income_tax_payer' in ('true', 'false') then (profile ->> 'is_income_tax_payer')::boolean end,
    case when profile ->> 'is_govt_employee' in ('true', 'false') then (profile ->> 'is_govt_employee')::boolean end
  );
  return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_auth_user();

create or replace function public.set_citizen_profile_updated_at()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

drop trigger if exists citizen_family_profiles_updated_at on public.citizen_family_profiles;
create trigger citizen_family_profiles_updated_at
  before update on public.citizen_family_profiles
  for each row execute function public.set_citizen_profile_updated_at();
