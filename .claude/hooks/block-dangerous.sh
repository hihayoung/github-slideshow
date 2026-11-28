#!/bin/bash
# PreToolUse(Bash) hook: blocks script/stage and force pushes.
# Exit 2 blocks the tool call and returns stderr to Claude.
# --force-with-lease is allowed.

input=$(cat)
cmd=$(printf '%s' "$input" | jq -r '.tool_input.command // empty' 2>/dev/null)
[ -n "$cmd" ] || exit 0

if printf '%s' "$cmd" | grep -Eq 'script/stage'; then
  echo "Blocked: script/stage force-pushes to the internal staging remote. Do not run it; use the Read tool to inspect it." >&2
  exit 2
fi

if printf '%s' "$cmd" | grep -Eq 'git[[:space:]]+push([[:space:]][^;&|]*)?[[:space:]](--force|-[A-Za-z]*f[A-Za-z]*)([[:space:]]|$)'; then
  echo "Blocked: force push. Use a normal push, or --force-with-lease if history must be rewritten." >&2
  exit 2
fi

exit 0
