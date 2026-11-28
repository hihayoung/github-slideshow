#!/usr/bin/env python3
"""shortform-seo-planner 스크립트 테스트. 표준 라이브러리 unittest만 쓴다.

실행: tests/run_tests.sh  (또는 python3 tests/test_scripts.py -v)
네트워크는 127.0.0.1의 임시 서버만 쓴다.
"""
import copy
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest

TESTS = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(TESTS)
SCRIPTS = os.path.join(SKILL, "scripts")
FIXTURES = os.path.join(TESTS, "fixtures")
MANUAL_IDS = ("M1", "M2", "M3", "M4")


def load_fixture(name):
    with open(os.path.join(FIXTURES, name), encoding="utf-8") as handle:
        return json.load(handle)


def final_text(plan, platform):
    entry = plan["metadata"][platform]
    body = entry.get("description") or entry.get("caption")
    return body.rstrip() + "\n\n" + " ".join(entry["hashtags"])


# ---------- 임시 HTTP 서버 ----------

class Handler(http.server.BaseHTTPRequestHandler):
    pages = {}
    hits = {}

    def log_message(self, *args):
        pass

    def do_GET(self):
        path = self.path.split("?")[0]
        Handler.hits[path] = Handler.hits.get(path, 0) + 1
        if path == "/slow":
            time.sleep(8)
        if path not in Handler.pages:
            self.send_response(404)
            self.end_headers()
            return
        body = Handler.pages[path].encode("utf-8")
        try:
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass


def build_pages():
    plan = load_fixture("plan_ko_pass.json")
    yt = plan["metadata"]["youtube_shorts"]
    details = {"videoDetails": {"videoId": "abc123XYZ00", "title": yt["title"], "lengthSeconds": "45",
                                "shortDescription": final_text(plan, "youtube_shorts"), "author": "example"}}
    tiktok = {"__DEFAULT_SCOPE__": {"webapp.video-detail": {"itemInfo": {"itemStruct": {"id": "1", "desc": final_text(plan, "tiktok")}}}}}
    insta = final_text(plan, "instagram_reels").replace("\n", "&#10;").replace('"', "&quot;")
    return {
        "/yt": "<html><script>var ytInitialPlayerResponse = " + json.dumps(details) + ";</script></html>",
        "/tt": '<html><script id="__UNIVERSAL_DATA_FOR_REHYDRATION__" type="application/json">' + json.dumps(tiktok) + "</script></html>",
        "/ig": '<html><head><meta property="og:description" content="12 likes, 1 comments - example on November 28, 2026: &quot;'
               + insta + '&quot;. "></head></html>',
        "/wall": "<html><title>Sign in</title><body>Log in to continue</body></html>",
        "/slow": "<html>late</html>",
    }


class Base(unittest.TestCase):
    server = None
    port = None

    @classmethod
    def setUpClass(cls):
        Handler.pages = build_pages()
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.server.daemon_threads = True
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="ssp-test-")
        Handler.hits = {}

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    # ---------- 도우미 ----------

    def url(self, path):
        return f"http://127.0.0.1:{self.port}{path}"

    def run_script(self, script, *args):
        env = dict(os.environ, SSP_ALLOW_HOSTS="127.0.0.1", NO_PROXY="127.0.0.1,localhost", no_proxy="127.0.0.1,localhost",
                   PYTHONDONTWRITEBYTECODE="1")
        done = subprocess.run([sys.executable, os.path.join(SCRIPTS, script)] + [str(a) for a in args],
                              capture_output=True, text=True, encoding="utf-8", env=env, timeout=60)
        return done.returncode, done.stdout + done.stderr

    def make_dir(self, fixture="plan_ko_pass.json", mutate=None, name="2026-11-28-test"):
        plan = load_fixture(fixture)
        if mutate:
            mutate(plan)
        plan_dir = os.path.join(self.tmp, "shorts-plans", name)
        os.makedirs(plan_dir)
        self.write_json(os.path.join(plan_dir, "plan.json"), plan)
        self.write_json(os.path.join(plan_dir, "state.json"), {"schema_version": 1, "approvals": [], "confirmations": []})
        return plan_dir, plan

    @staticmethod
    def write_json(path, data):
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)

    @staticmethod
    def read_json(path):
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)

    def results(self, plan_dir, script):
        data = self.read_json(os.path.join(plan_dir, "logs", script + ".json"))
        return {check["id"]: check["result"] for check in data.get("checks", [])}

    def validate(self, mutate=None, fixture="plan_ko_pass.json", extra=()):
        plan_dir, _ = self.make_dir(fixture, mutate)
        code, out = self.run_script("validate_plan.py", plan_dir, *extra)
        return code, out, self.results(plan_dir, "validate_plan"), plan_dir

    def to_phase_a(self, plan_dir):
        self.assertEqual(self.run_script("validate_plan.py", plan_dir)[0], 0)
        self.assertEqual(self.run_script("render_plan.py", plan_dir)[0], 0)
        self.assertEqual(self.run_script("state.py", "approve", plan_dir, "A", "--quote", "기획안 승인합니다")[0], 0)

    def to_phase_b(self, plan_dir):
        self.to_phase_a(plan_dir)
        self.assertEqual(self.run_script("validate_plan.py", plan_dir, "--report")[0], 5)
        for item in MANUAL_IDS:
            self.assertEqual(self.run_script("state.py", "confirm", plan_dir, item, "--quote", "확인했어요")[0], 0)
        self.assertEqual(self.run_script("validate_plan.py", plan_dir, "--report")[0], 0)
        self.assertEqual(self.run_script("state.py", "approve", plan_dir, "B", "--quote", "올렸어요, URL은 이거예요")[0], 0)

    def paste(self, plan_dir, platform, title, body):
        path = os.path.join(plan_dir, f"paste-{platform}.txt")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(f"# 안내 줄\n[title]\n{title}\n[body]\n{body}\n")
        return self.run_script("fetch_published.py", plan_dir, "--platform", platform, "--paste", path)

    def publish_all(self, plan_dir, plan, overrides=None):
        overrides = overrides or {}
        for platform in plan["platforms"]:
            title = plan["metadata"][platform].get("title", "")
            body = final_text(plan, platform)
            if platform in overrides:
                title, body = overrides[platform](title, body)
            code, out = self.paste(plan_dir, platform, title, body)
            self.assertEqual(code, 0, out)


