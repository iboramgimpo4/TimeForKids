#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Time for Kids 학습 앱 데이터(호수 목록·퀴즈·요약 가이드·글쓰기)를 만든다.

단어장(`data/vocab/{chapter}.json`)은 공식 단어 PDF에서 추출한 자료라 이 스크립트가 건드리지 않는다.

사용: python3 tools/build_data.py
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")

CHAPTERS = ["2026-12-1", "2026-12-2", "2026-11-1", "2026-11-2"]

issues = {
    "appTitle": "Time for Kids 학습",
    "shortName": "TFK",
    "years": [
        {
            "year": 2026,
            "months": [
                {
                    "month": 12,
                    "label": "12월 타임지",
                    "issues": [
                        {
                            "id": "2026-12-1", "month": 12, "chapter": 1, "label": "1챕터",
                            "title": "Service Stars: Comfort Kits",
                            "titleKo": "봉사하는 별들 · 응급 구조 요원을 위한 마음 챙김 가방",
                            "issue": "Vol. 17, No. 5", "date": "October 23, 2026",
                            "cover": "assets/pages/2026-12-1/page-01.jpg",
                            "pages": 8, "audio": "assets/audio/2026-12-1.mp3", "audioReady": True,
                            "accent": "#D5261F",
                        },
                        {
                            "id": "2026-12-2", "month": 12, "chapter": 2, "label": "2챕터",
                            "title": "Animal Effort: Wildlife Crossing",
                            "titleKo": "동물을 위한 노력 · 야생동물 생태 다리",
                            "issue": "Vol. 17, No. 6", "date": "November 6, 2026",
                            "cover": "assets/pages/2026-12-2/page-01.jpg",
                            "pages": 8, "audio": "assets/audio/2026-12-2.mp3", "audioReady": True,
                            "accent": "#1E8F86",
                        },
                    ],
                },
                {
                    "month": 11,
                    "label": "11월 타임지",
                    "issues": [
                        {
                            "id": "2026-11-1", "month": 11, "chapter": 1, "label": "1챕터",
                            "title": "See the World: World's Greatest Places",
                            "titleKo": "세계를 보다 · 세계 최고의 장소들",
                            "issue": "Vol. 17, No. 3", "date": "September 25, 2026",
                            "cover": "assets/pages/2026-11-1/page-01.jpg",
                            "pages": 8, "audio": "assets/audio/2026-11-1.mp3", "audioReady": False,
                            "accent": "#1B7FA8",
                        },
                        {
                            "id": "2026-11-2", "month": 11, "chapter": 2, "label": "2챕터",
                            "title": "Hit the Road: Route 66 Turns 100",
                            "titleKo": "길 위로 · 100살이 된 66번 국도",
                            "issue": "Vol. 17, No. 4", "date": "October 9, 2026",
                            "cover": "assets/pages/2026-11-2/page-01.jpg",
                            "pages": 8, "audio": "assets/audio/2026-11-2.mp3", "audioReady": False,
                            "accent": "#C9772B",
                        },
                    ],
                },
            ],
        }
    ],
}

# ── 단어 ────────────────────────────────────────────────────────────
# 단어장은 공식 단어 PDF(TIME for Kids Vocabulary)에서 추출한
# `data/vocab/{호수}.json`을 그대로 쓴다. 이 스크립트는 단어 JSON을 덮어쓰지 않는다.

# ── 퀴즈 (챕터마다 10문항) ─────────────────────────────────────────
def q(page, question, choices, answer, explain):
    return {"page": page, "question": question, "choices": choices, "answer": answer, "explain": explain}

