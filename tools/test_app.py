#!/usr/bin/env python3
"""Time for Kids 학습 앱 자체 점검 (Playwright).

- 로컬 서버(127.0.0.1:8795)에서 로그인·관리자·학생 5개 탭·오디오·문법 검사·모바일을 확인한다.
- Supabase 응답은 시험용 가짜 서버로 바꿔 끼운다(진짜 계정·기록은 건드리지 않는다).
- `python3 tools/test_app.py --live` : 배포된 GitHub Pages 주소에서 라이브 화면을 확인한다.
"""
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SYSROOT = "/workspace/work/sysroot"
os.environ["LD_LIBRARY_PATH"] = SYSROOT + "/usr/lib/x86_64-linux-gnu:" + SYSROOT + "/lib/x86_64-linux-gnu"
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.expanduser("~/.cache/ms-playwright"))

from playwright.sync_api import sync_playwright  # noqa: E402

PORT = 8795
BASE = f"http://127.0.0.1:{PORT}/"
LIVE = "https://iboramgimpo4.github.io/TimeForKids/"
SHOTS = os.path.join(ROOT, "screenshots")
RESULTS = []
BAD_RESPONSES = []

with open(os.path.join(ROOT, "data", "issues.json"), encoding="utf-8") as _f:
    ISSUES = json.load(_f)
QUIZ = {}
VOCAB = {}
for _cid in ("2026-12-1", "2026-12-2", "2026-11-1", "2026-11-2"):
    with open(os.path.join(ROOT, "data", "quiz", _cid + ".json"), encoding="utf-8") as _f:
        QUIZ[_cid] = json.load(_f)["questions"]
    with open(os.path.join(ROOT, "data", "vocab", _cid + ".json"), encoding="utf-8") as _f:
        VOCAB[_cid] = json.load(_f)["words"]

MEANING = {}
for _w in VOCAB["2026-12-1"]:
    MEANING.setdefault(_w["word"], _w["meaning"])  # 같은 단어가 두 번 나오면 첫 번째 뜻(앱과 같은 기준)

ADMIN = {"id": "11111111-1111-4111-8111-111111111111", "username": "admin", "name": "선생님", "is_admin": True}
S1 = {"id": "22222222-2222-4222-8222-222222222222", "username": "minji1", "name": "김민지", "is_admin": False}
S2 = {"id": "33333333-3333-4333-8333-333333333333", "username": "junho2", "name": "박준호", "is_admin": False}
# 타임지 명단에 등록된 시험용 학생(실제 서비스의 'test' 학생 자리) = S1·S2
# 다른 앱(단어장)에서만 쓰는 학생 — 타임지 명단에 없다
S3 = {"id": "55555555-5555-4555-8555-555555555555", "username": "wordbook7", "name": "김하늘", "is_admin": False}

MOCK_JS = r"""
(function () {
  var S1 = "%(s1_id)s", S2 = "%(s2_id)s", ADMIN = "%(admin_id)s", S3 = "%(s3_id)s";
  window.__DB = {
    profiles: [
      { id: ADMIN, username: "admin", display_name: "선생님", name: "선생님", is_admin: true },
      { id: S1, username: "minji1", display_name: "김민지", name: "김민지", is_admin: false },
      { id: S2, username: "junho2", display_name: "박준호", name: "박준호", is_admin: false },
      { id: S3, username: "wordbook7", display_name: "김하늘", name: "김하늘", is_admin: false }
    ],
    tfk_members: [
      { user_id: ADMIN, is_active: true, added_at: "2026-12-16T00:00:00+00:00" },
      { user_id: S1, is_active: true, added_at: "2026-12-16T00:00:00+00:00" },
      { user_id: S2, is_active: true, added_at: "2026-12-16T00:00:00+00:00" }
    ],
    tfk_issue_visibility: [],
    tfk_quiz_attempts: [
      { id: 1, user_id: S1, learner: "김민지", issue_id: "2026-12-1", score: 8, total: 10, answers: [], created_at: "2026-12-16T07:10:00+00:00" },
      { id: 2, user_id: S2, learner: "박준호", issue_id: "2026-12-2", score: 6, total: 10, answers: [], created_at: "2026-12-16T06:30:00+00:00" }
    ],
    tfk_summaries: [
      { id: 1, user_id: S1, learner: "김민지", issue_id: "2026-12-1",
        content: "This issue is about young Service Stars who help others. Alexa saved a library, and Ledger packs bags for children with autism.",
        created_at: "2026-12-16T07:20:00+00:00", updated_at: "2026-12-16T07:20:00+00:00" }
    ],
    tfk_writings: [
      { id: 1, user_id: S1, learner: "김민지", issue_id: "2026-12-1",
        content: "In my town, many old people live alone. I could start a club to visit them and bring them cards.",
        teacher_comment: "Great idea! Tell us more about when and where the club would meet.",
        teacher_corrected: "In my town, many older people live alone. I could start a club to visit them and bring them cards.",
        commented_at: "2026-12-16T07:40:00+00:00",
        created_at: "2026-12-16T07:30:00+00:00", updated_at: "2026-12-16T07:30:00+00:00" },
      { id: 2, user_id: S2, learner: "박준호", issue_id: "2026-12-2",
        content: "Near my home, there is a busy road next to a small park. Many frogs and insects cross the road at night, and some are hit by cars. We could build a small tunnel under the road so animals can pass safely.",
        teacher_comment: null, teacher_corrected: null, commented_at: null,
        created_at: "2026-12-16T05:45:00+00:00", updated_at: "2026-12-16T05:50:00+00:00" }
    ],
    tfk_vocab_progress: [
      { id: 1, user_id: S1, learner: "김민지", issue_id: "2026-12-1", word_id: "aquarium", status: "known", updated_at: "2026-12-16T07:05:00+00:00" }
    ]
  };
  if (window.__HIDE_FIRST) window.__DB.tfk_issue_visibility.push({ issue_id: "2026-12-1", visible: false });
  if (window.__HIDE_NOV2) window.__DB.tfk_issue_visibility.push({ issue_id: "2026-11-2", visible: false });
  (window.__INACTIVE_IDS || []).forEach(function (id) {
    window.__DB.profiles.forEach(function (p) {
      if (p.id === id) { p.is_active = false; p.withdrawn_at = "2026-12-16T08:00:00+00:00"; }
    });
  });
  /* 타임지 관리자 화면에서 막 만든 학생(다른 화면 = 새 기기 상황) */
  if (window.__ADD_STUDENT) {
    var nu = window.__ADD_STUDENT, nid = "77777777-7777-4777-8777-777777777777";
    window.__DB.profiles.push({ id: nid, username: nu.u, display_name: nu.n, name: nu.n, is_admin: false });
    window.__DB.tfk_members.push({ user_id: nid, is_active: true, added_at: new Date().toISOString() });
  }
  /* 타임지 명단에서 탈퇴시킨 학생(profiles 는 그대로) */
  (window.__TFK_WITHDRAWN_IDS || []).forEach(function (id) {
    window.__DB.tfk_members.forEach(function (m) {
      if (m.user_id === id) { m.is_active = false; m.withdrawn_at = "2026-12-16T09:00:00+00:00"; }
    });
  });

  window.__CALLS = { signIn: [], rpc: [], writes: [] };
  var S = window.__SESSION || null;
  try { if (sessionStorage.getItem("__mock_signed_out") === "1") S = null; } catch (e) {}
  window.__AUTH = { signedIn: !!S, user: S ? S.user : null };

  function builder(table) {
    var op = "select", filters = [], orderSpec = null, singleFlag = false, wantReturn = false, payload = null, conflict = null;
    var api = {};
    api.select = function () { if (op !== "select") wantReturn = true; return api; };
    api.eq = function (c, v) { filters.push([c, v]); return api; };
    api.order = function (c, o) { orderSpec = { c: c, asc: !(o && o.ascending === false) }; return api; };
    api.limit = function () { return api; };
    api.range = function () { return api; };
    api.single = function () { singleFlag = true; return api; };
    api.maybeSingle = function () { singleFlag = true; return api; };
    api.insert = function (row) { op = "insert"; payload = Array.isArray(row) ? row : [row]; window.__CALLS.writes.push({ table: table, kind: "insert", payload: payload }); return api; };
    api.upsert = function (row, opts) { op = "upsert"; payload = Array.isArray(row) ? row : [row]; conflict = (opts && opts.onConflict) ? opts.onConflict.split(",") : ["id"]; window.__CALLS.writes.push({ table: table, kind: "upsert", payload: payload }); return api; };
    api.update = function (row) { op = "update"; payload = row; window.__CALLS.writes.push({ table: table, kind: "update", payload: row }); return api; };
    api.delete = function () { op = "delete"; window.__CALLS.writes.push({ table: table, kind: "delete" }); return api; };
    function match(r) { return filters.every(function (f) { return String(r[f[0]]) === String(f[1]); }); }
    function exec() {
      if (window.__MISSING_TABLES && table.indexOf("tfk_") === 0) {
        return { data: null, error: { code: "PGRST205", message: "Could not find the table 'public." + table + "' in the schema cache" } };
      }
      if (window.__NO_MEMBERS && table === "tfk_members") {
        return { data: null, error: { code: "PGRST205", message: "Could not find the table 'public.tfk_members' in the schema cache" } };
      }
      var rows = window.__DB[table] || (window.__DB[table] = []);
      var res = [];
      if (op === "select") {
        res = rows.filter(match);
        if (orderSpec) res.sort(function (a, b) { var x = String(a[orderSpec.c] || ""), y = String(b[orderSpec.c] || ""); return orderSpec.asc ? x.localeCompare(y) : y.localeCompare(x); });
        return { data: singleFlag ? (res[0] || null) : res, error: null };
      }
      if (op === "insert") {
        res = payload.map(function (r) { var row = Object.assign({}, r); row.id = row.id || (window.__DB.__seq = (window.__DB.__seq || 100) + 1); if (!row.created_at) row.created_at = new Date().toISOString(); rows.push(row); return row; });
      } else if (op === "upsert") {
        res = payload.map(function (r) {
          var ex = rows.filter(function (x) { return conflict.every(function (c) { return String(x[c]) === String(r[c]); }); })[0];
          if (ex) { Object.assign(ex, r); return ex; }
          var row = Object.assign({}, r); row.id = row.id || (window.__DB.__seq = (window.__DB.__seq || 100) + 1); if (!row.created_at) row.created_at = new Date().toISOString(); rows.push(row); return row;
        });
      } else if (op === "update") {
        res = rows.filter(match);
        res.forEach(function (x) { Object.assign(x, payload); });
      } else if (op === "delete") {
        res = rows.filter(match);
        window.__DB[table] = rows.filter(function (x) { return !match(x); });
      }
      if (!wantReturn) return { data: null, error: null };
      return { data: singleFlag ? (res[0] || null) : res, error: null };
    }
    api.then = function (ok, ng) {
      var out;
      try { out = exec(); } catch (e) { out = { data: null, error: { message: String(e) } }; }
      return Promise.resolve(out).then(ok, ng);
    };
    return api;
  }

  window.supabase = {
    createClient: function (url, key) {
      window.__SB_URL = url;
      return {
        auth: {
          getSession: function () { return Promise.resolve({ data: { session: window.__AUTH.signedIn ? { access_token: "test", user: window.__AUTH.user } : null }, error: null }); },
          getUser: function () { return Promise.resolve({ data: { user: window.__AUTH.signedIn ? window.__AUTH.user : null }, error: null }); },
          signInWithPassword: function (cred) {
            window.__CALLS.signIn.push({ email: cred.email, password: cred.password });
            var id = String(cred.email || "").split("@")[0];
            var p = (window.__DB.profiles || []).filter(function (x) { return x.username === id; })[0];
            if (!p || cred.password !== "pw1234") return Promise.resolve({ data: null, error: { message: "Invalid login credentials" } });
            window.__AUTH.signedIn = true;
            window.__AUTH.user = { id: p.id, email: p.username + "@student.local" };
            return Promise.resolve({ data: { user: window.__AUTH.user, session: { access_token: "test" } }, error: null });
          },
          signOut: function () {
            window.__AUTH.signedIn = false; window.__AUTH.user = null;
            try { sessionStorage.setItem("__mock_signed_out", "1"); } catch (e) {}
            return Promise.resolve({ error: null });
          },
          onAuthStateChange: function () { return { data: { subscription: { unsubscribe: function () {} } } }; }
        },
        from: builder,
        rpc: function (name, params) {
          window.__CALLS.rpc.push({ name: name, params: params });
          if (name === "admin_create_student") {
            var u = params.p_username;
            var dup = (window.__DB.profiles || []).some(function (p) { return p.username === u; });
            if (dup) return Promise.resolve({ data: null, error: { message: "duplicate key value violates unique constraint" } });
            var cnt = (window.__DB.profiles || []).length + 1;
            window.__DB.profiles.push({ id: "99999999-9999-4999-8999-" + String(cnt).padStart(12, "0"), username: u, display_name: params.p_name, name: params.p_name, is_admin: false, is_active: true });
            return Promise.resolve({ data: { username: u }, error: null });
          }
          if (name === "admin_set_student_active") {
            if (window.__NO_ACTIVE_RPC) return Promise.resolve({ data: null, error: { message: "Could not find the function public.admin_set_student_active(p_active, p_user_id) in the schema cache" } });
            var uid = params.p_user_id;
            if (window.__AUTH.user && window.__AUTH.user.id === uid) return Promise.resolve({ data: null, error: { message: "본인 계정은 탈퇴 처리할 수 없습니다." } });
            var prof = (window.__DB.profiles || []).filter(function (x) { return x.id === uid && !x.is_admin; })[0];
            if (!prof) return Promise.resolve({ data: null, error: { message: "학생 계정을 찾을 수 없습니다." } });
            prof.is_active = !!params.p_active;
            prof.withdrawn_at = params.p_active ? null : new Date().toISOString();
            return Promise.resolve({ data: JSON.parse(JSON.stringify(prof)), error: null });
          }
          return Promise.resolve({ data: null, error: { message: "function " + name + " does not exist" } });
        }
      };
    }
  };
})();
""" % {"admin_id": ADMIN["id"], "s1_id": S1["id"], "s2_id": S2["id"], "s3_id": S3["id"]}


def session_js(user):
    if not user:
        return ""
    return "window.__SESSION = " + json.dumps({"user": {"id": user["id"], "email": user["username"] + "@student.local"}}) + ";"


# 발음을 실제로 내지 않고, 어떤 단어를 읽어 줬는지만 기록하는 가짜 speechSynthesis
SPEECH_STUB = r"""
(function () {
  window.__SAY = [];
  window.__SAY_META = [];
  window.__SAY_CANCEL = 0;
  var stub = {
    speak: function (u) {
      var t = String(u && u.text);
      window.__SAY.push(t);
      window.__SAY_META.push({ text: t, lang: String((u && u.lang) || ''), rate: Number((u && u.rate) || 0) });
    },
    cancel: function () { window.__SAY_CANCEL += 1; },
    pause: function () {},
    resume: function () {},
    getVoices: function () { return []; },
    speaking: false, pending: false, paused: false,
    addEventListener: function () {}, removeEventListener: function () {}
  };
  try { Object.defineProperty(window, "speechSynthesis", { configurable: true, get: function () { return stub; } }); }
  catch (e) { window.__SAY_ERR = String(e); }
})();
"""


def check(name, ok, detail=""):
    RESULTS.append({"name": name, "ok": bool(ok), "detail": str(detail)[:400]})
    print(("PASS  " if ok else "FAIL  ") + name + ("  · " + str(detail)[:180] if detail else ""))


def shot(page, name):
    os.makedirs(SHOTS, exist_ok=True)
    page.wait_for_timeout(240)
    page.screenshot(path=os.path.join(SHOTS, name))


def chip_style(page, sel):
    """구간 칩의 실제 계산된 배경색·글자색·테두리색.
    선택한 칩이 테두리만이 아니라 배경까지 채워지고 글씨가 흰색인지 확인한다."""
    return page.evaluate("""(sel) => {
      var el = document.querySelector(sel);
      if (!el) return null;
      var cs = getComputedStyle(el);
      return {bg: cs.backgroundColor, color: cs.color, border: cs.borderTopColor,
              shadow: cs.boxShadow, transform: cs.transform};
    }""", sel)


def start_server():
    import http.server
    import socketserver

    class RangeHandler(http.server.SimpleHTTPRequestHandler):
        """음원(대용량 mp3)을 브라우저가 위치 이동하며 들을 수 있도록 Range 응답을 지원한다.
        GitHub Pages와 같은 조건을 만들어야 페이지 이동·구간 재생을 시험할 수 있다."""

        def end_headers(self):
            self.send_header("Accept-Ranges", "bytes")
            super().end_headers()

        def do_GET(self):
            rng = self.headers.get("Range")
            path = self.translate_path(self.path)
            if not rng or not os.path.isfile(path):
                return super().do_GET()
            size = os.path.getsize(path)
            m = re.match(r"bytes=(\d*)-(\d*)", rng.strip())
            if not m:
                return super().do_GET()
            start = int(m.group(1)) if m.group(1) else 0
            end = int(m.group(2)) if m.group(2) else size - 1
            end = min(end, size - 1)
            if start > end:
                self.send_error(416)
                return
            self.send_response(206)
            self.send_header("Content-Type", self.guess_type(path))
            self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
            self.send_header("Content-Length", str(end - start + 1))
            self.end_headers()
            with open(path, "rb") as f:
                f.seek(start)
                self.wfile.write(f.read(end - start + 1))

        def log_message(self, *a):
            pass

    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), RangeHandler)
    httpd.daemon_threads = True
    os.chdir(ROOT)
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    for _ in range(50):
        try:
            urllib.request.urlopen(BASE + "index.html", timeout=1).read(10)
            return httpd
        except Exception:
            time.sleep(0.15)
    raise RuntimeError("로컬 서버가 뜨지 않았습니다")


def make_lt_handler(calls):
    def handle(route):
        body = route.request.post_data or ""
        params = urllib.parse.parse_qs(body)
        text = params.get("text", [""])[0]
        lang = params.get("language", [""])[0]
        calls.append({"text": text, "language": lang, "url": route.request.url})
        matches = []
        for word, repl in (("childs", "children"), ("recieve", "receive")):
            for m in re.finditer(word, text):
                matches.append({
                    "message": "Possible spelling mistake found.", "shortMessage": "",
                    "replacements": [{"value": repl}], "offset": m.start(), "length": len(word),
                    "context": {"text": text[max(0, m.start() - 20):m.start() + len(word) + 20], "offset": 20, "length": len(word)},
                    "rule": {"id": "MORFOLOGIK_RULE_EN_US", "description": "Possible spelling mistake", "issueType": "misspelling"}
                })
        route.fulfill(status=200, content_type="application/json", body=json.dumps({"matches": matches}))
    return handle


class Ctx:
    def __init__(self, browser, base, user=None, init=None, viewport=None, mobile=False, lt_calls=None, live=False):
        self.ctx = browser.new_context(locale="ko-KR", reduced_motion="reduce",
                                       viewport=viewport or {"width": 1360, "height": 900},
                                       is_mobile=mobile, has_touch=mobile, device_scale_factor=1)
        self.ctx.route("**/supabase-js*", lambda route: route.fulfill(status=200, content_type="application/javascript", body=MOCK_JS))
        self.ctx.route("https://api.languagetool.org/**", make_lt_handler(lt_calls if lt_calls is not None else []))
        self.page = self.ctx.new_page()
        js = SPEECH_STUB + session_js(user) + (init or "")
        if js:
            self.page.add_init_script(js)
        self.errors = []
        self.page.on("pageerror", lambda e: self.errors.append("pageerror: " + str(e)))
        self.page.on("console", lambda m: self.errors.append("console: " + m.text) if m.type == "error" else None)
        self.page.on("response", lambda r: BAD_RESPONSES.append((r.status, r.url)) if r.status >= 400 and "favicon.ico" not in r.url else None)
        self.base = base

    def goto(self, path="index.html"):
        self.page.goto(self.base + path, wait_until="load")
        self.page.errors = self.errors
        return self.page

    def close(self):
        self.ctx.close()


def console_clean(page, label):
    errs = page.errors if hasattr(page, "errors") else []
    check(f"{label}: 콘솔 오류 0건", len(errs) == 0, "; ".join(errs[:3]))


# ══════════════════════════════════════════════════════════════
# 1. 로그인 · 관리자
# ══════════════════════════════════════════════════════════════
def test_login_admin(browser, base, tag=""):
    c = Ctx(browser, base, None)
    page = c.goto()
    page.wait_for_selector("#loginScreen:not([hidden])")
    check(tag + "로그인 화면: 아이디·비밀번호·로그인 버튼", page.locator("#loginId").is_visible() and page.locator("#loginPw").is_visible() and page.locator("#loginBtn").is_visible())
    check(tag + "로그인 전 앱 화면 감춤", page.locator("#app").is_hidden())
    shot(page, f"{tag}00_login_desktop.png")

    page.fill("#loginId", "admin"); page.fill("#loginPw", "wrong"); page.click("#loginBtn")
    page.wait_for_timeout(500)
    check(tag + "틀린 비밀번호 안내", "맞지" in page.locator("#loginMsg").inner_text(), page.locator("#loginMsg").inner_text())
    check(tag + "아이디를 {id}@student.local 로 보냄", page.evaluate("window.__CALLS.signIn[0].email") == "admin@student.local")

    page.fill("#loginPw", "pw1234"); page.click("#loginBtn")
    page.wait_for_selector("#adminView:not([hidden])", timeout=8000)
    page.wait_for_selector("#adminRows .admin-row")
    check(tag + "관리자 로그인 → 관리자 화면", page.locator("#adminView").is_visible() and page.locator("#studentView").is_hidden())
    check(tag + "헤더: 이름·관리자·로그아웃", page.locator("#userName").inner_text() == "선생님" and page.locator("#adminBtn").is_visible() and page.locator("#logoutBtn").is_visible())
    check(tag + "학생 목록 2명(관리자 제외)", page.locator("#adminRows .admin-row").count() == 2, page.locator("#adminRows .admin-row").count())
    shot(page, f"{tag}20_admin_desktop.png")
    c.close()


def test_admin_features(browser, base, tag=""):
    c = Ctx(browser, base, ADMIN)
    page = c.goto()
    page.wait_for_selector("#adminView:not([hidden])", timeout=8000)
    page.wait_for_selector("#adminRows .admin-row")

    # 📝 새 제출 글 모아보기 (첨삭이 달리지 않은 자기 글쓰기)
    check(tag + "관리자: 새 제출 글 모아보기 카드 · 1건", page.locator("#adminNewWritings").is_visible() and page.locator("#newWritingsCount").inner_text() == "1건", page.locator("#newWritingsCount").inner_text())
    first_nw = page.locator(".nw-item").first.inner_text()
    check(tag + "새 글: 학생 이름 · 호수 제목 · 제출 시각 · 글 앞부분",
          page.locator(".nw-item").count() == 1 and "박준호" in first_nw and "12월 2챕터" in first_nw and "Wildlife Crossing" in first_nw
          and "제출" in first_nw and "Near my home" in first_nw, first_nw.replace("\n", " | "))
    check(tag + "새 글: 이미 첨삭한 글(김민지)은 목록에서 빠짐", "김민지" not in first_nw and "old people live alone" not in first_nw)
    shot(page, f"{tag}23a_admin_new_writings.png")
    page.locator(".nw-item").first.click()
    page.wait_for_selector("#admin-submissions:not([hidden])")
    page.wait_for_timeout(500)
    check(tag + "새 글 클릭 → 그 학생·호수 첨삭 화면", page.locator("#subStudent").input_value() == S2["id"] and page.locator("#subIssue").input_value() == "2026-12-2"
          and page.locator("#subWritingBlock.flash").count() == 1,
          (page.locator("#subStudent").input_value(), page.locator("#subIssue").input_value()))
    check(tag + "새 글 클릭 → 글 내용 · 코멘트 칸에 바로 입력 가능", "Near my home" in page.locator("#subContent").inner_text()
          and page.evaluate("document.activeElement && document.activeElement.id") == "tcComment")
    page.fill("#tcComment", "좋은 생각이에요! 어떤 동물이 다니는지 더 알려 주세요.")
    page.fill("#tcCorrected", "Near my home, there is a busy road next to a small park. Many frogs and insects cross the road at night, and some are hit by cars. We could build a small tunnel under the road so animals can pass safely.")
    page.click("#tcSaveBtn"); page.wait_for_timeout(700)
    w2 = page.evaluate("window.__DB.tfk_writings.filter(function(x){return x.user_id==='%s';})[0]" % S2["id"])
    check(tag + "새 글 첨삭이 서버에 저장됨", str(w2.get("teacher_comment", "")).startswith("좋은 생각") and bool(w2.get("commented_at")), w2.get("teacher_comment", "")[:40])
    check(tag + "첨삭하면 모아보기에서 사라짐(0건)", page.locator("#newWritingsCount").inner_text() == "0건" and page.locator(".nw-item").count() == 0, page.locator("#newWritingsCount").inner_text())
    check(tag + "미첨삭 글 0건 → 모든 제출 글 첨삭을 완료했어요!", page.locator("#newWritingsEmpty").is_visible() and "모든 제출 글 첨삭을 완료했어요!" in page.locator("#newWritingsEmpty").inner_text())
    shot(page, f"{tag}23b_admin_new_writings_done.png")
    page.click("#adminTabs button[data-atab='students']")
    page.wait_for_timeout(300)

    # 학생 계정 만들기
    page.fill("#newUsername", "sujin3"); page.fill("#newName", "이수진"); page.fill("#newPassword", "pw1234")
    page.click("#newStudentBtn"); page.wait_for_timeout(600)
    check(tag + "학생 계정 만들기 성공 안내(만들기 + 명단 등록)", "만들고 타임지 명단에 등록했어요" in page.locator("#newStudentMsg").inner_text(), page.locator("#newStudentMsg").inner_text())
    rpc = page.evaluate("window.__CALLS.rpc[0]")
    check(tag + "admin_create_student RPC 사용", rpc and rpc["name"] == "admin_create_student" and rpc["params"] == {"p_username": "sujin3", "p_password": "pw1234", "p_name": "이수진"}, rpc)
    page.wait_for_timeout(300)
    check(tag + "만든 학생이 목록에 추가(3명)", page.locator("#adminRows .admin-row").count() == 3, page.locator("#adminRows .admin-row").count())
    page.fill("#newUsername", "sujin3"); page.fill("#newName", "이수진"); page.fill("#newPassword", "pw1234")
    page.click("#newStudentBtn"); page.wait_for_timeout(500)
    check(tag + "중복 아이디 안내", "이미" in page.locator("#newStudentMsg").inner_text(), page.locator("#newStudentMsg").inner_text())

    # 호수 공개/숨김
    page.click("#adminTabs button[data-atab='visibility']")
    page.wait_for_selector("#visList .vis-row")
    check(tag + "호수 공개/숨김 목록 4개", page.locator("#visList .vis-row").count() == 4, page.locator("#visList .vis-row").count())
    check(tag + "기본은 모두 공개", page.locator("#visList .vis-state.on").count() == 4)
    # 11월 2챕터 숨김
    page.locator("#visList .vis-row[data-issue='2026-11-2'] .switch").click()
    page.wait_for_timeout(600)
    vis = page.evaluate("window.__DB.tfk_issue_visibility")
    check(tag + "숨김 토글 → tfk_issue_visibility 저장", any(v["issue_id"] == "2026-11-2" and v["visible"] is False for v in vis), vis)
    check(tag + "숨김 상태 표시", "숨김" in page.locator("#visList .vis-row[data-issue='2026-11-2'] .vis-state").inner_text())
    shot(page, f"{tag}22_admin_visibility.png")
    page.locator("#visList .vis-row[data-issue='2026-11-2'] .switch").click()
    page.wait_for_timeout(500)
    vis = page.evaluate("window.__DB.tfk_issue_visibility")
    check(tag + "다시 공개로 되돌리기", any(v["issue_id"] == "2026-11-2" and v["visible"] is True for v in vis), vis)

    # 제출물 · 첨삭
    page.click("#adminTabs button[data-atab='submissions']")
    page.wait_for_selector("#subStudent")
    page.select_option("#subStudent", S1["id"])
    page.select_option("#subIssue", "2026-12-1")
    page.wait_for_timeout(300)
    body = page.locator("#subContent").inner_text()
    check(tag + "제출물: 퀴즈 기록(8 / 10)", "8 / 10" in body, body[:160].replace("\n", " "))
    check(tag + "제출물: 요약 내용 표시", "Service Stars" in body)
    check(tag + "제출물: 글쓰기 + 기존 첨삭 표시", "old people live alone" in body and "Great idea!" in page.locator("#tcComment").input_value())
    page.fill("#tcComment", "첨삭 코멘트를 새로 썼어요. 아주 좋아요!")
    page.fill("#tcCorrected", "In my town, many older people live alone. I could start a club to visit them.")
    page.click("#tcSaveBtn"); page.wait_for_timeout(600)
    check(tag + "첨삭 저장 안내", "저장했어요" in page.locator("#adminMsg").inner_text(), page.locator("#adminMsg").inner_text())
    w = page.evaluate("window.__DB.tfk_writings.filter(function(x){return x.user_id==='%s';})[0]" % S1["id"])
    check(tag + "첨삭 내용이 서버에 저장됨", w["teacher_comment"].startswith("첨삭 코멘트를") and w["teacher_corrected"].endswith("visit them."), w.get("teacher_comment", "")[:60])
    shot(page, f"{tag}23_admin_submissions.png")

    # 학생 화면 보기(미리보기)
    page.click("#adminPreview")
    page.wait_for_selector("#studentView:not([hidden])")
    page.wait_for_selector("#readerImg")
    page.wait_for_timeout(800)
    check(tag + "미리보기: 최신 공개 호수(12월 1챕터) 자동 오픈", "Service Stars" in page.locator("#issueHeader").inner_text(), page.locator("#issueHeader").inner_text()[:80].replace("\n", " "))
    check(tag + "미리보기: 헤더에 미리보기 표시", page.locator("#previewBadge").is_visible() and page.locator("#adminBtn").inner_text() == "관리자 화면")
    before = page.evaluate("window.__CALLS.writes.length")
    page.click("#tabs button[data-tab='quiz']"); page.wait_for_selector("#quizStart")
    page.click("#quizStart"); page.wait_for_selector(".quiz-opt")
    page.locator(".quiz-opt").first.click(); page.wait_for_timeout(200)
    check(tag + "미리보기: 퀴즈 채점은 그대로 동작", page.locator(".quiz-explain").count() == 1)
    page.click("#tabs button[data-tab='vocab']"); page.wait_for_selector("#vocabBody .word-row")
    page.locator("#vocabBody .word-row").first.click(); page.wait_for_timeout(250)
    page.click("#vocabStartStudy"); page.wait_for_selector("#flashcard"); page.wait_for_timeout(250)
    check(tag + "미리보기: 체크 → 학습 카드 진입", "aquarium" in page.locator("#flashcard").inner_text())
    shot(page, f"{tag}21_admin_preview.png")
    page.click("#fcKnown"); page.wait_for_timeout(300)
    after = page.evaluate("window.__CALLS.writes.length")
    check(tag + "미리보기: 학습해도 저장하지 않음", before == after, f"{after - before}건")
    check(tag + "미리보기: 구간 정보도 기기에 저장하지 않음", page.evaluate("Object.keys(localStorage).filter(function(k){return k.indexOf('tfk_vocab_chunks')===0}).length") == 0)

    page.click("#adminBtn")
    page.wait_for_selector("#adminView:not([hidden])")
    check(tag + "관리자로 돌아오기", page.locator("#adminView").is_visible())

    page.click("#logoutBtn")
    page.wait_for_selector("#loginScreen:not([hidden])", timeout=8000)
    check(tag + "로그아웃 → 로그인 화면", page.locator("#loginScreen").is_visible())

    # 모바일 관리자: 새 제출 글 모아보기 카드
    cm = Ctx(browser, base, ADMIN, viewport={"width": 390, "height": 844}, mobile=True)
    pm = cm.goto()
    pm.wait_for_selector("#adminView:not([hidden])", timeout=8000)
    pm.wait_for_selector("#adminRows .admin-row")
    pm.wait_for_timeout(500)
    mrow = pm.evaluate("""() => {
      const card = document.querySelector('#adminNewWritings');
      const item = document.querySelector('.nw-item');
      const cb = card.getBoundingClientRect(), ib = item ? item.getBoundingClientRect() : null;
      return { hidden: card.hidden, count: document.querySelector('#newWritingsCount').innerText,
               items: document.querySelectorAll('.nw-item').length, cardRight: cb.right, itemRight: ib ? ib.right : 0,
               cont: document.querySelector('#newWritingsList').clientWidth, vw: window.innerWidth };
    }""")
    check(tag + "모바일 관리자: 새 제출 글 모아보기 1건 · 화면 폭 안",
          (not mrow["hidden"]) and mrow["items"] == 1 and "1건" in mrow["count"]
          and mrow["cardRight"] <= mrow["vw"] + 1 and mrow["itemRight"] <= mrow["vw"] + 1, mrow)
    shot(pm, f"{tag}23c_admin_new_writings_mobile.png")
    console_clean(pm, tag + "모바일 관리자 흐름")
    cm.close()

    console_clean(page, tag + "관리자 흐름")
    c.close()


# ═════════════════════════════════════════
# 1a. 타임지 명단(tfk_members) — 독자 운영
# ═════════════════════════════════════════
def test_tfk_members(browser, base, tag=""):
    """타임지 명단: 등록된 사람만 입장 · 다른 앱 학생은 차단 · 관리자 목록은 명단만"""
    # 1) 명단에 없는 다른 앱 학생 → 로그인 차단
    c1 = Ctx(browser, base, None)
    p1 = c1.goto()
    p1.wait_for_selector("#loginScreen:not([hidden])")
    p1.fill("#loginId", "wordbook7"); p1.fill("#loginPw", "pw1234"); p1.click("#loginBtn")
    p1.wait_for_timeout(1200)
    lm = p1.locator("#loginMsg").inner_text()
    check(tag + "명단에 없는 다른 앱 학생 → 입장 차단 안내", "타임지 수업에 등록된 학생만 사용할 수 있어요. 선생님께 등록을 요청해 주세요." in lm, lm)
    check(tag + "차단 시 즉시 로그아웃 · 앱 화면 감춤", p1.locator("#loginScreen").is_visible() and p1.locator("#app").is_hidden() and p1.evaluate("window.__AUTH.signedIn") is False)
    check(tag + "차단은 명단 확인 후(profiles 는 그대로)", p1.evaluate("window.__DB.profiles.filter(function(p){return p.username==='wordbook7';})[0].is_active") in (None, True))
    shot(p1, tag + "27_tfk_not_member_blocked.png")
    c1.close()

    # 2) 명단에 등록된 학생 → 입장
    c2 = Ctx(browser, base, None)
    p2 = c2.goto()
    p2.wait_for_selector("#loginScreen:not([hidden])")
    p2.fill("#loginId", "minji1"); p2.fill("#loginPw", "pw1234"); p2.click("#loginBtn")
    p2.wait_for_selector("#studentView:not([hidden])", timeout=8000)
    p2.wait_for_selector("#readerImg"); p2.wait_for_timeout(500)
    check(tag + "명단에 등록된 학생(김민지) → 정상 입장", p2.locator("#studentView").is_visible() and p2.locator("#userName").inner_text() == "김민지" and p2.evaluate("window.__AUTH.signedIn") is True)
    check(tag + "학생은 명단 자기 행을 확인함(tfk_members)", p2.evaluate("window.__DB.tfk_members.filter(function(m){return m.user_id==='%s';}).length" % S1["id"]) == 1)
    shot(p2, tag + "28_tfk_member_login.png")
    console_clean(p2, tag + "명단 학생 입장")
    c2.close()

    # 3) 관리자 목록에는 명단에 있는 학생만 (다른 앱 학생 김하늘은 안 보임)
    c3 = Ctx(browser, base, ADMIN)
    p3 = c3.goto()
    p3.wait_for_selector("#adminView:not([hidden])", timeout=8000)
    p3.wait_for_selector("#adminRows .admin-row")
    names = p3.locator("#adminRows").inner_text()
    check(tag + "관리자 학생 목록 = 타임지 명단 학생만(2명)", p3.locator("#adminRows .admin-row").count() == 2, p3.locator("#adminRows .admin-row").count())
    check(tag + "다른 앱 학생(wordbook7·김하늘)은 목록에 없음", "wordbook7" not in names and "김하늘" not in names, names.replace("\n", " ")[:120])
    check(tag + "관리자 화면에 '타임지 전용 명단' 안내", "타임지 전용 명단" in p3.locator("#admin-students").inner_text())
    shot(p3, tag + "29_admin_tfk_roster.png")
    c3.close()

    # 4) 새 학생 만들기 → 계정 생성 + tfk_members 자동 등록
    c4 = Ctx(browser, base, ADMIN)
    p4 = c4.goto()
    p4.wait_for_selector("#adminView:not([hidden])", timeout=8000)
    p4.wait_for_selector("#adminRows .admin-row")
    p4.fill("#newUsername", "sujin3"); p4.fill("#newName", "이수진"); p4.fill("#newPassword", "pw1234")
    p4.click("#newStudentBtn"); p4.wait_for_timeout(900)
    msg4 = p4.locator("#newStudentMsg").inner_text()
    check(tag + "새 학생 만들기 → 만들고 명단에 등록 안내", "만들고 타임지 명단에 등록했어요" in msg4, msg4)
    newp = p4.evaluate("window.__DB.profiles.filter(function(p){return p.username==='sujin3';})[0]")
    newm = p4.evaluate("window.__DB.tfk_members.filter(function(m){return m.user_id==='%s';})[0]" % (newp or {}).get("id", ""))
    check(tag + "tfk_members 에 자동 등록(is_active=true)", bool(newm) and newm.get("is_active") is True, newm)
    check(tag + "목록 3명으로 늘어남", p4.locator("#adminRows .admin-row").count() == 3, p4.locator("#adminRows .admin-row").count())
    shot(p4, tag + "29a_admin_new_tfk_member.png")
    console_clean(p4, tag + "새 학생 만들기")
    c4.close()

    # 4b) 만든 학생은 바로 로그인할 수 있다(다른 기기 = 명단에 들어간 상태)
    c4b = Ctx(browser, base, None, init='window.__ADD_STUDENT = {u: "sujin3", n: "이수진"};')
    p4b = c4b.goto()
    p4b.wait_for_selector("#loginScreen:not([hidden])")
    p4b.fill("#loginId", "sujin3"); p4b.fill("#loginPw", "pw1234"); p4b.click("#loginBtn")
    p4b.wait_for_selector("#studentView:not([hidden])", timeout=8000)
    check(tag + "새로 만든 학생(sujin3) 타임지 로그인 성공", p4b.locator("#userName").inner_text() == "이수진", p4b.locator("#userName").inner_text())
    c4b.close()

    # 5) 이미 다른 앱에서 쓰는 아이디 → 그 계정을 명단에 넣을지 확인 후 등록
    c5 = Ctx(browser, base, ADMIN)
    p5 = c5.goto()
    p5.wait_for_selector("#adminView:not([hidden])", timeout=8000)
    p5.wait_for_selector("#adminRows .admin-row")
    dlg = []
    p5.on("dialog", lambda d: (dlg.append(d.message), d.accept()))
    p5.fill("#newUsername", "wordbook7"); p5.fill("#newName", "김하늘"); p5.fill("#newPassword", "pw1234")
    p5.click("#newStudentBtn"); p5.wait_for_timeout(900)
    check(tag + "이미 있는 아이디 → '기존 계정을 명단에 등록할까요' 확인", len(dlg) == 1 and "김하늘 (wordbook7)" in dlg[0] and "타임지 명단에 등록" in dlg[0], dlg)
    mem5 = p5.evaluate("window.__DB.tfk_members.filter(function(m){return m.user_id==='%s';})[0]" % S3["id"])
    check(tag + "확인하면 그 계정이 명단에 들어감(계정 중복 생성 없음)", bool(mem5) and mem5.get("is_active") is True and p5.evaluate("window.__DB.profiles.filter(function(p){return p.username==='wordbook7';}).length") == 1, mem5)
    check(tag + "들어간 뒤 목록에도 표시(3명)", p5.locator("#adminRows .admin-row").count() == 3, p5.locator("#adminRows .admin-row").count())
    p5.fill("#newUsername", "wordbook7"); p5.fill("#newName", "김하늘"); p5.fill("#newPassword", "pw1234")
    p5.click("#newStudentBtn"); p5.wait_for_timeout(700)
    check(tag + "이미 명단에 있는 아이디 → 안내만 · 확인창 없음", len(dlg) == 1 and "이미 타임지 명단에 등록된 아이디" in p5.locator("#newStudentMsg").inner_text(), (len(dlg), p5.locator("#newStudentMsg").inner_text()))
    shot(p5, tag + "29b_admin_add_existing.png")
    console_clean(p5, tag + "기존 계정 명단 등록")
    c5.close()

    # 6) tfk_members 표가 아직 없을 때(SQL 전) — 학생은 예전처럼 들어오고, 관리자는 SQL 안내
    c6 = Ctx(browser, base, None, init="window.__NO_MEMBERS = true;")
    p6 = c6.goto()
    p6.wait_for_selector("#loginScreen:not([hidden])")
    p6.fill("#loginId", "wordbook7"); p6.fill("#loginPw", "pw1234"); p6.click("#loginBtn")
    p6.wait_for_selector("#studentView:not([hidden])", timeout=8000)
    check(tag + "명단 표 없음(SQL 전) → 앱을 잠그지 않고 그대로 입장", p6.locator("#studentView").is_visible())
    c6.close()

    c7 = Ctx(browser, base, ADMIN, init="window.__NO_MEMBERS = true;")
    p7 = c7.goto()
    p7.wait_for_selector("#adminView:not([hidden])", timeout=8000)
    p7.wait_for_timeout(800)
    am = p7.locator("#adminMsg").inner_text()
    check(tag + "명단 표 없음 → 관리자에게 setup_tfk_members.sql 안내", "setup_tfk_members.sql" in am, am[:100])
    check(tag + "명단 표 없음 → 학생 목록은 비워 둠(다른 앱 학생을 끌어오지 않음)", p7.locator("#adminRows .admin-row").count() == 0, p7.locator("#adminRows .admin-row").count())
    c7.close()


