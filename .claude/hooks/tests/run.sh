#!/bin/bash
# Runs .claude/hooks/block-dangerous.sh against every case in block-dangerous.cases.tsv.
#
# Case format, one per line, tab-separated:
#   <expected exit>  <cwd relative to repo root, or ->  <command>
# Expected exit is 2 (blocked) or 0 (allowed). In <command>, ⏎ stands for a newline
# and ⇥ for a tab, so multi-line commands and heredocs fit on one line.
#
# Usage: .claude/hooks/tests/run.sh        (prints failures only)
#        .claude/hooks/tests/run.sh -v     (prints every case)
# Exits 0 when all cases pass, 1 otherwise.

here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../../.." && pwd)
hook="${HOOK:-$root/.claude/hooks/block-dangerous.sh}"
cases="$here/block-dangerous.cases.tsv"
verbose=0; [ "${1:-}" = -v ] && verbose=1

command -v jq >/dev/null || { echo "jq is required" >&2; exit 1; }

pass=0; n=0
while IFS=$'\t' read -r exp cwd cmd; do
  [ -z "$exp" ] && continue
  case $exp in \#*) continue ;; esac
  n=$((n+1))
  case $cwd in -|.) cwd=$root ;; *) cwd="$root/$cwd" ;; esac
  err=$(jq -n --arg c "$cmd" --arg d "$cwd" \
          '{tool_name:"Bash",cwd:$d,tool_input:{command:($c|gsub("⏎";"\n")|gsub("⇥";"\t"))}}' \
        | "$hook" 2>&1 >/dev/null)
  rc=$?
  if [ "$rc" = "$exp" ]; then
    pass=$((pass+1))
    [ $verbose = 1 ] && printf 'PASS exit=%s | cwd=%s | %s\n' "$rc" "${cwd#"$root"}" "$cmd"
  else
    printf 'FAIL exit=%s expect=%s | cwd=%s | %s%s\n' "$rc" "$exp" "${cwd#"$root"}" "$cmd" "${err:+  ($err)}"
  fi
done < "$cases"

# Input without a command field must pass through.
echo '{"tool_name":"Bash","tool_input":{}}' | "$hook" >/dev/null 2>&1
rc=$?; n=$((n+1))
if [ $rc = 0 ]; then pass=$((pass+1)); [ $verbose = 1 ] && echo "PASS exit=0 | (no command field)"
else echo "FAIL exit=$rc expect=0 | (no command field)"; fi

echo "$pass/$n passed"
[ "$pass" = "$n" ]
