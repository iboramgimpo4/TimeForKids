# Time for Kids 학습 앱 (TFK)

TIME for Kids 타임지(2026년 11월·12월, 총 4챕터)를 읽고 **단어 학습 · 내용 퀴즈 · 내용 요약 · 자기 글쓰기**를 공부하는 학생용 PWA입니다.

- 라이브 주소: https://iboramgimpo4.github.io/TimeForKids/
- 저장소: `iboramgimpo4/TimeForKids` (GitHub Pages, `main` 브랜치 루트)
- 기존 단어장(SNword2000)·말하기 영어 67과 **같은 Supabase 프로젝트**와 **같은 아이디/비밀번호 로그인**(`{아이디}@student.local`)을 씁니다.

## 이번에 올라간 호수

| 호수 ID | 달 | 챕터 | 잡지 호수 | 날짜 | 단어(공식) | 음원 |
|---|---|---|---|---|---|---|
| `2026-12-1` | 12월 타임지 | 1챕터 | Vol. 17, No. 5 | October 23, 2026 | 133개 | ✅ 기사별(쪽별) 9개 |
| `2026-12-2` | 12월 타임지 | 2챕터 | Vol. 17, No. 6 | November 6, 2026 | 244개 | ✅ 기사별(쪽별) 12개 |
| `2026-11-1` | 11월 타임지 | 1챕터 | Vol. 17, No. 3 | September 25, 2026 | 171개 | ✅ 기사별(쪽별) 11개 |
| `2026-11-2` | 11월 타임지 | 2챕터 | Vol. 17, No. 4 | October 9, 2026 | 170개 | ✅ 기사별(쪽별) 12개 |

- 로그인하면 **가장 최신 공개 호수(2026년 12월 타임지 1챕터)** 가 자동으로 열립니다.
- 왼쪽 사이드바(모바일은 ☰ 서랍 메뉴): `2026년 → 12월 타임지(1·2챕터) / 11월 타임지(1·2챕터)`.
- 선생님이 숨긴 호수는 학생의 사이드바와 자동 열기에서 빠집니다.

## 학생 화면 — 챕터마다 5개 탭

1. **📰 타임지 보기** — 8쪽 고해상도 웹 이미지(가로 1400px progressive JPEG, q82 · A4 스캔의 흰 여백·회색 띠·그림자를 잘라낸 잡지 본판만). 확대(＋/− · 이미지 클릭 200% · 100~300%), 쪽 넘기기(버튼·번호·키보드 ←/→·모바일 스와이프), 상단 오디오 플레이어(재생/일시정지·위치 이동 · 기본 1.0× 재생).
   - **🔊 기사별 음원**: 지금 보고 있는 쪽에 실린 기사가 스피커 버튼(제목·한글 제목·길이)으로 나옵니다. 누르면 그 기사 음원만 재생되고, 재생 중인 기사는 빨간 테두리·진행 막대로 표시되며 다시 누르면 일시정지합니다. 쪽을 넘기면 그 쪽 기사 버튼으로 바로 바뀌고, `이 호 기사 전체 보기`로 이 호의 기사 목차를 펼쳐 다른 쪽 기사도 눌러 바로 들을 수 있습니다. 한 파일이 두 쪽을 함께 읽는 경우(11월 1챕터 4·5쪽, 12월 1챕터 2·3쪽)는 앞뒤 페이지 사이 무음 구간에서 페이지별 파일 두 개(p04.mp3·p05.mp3, p02-02.mp3·p03.mp3)로 실제로 잘라 두어, 각 쪽이 0초부터 그 쪽 내용만 들려줍니다.
   - **▶ 이어 듣기**: 위쪽 재생 버튼을 누르면 지금 보고 있는 쪽의 자른 기사 음원(들)을 0초부터 차례로 재생합니다. 한 쪽에 기사가 여러 개면 1번 → 2번 기사 순으로 이어지고, 쪽의 마지막 기사가 끝나면 `쪽 자동 넘김`(기본 켜짐)에 따라 다음 쪽으로 넘어가 그 쪽 첫 기사 음원을 0초부터 재생합니다(8쪽 끝나면 정지). 이어 듣는 중에 손으로 쪽을 넘기면 그 쪽 첫 기사 음원을 0초부터 바로 재생하고, 진행 막대는 챕터 전체(기사 길이 합) 기준이며 끌어서 다른 쪽 기사 위치로 이동할 수 있습니다. 통음원(`total.mp3`) 파일은 쓰지 않습니다.
   - 4개 챕터 모두 음원이 있어 "음원 준비 중" 안내는 이제 나오지 않습니다.