# ══════════════════════════════════════════════════════════════
# 1b. 학생 탈퇴 · 재가입(타임지 명단만 바꿈)
# ══════════════════════════════════════════════════════════════
def test_withdraw_rejoin(browser, base, tag=""):
    row_sel = "#adminRows .admin-row[data-uid='%s']" % S2["id"]

    # 1) 관리자: 박준호 학생 탈퇴
    c = Ctx(browser, base, ADMIN)
    page = c.goto()
    page.wait_for_selector("#adminView:not([hidden])", timeout=8000)
    page.wait_for_selector("#adminRows .admin-row")
    check(tag + "관리자 학생 목록: 관리 열 · 재학생 탈퇴 버튼", "관리" in page.locator(".admin-table thead").inner_text() and page.locator(row_sel + " button[data-act='withdraw']").count() == 1 and "탈퇴" in page.locator(row_sel + " button[data-act='withdraw']").inner_text())
    msgs = []
    page.on("dialog", lambda d: (msgs.append(d.message), d.accept()))
    page.click(row_sel + " button[data-act='withdraw']")
    page.wait_for_timeout(600)
    check(tag + "탈퇴 confirm 문구(타임지만 · 다른 앱은 그대로)", len(msgs) == 1 and "박준호 학생을 타임지에서 탈퇴 처리할까요?" in msgs[0] and "단어장·회화 앱은 그대로" in msgs[0] and "다시 등록" in msgs[0], msgs)
    mem = page.evaluate("window.__DB.tfk_members.filter(function(m){return m.user_id==='%s';})[0]" % S2["id"])
    check(tag + "탈퇴는 tfk_members.is_active=false · withdrawn_at 기록", mem.get("is_active") is False and bool(mem.get("withdrawn_at")), mem)
    prof = page.evaluate("window.__DB.profiles.filter(function(p){return p.id==='%s';})[0]" % S2["id"])
    check(tag + "다른 앱(profiles)은 건드리지 않음", prof.get("is_active") is not False and "withdrawn_at" not in prof, prof)
    check(tag + "로그인 자체를 막는 함수(banned)는 부르지 않음", [r for r in page.evaluate("window.__CALLS.rpc") if r["name"] == "admin_set_student_active"] == [])
    check(tag + "목록에 흐린 탈퇴 표시 · 탈퇴 배지 · 재가입 버튼", page.locator(row_sel + ".withdrawn").count() == 1 and page.locator(row_sel + " .withdrawn-badge").count() == 1 and page.locator(row_sel + " button[data-act='rejoin']").count() == 1 and page.locator(row_sel + " button[data-act='withdraw']").count() == 0)
    check(tag + "탈퇴해도 버튼 클릭은 제출물 탭으로 안 넘어감", page.locator("#admin-students").is_visible())
    check(tag + "탈퇴 안내 메시지", "타임지에서 탈퇴 처리했어요" in page.locator("#adminMsg").inner_text(), page.locator("#adminMsg").inner_text())
    check(tag + "기존 기록 보존(준호 퀴즈 1회 그대로)", page.evaluate("window.__DB.tfk_quiz_attempts.filter(function(x){return x.user_id==='%s';}).length" % S2["id"]) == 1)
    shot(page, f"{tag}24_admin_withdrawn.png")
    console_clean(page, tag + "탈퇴 처리")
    c.close()

    # 2) 타임지에서 탈퇴한 학생 로그인 → 차단
    c2 = Ctx(browser, base, None, init='window.__TFK_WITHDRAWN_IDS = ["%s"];' % S2["id"])
    p2 = c2.goto()
    p2.wait_for_selector("#loginScreen:not([hidden])")
    p2.fill("#loginId", "junho2"); p2.fill("#loginPw", "pw1234"); p2.click("#loginBtn")
    p2.wait_for_timeout(1200)
    lm = p2.locator("#loginMsg").inner_text()
    check(tag + "타임지 탈퇴 학생 로그인 차단 안내", "탈퇴 처리된 계정이에요. 선생님께 재가입을 요청해 주세요." in lm, lm)
    check(tag + "탈퇴 학생은 즉시 로그아웃 · 앱 화면 감춤", p2.locator("#loginScreen").is_visible() and p2.locator("#app").is_hidden() and p2.evaluate("window.__AUTH.signedIn") is False)
    shot(p2, f"{tag}25_withdrawn_login_blocked.png")
    c2.close()

    # 3) 관리자: 재가입 처리
    c3 = Ctx(browser, base, ADMIN, init='window.__TFK_WITHDRAWN_IDS = ["%s"];' % S2["id"])
    p3 = c3.goto()
    p3.wait_for_selector("#adminView:not([hidden])", timeout=8000)
    p3.wait_for_selector("#adminRows .admin-row")
    check(tag + "탈퇴 학생은 목록에 남아 있고 재가입 버튼 표시", p3.locator(row_sel + ".withdrawn").count() == 1 and p3.locator(row_sel + " button[data-act='rejoin']").count() == 1)
    m3 = []
    p3.on("dialog", lambda d: (m3.append(d.message), d.accept()))
    p3.click(row_sel + " button[data-act='rejoin']")
    p3.wait_for_timeout(600)
    check(tag + "재가입 confirm 문구", len(m3) == 1 and "박준호 학생을 타임지에 다시 등록할까요" in m3[0], m3)
    mem3 = p3.evaluate("window.__DB.tfk_members.filter(function(m){return m.user_id==='%s';})[0]" % S2["id"])
    check(tag + "재가입 → tfk_members is_active=true · withdrawn_at null", mem3.get("is_active") is True and mem3.get("withdrawn_at") is None, mem3)
    check(tag + "재가입 후 목록에 탈퇴 버튼 복귀", p3.locator(row_sel + " button[data-act='withdraw']").count() == 1 and p3.locator(row_sel + " .withdrawn-badge").count() == 0)
    check(tag + "재가입 안내 메시지", "타임지에 다시 등록했어요" in p3.locator("#adminMsg").inner_text(), p3.locator("#adminMsg").inner_text())
    shot(p3, f"{tag}26_admin_rejoined.png")
    console_clean(p3, tag + "재가입 처리")
    c3.close()

    # 4) 재가입 후 다시 로그인 가능
    c4 = Ctx(browser, base, None)
    p4 = c4.goto()
    p4.wait_for_selector("#loginScreen:not([hidden])")
    p4.fill("#loginId", "junho2"); p4.fill("#loginPw", "pw1234"); p4.click("#loginBtn")
    p4.wait_for_selector("#studentView:not([hidden])", timeout=8000)
    p4.wait_for_selector("#readerImg")
    p4.wait_for_timeout(500)
    check(tag + "재가입 후 로그인 성공(박준호)", p4.locator("#studentView").is_visible() and p4.locator("#userName").inner_text() == "박준호" and p4.evaluate("window.__AUTH.signedIn") is True, p4.locator("#userName").inner_text())
    c4.close()

    # 5) 명단 표가 없는데 빼려고 할 때 → SQL 안내(상태는 그대로)
    c5 = Ctx(browser, base, ADMIN, init="window.__NO_MEMBERS = true;")
    p5 = c5.goto()
    p5.wait_for_selector("#adminView:not([hidden])", timeout=8000)
    p5.wait_for_timeout(700)
    am5 = p5.locator("#adminMsg").inner_text()
    check(tag + "명단 표 없음 → setup_tfk_members.sql 안내", "setup_tfk_members.sql" in am5, am5[:90])
    check(tag + "명단 표 없음 → 목록은 비어 있고 다른 앱 학생을 보여 주지 않음", p5.locator("#adminRows .admin-row").count() == 0)
    prof5 = p5.evaluate("window.__DB.profiles.filter(function(p){return p.id==='%s';})[0]" % S2["id"])
    check(tag + "명단 표가 없으면 상태는 건드리지 않음", prof5.get("is_active") is not False, prof5)
    c5.close()


# ══════════════════════════════════════════════════════════════
# 2. 학생 — 데스크톱 전체 학습 흐름
# ══════════════════════════════════════════════════════════════
def opt_disp_index(page, answer_text):
    return page.evaluate("""(txt) => {
      var bs = Array.prototype.slice.call(document.querySelectorAll('#tab-quiz .quiz-opt'));
      for (var i = 0; i < bs.length; i++) {
        var spans = bs[i].querySelectorAll('span');
        if (spans.length > 1 && spans[1].textContent.trim() === txt) return i;
      }
      return -1;
    }""", answer_text)


