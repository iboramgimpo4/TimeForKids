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
                            "pages": 8, "audioReady": True,
                            "accent": "#D5261F",
                        },
                        {
                            "id": "2026-12-2", "month": 12, "chapter": 2, "label": "2챕터",
                            "title": "Animal Effort: Wildlife Crossing",
                            "titleKo": "동물을 위한 노력 · 야생동물 생태 다리",
                            "issue": "Vol. 17, No. 6", "date": "November 6, 2026",
                            "cover": "assets/pages/2026-12-2/page-01.jpg",
                            "pages": 8, "audioReady": True,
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
                            "pages": 8, "audioReady": False,
                            "accent": "#1B7FA8",
                        },
                        {
                            "id": "2026-11-2", "month": 11, "chapter": 2, "label": "2챕터",
                            "title": "Hit the Road: Route 66 Turns 100",
                            "titleKo": "길 위로 · 100살이 된 66번 국도",
                            "issue": "Vol. 17, No. 4", "date": "October 9, 2026",
                            "cover": "assets/pages/2026-11-2/page-01.jpg",
                            "pages": 8, "audioReady": False,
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
   q(2, "Why did Alexa collect signatures on a petition?",
     ["To raise money to build a new library",
      "To save a local library from budget cuts",
      "To get more books for her school library",
      "To ask the city to hire more librarians"], 1,
     "캘리포니아의 11세 알렉사는 예산 삭감으로 위기에 놓인 동네 도서관을 구하려고 청원서에 서명을 받아 시의회 예산 회의에서 발표했습니다. (2쪽)"),
   q(2, "What is Ready Together?",
     ["A program that teaches kids about hurricane preparedness",
      "A club where students build robots and solve puzzles",
      "A group that makes bracelets for homeless animals",
      "A class that teaches kids to speak in public"], 0,
     "크리말디 형제는 2022년 허리케인 이언이 상륙한 뒤 아이들이 허리케인 대비에 참여하도록 Ready Together 프로그램을 만들었습니다. (2쪽)"),
   q(2, "What does Evan's nonprofit, Ivan the Angelfish, try to improve?",
     ["Public parks", "Mental health", "School lunches", "Animal shelters"], 1,
     "에번은 수족관과 테라리움으로 정신 건강을 돕는 비영리 단체 Ivan the Angelfish를 세웠습니다. (2쪽)"),
   q(3, "What is Kicking for Miracles?",
     ["A soccer club for young athletes",
      "A reading program for kids",
      "A tae kwon do charity event",
      "A bracelet sale for rescue pets"], 2,
     "데클란 창은 9년째 태권도 자선 행사 'Kicking for Miracles'에 참여하며 보건 단체를 돕고 있습니다. 이 행사로 모은 돈은 10만 달러가 넘습니다. (3쪽)"),
   q(4, "Who are LGM bags designed to help?",
     ["Children with autism", "New police officers", "Hospital nurses", "School bus drivers"], 0,
     "LGM 가방은 응급 구조 요원들이 도움이 필요한 자폐 아동을 진정시킬 수 있도록 만든 가방입니다. (4~5쪽)"),
   q(5, "What is Ledger's father's job?",
     ["A firefighter", "A paramedic", "A police officer", "A school teacher"], 2,
     "레저의 아버지 J.T. 맨은 버지니아 프린스 조지 카운티 경찰서의 경사입니다. (5쪽)"),
   q(5, "What led Ledger to create the LGM bags?",
     ["His school asked him to start a service project",
      "He read a book about children with autism",
      "His father told him about a lost autistic child",
      "He wanted to help his mother at the hospital"], 2,
     "경찰관인 아버지 J.T. 맨이 실종된 자폐 아동 신고를 받았다는 이야기를 해 주자 레저는 가방 아이디어를 떠올렸습니다. 그 아동은 몇 시간 뒤 무사히 발견되었습니다. 레저 자신도 자폐가 있습니다. (5쪽)"),
   q(5, "Why do LGM bags include headphones, sunglasses, and blankets?",
     ["First responders need them during long night shifts",
      "They are the easiest items for families to donate",
      "They help children practice reading in the car",
      "Some children are sensitive to noise, light, and touch"], 3,
     "자폐 아동은 큰 소리, 밝은 빛, 손길에 예민할 수 있어서 헤드폰·선글라스·담요를 넣습니다. 말을 하지 못하는 아동을 위해서는 지우개 보드도 함께 넣습니다. (5쪽)"),
   q(6, "Where did Sarah Ruggins finish her record-breaking bike ride across Europe?",
     ["Tarifa, Spain", "Nordkapp, Norway", "London, England", "Rome, Italy"], 1,
     "사라는 스페인 타리파에서 출발해 9개국을 지나 노르웨이 노르드카프에 가장 빠르게 도착했습니다. (6쪽)"),
   q(6, "Why does World Bicycle Relief give bicycles to people in remote areas?",
     ["To help sell them in local shops", "To fight mobility poverty",
      "To train for cycling races", "To carry tourists around cities"], 1,
     "월드 바이시클 릴리프는 버스나 기차가 없는 외진 지역 사람들에게 자전거를 줘서 이동 빈곤과 싸웁니다. (6쪽)"),
 ],
 "2026-12-2": [
   q(2, "Why are the midterm elections held?",
     ["To elect the president of the United States",
      "To elect members of the U.S. Congress",
      "To choose the members of the Supreme Court",
      "To decide how long a president serves"], 1,
     "중간선거는 대통령 임기의 중간쯤에 열리며 미국 의회 의원을 뽑는 선거입니다. 올해는 하원 435석 전부와 상원 100석 중 35석, 모두 470석이 걸려 있었고 여러 주에서는 주지사도 뽑았습니다. (2쪽)"),
   q(2, "Why does having the most seats in Congress matter?",
     ["That party chooses the president's cabinet members",
      "That party sets the date of the next election",
      "That party decides which bills are considered",
      "That party controls every state government budget"], 2,
     "하원이나 상원에서 의석이 가장 많은 정당은 어떤 법안을 다룰지, 통과시킬지를 정하는 데 유리합니다. 지금은 공화당이 양원을 장악하고 있고 민주당은 이를 바꾸려 합니다. (2쪽)"),
   q(2, "Why is early voting helpful to voters?",
     ["It lets them vote more than once in an election",
      "It lets them skip registering before they vote",
      "It gives them a longer ballot than voting in person",
      "It gives voters flexibility and shorter lines"], 3,
     "대부분의 주에서는 투표일인 11월 3일 전에 직접 또는 우편으로 미리 투표할 수 있습니다. 사전 투표는 유권자에게 시간을 벌어 주고 투표일의 긴 줄을 줄여 줍니다. (2쪽)"),
   q(2, "What do polls say is the biggest issue for voters this year?",
     ["Health care and the price of medicine",
      "The economy and the cost of food and gas",
      "Climate change and extreme weather",
      "Immigration and border security"], 1,
     "올해 가장 큰 쟁점은 경제였습니다. 10월 퓨 리서치 센터 조사에서 등록 유권자의 84%가 경제 문제를 '매우 중요하다'고 답했고, 양당 유권자 모두에게 1위 쟁점이었습니다. (2쪽)"),
   q(5, "What does the Wallis Annenberg Wildlife Crossing go over?",
     ["A 10-lane section of U.S. 101", "A river in Griffith Park",
      "A railway in Los Angeles", "A canyon in Santa Monica"], 0,
     "이 생태 다리는 로스앤젤레스 카운티의 101번 국도 10차선 구간 위를 가로지릅니다. (5쪽)"),
   q(5, "Why is U.S. 101 a problem for mountain lions?",
     ["It carries too much noise for them to hunt at night",
      "It gives them too little space to raise their cubs",
      "It keeps them from finding mates in other areas",
      "It brings food that is not healthy for them"], 2,
     "생물학자 제프 시키치는 101번 국도가 퓨마에게 '큰 장벽'이라고 말합니다. 무리가 오래 떨어져 지내면 다른 지역의 짝을 만날 기회가 줄어 개체군 전체가 약해집니다. (5쪽)"),
   q(5, "Why is the wildlife crossing covered with soil, plants, and rock piles?",
     ["To keep the bridge cool during hot California summers",
      "To stop people from walking on the bridge at night",
      "To help the plants grow on the bridge more quickly",
      "To look natural and give small animals hiding places"], 3,
     "1억 1,400만 달러를 들인 이 다리는 12월 2일 문을 연 뒤 주변 땅과 똑같이 보이고 느껴지도록 흙과 식물로 덮여 있습니다. 작은 돌무터기는 코요테·도마뱀·곤충의 숨을 곳이 됩니다. (5쪽)"),
   q(6, "What is the name of NASA's yearlong simulated mission?",
     ["Artemis Lunar Base", "Moon and Mars Exploration Analog",
      "Red Planet Test Run", "Johnson Space Center Mission"], 1,
     "NASA의 1년짜리 모의 우주 임무는 '달·화성 탐사 아날로그'라고 불립니다. (6쪽)"),
   q(5, "Who was P-22?",
     ["A famous mountain lion from Griffith Park",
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
   q(2, "How does El Niño usually change winter weather in the United States?",
     ["Colder winters in the north and less rain in the south",
      "The same weather in every part of the country",
      "Warmer winters in the north and more rain in the south",
      "Dry winters in the north and colder summers in the south"], 2,
     "미국에서 엘니뇨는 보통 북부 주에 따뜻한 겨울을, 남부 주에는 비와 눈을 더 많이 가져오며 심한 날씨의 위험도 높입니다. (2쪽)"),
   q(2, "What happens to the trade winds during an El Niño year?",
     ["They blow much stronger than usual", "They slow down or even blow in reverse",
      "They stop blowing over the Atlantic Ocean", "They carry cold water to the western Pacific"], 1,
     "엘니뇨가 오는 해에는 무역풍이 느려지거나 심지어 반대 방향으로 불기도 합니다. (2쪽)"),
   q(2, "What makes this year's El Niño a 'Super El Niño'?",
     ["It started later than any El Niño on record",
      "It is getting stronger unusually fast",
      "It will last for more than five years",
      "It brought more rain than any El Niño before"], 1,
     "올해 엘니뇨는 빠르게 강해지고 있어 전문가들은 그 영향이 평소보다 클 수 있다고 봅니다. 터프츠 대학의 에린 코클런 데 페레스는 기록적인 사건이 될 수 있다고 말합니다. (2쪽)"),
   q(3, "What can the Nancy Grace Roman Space Telescope do?",
     ["It can see 100 times more sky than Hubble or Webb",
      "It can travel to Mars and bring samples back to Earth",
      "It can take pictures of Earth from the Moon",
      "It can send astronauts to the space station"], 0,
     "허블이나 제임스 웹보다 100배 넓은 하늘을 볼 수 있습니다. (3쪽)"),
   q(4, "The Grand Egyptian Museum holds every item found in whose tomb?",
     ["King Tut's tomb", "Cleopatra's tomb", "Ramses II's tomb", "Alexander's tomb"], 0,
     "박물관에는 투탕카멘 왕의 무덤에서 발견된 모든 유물이 보관되어 있습니다. (4쪽)"),
   q(4, "What can visitors see along the El Camino de Costa Rica?",
     ["Ancient rock carvings and extinct animals",
      "Rivers, rainforests, monkeys, and iguanas",
      "Glass paths, a sky cafe, and an elevator",
      "Underwater sculptures and a snorkel trail"], 1,
     "코스타리카를 가로지르는 174마일 등산로 '엘 카미노 데 코스타리카'에서는 강과 열대우림, 원숭이·이구아나 같은 동물을 볼 수 있습니다. (4쪽)"),
   q(5, "What can visitors do at the Huajiang Canyon Bridge?",
     ["Swim through an underwater sculpture park",
      "Walk from the bridge to the Pyramids of Giza",
      "Hike a rainforest trail to see wild monkeys",
      "Walk on a glass path and ride a glass elevator"], 3,
     "중국 구이저우성의 화장 협곡 다리에서는 두 산을 잇는 유리 길을 걸을 수 있고, 유리 엘리베이터를 타고 올라가 하늘 카페에서 식사할 수도 있습니다. (5쪽)"),
   q(5, "What is special about the rock carvings in Murujuga?",
     ["They were made by visitors in the last few years",
      "They are underwater and can only be seen by divers",
      "They are very old and show animals that no longer exist",
      "They show the first people who lived in ancient Egypt"], 2,
     "서호주 무루주가 문화 경관에는 수천 마일에 걸친 고대 암각화가 있고, 최대 5만 년 전의 것도 있습니다. 그중에는 타이스메니아 호랑이처럼 지금은 멸종한 동물을 새긴 것도 있습니다. (5쪽)"),
   q(6, "Who leads classrooms at an Alpha School?",
     ["Adult guides, not teachers", "Only AI robots that teach all subjects", "Traditional subject teachers", "Older students from other schools"], 0,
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
   q(5, "Why was it hard to drive long distances when Route 66 was created?",
     ["Cars could only drive on interstate highways",
      "There were no gas stations outside big cities",
      "Most roads were dirt and were not connected",
      "The government had banned long road trips"], 2,
     "66번 국도가 생겼을 때 미국의 도로는 대부분 흙길이었고 서로 이어지지 않아 먼 거리를 운전하기 어려웠습니다. 66번 국도가 그 길들을 이어 주었고, 1938년에는 전 구간이 포장되었습니다. (5쪽)"),
   q(5, "Why are communities along Route 66 holding festivals this year?",
     ["To raise money to repair the old road",
      "To celebrate the road's 100th anniversary",
      "To open a new interstate highway nearby",
      "To honor the Native American trails"], 1,
     "1926년에 만들어진 66번 국도는 올해 100주년(센테니얼)을 맞았습니다. 공식 생일은 11월 11일이지만 길을 따라 있는 도시들은 일 년 내내 축제로 축하합니다. (5쪽)"),
   q(5, "What is the Blue Whale of Catoosa?",
     ["A famous roadside attraction in Oklahoma", "A large aquarium on the California coast",
      "A movie about a whale on Route 66", "A gas station built inside a whale"], 0,
     "캐투사 블루 웨일은 오클라호마주의 별난 도로변 명소로, 높이 20피트, 길이 80피트입니다. (5쪽)"),
   q(6, "What do APOPO's HeroRats use to help detect tuberculosis?",
     ["Their sharp eyesight", "Their strong sense of smell", "Their loud squeaks", "Their fast running speed"], 1,
     "아프리카주머니쥐인 히어로 랫은 뛰어난 후각으로 결핵(TB)을 찾아냅니다. (6쪽)"),
   q(6, "Why do HeroRats double-check patient samples?",
     ["To test whether the samples are safe to throw away",
      "To train new lab technicians in Tanzania",
      "To learn which medicines work best for TB",
      "To catch TB cases that health facilities missed"], 3,
     "히어로 랫은 지금 환자 검체를 다시 확인하는 '백업' 역할을 합니다. APOPO에 따르면 2025년 탄자니아에서 쥐들이 의료기관이 놓친 결핵 2,500건이 넘는 사례를 찾아냈습니다. (6쪽)"),
   q(7, "In which country did Pokémon debut on February 27, 1996?",
     ["Japan", "The United States", "South Korea", "England"], 0,
     "포켓몬은 1996년 2월 27일 일본에서 처음 나왔습니다. (7쪽)"),
   q(7, "According to a championship attendee, what does Pokémon do?",
     ["It teaches kids how to take care of real animals",
      "It brings together people of all backgrounds and ages",
      "It helps young players become famous very quickly",
      "It gives fans a way to earn money from their cards"], 1,
     "8월 28~30일 샌프란시스코에서 열린 2026 포켓몬 월드 챔피언십에는 5만 명이 넘는 팬이 모였습니다. 한 참가자는 포켓몬이 '모든 배경과 모든 나이의 사람들을 하나로 모은다'고 말했습니다. (7쪽)"),
   q(2, "How did scientists realize Tigrino is a new kind of wild cat?",
     ["They watched him hunt at night in the Andes",
      "They read old stories about the tlicayo cat",
      "They compared his DNA with other wild cats' DNA",
      "They measured the size of his tail and ears"], 2,
     "사육사들은 티그리노를 온실라(야생 고양이의 한 종)라고 생각했지만, 과학자 파올라 노갈레스-아스카룬스가 몸집이 작고 점무늬가 다르다는 것을 알아챈 뒤 다른 과학자들과 DNA를 비교해 새 종임을 확인했습니다. (2쪽)"),
   q(8, "In Aaron Blabey's book Game of Pets, what are the pets secretly part of?",
     ["An intergalactic game show", "A school science fair", "A pirate treasure hunt", "A national pet contest"], 0,
     "책 속의 반려동물들은 사실 은하를 넘나드는 게임 쇼의 일부입니다. (8쪽)"),
 ],
}

# ── 요약 가이드 + 모범 요약 (챕터마다 가장 길고 요약하기 좋은 기사 1편) ─────
# 2026-11-1 은 p.4~5 'WORLD'S GREATEST PLACES'(5곳 소개 묶음)보다 p.2 'TFK EXPLAINS: EL NIÑO'가
# 한 편의 완결된 기사(약 380단어, 원인→영향→대비 구조)라 요약 대상으로 골랐다.
summary = {
 "2026-12-1": {
   "title": "Service Stars: Comfort Kits (Vol. 17, No. 5)",
   "articleTitle": "PACKED WITH CARE",
   "articleTitleKo": "이달의 샤이닝 스타, 레저 맨",
   "articlePage": 5,
   "oneLine": "버지니아의 9살 레저 맨이 자폐 아동을 진정시키는 물건을 담은 LGM 가방을 만들어 응급 구조 요원에게 나눠 주는 이야기예요.",
   "guide": [
     "1단락 — LGM 가방이 무엇인지(누가 만들었는지, 무엇을 담는지) 소개해 보세요.",
     "2단락 — 레저가 가방을 만들게 된 계기를 아버지 이야기와 함께 설명해 보세요.",
     "3단락 — 가방 속 물건이 자폐 아동에게 왜 도움이 되는지 기사 속 예를 들어 써 보세요.",
     "마무리 — 지금까지 몇 개를 나눠 주었고 레저의 다음 목표가 무엇인지 한 문장으로 써 보세요.",
   ],
   "keyWords": ["LGM bag", "first responder", "autism", "fidget spinner", "headphones", "stuffed animal"],
   "minWords": 60,
   "model": "This article is about Ledger Mann, a nine-year-old from Virginia who created LGM bags for first responders. The clear backpacks hold stuffed animals, fidget spinners, headphones, sunglasses, and dry erase boards. These items help calm children with autism, who may be sensitive to loud noises, bright lights, or touch, and who may not speak. Ledger had the idea after his father, a police sergeant, told him about a missing autistic child. Ledger and his dad have packed and distributed more than 450 bags to police officers, firefighters, and paramedics. He started with $100 from his piggy bank. Now every ambulance in Ulster County, New York has one, and Ledger wants to cover all of America.",
   "modelKo": "이 기사는 응급 구조 요원을 위해 LGM 가방을 만든 버지니아의 9살 레저 맨 이야기입니다. 투명한 백팩에는 봉제 인형, 피젯 스피너, 헤드폰, 선글라스, 지우개 보드가 들어 있습니다. 이런 물건은 큰 소리나 밝은 빛, 손길에 예민하고 말을 하지 못할 수도 있는 자폐 아동을 진정시키는 데 도움이 됩니다. 레저는 경찰관인 아버지가 실종된 자폐 아동 이야기를 해 준 뒤 이 아이디어를 떠올렸습니다. 레저와 아버지는 450개가 넘는 가방을 만들어 경찰관, 소방관, 구급대원에게 나눠 주었습니다. 처음에는 저금통에서 꺼낸 100달러로 시작했고, 지금은 뉴욕 얼스터 카운티의 모든 구급차에 가방이 한 개씩 있습니다. 레저의 목표는 미국 전체를 채우는 것입니다.",
 },
 "2026-12-2": {
   "title": "Animal Effort: Wildlife Crossing (Vol. 17, No. 6)",
   "articleTitle": "WILDLIFE CROSSING",
   "articleTitleKo": "야생동물 생태 다리",
   "articlePage": 5,
   "oneLine": "로스앤젤레스의 101번 국도 위에 세계에서 가장 큰 야생동물 다리가 12월 2일 문을 열어요.",
   "guide": [
     "1단락 — 월리스 애넌버그 야생동물 통로가 무엇인지(어디에, 무엇 위에, 언제 여는지, 공사비) 소개해 보세요.",
     "2단락 — 고속도로가 야생동물에게 왜 문제가 되는지와, 생태 다리가 그 문제를 어떻게 푸는지 설명해 보세요.",
     "3단락 — 다리가 모든 크기의 동물을 위해 어떻게 만들어졌는지, 과학자들이 무엇으로 동물을 관찰하는지 써 보세요.",
     "마무리 — P-22가 '도시 야생동물의 대사'라고 불린 까닭을 내 말로 한 문장 써 보세요.",
   ],
   "keyWords": ["wildlife crossing", "U.S. 101", "habitat", "mountain lion", "coyote", "P-22"],
   "minWords": 60,
   "model": "This article is about the Wallis Annenberg Wildlife Crossing, which opens on December 2 over a 10-lane section of U.S. 101 in Los Angeles County. The $114 million bridge will be the largest wildlife crossing ever built. Freeways split habitats, so animals cannot safely move from one side to the other. For mountain lions, the 101 is a major barrier. When groups stay apart, they have fewer chances to find mates and the whole population gets weaker. The crossing is covered with soil and plants, and rock piles give small animals such as coyotes, lizards, and insects hiding places. More than 50 remote cameras and tracking collars will show which animals use it. P-22, a famous mountain lion from Griffith Park, is remembered as an ambassador for urban wildlife, and the crossing is part of his legacy.",
   "modelKo": "이 기사는 로스앤젤레스 카운티의 101번 국도 10차선 위에 12월 2일 문을 여는 월리스 애넌버그 야생동물 통로를 다룹니다. 1억 1,400만 달러가 든 이 다리는 지금까지 지어진 야생동물 통로 가운데 가장 큽니다. 고속도로는 서식지를 갈라놓아 동물이 안전하게 건너가지 못하게 합니다. 퓨마에게 101번 국도는 큰 장벽입니다. 무리가 떨어져 지내면 짝을 만날 기회가 줄어들어 개체군 전체가 약해집니다. 이 다리는 흙과 식물로 덮여 있고, 작은 돌무더기가 코요테·도마뱀·곤충 같은 작은 동물의 은신처가 됩니다. 50대가 넘는 원격 카메라와 추적 목걸이가 어떤 동물이 다리를 이용하는지 보여 줄 것입니다. 그리피스 공원에 살던 유명한 퓨마 P-22는 도시 야생동물의 대사로 기억되며, 이 다리는 그의 유산입니다.",
 },
 "2026-11-1": {
   "title": "See the World: World's Greatest Places (Vol. 17, No. 3)",
   "articleTitle": "TFK EXPLAINS: EL NIÑO",
   "articleTitleKo": "엘니뇨, 무엇일까요?",
   "articlePage": 2,
   "oneLine": "태평양에서 시작해 전 세계 날씨를 바꾸는 엘니뇨가 올해는 기록적인 '슈퍼 엘니뇨'가 될 수 있다고 해요.",
   "guide": [
     "1단락 — 엘니뇨가 무엇이고 얼마나 자주 일어나는지, 어디에서 시작하는지 소개해 보세요.",
     "2단락 — 보통 때 무역풍이 하는 일과 엘니뇨가 오는 해에 달라지는 점을 비교해 보세요.",
     "3단락 — 엘니뇨가 미국의 날씨에 어떤 영향을 주는지 써 보세요.",
     "마무리 — 올해가 '슈퍼 엘니뇨'라고 불리는 이유와 사람들이 준비하는 방법을 한 문장으로 써 보세요.",
   ],
   "keyWords": ["El Niño", "trade winds", "Pacific Ocean", "Super El Niño", "forecast", "emergency alert"],
   "minWords": 50,
   "model": "El Niño is a huge natural weather pattern that appears every two to seven years. It starts in the Pacific Ocean but changes weather all over the world. Usually, trade winds push warm water to the western Pacific near Indonesia and Australia. During an El Niño year the trade winds slow down or even blow in reverse, so warm water moves east. Its effects usually last nine to 12 months. In the United States, El Niño often brings warmer winters to the northern states and more rain and snow to the south, and it raises the risk of severe weather. This year's El Niño is getting stronger fast, so experts call it a Super El Niño and say it could be a record-setting event. People can prepare by signing up for emergency alerts and paying attention to local forecasts.",
   "modelKo": "엘니뇨는 2~7년마다 평균적으로 나타나는 거대한 자연 날씨 패턴입니다. 태평양에서 시작하지만 전 세계의 날씨를 바꿉니다. 보통은 무역풍이 따뜻한 바닷물을 인도네시아와 오스트레일리아 근처 서태평양으로 밀어냅니다. 엘니뇨가 오는 해에는 무역풍이 느려지거나 반대로 불어 따뜻한 물이 동쪽으로 이동합니다. 그 영향은 보통 9~12개월 이어집니다. 미국에서는 북부 주에 따뜻한 겨울을, 남부 주에 비와 눈을 더 많이 가져오고, 심한 날씨의 위험을 높입니다. 올해 엘니뇨는 빠르게 강해지고 있어 전문가들은 '슈퍼 엘니뇨'라 부르며 기록적인 사건이 될 수 있다고 말합니다. 사람들은 비상 알림을 신청하고 지역 예보에 주의를 기울여 대비할 수 있습니다.",
 },
 "2026-11-2": {
   "title": "Hit the Road: Route 66 Turns 100 (Vol. 17, No. 4)",
   "articleTitle": "MILES OF HISTORY",
   "articleTitleKo": "100살이 된 66번 국도",
   "articlePage": 5,
   "oneLine": "1926년에 문을 연 66번 국도가 100주년을 맞아 미국 곳곳에서 축제와 퍼레이드로 축하받고 있어요.",
   "guide": [
     "1단락 — 66번 국도가 어디에서 어디까지 이어지는지, 길이가 얼마인지 소개해 보세요.",
     "2단락 — 66번 국도가 생겼을 때 미국의 도로 사정은 어땠고, 이 길이 무엇을 이어 주었는지 설명해 보세요.",
     "3단락 — 스프링필드와 털사가 100주년을 어떻게 축하했는지 예를 들어 써 보세요.",
     "마무리 — 'This road is everybody's road.'라는 말이 무슨 뜻인지 내 말로 한 문장 써 보세요.",
   ],
   "keyWords": ["Route 66", "centennial", "Chicago", "Santa Monica", "classic car parade", "interstate highway"],
   "minWords": 60,
   "model": "This article is about Route 66, one of the most famous roads in the United States, which turns 100 this year. The 2,400-mile highway runs from Chicago, Illinois, to Santa Monica, California, and was established in 1926. When Route 66 was created, most American roads were made of dirt and many were not connected, so driving long distances was hard. Route 66 connected a lot of them, and by 1938 all of it was paved. In the 1950s, families used it for sightseeing and stopped at gas stations, shops, and motels. Today it is a historic road and is no longer part of the numbered interstate highway system, but visitors can still drive on much of it. Communities are celebrating its centennial: Springfield, Missouri held the national kickoff celebration, and Tulsa, Oklahoma hosted the largest classic car parade in history with more than 3,500 drivers.",
   "modelKo": "이 기사는 미국에서 가장 유명한 도로 가운데 하나인 66번 국도가 올해 100살이 된 이야기입니다. 2,400마일에 이르는 이 도로는 일리노이주 시카고에서 캘리포니아주 산타모니카까지 이어지며 1926년에 만들어졌습니다. 66번 국도가 생겼을 때 미국의 도로는 대부분 흙길이었고 서로 이어지지 않아 먼 거리를 운전하기 어려웠습니다. 66번 국도는 그 길들을 이어 주었고 1938년에는 전 구간이 포장되었습니다. 1950년대에는 가족들이 이 길로 여행을 다니며 주유소, 가게, 모텔에 들렀습니다. 오늘날 66번 국도는 역사적인 도로가 되어 번호가 붙은 주간고속도로 체계에서는 빠졌지만, 많은 구간을 여전히 운전할 수 있습니다. 각 지역은 100주년을 축하하고 있습니다. 미주리주 스프링필드에서는 전국 기념 시작 행사가 열렸고, 오클라호마주 털사에서는 3,500명이 넘는 운전자가 참가한 역사상 가장 큰 클래식 자동차 퍼레이드가 열렸습니다.",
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

def keep_issue_audio(fresh):
    """이전 issues.json 의 기사별 음원 목록(articles·audioReady)을 이어받는다.

    음원·쪽 이미지는 build_audio.py·build_pages.py 가 채우는 값이라 이 스크립트의
    호수 틀에는 없다. 그대로 덮어쓰면 앱의 기사별 음원 목록이 사라지므로, 기존 파일에
    있던 값만 id 로 찾아 옮겨 둔다.
    """
    path = os.path.join(DATA, "issues.json")
    if not os.path.exists(path):
        return fresh
    try:
        with open(path, encoding="utf-8") as f:
            old = json.load(f)
    except (ValueError, OSError):
        return fresh
    keep = {}
    for y in old.get("years", []):
        for m in y.get("months", []):
            for it in m.get("issues", []):
                keep[it.get("id")] = it
    for y in fresh["years"]:
        for m in y["months"]:
            for it in m["issues"]:
                src = keep.get(it["id"])
                if not src:
                    continue
                for k in ("articles", "audioReady", "audioDuration"):
                    if k in src:
                        it[k] = src[k]
    return fresh


def main():
    os.makedirs(DATA, exist_ok=True)
    merged = keep_issue_audio(issues)  # 기존 파일을 먼저 읽은 뒤에 쓴다
    with open(os.path.join(DATA, "issues.json"), "w", encoding="utf-8") as f:
        json.dump(merged, f, ensure_ascii=False, indent=1)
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