quiz = {
 "2026-12-1": [
   q(2, "How many signatures did Alexa collect on her petition?",
     ["59 signatures", "159 signatures", "259 signatures", "359 signatures"], 1,
     "캘리포니아의 11세 알렉사는 예산 삭감에 맞서 도서관을 구하려고 청원서에 159개의 서명을 받아 시의회 예산 회의에서 발표했습니다. (2쪽)"),
   q(2, "What is Ready Together?",
     ["A program that teaches kids about hurricane preparedness",
      "A club where students build robots and solve puzzles",
      "A group that makes bracelets for homeless animals",
      "A class that teaches kids to speak in public"], 0,
     "크리말디 형제는 2022년 허리케인 이언이 상륙한 뒤 아이들이 허리케인 대비에 참여하도록 Ready Together 프로그램을 만들었습니다. (2쪽)"),
   q(2, "What does Evan's nonprofit, Ivan the Angelfish, try to improve?",
     ["Public parks", "Mental health", "School lunches", "Animal shelters"], 1,
     "에번은 수족관과 테라리움으로 정신 건강을 돕는 비영리 단체 Ivan the Angelfish를 세웠습니다. (2쪽)"),
   q(3, "How much money has Declan Chang raised through Kicking for Miracles?",
     ["More than $1,000", "More than $10,000", "More than $100,000", "More than $1 million"], 2,
     "데클란은 9년째 태권도 자선 행사 Kicking for Miracles에 참여하며 보건 단체를 위해 10만 달러가 넘는 돈을 모았습니다. (3쪽)"),
   q(4, "Who are LGM bags designed to help?",
     ["Children with autism", "New police officers", "Hospital nurses", "School bus drivers"], 0,
     "LGM 가방은 응급 구조 요원들이 도움이 필요한 자폐 아동을 진정시킬 수 있도록 만든 가방입니다. (4~5쪽)"),
   q(5, "What is Ledger's father's job?",
     ["A firefighter", "A paramedic", "A police officer", "A school teacher"], 2,
     "레저의 아버지 J.T. 맨은 버지니아 프린스 조지 카운티 경찰서의 경사입니다. (5쪽)"),
   q(5, "How many LGM bags has Ledger packed and distributed?",
     ["More than 45 bags", "More than 150 bags", "More than 450 bags", "More than 4,500 bags"], 2,
     "레저는 지금까지 450개가 넘는 가방을 싸서 배포했습니다. (5쪽)"),
   q(5, "According to the article, how many children in the United States have been diagnosed with autism spectrum disorder?",
     ["One in 13 children", "One in 31 children", "One in 50 children", "One in 100 children"], 1,
     "기사에 따르면 미국에서는 아이 31명 중 1명이 자폐 스펙트럼 장애 진단을 받았습니다. (5쪽)"),
   q(6, "Where did Sarah Ruggins finish her record-breaking bike ride across Europe?",
     ["Tarifa, Spain", "Nordkapp, Norway", "London, England", "Rome, Italy"], 1,
     "사라는 스페인 타리파에서 출발해 9개국을 지나 노르웨이 노르드카프에 가장 빠르게 도착했습니다. (6쪽)"),
   q(6, "Why does World Bicycle Relief give bicycles to people in remote areas?",
     ["To help sell them in local shops", "To fight mobility poverty",
      "To train for cycling races", "To carry tourists around cities"], 1,
     "월드 바이시클 릴리프는 버스나 기차가 없는 외진 지역 사람들에게 자전거를 줘서 이동 빈곤과 싸웁니다. (6쪽)"),
 ],
 "2026-12-2": [
   q(2, "What is Election Day for this year's midterm elections?",
     ["October 5", "November 3", "November 11", "December 2"], 1,
     "이번 중간선거의 투표일은 11월 3일입니다. (2쪽)"),
   q(2, "How many seats in Congress are up for election this year?",
     ["35 seats", "100 seats", "435 seats", "470 seats"], 3,
     "이번 해에는 하원 435석 전부와 상원 100석 중 35석, 모두 470석이 선출 대상입니다. (2쪽)"),
   q(2, "About what percentage of voters turned out in the 2022 midterms?",
     ["About 46%", "About 56%", "About 64%", "About 84%"], 0,
     "2022년 중간선거 투표율은 약 46%였고, 2024년 대통령 선거는 약 64%였습니다. (2쪽)"),
   q(2, "According to an October Pew Research Center survey, what percentage of registered voters said economic issues are 'very important'?",
     ["64%", "74%", "84%", "94%"], 2,
     "10월 퓨 리서치 센터 조사에서 등록 유권자의 84%가 경제 문제를 '매우 중요하다'고 답했습니다. (2쪽)"),
   q(5, "What does the Wallis Annenberg Wildlife Crossing go over?",
     ["A 10-lane section of U.S. 101", "A river in Griffith Park",
      "A railway in Los Angeles", "A canyon in Santa Monica"], 0,
     "이 생태 다리는 로스앤젤레스 카운티의 101번 국도 10차선 구간 위를 가로지릅니다. (5쪽)"),
   q(5, "How much does the wildlife crossing project cost?",
     ["$14 million", "$44 million", "$114 million", "$114 billion"], 2,
     "4년 넘게 시작된 이 공사는 1억 1,400만 달러 규모의 프로젝트입니다. (5쪽)"),
   q(5, "When will the wildlife crossing open?",
     ["October 23", "November 6", "December 2", "August 2027"], 2,
     "월리스 애넌버그 야생동물 통로는 12월 2일에 개장합니다. (5쪽)"),
   q(6, "What is the name of NASA's yearlong simulated mission?",
     ["Artemis Lunar Base", "Moon and Mars Exploration Analog",
      "Red Planet Test Run", "Johnson Space Center Mission"], 1,
     "NASA의 1년짜리 모의 우주 임무는 '달·화성 탐사 아날로그'라고 불립니다. (6쪽)"),
   q(5, "Who was P-22?",
     ["A famous mountain lion that lived in Griffith Park",
      "A scientist who studied coyotes in the city",
      "A small fence lizard found on the bridge",
      "A builder who led the crossing project"], 0,
     "P-22는 로스앤젤레스 한복판 그리피스 공원에 살았던 유명한 퓨마입니다. (5쪽)"),
   q(7, "According to the Ask Angela column, what should you do the next time you meet the person you apologized to?",
     ["Bring up the mistake again to explain it fully",
      "Avoid the person until they talk to you first",
      "Say hi and act normal without bringing it up again",
      "Apologize several more times to show you mean it"], 2,
     "사과한 뒤 다음에 만나면 반갑게 인사하고, 그 실수를 다시 꺼내지 말고 평소처럼 행동하라고 조언합니다. (7쪽)"),
 ],
 "2026-11-1": [
   q(2, "How often does El Niño occur on average?",
     ["Every two to seven years", "Every five to ten years", "Every ten to fifteen years", "Every twenty to thirty years"], 0,
     "엘니뇨는 평균적으로 2년에서 7년마다 일어나는 거대한 자연 날씨 패턴입니다. (2쪽)"),
   q(2, "What happens to the trade winds during an El Niño year?",
     ["They blow much stronger than usual", "They slow down or even blow in reverse",
      "They stop blowing over the Atlantic Ocean", "They carry cold water to the western Pacific"], 1,
     "엘니뇨가 오는 해에는 무역풍이 느려지거나 심지어 반대 방향으로 불기도 합니다. (2쪽)"),
   q(2, "How long do the effects of El Niño typically last?",
     ["One to three months", "Three to six months", "Nine to twelve months", "Three to four years"], 2,
     "엘니뇨의 영향은 보통 9~12개월 이어지며 때로는 더 오래갑니다. (2쪽)"),
   q(3, "What can the Nancy Grace Roman Space Telescope do?",
     ["It can see an area of sky 100 times larger than Hubble or James Webb",
      "It can travel to Mars and bring samples back to Earth",
      "It can take pictures of Earth from the Moon",
      "It can send astronauts to the International Space Station"], 0,
     "허블이나 제임스 웹보다 100배 넓은 하늘을 볼 수 있습니다. (3쪽)"),
   q(4, "The Grand Egyptian Museum holds every item found in whose tomb?",
     ["King Tut's tomb", "Cleopatra's tomb", "Ramses II's tomb", "Alexander's tomb"], 0,
     "박물관에는 투탕카멘 왕의 무덤에서 발견된 모든 유물이 보관되어 있습니다. (4쪽)"),
   q(4, "How long is the El Camino de Costa Rica trail?",
     ["74 miles", "114 miles", "174 miles", "274 miles"], 2,
     "엘 카미노 데 코스타리카는 174마일 길이의 등산로입니다. (4쪽)"),
   q(5, "How high is the Huajiang Canyon Bridge in the air?",
     ["250 feet", "2,050 feet", "5,200 feet", "20,500 feet"], 1,
     "화장 협곡 다리는 지상에서 2,050피트 높이에 있습니다. (5쪽)"),
   q(5, "How old are the rock carvings in the Murujuga Cultural Landscape?",
     ["Up to 5,000 years old", "Up to 15,000 years old", "Up to 50,000 years old", "Up to 500,000 years old"], 2,
     "이곳의 고대 암각화는 최대 5만 년 전의 것입니다. (5쪽)"),
   q(6, "Who leads classrooms at an Alpha School?",
     ["Adult guides, not teachers", "Only AI robots", "Traditional subject teachers", "Older students from other schools"], 0,
     "알파 스쿨 교실에는 교사가 없고, 성인 가이드가 학생들의 개별 학습을 감독합니다. (6쪽)"),
   q(7, "Complete the sentence from Arthur Benjamin's board: 'Mathematics is the science of ___.'",
     ["patterns", "numbers", "magic", "chance"], 0,
     "수학 마술사 아서 벤저민은 칠판에 '수학은 패턴의 과학'이라고 적어 두었습니다. (7쪽)"),
 ],
 "2026-11-2": [
   q(5, "Route 66 runs between which two cities?",
     ["Chicago, Illinois and Santa Monica, California",
      "New York City and Los Angeles, California",
      "Seattle, Washington and Miami, Florida",
      "Dallas, Texas and San Francisco, California"], 0,
     "66번 국도는 일리노이주 시카고와 캘리포니아주 산타모니카를 잇는 2,400마일의 도로입니다. (5쪽)"),
   q(5, "How long is Route 66?",
     ["1,200 miles", "2,400 miles", "3,600 miles", "4,800 miles"], 1,
     "66번 국도의 길이는 2,400마일입니다. (5쪽)"),
   q(5, "What is Route 66's official birthday?",
     ["February 27", "September 25", "October 9", "November 11"], 3,
     "66번 국도는 1926년에 만들어졌고, 공식 생일은 11월 11일입니다. (5쪽)"),
   q(5, "What is the Blue Whale of Catoosa?",
     ["A famous roadside attraction in Oklahoma", "A large aquarium on the California coast",
      "A movie about a whale on Route 66", "A gas station built inside a whale"], 0,
     "캐투사 블루 웨일은 오클라호마주의 별난 도로변 명소로, 높이 20피트, 길이 80피트입니다. (5쪽)"),
   q(6, "What do APOPO's HeroRats use to help detect tuberculosis?",
     ["Their sharp eyesight", "Their strong sense of smell", "Their loud squeaks", "Their fast running speed"], 1,
     "아프리카주머니쥐인 히어로 랫은 뛰어난 후각으로 결핵(TB)을 찾아냅니다. (6쪽)"),
   q(6, "How many TB samples can trained rats check in 20 minutes?",
     ["10 samples", "50 samples", "100 samples", "1,000 samples"], 2,
     "훈련된 쥐는 20분 만에 결핵 검체 100개를 검사할 수 있습니다. 사람 검사 기사는 나흘이 걸릴 수 있습니다. (6쪽)"),
   q(7, "In which country did Pokémon debut on February 27, 1996?",
     ["Japan", "The United States", "South Korea", "England"], 0,
     "포켓몬은 1996년 2월 27일 일본에서 처음 나왔습니다. (7쪽)"),
   q(7, "How many Pokémon fans gathered in San Francisco for the 2026 World Championships?",
     ["More than 5,000 fans", "More than 15,000 fans", "More than 50,000 fans", "More than 150,000 fans"], 2,
     "8월 28~30일 샌프란시스코에서 열린 대회에는 5만 명이 넘는 팬이 모였습니다. (7쪽)"),
   q(2, "How long was it since scientists had found a new wild cat species before the ticaylo?",
     ["More than 10 years", "More than 50 years", "More than 100 years", "More than 200 years"], 2,
     "티카요는 100년이 넘는 시간 동안 발견된 첫 번째 새로운 야생 고양이 종입니다. (2쪽)"),
   q(8, "In Aaron Blabey's book Game of Pets, what are the pets secretly part of?",
     ["An intergalactic game show", "A school science fair", "A pirate treasure hunt", "A national pet contest"], 0,
     "책 속의 반려동물들은 사실 은하를 넘나드는 게임 쇼의 일부입니다. (8쪽)"),
 ],
}