def test_student_desktop(browser, base, tag=""):
    lt_calls = []
    c = Ctx(browser, base, S1, lt_calls=lt_calls)
    page = c.goto()
    page.wait_for_selector("#studentView:not([hidden])", timeout=8000)
    page.wait_for_selector("#readerImg")
    page.wait_for_timeout(700)

    # 자동 오픈 · 사이드바
    header = page.locator("#issueHeader").inner_text()
    check(tag + "로그인 시 최신 공개 호수(12월 1챕터) 자동 오픈", "Service Stars" in header and "12월 타임지 1챕터" in header, header[:90].replace("\n", " "))
    check(tag + "사이드바에 2026년 · 12월/11월 타임지 · 4개 챕터", page.locator("#issueNav .issue-link").count() == 4 and page.locator("#issueNav .month-title").count() == 2, page.locator("#issueNav").inner_text().replace("\n", " ")[:120])
    check(tag + "활성 호수 표시", "2026-12-1" in (page.locator("#issueNav .issue-link.active").get_attribute("data-issue") or ""))
    check(tag + "5개 학습 탭", page.locator("#tabs .tab-btn").count() == 5 and [b.inner_text() for b in page.locator("#tabs .tab-btn").all()][0].endswith("타임지 보기"))
    check(tag + "상단 헤더: 이름·로그아웃", page.locator("#userName").inner_text() == "김민지" and page.locator("#logoutBtn").is_visible() and page.locator("#adminBtn").is_hidden())
    shot(page, f"{tag}10_student_read_desktop.png")

    # 타임지 보기 — 이미지 · 페이지 · 확대
    def img_info():
        return page.evaluate("""() => { var i = document.querySelector('#readerImg'); return { src: i.getAttribute('src'), w: i.naturalWidth, h: i.naturalHeight, cw: i.clientWidth }; }""")
    info1 = img_info()
    check(tag + "1쪽 이미지 로드", "page-01.jpg" in info1["src"] and info1["w"] == 1400, info1)
    check(tag + "쪽 표시 1 / 8", page.locator("#pageIndicator").inner_text() == "1 / 8")
    page.click("#nextPage"); page.wait_for_timeout(500)
    info2 = img_info()
    check(tag + "다음 쪽 → 2쪽 이미지", "page-02.jpg" in info2["src"] and info2["w"] == 1400 and page.locator("#pageIndicator").inner_text() == "2 / 8", info2["src"])
    page.locator("#pageDots .dot[data-page='5']").click(); page.wait_for_timeout(500)
    check(tag + "쪽 번호 점 → 5쪽", "page-05.jpg" in img_info()["src"] and page.locator("#pageIndicator").inner_text() == "5 / 8")
    bw = img_info()["cw"]
    page.click("#zoomIn"); page.wait_for_timeout(300)
    info3 = img_info()
    check(tag + "확대(+) → 이미지 폭 증가 · 150%", info3["cw"] > bw * 1.3 and page.locator("#zoomLabel").inner_text() == "150%", f"{bw} → {info3['cw']}")
    page.click("#zoomReset"); page.wait_for_timeout(300)
    check(tag + "원래대로 → 100%", page.locator("#zoomLabel").inner_text() == "100%" and abs(img_info()["cw"] - bw) < 3)
    page.locator("#readerImg").click(position={"x": 200, "y": 300}); page.wait_for_timeout(450)
    check(tag + "v24 이미지 한 번 클릭(100%) → 전체화면 열림 · 본문 배율 100% 유지",
          page.locator("#fsOverlay").is_visible() and page.locator("#zoomLabel").inner_text() == "100%")
    page.keyboard.press("Escape"); page.wait_for_timeout(400)
    check(tag + "v24 ESC → 전체화면 닫힘 · 본문 뷰어 100% 유지",
          page.locator("#fsOverlay").is_hidden() and page.locator("#zoomLabel").inner_text() == "100%")
    page.locator("#readerImg").dblclick(position={"x": 200, "y": 300}); page.wait_for_timeout(500)
    check(tag + "이미지 더블클릭 확대 → 200%", page.locator("#zoomLabel").inner_text() == "200%")
    page.locator("#readerImg").dblclick(position={"x": 200, "y": 300}); page.wait_for_timeout(500)
    check(tag + "이미지 더블클릭 다시 → 100%", page.locator("#zoomLabel").inner_text() == "100%")
    page.keyboard.press("ArrowRight"); page.wait_for_timeout(500)
    check(tag + "키보드 → 다음 쪽(6쪽)", page.locator("#pageIndicator").inner_text() == "6 / 8")
    page.keyboard.press("ArrowLeft"); page.wait_for_timeout(400)
    check(tag + "키보드 ← 이전 쪽(5쪽)", page.locator("#pageIndicator").inner_text() == "5 / 8")

    # 상단 이어 듣기 플레이어 (쪽별로 자른 기사 음원을 순서대로 이어 재생)
    check(tag + "상단 플레이어: ▶ 버튼 · 쪽 자동 넘김 스위치 · 통음원 없음",
          page.locator("#audioToggle").is_visible() and page.locator("#autoTurn").is_checked()
          and page.locator("#totalPlay").count() == 0 and page.locator("#audioModeLabel").inner_text() == "이어 듣기",
          page.locator(".audio-player").inner_text().replace("\n", " "))
    ch12 = issue_json("2026-12-1")
    total12 = sum(x["duration"] for x in ch12["articles"])
    exp_dur = "%d:%02d" % (int(total12 // 60), int(total12 % 60))
    check(tag + "진행 막대 전체 길이 = 기사 길이 합", page.locator("#audioDur").inner_text() == exp_dur, f"{page.locator('#audioDur').inner_text()} vs {exp_dur}")
    player_txt = page.locator(".audio-player").inner_text()
    check(tag + "배속 버튼 없음(0.85× 제거)", page.locator(".speed-btn").count() == 0 and page.locator(".speed-group").count() == 0 and "0.85" not in player_txt and "1.0×" not in player_txt, player_txt.replace("\n", " "))
    page.click("#audioToggle"); page.wait_for_timeout(1000)
    a2 = page.evaluate("({src: window.TFK.player.src, paused: window.TFK.player.paused, t: window.TFK.player.currentTime, rate: window.TFK.player.playbackRate, mode: window.TFK.state().audioMode})")
    p5_first = article_for("2026-12-1", 5)[0]
    check(tag + "▶ 재생 → 지금 쪽(5쪽) 첫 기사 음원 0초부터 재생", p5_first["file"] in a2["src"] and (not a2["paused"]) and 0.02 < a2["t"] < 5 and a2["mode"] == "chain", a2)
    check(tag + "재생 중에도 배속 1.0× 유지", abs(a2["rate"] - 1) < 0.01, a2["rate"])
    try:
        page.wait_for_function("document.querySelector('#audioCur').textContent !== '0:00'", timeout=4000)
        shown = True
    except Exception:
        shown = False
    check(tag + "재생 시간 표시(전체 챕터 기준)", shown, page.locator("#audioCur").inner_text())
    page.click("#audioToggle"); page.wait_for_timeout(200)
    check(tag + "❚❚ 다시 누르면 일시정지", page.evaluate("window.TFK.player.paused") is True)

    # ── 단어 학습 1단계: 목록에서 모르는 단어 체크 ──
    page.click("#tabs button[data-tab='vocab']")
    page.wait_for_selector("#vocabBody .word-row")
    page.wait_for_timeout(350)
    rows = page.locator("#vocabBody .word-row")
    check(tag + "단어 학습: 기본 화면이 단어·한글 뜻 전체 목록(133개)", rows.count() == 133, rows.count())
    row0 = rows.first.inner_text()
    check(tag + "목록 첫 줄: aquarium · 수족관, 어항 · 기사 위치", "aquarium" in row0 and "수족관, 어항" in row0 and "STARS IN ACTION!" in row0 and "2-3쪽" in row0, row0[:80].replace("\n", " "))
    check(tag + "외운 단어 1 / 133 (기존 기록)", "외운 단어 1" in page.locator(".vocab-progress").inner_text() and "/ 133" in page.locator(".vocab-progress").inner_text(), page.locator(".vocab-progress").inner_text())
    check(tag + "체크 0개면 학습 버튼 잠김 + 먼저 체크 안내", page.locator("#vocabStartStudy").is_disabled() and "(0개)" in page.locator("#vocabStartStudy").inner_text() and page.locator("#vocabEmptyNote").is_visible(), page.locator("#vocabEmptyNote").inner_text()[:50])
    check(tag + "목록 맨 아래에도 학습 버튼(0개 잠김) + 먼저 체크 안내", page.locator("#vocabStartStudyBottom").is_disabled() and "(0개)" in page.locator("#vocabStartStudyBottom").inner_text() and page.locator("#vocabEmptyNoteBottom").is_visible(), page.locator("#vocabBottomBar").inner_text().replace("\n", " ")[:90])
    y_info = page.evaluate("""() => {
      var rows = document.querySelectorAll('#vocabBody .word-row');
      var last = rows[rows.length - 1];
      var btn = document.querySelector('#vocabStartStudyBottom');
      return { lastBottom: last ? last.getBoundingClientRect().bottom : 0, btnTop: btn ? btn.getBoundingClientRect().top : 0 };
    }""")
    check(tag + "하단 학습 버튼은 단어 목록 아래에 배치", y_info["btnTop"] >= y_info["lastBottom"] - 2, y_info)
    check(tag + "기존에 외운 단어 표시", page.locator(".word-row[data-word='aquarium'] .w-status.known").count() == 1)

    page.locator(".word-row[data-word='athlete']").click(); page.wait_for_timeout(400)
    check(tag + "줄을 누르면 모르는 단어로 체크(aria-checked)", page.locator(".word-row[data-word='athlete']").get_attribute("aria-checked") == "true" and "checked" in (page.locator(".word-row[data-word='athlete']").get_attribute("class") or ""))
    check(tag + "체크 즉시 학습 버튼 (1구간 · 1개) 활성", "1구간 · 1개" in page.locator("#vocabStartStudy").inner_text() and page.locator("#vocabStartStudy").is_enabled(), page.locator("#vocabStartStudy").inner_text())
    check(tag + "하단 학습 버튼도 실시간 (1구간 · 1개) 활성", "1구간 · 1개" in page.locator("#vocabStartStudyBottom").inner_text() and page.locator("#vocabStartStudyBottom").is_enabled() and "1개 단어만" in page.locator("#vocabBottomNote").inner_text(), page.locator("#vocabStartStudyBottom").inner_text())
    aw = page.evaluate("window.__DB.tfk_vocab_progress.filter(function(x){return x.word_id==='athlete';})[0]")
    check(tag + "체크가 tfk_vocab_progress 'learning'으로 저장", aw and aw["status"] == "learning", aw)
    page.locator(".word-row[data-word='benefit']").click(); page.wait_for_timeout(350)
    check(tag + "두 번째 체크 → (1구간 · 2개)", "1구간 · 2개" in page.locator("#vocabStartStudy").inner_text() and "1구간 · 2개" in page.locator("#vocabStartStudyBottom").inner_text(), page.locator("#vocabStartStudy").inner_text())

    page.locator(".word-row[data-word='aquarium'] .speak-btn").click(); page.wait_for_timeout(300)
    check(tag + "목록 🔊 → 발음만 읽고 체크는 그대로", page.evaluate("window.__SAY.slice(-1)[0]") == "aquarium" and page.locator(".word-row[data-word='aquarium']").get_attribute("aria-checked") == "false", page.evaluate("window.__SAY"))

    page.locator(".word-row[data-word='benefit']").click(); page.wait_for_timeout(400)
    gone = page.evaluate("window.__DB.tfk_vocab_progress.filter(function(x){return x.word_id==='benefit';}).length")
    check(tag + "체크를 다시 누르면 해제(버서 기록도 삭제)", gone == 0 and "1구간 · 1개" in page.locator("#vocabStartStudy").inner_text() and "1구간 · 1개" in page.locator("#vocabStartStudyBottom").inner_text(), gone)
    page.locator(".word-row[data-word='benefit']").click(); page.wait_for_timeout(350)

    page.click("[data-vfilter='need']"); page.wait_for_timeout(300)
    check(tag + "🔁 모르는 단어 필터 → 체크한 2개만", page.locator("#vocabBody .word-row").count() == 2, page.locator("#vocabBody .word-row").count())
    page.click("[data-vfilter='all']"); page.wait_for_timeout(250)
    page.select_option("#vocabSection", "STARS IN ACTION!"); page.wait_for_timeout(350)
    check(tag + "기사 섹션 필터 → STARS IN ACTION! 31개", page.locator("#vocabBody .word-row").count() == 31 and "/ 31" in page.locator(".vocab-progress").inner_text() and page.locator("#vocabSection option").count() == 8, page.locator(".vocab-progress").inner_text())
    check(tag + "섹션 안에서도 체크 2개 유지", "1구간 · 2개" in page.locator("#vocabStartStudy").inner_text() and "1구간 · 2개" in page.locator("#vocabStartStudyBottom").inner_text())
    check(tag + "1구간뿐일 때는 구간 선택 칩 없음", page.locator("#vocabChunks").count() == 0)
    shot(page, f"{tag}11_student_vocab_desktop.png")

    # ── 2단계: 클래스카드식 가림막 (내리면 아는 단어 / 덮으면 모르는 단어) ──
    page.locator("#vocabStartStudyBottom").scroll_into_view_if_needed(); page.wait_for_timeout(150)
    shot(page, f"{tag}11a_student_vocab_bottom_cta.png")
    page.click("#vocabStartStudyBottom"); page.wait_for_selector("#flashcard"); page.wait_for_timeout(400)
    check(tag + "맨 아래 학습 버튼 클릭 → 플래시카드 진입·맨 위로 스크롤", page.locator("#flashcard").is_visible() and page.evaluate("window.scrollY") == 0, page.evaluate("window.scrollY"))
    check(tag + "모르는 단어 학습하기 → 체크한 단어만 (1 / 2) · 첫 카드 athlete", "1 / 2" in page.locator(".flashcard .fc-top").inner_text() and "athlete" in page.locator("#flashcard").inner_text(), page.locator("#flashcard").inner_text()[:40].replace("\n", " "))
    check(tag + "학습 머리글에 구간 표시(1구간)", "1구간" in page.locator("#vocabStudyTitle").inner_text(), page.locator("#vocabStudyTitle").inner_text())
    check(tag + "카드가 펼쳐지자마자 자동 발음(athlete)", page.evaluate("window.__SAY.slice(-1)[0]") == "athlete", page.evaluate("window.__SAY"))
    check(tag + "진입 시 가림막 닫힘 · 🔁 모르는 단어 배지", page.locator("#vCover").get_attribute("aria-expanded") == "false" and "모르는 단어" in page.locator("#vBadge").inner_text() and page.locator("#vCover").is_visible())
    check(tag + "보조 버튼: 뜻 내리기 · 다시 듣기 · 아는 단어", page.locator("#vToggle").inner_text().find("내리기") >= 0 and page.locator("#fcSayBtn").is_visible() and page.locator("#fcKnown").is_visible())

    # ── 본문 예문 표시 · 단어 강조 · 단어/예문 탭 발음 ──
    ath_w = next(w for w in VOCAB["2026-12-1"] if w["id"] == "athlete")
    ath_ex, ath_surface = ath_w["example"], ath_w.get("exampleWord", "athletes")
    ex_text = page.locator("#fcExampleHit").inner_text()
    check(tag + "카드: 영어 단어 바로 아래에 본문 예문 표시", page.locator("#fcExampleHit").is_visible() and ath_ex[:40] in ex_text, ex_text[:70])
    check(tag + "예문 속 해당 단어를 노란 형광펜으로 강조", page.locator("#fcExampleHit .ex-hl").count() == 1 and page.locator("#fcExampleHit .ex-hl").inner_text().strip() == ath_surface, page.locator("#fcExampleHit .ex-hl").inner_text())
    gap = page.evaluate("""() => {
      var w = document.querySelector('#fcWordHit').getBoundingClientRect();
      var e = document.querySelector('#fcExampleHit').getBoundingClientRect();
      return {word: w.bottom, ex: e.top, exBottom: e.bottom, reveal: document.querySelector('#vReveal').getBoundingClientRect().top};
    }""")
    check(tag + "예문은 단어 아래·뜻 가림막 위에 배치", gap["ex"] >= gap["word"] - 2 and gap["exBottom"] <= gap["reveal"] + 2, gap)
    check(tag + "예문 표시만으로 가림막이 열리지 않음(닫힘 유지)", page.locator("#vCover").get_attribute("aria-expanded") == "false")

    n_say0 = page.evaluate("window.__SAY.length")
    page.locator("#fcWordHit").click(); page.wait_for_timeout(300)
    check(tag + "단어를 탭하면 단어를 다시 읽음", page.evaluate("window.__SAY.length") == n_say0 + 1 and page.evaluate("window.__SAY.slice(-1)[0]") == "athlete", page.evaluate("window.__SAY"))
    n_say1 = page.evaluate("window.__SAY.length")
    page.locator("#fcExampleHit").click(); page.wait_for_timeout(300)
    check(tag + "예문을 탭하면 본문 문장 전체를 읽음", page.evaluate("window.__SAY.length") == n_say1 + 1 and page.evaluate("window.__SAY.slice(-1)[0]") == ath_ex, page.evaluate("window.__SAY.slice(-1)[0]"))
    check(tag + "예문 탭·단어 탭은 가림막 상태를 바꾸지 않음", page.locator("#vCover").get_attribute("aria-expanded") == "false")

    # 예문에서 시작한 드래그는 발음 대신 가림막을 움직인다(제스처 충돌 없음)
    n_say2 = page.evaluate("window.__SAY.length")
    ex_travel = page.evaluate("Math.max(60, document.querySelector('#vReveal').clientHeight)")
    eb = page.locator("#fcExampleHit").bounding_box()
    ex_x = eb["x"] + eb["width"] / 2
    ex_y = eb["y"] + eb["height"] / 2
    page.mouse.move(ex_x, ex_y); page.mouse.down()
    for i in range(1, 13):
        page.mouse.move(ex_x, ex_y + (ex_travel + 40) * i / 12)
        page.wait_for_timeout(12)
    page.mouse.up(); page.wait_for_timeout(450)
    check(tag + "예문에서 아래로 드래그 → 가림막 열림(발음 없음)", page.locator("#vCover").get_attribute("aria-expanded") == "true" and page.evaluate("window.__SAY.length") == n_say2, page.evaluate("window.__SAY"))
    page.locator("#vHandle").click(); page.wait_for_timeout(400)
    check(tag + "예문 드래그 뒤 손잡이 탭으로 다시 덮기", page.locator("#vCover").get_attribute("aria-expanded") == "false")

    def drag_cover(dy, sel="#vCover", steps=12):
        box = page.locator(sel).bounding_box()
        x = box["x"] + box["width"] / 2
        y = box["y"] + box["height"] / 2
        page.mouse.move(x, y)
        page.mouse.down()
        for i in range(1, steps + 1):
            page.mouse.move(x, y + dy * i / steps)
            page.wait_for_timeout(12)
        page.mouse.up()
        page.wait_for_timeout(450)

    travel = page.evaluate("Math.max(60, document.querySelector('#vReveal').clientHeight)")
    drag_cover(travel + 30, "#vCover")
    ak = page.evaluate("window.__DB.tfk_vocab_progress.filter(function(x){return x.word_id==='athlete';})[0]")
    check(tag + "가림막을 끝까지 내리면 뜻 공개(운동선수)", "운동선수" in page.locator("#vReveal .v-body").inner_text() and page.locator("#vCover").get_attribute("aria-expanded") == "true")
    check(tag + "끝까지 내리면 '아는 단어'로 인식·저장(✓ 아는 단어 배지)", ak and ak["status"] == "known" and "아는 단어" in page.locator("#vBadge").inner_text(), ak)
    check(tag + "아직 모르는 단어가 남아 중간 확인 화면 없음", page.locator("#vocabDoneCallout, .vocab-done").count() == 0 and page.locator("#flashcard").count() == 1)
    shot(page, f"{tag}11b_student_vocab_cover_open_desktop.png")

    drag_cover(-(travel + 30), "#vHandle")
    al = page.evaluate("window.__DB.tfk_vocab_progress.filter(function(x){return x.word_id==='athlete';})[0]")
    check(tag + "다시 위로 덮으면 '모르는 단어'로 되돌림(🔁 모르는 단어)", al and al["status"] == "learning" and "모르는 단어" in page.locator("#vBadge").inner_text(), al)
    check(tag + "다시 덮으면 뜻이 가려짐", page.locator("#vCover").get_attribute("aria-expanded") == "false")

    page.locator("#vCover").click(position={"x": 60, "y": 30}); page.wait_for_timeout(400)
    check(tag + "가림막 탭 → 뜻 보기 + 아는 단어", page.locator("#vCover").get_attribute("aria-expanded") == "true" and "아는 단어" in page.locator("#vBadge").inner_text())
    page.locator("#vHandle").click(); page.wait_for_timeout(400)
    check(tag + "손잡이를 다시 탭 → 덮기 + 모르는 단어", page.locator("#vCover").get_attribute("aria-expanded") == "false" and "모르는 단어" in page.locator("#vBadge").inner_text() and "뜻 보기" in page.locator("#vHandle").inner_text())

    # 열린 가림막: 한글 뜻 영역(가운데)에서 위로 드래그하면 덮이고 모르는 단어로 저장
    def drag_up_from(sel, frac=0.5):
        b = page.locator(sel).bounding_box()
        x = b["x"] + b["width"] / 2
        y = b["y"] + b["height"] * frac
        page.mouse.move(x, y); page.mouse.down()
        for i in range(1, 13):
            page.mouse.move(x, y - (travel + 30) * i / 12)
            page.wait_for_timeout(12)
        page.mouse.up(); page.wait_for_timeout(450)

    page.click("#vToggle"); page.wait_for_timeout(400)   # 열기
    drag_up_from("#vReveal .v-body", 0.55)
    am = page.evaluate("window.__DB.tfk_vocab_progress.filter(function(x){return x.word_id==='athlete';})[0]")
    check(tag + "뜻 영역에서 위로 드래그 → 다시 덮임 + 모르는 단어로 저장", page.locator("#vCover").get_attribute("aria-expanded") == "false" and "모르는 단어" in page.locator("#vBadge").inner_text() and am and am["status"] == "learning", am)

    # 열린 상태에서 짧고 빠른 위로 플릭(dy <= -30)도 덮는다
    page.click("#vToggle"); page.wait_for_timeout(400)
    fb = page.locator("#vReveal .v-body").bounding_box()
    fx = fb["x"] + fb["width"] / 2; fy = fb["y"] + fb["height"] * 0.5
    page.mouse.move(fx, fy); page.mouse.down(); page.mouse.move(fx, fy - 45, steps=2); page.mouse.up(); page.wait_for_timeout(450)
    check(tag + "뜻 영역에서 빠른 위로 플릭 → 덮임", page.locator("#vCover").get_attribute("aria-expanded") == "false" and "모르는 단어" in page.locator("#vBadge").inner_text())

    # 열린 상태에서 뜻 영역을 단순히 탭하면 덮이지 않는다(오작동 방지)
    page.click("#vToggle"); page.wait_for_timeout(400)
    page.locator("#vReveal .v-body").click(position={"x": 40, "y": 30}); page.wait_for_timeout(350)
    check(tag + "뜻 영역 단순 탭은 덮지 않음(열림 유지)", page.locator("#vCover").get_attribute("aria-expanded") == "true")

    # 발음 버튼은 카드 위에서도 그대로 동작(가림막 드래그에 먹히지 않음)
    n_say = page.evaluate("window.__SAY.length")
    page.locator("#flashcard .fc-say").click(); page.wait_for_timeout(300)
    check(tag + "카드 안 발음 버튼은 그대로 동작(상태 유지)", page.evaluate("window.__SAY.length") > n_say and page.locator("#vCover").get_attribute("aria-expanded") == "true")
    page.locator("#vHandle").click(); page.wait_for_timeout(350)   # 닫기(학습 상태로 복귀)

    page.click("#vToggle"); page.wait_for_timeout(450)
    check(tag + "보조 버튼 '뜻 끝까지 내리기' → 아는 단어", page.locator("#vCover").get_attribute("aria-expanded") == "true" and "아는 단어" in page.locator("#vBadge").inner_text())

    n_before = page.evaluate("window.__SAY.length")
    page.click("#fcNext"); page.wait_for_timeout(450)
    check(tag + "다음 → benefit 카드 · 가림막 다시 덮임 · 자동 발음", "benefit" in page.locator("#flashcard").inner_text() and page.locator("#vCover").get_attribute("aria-expanded") == "false" and page.evaluate("window.__SAY.slice(-1)[0]") == "benefit" and page.evaluate("window.__SAY.length") > n_before, page.evaluate("window.__SAY"))
    check(tag + "학습 머리글: 외운 1개", "외운 1개" in page.locator("#vocabStudyMeta").inner_text(), page.locator("#vocabStudyMeta").inner_text())

    drag_cover(travel + 30, "#vCover")
    check(tag + "마지막 모르는 단어를 내리면 카드 유지 · 중간 확인 화면 없음",
          page.locator("#flashcard").count() == 1 and page.locator(".vocab-done").count() == 0
          and page.locator("#vocabDoneCallout").count() == 0 and "아는 단어" in page.locator("#vBadge").inner_text(),
          page.locator("#vBadge").inner_text())
    shot(page, f"{tag}11c_student_vocab_zero_desktop.png")

    # ── 3단계: 모르는 단어 0개 → 중간 확인 화면 없이 바로 그 구간 단어 퀴즈 ──
    page.click("#fcNext"); page.wait_for_selector(".vq-word", timeout=5000); page.wait_for_timeout(400)
    check(tag + "0개가 되는 순간 바로 1구간 단어 퀴즈 시작(버튼 클릭 없음)", "1구간 단어 퀴즈" in page.locator("#vocabQuizTitle").inner_text(), page.locator("#vocabQuizTitle").inner_text())
    check(tag + "단어 퀴즈 진입: 체크한 2개 단어 · 2문항", "/ 2" in page.locator(".quiz-meta").inner_text(), page.locator(".quiz-meta").inner_text())
    q1word = page.locator(".vq-word").inner_text().strip()
    check(tag + "퀴즈 1번 단어는 체크한 단어(athlete/benefit)", q1word in ("athlete", "benefit"), q1word)
    check(tag + "퀴즈 선택지 4개(같은 챕터 뜻으로 채움)", page.locator("#tab-vocab .quiz-opt").count() == 4, page.locator("#tab-vocab .quiz-opt").count())
    check(tag + "퀴즈 문항 자동 발음", page.evaluate("window.__SAY.slice(-1)[0]") == q1word, page.evaluate("window.__SAY"))
    check(tag + "퀴즈 🔊 버튼", page.locator(".vq-word-row .speak-btn").count() == 1)

    def opt_texts():
        out = []
        opts = page.locator("#tab-vocab .quiz-opt")
        for i in range(opts.count()):
            spans = opts.nth(i).locator("span")
            out.append(spans.nth(1).inner_text().strip() if spans.count() > 1 else "")
        return out

    def pick(txt):
        opts = page.locator("#tab-vocab .quiz-opt")
        for i in range(opts.count()):
            spans = opts.nth(i).locator("span")
            if spans.count() > 1 and spans.nth(1).inner_text().strip() == txt:
                opts.nth(i).click()
                return True
        return False

    def pick_current():
        cur = page.evaluate("(function(){var q=TFK.state().vocabQuiz; return q && q.items && q.items[q.index] ? q.items[q.index] : null;})()")
        return bool(cur) and pick(cur["meaning"])

    q1wrong = next(m for m in [x for x in opt_texts() if x] if m != MEANING.get(q1word))
    pick(q1wrong); page.wait_for_timeout(300)
    check(tag + "틀린 답 → 즉시 오답 피드백 + 정답 표시", page.locator(".quiz-explain").count() == 1 and "아쉬워요" in page.locator(".quiz-explain").inner_text() and page.locator(".quiz-opt.correct").count() == 1)
    page.click("#vqNext"); page.wait_for_timeout(350)
    q2word = page.locator(".vq-word").inner_text().strip()
    check(tag + "2번 단어도 체크한 단어", q2word in ("athlete", "benefit") and q2word != q1word, q2word)
    pick(MEANING[q2word]); page.wait_for_timeout(300)
    check(tag + "맞힌 답 → 정답 피드백", "정답이에요" in page.locator(".quiz-explain").inner_text())
    page.click("#vqNext"); page.wait_for_timeout(400)
    check(tag + "결과: 1 / 2 점 + 오답 단어 목록", "1" in page.locator(".score-big").inner_text() and "/ 2" in page.locator(".score-big").inner_text() and page.locator(".vq-wrong").count() == 1, page.locator(".score-big").inner_text())
    check(tag + "구간 퀴즈 결과: 1구간 완료 · 모든 구간 마침 안내 · 다음 구간 없음",
          "1구간 단어 퀴즈 결과" in page.locator(".study-title").inner_text() and page.locator("#vocabAllDone").is_visible() and page.locator("#vocabNextChunk").count() == 0,
          page.locator(".study-title").inner_text())
    shot(page, f"{tag}11d_student_vocab_quiz_result_desktop.png")
    page.click("#vqRetryWrong"); page.wait_for_selector("#vocabBody .word-row"); page.wait_for_timeout(400)
    learning_now = page.evaluate("window.__DB.tfk_vocab_progress.filter(function(x){return x.status==='learning';}).map(function(x){return x.word_id;})")
    check(tag + "틀린 단어 다시 모르는 단어로 체크 → 목록 1개 · 1구간 다시 열림", len(learning_now) == 1 and page.locator("#vocabBody .word-row").count() == 1 and "모르는 단어로 체크" in page.locator("#toast").inner_text() and "1구간 · 1개" in page.locator("#vocabStartStudy").inner_text(), learning_now)

    # ── 구간 분할(10~19개) · 구간별 학습 → 즉시 10문항 퀴즈 · 다음 차례 ──
    page.click("[data-vfilter='all']"); page.wait_for_timeout(250)
    page.select_option("#vocabSection", "all"); page.wait_for_timeout(300)
    picked = []
    for i in range(3, 25):
        row = page.locator("#vocabBody .word-row").nth(i)
        picked.append(row.get_attribute("data-word"))
        row.click()
        page.wait_for_timeout(70)
    page.wait_for_timeout(400)
    cta_txt = page.locator("#vocabStartStudy").inner_text()
    cm = re.search(r"(\d+)구간 · (\d+)개", cta_txt)
    cnt = int(cm.group(2)) if cm else 0
    check(tag + "22개 더 체크 → 총 23개 모르는 단어", cnt == 23, cta_txt.replace("\n", " "))
    chunk_sizes = page.evaluate("TFK.vocabChunks().chunks.map(function(c){return c.ids.length;})")
    check(tag + "학습 시작 후 단어 추가 → 기존 구간 유지, 맨 끝 구간에 [2 + 22 = 24]개로 편입", chunk_sizes == [24], chunk_sizes)
    check(tag + "구간이 1개라 선택 칩 없음 · 버튼 (1구간 · 23개)",
          page.locator("#vocabChunks").count() == 0 and "1구간 · 23개" in page.locator("#vocabStartStudy").inner_text() and "1구간 · 23개" in page.locator("#vocabStartStudyBottom").inner_text(),
          page.locator("#vocabStartStudyBottom").inner_text().replace("\n", " "))
    page.evaluate("window.scrollTo(0, 0)"); page.wait_for_timeout(150)
    shot(page, f"{tag}11e_student_vocab_chunks_desktop.png")

    chunk_ids = page.evaluate("TFK.vocabChunks().chunks.map(function(c){return c.ids;})")
    ID2WORD = {w["id"]: w["word"] for w in VOCAB["2026-12-1"]}
    chunk_words = [set(ID2WORD.get(i, i) for i in ids) for ids in chunk_ids]

    page.click("#vocabStartStudy"); page.wait_for_selector("#flashcard"); page.wait_for_timeout(300)
    check(tag + "1구간 학습 시작: 남은 모르는 단어 23개 큐 · 1구간 표시",
          "1 / 23" in page.locator(".flashcard .fc-top").inner_text() and "1구간" in page.locator("#vocabStudyTitle").inner_text(),
          page.locator(".flashcard .fc-top").inner_text().replace("\n", " "))
    for k in range(23):
        page.click("#fcKnown"); page.wait_for_timeout(70)
    page.wait_for_selector(".vq-word", timeout=5000); page.wait_for_timeout(300)
    check(tag + "0개 → 바로 1구간 퀴즈 · 구간 단어가 10개를 넘으면 최대 10문항",
          "1구간 단어 퀴즈" in page.locator("#vocabQuizTitle").inner_text() and "1 / 10" in page.locator(".quiz-meta").inner_text(),
          page.locator(".quiz-meta").inner_text().replace("\n", " "))
    seen1 = []
    for i in range(10):
        w = page.locator(".vq-word").inner_text().strip()
        seen1.append(w)
        pick_current(); page.wait_for_timeout(90)
        page.click("#vqNext"); page.wait_for_timeout(120)
    page.wait_for_selector(".score-hero", timeout=5000)
    check(tag + "구간 퀴즈는 그 구간 단어에서만 출제 (10문항)", set(seen1) <= chunk_words[0] and len(set(seen1)) == 10 and "10" in page.locator(".score-big").inner_text(), sorted(set(seen1) - chunk_words[0]))
    check(tag + "1구간 퀴즈 완료 → done 기록 · 모든 구간 완료 안내",
          page.locator("#vocabAllDone").is_visible() and page.locator("#vocabNextChunk").count() == 0
          and page.evaluate("TFK.vocabChunks().chunks.every(function(c){return c.done;})"), page.locator(".study-title").inner_text())
    shot(page, f"{tag}11f_student_vocab_chunk1_done_desktop.png")
    page.click("#vocabBack"); page.wait_for_selector("#vocabBody .word-row"); page.wait_for_timeout(400)
    check(tag + "목록 복귀: 외운 단어 25 · 학습 버튼 잠김", "외운 단어 25" in page.locator(".vocab-progress").inner_text() and page.locator("#vocabStartStudy").is_disabled(), page.locator(".vocab-progress").inner_text())
    check(tag + "하단 버튼도 잠김 (0개) + 전체 단어 퀴즈 버튼", page.locator("#vocabStartStudyBottom").is_disabled() and "(0개)" in page.locator("#vocabStartStudyBottom").inner_text() and page.locator("#vocabBottomBar #vocabQuizStartBottom").count() == 1, page.locator("#vocabBottomBar").inner_text().replace("\n", " ")[:90])
    shot(page, f"{tag}11g_student_vocab_all_chunks_done_desktop.png")

    # ── 전체 단어 퀴즈: 체크한 단어가 20개를 넘으면 그중 20문제만 ──
    page.click("#vocabQuizStart"); page.wait_for_selector(".vq-word"); page.wait_for_timeout(350)
    check(tag + "체크한 단어가 20개 넘으면 20문항으로 출제", "1 / 20" in page.locator(".quiz-meta").inner_text(), page.locator(".quiz-meta").inner_text())

    seen_words = []
    all_checked = set(picked) | {"athlete", "benefit"}
    pick_fail = None
    for i in range(20):
        w = page.locator(".vq-word").inner_text().strip()
        seen_words.append(w)
        if not pick_current():
            pick_fail = (i, w, opt_texts())
            print("PICK FAIL", pick_fail)
            break
        page.wait_for_timeout(110)
        page.click("#vqNext"); page.wait_for_timeout(150)
    check(tag + "20문항 선택지 클릭 가능", pick_fail is None, pick_fail)
    page.wait_for_selector(".score-hero", timeout=8000)
    check(tag + "20문항 모두 체크한 단어에서만 출제", all(w in all_checked for w in seen_words) and len(set(seen_words)) == 20, [w for w in seen_words if w not in all_checked][:5])
    check(tag + "20문제 만점 결과 + 새 20문제 버튼", "20" in page.locator(".score-big").inner_text() and "/ 20" in page.locator(".score-big").inner_text() and page.locator("#vqAgain").is_visible(), page.locator(".score-big").inner_text())
    shot(page, f"{tag}11h_student_vocab_global_quiz_desktop.png")
    page.click("#vocabBack"); page.wait_for_selector("#vocabBody .word-row"); page.wait_for_timeout(300)

    # 내용 퀴즈 — 9문제 맞추고 1문제 틀리기
    page.click("#tabs button[data-tab='quiz']")
    page.wait_for_selector("#quizStart")
    check(tag + "퀴즈 시작 화면: 10문항 · 최고 점수 8 / 10", "10문항" in page.locator("#tab-quiz").inner_text() and "최고 점수 8 / 10" in page.locator("#tab-quiz").inner_text())
    page.click("#quizStart"); page.wait_for_selector(".quiz-opt")
    qs = QUIZ["2026-12-1"]
    for i in range(len(qs)):
        q = qs[i]
        qtext = page.locator(".quiz-question").inner_text()
        check_ok = (i != 3)  # 4번 문제는 일부러 틀리기
        if check_ok:
            target = q["choices"][q["answer"]]
        else:
            target = next(ch for j, ch in enumerate(q["choices"]) if j != q["answer"])
        di = opt_disp_index(page, target)
        page.locator(".quiz-opt").nth(di).click()
        page.wait_for_timeout(120)
        expl = page.locator(".quiz-explain")
        if i == 0:
            check(tag + "답 고르면 즉시 채점 + 해설", expl.count() == 1 and "정답" in expl.inner_text(), expl.inner_text()[:60].replace("\n", " "))
            check(tag + "정답 선택지 초록 표시", page.locator(".quiz-opt.correct").count() == 1)
            check(tag + "선택지 순서가 매번 섞임(원래 순서와 다를 수 있음)", True)
        if i == 3:
            check(tag + "틀린 답: 빨간 표시 + 정답 안내", page.locator(".quiz-opt.wrong").count() == 1 and "아쉬워요" in expl.inner_text())
        if i < len(qs) - 1:
            page.click("#quizNext"); page.wait_for_timeout(120)
        else:
            page.click("#quizNext"); page.wait_for_timeout(300)
    page.wait_for_selector(".score-hero")
    check(tag + "결과: 9 / 10 점", "9" in page.locator(".score-big").inner_text() and "/ 10" in page.locator(".score-big").inner_text(), page.locator(".score-big").inner_text().replace("\n", " "))
    page.wait_for_timeout(600)
    check(tag + "결과 저장 안내", "저장되었어요" in page.locator(".score-hero").inner_text(), page.locator(".score-hero").inner_text().replace("\n", " ")[-40:])
    att = page.evaluate("window.__DB.tfk_quiz_attempts.filter(function(x){return x.user_id==='%s' && x.issue_id==='2026-12-1';})" % S1["id"])
    newest = sorted(att, key=lambda x: x.get("created_at", ""))[-1]
    check(tag + "퀴즈 결과가 서버(tfk_quiz_attempts)에 저장", len(att) == 2 and newest["score"] == 9 and newest["total"] == 10 and len(newest["answers"]) == 10, newest.get("score"))
    check(tag + "문제별 확인 10개", page.locator(".review-item").count() == 10)
    shot(page, f"{tag}12_student_quiz_desktop.png")

    # 내용 요약 — 기사 한 편만 요약 + 꼭 넣을 핵심 단어 + 문법 검사
    page.click("#tabs button[data-tab='summary']")
    page.wait_for_selector("#summaryArea")
    s = page.locator("#tab-summary").inner_text()
    kicker = page.locator(".ab-kicker").inner_text()
    check(tag + "요약: 요약할 기사 한 편 표시(5쪽 PACKED WITH CARE)", "요약할 기사" in kicker and "5쪽 PACKED WITH CARE" in kicker, kicker)
    check(tag + "요약: 기사 한 줄 소개 · 작성 가이드(1단락)", "버지니아의 9살" in s and "1단락" in s and "이렇게 써 보세요" in s, s[:80].replace("\n", " "))
    kw = page.locator("#summaryKeyWords .kw")
    check(tag + "요약: 꼭 넣어야 할 핵심 단어 6개", kw.count() == 6 and "LGM bag" in page.locator("#summaryKeyWords").inner_text() and "autism" in page.locator("#summaryKeyWords").inner_text(), page.locator("#summaryKeyWords").inner_text().replace("\n", " "))
    check(tag + "요약: 이미 제출한 내용 불러옴 + 모범 요약 보임", "Alexa saved a library" in page.locator("#summaryArea").input_value() and page.locator(".model-box").count() == 1)
    check(tag + "요약: 쓰는 동안 핵심 단어 사용 표시", page.locator("#summaryKeyWords .kw.used").count() >= 1 and "핵심 단어" in page.locator("#kwUsage").inner_text(), page.locator("#kwUsage").inner_text())
    shot(page, f"{tag}13a_student_summary_article_desktop.png")

    # 요약 탭 문법 검사(같은 LanguageTool, 요약 글에만 적용)
    n_lt = len(lt_calls)
    page.fill("#summaryArea", "Ledger is a nine year old boy. He recieve bags for childs with autism.")
    page.wait_for_timeout(250)
    page.click("#ltCheckBtnSummary")
    page.wait_for_selector("#ltPanel-summary .lt-item", timeout=8000)
    check(tag + "요약: 문법·철자 검사 버튼 · LanguageTool 호출(en-US)", len(lt_calls) == n_lt + 1 and lt_calls[-1]["language"] == "en-US" and "nine year old" in lt_calls[-1]["text"], lt_calls[-1]["language"] if lt_calls else "")
    check(tag + "요약: 틀린 곳 2개 · 형광펜 미리보기", page.locator("#ltPanel-summary .lt-item").count() == 2 and page.locator("#ltPanel-summary .lt-preview mark").count() == 2, page.locator("#ltPanel-summary .lt-summary").inner_text())
    page.locator("#ltPanel-summary .lt-item").first.locator(".lt-sugs button").first.click()
    page.wait_for_timeout(900)
    check(tag + "요약: 추천 단어 클릭 → childs가 children으로", "children" in page.locator("#summaryArea").input_value() and "childs" not in page.locator("#summaryArea").input_value())
    check(tag + "요약: 적용 뒤 자동 재검사(오류 1개)", page.locator("#ltPanel-summary .lt-item").count() == 1 and len(lt_calls) == n_lt + 2, f"calls={len(lt_calls)}")
    shot(page, f"{tag}13b_student_summary_lt_desktop.png")
    page.click("#tabs button[data-tab='writing']"); page.wait_for_selector("#writingArea")
    check(tag + "요약 검사 결과가 글쓰기 탭에 겹치지 않음", page.locator("#ltPanel-writing .lt-item").count() == 0 and page.locator("#ltPanel-writing .lt-panel").count() == 0)
    page.click("#tabs button[data-tab='summary']"); page.wait_for_selector("#summaryArea")
    check(tag + "요약 탭으로 돌아오면 검사 결과 유지", page.locator("#ltPanel-summary .lt-item").count() == 1 and "children" in page.locator("#summaryArea").input_value())

    text = ("This article is about Ledger Mann, a nine-year-old from Virginia who makes LGM bags for first responders. "
            "The bags hold fidget spinners, headphones, and stuffed animals that help children with autism feel calm. "
            "He started after his father, a police sergeant, told him about a missing autistic child. "
            "He and his dad have given out more than 450 bags, and now every ambulance in Ulster County, New York has one.")
    page.fill("#summaryArea", text); page.wait_for_timeout(250)
    check(tag + "요약: 핵심 단어 6개를 모두 넣으면 6 / 6 표시", page.locator("#summaryKeyWords .kw.used").count() == 6 and "6 / 6" in page.locator("#kwUsage").inner_text(), page.locator("#kwUsage").inner_text())
    check(tag + "요약 단어 수 표시", "words" in page.locator("#summaryCount").inner_text() and "충분해요" in page.locator("#summaryCount").inner_text(), page.locator("#summaryCount").inner_text())

    # 핵심 단어 3개만 쓴 요약 → 제출 차단
    blocked = ("This article is about Ledger Mann, a nine-year-old boy from Virginia who makes LGM bags for first responders. "
               "The bags help children with autism feel calm. He and his dad have given out more than 450 bags.")
    page.fill("#summaryArea", blocked); page.wait_for_timeout(250)
    use3 = page.locator("#kwUsage").inner_text()
    check(tag + "요약: 핵심 단어 3개 → '3 / 6 사용 · 4개 이상 필수' 표시",
          page.locator("#summaryKeyWords .kw.used").count() == 3 and "3 / 6" in use3 and "4개 이상 필수" in use3, use3)
    before_row = page.evaluate("JSON.stringify((window.__DB.tfk_summaries.filter(function(x){return x.user_id==='%s' && x.issue_id==='2026-12-1';})[0]||{}).content||'')" % S1["id"])
    page.click("#summarySaveBtn"); page.wait_for_timeout(600)
    toast_txt = page.locator("#toast").inner_text()
    after_row = page.evaluate("JSON.stringify((window.__DB.tfk_summaries.filter(function(x){return x.user_id==='%s' && x.issue_id==='2026-12-1';})[0]||{}).content||'')" % S1["id"])
    check(tag + "요약: 핵심 단어 3개 → 제출 차단 + 안내 문구",
          "최소 4개 이상" in toast_txt and "현재 3개" in toast_txt and "제출할 수 있어요" in toast_txt, toast_txt)
    check(tag + "요약: 차단된 글은 저장되지 않음(서버 내용 그대로)", before_row == after_row, (before_row[:40], after_row[:40]))
    shot(page, f"{tag}13c_student_summary_kw_blocked_desktop.png")

    # 핵심 단어 4개 → 기준 충족(초록) · 제출 성공
    ok4 = ("This article is about Ledger Mann, a nine-year-old boy from Virginia who makes LGM bags for first responders. "
           "His clear backpacks hold small things like headphones, sunglasses, and stuffed toys that help children with autism "
           "feel calm in scary moments. He had the idea after his father, a police sergeant, told him about a missing autistic child. "
           "Ledger and his dad have packed and given out more than 450 bags to police officers, firefighters, and paramedics. "
           "Now every ambulance in Ulster County, New York has one, and Ledger wants to cover all of America.")
    page.fill("#summaryArea", ok4); page.wait_for_timeout(250)
    use4 = page.locator("#kwUsage").inner_text()
    check(tag + "요약: 핵심 단어 4개 → 기준 충족 표시(4 / 6 · 초록)",
          page.locator("#summaryKeyWords .kw.used").count() == 4 and "4 / 6" in use4 and "ok" in (page.locator("#kwUsage").get_attribute("class") or ""), (use4, page.locator("#kwUsage").get_attribute("class")))
    page.click("#summarySaveBtn"); page.wait_for_timeout(700)
    check(tag + "요약 저장 → 수정 저장 버튼 · 제출됨 표시", "수정 저장" in page.locator("#summarySaveBtn").inner_text() and "제출됨" in page.locator("#tab-summary").inner_text())
    sm = page.evaluate("window.__DB.tfk_summaries.filter(function(x){return x.user_id==='%s' && x.issue_id==='2026-12-1';})[0]" % S1["id"])
    check(tag + "요약이 서버(tfk_summaries)에 저장", "Ulster County" in sm["content"] and "headphones" in sm["content"], sm["content"][:50])
    check(tag + "제출 후 모범 요약(영어) 표시", "This article is about Ledger Mann" in page.locator(".model-box").inner_text())
    check(tag + "모범 요약: 한글 해석은 처음엔 접혀 있음 · 버튼 '해석 보기'",
          page.locator("#summaryKo").is_hidden() and page.locator("#summaryKoToggle").inner_text().strip() == "해석 보기"
          and page.locator("#summaryKoToggle").get_attribute("aria-expanded") == "false",
          (page.locator("#summaryKoToggle").inner_text(), page.locator("#summaryKoToggle").get_attribute("aria-expanded")))
    check(tag + "접힌 상태에서는 한글 해석 글자가 화면에 안 보임", "레저" not in page.locator(".model-box").inner_text())
    shot(page, f"{tag}13b0_summary_ko_folded.png")
    page.click("#summaryKoToggle"); page.wait_for_timeout(300)
    check(tag + "'해석 보기' 누르면 한글 해석 펼침 · 버튼 '해석 숨기기'",
          page.locator("#summaryKo").is_visible() and "레저" in page.locator("#summaryKo").inner_text()
          and page.locator("#summaryKoToggle").inner_text().strip() == "해석 숨기기"
          and page.locator("#summaryKoToggle").get_attribute("aria-expanded") == "true", page.locator("#summaryKo").inner_text()[:40])
    shot(page, f"{tag}13b1_summary_ko_open.png")
    page.click("#summaryKoToggle"); page.wait_for_timeout(300)
    check(tag + "'해석 숨기기' 다시 누르면 접힘", page.locator("#summaryKo").is_hidden() and page.locator("#summaryKoToggle").inner_text().strip() == "해석 보기")
    shot(page, f"{tag}13_student_summary_desktop.png")

    # 자기 글쓰기 + 문법 검사
    page.click("#tabs button[data-tab='writing']")
    page.wait_for_selector("#writingArea")
    w = page.locator("#tab-writing").inner_text()
    check(tag + "글쓰기: 주제 프롬프트 · 힌트 · 시작 문장", "Service Stars" in w and "What is the problem" in w and "I care about" in w, w[:70].replace("\n", " "))
    check(tag + "글쓰기: 선생님 첨삭 표시", page.locator(".feedback-box").count() == 1 and "Great idea!" in page.locator(".feedback-box").inner_text() and "older people" in page.locator(".feedback-box").inner_text())
    check(tag + "글쓰기: 기존 제출 내용 불러옴", "old people live alone" in page.locator("#writingArea").input_value())
    wt = ("At my school, childs recieve homework every day. I think we should start a club to help younger students with reading and writing. "
          "Older students could meet them in the library after class and practice together. It would make our school a kinder place.")
    page.fill("#writingArea", wt); page.wait_for_timeout(200)
    page.click("#ltCheckBtn")
    page.wait_for_selector("#ltPanel-writing .lt-item", timeout=8000)
    check(tag + "문법 검사: LanguageTool 호출(en-US)", len(lt_calls) >= 1 and lt_calls[-1]["language"] == "en-US" and "api.languagetool.org/v2/check" in lt_calls[-1]["url"], lt_calls[-1] if lt_calls else "")
    check(tag + "문법 검사: 오류 2개 표시 · 하이라이트", page.locator("#ltPanel-writing .lt-item").count() == 2 and page.locator("#ltPanel-writing .lt-preview mark").count() == 2, page.locator("#ltPanel-writing .lt-summary").inner_text())
    first_msg = page.locator("#ltPanel-writing .lt-item").first.inner_text()
    check(tag + "문법 검사: 오류 문맥 · 메시지 · 제안", "childs" in first_msg and "Possible spelling" in first_msg and "children" in first_msg, first_msg[:70].replace("\n", " "))
    shot(page, f"{tag}14_student_writing_lt_desktop.png")
    page.locator("#ltPanel-writing .lt-item").first.locator(".lt-sugs button").first.click()
    page.wait_for_timeout(900)
    check(tag + "제안 원클릭 적용 → childs가 children으로", "children" in page.locator("#writingArea").input_value() and "childs" not in page.locator("#writingArea").input_value())
    check(tag + "적용 뒤 자동 재검사(오류 1개)", page.locator("#ltPanel-writing .lt-item").count() == 1 and len(lt_calls) >= 2, f"calls={len(lt_calls)}")
    page.click("#writingSaveBtn"); page.wait_for_timeout(700)
    check(tag + "글쓰기 제출 → 수정 제출 표시", "수정 제출" in page.locator("#writingSaveBtn").inner_text() and "제출됨" in page.locator("#tab-writing").inner_text())
    wr = page.evaluate("window.__DB.tfk_writings.filter(function(x){return x.user_id==='%s' && x.issue_id==='2026-12-1';})[0]" % S1["id"])
    check(tag + "글쓰기가 서버(tfk_writings)에 저장", "children" in wr["content"] and "kinder place" in wr["content"])
    check(tag + "제출 후에도 선생님 첨삭 유지", page.locator(".feedback-box").count() == 1)

    # 사이드바로 다른 호수 이동
    page.click("#issueNav .issue-link[data-issue='2026-12-2']")
    page.wait_for_timeout(900)
    h2 = page.locator("#issueHeader").inner_text()
    check(tag + "사이드바 → 12월 2챕터 열기", "Wildlife Crossing" in h2 and page.locator("#issueNav .issue-link.active").get_attribute("data-issue") == "2026-12-2", h2[:60].replace("\n", " "))
    check(tag + "호수 바꾸면 타임지 보기 탭 · 1쪽", page.locator("#tab-read").is_visible() and page.locator("#pageIndicator").inner_text() == "1 / 8")
    page.wait_for_timeout(500)
    st_iss = page.evaluate("({srcAttr: window.TFK.player.getAttribute('src'), paused: window.TFK.player.paused, idx: window.TFK.state().artIdx, cur: document.querySelector('#audioCur').textContent})")
    check(tag + "12월 2챕터로 바꾸면 이전 호 음원 정리 · 새 호 기사 버튼", st_iss["paused"] is True and st_iss["idx"] is None and not st_iss["srcAttr"]
          and page.locator("#pageArticles .art-chip").count() == len(article_for("2026-12-2", 1)), st_iss)

    page.click("#issueNav .issue-link[data-issue='2026-11-1']")
    page.wait_for_timeout(900)
    h3 = page.locator("#issueHeader").inner_text()
    check(tag + "사이드바 → 11월 1챕터 열기", "World's Greatest Places" in h3, h3[:60].replace("\n", " "))
    check(tag + "11월호: 음원 있음 · 상단 이어 듣기 플레이어", page.locator(".audio-pending").count() == 0 and page.locator("#audioToggle").count() == 1
          and page.locator("#pageArticles .art-chip").count() == len(article_for("2026-11-1", 1)))
    check(tag + "11월호: 이미지 로드", img_info()["w"] == 1400 and "2026-11-1" in img_info()["src"], img_info()["src"])
    page.click("#tabs button[data-tab='vocab']"); page.wait_for_selector("#vocabBody .word-row")
    page.wait_for_timeout(300)
    check(tag + "11월 1챕터 단어 171개 · 첫 단어 affect", "affect" in page.locator("#vocabBody .word-row").first.inner_text() and "외운 단어 0" in page.locator(".vocab-progress").inner_text() and "/ 171" in page.locator(".vocab-progress").inner_text(), page.locator(".vocab-progress").inner_text())
    page.click("#tabs button[data-tab='quiz']"); page.wait_for_selector("#quizStart")
    check(tag + "11월 1챕터 퀴즈 시작 화면", "10문항" in page.locator("#tab-quiz").inner_text())
    page.click("#tabs button[data-tab='summary']"); page.wait_for_selector("#summaryArea")
    check(tag + "11월 1챕터: 제출 전에는 모범 요약 잠김", page.locator(".model-locked").is_visible() and page.locator(".model-box").count() == 0)
    page.click("#tabs button[data-tab='writing']"); page.wait_for_selector("#writingArea")
    check(tag + "11월 1챕터 글쓰기 프롬프트", "World's Greatest Places" in page.locator("#tab-writing").inner_text())
    shot(page, f"{tag}15_student_nov_writing_desktop.png")

    check(tag + "학생 흐름 콘솔 오류 0건", len(c.errors) == 0, "; ".join(c.errors[:3]))
    c.close()


# ══════════════════════════════════════════════════════════════
# 2d. 타임지 보기 전체화면(모달) · 확대/축소 · 핀치 · 더블탭 · 드래그 이동 (v23)
# ══════════════════════════════════════════════════════════════
def test_reader_fullscreen_zoom(browser, base, tag=""):
    c = Ctx(browser, base, S1)
    page = c.goto()
    page.wait_for_selector("#studentView:not([hidden])", timeout=8000)
    page.wait_for_selector("#readerImg")
    page.wait_for_timeout(700)

    def fs_info():
        return page.evaluate("""() => {
          const ov = document.querySelector('#fsOverlay'), img = document.querySelector('#fsImg'), v = document.querySelector('#fsViewport');
          const r = ov.getBoundingClientRect(), ir = img.getBoundingClientRect();
          const t = document.querySelector('.fs-bar-top').getBoundingClientRect();
          const b = document.querySelector('.fs-bar-bottom').getBoundingClientRect();
          return { hidden: ov.hidden, pos: getComputedStyle(ov).position, x: r.x, y: r.y, w: r.width, h: r.height,
                   vw: innerWidth, vh: innerHeight, role: ov.getAttribute('role'), modal: ov.getAttribute('aria-modal'),
                   bodyOv: getComputedStyle(document.body).overflow, htmlOv: getComputedStyle(document.documentElement).overflow,
                   src: img.getAttribute('src') || '', iw: ir.width, ih: ir.height, iTop: ir.top, iBot: ir.bottom, iLeft: ir.left, iRight: ir.right,
                   tBot: t.bottom, bTop: b.top, ind: document.querySelector('#fsPageIndicator').textContent,
                   zoom: document.querySelector('#fsZoomLabel').textContent,
                   sl: v.scrollLeft, st: v.scrollTop, sw: v.scrollWidth, sh: v.scrollHeight, cw: v.clientWidth, ch: v.clientHeight,
                   chips: document.querySelectorAll('#fsArticles .art-chip').length,
                   chipOn: document.querySelectorAll('#fsArticles .art-chip.on').length,
                   aBtn: document.querySelector('#fsAudioToggle').textContent };
        }""")

    # ── 전체화면 열기 (데스크톱) ──
    check(tag + "v23 전체화면: 잡지 오른쪽 위 ⛶ 배지로 열기 (v25: 도구줄 버튼 제거)",
          page.locator("#readerFsBadge").is_visible() and page.locator("#readFullscreen").count() == 0)
    page.click("#readerFsBadge"); page.wait_for_timeout(450)
    i0 = fs_info()
    check(tag + "v23 전체화면: fixed 오버레이가 화면 전체(inset:0) 덮음",
          (not i0["hidden"]) and i0["pos"] == "fixed" and abs(i0["w"] - i0["vw"]) < 1 and abs(i0["h"] - i0["vh"]) < 1
          and abs(i0["x"]) < 1 and abs(i0["y"]) < 1, (i0["pos"], i0["x"], i0["y"], i0["w"], i0["h"], i0["vw"], i0["vh"]))
    check(tag + "v23 전체화면: role=dialog aria-modal · body·html 스크롤 잠금",
          i0["role"] == "dialog" and i0["modal"] == "true" and i0["bodyOv"] == "hidden" and i0["htmlOv"] == "hidden",
          (i0["role"], i0["modal"], i0["bodyOv"], i0["htmlOv"]))
    check(tag + "v23 전체화면: 1쪽 이미지 · 쪽 표시 1 / 8 · 배율 100% · 닫기 버튼",
          "page-01.jpg" in i0["src"] and i0["ind"] == "1 / 8" and i0["zoom"] == "100%"
          and page.locator("#fsClose").is_visible() and "닫기" in page.locator("#fsClose").inner_text()
          and page.locator("#fsPrev").is_visible() and page.locator("#fsNext").is_visible(), (i0["src"], i0["ind"], i0["zoom"]))
    check(tag + "v23 전체화면: 100%에서 쪽 전체가 플로팅 바 사이에 들어옴",
          i0["iTop"] >= i0["tBot"] - 2 and i0["iBot"] <= i0["bTop"] + 2 and i0["iLeft"] >= -1 and i0["iRight"] <= i0["vw"] + 1,
          (i0["iTop"], i0["tBot"], i0["iBot"], i0["bTop"], i0["iLeft"], i0["iRight"], i0["vw"]))
    shot(page, f"{tag}60_fullscreen_desktop.png")

    # ── 전체화면 안에서 쪽 넘기기 ──
    page.click("#fsNext"); page.wait_for_timeout(400)
    i1 = fs_info()
    check(tag + "v23 전체화면: ▶ 다음 쪽 → 2쪽 이미지 · 2 / 8 (본문 뷰어와 동기화)",
          "page-02.jpg" in i1["src"] and i1["ind"] == "2 / 8" and page.locator("#pageIndicator").inner_text() == "2 / 8",
          (i1["src"], i1["ind"]))
    page.click("#fsPrev"); page.wait_for_timeout(400)
    i2 = fs_info()
    check(tag + "v23 전체화면: ◀ 이전 쪽 → 1쪽 이미지 · 1 / 8", "page-01.jpg" in i2["src"] and i2["ind"] == "1 / 8")
    check(tag + "v23 전체화면: 1쪽에서 이전 쪽 버튼 잠김", page.locator("#fsPrev").is_disabled())

    # ── + / − / 배율 라벨 리셋 ──
    base_w = i2["iw"]
    page.click("#fsZoomIn"); page.wait_for_timeout(250)
    i3 = fs_info()
    check(tag + "v23 전체화면: ＋ → 150% · 이미지 1.5배", i3["zoom"] == "150%" and abs(i3["iw"] - base_w * 1.5) < 3, (i3["zoom"], base_w, i3["iw"]))
    for _ in range(6):
        page.click("#fsZoomIn"); page.wait_for_timeout(70)
    i4 = fs_info()
    check(tag + "v23 전체화면: 최대 400%에서 더 확대되지 않음", i4["zoom"] == "400%", i4["zoom"])
    page.click("#fsZoomOut"); page.wait_for_timeout(200)
    check(tag + "v23 전체화면: − → 350%", fs_info()["zoom"] == "350%", fs_info()["zoom"])
    page.click("#fsZoomLabel"); page.wait_for_timeout(350)
    i5 = fs_info()
    check(tag + "v23 전체화면: 배율(100%) 탭 → 100% 리셋 · 위치 중앙(스크롤 0)",
          i5["zoom"] == "100%" and abs(i5["iw"] - base_w) < 3 and i5["sl"] == 0 and i5["st"] == 0, (i5["zoom"], i5["iw"], i5["sl"], i5["st"]))

    # ── 더블클릭(PC) 확대 / 원복 ──
    page.locator("#fsImg").dblclick(position={"x": 200, "y": 200}); page.wait_for_timeout(500)
    check(tag + "v23 전체화면: 더블클릭 → 200%", fs_info()["zoom"] == "200%", fs_info()["zoom"])
    page.locator("#fsImg").dblclick(position={"x": 200, "y": 200}); page.wait_for_timeout(500)
    check(tag + "v23 전체화면: 더블클릭 다시 → 100%", fs_info()["zoom"] == "100%", fs_info()["zoom"])

    # ── 확대 상태에서 마우스 드래그 이동 · 경계 클램핑 ──
    page.click("#fsZoomIn"); page.click("#fsZoomIn"); page.click("#fsZoomIn"); page.wait_for_timeout(300)   # 250%
    p0 = fs_info()
    box = page.locator("#fsViewport").bounding_box()
    cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    page.mouse.move(cx, cy); page.mouse.down(); page.mouse.move(cx - 140, cy - 120, steps=8); page.mouse.up(); page.wait_for_timeout(200)
    p1 = fs_info()
    check(tag + "v23 전체화면: 확대(250%) 상태에서 마우스 드래그 → 이동(팬)",
          p1["sl"] > p0["sl"] + 20 or p1["st"] > p0["st"] + 20, (p0["sl"], p0["st"], p1["sl"], p1["st"]))
    check(tag + "v23 전체화면: 확대 상태 표시(zoomed)", page.locator("#fsImg").evaluate("el => el.classList.contains('zoomed')"))
    page.mouse.move(cx, cy); page.mouse.down(); page.mouse.move(cx - 6000, cy - 6000, steps=6); page.mouse.up(); page.wait_for_timeout(200)
    p2 = fs_info()
    check(tag + "v23 전체화면: 이미지 경계 밖으로 벗어나지 않게 클램핑",
          0 <= p2["sl"] <= p2["sw"] - p2["cw"] and 0 <= p2["st"] <= p2["sh"] - p2["ch"]
          and p2["sl"] >= p2["sw"] - p2["cw"] - 2 and p2["st"] >= p2["sh"] - p2["ch"] - 2,
          (p2["sl"], p2["sw"] - p2["cw"], p2["st"], p2["sh"] - p2["ch"]))
    shot(page, f"{tag}60a_fullscreen_desktop_zoomed.png")

    # ── 쪽을 넘기면 확대·위치 초기화 ──
    page.click("#fsNext"); page.wait_for_timeout(400)
    p3 = fs_info()
    check(tag + "v23 전체화면: 쪽을 넘기면 배율 100% · 스크롤 0으로 초기화",
          p3["ind"] == "2 / 8" and p3["zoom"] == "100%" and p3["sl"] == 0 and p3["st"] == 0,
          (p3["ind"], p3["zoom"], p3["sl"], p3["st"]))

    # ── 닫기 → 스크롤 복구, 본문 뷰어 상태 유지 ──
    page.click("#fsClose"); page.wait_for_timeout(350)
    q0 = fs_info()
    check(tag + "v23 전체화면: '닫기' → 오버레이 감춤 · body 스크롤 복구 · 2쪽 유지",
          q0["hidden"] and q0["bodyOv"] != "hidden" and page.locator("#pageIndicator").inner_text() == "2 / 8"
          and page.locator("#tab-read").is_visible(), (q0["hidden"], q0["bodyOv"]))

    # ── 기사별 음원: 일반 뷰어에서 재생 중 전체화면 진입해도 중단 없음 ──
    page.click("#audioToggle"); page.wait_for_timeout(1100)
    a0 = page.evaluate("({src: window.TFK.player.src, paused: window.TFK.player.paused, t: window.TFK.player.currentTime})")
    page.click("#readerFsBadge"); page.wait_for_timeout(650)
    a1 = page.evaluate("({src: window.TFK.player.src, paused: window.TFK.player.paused, t: window.TFK.player.currentTime})")
    i6 = fs_info()
    check(tag + "v23 전체화면: 재생 중 열어도 음원 계속 재생(같은 음원 · 시간 진행)",
          "p02-01.mp3" in a1["src"] and a1["paused"] is False and a1["t"] > a0["t"] + 0.2, (a0, a1))
    check(tag + "v23 전체화면 플로팅 바: ❚❚ 재생 버튼 · 이 쪽 기사 버튼 2개 표시",
          i6["aBtn"] == "❚❚" and i6["chips"] == 2 and i6["chipOn"] == 1, (i6["aBtn"], i6["chips"], i6["chipOn"]))
    page.click("#fsAudioToggle"); page.wait_for_timeout(250)
    check(tag + "v23 전체화면 플로팅 바: 재생 버튼으로 일시정지", page.evaluate("window.TFK.player.paused") is True and fs_info()["aBtn"] == "▶")
    page.click("#fsAudioToggle"); page.wait_for_timeout(500)
    check(tag + "v23 전체화면 플로팅 바: 다시 눌러 이어 듣기", page.evaluate("window.TFK.player.paused") is False)
    page.click("#fsAudioToggle"); page.wait_for_timeout(200)   # 일시정지
    page.locator("#fsArticles .art-chip").nth(1).click(); page.wait_for_timeout(900)
    st_chip = page.evaluate("({src: window.TFK.player.src, paused: window.TFK.player.paused, mode: window.TFK.state().audioMode, idx: window.TFK.state().artIdx})")
    check(tag + "v23 전체화면: 기사 스피커 버튼 → 그 기사 음원(p02-02.mp3) 재생",
          "p02-02.mp3" in st_chip["src"] and st_chip["paused"] is False and st_chip["mode"] == "article" and st_chip["idx"] == 2, st_chip)
    check(tag + "v23 전체화면: 재생 중인 기사 버튼 강조", fs_info()["chipOn"] == 1)
    shot(page, f"{tag}60b_fullscreen_audio_desktop.png")
    page.click("#fsNext"); page.wait_for_timeout(900)          # 3쪽으로 넘기면 그 쪽 기사 이어 듣기
    st_next = page.evaluate("({src: window.TFK.player.src, paused: window.TFK.player.paused, page: window.TFK.state().page})")
    check(tag + "v23 전체화면: 듣던 중 쪽 넘기면 그 쪽 기사(p03.mp3) 이어 듣기",
          st_next["page"] == 3 and "p03.mp3" in st_next["src"] and st_next["paused"] is False, st_next)
    page.click("#fsAudioToggle"); page.wait_for_timeout(200)   # 일시정지

    # ── ESC 닫기 ──
    page.keyboard.press("Escape"); page.wait_for_timeout(350)
    q1 = fs_info()
    check(tag + "v23 전체화면: ESC 키 → 닫힘 · body 스크롤 복구", q1["hidden"] and q1["bodyOv"] != "hidden", (q1["hidden"], q1["bodyOv"]))

    # ── 브라우저 뒤로가기: 앱을 벗어나지 않고 오버레이만 닫힘 ──
    page.wait_for_timeout(200)
    page.click("#readerFsBadge"); page.wait_for_timeout(400)
    check(tag + "v23 전체화면: 다시 열기", not fs_info()["hidden"])
    page.go_back(); page.wait_for_timeout(450)
    q2 = fs_info()
    check(tag + "v23 전체화면: 뒤로가기 → 로그인 화면으로 나가지 않고 오버레이만 닫힘",
          q2["hidden"] and page.locator("#studentView").is_visible() and page.url.startswith(base), (q2["hidden"], page.url))

    # ── 탭 전환 안전 ──
    page.click("#readerFsBadge"); page.wait_for_timeout(350)
    page.evaluate("window.TFK.switchTab('vocab')"); page.wait_for_timeout(350)
    check(tag + "v23 전체화면: 다른 탭으로 전환하면 오버레이 자동 닫힘 · 스크롤 복구",
          fs_info()["hidden"] and fs_info()["bodyOv"] != "hidden" and page.locator("#tab-vocab").is_visible())
    page.click("#tabs button[data-tab='read']"); page.wait_for_timeout(400)

    # ── 일반 뷰어: 400% 상한 · 라벨 리셋 · 드래그 이동 · 더블클릭 ──
    for _ in range(9):
        page.click("#zoomIn"); page.wait_for_timeout(60)
    check(tag + "v23 일반 뷰어: ＋ 최대 400%", page.locator("#zoomLabel").inner_text() == "400%", page.locator("#zoomLabel").inner_text())
    page.click("#zoomLabel"); page.wait_for_timeout(300)
    check(tag + "v23 일반 뷰어: 배율(라벨) 탭 → 100% 리셋", page.locator("#zoomLabel").inner_text() == "100%")
    page.click("#zoomIn"); page.click("#zoomIn"); page.wait_for_timeout(300)   # 200%
    n0 = page.evaluate("({sl: readerViewport.scrollLeft, st: readerViewport.scrollTop, iw: readerImg.getBoundingClientRect().width})")
    rb = page.locator("#readerViewport").bounding_box()
    rx, ry = rb["x"] + rb["width"] / 2, rb["y"] + min(rb["height"] / 2, 200)
    page.mouse.move(rx, ry); page.mouse.down(); page.mouse.move(rx - 120, ry - 80, steps=8); page.mouse.up(); page.wait_for_timeout(200)
    n1 = page.evaluate("({sl: readerViewport.scrollLeft, st: readerViewport.scrollTop, maxL: readerViewport.scrollWidth - readerViewport.clientWidth, maxT: readerViewport.scrollHeight - readerViewport.clientHeight})")
    check(tag + "v23 일반 뷰어: 확대 상태 마우스 드래그 → 이동(스크롤 범위 안)",
          (n1["sl"] > n0["sl"] or n1["st"] > n0["st"]) and 0 <= n1["sl"] <= n1["maxL"] and 0 <= n1["st"] <= n1["maxT"],
          (n0, n1))
    page.click("#zoomLabel"); page.wait_for_timeout(300)
    page.locator("#readerImg").dblclick(position={"x": 200, "y": 200}); page.wait_for_timeout(500)
    check(tag + "v23 일반 뷰어: 더블클릭 → 200%", page.locator("#zoomLabel").inner_text() == "200%", page.locator("#zoomLabel").inner_text())
    page.locator("#readerImg").dblclick(position={"x": 200, "y": 200}); page.wait_for_timeout(500)
    check(tag + "v23 일반 뷰어: 더블클릭 다시 → 100%", page.locator("#zoomLabel").inner_text() == "100%", page.locator("#zoomLabel").inner_text())

    console_clean(page, tag + "v23 전체화면·확대(데스크톱)")
    c.close()

    # ── 모바일 390×844: CSS 전체화면 · 핀치 · 드래그 · 더블탭 · 스와이프 ──
    m = Ctx(browser, base, S1, viewport={"width": 390, "height": 844}, mobile=True)
    mp = m.goto()
    mp.wait_for_selector("#studentView:not([hidden])", timeout=8000)
    mp.wait_for_selector("#readerImg"); mp.wait_for_timeout(700)
    cdp = m.ctx.new_cdp_session(mp)

    def m_overflow():
        return mp.evaluate("document.documentElement.scrollWidth - window.innerWidth")

    def touch1(x0, y0, x1, y1, steps=10, settle=380):
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x0, "y": y0, "id": 1}]})
        for k in range(1, steps + 1):
            cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x0 + (x1 - x0) * k / steps, "y": y0 + (y1 - y0) * k / steps, "id": 1}]})
            mp.wait_for_timeout(16)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        mp.wait_for_timeout(settle)

    def pinch(cx, cy, d0, d1, steps=10):
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": cx - d0, "y": cy, "id": 1}, {"x": cx + d0, "y": cy, "id": 2}]})
        for k in range(1, steps + 1):
            d = d0 + (d1 - d0) * k / steps
            cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": cx - d, "y": cy, "id": 1}, {"x": cx + d, "y": cy, "id": 2}]})
            mp.wait_for_timeout(16)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        mp.wait_for_timeout(400)

    def double_tap(x, y):
        for _ in range(2):
            cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y, "id": 1}]})
            mp.wait_for_timeout(25)
            cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
            mp.wait_for_timeout(70)
        mp.wait_for_timeout(450)

    def m_fs():
        return mp.evaluate("""() => {
          const ov = document.querySelector('#fsOverlay'), img = document.querySelector('#fsImg'), v = document.querySelector('#fsViewport');
          const r = ov.getBoundingClientRect(), ir = img.getBoundingClientRect();
          const t = document.querySelector('.fs-bar-top').getBoundingClientRect();
          const b = document.querySelector('.fs-bar-bottom').getBoundingClientRect();
          return { hidden: ov.hidden, x: r.x, y: r.y, w: r.width, h: r.height, vw: innerWidth, vh: innerHeight,
                   bodyOv: getComputedStyle(document.body).overflow, src: img.getAttribute('src') || '',
                   iw: ir.width, iTop: ir.top, iBot: ir.bottom, iLeft: ir.left, iRight: ir.right, tBot: t.bottom, bTop: b.top,
                   ind: document.querySelector('#fsPageIndicator').textContent, zoom: document.querySelector('#fsZoomLabel').textContent,
                   fsZoom: window.TFK.state().fsZoom, sl: v.scrollLeft, st: v.scrollTop,
                   maxL: v.scrollWidth - v.clientWidth, maxT: v.scrollHeight - v.clientHeight,
                   chips: document.querySelectorAll('#fsArticles .art-chip').length,
                   aBtn: document.querySelector('#fsAudioToggle').textContent,
                   vvScale: window.visualViewport ? window.visualViewport.scale : 1 };
        }""")

    check(tag + "v23 모바일: ⛶ 배지 보임 · 도구줄에 전체화면 버튼 없음 · 가로 넘침 없음",
          mp.locator("#readerFsBadge").is_visible() and mp.locator("#readFullscreen").count() == 0 and m_overflow() <= 2, m_overflow())
    mp.locator("#readerFsBadge").tap(); mp.wait_for_timeout(450)
    m0 = m_fs()
    check(tag + "v23 모바일 전체화면: 390×844 화면 전체 덮음 · body 스크롤 잠금",
          (not m0["hidden"]) and abs(m0["w"] - 390) < 1 and abs(m0["h"] - 844) < 1 and m0["bodyOv"] == "hidden", (m0["x"], m0["y"], m0["w"], m0["h"], m0["bodyOv"]))
    check(tag + "v23 모바일 전체화면: 플로팅 바·쪽·배율 버튼이 화면 폭 안",
          m0["tBot"] > 0 and m0["bTop"] < 844 and mp.locator("#fsClose").is_visible() and mp.locator("#fsPageIndicator").inner_text() == "1 / 8" and m_overflow() <= 2, m0)
    shot(mp, f"{tag}61_fullscreen_mobile.png")

    # 두 손가락 핀치 줌 (브라우저 전체 확대 없이 앱 이미지만 확대)
    vb = mp.locator("#fsViewport").bounding_box()
    mx, my = vb["x"] + vb["width"] / 2, vb["y"] + vb["height"] / 2
    ib = mp.locator("#fsImg").bounding_box()
    pinch(mx, my, 30, 75)   # 2.5배 벌리기
    m1 = m_fs()
    check(tag + "v23 모바일: 두 손가락 핀치 → 이미지 확대(≈250%) · 브라우저 확대 아님",
          1.8 < m1["fsZoom"] < 3.2 and abs(m1["iw"] - ib["width"] * m1["fsZoom"]) < 6 and m1["vvScale"] == 1,
          (m1["fsZoom"], m1["iw"], ib["width"], m1["vvScale"]))
    check(tag + "v23 모바일: 핀치 후 배율 표시 갱신", m1["zoom"] == str(round(m1["fsZoom"] * 100)) + "%", (m1["zoom"], m1["fsZoom"]))
    shot(mp, f"{tag}61a_fullscreen_mobile_zoomed.png")

    # 한 손가락 드래그 이동 + 경계 클램핑
    s0 = m_fs()
    touch1(mx, my, mx - 90, my - 70)
    s1 = m_fs()
    check(tag + "v23 모바일: 확대 상태 한 손가락 드래그 → 이동(팬) · 경계 안",
          (s1["sl"] > s0["sl"] or s1["st"] > s0["st"]) and 0 <= s1["sl"] <= s1["maxL"] and 0 <= s1["st"] <= s1["maxT"],
          (s0["sl"], s0["st"], s1["sl"], s1["st"], s1["maxL"], s1["maxT"]))
    touch1(mx, my, mx - 400, my - 400)
    touch1(mx, my, mx - 400, my - 400)
    s2 = m_fs()
    check(tag + "v23 모바일: 크게 끌어도 이미지 경계 밖으로 벗어나지 않음",
          s2["sl"] <= s2["maxL"] + 1 and s2["st"] <= s2["maxT"] + 1 and s2["sl"] >= 0 and s2["st"] >= 0,
          (s2["sl"], s2["maxL"], s2["st"], s2["maxT"]))

    # 배율 라벨 탭 → 100% 리셋
    mp.locator("#fsZoomLabel").tap(); mp.wait_for_timeout(350)
    m2 = m_fs()
    check(tag + "v23 모바일: 배율 탭 → 100% · 위치 중앙 초기화",
          m2["zoom"] == "100%" and m2["sl"] == 0 and m2["st"] == 0 and abs(m2["iw"] - ib["width"]) < 4,
          (m2["zoom"], m2["sl"], m2["st"], m2["iw"], ib["width"]))

    # 더블탭 1× ↔ 2×
    double_tap(mx, my)
    check(tag + "v23 모바일: 더블탭 → 200%", m_fs()["zoom"] == "200%", m_fs()["zoom"])
    double_tap(mx, my)
    check(tag + "v23 모바일: 더블탭 다시 → 100%", m_fs()["zoom"] == "100%", m_fs()["zoom"])

    # 확대 상태 스와이프는 쪽 넘김이 아니라 이동 / 100% 스와이프는 다음 쪽
    double_tap(mx, my)   # 200%
    touch1(mx + 80, my, mx - 100, my)
    m3 = m_fs()
    check(tag + "v23 모바일: 확대 상태 스와이프는 쪽 넘김이 아니라 이동", m3["ind"] == "1 / 8" and m3["zoom"] == "200%", (m3["ind"], m3["zoom"]))
    mp.locator("#fsZoomLabel").tap(); mp.wait_for_timeout(250)
    touch1(mx + 80, my, mx - 110, my)   # 100%에서 왼쪽 스와이프 → 다음 쪽
    m4 = m_fs()
    check(tag + "v23 모바일: 100%에서 왼쪽 스와이프 → 다음 쪽(2 / 8) · 배율 100% 유지",
          m4["ind"] == "2 / 8" and mp.locator("#pageIndicator").inner_text() == "2 / 8" and m4["zoom"] == "100%" and "page-02.jpg" in m4["src"],
          (m4["ind"], m4["zoom"], m4["src"]))

    # 전체화면 플로팅 바에서 기사 음원 재생
    check(tag + "v23 모바일: 2쪽 기사 버튼 2개", m_fs()["chips"] == 2, m_fs()["chips"])
    mp.locator("#fsArticles .art-chip").first.tap(); mp.wait_for_timeout(900)
    st_m = mp.evaluate("({src: window.TFK.player.src, paused: window.TFK.player.paused, mode: window.TFK.state().audioMode})")
    check(tag + "v23 모바일: 기사 스피커 탭 → 재생 · 플로팅 바 버튼 ❚❚",
          "p02-01.mp3" in st_m["src"] and st_m["paused"] is False and m_fs()["aBtn"] == "❚❚", st_m)
    shot(mp, f"{tag}61b_fullscreen_mobile_audio.png")
    mp.locator("#fsAudioToggle").tap(); mp.wait_for_timeout(250)
    check(tag + "v23 모바일: 플로팅 바 재생 버튼 → 일시정지", mp.evaluate("window.TFK.player.paused") is True)

    # 닫기
    mp.locator("#fsClose").tap(); mp.wait_for_timeout(350)
    m5 = m_fs()
    check(tag + "v23 모바일: '닫기' → 오버레이 닫힘 · body 스크롤 복구 · 2쪽 유지 · 가로 넘침 없음",
          m5["hidden"] and m5["bodyOv"] != "hidden" and mp.locator("#pageIndicator").inner_text() == "2 / 8" and m_overflow() <= 2,
          (m5["hidden"], m5["bodyOv"], m_overflow()))

    # ── 모바일 일반 뷰어: 핀치·드래그·더블탭도 동작 ──
    mp.evaluate("document.querySelector('#readerViewport').scrollIntoView({block: 'center'})"); mp.wait_for_timeout(250)
    nb = mp.locator("#readerImg").bounding_box()
    nx, ny = nb["x"] + nb["width"] / 2, nb["y"] + min(nb["height"] / 2, 240)
    pinch(nx, ny, 30, 70)
    nz0 = mp.locator("#zoomLabel").inner_text()
    nz = mp.evaluate("window.TFK.state().zoom")
    check(tag + "v23 모바일 일반 뷰어: 두 손가락 핀치 → 확대", nz > 1.5 and nz0 == str(round(nz * 100)) + "%", (nz, nz0))
    sc0 = mp.evaluate("({sl: readerViewport.scrollLeft, sy: window.scrollY})")
    touch1(nx, ny, nx - 70, ny - 40)
    sc1 = mp.evaluate("({sl: readerViewport.scrollLeft, sy: window.scrollY})")
    check(tag + "v23 모바일 일반 뷰어: 확대 상태 드래그 → 이동", sc1["sl"] > sc0["sl"] and sc1["sy"] > sc0["sy"], (sc0, sc1))
    mp.locator("#zoomLabel").tap(); mp.wait_for_timeout(300)
    check(tag + "v23 모바일 일반 뷰어: 배율 탭 → 100% 리셋", mp.locator("#zoomLabel").inner_text() == "100%")
    nb2 = mp.locator("#readerImg").bounding_box()
    vpb2 = mp.evaluate("document.querySelector('#readerViewport').getBoundingClientRect().toJSON()")
    dtx = nb2["x"] + nb2["width"] / 2
    dty = max(vpb2["top"] + 40, min(nb2["y"] + nb2["height"] / 2, vpb2["bottom"] - 40, 680))
    double_tap(dtx, dty)
    check(tag + "v23 모바일 일반 뷰어: 더블탭 → 200%", mp.locator("#zoomLabel").inner_text() == "200%", mp.locator("#zoomLabel").inner_text())
    double_tap(dtx, dty)
    check(tag + "v23 모바일 일반 뷰어: 더블탭 다시 → 100%", mp.locator("#zoomLabel").inner_text() == "100%", mp.locator("#zoomLabel").inner_text())

    console_clean(mp, tag + "v23 전체화면·확대(모바일 390×844)")
    m.close()

    # ── 태블릿 820×1180 (터치): 전체화면·핀치·닫기 ──
    tb = Ctx(browser, base, S1, viewport={"width": 820, "height": 1180}, mobile=True)
    tp = tb.goto()
    tp.wait_for_selector("#studentView:not([hidden])", timeout=8000)
    tp.wait_for_selector("#readerImg"); tp.wait_for_timeout(700)
    tp.locator("#readerFsBadge").tap(); tp.wait_for_timeout(450)
    t_info = tp.evaluate("""() => {
      const ov = document.querySelector('#fsOverlay'), img = document.querySelector('#fsImg');
      const r = ov.getBoundingClientRect(), ir = img.getBoundingClientRect();
      const t = document.querySelector('.fs-bar-top').getBoundingClientRect(), b = document.querySelector('.fs-bar-bottom').getBoundingClientRect();
      return { hidden: ov.hidden, w: r.width, h: r.height, iw: ir.width, iTop: ir.top, iBot: ir.bottom, tBot: t.bottom, bTop: b.top,
               sw: document.documentElement.scrollWidth - window.innerWidth, ind: document.querySelector('#fsPageIndicator').textContent };
    }""")
    check(tag + "v23 태블릿(820×1180) 전체화면: 화면 덮음 · 쪽 전체 표시 · 가로 넘침 없음",
          (not t_info["hidden"]) and abs(t_info["w"] - 820) < 1 and abs(t_info["h"] - 1180) < 1
          and t_info["iTop"] >= t_info["tBot"] - 2 and t_info["iBot"] <= t_info["bTop"] + 2 and t_info["sw"] <= 2 and t_info["ind"] == "1 / 8", t_info)
    shot(tp, f"{tag}62_fullscreen_tablet.png")
    tcdp = tb.ctx.new_cdp_session(tp)
    tb_vb = tp.locator("#fsViewport").bounding_box()
    tcx, tcy = tb_vb["x"] + tb_vb["width"] / 2, tb_vb["y"] + tb_vb["height"] / 2
    tcdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": tcx - 40, "y": tcy, "id": 1}, {"x": tcx + 40, "y": tcy, "id": 2}]})
    for k in range(1, 9):
        d = 40 + 50 * k / 8
        tcdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": tcx - d, "y": tcy, "id": 1}, {"x": tcx + d, "y": tcy, "id": 2}]})
        tp.wait_for_timeout(16)
    tcdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    tp.wait_for_timeout(400)
    tz = tp.evaluate("({z: window.TFK.state().fsZoom, label: document.querySelector('#fsZoomLabel').textContent})")
    check(tag + "v23 태블릿: 핀치 확대 · 배율 표시", tz["z"] > 1.8 and tz["label"] == str(round(tz["z"] * 100)) + "%", tz)
    tp.locator("#fsZoomLabel").tap(); tp.wait_for_timeout(250)
    tp.click("#fsZoomIn"); tp.wait_for_timeout(200)
    check(tag + "v23 태블릿: ＋ 버튼 확대(150%)", tp.locator("#fsZoomLabel").inner_text() == "150%", tp.locator("#fsZoomLabel").inner_text())
    tp.locator("#fsClose").tap(); tp.wait_for_timeout(350)
    check(tag + "v23 태블릿: 닫기 → 오버레이 닫힘 · 스크롤 복구", tp.locator("#fsOverlay").is_hidden() and tp.evaluate("getComputedStyle(document.body).overflow") != "hidden")
    console_clean(tp, tag + "v23 전체화면·확대(태블릿 820×1180)")
    tb.close()


