-- ============================================================
--  Time for Kids 학습 앱 · Supabase 테이블
--  기존 단어장·말하기 영어와 같은 프로젝트(SNword2000, lrshkvzgbxefanylvbrw)에
--  그대로 추가한다. Supabase 대시보드 → SQL Editor → 아래 전체를 붙여 넣고 RUN.
--  테이블 이름은 모두 tfk_ 로 시작해 기존 테이블은 건드리지 않는다.
--  여러 번 실행해도 안전하다(if not exists / drop policy if exists).
-- ============================================================

begin;

-- ── 1. 호수 공개/숨김 (9개월 지난 호수 숨김 처리용) ──────────────
--      행이 없으면 '공개'로 본다. 관리자가 숨김으로 바꾸면 visible = false.
create table if not exists public.tfk_issue_visibility (
  issue_id    text primary key,               -- 예: '2026-12-1'
  visible     boolean not null default true,
  updated_at  timestamptz not null default now()
);

-- ── 2. 내용 퀴즈 결과 한 판씩 ───────────────────────────────────
create table if not exists public.tfk_quiz_attempts (
  id          bigserial primary key,
  user_id     uuid references public.profiles(id) on delete cascade,
  learner     text not null default '',
  issue_id    text not null,                  -- 예: '2026-12-1' (호수 = 챕터)
  score       int  not null default 0,
  total       int  not null default 10,
  answers     jsonb not null default '[]'::jsonb,  -- [{q: 0, choice: 2, correct: true}, ...]
  created_at  timestamptz not null default now()
);
create index if not exists tfk_quiz_user_idx  on public.tfk_quiz_attempts (user_id, created_at desc);
create index if not exists tfk_quiz_issue_idx on public.tfk_quiz_attempts (issue_id);

-- ── 3. 내용 요약 (학생 × 호수 한 편) ────────────────────────────
create table if not exists public.tfk_summaries (
  id          bigserial primary key,
  user_id     uuid references public.profiles(id) on delete cascade,
  learner     text not null default '',
  issue_id    text not null,
  content     text not null default '',
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now(),
  unique (user_id, issue_id)
);
create index if not exists tfk_summaries_issue_idx on public.tfk_summaries (issue_id);

-- ── 4. 자기 글쓰기 + 선생님 첨삭 ────────────────────────────────
create table if not exists public.tfk_writings (
  id                bigserial primary key,
  user_id           uuid references public.profiles(id) on delete cascade,
  learner           text not null default '',
  issue_id          text not null,
  content           text not null default '',
  teacher_comment   text,                     -- 선생님 첨삭 코멘트
  teacher_corrected text,                     -- 선생님 교정문
  commented_at      timestamptz,
  created_at        timestamptz not null default now(),
  updated_at        timestamptz not null default now(),
  unique (user_id, issue_id)
);
create index if not exists tfk_writings_issue_idx on public.tfk_writings (issue_id);

-- ── 5. 단어 학습 진행 (플래시카드 '외웠어요/다시 볼래요') ────────
create table if not exists public.tfk_vocab_progress (
  id          bigserial primary key,
  user_id     uuid references public.profiles(id) on delete cascade,
  learner     text not null default '',
  issue_id    text not null,
  word_id     text not null,                  -- data/vocab/{chapter}.json 의 word 키
  status      text not null check (status in ('known', 'learning')),
  updated_at  timestamptz not null default now(),
  unique (user_id, issue_id, word_id)
);
create index if not exists tfk_vocab_user_idx on public.tfk_vocab_progress (user_id, issue_id);

-- ── 6. updated_at 자동 갱신 ─────────────────────────────────────
create or replace function public.tfk_touch_updated_at()
returns trigger
language plpgsql
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

drop trigger if exists tfk_visibility_touch on public.tfk_issue_visibility;
create trigger tfk_visibility_touch before update on public.tfk_issue_visibility
for each row execute function public.tfk_touch_updated_at();

drop trigger if exists tfk_summaries_touch on public.tfk_summaries;
create trigger tfk_summaries_touch before update on public.tfk_summaries
for each row execute function public.tfk_touch_updated_at();

drop trigger if exists tfk_writings_touch on public.tfk_writings;
create trigger tfk_writings_touch before update on public.tfk_writings
for each row execute function public.tfk_touch_updated_at();