# ---------- 1. 기획안 검증 ----------

class ValidateTests(Base):
    def test_ko_fixture_passes(self):
        code, out, res, _ = self.validate()
        self.assertEqual(code, 0, out)
        self.assertNotIn("FAIL", res.values())
        self.assertEqual(res["TS1"], "NA")
        self.assertEqual(res["K2"], "NA")

    def test_en_fixture_passes_with_timestamps(self):
        code, out, res, _ = self.validate(fixture="plan_en_pass.json")
        self.assertEqual(code, 0, out)
        self.assertEqual(res["TS1"], "PASS")

    def test_fail_fixture_reports_each_failure(self):
        code, out, res, _ = self.validate(fixture="plan_ko_fail.json")
        self.assertEqual(code, 1)
        for cid in ("T1", "T2", "T3", "K1", "L1.youtube_shorts", "L3.instagram_reels", "L4.tiktok", "D1.tiktok"):
            self.assertEqual(res[cid], "FAIL", cid)
        self.assertIn("## 고칠 것", out)

    def test_title_over_limit(self):
        def mutate(plan):
            meta = plan["metadata"]["youtube_shorts"]
            meta["title"] = "가" * 101
            meta["title_candidates"][0] = meta["title"]
        code, out, res, _ = self.validate(mutate)
        self.assertEqual((code, res["L1.youtube_shorts"]), (1, "FAIL"))
        self.assertIn("한도 초과 1", out)

    def test_title_exactly_at_limit_passes(self):
        def mutate(plan):
            meta = plan["metadata"]["youtube_shorts"]
            meta["title"] = "전자레인지 계란찜 " + "가" * 90
            meta["title_candidates"][0] = meta["title"]
        code, _, res, _ = self.validate(mutate)
        self.assertEqual((code, res["L1.youtube_shorts"]), (0, "PASS"))

    def test_youtube_description_limit_is_bytes(self):
        def mutate(plan):
            plan["metadata"]["youtube_shorts"]["description"] = "전자레인지 계란찜 요약\n" + "가" * 1700
        code, out, res, _ = self.validate(mutate)
        self.assertEqual((code, res["L2.youtube_shorts"]), (1, "FAIL"))
        self.assertIn("바이트", out)

    def test_hashtag_limits(self):
        def over_youtube(plan):
            plan["metadata"]["youtube_shorts"]["hashtags"] = [f"#tag{i}" for i in range(61)]
        code, _, res, _ = self.validate(over_youtube)
        self.assertEqual((code, res["L3.youtube_shorts"]), (1, "FAIL"))

    def test_instagram_hashtag_recommendation_is_warning(self):
        def mutate(plan):
            plan["metadata"]["instagram_reels"]["hashtags"] = [f"#tag{i}" for i in range(6)]
        code, _, res, _ = self.validate(mutate)
        self.assertEqual((code, res["L3.instagram_reels"]), (0, "WARN"))

    def test_instagram_hashtag_hard_limit(self):
        def mutate(plan):
            plan["metadata"]["instagram_reels"]["hashtags"] = [f"#tag{i}" for i in range(31)]
        code, _, res, _ = self.validate(mutate)
        self.assertEqual((code, res["L3.instagram_reels"]), (1, "FAIL"))

    def test_inline_hashtag_and_duplicate(self):
        def mutate(plan):
            plan["metadata"]["tiktok"]["caption"] += " #요리"
            plan["metadata"]["instagram_reels"]["hashtags"] += ["#자취요리"]
        code, _, res, _ = self.validate(mutate)
        self.assertEqual(code, 1)
        self.assertEqual(res["L4.tiktok"], "FAIL")
        self.assertEqual(res["L4.instagram_reels"], "FAIL")

    def test_video_length_over_platform_limit(self):
        def mutate(plan):
            plan["target_length_sec"] = 200
            plan["script"][-1]["end"] = 200
            plan["shots"][-1]["end"] = 200
        code, _, res, _ = self.validate(mutate)
        self.assertEqual(code, 1)
        self.assertEqual(res["L5.youtube_shorts"], "FAIL")
        self.assertEqual(res["L5.tiktok"], "PASS")

    def test_timing_gap_overlap_and_total(self):
        def gap(plan):
            plan["script"][2]["start"] = 13
        code, out, res, _ = self.validate(gap)
        self.assertEqual((code, res["T1"]), (1, "FAIL"))
        self.assertIn("1초 비어 있음", out)

        def overlap(plan):
            plan["script"][2]["start"] = 10
        self.tearDown(); self.setUp()
        code, out, res, _ = self.validate(overlap)
        self.assertEqual(res["T1"], "FAIL")
        self.assertIn("2초 겹침", out)

        def total(plan):
            plan["target_length_sec"] = 50
        self.tearDown(); self.setUp()
        code, _, res, _ = self.validate(total)
        self.assertEqual((code, res["T2"]), (1, "FAIL"))

    def test_speech_rate_ko_default_and_override(self):
        def mutate(plan):
            plan["script"][0]["voice"] = "전자레인지 계란찜 삼 분이면 정말 누구나 끝낼 수 있어요"
        code, out, res, plan_dir = self.validate(mutate)
        self.assertEqual((code, res["T3"]), (1, "FAIL"))
        self.assertIn("상한 21", out)
        code, _ = self.run_script("validate_plan.py", plan_dir, "--cps", "12")
        self.assertEqual(code, 0)
        self.assertEqual(self.results(plan_dir, "validate_plan")["T3"], "PASS")

    def test_speech_rate_en_words_per_second(self):
        def mutate(plan):
            plan["script"][0]["voice"] = "Stop buying cold brew every single day because you can make it in a jar at home"
        code, out, res, plan_dir = self.validate(mutate, fixture="plan_en_pass.json")
        self.assertEqual((code, res["T3"]), (1, "FAIL"))
        self.assertIn("상한 15", out)
        code, _ = self.run_script("validate_plan.py", plan_dir, "--wps", "4")
        self.assertEqual(code, 0)

    def test_keyword_missing_in_first_30_seconds(self):
        def mutate(plan):
            plan["script"][0]["voice"] = "3분이면 끝나는 아침 메뉴"
        code, _, res, _ = self.validate(mutate)
        self.assertEqual((code, res["K1"]), (1, "FAIL"))

    def test_keyword_spacing_variant_matches_in_ko(self):
        def mutate(plan):
            plan["script"][0]["voice"] = "전자레인지계란찜, 3분이면 끝나요"
        code, _, res, _ = self.validate(mutate)
        self.assertEqual((code, res["K1"]), (0, "PASS"))

    def test_keyword_after_30_seconds_fails(self):
        def late(plan):
            plan["script"][0]["voice"] = "Stop buying iced coffee. Make it in a jar."
            plan["script"][3]["voice"] = "Close the lid and leave the cold brew in the fridge overnight."
        code, _, res, _ = self.validate(late, fixture="plan_en_pass.json")
        self.assertEqual((code, res["K1"]), (1, "FAIL"))

        def early(plan):
            late(plan)
            plan["script"][2]["voice"] = "For cold brew use one part coffee to four parts water."
        self.tearDown(); self.setUp()
        code, _, res, _ = self.validate(early, fixture="plan_en_pass.json")
        self.assertEqual((code, res["K1"]), (0, "PASS"))

    def test_en_keyword_needs_word_boundary(self):
        def mutate(plan):
            plan["keywords"]["primary"] = "brew"
            plan["script"][0]["voice"] = "Stop buying it. A brewery is not needed."
            plan["script"][1]["voice"] = "You need coarse coffee, water, a jar and a strainer."
            plan["script"][2]["voice"] = "Use one part coffee to four parts water and stir."
        code, _, res, _ = self.validate(mutate, fixture="plan_en_pass.json")
        self.assertEqual(res["K1"], "FAIL")

    def test_short_video_hook_keyword_is_warning(self):
        def mutate(plan):
            plan["target_length_sec"] = 30
            plan["script"] = plan["script"][:3] + [dict(plan["script"][4], start=24, end=30)]
            plan["script"][0]["voice"] = "3분이면 끝나는 아침 메뉴"
            plan["script"][1]["voice"] = "전자레인지 계란찜은 계란 두 개에 물 반 컵이면 돼요"
            plan["shots"] = plan["shots"][:3] + [dict(plan["shots"][4], n=4, start=24, end=30)]
        code, _, res, _ = self.validate(mutate)
        self.assertEqual(code, 0)
        self.assertEqual((res["K1"], res["K2"]), ("PASS", "WARN"))

    def test_first_two_lines_need_keyword(self):
        def mutate(plan):
            plan["metadata"]["instagram_reels"]["caption"] = "오늘 아침 메뉴 추천\n3분이면 충분해요\n\n전자레인지 계란찜 레시피"
        code, _, res, _ = self.validate(mutate)
        self.assertEqual((code, res["D1.instagram_reels"]), (1, "FAIL"))

    def test_timestamp_rules(self):
        base = load_fixture("plan_en_pass.json")["metadata"]["youtube_shorts"]["description"]
        cases = {
            "첫 타임스탬프": base.replace("0:00 Why", "0:05 Why"),
            "타임스탬프 2개": base.replace("0:40 Steep and strain\n", "").replace("\n1:00 Serve", ""),
            "대본 구간 시작과 다른": base.replace("0:20 The ratio", "0:25 The ratio"),
            "오름차순": base.replace("0:20 The ratio\n0:40 Steep and strain", "0:40 Steep and strain\n0:20 The ratio"),
        }
        for expected, description in cases.items():
            self.tearDown(); self.setUp()

            def mutate(plan, description=description):
                plan["metadata"]["youtube_shorts"]["description"] = description
            code, out, res, _ = self.validate(mutate, fixture="plan_en_pass.json")
            self.assertEqual((code, res["TS1"]), (1, "FAIL"), expected)
            self.assertIn(expected, out)

    def test_timestamps_not_applied_without_youtube(self):
        def mutate(plan):
            plan["platforms"] = ["tiktok"]
            del plan["metadata"]["youtube_shorts"]
        code, _, res, _ = self.validate(mutate, fixture="plan_en_pass.json")
        self.assertEqual((code, res["TS1"]), (0, "NA"))

    def test_claims_need_sources(self):
        def mutate(plan):
            plan["claims"] = [{"text": "월 검색량 10만", "source_url": None, "status": "확인"}]
        code, _, res, _ = self.validate(mutate)
        self.assertEqual((code, res["C1"]), (1, "FAIL"))

    def test_forbidden_chars_in_youtube(self):
        def mutate(plan):
            meta = plan["metadata"]["youtube_shorts"]
            meta["title"] = "전자레인지 계란찜 <3분>"
            meta["title_candidates"][0] = meta["title"]
        code, _, res, _ = self.validate(mutate)
        self.assertEqual((code, res["L6.youtube_shorts"]), (1, "FAIL"))

    def test_schema_errors_and_broken_json(self):
        def mutate(plan):
            plan["lang"] = "jp"
            del plan["keywords"]["primary"]
            plan["script"][1]["end"] = "12"
        code, out, res, plan_dir = self.validate(mutate)
        self.assertEqual((code, res["F1"]), (1, "FAIL"))
        for text in ("lang:", "keywords.primary", "script[1].end"):
            self.assertIn(text, out)
        with open(os.path.join(plan_dir, "plan.json"), "w", encoding="utf-8") as handle:
            handle.write('{"schema_version": 1,')
        code, out = self.run_script("validate_plan.py", plan_dir)
        self.assertEqual(code, 2)
        self.assertIn("형식 오류", out)

    def test_emoji_counts_as_two_units(self):
        def mutate(plan):
            meta = plan["metadata"]["youtube_shorts"]
            meta["title"] = "전자레인지 계란찜 " + "🍳" * 46
            meta["title_candidates"][0] = meta["title"]
        code, out, res, _ = self.validate(mutate)
        self.assertEqual(res["L1.youtube_shorts"], "FAIL", out)


