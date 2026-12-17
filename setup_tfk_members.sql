-- ============================================================
--  Time for Kids 학습 앱 · 타임지 전용 학생 명단 (tfk_members)
--  ────────────────────────────────────────────────────────────
--  타임지 앱은 다른 앱(수능단어2000·중학단어2000·말하기 영어 67·영문법)과
--  학생 명단을 공유하지 않는다. 이 표에 등록된 사람만 타임지에 들어올 수 있다.
--
--  · 관리자가 타임지 관리자 화면에서 만든 학생은 자동으로 이 표에 들어온다.
--  · 다른 앱에서 이미 쓰는 아이디는 관리자 화면에서 그 계정을 명단에 넣을 수 있다.
--  · 타임지에서 탈퇴시켜도 이 표(is_active)만 바뀌고, 다른 앱의 profiles 는 건드리지 않는다.
--
--  Supabase 대시보드 → SQL Editor → 아래 전체를 붙여 넣고 RUN.
--  여러 번 실행해도 안전하다(if not exists / drop policy if exists / on conflict do nothing).
--  ※ setup_tfk_tables.sql 을 아직 실행하지 않았다면 그 파일을 먼저 실행한다.
-- ============================================================

begin;

-- ── 1. 타임지 전용 명단 표 ─────────────────────────────────────
create table if not exists public.tfk_members (
  user_id      uuid primary key references auth.users(id) on delete cascade,
  is_active    boolean not null default true,       -- false = 타임지에서 탈퇴
  added_at     timestamptz not null default now(),
  withdrawn_at timestamptz
);

create index if not exists tfk_members_active_idx on public.tfk_members (is_active);

-- ── 2. 관리자 판별 도우미 (setup_tfk_tables.sql 과 같은 함수) ──
create or replace function public.tfk_is_admin()
returns boolean
language sql
stable
security definer
set search_path = public
as $$
  select exists (
    select 1 from public.profiles p
    where p.id = auth.uid() and p.is_admin = true
  );
$$;
grant execute on function public.tfk_is_admin() to authenticated;

-- ── 3. 행 수준 보안(RLS) ───────────────────────────────────────
--      학생: 자기 명단 행만 읽을 수 있다(로그인 때 자기가 등록됐는지 확인용).
--      관리자: 전체 읽기·추가·수정·삭제.
alter table public.tfk_members enable row level security;

drop policy if exists tfk_members_own_read on public.tfk_members;
create policy tfk_members_own_read on public.tfk_members
  for select to authenticated
  using (user_id = auth.uid() or public.tfk_is_admin());

drop policy if exists tfk_members_admin_all on public.tfk_members;
create policy tfk_members_admin_all on public.tfk_members
  for all to authenticated
  using (public.tfk_is_admin())
  with check (public.tfk_is_admin());

grant select, insert, update, delete on public.tfk_members to authenticated;

-- anon(로그인 안 한 사람)에게는 아무 권한도 주지 않는다.
revoke all on public.tfk_members from anon;

-- ── 4. 초기 명단 ───────────────────────────────────────────────
--      관리자 계정과 아이디 'test' 학생만 넣는다.
--      기존 단어장·회화·문법 앱 학생은 이 표에 넣지 않는다(자동 등록 없음).
insert into public.tfk_members (user_id, is_active)
select p.id, true
  from public.profiles p
 where p.is_admin = true
    or lower(p.username) = 'test'
on conflict (user_id) do nothing;

commit;

-- ============================================================
-- 적용 후 확인 (필요할 때만 따로 실행)
--   select p.username, p.is_admin, m.is_active, m.added_at
--     from public.tfk_members m
--     join public.profiles p on p.id = m.user_id
--    order by p.is_admin desc, p.username;
--   → 관리자 계정들과 'test' 만 보이면 정상이다.
-- ============================================================