drop trigger if exists tfk_vocab_touch on public.tfk_vocab_progress;
create trigger tfk_vocab_touch before update on public.tfk_vocab_progress
for each row execute function public.tfk_touch_updated_at();

-- ── 7. 관리자 판별 도우미 ───────────────────────────────────────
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

-- ── 8. 학생이 선생님 첨삭 칸을 몰래 바꾸지 못하게 보호 ──────────
create or replace function public.tfk_guard_writing_teacher_fields()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
  -- 관리자가 아니면 첨삭 관련 칸은 항상 이전 값(또는 빈 값)을 유지한다.
  if not public.tfk_is_admin() then
    if tg_op = 'INSERT' then
      new.teacher_comment := null;
      new.teacher_corrected := null;
      new.commented_at := null;
    else
      new.teacher_comment := old.teacher_comment;
      new.teacher_corrected := old.teacher_corrected;
      new.commented_at := old.commented_at;
    end if;
  end if;
  return new;
end;
$$;

drop trigger if exists tfk_writings_guard on public.tfk_writings;
create trigger tfk_writings_guard before insert or update on public.tfk_writings
for each row execute function public.tfk_guard_writing_teacher_fields();

-- ── 9. 행 수준 보안(RLS) ────────────────────────────────────────
alter table public.tfk_issue_visibility enable row level security;
alter table public.tfk_quiz_attempts  enable row level security;
alter table public.tfk_summaries      enable row level security;
alter table public.tfk_writings       enable row level security;
alter table public.tfk_vocab_progress enable row level security;

-- 9-1. 호수 공개 여부: 로그인한 사람은 누구나 읽고, 관리자만 바꾼다.
drop policy if exists tfk_visibility_read on public.tfk_issue_visibility;
create policy tfk_visibility_read on public.tfk_issue_visibility
  for select to authenticated using (true);

drop policy if exists tfk_visibility_admin_all on public.tfk_issue_visibility;
create policy tfk_visibility_admin_all on public.tfk_issue_visibility
  for all to authenticated
  using (public.tfk_is_admin())
  with check (public.tfk_is_admin());

-- 9-2. 학생: 자기 기록만 (user_id = auth.uid())
drop policy if exists tfk_quiz_own on public.tfk_quiz_attempts;
create policy tfk_quiz_own on public.tfk_quiz_attempts
  for all to authenticated
  using (user_id = auth.uid())
  with check (user_id = auth.uid());

drop policy if exists tfk_summaries_own on public.tfk_summaries;
create policy tfk_summaries_own on public.tfk_summaries
  for all to authenticated
  using (user_id = auth.uid())
  with check (user_id = auth.uid());

drop policy if exists tfk_writings_own on public.tfk_writings;
create policy tfk_writings_own on public.tfk_writings
  for all to authenticated
  using (user_id = auth.uid())
  with check (user_id = auth.uid());

drop policy if exists tfk_vocab_own on public.tfk_vocab_progress;
create policy tfk_vocab_own on public.tfk_vocab_progress
  for all to authenticated
  using (user_id = auth.uid())
  with check (user_id = auth.uid());

-- 9-3. 관리자(is_admin = true): 전체 조회 + 글쓰기 첨삭 수정
drop policy if exists tfk_quiz_admin_read on public.tfk_quiz_attempts;
create policy tfk_quiz_admin_read on public.tfk_quiz_attempts
  for select to authenticated using (public.tfk_is_admin());

drop policy if exists tfk_summaries_admin_read on public.tfk_summaries;
create policy tfk_summaries_admin_read on public.tfk_summaries
  for select to authenticated using (public.tfk_is_admin());

drop policy if exists tfk_writings_admin_read on public.tfk_writings;
create policy tfk_writings_admin_read on public.tfk_writings
  for select to authenticated using (public.tfk_is_admin());

drop policy if exists tfk_writings_admin_update on public.tfk_writings;
create policy tfk_writings_admin_update on public.tfk_writings
  for update to authenticated
  using (public.tfk_is_admin())
  with check (public.tfk_is_admin());

drop policy if exists tfk_vocab_admin_read on public.tfk_vocab_progress;
create policy tfk_vocab_admin_read on public.tfk_vocab_progress
  for select to authenticated using (public.tfk_is_admin());

-- ── 10. 로그인(authenticated) 권한 ──────────────────────────────
grant usage on schema public to authenticated;