# ── 요약 가이드 + 모범 요약 ─────────────────────────────────────────
summary = {
 "2026-12-1": {
   "title": "Service Stars: Comfort Kits (Vol. 17, No. 5)",
   "oneLine": "이번 호는 지역 사회를 위해 직접 행동에 나선 어린 'Service Stars'들의 이야기입니다.",
   "guide": [
     "1단락 — 이번 호의 주인공은 누구인가요? Service Stars가 무엇을 하는지 한 문장으로 소개해 보세요.",
     "2단락 — Alexa, Crimaldi 형제, Evan, Ledger처럼 기사에 나온 인물 중 두 명을 골라 '누가 → 무엇을 → 왜' 했는지 정리해 보세요.",
     "3단락 — Ledger의 LGM 가방에는 무엇이 들어가고, 어떤 도움이 필요한 아이들에게 쓰이는지 설명해 보세요.",
     "마무리 — 이번 호를 읽고 '나도 해 보고 싶은 일'을 한 문장으로 덧붙여 보세요.",
   ],
   "keyWords": ["Service Stars", "first responders", "autism", "LGM bags", "World Bicycle Relief"],
   "minWords": 60,
   "model": "This issue of TIME for Kids celebrates young Service Stars who saw a problem and took action. Alexa collected 159 signatures to save her local library, and the Crimaldi siblings created Ready Together to teach kids about hurricane preparedness. In Virginia, nine-year-old Ledger Mann packs LGM bags with items like fidget spinners, headphones, and dry erase boards to help first responders calm children with autism. His idea began after his police officer father told him about a missing autistic child. More than 450 bags have been distributed to police officers, firefighters, and paramedics. The issue also introduces Sarah Ruggins, who cycled across Europe to raise money for World Bicycle Relief.",
   "modelKo": "이번 TIME for Kids 호는 문제를 보고 직접 행동에 나선 어린 Service Stars를 소개합니다. 알렉사는 지역 도서관을 지키려고 청원서에 159개의 서명을 모았고, 크리말디 형제는 허리케인 대비를 알리는 Ready Together를 만들었습니다. 버지니아의 9살 레저 맨은 피젯 스피너, 헤드폰, 지우개 보드 같은 물건을 담은 LGM 가방을 싸서 응급 구조 요원들이 자폐 아동을 진정시키도록 돕습니다. 이 아이디어는 경찰관인 아버지가 실종된 자폐 아동 이야기를 들려준 뒤 시작했습니다. 450개가 넘는 가방이 경찰관, 소방관, 구급대원에게 전달되었습니다. 이번 호에는 월드 바이시클 릴리프를 위해 유럽을 가로질러 자전거를 탄 사라 러긴스도 소개됩니다.",
 },
 "2026-12-2": {
   "title": "Animal Effort: Wildlife Crossing (Vol. 17, No. 6)",
   "oneLine": "이번 호는 로스앤젤레스에 문을 여는 세계 최대 야생동물 생태 다리를 집중 조명합니다.",
   "guide": [
     "1단락 — Wallis Annenberg Wildlife Crossing이 무엇인지(어디에, 무엇 위에, 언제 여는지) 소개해 보세요.",
     "2단락 — 고속도로가 야생동물에게 왜 문제인지, 생태 다리가 어떻게 그 문제를 해결하는지 설명해 보세요.",
     "3단락 — 기사에 나온 다른 소식(중간선거, Starship, NASA 모의 임무 등) 중 하나를 골라 두 문장으로 요약해 보세요.",
     "마무리 — P-22가 '도시 야생동물의 대사'라고 불린 이유를 내 말로 한 문장 써 보세요.",
   ],
   "keyWords": ["wildlife crossing", "U.S. 101", "mountain lion", "habitat", "P-22"],
   "minWords": 60,
   "model": "This issue covers the Wallis Annenberg Wildlife Crossing, the world's largest wildlife bridge, which opens on December 2 over a 10-lane section of U.S. 101 in Los Angeles County. Freeways split animal habitats and act as barriers for mountain lions and other wildlife. The $114 million crossing is covered with soil and native plants, and more than 50 cameras will track the animals that use it. The issue also explains the midterm elections on November 3, reports SpaceX's Starship reaching orbit, describes NASA's yearlong simulated Mars mission at the Johnson Space Center, and shares Angela's advice on how to apologize well.",
   "modelKo": "이번 호는 로스앤젤레스 카운티의 101번 국도 10차선 위에 12월 2일 문을 여는 세계 최대 야생동물 다리, 월리스 애넌버그 야생동물 통로를 다룹니다. 고속도로는 동물의 서식지를 갈라놓고 퓨마 등 야생동물에게 장벽이 됩니다. 1억 1,400만 달러가 든 이 다리는 흙과 토종 식물로 덮여 있고, 50대가 넘는 카메라가 이 다리를 이용하는 동물을 관찰할 것입니다. 이번 호에는 11월 3일 중간선거 설명, 스페이스X 스타십의 궤도 도달 소식, 존슨 우주 센터에서 열리는 NASA의 1년짜리 모의 화성 임무, 그리고 좋은 사과 방법에 대한 안젤라의 조언도 실려 있습니다.",
 },
 "2026-11-1": {
   "title": "See the World: World's Greatest Places (Vol. 17, No. 3)",
   "oneLine": "이번 호는 세계 최고의 장소들로 떠나는 여행과 함께 날씨, 우주, AI 학교 소식을 전합니다.",
   "guide": [
     "1단락 — '세계 최고의 장소'로 소개된 곳 중 두 곳을 골라 어디에 있는지, 무엇으로 유명한지 소개해 보세요.",
     "2단락 — El Niño가 무엇이고, 올해 왜 '슈퍼 엘니뇨'라고 불리는지 설명해 보세요.",
     "3단락 — Alpha School의 수업 방식이 보통 학교와 어떻게 다른지 비교해 보세요.",
     "마무리 — 이번 호를 읽고 가장 가 보고 싶은 곳과 그 이유를 한 문장으로 써 보세요.",
   ],
   "keyWords": ["El Niño", "Grand Egyptian Museum", "Alpha School", "mathemagician", "artifact"],
   "minWords": 60,
   "model": "This issue takes readers to some of the world's greatest places: the Grand Egyptian Museum in Cairo, the El Camino de Costa Rica trail, the Huajiang Canyon Bridge in China, the underwater sculpture park REEFLINE in Miami Beach, and the Murujuga Cultural Landscape in Australia. El Niño, a natural weather pattern that begins in the Pacific Ocean, may bring a Super El Niño this year. The issue also reports on NASA's Nancy Grace Roman Space Telescope and Sumatran tiger cubs, explains how Alpha Schools use AI to teach, and introduces Arthur Benjamin, a mathemagician who shows that mathematics is the science of patterns.",
   "modelKo": "이번 호는 독자들을 세계 최고의 장소들로 안내합니다. 카이로의 대 이집트 박물관, 엘 카미노 데 코스타리카 등산로, 중국의 화장 협곡 다리, 마이애미 비치의 바닷속 조각 공원 REEFLINE, 호주의 무루주가 문화 경관 등입니다. 태평양에서 시작되는 자연 날씨 패턴인 엘니뇨는 올해 '슈퍼 엘니뇨'가 될 수도 있습니다. 이번 호에는 NASA의 낸시 그레이스 로먼 우주 망원경과 수마트라 호랑이 새끼 소식, AI로 가르치는 알파 스쿨의 수업 방식, 그리고 수학이 패턴의 과학임을 보여 주는 수학 마술사 아서 벤저민의 인터뷰도 있습니다.",
 },
 "2026-11-2": {
   "title": "Hit the Road: Route 66 Turns 100 (Vol. 17, No. 4)",
   "oneLine": "이번 호는 100주년을 맞은 66번 국도와 냄새로 병을 찾는 영웅 쥐, 포켓몬 30주년 이야기를 전합니다.",
   "guide": [
     "1단락 — Route 66이 어떤 길인지(어디에서 어디까지, 얼마나 긴지) 소개해 보세요.",
     "2단락 — Route 66이 미국을 어떻게 하나로 이었는지, 오늘날 사람들이 어떻게 이 길을 기념하는지 설명해 보세요.",
     "3단락 — HeroRats가 어떤 훈련을 받고, 어떤 점에서 사람보다 뛰어난지 비교해 보세요.",
     "마무리 — 이번 호에 소개된 다른 주제(티카요, 포켓몬, Game of Pets) 중 하나를 골라 한두 문장으로 소개해 보세요.",
   ],
   "keyWords": ["Route 66", "centennial", "HeroRats", "tuberculosis", "Pokémon"],
   "minWords": 60,
   "model": "This issue celebrates the 100th anniversary of Route 66, the 2,400-mile highway from Chicago to Santa Monica, and describes how communities are marking its centennial. It also introduces HeroRats trained by APOPO to sniff out tuberculosis, reports the discovery of a new wild cat species called the ticaylo in the Andes, and previews the 2026 Youth Olympic Games in Senegal. Pokémon turns 30, and a reporter visits its World Championships in San Francisco. Finally, an interview with author Aaron Blabey explores his new book, Game of Pets, and the environmental message behind its humor.",
   "modelKo": "이번 호는 시카고에서 산타모니카까지 이어지는 2,400마일 도로, 66번 국도의 100주년을 기념하며 각 지역 사회가 어떻게 이를 축하하는지 소개합니다. APOPO가 결핵 냄새를 맡도록 훈련시킨 히어로 랫, 안데스산맥에서 발견된 새로운 야생 고양이 종 티카요, 세네갈에서 열리는 2026 청소년 올림픽 미리보기도 다룹니다. 포켓몬은 30주년을 맞았고, 기자는 샌프란시스코 세계 대회를 다녀옵니다. 마지막으로 작가 에런 블레이비와의 인터뷰에서 새 책 Game of Pets와 그 유머 뒤에 숨은 환경 메시지를 살펴봅니다.",
 },
}

