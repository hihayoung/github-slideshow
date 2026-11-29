# 증거 보고서: korean-steamed-egg

이 파일은 build_evidence.py가 결과 폴더의 기록에서 만든 것이다. 판정 기준은 스킬 폴더의 SPEC.md 5절에 있다.

## 1. 요약

| 항목 | 값 |
|---|---|
| 작성 시각 | 2026-11-29T03:01:02+00:00 |
| 결과 폴더 | 2026-11-29-korean-steamed-egg |
| 주제 | 전자레인지 계란찜 (Korean steamed egg in the microwave) |
| 언어 / 플랫폼 | en / youtube_shorts, instagram_reels, tiktok |
| 목표 길이 | 30초 |
| 핵심 키워드 | Korean steamed egg |
| plan.json sha256 | `0cefac28b9ffa0ce284dbd72be04187223cd4643e8140fd7819028f9eec51a33` |
| 스킬 버전 / 한도 설정 버전 | 1.0.0 / 2026-11-28 |
| 실행 기록 수 | 6 |

## 2. 구간 승인과 사용자 확인

| 구간 | 이름 | 상태 | 승인 시각 | 사용자 발화 | 비고 |
|---|---|---|---|---|---|
| A | 기획 | 승인됨 | 2026-11-29T03:01:02+00:00 | 승인 |  |
| B | 업로드 전 검수 | 미승인 |  |  | 구간 B(업로드 전 검수) 승인 기록이 없다 |
| C | 업로드 후 검수 | 미승인 |  |  | 구간 C(업로드 후 검수) 승인 기록이 없다 |

사용자 확인 기록 없음.

## 3. 실행 로그

| # | 시각 | 스크립트 | 인자 | 종료 코드 | 요약 |
|---|---|---|---|---|---|
| 1 | 2026-11-29T02:40:54+00:00 | init_plan | .../github-slideshow --slug korean-steamed-egg --lang en --platforms youtube_shorts,instagram_reels,tiktok --length 30 | 0 | 폴더 생성 lang=en platforms=youtube_shorts,instagram_reels,tiktok length=30 |
| 2 | 2026-11-29T02:41:23+00:00 | validate_plan | <결과 폴더> | 0 | PASS=27 FAIL=0 WARN=0 NA=1 |
| 3 | 2026-11-29T02:41:28+00:00 | render_plan | <결과 폴더> | 0 | plan.md, sources.md 생성 |
| 4 | 2026-11-29T02:41:28+00:00 | build_evidence | <결과 폴더> | 0 | evidence.md 작성(실행 기록 3건) |
| 5 | 2026-11-29T03:01:02+00:00 | state | approve <결과 폴더> A --quote 승인 | 0 | approve A 기록 |
| 6 | 2026-11-29T03:01:02+00:00 | pre_upload_report | <결과 폴더> --report | 5 | PASS=27 FAIL=0 WARN=0 NA=1 확인대기=4 |

종료 코드: 0 통과, 1 검증 실패, 2 입력·형식 오류, 3 승인 게이트 미충족, 4 자동 조회 실패, 5 판정 보류.

## 4. 대조 수치

### 4.1 기획안 자동 검증(validate_plan.py, 최신 실행)

- 실행 시각: 2026-11-29T02:41:23+00:00 / 종료 코드: 0 / 요약: PASS=27 FAIL=0 WARN=0 NA=1
- 대상 plan.json sha256: `0cefac28b9ffa0ce284dbd72be04187223cd4643e8140fd7819028f9eec51a33`

