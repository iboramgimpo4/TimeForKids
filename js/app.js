/* ============================================================
   Time for Kids 학습 앱 · 메인 스크립트
   - 로그인: 기존 단어장·말하기 영어 67과 같은 Supabase Auth
     아이디/비밀번호 ({아이디}@student.local)
   - 저장: Supabase tfk_ 테이블 (setup_tfk_tables.sql)
     서버 테이블이 아직 없으면 이 기기(localStorage)에 저장하고 안내한다.
   - 관리자: 학생 계정 만들기, 호수 공개/숨김, 제출물 조회·첨삭
   ============================================================ */
(function () {
  'use strict';

  /* ── 작은 도우미 ─────────────────────────────────────── */
  var $ = function (sel, root) { return (root || document).querySelector(sel); };
  var $$ = function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function fmtWhen(ts) {
    if (!ts) return '-';
    var d = new Date(ts);
    if (isNaN(d.getTime())) return '-';
    return d.toLocaleString('ko-KR', { month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit' });
  }
  function fmtClock(sec) {
    if (!isFinite(sec) || sec < 0) sec = 0;
    var m = Math.floor(sec / 60), s = Math.floor(sec % 60);
    return m + ':' + (s < 10 ? '0' : '') + s;
  }
  function countWords(t) {
    var m = String(t || '').trim().match(/[A-Za-z0-9'’-]+/g);
    return m ? m.length : 0;
  }
  function shuffle(arr) {
    var a = arr.slice();
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  }
  function trimSlash(p) { return String(p || '').replace(/\/+$/, ''); }
  function posKo(pos) {
    return ({ noun: '명사', verb: '동사', adjective: '형용사', adverb: '부사', idiom: '관용구', phrase: '구', pronoun: '대명사' })[pos] || pos || '';
  }

  var toastTimer = null;
  function toast(msg, kind) {
    var el = $('#toast');
    if (!el) return;
    el.textContent = msg;
    el.className = 'toast' + (kind ? ' ' + kind : '');
    el.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.hidden = true; }, 2800);
  }

  /* ── 설정 · Supabase ─────────────────────────────────── */
  var cfg = window.TFK_CONFIG || {};
  var sbCfg = cfg.supabase || {};
  var client = null;
  function sb() {
    if (!sbCfg.enabled) return null;
    if (client) return client;
    if (!window.supabase || !window.supabase.createClient) return null;
    try { client = window.supabase.createClient(sbCfg.url, sbCfg.key); } catch (e) { client = null; }
    return client;
  }
  function isMissingTableErr(err) {
    if (!err) return false;
    var m = String(err.message || '');
    return err.code === '42P01' || err.code === 'PGRST205' || /does not exist|schema cache|Could not find the table/i.test(m);
  }

  /* ── 이 기기 저장(localStorage) — 서버 테이블이 없을 때의 안전망 ── */
  var LS_BASE = 'tfk_local_v1';
  function localKey() { return LS_BASE + '_' + (ME && ME.id ? ME.id : 'anon'); }
  function localRead() {
    try {
      var raw = localStorage.getItem(localKey());
      var d = raw ? JSON.parse(raw) : null;
      if (!d || typeof d !== 'object') d = {};
      if (!d.quiz) d.quiz = {};
      if (!d.summaries) d.summaries = {};
      if (!d.writings) d.writings = {};
      if (!d.vocab) d.vocab = {};
      return d;
    } catch (e) { return { quiz: {}, summaries: {}, writings: {}, vocab: {} }; }
  }
  function localWrite(d) {
    try { localStorage.setItem(localKey(), JSON.stringify(d)); } catch (e) { /* 저장 공간 부족 등은 조용히 넘어감 */ }
  }
  var localNoticeShown = false;
  function noteLocalSave() {
    if (localNoticeShown) return;
    localNoticeShown = true;
    toast('선생님 설정 전이라 이 기기에만 저장돼요.', '');
  }

  /* ── 상태 ────────────────────────────────────────────── */
  var ME = null;
  var State = {
    preview: false,
    issues: [],             // 최신순 평탄 목록
    tree: [],               // [{year, months:[{month,label,issues:[]}]}]
    visible: {},            // issue_id -> bool (없으면 공개)
    currentId: null,
    tab: 'read',
    chapterData: {},        // id -> {vocab, quiz, summary, writing}
    myData: {},             // id -> {attempts, summary, writing, vocab}
    drafts: { summary: {}, writing: {} },
    quiz: null,             // 현재 챕터 퀴즈 세션
    page: 1, zoom: 1, fs: false, fsZoom: 1, fsPushed: false, fsScrollY: 0,
    audioUrl: null,
    audioSrcAbs: null, audioMode: null, artIdx: null, autoTurn: true, artEnded: false, showAllArticles: false,
    vocabMode: 'list', vocabFilter: 'all', vocabSection: 'all', vocabIndex: 0, vocabFlipped: false,
    vocabSpeakNext: false, vocabStudyDone: 0, vocabQueue: [], vocabFocus: [], vocabQuiz: null,
    vocabChunk: null, vocabChunkSel: null,
    lt: {                   // 탭별 문법 검사 상태(내용 요약 · 자기 글쓰기)
      summary: { loading: false, error: '', matches: null, checkedText: '' },
      writing: { loading: false, error: '', matches: null, checkedText: '' }
    },
    admin: { students: [], members: {}, attempts: [], summaries: [], writings: [], vocab: [], sort: 'recent', loaded: false },
    adminTab: 'students',
    serverTablesOk: true,
    membersMissing: false,
    tablesWarned: false
  };

  function myName() { return ME ? (ME.display_name || ME.username || '') : ''; }
  function canWrite() { return !!(ME && !State.preview); }
  function issueById(id) {
    for (var i = 0; i < State.issues.length; i++) if (State.issues[i].id === id) return State.issues[i];
    return null;
  }
  function issueLabel(issue) {
    if (!issue) return '';
    return issue.month + '월 ' + issue.label + ' · ' + issue.titleKo;
  }
  function isVisible(id) { return State.visible[id] !== false; }
  function latestVisible() {
    for (var i = 0; i < State.issues.length; i++) if (isVisible(State.issues[i].id)) return State.issues[i].id;
    return null;
  }

  /* ── 음원 재생기 ───────────────────────────────────────
     통음원 파일은 쓰지 않고, 쪽별로 자른 기사 음원만 쓴다.
     · 기사별 음원 : 아래 🔊 버튼을 누르면 그 기사 하나만 듣는다. 끝나면 멈춘다.
     · 이어 듣기   : 위쪽 ▶ 를 누르면 지금 쪽의 기사 음원들을 0초부터 차례로 듣고,
                     마지막 기사가 끝나면(쪽 자동 넘김 켜짐) 다음 쪽으로 넘어가 이어 듣는다. */
  var player = new Audio();
  player.preload = 'metadata';
  var pendingSeek = null;      /* 새 파일을 갈아 끼운 직후의 이동 요청은 메타데이터가 온 뒤에 적용 */
  player.addEventListener('timeupdate', onAudioTick);
  player.addEventListener('durationchange', syncAudioUI);
  player.addEventListener('loadedmetadata', function () {
    applyRate();
    if (pendingSeek != null) {
      var want = pendingSeek; pendingSeek = null;
      try { player.currentTime = want; } catch (e) { /* 무시 */ }
    }
    syncAudioUI(); updateArticleUI();
  });
  player.addEventListener('play', function () { syncAudioUI(); updateArticleUI(); });
  player.addEventListener('pause', function () { syncAudioUI(); updateArticleUI(); });
  player.addEventListener('ended', function () {
    if (State.audioMode === 'chain') { advanceChain(); return; }
    State.artEnded = true; syncAudioUI(); updateArticleUI();
  });

  function absOf(rel) { try { return new URL(rel, window.location.href).href; } catch (e) { return rel; } }
  function curIssue() { return issueById(State.currentId); }
  function issueArticles(issue) { return (issue && issue.articles) || []; }
  function audioRel(a) { return 'assets/audio/' + a.file; }
  function curArticle() {
    var issue = curIssue();
    if (!issue || State.artIdx == null) return null;
    return issueArticles(issue)[State.artIdx] || null;
  }
  function activeArticleIndex() {
    var a = curArticle();
    if (!a) return null;
    if (State.audioSrcAbs !== absOf(audioRel(a))) return null;
    return State.artIdx;
  }
  function chapterDuration(issue) {
    var list = issueArticles(issue), sum = 0;
    for (var i = 0; i < list.length; i++) sum += Number(list[i].duration) || 0;
    return sum;
  }
  /* 이어 듣기에서 지금까지 들은 양(전체 챕터 기준, 초) */
  function chainPosition(issue) {
    var list = issueArticles(issue), sum = 0;
    var a = curArticle();
    for (var i = 0; i < list.length; i++) {
      if (i === State.artIdx && a) {
        var local = player.currentTime - (a.offset || 0);
        if (!isFinite(local) || local < 0) local = 0;
        if (local > a.duration) local = a.duration;
        return sum + local;
      }
      sum += Number(list[i].duration) || 0;
    }
    return 0;
  }
  function firstArticleOnPage(issue, n) {
    var list = issueArticles(issue), i;
    for (i = 0; i < list.length; i++) if (list[i].page === n) return i;
    return -1;
  }

  function syncAudioUI() {
    var btn = $('#audioToggle');
    if (btn) btn.textContent = player.paused ? '▶' : '❚❚';
    var cur = $('#audioCur'), dur = $('#audioDur'), seek = $('#audioSeek');
    var issue = curIssue();
    var a = curArticle();
    var single = State.audioMode === 'article' && !!a;
    var chain = State.audioMode === 'chain' && !!a;
    var total = 0, pos = 0;
    if (single) {
      total = a.duration;
      pos = Math.max(0, Math.min(total, player.currentTime - (a.offset || 0)));
    } else if (chain) {
      total = chapterDuration(issue);
      pos = chainPosition(issue);
    } else if (issue) {
      total = chapterDuration(issue);
      pos = 0;
    }
    if (cur) cur.textContent = fmtClock(pos);
    if (dur) dur.textContent = total > 0 ? fmtClock(total) : '0:00';
    if (seek && total > 0 && document.activeElement !== seek) {
      seek.value = String(Math.round(pos / total * 1000));
    }
    var mode = $('#audioModeLabel');
    if (mode) {
      mode.textContent = single ? '기사별 음원' : '이어 듣기';
      mode.classList.toggle('article', single);
    }
    /* 전체화면 플로팅 바의 재생 버튼·시간 표시도 같은 상태를 따른다 */
    var fsBtn = $('#fsAudioToggle');
    if (fsBtn) fsBtn.textContent = player.paused ? '▶' : '❚❚';
    var fsTime = $('#fsAudioTime');
    if (fsTime) fsTime.textContent = fmtClock(pos) + ' / ' + (total > 0 ? fmtClock(total) : '0:00');
  }
  /* 배속 기능은 빼고 항상 기본 1.0×로 재생한다 */
  function applyRate() {
    try { player.playbackRate = 1; } catch (e) { /* 무시 */ }
  }
  function stopAudio() {
    try { player.pause(); } catch (e) { /* 무시 */ }
  }
  function ensurePlay() {
    applyRate();
    var pr = null;
    try { pr = player.play(); } catch (e) { /* 무시 */ }
    if (pr && pr.catch) pr.catch(function () { toast('음원을 재생하지 못했어요.', 'bad'); });
  }
  function seekWhenReady(t) {
    if (!isFinite(t)) return;
    pendingSeek = t;
    applyPendingSeek();
  }
  /* 새 파일이 실제로 올라온 뒤에만 이동을 적용한다(이전 파일의 readyState와 섞이지 않게) */
  function applyPendingSeek() {
    if (pendingSeek == null) return;
    var cur = player.currentSrc || '';
    if (!cur || (State.audioSrcAbs && cur !== State.audioSrcAbs)) return;
    if (player.readyState < 1) return;
    var want = pendingSeek;
    try { player.currentTime = want; } catch (e) { return; }
    pendingSeek = null;
  }
  function loadArticleSource(a) {
    var rel = audioRel(a);
    var abs = absOf(rel);
    var changed = State.audioSrcAbs !== abs;
    if (changed) {
      stopAudio();
      State.audioSrcAbs = abs;
      player.src = rel;
      applyRate();
      try { player.load(); } catch (e) { /* 무시 */ }
    }
    return changed;
  }
  /* 재생 중 0.25초마다: 기사 끝 처리 */
  function onAudioTick() {
    applyPendingSeek();
    syncAudioUI();
    updateArticleUI();
    var a = curArticle();
    if (a && !player.paused && State.audioSrcAbs === absOf(audioRel(a)) && player.currentTime >= a.offset + a.duration - 0.15) {
      if (State.audioMode === 'chain') { advanceChain(); return; }
      if (State.audioMode === 'article') {
        try { player.pause(); } catch (e) { /* 무시 */ }
        State.artEnded = true;
        syncAudioUI(); updateArticleUI();
      }
    }
  }

  /* 호수를 바꾸면 그 호수의 기사 음원 상태로 맞춘다(재생은 하지 않는다) */
  function setupAudio(issue) {
    var list = issueArticles(issue);
    if (!issue || !issue.audioReady || !list.length) {
      stopAudio();
      try { player.removeAttribute('src'); player.load(); } catch (e) { /* 무시 */ }
      State.audioSrcAbs = null;
      State.audioMode = null;
      State.artIdx = null;
      State.artEnded = false;
      return false;
    }
    var belongs = false;
    if (State.audioSrcAbs) {
      for (var i = 0; i < list.length; i++) if (State.audioSrcAbs === absOf(audioRel(list[i]))) { belongs = true; break; }
    }
    if (!belongs) {
      stopAudio();
      try { player.removeAttribute('src'); player.load(); } catch (e) { /* 무시 */ }
      State.audioSrcAbs = null;
      State.audioMode = null;
      State.artIdx = null;
      State.artEnded = false;
    }
    applyRate();
    return true;
  }

  /* 기사 하나 재생 — 이미 듣고 있는 기사면 재생/일시정지 토글 */
  function playArticleAt(idx, opts) {
    var issue = curIssue();
    var a = issueArticles(issue)[idx];
    if (!issue || !a) return;
    var abs = absOf(audioRel(a));
    var sameFile = State.audioSrcAbs === abs;
    var sameChip = sameFile && State.artIdx === idx;
    if (sameChip && !player.paused) { player.pause(); updateArticleUI(); return; }
    State.audioMode = 'article';
    State.artIdx = idx;
    State.artEnded = false;
    loadArticleSource(a);
    if (!sameFile) {
      seekWhenReady(a.offset || 0);
    } else if (!sameChip || player.currentTime < (a.offset || 0) - 0.5 || player.currentTime > (a.offset || 0) + a.duration - 0.3) {
      seekWhenReady(a.offset || 0);        /* 다른 기사로 건너뛰었거나 끝까지 들은 기사를 다시 누름 */
    }
    if (!opts || opts.autoplay !== false) ensurePlay();
    syncAudioUI();
    updateArticleUI();
  }

  /* 이어 듣기: 기사 하나를 처음부터 재생 */
  function startChainArticle(idx) {
    var issue = curIssue();
    var a = issueArticles(issue)[idx];
    if (!issue || !a) return;
    var abs = absOf(audioRel(a));
    var same = State.audioSrcAbs === abs && State.artIdx === idx;
    State.audioMode = 'chain';
    State.artIdx = idx;
    State.artEnded = false;
    loadArticleSource(a);
    if (!same) {
      seekWhenReady(a.offset || 0);
    } else if (player.currentTime < (a.offset || 0) - 0.5 || player.currentTime > (a.offset || 0) + a.duration - 0.3) {
      seekWhenReady(a.offset || 0);
    }
    ensurePlay();
    syncAudioUI();
    updateArticleUI();
  }

  /* 이어 듣기: 그 쪽의 첫 기사부터 0초로 시작한다 */
  function playChainFromPage(n, opts) {
    var issue = curIssue();
    if (!issue || !issue.audioReady) return;
    var list = issueArticles(issue), idx = firstArticleOnPage(issue, n);
    if (idx < 0) {
      for (var i = 0; i < list.length; i++) if (list[i].page > n) { idx = i; break; }
    }
    if (idx < 0) return;
    if (opts && opts.autoplay === false) {
      var a = list[idx];
      var same = State.audioSrcAbs === absOf(audioRel(a)) && State.artIdx === idx;
      State.audioMode = 'chain';
      State.artIdx = idx;
      State.artEnded = false;
      if (!same) {
        stopAudio();
        loadArticleSource(a);
        seekWhenReady(a.offset || 0);
      }
      syncAudioUI();
      updateArticleUI();
      return;
    }
    startChainArticle(idx);
  }

  /* 이어 듣기: 지금 기사가 끝났을 때 다음 기사(같은 쪽 → 다음 쪽)로 넘어간다 */
  function advanceChain() {
    var issue = curIssue();
    var list = issueArticles(issue);
    var i = State.artIdx, cur = list[i], next = list[i + 1];
    if (!issue || !cur || !next) {
      try { player.pause(); } catch (e) { /* 무시 */ }
      State.artEnded = true;
      syncAudioUI(); updateArticleUI();
      return;
    }
    if (next.page === cur.page) {
      startChainArticle(i + 1);
      return;
    }
    if (!State.autoTurn) {
      try { player.pause(); } catch (e) { /* 무시 */ }
      State.artEnded = true;
      syncAudioUI(); updateArticleUI();
      return;
    }
    if (State.page !== next.page) setPage(next.page, { fromAudio: true });
    startChainArticle(i + 1);
  }

  /* 쪽을 손으로 넘겼을 때 음원도 그 쪽으로 맞춘다 */
  function syncAudioToPage(issue, n) {
    if (!issue || !issue.audioReady) return;
    var wasPlaying = !player.paused;
    var first = firstArticleOnPage(issue, n);
    if (State.audioMode === 'chain') {
      if (State.artIdx == null && !wasPlaying) return;
      if (first >= 0) playChainFromPage(n, { autoplay: wasPlaying });
      else { stopAudio(); State.artIdx = null; syncAudioUI(); updateArticleUI(); }
      return;
    }
    if (State.audioMode === 'article') {
      if (wasPlaying && first >= 0) {          /* 듣던 중이면 새 쪽 첫 기사로 이어 듣기 */
        playArticleAt(first);
      } else {
        stopAudio();
        State.artIdx = null;
        syncAudioUI();
        updateArticleUI();
      }
    }
  }

  /* ── 데이터 불러오기 ─────────────────────────────────── */
  function fetchJSON(path) {
    return fetch(path, { cache: 'no-store' }).then(function (r) {
      if (!r.ok) throw new Error('불러오지 못했어요: ' + path + ' (' + r.status + ')');
      return r.json();
    });
  }

  function loadIssues() {
    return fetchJSON('data/issues.json').then(function (d) {
      State.tree = d.years || [];
      var flat = [];
      State.tree.forEach(function (y) {
        (y.months || []).forEach(function (m) {
          (m.issues || []).forEach(function (it) {
            flat.push({ id: it.id, month: m.month || it.month, monthLabel: m.label, chapter: it.chapter, label: it.label,
              title: it.title, titleKo: it.titleKo, issue: it.issue, date: it.date, cover: it.cover,
              pages: it.pages || 8, audioReady: !!it.audioReady, accent: it.accent || '#D5261F',
              articles: it.articles || [] });
          });
        });
      });
      flat.sort(function (a, b) {
        if (a.month !== b.month) return b.month - a.month;
        return a.chapter - b.chapter;
      });
      State.issues = flat;
    });
  }

  function loadVisibility() {
    var c = sb();
    if (!c || !sbCfg.enabled) { State.serverTablesOk = false; return Promise.resolve(); }
    return c.from('tfk_issue_visibility').select('issue_id,visible').then(function (res) {
      if (res && res.error) {
        if (isMissingTableErr(res.error)) State.serverTablesOk = false;
        console.info('[tfk] 공개 설정을 읽지 못했습니다:', res.error.message);
        return;
      }
      State.visible = {};
      (res.data || []).forEach(function (r) { State.visible[r.issue_id] = r.visible !== false; });
    }).catch(function () { /* 오프라인 등 */ });
  }

  function ensureChapterData(id) {
    if (State.chapterData[id]) return Promise.resolve(State.chapterData[id]);
    return Promise.all([
      fetchJSON('data/vocab/' + id + '.json'),
      fetchJSON('data/quiz/' + id + '.json'),
      fetchJSON('data/summary/' + id + '.json'),
      fetchJSON('data/writing/' + id + '.json')
    ]).then(function (arr) {
      State.chapterData[id] = { vocab: arr[0], quiz: arr[1], summary: arr[2], writing: arr[3] };
      return State.chapterData[id];
    });
  }

  function blankMy(id) {
    return { attempts: [], summary: null, writing: null, vocab: {} };
  }

  function loadMyData(id) {
    if (!ME) return Promise.resolve(blankMy(id));
    if (State.preview) { State.myData[id] = blankMy(id); return Promise.resolve(State.myData[id]); }
    var out = blankMy(id);
    var c = sb();
    var useServer = !!(c && sbCfg.enabled && State.serverTablesOk);
    var p;
    if (useServer) {
      p = Promise.all([
        c.from('tfk_quiz_attempts').select('*').eq('user_id', ME.id).eq('issue_id', id).order('created_at', { ascending: false }),
        c.from('tfk_summaries').select('*').eq('user_id', ME.id).eq('issue_id', id).maybeSingle(),
        c.from('tfk_writings').select('*').eq('user_id', ME.id).eq('issue_id', id).maybeSingle(),
        c.from('tfk_vocab_progress').select('*').eq('user_id', ME.id).eq('issue_id', id)
      ]).then(function (res) {
        var bad = res.filter(function (r) { return r && r.error; });
        var missing = bad.some(function (r) { return isMissingTableErr(r.error); });
        if (missing) { State.serverTablesOk = false; return false; }
        if (bad.length) { console.info('[tfk] 내 기록을 읽지 못했습니다:', bad[0].error.message); return false; }
        out.attempts = res[0].data || [];
        out.summary = res[1].data || null;
        out.writing = res[2].data || null;
        (res[3].data || []).forEach(function (r) { out.vocab[r.word_id] = r.status; });
        return true;
      }).catch(function () { return false; });
    } else {
      p = Promise.resolve(false);
    }
    return p.then(function (ok) {
      if (!ok) {
        var db = localRead();
        out.attempts = (db.quiz[id] || []).slice().sort(function (a, b) { return String(b.created_at).localeCompare(String(a.created_at)); });
        out.summary = db.summaries[id] || null;
        out.writing = db.writings[id] || null;
        out.vocab = db.vocab[id] || {};
      }
      State.myData[id] = out;
      delete State.drafts.summary[id];
      delete State.drafts.writing[id];
      return out;
    });
  }

  /* ── 로그인 ──────────────────────────────────────────── */
  /* 타임지 전용 명단(tfk_members)
     · 타임지는 다른 앱(단어장·회화·문법)과 학생 명단을 공유하지 않는다.
     · 여기 등록된 학생만 들어올 수 있고, 관리자는 언제나 들어온다.
     · 탈퇴는 tfk_members.is_active 만 바꾼다(다른 앱의 profiles 는 건드리지 않는다). */
  var MSG_NOT_MEMBER = '타임지 수업에 등록된 학생만 사용할 수 있어요. 선생님께 등록을 요청해 주세요.';
  var MSG_TFK_WITHDRAWN = '탈퇴 처리된 계정이에요. 선생님께 재가입을 요청해 주세요.';
  var MSG_MEMBERS_SQL = 'Supabase SQL 편집기에서 setup_tfk_members.sql 을 실행한 뒤 다시 시도해 주세요.';

  function loginMsg(text, kind) {
    var el = $('#loginMsg');
    if (!el) return;
    el.textContent = text || '';
    el.className = 'login-msg' + (kind ? ' ' + kind : '');
  }
  function showLogin(text) {
    var screen = $('#loginScreen'), shell = $('#app');
    if (shell) shell.hidden = true;
    if (screen) screen.hidden = false;
    loginMsg(text || '');
    setTimeout(function () { var el = $('#loginId'); if (el) { try { el.focus(); } catch (e) { /* 무시 */ } } }, 60);
  }
  function showAppShell() {
    var screen = $('#loginScreen'), shell = $('#app');
    if (screen) screen.hidden = true;
    if (shell) shell.hidden = false;
  }
  function setLoginBusy(on) {
    var btn = $('#loginBtn');
    if (!btn) return;
    btn.disabled = !!on;
    btn.textContent = on ? '들어가는 중…' : '로그인';
  }

  function signIn(ev) {
    if (ev) ev.preventDefault();
    var c = sb();
    var id = String($('#loginId').value || '').trim().toLowerCase();
    var pw = $('#loginPw').value || '';
    if (!id) { loginMsg('아이디를 입력해 주세요.'); $('#loginId').focus(); return; }
    if (!pw) { loginMsg('비밀번호를 입력해 주세요.'); $('#loginPw').focus(); return; }
    if (!c) { loginMsg('서버에 연결하지 못했어요. 인터넷 연결을 확인해 주세요.'); return; }
    setLoginBusy(true);
    loginMsg('');
    c.auth.signInWithPassword({ email: id + '@student.local', password: pw }).then(function (res) {
      setLoginBusy(false);
      if (res && res.error) {
        var m = res.error.message || '';
        if (/invalid login credentials/i.test(m)) loginMsg('아이디 또는 비밀번호가 맞지 않아요.');
        else if (/banned/i.test(m)) loginMsg('탈퇴 처리된 계정이에요. 선생님께 재가입을 요청해 주세요.');
        else if (/email not confirmed/i.test(m)) loginMsg('아직 사용할 수 없는 계정이에요. 선생님께 문의해 주세요.');
        else loginMsg('로그인하지 못했어요: ' + m);
        return;
      }
      $('#loginPw').value = '';
      enter();
    }).catch(function () {
      setLoginBusy(false);
      loginMsg('서버에 연결하지 못했어요. 잠시 뒤 다시 시도해 주세요.');
    });
  }

  function paintHeader() {
    var name = myName();
    if ($('#userName')) $('#userName').textContent = name;
    if ($('#userAvatar')) $('#userAvatar').textContent = name ? name.slice(0, 1) : '🙂';
    var admin = !!(ME && ME.is_admin);
    var adminBtn = $('#adminBtn');
    if (adminBtn) {
      adminBtn.hidden = !admin;
      adminBtn.textContent = State.preview ? '관리자 화면' : '관리자';
    }
    if ($('#previewBadge')) $('#previewBadge').hidden = !State.preview;
    document.body.classList.toggle('preview-mode', !!State.preview);
  }

  function enter() {
    var c = sb();
    if (!c) { showLogin('서버에 연결하지 못했어요.'); return; }
    var blocked = false;
    /* 명단 확인에 실패해 로그인을 되돌리는 경우: 세션을 닫고 안내 문구를 남긴다 */
    function blockLogin(msg) {
      blocked = true;
      ME = null;
      var done = function () { showLogin(msg); };
      return c.auth.signOut().then(done, done);
    }
    /* 학생이면 타임지 명단(tfk_members)에 있는지 확인한다. 관리자는 그냥 통과. */
    function checkMember(uid) {
      return c.from('tfk_members').select('user_id,is_active').eq('user_id', uid).maybeSingle().then(function (mRes) {
        if (mRes && mRes.error) {
          if (isMissingTableErr(mRes.error)) {
            /* 명단 표를 아직 만들지 않은 상태(SQL 실행 전) — 앱을 잠그지 않고,
               선생님 화면에 SQL 안내를 띄운다. */
            State.membersMissing = true;
            console.info('[tfk] tfk_members 테이블이 없습니다:', mRes.error.message);
            return;
          }
          throw mRes.error;
        }
        var row = mRes && mRes.data;
        if (!row) return blockLogin(MSG_NOT_MEMBER);
        if (row.is_active === false) return blockLogin(MSG_TFK_WITHDRAWN);
      });
    }
    c.auth.getUser().then(function (uRes) {
      var u = uRes && uRes.data ? uRes.data.user : null;
      if (!u) { ME = null; showLogin(); return Promise.resolve(); }
      return c.from('profiles').select('*').eq('id', u.id).single().then(function (pRes) {
        var prof = pRes && pRes.data ? pRes.data : null;
        if (pRes && pRes.error) console.info('[tfk] 프로필을 읽지 못했습니다:', pRes.error.message);
        /* 다른 앱에서 탈퇴 처리된 학생은 로그인 직후 다시 로그아웃시킨다 */
        if (prof && prof.is_active === false) return blockLogin(MSG_TFK_WITHDRAWN);
        var fallback = String(u.email || '').split('@')[0];
        ME = {
          id: u.id,
          username: (prof && prof.username) || fallback,
          display_name: (prof && (prof.display_name || prof.name)) || (prof && prof.username) || fallback,
          is_admin: !!(prof && prof.is_admin)
        };
        State.preview = false;
        State.serverTablesOk = true;
        State.membersMissing = false;
        if (ME.is_admin) return;
        return checkMember(u.id);
      }).then(function () {
        if (blocked || !ME) return;
        return Promise.all([loadIssues(), loadVisibility()]).then(function () {
          showAppShell();
          paintHeader();
          if (ME.is_admin) { openAdmin(); }
          else { openStudent(latestVisible()); }
        });
      });
    }).catch(function (err) {
      console.info('[tfk] 로그인 처리 중 오류:', err);
      showLogin('로그인 정보를 확인하지 못했어요. 다시 시도해 주세요.');
    });
  }

  function logout() {
    stopAudio();
    var c = sb();
    var done = function () { ME = null; State.preview = false; State.currentId = null; try { window.location.reload(); } catch (e) { showLogin(); } };
    if (c) { c.auth.signOut().then(done).catch(done); } else { done(); }
  }

  /* ── 사이드바 · 호수 열기 ────────────────────────────── */
  function renderSidebar() {
    var nav = $('#issueNav');
    if (!nav) return;
    var html = '';
    var newestId = latestVisible();
    State.tree.forEach(function (y) {
      html += '<div class="year-tag" style="padding:6px 8px 2px;font-size:18px">' + esc(y.year) + '년</div>';
      (y.months || []).forEach(function (m) {
        var list = (m.issues || []).filter(function (it) { return isVisible(it.id); });
        if (!list.length) return;
        html += '<div class="month-group"><div class="month-title">' + esc(m.label || (m.month + '월 타임지')) + '</div>';
        list.sort(function (a, b) { return (a.chapter || 0) - (b.chapter || 0); });
        list.forEach(function (it) {
          var active = it.id === State.currentId ? ' active' : '';
          html += '<button type="button" class="issue-link' + active + '" data-issue="' + esc(it.id) + '">' +
            '<span class="ch-line"><span class="ch-badge">' + esc(it.chapter) + '챕터</span>' +
            (it.id === newestId ? '<span class="ch-new">NEW</span>' : '') + '</span>' +
            '<span class="ch-title">' + esc(it.title) + '</span></button>';
        });
        html += '</div>';
      });
    });
    if (!html) html = '<p class="empty">지금은 공개된 호수가 없어요.</p>';
    nav.innerHTML = html;
  }

  function closeDrawer() {
    var sbEl = $('#sidebar'), scrim = $('#scrim');
    if (sbEl) sbEl.classList.remove('open');
    if (scrim) scrim.hidden = true;
  }

  function openStudent(id) {
    document.body.classList.remove('admin-mode');
    if (State.preview) { /* 관리자 미리보기 */ }
    var target = id && isVisible(id) ? id : latestVisible();
    if (!target) {
      $('#studentView').hidden = false;
      $('#adminView').hidden = true;
      $('#issueHeader').innerHTML = '<div class="issue-kicker">Time for Kids</div><h1>공개된 호수가 없어요</h1><p class="issue-ko">선생님이 호수를 숨긴 상태예요. 곧 새 호수가 올라올 거예요.</p>';
      $('#tabs').hidden = true;
      $$('.tab-panel').forEach(function (p) { p.hidden = true; });
      renderSidebar();
      return;
    }
    $('#studentView').hidden = false;
    $('#adminView').hidden = true;
    $('#tabs').hidden = false;
    goIssue(target, State.tab || 'read');
  }

  function goIssue(id, tab) {
    var issue = issueById(id);
    if (!issue || !isVisible(id)) return;
    if (State.fs) closeFullscreen(false);
    if (State.currentId !== id) {
      stopAudio();
      stopSpeak();
      State.currentId = id;
      State.page = 1;
      State.zoom = 1;
      State.fsZoom = 1;
      State.quiz = null;
      State.vocabMode = 'list';
      State.vocabFilter = 'all';
      State.vocabIndex = 0;
      State.vocabFlipped = false;
      State.vocabSpeakNext = false;
      State.vocabStudyDone = 0;
      State.vocabQueue = [];
      State.vocabFocus = [];
      State.vocabQuiz = null;
      State.vocabChunk = null;
      State.vocabChunkSel = null;
      State.vocabSection = 'all';
      State.lt = {
        summary: { loading: false, error: '', matches: null, checkedText: '' },
        writing: { loading: false, error: '', matches: null, checkedText: '' }
      };
    }
    State.tab = tab || 'read';
    closeDrawer();
    renderSidebar();
    renderIssueHeader(issue);
    setActiveTab(State.tab);
    ensureChapterData(id).then(function () { return loadMyData(id); }).then(function () {
      renderTab(State.tab);
      window.scrollTo({ top: 0, behavior: 'auto' });
    }).catch(function (err) {
      console.info('[tfk] 자료를 불러오지 못했습니다:', err);
      toast('학습 자료를 불러오지 못했어요. 새로고침해 주세요.', 'bad');
    });
  }

  function renderIssueHeader(issue) {
    var el = $('#issueHeader');
    if (!el) return;
    el.style.setProperty('--issue-accent', issue.accent || '#D5261F');
    el.innerHTML =
      '<div class="issue-kicker">TIME for Kids · ' + esc(issue.issue) + '</div>' +
      '<h1>' + esc(issue.title) + '</h1>' +
      '<p class="issue-ko">' + esc(issue.month) + '월 타임지 ' + esc(issue.label) + ' · ' + esc(issue.titleKo) + '</p>' +
      '<div class="issue-meta"><span>📅 ' + esc(issue.date) + '</span><span>📄 ' + issue.pages + '쪽</span>' +
      (issue.audioReady ? '<span>🎧 음원 있음</span>' : '<span>🎧 음원 준비 중</span>') + '</div>';
  }

  function setActiveTab(tab) {
    $$('#tabs .tab-btn').forEach(function (b) { b.classList.toggle('active', b.getAttribute('data-tab') === tab); });
    ['read', 'vocab', 'quiz', 'summary', 'writing'].forEach(function (t) {
      var p = $('#tab-' + t);
      if (p) p.hidden = t !== tab;
    });
  }

  function switchTab(tab) {
    if (!State.currentId) return;
    if (State.fs) closeFullscreen(false);
    if (tab !== 'read') stopAudio();
    stopSpeak();
    /* 내용 퀴즈로 들어오면 지금 문제를 다시 읽어 준다 */
    if (tab === 'quiz' && State.quiz && !State.quiz.done) State.quiz.speak = true;
    State.tab = tab;
    setActiveTab(tab);
    renderTab(tab);
  }

  function renderTab(tab) {
    if (tab === 'read') renderRead();
    else if (tab === 'vocab') renderVocab();
    else if (tab === 'quiz') renderQuiz();
    else if (tab === 'summary') renderSummary();
    else if (tab === 'writing') renderWriting();
  }

  /* ── 📰 타임지 보기 ──────────────────────────────────── */
  function pageSrc(id, n) { return 'assets/pages/' + id + '/page-' + (n < 10 ? '0' + n : n) + '.jpg'; }

  function renderRead() {
    var issue = issueById(State.currentId);
    var panel = $('#tab-read');
    if (!issue || !panel) return;
    var hasAudio = setupAudio(issue);
    var audioHtml;
    if (hasAudio) {
      audioHtml =
        '<div class="audio-player" id="audioPlayer">' +
          '<div class="ap-row">' +
            '<button type="button" class="audio-play" id="audioToggle" aria-label="재생/일시정지">' + (player.paused ? '▶' : '❚❚') + '</button>' +
            '<span class="audio-time" id="audioCur">' + fmtClock(0) + '</span>' +
            '<input type="range" class="audio-seek" id="audioSeek" min="0" max="1000" value="0" aria-label="재생 위치">' +
            '<span class="audio-time" id="audioDur">' + fmtClock(0) + '</span>' +
          '</div>' +
          '<div class="ap-row ap-tools">' +
            '<span class="audio-src" id="audioModeLabel">이어 듣기</span>' +
            '<label class="auto-turn"><input type="checkbox" id="autoTurn"' + (State.autoTurn ? ' checked' : '') + '> 쪽 자동 넘김</label>' +
          '</div>' +
        '</div>';
    } else {
      audioHtml = '<div class="audio-pending"><span class="tag">음원 준비 중</span> 이번 호의 음원은 아직 준비 중이에요. 먼저 눈으로 읽어 보세요!</div>';
    }
    var dots = '';
    for (var n = 1; n <= issue.pages; n++) dots += '<button type="button" class="dot' + (n === State.page ? ' on' : '') + '" data-page="' + n + '">' + n + '</button>';
    panel.innerHTML =
      '<div class="reader-toolbar">' + audioHtml +
        '<div class="reader-tools">' +
          '<span class="page-indicator" id="pageIndicator">' + State.page + ' / ' + issue.pages + '</span>' +
          '<button type="button" class="btn small ghost" id="zoomOut" aria-label="축소">−</button>' +
          '<button type="button" class="zoom-label" id="zoomLabel" aria-label="확대 배율 · 누르면 100%로 초기화" title="눌러서 100%로">' + Math.round(State.zoom * 100) + '%</button>' +
          '<button type="button" class="btn small ghost" id="zoomIn" aria-label="확대">＋</button>' +
          '<button type="button" class="btn small ghost" id="zoomReset">원래대로</button>' +
          '<button type="button" class="btn small ghost" id="readFullscreen" aria-label="전체화면으로 보기">⛶ 전체화면</button>' +
        '</div>' +
      '</div>' +
      '<div class="page-articles" id="pageArticles"></div>' +
      '<div class="reader-stage" id="readerStage">' +
        '<div class="fs-badge-rail">' +
          '<button type="button" class="fs-badge" id="readerFsBadge" tabindex="0" aria-label="전체화면으로 보기" title="전체화면으로 보기">⛶</button>' +
        '</div>' +
        '<div class="reader-viewport" id="readerViewport">' +
          '<img id="readerImg" src="' + pageSrc(issue.id, State.page) + '" alt="' + esc(issue.title) + ' ' + State.page + '쪽" draggable="false">' +
        '</div>' +
      '</div>' +
      '<div class="reader-fs-hint" id="readerFsHint">잡지를 한 번 탭하거나 오른쪽 위 <b>⛶</b> 를 누르면 전체화면으로 열려요</div>' +
      '<div class="pager">' +
        '<button type="button" class="btn" id="prevPage">◀ 이전 쪽</button>' +
        '<div class="dots" id="pageDots">' + dots + '</div>' +
        '<button type="button" class="btn primary" id="nextPage">다음 쪽 ▶</button>' +
      '</div>';

    applyZoom(false);
    updatePager();
    refreshArticles();
    wireReader(issue);
  }

  /* ── 이 쪽 기사 목록(🔊 스피커 버튼) ─────────────────── */
  function pageArticleIndexes(issue, n) {
    var list = issueArticles(issue), out = [];
    for (var i = 0; i < list.length; i++) if (list[i].page === n) out.push(i);
    return out;
  }
  function refreshArticles() {
    var box = $('#pageArticles');
    var issue = curIssue();
    if (!box || !issue) return;
    if (!issue.audioReady || !issueArticles(issue).length) { box.innerHTML = ''; box.hidden = true; return; }
    box.hidden = false;
    var list = issueArticles(issue);
    var idxs = pageArticleIndexes(issue, State.page);
    var head = '<div class="pa-head"><b>' + State.page + '쪽 기사</b>' +
      (idxs.length ? '<span>' + idxs.length + '개 · 스피커를 누르면 바로 들려요</span>' : '<span class="pa-none">이 쪽은 기사별 음원이 없어요.</span>') +
      '<button type="button" class="pa-all-btn" id="toggleAllArticles" aria-expanded="' + (State.showAllArticles ? 'true' : 'false') + '">' +
      (State.showAllArticles ? '이 쪽 기사만 보기' : '이 호 기사 전체 보기 (' + list.length + ')') + '</button></div>';
    var html = head;
    if (idxs.length) {
      html += '<div class="pa-list">';
      idxs.forEach(function (i) { html += chipHtml(list[i], i); });
      html += '</div>';
    }
    if (State.showAllArticles) {
      html += '<div class="pa-all" id="allArticles">';
      list.forEach(function (a, i) {
        html += '<button type="button" class="all-row" data-art="' + i + '" aria-label="' + esc(a.title) + ' 음원 재생">' +
          '<span class="ar-page">' + a.page + '쪽</span>' +
          '<span class="ar-title">' + esc(a.title) + '</span>' +
          '<span class="ar-ko">' + esc(a.titleKo) + '</span>' +
          '<span class="ar-time">' + fmtClock(a.duration) + '</span>' +
        '</button>';
      });
      html += '</div>';
    }
    box.innerHTML = html;
    updateArticleUI();
  }
  function chipHtml(a, i) {
    return '<button type="button" class="art-chip" data-art="' + i + '" aria-label="' + esc(a.title) + ' 음원 재생">' +
      '<span class="ac-ico" aria-hidden="true">🔊</span>' +
      '<span class="ac-body"><span class="ac-title">' + esc(a.title) + '</span>' +
      '<span class="ac-ko">' + esc(a.titleKo) + ' · ' + fmtClock(a.duration) + '</span></span>' +
      '<span class="ac-bar"><i></i></span>' +
    '</button>';
  }
  function updateArticleUI() {
    var box = $('#pageArticles');
    var issue = curIssue();
    if (!box || !issue) return;
    var act = activeArticleIndex();
    var a = act == null ? null : issueArticles(issue)[act];
    $$('#pageArticles .art-chip, #fsArticles .art-chip').forEach(function (btn) {
      var i = Number(btn.getAttribute('data-art'));
      var on = i === act;
      btn.classList.toggle('on', on);
      var ico = btn.querySelector('.ac-ico');
      if (ico) ico.textContent = on && !player.paused ? '❚❚' : '🔊';
      var bar = btn.querySelector('.ac-bar');
      var art = issueArticles(issue)[i];
      var pct = 0;
      if (on && art && art.duration > 0) pct = Math.max(0, Math.min(1, (player.currentTime - art.offset) / art.duration));
      if (bar) {
        bar.hidden = !on;
        var fill = bar.querySelector('i');
        if (fill) fill.style.width = Math.round((on ? pct : 0) * 100) + '%';
      }
    });
    $$('#pageArticles .all-row, #fsArticles .all-row').forEach(function (btn) {
      btn.classList.toggle('on', Number(btn.getAttribute('data-art')) === act);
    });
  }

  function wireReader(issue) {
    var img = $('#readerImg'), view = $('#readerViewport');
    var at = $('#audioToggle');
    if (at) at.addEventListener('click', toggleMainAudio);
    var aut = $('#autoTurn');
    if (aut) aut.addEventListener('change', function () {
      State.autoTurn = aut.checked;
      toast(State.autoTurn ? '쪽 자동 넘김을 켰어요.' : '쪽 자동 넘김을 껐어요.');
    });
    var box = $('#pageArticles');
    if (box) box.addEventListener('click', function (e) {
      var b = e.target.closest('.art-chip, .all-row');
      if (b) {
        var i = Number(b.getAttribute('data-art'));
        var issue2 = curIssue();
        var art = issueArticles(issue2)[i];
        if (art && b.classList.contains('all-row') && State.page !== art.page) setPage(art.page, { fromAudio: true });
        playArticleAt(i);
        return;
      }
      if (e.target.closest('#toggleAllArticles')) {
        State.showAllArticles = !State.showAllArticles;
        refreshArticles();
      }
    });
    var seek = $('#audioSeek');
    if (seek) seek.addEventListener('input', function () {
      var issue = curIssue();
      if (!issue) return;
      var v = Number(seek.value) / 1000;
      if (State.audioMode === 'chain' && curArticle()) {
        var list = issueArticles(issue), total = chapterDuration(issue);
        var target = Math.max(0, Math.min(total, v * total));
        var acc = 0, idx = -1, local = 0;
        for (var i = 0; i < list.length; i++) {
          var d = Number(list[i].duration) || 0;
          if (target < acc + d || i === list.length - 1) { idx = i; local = Math.max(0, Math.min(d, target - acc)); break; }
          acc += d;
        }
        if (idx < 0) return;
        var a = list[idx];
        var wasPlaying = !player.paused;
        var changed = State.audioSrcAbs !== absOf(audioRel(a)) || State.artIdx !== idx;
        State.audioMode = 'chain';
        State.artIdx = idx;
        State.artEnded = false;
        if (changed) {
          loadArticleSource(a);
          seekWhenReady((a.offset || 0) + local);
          if (wasPlaying) ensurePlay();
        } else {
          try { player.currentTime = (a.offset || 0) + local; } catch (e) { /* 무시 */ }
        }
        if (a.page !== State.page) setPage(a.page, { fromAudio: true });
        syncAudioUI(); updateArticleUI();
        return;
      }
      var a2 = State.audioMode === 'article' ? curArticle() : null;
      if (!a2) return;
      player.currentTime = (a2.offset || 0) + v * a2.duration;
      syncAudioUI(); updateArticleUI();
    });
    if ($('#zoomIn')) $('#zoomIn').addEventListener('click', function () { setZoom(State.zoom + ZOOM_STEP, true); });
    if ($('#zoomOut')) $('#zoomOut').addEventListener('click', function () { setZoom(State.zoom - ZOOM_STEP, true); });
    if ($('#zoomReset')) $('#zoomReset').addEventListener('click', function () { setZoom(1, true); });
    if ($('#zoomLabel')) $('#zoomLabel').addEventListener('click', function () { setZoom(1, true); });
    if ($('#readFullscreen')) $('#readFullscreen').addEventListener('click', openFullscreen);
    if ($('#readerFsBadge')) $('#readerFsBadge').addEventListener('click', function (e) { e.stopPropagation(); openFullscreen(); });
    attachZoomPan(view, img, makeViewCtrl('normal'));
    if ($('#prevPage')) $('#prevPage').addEventListener('click', function () { setPage(State.page - 1); });
    if ($('#nextPage')) $('#nextPage').addEventListener('click', function () { setPage(State.page + 1); });
    var dots = $('#pageDots');
    if (dots) dots.addEventListener('click', function (e) {
      var b = e.target.closest('.dot');
      if (b) setPage(Number(b.getAttribute('data-page')));
    });
    syncAudioUI();
  }

  /* ── 확대·축소 · 핀치 · 더블탭 · 드래그 이동 ─────────── */
  var ZOOM_MIN = 1, ZOOM_MAX = 4, ZOOM_STEP = 0.5;

  function clampZoom(z) {
    if (!isFinite(z)) z = 1;
    return Math.max(ZOOM_MIN, Math.min(ZOOM_MAX, Math.round(z * 100) / 100));
  }
  function zoomPct(z) { return Math.round(z * 100) + '%'; }
  function updateZoomLabels() {
    if ($('#zoomLabel')) $('#zoomLabel').textContent = zoomPct(State.zoom);
    if ($('#fsZoomLabel')) $('#fsZoomLabel').textContent = zoomPct(State.fsZoom);
  }
  /* 확대한 이미지에서 (fx, fy) 지점을 화면 좌표 (cx, cy) 아래에 그대로 붙잡아 둔다 */
  function anchorScroll(view, img, fx, fy, cx, cy) {
    if (!view || !img) return;
    var vr = view.getBoundingClientRect();
    var tx = img.offsetLeft + fx * img.clientWidth - (cx - vr.left);
    var ty = img.offsetTop + fy * img.clientHeight - (cy - vr.top);
    view.scrollLeft = Math.max(0, tx);
    view.scrollTop = Math.max(0, ty);
  }
  /* 한 손가락 드래그로 이동(이미지 경계 밖으로 벗어나지 않게 스크롤 범위 안에서만 움직인다) */
  function panBy(view, dx, dy) {
    if (!view) return;
    var sl0 = view.scrollLeft, st0 = view.scrollTop;
    view.scrollLeft = Math.max(0, sl0 - dx);
    view.scrollTop = Math.max(0, st0 - dy);
    var restY = dy - (st0 - view.scrollTop);
    /* 판(Viewport)이 세로로 더 못 움직이면(모바일 일반 뷰어처럼 높이가 늘어난 경우) 페이지를 대신 움직인다 */
    if (Math.abs(restY) > 0.5) window.scrollBy(0, -restY);
  }
  function makeViewCtrl(which) {
    var isFs = which === 'fs';
    function viewEl() { return $(isFs ? '#fsViewport' : '#readerViewport'); }
    function imgEl() { return $(isFs ? '#fsImg' : '#readerImg'); }
    return {
      getZoom: function () { return isFs ? State.fsZoom : State.zoom; },
      setZoomAt: function (z, anchor, gesturing) {
        if (isFs) {
          State.fsZoom = clampZoom(z);
          applyFsZoom(anchor ? { anchor: anchor } : false);
        } else {
          State.zoom = clampZoom(z);
          var im = imgEl();
          if (gesturing && im) im.classList.add('gesturing');
          applyZoom(false, anchor || null);
        }
      },
      endGesture: function () { var im = imgEl(); if (im) im.classList.remove('gesturing'); },
      pan: function (dx, dy) { panBy(viewEl(), dx, dy); },
      page: function (d) { setPage(State.page + d); },
      toggleAt: function (cx, cy) {
        var img = imgEl(), view = viewEl();
        if (!img || !view) return;
        if (this.getZoom() <= 1.001) {
          var r = img.getBoundingClientRect();
          var fx = Math.max(0, Math.min(1, (cx - r.left) / Math.max(1, r.width)));
          var fy = Math.max(0, Math.min(1, (cy - r.top) / Math.max(1, r.height)));
          if (isFs) { State.fsZoom = 2; applyFsZoom({ anchor: { fx: fx, fy: fy, cx: cx, cy: cy } }); }
          else { State.zoom = 2; applyZoom(false, { fx: fx, fy: fy, cx: cx, cy: cy }); }
        } else {
          if (isFs) { State.fsZoom = 1; applyFsZoom({ center: true }); }
          else { State.zoom = 1; applyZoom(true); }
        }
      },
      /* 짧게 한 번 탭/클릭: 일반 뷰어 100%에서는 전체화면을 열고, 확대 중·전체화면 안에서는 기존대로 확대/원복 */
      singleTap: function (cx, cy) {
        if (!isFs && this.getZoom() <= 1.001) { openFullscreen(); return; }
        this.toggleAt(cx, cy);
      }
    };
  }
  function attachZoomPan(view, img, ctrl) {
    if (!view || !img) return;
    var pinch = null, drag = null, swipe = null;
    var suppressUntil = 0;
    var lastTapAt = 0, lastTapX = 0, lastTapY = 0;
    var singleTimer = null, lastClickAt = 0, pendingPoint = null;
    var SINGLE_TAP_DELAY = 220;
    var DBL_WINDOW = 300;

    function dist2(a, b) { var dx = a.clientX - b.clientX, dy = a.clientY - b.clientY; return Math.sqrt(dx * dx + dy * dy); }
    function mid2(a, b) { return { x: (a.clientX + b.clientX) / 2, y: (a.clientY + b.clientY) / 2 }; }
    function fracAt(cx, cy) {
      var r = img.getBoundingClientRect();
      return { fx: Math.max(0, Math.min(1, (cx - r.left) / Math.max(1, r.width))),
               fy: Math.max(0, Math.min(1, (cy - r.top) / Math.max(1, r.height))) };
    }
    function cancelPendingTap() {
      if (singleTimer) { clearTimeout(singleTimer); singleTimer = null; }
      lastClickAt = 0;
      pendingPoint = null;
    }

    view.addEventListener('touchstart', function (e) {
      if (e.touches.length >= 2) {
        swipe = null; drag = null;
        var a = e.touches[0], b = e.touches[1], m = mid2(a, b), f = fracAt(m.x, m.y);
        pinch = { d0: Math.max(1, dist2(a, b)), z0: ctrl.getZoom(), fx: f.fx, fy: f.fy };
        cancelPendingTap();
        suppressUntil = Date.now() + 300;
      } else if (e.touches.length === 1) {
        var t = e.touches[0];
        if (ctrl.getZoom() > 1) {
          drag = { lx: t.clientX, ly: t.clientY, sx: t.clientX, sy: t.clientY, moved: false, t: Date.now() };
          swipe = null;
        } else if (!pinch) {
          swipe = { x: t.clientX, y: t.clientY, t: Date.now(), moved: false };
          drag = null;
        }
      }
    }, { passive: true });

    view.addEventListener('touchmove', function (e) {
      if (pinch) {
        if (e.touches.length >= 2) {
          if (e.cancelable) e.preventDefault();
          var a = e.touches[0], b = e.touches[1], m = mid2(a, b);
          var z = clampZoom(pinch.z0 * (dist2(a, b) / pinch.d0));
          ctrl.setZoomAt(z, { fx: pinch.fx, fy: pinch.fy, cx: m.x, cy: m.y }, true);
        }
        return;
      }
      if (drag && e.touches.length === 1) {
        if (e.cancelable) e.preventDefault();
        var t = e.touches[0];
        var dx = t.clientX - drag.lx, dy = t.clientY - drag.ly;
        drag.lx = t.clientX; drag.ly = t.clientY;
        if (Math.abs(t.clientX - drag.sx) + Math.abs(t.clientY - drag.sy) > 4) drag.moved = true;
        if (drag.moved) ctrl.pan(dx, dy);
        return;
      }
      if (swipe && e.touches.length === 1) {
        var s = e.touches[0];
        if (Math.abs(s.clientX - swipe.x) > 10 || Math.abs(s.clientY - swipe.y) > 10) swipe.moved = true;
      }
    }, { passive: false });

    function endTouch(e) {
      var now = Date.now();
      if (pinch) {
        if (!e.touches || e.touches.length < 2) {
          pinch = null;
          suppressUntil = now + 300;
          ctrl.endGesture();
          if (e.touches && e.touches.length === 1 && ctrl.getZoom() > 1) {
            var t = e.touches[0];
            drag = { lx: t.clientX, ly: t.clientY, sx: t.clientX, sy: t.clientY, moved: true };
          } else drag = null;
        }
        return;
      }
      if (drag) {
        if (drag.moved) suppressUntil = now + 300;
        if (!e.touches || e.touches.length === 0) {
          var wasDrag = drag;
          drag = null;
          var dct = (e.changedTouches && e.changedTouches[0]) || null;
          /* 확대 상태에서 제자리 짧은 탭이 두 번이면 더블탭 → 1×로 원복 */
          if (!wasDrag.moved && dct && now - wasDrag.t < DBL_WINDOW && now - lastTapAt < DBL_WINDOW
              && Math.abs(dct.clientX - lastTapX) < 50 && Math.abs(dct.clientY - lastTapY) < 50) {
            lastTapAt = 0;
            cancelPendingTap();
            suppressUntil = now + 450;
            ctrl.toggleAt(dct.clientX, dct.clientY);
          } else if (!wasDrag.moved && dct) {
            lastTapAt = now; lastTapX = dct.clientX; lastTapY = dct.clientY;
          }
        }
        return;
      }
      if (swipe) {
        if (e.touches && e.touches.length > 0) return;
        var st = swipe; swipe = null;
        var ct = (e.changedTouches && e.changedTouches[0]) || null;
        if (!ct) return;
        var dx = ct.clientX - st.x, dy = ct.clientY - st.y;
        var dt = now - st.t;
        if (Math.abs(dx) > 55 && Math.abs(dx) > Math.abs(dy) * 1.5) {
          suppressUntil = now + 300;
          ctrl.page(dx < 0 ? 1 : -1);
        } else if (Math.abs(dx) < 12 && Math.abs(dy) < 12 && dt < 320) {
          /* 짧게 두 번 탭(더블탭) → 한 번만 1× ↔ 2× 토글 */
          if (now - lastTapAt < DBL_WINDOW && Math.abs(ct.clientX - lastTapX) < 50 && Math.abs(ct.clientY - lastTapY) < 50) {
            lastTapAt = 0;
            cancelPendingTap();
            suppressUntil = now + 450;
            ctrl.toggleAt(ct.clientX, ct.clientY);
          } else {
            lastTapAt = now; lastTapX = ct.clientX; lastTapY = ct.clientY;
          }
        } else {
          /* 드래그 스크롤·길게 누름은 탭이 아니다 → 뒤따르는 클릭이 전체화면을 열지 않게 막는다 */
          suppressUntil = now + 300;
        }
      }
    }
    view.addEventListener('touchend', endTouch, { passive: true });
    view.addEventListener('touchcancel', function () { pinch = null; drag = null; swipe = null; ctrl.endGesture(); }, { passive: true });

    /* PC 마우스: 확대 상태에서 드래그 이동(팬), 100%에서는 짧은 클릭만 탭으로 인정 */
    var mdown = null, mouseUpInfo = null;
    function onMouseMove(e) {
      if (!mdown) return;
      var dx = e.clientX - mdown.lx, dy = e.clientY - mdown.ly;
      mdown.lx = e.clientX; mdown.ly = e.clientY;
      if (Math.abs(e.clientX - mdown.sx) + Math.abs(e.clientY - mdown.sy) > 6) mdown.moved = true;
      if (mdown.moved && mdown.canPan) { if (e.cancelable) e.preventDefault(); ctrl.pan(dx, dy); }
    }
    function onMouseUp(e) {
      window.removeEventListener('mousemove', onMouseMove);
      window.removeEventListener('mouseup', onMouseUp);
      if (!mdown) return;
      var now = Date.now();
      if (mdown.moved) suppressUntil = now + 300;
      mouseUpInfo = { x: e.clientX, y: e.clientY, t: now, dur: now - mdown.t, moved: mdown.moved };
      mdown = null;
    }
    view.addEventListener('mousedown', function (e) {
      if (e.button !== 0) return;
      mdown = { lx: e.clientX, ly: e.clientY, sx: e.clientX, sy: e.clientY, moved: false, t: Date.now(), canPan: ctrl.getZoom() > 1.001 };
      window.addEventListener('mousemove', onMouseMove);
      window.addEventListener('mouseup', onMouseUp);
    });

    /* 탭/클릭: 한 번은 220ms 뒤 실행(일반 100%에서는 전체화면, 그 밖에는 확대·원복), 그 안에 다시 누르면(더블탭·더블클릭) 한 번만 토글 */
    img.addEventListener('click', function (e) {
      var now = Date.now();
      if (now < suppressUntil) return;
      var cx = e.clientX || 0, cy = e.clientY || 0;
      if (mouseUpInfo) {
        var gu = mouseUpInfo; mouseUpInfo = null;
        if (now - gu.t < 1200) {
          var movedDist = Math.abs(cx - gu.x) + Math.abs(cy - gu.y);
          /* 드래그였거나 너무 오래 누르고 있었으면(길게 누름) 탭으로 보지 않는다 */
          if (gu.moved || gu.dur > 650 || movedDist > 16) return;
        }
      }
      if (!cx && !cy) {
        var r0 = img.getBoundingClientRect();
        cx = r0.left + r0.width / 2; cy = r0.top + r0.height / 2;
      }
      if (now - lastClickAt < DBL_WINDOW) {
        var p = pendingPoint || { cx: cx, cy: cy };
        cancelPendingTap();
        ctrl.toggleAt(p.cx, p.cy);
        return;
      }
      cancelPendingTap();
      lastClickAt = now;
      pendingPoint = { cx: cx, cy: cy };
      singleTimer = setTimeout(function () {
        singleTimer = null; lastClickAt = 0;
        var q = pendingPoint; pendingPoint = null;
        if (q) ctrl.singleTap(q.cx, q.cy);
      }, SINGLE_TAP_DELAY);
    });
  }

  /* ── ⛶ 전체화면 보기 (CSS 모달 오버레이 · 브라우저 Fullscreen API 미사용) ── */
  function fsBaseWidth(img, view) {
    var cs = window.getComputedStyle(view);
    var padX = (parseFloat(cs.paddingLeft) || 0) + (parseFloat(cs.paddingRight) || 0);
    var padY = (parseFloat(cs.paddingTop) || 0) + (parseFloat(cs.paddingBottom) || 0);
    var vw = Math.max(10, view.clientWidth - padX);
    var vh = Math.max(10, view.clientHeight - padY);
    var ar = (img.naturalWidth && img.naturalHeight) ? (img.naturalWidth / img.naturalHeight) : 0.7483;
    return Math.max(10, Math.min(vw, vh * ar));
  }
  function applyFsZoom(opts) {
    var img = $('#fsImg'), view = $('#fsViewport');
    if (!img || !view || !img.getAttribute('src')) return;
    var z = State.fsZoom;
    var baseW = fsBaseWidth(img, view);
    img.style.width = Math.round(baseW * z) + 'px';
    img.classList.toggle('zoomed', z > 1);
    view.classList.toggle('zoomed', z > 1);
    updateZoomLabels();
    if (opts && opts.anchor) {
      anchorScroll(view, img, opts.anchor.fx, opts.anchor.fy, opts.anchor.cx, opts.anchor.cy);
    } else if (opts && opts.center) {
      view.scrollLeft = 0; view.scrollTop = 0;
    } else if (opts && opts.centerScroll) {
      requestAnimationFrame(function () {
        view.scrollLeft = Math.max(0, (view.scrollWidth - view.clientWidth) / 2);
        view.scrollTop = Math.max(0, (view.scrollHeight - view.clientHeight) / 2);
      });
    }
  }
  function setFsZoom(z, mode) {
    State.fsZoom = clampZoom(z);
    applyFsZoom(mode || false);
  }
  function renderFsArticles() {
    var box = $('#fsArticles');
    if (!box) return;
    var issue = curIssue();
    if (!issue || !issue.audioReady || !issueArticles(issue).length) {
      box.innerHTML = '<span class="fs-no-art">기사별 음원 없음</span>';
      return;
    }
    var list = issueArticles(issue);
    var idxs = pageArticleIndexes(issue, State.page);
    if (!idxs.length) {
      box.innerHTML = '<span class="fs-no-art">' + State.page + '쪽은 기사 음원이 없어요</span>';
      return;
    }
    var html = '';
    idxs.forEach(function (i) { html += chipHtml(list[i], i); });
    box.innerHTML = html;
    updateArticleUI();
  }
  function updateFsAudioUI() {
    var btn = $('#fsAudioToggle');
    if (btn) btn.textContent = player.paused ? '▶' : '❚❚';
    syncAudioUI();
  }
  function syncFullscreenPage() {
    if (!State.fs) return;
    var issue = curIssue();
    if (!issue) { closeFullscreen(true); return; }
    var img = $('#fsImg');
    var src = pageSrc(issue.id, State.page);
    if (img && (img.getAttribute('src') || '') !== src) img.src = src;
    if (img) img.alt = issue.title + ' ' + State.page + '쪽';
    updatePager();
    renderFsArticles();
    applyFsZoom({ center: true });
    updateFsAudioUI();
  }
  function openFullscreen() {
    if (State.fs) return;
    var issue = curIssue();
    if (!issue || State.tab !== 'read') return;
    var sv = $('#studentView');
    if (!sv || sv.hidden) return;
    State.fs = true;
    State.fsZoom = 1;
    State.fsScrollY = window.scrollY || window.pageYOffset || 0;
    document.documentElement.classList.add('fs-open');
    document.body.classList.add('fs-open');
    var ov = $('#fsOverlay');
    if (ov) ov.hidden = false;
    try { history.pushState({ tfkFullscreen: true }, ''); State.fsPushed = true; } catch (e) { State.fsPushed = false; }
    syncFullscreenPage();
    var c = $('#fsClose');
    if (c) { try { c.focus({ preventScroll: true }); } catch (e) { /* 무시 */ } }
  }
  function closeFullscreen(fromPop) {
    if (!State.fs) return;
    State.fs = false;
    State.fsZoom = 1;
    var ov = $('#fsOverlay');
    if (ov) ov.hidden = true;
    document.documentElement.classList.remove('fs-open');
    document.body.classList.remove('fs-open');
    var pushed = State.fsPushed;
    State.fsPushed = false;
    if (!fromPop && pushed) { try { history.back(); } catch (e) { /* 무시 */ } }
    if (!fromPop) { try { window.scrollTo(0, State.fsScrollY || 0); } catch (e) { /* 무시 */ } }
    var btn = $('#readFullscreen');
    if (btn) { try { btn.focus({ preventScroll: true }); } catch (e) { /* 무시 */ } }
  }
  function toggleMainAudio() {
    if (!player.paused) { player.pause(); return; }
    var issue = curIssue();
    if (!issue || !issue.audioReady) return;
    if (State.audioMode === 'chain' && curArticle() && !State.artEnded) {
      ensurePlay();              /* 이어 듣던 자리에서 계속 */
    } else {
      playChainFromPage(State.page);   /* 지금 쪽 첫 기사부터 0초로 */
    }
    syncAudioUI(); updateArticleUI();
  }
  function initFullscreen() {
    var ov = $('#fsOverlay');
    if (!ov || ov.__wired) return;
    ov.__wired = true;
    if ($('#fsClose')) $('#fsClose').addEventListener('click', function () { closeFullscreen(false); });
    if ($('#fsPrev')) $('#fsPrev').addEventListener('click', function () { setPage(State.page - 1); });
    if ($('#fsNext')) $('#fsNext').addEventListener('click', function () { setPage(State.page + 1); });
    if ($('#fsZoomIn')) $('#fsZoomIn').addEventListener('click', function () { setFsZoom(State.fsZoom + ZOOM_STEP, { centerScroll: true }); });
    if ($('#fsZoomOut')) $('#fsZoomOut').addEventListener('click', function () { setFsZoom(State.fsZoom - ZOOM_STEP, { centerScroll: true }); });
    if ($('#fsZoomLabel')) $('#fsZoomLabel').addEventListener('click', function () { setFsZoom(1, { center: true }); });
    if ($('#fsAudioToggle')) $('#fsAudioToggle').addEventListener('click', toggleMainAudio);
    if ($('#fsArticles')) $('#fsArticles').addEventListener('click', function (e) {
      var b = e.target.closest('.art-chip, .all-row');
      if (b) playArticleAt(Number(b.getAttribute('data-art')));
    });
    var img = $('#fsImg');
    if (img) img.addEventListener('load', function () { if (State.fs) applyFsZoom(State.fsZoom <= 1 ? { center: true } : false); });
    attachZoomPan($('#fsViewport'), img, makeViewCtrl('fs'));
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && State.fs) { e.preventDefault(); closeFullscreen(false); }
    });
    window.addEventListener('popstate', function () { if (State.fs) closeFullscreen(true); });
    window.addEventListener('resize', function () { if (State.fs) applyFsZoom(State.fsZoom <= 1 ? { center: true } : false); });
    document.addEventListener('visibilitychange', function () {
      if (!document.hidden && State.fs) applyFsZoom(State.fsZoom <= 1 ? { center: true } : false);
    });
  }

  function applyZoom(scrollCenter, anchor) {
    var img = $('#readerImg'), view = $('#readerViewport');
    if (!img) return;
    var z = State.zoom;
    img.style.width = (z * 100) + '%';
    img.classList.toggle('zoomed', z > 1);
    if (view) {
      view.style.justifyContent = z > 1 ? 'flex-start' : 'center';
      view.classList.toggle('zoomed', z > 1);
    }
    updateZoomLabels();
    if (view && anchor) {
      anchorScroll(view, img, anchor.fx, anchor.fy, anchor.cx, anchor.cy);
    } else if (scrollCenter && view) {
      requestAnimationFrame(function () {
        view.scrollLeft = Math.max(0, (view.scrollWidth - view.clientWidth) / 2);
        view.scrollTop = Math.max(0, (view.scrollHeight - view.clientHeight) / 2);
      });
    }
  }
  function setZoom(z, scrollCenter) {
    State.zoom = clampZoom(z);
    applyZoom(scrollCenter);
  }
  function updatePager() {
    var issue = issueById(State.currentId);
    if (!issue) return;
    var prev = $('#prevPage'), next = $('#nextPage');
    if (prev) prev.disabled = State.page <= 1;
    if (next) next.disabled = State.page >= issue.pages;
    if ($('#pageIndicator')) $('#pageIndicator').textContent = State.page + ' / ' + issue.pages;
    $$('#pageDots .dot').forEach(function (d) { d.classList.toggle('on', Number(d.getAttribute('data-page')) === State.page); });
    var fsInd = $('#fsPageIndicator');
    if (fsInd) fsInd.textContent = State.page + ' / ' + issue.pages;
    var fsPrev = $('#fsPrev'), fsNext = $('#fsNext');
    if (fsPrev) fsPrev.disabled = State.page <= 1;
    if (fsNext) fsNext.disabled = State.page >= issue.pages;
  }
  function setPage(n, opts) {
    var issue = issueById(State.currentId);
    if (!issue) return;
    opts = opts || {};
    n = Math.max(1, Math.min(issue.pages, n));
    if (n === State.page) return;
    State.page = n;
    /* 쪽을 넘기면 확대 배율·이동 위치를 기본(1×, 중앙)으로 깔끔하게 초기화 */
    State.zoom = 1;
    State.fsZoom = 1;
    var img = $('#readerImg');
    if (img) img.src = pageSrc(issue.id, n);
    applyZoom(false);
    updatePager();
    refreshArticles();
    var view = $('#readerViewport');
    if (view) { view.scrollTop = 0; view.scrollLeft = 0; }
    if (State.fs) syncFullscreenPage();
    if (!opts.fromAudio) syncAudioToPage(issue, n);
    else setTimeout(function () { if (State.page === n) syncAudioUI(); }, 0);
  }

  /* ── 📖 단어 학습 ───────────────────────────────────── */
  function speak(text, rate) {
    if (!('speechSynthesis' in window)) { toast('이 브라우저에서는 발음 듣기를 쓸 수 없어요.'); return; }
    try {
      window.speechSynthesis.cancel();
      var u = new SpeechSynthesisUtterance(text);
      u.lang = 'en-US';
      u.rate = rate || 0.85;
      var voices = window.speechSynthesis.getVoices() || [];
      var v = null;
      for (var i = 0; i < voices.length; i++) { if (/^en[-_]US/i.test(voices[i].lang) && /Google|Samantha|Aria|Jenny|Zira|Microsoft/i.test(voices[i].name)) { v = voices[i]; break; } }
      if (!v) for (var j = 0; j < voices.length; j++) { if (/^en/i.test(voices[j].lang)) { v = voices[j]; break; } }
      if (v) u.voice = v;
      window.speechSynthesis.speak(u);
    } catch (e) { toast('발음 듣기를 재생하지 못했어요.'); }
  }

  /* 화면을 그린 직후 자동으로 읽어 줄 때 쓴다.
     cancel() 바로 뒤에 speak()를 부르면 소리가 나지 않는 브라우저가 있어 아주 짧게 미룬다. */
  var speakTimer = null;
  function speakSoon(text, rate) {
    if (!text) return;
    clearTimeout(speakTimer);
    speakTimer = setTimeout(function () { speakTimer = null; speak(text, rate); }, 80);
  }
  /* 탭 이동·호수 전환처럼 화면이 바뀔 때 읽던 소리를 곧바로 멈춘다 */
  function stopSpeak() {
    clearTimeout(speakTimer);
    speakTimer = null;
    try { if ('speechSynthesis' in window) window.speechSynthesis.cancel(); } catch (e) { /* 무시 */ }
  }

  /* ── 본문 예문 표시·발음 도우미 ───────────────────── */
  function escapeRe(s) { return String(s).replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }

  /* 예문 속에서 해당 단어(굴절형 포함)를 찾아 굵게 강조한 HTML을 만든다 */
  function exampleHtml(w) {
    var s = (w && w.example) || '';
    if (!s) return '';
    var surface = (w.exampleWord || w.word || '').trim();
    var base = (w.word || '').trim();
    var hits = [];
    if (surface) hits.push(surface);
    if (base && base.toLowerCase() !== surface.toLowerCase()) hits.push(base);
    for (var i = 0; i < hits.length; i++) {
      var rx = new RegExp('(^|[^A-Za-z])(' + escapeRe(hits[i]) + ')(?![A-Za-z])', 'i');
      var m = rx.exec(s);
      if (m) {
        var start = m.index + m[1].length;
        var end = start + m[2].length;
        return esc(s.slice(0, start)) + '<span class="ex-hl">' + esc(s.slice(start, end)) + '</span>' + esc(s.slice(end));
      }
    }
    return esc(s);
  }

  function exampleBlock(w) {
    var s = (w && w.example) || '';
    if (!s) return '';
    return '<div class="fc-example-line" id="fcExampleHit" role="button" tabindex="0" ' +
        'aria-label="본문 예문 읽어 주기">' +
        '<span class="ex-text">' + exampleHtml(w) + '</span>' +
        '<span class="ex-say" aria-hidden="true">🔊</span>' +
      '</div>';
  }

  function speakExample(w) {
    if (!w || !w.example) return;
    speak(w.example, 1.0);
  }

  function vocabWords() {
    var cd = State.chapterData[State.currentId];
    return cd && cd.vocab ? cd.vocab.words : [];
  }
  function vocabStatusMap() {
    var my = State.myData[State.currentId];
    return (my && my.vocab) || {};
  }
  function wordKey(w) { return (w && (w.id || w.word)) || ''; }
  function wordIsPower(w) { return !!(w && (w.powerWord || w.power)); }
  function wordMeta(w) {
    var bits = [];
    if (w.section) bits.push(w.section);
    if (w.page) bits.push(w.page + '쪽');
    return bits.join(' · ');
  }
  function vocabSections(words) {
    var out = [];
    words.forEach(function (w) { if (w.section && out.indexOf(w.section) < 0) out.push(w.section); });
    return out;
  }
  function sectionVocab() {
    var words = vocabWords();
    if (!State.vocabSection || State.vocabSection === 'all') return words;
    return words.filter(function (w) { return w.section === State.vocabSection; });
  }
  /* 기사 전체(섹션 필터 밖 포함)에서 아직 가림막을 덮고 있는 모르는 단어 */
  function learningVocabAll() {
    var st = vocabStatusMap();
    return vocabWords().filter(function (w) { return st[wordKey(w)] === 'learning'; });
  }

  /* ── 모르는 단어 구간(10~19개씩) ────────────────────────
     체크한 모르는 단어를 10~19개 크기의 구간(1구간, 2구간, …)으로 자동 분배한다.
     · 아직 학습을 시작하지 않은 초기 체크 단계: 체크/해제할 때마다 규칙대로 다시 균등 분배
     · 학습을 시작한 뒤(완료된 구간이 있거나 학습 중): 기존 구간을 섞지 않고
       새로 체크한 단어는 맨 끝 구간에 넣는다(맨 끝 구간이 완료 상태면 새 구간을 만든다)
     · 구간과 완료 여부는 localStorage(tfk_vocab_chunks_v1_{userId})에 저장해 다음 날에도 이어진다 */
  function chunksStoreKey() { return 'tfk_vocab_chunks_v1_' + (ME && ME.id ? ME.id : 'anon'); }
  var chunkCache = { uid: null, preview: null, data: null };
  function chunkStoreLoad() {
    var uid = (ME && ME.id) ? ME.id : 'anon';
    var prev = !!State.preview;
    if (!chunkCache.data || chunkCache.uid !== uid || chunkCache.preview !== prev) {
      chunkCache = { uid: uid, preview: prev, data: {} };
      if (!prev && canWrite()) {
        try {
          var d = JSON.parse(localStorage.getItem(chunksStoreKey()) || '{}');
          if (d && typeof d === 'object' && !Array.isArray(d)) chunkCache.data = d;
        } catch (e) { chunkCache.data = {}; }
      }
    }
    return chunkCache.data;
  }
  function chunkStoreSave() {
    if (!chunkCache.data || State.preview || !canWrite()) return;
    try { localStorage.setItem(chunksStoreKey(), JSON.stringify(chunkCache.data)); } catch (e) { /* 무시 */ }
  }

  /* n개 → 구간 크기 배열. 1~19개면 1구간(n개). 20개 이상이면 k=floor(n/10)구간으로 균등 분배:
     base=floor(n/k), rem=n%k 일 때 앞 k-rem개 구간은 base개, 뒤 rem개 구간은 base+1개 */
  function splitChunkSizes(n) {
    if (n <= 0) return [];
    if (n <= 19) return [n];
    var k = Math.floor(n / 10);
    var base = Math.floor(n / k), rem = n % k;
    var out = [];
    for (var i = 0; i < k; i++) out.push(i < k - rem ? base : base + 1);
    return out;
  }
  function vocabLearningIdsAll() {
    var st = vocabStatusMap();
    return vocabWords().filter(function (w) { return st[wordKey(w)] === 'learning'; }).map(wordKey);
  }
  /* 저장된 구간을 지금 체크 상태(learning/known)와 맞춘다 */
  function syncChunks(issueId) {
    issueId = issueId || State.currentId;
    var store = chunkStoreLoad();
    var data = store[issueId];
    if (!data || !Array.isArray(data.chunks)) data = { chunks: [], started: false };
    var st = vocabStatusMap();
    data.chunks.forEach(function (c) {
      if (!Array.isArray(c.ids)) c.ids = [];
      c.ids = c.ids.filter(function (id) { return st[id] === 'learning' || st[id] === 'known'; });
    });
    data.chunks = data.chunks.filter(function (c) { return c.ids.length > 0; });
    var locked = !!data.started || data.chunks.some(function (c) { return !!c.done; });
    if (!locked) {
      var ids = vocabLearningIdsAll();
      var sizes = splitChunkSizes(ids.length);
      var chunks = [], p = 0;
      sizes.forEach(function (sz) {
        chunks.push({ ids: ids.slice(p, p + sz), done: false });
        p += sz;
      });
      data.chunks = chunks;
    } else {
      /* 이미 나눠져 학습 중: 기존 구간은 그대로 두고 새로 체크한 단어만 맨 끝 구간으로 */
      var inChunk = {};
      data.chunks.forEach(function (c) { c.ids.forEach(function (id) { inChunk[id] = true; }); });
      var newIds = vocabLearningIdsAll().filter(function (id) { return !inChunk[id]; });
      if (newIds.length) {
        var last = data.chunks[data.chunks.length - 1];
        if (last && !last.done) last.ids = last.ids.concat(newIds);
        else data.chunks.push({ ids: newIds.slice(), done: false });
      }
      /* 모르는 단어가 다시 생긴 구간은 아직 완료가 아니다 */
      data.chunks.forEach(function (c) {
        if (c.done && c.ids.some(function (id) { return st[id] === 'learning'; })) c.done = false;
      });
    }
    store[issueId] = data;
    chunkStoreSave();
    return data;
  }
  function nextChunkIndex(data) {
    if (!data || !Array.isArray(data.chunks)) return -1;
    for (var i = 0; i < data.chunks.length; i++) if (!data.chunks[i].done) return i;
    return -1;
  }
  function chunkLearningIds(chunk) {
    var st = vocabStatusMap();
    return (chunk && Array.isArray(chunk.ids) ? chunk.ids : []).filter(function (id) { return st[id] === 'learning'; });
  }
  function chunkQuizWords(chunk) {
    if (!chunk || !Array.isArray(chunk.ids)) return [];
    var out = [];
    chunk.ids.forEach(function (id) {
      var w = wordById(id);
      if (w && w.word && w.meaning && String(w.meaning).trim()) out.push(w);
    });
    return out;
  }
  /* 목록에서 선택된 구간. 따로 고르지 않았으면 다음 학습 차례(첫 번째 미완료 구간) */
  function selectedChunkIndex(data) {
    var n = data && Array.isArray(data.chunks) ? data.chunks.length : 0;
    if (!n) return -1;
    var sel = State.vocabChunkSel;
    if (typeof sel === 'number' && sel >= 0 && sel < n) return sel;
    return nextChunkIndex(data);
  }
  function filteredVocab() {
    var words = sectionVocab();
    var st = vocabStatusMap();
    if (State.vocabFilter === 'power') return words.filter(wordIsPower);
    if (State.vocabFilter === 'need') return words.filter(function (w) { return st[wordKey(w)] === 'learning'; });
    return words;
  }
  function wordById(id) {
    var words = vocabWords();
    for (var i = 0; i < words.length; i++) if (wordKey(words[i]) === id) return words[i];
    return null;
  }
  function quizWordPool() {
    return vocabWords().filter(function (w) { return w && w.word && w.meaning && String(w.meaning).trim(); });
  }

  /* 내가 '모르는 단어'로 체크한 단어 기록(기기 저장) — 단어 퀴즈는 이 안에서만 낸다 */
  function checkedStoreKey() { return 'tfk_checked_v1_' + (ME && ME.id ? ME.id : 'anon'); }
  function checkedMap() {
    try {
      var d = JSON.parse(localStorage.getItem(checkedStoreKey()) || '{}');
      return d && typeof d === 'object' ? d : {};
    } catch (e) { return {}; }
  }
  function checkedIds(issueId) {
    var a = checkedMap()[issueId];
    return Array.isArray(a) ? a : [];
  }
  function rememberChecked(issueId, id) {
    if (!issueId || !id) return;
    var m = checkedMap();
    var a = m[issueId] || [];
    if (a.indexOf(id) >= 0) return;
    a.push(id);
    m[issueId] = a;
    try { localStorage.setItem(checkedStoreKey(), JSON.stringify(m)); } catch (e) { /* 무시 */ }
  }
  function quizPoolWords() {
    var ids = [];
    (State.vocabQueue || []).forEach(function (id) { if (ids.indexOf(id) < 0) ids.push(id); });
    checkedIds(State.currentId).forEach(function (id) { if (ids.indexOf(id) < 0) ids.push(id); });
    var out = [];
    ids.forEach(function (id) {
      var w = wordById(id);
      if (w && w.word && w.meaning && String(w.meaning).trim()) out.push(w);
    });
    return out;
  }
  function quizTotal() { return Math.min(20, quizPoolWords().length); }

  function renderVocab() {
    var panel = $('#tab-vocab');
    if (!panel) return;
    if (State.vocabMode === 'card') renderVocabStudy(panel);
    else if (State.vocabMode === 'quiz') renderVocabQuiz(panel);
    else renderVocabList(panel);
  }

  /* ── 1단계: 단어·한글 뜻 목록 + 모르는 단어 체크 ──────── */
  function renderVocabList(panel) {
    var allWords = vocabWords();
    var words = sectionVocab();
    var st = vocabStatusMap();
    var known = words.filter(function (w) { return st[wordKey(w)] === 'known'; }).length;
    var learning = words.filter(function (w) { return st[wordKey(w)] === 'learning'; }).length;
    var learningAll = vocabWords().filter(function (w) { return st[wordKey(w)] === 'learning'; }).length;
    var powerN = words.filter(wordIsPower).length;
    var list = filteredVocab();
    var poolN = quizPoolWords().length;
    /* 단어 퀴즈는 기사의 모르는 단어를 모두 내려야 나온다(섹션 필터 밖 단어 포함) */
    var quizOk = learningAll === 0;

    /* 구간(10~19개씩) — 체크 상태가 바뀔 때마다 여기서 최신으로 맞춘다 */
    var chunkData = syncChunks(State.currentId);
    var chunks = chunkData.chunks || [];
    if (State.vocabChunkSel != null && (State.vocabChunkSel < 0 || State.vocabChunkSel >= chunks.length)) State.vocabChunkSel = null;
    var nextIdx = nextChunkIndex(chunkData);
    var selIdx = selectedChunkIndex(chunkData);
    var selChunk = selIdx >= 0 ? chunks[selIdx] : null;
    var selLearn = selChunk ? chunkLearningIds(selChunk).length : 0;
    var selQuizReady = !!(selChunk && !selChunk.done && selLearn === 0);
    var selQuizN = selQuizReady ? Math.min(10, chunkQuizWords(selChunk).length) : 0;
    var nextN = nextIdx >= 0 ? chunkLearningIds(chunks[nextIdx]).length : 0;
    var selLabel = selChunk && selLearn > 0 ? '(' + (selIdx + 1) + '구간 · ' + selLearn + '개)' : '(0개)';
    function ctaHtml(btnId) {
      if (selQuizReady) {
        return '<button type="button" class="btn primary vocab-cta" id="' + btnId + '">🎯 ' + (selIdx + 1) + '구간 단어 퀴즈 ' + selQuizN + '문제 풀기</button>';
      }
      return '<button type="button" class="btn primary vocab-cta" id="' + btnId + '"' + (selChunk && selLearn > 0 ? '' : ' disabled') + '>' +
        '📖 모르는 단어 학습하기 <span class="cta-n">' + selLabel + '</span></button>';
    }
    function onStartCta() {
      if (selQuizReady) { startChunkQuiz(selIdx); return; }
      startVocabStudy(selIdx);
    }
    var noteText;
    if (learningAll) {
      noteText = chunks.length > 1
        ? '체크한 모르는 단어 ' + learningAll + '개를 ' + chunks.length + '개 구간으로 나눴어요. 다음 차례는 ' + (nextIdx + 1) + '구간(' + nextN + '개)이에요.'
        : '체크한 ' + learningAll + '개 단어만 모아서 학습해요.';
    } else {
      noteText = '아직 체크한 단어가 없어요. 먼저 리스트에서 모르는 단어를 눌러 체크해 주세요.';
    }
    var chunksHtml = '';
    if (chunks.length > 1) {
      chunksHtml = '<div class="vocab-chunks" id="vocabChunks" aria-label="학습 구간 선택">' +
        '<span class="vocab-chunks-label">학습 구간</span>' +
        chunks.map(function (c, i) {
          var on = i === selIdx;
          return '<button type="button" class="chunk-chip' + (on ? ' on' : '') + (c.done ? ' done' : '') + '" data-chunk="' + i + '"' +
            ' aria-pressed="' + (on ? 'true' : 'false') + '">' + (i + 1) + '구간' + (c.done ? ' ✓' : '') + '</button>';
        }).join('') +
        '</div>';
    }

    var secCounts = {};
    allWords.forEach(function (w) { secCounts[w.section] = (secCounts[w.section] || 0) + 1; });
    var options = '<option value="all">전체 기사 (' + allWords.length + ')</option>' +
      vocabSections(allWords).map(function (sec) {
        return '<option value="' + esc(sec) + '"' + (State.vocabSection === sec ? ' selected' : '') + '>' + esc(sec) + ' (' + secCounts[sec] + ')</option>';
      }).join('');

    var html =
      '<div class="vocab-study-bar">' +
        ctaHtml('vocabStartStudy') +
        (quizOk && poolN
          ? '<button type="button" class="btn vocab-cta-2nd" id="vocabQuizStart">🎯 단어 퀴즈 ' + quizTotal() + '문제 풀기</button>'
          : '') +
        '<span class="vocab-progress"><b>외운 단어 ' + known + '</b> / ' + words.length + '</span>' +
      '</div>' +
      (learningAll
        ? '<p class="vocab-note" id="vocabReadyNote">' + esc(noteText) + '</p>'
        : '<p class="vocab-empty-note" id="vocabEmptyNote">' + esc(noteText) + '</p>') +
      '<div class="vocab-bar">' +
        '<select id="vocabSection" class="vocab-select" aria-label="기사 섹션 선택">' + options + '</select>' +
        '<button type="button" class="chip' + (State.vocabFilter === 'all' ? ' on' : '') + '" data-vfilter="all">전체 ' + words.length + '</button>' +
        '<button type="button" class="chip' + (State.vocabFilter === 'power' ? ' on' : '') + '" data-vfilter="power">⭐ Power Words ' + powerN + '</button>' +
        '<button type="button" class="chip' + (State.vocabFilter === 'need' ? ' on' : '') + '" data-vfilter="need">🔁 모르는 단어 ' + learning + '</button>' +
        '<span class="vocab-hint">' + (State.vocabFilter === 'need' ? '체크한 모르는 단어만 보여요' : '모르는 단어를 누르면 체크돼요') + '</span>' +
      '</div>' +
      chunksHtml +
      '<div id="vocabBody"></div>' +
      '<div class="vocab-study-bar vocab-study-bar-bottom" id="vocabBottomBar">' +
        ctaHtml('vocabStartStudyBottom') +
        (quizOk && poolN
          ? '<button type="button" class="btn vocab-cta-2nd" id="vocabQuizStartBottom">🎯 단어 퀴즈 ' + quizTotal() + '문제 풀기</button>'
          : '') +
        (learningAll
          ? '<span class="vocab-bottom-note" id="vocabBottomNote">' + esc(noteText) + '</span>'
          : '<span class="vocab-bottom-note" id="vocabEmptyNoteBottom">' + esc(noteText) + '</span>') +
      '</div>';
    panel.innerHTML = html;
    panel.onclick = null;

    var startBtn = $('#vocabStartStudy', panel);
    if (startBtn) startBtn.addEventListener('click', onStartCta);
    var startBtnBottom = $('#vocabStartStudyBottom', panel);
    if (startBtnBottom) startBtnBottom.addEventListener('click', onStartCta);
    var quizBtn = $('#vocabQuizStart', panel);
    if (quizBtn) quizBtn.addEventListener('click', startVocabQuiz);
    var quizBtnBottom = $('#vocabQuizStartBottom', panel);
    if (quizBtnBottom) quizBtnBottom.addEventListener('click', startVocabQuiz);
    $$('.chunk-chip', panel).forEach(function (b) {
      b.addEventListener('click', function () {
        State.vocabChunkSel = Number(b.getAttribute('data-chunk'));
        renderVocab();
      });
      /* 누르는 동안 눌림 효과(:active가 터치에서 늦게 뜨는 기기를 위해 class로도 표시) */
      ['pointerdown', 'touchstart'].forEach(function (ev) {
        b.addEventListener(ev, function () { b.classList.add('pressing'); }, { passive: true });
      });
      ['pointerup', 'pointercancel', 'pointerleave', 'touchend', 'touchcancel'].forEach(function (ev) {
        b.addEventListener(ev, function () { b.classList.remove('pressing'); }, { passive: true });
      });
    });
    $$('[data-vfilter]', panel).forEach(function (b) {
      b.addEventListener('click', function () {
        State.vocabFilter = b.getAttribute('data-vfilter');
        State.vocabIndex = 0;
        renderVocab();
      });
    });
    var secSel = $('#vocabSection', panel);
    if (secSel) secSel.addEventListener('change', function () {
      State.vocabSection = secSel.value || 'all';
      State.vocabIndex = 0;
      renderVocab();
    });

    var body = $('#vocabBody');
    if (!list.length) {
      body.innerHTML = '<div class="card"><p class="empty">' + (State.vocabFilter === 'need'
        ? '아직 모르는 단어로 체크한 단어가 없어요. [전체]에서 체크해 보세요.'
        : '이 기사 섹션에는 단어가 없어요.') + '</p></div>';
      return;
    }

    body.innerHTML = '<div class="vocab-list">' + list.map(function (w) {
      var s = st[wordKey(w)];
      var on = s === 'learning';
      var badge = s === 'known' ? '<span class="w-status known">외웠어요</span>' : '';
      var pos = posKo(w.pos);
      var meta = wordMeta(w);
      return '<div class="word-row checkable' + (on ? ' checked' : '') + '" data-word="' + esc(w.word) + '" data-id="' + esc(wordKey(w)) + '"' +
        ' role="checkbox" tabindex="0" aria-checked="' + (on ? 'true' : 'false') + '" aria-label="' + esc(w.word) + ' 모르는 단어로 체크">' +
        '<span class="w-check" aria-hidden="true">✓</span>' +
        '<div class="w-main">' +
          '<div class="w-head"><span class="w-word">' + esc(w.word) + '</span>' +
            (pos ? '<span class="w-pos">' + esc(pos) + '</span>' : '') + (wordIsPower(w) ? '<span class="power-badge">⭐ Power Word</span>' : '') + '</div>' +
          '<div class="w-meaning">' + esc(w.meaning) + '</div>' +
          (w.example ? '<div class="w-example">' + exampleHtml(w) + '</div>' : '') +
          (meta ? '<div class="w-meta">' + esc(meta) + '</div>' : '') +
        '</div>' +
        '<div class="w-side"><button type="button" class="speak-btn" data-say="' + esc(w.word) + '" aria-label="' + esc(w.word) + ' 발음 듣기">🔊</button>' + badge + '</div>' +
      '</div>';
    }).join('') + '</div>';

    body.onclick = function (e) {
      var say = e.target.closest('[data-say]');
      if (say) { e.stopPropagation(); speak(say.getAttribute('data-say')); return; }
      var row = e.target.closest('.word-row');
      if (row) toggleUnknown(row.getAttribute('data-id'));
    };
    body.onkeydown = function (e) {
      var row = e.target.closest('.word-row');
      if (!row) return;
      if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggleUnknown(row.getAttribute('data-id')); }
    };
  }

  function toggleUnknown(wordId) {
    var w = wordById(wordId);
    if (!w) return;
    var st = vocabStatusMap();
    setWordStatus(w, st[wordId] === 'learning' ? null : 'learning');
    State.vocabChunkSel = null;   /* 목록에서 체크를 바꿨으면 다시 '다음 차례' 구간이 기본 선택 */
    renderVocab();
  }

  /* ── 2단계: 체크한 모르는 단어만 클래스카드식 가림막 학습 ──
     구간(1구간, 2구간, …)별로 따로 학습한다. 지정하지 않으면 다음 차례(첫 번째 미완료) 구간. */
  function startVocabStudy(chunkIdx) {
    var data = syncChunks(State.currentId);
    var chunks = data.chunks || [];
    if (!chunks.length) { toast('먼저 리스트에서 모르는 단어를 체크해 주세요.', ''); return; }
    var idx = (typeof chunkIdx === 'number' && chunkIdx >= 0 && chunkIdx < chunks.length) ? chunkIdx : selectedChunkIndex(data);
    if (idx < 0 || idx >= chunks.length) { toast('먼저 리스트에서 모르는 단어를 체크해 주세요.', ''); return; }
    var chunk = chunks[idx];
    var ids = chunkLearningIds(chunk);
    /* 이 구간의 모르는 단어가 이미 0개면 바로 구간 퀴즈로 */
    if (!ids.length) { startChunkQuiz(idx); return; }
    if (!data.started) { data.started = true; chunkStoreSave(); }
    State.vocabChunk = idx;
    State.vocabChunkSel = idx;
    State.vocabMode = 'card';
    State.vocabQueue = ids.filter(function (id, i, arr) { return arr.indexOf(id) === i; });
    State.vocabQueue.forEach(function (id) { rememberChecked(State.currentId, id); });
    State.vocabIndex = 0;
    State.vocabStudyDone = 0;
    State.vocabSpeakNext = true;
    renderVocab();
    window.scrollTo({ top: 0, behavior: 'auto' });
  }

  function leaveVocabStudy() {
    State.vocabMode = 'list';
    State.vocabSpeakNext = false;
    State.vocabChunkSel = null;   /* 목록으로 돌아오면 다시 '다음 차례' 구간이 기본 선택 */
    renderVocab();
  }

  function renderVocabStudy(panel) {
    var queue = State.vocabQueue || [];
    if (State.vocabIndex >= queue.length) {
      if (!queue.length) { leaveVocabStudy(); return; }
      /* 한 바퀴를 다 돌았다. 이 구간에 아직 모르는(learning) 단어가 남아 있으면
         확인 창 없이 바로 그 단어들만 다시 큐로 묶어 이어서 학습한다. */
      var data = syncChunks(State.currentId);
      var chunk = (typeof State.vocabChunk === 'number') ? data.chunks[State.vocabChunk] : null;
      var rest = chunkLearningIds(chunk);
      if (rest.length) {
        State.vocabQueue = rest;
        State.vocabIndex = 0;
        State.vocabSpeakNext = true;
        renderVocabStudy(panel);
        return;
      }
      /* 모르는 단어가 0개가 되었으면 확인 창 없이 바로 이 구간의 단어 퀴즈(최대 10문항) */
      startChunkQuiz(State.vocabChunk);
      return;
    }
    var w = wordById(queue[State.vocabIndex]);
    if (!w) { State.vocabIndex += 1; renderVocabStudy(panel); return; }

    var st = vocabStatusMap();
    var known = st[wordKey(w)] === 'known';
    var meta = wordMeta(w);
    var pos = posKo(w.pos);
    var chunkLabel = (typeof State.vocabChunk === 'number') ? ' · ' + (State.vocabChunk + 1) + '구간' : '';

    panel.innerHTML =
      '<div class="study-head">' +
        '<button type="button" class="btn small ghost" id="vocabBack">← 목록으로 돌아가기</button>' +
        '<span class="study-title" id="vocabStudyTitle">📖 모르는 단어 학습' + chunkLabel + '</span>' +
        '<span class="study-meta" id="vocabStudyMeta">' + (State.vocabIndex + 1) + ' / ' + queue.length + ' · ✓ 외운 ' + State.vocabStudyDone + '개</span>' +
      '</div>' +
      '<div class="flashcard-wrap">' +
        '<div class="flashcard vocab-card" id="flashcard">' +
          '<div class="fc-top"><span>' + (State.vocabIndex + 1) + ' / ' + queue.length + '</span>' +
            '<span class="v-badge ' + (known ? 'known' : 'learning') + '" id="vBadge">' + (known ? '✓ 아는 단어' : '🔁 모르는 단어') + '</span></div>' +
          '<div class="fc-word-row">' +
            '<div class="fc-word" id="fcWordHit" role="button" tabindex="0" aria-label="' + esc(w.word) + ' 발음 다시 듣기">' + esc(w.word) + '</div>' +
            '<button type="button" class="speak-btn fc-say" data-say="' + esc(w.word) + '" aria-label="' + esc(w.word) + ' 발음 듣기">🔊</button>' +
          '</div>' +
          exampleBlock(w) +
          (pos ? '<div class="fc-pos">' + esc(pos) + '</div>' : '') +
          (meta ? '<div class="fc-meta">' + esc(meta) + '</div>' : '') +
          '<div class="v-reveal" id="vReveal">' +
            '<div class="v-body">' +
              '<div class="v-label">한글 뜻</div>' +
              '<div class="fc-meaning">' + esc(w.meaning) + '</div>' +
              (w.meaningEn ? '<div class="fc-meaning-en">' + esc(w.meaningEn) + '</div>' : '') +
              (w.exampleKo ? '<div class="fc-example-ko">' + esc(w.exampleKo) + '</div>' : '') +
            '</div>' +
            '<div class="v-cover" id="vCover" role="button" tabindex="0" aria-label="가림막을 아래로 내려 뜻 보기" aria-expanded="false">' +
              '<div class="v-cover-main">' +
                '<span class="v-cover-icon">↓</span>' +
                '<span class="v-cover-text">아래로 내려서 뜻 보기</span>' +
                '<span class="v-cover-sub">끝까지 내리면 아는 단어 · 다시 덮으면 모르는 단어</span>' +
              '</div>' +
            '</div>' +
            '<div class="v-handle" id="vHandle" role="button" tabindex="0" aria-label="가림막을 다시 덮거나 내리기"><span class="v-handle-icon" id="vHandleIcon">▼</span><span class="v-handle-text" id="vHandleText">뜻 보기</span></div>' +
          '</div>' +
        '</div>' +
        '<div class="fc-nav">' +
          '<button type="button" class="btn" id="fcPrev">◀ 이전</button>' +
          '<div class="fc-actions">' +
            '<button type="button" class="btn ghost" id="vToggle">↓ 뜻 끝까지 내리기</button>' +
            '<button type="button" class="btn ghost" id="fcSayBtn" data-say="' + esc(w.word) + '">🔊 다시 듣기</button>' +
            '<button type="button" class="btn teal" id="fcKnown">✓ 아는 단어</button>' +
          '</div>' +
          '<button type="button" class="btn primary" id="fcNext">다음 ▶</button>' +
        '</div>' +
        '<p class="fc-swipe-hint" id="fcSwipeHint">👈 카드를 왼쪽으로 밀면 다음 단어 · 오른쪽으로 밀면 이전 단어</p>' +
      '</div>';

    panel.onclick = function (e) {
      var say = e.target.closest('[data-say]');
      if (say) { e.stopPropagation(); speak(say.getAttribute('data-say')); return; }
      var id = e.target.closest('button') ? e.target.closest('button').id : '';
      if (id === 'vocabBack') { leaveVocabStudy(); return; }
      if (id === 'fcPrev') { stepVocab(-1); return; }
      if (id === 'fcNext') { stepVocab(1); return; }
      if (id === 'fcKnown') { setWordStatus(w, 'known'); stepVocab(1); return; }
    };

    wireVocabCover(panel, w);

    /* 카드가 펼쳐지자마자 자동 발음 (사용자 클릭 흐름 안에서 호출) */
    if (State.vocabSpeakNext) {
      State.vocabSpeakNext = false;
      speak(w.word);
    }
  }

  /* 클래스카드식 가림막: 아래로 내리면 뜻이 드러나고, 위로 쓸어 올리면 다시 덮여 모르는 단어가 된다.
     같은 카드 위에서 가로로 밀면 다음(←)/이전(→) 카드로 넘어간다.
     제스처는 버튼을 뺀 플래시카드 전체(뜻 보기/뜻 영역/손잡이/단어·예문 위 여백)에서 받는다. */
  function wireVocabCover(panel, w) {
    var card = $('#flashcard', panel);
    var reveal = $('#vReveal', panel);
    var cover = $('#vCover', panel);
    var handle = $('#vHandle', panel);
    if (!card || !reveal || !cover) return;
    var H = Math.max(60, reveal.clientHeight || cover.offsetHeight || 0);
    var open = false, dragging = false, startY = 0, startX = 0, startOffset = 0, moved = 0, startT = 0, onHandle = false, onCover = false;
    var downTarget = null;
    /* 손가락이 처음 움직인 방향을 10px에서 정한다: 가로면 카드 넘기기, 세로면 가림막, 8px 미만이면 탭 */
    var AXIS_LOCK = 10, SWIPE_MIN = 45, TAP_MAX = 8;
    var axis = null;  /* null | 'x' | 'y' */
    var toggleBtn = $('#vToggle', panel);
    var handleText = $('#vHandleText', panel);
    var handleIcon = $('#vHandleIcon', panel);

    function paint(px) { cover.style.transform = 'translateY(' + px + 'px)'; }
    /* 가로로 끌리는 카드: 손가락을 따라 살짝만 밀린다(카드가 사라지지 않게) */
    function paintSwipe(dx) {
      var shift = Math.max(-120, Math.min(120, dx * 0.35));
      card.style.transform = 'translateX(' + shift.toFixed(1) + 'px)';
    }
    function settleSwipe() {
      card.classList.remove('swiping');
      card.classList.add('settling');
      card.style.transform = '';
      window.setTimeout(function () { card.classList.remove('settling'); }, 240);
    }
    function label() {
      if (toggleBtn) toggleBtn.textContent = open ? '↑ 다시 덮기' : '↓ 뜻 끝까지 내리기';
      if (handleText) handleText.textContent = open ? '다시 덮기' : '뜻 보기';
      if (handleIcon) handleIcon.textContent = open ? '▲' : '▼';
    }

    function setOpen(next, silent) {
      var prevStatus = vocabStatusMap()[wordKey(w)] || null;
      open = !!next;
      cover.classList.toggle('open', open);
      cover.setAttribute('aria-expanded', open ? 'true' : 'false');
      reveal.classList.toggle('open', open);
      paint(open ? H : 0);
      label();
      setWordStatus(w, open ? 'known' : 'learning');
      paintVocabBadge(w);
      if (!silent && prevStatus !== (open ? 'known' : 'learning')) {
        toast(open ? '✓ 아는 단어로 저장했어요' : '🔁 모르는 단어로 되돌렸어요', open ? 'ok' : '');
      }
    }

    function onDown(e) {
      if (e.pointerType === 'mouse' && e.button !== 0) return;
      if (e.target.closest && e.target.closest('button')) return;  /* 발음 버튼 등은 그대로 누르게 */
      dragging = true; moved = 0; axis = null; startY = e.clientY; startX = e.clientX; downTarget = e.target;
      startOffset = open ? H : 0; startT = Date.now();
      onHandle = !!(handle && (e.target === handle || handle.contains(e.target)));
      onCover = !!(e.target === cover || (cover.contains && cover.contains(e.target)));
      cover.classList.add('dragging');
      if (handle) handle.classList.toggle('dragging', onHandle);
      card.classList.remove('settling');
      try { card.setPointerCapture(e.pointerId); } catch (err) { /* 무시 */ }
      e.preventDefault();
    }
    function onMove(e) {
      if (!dragging) return;
      var dx = e.clientX - startX;
      var dy = e.clientY - startY;
      var adx = Math.abs(dx), ady = Math.abs(dy);
      if (adx > moved) moved = adx;
      if (ady > moved) moved = ady;
      if (!axis && (adx >= AXIS_LOCK || ady >= AXIS_LOCK)) {
        axis = adx > ady ? 'x' : 'y';
        if (axis === 'x') {  /* 가로 → 가림막은 그대로 두고 카드만 따라 움직인다 */
          cover.classList.remove('dragging');
          if (handle) handle.classList.remove('dragging');
          card.classList.add('swiping');
          paint(open ? H : 0);
        }
      }
      if (axis === 'x') {
        paintSwipe(dx);
        e.preventDefault();
        return;
      }
      paint(Math.min(H, Math.max(0, startOffset + dy)));
      e.preventDefault();
    }
    function onUp(e) {
      if (!dragging) return;
      dragging = false;
      cover.classList.remove('dragging');
      if (handle) handle.classList.remove('dragging');
      var dx = e.clientX - startX;
      var dy = e.clientY - startY;
      var dt = Date.now() - startT;
      var px = Math.min(H, Math.max(0, startOffset + dy));
      if (axis === 'x') {  /* 가로 스와이프: 왼쪽으로 밀면 다음 카드, 오른쪽으로 밀면 이전 카드 */
        var queueLen = (State.vocabQueue || []).length;
        settleSwipe();
        if (moved < TAP_MAX) { axis = null; return; }
        if (dx <= -SWIPE_MIN && State.vocabIndex < queueLen) { stepVocab(1); return; }
        if (dx >= SWIPE_MIN && State.vocabIndex > 0) { stepVocab(-1); return; }
        return;  /* 짧은 가로 밀기·첫/끝 카드 → 제자리 */
      }
      if (moved < TAP_MAX) {  /* 탭 */
        if (onHandle) { setOpen(!open); return; }
        /* 단어를 탭하면 단어 발음, 예문을 탭하면 본문 문장 발음 (드래그와 구별) */
        var exHit = downTarget && downTarget.closest ? downTarget.closest('#fcExampleHit') : null;
        if (exHit) { speakExample(w); return; }
        var wordHit = downTarget && downTarget.closest ? downTarget.closest('#fcWordHit') : null;
        if (wordHit) { speak(w.word); return; }
        if (!open && onCover) { setOpen(true); return; }  /* 닫힌 가림막을 탭 → 뜻 보기 */
        paint(open ? H : 0);  /* 열린 뜻 영역 탭은 아무 일도 하지 않음 */
        return;
      }
      if (open) {
        /* 위로 올린 거리: 절반을 넘거나 빠르게 위로 쓱 밀면 덮는다 */
        var up = startOffset - px;
        var flickUp = dy <= -30 && dt <= 500;
        if (up >= H * 0.33 || flickUp) setOpen(false);
        else paint(H);
      } else {
        var flickDown = dy >= 30 && dt <= 500;
        if (px >= H * 0.5 || flickDown) setOpen(true);
        else paint(0);
      }
    }
    function onCancel() {
      if (!dragging) return;
      dragging = false;
      cover.classList.remove('dragging');
      if (handle) handle.classList.remove('dragging');
      if (axis === 'x') settleSwipe();
      paint(open ? H : 0);
    }

    card.addEventListener('pointerdown', onDown);
    card.addEventListener('pointermove', onMove);
    card.addEventListener('pointerup', onUp);
    card.addEventListener('pointercancel', onCancel);

    /* 키보드: 단어·예문 영역에서 Enter/Space 로 발음 */
    var wordHitEl = $('#fcWordHit', panel);
    var exHitEl = $('#fcExampleHit', panel);
    function sayKey(handler) {
      return function (e) {
        if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); e.stopPropagation(); handler(); }
      };
    }
    if (wordHitEl) wordHitEl.addEventListener('keydown', sayKey(function () { speak(w.word); }));
    if (exHitEl) exHitEl.addEventListener('keydown', sayKey(function () { speakExample(w); }));

    function onKey(e) {
      if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); setOpen(!open); }
    }
    cover.addEventListener('keydown', onKey);
    if (handle) handle.addEventListener('keydown', onKey);
    if (toggleBtn) toggleBtn.addEventListener('click', function (e) { e.stopPropagation(); setOpen(!open); });
  }

  function paintVocabBadge(w) {
    var badge = $('#vBadge');
    if (badge) {
      var isKnown = vocabStatusMap()[wordKey(w)] === 'known';
      badge.className = 'v-badge ' + (isKnown ? 'known' : 'learning');
      badge.textContent = isKnown ? '✓ 아는 단어' : '🔁 모르는 단어';
    }
    var m = $('#vocabStudyMeta');
    if (m) m.textContent = (State.vocabIndex + 1) + ' / ' + (State.vocabQueue || []).length + ' · ✓ 외운 ' + State.vocabStudyDone + '개';
  }

  function stepVocab(delta) {
    var len = (State.vocabQueue || []).length;
    if (!len) return;
    State.vocabIndex += delta;
    if (State.vocabIndex < 0) State.vocabIndex = 0;
    State.vocabSpeakNext = true;
    renderVocab();
  }

  /* ── 3단계: 구간 단어 확인 퀴즈 (구간당 최대 10문항) ──
     그 구간 단어에서만 출제하고, 구간 단어가 10개 미만이면 있는 개수만큼 낸다.
     오답 보기 3개는 같은 챕터 단어 풀에서 채워 4지선다를 유지한다. */
  function buildChunkQuiz(chunkIdx) {
    var data = syncChunks(State.currentId);
    var chunk = data.chunks[chunkIdx];
    var words = shuffle(chunkQuizWords(chunk));
    var chosen = words.slice(0, Math.min(10, words.length));
    var meanings = [];
    quizWordPool().forEach(function (w) { if (meanings.indexOf(w.meaning) < 0) meanings.push(w.meaning); });
    return chosen.map(function (w) {
      var distract = shuffle(meanings.filter(function (m) { return m !== w.meaning; })).slice(0, 3);
      var choices = shuffle([w.meaning].concat(distract));
      return { id: wordKey(w), word: w.word, meaning: w.meaning, choices: choices, answer: choices.indexOf(w.meaning) };
    });
  }

  function startChunkQuiz(chunkIdx) {
    var data = syncChunks(State.currentId);
    var idx = typeof chunkIdx === 'number' ? chunkIdx : State.vocabChunk;
    if (idx == null || idx < 0 || idx >= (data.chunks || []).length) { State.vocabMode = 'list'; renderVocab(); return; }
    var items = buildChunkQuiz(idx);
    if (!items.length) {
      toast('이 구간에는 퀴즈로 낼 단어가 없어요.', 'bad');
      State.vocabMode = 'list';
      renderVocab();
      return;
    }
    if (!data.started) { data.started = true; chunkStoreSave(); }
    State.vocabChunk = idx;
    State.vocabMode = 'quiz';
    State.vocabQuiz = { items: items, index: 0, answers: [], done: false, speak: true, chunk: idx, chunkQuiz: true };
    renderVocab();
    window.scrollTo({ top: 0, behavior: 'auto' });
  }

  function finishChunkQuiz(q) {
    if (!q || !q.chunkQuiz) return;
    var data = syncChunks(State.currentId);
    var ch = data.chunks[q.chunk];
    if (ch) { ch.done = true; chunkStoreSave(); }
    State.vocabChunkSel = null;   /* 목록에서는 다음 미완료 구간이 기본 선택 */
  }

  /* ── 체크했던 단어 전체로 내는 단어 퀴즈 (최대 20문항) ── */
  function buildVocabQuiz() {
    var pool = quizPoolWords();
    if (!pool.length) return [];
    var LIMIT = Math.min(20, pool.length);
    var queue = State.vocabQueue || [];
    var session = [];
    queue.forEach(function (id) {
      for (var i = 0; i < pool.length; i++) {
        if (wordKey(pool[i]) === id && session.indexOf(pool[i]) < 0) session.push(pool[i]);
      }
    });
    var rest = shuffle(pool.filter(function (w) { return session.indexOf(w) < 0; }));
    var chosen = shuffle(session).slice(0, LIMIT);
    while (chosen.length < LIMIT && rest.length) chosen.push(rest.shift());
    chosen = shuffle(chosen);

    /* 오답 보기 3개는 같은 챕터 단어장 뜻에서 채운다(체크 단어가 적어도 4지선다 유지) */
    var meanings = [];
    quizWordPool().forEach(function (w) { if (meanings.indexOf(w.meaning) < 0) meanings.push(w.meaning); });
    return chosen.map(function (w) {
      var distract = shuffle(meanings.filter(function (m) { return m !== w.meaning; })).slice(0, 3);
      var choices = shuffle([w.meaning].concat(distract));
      return { id: wordKey(w), word: w.word, meaning: w.meaning, choices: choices, answer: choices.indexOf(w.meaning) };
    });
  }

  function startVocabQuiz() {
    var items = buildVocabQuiz();
    if (!items.length) { toast('모르는 단어로 체크한 단어가 없어요. 먼저 리스트에서 체크해 주세요.', 'bad'); return; }
    State.vocabMode = 'quiz';
    State.vocabQuiz = { items: items, index: 0, answers: [], done: false, speak: true };
    renderVocab();
    window.scrollTo({ top: 0, behavior: 'auto' });
  }

  function vocabQuizCorrect(q) {
    var n = 0;
    q.answers.forEach(function (a) { if (a && a.correct) n += 1; });
    return n;
  }

  function renderVocabQuiz(panel) {
    var q = State.vocabQuiz;
    if (!q) { State.vocabMode = 'list'; renderVocabList(panel); return; }
    if (q.done) { renderVocabQuizResult(panel); return; }
    var total = q.items.length;
    var item = q.items[q.index];
    var ans = q.answers[q.index];
    var answered = !!ans;
    var score = vocabQuizCorrect(q);
    var pct = Math.round((q.index + (answered ? 1 : 0)) / total * 100);

    var opts = item.choices.map(function (txt, i) {
      var cls = 'quiz-opt';
      if (answered) {
        if (txt === item.meaning) cls += ' correct';
        else if (i === ans.choice) cls += ' wrong';
        else cls += ' dim';
      }
      return '<button type="button" class="' + cls + '" data-vcho="' + i + '"' + (answered ? ' disabled' : '') + '>' +
        '<span class="num">' + (i + 1) + '</span><span>' + esc(txt) + '</span></button>';
    }).join('');

    panel.innerHTML =
      '<div class="study-head">' +
        '<button type="button" class="btn small ghost" id="vocabBack">← 목록으로 돌아가기</button>' +
        '<span class="study-title" id="vocabQuizTitle">' + (q.chunkQuiz ? '🎯 ' + (q.chunk + 1) + '구간 단어 퀴즈' : '🎯 단어 퀴즈') + '</span>' +
        '<span class="study-meta">' + total + '문항 · 맞힌 ' + score + '개</span>' +
      '</div>' +
      '<div class="quiz-wrap"><div class="card">' +
        '<div class="quiz-progress"><i style="width:' + pct + '%"></i></div>' +
        '<div class="quiz-meta"><span>문제 ' + (q.index + 1) + ' / ' + total + '</span><span>' + score + '개 맞힘</span></div>' +
        '<div class="vq-word-row"><span class="vq-word">' + esc(item.word) + '</span>' +
          '<button type="button" class="speak-btn" data-say="' + esc(item.word) + '" aria-label="' + esc(item.word) + ' 발음 듣기">🔊</button></div>' +
        '<p class="vq-q">이 단어의 뜻은?</p>' +
        '<div class="quiz-options">' + opts + '</div>' +
        (answered
          ? '<div class="quiz-explain' + (ans.correct ? ' correct' : '') + '"><b>' + (ans.correct ? '⭕ 정답이에요!' : '❌ 아쉬워요. 정답은 "' + esc(item.meaning) + '"') + '</b></div>' +
            '<div class="quiz-next"><button type="button" class="btn primary" id="vqNext">' + (q.index + 1 < total ? '다음 문제 ▶' : '결과 보기 ▶') + '</button></div>'
          : '') +
      '</div></div>';

    panel.onclick = function (e) {
      var say = e.target.closest('[data-say]');
      if (say) { e.stopPropagation(); speak(say.getAttribute('data-say')); return; }
      var opt = e.target.closest('[data-vcho]');
      if (opt) { answerVocabQuiz(Number(opt.getAttribute('data-vcho'))); return; }
      var id = e.target.closest('button') ? e.target.closest('button').id : '';
      if (id === 'vocabBack') { leaveVocabStudy(); return; }
      if (id === 'vqNext') {
        if (q.index + 1 < total) { q.index += 1; q.speak = true; renderVocab(); }
        else { q.done = true; finishChunkQuiz(q); renderVocab(); }
      }
    };

    if (q.speak) { q.speak = false; speak(item.word); }
  }

  function answerVocabQuiz(display) {
    var q = State.vocabQuiz;
    if (!q || q.done || q.answers[q.index]) return;
    var item = q.items[q.index];
    q.answers[q.index] = { choice: display, correct: item.choices[display] === item.meaning };
    renderVocab();
  }

  function renderVocabQuizResult(panel) {
    var q = State.vocabQuiz;
    var total = q.items.length;
    var score = vocabQuizCorrect(q);
    var wrong = q.items.filter(function (it, i) { return !(q.answers[i] && q.answers[i].correct); });
    var pct = total ? Math.round(score / total * 100) : 0;
    var msg = pct >= 90 ? '완벽해요! 단어를 아주 잘 알고 있어요.'
      : pct >= 70 ? '아주 잘했어요! 조금만 더 다듬어 봐요.'
      : pct >= 50 ? '잘했어요. 틀린 단어를 다시 체크해 보세요.'
      : '틀린 단어를 다시 모르는 단어로 체크해 두고 학습해 보세요.';

    /* 구간 퀴즈를 마쳤으면 그 구간은 완료(done)로 기록되고 다음 차례는 첫 번째 미완료 구간이 된다 */
    var nextBtn = '';
    var allDoneNote = '';
    if (q.chunkQuiz) {
      var cdata = syncChunks(State.currentId);
      var ni = nextChunkIndex(cdata);
      if (ni >= 0) {
        var nch = cdata.chunks[ni];
        var nl = chunkLearningIds(nch).length;
        if (nl > 0) nextBtn = '<button type="button" class="btn primary" id="vocabNextChunk" data-chunk="' + ni + '">📖 다음 구간 학습하기 (' + (ni + 1) + '구간 · ' + nl + '개)</button>';
        else nextBtn = '<button type="button" class="btn primary" id="vocabNextChunk" data-chunk="' + ni + '">🎯 ' + (ni + 1) + '구간 단어 퀴즈 ' + Math.min(10, chunkQuizWords(nch).length) + '문제 풀기</button>';
      } else {
        allDoneNote = '<p class="vocab-all-done" id="vocabAllDone">🎉 모든 구간을 마쳤어요!</p>';
      }
    }

    panel.innerHTML =
      '<div class="study-head">' +
        '<button type="button" class="btn small ghost" id="vocabBack">← 목록으로 돌아가기</button>' +
        '<span class="study-title">' + (q.chunkQuiz ? '🎯 ' + (q.chunk + 1) + '구간 단어 퀴즈 결과' : '🎯 단어 퀴즈 결과') + '</span>' +
      '</div>' +
      '<div class="quiz-wrap">' +
        '<div class="card"><div class="score-hero">' +
          '<div class="score-big">' + score + '<small> / ' + total + '</small></div>' +
          '<div class="score-msg">' + msg + '</div>' +
        '</div>' +
        allDoneNote +
        '<div class="btn-row" style="justify-content:center">' +
          nextBtn +
          '<button type="button" class="btn' + (nextBtn ? '' : ' primary') + '" id="vqAgain">새 ' + total + '문제 풀기</button>' +
          (wrong.length ? '<button type="button" class="btn" id="vqRetryWrong">틀린 ' + wrong.length + '개 다시 모르는 단어로 체크</button>' : '') +
        '</div></div>' +
        (wrong.length
          ? '<div class="card"><h3>틀린 단어 ' + wrong.length + '개</h3><div class="vq-wrong-list">' + wrong.map(function (it) {
              return '<div class="vq-wrong"><span><b>' + esc(it.word) + '</b> · ' + esc(it.meaning) + '</span>' +
                '<button type="button" class="speak-btn" data-say="' + esc(it.word) + '">🔊</button></div>';
            }).join('') + '</div></div>'
          : '') +
      '</div>';

    panel.onclick = function (e) {
      var say = e.target.closest('[data-say]');
      if (say) { e.stopPropagation(); speak(say.getAttribute('data-say')); return; }
      var btn = e.target.closest('button');
      var id = btn ? btn.id : '';
      if (id === 'vocabBack') { leaveVocabStudy(); return; }
      if (id === 'vocabNextChunk') { startVocabStudy(Number(btn.getAttribute('data-chunk'))); return; }
      if (id === 'vqAgain') { if (q.chunkQuiz) startChunkQuiz(q.chunk); else startVocabQuiz(); return; }
      if (id === 'vqRetryWrong') {
        wrong.forEach(function (it) {
          var w = wordById(it.id);
          if (w) setWordStatus(w, 'learning');
        });
        State.vocabFilter = 'need';
        State.vocabMode = 'list';
        State.vocabChunkSel = null;
        renderVocab();
        toast('틀린 ' + wrong.length + '개를 모르는 단어로 체크했어요.', 'ok');
      }
    };
  }

  /* 상태 저장: 목록 체크·가림막·퀴즈가 모두 이 함수를 거친다 */
  function setWordStatus(w, status) {
    if (!w) return;
    var id = State.currentId;
    var my = State.myData[id] || (State.myData[id] = blankMy(id));
    var key = wordKey(w);
    var prev = my.vocab[key];
    if (prev === status) return;
    if (status) my.vocab[key] = status; else delete my.vocab[key];
    if (status === 'learning') rememberChecked(id, key);
    if (status === 'known' && State.vocabFocus.indexOf(key) < 0) {
      State.vocabFocus.push(key);
      if (State.vocabMode === 'card') State.vocabStudyDone += 1;
    }
    if (!canWrite()) return;
    saveVocabProgress(id, key, status);
  }

  function saveVocabProgress(id, word, status) {
    var c = sb();
    var doLocal = function () {
      var db = localRead();
      if (!db.vocab[id]) db.vocab[id] = {};
      if (status) db.vocab[id][word] = status; else delete db.vocab[id][word];
      localWrite(db);
    };
    if (!c || !sbCfg.enabled || !State.serverTablesOk) { doLocal(); noteLocalSave(); return; }
    var q;
    if (status) {
      q = c.from('tfk_vocab_progress').upsert({
        user_id: ME.id, learner: myName(), issue_id: id, word_id: word, status: status
      }, { onConflict: 'user_id,issue_id,word_id' });
    } else {
      q = c.from('tfk_vocab_progress').delete().eq('user_id', ME.id).eq('issue_id', id).eq('word_id', word);
    }
    q.then(function (res) {
      if (res && res.error) {
        if (isMissingTableErr(res.error)) State.serverTablesOk = false;
        doLocal();
        noteLocalSave();
      }
    }).catch(function () { doLocal(); noteLocalSave(); });
  }

  /* ── ❓ 내용 퀴즈 ───────────────────────────────────── */
  function renderQuiz() {
    var panel = $('#tab-quiz');
    if (!panel) return;
    var cd = State.chapterData[State.currentId];
    if (!cd || !cd.quiz) return;
    var qs = cd.quiz.questions || [];
    var my = State.myData[State.currentId] || blankMy(State.currentId);
    var attempts = my.attempts || [];

    if (!State.quiz) {
      var best = 0;
      attempts.forEach(function (a) { var v = a.total ? a.score / a.total : 0; if (v > best) best = v; });
      var bestScore = null;
      attempts.forEach(function (a) { if (a.total && a.score / a.total === best) bestScore = a.score + ' / ' + a.total; });
      var rows = attempts.slice(0, 5).map(function (a) {
        return '<div class="attempt-row"><span>' + fmtWhen(a.created_at) + '</span><b>' + a.score + ' / ' + (a.total || qs.length) + '</b></div>';
      }).join('');
      panel.innerHTML =
        '<div class="quiz-wrap">' +
          '<div class="card">' +
            '<h3>❓ 내용 퀴즈 · ' + qs.length + '문항</h3>' +
            '<p class="muted">이번 호의 기사를 꼼꼼히 읽었다면 풀 수 있어요. 답을 고르면 바로 채점되고 해설이 나와요.</p>' +
            '<div class="badge-line">' +
              '<span class="stat-pill">총 ' + qs.length + '문항 객관식</span>' +
              (bestScore ? '<span class="stat-pill">최고 점수 ' + bestScore + '</span>' : '') +
              '<span class="stat-pill">도전 ' + attempts.length + '회</span>' +
            '</div>' +
            '<div class="btn-row"><button type="button" class="btn primary" id="quizStart">퀴즈 시작하기 ▶</button></div>' +
            (rows ? '<h3 style="margin-top:16px;font-size:15px">최근 기록</h3><div class="attempt-list">' + rows + '</div>' : '') +
          '</div>' +
        '</div>';
      $('#quizStart').addEventListener('click', startQuiz);
      return;
    }

    var session = State.quiz;
    if (session.done) { renderQuizResult(panel, qs); return; }

    var idx = session.index;
    var item = session.items[idx];
    var q = item.q;
    var ans = session.answers[idx];
    var answered = !!ans;
    var pct = Math.round((idx + (answered ? 1 : 0)) / qs.length * 100);
    var opts = item.order.map(function (origIdx, dispIdx) {
      var cls = 'quiz-opt';
      if (answered) {
        if (origIdx === q.answer) cls += ' correct';
        else if (dispIdx === ans.display) cls += ' wrong';
        else cls += ' dim';
      }
      return '<button type="button" class="' + cls + '" data-disp="' + dispIdx + '"' + (answered ? ' disabled' : '') + '>' +
        '<span class="num">' + (dispIdx + 1) + '</span><span>' + esc(q.choices[origIdx]) + '</span></button>';
    }).join('');
    var explainHtml = '';
    if (answered) {
      explainHtml =
        '<div class="quiz-explain' + (ans.correct ? ' correct' : '') + '">' +
          '<b>' + (ans.correct ? '⭕ 정답이에요!' : '❌ 아쉬워요. 정답은 "' + esc(q.choices[q.answer]) + '"') + '</b>' +
          esc(q.explain) +
        '</div>' +
        '<div class="quiz-next"><button type="button" class="btn primary" id="quizNext">' +
          (idx + 1 < qs.length ? '다음 문제 ▶' : '결과 보기 ▶') + '</button></div>';
    }
    panel.innerHTML =
      '<div class="quiz-wrap"><div class="card">' +
        '<div class="quiz-progress"><i style="width:' + pct + '%"></i></div>' +
        '<div class="quiz-meta"><span>문제 ' + (idx + 1) + ' / ' + qs.length + '</span><span>' + (session.answers.filter(Boolean).filter(function (a) { return a.correct; }).length) + '개 맞힘</span></div>' +
        '<span class="quiz-page-tag">📄 ' + q.page + '쪽 기사에서</span>' +
        '<div class="quiz-question-row">' +
          '<div class="quiz-question">' + esc(q.question) + '</div>' +
          '<button type="button" class="speak-btn quiz-say" id="quizSay" data-say="' + esc(q.question) + '" ' +
            'aria-label="질문 다시 듣기" title="질문 다시 듣기">🔊</button>' +
        '</div>' +
        '<div class="quiz-options">' + opts + '</div>' + explainHtml +
      '</div></div>';
    $$('.quiz-opt', panel).forEach(function (b) {
      b.addEventListener('click', function () { answerQuiz(Number(b.getAttribute('data-disp'))); });
    });
    var sayBtn = $('#quizSay');
    if (sayBtn) sayBtn.addEventListener('click', function (e) {
      e.stopPropagation();
      speak(sayBtn.getAttribute('data-say'), 0.95);
    });
    if ($('#quizNext')) $('#quizNext').addEventListener('click', function () {
      if (session.index + 1 < qs.length) { session.index += 1; session.speak = true; renderQuiz(); }
      else finishQuiz();
    });
    /* 문제가 화면에 뜨면 질문을 바로 읽어 준다(채점으로 다시 그릴 때는 읽지 않는다) */
    if (session.speak) { session.speak = false; speakSoon(q.question, 0.95); }
  }

  function startQuiz() {
    var cd = State.chapterData[State.currentId];
    var qs = cd.quiz.questions;
    State.quiz = {
      items: qs.map(function (q) { return { q: q, order: shuffle([0, 1, 2, 3]) }; }),
      index: 0, answers: [], done: false, saved: false, saveNote: '', speak: true
    };
    renderQuiz();
  }

  function answerQuiz(dispIdx) {
    var session = State.quiz;
    if (!session || session.answers[session.index]) return;
    var item = session.items[session.index];
    var original = item.order[dispIdx];
    var correct = original === item.q.answer;
    session.answers[session.index] = { q: session.index, choice: original, display: dispIdx, correct: correct };
    renderQuiz();
  }

  function finishQuiz() {
    var session = State.quiz;
    var qs = State.chapterData[State.currentId].quiz.questions;
    var score = session.answers.filter(function (a) { return a && a.correct; }).length;
    session.done = true;
    session.speak = false;
    stopSpeak();
    session.score = score;
    session.total = qs.length;
    session.saveNote = canWrite() ? '저장 중…' : '미리보기에서는 기록을 저장하지 않아요.';
    renderQuiz();
    if (!canWrite()) return;
    var id = State.currentId;
    var answers = session.answers.map(function (a) { return { q: a.q, choice: a.choice, correct: a.correct }; });
    var row = { user_id: ME.id, learner: myName(), issue_id: id, score: score, total: qs.length, answers: answers, created_at: new Date().toISOString() };
    var c = sb();
    var doLocal = function (note) {
      var db = localRead();
      if (!db.quiz[id]) db.quiz[id] = [];
      db.quiz[id].unshift(row);
      localWrite(db);
      var my = State.myData[id] || (State.myData[id] = blankMy(id));
      my.attempts = db.quiz[id];
      session.saveNote = note || '이 기기에 저장했어요.';
      if (State.tab === 'quiz' && State.quiz === session) renderQuiz();
    };
    if (!c || !sbCfg.enabled || !State.serverTablesOk) { doLocal(); noteLocalSave(); return; }
    c.from('tfk_quiz_attempts').insert(row).select().single().then(function (res) {
      if (res && res.error) {
        if (isMissingTableErr(res.error)) State.serverTablesOk = false;
        doLocal('서버에 저장하지 못해 이 기기에 저장했어요.');
        return;
      }
      var saved = res.data || row;
      var my = State.myData[id] || (State.myData[id] = blankMy(id));
      my.attempts = [saved].concat(my.attempts || []);
      session.saveNote = '결과가 저장되었어요.';
      if (State.tab === 'quiz' && State.quiz === session) renderQuiz();
    }).catch(function () { doLocal('서버에 저장하지 못해 이 기기에 저장했어요.'); });
  }

  function renderQuizResult(panel, qs) {
    var session = State.quiz;
    var score = session.score, total = session.total;
    var pct = Math.round(score / total * 100);
    var msg = pct >= 100 ? '완벽해요! 모든 문제를 맞혔어요.' : pct >= 80 ? '아주 잘했어요! 조금만 더 다듬어 봐요.' : pct >= 60 ? '잘했어요. 틀린 문제의 해설을 다시 읽어 보세요.' : pct >= 40 ? '좋아요. 타임지를 다시 읽고 도전해 봐요.' : '타임지를 한 번 더 읽고 다시 도전해 봐요!';
    var review = session.items.map(function (item, i) {
      var q = item.q;
      var a = session.answers[i];
      var myChoice = a ? q.choices[a.choice] : '';
      return '<div class="review-item">' +
        '<div class="rq">' + (i + 1) + '. ' + esc(q.question) + '</div>' +
        (a && a.correct ? '<div class="ra">⭕ ' + esc(myChoice) + '</div>' : '<div class="rw">❌ 내 답: ' + esc(myChoice) + '</div><div class="ra">정답: ' + esc(q.choices[q.answer]) + '</div>') +
        '<div class="re">' + esc(q.explain) + '</div>' +
      '</div>';
    }).join('');
    panel.innerHTML =
      '<div class="quiz-wrap">' +
        '<div class="card">' +
          '<div class="score-hero">' +
            '<div class="score-big">' + score + '<small> / ' + total + '</small></div>' +
            '<div class="score-msg">' + msg + '</div>' +
            '<p class="muted small" style="margin-top:6px">' + esc(session.saveNote || '') + '</p>' +
          '</div>' +
          '<div class="btn-row" style="justify-content:center">' +
            '<button type="button" class="btn primary" id="quizRetry">다시 풀기</button>' +
            '<button type="button" class="btn" id="quizGoRead">📰 타임지 다시 보기</button>' +
          '</div>' +
        '</div>' +
        '<div class="card">' +
          '<h3>문제별 확인</h3>' +
          '<div class="review-list">' + review + '</div>' +
        '</div>' +
      '</div>';
    $('#quizRetry').addEventListener('click', startQuiz);
    $('#quizGoRead').addEventListener('click', function () { switchTab('read'); });
  }

  /* ── 📝 내용 요약 — 챕터마다 기사 한 편만 요약한다 ────────── */
  /* 핵심 단어가 글에 들어갔는지 확인(복수형 -s / -es 까지 같은 말로 본다) */
  function keyWordUsed(text, kw) {
    var hay = String(text || '').toLowerCase();
    var k = String(kw || '').toLowerCase();
    if (!k) return false;
    if (hay.indexOf(k) >= 0) return true;
    return hay.indexOf(k + 's') >= 0 || hay.indexOf(k + 'es') >= 0;
  }

  /* 이 챕터의 핵심 단어 요구량: 6개 중 최소 4개(단어가 4개 미만이면 전부) */
  function summaryKeyStats(text) {
    var cd = State.chapterData[State.currentId];
    var kws = (cd && cd.summary && cd.summary.keyWords) || [];
    var used = kws.filter(function (k) { return keyWordUsed(text, k); });
    return { used: used.length, total: kws.length, req: Math.min(4, kws.length), words: kws };
  }

  function paintSummaryKeywords(text) {
    var box = $('#summaryKeyWords');
    if (!box) return;
    var chips = $$('.kw', box), st = summaryKeyStats(text);
    chips.forEach(function (c) {
      c.classList.toggle('used', keyWordUsed(text, c.getAttribute('data-kw')));
    });
    var use = $('#kwUsage');
    if (use) {
      use.textContent = '핵심 단어 ' + st.used + ' / ' + st.total + ' 사용 · ' +
        (st.req < st.total ? st.req + '개 이상 필수' : '모두 넣어야 제출');
      use.className = 'ab-kw-use' + (st.used >= st.req ? ' ok' : ' need') + (st.total && st.used === st.total ? ' all' : '');
    }
  }

  function renderSummary() {
    var panel = $('#tab-summary');
    if (!panel) return;
    var cd = State.chapterData[State.currentId];
    var guide = cd.summary;
    var my = State.myData[State.currentId] || blankMy(State.currentId);
    var saved = my.summary;
    var draft = State.drafts.summary[State.currentId];
    var text = draft != null ? draft : (saved && saved.content ? saved.content : '');
    var minWords = guide.minWords || 50;
    var wc = countWords(text);
    var submitted = !!(saved && String(saved.content || '').trim());
    var artLabel = (guide.articlePage ? guide.articlePage + '쪽 ' : '') + (guide.articleTitle || guide.title || '');
    var kwReq = Math.min(4, (guide.keyWords || []).length);

    var html =
      '<div class="stack-narrow">' +
        '<div class="article-brief">' +
          '<div class="ab-kicker">요약할 기사 · <b>' + esc(artLabel) + '</b></div>' +
          (guide.articleTitleKo ? '<h3 class="ab-title">' + esc(guide.articleTitleKo) + '</h3>' : '') +
          (guide.oneLine ? '<p class="ab-oneline">' + esc(guide.oneLine) + '</p>' : '') +
          '<div class="ab-kw">' +
            '<span class="ab-kw-label">꼭 넣어야 할 핵심 단어' +
              (kwReq ? ' <span class="ab-kw-need">' + kwReq + '개 이상 넣어야 제출</span>' : '') + '</span>' +
            '<div class="keywords" id="summaryKeyWords">' +
              (guide.keyWords || []).map(function (k) { return '<span class="kw" data-kw="' + esc(k) + '">' + esc(k) + '</span>'; }).join('') +
            '</div>' +
            '<span class="ab-kw-use" id="kwUsage"></span>' +
          '</div>' +
        '</div>' +
        '<div class="guide-box">' +
          '<h3>📝 이렇게 써 보세요</h3>' +
          '<ol>' + (guide.guide || []).map(function (g) { return '<li>' + esc(g) + '</li>'; }).join('') + '</ol>' +
        '</div>' +
        '<div class="card">' +
          '<h3>내 요약 쓰기</h3>' +
          '<textarea class="answer" id="summaryArea" placeholder="영어로 요약을 써 보세요. (약 ' + minWords + '단어 이상)">' + esc(text) + '</textarea>' +
          '<div class="area-foot">' +
            '<span class="word-count ' + (wc >= minWords ? 'ok' : 'short') + '" id="summaryCount">' + wc + ' words · ' + (wc >= minWords ? '충분해요!' : minWords + '단어 이상 써 보세요') + '</span>' +
            '<div class="btn-row">' +
              '<button type="button" class="btn" id="ltCheckBtnSummary">🔍 문법·철자 검사</button>' +
              (submitted ? '<span class="saved-note">✓ 제출됨 · ' + fmtWhen(saved.updated_at || saved.created_at) + '</span>' : '') +
              '<button type="button" class="btn primary" id="summarySaveBtn">' + (submitted ? '수정 저장' : '요약 제출하기') + '</button>' +
            '</div>' +
          '</div>' +
          '<div id="ltPanel-summary"></div>' +
        '</div>' +
        (submitted
          ? '<div class="model-box">' +
              '<h3>🌟 모범 요약 (Model Summary)</h3>' +
              '<div class="model-en">' + esc(guide.model) + '</div>' +
              (guide.modelKo
                ? '<button type="button" class="btn small ghost ko-toggle" id="summaryKoToggle" aria-expanded="false" aria-controls="summaryKo">해석 보기</button>' +
                  '<div class="model-ko" id="summaryKo" hidden>' + esc(guide.modelKo) + '</div>'
                : '') +
            '</div>'
          : '<div class="model-locked">🔒 요약을 제출하면 <b>모범 요약</b>을 보며 내 글과 비교할 수 있어요.</div>') +
      '</div>';
    panel.innerHTML = html;
    paintSummaryKeywords(text);

    /* 모범 요약의 한글 해석은 처음엔 접어 두고, 버튼을 누를 때만 펼친다. */
    var koBtn = $('#summaryKoToggle');
    if (koBtn) koBtn.addEventListener('click', function () {
      var box = $('#summaryKo');
      if (!box) return;
      var open = box.hidden;
      box.hidden = !open;
      koBtn.textContent = open ? '해석 숨기기' : '해석 보기';
      koBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
    });

    var ta = $('#summaryArea');
    ta.addEventListener('input', function () {
      State.drafts.summary[State.currentId] = ta.value;
      var n = countWords(ta.value);
      var c = $('#summaryCount');
      c.textContent = n + ' words · ' + (n >= minWords ? '충분해요!' : minWords + '단어 이상 써 보세요');
      c.className = 'word-count ' + (n >= minWords ? 'ok' : 'short');
      paintSummaryKeywords(ta.value);
      var st = State.lt.summary;
      if (st && (st.matches || st.error)) { State.lt.summary = ltBlank(); renderLT('summary'); }
    });
    $('#ltCheckBtnSummary').addEventListener('click', function () { runLanguageCheck('summary'); });
    $('#summarySaveBtn').addEventListener('click', function () {
      var val = ta.value.trim();
      if (val.length < 10) { toast('요약을 먼저 써 주세요.', ''); ta.focus(); return; }
      var st = summaryKeyStats(val);
      if (st.used < st.req) {
        toast('핵심 단어를 최소 ' + st.req + '개 이상 써야 제출할 수 있어요. (현재 ' + st.used + '개 사용)', 'bad');
        ta.focus();
        return;
      }
      saveSummary(val, this);
    });
    renderLT('summary');
  }

  function saveSummary(val, btn) {
    var id = State.currentId;
    if (btn) { btn.disabled = true; btn.textContent = '저장 중…'; }
    var finish = function (row, note, isErr) {
      var my = State.myData[id] || (State.myData[id] = blankMy(id));
      my.summary = row;
      State.drafts.summary[id] = val;
      if (btn) { btn.disabled = false; btn.textContent = '수정 저장'; }
      if (State.tab === 'summary') renderSummary();
      toast(note || '요약을 저장했어요.', isErr ? '' : 'ok');
    };
    if (!canWrite()) { toast('미리보기에서는 저장하지 않아요.', ''); if (btn) { btn.disabled = false; btn.textContent = '수정 저장'; } return; }
    var now = new Date().toISOString();
    var c = sb();
    var doLocal = function (note) {
      var db = localRead();
      var prev = db.summaries[id] || {};
      var row = { content: val, created_at: prev.created_at || now, updated_at: now };
      db.summaries[id] = row;
      localWrite(db);
      finish(row, note || '이 기기에 저장했어요.');
    };
    if (!c || !sbCfg.enabled || !State.serverTablesOk) { doLocal(); noteLocalSave(); return; }
    c.from('tfk_summaries').upsert({
      user_id: ME.id, learner: myName(), issue_id: id, content: val, updated_at: now
    }, { onConflict: 'user_id,issue_id' }).select().single().then(function (res) {
      if (res && res.error) {
        if (isMissingTableErr(res.error)) State.serverTablesOk = false;
        doLocal('서버에 저장하지 못해 이 기기에 저장했어요.');
        return;
      }
      finish(res.data || { content: val, updated_at: now }, '요약을 저장했어요.');
    }).catch(function () { doLocal('서버에 저장하지 못해 이 기기에 저장했어요.'); });
  }

  /* ── ✍️ 자기 글쓰기 ─────────────────────────────────── */
  function renderWriting() {
    var panel = $('#tab-writing');
    if (!panel) return;
    var cd = State.chapterData[State.currentId];
    var w = cd.writing;
    var my = State.myData[State.currentId] || blankMy(State.currentId);
    var saved = my.writing;
    var draft = State.drafts.writing[State.currentId];
    var text = draft != null ? draft : (saved && saved.content ? saved.content : '');
    var minWords = w.minWords || 70;
    var wc = countWords(text);
    var submitted = !!(saved && String(saved.content || '').trim());
    var hasFeedback = !!(saved && (saved.teacher_comment || saved.teacher_corrected));

    panel.innerHTML =
      '<div class="stack-narrow">' +
        '<div class="card">' +
          '<h3>✍️ ' + esc(w.topic) + '</h3>' +
          '<div class="prompt-en">' + esc(w.prompt) + '</div>' +
          '<div class="prompt-ko">' + esc(w.promptKo) + '</div>' +
          '<ul class="hint-list">' + (w.hints || []).map(function (h) { return '<li>' + esc(h) + '</li>'; }).join('') + '</ul>' +
          '<div class="starter-chips">' + (w.starters || []).map(function (s) { return '<button type="button" data-starter="' + esc(s) + '">' + esc(s) + '</button>'; }).join('') + '</div>' +
        '</div>' +
        '<div class="card">' +
          '<div class="textarea-wrap">' +
            '<textarea class="answer" id="writingArea" placeholder="영어로 내 생각을 써 보세요. (약 ' + minWords + '단어 이상)">' + esc(text) + '</textarea>' +
          '</div>' +
          '<div class="area-foot">' +
            '<span class="word-count ' + (wc >= minWords ? 'ok' : 'short') + '" id="writingCount">' + wc + ' words · ' + (wc >= minWords ? '충분해요!' : minWords + '단어 이상 써 보세요') + '</span>' +
            '<div class="btn-row">' +
              '<button type="button" class="btn" id="ltCheckBtn">🔍 문법·철자 검사</button>' +
              '<button type="button" class="btn primary" id="writingSaveBtn">' + (submitted ? '수정 제출' : '제출하기') + '</button>' +
            '</div>' +
          '</div>' +
          (submitted ? '<p class="saved-note" style="margin-top:8px">✓ 제출됨 · ' + fmtWhen(saved.updated_at || saved.created_at) + '</p>' : '') +
          '<div id="ltPanel-writing"></div>' +
        '</div>' +
        (hasFeedback
          ? '<div class="feedback-box">' +
              '<h3>👩‍🏫 선생님 첨삭</h3>' +
              (saved.teacher_corrected ? '<div class="model-ko" style="margin:0 0 4px;font-weight:800">교정문</div><div class="fb-corrected">' + esc(saved.teacher_corrected) + '</div>' : '') +
              (saved.teacher_comment ? '<div class="model-ko" style="margin:8px 0 4px;font-weight:800">선생님 코멘트</div><div class="fb-comment">' + esc(saved.teacher_comment) + '</div>' : '') +
              '<div class="fb-when">' + fmtWhen(saved.commented_at) + ' 첨삭</div>' +
            '</div>'
          : '') +
      '</div>';

    var ta = $('#writingArea');
    ta.addEventListener('input', function () {
      State.drafts.writing[State.currentId] = ta.value;
      var n = countWords(ta.value);
      var c = $('#writingCount');
      c.textContent = n + ' words · ' + (n >= minWords ? '충분해요!' : minWords + '단어 이상 써 보세요');
      c.className = 'word-count ' + (n >= minWords ? 'ok' : 'short');
      if (State.lt.writing.matches || State.lt.writing.error) { State.lt.writing = ltBlank(); renderLT('writing'); }
    });
    $$('[data-starter]', panel).forEach(function (b) {
      b.addEventListener('click', function () {
        var s = b.getAttribute('data-starter');
        var cur = ta.value;
        ta.value = cur.trim() ? cur.replace(/\s+$/, '') + ' ' + s + ' ' : s + ' ';
        ta.dispatchEvent(new Event('input'));
        ta.focus();
      });
    });
    $('#ltCheckBtn').addEventListener('click', function () { runLanguageCheck('writing'); });
    $('#writingSaveBtn').addEventListener('click', function () {
      var val = ta.value.trim();
      if (val.length < 10) { toast('글을 먼저 써 주세요.', ''); ta.focus(); return; }
      saveWriting(val, this);
    });
    renderLT('writing');
  }

  function saveWriting(val, btn) {
    var id = State.currentId;
    if (btn) { btn.disabled = true; btn.textContent = '저장 중…'; }
    var done = function (row, note) {
      var my = State.myData[id] || (State.myData[id] = blankMy(id));
      my.writing = row;
      State.drafts.writing[id] = val;
      if (btn) { btn.disabled = false; btn.textContent = '수정 제출'; }
      if (State.tab === 'writing') renderWriting();
      toast(note || '글을 제출했어요.', 'ok');
    };
    if (!canWrite()) { toast('미리보기에서는 저장하지 않아요.', ''); if (btn) { btn.disabled = false; btn.textContent = '수정 제출'; } return; }
    var now = new Date().toISOString();
    var c = sb();
    var doLocal = function (note) {
      var db = localRead();
      var prev = db.writings[id] || {};
      var row = {
        content: val, created_at: prev.created_at || now, updated_at: now,
        teacher_comment: prev.teacher_comment || null, teacher_corrected: prev.teacher_corrected || null, commented_at: prev.commented_at || null
      };
      db.writings[id] = row;
      localWrite(db);
      done(row, note || '이 기기에 저장했어요.');
    };
    if (!c || !sbCfg.enabled || !State.serverTablesOk) { doLocal(); noteLocalSave(); return; }
    c.from('tfk_writings').upsert({
      user_id: ME.id, learner: myName(), issue_id: id, content: val, updated_at: now
    }, { onConflict: 'user_id,issue_id' }).select().single().then(function (res) {
      if (res && res.error) {
        if (isMissingTableErr(res.error)) State.serverTablesOk = false;
        doLocal('서버에 저장하지 못해 이 기기에 저장했어요.');
        return;
      }
      done(res.data || { content: val, updated_at: now }, '글을 제출했어요.');
    }).catch(function () { doLocal('서버에 저장하지 못해 이 기기에 저장했어요.'); });
  }

  /* ── 문법·철자 검사 (LanguageTool) — 내용 요약 · 자기 글쓰기 공용 ──
     탭마다 검사 상태를 따로 둔다(State.lt.summary / State.lt.writing).
     결과 패널도 #ltPanel-summary · #ltPanel-writing 으로 나뉘어 서로 겹치지 않는다. */
  var LT_URL = 'https://api.languagetool.org/v2/check';

  function ltBlank() { return { loading: false, error: '', matches: null, checkedText: '' }; }
  function ltOf(ctx) {
    if (!State.lt[ctx]) State.lt[ctx] = ltBlank();
    return State.lt[ctx];
  }
  function ltArea(ctx) { return $(ctx === 'summary' ? '#summaryArea' : '#writingArea'); }

  function runLanguageCheck(ctx) {
    ctx = ctx === 'summary' ? 'summary' : 'writing';
    var ta = ltArea(ctx);
    if (!ta) return;
    var text = ta.value;
    if (!text.trim()) { toast('검사할 글을 먼저 써 주세요.', ''); ta.focus(); return; }
    State.lt[ctx] = { loading: true, error: '', matches: null, checkedText: text };
    renderLT(ctx);
    var body = new URLSearchParams();
    body.append('text', text);
    body.append('language', 'en-US');
    fetch(LT_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' },
      body: body.toString()
    }).then(function (res) {
      if (!res.ok) throw new Error('HTTP ' + res.status);
      return res.json();
    }).then(function (data) {
      State.lt[ctx] = { loading: false, error: '', matches: data.matches || [], checkedText: text };
      renderLT(ctx);
    }).catch(function (err) {
      console.info('[tfk] LanguageTool 오류:', err && err.message);
      State.lt[ctx] = { loading: false, error: '검사 서버에 연결하지 못했어요. 잠시 뒤 다시 시도해 주세요.', matches: null, checkedText: '' };
      renderLT(ctx);
    });
  }

  function renderLT(ctx) {
    ctx = ctx === 'summary' ? 'summary' : 'writing';
    var box = $('#ltPanel-' + ctx);
    if (!box) return;
    var lt = ltOf(ctx);
    if (lt.loading) {
      box.innerHTML = '<div class="lt-panel"><div class="lt-head"><h3>🔍 문법·철자 검사</h3><span class="lt-summary">검사 중…</span></div><p class="muted small" style="margin:0">LanguageTool이 글을 살펴보고 있어요.</p></div>';
      return;
    }
    if (lt.error) {
      box.innerHTML = '<div class="lt-panel"><div class="lt-head"><h3>🔍 문법·철자 검사</h3></div><p class="lt-summary" style="color:var(--red-dark)">' + esc(lt.error) + '</p></div>';
      return;
    }
    if (!lt.matches) { box.innerHTML = ''; return; }
    var text = lt.checkedText;
    var matches = lt.matches;
    var ta = ltArea(ctx);
    var currentText = ta ? ta.value : text;
    var stale = currentText !== text;
    var where = ctx === 'summary' ? '내용 요약' : '자기 글쓰기';

    if (!matches.length) {
      box.innerHTML = '<div class="lt-panel"><div class="lt-head"><h3>🔍 문법·철자 검사</h3><span class="lt-summary">LanguageTool · en-US · ' + esc(where) + '</span></div><p class="lt-ok">🎉 문법·철자 오류를 찾지 못했어요!</p></div>';
      return;
    }
    var items = matches.map(function (m, i) {
      var start = Math.max(0, m.offset - 32);
      var end = Math.min(text.length, m.offset + m.length + 32);
      var before = text.slice(start, m.offset);
      var bad = text.slice(m.offset, m.offset + m.length);
      var after = text.slice(m.offset + m.length, end);
      var ctxHtml = (start > 0 ? '…' : '') + esc(before) + '<mark>' + esc(bad || '') + '</mark>' + esc(after) + (end < text.length ? '…' : '');
      var sugs = (m.replacements || []).slice(0, 5);
      var sugHtml = sugs.length
        ? sugs.map(function (r, ri) { return '<button type="button" data-mi="' + i + '" data-ri="' + ri + '">' + esc(r.value) + '</button>'; }).join('')
        : '<button type="button" class="none" disabled>제안 없음</button>';
      var ruleName = m.rule && m.rule.description ? ' · ' + m.rule.description : '';
      return '<div class="lt-item">' +
        '<div class="lt-context">' + ctxHtml + '</div>' +
        '<div class="lt-msg">' + esc(m.message) + '<small>' + esc(ruleName) + '</small></div>' +
        '<div class="lt-sugs">' + sugHtml + '</div>' +
      '</div>';
    }).join('');

    /* 본문 하이라이트 미리보기: 오류 구간을 겹치지 않게 표시 */
    var sorted = matches.map(function (m) { return { offset: m.offset, length: m.length, message: m.message }; })
      .filter(function (m) { return m.offset >= 0 && m.length > 0; })
      .sort(function (a, b) { return a.offset - b.offset; });
    var previewHtml = '', pos = 0;
    sorted.forEach(function (m) {
      if (m.offset < pos) return; /* 겹치면 건너뜀 */
      previewHtml += esc(text.slice(pos, m.offset)) + '<mark title="' + esc(m.message) + '">' + esc(text.slice(m.offset, m.offset + m.length)) + '</mark>';
      pos = m.offset + m.length;
    });
    previewHtml += esc(text.slice(pos));

    box.innerHTML =
      '<div class="lt-panel">' +
        '<div class="lt-head"><h3>🔍 문법·철자 검사</h3><span class="lt-summary">LanguageTool · en-US · 오류 ' + matches.length + '개</span></div>' +
        (stale ? '<p class="small" style="color:#A65A00;margin:0 0 8px">글을 고친 뒤라면 <b>문법·철자 검사</b>를 다시 눌러 주세요.</p>' : '') +
        '<div class="lt-list">' + items + '</div>' +
        '<div class="lt-preview"><div class="lt-preview-label">오류 표시 미리보기 (빨간 부분을 고쳐 보세요)</div>' + previewHtml + '</div>' +
      '</div>';

    box.onclick = function (e) {
      var b = e.target.closest('button[data-mi]');
      if (!b) return;
      var st = State.lt[ctx];
      var m = st.matches[Number(b.getAttribute('data-mi'))];
      if (!m) return;
      var rep = (m.replacements || [])[Number(b.getAttribute('data-ri'))];
      if (!rep || !ta) return;
      if (ta.value !== st.checkedText) {
        toast('글이 바뀌었어요. 검사를 다시 눌러 주세요.', '');
        return;
      }
      var v = ta.value;
      ta.value = v.slice(0, m.offset) + rep.value + v.slice(m.offset + m.length);
      ta.dispatchEvent(new Event('input'));
      ta.focus();
      runLanguageCheck(ctx);
    };
  }

  /* ── 관리자 ──────────────────────────────────────────── */
  function adminMsg(text, kind) {
    var el = $('#adminMsg');
    if (!el) return;
    el.textContent = text || '';
    el.className = 'admin-msg' + (kind ? ' ' + kind : '');
  }
  function studentMsg(text, kind) {
    var el = $('#newStudentMsg');
    if (!el) return;
    el.textContent = text || '';
    el.className = 'admin-msg' + (kind ? ' ' + kind : '');
  }

  function openAdmin() {
    if (!ME || !ME.is_admin) return;
    if (State.fs) closeFullscreen(false);
    stopAudio();
    State.preview = false;
    State.serverTablesOk = true;
    document.body.classList.add('admin-mode');
    paintHeader();
    $('#studentView').hidden = true;
    $('#adminView').hidden = false;
    switchAdminTab(State.adminTab || 'students');
    loadAdmin();
  }

  function switchAdminTab(tab) {
    State.adminTab = tab;
    $$('#adminTabs button').forEach(function (b) { b.classList.toggle('active', b.getAttribute('data-atab') === tab); });
    ['students', 'visibility', 'submissions'].forEach(function (t) {
      var p = $('#admin-' + t);
      if (p) p.hidden = t !== tab;
    });
    if (tab === 'visibility') renderVisList();
    if (tab === 'submissions') renderSubmissions();
  }

  function loadAdmin() {
    var c = sb();
    if (!c) { adminMsg('서버에 연결하지 못했어요.', 'bad'); return; }
    adminMsg('불러오는 중…');
    if ($('#adminRows')) $('#adminRows').innerHTML = '<tr><td colspan="6" class="admin-loading">불러오는 중…</td></tr>';
    Promise.all([
      c.from('tfk_members').select('*'),
      c.from('profiles').select('*').eq('is_admin', false),
      c.from('tfk_quiz_attempts').select('*').order('created_at', { ascending: false }),
      c.from('tfk_summaries').select('*'),
      c.from('tfk_writings').select('*'),
      c.from('tfk_vocab_progress').select('*')
    ]).then(function (res) {
      var errs = res.map(function (r) { return r && r.error ? r.error : null; }).filter(Boolean);
      var membersErr = res[0] && res[0].error ? res[0].error : null;
      var otherMissing = res.slice(1).some(function (r) { return r && r.error && isMissingTableErr(r.error); });
      var missing = errs.some(function (e) { return isMissingTableErr(e); });
      if (membersErr && isMissingTableErr(membersErr)) {
        State.membersMissing = true;
        State.serverTablesOk = false;
        adminMsg(otherMissing
          ? '서버에 tfk_ 테이블이 아직 없어요. Supabase SQL 편집기에서 setup_tfk_tables.sql 과 setup_tfk_members.sql 을 차례로 실행한 뒤 새로고침해 주세요.'
          : '타임지 전용 명단(tfk_members)이 아직 없어요. Supabase SQL 편집기에서 setup_tfk_members.sql 을 실행한 뒤 새로고침해 주세요.', 'bad');
      } else if (missing) {
        State.serverTablesOk = false;
        adminMsg('서버에 tfk_ 테이블이 아직 없어요. Supabase SQL 편집기에서 setup_tfk_tables.sql 을 실행한 뒤 새로고침해 주세요.', 'bad');
      } else if (errs.length) {
        adminMsg('일부 기록을 읽지 못했어요: ' + errs[0].message, 'bad');
      } else {
        adminMsg('');
        State.serverTablesOk = true;
        State.membersMissing = false;
      }
      /* 학생 목록은 타임지 전용 명단(tfk_members)에 있는 사람만 보여 준다.
         다른 앱(단어장·회화·문법)의 학생은 명단에 넣기 전까지 나타나지 않는다. */
      var memberRows = (res[0] && !res[0].error && res[0].data) || [];
      State.admin.members = {};
      memberRows.forEach(function (m) { if (m && m.user_id) State.admin.members[m.user_id] = m; });
      var profRows = (res[1] && !res[1].error && res[1].data) || [];
      State.admin.students = profRows.filter(function (p) {
        return !!State.admin.members[p.id];
      }).map(function (p) {
        var m = State.admin.members[p.id];
        var row = {};
        for (var k in p) if (Object.prototype.hasOwnProperty.call(p, k)) row[k] = p[k];
        row.is_active = m.is_active !== false;
        row.withdrawn_at = m.withdrawn_at || null;
        return row;
      });
      State.admin.attempts = (res[2] && !res[2].error && res[2].data) || [];
      State.admin.summaries = (res[3] && !res[3].error && res[3].data) || [];
      State.admin.writings = (res[4] && !res[4].error && res[4].data) || [];
      State.admin.vocab = (res[5] && !res[5].error && res[5].data) || [];
      State.admin.loaded = true;
      renderAdminRows();
      renderAdminNewWritings();
      renderVisList();
      fillSubmissionSelects();
      if (State.adminTab === 'submissions') renderSubmissions();
    }).catch(function (err) {
      adminMsg('관리자 자료를 불러오지 못했어요: ' + (err && err.message ? err.message : err), 'bad');
      renderAdminRows();
    });
  }

  function lastActivity(s) {
    var list = [];
    State.admin.attempts.forEach(function (r) { if (r.user_id === s.id) list.push(r.created_at); });
    State.admin.summaries.forEach(function (r) { if (r.user_id === s.id) list.push(r.updated_at || r.created_at); });
    State.admin.writings.forEach(function (r) { if (r.user_id === s.id) list.push(r.updated_at || r.created_at); });
    State.admin.vocab.forEach(function (r) { if (r.user_id === s.id) list.push(r.updated_at); });
    list = list.filter(Boolean).sort();
    return list.length ? list[list.length - 1] : null;
  }

  function adminRowsData() {
    var list = State.admin.students.map(function (p) {
      var name = p.display_name || p.name || p.username || '';
      var attempts = State.admin.attempts.filter(function (r) { return r.user_id === p.id; });
      var summaries = State.admin.summaries.filter(function (r) { return r.user_id === p.id; });
      var writings = State.admin.writings.filter(function (r) { return r.user_id === p.id; });
      var best = null;
      attempts.forEach(function (a) { if (a.total && (best == null || a.score / a.total > best)) best = a.score / a.total; });
      return { p: p, id: p.id, name: name, username: p.username || '', attempts: attempts, summaries: summaries, writings: writings, best: best, last: lastActivity(p) };
    });
    if (State.admin.sort === 'name') list.sort(function (a, b) { return a.name.localeCompare(b.name, 'ko'); });
    else list.sort(function (a, b) { return String(b.last || '').localeCompare(String(a.last || '')); });
    return list;
  }

  function renderAdminRows() {
    var tbody = $('#adminRows');
    if (!tbody) return;
    var list = adminRowsData();
    if ($('#adminCount')) $('#adminCount').textContent = list.length ? '(' + list.length + '명)' : '';
    if ($('#adminEmpty')) $('#adminEmpty').hidden = list.length > 0;
    if (!list.length) { tbody.innerHTML = ''; return; }
    tbody.innerHTML = list.map(function (s) {
      var active = s.p.is_active !== false;
      var action = active
        ? '<button type="button" class="btn small ghost danger act-withdraw" data-act="withdraw" data-uid="' + esc(s.id) + '">탈퇴</button>'
        : '<button type="button" class="btn small primary act-rejoin" data-act="rejoin" data-uid="' + esc(s.id) + '">재가입</button>';
      return '<tr class="admin-row' + (active ? '' : ' withdrawn') + '" data-uid="' + esc(s.id) + '">' +
        '<td><b>' + esc(s.name) + '</b>' + (active ? '' : ' <span class="withdrawn-badge">탈퇴</span>') + '<br><small>' + esc(s.username) + '</small></td>' +
        '<td>' + s.attempts.length + '회' + (s.best != null ? '<br><small>최고 ' + Math.round(s.best * 100) + '%</small>' : '') + '</td>' +
        '<td>' + (s.summaries.length ? '<span class="w-status known">제출</span>' : '<span class="w-status none">없음</span>') + '</td>' +
        '<td>' + (s.writings.length ? (s.writings[0].teacher_comment || s.writings[0].teacher_corrected ? '<span class="w-status known">첨삭됨</span>' : '<span class="w-status learning">제출</span>') : '<span class="w-status none">없음</span>') + '</td>' +
        '<td>' + fmtWhen(s.last) + '</td>' +
        '<td class="row-actions">' + action + '</td>' +
      '</tr>';
    }).join('');
  }

  /* ── 📝 새 제출 글 모아보기 (첨삭이 달리지 않은 자기 글쓰기) ──────── */
  function pendingWritings() {
    return (State.admin.writings || []).filter(function (w) {
      if (!String(w.content || '').trim()) return false;
      return !w.teacher_comment && !w.teacher_corrected && !w.commented_at;
    }).sort(function (a, b) {
      return String(b.updated_at || b.created_at || '').localeCompare(String(a.updated_at || a.created_at || ''));
    });
  }

  function adminStudentName(uid) {
    for (var i = 0; i < State.admin.students.length; i++) {
      var p = State.admin.students[i];
      if (p.id === uid) return p.display_name || p.name || p.username || '학생';
    }
    return '학생';
  }

  function renderAdminNewWritings() {
    var card = $('#adminNewWritings');
    if (!card) return;
    if (!State.admin.loaded || !State.serverTablesOk) { card.hidden = true; return; }
    card.hidden = false;
    var list = pendingWritings();
    if ($('#newWritingsCount')) $('#newWritingsCount').textContent = list.length + '건';
    if ($('#newWritingsEmpty')) $('#newWritingsEmpty').hidden = list.length > 0;
    var box = $('#newWritingsList');
    if (!box) return;
    if (!list.length) { box.innerHTML = ''; return; }
    box.innerHTML = list.map(function (w) {
      var issue = issueById(w.issue_id);
      var issueTxt = issue ? (issue.month + '월 ' + issue.label + ' · ' + issue.title) : (w.issue_id || '');
      var preview = String(w.content || '').replace(/\s+/g, ' ').trim();
      if (preview.length > 120) preview = preview.slice(0, 120) + '…';
      return '<button type="button" class="nw-item" data-uid="' + esc(w.user_id) + '" data-issue="' + esc(w.issue_id) + '">' +
        '<span class="nw-top">' +
          '<b class="nw-name">' + esc(w.learner || adminStudentName(w.user_id)) + '</b>' +
          '<span class="nw-issue">' + esc(issueTxt) + '</span>' +
          '<span class="nw-when">' + esc(fmtWhen(w.updated_at || w.created_at)) + ' 제출</span>' +
        '</span>' +
        '<span class="nw-preview">' + esc(preview) + '</span>' +
      '</button>';
    }).join('');
  }

  /* 모아보기에서 한 건을 누르면 그 학생 · 그 호수의 첨삭 화면으로 바로 간다 */
  function openSubmission(uid, issueId) {
    if (!uid) return;
    fillSubmissionSelects();
    if ($('#subStudent')) $('#subStudent').value = uid;
    if ($('#subIssue') && issueId) $('#subIssue').value = issueId;
    switchAdminTab('submissions');
    var block = $('#subWritingBlock');
    if (block) {
      block.classList.add('flash');
      try { block.scrollIntoView({ behavior: 'smooth', block: 'center' }); } catch (e) { block.scrollIntoView(); }
      setTimeout(function () { block.classList.remove('flash'); }, 1800);
    }
    var cc = $('#tcComment');
    if (cc) { try { cc.focus({ preventScroll: true }); } catch (e) { cc.focus(); } }
  }

  /* ── 학생 탈퇴 / 재가입 (타임지 명단만 바꿉니다) ──────────── */
  function handleStudentActive(btn) {
    var uid = btn.getAttribute('data-uid');
    var active = btn.getAttribute('data-act') === 'rejoin';
    var s = null;
    for (var i = 0; i < State.admin.students.length; i++) {
      if (State.admin.students[i].id === uid) s = State.admin.students[i];
    }
    if (!s) return;
    var name = s.display_name || s.name || s.username || '학생';
    var c = sb();
    if (!c) { adminMsg('서버에 연결하지 못했어요.', 'bad'); return; }
    if (!active) {
      if (!window.confirm(name + ' 학생을 타임지에서 탈퇴 처리할까요? 타임지 로그인만 막히고, 단어장·회화 앱은 그대로 쓸 수 있어요. 학습 기록은 남고 나중에 다시 등록할 수 있어요.')) return;
    } else {
      if (!window.confirm(name + ' 학생을 타임지에 다시 등록할까요? 전에 하던 학습 기록이 그대로 남아 있어요.')) return;
    }
    btn.disabled = true;
    adminMsg('처리 중…');
    /* 타임지 명단(tfk_members)만 바꾼다. profiles 는 건드리지 않으므로
       다른 앱은 그대로 쓸 수 있고, Supabase 로그인도 막지 않는다. */
    c.from('tfk_members').update({ is_active: !!active, withdrawn_at: active ? null : new Date().toISOString() }).eq('user_id', uid).then(function (res) {
      if (res && res.error) {
        var msg = res.error.message || '';
        if (isMissingTableErr(res.error)) adminMsg('타임지 전용 명단(tfk_members)이 아직 없어요. ' + MSG_MEMBERS_SQL, 'bad');
        else adminMsg((active ? '재가입' : '탈퇴') + ' 처리하지 못했어요: ' + msg, 'bad');
        btn.disabled = false;
        return;
      }
      s.is_active = !!active;
      s.withdrawn_at = active ? null : new Date().toISOString();
      if (State.admin.members[uid]) {
        State.admin.members[uid].is_active = !!active;
        State.admin.members[uid].withdrawn_at = s.withdrawn_at;
      }
      adminMsg(name + ' 학생을 ' + (active ? '타임지에 다시 등록했어요. 이제 타임지에 로그인할 수 있어요.' : '타임지에서 탈퇴 처리했어요. 단어장·회화 앱은 그대로 쓸 수 있고, 학습 기록도 남아 있어요.'), 'ok');
      renderAdminRows();
      fillSubmissionSelects();
      if (State.adminTab === 'submissions') renderSubmissions();
    }).catch(function () {
      btn.disabled = false;
      adminMsg('서버에 연결하지 못해 처리하지 못했어요.', 'bad');
    });
  }

  /* ── 타임지 명단에 학생 넣기 ─────────────────────────── */
  function memberErrText(err) {
    if (isMissingTableErr(err)) return '타임지 전용 명단(tfk_members)이 아직 없어요. ' + MSG_MEMBERS_SQL;
    return '타임지 명단에 등록하지 못했어요: ' + ((err && err.message) || err);
  }
  function enrollMember(uid) {
    var c = sb();
    if (!c) return Promise.resolve({ error: { message: '서버에 연결하지 못했어요.' } });
    return c.from('tfk_members')
      .upsert({ user_id: uid, is_active: true, withdrawn_at: null }, { onConflict: 'user_id' })
      .then(function (res) { return { error: res && res.error ? res.error : null }; });
  }
  function findProfileByUsername(u) {
    var c = sb();
    if (!c) return Promise.resolve(null);
    return c.from('profiles').select('*').eq('username', u).maybeSingle().then(function (res) {
      if (res && res.error) { console.info('[tfk] 아이디로 프로필을 찾지 못했습니다:', res.error.message); return null; }
      return res && res.data ? res.data : null;
    }).catch(function () { return null; });
  }
  function clearNewStudentForm() {
    $('#newUsername').value = ''; $('#newName').value = ''; $('#newPassword').value = '';
  }

  /* 이미 다른 앱에서 쓰는 아이디면 그 계정을 타임지 명단에 넣을지 물어본다.
     (아이디 하나로 여러 앱을 쓰는 사용자 방식에 맞춘 길 — 확인을 받고 진행한다.) */
  function addExistingStudent(u, n) {
    return findProfileByUsername(u).then(function (p) {
      if (!p) {
        studentMsg('이미 전체 시스템에 쓰고 있는 아이디예요. 그 계정을 찾지 못했어요. 다른 아이디(예: tfk_' + u + ')로 만들어 주세요.', 'bad');
        return;
      }
      if (p.is_admin) {
        studentMsg('관리자 계정은 타임지 학생 명단에 넣을 수 없어요.', 'bad');
        return;
      }
      var pname = p.display_name || p.name || p.username || u;
      if (State.admin.members[p.id]) {
        studentMsg('이미 타임지 명단에 등록된 아이디예요. (' + pname + ') 명단에서 상태를 바꿀 수 있어요.', '');
        return;
      }
      if (!window.confirm('이미 \'' + pname + ' (' + u + ')\' 계정이 있어요.\n이 계정을 타임지 명단에 등록할까요?\n타임지에는 이 계정의 기존 비밀번호로 로그인해요.')) {
        studentMsg('명단에 넣지 않았어요. 다른 아이디로 만들려면 새 아이디(예: tfk_' + u + ')로 다시 시도해 주세요.', '');
        return;
      }
      return enrollMember(p.id).then(function (out) {
        if (out.error) { studentMsg(memberErrText(out.error), 'bad'); return; }
        studentMsg(pname + ' (' + u + ') 계정을 타임지 명단에 등록했어요. 이 계정의 기존 비밀번호로 로그인하면 돼요.', 'ok');
        clearNewStudentForm();
        loadAdmin();
      });
    });
  }

  function createStudent() {
    var c = sb();
    var u = ($('#newUsername').value || '').trim().toLowerCase();
    var n = ($('#newName').value || '').trim();
    var pw = $('#newPassword').value || '';
    if (!/^[a-z0-9_]{3,20}$/.test(u)) { studentMsg('아이디는 영문 소문자·숫자·밑줄 3~20자로 만들어 주세요. (예: minji1)'); $('#newUsername').focus(); return; }
    if (!n) { studentMsg('이름을 입력해 주세요.'); $('#newName').focus(); return; }
    if (pw.length < 6) { studentMsg('비밀번호는 6자 이상으로 만들어 주세요.'); $('#newPassword').focus(); return; }
    if (!c) { studentMsg('서버에 연결하지 못했어요.'); return; }
    var btn = $('#newStudentBtn');
    btn.disabled = true; btn.textContent = '만드는 중…';
    var finish = function () { btn.disabled = false; btn.textContent = '만들기'; };
    c.rpc('admin_create_student', { p_username: u, p_password: pw, p_name: n }).then(function (res) {
      if (res && res.error) {
        var msg = res.error.message || '';
        if (/duplicate|already|exists|unique/i.test(msg)) return addExistingStudent(u, n).then(function () { finish(); });
        finish();
        if (/function .* does not exist|schema cache/i.test(msg)) studentMsg('계정 만들기 함수(admin_create_student)가 이 프로젝트에 없어요. 단어장 관리자 화면과 같은 함수가 필요해요.', 'bad');
        else studentMsg('만들지 못했어요: ' + msg, 'bad');
        return;
      }
      /* 계정을 만든 뒤에는 타임지 명단(tfk_members)에 반드시 등록해야 들어올 수 있다. */
      return findProfileByUsername(u).then(function (p) {
        if (!p) { finish(); studentMsg(u + ' 계정은 만들었지만 타임지 명단에 넣지 못했어요. 새로고침한 뒤 다시 시도해 주세요.', 'bad'); return; }
        return enrollMember(p.id).then(function (out) {
          finish();
          if (out.error) {
            studentMsg(u + ' 계정은 만들었지만 타임지 명단에 넣지 못했어요. ' + memberErrText(out.error), 'bad');
            return;
          }
          studentMsg(u + ' (' + n + ') 계정을 만들고 타임지 명단에 등록했어요. 이 아이디로 로그인하면 돼요.', 'ok');
          clearNewStudentForm();
          loadAdmin();
        });
      });
    }).catch(function () {
      finish();
      studentMsg('서버에 연결하지 못했어요. 잠시 뒤 다시 시도해 주세요.', 'bad');
    });
  }

  function renderVisList() {
    var box = $('#visList');
    if (!box) return;
    if (!State.issues.length) { box.innerHTML = '<p class="empty">호수 목록을 불러오지 못했어요.</p>'; return; }
    box.innerHTML = State.issues.map(function (it) {
      var on = isVisible(it.id);
      return '<div class="vis-row" data-issue="' + esc(it.id) + '">' +
        '<div class="vis-info">' +
          '<div class="vis-title">' + esc(it.month) + '월 타임지 ' + esc(it.label) + ' · ' + esc(it.title) + '</div>' +
          '<div class="vis-sub">' + esc(it.issue) + ' · ' + esc(it.date) + ' · ' + esc(it.titleKo) + '</div>' +
        '</div>' +
        '<span class="vis-state ' + (on ? 'on' : 'off') + '">' + (on ? '공개 중' : '숨김') + '</span>' +
        '<label class="switch" title="학생에게 공개"><input type="checkbox" data-vis="' + esc(it.id) + '"' + (on ? ' checked' : '') + '><span></span></label>' +
      '</div>';
    }).join('');
    box.onchange = function (e) {
      var cb = e.target.closest('input[data-vis]');
      if (!cb) return;
      setVisibility(cb.getAttribute('data-vis'), cb.checked, cb);
    };
  }

  function setVisibility(id, visible, cb) {
    var c = sb();
    var revert = function () {
      if (cb) cb.checked = !visible;
      renderVisList();
    };
    if (!c) { adminMsg('서버에 연결하지 못했어요.', 'bad'); revert(); return; }
    var old = State.visible[id];
    State.visible[id] = visible;
    renderSidebar();
    adminMsg('저장 중…');
    c.from('tfk_issue_visibility').upsert({ issue_id: id, visible: visible, updated_at: new Date().toISOString() }, { onConflict: 'issue_id' })
      .then(function (res) {
        if (res && res.error) {
          State.visible[id] = old;
          if (isMissingTableErr(res.error)) { State.serverTablesOk = false; adminMsg('tfk_issue_visibility 테이블이 없어요. setup_tfk_tables.sql 을 먼저 실행해 주세요.', 'bad'); }
          else adminMsg('공개 설정을 저장하지 못했어요: ' + res.error.message, 'bad');
          renderVisList();
          renderSidebar();
          return;
        }
        adminMsg(issueLabel(issueById(id)) + ' → ' + (visible ? '학생에게 공개' : '숨김') + '으로 저장했어요.', 'ok');
        renderVisList();
        renderSidebar();
      }).catch(function () {
        State.visible[id] = old;
        adminMsg('서버에 연결하지 못해 저장하지 못했어요.', 'bad');
        renderVisList();
        renderSidebar();
      });
  }

  function fillSubmissionSelects() {
    var selS = $('#subStudent'), selI = $('#subIssue');
    if (selS) {
      var prevS = selS.value;
      selS.innerHTML = '<option value="">학생을 고르세요</option>' + State.admin.students.slice().sort(function (a, b) {
        return String(a.display_name || a.name || a.username).localeCompare(String(b.display_name || b.name || b.username), 'ko');
      }).map(function (p) {
        return '<option value="' + esc(p.id) + '">' + esc(p.display_name || p.name || p.username) + ' (' + esc(p.username) + ')</option>';
      }).join('');
      if (prevS) selS.value = prevS;
    }
    if (selI) {
      var prevI = selI.value || State.currentId || (State.issues[0] && State.issues[0].id) || '';
      selI.innerHTML = State.issues.map(function (it) {
        return '<option value="' + esc(it.id) + '">' + esc(it.month) + '월 ' + esc(it.label) + ' · ' + esc(it.title) + '</option>';
      }).join('');
      selI.value = prevI;
    }
  }

  function renderSubmissions() {
    var box = $('#subContent');
    if (!box) return;
    fillSubmissionSelects();
    var uid = $('#subStudent') ? $('#subStudent').value : '';
    var issueId = $('#subIssue') ? $('#subIssue').value : '';
    if (!uid) { box.innerHTML = '<div class="card"><p class="empty">학생을 고르면 퀴즈 점수·요약·글쓰기를 볼 수 있어요.</p></div>'; return; }
    var p = null;
    State.admin.students.forEach(function (s) { if (s.id === uid) p = s; });
    if (!p) { box.innerHTML = '<div class="card"><p class="empty">학생을 찾지 못했어요.</p></div>'; return; }
    var issue = issueById(issueId);
    var attempts = State.admin.attempts.filter(function (r) { return r.user_id === uid && r.issue_id === issueId; });
    var summary = State.admin.summaries.filter(function (r) { return r.user_id === uid && r.issue_id === issueId; })[0] || null;
    var writing = State.admin.writings.filter(function (r) { return r.user_id === uid && r.issue_id === issueId; })[0] || null;
    var vocab = State.admin.vocab.filter(function (r) { return r.user_id === uid && r.issue_id === issueId; });
    var known = vocab.filter(function (v) { return v.status === 'known'; }).length;
    var learning = vocab.filter(function (v) { return v.status === 'learning'; }).length;
    var words = vocabWordsOf(issueId);
    var name = p.display_name || p.name || p.username;

    var attemptsHtml = attempts.length
      ? '<div class="attempt-list">' + attempts.slice(0, 10).map(function (a) {
          return '<div class="attempt-row"><span>' + fmtWhen(a.created_at) + '</span><b>' + a.score + ' / ' + (a.total || 10) + '</b></div>';
        }).join('') + '</div>'
      : '<p class="subempt">아직 이 호수의 퀴즈 기록이 없어요.</p>';

    var summaryHtml = summary && String(summary.content || '').trim()
      ? '<div class="sub-content-text">' + esc(summary.content) + '</div><p class="muted small" style="margin-top:6px">' + fmtWhen(summary.updated_at || summary.created_at) + ' 제출</p>'
      : '<p class="subempt">아직 요약을 제출하지 않았어요.</p>';

    var writingHtml = writing && String(writing.content || '').trim()
      ? '<div class="sub-content-text">' + esc(writing.content) + '</div><p class="muted small" style="margin-top:6px">' + fmtWhen(writing.updated_at || writing.created_at) + ' 제출</p>' +
        '<div class="correct-area">' +
          '<div><label for="tcCorrected">선생님 교정문</label><textarea id="tcCorrected" placeholder="학생 글을 고친 교정문을 적어 주세요.">' + esc(writing.teacher_corrected || '') + '</textarea></div>' +
          '<div><label for="tcComment">선생님 첨삭 코멘트</label><textarea id="tcComment" placeholder="칭찬할 점, 고칠 점을 적어 주세요.">' + esc(writing.teacher_comment || '') + '</textarea></div>' +
          '<div class="btn-row"><button type="button" class="btn primary" id="tcSaveBtn">첨삭 저장</button>' +
            (writing.commented_at ? '<span class="saved-note">마지막 첨삭 · ' + fmtWhen(writing.commented_at) + '</span>' : '') +
          '</div>' +
        '</div>'
      : '<p class="subempt">아직 글을 제출하지 않았어요.</p>';

    var vocabHtml = (known || learning)
      ? '<div class="badge-line"><span class="stat-pill">✓ 외웠어요 ' + known + '</span><span class="stat-pill">🔁 다시 볼래요 ' + learning + '</span></div>' +
        '<p class="small muted" style="margin:0">' + vocab.map(function (v) {
          return esc(vocabWordLabel(issueId, v.word_id)) + (v.status === 'known' ? ' ✓' : ' 🔁');
        }).join(' · ') + '</p>'
      : '<p class="subempt">아직 단어 학습 기록이 없어요.</p>';

    box.innerHTML =
      '<div class="card"><div class="card-head"><h3>' + esc(name) + ' · ' + esc(issue ? (issue.month + '월 ' + issue.label) : issueId) + '</h3>' +
        (issue ? '<span class="muted small">' + esc(issue.title) + '</span>' : '') + '</div>' +
        '<div class="sub-block"><h3>❓ 퀴즈 기록 <span class="stat-pill">' + attempts.length + '회</span></h3>' + attemptsHtml + '</div>' +
        '<div class="sub-block"><h3>📝 내용 요약</h3>' + summaryHtml + '</div>' +
        '<div class="sub-block" id="subWritingBlock"><h3>✍️ 자기 글쓰기 <span class="stat-pill">' + (writing ? '제출됨' : '미제출') + '</span></h3>' + writingHtml + '</div>' +
        '<div class="sub-block"><h3>📖 단어 학습</h3>' + vocabHtml + '</div>' +
      '</div>';

    var saveBtn = $('#tcSaveBtn');
    if (saveBtn) saveBtn.addEventListener('click', function () { saveTeacherFeedback(writing, saveBtn); });
  }

  function wordsKey(issueId) { return 'data/vocab/' + issueId + '.json'; }
  var vocabWordsCache = {};
  function vocabWordsOf(issueId) {
    if (State.chapterData[issueId] && State.chapterData[issueId].vocab) return State.chapterData[issueId].vocab.words;
    if (vocabWordsCache[issueId]) return vocabWordsCache[issueId];
    fetchJSON(wordsKey(issueId)).then(function (d) { vocabWordsCache[issueId] = d.words || []; }).catch(function () {});
    return [];
  }
  function vocabWordLabel(issueId, wordId) {
    var list = vocabWordsOf(issueId) || [];
    for (var i = 0; i < list.length; i++) {
      if (wordKey(list[i]) === wordId) return list[i].word;
    }
    return wordId;
  }

  function saveTeacherFeedback(writing, btn) {
    if (!writing) return;
    var comment = ($('#tcComment') ? $('#tcComment').value : '').trim();
    var corrected = ($('#tcCorrected') ? $('#tcCorrected').value : '').trim();
    var c = sb();
    if (!c) { adminMsg('서버에 연결하지 못했어요.', 'bad'); return; }
    btn.disabled = true; btn.textContent = '저장 중…';
    var now = new Date().toISOString();
    c.from('tfk_writings').update({
      teacher_comment: comment || null, teacher_corrected: corrected || null, commented_at: now
    }).eq('id', writing.id).select().single().then(function (res) {
      btn.disabled = false; btn.textContent = '첨삭 저장';
      if (res && res.error) { adminMsg('첨삭을 저장하지 못했어요: ' + res.error.message, 'bad'); return; }
      var updated = res.data || writing;
      for (var i = 0; i < State.admin.writings.length; i++) {
        if (State.admin.writings[i].id === writing.id) State.admin.writings[i] = updated;
      }
      adminMsg('첨삭을 저장했어요. 학생이 글쓰기 화면에서 볼 수 있어요.', 'ok');
      renderAdminRows();
      renderAdminNewWritings();
      renderSubmissions();
    }).catch(function () {
      btn.disabled = false; btn.textContent = '첨삭 저장';
      adminMsg('서버에 연결하지 못해 저장하지 못했어요.', 'bad');
    });
  }

  /* ── 이벤트 연결 ─────────────────────────────────────── */
  function wire() {
    initFullscreen();
    var form = $('#loginForm');
    if (form) form.addEventListener('submit', signIn);
    if ($('#logoutBtn')) $('#logoutBtn').addEventListener('click', logout);
    if ($('#adminBtn')) $('#adminBtn').addEventListener('click', function () {
      if (!ME || !ME.is_admin) return;
      openAdmin();
    });
    if ($('#menuBtn')) $('#menuBtn').addEventListener('click', function () {
      var s = $('#sidebar');
      if (!s) return;
      s.classList.toggle('open');
      if ($('#scrim')) $('#scrim').hidden = !s.classList.contains('open');
    });
    if ($('#scrim')) $('#scrim').addEventListener('click', closeDrawer);
    if ($('#issueNav')) $('#issueNav').addEventListener('click', function (e) {
      var b = e.target.closest('.issue-link');
      if (!b) return;
      if (State.adminTab && !$('#adminView').hidden) return;
      State.tab = 'read';
      goIssue(b.getAttribute('data-issue'), 'read');
    });
    if ($('#tabs')) $('#tabs').addEventListener('click', function (e) {
      var b = e.target.closest('.tab-btn');
      if (b) switchTab(b.getAttribute('data-tab'));
    });
    if ($('#adminTabs')) $('#adminTabs').addEventListener('click', function (e) {
      var b = e.target.closest('button[data-atab]');
      if (b) switchAdminTab(b.getAttribute('data-atab'));
    });
    if ($('#adminPreview')) $('#adminPreview').addEventListener('click', function () {
      if (!ME || !ME.is_admin) return;
      State.preview = true;
      State.tab = 'read';
      State.currentId = null;
      State.quiz = null;
      paintHeader();
      closeDrawer();
      openStudent(latestVisible());
      toast('미리보기예요. 학습 기록은 저장되지 않아요.', 'ok');
    });
    if ($('#adminRefresh')) $('#adminRefresh').addEventListener('click', loadAdmin);
    if ($('#newStudentBtn')) $('#newStudentBtn').addEventListener('click', createStudent);
    ['#newUsername', '#newName', '#newPassword'].forEach(function (sel) {
      var el = $(sel);
      if (!el) return;
      el.addEventListener('keydown', function (e) { if (e.key === 'Enter') { e.preventDefault(); createStudent(); } });
    });
    if ($('#sortRecent')) $('#sortRecent').addEventListener('click', function () {
      State.admin.sort = 'recent'; $('#sortRecent').classList.add('on'); $('#sortName').classList.remove('on'); renderAdminRows();
    });
    if ($('#sortName')) $('#sortName').addEventListener('click', function () {
      State.admin.sort = 'name'; $('#sortName').classList.add('on'); $('#sortRecent').classList.remove('on'); renderAdminRows();
    });
    if ($('#adminRows')) $('#adminRows').addEventListener('click', function (e) {
      var actBtn = e.target.closest('button[data-act]');
      if (actBtn) { e.preventDefault(); handleStudentActive(actBtn); return; }
      var tr = e.target.closest('tr.admin-row');
      if (!tr) return;
      var uid = tr.getAttribute('data-uid');
      fillSubmissionSelects();
      if ($('#subStudent')) $('#subStudent').value = uid;
      switchAdminTab('submissions');
    });
    if ($('#subStudent')) $('#subStudent').addEventListener('change', renderSubmissions);
    if ($('#subIssue')) $('#subIssue').addEventListener('change', renderSubmissions);
    if ($('#newWritingsList')) $('#newWritingsList').addEventListener('click', function (e) {
      var b = e.target.closest('.nw-item');
      if (!b) return;
      openSubmission(b.getAttribute('data-uid'), b.getAttribute('data-issue'));
    });

    document.addEventListener('keydown', function (e) {
      if (!ME || !$('#adminView').hidden) return;
      if (State.tab !== 'read') return;
      var tag = (document.activeElement && document.activeElement.tagName) || '';
      if (/INPUT|TEXTAREA|SELECT/.test(tag)) return;
      if (e.key === 'ArrowLeft') { setPage(State.page - 1); }
      else if (e.key === 'ArrowRight') { setPage(State.page + 1); }
    });

    /* 서비스 워커(PWA) */
    if ('serviceWorker' in navigator) {
      window.addEventListener('load', function () {
        navigator.serviceWorker.register('sw.js').catch(function (err) {
          console.info('[tfk] 서비스 워커를 등록하지 못했습니다:', err && err.message);
        });
      });
    }

    /* 이미 로그인한 상태면 로그인 화면을 건너뛴다 */
    var c = sb();
    if (!c) { showLogin('서버에 연결하지 못했어요. 잠시 뒤 새로고침해 주세요.'); return; }
    c.auth.getSession().then(function (res) {
      var session = res && res.data ? res.data.session : null;
      if (session) enter(); else showLogin();
    }).catch(function () { showLogin(); });
  }

  /* 바깥에서 시험할 때 쓸 수 있는 작은 창구 (테스트 전용) */
  window.TFK = {
    state: function () { return State; },
    me: function () { return ME; },
    player: player,
    playArticleAt: playArticleAt,
    playChainFromPage: playChainFromPage,
    setPage: setPage,
    articles: function () { return issueArticles(curIssue()); },
    openIssue: function (id, tab) { goIssue(id, tab || 'read'); },
    switchTab: switchTab,
    openFullscreen: openFullscreen,
    closeFullscreen: closeFullscreen,
    setFsZoom: setFsZoom,
    vocabChunks: function (issueId) { return syncChunks(issueId || State.currentId); },
    openAdmin: openAdmin,
    refresh: function () { if (ME && ME.is_admin && !State.preview) loadAdmin(); else if (State.currentId) goIssue(State.currentId, State.tab); }
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', wire);
  else wire();
})();