2. **📖 단어 학습** — TIME for Kids **공식 단어 PDF**의 전체 단어(12월 1챕터 133 · 12월 2챕터 244 · 11월 1챕터 171 · 11월 2챕터 170개, 총 718개). 플래시카드/단어 목록 전환, **기사 섹션별 보기**(`[EL NIÑO]`, `[STARS IN ACTION!]` 등) + 전체·Power Words·다시 볼 단어 필터, 단어 뜻·기사 섹션·쪽 표시, 목록 위·아래 양쪽의 **📖 모르는 단어 학습하기** 버튼, 🔊 Web Speech 발음 듣기, `✓ 외웠어요 / 🔁 다시 볼래요` 진행 저장. 단어 데이터는 `data/vocab/{호수}.json` 하나만 바꾸면 화면이 그대로 바뀝니다.
   - **본문 예문**: 단어마다 그 기사 지면에 실제로 쓰인 문장을 `example`(강조할 표기는 `exampleWord`)로 넣었습니다(718개 중 642개, 89.4%). 목록 줄에서는 두 줄까지, 플래시카드에서는 **영어 단어 바로 아래**에 보이며 예문 속 해당 단어는 노란 형광펜으로 강조됩니다. 매칭 결과·예문이 없는 단어 목록은 `tools/example_report.md`.
   - **발음**: 카드가 열리면 단어를 자동으로 읽고, **단어를 탭**하면 단어를, **예문을 탭**하면 본문 문장 전체를 읽습니다(문장은 1.0×). 예문/단어 영역에서도 위·아래로 끌면 가림막이 그대로 움직입니다(짧은 탭만 발음).
   - 모르는 단어 학습은 클래스카드식 가림막: **아래로 내리면** 한글 뜻(아는 단어), **버튼이 아닌 플래시카드 영역(뜻 박스·손잡이·카드 여백)에서 위로 쓸어 올리면** 다시 덮이며 모르는 단어로 저장됩니다(짧고 빠른 위로 플릭도 인식).
   - **카드 넘기기**: 카드 위에서 손가락·마우스를 **왼쪽으로 밀면 다음 단어**, **오른쪽으로 밀면 이전 단어**로 넘어갑니다(넘어간 카드는 가림막이 덮인 채 바로 자동 발음 · 카드 아래 버튼 `◀ 이전 / 다음 ▶`과 같은 동작). 처음 움직인 방향을 10px에서 판단해 가로면 카드 넘기기, 세로면 가림막, 8px 미만이면 발음 탭으로 나뉘므로 서로 겹치지 않습니다.
   - **모르는 단어 구간(10~19개)**: 체크한 모르는 단어를 10~19개 크기 구간(`1구간`, `2구간`, …)으로 자동 분배합니다. `n ≤ 19`면 1구간(`n`개), `n ≥ 20`이면 `k = floor(n/10)`구간으로 균등 분배(`base = floor(n/k)`, `rem = n % k` → 앞 `k−rem`개 구간 `base`개, 뒤 `rem`개 구간 `base+1`개): 21개 → `[10, 11]`, 55개 → `[11, 11, 11, 11, 11]`. 처음 체크 단계(학습 시작 전)에서는 추가/해제할 때마다 다시 균등 분배하고, 학습을 시작한 뒤에는 기존 구간을 섞지 않고 새로 체크한 단어를 맨 끝 구간에 넣습니다(맨 끝 구간이 완료 상태면 새 구간 생성, 모든 구간이 완료돼 있으면 새 구간). 구간과 완료(`done`) 여부는 `localStorage`의 `tfk_vocab_chunks_v1_{userId}`에 저장돼 다음 날 접속해도 유지됩니다.
   - **다음 학습 차례 표시**: 목록 위·아래 학습 버튼에 첫 번째 미완료 구간이 `📖 모르는 단어 학습하기 (2구간 · 11개)`처럼 표시됩니다. 구간이 여러 개면 목록 바 아래에 `1구간 ✓`, `2구간`, … 선택 칩이 나오고 기본은 다음 차례 구간이 선택되며, 다른 구간을 눌러 그 구간을 선택·학습할 수도 있습니다.
   - **확인 창 없이 반복 → 0개가 되면 바로 10문항 퀴즈**: 구간 학습에서 한 바퀴를 다 돌았을 때 그 구간에 모르는 단어(`learning`)가 남아 있으면 확인 화면 없이 남은 단어만 다시 큐로 묶어 이어서 카드 학습을 계속합니다. 모르는 단어가 0개가 되면 확인 화면 없이 바로 그 구간 단어 퀴즈(최대 10문항, 구간 단어가 10개 미만이면 있는 개수만큼 · 오답 보기는 같은 챕터 단어 풀에서 채워 4지선다)가 시작됩니다. 구간 퀴즈를 마치면 그 구간을 완료(`done: true`)로 기록하고 다음 차례를 다음 미완료 구간으로 넘기며, 결과 화면에 `📖 다음 구간 학습하기 (2구간 · N개)` 버튼이 나옵니다.
