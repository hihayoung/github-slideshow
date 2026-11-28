#!/usr/bin/env python3
"""게시된 영상의 공개 정보(제목·본문·해시태그)를 published.json에 기록한다.

자동 조회는 5초 타임아웃으로 1회만 시도하고, 실패하면 재시도 없이 붙여넣기 양식으로 전환한다.

사용:
  fetch_published.py <결과 폴더> --platform <이름> --url <영상 URL>
  fetch_published.py <결과 폴더> --platform <이름> --paste <양식 파일> [--url <영상 URL>]

종료 코드: 0 기록 / 2 입력 오류 / 3 승인 게이트 미충족 / 4 조회 실패(붙여넣기로 전환)
"""
import argparse
import html
import json
import os
import re
import sys
import threading
import urllib.parse
import urllib.request

import common as c

TIMEOUT_SEC = 5.0
MAX_BYTES = 3_000_000
USER_AGENT = "Mozilla/5.0 (compatible; shortform-seo-planner/1.0)"
JSON_STRING = r'\s*:\s*"((?:[^"\\]|\\.)*)"'
LOGIN_MARKERS = ("accounts/login", "/login", "consent.", "signin", "challenge")

PASTE_TEMPLATE = """# 게시된 값을 그대로 붙여넣는다. '#'로 시작하는 이 안내 줄 3개는 지워도 된다.
# [title] 아래 한 줄: 게시된 제목(제목이 없는 플랫폼은 비워 둔다)
# [body] 아래: 게시된 설명란·캡션 전체(해시태그 포함)
[title]

[body]

"""


def http_get_once(url, timeout=TIMEOUT_SEC):
    """한 번만 요청한다. 전체 소요 시간이 timeout을 넘으면 실패로 돌려준다."""
    result = {}

    def work():
        try:
            request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept-Language": "en,ko;q=0.8"})
            with urllib.request.urlopen(request, timeout=timeout) as response:
                result["status"] = response.status
                result["final_url"] = response.geturl()
                charset = response.headers.get_content_charset() or "utf-8"
                result["text"] = response.read(MAX_BYTES).decode(charset, errors="replace")
        except Exception as exc:  # 네트워크·HTTP 오류는 종류와 무관하게 조회 실패로 처리한다
            result["error"] = f"{type(exc).__name__}: {exc}"

    thread = threading.Thread(target=work, daemon=True)
    thread.start()
    thread.join(timeout)
    if thread.is_alive():
        return {"error": f"timeout: {c.fmt_num(timeout)}초 안에 응답이 끝나지 않음"}
    return result


def _json_string(raw):
    try:
        return json.loads('"' + raw + '"')
    except json.JSONDecodeError:
        return None


def _meta(page, prop):
    name = re.escape(prop)
    for pattern in (
        r'<meta[^>]+(?:property|name)=["\']%s["\'][^>]*?\scontent=(["\'])(.*?)\1' % name,
        r'<meta[^>]+content=(["\'])(.*?)\1[^>]*?\s(?:property|name)=["\']%s["\']' % name,
    ):
        match = re.search(pattern, page, re.I | re.S)
        if match:
            return html.unescape(match.group(2))
    return None


def extract_youtube(page):
    found = re.search(r'"videoDetails"\s*:', page)
    start = found.start() if found else -1
    if start < 0:
        return None, "페이지에 videoDetails가 없음"
    chunk = page[start:start + 200_000]
    title = re.search(r'"title"' + JSON_STRING, chunk)
    body = re.search(r'"shortDescription"' + JSON_STRING, chunk)
    if not title or not body:
        return None, "videoDetails에서 title 또는 shortDescription을 찾지 못함"
    title_text, body_text = _json_string(title.group(1)), _json_string(body.group(1))
    if title_text is None or body_text is None:
        return None, "title 또는 shortDescription 문자열을 해석하지 못함"
    return {"title": title_text, "body": body_text, "extractor": "youtube.videoDetails"}, ""


def extract_tiktok(page):
    start = page.find("__UNIVERSAL_DATA_FOR_REHYDRATION__")
    if start < 0:
        return None, "페이지에 영상 데이터 블록이 없음"
    match = re.search(r'"desc"' + JSON_STRING, page[start:])
    if not match:
        return None, "영상 데이터에서 desc를 찾지 못함"
    body = _json_string(match.group(1))
    if body is None or body.strip() == "":
        return None, "desc가 비어 있거나 해석하지 못함"
    return {"title": "", "body": body, "extractor": "tiktok.desc"}, ""


def extract_instagram(page):
    description = _meta(page, "og:description")
    if not description:
        return None, "og:description이 없음(로그인 벽일 수 있음)"
    match = re.search(r':\s*["“](.*)["”]\.?\s*$', description, re.S)
    if not match or match.group(1).strip() == "":
        return None, "og:description에서 캡션을 찾지 못함"
    return {"title": "", "body": match.group(1), "extractor": "instagram.og", "partial_possible": True}, ""


EXTRACTORS = {"youtube_shorts": extract_youtube, "tiktok": extract_tiktok, "instagram_reels": extract_instagram}


def check_url(url, spec):
    parsed = urllib.parse.urlparse(url)
    host = (parsed.hostname or "").lower()
    extra = [h.strip().lower() for h in os.environ.get("SSP_ALLOW_HOSTS", "").split(",") if h.strip()]
    if host in extra:
        return
    if parsed.scheme != "https":
        c.die(c.EXIT_INPUT, f"https URL이 아니다: {url}")
    if host not in spec["hosts"]:
        c.die(c.EXIT_INPUT, f"{spec['label']} 주소가 아니다: {host} (허용: {', '.join(spec['hosts'])})")