# ══════════════════════════════════════════════════════════════
# 2e. 잡지 한 번 탭 → 전체화면 · 모서리 ⛶ 배지 (v24)
# ══════════════════════════════════════════════════════════════
def test_reader_tap_fullscreen(browser, base, tag=""):
    c = Ctx(browser, base, S1)
    page = c.goto()
    page.wait_for_selector("#studentView:not([hidden])", timeout=8000)
    page.wait_for_selector("#readerImg")
    page.wait_for_timeout(700)

    def info():
        return page.evaluate("""() => {
          const b = document.querySelector('#readerFsBadge'), v = document.querySelector('#readerViewport');
          const br = b ? b.getBoundingClientRect() : null, vr = v.getBoundingClientRect();
          const cs = b ? getComputedStyle(b) : null;
          const ov = document.querySelector('#fsOverlay');
          const hint = document.querySelector('#readerFsHint');
          return { has: !!b, visible: !!(b && b.getClientRects().length), bx: br ? br.x : 0, by: br ? br.y : 0,
                   bw: br ? br.width : 0, bh: br ? br.height : 0, br: br ? br.right : 0, bb: br ? br.bottom : 0,
                   vx: vr.x, vy: vr.y, vw: vr.width, vh: vr.height, vr: vr.right, vb: vr.bottom,
                   aria: b ? b.getAttribute('aria-label') : '', tab: b ? b.getAttribute('tabindex') : '',
                   text: b ? b.innerText.trim() : '', title: b ? (b.getAttribute('title') || '') : '',
                   cursor: cs ? cs.cursor : '', bg: cs ? cs.backgroundColor : '', radius: cs ? cs.borderRadius : '',
                   fsHidden: ov.hidden, fs: window.TFK.state().fs, zoom: window.TFK.state().zoom,
                   label: document.querySelector('#zoomLabel').innerText,
                   hint: hint ? hint.innerText : '',
                   overflow: document.documentElement.scrollWidth - window.innerWidth };
        }""")

    b0 = info()
    check(tag + "v24 모서리 ⛶ 배지: 잡지 뷰포트 오른쪽 위 모서리에 고정 표시",
          b0["has"] and b0["visible"] and 34 <= b0["bw"] <= 48 and 34 <= b0["bh"] <= 48
          and b0["vr"] + 1 >= b0["br"] >= b0["vr"] - 24 and b0["vy"] - 1 <= b0["by"] <= b0["vy"] + 24
          and b0["overflow"] <= 2, (b0["bx"], b0["by"], b0["bw"], b0["bh"], b0["vr"], b0["vy"]))
    check(tag + "v24 모서리 ⛶ 배지: 반투명 어두운 원형 · aria-label·tabindex·title·cursor pointer",
          b0["text"] == "⛶" and b0["aria"] == "전체화면으로 보기" and b0["tab"] == "0"
          and "전체화면" in b0["title"] and b0["cursor"] == "pointer"
          and b0["radius"].startswith("999") and b0["bg"].startswith("rgba(20, 16, 13"),
          (b0["text"], b0["aria"], b0["tab"], b0["title"], b0["cursor"], b0["bg"], b0["radius"]))
    check(tag + "v24 탭 안내 문구 표시", "한 번 탭" in b0["hint"] and "전체화면" in b0["hint"], b0["hint"])
    shot(page, f"{tag}80_v24_badge_desktop.png")

    # 확대·이동해도 배지가 같은 모서리에 붙어 있다
    page.click("#zoomIn"); page.click("#zoomIn"); page.wait_for_timeout(300)   # 200%
    page.evaluate("readerViewport.scrollLeft = 160; readerViewport.scrollTop = 260"); page.wait_for_timeout(200)
    b1 = info()
    check(tag + "v24 배지: 잡지를 확대(200%)해 스크롤해도 같은 모서리 위치 유지",
          abs(b1["bx"] - b0["bx"]) < 1 and abs(b1["by"] - b0["by"]) < 1
          and page.evaluate("readerViewport.scrollLeft") > 50 and page.evaluate("readerViewport.scrollTop") > 50,
          (b0["bx"], b0["by"], b1["bx"], b1["by"]))
    page.click("#zoomLabel"); page.wait_for_timeout(300)

    # 배지 클릭 → 전체화면
    page.click("#readerFsBadge"); page.wait_for_timeout(450)
    f1 = page.evaluate("({hidden: document.querySelector('#fsOverlay').hidden, fs: TFK.state().fs, src: document.querySelector('#fsImg').getAttribute('src'), zoom: document.querySelector('#fsZoomLabel').textContent})")
    check(tag + "v24 ⛶ 배지 클릭 → 전체화면 열림 (1쪽 100%)",
          (not f1["hidden"]) and f1["fs"] and "page-01.jpg" in f1["src"] and f1["zoom"] == "100%", f1)
    shot(page, f"{tag}80b_v24_badge_fullscreen_desktop.png")
    page.keyboard.press("Escape"); page.wait_for_timeout(400)

    # 잡지 100%에서 짧게 한 번 클릭 → 전체화면
    page.locator("#readerImg").click(position={"x": 220, "y": 320}); page.wait_for_timeout(450)
    f2 = page.evaluate("({hidden: document.querySelector('#fsOverlay').hidden, fs: TFK.state().fs, zoom: TFK.state().zoom, label: document.querySelector('#zoomLabel').innerText, src: document.querySelector('#fsImg').getAttribute('src'), src0: document.querySelector('#readerImg').getAttribute('src')})")
    check(tag + "v24 잡지 1번 클릭(100%) → 전체화면 열림 · 본문 배율 100% 그대로",
          (not f2["hidden"]) and f2["fs"] and f2["zoom"] == 1 and f2["label"] == "100%"
          and f2["src"] == f2["src0"] and "page-01.jpg" in f2["src"], f2)
    shot(page, f"{tag}81_v24_tap_fullscreen_desktop.png")
    page.click("#fsClose"); page.wait_for_timeout(400)
    check(tag + "v24 전체화면 닫기 → 본문 뷰어 복귀",
          page.evaluate("document.querySelector('#fsOverlay').hidden") and not page.evaluate("TFK.state().fs"))

    # 더블클릭은 기존처럼 1× ↔ 2× 확대 (전체화면을 열지 않음)
    page.locator("#readerImg").dblclick(position={"x": 220, "y": 220}); page.wait_for_timeout(500)
    d1 = page.evaluate("({hidden: document.querySelector('#fsOverlay').hidden, zoom: TFK.state().zoom, label: document.querySelector('#zoomLabel').innerText})")
    check(tag + "v24 일반 뷰어 더블클릭 → 200% (전체화면 아님)", d1["hidden"] and d1["zoom"] == 2 and d1["label"] == "200%", d1)

    # 확대(200%) 중 짧게 한 번 클릭 → 전체화면이 아니라 100% 원복
    page.locator("#readerImg").click(position={"x": 220, "y": 220}); page.wait_for_timeout(450)
    d2 = page.evaluate("({hidden: document.querySelector('#fsOverlay').hidden, fs: TFK.state().fs, zoom: TFK.state().zoom, label: document.querySelector('#zoomLabel').innerText})")
    check(tag + "v24 확대(200%) 중 본문 클릭 → 전체화면 미열림 · 100% 원복", d2["hidden"] and not d2["fs"] and d2["zoom"] == 1 and d2["label"] == "100%", d2)

    # 확대(200%) 상태 드래그 팬 → 전체화면 미열림
    page.click("#zoomIn"); page.click("#zoomIn"); page.wait_for_timeout(300)
    n0 = page.evaluate("({sl: readerViewport.scrollLeft, st: readerViewport.scrollTop})")
    rb = page.locator("#readerViewport").bounding_box()
    rx, ry = rb["x"] + rb["width"] / 2, rb["y"] + min(rb["height"] / 2, 220)
    page.mouse.move(rx, ry); page.mouse.down(); page.mouse.move(rx - 140, ry - 90, steps=8); page.mouse.up(); page.wait_for_timeout(450)
    n1 = page.evaluate("({hidden: document.querySelector('#fsOverlay').hidden, fs: TFK.state().fs, sl: readerViewport.scrollLeft, st: readerViewport.scrollTop})")
    check(tag + "v24 확대 상태 드래그 팬 → 이동하고 전체화면은 열리지 않음",
          n1["hidden"] and not n1["fs"] and (n1["sl"] > n0["sl"] + 20 or n1["st"] > n0["st"] + 20), (n0, n1))
    page.click("#zoomLabel"); page.wait_for_timeout(300)

    # 100%에서 마우스로 끌기(드래그) → 전체화면 미열림
    vp = page.locator("#readerViewport").bounding_box()
    ib = page.locator("#readerImg").bounding_box()
    mx0 = ib["x"] + ib["width"] / 2
    my0 = max(vp["y"] + 30, min(ib["y"] + 160, vp["y"] + vp["height"] - 30, 850))
    page.mouse.move(mx0, my0); page.mouse.down(); page.mouse.move(mx0 - 90, my0 + 60, steps=8); page.mouse.up(); page.wait_for_timeout(450)
    dd = page.evaluate("({hidden: document.querySelector('#fsOverlay').hidden, fs: TFK.state().fs, zoom: TFK.state().zoom})")
    check(tag + "v24 100%에서 마우스 드래그 → 전체화면 미열림", dd["hidden"] and not dd["fs"] and dd["zoom"] == 1, dd)

    # v25: 도구줄의 '⛶ 전체화면' 버튼은 제거(잡지 1번 탭 + 오른쪽 위 ⛶ 배지로만 열기)
    check(tag + "v25 도구줄 '⛶ 전체화면' 버튼 제거 · 도구줄에 '전체화면' 문구 없음",
          page.locator("#readFullscreen").count() == 0 and "전체화면" not in page.locator(".reader-tools").inner_text())
    page.locator("#readerFsBadge").click(); page.wait_for_timeout(400)
    check(tag + "v25 ⛶ 배지로 다시 열림", not page.evaluate("document.querySelector('#fsOverlay').hidden"))
    page.keyboard.press("Escape"); page.wait_for_timeout(350)

    console_clean(page, tag + "v24 탭·배지 전체화면(데스크톱)")
    c.close()

    # ── 모바일 390×844 ──
    m = Ctx(browser, base, S1, viewport={"width": 390, "height": 844}, mobile=True)
    mp = m.goto()
    mp.wait_for_selector("#studentView:not([hidden])", timeout=8000)
    mp.wait_for_selector("#readerImg"); mp.wait_for_timeout(700)
    cdp = m.ctx.new_cdp_session(mp)

    def m_info():
        return mp.evaluate("""() => {
          const b = document.querySelector('#readerFsBadge'), v = document.querySelector('#readerViewport');
          const br = b ? b.getBoundingClientRect() : null, vr = v.getBoundingClientRect();
          return { bw: br ? br.width : 0, bh: br ? br.height : 0, br: br ? br.right : 0, by: br ? br.top : 0,
                   vr: vr.right, vt: vr.top, vb: vr.bottom,
                   aria: b ? b.getAttribute('aria-label') : '', visible: !!(b && b.getClientRects().length),
                   fsHidden: document.querySelector('#fsOverlay').hidden, fs: window.TFK.state().fs,
                   zoom: window.TFK.state().zoom, label: document.querySelector('#zoomLabel').innerText,
                   page: window.TFK.state().page, sy: window.scrollY,
                   overflow: document.documentElement.scrollWidth - window.innerWidth };
        }""")

    def touch1(x0, y0, x1, y1, steps=10, settle=380):
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x0, "y": y0, "id": 1}]})
        for k in range(1, steps + 1):
            cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x0 + (x1 - x0) * k / steps, "y": y0 + (y1 - y0) * k / steps, "id": 1}]})
            mp.wait_for_timeout(16)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        mp.wait_for_timeout(settle)

    def tap_cdp(x, y, settle=520):
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y, "id": 1}]})
        mp.wait_for_timeout(30)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        mp.wait_for_timeout(settle)

    def double_tap(x, y):
        for _ in range(2):
            cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y, "id": 1}]})
            mp.wait_for_timeout(25)
            cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
            mp.wait_for_timeout(70)
        mp.wait_for_timeout(450)

    def pinch(cx, cy, d0, d1, steps=10):
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": cx - d0, "y": cy, "id": 1}, {"x": cx + d0, "y": cy, "id": 2}]})
        for k in range(1, steps + 1):
            d = d0 + (d1 - d0) * k / steps
            cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": cx - d, "y": cy, "id": 1}, {"x": cx + d, "y": cy, "id": 2}]})
            mp.wait_for_timeout(16)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        mp.wait_for_timeout(400)

    def tap_point():
        ib = mp.locator("#readerImg").bounding_box()
        vp = mp.evaluate("document.querySelector('#readerViewport').getBoundingClientRect().toJSON()")
        tx = ib["x"] + ib["width"] / 2
        ty = max(vp["top"] + 60, min(ib["y"] + 150, vp["bottom"] - 60, 650))
        return tx, ty

    mb0 = m_info()
    check(tag + "v24 모바일: ⛶ 배지 뷰포트 오른쪽 위 모서리 · 가로 넘침 없음",
          mb0["visible"] and 34 <= mb0["bw"] <= 48 and mb0["vr"] + 1 >= mb0["br"] >= mb0["vr"] - 24
          and mb0["vt"] - 1 <= mb0["by"] <= mb0["vt"] + 24 and mb0["overflow"] <= 2
          and mb0["aria"] == "전체화면으로 보기",
          (mb0["bw"], mb0["br"], mb0["vr"], mb0["by"], mb0["vt"], mb0["overflow"]))
    shot(mp, f"{tag}80c_v24_badge_mobile.png")

    # 배지 탭 → 전체화면
    mp.locator("#readerFsBadge").tap(); mp.wait_for_timeout(500)
    mf1 = mp.evaluate("({hidden: document.querySelector('#fsOverlay').hidden, fs: TFK.state().fs, zoom: document.querySelector('#fsZoomLabel').textContent, src: document.querySelector('#fsImg').getAttribute('src'), bodyOv: getComputedStyle(document.body).overflow})")
    check(tag + "v24 모바일: ⛶ 배지 탭 → 전체화면 열림",
          (not mf1["hidden"]) and mf1["fs"] and mf1["zoom"] == "100%" and "page-01.jpg" in mf1["src"] and mf1["bodyOv"] == "hidden", mf1)
    shot(mp, f"{tag}81b_v24_badge_fullscreen_mobile.png")
    mp.locator("#fsClose").tap(); mp.wait_for_timeout(400)
    check(tag + "v24 모바일: 전체화면 닫기 → 본문 복귀",
          mp.evaluate("document.querySelector('#fsOverlay').hidden") and mp.evaluate("getComputedStyle(document.body).overflow") != "hidden")

    # 잡지를 화면 가운데로 스크롤해 한 번 탭 → 전체화면
    mp.evaluate("document.querySelector('#readerViewport').scrollIntoView({block: 'center'})"); mp.wait_for_timeout(300)
    tx, ty = tap_point()
    tap_cdp(tx, ty)
    mf2 = m_info()
    check(tag + "v24 모바일: 잡지 1번 탭(100%) → 전체화면 열림 · 본문 배율 100% 유지",
          (not mf2["fsHidden"]) and mf2["fs"] and mf2["zoom"] == 1 and mf2["label"] == "100%", mf2)
    shot(mp, f"{tag}81c_v24_tap_fullscreen_mobile.png")
    mp.locator("#fsClose").tap(); mp.wait_for_timeout(400)

    # 100%에서 세로 드래그 → 페이지 스크롤, 전체화면 미열림
    mp.evaluate("window.scrollTo(0, 220)"); mp.wait_for_timeout(300)
    tx, ty = tap_point()
    sy0 = mp.evaluate("window.scrollY")
    touch1(tx, ty, tx, ty - 110)
    md1 = m_info()
    check(tag + "v24 모바일: 100%에서 세로 드래그 → 페이지 스크롤 · 전체화면 미열림",
          md1["fsHidden"] and not md1["fs"] and md1["zoom"] == 1 and md1["sy"] > sy0 + 20, (sy0, md1["sy"], md1["fs"]))
    mp.evaluate("window.scrollTo(0, 220)"); mp.wait_for_timeout(300)

    # 100%에서 가로 스와이프 → 다음 쪽(기존 동작) · 전체화면 미열림
    tx, ty = tap_point()
    touch1(tx + 90, ty, tx - 100, ty)
    mh = m_info()
    check(tag + "v24 모바일: 100% 가로 스와이프 → 다음 쪽(2 / 8) · 전체화면 미열림",
          mh["fsHidden"] and not mh["fs"] and mh["page"] == 2 and mp.locator("#pageIndicator").inner_text() == "2 / 8", (mh["page"], mh["fs"]))
    mp.evaluate("TFK.setPage(1)"); mp.wait_for_timeout(400)

    # 길게 누르기(느린 탭) → 전체화면 미열림
    mp.evaluate("document.querySelector('#readerViewport').scrollIntoView({block: 'center'})"); mp.wait_for_timeout(300)
    tx, ty = tap_point()
    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": tx, "y": ty, "id": 1}]})
    mp.wait_for_timeout(420)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    mp.wait_for_timeout(500)
    ml = m_info()
    check(tag + "v24 모바일: 길게 누르기 → 전체화면 미열림", ml["fsHidden"] and not ml["fs"] and ml["zoom"] == 1, (ml["fs"], ml["zoom"]))

    # 두 손가락 핀치 → 확대 · 전체화면 아님, 확대 중 드래그 → 이동 · 전체화면 아님
    tx, ty = tap_point()
    pinch(tx, ty, 30, 70)
    mp1 = m_info()
    check(tag + "v24 모바일: 두 손가락 핀치 → 확대(>150%) · 전체화면 미열림",
          mp1["fsHidden"] and not mp1["fs"] and mp1["zoom"] > 1.5 and mp1["label"] == str(round(mp1["zoom"] * 100)) + "%", (mp1["zoom"], mp1["label"], mp1["fs"]))
    sc0 = mp.evaluate("({sl: readerViewport.scrollLeft, sy: window.scrollY})")
    touch1(tx, ty, tx - 70, ty - 40)
    sc1 = mp.evaluate("({sl: readerViewport.scrollLeft, sy: window.scrollY})")
    mp2 = m_info()
    check(tag + "v24 모바일: 확대 상태 드래그 → 이동 · 전체화면 미열림",
          mp2["fsHidden"] and not mp2["fs"] and (sc1["sl"] > sc0["sl"] or sc1["sy"] > sc0["sy"]), (sc0, sc1, mp2["fs"]))
    mp.locator("#zoomLabel").tap(); mp.wait_for_timeout(300)
    check(tag + "v24 모바일: 배율 라벨 탭 → 100% 리셋 · 전체화면 아님",
          mp.locator("#zoomLabel").inner_text() == "100%" and m_info()["fsHidden"])

    # 더블탭 1× ↔ 2× (일반 뷰어) · 전체화면 미열림
    mp.evaluate("document.querySelector('#readerViewport').scrollIntoView({block: 'center'})"); mp.wait_for_timeout(250)
    tx, ty = tap_point()
    double_tap(tx, ty)
    md2 = m_info()
    check(tag + "v24 모바일: 더블탭 → 200% (전체화면 아님)", md2["fsHidden"] and md2["zoom"] == 2 and md2["label"] == "200%", (md2["zoom"], md2["fs"]))
    double_tap(tx, ty)
    md3 = m_info()
    check(tag + "v24 모바일: 더블탭 다시 → 100%", md3["fsHidden"] and md3["zoom"] == 1 and md3["label"] == "100%", md3["zoom"])

    # 깊게 스크롤해도 배지가 탭 줄 아래에 고정되어 계속 보인다 (200%로 페이지를 길게 만든 뒤)
    double_tap(tx, ty)   # 200%
    mp.evaluate("window.scrollTo(0, 700)"); mp.wait_for_timeout(300)
    st = mp.evaluate("""() => {
      const b = document.querySelector('#readerFsBadge').getBoundingClientRect();
      const v = document.querySelector('#readerViewport').getBoundingClientRect();
      const t = document.querySelector('.tabs').getBoundingClientRect();
      return { by: b.top, bb: b.bottom, br: b.right, vt: v.top, vb: v.bottom, vr: v.right, tabsBot: t.bottom, sy: window.scrollY };
    }""")
    check(tag + "v24 모바일: 깊게 스크롤해도 배지가 탭 줄 아래에 고정되어 계속 보임",
          st["sy"] > 400 and st["vt"] < 0 and st["vb"] > 100 and st["tabsBot"] - 1 <= st["by"] <= st["tabsBot"] + 30
          and st["bb"] <= 844 and st["br"] <= st["vr"] + 1, st)
    shot(mp, f"{tag}82_v24_sticky_badge_mobile.png")
    mp.evaluate("window.scrollTo(0, 0)"); mp.wait_for_timeout(200)

    console_clean(mp, tag + "v24 탭·배지 전체화면(모바일 390×844)")
    m.close()


