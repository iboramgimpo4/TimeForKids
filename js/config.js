/* ============================================================
   Time for Kids 학습 앱 설정
   - Supabase: 기존 단어장(SNword2000)·말하기 영어 67과 같은 프로젝트를 씁니다.
   - setup_tfk_tables.sql 을 Supabase SQL 편집기에서 실행한 뒤
     enabled 를 true 로 두면 학습 기록이 서버(tfk_ 테이블)에 저장됩니다.
   - anon public 키는 원래 브라우저에 들어가는 공개 키입니다.
     service_role 키는 절대 넣지 마세요.
   ============================================================ */
window.TFK_CONFIG = {
  supabase: {
    url: "https://lrshkvzgbxefanylvbrw.supabase.co",
    key: "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Imxyc2hrdnpnYnhlZmFueWx2YnJ3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTY1MDc5NzMsImV4cCI6MjExMjA4Mzk3M30.NZgtj1Wj5Z632Ix86CxL0K79bjSF-DJfw1-OF7IigX4",
    enabled: true
  },
  appName: "Time for Kids 학습",
  // 내용 요약 제출 전 최소 단어 수 안내 (강제하지는 않음)
  summaryMinWords: 40
};
