#!/usr/bin/env python3
"""plan.json을 SPEC 5절 기준으로 검증한다. 계산과 판정은 전부 이 스크립트가 한다.

사용:
  validate_plan.py <결과 폴더> [--cps 7] [--wps 3] [--limits <파일>]
  validate_plan.py <결과 폴더> --report        # 구간 A 승인 후, pre-upload-report.md 작성

종료 코드: 0 통과 / 1 FAIL 있음 / 2 입력·형식 오류 / 3 승인 게이트 미충족 / 5 사용자 확인 대기
"""
import argparse
import os
import sys

import common as c

EPS = 1e-6
ROLES = ("hook", "body", "cta")


def is_num(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def is_str(value, nonempty=False):
    return isinstance(value, str) and (not nonempty or value.strip() != "")


def schema_errors(plan, limits):
    """필드 형식 오류를 '위치: 설명' 문자열 목록으로 돌려준다."""
    errors = []
    if not isinstance(plan, dict):
        return ["(최상위): JSON 객체가 아니다"]
    if plan.get("schema_version") != 1:
        errors.append("schema_version: 1이어야 한다")
    for key in ("slug", "topic", "audience"):
        if not is_str(plan.get(key), nonempty=True):
            errors.append(f"{key}: 비어 있지 않은 문자열이어야 한다")
    if plan.get("lang") not in ("ko", "en"):
        errors.append("lang: 'ko' 또는 'en'이어야 한다")
    platforms = plan.get("platforms")
    known = limits["platforms"]
    if not isinstance(platforms, list) or not platforms:
        errors.append("platforms: 비어 있지 않은 배열이어야 한다")
        platforms = []
    else:
        for name in platforms:
            if name not in known:
                errors.append(f"platforms: 알 수 없는 값 '{name}' (쓸 수 있는 값: {', '.join(known)})")
        if len(set(map(str, platforms))) != len(platforms):
            errors.append("platforms: 중복된 값이 있다")
    if not is_num(plan.get("target_length_sec")) or plan.get("target_length_sec", 0) <= 0:
        errors.append("target_length_sec: 0보다 큰 숫자여야 한다")
    keywords = plan.get("keywords")
    if not isinstance(keywords, dict) or not is_str(keywords.get("primary"), nonempty=True):
        errors.append("keywords.primary: 비어 있지 않은 문자열이어야 한다")
    elif not isinstance(keywords.get("secondary", []), list) or not all(is_str(k) for k in keywords.get("secondary", [])):
        errors.append("keywords.secondary: 문자열 배열이어야 한다")

    script = plan.get("script")
    if not isinstance(script, list) or not script:
        errors.append("script: 비어 있지 않은 배열이어야 한다")
    else:
        for i, seg in enumerate(script):
            where = f"script[{i}]"
            if not isinstance(seg, dict):
                errors.append(f"{where}: 객체가 아니다")
                continue
            for key in ("start", "end"):
                if not is_num(seg.get(key)):
                    errors.append(f"{where}.{key}: 숫자가 아니다")
            if seg.get("role") not in ROLES:
                errors.append(f"{where}.role: {', '.join(ROLES)} 중 하나여야 한다")
            if not is_str(seg.get("voice")):
                errors.append(f"{where}.voice: 문자열이어야 한다(대사가 없으면 빈 문자열)")
            if not is_str(seg.get("caption", "")):
                errors.append(f"{where}.caption: 문자열이어야 한다")

    shots = plan.get("shots")
    if not isinstance(shots, list) or not shots:
        errors.append("shots: 비어 있지 않은 배열이어야 한다")
    else:
        for i, shot in enumerate(shots):
            where = f"shots[{i}]"
            if not isinstance(shot, dict):
                errors.append(f"{where}: 객체가 아니다")
                continue
            if not isinstance(shot.get("n"), int) or isinstance(shot.get("n"), bool):
                errors.append(f"{where}.n: 정수가 아니다")
            for key in ("start", "end"):
                if not is_num(shot.get(key)):
                    errors.append(f"{where}.{key}: 숫자가 아니다")
            if not is_str(shot.get("visual"), nonempty=True):
                errors.append(f"{where}.visual: 비어 있지 않은 문자열이어야 한다")
            for key in ("caption", "broll", "transition"):
                if not is_str(shot.get(key, "")):
                    errors.append(f"{where}.{key}: 문자열이어야 한다")

    metadata = plan.get("metadata")
    if not isinstance(metadata, dict):
        errors.append("metadata: 객체여야 한다")
    else:
        for name in platforms:
            if name not in known:
                continue
            spec = known[name]
            where = f"metadata.{name}"
            entry = metadata.get(name)
            if not isinstance(entry, dict):
                errors.append(f"{where}: 객체가 없다")
                continue
            if spec["title_field"]:
                if not is_str(entry.get(spec["title_field"]), nonempty=True):
                    errors.append(f"{where}.{spec['title_field']}: 비어 있지 않은 문자열이어야 한다")
                candidates = entry.get("title_candidates")
                if not isinstance(candidates, list) or not all(is_str(t, nonempty=True) for t in candidates):
                    errors.append(f"{where}.title_candidates: 문자열 배열이어야 한다")
            if not is_str(entry.get(spec["body_field"]), nonempty=True):
                errors.append(f"{where}.{spec['body_field']}: 비어 있지 않은 문자열이어야 한다")
            tags = entry.get("hashtags")
            if not isinstance(tags, list) or not all(is_str(t) for t in tags):
                errors.append(f"{where}.hashtags: 문자열 배열이어야 한다")
            if not is_str(entry.get("cover_text"), nonempty=True):
                errors.append(f"{where}.cover_text: 비어 있지 않은 문자열이어야 한다")

    for key in ("claims", "sources"):
        if not isinstance(plan.get(key, []), list):
            errors.append(f"{key}: 배열이어야 한다")
    for i, claim in enumerate(plan.get("claims", []) if isinstance(plan.get("claims", []), list) else []):
        where = f"claims[{i}]"
        if not isinstance(claim, dict) or not is_str(claim.get("text"), nonempty=True):
            errors.append(f"{where}.text: 비어 있지 않은 문자열이어야 한다")
            continue
        if claim.get("status") not in ("확인", "미확인"):
            errors.append(f"{where}.status: '확인' 또는 '미확인'이어야 한다")
        if claim.get("source_url") is not None and not is_str(claim.get("source_url"), nonempty=True):
            errors.append(f"{where}.source_url: URL 문자열 또는 null이어야 한다")
    for i, source in enumerate(plan.get("sources", []) if isinstance(plan.get("sources", []), list) else []):
        where = f"sources[{i}]"
        if not isinstance(source, dict):
            errors.append(f"{where}: 객체가 아니다")
            continue
        for key in ("url", "title", "checked", "used_for"):
            if not is_str(source.get(key), nonempty=True):
                errors.append(f"{where}.{key}: 비어 있지 않은 문자열이어야 한다")
    return errors


def check(checks, cid, item, result, measured="", criterion="", fix=""):
    checks.append({"id": cid, "item": item, "result": result, "measured": measured, "criterion": criterion, "fix": fix})


def status_note(spec, key):
    status = spec.get("status", {}).get(key, "")
    if status.startswith("secondary"):
        return " (2차 자료 기준)"
    return ""


def run_checks(plan, limits, rates):
    checks = []
    lang = plan["lang"]
    target = plan["target_length_sec"]
    script = plan["script"]
    primary = plan["keywords"]["primary"]
    rate = rates[lang]
    speech = limits["speech"][lang]

    # T1 구간 연속성
    problems = []
    if abs(script[0]["start"]) > EPS:
        problems.append(f"첫 구간이 {c.fmt_sec(script[0]['start'])}초에서 시작")
    for i, seg in enumerate(script):
        if seg["end"] - seg["start"] <= EPS:
            problems.append(f"구간 #{i + 1}의 끝이 시작보다 크지 않음")
        if i > 0:
            gap = seg["start"] - script[i - 1]["end"]
            if gap > EPS:
                problems.append(f"구간 #{i}과 #{i + 1} 사이 {c.fmt_sec(gap)}초 비어 있음")
            elif gap < -EPS:
                problems.append(f"구간 #{i}과 #{i + 1}이 {c.fmt_sec(-gap)}초 겹침")
    check(checks, "T1", "대본 구간 연속성", "FAIL" if problems else "PASS",
          "; ".join(problems) if problems else f"구간 {len(script)}개, 빈틈·겹침 없음",
          "0초에서 시작하고 구간이 겹치거나 비지 않음",
          "각 구간의 start를 앞 구간의 end와 같게 맞춘다")

    # T2 구간 합계
    total = sum(seg["end"] - seg["start"] for seg in script)
    last_end = script[-1]["end"]
    ok = abs(total - target) <= EPS and abs(last_end - target) <= EPS
    check(checks, "T2", "대본 구간 합계", "PASS" if ok else "FAIL",
          f"합계 {c.fmt_sec(total)}초, 마지막 구간 끝 {c.fmt_sec(last_end)}초",
          f"목표 길이 {c.fmt_sec(target)}초와 같음",
          "구간 초를 조정하거나 target_length_sec를 사용자와 다시 정한다")

    # T3 말하기 속도
    over = []
    worst = None
    for i, seg in enumerate(script):
        duration = seg["end"] - seg["start"]
        if duration <= EPS:
            continue
        count = c.speech_count(seg["voice"], lang)
        allowed = rate * duration
        ratio = count / allowed if allowed else 0
        if worst is None or ratio > worst[0]:
            worst = (ratio, i, count, duration, allowed)
        if count > allowed + EPS:
            over.append(f"#{i + 1} {count}/{c.fmt_sec(duration)}초(상한 {c.fmt_num(round(allowed, 1))})")
    unit = "자" if lang == "ko" else "단어"
    if over:
        measured = "초과 구간: " + ", ".join(over)
    elif worst:
        measured = f"가장 빠른 구간 #{worst[1] + 1}: {worst[2]}{unit}/{c.fmt_sec(worst[3])}초(상한 {c.fmt_num(round(worst[4], 1))})"
    else:
        measured = "측정할 구간 없음"
    check(checks, "T3", "말하기 속도", "FAIL" if over else "PASS", measured,
          f"구간마다 {speech['label']} {c.fmt_num(rate)} 이하",
          "초과 구간의 대사를 줄이거나 구간을 늘린다. 화자가 더 빠르면 사용자에게 속도를 받아 --cps/--wps로 조정한다")

    # T4 훅·CTA 구간
    has_hook = script[0]["role"] == "hook"
    has_cta = any(seg["role"] == "cta" for seg in script)
    missing = [name for name, present in (("첫 구간 hook", has_hook), ("cta 구간", has_cta)) if not present]
    check(checks, "T4", "훅·CTA 구간", "FAIL" if missing else "PASS",
          "없음: " + ", ".join(missing) if missing else "첫 구간 hook, cta 구간 있음",
          "첫 구간 role이 hook이고 cta 구간이 1개 이상",
          "script의 role 값을 고친다")

    # K1 핵심 키워드 조기 언급 (SPEC 5절 1번)
    window = limits["keyword_window_sec"]
    hit = None
    for i, seg in enumerate(script):
        if seg["start"] < window - EPS and c.keyword_in(seg["voice"], primary, lang):
            hit = i
            break
    check(checks, "K1", "핵심 키워드 조기 언급", "PASS" if hit is not None else "FAIL",
          f"구간 #{hit + 1}({c.fmt_sec(script[hit]['start'])}–{c.fmt_sec(script[hit]['end'])}초) 대사에 '{primary}'" if hit is not None
          else f"시작 {window}초 안 구간 대사에 '{primary}' 없음",
          f"시작 초가 {window}초보다 앞선 구간의 대사에 핵심 키워드 포함",
          "해당 구간의 voice에 핵심 키워드를 그대로 넣는다")

    # K2 훅 구간 키워드 (30초 이하 영상만, 경고)
    hook_window = limits["hook_window_sec"]
    if target <= window + EPS:
        in_hook = any(seg["start"] < hook_window - EPS and c.keyword_in(seg["voice"], primary, lang) for seg in script)
        check(checks, "K2", "훅 구간 키워드", "PASS" if in_hook else "WARN",
              f"0–{hook_window}초 구간 대사에 '{primary}' " + ("있음" if in_hook else "없음"),
              f"{window}초 이하 영상은 0–{hook_window}초 구간에도 핵심 키워드 포함(경고 항목)",
              "훅 대사에 핵심 키워드를 넣을지 사용자와 정한다")
    else:
        check(checks, "K2", "훅 구간 키워드", "NA", f"목표 길이 {c.fmt_sec(target)}초", f"{window}초 이하 영상에만 적용")

    # 플랫폼별 검사
    for name in plan["platforms"]:
        spec = limits["platforms"][name]
        entry = plan["metadata"][name]
        label = spec["label"]
        body = entry[spec["body_field"]]
        tags = entry["hashtags"]
        final_text = c.compose_body(body, tags)

        # D1 첫 2줄 (SPEC 5절 2번)
        lines = c.nfc(body).split("\n")
        first_two = "\n".join(lines[:2])
        line1_ok = lines[0].strip() != ""
        kw_ok = c.keyword_in(first_two, primary, lang)
        check(checks, f"D1.{name}", f"{label} 첫 2줄 핵심 요약", "PASS" if line1_ok and kw_ok else "FAIL",
              f"첫 2줄: {c.preview(first_two, 50)} / 키워드 " + ("있음" if kw_ok else "없음"),
              "첫 줄이 비어 있지 않고 첫 2줄에 핵심 키워드 포함",
              f"{spec['body_field']}의 첫 2줄을 핵심 키워드가 들어간 요약으로 고친다")

        # L1 제목
        title_tags = []
        if spec["title_field"]:
            title = entry[spec["title_field"]]
            candidates = entry["title_candidates"]
            unit = spec["title_unit"]
            lengths = [(c.count_units(t, unit), t) for t in [title] + [t for t in candidates if t != title]]
            longest = max(lengths)
            problems = []
            if longest[0] > spec["title_max"]:
                problems.append(f"한도 초과 {longest[0] - spec['title_max']}{c.UNIT_LABEL[unit]}")
            if len(candidates) < spec["title_candidates_min"]:
                problems.append(f"제목 후보 {len(candidates)}개")
            if title not in candidates:
                problems.append("title이 title_candidates에 없음")
            check(checks, f"L1.{name}", f"{label} 제목 길이·후보", "FAIL" if problems else "PASS",
                  f"선택 제목 {c.count_units(title, unit)}, 가장 긴 후보 {longest[0]}, 후보 {len(candidates)}개"
                  + ("; " + ", ".join(problems) if problems else ""),
                  f"{spec['title_max']}{c.UNIT_LABEL[unit]} 이하, 후보 {spec['title_candidates_min']}개 이상, title은 후보 중 하나",
                  "초과한 제목을 줄이고 후보를 채운다")
            title_tags = c.extract_hashtags(title)

        # L2 본문 + 해시태그 길이
        unit = spec["body_unit"]
        size = c.count_units(final_text, unit)
        check(checks, f"L2.{name}", f"{label} {spec['body_field']} 길이", "PASS" if size <= spec["body_max"] else "FAIL",
              f"{size}{c.UNIT_LABEL[unit]} (본문+빈 줄+해시태그)"
              + (f", 초과 {size - spec['body_max']}" if size > spec["body_max"] else ""),
              f"{spec['body_max']}{c.UNIT_LABEL[unit]} 이하",
              f"{spec['body_field']} 본문을 줄인다")

        # L3 해시태그 개수
        count = len(tags) + len(title_tags)
        hard = spec["hashtags_max"]
        soft = spec["hashtags_recommended_max"]
        if hard is not None and count > hard:
            result = "FAIL"
        elif soft is not None and count > soft:
            result = "WARN"
        else:
            result = "PASS"
        criterion = []
        if hard is not None:
            criterion.append(f"한도 {hard}개 이하" + status_note(spec, "hashtags_max"))
        if soft is not None:
            criterion.append(f"{soft}개 초과 시 경고" + status_note(spec, "hashtags_recommended_max"))
        check(checks, f"L3.{name}", f"{label} 해시태그 개수", result,
              f"{count}개" + (f"(제목 안 {len(title_tags)}개 포함)" if title_tags else ""),
              ", ".join(criterion) if criterion else "문서화된 한도 없음",
              "해시태그를 줄인다. 경고는 사용자가 유지 여부를 정한다")

        # L4 해시태그 형식
        problems = []
        bad = [t for t in tags if not c.HASHTAG_ITEM_RE.match(c.nfc(t))]
        if bad:
            problems.append("형식 오류: " + ", ".join(bad))
        folded = [c.nfc(t).casefold() for t in tags]
        dupes = sorted({t for t in folded if folded.count(t) > 1})
        if dupes:
            problems.append("중복: " + ", ".join(dupes))
        inline = c.extract_hashtags(body)
        if inline:
            problems.append("본문 안 해시태그: " + ", ".join(inline))
        check(checks, f"L4.{name}", f"{label} 해시태그 형식", "FAIL" if problems else "PASS",
              "; ".join(problems) if problems else f"{len(tags)}개 모두 '#단어' 형식, 중복 없음",
              "'#'로 시작하고 공백이 없으며 중복이 없고, 해시태그는 hashtags 배열에만 둠",
              "본문 안의 해시태그를 hashtags 배열로 옮기고 형식을 고친다")

        # L5 영상 길이
        check(checks, f"L5.{name}", f"{label} 영상 길이", "PASS" if target <= spec["video_max_sec"] + EPS else "FAIL",
              f"목표 {c.fmt_sec(target)}초",
              f"{spec['video_max_sec']}초 이하" + status_note(spec, "video_max_sec"),
              "목표 길이를 줄이거나 이 플랫폼을 platforms에서 뺀다(사용자와 정한다)")

        # L6 금지 문자·멘션
        problems = []
        texts = [final_text] + ([entry[spec["title_field"]]] + entry["title_candidates"] if spec["title_field"] else [])
        for ch in spec["forbidden_chars"]:
            if any(ch in t for t in texts):
                problems.append(f"'{ch}' 포함")
        mentions = c.MENTION_RE.findall(final_text)
        if spec["mentions_max"] is not None and len(mentions) > spec["mentions_max"]:
            problems.append(f"멘션 {len(mentions)}개")
        criterion = []
        if spec["forbidden_chars"]:
            criterion.append("제목·본문에 " + " ".join(spec["forbidden_chars"]) + " 없음")
        if spec["mentions_max"] is not None:
            criterion.append(f"멘션 {spec['mentions_max']}개 이하")
        if criterion:
            check(checks, f"L6.{name}", f"{label} 금지 문자·멘션", "FAIL" if problems else "PASS",
                  "; ".join(problems) if problems else f"문제 없음(멘션 {len(mentions)}개)",
                  ", ".join(criterion), "해당 문자나 멘션을 뺀다")

    # TS1 타임스탬프 (SPEC 5절 3번)
    chap = limits["chapters"]
    applies = target >= chap["apply_min_length_sec"] - EPS and chap["apply_platform"] in plan["platforms"]
    if applies:
        spec = limits["platforms"][chap["apply_platform"]]
        stamps = c.parse_timestamps(plan["metadata"][chap["apply_platform"]][spec["body_field"]])
        starts = {round(seg["start"], 3) for seg in script}
        problems = []
        if len(stamps) < chap["min_count"]:
            problems.append(f"타임스탬프 {len(stamps)}개")
        if stamps and stamps[0] != 0:
            problems.append("첫 타임스탬프가 0:00이 아님")
        if any(b <= a for a, b in zip(stamps, stamps[1:])):
            problems.append("오름차순이 아님")
        short = [f"{a}→{b}초" for a, b in zip(stamps, stamps[1:]) if 0 < b - a < chap["min_gap_sec"]]
        if short:
            problems.append(f"간격 {chap['min_gap_sec']}초 미만: " + ", ".join(short))
        off = [str(s) for s in stamps if round(float(s), 3) not in starts]
        if off:
            problems.append("대본 구간 시작과 다른 시각: " + ", ".join(off) + "초")
        beyond = [str(s) for s in stamps if s >= target]
        if beyond:
            problems.append("영상 길이를 넘는 시각: " + ", ".join(beyond) + "초")
        check(checks, "TS1", "설명란 타임스탬프", "FAIL" if problems else "PASS",
              f"{len(stamps)}개: " + ", ".join(f"{s // 60}:{s % 60:02d}" for s in stamps)
              + ("; " + "; ".join(problems) if problems else ""),
              f"{chap['min_count']}개 이상, 0:00 시작, 오름차순, 간격 {chap['min_gap_sec']}초 이상, 대본 구간 시작 초와 일치",
              "YouTube description에 줄 맨 앞 'M:SS 제목' 형식으로 대본 구간 시작 초에 맞춰 적는다")
    else:
        reason = (f"목표 길이 {c.fmt_sec(target)}초" if chap["apply_platform"] in plan["platforms"] else "YouTube가 대상이 아님")
        check(checks, "TS1", "설명란 타임스탬프", "NA", reason,
              f"목표 길이 {chap['apply_min_length_sec']}초 이상이고 YouTube가 대상일 때만 적용")

    # SH1 샷 범위
    problems = []
    for i, shot in enumerate(plan["shots"]):
        if shot["end"] - shot["start"] <= EPS or shot["start"] < -EPS or shot["end"] > target + EPS:
            problems.append(f"샷 #{shot['n']}({c.fmt_sec(shot['start'])}–{c.fmt_sec(shot['end'])}초)")
    numbers = [shot["n"] for shot in plan["shots"]]
    if numbers != list(range(1, len(numbers) + 1)):
        problems.append("샷 번호가 1부터 순서대로가 아님")
    check(checks, "SH1", "샷 리스트 범위", "FAIL" if problems else "PASS",
          "; ".join(problems) if problems else f"샷 {len(numbers)}개 모두 0–{c.fmt_sec(target)}초 안",
          "샷마다 시작<끝이고 영상 길이 안, 번호는 1부터 순서대로",
          "shots의 start/end/n을 고친다")

    # C1 수치·주장 출처
    sources = {s["url"] for s in plan.get("sources", [])}
    claims = plan.get("claims", [])
    problems = []
    for i, claim in enumerate(claims):
        if claim["status"] == "확인" and (not claim.get("source_url") or claim["source_url"] not in sources):
            problems.append(f"claims[{i}]: '확인'인데 sources에 있는 source_url이 없음")
        if claim["status"] == "미확인" and claim.get("source_url"):
            problems.append(f"claims[{i}]: '미확인'인데 source_url이 있음")
    confirmed = sum(1 for claim in claims if claim["status"] == "확인")
    check(checks, "C1", "수치·주장 출처", "FAIL" if problems else "PASS",
          "; ".join(problems) if problems else f"확인 {confirmed}건, 미확인 {len(claims) - confirmed}건, 출처 {len(sources)}건",
          "'확인' 주장은 sources에 있는 URL을 가리키고, 확인하지 못한 값은 '미확인'으로 둠",
          "출처를 sources에 추가하거나 status를 '미확인'으로 바꾼다")
    return checks


def print_result(plan_dir, plan_hash, checks, counts, rates, lang):
    print(f"# 자동 검증 결과: {os.path.basename(plan_dir)}")
    print()
    print(f"- plan.json sha256: `{plan_hash}`")
    print(f"- 언어: {lang} / 말하기 속도 상한: {c.fmt_num(rates[lang])}")
    print(f"- 요약: {c.summary_text(counts)}")
    print()
    print(c.checks_table(checks))
    failures = [chk for chk in checks if chk["result"] == "FAIL"]
    if failures:
        print()
        print("## 고칠 것")
        for chk in failures:
            print(f"- {chk['id']} {chk['item']}: {chk['fix']}")


def write_report(plan_dir, plan, plan_hash, checks, counts, state):
    checklist = c.load_json(c.CHECKLIST_PATH, "체크리스트 설정")
    confirmed = c.confirmations(state, plan_hash)
    rows, pending = [], []
    for item in checklist["manual_items"]:
        record = confirmed.get(item["id"])
        if record:
            rows.append([item["id"], item["item"], "확인", record["at"], record["quote"]])
        else:
            pending.append(item["id"])
            rows.append([item["id"], item["item"], "대기", "", item["how"]])
    lines = [
        f"# 업로드 전 검수 보고서: {plan['slug']}",
        "",
        f"- 작성 시각: {c.now_iso()}",
        f"- plan.json sha256: `{plan_hash}`",
        f"- 스크립트 판정 요약: {c.summary_text(counts)}",
        f"- 사용자 확인: {len(rows) - len(pending)}/{len(rows)}건",
        "",
        "## 스크립트 판정 항목",
        "",
        c.checks_table(checks),
        "",
        "## 사용자 확인 항목",
        "",
        c.md_table(["ID", "항목", "상태", "확인 시각", "사용자 발화 또는 확인 방법"], rows),
        "",
        "## 결론",
        "",
    ]
    if counts["FAIL"]:
        lines.append(f"FAIL {counts['FAIL']}건이 남아 있어 업로드 전 검수를 통과하지 못했다.")
    elif pending:
        lines.append("스크립트 판정은 통과했다. 사용자 확인 대기: " + ", ".join(pending))
    else:
        lines.append("스크립트 판정과 사용자 확인이 모두 끝났다. 사용자가 게시한 뒤 URL을 알려 주면 구간 B를 승인 기록한다.")
    c.write_text(os.path.join(plan_dir, "pre-upload-report.md"), "\n".join(lines) + "\n")
    return pending


def main():
    c.setup_stdio()
    parser = argparse.ArgumentParser(description="plan.json 자동 검증")
    parser.add_argument("plan_dir")
    parser.add_argument("--cps", type=float, help="ko 말하기 속도 상한(공백 제외 글자/초). 기본값은 limits.json")
    parser.add_argument("--wps", type=float, help="en 말하기 속도 상한(단어/초). 기본값은 limits.json")
    parser.add_argument("--limits", help="다른 한도 파일 경로")
    parser.add_argument("--report", action="store_true", help="업로드 전 검수 보고서(pre-upload-report.md) 작성")
    args = parser.parse_args()

    plan_dir = c.require_plan_dir(args.plan_dir)
    limits = c.load_limits(args.limits)
    plan = c.load_json(c.plan_path(plan_dir), "plan.json")
    plan_hash = c.current_plan_hash(plan_dir)
    rates = {"ko": args.cps or limits["speech"]["ko"]["per_sec"], "en": args.wps or limits["speech"]["en"]["per_sec"]}
    if rates["ko"] <= 0 or rates["en"] <= 0:
        c.die(c.EXIT_INPUT, "--cps, --wps는 0보다 커야 한다")
    script_name = "pre_upload_report" if args.report else "validate_plan"

    state = None
    if args.report:
        state = c.require_phase(plan_dir, "A")

    errors = schema_errors(plan, limits)
    if errors:
        print(f"# 자동 검증 결과: {os.path.basename(plan_dir)}")
        print()
        print(f"plan.json 형식 오류 {len(errors)}건. 형식을 고친 뒤 다시 실행한다(필드 설명: references/plan-schema.md).")
        print()
        for error in errors:
            print(f"- {error}")
        checks = [{"id": "F1", "item": "plan.json 형식", "result": "FAIL", "measured": f"오류 {len(errors)}건", "criterion": "references/plan-schema.md의 형식"}]
        counts = c.summarize(checks)
        c.log_run(plan_dir, script_name, c.EXIT_FAIL, f"형식 오류 {len(errors)}건",
                  {"plan_sha256": plan_hash, "counts": counts, "checks": checks, "schema_errors": errors, "rates": rates})
        return c.EXIT_FAIL

    checks = [{"id": "F1", "item": "plan.json 형식", "result": "PASS", "measured": "오류 0건", "criterion": "references/plan-schema.md의 형식"}]
    checks += run_checks(plan, limits, rates)
    counts = c.summarize(checks)
    code = c.EXIT_FAIL if counts["FAIL"] else c.EXIT_OK
    result = {"plan_sha256": plan_hash, "counts": counts, "checks": checks, "rates": rates,
              "lang": plan["lang"], "limits_version": limits["version"]}

    print_result(plan_dir, plan_hash, checks, counts, rates, plan["lang"])
    if args.report:
        pending = write_report(plan_dir, plan, plan_hash, checks, counts, state)
        result["manual_pending"] = pending
        print()
        print(f"보고서: {os.path.join(plan_dir, 'pre-upload-report.md')}")
        if code == c.EXIT_OK and pending:
            code = c.EXIT_HOLD
            print("사용자 확인 대기: " + ", ".join(pending))
    summary = c.summary_text(counts) + (f" 확인대기={len(result['manual_pending'])}" if args.report else "")
    c.log_run(plan_dir, script_name, code, summary, result)
    print()
    print(f"종료 코드: {code}")
    return code


if __name__ == "__main__":
    sys.exit(main())
