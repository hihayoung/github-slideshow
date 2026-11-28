# github-slideshow

Jekyll + reveal.js 슬라이드쇼 (GitHub Learning Lab 교육용 저장소).

## 빌드·검증
- 의존성 설치: `script/setup` (`bundle install` 포함)
- 로컬 서버: `script/server`
- 검증: `.claude/scripts/verify.sh` — jekyll 빌드 + html-proofer. 작업 완료 보고 시 이 출력을 증거로 붙인다.
- `Gemfile.lock`은 Ruby 3.1 미만 기준이다(nokogiri 1.11). Ruby 3.x에서 설치가 실패하면 lock을 고치기 전에 사용자에게 묻는다.

## 슬라이드
- 새 슬라이드는 `_posts/YYYY-MM-DD-제목.md`, front matter에 `layout: slide`와 `title`을 둔다. 날짜 순서가 곧 슬라이드 순서다.
- `_config.yml`이 `future: false`라서 오늘 이후 날짜의 슬라이드는 오류 없이 빌드에서 빠진다.

## 건드리지 않는 것
- `node_modules/reveal.js/`: 외부 라이브러리 사본이다. 수정하지 않는다.
- `_site/`: 빌드 결과물이다.
- `script/stage`: 외부 스테이징 서버(ghe.io)로 force push한다. 실행하지 않는다.

위 금지 사항은 `.claude/settings.json`의 deny 규칙과 `.claude/hooks/guard-bash.sh`로도 차단된다.
