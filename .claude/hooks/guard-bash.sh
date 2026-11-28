#!/usr/bin/env bash
# PreToolUse(Bash) 훅: deny 규칙을 우회하는 복합 명령까지 차단한다.
# 입력: stdin JSON ({"tool_input":{"command":"..."}}). 차단 시 exit 2 + stderr 사유.
set -u

cmd=$(jq -r '.tool_input.command // empty' 2>/dev/null)
[ -z "$cmd" ] && exit 0

block() {
  echo "차단됨 (guard-bash): $1" >&2
  echo "명령: $cmd" >&2
  exit 2
}

# 1) script/stage 실행(명령 위치일 때만; cat/less 등 읽기는 허용)
if printf '%s' "$cmd" | grep -Eq '(^|[;&|(])[[:space:]]*((sudo|sh|bash|exec|source|\.)[[:space:]]+)?([^[:space:];&|]*/)?script/stage([[:space:];&|)]|$)'; then
  block "script/stage는 외부 스테이징 서버로 force push한다. CLAUDE.md 참고."
fi

# 2) git push --force / -f / +refspec (--force-with-lease는 허용)
if printf '%s' "$cmd" | grep -Eq '(^|[[:space:];&|(])git[^;&|]*[[:space:]]push([[:space:]]|$)'; then
  push_part=$(printf '%s' "$cmd" | grep -Eo 'git[^;&|]*[[:space:]]push([[:space:]][^;&|]*)?' | sed -E 's/^.*[[:space:]]push//')
  if printf '%s' "$push_part" | grep -Eq '(^|[[:space:]])(--force([[:space:]]|$)|-[a-zA-Z]*f[a-zA-Z]*([[:space:]]|$)|\+[^[:space:]]+)'; then
    block "git force push 금지. 필요하면 사용자 승인 후 --force-with-lease를 쓴다."
  fi
fi

# 3) node_modules를 셸로 수정/삭제
if printf '%s' "$cmd" | grep -Eq '(rm|mv|sed[[:space:]]+-i|tee|truncate)[^;&|]*node_modules'; then
  block "node_modules/reveal.js는 외부 라이브러리 사본이라 수정하지 않는다."
fi

exit 0
