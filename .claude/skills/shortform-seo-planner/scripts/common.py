#!/usr/bin/env python3
"""shortform-seo-planner 공용 함수. Python 3.9+ 표준 라이브러리만 사용한다."""
import datetime as dt
import hashlib
import json
import os
import re
import sys
import unicodedata

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(SKILL_DIR, "scripts")
LIMITS_PATH = os.path.join(SCRIPTS_DIR, "limits.json")
CHECKLIST_PATH = os.path.join(SCRIPTS_DIR, "checklist.json")
SKILL_VERSION = "1.0.0"

EXIT_OK = 0      # 통과
EXIT_FAIL = 1    # 검증 실패
EXIT_INPUT = 2   # 입력·형식 오류
EXIT_GATE = 3    # 승인 게이트 미충족
EXIT_FETCH = 4   # 자동 조회 실패, 붙여넣기로 전환
EXIT_HOLD = 5    # 판정 보류(48시간 미경과 또는 사용자 확인 대기)

PHASES = ("A", "B", "C")
PHASE_LABEL = {"A": "기획", "B": "업로드 전 검수", "C": "업로드 후 검수"}


def setup_stdio():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass


def die(code, message):
    print(f"오류(종료 코드 {code}): {message}", file=sys.stderr)
    sys.exit(code)


def nfc(text):
    return unicodedata.normalize("NFC", text)


def now_iso():
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")


def load_json(path, what="JSON"):
    if not os.path.isfile(path):
        die(EXIT_INPUT, f"{what} 파일이 없다: {path}")
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except json.JSONDecodeError as exc:
        die(EXIT_INPUT, f"{what} 형식 오류: {path} {exc.lineno}행 {exc.colno}열: {exc.msg}")
    except UnicodeDecodeError as exc:
        die(EXIT_INPUT, f"{what} 인코딩 오류(UTF-8로 저장할 것): {path}: {exc}")


def save_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    os.replace(tmp, path)


def write_text(path, text):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    os.replace(tmp, path)


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_limits(path=None):
    return load_json(path or LIMITS_PATH, "한도 설정")


def plan_path(plan_dir):
    return os.path.join(plan_dir, "plan.json")


def require_plan_dir(plan_dir):
    if not os.path.isdir(plan_dir):
        die(EXIT_INPUT, f"결과 폴더가 없다: {plan_dir} (init_plan.py로 먼저 만든다)")
    return os.path.abspath(plan_dir)


# ---------- 글자 수·키워드 ----------

def count_units(text, unit):
    text = nfc(text)
    if unit == "utf8_bytes":
        return len(text.encode("utf-8"))
    if unit == "utf16_units":
        return len(text.encode("utf-16-le")) // 2
    if unit == "chars":
        return len(text)
    raise ValueError(f"알 수 없는 단위: {unit}")


UNIT_LABEL = {"utf8_bytes": "바이트(UTF-8)", "utf16_units": "자(UTF-16 단위)", "chars": "자"}


def speech_count(voice, lang):
    voice = nfc(voice)
    if lang == "ko":
        return len(re.sub(r"\s+", "", voice))
    return len(voice.split())


def _fold(text):
    return nfc(text).casefold()


def keyword_in(text, keyword, lang):
    """핵심 키워드 포함 여부. ko는 공백을 무시하고, en은 단어 경계로 비교한다."""
    if not keyword.strip():
        return False
    if lang == "ko":
        return re.sub(r"\s+", "", _fold(keyword)) in re.sub(r"\s+", "", _fold(text))
    parts = [re.escape(part) for part in _fold(keyword).split()]
    pattern = r"(?<!\w)" + r"\s+".join(parts) + r"(?!\w)"
    return re.search(pattern, _fold(text)) is not None


HASHTAG_RE = re.compile(r"(?<![\w&])#[^\s#]+")
HASHTAG_ITEM_RE = re.compile(r"^#[^\s#]+$")
MENTION_RE = re.compile(r"(?<![\w.])@[A-Za-z0-9_.]+")
TIMESTAMP_RE = re.compile(r"^\s*(?:(\d{1,2}):)?(\d{1,2}):(\d{2})(?=\s|$)")


def extract_hashtags(text):
    return HASHTAG_RE.findall(nfc(text))


def strip_hashtags(text):
    return HASHTAG_RE.sub("", nfc(text))


def compose_body(body, hashtags):
    """게시할 때 붙여넣는 최종 텍스트: 본문, 빈 줄, 해시태그 한 줄."""
    body = nfc(body).rstrip()
    if hashtags:
        return body + "\n\n" + " ".join(nfc(tag) for tag in hashtags)
    return body


def normalize_block(text):
    """대조용 정규화: NFC, 줄 끝 공백 제거, 연속 빈 줄 1개로, 앞뒤 빈 줄 제거."""
    text = nfc(text).replace("\r\n", "\n").replace("\r", "\n")
    lines = [re.sub(r"[ \t\u00a0]+", " ", line).strip() for line in text.split("\n")]
    out = []
    for line in lines:
        if line == "" and (not out or out[-1] == ""):
            continue
        out.append(line)
    while out and out[-1] == "":
        out.pop()
    return "\n".join(out)


