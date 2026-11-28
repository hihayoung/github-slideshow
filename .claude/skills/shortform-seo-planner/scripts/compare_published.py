#!/usr/bin/env python3
"""승인된 기획안(plan.json)과 게시된 값(published.json)을 대조해 post-upload-report.md를 쓴다.

사용: compare_published.py <결과 폴더>
종료 코드: 0 불일치 없음(또는 전부 사용자 확인됨) / 1 확인받지 않은 FAIL 있음 / 2 입력 오류 / 3 승인 게이트 미충족
"""
import argparse
import difflib
import os
import sys

import common as c


def compare_platform(name, plan, published, limits, acked):
    spec = limits["platforms"][name]
    label = spec["label"]
    entry = plan["metadata"][name]
    lang = plan["lang"]
    primary = plan["keywords"]["primary"]
    checks, diffs = [], []

    def add(code, item, result, measured, criterion):
        cid = f"{code}.{name}"
        if result == "FAIL" and cid in acked:
            result = "ACK"
            measured += f" / 사용자 확인: {acked[cid]['quote']}"
        checks.append({"id": cid, "item": f"{label} {item}", "result": result, "measured": measured, "criterion": criterion})

    if name not in published:
        add("P0", "게시값", "PENDING", "published.json에 기록 없음", "게시했다면 fetch_published.py로 기록")
        return checks, diffs
    record = published[name]
    source = f"출처 {record.get('source', '?')}"

    # P1 제목
    if spec["title_field"]:
        planned, actual = c.normalize_block(entry[spec["title_field"]]), c.normalize_block(record.get("title", ""))
        same = planned == actual
        add("P1", "제목 일치", "PASS" if same else "FAIL",
            "일치" if same else f"기획: {planned} / 게시: {actual}", f"기획안의 선택 제목과 같음({source})")

    # P2 본문(해시태그 제외)
    planned_body = c.normalize_block(entry[spec["body_field"]])
    actual_body = c.normalize_block(c.strip_hashtags(record["body"]))
    same = planned_body == actual_body
    if not same:
        diff = difflib.unified_diff(planned_body.split("\n"), actual_body.split("\n"), "기획안", "게시값", lineterm="", n=1)
        diffs.append((label, "\n".join(diff)))
    planned_lines, actual_lines = planned_body.split("\n"), actual_body.split("\n")
    changed = sum(1 for tag, *_ in difflib.SequenceMatcher(None, planned_lines, actual_lines).get_opcodes() if tag != "equal")
    add("P2", "본문 일치", "PASS" if same else "FAIL",
        "일치" if same else f"다른 구간 {changed}곳(아래 차이 참고), 기획 {len(planned_lines)}줄 / 게시 {len(actual_lines)}줄",
        f"해시태그를 뺀 {spec['body_field']} 본문이 기획안과 같음")

    # P3 해시태그
    planned_tags = [c.nfc(t).casefold() for t in entry["hashtags"]]
    actual_tags = [t.casefold() for t in c.extract_hashtags(record["body"])]
    missing = [t for t in planned_tags if t not in actual_tags]
    extra = [t for t in actual_tags if t not in planned_tags]
    if missing or extra:
        result, measured = "FAIL", "; ".join(part for part in (
            "빠짐: " + " ".join(missing) if missing else "", "추가됨: " + " ".join(extra) if extra else "") if part)
    elif planned_tags != actual_tags:
        result, measured = "WARN", f"구성은 같고 순서가 다름: 게시 {' '.join(actual_tags)}"
    else:
        result, measured = "PASS", f"{len(actual_tags)}개 일치"
    add("P3", "해시태그 일치", result, measured, "기획안의 해시태그와 구성이 같음(순서만 다르면 경고)")

    # P4 핵심 키워드
    missing_in = []
    if spec["title_field"] and not c.keyword_in(record.get("title", ""), primary, lang):
        missing_in.append("제목")
    first_two = "\n".join(c.nfc(record["body"]).split("\n")[:2])
    if not c.keyword_in(first_two, primary, lang):
        missing_in.append("본문 첫 2줄")
    add("P4", "핵심 키워드", "FAIL" if missing_in else "PASS",
        f"'{primary}' 없음: " + ", ".join(missing_in) if missing_in else f"'{primary}' 포함",
        ("게시된 제목과 " if spec["title_field"] else "게시된 ") + "본문 첫 2줄에 핵심 키워드 포함")

    # P5 한도
    problems = []
    if spec["title_field"]:
        size = c.count_units(record.get("title", ""), spec["title_unit"])
        if size > spec["title_max"]:
            problems.append(f"제목 {size}/{spec['title_max']}")
    size = c.count_units(record["body"], spec["body_unit"])
    if size > spec["body_max"]:
        problems.append(f"본문 {size}/{spec['body_max']}")
    if spec["hashtags_max"] is not None and len(actual_tags) > spec["hashtags_max"]:
        problems.append(f"해시태그 {len(actual_tags)}/{spec['hashtags_max']}")
    add("P5", "게시값 한도", "FAIL" if problems else "PASS",
        "; ".join(problems) if problems else f"본문 {size}/{spec['body_max']}{c.UNIT_LABEL[spec['body_unit']]}, 해시태그 {len(actual_tags)}개",
        "게시된 값이 플랫폼 한도 이내")
    return checks, diffs