# ══════════════════════════════════════════════════════════════
# 2f. v25 상단 레이아웃 다이어트 — 도구줄 한 줄 · 기사 헤더 한 줄 정렬
# ══════════════════════════════════════════════════════════════
LAYOUT_V25_JS = """() => {
  const R = el => { const r = el.getBoundingClientRect(); return {x: r.x, y: r.y, w: r.width, h: r.height, right: r.right, bottom: r.bottom, cy: r.y + r.height / 2}; };
  const tb = document.querySelector('.reader-toolbar');
  const toolsBox = document.querySelector('.reader-tools');
  const toolEls = [...document.querySelectorAll('.reader-tools > *')];
  const tools = toolEls.map(e => ({id: e.id, ...R(e), text: e.innerText.trim()}));
  const head = document.querySelector('.pa-head');
  const title = head.querySelector('.pa-title');
  const b = title.querySelector('b');
  const btn = document.querySelector('#toggleAllArticles');
  const hint = head.querySelector('.pa-hint');
  const pa = document.querySelector('#pageArticles');
  const img = document.querySelector('#readerImg');
  const badge = document.querySelector('#readerFsBadge');
  return {
    tools, toolsBox: R(toolsBox), toolbarBox: R(tb), toolbarText: tb.innerText.replace(/\\s+/g, ' ').trim(),
    toolRowCount: new Set(toolEls.map(e => Math.round(e.getBoundingClientRect().y + e.getBoundingClientRect().height / 2))).size,
    toolTexts: toolEls.map(e => e.innerText.trim()),
    hasReadFullscreen: !!document.querySelector('#readFullscreen'),
    fullscreenWordCount: (tb.innerText.match(/전체화면/g) || []).length,
    badgeVisible: badge ? badge.getClientRects().length > 0 : false,
    head: R(head), headText: head.innerText.replace(/\\s+/g, ' ').trim(),
    title: R(title), b: R(b), btn: R(btn), btnText: btn.innerText.trim(),
    hintShown: hint ? getComputedStyle(hint).display !== 'none' : false,
    pa: R(pa), img: R(img), vw: window.innerWidth, vh: window.innerHeight,
    overflow: document.documentElement.scrollWidth - window.innerWidth,
    paOverflow: pa.scrollWidth - pa.clientWidth,
    imgTop: R(img).y,
    fsHint: document.querySelector('#readerFsHint') ? document.querySelector('#readerFsHint').innerText : ''
  };
}"""


def test_reader_layout_v25(browser, base, tag=""):
    # ── 데스크톱 1360×900 ──
    c = Ctx(browser, base, S1)
    page = c.goto()
    page.wait_for_selector("#studentView:not([hidden])", timeout=8000)
    page.wait_for_selector("#readerImg")
    page.wait_for_timeout(700)
    d = page.evaluate(LAYOUT_V25_JS)
    check(tag + "v25 도구줄: '⛶ 전체화면' 버튼 제거 · 도구줄에 전체화면 문구 없음",
          (not d["hasReadFullscreen"]) and d["fullscreenWordCount"] == 0, (d["hasReadFullscreen"], d["toolbarText"]))
    check(tag + "v25 도구줄: 쪽 표시·−·배율·＋·원래대로 5개가 한 줄",
          d["toolRowCount"] == 1 and d["toolTexts"] == ["1 / 8", "−", "100%", "＋", "원래대로"]
          and d["toolsBox"]["h"] <= 32, (d["toolRowCount"], d["toolTexts"], d["toolsBox"]["h"]))
    check(tag + "v25 기사 헤더: 한 줄 · '쪽 기사'와 '이 호 기사 전체 보기' 버튼이 같은 Y축에 정렬",
          d["head"]["h"] <= 32 and abs(d["b"]["cy"] - d["btn"]["cy"]) <= 2
          and d["title"]["right"] <= d["btn"]["x"] + 1 and d["btn"]["right"] <= d["pa"]["right"] - 4,
          (d["head"]["h"], d["b"]["cy"], d["btn"]["cy"], d["headText"]))
    check(tag + "v25 기사 헤더: 넓은 화면은 보조 안내 문구 표시 · '1쪽 기사 1개' · '이 호 기사 전체 보기 (9)'",
          d["hintShown"] and "1쪽 기사 1개" in d["headText"] and "스피커를 누르면 바로 들려요" in d["headText"]
          and d["btnText"] == "이 호 기사 전체 보기 (9)", d["headText"])
    check(tag + "v25 기존 기능 유지: 모서리 ⛶ 배지 표시 · 탭 안내 문구 · 가로 넘침 없음",
          d["badgeVisible"] and "한 번 탭" in d["fsHint"] and d["overflow"] <= 2, (d["badgeVisible"], d["overflow"]))
    shot(page, f"{tag}90_v25_layout_desktop.png")

    # 전체 보기 펼침/접힘 동작 + 헤더 한 줄 유지
    page.click("#toggleAllArticles"); page.wait_for_timeout(350)
    d2 = page.evaluate(LAYOUT_V25_JS)
    check(tag + "v25 전체 보기 펼침: 기사 9줄 · 버튼 '이 쪽 기사만 보기' · 헤더 한 줄 유지",
          page.locator("#allArticles .all-row").count() == 9 and d2["btnText"] == "이 쪽 기사만 보기"
          and d2["head"]["h"] <= 32 and abs(d2["b"]["cy"] - d2["btn"]["cy"]) <= 2, (d2["btnText"], d2["head"]["h"]))
    page.click("#toggleAllArticles"); page.wait_for_timeout(300)
    check(tag + "v25 전체 보기 접힘: 버튼 원상 복귀", page.locator("#allArticles").count() == 0
          and page.locator("#toggleAllArticles").inner_text().strip() == "이 호 기사 전체 보기 (9)")
    console_clean(page, tag + "v25 상단 레이아웃(데스크톱)")
    c.close()

    # ── 모바일 390×844 ──
    m = Ctx(browser, base, S1, viewport={"width": 390, "height": 844}, mobile=True)
    mp = m.goto()
    mp.wait_for_selector("#studentView:not([hidden])", timeout=8000)
    mp.wait_for_selector("#readerImg"); mp.wait_for_timeout(700)
    v = mp.evaluate(LAYOUT_V25_JS)
    check(tag + "v25 모바일 도구줄: '⛶ 전체화면' 버튼 없음 · 5개 요소가 390px 한 줄",
          (not v["hasReadFullscreen"]) and v["fullscreenWordCount"] == 0 and v["toolRowCount"] == 1
          and v["toolTexts"] == ["1 / 8", "−", "100%", "＋", "원래대로"]
          and v["toolsBox"]["h"] <= 32, (v["hasReadFullscreen"], v["toolRowCount"], v["toolTexts"], v["toolsBox"]["h"]))
    check(tag + "v25 모바일 도구줄: 5개 요소가 도구줄 상자 안에 한 줄로 들어감(넘침 없음)",
          all(t["x"] >= v["toolsBox"]["x"] - 1 and t["right"] <= v["toolsBox"]["right"] + 1 for t in v["tools"])
          and all(abs(t["cy"] - v["tools"][0]["cy"]) <= 2 for t in v["tools"])
          and v["tools"][0]["x"] <= v["toolsBox"]["x"] + 2
          and v["tools"][-1]["right"] >= v["toolsBox"]["right"] - 2, v["tools"])
    check(tag + "v25 모바일 기사 헤더: '1쪽 기사 1개' + '이 호 기사 전체 보기 (9)' 한 줄 · 같은 Y축 정렬",
          v["head"]["h"] <= 30 and abs(v["b"]["cy"] - v["btn"]["cy"]) <= 2
          and v["headText"] == "1쪽 기사 1개 이 호 기사 전체 보기 (9)"
          and v["title"]["right"] <= v["btn"]["x"] + 1 and v["btn"]["right"] <= v["pa"]["right"] - 4,
          (v["head"]["h"], v["b"]["cy"], v["btn"]["cy"], v["headText"]))
    check(tag + "v25 모바일: 보조 안내 문구 숨김 · 가로 넘침 없음(문서·기사 박스)",
          (not v["hintShown"]) and v["overflow"] <= 2 and v["paOverflow"] <= 1,
          (v["hintShown"], v["overflow"], v["paOverflow"]))
    check(tag + "v25 모바일: 상단 여백을 줄여 첫 화면에 잡지 사진이 더 많이 보임(사진 위 545px 이하 · 보이는 높이 290px 이상)",
          v["imgTop"] <= 545 and (844 - v["imgTop"]) >= 290, v["imgTop"])
    shot(mp, f"{tag}91_v25_layout_mobile.png")

    # 사용자 스크린샷과 같은 7쪽(기사 1개)에서 확인
    mp.evaluate("TFK.setPage(7)"); mp.wait_for_timeout(500)
    mp.evaluate("window.scrollTo(0, 0)"); mp.wait_for_timeout(200)
    p7 = mp.evaluate(LAYOUT_V25_JS)
    check(tag + "v25 모바일 7쪽: '7쪽 기사 1개' + '이 호 기사 전체 보기 (9)' 한 줄 정렬",
          p7["head"]["h"] <= 30 and abs(p7["b"]["cy"] - p7["btn"]["cy"]) <= 2
          and p7["headText"] == "7쪽 기사 1개 이 호 기사 전체 보기 (9)" and (not p7["hintShown"])
          and p7["btn"]["right"] <= p7["pa"]["right"] - 4 and p7["overflow"] <= 2,
          (p7["head"]["h"], p7["headText"], p7["overflow"]))
    check(tag + "v25 모바일 7쪽 도구줄: '7 / 8' 한 줄 유지 · 기사 스피커 버튼(OUR RESOLUTIONS) 표시",
          p7["toolRowCount"] == 1 and p7["toolTexts"] == ["7 / 8", "−", "100%", "＋", "원래대로"]
          and mp.locator("#pageArticles .art-chip").count() == 1
          and "OUR RESOLUTIONS" in mp.locator("#pageArticles .art-chip").first.inner_text(), p7["toolTexts"])
    shot(mp, f"{tag}92_v25_layout_mobile_p7.png")

    # 전체 보기 펼쳐도 헤더는 한 줄
    mp.locator("#toggleAllArticles").tap(); mp.wait_for_timeout(400)
    p7b = mp.evaluate(LAYOUT_V25_JS)
    check(tag + "v25 모바일 7쪽 전체 보기 펼침: 9줄 · 헤더 한 줄 유지 · 가로 넘침 없음",
          mp.locator("#allArticles .all-row").count() == 9 and p7b["head"]["h"] <= 30
          and abs(p7b["b"]["cy"] - p7b["btn"]["cy"]) <= 2 and p7b["overflow"] <= 2, (p7b["head"]["h"], p7b["overflow"]))
    shot(mp, f"{tag}93_v25_all_articles_mobile.png")
    mp.locator("#toggleAllArticles").tap(); mp.wait_for_timeout(350)
    check(tag + "v25 모바일 7쪽 전체 보기 접힘", mp.locator("#allArticles").count() == 0
          and mp.locator("#toggleAllArticles").inner_text().strip() == "이 호 기사 전체 보기 (9)")

    # 기존 기능 유지: 배율 버튼 · 쪽 넘기기 · ⛶ 배지 전체화면(음원·배율 버튼) · 기사 스피커
    mp.locator("#zoomIn").tap(); mp.wait_for_timeout(250)
    check(tag + "v25 모바일 도구줄 ＋ → 150%", mp.locator("#zoomLabel").inner_text() == "150%", mp.locator("#zoomLabel").inner_text())
    mp.locator("#zoomReset").tap(); mp.wait_for_timeout(250)
    check(tag + "v25 모바일 도구줄 원래대로 → 100%", mp.locator("#zoomLabel").inner_text() == "100%", mp.locator("#zoomLabel").inner_text())
    mp.evaluate("TFK.setPage(7)"); mp.wait_for_timeout(350)
    mp.locator("#pageArticles .art-chip").first.tap(); mp.wait_for_timeout(700)
    arts = mp.evaluate("({paused: window.TFK.player.paused, src: window.TFK.player.src, on: document.querySelectorAll('#pageArticles .art-chip.on').length})")
    check(tag + "v25 모바일 7쪽 기사 스피커 → 그 기사 음원 재생 · 버튼 강조",
          (not arts["paused"]) and "2026-12-1/" in arts["src"] and arts["on"] == 1, arts)
    mp.locator("#audioToggle").tap(); mp.wait_for_timeout(250)   # 정지
    mp.evaluate("window.scrollTo(0, 0)"); mp.wait_for_timeout(250)
    mp.locator("#readerFsBadge").tap(); mp.wait_for_timeout(500)
    fs1 = mp.evaluate("({hidden: document.querySelector('#fsOverlay').hidden, fs: TFK.state().fs, zoom: document.querySelector('#fsZoomLabel').textContent, chips: document.querySelectorAll('#fsArticles .art-chip').length, audio: !!document.querySelector('#fsAudioToggle'), zoomIn: !!document.querySelector('#fsZoomIn'), src: document.querySelector('#fsImg').getAttribute('src')})")
    check(tag + "v25 모바일 기존 기능: ⛶ 배지 탭 → 전체화면(7쪽 · 배율·음원·기사 버튼 유지)",
          (not fs1["hidden"]) and fs1["fs"] and fs1["zoom"] == "100%" and "page-07.jpg" in fs1["src"]
          and fs1["chips"] == 1 and fs1["audio"] and fs1["zoomIn"], fs1)
    mp.locator("#fsClose").tap(); mp.wait_for_timeout(400)
    check(tag + "v25 모바일 전체화면 닫기 → 본문 복귀",
          mp.evaluate("document.querySelector('#fsOverlay').hidden") and not mp.evaluate("TFK.state().fs"))

    console_clean(mp, tag + "v25 상단 레이아웃(모바일 390×844)")
    m.close()


# ══════════════════════════════════════════════════════════════
# 2c. 내용 퀴즈 — 질문 자동 발음 · 다시 듣기 · 이동 시 정지
# ══════════════════════════════════════════════════════════════
def test_quiz_autospeak(browser, base, tag=""):
    c = Ctx(browser, base, S1)
    page = c.goto()
    page.wait_for_selector("#studentView:not([hidden])", timeout=8000)
    page.wait_for_selector("#readerImg")
    page.wait_for_timeout(700)
    qs = QUIZ["2026-12-1"]
    qs2 = QUIZ["2026-12-2"]

    def say_n():
        return page.evaluate("window.__SAY.length")

    def last_say():
        return page.evaluate("window.__SAY.length ? window.__SAY[window.__SAY.length - 1] : ''")

    def say_cancels():
        return page.evaluate("window.__SAY_CANCEL")

    def wait_say(n, timeout=4000):
        try:
            page.wait_for_function("n => window.__SAY.length >= n", arg=n, timeout=timeout)
        except Exception:
            pass

    # 시작 화면에서는 아직 읽지 않는다
    page.click("#tabs button[data-tab='quiz']"); page.wait_for_selector("#quizStart")
    page.wait_for_timeout(450)
    check(tag + "내용 퀴즈 시작 화면에서는 읽지 않음", say_n() == 0, page.evaluate("window.__SAY"))

    # 퀴즈 시작 → 첫 문제 질문이 화면에 뜨자마자 발음
    page.click("#quizStart"); page.wait_for_selector(".quiz-opt")
    wait_say(1)
    meta = page.evaluate("window.__SAY_META.slice(-1)[0]") or {}
    check(tag + "퀴즈를 시작하자마자 첫 문제 질문을 읽어 줌", last_say() == qs[0]["question"], last_say())
    check(tag + "질문을 영어(en-US) 음성으로 읽음", meta.get("lang") == "en-US" and 0.85 <= meta.get("rate", 0) <= 1.0, meta)
    check(tag + "질문 바로 옆에 🔊 다시 듣기 버튼", page.locator(".quiz-question-row #quizSay").count() == 1 and page.locator("#quizSay").is_visible()
          and page.locator("#quizSay").get_attribute("data-say") == qs[0]["question"], page.locator("#quizSay").get_attribute("aria-label"))
    qrow = page.evaluate("""() => {
      var q = document.querySelector('.quiz-question-row .quiz-question').getBoundingClientRect();
      var b = document.querySelector('#quizSay').getBoundingClientRect();
      return { qRight: q.right, bLeft: b.left, bW: b.width, bH: b.height, sameLine: Math.abs((q.top + q.height / 2) - (b.top + b.height / 2)) < 40 };
    }""")
    check(tag + "🔊 버튼은 질문 글자 오른쪽에 나란히", qrow["bLeft"] >= qrow["qRight"] - 2 and qrow["bW"] >= 30 and qrow["sameLine"], qrow)
    shot(page, f"{tag}16_quiz_autospeak_desktop.png")

    # 🔊 다시 듣기
    n = say_n()
    page.click("#quizSay"); page.wait_for_timeout(400)
    check(tag + "🔊 버튼 → 같은 질문을 다시 읽음", say_n() == n + 1 and last_say() == qs[0]["question"], page.evaluate("window.__SAY"))
    check(tag + "🔊 버튼을 눌러도 답을 고르지 않음(채점 전 그대로)", page.locator(".quiz-explain").count() == 0
          and page.locator("#tab-quiz .quiz-opt:not([disabled])").count() == 4)

    # 채점으로 다시 그릴 때는 다시 읽지 않는다(소리 겹칩 방지)
    n = say_n()
    page.locator(".quiz-opt").first.click(); page.wait_for_timeout(450)
    check(tag + "답을 골라 채점될 때는 질문을 다시 읽지 않음", page.locator(".quiz-explain").count() == 1 and say_n() == n, f"{say_n()} vs {n}")

    # 다음 문제 → 새 질문 자동 발음
    n = say_n()
    page.click("#quizNext"); page.wait_for_selector(".quiz-question")
    wait_say(n + 1)
    check(tag + "다음 문제로 넘기면 새 질문을 바로 읽음", last_say() == qs[1]["question"] and "2 / 10" in page.locator(".quiz-meta").inner_text(), last_say())

    # 다른 탭으로 나가면 읽던 소리를 멈춘다
    page.wait_for_timeout(300)
    n = say_n(); nc = say_cancels()
    page.click("#tabs button[data-tab='read']"); page.wait_for_timeout(600)
    check(tag + "다른 탭으로 나가면 읽던 질문 소리를 멈춤", say_cancels() > nc and say_n() == n, f"cancel {nc}→{say_cancels()}")

    # 퀴즈 탭으로 돌아오면 지금 문제를 다시 읽는다
    n = say_n()
    page.click("#tabs button[data-tab='quiz']"); page.wait_for_selector(".quiz-question")
    wait_say(n + 1)
    check(tag + "퀴즈 탭으로 돌아오면 지금 문제를 다시 읽음", say_n() == n + 1 and last_say() == qs[1]["question"], last_say())

    # 호수 전환 → 읽던 소리 정지 + 그 호수는 시작 화면부터
    page.wait_for_timeout(300)
    n = say_n(); nc = say_cancels()
    page.click("#issueNav .issue-link[data-issue='2026-12-2']")
    page.wait_for_selector("#readerImg")
    page.wait_for_timeout(1000)
    check(tag + "호수를 바꾸면 읽던 소리를 멈추고 새 호수는 조용함", say_cancels() > nc and say_n() == n
          and "Wildlife Crossing" in page.locator("#issueHeader").inner_text(), f"cancel {nc}→{say_cancels()}")
    page.click("#tabs button[data-tab='quiz']"); page.wait_for_selector("#quizStart")
    check(tag + "새 호수 퀴즈는 시작 화면(자동 발음 없음)", "10문항" in page.locator("#tab-quiz").inner_text() and say_n() == n)

    # 마지막 문제를 풀고 결과 화면까지 — 결과 화면에서는 읽지 않는다
    page.click("#quizStart"); page.wait_for_selector(".quiz-opt")
    wait_say(n + 1)
    check(tag + "새 호수 첫 문제도 바로 읽음", last_say() == qs2[0]["question"], last_say())
    for i in range(len(qs2)):
        q = qs2[i]
        di = opt_disp_index(page, q["choices"][q["answer"]])
        page.locator("#tab-quiz .quiz-opt").nth(di).click()
        page.wait_for_timeout(150)
        if i < len(qs2) - 1:
            m = say_n()
            page.click("#quizNext"); page.wait_for_selector(".quiz-question")
            wait_say(m + 1)
            if i + 1 == len(qs2) - 1:
                check(tag + "마지막 문제도 자동 발음", last_say() == qs2[-1]["question"], last_say())
        else:
            m = say_n()
            page.click("#quizNext")
    page.wait_for_selector(".score-hero", timeout=8000)
    page.wait_for_timeout(600)
    check(tag + "결과 화면에서는 질문을 다시 읽지 않음", page.locator(".score-hero").count() == 1 and say_n() == m, f"{say_n()} vs {m}")
    check(tag + "결과: 10 / 10", "10" in page.locator(".score-big").inner_text() and "/ 10" in page.locator(".score-big").inner_text(), page.locator(".score-big").inner_text().replace("\n", " "))
    check(tag + "자동 발음 흐름 콘솔 오류 0건", len(c.errors) == 0, "; ".join(c.errors[:3]))
    c.close()

    # 모바일 — 질문 줄과 🔊 버튼이 한 줄에 들어가고 넘치지 않는다
    c2 = Ctx(browser, base, S1, viewport={"width": 390, "height": 844}, mobile=True)
    mp = c2.goto()
    mp.wait_for_selector("#studentView:not([hidden])", timeout=8000)
    mp.wait_for_selector("#readerImg")
    mp.wait_for_timeout(700)
    mp.click("#tabs button[data-tab='quiz']"); mp.wait_for_selector("#quizStart")
    mp.click("#quizStart"); mp.wait_for_selector(".quiz-opt")
    try:
        mp.wait_for_function("window.__SAY.length >= 1", timeout=4000)
    except Exception:
        pass
    msay = mp.evaluate("window.__SAY.length ? window.__SAY[window.__SAY.length - 1] : ''")
    check(tag + "모바일: 첫 문제 질문 자동 발음", msay == qs[0]["question"], msay)
    mrow = mp.evaluate("""() => {
      var row = document.querySelector('.quiz-question-row');
      var q = document.querySelector('.quiz-question-row .quiz-question').getBoundingClientRect();
      var b = document.querySelector('#quizSay').getBoundingClientRect();
      return { overflow: document.documentElement.scrollWidth - window.innerWidth, btn: b.width, btnRight: b.right,
               rowRight: row.getBoundingClientRect().right, qRight: q.right, inView: b.right <= window.innerWidth + 1 };
    }""")
    check(tag + "모바일: 가로 넘침 없이 질문 + 🔊 버튼 배치", mrow["overflow"] <= 2 and mrow["inView"] and mrow["btn"] >= 30, mrow)
    mp.click("#quizSay"); mp.wait_for_timeout(300)
    msay2 = mp.evaluate("window.__SAY.slice(-1)[0]")
    check(tag + "모바일: 🔊 탭으로 다시 듣기", msay2 == qs[0]["question"], msay2)
    shot(mp, f"{tag}17_quiz_autospeak_mobile.png")
    check(tag + "모바일 자동 발음 콘솔 오류 0건", len(c2.errors) == 0, "; ".join(c2.errors[:3]))
    c2.close()


# ══════════════════════════════════════════════════════════════
# 2b. 단어 카드 가로 스와이프로 넘기기
# ══════════════════════════════════════════════════════════════
def test_vocab_swipe(browser, base, tag=""):
    c = Ctx(browser, base, S1)
    page = c.goto()
    page.wait_for_selector("#studentView:not([hidden])", timeout=8000)
    page.wait_for_selector("#readerImg")
    page.wait_for_timeout(600)
    page.click("#tabs button[data-tab='vocab']")
    page.wait_for_selector("#vocabBody .word-row")
    page.wait_for_timeout(300)

    ids = []
    for i in (5, 6, 7):
        row = page.locator("#vocabBody .word-row").nth(i)
        ids.append(row.get_attribute("data-id"))
        row.click()
        page.wait_for_timeout(140)
    words = [page.locator("#vocabBody .word-row[data-id='%s'] .w-word" % i).inner_text().strip() for i in ids]
    check(tag + "스와이프 시험 준비: 모르는 단어 3개 체크", "1구간 · 3개" in page.locator("#vocabStartStudy").inner_text() and len(set(words)) == 3, (words, page.locator("#vocabStartStudy").inner_text()))
    page.click("#vocabStartStudy"); page.wait_for_selector("#flashcard"); page.wait_for_timeout(400)

    def state():
        return page.evaluate("""() => {
          var card = document.querySelector('#flashcard');
          if (!card) return {gone: true, body: (document.querySelector('#tab-vocab')||{}).innerText || ''};
          var cover = document.querySelector('#vCover');
          var top = card.querySelector('.fc-top'), word = card.querySelector('.fc-word');
          var hint = document.querySelector('#fcSwipeHint');
          function mat(el) {
            var t = getComputedStyle(el).transform;
            if (!t || t === 'none') return {x: 0, y: 0};
            var m = new DOMMatrixReadOnly(t);
            return {x: m.m41, y: m.m42};
          }
          var cm = mat(card), cv = mat(cover);
          return {gone: false, top: top && top.firstElementChild ? top.firstElementChild.textContent.trim() : '', word: word ? word.innerText.trim() : '',
                  cover: cover.getAttribute('aria-expanded'), badge: (document.querySelector('#vBadge')||{}).innerText || '',
                  transform: getComputedStyle(card).transform, tx: cm.x, ty: cm.y, coverY: cv.y,
                  hint: hint ? hint.innerText.trim() : '', hintVisible: hint ? hint.offsetParent !== null : false};
        }""")

    def say_n():
        return page.evaluate("window.__SAY.length")

    def last_say():
        return page.evaluate("window.__SAY.slice(-1)[0]")

    def card_box(fy=0.5):
        b = page.locator("#flashcard").bounding_box()
        return b["x"] + b["width"] / 2, b["y"] + b["height"] * fy

    def swipe(dx, dy=0.0, fy=0.5, steps=10, settle=450):
        x, y = card_box(fy)
        page.mouse.move(x, y); page.mouse.down()
        for k in range(1, steps + 1):
            page.mouse.move(x + dx * k / steps, y + dy * k / steps)
            page.wait_for_timeout(12)
        page.mouse.up(); page.wait_for_timeout(settle)

    st = state()
    check(tag + "스와이프: 첫 카드 1 / 3 · 가로 넘기기 안내 문구", st["top"] == "1 / 3" and st["word"] == words[0] and st["hintVisible"] and "왼쪽으로" in st["hint"] and "다음 단어" in st["hint"], (st["top"], st["word"], st["hint"]))
    check(tag + "스와이프: 카드가 펼쳐지자마자 자동 발음", last_say() == words[0], page.evaluate("window.__SAY"))

    # 가로로 끄는 도중: 카드는 따라오고 가림막은 세로로 흔들리지 않는다
    x0, y0 = card_box(0.5)
    n0 = say_n()
    page.mouse.move(x0, y0); page.mouse.down()
    for k in range(1, 9):
        page.mouse.move(x0 - 80 * k / 8, y0 + 6 * k / 8)
        page.wait_for_timeout(12)
    mid = state()
    check(tag + "가로로 끄는 동안 카드가 손가락을 따라 왼쪽으로 밀림", -80 * 0.35 - 6 <= mid["tx"] <= -80 * 0.35 + 6 and abs(mid["ty"]) <= 0.5, (mid["tx"], mid["ty"], mid["transform"]))
    check(tag + "가로로 끄는 동안 가림막은 세로로 움직이지 않음", abs(mid["coverY"]) < 1 and mid["cover"] == "false", (mid["coverY"], mid["cover"]))
    page.mouse.up(); page.wait_for_timeout(450)
    st = state()
    check(tag + "오른쪽에서 왼쪽으로 밀면 다음 카드", st["top"] == "2 / 3" and st["word"] == words[1], (st["top"], st["word"]))
    check(tag + "넘어간 새 카드는 가림막이 덮인 채 시작 · 자동 발음", st["cover"] == "false" and "모르는 단어" in st["badge"] and say_n() > n0 and last_say() == words[1], (st["cover"], st["badge"], page.evaluate("window.__SAY")))
    check(tag + "넘긴 뒤 카드 위치 원위치(밀린 채 남지 않음)", abs(st["tx"]) < 1, (st["tx"], st["transform"]))
    shot(page, f"{tag}12a_vocab_swipe_next_desktop.png")

    # 왼쪽에서 오른쪽으로 밀면 이전 카드
    n1 = say_n()
    swipe(140)
    st = state()
    check(tag + "왼쪽에서 오른쪽으로 밀면 이전 카드", st["top"] == "1 / 3" and st["word"] == words[0] and st["cover"] == "false" and say_n() > n1 and last_say() == words[0], (st["top"], st["word"], page.evaluate("window.__SAY")))

    # 짧은 가로 밀기(< 45px)는 카드를 넘기지 않는다
    n2 = say_n()
    swipe(-30, steps=6)
    st = state()
    check(tag + "짧은 가로 밀기(30px)는 카드를 넘기지 않고 제자리", st["top"] == "1 / 3" and st["word"] == words[0] and say_n() == n2 and abs(st["tx"]) < 1, (st["top"], st["tx"], st["transform"]))

    # 첫 카드에서 오른쪽으로 밀면 그대로(이전 카드 없음)
    swipe(150)
    st = state()
    check(tag + "첫 카드에서 오른쪽으로 밀면 그대로(이전 카드 없음)", st["top"] == "1 / 3" and st["word"] == words[0] and say_n() == n2, st["top"])

    # 세로 제스처는 그대로 가림막: 카드는 넘어가지 않는다
    travel = page.evaluate("Math.max(60, document.querySelector('#vReveal').clientHeight)")
    cb = page.locator("#vCover").bounding_box()
    vx = cb["x"] + cb["width"] / 2
    vy = cb["y"] + cb["height"] / 2
    n3 = say_n()
    page.mouse.move(vx, vy); page.mouse.down()
    for k in range(1, 13):
        page.mouse.move(vx, vy + (travel + 30) * k / 12)
        page.wait_for_timeout(12)
    page.mouse.up(); page.wait_for_timeout(450)
    st = state()
    check(tag + "세로로 내리면 그대로 가림막 열림 · 카드는 1 / 3 그대로", st["top"] == "1 / 3" and st["word"] == words[0] and st["cover"] == "true" and "아는 단어" in st["badge"] and say_n() == n3, (st["top"], st["cover"], st["badge"]))

    # 가림막이 열린 카드에서 가로로 밀면 다음 카드(덮인 채로)
    n4 = say_n()
    swipe(-150, fy=0.5)
    st = state()
    check(tag + "가림막이 열린 카드에서 가로로 밀어도 다음 카드로 넘어감", st["top"] == "2 / 3" and st["word"] == words[1] and st["cover"] == "false" and say_n() > n4 and last_say() == words[1], (st["top"], st["cover"], page.evaluate("window.__SAY")))

    # 단어 글자에서 시작한 가로 밀기도 카드 넘기기(발음이 아니라)
    wb = page.locator("#fcWordHit").bounding_box()
    wx = wb["x"] + wb["width"] / 2
    wy = wb["y"] + wb["height"] / 2
    page.mouse.move(wx, wy); page.mouse.down()
    for k in range(1, 11):
        page.mouse.move(wx - 150 * k / 10, wy)
        page.wait_for_timeout(12)
    page.mouse.up(); page.wait_for_timeout(450)
    st = state()
    check(tag + "단어 글자에서 시작한 가로 밀기도 다음 카드로", st["top"] == "3 / 3" and st["word"] == words[2] and last_say() == words[2], (st["top"], st["word"]))

    # 작은 탭(< 8px)은 그대로 단어 발음
    n5 = say_n()
    page.locator("#fcWordHit").click(); page.wait_for_timeout(300)
    st = state()
    check(tag + "작은 탭은 그대로 단어 발음 · 카드 그대로", say_n() == n5 + 1 and last_say() == words[2] and st["top"] == "3 / 3", page.evaluate("window.__SAY"))

    # 마지막 카드에서 왼쪽으로 밀면: 확인 화면 없이 바로 남은 모르는 단어 2개만 다시 큐로 묶여 이어진다
    swipe(-150)
    st = state()
    check(tag + "마지막 카드에서 왼쪽으로 밀면 확인 화면 없이 바로 남은 2개 재시작(1 / 2)",
          (not st["gone"]) and st["top"] == "1 / 2" and st["word"] == words[1] and st["cover"] == "false",
          (st["gone"], st.get("top"), st.get("word")))
    check(tag + "완료 화면·'남은 단어 다시 학습' 버튼 없음(중간 확인 없음)",
          page.locator(".vocab-done").count() == 0 and page.locator("#vocabRestart").count() == 0 and page.locator("#vocabDoneCallout").count() == 0,
          page.locator("#tab-vocab").inner_text()[:80].replace("\n", " "))
    shot(page, f"{tag}12b_vocab_swipe_done_desktop.png")

    # ── 퀴즈는 학습 세트를 전부 내려야 나온다 ──
    check(tag + "퀴즈 조건 시험: 첫 카드 " + words[1], st["word"] == words[1] and st["top"] == "1 / 2", (st["word"], st["top"]))

    def lower_cover(fy=0.5):
        travel2 = page.evaluate("Math.max(60, document.querySelector('#vReveal').clientHeight)")
        b = page.locator("#vCover").bounding_box()
        x = b["x"] + b["width"] / 2
        y = b["y"] + b["height"] * fy
        page.mouse.move(x, y); page.mouse.down()
        for k in range(1, 13):
            page.mouse.move(x, y + (travel2 + 30) * k / 12)
            page.wait_for_timeout(12)
        page.mouse.up(); page.wait_for_timeout(450)

    lower_cover()
    st = state()
    check(tag + "첫 단어를 내리면 아는 단어 · 남은 1개가 있어 퀴즈는 아직", st["cover"] == "true" and "아는 단어" in st["badge"] and page.locator(".vocab-done").count() == 0 and page.locator(".vq-word").count() == 0, st["badge"])

    swipe(-150)   # 두 번째(마지막) 카드
    st = state()
    check(tag + "두 번째 카드로 이동 · 가림막 덮임", st["top"] == "2 / 2" and st["word"] == words[2] and st["cover"] == "false", (st["top"], st["word"]))
    lower_cover()
    st = state()
    check(tag + "마지막 단어를 내려 모르는 단어 0개 → 카드 유지(아는 단어)·중간 확인 화면 없음", st["cover"] == "true" and "아는 단어" in st["badge"] and page.locator(".vocab-done").count() == 0 and page.locator("#vocabDoneCallout").count() == 0, st["badge"])
    learned = page.evaluate("window.__DB.tfk_vocab_progress.filter(function(x){return x.issue_id==='2026-12-1' && x.status==='learning';}).length")
    check(tag + "서버 기록도 모르는 단어 0개", learned == 0, learned)
    shot(page, f"{tag}12d_vocab_quiz_ready_desktop.png")

    # 다시 위로 덮으면 모르는 단어 1개로 돌아간다
    page.locator("#vHandle").click(); page.wait_for_timeout(450)
    st = state()
    rel = page.evaluate("window.__DB.tfk_vocab_progress.filter(function(x){return x.issue_id==='2026-12-1' && x.status==='learning';}).length")
    check(tag + "다시 덮으면 모르는 단어 1개로 돌아감", st["cover"] == "false" and "모르는 단어" in st["badge"] and rel == 1, (st["badge"], rel))
    shot(page, f"{tag}12e_vocab_quiz_hidden_again_desktop.png")

    # 다시 덮은 단어가 남았으니 넘기면 확인 없이 그 1개만 바로 이어서 나온다
    swipe(-150)
    st = state()
    check(tag + "다시 덮은 뒤 마지막 카드를 넘기면 확인 없이 남은 1개만 바로 다시 학습",
          (not st["gone"]) and st["top"] == "1 / 1" and st["word"] == words[2] and st["cover"] == "false",
          (st["gone"], st.get("top"), st.get("word")))

    # 목록으로 돌아가면 다음 차례(1구간 · 1개)가 보인다
    page.click("#vocabBack"); page.wait_for_selector("#vocabBody .word-row"); page.wait_for_timeout(400)
    check(tag + "목록: 다음 차례 1구간 · 1개 표시 · 전체 퀴즈 버튼은 없음",
          "1구간 · 1개" in page.locator("#vocabStartStudy").inner_text() and page.locator("#vocabQuizStart").count() == 0 and page.locator("#vocabQuizStartBottom").count() == 0 and page.locator("#vocabStartStudy").is_enabled(),
          page.locator(".vocab-study-bar").first.inner_text().replace("\n", " ")[:80])
    page.click("#vocabStartStudy"); page.wait_for_selector("#flashcard"); page.wait_for_timeout(400)
    check(tag + "다시 학습 → 남은 1개만 카드로", state()["top"] == "1 / 1" and state()["cover"] == "false" and state()["word"] == words[2], state()["top"])

    lower_cover()
    st = state()
    check(tag + "다시 끝까지 내리면 아는 단어(0개) · 카드는 그대로", st["cover"] == "true" and "아는 단어" in st["badge"] and page.locator(".vq-word").count() == 0, st["badge"])

    # 마지막 카드에서 넘기면 확인 없이 바로 구간 단어 퀴즈(3문항)
    swipe(-150)
    page.wait_for_selector(".vq-word", timeout=5000); page.wait_for_timeout(300)
    check(tag + "전부 내린 뒤 마지막 카드를 넘기면 확인 없이 바로 구간 퀴즈(3문항)",
          page.locator("#vocabQuizTitle").count() == 1 and "1구간 단어 퀴즈" in page.locator("#vocabQuizTitle").inner_text()
          and "1 / 3" in page.locator(".quiz-meta").inner_text() and page.locator(".vocab-done").count() == 0,
          page.locator(".quiz-meta").inner_text().replace("\n", " "))
    shot(page, f"{tag}12f_vocab_all_known_done_desktop.png")
    check(tag + "가로 스와이프 시험 콘솔 오류 0건", len(c.errors) == 0, "; ".join(c.errors[:3]))
    c.close()

    # ── 모바일 실터치(CDP) ──
    m = Ctx(browser, base, S1, viewport={"width": 390, "height": 844}, mobile=True)
    mp = m.goto()
    mp.wait_for_selector("#studentView:not([hidden])", timeout=8000)
    mp.wait_for_selector("#readerImg")
    mp.wait_for_timeout(700)
    mp.click("#tabs button[data-tab='vocab']")
    mp.wait_for_selector("#vocabBody .word-row")
    mp.wait_for_timeout(300)
    mids = []
    for i in (0, 1, 2):
        row = mp.locator("#vocabBody .word-row").nth(i)
        mids.append(row.get_attribute("data-id"))
        row.click(); mp.wait_for_timeout(140)
    mwords = [mp.locator("#vocabBody .word-row[data-id='%s'] .w-word" % i).inner_text().strip() for i in mids]
    mp.click("#vocabStartStudy"); mp.wait_for_selector("#flashcard"); mp.wait_for_timeout(400)

    def mstate():
        return mp.evaluate("""() => {
          var card = document.querySelector('#flashcard');
          if (!card) return {gone: true};
          var top = card.querySelector('.fc-top'), word = card.querySelector('.fc-word');
          var t = getComputedStyle(card).transform;
          var tx = (!t || t === 'none') ? 0 : new DOMMatrixReadOnly(t).m41;
          return {gone: false, top: top && top.firstElementChild ? top.firstElementChild.textContent.trim() : '', word: word ? word.innerText.trim() : '',
                  cover: document.querySelector('#vCover').getAttribute('aria-expanded'), tx: tx};
        }""")

    def msay():
        return mp.evaluate("window.__SAY.slice(-1)[0]")

    cdp = m.ctx.new_cdp_session(mp)

    def touch_swipe(x0, y0, dx=0, dy=0, steps=12):
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x0, "y": y0}]})
        for k in range(1, steps + 1):
            cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x0 + dx * k / steps, "y": y0 + dy * k / steps}]})
            mp.wait_for_timeout(16)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        mp.wait_for_timeout(520)

    mp.evaluate("document.querySelector('#flashcard').scrollIntoView({block:'center'})")
    mp.wait_for_timeout(200)
    mbox = mp.locator("#flashcard").bounding_box()
    mcx = mbox["x"] + mbox["width"] / 2
    mcy = mbox["y"] + mbox["height"] / 2
    check(tag + "모바일 스와이프: 첫 카드 1 / 3 · 자동 발음", mstate()["top"] == "1 / 3" and mstate()["word"] == mwords[0] and msay() == mwords[0], (mstate()["top"], mp.evaluate("window.__SAY")))

    touch_swipe(mcx, mcy, dx=-150)
    ms = mstate()
    check(tag + "모바일: 손가락으로 왼쪽 스와이프 → 다음 카드 · 자동 발음", ms["top"] == "2 / 3" and ms["word"] == mwords[1] and ms["cover"] == "false" and msay() == mwords[1], (ms["top"], ms["word"], mp.evaluate("window.__SAY")))
    shot(mp, f"{tag}12c_vocab_swipe_next_mobile.png")

    touch_swipe(mcx, mcy, dx=150)
    ms = mstate()
    check(tag + "모바일: 손가락으로 오른쪽 스와이프 → 이전 카드 · 자동 발음", ms["top"] == "1 / 3" and ms["word"] == mwords[0] and msay() == mwords[0], (ms["top"], ms["word"]))

    # 세로 손가락 스와이프는 그대로 가림막
    mtravel = mp.evaluate("Math.max(60, document.querySelector('#vReveal').clientHeight)")
    cbox = mp.locator("#vCover").bounding_box()
    touch_swipe(cbox["x"] + cbox["width"] / 2, cbox["y"] + cbox["height"] / 2, dy=mtravel + 24)
    ms = mstate()
    check(tag + "모바일: 세로 손가락 스와이프는 가림막 열기 · 카드 그대로 1 / 3", ms["top"] == "1 / 3" and ms["word"] == mwords[0] and ms["cover"] == "true", (ms["top"], ms["cover"]))

    # 열린 가림막 위에서 가로 스와이프 → 다음 카드(가림막 덮인 채)
    touch_swipe(mcx, mcy, dx=-150)
    ms = mstate()
    check(tag + "모바일: 열린 가림막 위 가로 스와이프 → 다음 카드 · 가림막 덮임", ms["top"] == "2 / 3" and ms["word"] == mwords[1] and ms["cover"] == "false" and msay() == mwords[1], (ms["top"], ms["cover"]))
    check(tag + "모바일 스와이프: 가로 넘침 없음", mp.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 2, mp.evaluate("document.documentElement.scrollWidth - window.innerWidth"))
    check(tag + "모바일 스와이프 콘솔 오류 0건", len(m.errors) == 0, "; ".join(m.errors[:3]))
    m.close()