def parse_timestamps(text):
    """설명란에서 줄 맨 앞의 타임스탬프를 초 단위 목록으로 뽑는다."""
    found = []
    for line in nfc(text).split("\n"):
        match = TIMESTAMP_RE.match(line)
        if match:
            hours = int(match.group(1) or 0)
            found.append(hours * 3600 + int(match.group(2)) * 60 + int(match.group(3)))
    return found


def fmt_num(value):
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def fmt_sec(value):
    return fmt_num(round(value, 3) if isinstance(value, float) else value)


def md_cell(value):
    text = str(value) if value is not None else ""
    return text.replace("\\", "\\\\").replace("|", "\\|").replace("\r", "").replace("\n", "<br>")


def md_table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(md_cell(cell) for cell in row) + " |")
    return "\n".join(lines)


def preview(text, width=40):
    text = nfc(text).replace("\n", " ⏎ ")
    return text if len(text) <= width else text[: width - 1] + "…"


# ---------- 실행 로그 ----------

def logs_dir(plan_dir):
    path = os.path.join(plan_dir, "logs")
    os.makedirs(path, exist_ok=True)
    return path


def log_run(plan_dir, script, exit_code, summary, result=None):
    """실행 기록을 logs/run-log.jsonl 에 덧붙이고, 최신 결과를 logs/<script>.json 에 저장한다."""
    entry = {
        "at": now_iso(),
        "script": script,
        "args": sys.argv[1:],
        "exit_code": exit_code,
        "summary": summary,
    }
    directory = logs_dir(plan_dir)
    with open(os.path.join(directory, "run-log.jsonl"), "a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
    if result is not None:
        payload = dict(result)
        payload.update({"at": entry["at"], "exit_code": exit_code, "summary": summary})
        save_json(os.path.join(directory, script + ".json"), payload)


def read_log_result(plan_dir, script):
    path = os.path.join(plan_dir, "logs", script + ".json")
    if not os.path.isfile(path):
        return None
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (json.JSONDecodeError, OSError):
        return None


def summarize(checks):
    counts = {"PASS": 0, "FAIL": 0, "WARN": 0, "NA": 0, "ACK": 0, "PENDING": 0}
    for check in checks:
        counts[check["result"]] = counts.get(check["result"], 0) + 1
    return counts


def summary_text(counts):
    order = ("PASS", "FAIL", "WARN", "NA", "ACK", "PENDING")
    return " ".join(f"{key}={counts[key]}" for key in order if counts.get(key) or key in ("PASS", "FAIL", "WARN"))


RESULT_LABEL = {
    "PASS": "PASS",
    "FAIL": "FAIL",
    "WARN": "WARN(경고)",
    "NA": "해당 없음",
    "ACK": "FAIL→사용자 확인",
    "PENDING": "미확인",
}


def checks_table(checks):
    rows = [
        [c["id"], c["item"], RESULT_LABEL.get(c["result"], c["result"]), c.get("measured", ""), c.get("criterion", "")]
        for c in checks
    ]
    return md_table(["ID", "항목", "결과", "실측", "기준"], rows)


# ---------- 상태·승인 ----------

def state_path(plan_dir):
    return os.path.join(plan_dir, "state.json")


def load_state(plan_dir):
    return load_json(state_path(plan_dir), "state.json")


def save_state(plan_dir, state):
    save_json(state_path(plan_dir), state)


def current_plan_hash(plan_dir):
    path = plan_path(plan_dir)
    if not os.path.isfile(path):
        die(EXIT_INPUT, f"plan.json이 없다: {path}")
    return sha256_file(path)


def latest_approval(state, phase):
    for record in reversed(state.get("approvals", [])):
        if record.get("phase") == phase:
            return record
    return None


def phase_approved(plan_dir, state, phase):
    """구간 승인이 있고, 승인 당시의 plan.json 해시가 지금과 같은지 본다."""
    record = latest_approval(state, phase)
    if not record:
        return False, f"구간 {phase}({PHASE_LABEL[phase]}) 승인 기록이 없다"
    if record.get("plan_sha256") != current_plan_hash(plan_dir):
        return False, f"구간 {phase} 승인 이후 plan.json이 바뀌었다. 재검증하고 다시 승인받는다"
    return True, ""


def require_phase(plan_dir, phase):
    state = load_state(plan_dir)
    ok, reason = phase_approved(plan_dir, state, phase)
    if not ok:
        die(EXIT_GATE, reason + f". state.py approve {phase} 로 기록한 뒤 다시 실행한다")
    return state


def confirmations(state, plan_hash=None):
    """확인 ID → 가장 최근 확인 기록. plan_hash를 주면 그 해시에서 받은 확인만 유효하다."""
    latest = {}
    for record in state.get("confirmations", []):
        if plan_hash is not None and record.get("plan_sha256") != plan_hash:
            continue
        latest[record.get("id")] = record
    return latest
