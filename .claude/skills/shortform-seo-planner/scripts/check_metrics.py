#!/usr/bin/env python3
"""사용자가 준 48시간 지표(metrics.json)를 판정해 metrics-report.md를 쓴다.

- ctr: 게시 후 48시간 이상 지난 값만 판정한다. 기준 5%(--ctr-threshold로 조정) 미만이면 리뉴얼 권고.
- viewed_rate(시청 대 스와이프 비율), apv(평균 시청 비율): 선택 입력. 값이 없으면 '미확인',
  임계값은 사용자가 준 경우(metrics.json의 thresholds 또는 실행 인자)에만 판정한다.

사용: check_metrics.py <결과 폴더> [--ctr-threshold 5] [--viewed-rate-threshold N] [--apv-threshold N]
종료 코드: 0 판정 완료 / 1 리뉴얼 대안 미비 / 2 입력 오류 / 3 승인 게이트 미충족 / 5 보류(48시간 미경과·사용자 확인 대기)
"""
import argparse
import datetime as dt
import os
import sys

import common as c


def parse_time(value, where):
    if not isinstance(value, str):
        c.die(c.EXIT_INPUT, f"{where}: ISO 8601 문자열이어야 한다(예: 2026-11-28T09:00:00+09:00)")
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        c.die(c.EXIT_INPUT, f"{where}: 날짜·시간 형식 오류: {value}")
    if parsed.tzinfo is None:
        c.die(c.EXIT_INPUT, f"{where}: 시간대가 빠졌다(예: +09:00): {value}")
    return parsed


def percent(entry, key, where, upper):
    value = entry.get(key)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        c.die(c.EXIT_INPUT, f"{where}.{key}: 퍼센트 숫자 또는 null이어야 한다(예: 4.2)")
    if value < 0 or (upper is not None and value > upper):
        c.die(c.EXIT_INPUT, f"{where}.{key}: 범위를 벗어난 값: {value}")
    return float(value)


def judge_optional(label, value, threshold):
    """선택 지표 판정. 값이 없으면 미확인, 임계값이 없으면 기록만 한다."""
    if value is None:
        return "미확인", "입력 없음", "임계값 " + (f"{c.fmt_num(threshold)}%" if threshold is not None else "없음")
    if threshold is None:
        return "기록만", f"{c.fmt_num(value)}%", "사용자가 준 임계값 없음(판정하지 않음)"
    verdict = "PASS" if value >= threshold else "BELOW"
    return verdict, f"{c.fmt_num(value)}%", f"사용자 임계값 {c.fmt_num(threshold)}% 이상"