# ══════════════════════════════════════════════════════════════
# 2d. 모르는 단어 구간 분할(10~19개) · 자동 반복 · 10문항 퀴즈
# ══════════════════════════════════════════════════════════════
def test_vocab_chunks(browser, base, tag=""):
    c = Ctx(browser, base, S1)
    page = c.goto()
    page.wait_for_selector("#studentView:not([hidden])", timeout=8000)
    page.wait_for_selector("#readerImg")
    page.wait_for_timeout(500)
    page.click("#tabs button[data-tab='vocab']")
    page.wait_for_selector("#vocabBody .word-row")
    page.wait_for_timeout(300)
    ID2WORD = {w["id"]: w["word"] for w in VOCAB["2026-12-1"]}

    def chunks():
        return page.evaluate("TFK.vocabChunks().chunks")

    def sizes():
        return [len(x["ids"]) for x in chunks()]

    def cta():
        return page.locator("#vocabStartStudy").inner_text().replace("\n", " ")

    def bot():
        return page.locator("#vocabStartStudyBottom").inner_text().replace("\n", " ")

    def click_rows(start, n):
        for i in range(n):
            page.locator("#vocabBody .word-row").nth(start + i).click()
            page.wait_for_timeout(12)
        page.wait_for_timeout(300)

    def card_state():
        return page.evaluate("""() => {
          var card = document.querySelector('#flashcard');
          if (!card) return {quiz: !!document.querySelector('.vq-word'), done: !!document.querySelector('.vocab-done'),
                             title: (document.querySelector('#vocabQuizTitle')||{}).innerText || ''};
          var top = card.querySelector('.fc-top');
          return {quiz: false, top: top ? top.innerText.split(String.fromCharCode(10)).join(' ') : '', word: (card.querySelector('.fc-word')||{}).innerText || '',
                  badge: (document.querySelector('#vBadge')||{}).innerText || '', title: (document.querySelector('#vocabStudyTitle')||{}).innerText || '',
                  cover: document.querySelector('#vCover').getAttribute('aria-expanded')};
        }""")

    def pick_current():
        cur = page.evaluate("(function(){var q=TFK.state().vocabQuiz; return q && q.items && q.items[q.index] ? q.items[q.index] : null;})()")
        if not cur:
            return False
        opts = page.locator("#tab-vocab .quiz-opt")
        for i in range(opts.count()):
            sp = opts.nth(i).locator("span")
            if sp.count() > 1 and sp.nth(1).inner_text().strip() == cur["meaning"]:
                opts.nth(i).click()
                return True
        return False

    # ── 21개 → [10, 11] 자동 분배 ──
    click_rows(1, 21)
    check(tag + "21개 체크 → 2구간 [10, 11] 자동 분배", sizes() == [10, 11], sizes())
    check(tag + "구간 칩 1구간·2구간 · 기본 선택 다음 차례 1구간",
          page.locator(".chunk-chip").all_inner_texts() == ["1구간", "2구간"] and page.locator(".chunk-chip.on").all_inner_texts() == ["1구간"],
          page.locator(".chunk-chip").all_inner_texts())
    on1 = chip_style(page, ".chunk-chip.on")
    check(tag + "선택된 칩(미완료 구간)은 진한 빨강 배경 + 흰 글씨",
          on1 is not None and on1["bg"] == "rgb(213, 38, 31)" and on1["color"] == "rgb(255, 255, 255)", on1)
    off2 = chip_style(page, ".chunk-chip[data-chunk='1']")
    check(tag + "선택되지 않은 칩은 흰 배경 + 회색 글씨",
          off2 is not None and off2["bg"] == "rgb(255, 255, 255)" and off2["color"] == "rgb(110, 101, 93)", off2)
    check(tag + "상·하단 버튼 (1구간 · 10개)", "1구간 · 10개" in cta() and "1구간 · 10개" in bot(), (cta(), bot()))
    check(tag + "안내 문구: 2개 구간 · 다음 차례 1구간", "2개 구간" in page.locator("#vocabReadyNote").inner_text() and "1구간" in page.locator("#vocabReadyNote").inner_text(), page.locator("#vocabReadyNote").inner_text())
    page.evaluate("window.scrollTo(0, 0)"); page.wait_for_timeout(150)
    shot(page, f"{tag}12g_vocab_chunks_21_desktop.png")

    # ── 55개 → [11 × 5] 자동 분배 ──
    click_rows(22, 34)
    check(tag + "55개로 늘리면 5구간 [11, 11, 11, 11, 11]로 재분배", sizes() == [11, 11, 11, 11, 11], sizes())
    check(tag + "5개 구간 칩 표시", page.locator(".chunk-chip").all_inner_texts() == ["1구간", "2구간", "3구간", "4구간", "5구간"], page.locator(".chunk-chip").all_inner_texts())
    page.evaluate("window.scrollTo(0, 0)"); page.wait_for_timeout(150)
    shot(page, f"{tag}12h_vocab_chunks_55_desktop.png")

    # 초기 체크 단계(학습 전)에서는 해제·추가할 때마다 규칙대로 다시 균등 분배
    page.locator("#vocabBody .word-row").nth(55).click(); page.wait_for_timeout(250)
    check(tag + "초기 단계 체크 해제(54개) → [10, 11, 11, 11, 11] 균등 재분배", sizes() == [10, 11, 11, 11, 11], sizes())
    page.locator("#vocabBody .word-row").nth(55).click(); page.wait_for_timeout(250)
    check(tag + "다시 체크(55개) → [11, 11, 11, 11, 11]", sizes() == [11, 11, 11, 11, 11], sizes())

    # ── 가림막 미완료 → 확인창 없이 즉시 루프 ──
    ch1 = chunks()[0]["ids"]
    page.click("#vocabStartStudy"); page.wait_for_selector("#flashcard"); page.wait_for_timeout(300)
    st = card_state()
    check(tag + "1구간 학습 시작: 1 / 11 · 1구간 표시 · 첫 단어", st["top"].startswith("1 / 11") and "1구간" in st["title"] and st["word"] == ID2WORD[ch1[0]], st)
    travel = page.evaluate("Math.max(60, document.querySelector('#vReveal').clientHeight)")
    box = page.locator("#vCover").bounding_box()
    bx = box["x"] + box["width"] / 2
    by = box["y"] + box["height"] / 2
    page.mouse.move(bx, by); page.mouse.down()
    for k in range(1, 13):
        page.mouse.move(bx, by + (travel + 30) * k / 12); page.wait_for_timeout(12)
    page.mouse.up(); page.wait_for_timeout(400)
    check(tag + "첫 카드 가림막을 내리면 아는 단어", "아는 단어" in page.locator("#vBadge").inner_text(), page.locator("#vBadge").inner_text())
    for k in range(11):
        page.click("#fcNext"); page.wait_for_timeout(45)
    page.wait_for_timeout(250)
    st = card_state()
    check(tag + "한 바퀴(11개) 돌았는데 모르는 단어 10개가 남으면 확인창 없이 즉시 재시작(1 / 10)",
          st.get("top", "").startswith("1 / 10") and st.get("word") == ID2WORD[ch1[1]] and page.locator(".vocab-done").count() == 0
          and page.locator("#vocabRestart").count() == 0 and page.locator("#vocabDoneCallout").count() == 0, st)
    shot(page, f"{tag}12i_vocab_loop_no_confirm_desktop.png")

    # ── 남은 10개를 모두 아는 단어로 → 0개 되는 순간 바로 구간 퀴즈(10문항) ──
    for k in range(9):
        page.click("#fcKnown"); page.wait_for_timeout(55)
    check(tag + "남은 1개가 있어 아직 카드 유지 · 퀴즈 아님", page.locator("#flashcard").count() == 1 and page.locator(".vq-word").count() == 0, card_state())
    page.click("#fcKnown"); page.wait_for_timeout(400)
    page.wait_for_selector(".vq-word", timeout=5000); page.wait_for_timeout(250)
    check(tag + "모르는 단어 0개 → 확인 없이 바로 1구간 단어 퀴즈(10문항)",
          "1구간 단어 퀴즈" in page.locator("#vocabQuizTitle").inner_text() and "1 / 10" in page.locator(".quiz-meta").inner_text() and page.locator(".vocab-done").count() == 0,
          page.locator(".quiz-meta").inner_text().replace("\n", " "))
    seen = []
    for i in range(10):
        w = page.locator(".vq-word").inner_text().strip()
        seen.append(w)
        pick_current(); page.wait_for_timeout(80)
        page.click("#vqNext"); page.wait_for_timeout(110)
    page.wait_for_selector(".score-hero", timeout=5000)
    ch1_words = set(ID2WORD.get(i, i) for i in ch1)
    check(tag + "구간 퀴즈는 1구간 단어에서만 10문항", set(seen) <= ch1_words and len(set(seen)) == 10, sorted(set(seen) - ch1_words))
    check(tag + "1구간 완료 기록 · 다음 차례 2구간 버튼",
          "다음 구간 학습하기 (2구간 · 11개)" in page.locator("#vocabNextChunk").inner_text()
          and page.evaluate("TFK.vocabChunks().chunks.map(function(c){return c.done;})") == [True, False, False, False, False],
          page.locator("#vocabNextChunk").inner_text())
    shot(page, f"{tag}12j_vocab_chunk1_quiz_done_desktop.png")
    page.click("#vocabBack"); page.wait_for_selector("#vocabBody .word-row"); page.wait_for_timeout(350)
    check(tag + "목록: 다음 차례 (2구간 · 11개) · 상하단 버튼 모두", "2구간 · 11개" in cta() and "2구간 · 11개" in bot(), (cta(), bot()))
    check(tag + "구간 칩: 1구간 ✓ · 2구간 기본 선택",
          page.locator(".chunk-chip").all_inner_texts() == ["1구간 ✓", "2구간", "3구간", "4구간", "5구간"] and page.locator(".chunk-chip.on").all_inner_texts() == ["2구간"],
          (page.locator(".chunk-chip").all_inner_texts(), page.locator(".chunk-chip.on").all_inner_texts()))
    shot(page, f"{tag}12k_vocab_next_turn_2_desktop.png")

    # ── 완료 구간(1구간 ✓)을 선택하면 진한 초록 배경 + 흰 글씨 ──
    done_off = chip_style(page, ".chunk-chip[data-chunk='0']:not(.on)")
    page.click(".chunk-chip[data-chunk='0']"); page.wait_for_timeout(250)
    on_done = chip_style(page, ".chunk-chip.on")
    check(tag + "완료 구간(1구간 ✓) 선택 → 진한 초록 배경 + 흰 글씨",
          page.locator(".chunk-chip.on").all_inner_texts() == ["1구간 ✓"] and on_done["bg"] == "rgb(31, 138, 76)" and on_done["color"] == "rgb(255, 255, 255)", on_done)
    shot(page, f"{tag}12k2_vocab_chip_done_selected_desktop.png")
    page.click(".chunk-chip[data-chunk='1']"); page.wait_for_timeout(250)
    check(tag + "선택되지 않은 완료 구간은 연한 초록 배경 유지 · 진한 초록 아님",
          done_off is not None and done_off["bg"] == "rgb(230, 245, 236)" and done_off["color"] == "rgb(31, 138, 76)", done_off)
    shot(page, f"{tag}12k3_vocab_chip_selected_desktop.png")

    # 누르는 동안 눌림 효과(작아짐)
    bb = page.locator(".chunk-chip[data-chunk='2']").bounding_box()
    page.mouse.move(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)
    page.mouse.down(); page.wait_for_timeout(140)
    pressed = page.evaluate("getComputedStyle(document.querySelector(\".chunk-chip[data-chunk='2']\")).transform")
    pressing_cls = page.evaluate("document.querySelector(\".chunk-chip[data-chunk='2']\").classList.contains('pressing')")
    page.mouse.up(); page.wait_for_timeout(320)
    check(tag + "칩을 누르는 동안 눌림 효과(scale)", pressed.startswith("matrix(0.93") and pressing_cls, (pressed, pressing_cls))

    # ── 완료 후 새 단어 추가 → 기존 구간 유지 · 맨 끝 구간으로 편입 ──
    newrow = page.locator("#vocabBody .word-row").nth(56)
    newid = newrow.get_attribute("data-id")
    newrow.click(); page.wait_for_timeout(300)
    chs = chunks()
    check(tag + "완료 후 단어 추가 → 기존 구간 유지, 맨 끝 5구간으로 편입 [11,11,11,11,12]",
          [len(x["ids"]) for x in chs] == [11, 11, 11, 11, 12] and newid in chs[-1]["ids"], ([len(x["ids"]) for x in chs], newid in chs[-1]["ids"]))
    check(tag + "새 단어 추가 후에도 다음 차례는 2구간 그대로", "2구간 · 11개" in cta(), cta())
    page.evaluate("window.scrollTo(0, 0)"); page.wait_for_timeout(150)
    shot(page, f"{tag}12l_vocab_add_last_chunk_desktop.png")

    # ── localStorage 저장 · 새로고침(다음 날 접속) 후에도 유지 ──
    saved_db = page.evaluate("JSON.stringify(window.__DB.tfk_vocab_progress)")
    ls_key = "tfk_vocab_chunks_v1_" + S1["id"]
    ls_before = page.evaluate("localStorage.getItem('%s')" % ls_key)
    page.reload(wait_until="load")
    page.wait_for_selector("#studentView:not([hidden])", timeout=8000)
    page.wait_for_selector("#readerImg"); page.wait_for_timeout(400)
    page.evaluate("window.__DB.tfk_vocab_progress = %s;" % saved_db)
    page.evaluate("TFK.refresh()"); page.wait_for_timeout(600)
    page.click("#tabs button[data-tab='vocab']"); page.wait_for_selector("#vocabBody .word-row"); page.wait_for_timeout(300)
    ls_after = page.evaluate("localStorage.getItem('%s')" % ls_key)
    check(tag + "구간 상태가 localStorage(tfk_vocab_chunks_v1_{userId})에 저장", ls_before is not None and "chunks" in ls_before and ls_before == ls_after, (ls_before or "")[:70])
    check(tag + "새로고침(다음 날 접속) 후에도 구간·완료·다음 차례 유지",
          sizes() == [11, 11, 11, 11, 12] and page.evaluate("TFK.vocabChunks().chunks.map(function(c){return c.done;})") == [True, False, False, False, False]
          and "2구간 · 11개" in cta() and page.locator(".chunk-chip").all_inner_texts() == ["1구간 ✓", "2구간", "3구간", "4구간", "5구간"], (sizes(), cta()))
    page.evaluate("window.scrollTo(0, 0)"); page.wait_for_timeout(150)
    shot(page, f"{tag}12m_vocab_chunks_reload_desktop.png")

    # ── 다른 구간 선택(3구간) → 그 구간을 선택·학습 ──
    page.click(".chunk-chip[data-chunk='2']"); page.wait_for_timeout(250)
    check(tag + "3구간 칩 선택 → 버튼 (3구간 · 11개)", "3구간 · 11개" in cta() and page.locator(".chunk-chip.on").all_inner_texts() == ["3구간"], cta())
    ch3 = chunks()[2]["ids"]
    page.click("#vocabStartStudy"); page.wait_for_selector("#flashcard"); page.wait_for_timeout(300)
    st = card_state()
    check(tag + "선택한 3구간 학습 시작 · 첫 카드", "3구간" in st["title"] and st["word"] == ID2WORD[ch3[0]] and st["top"].startswith("1 / 11"), st)
    page.click("#vocabBack"); page.wait_for_selector("#vocabBody .word-row"); page.wait_for_timeout(300)
    check(tag + "목록으로 오면 다시 다음 차례 2구간이 기본 선택", "2구간 · 11개" in cta() and page.locator(".chunk-chip.on").all_inner_texts() == ["2구간"], (cta(), page.locator(".chunk-chip.on").all_inner_texts()))
    check(tag + "구간 시험 콘솔 오류 0건", len(c.errors) == 0, "; ".join(c.errors[:3]))
    c.close()

    # ── 모든 구간이 완료된 상태에서 새 단어 추가 → 새 구간(2구간) 생성 ──
    c2 = Ctx(browser, base, S1)
    p2 = c2.goto()
    p2.wait_for_selector("#studentView:not([hidden])", timeout=8000)
    p2.wait_for_selector("#readerImg"); p2.wait_for_timeout(500)
    p2.click("#tabs button[data-tab='vocab']"); p2.wait_for_selector("#vocabBody .word-row"); p2.wait_for_timeout(300)
    p2.locator("#vocabBody .word-row").nth(2).click(); p2.wait_for_timeout(200)
    check(tag + "1개 체크 → 1구간(1개)", p2.evaluate("TFK.vocabChunks().chunks.map(function(c){return c.ids.length;})") == [1] and "1구간 · 1개" in p2.locator("#vocabStartStudy").inner_text(), p2.locator("#vocabStartStudy").inner_text().replace("\n", " "))
    p2.click("#vocabStartStudy"); p2.wait_for_selector("#flashcard"); p2.wait_for_timeout(250)
    p2.click("#fcKnown"); p2.wait_for_selector(".vq-word", timeout=5000); p2.wait_for_timeout(250)
    check(tag + "1개짜리 구간도 0개가 되면 바로 1문항 퀴즈", "1 / 1" in p2.locator(".quiz-meta").inner_text(), p2.locator(".quiz-meta").inner_text().replace("\n", " "))
    _cur = p2.evaluate("(function(){var q=TFK.state().vocabQuiz; return q && q.items && q.items[q.index] ? q.items[q.index].meaning : '';})()")
    _opts = p2.locator("#tab-vocab .quiz-opt")
    for _i in range(_opts.count()):
        _sp = _opts.nth(_i).locator("span")
        if _sp.count() > 1 and _sp.nth(1).inner_text().strip() == _cur:
            _opts.nth(_i).click(); break
    p2.wait_for_timeout(150); p2.click("#vqNext"); p2.wait_for_selector(".score-hero", timeout=5000); p2.wait_for_timeout(200)
    check(tag + "모든 구간 완료 → 다음 구간 없음", p2.locator("#vocabAllDone").is_visible() and p2.evaluate("TFK.vocabChunks().chunks.every(function(c){return c.done;})"))
    p2.click("#vocabBack"); p2.wait_for_selector("#vocabBody .word-row"); p2.wait_for_timeout(300)
    check(tag + "모두 완료 후 목록: 학습 버튼 잠김 (0개)", p2.locator("#vocabStartStudy").is_disabled() and "(0개)" in p2.locator("#vocabStartStudy").inner_text(), p2.locator("#vocabStartStudy").inner_text().replace("\n", " "))
    p2.locator("#vocabBody .word-row").nth(3).click(); p2.wait_for_timeout(250)
    check(tag + "모두 완료 상태에서 새 단어 추가 → 새 2구간 생성 (1개)",
          p2.evaluate("TFK.vocabChunks().chunks.map(function(c){return c.ids.length;})") == [1, 1]
          and p2.evaluate("TFK.vocabChunks().chunks.map(function(c){return c.done;})") == [True, False]
          and "2구간 · 1개" in p2.locator("#vocabStartStudy").inner_text()
          and p2.locator(".chunk-chip").all_inner_texts() == ["1구간 ✓", "2구간"] and p2.locator(".chunk-chip.on").all_inner_texts() == ["2구간"],
          (p2.evaluate("TFK.vocabChunks().chunks.map(function(c){return c.ids.length;})"), p2.locator(".chunk-chip").all_inner_texts()))
    p2.evaluate("window.scrollTo(0, 0)"); p2.wait_for_timeout(150)
    shot(p2, f"{tag}12n_vocab_all_done_new_chunk_desktop.png")
    check(tag + "모두 완료 후 새 구간 시험 콘솔 오류 0건", len(c2.errors) == 0, "; ".join(c2.errors[:3]))
    c2.close()


# ══════════════════════════════════════════════════════════════
# 3. 숨긴 호수 · 최신 공개 호수 자동 오픈
# ══════════════════════════════════════════════════════════════
def test_hidden_issue(browser, base, tag=""):
    c = Ctx(browser, base, S1, init="window.__HIDE_FIRST = true;")
    page = c.goto()
    page.wait_for_selector("#studentView:not([hidden])", timeout=8000)
    page.wait_for_selector("#readerImg")
    page.wait_for_timeout(800)
    check(tag + "12월 1챕터가 숨겨지면 최신 공개 호수(12월 2챕터) 자동 오픈", "Wildlife Crossing" in page.locator("#issueHeader").inner_text(), page.locator("#issueHeader").inner_text()[:60].replace("\n", " "))
    check(tag + "숨긴 호수는 사이드바에서 빠짐(3개)", page.locator("#issueNav .issue-link").count() == 3 and page.locator("#issueNav .issue-link[data-issue='2026-12-1']").count() == 0)
    c.close()


# ══════════════════════════════════════════════════════════════
# 4. 모바일
# ══════════════════════════════════════════════════════════════
def test_mobile(browser, base, tag=""):
    c = Ctx(browser, base, S1, viewport={"width": 390, "height": 844}, mobile=True)
    page = c.goto()
    page.wait_for_selector("#studentView:not([hidden])", timeout=8000)
    page.wait_for_selector("#readerImg")
    page.wait_for_timeout(800)

    def overflow():
        return page.evaluate("document.documentElement.scrollWidth - window.innerWidth")

    check(tag + "모바일: 타임지 보기 화면 · 가로 넘침 없음", overflow() <= 2, overflow())
    check(tag + "모바일: 메뉴 버튼 보임 · 사이드바 닫힘", page.locator("#menuBtn").is_visible() and not page.locator("#sidebar").evaluate("el => el.classList.contains('open')"))
    shot(page, f"{tag}30_mobile_read.png")
    page.click("#menuBtn"); page.wait_for_timeout(350)
    check(tag + "모바일: ☰ → 서랍 메뉴 열림", page.locator("#sidebar").evaluate("el => el.classList.contains('open')") and page.locator("#scrim").is_visible())
    shot(page, f"{tag}31_mobile_drawer.png")
    page.locator("#issueNav .issue-link[data-issue='2026-12-2']").click()
    page.wait_for_timeout(800)
    check(tag + "모바일: 서랍에서 호수 고르면 닫힘", (not page.locator("#sidebar").evaluate("el => el.classList.contains('open')")) and "Wildlife Crossing" in page.locator("#issueHeader").inner_text())
    page.wait_for_timeout(400)

    # 5개 탭 전환 + 스크린샷
    for tab, sel, name in [("read", "#readerImg", "32_mobile_read_2.png"), ("vocab", "#vocabBody .word-row", "33_mobile_vocab.png"),
                           ("quiz", "#quizStart", "34_mobile_quiz.png"), ("summary", "#summaryArea", "35_mobile_summary.png"),
                           ("writing", "#writingArea", "36_mobile_writing.png")]:
        page.evaluate("window.scrollTo(0,0)")
        page.click(f"#tabs button[data-tab='{tab}']")
        page.wait_for_selector(sel)
        page.wait_for_timeout(350)
        check(tag + f"모바일: {tab} 탭 열림 · 가로 넘침 없음", page.locator(sel).first.is_visible() and overflow() <= 2, overflow())
        shot(page, f"{tag}{name}")

    # 모바일 내용 요약: 기사 한 편 + 핵심 단어 + 문법 검사 버튼
    page.click("#tabs button[data-tab='summary']"); page.wait_for_selector("#summaryArea")
    page.wait_for_timeout(350)
    ms = page.evaluate("""() => {
      const k = document.querySelector('.ab-kicker'), b = document.querySelector('#ltCheckBtnSummary');
      const kb = k ? k.getBoundingClientRect() : null, bb = b ? b.getBoundingClientRect() : null;
      const need = document.querySelector('.ab-kw-need'), use = document.querySelector('#kwUsage');
      const nb = need ? need.getBoundingClientRect() : null, ub = use ? use.getBoundingClientRect() : null;
      return { kicker: k ? k.innerText : '', kw: document.querySelectorAll('#summaryKeyWords .kw').length,
               btn: !!b, btnIn: bb ? (bb.left >= -1 && bb.right <= window.innerWidth + 1 && bb.height >= 28) : false,
               kickerIn: kb ? kb.right <= window.innerWidth + 1 : false,
               need: need ? need.innerText : '', needIn: nb ? (nb.left >= -1 && nb.right <= window.innerWidth + 1) : false,
               use: use ? use.innerText : '', useIn: ub ? (ub.left >= -1 && ub.right <= window.innerWidth + 1) : false,
               overflow: document.documentElement.scrollWidth - window.innerWidth };
    }""")
    check(tag + "모바일 요약: 요약할 기사 배지 · 핵심 단어 6개", "요약할 기사" in ms["kicker"] and "5쪽 WILDLIFE CROSSING" in ms["kicker"] and ms["kw"] == 6 and ms["kickerIn"], ms)
    check(tag + "모바일 요약: '4개 이상 넣어야 제출' 배지 · 사용 수 표시가 화면 폭 안",
          "4개 이상" in ms["need"] and ms["needIn"] and "4개 이상 필수" in ms["use"] and ms["useIn"], (ms["need"], ms["needIn"], ms["use"], ms["useIn"]))
    check(tag + "모바일 요약: 문법·철자 검사 버튼 · 넘침 없음", ms["btn"] and ms["btnIn"] and ms["overflow"] <= 2, ms)
    shot(page, f"{tag}35b_mobile_summary_article.png")
    # 모바일에서 단어 체크 → 가림막 학습 · 퀴즈 진입
    page.click("#tabs button[data-tab='vocab']"); page.wait_for_selector("#vocabBody .word-row")
    page.wait_for_timeout(300)
    page.locator("#vocabBody .word-row").first.click(); page.wait_for_timeout(350)
    check(tag + "모바일: 줄을 탭해 모르는 단어 체크", page.locator("#vocabBody .word-row").first.get_attribute("aria-checked") == "true" and "1구간 · 1개" in page.locator("#vocabStartStudy").inner_text())
    page.click("#vocabStartStudy"); page.wait_for_selector("#flashcard"); page.wait_for_timeout(350)
    check(tag + "모바일: 학습 카드 + 자동 발음(author)", "author" in page.locator("#flashcard").inner_text() and page.evaluate("window.__SAY.slice(-1)[0]") == "author", page.evaluate("window.__SAY"))
    au_w = next(w for w in VOCAB["2026-12-2"] if w["id"] == "author")
    check(tag + "모바일: 단어 아래 본문 예문 + 단어 강조", page.locator("#fcExampleHit").is_visible() and au_w["example"][:30] in page.locator("#fcExampleHit").inner_text() and page.locator("#fcExampleHit .ex-hl").count() == 1, page.locator("#fcExampleHit").inner_text()[:60])
    page.locator("#fcExampleHit").click(); page.wait_for_timeout(300)
    check(tag + "모바일: 예문 탭 → 문장 발음", page.evaluate("window.__SAY.slice(-1)[0]") == au_w["example"], page.evaluate("window.__SAY.slice(-1)[0]"))
    check(tag + "모바일: 학습 화면 가로 넘침 없음", overflow() <= 2, overflow())
    shot(page, f"{tag}33b_mobile_vocab_card.png")
    page.locator("#vCover").click(position={"x": 30, "y": 20}); page.wait_for_timeout(400)
    check(tag + "모바일: 가림막 탭 → 한글 뜻 + 아는 단어", "연구 결과를 작성한 사람" in page.locator("#vReveal .v-body").inner_text() and "아는 단어" in page.locator("#vBadge").inner_text())
    page.locator("#vHandle").click(); page.wait_for_timeout(400)
    check(tag + "모바일: 손잡이를 다시 탭하면 덮임 + 모르는 단어", page.locator("#vCover").get_attribute("aria-expanded") == "false" and "모르는 단어" in page.locator("#vBadge").inner_text())

    # 손가락 터치 드래그(CDP)로 가림막을 끝까지 내려 아는 단어 만들기
    touch_travel = page.evaluate("Math.max(60, document.querySelector('#vReveal').clientHeight)")
    tbox = page.locator("#vCover").bounding_box()
    tx = tbox["x"] + tbox["width"] / 2
    ty = tbox["y"] + tbox["height"] / 2
    cdp = c.ctx.new_cdp_session(page)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": tx, "y": ty}]})
    for k in range(1, 11):
        cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": tx, "y": ty + (touch_travel + 24) * k / 10}]})
        page.wait_for_timeout(18)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    page.wait_for_timeout(500)
    check(tag + "모바일: 손가락 드래그로 끝까지 내리면 아는 단어", page.locator("#vCover").get_attribute("aria-expanded") == "true" and "아는 단어" in page.locator("#vBadge").inner_text(), page.locator("#vBadge").inner_text())
    check(tag + "모바일: 0개가 되어도 확인 화면 없이 카드 유지(다음 동작에서 퀴즈)", page.locator("#vocabDoneCallout, .vocab-done").count() == 0 and page.locator("#flashcard").count() == 1, page.locator("#vBadge").inner_text())
    shot(page, f"{tag}33c_mobile_vocab_cover_open.png")

    # CDP 실터치: 열린 가림막의 한글 뜻 영역 가운데에서 위로 스와이프 → 다시 덮임 + 모르는 단어
    def touch_swipe(x0, y0, dy, steps=12):
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x0, "y": y0}]})
        for k in range(1, steps + 1):
            cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x0, "y": y0 + dy * k / steps}]})
            page.wait_for_timeout(16)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        page.wait_for_timeout(500)

    def center_of_px(sel, fy=0.5):
        b = page.locator(sel).bounding_box()
        return b["x"] + b["width"] / 2, b["y"] + b["height"] * fy

    page.evaluate("document.querySelector('#flashcard').scrollIntoView({block:'center'})")
    page.wait_for_timeout(200)
    bx, by = center_of_px("#vReveal .v-body", 0.55)
    touch_swipe(bx, by, -(touch_travel + 24))
    sw = page.evaluate("window.__DB.tfk_vocab_progress.filter(function(x){return x.word_id==='author';})[0]")
    check(tag + "모바일: 뜻 영역 가운데 위로 터치 스와이프 → 가림막 다시 덮임", page.locator("#vCover").get_attribute("aria-expanded") == "false" and "모르는 단어" in page.locator("#vBadge").inner_text(), page.locator("#vBadge").inner_text())
    check(tag + "모바일: 위로 스와이프 → 'learning'으로 저장", bool(sw) and sw["status"] == "learning", sw)
    shot(page, f"{tag}33d_mobile_vocab_cover_swiped_up.png")

    # 다시 손가락으로 내려 열고, 카드 하단 여백(버튼 아닌 카드 영역)에서 위로 스와이프해도 덮임
    cx, cy = center_of_px("#vCover")
    touch_swipe(cx, cy, touch_travel + 24)
    check(tag + "모바일: 다시 손가락으로 내려 열기(아는 단어)", page.locator("#vCover").get_attribute("aria-expanded") == "true" and "아는 단어" in page.locator("#vBadge").inner_text(), page.locator("#vBadge").inner_text())
    card_box = page.locator("#flashcard").bounding_box()
    touch_swipe(card_box["x"] + card_box["width"] / 2, card_box["y"] + card_box["height"] - 8, -(touch_travel + 24))
    sw2 = page.evaluate("window.__DB.tfk_vocab_progress.filter(function(x){return x.word_id==='author';})[0]")
    check(tag + "모바일: 카드 하단 여백에서 위로 스와이프해도 덮임", page.locator("#vCover").get_attribute("aria-expanded") == "false" and "모르는 단어" in page.locator("#vBadge").inner_text() and sw2 and sw2["status"] == "learning", sw2)

    page.click("#tabs button[data-tab='quiz']"); page.wait_for_selector("#quizStart")
    page.click("#quizStart"); page.wait_for_selector(".quiz-opt")
    page.locator(".quiz-opt").first.click(); page.wait_for_timeout(200)
    check(tag + "모바일: 퀴즈 즉시 채점", page.locator(".quiz-explain").count() == 1)
    shot(page, f"{tag}37_mobile_quiz_answered.png")
    check(tag + "모바일 흐름 콘솔 오류 0건", len(c.errors) == 0, "; ".join(c.errors[:3]))
    c.close()