# ---------- 2. 생성·승인 게이트 ----------

class GateTests(Base):
    def test_init_creates_folder_and_rejects_bad_input(self):
        code, out = self.run_script("init_plan.py", self.tmp, "--slug", "my-video", "--lang", "en",
                                    "--platforms", "youtube_shorts,tiktok", "--length", "40", "--date", "2026-11-28")
        self.assertEqual(code, 0, out)
        plan_dir = os.path.join(self.tmp, "shorts-plans", "2026-11-28-my-video")
        plan = self.read_json(os.path.join(plan_dir, "plan.json"))
        self.assertEqual((plan["lang"], plan["platforms"], plan["target_length_sec"]), ("en", ["youtube_shorts", "tiktok"], 40))
        self.assertIn(f"PLAN_DIR={plan_dir}", out)
        self.assertEqual(self.run_script("init_plan.py", self.tmp, "--slug", "my-video", "--lang", "en",
                                         "--platforms", "tiktok", "--length", "40", "--date", "2026-11-28")[0], 2)
        self.assertEqual(self.run_script("init_plan.py", self.tmp, "--slug", "Bad Slug", "--lang", "ko",
                                         "--platforms", "tiktok", "--length", "40")[0], 2)
        self.assertEqual(self.run_script("init_plan.py", self.tmp, "--slug", "x", "--lang", "ko",
                                         "--platforms", "vine", "--length", "40")[0], 2)

    def test_render_requires_passing_validation_and_is_stable(self):
        plan_dir, _ = self.make_dir()
        self.assertEqual(self.run_script("render_plan.py", plan_dir)[0], 1)
        self.assertEqual(self.run_script("validate_plan.py", plan_dir)[0], 0)
        self.assertEqual(self.run_script("render_plan.py", plan_dir)[0], 0)
        with open(os.path.join(plan_dir, "plan.md"), encoding="utf-8") as handle:
            first = handle.read()
        self.assertEqual(self.run_script("render_plan.py", plan_dir)[0], 0)
        with open(os.path.join(plan_dir, "plan.md"), encoding="utf-8") as handle:
            self.assertEqual(first, handle.read())
        for heading in ("## 1. 개요", "## 2. 훅 + 초 단위 대본", "## 3. 촬영·편집 샷 리스트",
                        "## 4. 플랫폼별 SEO 메타데이터", "## 5. 업로드 전후 SEO 체크리스트"):
            self.assertIn(heading, first)
        self.assertIn("#전자레인지계란찜 #자취요리 #shorts", first)
        self.assertTrue(os.path.isfile(os.path.join(plan_dir, "sources.md")))

    def test_phase_a_needs_validation_and_render(self):
        plan_dir, _ = self.make_dir()
        code, out = self.run_script("state.py", "approve", plan_dir, "A", "--quote", "승인")
        self.assertEqual(code, 3, out)
        self.to_phase_a(plan_dir)
        code, out = self.run_script("state.py", "show", plan_dir)
        self.assertIn("진행할 구간: B", out)

    def test_plan_change_after_approval_blocks_next_phase(self):
        plan_dir, plan = self.make_dir()
        self.to_phase_a(plan_dir)
        plan["topic"] += " (수정)"
        self.write_json(os.path.join(plan_dir, "plan.json"), plan)
        code, out = self.run_script("validate_plan.py", plan_dir, "--report")
        self.assertEqual(code, 3, out)
        self.assertIn("plan.json이 바뀌었다", out)

    def test_phase_b_needs_all_manual_confirmations(self):
        plan_dir, _ = self.make_dir()
        self.to_phase_a(plan_dir)
        self.assertEqual(self.run_script("validate_plan.py", plan_dir, "--report")[0], 5)
        self.run_script("state.py", "confirm", plan_dir, "M1", "--quote", "네 적절해요")
        code, out = self.run_script("validate_plan.py", plan_dir, "--report")
        self.assertEqual(code, 5)
        self.assertIn("M2, M3, M4", out)
        code, out = self.run_script("state.py", "approve", plan_dir, "B", "--quote", "올렸어요")
        self.assertEqual(code, 3, out)
        with open(os.path.join(plan_dir, "pre-upload-report.md"), encoding="utf-8") as handle:
            report = handle.read()
        self.assertIn("네 적절해요", report)

    def test_later_scripts_refuse_before_phase_b(self):
        plan_dir, _ = self.make_dir()
        self.to_phase_a(plan_dir)
        self.assertEqual(self.run_script("fetch_published.py", plan_dir, "--platform", "youtube_shorts", "--url", self.url("/yt"))[0], 3)
        self.write_json(os.path.join(plan_dir, "published.json"), {})
        self.assertEqual(self.run_script("compare_published.py", plan_dir)[0], 3)
        self.write_json(os.path.join(plan_dir, "metrics.json"), {})
        self.assertEqual(self.run_script("check_metrics.py", plan_dir)[0], 3)
        self.assertEqual(Handler.hits.get("/yt", 0), 0)

    def test_phase_c_needs_reports(self):
        plan_dir, _ = self.make_dir()
        self.to_phase_b(plan_dir)
        code, out = self.run_script("state.py", "approve", plan_dir, "C", "--quote", "최종 승인")
        self.assertEqual(code, 3)
        for text in ("대조 보고서", "지표 판정 보고서", "evidence.md"):
            self.assertIn(text, out)