# ── 자기 글쓰기 ────────────────────────────────────────────────────
writing = {
 "2026-12-1": {
   "topic": "Service Stars",
   "prompt": "This issue introduces young people who saw a problem and took action. Think of a problem in your school, town, or neighborhood that you care about. What small project could you start to help? Describe your idea and explain how it would make a difference.",
   "promptKo": "이번 호에는 문제를 보고 직접 행동에 나선 어린이들이 나옵니다. 학교, 동네, 지역 사회에서 내가 신경 쓰는 문제를 떠올려 보세요. 그것을 돕기 위해 어떤 작은 일을 시작할 수 있을까요? 내 아이디어를 소개하고 왜 도움이 될지 설명해 보세요.",
   "hints": ["What is the problem? Who does it affect?", "What exactly would you do? (a drive, a club, a collection...)", "Who could help you?", "How would your town or school be better?"],
   "starters": ["I care about ...", "My idea is to ...", "If we work together, ...", "This would make a difference because ..."],
   "minWords": 70,
 },
 "2026-12-2": {
   "topic": "Wildlife Crossing",
   "prompt": "A wildlife crossing helps animals move safely across a busy highway. Think of a place near your home where people and nature need to share space better. What could be built or changed there, and why is it important?",
   "promptKo": "야생동물 통로는 동물들이 번화한 고속도로를 안전하게 건너도록 도와줍니다. 집 근처에서 사람과 자연이 더 잘 함께 지낼 수 있도록 무언가 바뀌면 좋을 장소를 떠올려 보세요. 그곳에 무엇을 짓거나 바꿀 수 있을까요? 왜 중요할까요?",
   "hints": ["Where is the place, and what is the problem there?", "Which animals or plants live there?", "What would you build or change?", "How would people and animals both benefit?"],
   "starters": ["Near my home, there is ...", "One problem is that ...", "We could build ...", "This is important because ..."],
   "minWords": 70,
 },
 "2026-11-1": {
   "topic": "World's Greatest Places",
   "prompt": "TIME made a list of some of the world's most interesting places. Choose one place from this issue, or a place you know well, that should be on the World's Greatest Places list. Describe it and explain why it deserves to be on the list.",
   "promptKo": "TIME지는 세계에서 가장 흥미로운 장소들을 목록으로 정했습니다. 이번 호에 소개된 곳이나 내가 잘 아는 곳 중 '세계 최고의 장소' 목록에 들어가야 할 곳 하나를 골라 보세요. 그곳을 소개하고, 왜 목록에 들어갈 자격이 있는지 설명해 보세요.",
   "hints": ["Where is the place?", "What can visitors see or do there?", "What makes it special or different?", "What interesting fact should readers know?"],
   "starters": ["________ should be on the list because ...", "Visitors can ...", "It is special because ...", "One amazing fact is that ..."],
   "minWords": 70,
 },
 "2026-11-2": {
   "topic": "Route 66 Turns 100",
   "prompt": "Route 66, the historic highway from Chicago to Santa Monica, turns 100 this year. If you could plan a road trip to celebrate a historic place in Korea, where would you go? What would you see and learn along the way?",
   "promptKo": "시카고에서 산타모니카까지 이어지는 역사적인 도로, 66번 국도가 올해 100살이 되었습니다. 한국의 역사적인 장소를 기념하는 자동차 여행을 계획한다면 어디로 가고 싶나요? 가는 길에 무엇을 보고 배울 수 있을까요?",
   "hints": ["Where would you start and finish your trip?", "What places or foods would you stop for?", "What history would you learn along the way?", "Why would this trip be fun or meaningful?"],
   "starters": ["If I could plan a road trip, I would ...", "First, I would stop at ...", "Along the way, I would learn about ...", "This trip would be special because ..."],
   "minWords": 70,
 },
}

def main():
    os.makedirs(DATA, exist_ok=True)
    with open(os.path.join(DATA, "issues.json"), "w", encoding="utf-8") as f:
        json.dump(issues, f, ensure_ascii=False, indent=1)
    for ch in CHAPTERS:
        for kind, payload in (("quiz", {"questions": quiz[ch]}),
                              ("summary", summary[ch]), ("writing", writing[ch])):
            folder = os.path.join(DATA, kind)
            os.makedirs(folder, exist_ok=True)
            with open(os.path.join(folder, ch + ".json"), "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=1)
    print("built data for", len(CHAPTERS), "chapters")

if __name__ == "__main__":
    main()
