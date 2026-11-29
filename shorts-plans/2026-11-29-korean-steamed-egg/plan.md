# 숏폼 기획안: 전자레인지 계란찜 (Korean steamed egg in the microwave)

이 파일은 plan.json에서 스크립트로 만든 것이다. 고칠 때는 plan.json을 고치고 다시 만든다.

## 1. 개요

| 항목 | 값 |
|---|---|
| 주제 | 전자레인지 계란찜 (Korean steamed egg in the microwave) |
| 타깃 시청자 | 한식에 관심 있는 해외 시청자 |
| 언어 | 영어(en) |
| 플랫폼 | YouTube Shorts, Instagram Reels, TikTok |
| 목표 길이 | 30초 |
| 핵심 키워드 | Korean steamed egg |
| 보조 키워드 | gyeran jjim, microwave egg recipe |
| plan.json sha256 | `0cefac28b9ffa0ce284dbd72be04187223cd4643e8140fd7819028f9eec51a33` |
| 자동 검증 | PASS=27 FAIL=0 WARN=0 NA=1 (2026-11-29T02:41:23+00:00) |

## 2. 훅 + 초 단위 대본

| # | 구간(초) | 길이 | 역할 | 대사·내레이션 | 화면 자막 | 단어 |
|---|---|---|---|---|---|---|
| 1 | 0–3 | 3 | hook | Korean steamed egg in the microwave. No stove. | Korean steamed egg, no stove | 8 |
| 2 | 3–10 | 7 | body | Crack two eggs into a deep bowl. Add half a cup of water and a pinch of salt. | 2 eggs + 1/2 cup water + salt | 18 |
| 3 | 10–17 | 7 | body | Whisk until smooth, cover with a plate, and microwave for two minutes. | Whisk, cover, 2 min | 12 |
| 4 | 17–25 | 8 | body | Stir once, then keep going in thirty second bursts until it is just set and fluffy. | Stir, then 30-sec bursts | 16 |
| 5 | 25–30 | 5 | cta | Add scallions and sesame oil. Follow for more easy Korean food. | Follow for more Korean food | 11 |

## 3. 촬영·편집 샷 리스트

| 샷 | 구간(초) | 화면 구성 | 자막 | B롤 | 전환 |
|---|---|---|---|---|---|
| 1 | 0–3 | Close-up: spoon breaking into fluffy steamed egg in a bowl, steam rising | Korean steamed egg, no stove |  | cut |
| 2 | 3–10 | Top view: cracking two eggs into a deep microwave-safe bowl, pouring water, pinching salt | 2 eggs + 1/2 cup water + salt | Ingredients lined up on the counter | cut |
| 3 | 10–17 | Whisking, placing a plate on the bowl, closing the microwave door | Whisk, cover, 2 min | Microwave timer counting down | jump cut |
| 4 | 17–25 | Taking the bowl out, stirring once, putting it back; egg puffing up through the door | Stir, then 30-sec bursts | Close-up of the egg rising | jump cut |
| 5 | 25–30 | Finished bowl topped with scallions and a drizzle of sesame oil, served with rice | Follow for more Korean food |  | fade |

## 4. 플랫폼별 SEO 메타데이터

### YouTube Shorts

| 항목 | 값 | 실측/한도 |
|---|---|---|
| 선택 제목 | Korean Steamed Egg in the Microwave (No Stove) | 46/100자(UTF-16 단위) |
| 제목 후보 1 (선택) | Korean Steamed Egg in the Microwave (No Stove) | 46/100 |
| 제목 후보 2 | Fluffy Korean Steamed Egg With 2 Eggs and 1 Bowl | 48/100 |
| 제목 후보 3 | Why Your Korean Steamed Egg Turns Rubbery | 41/100 |
| description 길이 | (아래 최종 텍스트) | 251/5000바이트(UTF-8) |
| 해시태그 | #koreansteamedegg #gyeranjjim #shorts | 3개/60 |
| 커버·썸네일 문구 | Korean Steamed Egg, No Stove |  |

