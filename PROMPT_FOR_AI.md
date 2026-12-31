# AI 에이전트에게 그대로 던져주는 실행 프롬프트 (LLM-First v3.4)

이 레포에는 에이전트 전용 지침서([AGENTS.md](AGENTS.md)), 인덱스([llms.txt](llms.txt)), 원샷 파이프라인([run_wrapped.py](run_wrapped.py))이 내장되어 있어 **GitHub 링크 1줄만 AI 코딩 에이전트(Antigravity · Codex CLI · OpenCode · Cline/Roo · Cursor · Claude Code 등)에게 붙여넣으면** 탐지 → 읽기 전용 수집 → HTML 대시보드 빌드 → 프라이버시 자동 감사 → 공유용 2× 고화질 PNG 생성까지 자동으로 완주합니다.

---

## 1. 가장 간단한 방법 — GitHub 링크만 1줄 던지기 (권장)

### 한국어 (복붙 1줄)
```text
https://github.com/ArkNill/ai-wrapped-2026 레포의 AGENTS.md 지침대로 내 로컬 AI 사용 기록을 읽기 전용으로 분석해서 2026 총결산 대시보드(dashboard.html)와 공유용 고화질 PNG 이미지를 만들어줘.
```

### English (1-line copy & paste)
```text
Follow AGENTS.md in https://github.com/ArkNill/ai-wrapped-2026 to analyze my local AI usage logs (strictly read-only), run the mandatory privacy audit, and generate my 2026 AI Wrapped dashboard (dashboard.html) and high-res shareable PNG images.
```

---

## 2. OpenRouter / DeepSeek CSV나 Open WebUI DB를 함께 포함하고 싶을 때

### 한국어
```text
https://github.com/ArkNill/ai-wrapped-2026 레포의 AGENTS.md대로 2026 AI 총결산을 만들어줘.
먼저 `python3 run_wrapped.py --discover --json`으로 내 환경과 Downloads 폴더의 OpenRouter/DeepSeek CSV·ZIP, Open WebUI DB까지 탐지한 뒤, 발견된 소스를 모두 합쳐 `python3 run_wrapped.py --include-detected-downloads --json`으로 대시보드 + 프라이버시 감사 + 커뮤니티 공유용 2× 분할 PNG까지 뽑아줘.
(추가 파일 경로가 있다면: --openwebui-db /경로/webui.db --openrouter-csv /경로/activity.csv)
```

### English
```text
Follow AGENTS.md in https://github.com/ArkNill/ai-wrapped-2026. First run `python3 run_wrapped.py --discover --json` to detect all local CLI/homelab logs plus any OpenRouter/DeepSeek CSV/ZIP or Open WebUI DB exports, then run `python3 run_wrapped.py --include-detected-downloads --json` to build dashboard.html, verify 0 privacy findings, and export high-res shareable PNGs.
```

---

## 3. Playwright 없이 브라우저에서 직접 고화질 이미지 뽑기 (0-설치)

Playwright가 설치되어 있지 않아도 `run_wrapped.py`가 `dashboard.html`을 안전하게 생성합니다.
생성된 `dashboard.html`을 **Chrome / Edge**에서 열고 우측 상단 **`📸 카드 선별 스튜디오`** 버튼을 누르면:
- 최대 30개 독립 카드 클릭 선별 · 드래그 순서 변경 · 1단/2단 스마트 배치
- **커뮤니티 최적(900px · 2200px 자동 분할 · 네이티브 2×/3× 고화질 PNG/WebP)** 즉시 저장!