3. **❓ 내용 퀴즈** — 챕터마다 10문항 객관식(지면 내용 기반, 선지 순서는 매번 섞임). 답을 고르면 즉시 채점·해설 표시, 결과·문항별 확인, 점수는 `tfk_quiz_attempts`에 저장. 문항은 **정확한 숫자·개수를 외워야 맞힐 수 있는 암기형이 아니라 “왜 했는지(이유) / 무엇을 했는지(행동) / 어떤 일이 있었는지(내용·사실)”를 묻는 읽기 이해형**으로 내고, 숫자는 해설에서만 다룹니다. 보기 4개는 길이를 비슷하게 맞춰 가장 긴 보기를 찍어 맞히는 일이 없게 하고, 정답 위치도 한쪽에 몰리지 않게 둡니다.
4. **📝 내용 요약** — 챕터별 작성 가이드(단락별 안내·핵심 단어·최소 단어 수) + 학생 요약 입력 + 제출 후 **모범 요약(영어·한국어)** 확인 + `tfk_summaries`에 저장(수정 가능).
5. **✍️ 자기 글쓰기** — 주제별 프롬프트(영어·한국어·힌트·시작 문장) + **🔍 문법·철자 검사**(LanguageTool `https://api.languagetool.org/v2/check`, `language=en-US`) → 오류 문맥/메시지/하이라이트 미리보기 + 제안 원클릭 적용(적용하면 자동 재검사) + `tfk_writings`에 제출 + **선생님 첨삭(교정문·코멘트)** 표시.

## 관리자(`admin`) 화면

로그인하면 바로 관리자 화면이 열립니다. (헤더의 `관리자` 버튼으로 오감)

- **👥 학생 관리** — 새 학생 계정 만들기(`admin_create_student` RPC, 기존 단어장·말하기 영어와 같은 함수), 학생 목록(퀴즈 횟수·최고 점수, 요약/글쓰기 제출·첨삭 여부, 마지막 활동). 각 학생 옆 **`탈퇴`** 버튼으로 로그인을 막고(학습 기록은 보존), 탈퇴한 학생은 흐린 **`탈퇴`** 배지와 **`재가입`** 버튼으로 다시 활성화할 수 있습니다(`admin_set_student_active` RPC, `profiles.is_active`·`withdrawn_at`). 탈퇴 계정으로 로그인하면 즉시 로그아웃되며 "탈퇴 처리된 계정이에요. 선생님께 재가입을 요청해 주세요." 안내가 뜹니다.
- **📚 호수 공개/숨김** — 호수별 스위치. `tfk_issue_visibility`에 저장하며, 끄면 학생 화면에서 즉시 빠집니다(9개월 단위 정리용).
- **📝 제출물 · 첨삭** — 학생·호수를 고르면 퀴즈 기록, 요약 내용, 글쓰기 원문, 단어 학습 현황을 보고 **선생님 교정문·첨삭 코멘트를 입력해 저장**할 수 있습니다. 학생은 글쓰기 탭에서 첨삭을 봅니다.
- **학생 화면 보기** — 관리자가 학생 화면을 미리 볼 수 있고, 이때는 어떤 기록도 저장하지 않습니다. 미리보기 중에는 헤더에 노란 `미리보기` 배지와 `관리자 화면` 버튼이 표시되며(모바일에서는 헤더 아래 얇은 띠), 누르면 관리자 화면으로 돌아갑니다.

