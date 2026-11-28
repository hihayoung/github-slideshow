#!/usr/bin/env python3
"""구간 승인과 사용자 확인을 state.json에 기록하고 조회한다.

사용:
  state.py doctor
  state.py show <결과 폴더>
  state.py approve <결과 폴더> A|B|C --quote "<사용자가 한 말>"
  state.py confirm <결과 폴더> <확인 ID> --quote "<사용자가 한 말>"
"""
import argparse
import os
import sys

import common as c


def doctor():
    limits = c.load_limits()
    checklist = c.load_json(c.CHECKLIST_PATH, "체크리스트 설정")
    version = sys.version_info
    print(f"python: {version.major}.{version.minor}.{version.micro}")
    print(f"skill: {c.SKILL_VERSION} ({c.SKILL_DIR})")
    print(f"limits.json: {limits['version']} / 플랫폼 {', '.join(limits['platforms'])}")
    print(f"checklist.json: {checklist['version']} / 사용자 확인 항목 {len(checklist['manual_items'])}개")
    if version < (3, 9):
        c.die(c.EXIT_INPUT, "Python 3.9 이상이 있어야 한다")
    print("doctor: OK")
    return c.EXIT_OK


def phase_status(plan_dir, state):
    rows = []
    current = "A"
    for phase in c.PHASES:
        ok, reason = c.phase_approved(plan_dir, state, phase)
        record = c.latest_approval(state, phase)
        rows.append([phase, c.PHASE_LABEL[phase], "승인됨" if ok else "미승인", record["at"] if record else "", "" if ok else reason])
        if ok:
            current = {"A": "B", "B": "C", "C": "완료"}[phase]
        else:
            break
    return current, rows


def show(plan_dir):
    state = c.load_state(plan_dir)
    current, rows = phase_status(plan_dir, state)
    print(f"결과 폴더: {plan_dir}")
    print(f"plan.json sha256: {c.current_plan_hash(plan_dir)}")
    print(f"진행할 구간: {current}")
    print()
    print(c.md_table(["구간", "이름", "상태", "승인 시각", "비고"], rows))
    confirmed = c.confirmations(state)
    if confirmed:
        print()
        print(c.md_table(["확인 ID", "시각", "사용자 발화"], [[k, v["at"], v["quote"]] for k, v in confirmed.items()]))
    return c.EXIT_OK


def preconditions(plan_dir, state, phase):
    """승인 전에 채워져 있어야 하는 조건. 문제 목록을 돌려준다."""
    problems = []
    plan_hash = c.current_plan_hash(plan_dir)
    if phase == "A":
        result = c.read_log_result(plan_dir, "validate_plan")
        if not result or result.get("plan_sha256") != plan_hash:
            problems.append("현재 plan.json에 대한 validate_plan.py 실행 기록이 없다")
        elif result.get("counts", {}).get("FAIL", 1) != 0:
            problems.append(f"자동 검증에 FAIL이 {result['counts']['FAIL']}건 남아 있다")
        rendered = c.read_log_result(plan_dir, "render_plan")
        if not rendered or rendered.get("plan_sha256") != plan_hash or not os.path.isfile(os.path.join(plan_dir, "plan.md")):
            problems.append("현재 plan.json으로 만든 plan.md가 없다(render_plan.py 실행)")
    elif phase == "B":
        ok, reason = c.phase_approved(plan_dir, state, "A")
        if not ok:
            problems.append(reason)
        report = c.read_log_result(plan_dir, "pre_upload_report")
        if not report or report.get("plan_sha256") != plan_hash:
            problems.append("현재 plan.json에 대한 업로드 전 검수 보고서가 없다(validate_plan.py --report 실행)")
        else:
            if report.get("counts", {}).get("FAIL", 1) != 0:
                problems.append("업로드 전 검수에 FAIL이 남아 있다")
            if report.get("manual_pending"):
                problems.append("사용자 확인 대기 항목: " + ", ".join(report["manual_pending"]))
    elif phase == "C":
        ok, reason = c.phase_approved(plan_dir, state, "B")
        if not ok:
            problems.append(reason)
        compared = c.read_log_result(plan_dir, "compare_published")
        if not compared or not os.path.isfile(os.path.join(plan_dir, "post-upload-report.md")):
            problems.append("게시값 대조 보고서가 없다(compare_published.py 실행)")
        elif compared.get("counts", {}).get("FAIL", 1) != 0:
            problems.append("게시값 대조에 사용자 확인을 받지 않은 FAIL이 남아 있다")
        metrics = c.read_log_result(plan_dir, "check_metrics")
        if not metrics or not os.path.isfile(os.path.join(plan_dir, "metrics-report.md")):
            problems.append("지표 판정 보고서가 없다(check_metrics.py 실행)")
        elif metrics.get("exit_code") != c.EXIT_OK:
            problems.append("지표 판정이 보류 또는 오류 상태다(48시간 경과와 사용자 확인 여부를 본다)")
        evidence = c.read_log_result(plan_dir, "build_evidence")
        if not evidence or not os.path.isfile(os.path.join(plan_dir, "evidence.md")):
            problems.append("evidence.md가 없다(build_evidence.py 실행)")
        elif metrics and evidence.get("at", "") < metrics.get("at", ""):
            problems.append("evidence.md가 마지막 지표 판정보다 오래됐다(build_evidence.py 재실행)")
    return problems


