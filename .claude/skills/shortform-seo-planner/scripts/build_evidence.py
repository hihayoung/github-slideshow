#!/usr/bin/env python3
"""실행 로그, 대조 수치, 결과물 목록을 evidence.md 한 파일로 모은다(표준 마크다운).

SPEC.md와 이 파일만 다른 AI나 사람에게 넘겨도 검수할 수 있도록 판정 기준과 실측값을 함께 적는다.

사용: build_evidence.py <결과 폴더>
종료 코드: 0 작성 / 2 입력 오류
"""
import argparse
import datetime as dt
import json
import os
import sys

import common as c

SKIP = {"evidence.md"}


def read_run_log(plan_dir):
    path = os.path.join(plan_dir, "logs", "run-log.jsonl")
    entries = []
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if line:
                    try:
                        entries.append(json.loads(line))
                    except json.JSONDecodeError:
                        entries.append({"at": "", "script": "(읽지 못한 줄)", "args": [], "exit_code": "", "summary": line[:80]})
    return entries


def list_files(plan_dir):
    rows = []
    for root, dirs, files in os.walk(plan_dir):
        dirs.sort()
        for name in sorted(files):
            path = os.path.join(root, name)
            rel = os.path.relpath(path, plan_dir).replace(os.sep, "/")
            if rel in SKIP or name.endswith(".tmp"):
                continue
            modified = dt.datetime.fromtimestamp(os.path.getmtime(path)).astimezone().isoformat(timespec="seconds")
            rows.append([rel, os.path.getsize(path), c.sha256_file(path)[:16], modified])
    return rows


def show_arg(arg, plan_dir):
    text = str(arg)
    if os.path.isabs(text):
        full = os.path.abspath(text)
        if full == plan_dir:
            return "<결과 폴더>"
        if full.startswith(plan_dir + os.sep):
            return "<결과 폴더>/" + os.path.relpath(full, plan_dir).replace(os.sep, "/")
        return ".../" + os.path.basename(full)
    return text


def section_checks(title, result, note):
    lines = [f"### {title}", ""]
    if not result:
        return lines + ["실행 기록 없음.", ""]
    lines += [f"- 실행 시각: {result.get('at', '')} / 종료 코드: {result.get('exit_code', '')} / 요약: {result.get('summary', '')}"]
    if result.get("plan_sha256"):
        lines.append(f"- 대상 plan.json sha256: `{result['plan_sha256']}`")
    if note:
        lines.append(f"- {note}")
    lines.append("")
    if result.get("checks"):
        lines += [c.checks_table(result["checks"]), ""]
    if result.get("schema_errors"):
        lines += ["형식 오류:"] + [f"- {e}" for e in result["schema_errors"]] + [""]
    return lines