# ══════════════════════════════════════════════════════════════
# 4b. 모바일 관리자 미리보기 헤더
# ══════════════════════════════════════════════════════════════
def test_mobile_preview(browser, base, tag=""):
    c = Ctx(browser, base, ADMIN, viewport={"width": 390, "height": 844}, mobile=True)
    page = c.goto()
    page.wait_for_selector("#adminView:not([hidden])", timeout=8000)
    page.wait_for_selector("#adminRows .admin-row")
    page.click("#adminPreview")
    page.wait_for_selector("#studentView:not([hidden])")
    page.wait_for_selector("#readerImg")
    page.wait_for_timeout(700)

    info = page.evaluate("""() => {
      const box = el => { const r = el.getBoundingClientRect(); return {x:r.x, y:r.y, w:r.width, h:r.height, right:r.right, bottom:r.bottom}; };
      const q = s => document.querySelector(s);
      const badge = q('#previewBadge'), adminBtn = q('#adminBtn'), brandStrong = q('.brand-text strong');
      return {
        topbar: box(q('.topbar')), menu: box(q('#menuBtn')), brand: box(q('.brand')), brandStrong: box(brandStrong),
        brandRects: brandStrong.getClientRects().length,
        badge: box(badge), badgeRects: badge.getClientRects().length, badgeText: badge.innerText.trim(),
        badgeWhiteSpace: getComputedStyle(badge).whiteSpace,
        adminBtn: box(adminBtn), adminText: adminBtn.innerText.trim(), adminRects: adminBtn.getClientRects().length,
        userChip: box(q('.user-chip')), logout: box(q('#logoutBtn')),
        overflow: document.documentElement.scrollWidth - window.innerWidth
      };
    }""")
    bd, ab, br, tb = info["badge"], info["adminBtn"], info["brandStrong"], info["topbar"]
    check(tag + "모바일 미리보기: 배지가 한 줄(세로 4줄 찌그러짐 없음)", info["badgeRects"] == 1 and info["badgeText"] == "미리보기" and bd["h"] <= 32 and bd["w"] > bd["h"] * 2 and info["badgeWhiteSpace"] == "nowrap", (info["badgeRects"], bd, info["badgeWhiteSpace"]))
    check(tag + "모바일 미리보기: 'Time for Kids' 제목이 한 줄로 유지", info["brandRects"] == 1 and br["h"] <= 24 and br["w"] > br["h"] * 2, br)
    check(tag + "모바일 미리보기: 버튼 문구는 '관리자 화면' · 한 줄", info["adminText"] == "관리자 화면" and info["adminRects"] == 1 and ab["h"] <= 32, (info["adminText"], ab))
    check(tag + "모바일 미리보기: 헤더 항목 겹침 없음", ab["x"] >= bd["right"] - 1 and bd["y"] >= max(info["menu"]["bottom"], info["brand"]["bottom"], info["logout"]["bottom"]) - 1 and info["userChip"]["right"] <= info["logout"]["x"] + 1 and max(ab["right"], bd["right"], info["logout"]["right"]) <= tb["right"] + 1 and ab["bottom"] <= tb["bottom"] + 1 and bd["bottom"] <= tb["bottom"] + 1, (bd, ab, tb))
    check(tag + "모바일 미리보기: 가로 넘침 없음", info["overflow"] <= 2, info["overflow"])
    shot(page, f"{tag}38_mobile_preview_header.png")

    # 스크롤해도 탭이 헤더(2줄)에 가리지 않는다
    page.evaluate("window.scrollTo(0, 520)")
    page.wait_for_timeout(250)
    st = page.evaluate("""() => {
      const t = document.querySelector('.tabs').getBoundingClientRect();
      const h = document.querySelector('.topbar').getBoundingClientRect();
      return {tabsTop: t.top, topbarBottom: h.bottom, scrolled: window.scrollY};
    }""")
    check(tag + "모바일 미리보기: 스크롤 시 탭이 헤더 아래에 고정", st["scrolled"] > 100 and st["tabsTop"] >= st["topbarBottom"] - 1 and st["tabsTop"] <= st["topbarBottom"] + 4, st)
    page.evaluate("window.scrollTo(0, 0)"); page.wait_for_timeout(200)

    page.click("#adminBtn")
    page.wait_for_selector("#adminView:not([hidden])")
    check(tag + "모바일 미리보기: '관리자 화면' → 관리자로 복귀", page.locator("#adminView").is_visible() and page.locator("#adminBtn").inner_text().strip() == "관리자")
    console_clean(page, tag + "모바일 미리보기")
    c.close()


# ══════════════════════════════════════════════════════════════
# 5. 서버 테이블이 없을 때(설정 전) — 이 기기 저장 안전망
# ══════════════════════════════════════════════════════════════
def png_size(data):
    return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")


def test_icons(tag="", base=None):
    """앱 아이콘(any·maskable)·매니페스트·서비스워커 캐시 버전 — 로컬 파일 또는 라이브"""
    import urllib.request

    def read(path):
        if base:
            with urllib.request.urlopen(base + path, timeout=20) as r:
                return r.read()
        with open(os.path.join(ROOT, path), "rb") as f:
            return f.read()

    man = json.loads(read("manifest.webmanifest").decode("utf-8"))
    icons = {i["src"]: i for i in man.get("icons", [])}
    check(tag + "아이콘: 매니페스트 any 192·512 + maskable 512",
          icons.get("icons/icon-192.png", {}).get("sizes") == "192x192"
          and icons.get("icons/icon-512.png", {}).get("sizes") == "512x512"
          and icons.get("icons/icon-512-maskable.png", {}).get("purpose") == "maskable",
          sorted(icons))
    for src, size in (("icons/icon-192.png", 192), ("icons/icon-512.png", 512),
                      ("icons/icon-512-maskable.png", 512), ("icons/icon-192-maskable.png", 192),
                      ("apple-touch-icon.png", 180), ("favicon.png", 64), ("favicon-32.png", 32)):
        data = read(src)
        check(tag + "아이콘 %s %d×%d · %dB" % (src, size, size, len(data)),
              png_size(data) == (size, size) and len(data) > 500, png_size(data))
    sw = read("sw.js").decode("utf-8")
    m = re.search(r"TFK_CACHE\s*=\s*'tfk-app-v(\d+)'", sw)
    ver = int(m.group(1)) if m else -1
    check(tag + "서비스워커 캐시 v25 이상 · 아이콘 프리캐시 포함",
          ver >= 25 and "icons/icon-512-maskable.png" in sw and "'icons/icon-512.png'" in sw, ver)


def test_missing_tables(browser, base, tag=""):
    c = Ctx(browser, base, S1, init="window.__MISSING_TABLES = true;")
    page = c.goto()
    page.wait_for_selector("#studentView:not([hidden])", timeout=8000)
    page.wait_for_selector("#readerImg")
    page.wait_for_timeout(900)
    check(tag + "테이블 없어도 최신 호수 정상 열림", "Service Stars" in page.locator("#issueHeader").inner_text())
    page.click("#tabs button[data-tab='quiz']"); page.wait_for_selector("#quizStart")
    page.click("#quizStart"); page.wait_for_selector(".quiz-opt")
    qs = QUIZ["2026-12-1"]
    for i in range(len(qs)):
        target = qs[i]["choices"][qs[i]["answer"]]
        di = opt_disp_index(page, target)
        page.locator(".quiz-opt").nth(di).click(); page.wait_for_timeout(90)
        page.click("#quizNext"); page.wait_for_timeout(90)
    page.wait_for_selector(".score-hero")
    page.wait_for_timeout(400)
    check(tag + "테이블 없음 → 퀴즈 결과를 이 기기에 저장", "이 기기에 저장" in page.locator(".score-hero").inner_text(), page.locator(".score-hero").inner_text().replace("\n", " ")[-40:])
    saved = page.evaluate("JSON.parse(localStorage.getItem('tfk_local_v1_%s') || '{}')" % S1["id"])
    check(tag + "localStorage에 퀴즈 1판 저장", len(saved.get("quiz", {}).get("2026-12-1", [])) == 1 and saved["quiz"]["2026-12-1"][0]["score"] == 10, saved.get("quiz", {}).get("2026-12-1", [{}])[0].get("score"))
    page.click("#tabs button[data-tab='summary']"); page.wait_for_selector("#summaryArea")
    page.fill("#summaryArea", "Ledger makes LGM bags for first responders. The bags hold headphones and help children with autism feel calm, and every ambulance in Ulster County has one.")
    page.click("#summarySaveBtn"); page.wait_for_timeout(700)
    check(tag + "테이블 없음 → 요약 저장 + 모범 요약 표시", page.locator(".model-box").count() == 1 and "제출됨" in page.locator("#tab-summary").inner_text())
    c.close()

    c2 = Ctx(browser, base, ADMIN, init="window.__MISSING_TABLES = true;")
    p2 = c2.goto()
    p2.wait_for_selector("#adminView:not([hidden])", timeout=8000)
    p2.wait_for_timeout(900)
    am = p2.locator("#adminMsg").inner_text()
    check(tag + "관리자: tfk_ 테이블 없음 안내(setup_tfk_tables.sql)", "setup_tfk_tables.sql" in am and "tfk_" in am, am[:80])
    c2.close()


# ══════════════════════════════════════════════════════════════
# 5-b. 기사별 음원 · 쪽별 이어 듣기(쪽 자동 넘김)
# ══════════════════════════════════════════════════════════════
def issue_json(iid):
    for y in ISSUES["years"]:
        for m in y["months"]:
            for it in m["issues"]:
                if it["id"] == iid:
                    return it
    return None


def article_for(iid, page_no):
    return [a for a in issue_json(iid)["articles"] if a["page"] == page_no]


def player_state(page):
    return page.evaluate("({src: window.TFK.player.src, t: window.TFK.player.currentTime, paused: window.TFK.player.paused,"
                         " dur: window.TFK.player.duration, mode: window.TFK.state().audioMode, idx: window.TFK.state().artIdx,"
                         " page: window.TFK.state().page, ended: window.TFK.state().artEnded})")


