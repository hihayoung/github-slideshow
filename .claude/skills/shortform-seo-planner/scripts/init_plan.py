#!/usr/bin/env python3
"""결과 폴더와 plan.json 뼈대, state.json을 만든다.

사용: init_plan.py <작업 폴더> --slug <slug> --lang ko|en --platforms a,b,c --length <초> [--date YYYY-MM-DD]
"""
import argparse
import datetime as dt
import os
import re
import sys

import common as c


def skeleton(args, platforms, limits):
    metadata = {}
    for name in platforms:
        spec = limits["platforms"][name]
        entry = {}
        if spec["title_field"]:
            entry[spec["title_field"]] = ""
            entry["title_candidates"] = []
        entry[spec["body_field"]] = ""
        entry["hashtags"] = []
        entry["cover_text"] = ""
        metadata[name] = entry
    return {
        "schema_version": 1,
        "slug": args.slug,
        "created": args.date,
        "lang": args.lang,
        "topic": "",
        "audience": "",
        "platforms": platforms,
        "target_length_sec": args.length,
        "keywords": {"primary": "", "secondary": []},
        "script": [
            {"start": 0, "end": 3, "role": "hook", "voice": "", "caption": ""},
            {"start": 3, "end": args.length, "role": "cta", "voice": "", "caption": ""},
        ],
        "shots": [
            {"n": 1, "start": 0, "end": 3, "visual": "", "caption": "", "broll": "", "transition": ""}
        ],
        "metadata": metadata,
        "claims": [],
        "sources": [],
    }


def main():
    c.setup_stdio()
    parser = argparse.ArgumentParser(description="결과 폴더와 plan.json 뼈대를 만든다.")
    parser.add_argument("workdir", help="스킬을 호출한 프로젝트의 작업 폴더")
    parser.add_argument("--slug", required=True, help="영문 소문자·숫자·하이픈")
    parser.add_argument("--lang", required=True, choices=["ko", "en"], help="대본·메타데이터 언어")
    parser.add_argument("--platforms", required=True, help="쉼표로 구분: youtube_shorts,instagram_reels,tiktok")
    parser.add_argument("--length", required=True, type=float, help="목표 길이(초)")
    parser.add_argument("--date", default=dt.date.today().isoformat(), help="폴더 이름에 쓸 날짜")
    args = parser.parse_args()

    limits = c.load_limits()
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,59}", args.slug):
        c.die(c.EXIT_INPUT, "slug는 영문 소문자·숫자·하이픈만, 60자 이내로 쓴다")
    try:
        dt.date.fromisoformat(args.date)
    except ValueError:
        c.die(c.EXIT_INPUT, "--date는 YYYY-MM-DD 형식으로 쓴다")
    platforms = [p.strip() for p in args.platforms.split(",") if p.strip()]
    unknown = [p for p in platforms if p not in limits["platforms"]]
    if not platforms or unknown or len(set(platforms)) != len(platforms):
        c.die(c.EXIT_INPUT, f"플랫폼 값 오류: {args.platforms}. 쓸 수 있는 값: {', '.join(limits['platforms'])}")
    if args.length <= 3:
        c.die(c.EXIT_INPUT, "--length는 3초보다 길어야 한다")
    if args.length.is_integer():
        args.length = int(args.length)
    if not os.path.isdir(args.workdir):
        c.die(c.EXIT_INPUT, f"작업 폴더가 없다: {args.workdir}")

    plan_dir = os.path.join(os.path.abspath(args.workdir), "shorts-plans", f"{args.date}-{args.slug}")
    if os.path.exists(plan_dir):
        c.die(c.EXIT_INPUT, f"이미 있는 폴더다: {plan_dir} (이어서 하려면 state.py show 로 구간을 확인한다)")
    os.makedirs(plan_dir)
    c.save_json(c.plan_path(plan_dir), skeleton(args, platforms, limits))
    c.save_state(plan_dir, {
        "schema_version": 1,
        "slug": args.slug,
        "created_at": c.now_iso(),
        "skill_version": c.SKILL_VERSION,
        "approvals": [],
        "confirmations": [],
    })
    c.log_run(plan_dir, "init_plan", c.EXIT_OK, f"폴더 생성 lang={args.lang} platforms={','.join(platforms)} length={c.fmt_num(args.length)}")
    print(f"PLAN_DIR={plan_dir}")
    print("생성: plan.json(뼈대), state.json, logs/run-log.jsonl")
    return c.EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
