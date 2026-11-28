# 파일 형식

결과 폴더(`shorts-plans/<날짜>-<slug>/`)에 놓이는 JSON 파일의 필드다. 스크립트가 읽는 이름이므로 철자를 그대로 쓴다.

## 목차

1. plan.json
2. published.json과 붙여넣기 양식
3. metrics.json
4. state.json과 logs/

## 1. plan.json

`init_plan.py`가 뼈대를 만들고, 6단계에서 채운다. 예시 전체는 `tests/fixtures/plan_ko_pass.json`(한국어, 45초)과 `tests/fixtures/plan_en_pass.json`(영어, 75초, 타임스탬프 포함)에 있다.

| 필드 | 형식 | 설명 |
|---|---|---|
| `schema_version` | 숫자 1 | 고정 |
| `slug` | 문자열 | 영문 소문자·숫자·하이픈 |
| `created` | `YYYY-MM-DD` | 폴더 날짜 |
| `lang` | `"ko"` 또는 `"en"` | 대본과 SEO 메타데이터의 언어. 말하기 속도 계산 방식도 여기서 정해진다 |
| `topic`, `audience` | 문자열 | 주제, 타깃 시청자 |
| `platforms` | 배열 | `youtube_shorts`, `instagram_reels`, `tiktok` 중 하나 이상 |
| `target_length_sec` | 숫자 | 목표 길이(초) |
| `keywords.primary` | 문자열 | 핵심 키워드 1개 |
| `keywords.secondary` | 문자열 배열 | 보조 키워드(없으면 빈 배열) |
| `script` | 배열 | 아래 '대본 구간' |
| `shots` | 배열 | 아래 '샷' |
| `metadata` | 객체 | 플랫폼 이름을 키로 하는 '메타데이터' |
| `claims` | 배열 | 기획안에 쓴 외부 수치·주장 |
| `sources` | 배열 | 직접 열어 본 출처 |

대본 구간(`script[]`):

| 필드 | 형식 | 설명 |
|---|---|---|
| `start`, `end` | 숫자(초) | 0에서 시작, 앞 구간의 `end` = 다음 구간의 `start`, 마지막 `end` = 목표 길이 |
| `role` | `hook` / `body` / `cta` | 첫 구간은 `hook`, `cta`는 1개 이상 |
| `voice` | 문자열 | 대사·내레이션. 말이 없는 구간은 빈 문자열 |
| `caption` | 문자열 | 화면 자막(선택) |

샷(`shots[]`):

| 필드 | 형식 | 설명 |
|---|---|---|
| `n` | 정수 | 1부터 순서대로 |
| `start`, `end` | 숫자(초) | 영상 길이 안 |
| `visual` | 문자열 | 화면 구성 |
| `caption`, `broll`, `transition` | 문자열 | 자막, B롤, 전환 메모(없으면 빈 문자열) |

메타데이터(`metadata.<플랫폼>`):

| 필드 | 플랫폼 | 설명 |
|---|---|---|
| `title` | YouTube | 선택한 제목. `title_candidates` 중 하나 |
| `title_candidates` | YouTube | 제목 후보 3개 이상 |
| `description` | YouTube | 설명란 본문. 해시태그는 넣지 않는다 |
| `caption` | Instagram, TikTok | 캡션 본문. 해시태그는 넣지 않는다 |
| `hashtags` | 전체 | `"#단어"` 문자열 배열. 공백·중복 없음 |
| `cover_text` | 전체 | 커버·썸네일에 넣을 문구 |

게시할 때 붙여넣는 최종 텍스트는 `본문 + 빈 줄 + 해시태그를 공백으로 이은 한 줄`이다. 길이 검사와 게시값 대조 모두 이 조합을 기준으로 한다.

주장과 출처:

```json
"claims": [
  {"text": "월 검색량이 높은 키워드", "source_url": null, "status": "미확인"},
  {"text": "권장 물 비율 1:4", "source_url": "https://example.com/guide", "status": "확인"}
],
"sources": [
  {"url": "https://example.com/guide", "title": "예시 가이드", "checked": "2026-11-28", "used_for": "비율 표현"}
]
```

`status`가 `확인`이면 `source_url`이 `sources`의 URL 중 하나여야 하고, `미확인`이면 `source_url`은 `null`이다.

## 2. published.json과 붙여넣기 양식

`fetch_published.py`가 쓴다. 직접 고치지 않는다.