# ---------- 3. 게시값 조회 ----------

class FetchTests(Base):
    def setUp(self):
        super().setUp()
        self.plan_dir, self.plan = self.make_dir()
        self.to_phase_b(self.plan_dir)

    def fetch(self, platform, path):
        return self.run_script("fetch_published.py", self.plan_dir, "--platform", platform, "--url", self.url(path))

    def published(self):
        return self.read_json(os.path.join(self.plan_dir, "published.json"))

    def test_youtube_page_is_parsed(self):
        code, out = self.fetch("youtube_shorts", "/yt")
        self.assertEqual(code, 0, out)
        record = self.published()["youtube_shorts"]
        self.assertEqual(record["title"], self.plan["metadata"]["youtube_shorts"]["title"])
        self.assertEqual(record["body"], final_text(self.plan, "youtube_shorts"))
        self.assertEqual(record["source"], "fetch")
        self.assertEqual(Handler.hits["/yt"], 1)

    def test_tiktok_and_instagram_pages_are_parsed(self):
        self.assertEqual(self.fetch("tiktok", "/tt")[0], 0)
        code, out = self.fetch("instagram_reels", "/ig")
        self.assertEqual(code, 0, out)
        published = self.published()
        self.assertEqual(published["tiktok"]["body"], final_text(self.plan, "tiktok"))
        self.assertEqual(published["instagram_reels"]["body"], final_text(self.plan, "instagram_reels"))
        self.assertTrue(published["instagram_reels"]["partial_possible"])
        self.assertIn("잘렸을 수 있다", out)

    def test_timeout_is_single_attempt_within_five_seconds(self):
        started = time.monotonic()
        code, out = self.fetch("youtube_shorts", "/slow")
        elapsed = time.monotonic() - started
        self.assertEqual(code, 4, out)
        self.assertLess(elapsed, 7.0)
        self.assertGreaterEqual(elapsed, 4.5)
        self.assertEqual(Handler.hits["/slow"], 1)
        self.assertIn("재시도하지 않는다", out)
        self.assertTrue(os.path.isfile(os.path.join(self.plan_dir, "paste-youtube_shorts.txt")))
        log = self.read_json(os.path.join(self.plan_dir, "logs", "fetch_published.json"))
        self.assertEqual((log["attempts"], log["timeout_sec"]), (1, 5.0))

    def test_http_error_and_login_wall_switch_to_paste(self):
        code, out = self.fetch("youtube_shorts", "/missing")
        self.assertEqual(code, 4, out)
        self.assertEqual(Handler.hits["/missing"], 1)
        code, out = self.fetch("youtube_shorts", "/wall")
        self.assertEqual(code, 4, out)
        self.assertEqual(Handler.hits["/wall"], 1)
        self.assertFalse(os.path.exists(os.path.join(self.plan_dir, "published.json")))

    def test_wrong_host_and_unknown_platform_are_rejected(self):
        code, _ = self.run_script("fetch_published.py", self.plan_dir, "--platform", "youtube_shorts", "--url", "https://example.com/watch?v=1")
        self.assertEqual(code, 2)
        code, _ = self.run_script("fetch_published.py", self.plan_dir, "--platform", "youtube_shorts", "--url", "http://www.youtube.com/shorts/x")
        self.assertEqual(code, 2)
        code, _ = self.run_script("fetch_published.py", self.plan_dir, "--platform", "vine", "--url", self.url("/yt"))
        self.assertEqual(code, 2)

    def test_paste_input(self):
        code, out = self.paste(self.plan_dir, "youtube_shorts", "제목 한 줄", "첫 줄\n둘째 줄\n\n#태그1 #태그2")
        self.assertEqual(code, 0, out)
        record = self.published()["youtube_shorts"]
        self.assertEqual((record["title"], record["source"]), ("제목 한 줄", "paste"))
        self.assertEqual(record["body"], "첫 줄\n둘째 줄\n\n#태그1 #태그2")
        code, _ = self.paste(self.plan_dir, "youtube_shorts", "", "본문만")
        self.assertEqual(code, 2)


