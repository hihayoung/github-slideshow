# 설치와 실행 환경

## 요구 사항

- Python 3.9 이상(표준 라이브러리만 사용, 추가 설치 없음)
- `bash`(테스트 실행기 `tests/run_tests.sh`에만 필요)
- 게시값 자동 조회에만 네트워크가 필요하다. 네트워크가 없으면 붙여넣기 입력으로 진행한다.

## 설치 위치

스킬 폴더 `shortform-seo-planner/`를 통째로 아래 위치에 둔다. 폴더 이름은 SKILL.md의 `name`과 같아야 한다.

| 도구 | 사용자 전역 위치 | 프로젝트 전용 위치 | 확인 상태 |
|---|---|---|---|
| Claude Code | `~/.claude/skills/` | `<프로젝트>/.claude/skills/` | 이 스킬을 만든 환경에서 인식 확인 |
| Gemini CLI | `~/.gemini/skills/` | `<프로젝트>/.gemini/skills/` | Gemini CLI 문서 기준(2026-11-28 검색 확인) |
| Codex CLI | `~/.agents/skills/` | `<프로젝트>/.agents/skills/` | Codex 문서 기준(2026-11-28 검색 확인). `~/.codex/skills/`는 이전 위치 |

Gemini CLI도 `~/.agents/skills/`를 읽는다는 2차 자료가 있으나 공식 문서에서 확인하지는 못했다. 여러 도구에서 같이 쓰려면 한 곳에 두고 나머지는 심볼릭 링크로 연결한다.

## zip으로 설치

```bash
# macOS / Linux
mkdir -p ~/.claude/skills
unzip -o shortform-seo-planner.zip -d ~/.claude/skills/
python3 ~/.claude/skills/shortform-seo-planner/scripts/state.py doctor
```

```powershell
# Windows PowerShell
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
Expand-Archive -Force shortform-seo-planner.zip "$HOME\.claude\skills"
python "$HOME\.claude\skills\shortform-seo-planner\scripts\state.py" doctor
```

다른 도구에서도 쓰려면(macOS / Linux):

```bash
mkdir -p ~/.gemini/skills ~/.agents/skills
ln -s ~/.claude/skills/shortform-seo-planner ~/.gemini/skills/shortform-seo-planner
ln -s ~/.claude/skills/shortform-seo-planner ~/.agents/skills/shortform-seo-planner
```

## 설치 확인

```bash
python3 ~/.claude/skills/shortform-seo-planner/scripts/state.py doctor      # 마지막 줄: doctor: OK
python3 ~/.claude/skills/shortform-seo-planner/scripts/lint_skill.py        # 요약: FAIL=0
bash ~/.claude/skills/shortform-seo-planner/tests/run_tests.sh              # 마지막 줄: RESULT: PASS
```

테스트는 30초쯤 걸린다. 5초 타임아웃 동작을 실제로 기다려 확인하는 테스트가 들어 있기 때문이다.

## 환경에 따른 메모

- Windows에서 `python3` 명령이 없으면 `python`으로 바꿔 실행한다.
- 회사 프록시 뒤에서는 표준 환경 변수(`HTTPS_PROXY`)가 설정돼 있으면 자동 조회가 그 프록시를 쓴다. 조회가 막히면 종료 코드 4가 나오고 붙여넣기로 전환된다.
- `SSP_ALLOW_HOSTS` 환경 변수는 테스트용이다. 쉼표로 적은 호스트를 플랫폼 주소 검사에서 통과시킨다. 평소에는 설정하지 않는다.
- 플랫폼 한도가 바뀌면 `scripts/limits.json`과 `references/platform-limits.md`를 함께 고친다.