```json
{
  "youtube_shorts": {
    "title": "게시된 제목",
    "body": "게시된 설명란 전체(해시태그 포함)",
    "source": "fetch",
    "extractor": "youtube.videoDetails",
    "url": "https://www.youtube.com/shorts/...",
    "recorded_at": "2026-11-28T21:00:00+09:00"
  }
}
```

`source`는 자동 조회면 `fetch`, 붙여넣기면 `paste`다. Instagram 자동 조회는 요약 정보에서 뽑기 때문에 `partial_possible: true`가 붙고, 사용자 확인을 받는다.

붙여넣기 양식(`paste-<플랫폼>.txt`):

```text
[title]
게시된 제목 한 줄(제목이 없는 플랫폼은 비워 둔다)
[body]
게시된 설명란·캡션 전체를 줄바꿈 그대로
#해시태그 #포함
```

## 3. metrics.json

13단계에서 사용자가 준 값으로 작성한다. 플랫폼 이름이 키다.

```json
{
  "youtube_shorts": {
    "published_at": "2026-11-28T09:00:00+09:00",
    "measured_at": "2026-11-30T10:30:00+09:00",
    "source": "screenshot",
    "user_confirmed": true,
    "ctr": 4.2,
    "ctr_available": true,
    "impressions": 12000,
    "viewed_rate": 68.5,
    "apv": null,
    "thresholds": {"viewed_rate": 60, "apv": null},
    "renewal": {
      "titles": ["대안 제목 1", "대안 제목 2", "대안 제목 3"],
      "cover_text": "새 커버 문구"
    }
  }
}
```

| 필드 | 형식 | 설명 |
|---|---|---|
| `published_at`, `measured_at` | ISO 8601, 시간대 포함 | 게시 시각, 지표를 본 시각. 차이가 48시간 미만이면 판정을 보류한다 |
| `source` | `screenshot` / `text` | 값의 입수 방법 |
| `user_confirmed` | `true` / `false` | 읽은 값을 사용자가 확인했는지. `true`가 아니면 판정을 보류한다 |
| `ctr` | 퍼센트 숫자 또는 `null` | 4.2%면 `4.2`. 받지 못했으면 `null` |
| `ctr_available` | `true` / `false` | 플랫폼·화면이 CTR을 제공하지 않으면 `false`(판정 '지표 없음') |
| `impressions` | 정수 또는 생략 | 노출수(기록용) |
| `viewed_rate` | 퍼센트 숫자 또는 `null` | 시청 대 스와이프 비율. 선택 입력 |
| `apv` | 퍼센트 숫자 또는 `null` | 평균 시청 비율. 선택 입력, 100 초과 가능 |
| `thresholds.viewed_rate`, `thresholds.apv` | 퍼센트 숫자 또는 `null` | 사용자가 준 임계값. 없으면 값을 기록만 하고 판정하지 않는다 |
| `renewal.titles` | 문자열 3개 | CTR이 기준 미만일 때 채우는 대안 제목(제목이 있는 플랫폼) |
| `renewal.cover_text` | 문자열 | CTR이 기준 미만일 때 채우는 새 커버·썸네일 문구 |

판정 값의 뜻:

| 판정 | 뜻 |
|---|---|
| `PASS` | 기준 이상 |
| `RENEW` | CTR이 기준 미만. 제목·썸네일 리뉴얼 권고 |
| `BELOW` | viewed_rate·apv가 사용자 임계값 미만 |
| `기록만` | 값은 있으나 사용자가 준 임계값이 없어 판정하지 않음 |
| `미확인` | 값을 받지 못함 |
| `지표 없음` | 플랫폼·화면이 그 지표를 제공하지 않음 |
| `보류` | 48시간 미경과 또는 사용자 확인 대기 |

## 4. state.json과 logs/

`state.py`가 쓴다. 직접 고치지 않는다.

- `approvals[]`: `{phase, at, quote, plan_sha256}`. 승인 당시 plan.json의 해시가 지금과 다르면 그 승인은 효력이 없다.
- `confirmations[]`: `{id, at, quote, plan_sha256}`. `M1`–`M4`(업로드 전 사용자 확인)와 `P1.youtube_shorts` 같은 대조 항목 확인.
- `logs/run-log.jsonl`: 스크립트 실행마다 한 줄(시각, 스크립트, 인자, 종료 코드, 요약).
- `logs/<스크립트>.json`: 각 스크립트의 최신 실행 결과. `build_evidence.py`가 읽는다.
