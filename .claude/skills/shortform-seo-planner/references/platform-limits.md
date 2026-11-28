# 플랫폼 한도와 출처

확인일: 2026-11-28. 스크립트가 실제로 쓰는 값은 `scripts/limits.json`에 있고, 이 문서는 그 값의 근거다. 값을 바꿀 때는 두 파일을 함께 고치고 `tests/run_tests.sh`를 돌린다.

## 확인 상태 표기

| 표기 | 뜻 | `limits.json`의 status |
|---|---|---|
| 공식 | 플랫폼의 도움말·개발자 문서에서 확인 | `official` |
| 2차 | 플랫폼 공식 문서에서는 찾지 못했고 2차 자료에서만 확인 | `secondary` |
| 2차·상충 | 2차 자료끼리 값이 다름. 가장 좁은 값을 씀 | `secondary-conflict` |

2차 값이 걸린 검사는 스크립트 출력의 기준 칸에 '(2차 자료 기준)'이 붙는다. 사용자가 실제 앱에서 다른 한도를 확인했다면 그 값으로 `limits.json`을 고친다.

## YouTube Shorts (`youtube_shorts`)

| 항목 | 값 | 계산 단위 | 상태 | 출처 |
|---|---|---|---|---|
| 제목 | 100자 | UTF-16 단위 | 공식 | YouTube Data API `videos` 참조 문서: snippet.title 최대 100자 |
| 설명란 | 5,000바이트 | UTF-8 바이트 | 공식 | 같은 문서: snippet.description 최대 5000바이트 |
| 제목·설명 금지 문자 | `<`, `>` | - | 공식 | 같은 문서 |
| 해시태그 | 60개 초과 시 전부 무시 | 제목+설명 합계 | 공식 | YouTube 고객센터 '해시태그로 동영상 찾기'(answer/6390658) |
| 제목 옆 표시 해시태그 | 설명란의 해시태그 중 최대 3개 | - | 공식 | 같은 문서 |
| Shorts 길이 | 180초, 정사각형 또는 세로 | - | 공식 | YouTube 고객센터 '3분 Shorts 이해하기'(answer/15424877) |
| 챕터(타임스탬프) | 3개 이상, 첫 값 0:00, 오름차순, 챕터 길이 10초 이상 | - | 공식 | YouTube 고객센터 '동영상 챕터'(answer/9884579) |

메모:

- 설명란 한도는 글자가 아니라 바이트다. 한글은 한 글자가 3바이트라서 약 1,666자가 상한이다.
- 제목 한도는 문서에 'characters'로만 적혀 있다. 스크립트는 이모지가 2로 세어지는 UTF-16 단위로 계산해 넉넉하게 막는다.
- Shorts 플레이어에서 챕터가 표시되는지는 확인하지 못했다(미확인). 타임스탬프 검사는 사용자 요청 기준에 따라 60초 이상 영상에만 적용한다.
- 2차 자료 일부는 해시태그 한도를 15개로 적는다. 공식 고객센터 문서는 60개다.

## Instagram Reels (`instagram_reels`)

| 항목 | 값 | 계산 단위 | 상태 | 출처 |
|---|---|---|---|---|
| 캡션 | 2,200자 | UTF-16 단위 | 공식 | Meta 개발자 문서 IG User Media: 캡션 최대 2200자 |
| 해시태그(한도) | 30개 | - | 공식 | 같은 문서, Instagram 고객센터 '해시태그 사용 방법' |
| 해시태그(경고 기준) | 5개 | - | 2차 | 2025년 12월에 게시물·릴스당 5개로 제한한다는 보도(Later, BetaNews, Business Today 등). 공식 문서에서는 찾지 못함 |
| 멘션 | 20개 | - | 공식 | Meta 개발자 문서 IG User Media |
| 릴스 길이 | 180초 | - | 2차·상충 | 2차 자료가 180초, 15분, 20분으로 갈림. 2025년 1월 3분 확대 보도를 따라 가장 좁은 값을 씀 |

메모:

- 해시태그가 5개를 넘으면 스크립트는 FAIL이 아니라 WARN을 낸다. 사용자의 앱이 실제로 5개에서 막는다면 `hashtags_max`를 5로 고친다.
- 캡션 단위도 문서에는 'characters'로만 적혀 있어 UTF-16 단위로 계산한다.
- Instagram은 CTR을 제공하지 않는 화면이 많다. 지표가 없으면 metrics.json에 `"ctr": null, "ctr_available": false`로 적는다.

## TikTok (`tiktok`)

| 항목 | 값 | 계산 단위 | 상태 | 출처 |
|---|---|---|---|---|
| 캡션 | 2,200 | UTF-16 단위 | 공식 | TikTok 개발자 문서 Content Posting API Direct Post: title 최대 2200 UTF-16 runes |
| 해시태그(한도) | 문서화된 값 없음 | - | - | 공식 문서에서 찾지 못함 |
| 해시태그(경고 기준) | 5개 | - | 2차 | 여러 2차 자료의 권장 범위 3–5개 |
| 영상 길이 | 600초 | - | 2차 | 2차 자료. API 문서는 계정별 값(creator_info의 max_video_post_duration_sec)을 따르라고만 함 |

메모:

- 일부 2차 자료는 앱의 캡션 한도를 4,000자로 적는다. 공식 개발자 문서에서 확인된 2,200을 쓴다.
- TikTok도 CTR을 제공하지 않는 화면이 많다. Instagram과 같은 방식으로 적는다.

## 지표 관련

| 항목 | 내용 | 상태 |
|---|---|---|
| viewed_rate | YouTube Studio의 '시청 대 스와이프(Viewed vs. swiped away)': Shorts를 넘기지 않고 본 비율 | 공식(YouTube 고객센터 answer/12220281, 9314355) |
| Shorts 피드의 CTR | Shorts 피드 노출에 대해 CTR이 제공되는지 공식 문서에서 확인하지 못함 | 미확인 |
| 지표 기준값 | YouTube는 viewed_rate, apv의 공식 기준값을 발표하지 않는다. 그래서 임계값은 사용자가 준 값만 쓴다 | - |
| apv | 평균 시청 비율. 반복 재생 때문에 100%를 넘을 수 있어 상한을 두지 않는다 | - |

## 말하기 속도 기본값

| 언어 | 기본 상한 | 조정 인자 |
|---|---|---|
| ko | 공백 제외 초당 7자 | `--cps` |
| en | 초당 3단어(180 WPM) | `--wps` |

사용자가 정한 기본값이다. 화자의 실제 속도를 사용자가 알려 주면 그 값으로 조정한다.

## 출처 URL

확인 방법: 2026-11-28에 웹 검색 결과의 요약으로 확인했다. 작성 환경의 네트워크 정책 때문에 원문 페이지를 직접 열어 보지는 못했으므로, 값이 의심스러우면 아래 주소에서 다시 확인한다.

| 내용 | URL |
|---|---|
| YouTube 제목·설명 한도 | https://developers.google.com/youtube/data/reference/rest/v3/videos |
| YouTube 해시태그 | https://support.google.com/youtube/answer/6390658 |
| YouTube 3분 Shorts | https://support.google.com/youtube/answer/15424877 |
| YouTube 챕터 | https://support.google.com/youtube/answer/9884579 |
| YouTube Shorts 지표 | https://support.google.com/youtube/answer/12220281 |
| Instagram 캡션·해시태그·멘션 | https://developers.facebook.com/documentation/instagram-platform/instagram-graph-api/reference/ig-user/media |
| Instagram 해시태그 도움말 | https://help.instagram.com/351460621611097 |
| Instagram 해시태그 5개 보도 | https://later.com/blog/instagram-hashtags/ , https://betanews.com/article/instagram-puts-a-limit-on-hashtag-usage |
| Instagram 릴스 길이(2차) | https://buffer.com/resources/instagram-reels-length , https://metricool.com/instagram-reels-length/ |
| TikTok 캡션 | https://developers.tiktok.com/docs/en/content-posting-api-reference-direct-post |
| TikTok 영상 길이 안내 | https://developers.tiktok.com/docs/en/content-sharing-guidelines |
