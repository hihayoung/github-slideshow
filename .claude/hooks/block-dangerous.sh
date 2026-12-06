#!/bin/bash
# PreToolUse(Bash) hook: blocks running script/stage and force pushes.
# Exit 2 blocks the tool call and returns stderr to Claude.
# Mentioning script/stage as an argument (cat, git add), inside quoted text,
# or inside a heredoc that is only data is allowed.
# --force-with-lease is allowed.

input=$(cat)

# Turn the command into the text the shell would actually run, one line per command:
# - Quoted strings are data: each is flattened to one word (quotes dropped; spaces and
#   ; & | ( ) ` $ < > replaced by _), so commit messages or PR bodies can't look like commands.
# - Executed text is pulled out and checked on its own: bash -c '...' / eval "..." payloads,
#   $( ) and ` ` substitutions (also inside double quotes), and here-strings fed to a shell.
# - Heredoc bodies: dropped when they are data (cat <<'EOF'); checked as commands when fed to
#   a shell (bash <<EOF, cat <<EOF | sh); for an unquoted delimiter, $( ) and ` ` in the body
#   are still checked because the shell expands them.
read -r -d '' PARSE <<'JQ'
def sq: "'[^']*'";
def dq: "\"(?:[^\"\\\\]|\\\\.)*\"";
def shell: "(?:sh|bash|zsh|dash|ksh)";
def lead: "(?:^|[;&|(])\\s*(?:[A-Za-z_][A-Za-z0-9_]*=\\S*\\s+|sudo\\s+|env\\s+|exec\\s+|command\\s+)*";
def flat: gsub("(?<q>" + sq + "|" + dq + ")";
               .q | .[1:-1] | gsub("[\\s;&|()`$<>'\"]"; "_"));
# Scanning left to right consumes a quoted string whole, so a -c '...' inside another
# quoted string is not a payload, and $( ) inside single quotes is skipped.
def payloads: [ scan("(?:-c|eval)\\s+(" + sq + "|" + dq + ")|" + sq + "|" + dq)
                | .[0] | select(. != null) | .[1:-1] ];
def substs: [ scan(sq + "|\\$\\(([^()]*)\\)|`([^`]*)`")
              | (.[0] // .[1]) | select(. != null) ];
def herestrings: [ scan(lead + shell + "\\b[^;&|<\\n]*<<<\\s*(" + sq + "|" + dq + "|[^\\s;&|]+)")
                   | .[0] | if test("^['\"]") then .[1:-1] else . end ];
# Heredoc operators on a line, outside quotes (<<< excluded).
def heredocs: [ scan(sq + "|" + dq + "|(?<!<)<<(-?)\\s*(?:'([^']*)'|\"([^\"]*)\"|\\\\?([A-Za-z0-9_.-]+))")
                | select(.[0] != null)
                | {strip: (.[0] == "-"), quoted: (.[1] != null or .[2] != null),
                   delim: (.[1] // .[2] // .[3])} ];
# Does this line feed its heredoc to a shell? (bash <<EOF, bash -s <<EOF, cat <<EOF | sh)
def feeds_shell: flat | test(lead + shell + "\\b[^;&|<]*(?<!<)<<(?!<)")
                        or test("(?<!<)<<(?!<)[^;&]*\\|\\s*(?:sudo\\s+)?" + shell + "\\b");

(.tool_input.command // "") as $c
| if $c == "" then empty else
    reduce ($c | split("\n"))[] as $l ({code: [], extra: [], cur: null, pend: []};
      if .cur != null then
        (if .cur.strip then ($l | sub("^\t+"; "")) else $l end) as $t
        | if $t == .cur.delim then .cur = .pend[0] | .pend = .pend[1:]
          elif .cur.exec then .code += [$l]
          elif (.cur.quoted | not) then .extra += ($l | substs)
          else . end
      else
        .code += [$l]
        | ($l | feeds_shell) as $x
        | ($l | heredocs | map(. + {exec: $x})) as $h
        | .cur = $h[0] | .pend = $h[1:]
      end)
    | (.code | join("\n")) as $code
    | [ $code | flat ]
      + [ $code | payloads[] | flat ]
      + [ $code | substs[] | flat ]
      + [ $code | herestrings[] | flat ]
      + [ .extra[] | flat ]
    | join("\n")
  end
JQ
cmd=$(printf '%s' "$input" | jq -r "$PARSE" 2>/dev/null)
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