def main():
    c.setup_stdio()
    parser = argparse.ArgumentParser(description="evidence.md 작성")
    parser.add_argument("plan_dir")
    args = parser.parse_args()

    plan_dir = c.require_plan_dir(args.plan_dir)
    limits = c.load_limits()
    plan = c.load_json(c.plan_path(plan_dir), "plan.json")
    state = c.load_state(plan_dir)
    plan_hash = c.current_plan_hash(plan_dir)
    entries = read_run_log(plan_dir)

    approvals = state.get("approvals", [])
    status_rows = []
    for phase in c.PHASES:
        ok, reason = c.phase_approved(plan_dir, state, phase)
        record = c.latest_approval(state, phase)
        status_rows.append([phase, c.PHASE_LABEL[phase], "승인됨" if ok else "미승인",
                            record["at"] if record else "", record["quote"] if record else "", "" if ok else reason])

    lines = [
        f"# 증거 보고서: {plan.get('slug', os.path.basename(plan_dir))}",
        "",
        "이 파일은 build_evidence.py가 결과 폴더의 기록에서 만든 것이다. 판정 기준은 스킬 폴더의 SPEC.md 5절에 있다.",
        "",
        "## 1. 요약",
        "",
        c.md_table(["항목", "값"], [
            ["작성 시각", c.now_iso()],
            ["결과 폴더", os.path.basename(plan_dir)],
            ["주제", plan.get("topic", "")],
            ["언어 / 플랫폼", f"{plan.get('lang', '')} / {', '.join(plan.get('platforms', []))}"],
            ["목표 길이", f"{c.fmt_sec(plan.get('target_length_sec', 0))}초"],
            ["핵심 키워드", plan.get("keywords", {}).get("primary", "")],
            ["plan.json sha256", f"`{plan_hash}`"],
            ["스킬 버전 / 한도 설정 버전", f"{c.SKILL_VERSION} / {limits['version']}"],
            ["실행 기록 수", len(entries)],
        ]),
        "",
        "## 2. 구간 승인과 사용자 확인",
        "",
        c.md_table(["구간", "이름", "상태", "승인 시각", "사용자 발화", "비고"], status_rows),
        "",
    ]
    if len(approvals) > len([r for r in status_rows if r[3]]):
        lines += ["승인 기록 전체(재승인 포함):", "",
                  c.md_table(["구간", "시각", "plan.json sha256 앞 16자", "사용자 발화"],
                             [[a["phase"], a["at"], a["plan_sha256"][:16], a["quote"]] for a in approvals]), ""]
    confirms = state.get("confirmations", [])
    if confirms:
        lines += [c.md_table(["확인 ID", "시각", "plan.json sha256 앞 16자", "사용자 발화"],
                             [[r["id"], r["at"], r["plan_sha256"][:16], r["quote"]] for r in confirms]), ""]
    else:
        lines += ["사용자 확인 기록 없음.", ""]

    lines += ["## 3. 실행 로그", ""]
    if entries:
        lines += [c.md_table(["#", "시각", "스크립트", "인자", "종료 코드", "요약"],
                             [[i, e["at"], e["script"], " ".join(show_arg(a, plan_dir) for a in e.get("args", [])) or "-", e["exit_code"], e["summary"]]
                              for i, e in enumerate(entries, 1)]), ""]
    else:
        lines += ["실행 기록 없음.", ""]
    lines += ["종료 코드: 0 통과, 1 검증 실패, 2 입력·형식 오류, 3 승인 게이트 미충족, 4 자동 조회 실패, 5 판정 보류.", ""]

    lines += ["## 4. 대조 수치", ""]
    lines += section_checks("4.1 기획안 자동 검증(validate_plan.py, 최신 실행)", c.read_log_result(plan_dir, "validate_plan"), "")
    pre = c.read_log_result(plan_dir, "pre_upload_report")
    note = ""
    if pre is not None:
        pending = pre.get("manual_pending", [])
        note = "사용자 확인 대기: " + (", ".join(pending) if pending else "없음")
    lines += section_checks("4.2 업로드 전 검수(validate_plan.py --report, 최신 실행)", pre, note)
    fetched = c.read_log_result(plan_dir, "fetch_published")
    lines += ["### 4.3 게시값 입수(fetch_published.py)", ""]
    fetch_entries = [e for e in entries if e["script"] == "fetch_published"]
    if fetch_entries:
        lines += [c.md_table(["시각", "종료 코드", "요약"], [[e["at"], e["exit_code"], e["summary"]] for e in fetch_entries]), "",
                  f"자동 조회는 {c.fmt_num(fetched.get('timeout_sec', 5)) if fetched else 5}초 타임아웃으로 1회만 시도한다.", ""]
    else:
        lines += ["실행 기록 없음.", ""]
    lines += section_checks("4.4 기획안 대 게시값 대조(compare_published.py, 최신 실행)", c.read_log_result(plan_dir, "compare_published"), "")
    metrics = c.read_log_result(plan_dir, "check_metrics")
    lines += ["### 4.5 48시간 지표 판정(check_metrics.py, 최신 실행)", ""]
    if metrics:
        lines += [f"- 실행 시각: {metrics.get('at', '')} / 종료 코드: {metrics.get('exit_code', '')} / CTR 기준: {c.fmt_num(metrics.get('ctr_threshold', 5))}%", "",
                  c.md_table(["플랫폼", "지표", "판정", "실측", "기준"], metrics.get("rows", [])), ""]
        if metrics.get("renewal_problems"):
            lines += ["리뉴얼 대안 보완 필요:"] + [f"- {p}" for p in metrics["renewal_problems"]] + [""]
    else:
        lines += ["실행 기록 없음.", ""]

    lines += ["## 5. 결과물 목록", "",
              c.md_table(["파일", "크기(바이트)", "sha256 앞 16자", "수정 시각"], list_files(plan_dir)), "",
              "## 6. 교차 검수 안내", "",
              "이 파일과 스킬 폴더의 SPEC.md를 함께 넘기면 아래를 독립적으로 확인할 수 있다.", "",
              "1. 4절 표의 실측값이 기준 열의 조건을 충족하는데 결과가 FAIL이거나, 충족하지 않는데 PASS인 행이 있는가.",
              "2. 2절의 승인 순서가 A → B → C이고, 승인 시각이 3절 로그의 해당 검증 실행보다 뒤인가.",
              "3. 3절 로그에 종료 코드 1·2·3이 나온 뒤 같은 스크립트가 0으로 다시 끝났는가(고쳐서 재검증했는가).",
              "4. SPEC.md 6절의 '하지 않는 것'에 해당하는 실행이 3절 로그에 없는가.", ""]
    c.write_text(os.path.join(plan_dir, "evidence.md"), "\n".join(lines))
    c.log_run(plan_dir, "build_evidence", c.EXIT_OK, f"evidence.md 작성(실행 기록 {len(entries)}건)", {"plan_sha256": plan_hash, "entries": len(entries)})
    print(f"작성: {os.path.join(plan_dir, 'evidence.md')}")
    print(f"실행 기록 {len(entries)}건, 결과물 {len(list_files(plan_dir))}개")
    return c.EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