# ---------- 4. 대조 ----------

class CompareTests(Base):
    def setUp(self):
        super().setUp()
        self.plan_dir, self.plan = self.make_dir()
        self.to_phase_b(self.plan_dir)

    def compare(self):
        code, out = self.run_script("compare_published.py", self.plan_dir)
        return code, out, self.results(self.plan_dir, "compare_published")

    def test_identical_values_pass(self):
        self.assertEqual(self.fetch_youtube(), 0)
        self.publish_all(self.plan_dir, dict(self.plan, platforms=["instagram_reels", "tiktok"]))
        code, out, res = self.compare()
        self.assertEqual(code, 0, out)
        self.assertEqual(set(res.values()), {"PASS"})

    def fetch_youtube(self):
        return self.run_script("fetch_published.py", self.plan_dir, "--platform", "youtube_shorts", "--url", self.url("/yt"))[0]

    def test_title_mismatch_then_user_acknowledges(self):
        self.publish_all(self.plan_dir, self.plan, {"youtube_shorts": lambda t, b: ("전자레인지 계란찜 초간단 레시피", b)})
        code, out, res = self.compare()
        self.assertEqual((code, res["P1.youtube_shorts"]), (1, "FAIL"))
        self.assertIn("초간단 레시피", out)
        self.run_script("state.py", "confirm", self.plan_dir, "P1.youtube_shorts", "--quote", "제목은 일부러 바꿨어요")
        code, out, res = self.compare()
        self.assertEqual((code, res["P1.youtube_shorts"]), (0, "ACK"))
        with open(os.path.join(self.plan_dir, "post-upload-report.md"), encoding="utf-8") as handle:
            self.assertIn("제목은 일부러 바꿨어요", handle.read())

    def test_body_diff_and_missing_keyword(self):
        self.publish_all(self.plan_dir, self.plan, {"tiktok": lambda t, b: (t, "3분 완성 레시피\n계란 2개\n\n#전자레인지계란찜 #자취요리 #간단요리")})
        code, out, res = self.compare()
        self.assertEqual(code, 1)
        self.assertEqual((res["P2.tiktok"], res["P4.tiktok"], res["P3.tiktok"]), ("FAIL", "FAIL", "PASS"))
        self.assertIn("--- 기획안", out)

    def test_hashtag_order_is_warning_and_missing_is_failure(self):
        def reorder(title, body):
            return title, body.replace("#전자레인지계란찜 #자취요리 #간단요리", "#자취요리 #전자레인지계란찜 #간단요리")

        def drop(title, body):
            return title, body.replace(" #계란요리", "")
        self.publish_all(self.plan_dir, self.plan, {"tiktok": reorder, "instagram_reels": drop})
        code, out, res = self.compare()
        self.assertEqual(res["P3.tiktok"], "WARN")
        self.assertEqual(res["P3.instagram_reels"], "FAIL")
        self.assertIn("빠짐: #계란요리", out)
        self.assertEqual(code, 1)

    def test_whitespace_differences_are_ignored(self):
        self.publish_all(self.plan_dir, self.plan, {"instagram_reels": lambda t, b: (t, b.replace("\n\n", "\n\n\n").replace("충분해요.", "충분해요.  "))})
        code, out, res = self.compare()
        self.assertEqual((code, res["P2.instagram_reels"]), (0, "PASS"), out)

    def test_unpublished_platform_is_pending(self):
        self.publish_all(self.plan_dir, dict(self.plan, platforms=["youtube_shorts"]))
        code, out, res = self.compare()
        self.assertEqual(code, 0)
        self.assertEqual(res["P0.tiktok"], "PENDING")
        with open(os.path.join(self.plan_dir, "post-upload-report.md"), encoding="utf-8") as handle:
            self.assertIn("게시하지 않은 것이 맞는지", handle.read())