## Supabase 설정 (한 번만)

1. Supabase 대시보드(Supabase 프로젝트 `lrshkvzgbxefanylvbrw`) → SQL Editor.
2. `setup_tfk_tables.sql` 전체를 붙여 넣고 RUN. (여러 번 실행해도 안전)
   - 만드는 표: `tfk_issue_visibility`, `tfk_quiz_attempts`, `tfk_summaries`, `tfk_writings`, `tfk_vocab_progress` (모두 `tfk_` 접두사)
   - RLS: 학생은 자기 기록만, `admin`(profiles.is_admin)은 전체 조회 + 글쓰기 첨삭 수정 + 공개 여부 수정.
   - 학생이 글쓰기 첨삭 칸을 바꾸지 못하도록 트리거(`tfk_writings_guard`)로 보호합니다.
   - 쓰는 함수: `tfk_is_admin()`, `tfk_touch_updated_at()`, `tfk_guard_writing_teacher_fields()`, `admin_set_student_active(uuid, boolean)`(학생 탈퇴·재가입).
   - 학생 탈퇴·재가입용으로 공유 `profiles` 표에 `is_active boolean not null default true`, `withdrawn_at timestamptz` 컬럼을 추가합니다(`add column if not exists`).
3. **SQL을 실행하기 전에도** 앱은 열리고, 기록은 그 기기(localStorage)에 임시 저장되며 안내 문구가 뜹니다. 관리자 화면에는 `setup_tfk_tables.sql`을 실행하라는 안내가 표시됩니다.

## 새 호수 추가하기

1. 스캔 PDF의 16쪽을 두 챕터(8쪽+8쪽)로 나눠 `assets/pages/{호수ID}/page-01.jpg … page-08.jpg` 생성(A4 스캔 여백을 잘라낸 잡지 본판만, 가로 1400px progressive JPEG q82):
   ```bash
   python3 tools/build_pages.py "/workspace/attachments/.../새타임지.pdf:2027-01-1:2027-01-2"
   ```
   - 새 스캔은 `tools/build_pages.py`의 `SCAN_CROPS` 표에 쪽별 `(자를 오른쪽 x, 자를 아래쪽 y)`를 추가합니다(스캔 좌표 2456×3483 기준, 왼쪽·위쪽은 보통 페이지가 붙어 있어 그대로 둠).
2. 음원이 있으면 `assets/audio/{호수ID}/` 에 기사별(쪽별) 음원을 넣습니다(아래 `tools/build_audio.py`).
   - 원본은 네이버 MYBOX 'K34' 공유 폴더의 `K34_No{호}*.mp3`(기사별)입니다. `tools/audio_articles.json`에 기사별 파일·지면 쪽·제목을 적고 `python3 tools/build_audio.py --raw <원본폴더> --write` 를 돌리면 96kbps mp3로 넣고 각 기사의 `duration`을 계산해 `data/issues.json`의 `articles`에 씁니다. 한 파일이 두 쪽을 함께 읽으면 그 항목에 `cutFrom`/`cutTo`(초, 실제 문장 사이 무음 구간)를 적어 페이지별 파일 두 개로 잘라 저장합니다(통음원 `*_Total.mp3`는 쓰지 않습니다).
