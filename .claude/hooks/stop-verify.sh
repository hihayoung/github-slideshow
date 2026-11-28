#!/usr/bin/env bash
# Stop 훅: 슬라이드 관련 파일이 바뀐 상태로 끝내려 하면 verify.sh를 돌리고, 실패 시 종료를 막는다.
set -u
input=$(cat)
dir="${CLAUDE_PROJECT_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}"
cd "$dir" || exit 0

# 이미 Stop 훅 때문에 이어서 작업 중이면 다시 막지 않는다(무한 루프 방지).
[ "$(printf '%s' "$input" | jq -r '.stop_hook_active // false' 2>/dev/null)" = "true" ] && exit 0

# 커밋되지 않은 변경 또는 origin/main 대비 변경 중 슬라이드 관련 파일만 대상
changed=$( { git status --porcelain -- _posts _layouts _includes index.html _config.yml | cut -c4-;
             git diff --name-only origin/main...HEAD -- _posts _layouts _includes index.html _config.yml 2>/dev/null; } | sort -u)
[ -z "$changed" ] && exit 0

# gem 미설치는 환경 문제이므로 막지 않고 사용자에게 알린다.
if ! bundle check >/dev/null 2>&1; then
  jq -n '{systemMessage: "stop-verify: gem 미설치로 빌드 검증을 건너뜀 (bundle install 필요)"}'
  exit 0
fi

if out=$("$dir/.claude/scripts/verify.sh" 2>&1); then
  exit 0
fi
{
  echo "슬라이드 파일이 변경됐는데 검증이 실패했다. 고친 뒤 verify.sh 출력을 증거로 제출할 것."
  echo "변경 파일: $(echo $changed)"
  echo "$out"
} >&2
exit 2