# ---------- 5. 지표 ----------

class MetricsTests(Base):
    def setUp(self):
        super().setUp()
        self.plan_dir, self.plan = self.make_dir()
        self.to_phase_b(self.plan_dir)

    def entry(self, **kwargs):
        base = {"published_at": "2026-11-28T09:00:00+09:00", "measured_at": "2026-11-30T10:00:00+09:00",
                "source": "screenshot", "user_confirmed": True, "ctr": 6.1, "viewed_rate": None, "apv": None}
        base.update(kwargs)
        return base

    def check(self, metrics, *args):
        self.write_json(os.path.join(self.plan_dir, "metrics.json"), metrics)
        code, out = self.run_script("check_metrics.py", self.plan_dir, *args)
        log_path = os.path.join(self.plan_dir, "logs", "check_metrics.json")
        rows = self.read_json(log_path)["rows"] if os.path.isfile(log_path) and code != 2 else []
        return code, out, {row[1]: row[2] for row in rows}

    def test_ctr_pass_and_optional_fields_unconfirmed(self):
        code, out, rows = self.check({"youtube_shorts": self.entry()})
        self.assertEqual(code, 0, out)
        self.assertEqual(rows["CTR"], "PASS")
        self.assertEqual(rows["viewed_rate(시청 대 스와이프)"], "미확인")
        self.assertEqual(rows["apv(평균 시청 비율)"], "미확인")

    def test_optional_value_without_threshold_is_recorded_only(self):
        code, out, rows = self.check({"youtube_shorts": self.entry(viewed_rate=68.5, apv=112.0)})
        self.assertEqual(code, 0, out)
        self.assertEqual(rows["viewed_rate(시청 대 스와이프)"], "기록만")
        self.assertEqual(rows["apv(평균 시청 비율)"], "기록만")

    def test_optional_thresholds_from_file_and_cli(self):
        entry = self.entry(viewed_rate=55, apv=82, thresholds={"viewed_rate": 60})
        code, out, rows = self.check({"youtube_shorts": entry})
        self.assertEqual(rows["viewed_rate(시청 대 스와이프)"], "BELOW")
        self.assertEqual(rows["apv(평균 시청 비율)"], "기록만")
        code, out, rows = self.check({"youtube_shorts": entry}, "--viewed-rate-threshold", "50", "--apv-threshold", "80")
        self.assertEqual(rows["viewed_rate(시청 대 스와이프)"], "PASS")
        self.assertEqual(rows["apv(평균 시청 비율)"], "PASS")

    def test_under_48_hours_is_hold(self):
        code, out, rows = self.check({"youtube_shorts": self.entry(measured_at="2026-11-30T08:59:00+09:00", ctr=2.0)})
        self.assertEqual(code, 5, out)
        self.assertEqual(rows["경과 시간"], "보류")
        self.assertNotIn("CTR", rows)
        self.assertIn("2026-11-30T09:00+09:00", out)

    def test_exactly_48_hours_is_judged(self):
        code, _, rows = self.check({"youtube_shorts": self.entry(measured_at="2026-11-30T09:00:00+09:00")})
        self.assertEqual((code, rows["CTR"]), (0, "PASS"))

    def test_unconfirmed_values_are_hold(self):
        code, out, _ = self.check({"youtube_shorts": self.entry(user_confirmed=False)})
        self.assertEqual(code, 5, out)
        self.assertIn("사용자 확인 대기", out)

    def test_low_ctr_needs_renewal_alternatives(self):
        code, out, rows = self.check({"youtube_shorts": self.entry(ctr=4.2)})
        self.assertEqual((code, rows["CTR"]), (1, "RENEW"), out)
        self.assertIn("대안 제목 3개", out)
        renewal = {"titles": ["전자레인지 계란찜, 물 비율만 지키세요", "실패 없는 전자레인지 계란찜", "3분 아침 메뉴"], "cover_text": "물 반 컵의 비밀"}
        code, out, rows = self.check({"youtube_shorts": self.entry(ctr=4.2, renewal=renewal)})
        self.assertEqual(code, 0, out)
        with open(os.path.join(self.plan_dir, "metrics-report.md"), encoding="utf-8") as handle:
            report = handle.read()
        self.assertIn("리뉴얼 권고", report)
        self.assertIn("핵심 키워드 없음(경고)", report)
        self.assertIn("게시된 값을 바꾸지 않는다", report)

    def test_ctr_threshold_is_adjustable_and_boundary_passes(self):
        code, _, rows = self.check({"youtube_shorts": self.entry(ctr=5.0)})
        self.assertEqual((code, rows["CTR"]), (0, "PASS"))
        code, _, rows = self.check({"youtube_shorts": self.entry(ctr=4.2)}, "--ctr-threshold", "4")
        self.assertEqual((code, rows["CTR"]), (0, "PASS"))

    def test_ctr_unavailable_and_missing(self):
        code, _, rows = self.check({"tiktok": self.entry(ctr=None, ctr_available=False, viewed_rate=70)})
        self.assertEqual((code, rows["CTR"]), (0, "지표 없음"))
        code, _, rows = self.check({"tiktok": self.entry(ctr=None)})
        self.assertEqual((code, rows["CTR"]), (0, "미확인"))

    def test_input_errors(self):
        self.assertEqual(self.check({"youtube_shorts": self.entry(published_at="2026-11-28T09:00:00")})[0], 2)
        self.assertEqual(self.check({"youtube_shorts": self.entry(ctr="4.2%")})[0], 2)
        self.assertEqual(self.check({"youtube_shorts": self.entry(ctr=140)})[0], 2)
        self.assertEqual(self.check({"vine": self.entry()})[0], 2)


