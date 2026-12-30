# AI 에이전트에게 그대로 복붙하는 1줄 실행 프롬프트

이 레포를 클론한 폴더에서 사용 중인 AI 코딩 에이전트(Antigravity · Codex CLI · Claude Code · Cursor 등)에게 아래 프롬프트를 그대로 붙여넣어 주세요.

---

## 한국어 프롬프트 (복붙용)

```text
이 레포의 README.md와 collect_local.py, build_dashboard.py, privacy_audit.py를 읽고, 내 로컬 환경의 AI CLI 사용 로그(~/.claude, ~/.gemini/antigravity-cli, ~/.codex 등 읽기 전용)를 분석해서 나의 2026 연간 총결산 대시보드(dashboard.html)와 공유용 PNG 스크린샷을 만들어줘.

반드시 지킬 규칙:
1. 모든 원본 로그·DB는 100% 읽기 전용(READ ONLY)으로만 접근하고 절대 수정/삭제하지 마.
2. 프롬프트 내용, 세션 제목, 파일 경로, 호스트명, 이메일, API 키, 세션 UUID는 결과 JSON/HTML에 단 1건도 넣지 말고, 완료 후 반드시 `python3 privacy_audit.py data/stats_2026.json dashboard.html`로 PASS를 확인해.
3. Codex(OpenAI Responses API) 로그는 `input_tokens` 안에 `cached_input_tokens`가 포함되어 있으므로 반드시 `uncached_in = max(0, input_tokens - cached_input_tokens)`로 보정해 중복 뻥튀기를 막아줘.
4. 내 환경에 Cursor/Gemini CLI/OpenCode 등 다른 도구 로그도 있다면 `schema/stats_schema.md` 규격에 맞춰 추가로 합산해줘도 좋아.
5. `dashboard.html` 생성 후 Playwright가 있으면 `capture_screenshots.py`로 2x Retina PNG(썸네일 포스터 + 섹션별 카드)까지 뽑아주고, 최종 파일 경로와 핵심 요약 숫자를 알려줘.
```

---

## English Prompt (Copy & Paste)

```text
Read README.md, collect_local.py, build_dashboard.py, and privacy_audit.py in this repo. Scan my local AI CLI transcripts (Claude Code / Antigravity / Codex, strictly READ ONLY) to generate my 2026 AI Wrapped dashboard (dashboard.html) and shareable 2x Retina PNG screenshots.

Hard rules:
1. Strictly READ ONLY on all logs/DBs — never modify or delete source files.
2. Export zero prompts, titles, file paths, hostnames, emails, secrets, or session UUIDs. Verify with `python3 privacy_audit.py data/stats_2026.json dashboard.html`.
3. Normalize OpenAI/Codex `input_tokens` by subtracting `cached_input_tokens` so cache reads are never double-counted.
4. If Playwright is available, run `capture_screenshots.py` to generate the summary poster and per-section PNG cards.
```