| ID | 항목 | 결과 | 실측 | 기준 |
|---|---|---|---|---|
| F1 | plan.json 형식 | PASS | 오류 0건 | references/plan-schema.md의 형식 |
| T1 | 대본 구간 연속성 | PASS | 구간 5개, 빈틈·겹침 없음 | 0초에서 시작하고 구간이 겹치거나 비지 않음 |
| T2 | 대본 구간 합계 | PASS | 합계 30초, 마지막 구간 끝 30초 | 목표 길이 30초와 같음 |
| T3 | 말하기 속도 | PASS | 가장 빠른 구간 #1: 8단어/3초(상한 9) | 구간마다 단어/초 3 이하 |
| T4 | 훅·CTA 구간 | PASS | 첫 구간 hook, cta 구간 있음 | 첫 구간 role이 hook이고 cta 구간이 1개 이상 |
| K1 | 핵심 키워드 조기 언급 | PASS | 구간 #1(0–3초) 대사에 'Korean steamed egg' | 시작 초가 30초보다 앞선 구간의 대사에 핵심 키워드 포함 |
| K2 | 훅 구간 키워드 | PASS | 0–3초 구간 대사에 'Korean steamed egg' 있음 | 30초 이하 영상은 0–3초 구간에도 핵심 키워드 포함(경고 항목) |
| D1.youtube_shorts | YouTube Shorts 첫 2줄 핵심 요약 | PASS | 첫 2줄: Korean steamed egg (gyeran jjim) made in the micr… / 키워드 있음 | 첫 줄이 비어 있지 않고 첫 2줄에 핵심 키워드 포함 |
| L1.youtube_shorts | YouTube Shorts 제목 길이·후보 | PASS | 선택 제목 46, 가장 긴 후보 48, 후보 3개 | 100자(UTF-16 단위) 이하, 후보 3개 이상, title은 후보 중 하나 |
| L2.youtube_shorts | YouTube Shorts description 길이 | PASS | 251바이트(UTF-8) (본문+빈 줄+해시태그) | 5000바이트(UTF-8) 이하 |
| L3.youtube_shorts | YouTube Shorts 해시태그 개수 | PASS | 3개 | 한도 60개 이하 |
| L4.youtube_shorts | YouTube Shorts 해시태그 형식 | PASS | 3개 모두 '#단어' 형식, 중복 없음 | '#'로 시작하고 공백이 없으며 중복이 없고, 해시태그는 hashtags 배열에만 둠 |
| L5.youtube_shorts | YouTube Shorts 영상 길이 | PASS | 목표 30초 | 180초 이하 |
| L6.youtube_shorts | YouTube Shorts 금지 문자·멘션 | PASS | 문제 없음(멘션 0개) | 제목·본문에 < > 없음 |
| D1.instagram_reels | Instagram Reels 첫 2줄 핵심 요약 | PASS | 첫 2줄: Korean steamed egg in the microwave, no stove nee… / 키워드 있음 | 첫 줄이 비어 있지 않고 첫 2줄에 핵심 키워드 포함 |
| L2.instagram_reels | Instagram Reels caption 길이 | PASS | 192자(UTF-16 단위) (본문+빈 줄+해시태그) | 2200자(UTF-16 단위) 이하 |
| L3.instagram_reels | Instagram Reels 해시태그 개수 | PASS | 4개 | 한도 30개 이하, 5개 초과 시 경고 (2차 자료 기준) |
| L4.instagram_reels | Instagram Reels 해시태그 형식 | PASS | 4개 모두 '#단어' 형식, 중복 없음 | '#'로 시작하고 공백이 없으며 중복이 없고, 해시태그는 hashtags 배열에만 둠 |
| L5.instagram_reels | Instagram Reels 영상 길이 | PASS | 목표 30초 | 180초 이하 (2차 자료 기준) |
| L6.instagram_reels | Instagram Reels 금지 문자·멘션 | PASS | 문제 없음(멘션 0개) | 멘션 20개 이하 |
| D1.tiktok | TikTok 첫 2줄 핵심 요약 | PASS | 첫 2줄: Korean steamed egg in the microwave, no stove. ⏎ … / 키워드 있음 | 첫 줄이 비어 있지 않고 첫 2줄에 핵심 키워드 포함 |
| L2.tiktok | TikTok caption 길이 | PASS | 127자(UTF-16 단위) (본문+빈 줄+해시태그) | 2200자(UTF-16 단위) 이하 |
| L3.tiktok | TikTok 해시태그 개수 | PASS | 3개 | 5개 초과 시 경고 (2차 자료 기준) |
| L4.tiktok | TikTok 해시태그 형식 | PASS | 3개 모두 '#단어' 형식, 중복 없음 | '#'로 시작하고 공백이 없으며 중복이 없고, 해시태그는 hashtags 배열에만 둠 |
| L5.tiktok | TikTok 영상 길이 | PASS | 목표 30초 | 600초 이하 (2차 자료 기준) |
| TS1 | 설명란 타임스탬프 | 해당 없음 | 목표 길이 30초 | 목표 길이 60초 이상이고 YouTube가 대상일 때만 적용 |
| SH1 | 샷 리스트 범위 | PASS | 샷 5개 모두 0–30초 안 | 샷마다 시작<끝이고 영상 길이 안, 번호는 1부터 순서대로 |
| C1 | 수치·주장 출처 | PASS | 확인 0건, 미확인 2건, 출처 0건 | '확인' 주장은 sources에 있는 URL을 가리키고, 확인하지 못한 값은 '미확인'으로 둠 |