# ---------- 6. 전체 흐름·증거 ----------

class FlowTests(Base):
    def test_full_flow_to_final_approval(self):
        plan_dir, plan = self.make_dir()
        self.to_phase_b(plan_dir)
        self.assertEqual(self.run_script("fetch_published.py", plan_dir, "--platform", "youtube_shorts", "--url", self.url("/yt"))[0], 0)
        self.assertEqual(self.run_script("fetch_published.py", plan_dir, "--platform", "tiktok", "--url", self.url("/slow"))[0], 4)
        self.publish_all(plan_dir, dict(plan, platforms=["instagram_reels", "tiktok"]))
        self.assertEqual(self.run_script("compare_published.py", plan_dir)[0], 0)
        metrics = {"youtube_shorts": {"published_at": "2026-11-28T09:00:00+09:00", "measured_at": "2026-11-30T12:00:00+09:00",
                                      "source": "text", "user_confirmed": True, "ctr": 6.4, "viewed_rate": 71.2, "apv": None}}
        self.write_json(os.path.join(plan_dir, "metrics.json"), metrics)
        self.assertEqual(self.run_script("check_metrics.py", plan_dir)[0], 0)
        code, out = self.run_script("state.py", "approve", plan_dir, "C", "--quote", "최종 승인")
        self.assertEqual(code, 3, out)
        code, out = self.run_script("build_evidence.py", plan_dir)
        self.assertEqual(code, 0, out)
        with open(os.path.join(plan_dir, "evidence.md"), encoding="utf-8") as handle:
            evidence = handle.read()
        for text in ("## 3. 실행 로그", "## 4. 대조 수치", "## 5. 결과물 목록", "기획안 승인합니다", "tiktok 조회 실패",
                     "plan.json", "| 4 |", "71.2%", "교차 검수 안내"):
            self.assertIn(text, evidence)
        self.assertNotIn(self.tmp, evidence)
        code, out = self.run_script("state.py", "approve", plan_dir, "C", "--quote", "최종 승인합니다")
        self.assertEqual(code, 0, out)
        code, out = self.run_script("state.py", "show", plan_dir)
        self.assertIn("진행할 구간: 완료", out)
        for name in ("plan.json", "plan.md", "sources.md", "pre-upload-report.md", "published.json", "post-upload-report.md",
                     "metrics.json", "metrics-report.md", "evidence.md", "state.json"):
            self.assertTrue(os.path.isfile(os.path.join(plan_dir, name)), name)


