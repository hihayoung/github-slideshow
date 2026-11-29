# 업로드 전 검수 보고서: korean-steamed-egg

- 작성 시각: 2026-11-29T03:01:02+00:00
- plan.json sha256: `0cefac28b9ffa0ce284dbd72be04187223cd4643e8140fd7819028f9eec51a33`
- 스크립트 판정 요약: PASS=27 FAIL=0 WARN=0 NA=1
- 사용자 확인: 0/4건

## 스크립트 판정 항목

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

## 사용자 확인 항목

| ID | 항목 | 상태 | 확인 시각 | 사용자 발화 또는 확인 방법 |
|---|---|---|---|---|
| M1 | 설명란·캡션 첫 2줄이 영상의 핵심 요약으로 읽히는가 | 대기 |  | plan.md의 플랫폼별 '붙여넣을 최종 텍스트' 첫 2줄을 사용자가 읽고 답한다. |
| M2 | 완성된 영상 파일의 실제 길이가 기획안의 목표 길이와 같고 플랫폼 한도 이내인가 | 대기 |  | 사용자가 편집 프로그램이나 파일 정보에서 길이(초)를 확인해 알려 준다. |
| M3 | 완성된 영상의 시작 30초 안 음성에 핵심 키워드가 실제로 들어갔는가 | 대기 |  | 사용자가 영상을 재생해 확인한다. 대본과 다르게 녹음했다면 plan.json을 고치고 7단계부터 다시 한다. |
| M4 | 커버·썸네일 문구가 기획안의 cover_text와 같은가 | 대기 |  | 사용자가 준비한 커버 이미지를 확인한다. |

## 결론

스크립트 판정은 통과했다. 사용자 확인 대기: M1, M2, M3, M4