def main():
    c.setup_stdio()
    parser = argparse.ArgumentParser(description="기획안 대 게시값 대조")
    parser.add_argument("plan_dir")
    args = parser.parse_args()

    plan_dir = c.require_plan_dir(args.plan_dir)
    limits = c.load_limits()
    plan = c.load_json(c.plan_path(plan_dir), "plan.json")
    state = c.require_phase(plan_dir, "B")
    published = c.load_json(os.path.join(plan_dir, "published.json"), "published.json")
    acked = c.confirmations(state)
    plan_hash = c.current_plan_hash(plan_dir)

    checks, diffs = [], []
    for name in plan["platforms"]:
        platform_checks, platform_diffs = compare_platform(name, plan, published, limits, acked)
        checks += platform_checks
        diffs += platform_diffs
    counts = c.summarize(checks)
    code = c.EXIT_FAIL if counts["FAIL"] else c.EXIT_OK

    rows = []
    for name in plan["platforms"]:
        record = published.get(name)
        rows.append([limits["platforms"][name]["label"], record.get("url", "") if record else "", record.get("source", "") if record else "미기록",
                     record.get("recorded_at", "") if record else ""])
    lines = [
        f"# 업로드 후 대조 보고서: {plan['slug']}",
        "",
        f"- 작성 시각: {c.now_iso()}",
        f"- plan.json sha256: `{plan_hash}`",
        f"- 요약: {c.summary_text(counts)}",
        "",
        "## 게시값 출처",
        "",
        c.md_table(["플랫폼", "URL", "입수 방법", "기록 시각"], rows),
        "",
        "## 대조 결과",
        "",
        c.checks_table(checks),
    ]
    if diffs:
        lines += ["", "## 본문 차이"]
        for label, diff in diffs:
            lines += ["", f"### {label}", "", "```diff", diff, "```"]
    lines += ["", "## 결론", ""]
    failed = [chk["id"] for chk in checks if chk["result"] == "FAIL"]
    pending = [chk["id"] for chk in checks if chk["result"] == "PENDING"]
    if failed:
        lines.append("확인받지 않은 불일치: " + ", ".join(failed) + ". 의도된 변경인지 사용자에게 확인하고, 의도된 것이면 state.py confirm <ID> 로 기록한 뒤 다시 실행한다.")
    else:
        lines.append("확인받지 않은 불일치 없음.")
    if pending:
        lines.append("게시값이 기록되지 않은 플랫폼: " + ", ".join(pending) + ". 게시하지 않은 것이 맞는지 사용자에게 확인한다.")
    c.write_text(os.path.join(plan_dir, "post-upload-report.md"), "\n".join(lines) + "\n")

    print(f"# 대조 결과: {os.path.basename(plan_dir)}")
    print()
    print(f"- 요약: {c.summary_text(counts)}")
    print()
    print(c.checks_table(checks))
    for label, diff in diffs:
        print()
        print(f"## 본문 차이: {label}")
        print(diff)
    print()
    print(f"보고서: {os.path.join(plan_dir, 'post-upload-report.md')}")
    print(f"종료 코드: {code}")
    c.log_run(plan_dir, "compare_published", code, c.summary_text(counts),
              {"plan_sha256": plan_hash, "counts": counts, "checks": checks})
    return code


if __name__ == "__main__":
    sys.exit(main())