# ---------- 7. 스킬 린터 ----------

class LintTests(Base):
    def copy_skill(self):
        target = os.path.join(self.tmp, "shortform-seo-planner")
        shutil.copytree(SKILL, target, ignore=shutil.ignore_patterns("__pycache__"))
        return target

    def lint(self, skill_dir):
        return self.run_script("lint_skill.py", skill_dir)

    def edit(self, skill_dir, transform, name="SKILL.md"):
        path = os.path.join(skill_dir, name)
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(transform(text))

    def assert_rule_fails(self, out, rule):
        line = next((l for l in out.split("\n") if l.startswith(f"| {rule}")), "")
        self.assertIn("| FAIL |", line, out)

    def test_skill_passes_lint(self):
        code, out = self.lint(SKILL)
        self.assertEqual(code, 0, out)
        self.assertIn("FAIL=0", out)

    def test_emphasis_word_is_rejected(self):
        skill = self.copy_skill()
        self.edit(skill, lambda t: t + "\n이 단계는 반드시 지킨다.\n")
        code, out = self.lint(skill)
        self.assertEqual(code, 1)
        self.assert_rule_fails(out, "린터 3")

    def test_length_limit_is_enforced(self):
        skill = self.copy_skill()
        self.edit(skill, lambda t: t.replace("\n## 단계\n", "\n## 단계\n" + "채움 줄\n" * 500, 1))
        code, out = self.lint(skill)
        self.assertEqual(code, 1)
        self.assert_rule_fails(out, "린터 2")

    def test_frontmatter_rules(self):
        skill = self.copy_skill()
        self.edit(skill, lambda t: t.replace("description: ", "description: " + "아주 긴 설명 " * 60, 1))
        code, out = self.lint(skill)
        self.assertEqual(code, 1)
        self.assert_rule_fails(out, "린터 1")

    def test_step_structure_is_enforced(self):
        skill = self.copy_skill()
        self.edit(skill, lambda t: t.replace("- 목표:", "- 목적:", 1))
        code, out = self.lint(skill)
        self.assertEqual(code, 1)
        self.assert_rule_fails(out, "구조: 단계별 지시")

    def test_error_table_must_be_last_section(self):
        skill = self.copy_skill()
        self.edit(skill, lambda t: t + "\n## 덧붙임\n\n내용\n")
        code, out = self.lint(skill)
        self.assertEqual(code, 1)
        self.assert_rule_fails(out, "하단 표")

    def test_script_syntax_and_missing_reference(self):
        skill = self.copy_skill()
        self.edit(skill, lambda t: t + "\ndef broken(:\n", name=os.path.join("scripts", "state.py"))
        os.remove(os.path.join(skill, "references", "install.md"))
        code, out = self.lint(skill)
        self.assertEqual(code, 1)
        self.assert_rule_fails(out, "스크립트 문법")
        self.assert_rule_fails(out, "참조 경로")


if __name__ == "__main__":
    unittest.main(verbosity=2)