### 4.2 업로드 전 검수(validate_plan.py --report, 최신 실행)

- 실행 시각: 2026-11-29T03:01:02+00:00 / 종료 코드: 5 / 요약: PASS=27 FAIL=0 WARN=0 NA=1 확인대기=4
- 대상 plan.json sha256: `0cefac28b9ffa0ce284dbd72be04187223cd4643e8140fd7819028f9eec51a33`
- 사용자 확인 대기: M1, M2, M3, M4

| ID | 항목 | 결과 | 실측 | 기준 |
|---|---|---|---|---|
| F1 | plan.json 형식 | PASS | 오류 0건 | references/plan-schema.md의 형식 |
| T1 | 대본 구간 연속성 | PASS | 구간 5개, 빈틈·겹침 없음 | 0초에서 시작하고 구간이 겹치거나 비지 않음 |
| T2 | 대본 구간 합계 | PASS | 합계 30초, 마지막 구간 끝 30초 | 목표 길이 30초와 같음 |
| T3 | 말하기 속도 | PASS | 가장 빠른 구간 #1: 8단어/3초(상한 9) | 구간마다 단어/초 3 이하 |
| T4 | 훅·CTA 구간 | PASS | 첫 구간 hook, cta 구간 있음 | 첫 구간 role이 hook이고 cta 구간이 1개 이상 |
| K1 | 핵심 키워드 조기 언급 | PASS | 구간 #1(0–3초) 대사에 'Korean steamed egg' | 시작 초가 30초보다 앞선 구간의 대사에 핵심 키워드 포함 |
| K2 | 훅 구간 키워드 | PASS | 0–3초 구간 대사에 'Korean steamed egg' 있음 | 30초 이하 영상은 0–3초 구간에도 핵심 키워드 포함(경고 항목) |
| D1.youtube_shorts | YouTube Shorts 첫 2줄 핵심 요약 | PASS | 첫 2줄: Korean steamed egg (gyeran jjim) made in the micr… / 키워드 있음 | 첫 줄이 비어 있지 않고 첫 2줄에 핵심 키워드 포함 |
| L1.youtube_shorts | YouTube Shorts 제목 길이·후보 | PASS | 선택 제목 46, 가장 긴 후보 48, 후보 3개 | 100자(UTF-16 단위) 이하, 후보 3개 이상, title은 후보 중 하나 |
| L2.youtube_shorts | YouTube Shorts description 길이 | PASS | 251바이트(UTF-8) (본문+빈 줄+해시태그) | 5000바이트(UTF-8) 이하 |
| L3.youtube_shorts | YouTube Shorts 해시태그 개수 | PASS | 3개 | 한도 60개 이하 |
| L4.youtube_shorts | YouTube Shorts 해시태그 형식 | PASS | 3개 모두 '#단어' 형식, 중복 없음 | '#'로 시작하고 공백이 없으며 중복이 없고, 해시태그는 hashtags 배열에만 둠 |
| L5.youtube_shorts | YouTube Shorts 영상 길이 | PASS | 목표 30초 | 180초 이하 |
| L6.youtube_shorts | YouTube Shorts 금지 문자·멘션 | PASS | 문제 없음(멘션 0개) | 제목·본문에 < > 없음 |
| D1.instagram_reels | Instagram Reels 첫 2줄 핵심 요약 | PASS | 첫 2줄: Korean steamed egg in the microwave, no stove nee… / 키워드 있음 | 첫 줄이 비어 있지 않고 첫 2줄에 핵심 키워드 포함 |
| L2.instagram_reels | Instagram Reels caption 길이 | PASS | 192자(UTF-16 단위) (본문+빈 줄+해시태그) | 2200자(UTF-16 단위) 이하 |
| L3.instagram_reels | Instagram Reels 해시태그 개수 | PASS | 4개 | 한도 30개 이하, 5개 초과 시 경고 (2차 자료 기준) |
| L4.instagram_reels | Instagram Reels 해시태그 형식 | PASS | 4개 모두 '#단어' 형식, 중복 없음 | '#'로 시작하고 공백이 없으며 중복이 없고, 해시태그는 hashtags 배열에만 둠 |
| L5.instagram_reels | Instagram Reels 영상 길이 | PASS | 목표 30초 | 180초 이하 (2차 자료 기준) |
| L6.instagram_reels | Instagram Reels 금지 문자·멘션 | PASS | 문제 없음(멘션 0개) | 멘션 20개 이하 |
| D1.tiktok | TikTok 첫 2줄 핵심 요약 | PASS | 첫 2줄: Korean steamed egg in the microwave, no stove. ⏎ … / 키워드 있음 | 첫 줄이 비어 있지 않고 첫 2줄에 핵심 키워드 포함 |
| L2.tiktok | TikTok caption 길이 | PASS | 127자(UTF-16 단위) (본문+빈 줄+해시태그) | 2200자(UTF-16 단위) 이하 |
| L3.tiktok | TikTok 해시태그 개수 | PASS | 3개 | 5개 초과 시 경고 (2차 자료 기준) |
| L4.tiktok | TikTok 해시태그 형식 | PASS | 3개 모두 '#단어' 형식, 중복 없음 | '#'로 시작하고 공백이 없으며 중복이 없고, 해시태그는 hashtags 배열에만 둠 |
| L5.tiktok | TikTok 영상 길이 | PASS | 목표 30초 | 600초 이하 (2차 자료 기준) |
| TS1 | 설명란 타임스탬프 | 해당 없음 | 목표 길이 30초 | 목표 길이 60초 이상이고 YouTube가 대상일 때만 적용 |
| SH1 | 샷 리스트 범위 | PASS | 샷 5개 모두 0–30초 안 | 샷마다 시작<끝이고 영상 길이 안, 번호는 1부터 순서대로 |
| C1 | 수치·주장 출처 | PASS | 확인 0건, 미확인 2건, 출처 0건 | '확인' 주장은 sources에 있는 URL을 가리키고, 확인하지 못한 값은 '미확인'으로 둠 |

