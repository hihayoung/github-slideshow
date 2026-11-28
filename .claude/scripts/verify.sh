#!/usr/bin/env bash
# 완료 증거용 검증: jekyll 빌드 + html-proofer (script/cibuild와 같은 검사).
# 사용: .claude/scripts/verify.sh   (BUNDLE_GEMFILE 등 bundler 환경변수는 그대로 존중)
set -uo pipefail
cd "$(dirname "$0")/../.." || exit 1

log=$(mktemp)
trap 'rm -f "$log"' EXIT

step() {
  local name=$1; shift
  if "$@" >"$log" 2>&1; then
    echo "[PASS] $name"
  else
    echo "[FAIL] $name"
    grep -m5 -iE 'error|invalid|exception|missing' "$log" | grep -v '^[[:space:]]*from ' || tail -20 "$log"
    echo "VERIFY: FAIL"
    exit 1
  fi
}

echo "== verify $(date -u +%FT%TZ) @ $(git rev-parse --short HEAD 2>/dev/null)"
step "bundle check"   bundle check
step "jekyll build"   bundle exec jekyll build --baseurl "."
# html-proofer 3.x(Gemfile.lock 고정)와 4+의 옵션 이름이 다르다.
hp_major=$(bundle exec ruby -e 'require "html-proofer"; print HTMLProofer::VERSION.to_i' 2>/dev/null || echo 3)
alt_flag=$([ "${hp_major:-3}" -ge 4 ] && echo --ignore-empty-alt || echo --empty-alt-ignore)
step "html-proofer v$hp_major" bundle exec htmlproofer _site/index.html "$alt_flag"
echo "slides: $(ls _posts/*.md 2>/dev/null | wc -l)"
echo "VERIFY: PASS"
