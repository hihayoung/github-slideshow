#!/usr/bin/env python3
"""plan.json에서 사람이 읽는 plan.md와 sources.md를 만든다. 같은 입력이면 같은 출력이 나온다.

사용: render_plan.py <결과 폴더>
종료 코드: 0 생성 / 1 검증 미통과 상태라 생성하지 않음 / 2 입력 오류
"""
import argparse
import os
import sys

import common as c


def render(plan, limits, plan_hash, validation):
    lang = plan["lang"]
    primary = plan["keywords"]["primary"]
    target = plan["target_length_sec"]
    chap = limits["chapters"]
    out = []
    add = out.append

    add(f"# 숏폼 기획안: {plan['topic']}")
    add("")
    add("이 파일은 plan.json에서 스크립트로 만든 것이다. 고칠 때는 plan.json을 고치고 다시 만든다.")
    add("")
    add("## 1. 개요")
    add("")
    add(c.md_table(["항목", "값"], [
        ["주제", plan["topic"]],
        ["타깃 시청자", plan["audience"]],
        ["언어", "한국어(ko)" if lang == "ko" else "영어(en)"],
        ["플랫폼", ", ".join(limits["platforms"][p]["label"] for p in plan["platforms"])],
        ["목표 길이", f"{c.fmt_sec(target)}초"],
        ["핵심 키워드", primary],
        ["보조 키워드", ", ".join(plan["keywords"].get("secondary", [])) or "없음"],
        ["plan.json sha256", f"`{plan_hash}`"],
        ["자동 검증", validation],
    ]))
    add("")
    add("## 2. 훅 + 초 단위 대본")
    add("")
    unit = "글자(공백 제외)" if lang == "ko" else "단어"
    rows = []
    for i, seg in enumerate(plan["script"], 1):
        duration = seg["end"] - seg["start"]
        rows.append([i, f"{c.fmt_sec(seg['start'])}–{c.fmt_sec(seg['end'])}", c.fmt_sec(duration), seg["role"],
                     seg["voice"], seg.get("caption", ""), c.speech_count(seg["voice"], lang)])
    add(c.md_table(["#", "구간(초)", "길이", "역할", "대사·내레이션", "화면 자막", unit], rows))
    add("")
    add("## 3. 촬영·편집 샷 리스트")
    add("")
    rows = [[s["n"], f"{c.fmt_sec(s['start'])}–{c.fmt_sec(s['end'])}", s["visual"], s.get("caption", ""),
             s.get("broll", ""), s.get("transition", "")] for s in plan["shots"]]
    add(c.md_table(["샷", "구간(초)", "화면 구성", "자막", "B롤", "전환"], rows))
    add("")
    add("## 4. 플랫폼별 SEO 메타데이터")
    for name in plan["platforms"]:
        spec = limits["platforms"][name]
        entry = plan["metadata"][name]
        final_text = c.compose_body(entry[spec["body_field"]], entry["hashtags"])
        add("")
        add(f"### {spec['label']}")
        add("")
        rows = []
        if spec["title_field"]:
            title = entry[spec["title_field"]]
            rows.append(["선택 제목", title, f"{c.count_units(title, spec['title_unit'])}/{spec['title_max']}{c.UNIT_LABEL[spec['title_unit']]}"])
            for i, cand in enumerate(entry["title_candidates"], 1):
                mark = " (선택)" if cand == title else ""
                rows.append([f"제목 후보 {i}{mark}", cand, f"{c.count_units(cand, spec['title_unit'])}/{spec['title_max']}"])
        rows.append([f"{spec['body_field']} 길이", "(아래 최종 텍스트)", f"{c.count_units(final_text, spec['body_unit'])}/{spec['body_max']}{c.UNIT_LABEL[spec['body_unit']]}"])
        hard = spec["hashtags_max"]
        rows.append(["해시태그", " ".join(entry["hashtags"]) or "없음", f"{len(entry['hashtags'])}개" + (f"/{hard}" if hard is not None else "")])
        rows.append(["커버·썸네일 문구", entry["cover_text"], ""])
        add(c.md_table(["항목", "값", "실측/한도"], rows))
        add("")
        add(f"붙여넣을 최종 텍스트({spec['body_field']}):")
        add("")
        add("```text")
        add(final_text)
        add("```")
    add("")
    add("## 5. 업로드 전후 SEO 체크리스트")
    add("")
    window = limits["keyword_window_sec"]
    ts_note = (f"목표 길이 {chap['apply_min_length_sec']}초 이상이고 YouTube가 대상일 때 적용"
               f" → 이 기획안은 {'적용' if target >= chap['apply_min_length_sec'] and chap['apply_platform'] in plan['platforms'] else '해당 없음'}")
    metric = limits["metrics"]
    add(c.md_table(["#", "시점", "항목", "판정", "통과 기준"], [
        [1, "전", "핵심 키워드 조기 언급", "스크립트(K1, K2)", f"시작 {window}초 안 구간 대사에 '{primary}' 포함. {window}초 이하 영상은 훅 구간에 없으면 경고"],
        [2, "전", "설명란 첫 2줄 핵심 요약", "스크립트(D1) + 사용자(M1)", "첫 줄이 비어 있지 않고 첫 2줄에 핵심 키워드 포함. 요약으로 적절한지는 사용자가 확인"],
        [3, "전", "타임스탬프", "스크립트(TS1)", f"0:00 시작, 오름차순, {chap['min_count']}개 이상, 대본 구간 시작 초와 일치. {ts_note}"],
        [4, "전", "플랫폼 한도", "스크립트(L1–L6) + 사용자(M2)", "제목·본문 길이, 해시태그 개수, 영상 길이가 한도 이내"],
        [5, "전", "대본 시간 정합", "스크립트(T1–T4)", "구간이 겹치거나 비지 않고 합계가 목표 길이와 같으며 말하기 속도 상한 이내"],
        [6, "후", "기획·게시 값 일치", "스크립트(P1–P5)", "게시된 제목·본문·해시태그가 이 기획안과 일치"],
        [7, "후", "48시간 지표", "스크립트(check_metrics)", f"게시 {metric['min_elapsed_hours']}시간 이후 CTR {c.fmt_num(metric['ctr_threshold_percent'])}% 이상. 미만이면 제목·썸네일 리뉴얼 권고. viewed_rate·apv는 사용자가 임계값을 줄 때만 판정"],
    ]))
    add("")
    add("## 6. 수치·주장과 출처")
    add("")
    claims = plan.get("claims", [])
    if claims:
        add(c.md_table(["주장", "상태", "출처"], [[cl["text"], cl["status"], cl.get("source_url") or "미확인"] for cl in claims]))
    else:
        add("기획안에 쓴 외부 수치·주장 없음.")
    add("")
    add("출처 목록은 sources.md에 있다.")
    return "\n".join(out) + "\n"