### 4.3 게시값 입수(fetch_published.py)

실행 기록 없음.

### 4.4 기획안 대 게시값 대조(compare_published.py, 최신 실행)

실행 기록 없음.

### 4.5 48시간 지표 판정(check_metrics.py, 최신 실행)

실행 기록 없음.

## 5. 결과물 목록

| 파일 | 크기(바이트) | sha256 앞 16자 | 수정 시각 |
|---|---|---|---|
| plan.json | 4017 | 0cefac28b9ffa0ce | 2026-11-29T02:41:23+00:00 |
| plan.md | 6146 | 14d9ecd2f17d2400 | 2026-11-29T02:41:28+00:00 |
| pre-upload-report.md | 5636 | 44701812dfe8db69 | 2026-11-29T03:01:02+00:00 |
| sources.md | 153 | 54537fb7f1df8001 | 2026-11-29T02:41:28+00:00 |
| state.json | 362 | 987f04f79f36fcdc | 2026-11-29T03:01:02+00:00 |
| logs/build_evidence.json | 214 | 3c28a1f1b192b463 | 2026-11-29T02:41:28+00:00 |
| logs/pre_upload_report.json | 9521 | 955d418bf5d9b1c3 | 2026-11-29T03:01:02+00:00 |
| logs/render_plan.json | 186 | 231126aa45477c06 | 2026-11-29T02:41:28+00:00 |
| logs/run-log.jsonl | 1413 | dc1c788dbcb2565a | 2026-11-29T03:01:02+00:00 |
| logs/validate_plan.json | 9440 | 521308996485c249 | 2026-11-29T02:41:23+00:00 |

## 6. 교차 검수 안내

이 파일과 스킬 폴더의 SPEC.md를 함께 넘기면 아래를 독립적으로 확인할 수 있다.

1. 4절 표의 실측값이 기준 열의 조건을 충족하는데 결과가 FAIL이거나, 충족하지 않는데 PASS인 행이 있는가.
2. 2절의 승인 순서가 A → B → C이고, 승인 시각이 3절 로그의 해당 검증 실행보다 뒤인가.
3. 3절 로그에 종료 코드 1·2·3이 나온 뒤 같은 스크립트가 0으로 다시 끝났는가(고쳐서 재검증했는가).
4. SPEC.md 6절의 '하지 않는 것'에 해당하는 실행이 3절 로그에 없는가.
