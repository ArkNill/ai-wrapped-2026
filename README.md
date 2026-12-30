# AI Wrapped 2026 — 3-Axis Local AI Usage Dashboard Template

> **Claude Code · Antigravity · OpenAI Codex CLI** 연간 사용량을 100% 로컬 읽기 전용(READ ONLY)으로 집계하고, 단일 HTML 인터랙티브 대시보드 + 2× Retina 공유용 PNG 스크린샷까지 한 번에 뽑아주는 오픈소스 템플릿입니다.
>
> **Zero external dependencies** for collection & build (Python 3 standard library only) · **Privacy-by-design** (zero prompts, paths, hostnames, secrets, or session UUIDs) · **1-Paste AI Agent Prompt** included.

![Demo Summary Poster](assets/demo_poster.png)

> *위 이미지는 100% 합성 데모 데이터([examples/demo_stats.json](examples/demo_stats.json))로 렌더링한 예시입니다.*

---

## 1. AI 에이전트에게 복붙 1줄로 바로 만들기 (가장 쉬운 방법)

이 레포를 클론한 뒤, 사용 중인 AI 코딩 에이전트(Antigravity · Codex CLI · Claude Code · Cursor 등)에게 [PROMPT_FOR_AI.md](PROMPT_FOR_AI.md)의 프롬프트를 그대로 붙여넣으세요.

```bash
git clone https://github.com/ArkNill/ai-wrapped-2026.git
cd ai-wrapped-2026
# 그다음 PROMPT_FOR_AI.md 내용을 AI 에이전트에 붙여넣기!
```

AI 에이전트가 자동으로:
1. 로컬 CLI 로그(`~/.claude/projects`, `~/.gemini/antigravity-cli/brain`, `~/.codex/sessions`)를 **100% 읽기 전용**으로 스캔하고
2. OpenAI/Codex `input_tokens` 안의 캐시 중복을 자동 보정한 뒤
3. `privacy_audit.py`로 개인정보·경로·시크릿·UUID **0건 PASS**를 검증하고
4. `dashboard.html` 및 공유용 2× Retina PNG(`screenshots/`)를 생성합니다.

---

## 2. 터미널에서 직접 3줄 실행 (Quick Start)

외부 Python 패키지 설치 없이 **Python 3.9+ 표준 라이브러리만**으로 바로 동작합니다.

```bash
# 1) 로컬 로그 읽기 전용 집계 (외부 의존성 0개)
python3 collect_local.py -o data/stats_2026.json

# 2) 단일 파일 HTML 대시보드 생성 (인터넷 연결 불필요, 오프라인 100%)
python3 build_dashboard.py --input data/stats_2026.json --out dashboard.html

# 3) 커뮤니티 공유 전 개인정보·경로·시크릿·UUID 0건 자동 감사
python3 privacy_audit.py data/stats_2026.json dashboard.html
```

### 선택 사항: 2× Retina 공유용 PNG 스크린샷 자동 캡처
Playwright Chromium이 설치되어 있으면 썸네일 포스터(`00_summary_poster.png`)와 섹션별 카드를 2× Retina 고해상도로 일괄 캡처합니다.

```bash
pip install playwright && playwright install chromium
python3 capture_screenshots.py --html dashboard.html --out-dir screenshots
# API 환산 참고치 숨기기:
python3 capture_screenshots.py --hide-api-est
```

### 데모 데이터로 5초 만에 미리보기
```bash
python3 build_dashboard.py --input examples/demo_stats.json --out demo_dashboard.html
# 브라우저에서 demo_dashboard.html 열기
```

![Demo Overview](assets/demo_overview.png)
![Demo Role Radar & Achievements](assets/demo_radar_archetype.png)

---

## 3. 대시보드 주요 구성 (v3 Ultimate Edition)

- **0. 1장 완결 썸네일 포스터 (`00_summary_poster.png`)**: 총 토큰·3축 비율·페르소나 아키타입·월별 미니 차트·8종 업적 배지
- **1. 3축 통합 개요 & 8종 KPI (`01_overview_3axis.png`)**: 총 토큰·출력·캐시 읽기/쓰기·새 입력·캐시 적중률·호출 수·주간/월간/일간 인터랙티브 차트 + 토큰 구성 도넛
- **2. 분기(Q1~Q4) · 월별 추이 & 누적 마일스톤 (`02_quarters_and_months.png`)**: QoQ 성장률 + 사용자 규모에 맞춘 자동 마일스톤 타임라인
- **3. 누적 S-Curve · 7d/30d 이동평균 & Top 10 메가 데이 (`03_growth_velocity_top10.png`)**: 일별 분위수(P25/중앙값/평균/P75/P90/최고) + 상위 10일 랭킹
- **4. 3축 역할 분담 6차원 레이더 · 동시 실행 진화 & 업적 배지 (`04_radar_archetype_swarm.png`)**: 5분 창 기준 주간 동시성 추이 + 8종 업적 자동 판정
- **5. 구독제 3축 심층 비교 & 주력 모델 세대 교체 연대기 (`05_subscriptions_and_model_evo.png`)**
- **6. 주요 기록(Highlights) · 연간 캘린더 히트맵 · 7×24 요일×시간대 생체리듬 (`06_highlights_and_heatmaps.png`)**
- **7. 컨텍스트 깊이 분포 · 캐시 적중 분포 · 세션 파레토 · 인간 스케일 환산 (`07_context_sessions_scale.png`)**
- **8. 모델 출력 속도(Median/P90 tok/s) · HTTP 신뢰성 · CLI 버전 연대기** *(프록시 텔레메트리가 있는 경우 자동 활성화, 로컬 JSONL 단독 시 자동 숨김 — Graceful Degradation)*
- **9. 5대 Tool DNA 행동 프로파일 · 통합 도구 랭킹 & 모델 랭킹 (`09_tools_dna_and_models.png`)**
- **10. 구독제 ROI 인터랙티브 시뮬레이터 & 하네스 텔레메트리 (`10_harness_quota_roi.png`)**

