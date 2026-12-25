# github-slideshow

Jekyll + reveal.js 슬라이드 덱. `_posts/`의 글 하나가 슬라이드 한 장이다.

## 명령
- 의존성 설치: `script/setup`
- 로컬 미리보기: `script/server`
- 검증: `script/cibuild` (Jekyll 빌드 + htmlproofer). 슬라이드나 레이아웃을 바꾼 뒤 실행하고 출력을 보고에 포함한다.
- 훅 테스트: `.claude/hooks/tests/run.sh`. `.claude/hooks/`를 바꾼 뒤 실행한다. 케이스는 `block-dangerous.cases.tsv`에 추가한다.

## 슬라이드 작성
- 파일명은 `YYYY-MM-DD-제목.md`, front matter에 `layout: slide`. 날짜 오름차순으로 표시된다.
- `_config.yml`의 `future: false` 때문에 미래 날짜 글은 빌드에서 빠진다.

## 건드리지 않는 것
- `node_modules/reveal.js/`는 저장소에 커밋된 벤더 코드다. 수정하지 않는다.
- `script/stage`는 내부 스테이징으로 강제 푸시한다. 실행하지 않는다.