def render_sources(plan):
    out = [f"# 출처 목록: {plan['slug']}", ""]
    sources = plan.get("sources", [])
    if sources:
        out.append(c.md_table(["#", "제목", "URL", "확인일", "쓰임"],
                              [[i, s["title"], s["url"], s["checked"], s["used_for"]] for i, s in enumerate(sources, 1)]))
    else:
        out.append("기록된 출처 없음. 조회수·검색량·트렌드 같은 값은 기획안에 '미확인'으로만 적는다.")
    return "\n".join(out) + "\n"


def main():
    c.setup_stdio()
    parser = argparse.ArgumentParser(description="plan.md와 sources.md 생성")
    parser.add_argument("plan_dir")
    args = parser.parse_args()

    plan_dir = c.require_plan_dir(args.plan_dir)
    limits = c.load_limits()
    plan = c.load_json(c.plan_path(plan_dir), "plan.json")
    plan_hash = c.current_plan_hash(plan_dir)
    result = c.read_log_result(plan_dir, "validate_plan")
    if not result or result.get("plan_sha256") != plan_hash or result.get("counts", {}).get("FAIL", 1) != 0:
        print("plan.md를 만들지 않았다: 현재 plan.json이 validate_plan.py를 FAIL 0건으로 통과한 기록이 없다.")
        c.log_run(plan_dir, "render_plan", c.EXIT_FAIL, "검증 미통과 상태라 생성하지 않음")
        return c.EXIT_FAIL
    validation = f"{c.summary_text(result['counts'])} ({result['at']})"
    c.write_text(os.path.join(plan_dir, "plan.md"), render(plan, limits, plan_hash, validation))
    c.write_text(os.path.join(plan_dir, "sources.md"), render_sources(plan))
    c.log_run(plan_dir, "render_plan", c.EXIT_OK, "plan.md, sources.md 생성", {"plan_sha256": plan_hash})
    print(f"생성: {os.path.join(plan_dir, 'plan.md')}")
    print(f"생성: {os.path.join(plan_dir, 'sources.md')}")
    return c.EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
