# 일본 갈래 — 작업 폴더에서 건진 파일

앱 주소: https://claude.ai/artifact/1mcLjiq7g5QkwTq7LKiUsZ (2026-12-23 기준 Version 74)

## 이 폴더에 있는 것

| 파일 | 내용 |
|---|---|
| `stage17_trip_date.py` | 계획 탭의 출발 날짜 기능을 넣은 빌드 단계 (Version 72). 쉬는 날 규칙 42곳(`CLD`)이 들어 있음 |
| `holidays.js` | 일본 공휴일 계산과 "공휴일이면 다음 날 휴무" 처리 (Version 73~74에서 게시된 페이지에 직접 넣은 코드) |
| `holidays_test.js` | 위 계산을 따로 돌려 보는 테스트. `node holidays_test.js` |
| `app/` | 게시된 앱 전체 사본 (Version 74, 2026-12-27에 내려받음). `index.html`과 `data/` 38개 파일, 게시본과 해시 일치 |
| `livetest.js`, `maptest.js` | `app/`을 로컬 서버(8768)로 띄워 계획 탭·지도·호텔 검색을 돌려 보는 테스트. d3와 topojson은 `libs/`에 npm으로 받아 둬야 함 |
| `datetest.js`, `datetest2.js` | 날짜 기능 화면 테스트 (Playwright, 로컬 서버 8768번 포트 기준) |

## 여기에 없는 것

2026-12-23에 세션 컨테이너가 교체되면서 원래 작업 폴더가 사라졌고, 그 전에는 저장소에 올린 적이 없다.

- 빌드 스크립트 `build_allin.py`, `postlink.py`, `postfix.py` ~ `postfix16.py`, `rebuild.sh`
- 영업시간 원본 `hours_*.json` 7개와 공식 페이지 확인 기록 `verify_*.json`
- 지도·경로 원본(`geo/`)과 생성 스크립트
- 검수 스크립트 `audit.js` 등과 버전별 백업

앱의 완성본은 `app/`에 통째로 있다. 영업시간(`HOURS`), 쉬는 날 규칙(`CLD`)은 `app/index.html` 안에, 지도·호텔 데이터는 `app/data/`에 들어 있다. 다만 이것들을 만들어 낸 원본과 스크립트는 없다.

## 앞으로 고칠 때

- 작은 수정은 게시된 페이지의 글자를 직접 바꾸는 방식으로 한다 (바꿀 글자가 문서에 한 번만 나와야 함).
- `stage17_trip_date.py`는 사라진 빌드 순서의 17번째 단계라 단독으로는 돌지 않는다. 규칙과 코드의 기록으로 둔다.
- 공휴일은 내각부 공식 목록(2026·2027년)과 대조해 일치를 확인했다. 2028년부터의 춘분·추분은 계산식 값이다.