def approve(plan_dir, phase, quote):
    state = c.load_state(plan_dir)
    problems = preconditions(plan_dir, state, phase)
    if problems:
        print(f"구간 {phase} 승인을 기록하지 않았다. 먼저 해결할 것:")
        for problem in problems:
            print(f"- {problem}")
        c.log_run(plan_dir, "state", c.EXIT_GATE, f"approve {phase} 거부: 선행 조건 {len(problems)}건")
        return c.EXIT_GATE
    record = {"phase": phase, "at": c.now_iso(), "quote": quote, "plan_sha256": c.current_plan_hash(plan_dir)}
    state.setdefault("approvals", []).append(record)
    c.save_state(plan_dir, state)
    c.log_run(plan_dir, "state", c.EXIT_OK, f"approve {phase} 기록")
    print(f"구간 {phase}({c.PHASE_LABEL[phase]}) 승인 기록: {record['at']}")
    return c.EXIT_OK


def confirm(plan_dir, item_id, quote):
    state = c.load_state(plan_dir)
    record = {"id": item_id, "at": c.now_iso(), "quote": quote, "plan_sha256": c.current_plan_hash(plan_dir)}
    state.setdefault("confirmations", []).append(record)
    c.save_state(plan_dir, state)
    c.log_run(plan_dir, "state", c.EXIT_OK, f"confirm {item_id} 기록")
    print(f"확인 기록: {item_id} {record['at']}")
    return c.EXIT_OK


def main():
    c.setup_stdio()
    parser = argparse.ArgumentParser(description="구간 승인과 사용자 확인 기록")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor", help="실행 환경 확인")
    p_show = sub.add_parser("show", help="진행 구간과 승인 기록 보기")
    p_show.add_argument("plan_dir")
    p_approve = sub.add_parser("approve", help="구간 승인 기록")
    p_approve.add_argument("plan_dir")
    p_approve.add_argument("phase", choices=c.PHASES)
    p_approve.add_argument("--quote", required=True, help="사용자가 승인하며 한 말을 그대로 적는다")
    p_confirm = sub.add_parser("confirm", help="사용자 확인 항목 기록")
    p_confirm.add_argument("plan_dir")
    p_confirm.add_argument("item_id")
    p_confirm.add_argument("--quote", required=True, help="사용자가 확인하며 한 말을 그대로 적는다")
    args = parser.parse_args()

    if args.command == "doctor":
        return doctor()
    plan_dir = c.require_plan_dir(args.plan_dir)
    if args.command == "show":
        return show(plan_dir)
    if not args.quote.strip():
        c.die(c.EXIT_INPUT, "--quote가 비어 있다. 사용자가 한 말을 그대로 적는다")
    if args.command == "approve":
        return approve(plan_dir, args.phase, args.quote.strip())
    return confirm(plan_dir, args.item_id, args.quote.strip())


if __name__ == "__main__":
    sys.exit(main())
