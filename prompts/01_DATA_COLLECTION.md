\# C&C 오픈세션 실습 1단계: 정보 수집\
\
수집 대상: GeekNews\
\
\## 1. 할 일\
\
아래 [수집 대상별 규칙] 중 위에 적은 하나를 골라, Python으로 최신 5건을 모으는 프로그램을 만들어 줘.\
코드만 보여 주지 말고 환경 확인 → 코드 작성 → 실행 → 검증 → 오류 수정까지 직접 진행해 줘.\
수집 대상이 비어 있거나 KBO, LCK, GeekNews 중 하나가 아니면 시작하기 전에 나에게 물어봐 줘.\
\
\## 2. 수집 대상별 규칙\
\
KBO 경기 결과\
\- 수집처: 한국어 위키백과의 2026년 한국시리즈 문서 (https\://ko.wikipedia.org/wiki/2026%EB%85%84\_%ED%95%9C%EA%B5%AD%EC%8B%9C%EB%A6%AC%EC%A6%88)\
\- robots.txt에서 이 문서 경로를 확인한 뒤, 쿼리 문자열 없이 문서 HTML을 한 번만 가져옴. /w/api.php는 수집에 사용하지 않음\
\- ‘경기 기록’ 절의 요약 표에서 1\~5차전 행을 읽음. 셀 안의 링크나 굵은 글씨는 표시 텍스트만 읽고, 날짜는 2026년 기준으로 저장\
\- 항목: 경기 날짜, 원정팀, 홈팀, 최종 점수, 승리 팀(점수로 계산) 또는 무승부, 구장, 원문 링크(문서 주소 뒤에 #N차전). 날짜 최신순으로 5건을 저장\
\- Python 표준 라이브러리(urllib.request, html.parser)로 처리. 표나 필수 항목을 읽을 수 없으면 확인한 내용과 실패 이유를 보고\
\- 데이터 라이선스: CC BY-SA 4.0, 출처 이름: 한국어 위키백과\
\
LCK 경기 결과\
\- 수집처: Leaguepedia Cargo API (https\://lol.fandom.com/api.php, action=cargoquery)\
\- 조회 조건(검증 완료, 그대로 사용):\
&#x20; tables=MatchSchedule\
&#x20; fields=DateTime_UTC,Team1,Team2,Team1Score,Team2Score,Winner,OverviewPage,BestOf\
&#x20; where=OverviewPage LIKE 'LCK/%' AND Winner IS NOT NULL\
&#x20; order_by=DateTime_UTC DESC, limit=5\
\- 응답의 필드 이름은 "DateTime UTC"처럼 밑줄 대신 공백으로 올 수 있음\
\- Winner가 1이면 Team1, 2이면 Team2가 승리\
\- 시각은 UTC로 들어 있으니 KST로 바꿔 저장\
\- 항목: 경기 날짜와 시각(KST), 두 팀, 세트 스코어, 승리 팀, 대회 이름, 원문 링크(https\://lol.fandom.com/wiki/ 뒤에 OverviewPage)\
\- 데이터 라이선스: CC BY-SA 3.0, 출처 이름: Leaguepedia\
\
GeekNews 개발 뉴스\
\- 수집처: GeekNews RSS (https\://news.hada.io/rss/news), 다른 주소로 넘어가는(redirect) 것은 정상\
\- 피드는 Atom 형식(feed/entry)으로 옴: 제목은 title, 링크는 link의 href, 시각은 published(없으면 updated)\
\- 최신 글 5건의 제목, 링크, 게시 시각(KST)만 저장\
\- 글 본문과 요약은 저장하지도 보내지도 않음\
\- 데이터 라이선스: 없음(null), 출처 이름: GeekNews\
\
\## 3. 수집처 이용 조건과 요청 규칙\
\
\- 고른 수집처 하나만 사용하고 다른 곳으로 바꾸지 않음. 쓸 수 없으면 이유를 보고하고 멈춤\
\- 수집 전에 robots.txt와 API 이용 규칙을 확인하고 결과를 보고\
\- 모든 요청에 프로그램 이름과 내 GitHub 저장소 주소를 담은 User-Agent 사용 (예: cnc-collector/1.0 (https\://github.com/내아이디/저장소이름)). 같은 와이파이에서 여럿이 요청하므로 이것이 없으면 요청 제한에 바로 걸림\
\- 요청은 한 번에 하나씩 보내고, 결과를 캐시해서 다시 실행해도 같은 요청을 반복하지 않음\
\- 429(요청 제한)가 나면 Retry-After만큼 기다린 뒤 한 번만 다시 시도하고, 403이 나면 바로 멈춤\
\- 결과가 0건이면 성공으로 처리하지 않고 원인을 분석\
\- 가상의 데이터를 실제 결과처럼 사용하지 않고, 확인할 수 없는 값은 추측하지 않음\
\
\## 4. 저장 형식\
\
collected.json에 아래 형식으로 저장하고, 결과를 터미널에도 출력해 줘.\
\
{\
&#x20; "source_id": "kbo" 또는 "lck" 또는 "geeknews",\
&#x20; "title": "알림 제목 (예: KBO 최근 경기 결과)",\
&#x20; "source_name": "출처 이름",\
&#x20; "source_url": "수집한 문서 또는 피드 주소",\
&#x20; "license": "CC BY-SA 4.0" 또는 "CC BY-SA 3.0" 또는 null,\
&#x20; "collected_at": "수집 시각 (UTC, ISO 8601)",\
&#x20; "items": [\
&#x20;   { "title": "한 줄 제목", "detail": "날짜·점수·승리 팀 등 한 줄 설명", "url": "원문 링크", "date_kst": "YYYY-MM-DD 또는 YYYY-MM-DD HH:MM" }\
&#x20; ]\
}\
\
\- items는 최신순 5건, 같은 항목 중복 없음\
\- 경기라면 title에 "팀 점수 : 점수 팀", detail에 날짜·대회·승리 팀을 넣음\
\- 뉴스라면 title에 글 제목, detail에 게시 시각을 넣음\
\
\## 5. 개발 환경\
\
\- 현재 프로젝트 폴더에서 작업하고, 기존 파일을 임의로 삭제하지 않음\
\- Python 설치 여부와 버전을 확인하고, 없으면 설치 방법을 보고한 뒤 내 승인을 받고 설치\
\- 필요한 Python 라이브러리 확인 및 설치\
\- Windows PowerShell에서 한글 출력이 깨지지 않도록 UTF-8 적용\
\
\## 6. 생성 파일\
\
\- collector.py: 수집 프로그램\
\- collected.json: 실제 수집 결과\
\- requirements.txt: 필요한 라이브러리\
\- DATA_LICENSE.md: 수집처, 이용 조건, 라이선스\
\- prompts/01_DATA_COLLECTION.md: 이번 프롬프트 원문\
\
필요하면 .gitignore에 캐시와 임시 파일 제외 규칙을 추가해 줘. collected.json은 제외하지 않음.\
\
\## 7. 실행 및 검증\
\
\- 작성한 프로그램을 직접 실행하고 collected.json이 저장됐는지 확인\
\- 5건과 필수 항목이 모두 있는지, 중복과 잘못된 날짜가 없는지 확인\
\- 수집처의 원본과 결과를 비교\
\- 오류가 나면 분석하고 고친 뒤 다시 검증\
\- 실제 검증한 항목과 검증하지 못한 항목을 구분\
\
\## 8. 완료 보고\
\
\- 고른 수집 대상과 수집처\
\- 이용 조건 확인 결과\
\- 생성 및 수정한 파일 목록\
\- 실제 수집 결과 5건\
\- 실행 및 검증 결과\
\- 발생한 오류와 해결 과정\
\- 남아 있는 문제\
\
설명은 한글로 하고, 코드에는 한글 주석을 달아 줘.\
\
이번 단계에서는 정보 수집까지만 진행해 줘.\
\
Discord 연동, GitHub Actions, 웹사이트 수정, Commit 및 Push는 진행하지 마.