붙여넣을 최종 텍스트(description):

```text
Korean steamed egg (gyeran jjim) made in the microwave with no stove.
Two eggs, half a cup of water, a pinch of salt.

Microwave power varies. Start with 2 minutes, stir, then add 30-second bursts until just set.

#koreansteamedegg #gyeranjjim #shorts
```

### Instagram Reels

| 항목 | 값 | 실측/한도 |
|---|---|---|
| caption 길이 | (아래 최종 텍스트) | 192/2200자(UTF-16 단위) |
| 해시태그 | #koreansteamedegg #gyeranjjim #koreanfood #easyrecipes | 4개/30 |
| 커버·썸네일 문구 | Korean Steamed Egg, No Stove |  |

붙여넣을 최종 텍스트(caption):

```text
Korean steamed egg in the microwave, no stove needed.
2 eggs + 1/2 cup water + a pinch of salt.

Save this for your next lazy breakfast.

#koreansteamedegg #gyeranjjim #koreanfood #easyrecipes
```

### TikTok

| 항목 | 값 | 실측/한도 |
|---|---|---|
| caption 길이 | (아래 최종 텍스트) | 127/2200자(UTF-16 단위) |
| 해시태그 | #koreansteamedegg #gyeranjjim #koreanfood | 3개 |
| 커버·썸네일 문구 | Korean Steamed Egg, No Stove |  |

붙여넣을 최종 텍스트(caption):

```text
Korean steamed egg in the microwave, no stove.
2 eggs, 1/2 cup water, pinch of salt.

#koreansteamedegg #gyeranjjim #koreanfood
```

## 5. 업로드 전후 SEO 체크리스트

| # | 시점 | 항목 | 판정 | 통과 기준 |
|---|---|---|---|---|
| 1 | 전 | 핵심 키워드 조기 언급 | 스크립트(K1, K2) | 시작 30초 안 구간 대사에 'Korean steamed egg' 포함. 30초 이하 영상은 훅 구간에 없으면 경고 |
| 2 | 전 | 설명란 첫 2줄 핵심 요약 | 스크립트(D1) + 사용자(M1) | 첫 줄이 비어 있지 않고 첫 2줄에 핵심 키워드 포함. 요약으로 적절한지는 사용자가 확인 |
| 3 | 전 | 타임스탬프 | 스크립트(TS1) | 0:00 시작, 오름차순, 3개 이상, 대본 구간 시작 초와 일치. 목표 길이 60초 이상이고 YouTube가 대상일 때 적용 → 이 기획안은 해당 없음 |
| 4 | 전 | 플랫폼 한도 | 스크립트(L1–L6) + 사용자(M2) | 제목·본문 길이, 해시태그 개수, 영상 길이가 한도 이내 |
| 5 | 전 | 대본 시간 정합 | 스크립트(T1–T4) | 구간이 겹치거나 비지 않고 합계가 목표 길이와 같으며 말하기 속도 상한 이내 |
| 6 | 후 | 기획·게시 값 일치 | 스크립트(P1–P5) | 게시된 제목·본문·해시태그가 이 기획안과 일치 |
| 7 | 후 | 48시간 지표 | 스크립트(check_metrics) | 게시 48시간 이후 CTR 5% 이상. 미만이면 제목·썸네일 리뉴얼 권고. viewed_rate·apv는 사용자가 임계값을 줄 때만 판정 |

## 6. 수치·주장과 출처

| 주장 | 상태 | 출처 |
|---|---|---|
| 2 eggs to 1/2 cup water, microwave 2 minutes, stir, then 30-second bursts until set (time depends on microwave wattage) | 미확인 | 미확인 |
| Search volume and trend for the keyword 'Korean steamed egg' | 미확인 | 미확인 |

출처 목록은 sources.md에 있다.