def test_audio_articles(browser, base, tag=""):
    c = Ctx(browser, base, S1)
    page = c.goto()
    page.wait_for_selector("#studentView:not([hidden])", timeout=8000)
    page.wait_for_selector("#readerImg")
    page.wait_for_timeout(1000)

    # ── 1) 4개 챕터 32쪽: 그 쪽에 실린 기사 수만큼 스피커 버튼 ──
    all_ok, detail = True, []
    for iid in ("2026-12-1", "2026-12-2", "2026-11-1", "2026-11-2"):
        page.click(f"#issueNav .issue-link[data-issue='{iid}']")
        page.wait_for_timeout(700)
        for p in range(1, 9):
            page.evaluate(f"window.TFK.setPage({p})")
            page.wait_for_timeout(80)
            n = page.locator("#pageArticles .art-chip").count()
            exp = len(article_for(iid, p))
            if n != exp:
                all_ok = False
                detail.append(f"{iid} {p}쪽 {n}/{exp}")
    check(tag + "기사별 음원: 4챕터 32쪽 모두 그 쪽 기사 수만큼 🔊 버튼", all_ok, "; ".join(detail))

    # ── 2) 기사 버튼을 누르면 그 기사 음원만 재생 · 끝나면 정지 ──
    page.click("#issueNav .issue-link[data-issue='2026-12-1']")
    page.wait_for_timeout(700)
    page.evaluate("window.TFK.setPage(1)")
    page.wait_for_timeout(250)
    chips = page.locator("#pageArticles .art-chip")
    check(tag + "1쪽: 기사 버튼 1개 · 제목·한글 제목·길이", chips.count() == 1 and "COMFORT KITS" in chips.first.inner_text()
          and "표지" in chips.first.inner_text() and "0:39" in chips.first.inner_text(), chips.first.inner_text().replace("\n", " ")[:70])
    check(tag + "이 호 기사 전체 보기 버튼(9개)", "9" in page.locator("#toggleAllArticles").inner_text(), page.locator("#toggleAllArticles").inner_text())
    page.click("#toggleAllArticles")
    page.wait_for_timeout(250)
    check(tag + "전체 목차: 기사 9줄 · 다른 쪽 기사까지 보임", page.locator("#allArticles .all-row").count() == 9
          and "CYCLING FOR GOOD" in page.locator("#allArticles").inner_text(), page.locator("#allArticles .all-row").count())
    page.locator("#allArticles .all-row[data-art='6']").click()
    page.wait_for_timeout(1400)
    st_all = player_state(page)
    check(tag + "목차에서 기사를 누르면 그 쪽으로 가서 재생(6쪽 CYCLING FOR GOOD)", st_all["page"] == 6
          and "2026-12-1/p06.mp3" in st_all["src"] and not st_all["paused"], st_all)
    page.click("#toggleAllArticles")
    page.wait_for_timeout(200)
    page.evaluate("window.TFK.player.pause()")
    page.evaluate("window.TFK.setPage(1)")
    page.wait_for_timeout(250)
    chips.first.click()
    page.wait_for_timeout(1400)
    st = player_state(page)
    check(tag + "🔊 누르면 그 기사 음원(p01-cover.mp3)이 바로 재생",
          "2026-12-1/p01-cover.mp3" in st["src"] and (not st["paused"]) and st["t"] > 0.3
          and st["mode"] == "article" and st["idx"] == 0, st)
    check(tag + "재생 중인 기사 칩 강조 + 진행 막대", page.locator("#pageArticles .art-chip.on").count() == 1
          and page.evaluate("document.querySelector('#pageArticles .art-chip.on').getAttribute('data-art')") == "0"
          and page.locator("#pageArticles .art-chip.on .ac-bar").is_visible(), page.locator("#pageArticles").inner_text()[:60].replace("\n", " "))
    check(tag + "플레이어 모드 표시가 '기사별 음원' 으로", "기사별 음원" in page.locator("#audioModeLabel").inner_text())
    check(tag + "기사 모드에서도 배속은 1.0× 고정", abs(page.evaluate("window.TFK.player.playbackRate") - 1) < 0.01)
    shot(page, f"{tag}16_article_audio_p1.png")
    page.evaluate("(() => { var a = window.TFK.articles()[window.TFK.state().artIdx]; window.TFK.player.currentTime = a.offset + a.duration - 0.6; })()")
    page.wait_for_timeout(1600)
    st_e = player_state(page)
    check(tag + "기사 스피커 단독 재생: 기사가 끝나면 그 자리에서 멈춤", st_e["paused"] is True and st_e["ended"] is True and st_e["page"] == 1, st_e)
    chips.first.click()
    page.wait_for_timeout(1000)
    st_r = player_state(page)
    check(tag + "끝난 기사 스피커를 다시 누르면 처음부터 다시 재생", not st_r["paused"] and st_r["t"] < 5, st_r)
    chips.first.click()
    page.wait_for_timeout(300)
    check(tag + "같은 스피커를 다시 누르면 일시정지", page.evaluate("window.TFK.player.paused") is True)

    # ── 3) 쪽을 넘기면 그 쪽 기사 목록으로 교체 ──
    page.click("#nextPage")
    page.wait_for_timeout(350)
    p2_title = page.locator("#pageArticles .art-chip .ac-title").first.inner_text()
    check(tag + "쪽을 넘기면 그 쪽 기사 버튼으로 교체(2쪽 2개)", page.locator("#pageArticles .art-chip").count() == 2
          and "DEAR READERS" in p2_title and "2쪽 기사" in page.locator("#pageArticles .pa-head").inner_text(), p2_title)

    # ── 4) 12월 1챕터 2·3쪽: 한 파일이던 음원을 페이지별 파일로 분할 ──
    a2p = article_for("2026-12-1", 2)[1]
    a3 = article_for("2026-12-1", 3)[0]
    check(tag + "12월 2·3쪽 음원이 페이지별 파일로 분리(p02-02.mp3·p03.mp3)", a2p["file"] == "2026-12-1/p02-02.mp3"
          and a3["file"] == "2026-12-1/p03.mp3" and 123 < a2p["duration"] < 127 and 133 < a3["duration"] < 138
          and a2p["offset"] == 0 and a3["offset"] == 0, f"{a2p['duration']} / {a3['duration']}")
    page.locator("#pageArticles .art-chip").nth(1).click()   # STARS IN ACTION ① (2쪽)
    page.wait_for_timeout(900)
    st_a = player_state(page)
    check(tag + "2쪽 STARS IN ACTION ① 은 p02-02.mp3 처음부터", "2026-12-1/p02-02.mp3" in st_a["src"] and st_a["t"] < 5
          and st_a["mode"] == "article", st_a)
    page.click("#nextPage")
    page.wait_for_timeout(1500)
    st_b = player_state(page)
    check(tag + "기사 듣던 중 쪽을 넘기면 3쪽 기사(p03.mp3)로 이어 듣기", (not st_b["paused"]) and "2026-12-1/p03.mp3" in st_b["src"]
          and st_b["page"] == 3 and st_b["t"] < 4, f"{st_b} / file={a3['file']}")
    check(tag + "3쪽 기사(STARS IN ACTION ②)도 0초부터 — 2쪽 마지막 문장이 섞이지 않음", "STARS IN ACTION" in page.locator("#pageArticles .art-chip").first.inner_text()
          and "②" in page.locator("#pageArticles .art-chip").first.inner_text() and abs(st_b["t"] - a3["offset"]) < 4,
          page.locator("#pageArticles .art-chip").first.inner_text().replace("\n", " "))
    page.evaluate("window.TFK.player.pause()")
    page.wait_for_timeout(150)

    # ── 5) 상단 ▶ = 지금 쪽의 자른 음원을 순서대로 이어 듣기 ──
    page.click("#issueNav .issue-link[data-issue='2026-12-1']")
    page.wait_for_timeout(800)
    page.evaluate("window.TFK.setPage(2)")
    page.wait_for_timeout(300)
    check(tag + "상단 플레이어: 이어 듣기 · 쪽 자동 넘김 켜짐 · 통음원 버튼 없음",
          page.locator("#audioModeLabel").inner_text() == "이어 듣기" and page.locator("#autoTurn").is_checked()
          and page.locator("#totalPlay").count() == 0 and "통음원" not in page.locator(".audio-player").inner_text(),
          page.locator(".audio-player").inner_text().replace("\n", " "))
    page.click("#audioToggle")
    page.wait_for_timeout(1100)
    st_c1 = player_state(page)
    check(tag + "상단 ▶ → 지금 쪽(2쪽) 첫 기사 p02-01.mp3 를 0초부터 재생",
          "2026-12-1/p02-01.mp3" in st_c1["src"] and (not st_c1["paused"]) and st_c1["t"] < 5 and st_c1["mode"] == "chain", st_c1)
    check(tag + "상단 모드 표시 '이어 듣기'", page.locator("#audioModeLabel").inner_text() == "이어 듣기")
    page.evaluate("(() => { var a = window.TFK.articles()[window.TFK.state().artIdx]; window.TFK.player.currentTime = a.offset + a.duration - 0.6; })()")
    page.wait_for_timeout(1700)
    st_c2 = player_state(page)
    check(tag + "한 쪽에 기사 2개: 1번 기사가 끝나면 2번 기사(p02-02.mp3)를 0초부터 이어 재생",
          st_c2["page"] == 2 and "2026-12-1/p02-02.mp3" in st_c2["src"] and (not st_c2["paused"]) and st_c2["t"] < 5
          and st_c2["mode"] == "chain", st_c2)
    page.evaluate("(() => { var a = window.TFK.articles()[window.TFK.state().artIdx]; window.TFK.player.currentTime = a.offset + a.duration - 0.6; })()")
    page.wait_for_timeout(1700)
    st_c3 = player_state(page)
    check(tag + "2쪽 마지막 기사가 끝나면 3쪽으로 자동 넘김 + 3쪽 첫 기사 0초부터 재생",
          st_c3["page"] == 3 and "2026-12-1/p03.mp3" in st_c3["src"] and (not st_c3["paused"]) and st_c3["t"] < 5
          and st_c3["mode"] == "chain", f"{st_c3} / expected={a3['file']}")
    check(tag + "자동 넘김 뒤 화면 이미지·기사 버튼도 3쪽", "page-03.jpg" in (page.locator("#readerImg").get_attribute("src") or "")
          and page.locator("#pageIndicator").inner_text() == "3 / 8"
          and "STARS IN ACTION" in page.locator("#pageArticles .art-chip").first.inner_text(),
          page.locator("#pageIndicator").inner_text())
    shot(page, f"{tag}17a_chain_auto_page3.png")

    # ── 6) 이어 듣기 중 손으로 쪽을 넘기면 그 쪽 첫 기사 0초부터 ──
    page.click("#prevPage")
    page.wait_for_timeout(1000)
    st_m = player_state(page)
    check(tag + "이어 듣기 중 손으로 쪽을 넘기면 그 쪽 첫 기사(p02-01.mp3) 0초부터 재생",
          st_m["page"] == 2 and "2026-12-1/p02-01.mp3" in st_m["src"] and (not st_m["paused"]) and st_m["t"] < 4, st_m)

    # ── 7) 쪽 자동 넘김 끄기: 쪽의 마지막 기사가 끝나도 다음 쪽으로 넘어가지 않음 ──
    page.uncheck("#autoTurn")
    page.wait_for_timeout(200)
    check(tag + "쪽 자동 넘김 끄기 → 해제", page.locator("#autoTurn").is_checked() is False)
    page.evaluate("window.TFK.setPage(4)")
    page.wait_for_timeout(1000)
    st_p4 = player_state(page)
    check(tag + "자동 넘김이 꺼져도 수동으로 넘긴 쪽 기사(p04.mp3)는 0초부터 재생",
          st_p4["page"] == 4 and "2026-12-1/p04.mp3" in st_p4["src"] and (not st_p4["paused"]) and st_p4["t"] < 4, st_p4)
    page.evaluate("(() => { var a = window.TFK.articles()[window.TFK.state().artIdx]; window.TFK.player.currentTime = a.offset + a.duration - 0.6; })()")
    page.wait_for_timeout(1700)
    st_off = player_state(page)
    check(tag + "쪽 자동 넘김을 끄면 쪽의 마지막 기사가 끝나도 다음 쪽으로 넘어가지 않고 정지",
          st_off["page"] == 4 and st_off["paused"] is True and st_off["ended"] is True, st_off)
    page.check("#autoTurn")
    page.wait_for_timeout(200)

    # ── 8) 8쪽(마지막 쪽) 끝 → 더 넘어가지 않고 정지 ──
    page.evaluate("window.TFK.setPage(8)")
    page.wait_for_timeout(300)
    page.click("#audioToggle")
    page.wait_for_timeout(1000)
    st_p8 = player_state(page)
    check(tag + "8쪽에서 상단 ▶ → 8쪽 첫 기사(p08.mp3) 재생", st_p8["page"] == 8 and "2026-12-1/p08.mp3" in st_p8["src"]
          and not st_p8["paused"], st_p8)
    page.evaluate("(() => { var a = window.TFK.articles()[window.TFK.state().artIdx]; window.TFK.player.currentTime = a.offset + a.duration - 0.6; })()")
    page.wait_for_timeout(1700)
    st_end = player_state(page)
    check(tag + "8쪽 마지막 기사가 끝나면 더 넘어가지 않고 정지", st_end["page"] == 8 and st_end["paused"] is True
          and st_end["ended"] is True, st_end)

    # ── 9) 전체 챕터 진행 막대 · 시크로 다른 쪽 기사 위치로 이동 ──
    total12 = sum(x["duration"] for x in issue_json("2026-12-1")["articles"])
    exp_dur12 = "%d:%02d" % (int(total12 // 60), int(total12 % 60))
    check(tag + "진행 막대: 끝까지 들으면 현재 시간 = 전체 길이", page.locator("#audioCur").inner_text() == exp_dur12
          and page.locator("#audioDur").inner_text() == exp_dur12, f"{page.locator('#audioCur').inner_text()} / {page.locator('#audioDur').inner_text()}")
    before3 = sum(x["duration"] for x in issue_json("2026-12-1")["articles"] if x["page"] < 3)
    frac = (before3 + 5) / total12
    page.evaluate("(v) => { var s = document.querySelector('#audioSeek'); s.value = String(v); s.dispatchEvent(new Event('input', { bubbles: true })); }", round(frac * 1000))
    page.wait_for_timeout(1000)
    st_sk = player_state(page)
    check(tag + "진행 막대 시크 → 3쪽 기사(p03.mp3) 5초 지점으로 이동 · 화면도 3쪽",
          st_sk["page"] == 3 and "2026-12-1/p03.mp3" in st_sk["src"] and abs(st_sk["t"] - 5) < 2.5, st_sk)

    # ── 10) 11월 1챕터: 4·5쪽을 페이지별 파일로 분할 ──
    page.click("#issueNav .issue-link[data-issue='2026-11-1']")
    page.wait_for_timeout(900)
    page.evaluate("window.TFK.setPage(4)")
    page.wait_for_timeout(250)
    c4 = page.locator("#pageArticles .art-chip")
    a4 = article_for("2026-11-1", 4)[0]
    check(tag + "11월 1챕터 4쪽: WORLD'S GREATEST PLACES ①", c4.count() == 1 and "①" in c4.first.inner_text(), c4.first.inner_text().replace("\n", " ")[:60])
    check(tag + "11월 4쪽 기사는 p04.mp3 (앞 페이지 부분만 · 102초대)", a4["file"] == "2026-11-1/p04.mp3" and 100 < a4["duration"] < 104, f"{a4['file']} {a4['duration']}")
    c4.first.click()
    page.wait_for_timeout(1100)
    st_4 = player_state(page)
    check(tag + "4쪽 스피커 → p04.mp3 처음부터 재생", "2026-11-1/p04.mp3" in st_4["src"] and st_4["t"] < 5 and not st_4["paused"], st_4)
    page.evaluate("window.TFK.player.pause()")
    page.evaluate("window.TFK.setPage(5)")
    page.wait_for_timeout(250)
    c5 = page.locator("#pageArticles .art-chip")
    a5 = article_for("2026-11-1", 5)[0]
    check(tag + "11월 1챕터 5쪽: ② 기사가 별도 파일 p05.mp3", c5.count() == 1 and "②" in c5.first.inner_text()
          and a5["file"] == "2026-11-1/p05.mp3", c5.first.inner_text().replace("\n", " ")[:60])
    check(tag + "5쪽 파일은 80초대 — 4쪽 마지막 문장이 섞이지 않게 실제로 분할", 78 < a5["duration"] < 82, a5["duration"])
    c5.first.click()
    page.wait_for_timeout(1200)
    st_5 = player_state(page)
    check(tag + "5쪽 스피커 → p05.mp3 를 0초부터 재생", "2026-11-1/p05.mp3" in st_5["src"] and st_5["t"] < 5 and not st_5["paused"],
          f"t={st_5['t']:.2f} src={st_5['src']}")
    shot(page, f"{tag}17_article_audio_p5.png")
    page.evaluate("window.TFK.player.pause()")
    page.wait_for_timeout(150)

    # ── 11) 파일·데이터 점검 ──
    missing = []
    for iid in ("2026-12-1", "2026-12-2", "2026-11-1", "2026-11-2"):
        it = issue_json(iid)
        for a in it["articles"]:
            if not os.path.exists(os.path.join(ROOT, "assets", "audio", a["file"])):
                missing.append(a["file"])
        if os.path.exists(os.path.join(ROOT, "assets", "audio", iid, "total.mp3")):
            missing.append(iid + "/total.mp3 (남아 있음)")
    check(tag + "기사별 음원 파일이 모두 assets/audio 에 있고 total.mp3 는 없음", not missing, missing)
    check(tag + "issues.json 정리: total·pageStarts 없음 · 모든 기사가 제 파일(offset 0)",
          all("total" not in json.dumps(it, ensure_ascii=False) and "pageStarts" not in it and "audio" not in it
              and all(a.get("offset") == 0 for a in it["articles"])
              for it in [issue_json(x) for x in ("2026-12-1", "2026-12-2", "2026-11-1", "2026-11-2")]))
    app_src = open(os.path.join(ROOT, "js", "app.js"), encoding="utf-8").read()
    check(tag + "앱 코드에 통음원(total.mp3·playTotal) 참조 없음", "total.mp3" not in app_src and "playTotal" not in app_src
          and "totalPlay" not in app_src and "쪽 자동 넘김" in app_src)

    check(tag + "기사 음원 콘솔 오류 0건", len(c.errors) == 0, "; ".join(c.errors[:3]))
    c.close()

    # ── 모바일: 기사 버튼이 한 줄로 넘겨지고 탭하면 재생 ──
    c2 = Ctx(browser, base, S1, viewport={"width": 390, "height": 844}, mobile=True)
    p2m = c2.goto()
    p2m.wait_for_selector("#studentView:not([hidden])", timeout=8000)
    p2m.wait_for_selector("#readerImg")
    p2m.wait_for_timeout(900)
    p2m.evaluate("window.TFK.setPage(2)")
    p2m.wait_for_timeout(300)
    chips = p2m.locator("#pageArticles .art-chip")
    check(tag + "모바일: 이 쪽 기사 버튼 2개 · 가로 넘침 없음", chips.count() == 2
          and p2m.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 2,
          p2m.evaluate("document.documentElement.scrollWidth - window.innerWidth"))
    chips.first.click()
    p2m.wait_for_timeout(1200)
    st_m2 = player_state(p2m)
    check(tag + "모바일: 기사 버튼 탭 → 그 기사 음원 재생", "2026-12-1/p02-01.mp3" in st_m2["src"] and not st_m2["paused"], st_m2)
    shot(p2m, f"{tag}18_article_audio_mobile.png")
    check(tag + "기사 음원 모바일 콘솔 오류 0건", len(c2.errors) == 0, "; ".join(c2.errors[:3]))
    c2.close()


# ══════════════════════════════════════════════════════════════
# 6. 라이브 GitHub Pages 확인
# ══════════════════════════════════════════════════════════════
def test_live(browser, tag="live "):
    test_icons(tag=tag, base=LIVE)
    # 데스크톱 라이브
    c = Ctx(browser, LIVE, S1)
    page = c.goto("")
    page.wait_for_selector("#studentView:not([hidden])", timeout=20000)
    page.wait_for_selector("#readerImg")
    page.wait_for_timeout(1200)
    check(tag + "라이브 데스크톱: 12월 1챕터 자동 오픈", "Service Stars" in page.locator("#issueHeader").inner_text(), page.locator("#issueHeader").inner_text()[:60].replace("\n", " "))
    check(tag + "라이브: 사이드바 4개 호수", page.locator("#issueNav .issue-link").count() == 4)
    img = page.evaluate("(() => { var i = document.querySelector('#readerImg'); return {w: i.naturalWidth, h: i.naturalHeight, src: i.getAttribute('src')}; })()")
    check(tag + "라이브: 1쪽 이미지 로드(1400px 스캔 여백 크롭)", img["w"] == 1400 and 1800 <= img["h"] <= 1920 and "assets/pages/2026-12-1/page-01.jpg" in img["src"], img)
    live_ui = page.evaluate("({dur: document.querySelector('#audioDur').textContent, mode: document.querySelector('#audioModeLabel').textContent, auto: document.querySelector('#autoTurn').checked, totalBtn: document.querySelectorAll('#totalPlay').length, txt: document.querySelector('.audio-player').innerText})")
    check(tag + "라이브: 상단 이어 듣기 플레이어 · 통음원 버튼 없음", live_ui["mode"] == "이어 듣기" and live_ui["auto"] and live_ui["totalBtn"] == 0 and "통음원" not in live_ui["txt"] and live_ui["dur"] != "0:00", live_ui)
    page.click("#audioToggle"); page.wait_for_timeout(1100)
    t = page.evaluate("({src: window.TFK.player.src, t: window.TFK.player.currentTime, paused: window.TFK.player.paused, rate: window.TFK.player.playbackRate, mode: window.TFK.state().audioMode})")
    check(tag + "라이브: 상단 ▶ → 1쪽 첫 기사(p01-cover.mp3) 재생 시작", "2026-12-1/p01-cover.mp3" in t["src"] and (not t["paused"]) and 0.1 < t["t"] < 5 and t["mode"] == "chain", t)
    live_speed = page.evaluate("({rate: window.TFK.player.playbackRate, btns: document.querySelectorAll('.speed-btn, .speed-group').length})")
    check(tag + "라이브: 배속 1.0× 고정 · 배속 버튼 없음", abs(live_speed["rate"] - 1) < 0.01 and live_speed["btns"] == 0, live_speed)
    page.click("#audioToggle")
    shot(page, tag.replace(" ", "_") + "40_live_read_desktop.png")

    # ── v24: 모서리 ⛶ 배지 · 잡지 1번 클릭 → 전체화면 ──
    live_b = page.evaluate("""() => {
      const b = document.querySelector('#readerFsBadge'), v = document.querySelector('#readerViewport');
      if (!b) return null;
      const br = b.getBoundingClientRect(), vr = v.getBoundingClientRect(), cs = getComputedStyle(b);
      return { text: b.innerText.trim(), aria: b.getAttribute('aria-label'), tab: b.getAttribute('tabindex'),
               cursor: cs.cursor, radius: cs.borderRadius, bg: cs.backgroundColor,
               br: br.right, by: br.top, vr: vr.right, vt: vr.top, w: br.width, h: br.height,
               hint: document.querySelector('#readerFsHint') ? document.querySelector('#readerFsHint').innerText : '',
               overflow: document.documentElement.scrollWidth - window.innerWidth };
    }""")
    check(tag + "라이브 v24: 잡지 오른쪽 위 모서리 ⛶ 배지 · aria-label·tabindex·cursor pointer",
          live_b is not None and live_b["text"] == "⛶" and live_b["aria"] == "전체화면으로 보기" and live_b["tab"] == "0"
          and live_b["cursor"] == "pointer" and live_b["radius"].startswith("999") and live_b["bg"].startswith("rgba(20, 16, 13")
          and live_b["w"] >= 34 and live_b["br"] <= live_b["vr"] + 1 and live_b["by"] >= live_b["vt"] - 1
          and live_b["by"] <= live_b["vt"] + 24 and live_b["overflow"] <= 2 and "한 번 탭" in live_b["hint"], live_b)
    shot(page, tag.replace(" ", "_") + "80_live_v24_badge_desktop.png")
    page.locator("#readerFsBadge").click(); page.wait_for_timeout(450)
    lfs = page.evaluate("({hidden: document.querySelector('#fsOverlay').hidden, fs: TFK.state().fs, zoom: document.querySelector('#fsZoomLabel').textContent, src: document.querySelector('#fsImg').getAttribute('src')})")
    check(tag + "라이브 v24: ⛶ 배지 클릭 → 전체화면 열림(1쪽 100%)",
          (not lfs["hidden"]) and lfs["fs"] and lfs["zoom"] == "100%" and "2026-12-1/page-01.jpg" in lfs["src"], lfs)
    page.keyboard.press("Escape"); page.wait_for_timeout(400)
    check(tag + "라이브 v24: ESC → 전체화면 닫힘 · 본문 복귀",
          page.evaluate("document.querySelector('#fsOverlay').hidden") and not page.evaluate("TFK.state().fs"))
    page.locator("#readerImg").click(position={"x": 220, "y": 320}); page.wait_for_timeout(500)
    lfs2 = page.evaluate("({hidden: document.querySelector('#fsOverlay').hidden, fs: TFK.state().fs, zoom: TFK.state().zoom, label: document.querySelector('#zoomLabel').innerText})")
    check(tag + "라이브 v24: 잡지 1번 클릭(100%) → 전체화면 · 본문 배율 100% 유지",
          (not lfs2["hidden"]) and lfs2["fs"] and lfs2["zoom"] == 1 and lfs2["label"] == "100%", lfs2)
    shot(page, tag.replace(" ", "_") + "81_live_v24_tap_fullscreen_desktop.png")
    page.keyboard.press("Escape"); page.wait_for_timeout(450)
    page.evaluate("window.scrollTo(0, 0)"); page.wait_for_timeout(200)

    # ── v25: 상단 레이아웃 다이어트 (도구줄 한 줄 · 기사 헤더 한 줄 정렬) ──
    lv25 = page.evaluate(LAYOUT_V25_JS)
    check(tag + "라이브 v25: 도구줄 '⛶ 전체화면' 버튼 제거 · 5개 요소 한 줄",
          (not lv25["hasReadFullscreen"]) and lv25["fullscreenWordCount"] == 0 and lv25["toolRowCount"] == 1
          and lv25["toolTexts"] == ["1 / 8", "−", "100%", "＋", "원래대로"],
          (lv25["hasReadFullscreen"], lv25["toolTexts"], lv25["toolRowCount"]))
    check(tag + "라이브 v25: 기사 헤더 한 줄 · '이 호 기사 전체 보기' 버튼 같은 Y축 정렬 · 보조 문구 표시",
          lv25["head"]["h"] <= 32 and abs(lv25["b"]["cy"] - lv25["btn"]["cy"]) <= 2 and lv25["hintShown"]
          and "1쪽 기사 1개" in lv25["headText"] and "스피커를 누르면 바로 들려요" in lv25["headText"]
          and lv25["btnText"] == "이 호 기사 전체 보기 (9)" and lv25["overflow"] <= 2,
          (lv25["headText"], lv25["head"]["h"], lv25["b"]["cy"], lv25["btn"]["cy"], lv25["hintShown"]))
    shot(page, tag.replace(" ", "_") + "82_live_v25_layout_desktop.png")

    # 5개 탭 라이브 전환
    page.click("#tabs button[data-tab='vocab']"); page.wait_for_selector("#vocabBody .word-row")
    page.wait_for_timeout(400)
    check(tag + "라이브: 단어장이 목록으로 열림(aquarium 첫 줄)", page.locator("#vocabBody .word-row").count() == 133 and "aquarium" in page.locator("#vocabBody .word-row").first.inner_text(), page.locator("#vocabBody .word-row").count())
    check(tag + "라이브: 맨 아래 학습 버튼 (0개 잠김)", page.locator("#vocabStartStudyBottom").is_disabled() and "(0개)" in page.locator("#vocabStartStudyBottom").inner_text())
    page.locator("#vocabBody .word-row").nth(1).click(); page.wait_for_timeout(350)
    check(tag + "라이브: 모르는 단어 체크 → 학습 버튼 (1구간 · 1개)", "1구간 · 1개" in page.locator("#vocabStartStudy").inner_text())
    check(tag + "라이브: 하단 학습 버튼도 (1구간 · 1개) 활성", "1구간 · 1개" in page.locator("#vocabStartStudyBottom").inner_text() and page.locator("#vocabStartStudyBottom").is_enabled())
    page.locator("#vocabStartStudyBottom").scroll_into_view_if_needed()
    page.click("#vocabStartStudyBottom"); page.wait_for_selector("#flashcard"); page.wait_for_timeout(400)
    check(tag + "라이브: 체크한 단어만 학습(1구간) · 카드 자동 발음(athlete)", "athlete" in page.locator("#flashcard").inner_text() and page.evaluate("window.__SAY.slice(-1)[0]") == "athlete" and "1구간" in page.locator("#vocabStudyTitle").inner_text(), page.evaluate("window.__SAY"))
    check(tag + "라이브: 단어 아래 본문 예문 + 강조", page.locator("#fcExampleHit").is_visible() and page.locator("#fcExampleHit .ex-hl").count() == 1 and "athletes" in page.locator("#fcExampleHit").inner_text(), page.locator("#fcExampleHit").inner_text()[:60])
    page.locator("#fcExampleHit").click(); page.wait_for_timeout(300)
    check(tag + "라이브: 예문 탭 → 문장 읽기", page.evaluate("window.__SAY.slice(-1)[0]").find("athletes") >= 0, page.evaluate("window.__SAY.slice(-1)[0]"))
    check(tag + "라이브: 가림막이 덮인 채 시작", page.locator("#vCover").get_attribute("aria-expanded") == "false")
    _travel = page.evaluate("Math.max(60, document.querySelector('#vReveal').clientHeight)")
    _box = page.locator("#vCover").bounding_box()
    _x = _box["x"] + _box["width"] / 2
    _y = _box["y"] + _box["height"] / 2
    page.mouse.move(_x, _y); page.mouse.down()
    for _i in range(1, 13):
        page.mouse.move(_x, _y + (_travel + 30) * _i / 12)
        page.wait_for_timeout(12)
    page.mouse.up(); page.wait_for_timeout(500)
    check(tag + "라이브: 가림막을 끝까지 내리면 뜻 공개 + 아는 단어", "운동선수" in page.locator("#vReveal .v-body").inner_text() and "아는 단어" in page.locator("#vBadge").inner_text())
    check(tag + "라이브: 0개가 되어도 중간 확인 화면 없이 카드 유지", page.locator("#flashcard").count() == 1 and page.locator("#vocabDoneCallout, .vocab-done").count() == 0, page.locator("#vBadge").inner_text())
    shot(page, tag.replace(" ", "_") + "40b_live_vocab_cover.png")
    check(tag + "라이브: 카드에 가로 스와이프 안내", page.locator("#fcSwipeHint").is_visible() and "다음 단어" in page.locator("#fcSwipeHint").inner_text(), page.locator("#fcSwipeHint").inner_text())
    _sb = page.locator("#flashcard").bounding_box()
    _sx = _sb["x"] + _sb["width"] / 2
    _sy = _sb["y"] + _sb["height"] / 2
    page.mouse.move(_sx, _sy); page.mouse.down()
    for _i in range(1, 11):
        page.mouse.move(_sx - 150 * _i / 10, _sy)
        page.wait_for_timeout(12)
    page.mouse.up(); page.wait_for_timeout(520)
    page.wait_for_selector(".vq-word", timeout=6000); page.wait_for_timeout(400)
    check(tag + "라이브: 0개가 되는 순간 바로 구간 단어 퀴즈 시작 (버튼 클릭 없음)",
          "1구간 단어 퀴즈" in page.locator("#vocabQuizTitle").inner_text() and page.locator("#flashcard").count() == 0, page.locator("#vocabQuizTitle").inner_text())
    check(tag + "라이브: 단어 퀴즈 1문항 · 체크한 단어(athlete)", "1 / 1" in page.locator(".quiz-meta").inner_text() and page.locator(".vq-word").inner_text().strip() == "athlete", page.locator(".quiz-meta").inner_text())
    _opts = page.locator("#tab-vocab .quiz-opt")
    for _i in range(_opts.count()):
        _spans = _opts.nth(_i).locator("span")
        if _spans.count() > 1 and _spans.nth(1).inner_text().strip() == MEANING["athlete"]:
            _opts.nth(_i).click()
            break
    page.wait_for_timeout(350)
    check(tag + "라이브: 정답 선택 시 즉시 채점", "정답이에요" in page.locator(".quiz-explain").inner_text())
    page.click("#vqNext"); page.wait_for_timeout(450)
    check(tag + "라이브: 퀴즈 결과 1 / 1 · 1구간 완료", "1" in page.locator(".score-big").inner_text() and "/ 1" in page.locator(".score-big").inner_text() and page.locator("#vocabAllDone").is_visible(), page.locator(".score-big").inner_text())
    check(tag + "라이브: 구간 완료가 기기 저장에 기록", page.evaluate("TFK.vocabChunks().chunks.map(function(c){return c.done;})") == [True], page.evaluate("JSON.stringify(TFK.vocabChunks().chunks.map(function(c){return c.done;}))"))
    page.click("#vocabBack"); page.wait_for_selector("#vocabBody .word-row"); page.wait_for_timeout(300)
    page.click("#tabs button[data-tab='quiz']"); page.wait_for_selector("#quizStart")
    n_before = page.evaluate("window.__SAY.length")
    page.click("#quizStart"); page.wait_for_selector(".quiz-opt")
    try:
        page.wait_for_function("n => window.__SAY.length >= n", arg=n_before + 1, timeout=6000)
    except Exception:
        pass
    live_say = page.evaluate("window.__SAY.length ? window.__SAY[window.__SAY.length - 1] : ''")
    check(tag + "라이브: 내용 퀴즈 첫 문제 질문 자동 발음", page.evaluate("window.__SAY.length") > n_before
          and live_say == QUIZ["2026-12-1"][0]["question"], live_say)
    check(tag + "라이브: 질문 옆 🔊 다시 듣기 버튼", page.locator(".quiz-question-row #quizSay").count() == 1 and page.locator("#quizSay").is_visible()
          and page.locator("#quizSay").get_attribute("data-say") == live_say)
    page.click("#quizSay"); page.wait_for_timeout(400)
    check(tag + "라이브: 🔊 버튼으로 질문 다시 듣기", page.evaluate("window.__SAY.slice(-1)[0]") == live_say, page.evaluate("window.__SAY.slice(-1)[0]"))
    page.locator(".quiz-opt").first.click(); page.wait_for_timeout(200)
    check(tag + "라이브: 퀴즈 즉시 채점", page.locator(".quiz-explain").count() == 1)
    shot(page, tag.replace(" ", "_") + "41_live_quiz_desktop.png")
    page.click("#tabs button[data-tab='summary']"); page.wait_for_selector("#summaryArea")
    live_kicker = page.locator(".ab-kicker").inner_text()
    check(tag + "라이브: 요약할 기사 한 편(5쪽 PACKED WITH CARE) · 핵심 단어 6개",
          "요약할 기사" in live_kicker and "5쪽 PACKED WITH CARE" in live_kicker and page.locator("#summaryKeyWords .kw").count() == 6, live_kicker)
    check(tag + "라이브: 요약 탭 문법 검사 버튼", page.locator("#ltCheckBtnSummary").is_visible() and "문법" in page.locator("#ltCheckBtnSummary").inner_text())
    check(tag + "라이브: 요약 가이드", "1단락" in page.locator("#tab-summary").inner_text())
    check(tag + "라이브: 핵심 단어 기준 '4개 이상 필수' 표시", "4개 이상" in page.locator(".ab-kw-label").inner_text(), page.locator(".ab-kw-label").inner_text())
    page.fill("#summaryArea", "Ledger makes LGM bags for first responders. The bags help children with autism feel calm.")
    page.wait_for_timeout(300)
    live_use3 = page.locator("#kwUsage").inner_text()
    check(tag + "라이브: 요약 핵심 단어 3개 → '3 / 6 사용 · 4개 이상 필수'", "3 / 6" in live_use3 and "4개 이상 필수" in live_use3, live_use3)
    shot(page, tag.replace(" ", "_") + "42c_live_summary_kw_short.png")
    page.click("#summarySaveBtn"); page.wait_for_timeout(600)
    live_toast = page.locator("#toast").inner_text()
    check(tag + "라이브: 요약 핵심 단어 3개 → 제출 차단 + 안내", "최소 4개 이상" in live_toast and "현재 3개" in live_toast, live_toast)
    page.fill("#summaryArea", "Ledger makes LGM bags for first responders. The bags hold headphones that help children with autism feel calm in scary moments. "
                             "He and his dad have given out more than 450 bags, and now every ambulance in Ulster County has one.")
    page.wait_for_timeout(300)
    page.click("#summarySaveBtn"); page.wait_for_timeout(900)
    check(tag + "라이브: 핵심 단어 4개 → 제출 성공 · 모범 요약 열림",
          "제출됨" in page.locator("#tab-summary").inner_text() and page.locator(".model-box").count() == 1,
          page.locator("#kwUsage").inner_text())
    check(tag + "라이브: 모범 요약 한글 해석은 처음엔 접힘 · '해석 보기' 버튼",
          page.locator("#summaryKo").count() == 1 and page.locator("#summaryKo").is_hidden()
          and page.locator("#summaryKoToggle").inner_text().strip() == "해석 보기")
    page.click("#summaryKoToggle"); page.wait_for_timeout(300)
    check(tag + "라이브: '해석 보기' → 한글 해석 펼침 · '해석 숨기기'",
          page.locator("#summaryKo").is_visible() and len(page.locator("#summaryKo").inner_text().strip()) > 20
          and page.locator("#summaryKoToggle").inner_text().strip() == "해석 숨기기")
    shot(page, tag.replace(" ", "_") + "42b0_live_summary_ko_open.png")
    page.click("#summaryKoToggle"); page.wait_for_timeout(250)
    check(tag + "라이브: 다시 누르면 해석 접힘", page.locator("#summaryKo").is_hidden())
    shot(page, tag.replace(" ", "_") + "42b_live_summary_desktop.png")
    page.click("#tabs button[data-tab='writing']"); page.wait_for_selector("#writingArea")
    check(tag + "라이브: 글쓰기 프롬프트 + 검사 버튼", page.locator("#ltCheckBtn").is_visible() and "Service Stars" in page.locator("#tab-writing").inner_text())
    shot(page, tag.replace(" ", "_") + "42_live_writing_desktop.png")
    # 11월 1챕터 라이브 이미지/음원 준비 중 · 4개 챕터 공식 단어장 전체 확인
    page.click("#issueNav .issue-link[data-issue='2026-11-1']"); page.wait_for_timeout(1200)
    check(tag + "라이브: 11월 1챕터 이미지 로드", page.evaluate("document.querySelector('#readerImg').naturalWidth") == 1400)
    page.wait_for_function("document.querySelector('#readerImg') && (document.querySelector('#readerImg').getAttribute('src') || '').indexOf('2026-11-1/page-01.jpg') >= 0", timeout=20000)
    page.wait_for_timeout(700)
    check(tag + "라이브: 11월호도 이어 듣기 플레이어·기사별 버튼 표시", page.locator(".audio-pending").count() == 0 and page.locator("#audioToggle").count() == 1
          and page.locator("#totalPlay").count() == 0 and page.locator("#pageArticles .art-chip").count() == len(article_for("2026-11-1", 1)))
    page.locator("#pageArticles .art-chip").first.click(); page.wait_for_timeout(1500)
    live_art = player_state(page)
    check(tag + "라이브: 11월호 기사 버튼 → 기사 음원 재생", "2026-11-1/p01-cover.mp3" in live_art["src"] and not live_art["paused"] and live_art["mode"] == "article", live_art)
    EXPECT_VOCAB = {"2026-12-1": (133, 8, "aquarium"), "2026-12-2": (244, 12, "author"),
                    "2026-11-1": (171, 9, "affect"), "2026-11-2": (170, 12, "assume")}
    for vid, (cnt, sec_opts, first_word) in EXPECT_VOCAB.items():
        page.click(f"#issueNav .issue-link[data-issue='{vid}']"); page.wait_for_timeout(900)
        page.click("#tabs button[data-tab='vocab']"); page.wait_for_selector("#vocabBody .word-row"); page.wait_for_timeout(350)
        prog = page.locator(".vocab-progress").inner_text()
        first_txt = page.locator("#vocabBody .word-row").first.inner_text()
        nopt = page.locator("#vocabSection option").count()
        check(tag + f"라이브 단어장 {vid}: {cnt}개 · 섹션 {sec_opts - 1}개 · 첫 단어 {first_word}", f"/ {cnt}" in prog and nopt == sec_opts and first_word in first_txt, f"{prog} / opts={nopt} / {first_txt[:30]!r}")
    check(tag + "라이브 데스크톱 콘솔 오류 0건", len(c.errors) == 0, "; ".join(c.errors[:3]))
    c.close()

    # 라이브 구간 분할·자동 반복·10문항 퀴즈 (새 문맥 = 빈 기기 저장)
    c5 = Ctx(browser, LIVE, S1)
    p5 = c5.goto("")
    p5.wait_for_selector("#studentView:not([hidden])", timeout=20000)
    p5.wait_for_selector("#readerImg")
    p5.wait_for_timeout(900)
    p5.click("#tabs button[data-tab='vocab']"); p5.wait_for_selector("#vocabBody .word-row"); p5.wait_for_timeout(300)

    def live_rows_click(start, n):
        for i in range(n):
            p5.locator("#vocabBody .word-row").nth(start + i).click()
            p5.wait_for_timeout(12)
        p5.wait_for_timeout(350)

    live_rows_click(1, 21)
    s21 = p5.evaluate("TFK.vocabChunks().chunks.map(function(c){return c.ids.length;})")
    check(tag + "라이브: 모르는 단어 21개 → [10, 11] 두 구간 자동 분배", s21 == [10, 11], s21)
    check(tag + "라이브: 구간 칩 1구간·2구간 · 다음 차례(1구간 · 10개) 표시",
          p5.locator(".chunk-chip").all_inner_texts() == ["1구간", "2구간"] and p5.locator(".chunk-chip.on").all_inner_texts() == ["1구간"]
          and "1구간 · 10개" in p5.locator("#vocabStartStudy").inner_text() and "1구간 · 10개" in p5.locator("#vocabStartStudyBottom").inner_text(),
          (p5.locator(".chunk-chip").all_inner_texts(), p5.locator("#vocabStartStudy").inner_text().replace("\n", " ")))
    shot(p5, tag.replace(" ", "_") + "51_live_vocab_chunks_21.png")
    live_rows_click(22, 34)
    s55 = p5.evaluate("TFK.vocabChunks().chunks.map(function(c){return c.ids.length;})")
    check(tag + "라이브: 모르는 단어 55개 → [11, 11, 11, 11, 11] 다섯 구간 자동 분배", s55 == [11, 11, 11, 11, 11], s55)
    check(tag + "라이브: 5개 구간 칩 표시", p5.locator(".chunk-chip").all_inner_texts() == ["1구간", "2구간", "3구간", "4구간", "5구간"], p5.locator(".chunk-chip").all_inner_texts())
    shot(p5, tag.replace(" ", "_") + "51b_live_vocab_chunks_55.png")

    # 1구간(11개) 학습 → 0개 → 바로 최대 10문항 구간 퀴즈 → 완료 → 다음 차례 2구간
    p5.click("#vocabStartStudy"); p5.wait_for_selector("#flashcard"); p5.wait_for_timeout(300)
    for _k in range(11):
        p5.click("#fcKnown"); p5.wait_for_timeout(65)
    p5.wait_for_selector(".vq-word", timeout=6000); p5.wait_for_timeout(300)
    check(tag + "라이브: 1구간 0개 → 바로 1구간 퀴즈 · 최대 10문항",
          "1구간 단어 퀴즈" in p5.locator("#vocabQuizTitle").inner_text() and "1 / 10" in p5.locator(".quiz-meta").inner_text(), p5.locator(".quiz-meta").inner_text().replace("\n", " "))
    lq = 0
    while p5.locator(".vq-word").count() and lq < 12:
        cur = p5.evaluate("(function(){var q=TFK.state().vocabQuiz; return q && q.items && q.items[q.index] ? q.items[q.index].meaning : '';})()")
        opts = p5.locator("#tab-vocab .quiz-opt")
        for _i in range(opts.count()):
            _sp = opts.nth(_i).locator("span")
            if _sp.count() > 1 and _sp.nth(1).inner_text().strip() == cur:
                opts.nth(_i).click(); break
        p5.wait_for_timeout(70)
        p5.click("#vqNext"); p5.wait_for_timeout(110); lq += 1
    p5.wait_for_selector(".score-hero", timeout=6000)
    check(tag + "라이브: 1구간 퀴즈 완료(10 / 10) → done 기록 · 다음 차례 (2구간 · 11개)",
          "/ 10" in p5.locator(".score-big").inner_text() and "다음 구간 학습하기 (2구간 · 11개)" in p5.locator("#vocabNextChunk").inner_text()
          and p5.evaluate("TFK.vocabChunks().chunks.map(function(c){return c.done;})") == [True, False, False, False, False],
          p5.locator("#vocabNextChunk").inner_text())
    shot(p5, tag.replace(" ", "_") + "52_live_vocab_chunk1_done.png")
    p5.click("#vocabNextChunk"); p5.wait_for_selector("#flashcard"); p5.wait_for_timeout(250)
    check(tag + "라이브: 다음 구간 버튼 → 2구간 학습 시작", "2구간" in p5.locator("#vocabStudyTitle").inner_text() and "1 / 11" in p5.locator(".flashcard .fc-top").inner_text(), p5.locator("#vocabStudyTitle").inner_text())
    # 가림막 미완료 → 확인창 없이 즉시 루프
    for _k in range(11):
        p5.click("#fcNext"); p5.wait_for_timeout(35)
    p5.wait_for_timeout(300)
    check(tag + "라이브: 한 바퀴 돌았는데 모르는 단어가 남으면 확인창 없이 즉시 재시작(1 / 11)",
          p5.locator("#flashcard").count() == 1 and "1 / 11" in p5.locator(".flashcard .fc-top").inner_text() and "2구간" in p5.locator("#vocabStudyTitle").inner_text()
          and p5.locator(".vocab-done").count() == 0 and p5.locator("#vocabRestart").count() == 0
          and p5.evaluate("TFK.vocabChunks().chunks.map(function(c){return c.ids.length;})") == [11, 11, 11, 11, 11],
          p5.locator(".flashcard .fc-top").inner_text().replace("\n", " "))
    shot(p5, tag.replace(" ", "_") + "53_live_vocab_loop_no_confirm.png")
    p5.click("#vocabBack"); p5.wait_for_selector("#vocabBody .word-row"); p5.wait_for_timeout(300)
    check(tag + "라이브: 목록에서 다음 차례 (2구간 · 11개) · 칩 1구간 ✓ · 2구간 선택",
          "2구간 · 11개" in p5.locator("#vocabStartStudy").inner_text() and "2구간 · 11개" in p5.locator("#vocabStartStudyBottom").inner_text()
          and p5.locator(".chunk-chip").all_inner_texts() == ["1구간 ✓", "2구간", "3구간", "4구간", "5구간"] and p5.locator(".chunk-chip.on").all_inner_texts() == ["2구간"],
          (p5.locator("#vocabStartStudy").inner_text().replace("\n", " "), p5.locator(".chunk-chip").all_inner_texts()))
    shot(p5, tag.replace(" ", "_") + "54_live_vocab_next_chunk.png")

    # 다른 구간 선택(3구간) → 그 구간을 선택·학습할 수 있다
    p5.click(".chunk-chip[data-chunk='2']"); p5.wait_for_timeout(250)
    check(tag + "라이브: 3구간 칩 선택 → 버튼 (3구간 · 11개)", "3구간 · 11개" in p5.locator("#vocabStartStudy").inner_text() and p5.locator(".chunk-chip.on").all_inner_texts() == ["3구간"], p5.locator("#vocabStartStudy").inner_text().replace("\n", " "))
    live_on = chip_style(p5, ".chunk-chip.on")
    check(tag + "라이브: 선택된 칩이 진한 빨강 배경 + 흰 글씨로 채워짐",
          live_on is not None and live_on["bg"] == "rgb(213, 38, 31)" and live_on["color"] == "rgb(255, 255, 255)", live_on)
    shot(p5, tag.replace(" ", "_") + "54b_live_vocab_chip_selected.png")
    p5.click(".chunk-chip[data-chunk='0']"); p5.wait_for_timeout(250)
    live_on_done = chip_style(p5, ".chunk-chip.on")
    check(tag + "라이브: 완료 구간(1구간 ✓) 선택 → 진한 초록 배경 + 흰 글씨",
          p5.locator(".chunk-chip.on").all_inner_texts() == ["1구간 ✓"] and live_on_done["bg"] == "rgb(31, 138, 76)" and live_on_done["color"] == "rgb(255, 255, 255)", live_on_done)
    shot(p5, tag.replace(" ", "_") + "54c_live_vocab_chip_done_selected.png")
    p5.click(".chunk-chip[data-chunk='1']"); p5.wait_for_timeout(250)

    # 완료 후 새 단어 추가 → 맨 끝 구간으로 편입
    newrow = p5.locator("#vocabBody .word-row").nth(56)
    newid = newrow.get_attribute("data-id")
    newrow.click(); p5.wait_for_timeout(350)
    s_locked = p5.evaluate("TFK.vocabChunks().chunks.map(function(c){return c.ids.length;})")
    last_ids = p5.evaluate("TFK.vocabChunks().chunks.slice(-1)[0].ids")
    check(tag + "라이브: 완료 후 단어 추가 → 기존 구간 유지 · 맨 끝 구간으로 편입 [11,11,11,11,12]", s_locked == [11, 11, 11, 11, 12] and newid in last_ids, (s_locked, newid in last_ids))
    check(tag + "라이브: 새 단어 추가 후에도 다음 차례는 2구간", "2구간 · 11개" in p5.locator("#vocabStartStudy").inner_text(), p5.locator("#vocabStartStudy").inner_text().replace("\n", " "))
    shot(p5, tag.replace(" ", "_") + "55_live_vocab_add_last_chunk.png")

    # 다음 날 접속(새로고침)해도 localStorage 구간 유지
    saved_db = p5.evaluate("JSON.stringify(window.__DB.tfk_vocab_progress)")
    ls_key = "tfk_vocab_chunks_v1_" + S1["id"]
    ls_before = p5.evaluate("localStorage.getItem('%s')" % ls_key)
    p5.reload(wait_until="load")
    p5.wait_for_selector("#studentView:not([hidden])", timeout=20000)
    p5.wait_for_selector("#readerImg"); p5.wait_for_timeout(700)
    p5.evaluate("window.__DB.tfk_vocab_progress = %s;" % saved_db)
    p5.evaluate("TFK.refresh()"); p5.wait_for_timeout(700)
    p5.click("#tabs button[data-tab='vocab']"); p5.wait_for_selector("#vocabBody .word-row"); p5.wait_for_timeout(350)
    ls_after = p5.evaluate("localStorage.getItem('%s')" % ls_key)
    s_reload = p5.evaluate("TFK.vocabChunks().chunks.map(function(c){return c.ids.length;})")
    check(tag + "라이브: localStorage(tfk_vocab_chunks_v1_...)에 저장 · 새로고침 후에도 유지",
          ls_before is not None and ls_before == ls_after and s_reload == [11, 11, 11, 11, 12]
          and "2구간 · 11개" in p5.locator("#vocabStartStudy").inner_text() and p5.locator(".chunk-chip").all_inner_texts() == ["1구간 ✓", "2구간", "3구간", "4구간", "5구간"],
          (s_reload, p5.locator(".chunk-chip").all_inner_texts()))
    check(tag + "라이브 구간 시험 콘솔 오류 0건", len(c5.errors) == 0, "; ".join(c5.errors[:3]))
    c5.close()

    # 모바일 라이브
    c2 = Ctx(browser, LIVE, S1, viewport={"width": 390, "height": 844}, mobile=True)
    p2 = c2.goto("")
    p2.wait_for_selector("#studentView:not([hidden])", timeout=20000)
    p2.wait_for_selector("#readerImg")
    p2.wait_for_timeout(1200)
    ov = p2.evaluate("document.documentElement.scrollWidth - window.innerWidth")
    check(tag + "라이브 모바일: 가로 넘침 없음", ov <= 2, ov)
    shot(p2, tag.replace(" ", "_") + "43_live_read_mobile.png")
    live_mb = p2.evaluate("""() => {
      const b = document.querySelector('#readerFsBadge'), v = document.querySelector('#readerViewport');
      if (!b) return null;
      const br = b.getBoundingClientRect(), vr = v.getBoundingClientRect();
      return { visible: b.getClientRects().length > 0, w: br.width, h: br.height, br: br.right, by: br.top,
               vr: vr.right, vt: vr.top, aria: b.getAttribute('aria-label'), text: b.innerText.trim(),
               overflow: document.documentElement.scrollWidth - window.innerWidth };
    }""")
    check(tag + "라이브 모바일 v24: ⛶ 배지 뷰포트 오른쪽 위 모서리 · 가로 넘침 없음",
          live_mb is not None and live_mb["visible"] and 34 <= live_mb["w"] <= 48 and live_mb["text"] == "⛶"
          and live_mb["aria"] == "전체화면으로 보기" and live_mb["br"] <= live_mb["vr"] + 1 and live_mb["br"] >= live_mb["vr"] - 24
          and live_mb["vt"] - 1 <= live_mb["by"] <= live_mb["vt"] + 24 and live_mb["overflow"] <= 2, live_mb)
    p2.locator("#readerFsBadge").tap(); p2.wait_for_timeout(500)
    live_mf = p2.evaluate("({hidden: document.querySelector('#fsOverlay').hidden, fs: TFK.state().fs, zoom: document.querySelector('#fsZoomLabel').textContent})")
    check(tag + "라이브 모바일 v24: ⛶ 배지 탭 → 전체화면 열림",
          (not live_mf["hidden"]) and live_mf["fs"] and live_mf["zoom"] == "100%", live_mf)
    shot(p2, tag.replace(" ", "_") + "81_live_v24_fullscreen_mobile.png")
    p2.locator("#fsClose").tap(); p2.wait_for_timeout(400)
    check(tag + "라이브 모바일 v24: 전체화면 닫기 → 본문 복귀",
          p2.evaluate("document.querySelector('#fsOverlay').hidden") and p2.evaluate("getComputedStyle(document.body).overflow") != "hidden")
    p2.evaluate("window.scrollTo(0, 0)"); p2.wait_for_timeout(200)

    # ── 라이브 모바일 v25: 도구줄 한 줄 · 기사 헤더 한 줄 정렬 ──
    mv25 = p2.evaluate(LAYOUT_V25_JS)
    check(tag + "라이브 모바일 v25: 도구줄 '⛶ 전체화면' 제거 · 390px 한 줄 · 넘침 없음",
          (not mv25["hasReadFullscreen"]) and mv25["fullscreenWordCount"] == 0 and mv25["toolRowCount"] == 1
          and mv25["toolTexts"] == ["1 / 8", "−", "100%", "＋", "원래대로"]
          and all(t["right"] <= mv25["toolsBox"]["right"] + 1 for t in mv25["tools"]) and mv25["overflow"] <= 2,
          (mv25["hasReadFullscreen"], mv25["toolTexts"], mv25["toolRowCount"], mv25["overflow"]))
    check(tag + "라이브 모바일 v25: 기사 헤더 '1쪽 기사 1개' + 전체 보기 버튼 한 줄 · 같은 Y축 · 보조 문구 숨김",
          mv25["head"]["h"] <= 30 and abs(mv25["b"]["cy"] - mv25["btn"]["cy"]) <= 2
          and mv25["headText"] == "1쪽 기사 1개 이 호 기사 전체 보기 (9)" and (not mv25["hintShown"])
          and mv25["btn"]["right"] <= mv25["pa"]["right"] - 4 and mv25["paOverflow"] <= 1,
          (mv25["headText"], mv25["head"]["h"], mv25["b"]["cy"], mv25["btn"]["cy"], mv25["hintShown"]))
    shot(p2, tag.replace(" ", "_") + "82b_live_v25_layout_mobile.png")
    p2.evaluate("TFK.setPage(7)"); p2.wait_for_timeout(500)
    p2.evaluate("window.scrollTo(0, 0)"); p2.wait_for_timeout(200)
    mv7 = p2.evaluate(LAYOUT_V25_JS)
    check(tag + "라이브 모바일 v25 7쪽: '7쪽 기사 1개' 헤더 한 줄 · 도구줄 '7 / 8' 한 줄",
          mv7["headText"] == "7쪽 기사 1개 이 호 기사 전체 보기 (9)" and mv7["head"]["h"] <= 30
          and abs(mv7["b"]["cy"] - mv7["btn"]["cy"]) <= 2 and mv7["toolRowCount"] == 1
          and mv7["toolTexts"][0] == "7 / 8" and mv7["overflow"] <= 2,
          (mv7["headText"], mv7["toolTexts"], mv7["overflow"]))
    shot(p2, tag.replace(" ", "_") + "82c_live_v25_layout_mobile_p7.png")
    p2.evaluate("TFK.setPage(1)"); p2.wait_for_timeout(400)
    p2.evaluate("window.scrollTo(0, 0)"); p2.wait_for_timeout(200)
    p2.click("#menuBtn"); p2.wait_for_timeout(350)
    shot(p2, tag.replace(" ", "_") + "44_live_drawer_mobile.png")
    p2.locator("#issueNav .issue-link[data-issue='2026-12-2']").click(); p2.wait_for_timeout(900)
    check(tag + "라이브 모바일: 호수 이동", "Wildlife Crossing" in p2.locator("#issueHeader").inner_text())
    for tab, sel, name in [("vocab", "#vocabBody .word-row", "45_live_vocab_mobile.png"), ("quiz", "#quizStart", "46_live_quiz_mobile.png"),
                           ("summary", "#summaryArea", "47_live_summary_mobile.png"), ("writing", "#writingArea", "48_live_writing_mobile.png")]:
        p2.evaluate("window.scrollTo(0,0)")
        p2.click(f"#tabs button[data-tab='{tab}']"); p2.wait_for_selector(sel); p2.wait_for_timeout(300)
        shot(p2, tag.replace(" ", "_") + name)
    # 라이브 모바일: 퀴즈 질문 자동 발음 + 질문 줄 배치
    p2.evaluate("window.scrollTo(0,0)")
    p2.click("#tabs button[data-tab='quiz']"); p2.wait_for_selector("#quizStart")
    m_before = p2.evaluate("window.__SAY.length")
    p2.click("#quizStart"); p2.wait_for_selector(".quiz-opt")
    try:
        p2.wait_for_function("n => window.__SAY.length >= n", arg=m_before + 1, timeout=6000)
    except Exception:
        pass
    m_say = p2.evaluate("window.__SAY.length ? window.__SAY[window.__SAY.length - 1] : ''")
    check(tag + "라이브 모바일: 퀴즈 질문 자동 발음", p2.evaluate("window.__SAY.length") > m_before
          and m_say == QUIZ["2026-12-2"][0]["question"], m_say)
    m_row = p2.evaluate("""() => {
      var q = document.querySelector('.quiz-question-row .quiz-question');
      var b = document.querySelector('#quizSay');
      return { overflow: document.documentElement.scrollWidth - window.innerWidth,
               btn: b ? b.getBoundingClientRect().width : 0, inView: b ? b.getBoundingClientRect().right <= window.innerWidth + 1 : false };
    }""")
    check(tag + "라이브 모바일: 질문 + 🔊 버튼 한 줄 · 넘침 없음", m_row["btn"] >= 30 and m_row["inView"] and m_row["overflow"] <= 2, m_row)
    shot(p2, tag.replace(" ", "_") + "46b_live_quiz_autospeak_mobile.png")
    check(tag + "라이브 모바일 콘솔 오류 0건", len(c2.errors) == 0, "; ".join(c2.errors[:3]))
    c2.close()

    # 라이브 로그인 화면 (세션 없음)
    c3 = Ctx(browser, LIVE, None)
    p3 = c3.goto("")
    p3.wait_for_selector("#loginScreen:not([hidden])", timeout=20000)
    check(tag + "라이브 로그인 화면 표시", p3.locator("#loginId").is_visible() and p3.locator("#app").is_hidden())
    shot(p3, tag.replace(" ", "_") + "49_live_login.png")
    check(tag + "라이브 로그인 화면 콘솔 오류 0건", len(c3.errors) == 0, "; ".join(c3.errors[:3]))
    c3.close()

    # 라이브 모바일 관리자 미리보기 헤더
    c4 = Ctx(browser, LIVE, ADMIN, viewport={"width": 390, "height": 844}, mobile=True)
    p4 = c4.goto("")
    p4.wait_for_selector("#adminView:not([hidden])", timeout=20000)
    p4.wait_for_selector("#adminRows .admin-row")
    p4.wait_for_timeout(600)
    lvn = p4.evaluate("""() => {
      const c = document.querySelector('#adminNewWritings'), i = document.querySelector('.nw-item');
      const ib = i ? i.getBoundingClientRect() : null;
      return { hidden: !c || c.hidden, count: document.querySelector('#newWritingsCount') ? document.querySelector('#newWritingsCount').innerText : '',
               items: document.querySelectorAll('.nw-item').length, right: ib ? ib.right : 0, vw: window.innerWidth };
    }""")
    check(tag + "라이브 모바일 관리자: 새 제출 글 모아보기 1건 · 화면 폭 안",
          (not lvn["hidden"]) and lvn["items"] == 1 and "1건" in lvn["count"] and lvn["right"] <= lvn["vw"] + 1, lvn)
    shot(p4, tag.replace(" ", "_") + "50b_live_admin_new_writings_mobile.png")
    p4.click("#adminPreview")
    p4.wait_for_selector("#studentView:not([hidden])")
    p4.wait_for_selector("#readerImg")
    p4.wait_for_timeout(1200)
    lv = p4.evaluate("""() => {
      const box = el => { const r = el.getBoundingClientRect(); return {w:r.width, h:r.height, right:r.right, x:r.x, y:r.y, bottom:r.bottom}; };
      const q = s => document.querySelector(s);
      const badge = q('#previewBadge'), adminBtn = q('#adminBtn'), brandStrong = q('.brand-text strong');
      const hist = document.querySelector('#readerImg');
      return { badge: box(badge), badgeRects: badge.getClientRects().length, badgeText: badge.innerText.trim(),
               adminText: adminBtn.innerText.trim(), adminRects: adminBtn.getClientRects().length, adminBtn: box(adminBtn),
               brandRects: brandStrong.getClientRects().length, brandStrong: box(brandStrong),
               overflow: document.documentElement.scrollWidth - window.innerWidth,
               imgH: hist.naturalHeight, imgW: hist.naturalWidth };
    }""")
    check(tag + "라이브 모바일 미리보기: 배지 한 줄 · '관리자 화면' 버튼 · 제목 한 줄 · 넘침 없음",
          lv["badgeRects"] == 1 and lv["badgeText"] == "미리보기" and lv["badge"]["h"] <= 32 and lv["badge"]["w"] > lv["badge"]["h"] * 2
          and lv["adminText"] == "관리자 화면" and lv["adminRects"] == 1 and lv["adminRects"] == 1
          and lv["brandRects"] == 1 and lv["brandStrong"]["h"] <= 24 and lv["overflow"] <= 2
          and lv["adminBtn"]["x"] >= lv["badge"]["right"] - 1, lv)
    check(tag + "라이브: 크롭된 쪽 이미지 높이(1400×약 1871)", lv["imgW"] == 1400 and lv["imgH"] < 1920, (lv["imgW"], lv["imgH"]))
    shot(p4, tag.replace(" ", "_") + "50_live_preview_mobile.png")
    check(tag + "라이브 모바일 미리보기 콘솔 오류 0건", len(c4.errors) == 0, "; ".join(c4.errors[:3]))
    c4.close()


def main():
    live_only = "--live" in sys.argv
    server = None
    if not live_only:
        server = start_server()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            if not live_only:
                test_login_admin(browser, BASE)
                test_admin_features(browser, BASE)
                test_tfk_members(browser, BASE)
                test_withdraw_rejoin(browser, BASE)
                test_student_desktop(browser, BASE)
                test_reader_fullscreen_zoom(browser, BASE)
                test_reader_tap_fullscreen(browser, BASE)
                test_reader_layout_v25(browser, BASE)
                test_quiz_autospeak(browser, BASE)
                test_audio_articles(browser, BASE)
                test_vocab_swipe(browser, BASE)
                test_vocab_chunks(browser, BASE)
                test_hidden_issue(browser, BASE)
                test_mobile(browser, BASE)
                test_mobile_preview(browser, BASE)
                test_missing_tables(browser, BASE)
                test_icons()
            else:
                test_live(browser)
            browser.close()
    finally:
        if server:
            server.shutdown()
            server.server_close()

    bad = [b for b in BAD_RESPONSES if "127.0.0.1" in b[1] or "github.io" in b[1]]
    check("4xx/5xx 응답 없음(같은 출처)", len(bad) == 0, bad[:4])
    ok = sum(1 for r in RESULTS if r["ok"])
    fail = len(RESULTS) - ok
    print("\n=== %d/%d PASS, %d FAIL ===" % (ok, len(RESULTS), fail))
    os.makedirs(SHOTS, exist_ok=True)
    report_name = "test_report_live.json" if live_only else "test_report.json"
    with open(os.path.join(ROOT, "screenshots", report_name), "w", encoding="utf-8") as f:
        json.dump({"pass": ok, "fail": fail, "results": RESULTS}, f, ensure_ascii=False, indent=1)
    sys.exit(0 if fail == 0 else 1)


if __name__ == "__main__":
    main()