def main():
    c.setup_stdio()
    parser = argparse.ArgumentParser(description="48시간 지표 판정")
    parser.add_argument("plan_dir")
    parser.add_argument("--ctr-threshold", type=float, help="CTR 기준(퍼센트). 기본값은 limits.json의 5")
    parser.add_argument("--viewed-rate-threshold", type=float, help="viewed_rate 임계값(퍼센트). 사용자가 준 값만 넣는다")
    parser.add_argument("--apv-threshold", type=float, help="apv 임계값(퍼센트). 사용자가 준 값만 넣는다")
    args = parser.parse_args()

    plan_dir = c.require_plan_dir(args.plan_dir)
    limits = c.load_limits()
    plan = c.load_json(c.plan_path(plan_dir), "plan.json")
    c.require_phase(plan_dir, "B")
    metrics = c.load_json(os.path.join(plan_dir, "metrics.json"), "metrics.json")
    if not isinstance(metrics, dict) or not metrics:
        c.die(c.EXIT_INPUT, "metrics.json: 플랫폼 이름을 키로 하는 객체여야 한다")
    conf = limits["metrics"]
    ctr_threshold = args.ctr_threshold if args.ctr_threshold is not None else conf["ctr_threshold_percent"]
    min_hours = conf["min_elapsed_hours"]
    primary, lang = plan["keywords"]["primary"], plan["lang"]

    rows, sections, verdicts = [], [], {}
    hold, unconfirmed, renewal_problems = [], [], []
    for name, entry in metrics.items():
        if name not in plan["platforms"]:
            c.die(c.EXIT_INPUT, f"metrics.json: 이 기획안의 플랫폼이 아니다: {name}")
        if not isinstance(entry, dict):
            c.die(c.EXIT_INPUT, f"metrics.json.{name}: 객체여야 한다")
        spec = limits["platforms"][name]
        label = spec["label"]
        published_at = parse_time(entry.get("published_at"), f"{name}.published_at")
        measured_at = parse_time(entry.get("measured_at"), f"{name}.measured_at")
        elapsed = (measured_at - published_at).total_seconds() / 3600
        if elapsed < 0:
            c.die(c.EXIT_INPUT, f"{name}: measured_at이 published_at보다 앞선다")
        ctr = percent(entry, "ctr", name, 100)
        viewed = percent(entry, "viewed_rate", name, 100)
        apv = percent(entry, "apv", name, None)
        thresholds = entry.get("thresholds") or {}
        if not isinstance(thresholds, dict):
            c.die(c.EXIT_INPUT, f"{name}.thresholds: 객체여야 한다")
        viewed_threshold = args.viewed_rate_threshold if args.viewed_rate_threshold is not None else percent(thresholds, "viewed_rate", f"{name}.thresholds", 100)
        apv_threshold = args.apv_threshold if args.apv_threshold is not None else percent(thresholds, "apv", f"{name}.thresholds", None)
        elapsed_text = f"{elapsed:.1f}시간"

        if entry.get("user_confirmed") is not True:
            unconfirmed.append(name)
            verdicts[name] = "사용자 확인 대기"
            rows.append([label, "입력값 확인", "보류", f"user_confirmed={entry.get('user_confirmed')}", "사용자가 읽은 값을 확인한 뒤 true로 기록"])
            continue
        if elapsed < min_hours:
            ready = published_at + dt.timedelta(hours=min_hours)
            hold.append(name)
            verdicts[name] = "보류"
            rows.append([label, "경과 시간", "보류", elapsed_text, f"{min_hours}시간 이상. 재확인 가능 시각: {ready.isoformat(timespec='minutes')}"])
            continue
        rows.append([label, "경과 시간", "PASS", elapsed_text, f"{min_hours}시간 이상"])

        # CTR
        if ctr is None:
            if entry.get("ctr_available") is False:
                ctr_verdict, measured = "지표 없음", "이 플랫폼·화면은 CTR을 제공하지 않음"
            else:
                ctr_verdict, measured = "미확인", "입력 없음"
        else:
            ctr_verdict = "PASS" if ctr >= ctr_threshold else "RENEW"
            measured = f"{c.fmt_num(ctr)}%" + (f" (노출 {entry['impressions']})" if isinstance(entry.get("impressions"), int) else "")
        rows.append([label, "CTR", ctr_verdict, measured, f"{c.fmt_num(ctr_threshold)}% 이상. 미만이면 제목·썸네일 리뉴얼 권고"])
        verdicts[name] = ctr_verdict
        if ctr is not None and 0 < ctr < 1:
            rows.append([label, "CTR 단위", "WARN(경고)", f"{ctr}", "퍼센트 단위인지 사용자에게 확인(0.042가 아니라 4.2)"])

        verdict, measured, criterion = judge_optional("viewed_rate", viewed, viewed_threshold)
        rows.append([label, "viewed_rate(시청 대 스와이프)", verdict, measured, criterion])
        verdict, measured, criterion = judge_optional("apv", apv, apv_threshold)
        rows.append([label, "apv(평균 시청 비율)", verdict, measured, criterion])

        # 리뉴얼 권고
        if ctr_verdict == "RENEW":
            renewal = entry.get("renewal") or {}
            titles = renewal.get("titles") or []
            cover = renewal.get("cover_text") or ""
            need = conf["renewal_title_count"] if spec["title_field"] else 0
            problems = []
            if need and (not isinstance(titles, list) or len([t for t in titles if isinstance(t, str) and t.strip()]) < need):
                problems.append(f"renewal.titles에 대안 제목 {need}개가 있어야 한다")
            if not isinstance(cover, str) or cover.strip() == "":
                problems.append("renewal.cover_text에 새 커버·썸네일 문구가 있어야 한다")
            section = [f"### {label}: 리뉴얼 권고", "",
                       f"게시 {elapsed_text} 시점 CTR {c.fmt_num(ctr)}%로 기준 {c.fmt_num(ctr_threshold)}%에 못 미친다. 제목·썸네일(커버) 리뉴얼을 권고한다. 적용 여부는 사용자가 정하고, 이 스킬은 게시된 값을 바꾸지 않는다."]
            if problems:
                renewal_problems += [f"{name}: {p}" for p in problems]
            else:
                title_rows = []
                current = plan["metadata"][name].get(spec["title_field"], "") if spec["title_field"] else ""
                for i, title in enumerate(titles[:need], 1):
                    notes = []
                    size = c.count_units(title, spec["title_unit"])
                    if size > spec["title_max"]:
                        renewal_problems.append(f"{name}: 대안 제목 {i}이 한도 초과({size}/{spec['title_max']})")
                    if c.normalize_block(title) == c.normalize_block(current):
                        renewal_problems.append(f"{name}: 대안 제목 {i}이 현재 제목과 같다")
                    if not c.keyword_in(title, primary, lang):
                        notes.append("핵심 키워드 없음(경고)")
                    title_rows.append([i, title, f"{size}/{spec['title_max']}", ", ".join(notes)])
                if title_rows:
                    section += ["", c.md_table(["#", "대안 제목", "길이", "비고"], title_rows)]
                section += ["", f"새 커버·썸네일 문구: {cover}"]
            sections.append("\n".join(section))

    counts = {"보류": len(hold), "확인대기": len(unconfirmed), "리뉴얼": sum(1 for v in verdicts.values() if v == "RENEW")}
    if hold or unconfirmed:
        code = c.EXIT_HOLD
    elif renewal_problems:
        code = c.EXIT_FAIL
    else:
        code = c.EXIT_OK

    lines = [
        f"# 48시간 지표 판정 보고서: {plan['slug']}",
        "",
        f"- 작성 시각: {c.now_iso()}",
        f"- CTR 기준: {c.fmt_num(ctr_threshold)}% / 판정 가능 경과 시간: {min_hours}시간 이상",
        "- 값의 출처: 사용자가 준 스튜디오 캡처 또는 텍스트. 입력에 없는 값은 '미확인'이다.",
        "",
        "## 판정",
        "",
        c.md_table(["플랫폼", "지표", "판정", "실측", "기준"], rows),
    ]
    if sections:
        lines += ["", "## 리뉴얼", ""] + ["\n\n".join(sections)]
    lines += ["", "## 결론", ""]
    for name, verdict in verdicts.items():
        lines.append(f"- {limits['platforms'][name]['label']}: {verdict}")
    if renewal_problems:
        lines += ["", "리뉴얼 대안 보완 필요:"] + [f"- {p}" for p in renewal_problems]
    c.write_text(os.path.join(plan_dir, "metrics-report.md"), "\n".join(lines) + "\n")

    print(f"# 지표 판정: {os.path.basename(plan_dir)}")
    print()
    print(c.md_table(["플랫폼", "지표", "판정", "실측", "기준"], rows))
    if renewal_problems:
        print()
        print("리뉴얼 대안 보완 필요(metrics.json의 renewal을 채우고 다시 실행):")
        for problem in renewal_problems:
            print(f"- {problem}")
    if unconfirmed:
        print()
        print("사용자 확인 대기: " + ", ".join(unconfirmed) + " (읽은 값을 사용자에게 되묻고 user_confirmed를 true로 기록)")
    print()
    print(f"보고서: {os.path.join(plan_dir, 'metrics-report.md')}")
    print(f"종료 코드: {code}")
    summary = " ".join(f"{k}={v}" for k, v in counts.items()) + " " + " ".join(f"{k}:{v}" for k, v in verdicts.items())
    c.log_run(plan_dir, "check_metrics", code, summary.strip(),
              {"verdicts": verdicts, "rows": rows, "ctr_threshold": ctr_threshold, "renewal_problems": renewal_problems})
    return code


if __name__ == "__main__":
    sys.exit(main())
