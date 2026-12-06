#!/bin/bash
# PreToolUse(Bash) hook: blocks running script/stage and force pushes.
# Exit 2 blocks the tool call and returns stderr to Claude.
# Mentioning script/stage as an argument (cat, git add) or inside quoted text is allowed.
# --force-with-lease is allowed.

input=$(cat)

# Quoted strings are data, not commands: flatten each one to a single word
# (quotes dropped; spaces and ; & | ( ) ` $ < > replaced by _), so text inside
# commit messages or PR bodies cannot look like a command. Text the shell does
# run is pulled out and checked as its own line: the payload of -c '...' or
# eval "...", and $( ... ) or `...` substitutions (also inside double quotes).
read -r -d '' FLATTEN <<'JQ'
def sq: "'[^']*'";
def dq: "\"(?:[^\"\\\\]|\\\\.)*\"";
def flat: gsub("(?<q>" + sq + "|" + dq + ")";
               .q | .[1:-1] | gsub("[\\s;&|()`$<>'\"]"; "_"));
# Scanning left to right, a quoted string is consumed whole, so a -c '...' that
# sits inside another quoted string is not treated as a payload, and $( ) or ` `
# inside single quotes (which the shell does not expand) is skipped.
def payloads: [ scan("(?:-c|eval)\\s+(" + sq + "|" + dq + ")|" + sq + "|" + dq)
                | .[0] | select(. != null) | .[1:-1] ];
def substs: [ scan(sq + "|\\$\\(([^()]*)\\)|`([^`]*)`")
              | (.[0] // .[1]) | select(. != null) ];
(.tool_input.command // "") as $c
| if $c == "" then empty else
    [ $c | flat ]
    + [ $c | payloads[] | flat ]
    + [ $c | substs[] | flat ]
    | join("\n")
  end
JQ
cmd=$(printf '%s' "$input" | jq -r "$FLATTEN" 2>/dev/null)
[ -n "$cmd" ] || exit 0

# script/stage in command position: at the start, after ; & | ( ` $( or bash -c '...',
# optionally behind sudo/env/nohup/exec/time/command, VAR=value, and an interpreter (sh, bash, source, .),
# with any path prefix (./, /abs/path/).
start='(^|[;&|(`]|\$\(|-c[[:space:]]+['"'"'"]?)[[:space:]]*'
wrap='((sudo|env|nohup|exec|time|command|[A-Za-z_][A-Za-z0-9_]*=[^[:space:]]*)[[:space:]]+)*'
interp='((sh|bash|zsh|dash|ksh|source|\.)[[:space:]]+(-[A-Za-z]+[[:space:]]+)*)?'
target='[^[:space:];&|'"'"'"]*script/stage([[:space:];&|)'"'"'"]|$)'
if printf '%s' "$cmd" | grep -Eq "${start}${wrap}${interp}${target}"; then
  echo "Blocked: script/stage force-pushes to the internal staging remote. Do not run it." >&2
  exit 2
fi

# Same script run from inside the script directory: ./stage or stage in command position,
# when the shell's cwd is a script/ directory or the command cd's/pushd's into one first.
cwd=$(printf '%s' "$input" | jq -r '.cwd // empty' 2>/dev/null)
cd_script="${start}((builtin|command)[[:space:]]+)?(cd|pushd)[[:space:]]+(-[A-Za-z]+[[:space:]]+)*['\"]?[^;&|'\"[:space:]]*script/?['\"]?([[:space:];&|)]|$)"
local_stage='(\./)?stage([[:space:];&|)'"'"'"]|$)'
if [[ "$cwd" =~ /script/?$ ]] || printf '%s' "$cmd" | grep -Eq "$cd_script"; then
  if printf '%s' "$cmd" | grep -Eq "${start}${wrap}${interp}${local_stage}"; then
    echo "Blocked: this runs script/stage from inside the script directory. Do not run it." >&2
    exit 2
  fi
fi

if printf '%s' "$cmd" | grep -Eq 'git[[:space:]]+push([[:space:]][^;&|]*)?[[:space:]](--force|-[A-Za-z]*f[A-Za-z]*)([[:space:]]|$)'; then
  echo "Blocked: force push. Use a normal push, or --force-with-lease if history must be rewritten." >&2
  exit 2
fi

exit 0