grant select, insert, update, delete on public.tfk_quiz_attempts  to authenticated;
grant select, insert, update, delete on public.tfk_summaries      to authenticated;
grant select, insert, update, delete on public.tfk_writings       to authenticated;
grant select, insert, update, delete on public.tfk_vocab_progress to authenticated;
grant select, insert, update, delete on public.tfk_issue_visibility to authenticated;

grant usage, select on sequence public.tfk_quiz_attempts_id_seq  to authenticated;
grant usage, select on sequence public.tfk_summaries_id_seq      to authenticated;
grant usage, select on sequence public.tfk_writings_id_seq       to authenticated;
grant usage, select on sequence public.tfk_vocab_progress_id_seq to authenticated;

-- anon(로그인 안 한 사람)에게는 아무 권한도 주지 않는다.
revoke all on public.tfk_issue_visibility  from anon;
revoke all on public.tfk_quiz_attempts     from anon;
revoke all on public.tfk_summaries         from anon;
revoke all on public.tfk_writings          from anon;
revoke all on public.tfk_vocab_progress    from anon;

-- ── 11. 학생 탈퇴 / 재가입 ─────────────────────────────────────
--      profiles 에 재학 상태를 추가한다. 탈퇴해도 기존 학습 기록은 지우지 않는다.
alter table public.profiles add column if not exists is_active boolean not null default true;
alter table public.profiles add column if not exists withdrawn_at timestamptz;

-- 관리자만 학생의 재학 상태를 바꿀 수 있다. 본인은 탈퇴 처리할 수 없다.
create or replace function public.admin_set_student_active(p_user_id uuid, p_active boolean)
returns jsonb
language plpgsql
security definer
set search_path = public
as $$
declare
  v_prof public.profiles;
begin
  if not public.tfk_is_admin() then
    raise exception '관리자만 학생의 재학 상태를 바꿀 수 있습니다.' using errcode = '42501';
  end if;
  if p_user_id = auth.uid() then
    raise exception '본인 계정은 탈퇴 처리할 수 없습니다.' using errcode = '22023';
  end if;

  update public.profiles
     set is_active = coalesce(p_active, true),
         withdrawn_at = case when coalesce(p_active, true) then null else now() end
   where id = p_user_id
     and is_admin = false
  returning * into v_prof;

  if v_prof.id is null then
    raise exception '학생 계정을 찾을 수 없습니다.';
  end if;

  -- 가능하면 Supabase 로그인 자체도 함께 막는다. 권한이 없으면 조용히 넘어간다.
  begin
    update auth.users
       set banned_until = case when coalesce(p_active, true) then null else 'infinity'::timestamptz end
     where id = p_user_id;
  exception when others then
    null;
  end;

  return to_jsonb(v_prof);
end;
$$;

grant execute on function public.admin_set_student_active(uuid, boolean) to authenticated;
revoke all on function public.admin_set_student_active(uuid, boolean) from anon;

-- ── 12. 타임지 전용 학생 명단(tfk_members) ─────────────────────
--      타임지는 다른 앱과 학생 명단을 공유하지 않는다. 이 표에 있는 사람만 들어온다.
--      (자세한 설명은 setup_tfk_members.sql 참고)
create table if not exists public.tfk_members (
  user_id      uuid primary key references auth.users(id) on delete cascade,
  is_active    boolean not null default true,       -- false = 타임지에서 탈퇴
  added_at     timestamptz not null default now(),
  withdrawn_at timestamptz
);
create index if not exists tfk_members_active_idx on public.tfk_members (is_active);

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
revoke all on public.tfk_members from anon;

-- 초기 명단: 관리자와 'test' 학생만. 기존 단어장·회화·문법 학생은 넣지 않는다.
insert into public.tfk_members (user_id, is_active)
select p.id, true
  from public.profiles p
 where p.is_admin = true
    or lower(p.username) = 'test'
on conflict (user_id) do nothing;

commit;

-- ============================================================
-- 적용 후 확인
-- 1) 계정 로그인(profiles)과 학생 계정 만들기 함수 admin_create_student 는
--    기존 단어장과 같은 것을 쓰지만, 타임지에 들어올 수 있는 사람은
--    tfk_members(타임지 전용 명단)에 등록된 학생뿐입니다.
-- 2) 관리자 화면 → '호수 공개/숨김' 에서 오래된 호수를 숨길 수 있습니다.
-- 3) 처음에는 아무 행도 없으므로 모든 호수가 공개 상태로 보입니다.
-- ============================================================