3. `data/issues.json`에 호수 항목 추가(달·챕터·제목·잡지 호수·날짜·accent 색).
4. `data/vocab/{호수ID}.json` (공식 단어 PDF 전체), `data/quiz/{호수ID}.json` (10문항), `data/summary/{호수ID}.json`, `data/writing/{호수ID}.json` 작성.
   - 단어 PDF가 오면 `data/vocab/{호수ID}.json`의 `words` 배열만 교체하면 됩니다. 공식 단어 PDF 기준 형식(뜻은 PDF의 한국어 뜻, `page`는 지면 쪽, `section`은 기사 제목, `powerWord`는 Power Word 표시):
     ```json
     { "source": "…", "vocabSource": "TIME for Kids Official Vocabulary · …", "words": [
       { "id": "aquarium", "word": "aquarium", "meaning": "수족관, 어항",
         "section": "STARS IN ACTION!", "part": "TIME for Kids SERVICE STARS",
         "page": "2-3", "powerWord": false } ] }
     ```
   - 같은 챕터에 같은 단어가 여러 기사에 또 나오면 `id`가 `word` → `word~2`, `word~3`으로 구분됩니다(진행 저장 키는 `id`). `pos`·`meaningEn`·`example`(`exampleWord`)·`exampleKo`가 있는 자료도 화면에 그대로 표시됩니다.
   - 본문 예문은 `python3 tools/build_examples.py --write`로 만듭니다. 스캔 지면 32쪽을 옮겨 적은 `tools/pagetext/{호수}-pNN.txt`를 읽어, 단어의 `section` → 그 기사 쪽 → 호수 전체 순서로 문장을 찾고 `example`·`exampleWord`를 채웁니다(굴절형·어근 매칭 포함). 지면에 없는 단어는 비워 두고 `tools/example_report.md`에 남깁니다. 공식 단어장 PDF는 EDITION 3-6, 스캔 지면은 EDITION 3-4라 3-6판에만 있는 단어(718개 중 76개)는 예문이 없습니다.
5. `python3 tools/build_data.py`는 호수 목록·퀴즈·요약·글쓰기 데이터를 다시 만드는 스크립트입니다(단어 JSON은 건드리지 않습니다).
6. `python3 tools/test_app.py` → 통과 확인 후 커밋·푸시.

## 파일 구조

```
index.html               앱 화면 (로그인 · 학생 5탭 · 관리자)
css/style.css            스타일 (데스크톱 · 모바일 서랍 메뉴)
js/config.js             Supabase 주소·anon 키
js/app.js                로그인 · 화면 · 저장 · 관리자 · LanguageTool
manifest.webmanifest     PWA 매니페스트
sw.js                    서비스 워커(앱 껍데기·쪽 이미지·음원 캐시)
icons/icon-192.png, icon-512.png, apple-touch-icon.png, favicon.png
data/issues.json         연도 → 달 → 챕터(호수) 목록
data/vocab|quiz|summary|writing/{호수ID}.json
assets/pages/{호수ID}/page-01..08.jpg    (각 8쪽, 스캔 여백 크롭 · 가로 1400px progressive JPEG)
assets/audio/{호수ID}/p01-cover.mp3, p02.mp3 … (96kbps · 기사별/쪽별, 통음원 없음)
tools/build_audio.py      기사별 mp3 인코딩 + 두 쪽 공용 파일 페이지별 분할(cutFrom/cutTo) + 길이 계산
tools/audio_articles.json 기사별 음원 원본 파일 → 기사 제목·지면 쪽 매핑
tools/audio_map.json      build_audio.py 계산 결과(참고용)
setup_tfk_tables.sql     Supabase 테이블·RLS·트리거·권한
tools/build_pages.py     PDF → 쪽 이미지 (스캔 여백 크롭 + 1400px JPEG)
tools/build_examples.py  지면 텍스트(work/tfk_text) → 단어별 본문 예문(example) 채우기
tools/example_report.md  본문 예문 매칭 결과·예문 없는 단어 목록
tools/build_data.py      이번 4챕터 데이터 생성 스크립트
tools/test_app.py        Playwright 점검 (로컬 296개 항목 + --live 라이브 점검)
screenshots/             점검 스크린샷 · test_report.json
```

## 점검

```bash
python3 tools/test_app.py          # 로컬 서버 + 가짜 Supabase로 전체 흐름 296개 항목
python3 tools/test_app.py --live   # 배포된 GitHub Pages 라이브 화면 (데스크톱·모바일)
```

실제 계정·실제 기록은 시험하지 않습니다. Playwright가 `supabase-js` 요청과 LanguageTool 요청만 시험용 응답으로 바꿔 끼웁니다.
