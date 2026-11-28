#!/usr/bin/env bash
# shortform-seo-planner 테스트 실행기.
# 사용: tests/run_tests.sh [unittest 인자...]   예: tests/run_tests.sh -k Metrics
set -u
TESTS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(dirname "$TESTS_DIR")"
PYTHON="${PYTHON:-python3}"
export PYTHONDONTWRITEBYTECODE=1
failed=0

echo "== 1/3 문법 검사 =="
for file in "$SKILL_DIR"/scripts/*.py "$TESTS_DIR"/*.py; do
  if "$PYTHON" -c 'import sys; compile(open(sys.argv[1], encoding="utf-8").read(), sys.argv[1], "exec")' "$file"; then
    echo "ok   $(basename "$file")"
  else
    echo "FAIL $(basename "$file")"; failed=1
  fi
done
for file in "$TESTS_DIR"/*.sh; do
  if bash -n "$file"; then echo "ok   $(basename "$file")"; else echo "FAIL $(basename "$file")"; failed=1; fi
done

echo "== 2/3 스크립트 테스트 =="
"$PYTHON" "$TESTS_DIR/test_scripts.py" "$@" || failed=1

echo "== 3/3 스킬 린터 =="
"$PYTHON" "$SKILL_DIR/scripts/lint_skill.py" "$SKILL_DIR" || failed=1

if [ "$failed" -eq 0 ]; then
  echo "RESULT: PASS"
else
  echo "RESULT: FAIL"
fi
exit "$failed"
