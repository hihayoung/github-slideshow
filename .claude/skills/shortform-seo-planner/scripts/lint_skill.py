#!/usr/bin/env python3
"""스킬 폴더가 SPEC 10절의 작성 규칙을 지키는지 검사한다.

사용: lint_skill.py [스킬 폴더]   (생략하면 이 스크립트가 들어 있는 스킬)
종료 코드: 0 전부 통과 / 1 실패 있음 / 2 입력 오류
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAX_LINES = 500
TOKEN_RANGE = (60, 140)
TOKEN_TARGET = 100
EMPHASIS_KO = ("중요", "절대", "반드시", "필수")
EMPHASIS_EN = ("IMPORTANT", "MUST", "NEVER", "ALWAYS", "CRITICAL", "WARNING", "REQUIRED", "DO NOT")
REQUIRED = ("SPEC.md", "SKILL.md", "scripts", "references", "tests")
PATH_RE = re.compile(r"(?<![\w.-])((?:scripts|references|tests)/[A-Za-z0-9_.\-/]*[A-Za-z0-9_])")


def estimate_tokens(text):
    """토큰 수 추정(휴리스틱). 한글·한자·가나 1자=1, 영문·숫자 묶음은 4자당 1, 문장부호 1개=1, 공백=0."""
    tokens = 0
    for run in re.findall(r"[A-Za-z0-9]+|[^\sA-Za-z0-9]", text):
        if re.fullmatch(r"[A-Za-z0-9]+", run):
            tokens += -(-len(run) // 4)
        else:
            tokens += 1
    return tokens


def parse_frontmatter(text):
    if not text.startswith("---\n"):
        return None, text
    end = text.find("\n---", 4)
    if end < 0:
        return None, text
    fields = {}
    for line in text[4:end].split("\n"):
        match = re.match(r"^([A-Za-z_-]+):\s*(.*)$", line)
        if match:
            fields[match.group(1)] = match.group(2).strip().strip('"').strip("'")
    return fields, text[end + 4:].lstrip("\n")


def split_steps(body):
    """'### N. 제목' 단위로 나눈다. (번호, 제목, 본문) 목록."""
    steps = []
    matches = list(re.finditer(r"^### (\d+)\. (.+)$", body, re.M))
    for i, match in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(body)
        next_h2 = re.search(r"^## ", body[match.end():end], re.M)
        if next_h2:
            end = match.end() + next_h2.start()
        steps.append((int(match.group(1)), match.group(2).strip(), body[match.end():end]))
    return steps


def lint(skill_dir):
    rows = []

    def add(rule, ok, measured, criterion):
        rows.append((rule, "PASS" if ok else "FAIL", measured, criterion))

    missing = [name for name in REQUIRED if not os.path.exists(os.path.join(skill_dir, name))]
    extra = sorted(name for name in os.listdir(skill_dir) if name not in REQUIRED and not name.startswith("."))
    add("구조: 5칸 폴더", not missing and not extra,
        ("없음: " + ", ".join(missing) + " " if missing else "") + ("그 외 항목: " + ", ".join(extra) if extra else "") or "5개 항목만 있음",
        "SPEC.md, SKILL.md, scripts/, references/, tests/ 만 있음")
    skill_md = os.path.join(skill_dir, "SKILL.md")
    if not os.path.isfile(skill_md):
        return rows
    with open(skill_md, encoding="utf-8") as handle:
        text = handle.read()
    fields, body = parse_frontmatter(text)

    # 린터 1: 머리말
    if fields is None:
        add("린터 1: 머리말", False, "머리말(--- 블록) 없음", "name, description이 있는 머리말")
    else:
        name, description = fields.get("name", ""), fields.get("description", "")
        tokens = estimate_tokens(name + " " + description)
        problems = []
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name) or len(name) > 64:
            problems.append("name 형식 오류")
        if name != os.path.basename(os.path.abspath(skill_dir)):
            problems.append("name이 폴더 이름과 다름")
        if not description or len(description) > 1024:
            problems.append("description 없음 또는 1024자 초과")
        if not TOKEN_RANGE[0] <= tokens <= TOKEN_RANGE[1]:
            problems.append("토큰 추정치가 범위 밖")
        if not re.search(r"(때 사용|요청받을 때|요청할 때|use when)", description, re.I):
            problems.append("호출 조건 문구 없음")
        add("린터 1: 머리말", not problems,
            f"name+description 추정 {tokens}토큰, description {len(description)}자" + ("; " + ", ".join(problems) if problems else ""),
            f"추정 {TOKEN_RANGE[0]}–{TOKEN_RANGE[1]}토큰({TOKEN_TARGET} 안팎), 호출 조건 문구 포함, name=폴더 이름")

    # 린터 2: 분량
    line_count = text.count("\n") + (0 if text.endswith("\n") else 1)
    add("린터 2: 분량", line_count < MAX_LINES, f"{line_count}줄", f"{MAX_LINES}줄 미만")

    # 린터 3: 강조 표현
    hits = []
    for number, line in enumerate(text.split("\n"), 1):
        for word in EMPHASIS_KO:
            if word in line:
                hits.append(f"{number}행 '{word}'")
        for word in EMPHASIS_EN:
            if re.search(r"(?<![A-Za-z])" + re.escape(word) + r"(?![A-Za-z])", line):
                hits.append(f"{number}행 '{word}'")
    add("린터 3: 강조 표현", not hits, ", ".join(hits[:8]) + (" …" if len(hits) > 8 else "") if hits else "0건",
        "'" + "', '".join(EMPHASIS_KO) + "' 및 영문 대문자 강조어 없음")

    # 구조: 단계
    steps = split_steps(body)
    numbers = [n for n, _, _ in steps]
    problems = []
    if len(steps) < 3:
        problems.append(f"단계 {len(steps)}개")
    if numbers != list(range(1, len(numbers) + 1)):
        problems.append("번호가 1부터 순서대로가 아님")
    for index, (number, title, block) in enumerate(steps):
        goals = len(re.findall(r"^- 목표:", block, re.M))
        if goals != 1:
            problems.append(f"{number}단계 목표 {goals}개")
        if not re.search(r"^\s*- 통과:", block, re.M):
            problems.append(f"{number}단계 통과 조건 없음")
        if not re.search(r"^\s*- 실패:", block, re.M):
            problems.append(f"{number}단계 실패 처리 없음")
        last = index == len(steps) - 1
        if not last and not re.search(r"통과하면 .*넘어간다", block):
            problems.append(f"{number}단계 진행 문구 없음")
        if last and not re.search(r"통과하면 .*(종료|마친다|끝낸다)", block):
            problems.append(f"{number}단계 종료 문구 없음")
    add("구조: 단계별 지시", not problems, "; ".join(problems) if problems else f"단계 {len(steps)}개, 모두 목표 1개·통과·실패·진행 문구 있음",
        "번호 단계마다 목표 1개, 통과/실패 검증, '통과하면 … 넘어간다' 문구")

    # 증거 제출 단계
    evidence = [n for n, title, _ in steps if "증거" in title]
    add("증거 제출 단계", bool(evidence), f"{evidence[0]}단계" if evidence else "없음", "제목에 '증거'가 들어간 단계 있음")

    # 하단 오류 표
    h2 = list(re.finditer(r"^## (.+)$", body, re.M))
    ok, measured = False, "## 제목 없음"
    if h2:
        last_title, last_block = h2[-1].group(1), body[h2[-1].end():]
        table_rows = [line for line in last_block.split("\n") if line.strip().startswith("|")]
        header_ok = bool(table_rows) and "오류 유형" in table_rows[0] and "해결" in table_rows[0]
        data_rows = max(len(table_rows) - 2, 0)
        ok = "오류" in last_title and header_ok and data_rows >= 5
        measured = f"마지막 절 '{last_title}', 표 행 {data_rows}개"
    add("하단 표: 오류 유형 → 해결책", ok, measured, "마지막 절이 '오류 유형'·'해결' 열이 있는 표(5행 이상)")

    # 참조 경로
    referenced = sorted(set(PATH_RE.findall(text)))
    broken = [path for path in referenced if not os.path.exists(os.path.join(skill_dir, path))]
    add("참조 경로", not broken, "없는 경로: " + ", ".join(broken) if broken else f"{len(referenced)}개 모두 존재", "SKILL.md가 가리키는 scripts/·references/·tests/ 경로가 실제로 있음")
    unlisted = []
    for folder, pattern, skip in (("scripts", r"\.py$", {"common.py"}), ("references", r"\.md$", set())):
        directory = os.path.join(skill_dir, folder)
        for name in sorted(os.listdir(directory)) if os.path.isdir(directory) else []:
            if re.search(pattern, name) and name not in skip and f"{folder}/{name}" not in text:
                unlisted.append(f"{folder}/{name}")
    add("안내 누락", not unlisted, "SKILL.md에 없는 파일: " + ", ".join(unlisted) if unlisted else "없음",
        "scripts/*.py(common.py 제외)와 references/*.md가 모두 SKILL.md에 언급됨")

    # 스크립트 문법
    checked, errors = 0, []
    for root, dirs, files in os.walk(skill_dir):
        dirs[:] = [d for d in dirs if d != "__pycache__" and not d.startswith(".")]
        for name in sorted(files):
            path = os.path.join(root, name)
            rel = os.path.relpath(path, skill_dir)
            try:
                if name.endswith(".py"):
                    checked += 1
                    with open(path, encoding="utf-8") as handle:
                        compile(handle.read(), path, "exec")
                elif name.endswith(".json"):
                    checked += 1
                    with open(path, encoding="utf-8") as handle:
                        json.load(handle)
                elif name.endswith(".sh"):
                    checked += 1
                    done = subprocess.run(["bash", "-n", path], capture_output=True, text=True)
                    if done.returncode != 0:
                        errors.append(f"{rel}: {done.stderr.strip()[:120]}")
            except (SyntaxError, ValueError) as exc:
                errors.append(f"{rel}: {type(exc).__name__}: {exc}")
    add("스크립트 문법", not errors and checked > 0, "; ".join(errors) if errors else f"{checked}개 파일(.py, .sh, .json) 오류 0건",
        "모든 .py 컴파일, .sh 문법 검사(bash -n), .json 해석 통과")
    add("테스트 진입점", os.path.isfile(os.path.join(skill_dir, "tests", "run_tests.sh")), "tests/run_tests.sh " + ("있음" if os.path.isfile(os.path.join(skill_dir, "tests", "run_tests.sh")) else "없음"), "tests/run_tests.sh 있음")
    return rows


def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass
    skill_dir = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else HERE
    if not os.path.isdir(skill_dir):
        print(f"오류(종료 코드 2): 스킬 폴더가 없다: {skill_dir}", file=sys.stderr)
        return 2
    rows = lint(skill_dir)
    print(f"# lint_skill: {skill_dir}")
    print()
    print("| 규칙 | 결과 | 실측 | 기준 |")
    print("|---|---|---|---|")
    for rule, result, measured, criterion in rows:
        print("| " + " | ".join(str(cell).replace("|", "\\|") for cell in (rule, result, measured, criterion)) + " |")
    failed = sum(1 for row in rows if row[1] == "FAIL")
    print()
    print(f"요약: PASS={len(rows) - failed} FAIL={failed}")
    print(f"종료 코드: {1 if failed else 0}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