---

## 4. 토큰 정규화 규격 (중복 뻥튀기 방지)

서로 다른 AI CLI의 토큰 필드를 공정하게 합산하기 위해 아래 계약을 강제합니다 ([schema/stats_schema.md](schema/stats_schema.md)):

| Provider | `uncached_in` (신규 입력) | `cache_write` | `cache_read` | 비고 |
|---|---|---|---|---|
| **Claude Code** | `input_tokens` | `cache_creation_input_tokens` | `cache_read_input_tokens` | `message.id` 기준 스트리밍 중복 제거 |
| **Antigravity** | `input_tokens` | `0` | `cache_read_tokens` | `transcript_full.jsonl` 우선(`transcript.jsonl` 폴백) |
| **Codex CLI** | `max(0, input_tokens - cached_input_tokens)` | `0` | `cached_input_tokens` | **OpenAI Responses API 캐시 중복 차감 필수** + 중복 이벤트 제거 |

Cursor, Cline, Windsurf, OpenCode, Gemini CLI, 로컬 vLLM 등 다른 도구를 함께 쓰고 계신다면 [schema/stats_schema.md](schema/stats_schema.md) 규격에 맞춰 JSON을 합산하면 대시보드에 바로 반영됩니다.

---

## 5. 프라이버시 & 읽기 전용 원칙

1. **100% READ ONLY**: 모든 수집기는 로컬 로그 파일을 읽기 전용으로만 열며 원본을 절대 수정하거나 삭제하지 않습니다.
2. **제로 PII / 제로 시크릿**: 프롬프트 본문, 세션 제목, 작업 경로, 호스트명, 이메일, API 키, 세션 UUID를 결과 JSON/HTML에 단 1건도 출력하지 않으며, MCP 외부 도구명(`mcp__*`)도 자동 마스킹합니다.
3. **자동 감사 게이트**: `python3 privacy_audit.py data/stats_2026.json dashboard.html`로 유출 0건을 확인한 뒤 공유하세요.
4. **`.gitignore` 기본 보호**: `data/`, `dashboard.html`, `screenshots/`는 `.gitignore`에 등록되어 실수로 개인 통계를 커밋하는 사고를 방지합니다.

---

## 6. 프로젝트 구조 & 테스트

```text
.
├── collect_local.py                # 표준 라이브러리 100% 로컬 로그 수집기 (RO)
├── build_dashboard.py              # 단일 파일 HTML v3 대시보드 빌더 (Graceful Degradation)
├── capture_screenshots.py          # Playwright 2x Retina 섹션별 PNG 캡처기
├── privacy_audit.py                # PII · 경로 · 시크릿 · UUID 0건 자동 감사기
├── PROMPT_FOR_AI.md                # AI 코딩 에이전트 복붙용 한/영 1줄 프롬프트
├── collectors/
│   └── collect_llm_relay_pg.py     # 선택: llm-relay PostgreSQL RO 수집기 (속도·쿼터·하네스 확장)
├── schema/
│   └── stats_schema.md             # 타 AI CLI/IDE 변환용 표준 JSON 스키마
├── examples/
│   ├── demo_stats.json             # 100% 합성 익명 데모 데이터
│   └── generate_demo_stats.py      # 합성 데모 데이터 생성기
├── tests/
│   └── test_collect_local.py       # 표준 라이브러리 unittest 스위트
├── assets/                         # 합성 데모 미리보기 이미지
└── LICENSE                         # MIT + NO CLAUDE License (MITNC-1.0)
```

### 단위 테스트 실행
```bash
python3 -m unittest discover -s tests -v
```

---

## English Summary

**AI Wrapped 2026** is a strictly **READ-ONLY**, zero-dependency Python template that aggregates your local AI coding CLI transcripts (**Claude Code**, **Antigravity**, **OpenAI Codex CLI**) into a single self-contained dark HTML dashboard and shareable 2× Retina PNG cards.

- **Zero external dependencies** for collection & HTML build (Python 3 stdlib only).
- **Accurate token normalization**: automatically subtracts `cached_input_tokens` from OpenAI/Codex `input_tokens` so cache reads are never double-counted.
- **Privacy-clean by default**: exports zero prompts, titles, file paths, hostnames, emails, secrets, or session UUIDs — verified by `python3 privacy_audit.py`.
- **1-paste AI agent prompt**: copy the English prompt in [PROMPT_FOR_AI.md](PROMPT_FOR_AI.md) into your AI coding agent, or run:

```bash
python3 collect_local.py -o data/stats_2026.json
python3 build_dashboard.py --input data/stats_2026.json --out dashboard.html
python3 privacy_audit.py data/stats_2026.json dashboard.html
```

---

## License

Licensed under the **MIT + NO CLAUDE License (`MITNC-1.0`)**. See [LICENSE](LICENSE) for full terms.