def parse_paste(path):
    if not os.path.isfile(path):
        c.die(c.EXIT_INPUT, f"붙여넣기 파일이 없다: {path}")
    with open(path, encoding="utf-8") as handle:
        lines = [line.rstrip("\n").rstrip("\r") for line in handle]
    sections, current = {}, None
    for line in lines:
        marker = line.strip().lower()
        if marker in ("[title]", "[body]"):
            current = marker.strip("[]")
            sections[current] = []
        elif current is None:
            if line.strip() and not line.lstrip().startswith("#"):
                c.die(c.EXIT_INPUT, "붙여넣기 파일은 [title] 줄과 [body] 줄로 구획한다")
        else:
            sections[current].append(line)
    if "body" not in sections:
        c.die(c.EXIT_INPUT, "붙여넣기 파일에 [body] 구획이 없다")
    title = " ".join(part.strip() for part in sections.get("title", []) if part.strip())
    body = "\n".join(sections["body"]).strip("\n")
    return title, body


def fail_to_paste(plan_dir, platform, url, reason):
    template = os.path.join(plan_dir, f"paste-{platform}.txt")
    if not os.path.exists(template):
        c.write_text(template, PASTE_TEMPLATE)
    print(f"자동 조회 실패: {reason}")
    print("재시도하지 않는다. 붙여넣기로 전환한다:")
    print(f"1. 사용자에게 게시된 제목과 설명란·캡션 전체를 받아 {template} 에 그대로 적는다.")
    print(f"2. fetch_published.py <결과 폴더> --platform {platform} --paste {template}" + (f" --url {url}" if url else ""))
    c.log_run(plan_dir, "fetch_published", c.EXIT_FETCH, f"{platform} 조회 실패: {reason}",
              {"platform": platform, "url": url, "attempts": 1, "timeout_sec": TIMEOUT_SEC, "reason": reason})
    return c.EXIT_FETCH


def main():
    c.setup_stdio()
    parser = argparse.ArgumentParser(description="게시된 공개 정보 기록")
    parser.add_argument("plan_dir")
    parser.add_argument("--platform", required=True)
    parser.add_argument("--url", help="게시된 영상 URL")
    parser.add_argument("--paste", help="붙여넣기 양식 파일")
    args = parser.parse_args()

    plan_dir = c.require_plan_dir(args.plan_dir)
    limits = c.load_limits()
    plan = c.load_json(c.plan_path(plan_dir), "plan.json")
    if args.platform not in limits["platforms"] or args.platform not in plan.get("platforms", []):
        c.die(c.EXIT_INPUT, f"이 기획안의 플랫폼이 아니다: {args.platform} (기획안: {', '.join(plan.get('platforms', []))})")
    if not args.url and not args.paste:
        c.die(c.EXIT_INPUT, "--url 또는 --paste 중 하나를 준다")
    spec = limits["platforms"][args.platform]
    c.require_phase(plan_dir, "B")
    if args.url:
        check_url(args.url, spec)

    if args.paste:
        title, body = parse_paste(args.paste)
        if body.strip() == "":
            c.die(c.EXIT_INPUT, "[body]가 비어 있다")
        if spec["title_field"] and title == "":
            c.die(c.EXIT_INPUT, f"{spec['label']}은 [title]이 있어야 한다")
        record = {"title": title, "body": body, "source": "paste", "extractor": "paste"}
    else:
        got = http_get_once(args.url)
        if "error" in got:
            return fail_to_paste(plan_dir, args.platform, args.url, got["error"])
        if got["status"] != 200:
            return fail_to_paste(plan_dir, args.platform, args.url, f"HTTP {got['status']}")
        final = got.get("final_url", "").lower()
        if final != args.url.lower() and any(marker in final for marker in LOGIN_MARKERS):
            return fail_to_paste(plan_dir, args.platform, args.url, f"로그인·동의 페이지로 이동됨: {got['final_url']}")
        record, reason = EXTRACTORS[args.platform](got["text"])
        if record is None:
            return fail_to_paste(plan_dir, args.platform, args.url, reason)
        record["source"] = "fetch"

    record.update({"url": args.url or "", "recorded_at": c.now_iso()})
    path = os.path.join(plan_dir, "published.json")
    published = c.load_json(path, "published.json") if os.path.isfile(path) else {}
    published[args.platform] = record
    c.save_json(path, published)

    tags = c.extract_hashtags(record["body"])
    print(f"기록: {spec['label']} ({record['source']}, {record['extractor']})")
    if spec["title_field"]:
        print(f"- 제목: {record['title']}")
    print(f"- 본문 첫 줄: {c.preview(record['body'].split(chr(10))[0], 60)}")
    print(f"- 해시태그 {len(tags)}개: {' '.join(tags)}")
    if record.get("partial_possible"):
        print("- 참고: 요약 정보에서 뽑은 값이라 잘렸을 수 있다. 사용자에게 위 값이 게시값과 같은지 묻고, 다르면 --paste로 다시 기록한다.")
    c.log_run(plan_dir, "fetch_published", c.EXIT_OK, f"{args.platform} 기록({record['source']})",
              {"platform": args.platform, "url": args.url or "", "source": record["source"], "attempts": 0 if args.paste else 1,
               "timeout_sec": TIMEOUT_SEC, "hashtags": len(tags)})
    return c.EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
