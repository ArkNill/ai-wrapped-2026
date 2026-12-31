# AI Wrapped 2026 — Universal, Homelab & LLM-First Dashboard Template

> **구독제 CLI(Claude Code · Antigravity · Codex)** 뿐만 아니라 **로컬 홈랩(OpenCode · Cline/Roo · LM Studio · Open WebUI · LiteLLM · 로컬 프록시)** 및 **API 게이트웨이(OpenRouter · DeepSeek)** 사용량까지 100% 로컬 읽기 전용(READ ONLY)으로 집계해, **단일 오프라인 HTML 대시보드 + 커뮤니티·블로그 최적화 네이티브 2×/3× 고화질 PNG**를 생성하는 오픈소스 템플릿입니다.
>
> **LLM-First 자동 완주** (`AGENTS.md` · `llms.txt` · `run_wrapped.py`) · **Zero dependencies** (Python 3 표준 라이브러리만 사용) · **Privacy-by-design** (프롬프트·경로·GGUF 폴더명·시크릿·UUID 0건 자동 하드 게이트) · **HTML 내장 Card Export Studio** (0-설치).

---

## 🤖 가장 쉬운 사용법: AI 에이전트에게 이 링크만 던져주세요 (LLM-First)

직접 CLI 옵션을 외울 필요 없습니다. 사용 중인 AI 코딩 에이전트(**Antigravity · Codex CLI · OpenCode · Cline/Roo · Cursor · Claude Code** 등)에 아래 **1줄**만 붙여넣으세요:

```text
https://github.com/ArkNill/ai-wrapped-2026 레포의 AGENTS.md 지침대로 내 로컬 AI 사용 기록을 읽기 전용으로 분석해서 2026 총결산 대시보드(dashboard.html)와 공유용 고화질 PNG 이미지를 만들어줘.
```

레포에 내장된 [AGENTS.md](AGENTS.md) · [llms.txt](llms.txt) · [run_wrapped.py](run_wrapped.py) 덕분에 AI가 아래 단계를 **2번의 명령으로 무오류 자동 완주**합니다:
1. `python3 run_wrapped.py --discover --json` — 로컬 로그·DB·`~/Downloads` CSV/ZIP을 0.3초 만에 읽기 전용 탐지
2. `python3 run_wrapped.py --json` — 수집 → HTML 빌드 → **프라이버시 자동 감사(0건 미통과 시 즉시 중단)** → 커뮤니티 공유용 2× 분할 PNG 생성(Playwright 미설치 시 0-설치 브라우저 스튜디오 안내로 자동 폴백)

*(더 많은 한/영 프롬프트 예시는 [PROMPT_FOR_AI.md](PROMPT_FOR_AI.md) 참고)*

![Homelab Demo Summary Poster](assets/demo_homelab_poster.png)
![Subscription Demo Summary Poster](assets/demo_poster.png)

> *위 이미지들은 100% 합성 데모 데이터([examples/demo_homelab_stats.json](examples/demo_homelab_stats.json), [examples/demo_stats.json](examples/demo_stats.json))로 렌더링한 예시입니다.*

---

## 1. 터미널 원샷 실행 (Quick Start · 0-설치)

Python 3.9+ 표준 라이브러리만으로 바로 실행됩니다.

```bash
git clone https://github.com/ArkNill/ai-wrapped-2026.git
cd ai-wrapped-2026

# 1) 환경 탐지 (0.3초 · 100% RO · 파일 생성 없음)
python3 run_wrapped.py --discover

# 2) 원샷 풀 파이프라인 (수집 → HTML 빌드 → 프라이버시 자동 감사 → 공유용 2× 분할 PNG)
python3 run_wrapped.py

# 2-B) Downloads 폴더의 OpenRouter/DeepSeek CSV·ZIP 및 Open WebUI DB까지 자동 포함:
python3 run_wrapped.py --include-detected-downloads

# 3) 로그가 없어도 합성 데모로 3초 만에 전체 파이프라인 체험:
python3 run_wrapped.py --demo homelab --html-out demo_homelab.html
```

### 개별 스크립트 수동 실행 (고급 사용자)
```bash
# 1) 수집 (로컬 홈랩 + OpenRouter/DeepSeek CSV/ZIP 결합 예시)
python3 collect_local.py \
  --openwebui-db ~/open-webui/data/webui.db \
  --openrouter-csv ~/Downloads/openrouter_activity_2026.csv \
  --deepseek-csv ~/Downloads/deepseek_usage_2026.zip \
  --opencode-split-provider \
  -o data/stats_2026.json

# 2) 단일 파일 HTML 대시보드 생성 (오프라인 100%)
python3 build_dashboard.py --input data/stats_2026.json --out dashboard.html

# 3) 개인정보·경로·GGUF 폴더명·시크릿·UUID 0건 자동 감사
python3 privacy_audit.py data/stats_2026.json dashboard.html
```

---

## 2. 지원 백엔드 & 로컬 홈랩 수집 현황

| 구분 | 도구 / 서비스 | 기본 경로 / 입력 옵션 | 수집 방식 (100% RO) | 주요 추출 지표 |
|---|---|---|---|---|
| **로컬 에이전트** | **OpenCode** | `~/.local/share/opencode/opencode.db` (`--opencode-dir`, `--opencode-split-provider`) | SQLite RO · Export JSON | 로컬(`Ollama`/`llama.cpp`/`vLLM`)·API 통합 토큰, 캐시, 추론, 도구 DNA, 세션 |
| **로컬 에이전트** | **Cline / Roo Code** | VS Code/Cursor `globalStorage/*/tasks/*/ui_messages.json` (`--cline-dir`) | JSON RO | 토큰, 캐시, 실제 과금(`cost`), 도구 DNA, 세션 |
| **로컬 GUI** | **LM Studio** | `~/.lmstudio/conversations/**/*.json` (`--lmstudio-dir`) | JSON RO | 토큰, **실측 GPU `tok/s` 속도 랭킹**, 로컬 모델별 집계 |
| **셀프호스팅 웹UI** | **Open WebUI** | `--openwebui-db /path/to/webui.db` (또는 내보낸 `chats.json`) | SQLite RO · JSON | 토큰, **Ollama `eval_duration` 실측 `tok/s`**, 모델별 집계 |
| **API 게이트웨이** | **OpenRouter** | `--openrouter-csv activity.csv` (`openrouter.ai/activity` CSV 내보내기) | CSV RO | 일간/월간 토큰, 캐시·추론, **실제 과금(`actual_usd`)** |
| **API 플랫폼** | **DeepSeek API** | `--deepseek-csv usage.zip` (`platform.deepseek.com/usage` CSV/ZIP 직접 입력) | CSV / ZIP RO | `cache_hit`/`cache_miss` 무중복 분리, **실제 과금(`actual_usd`)** |
| **로컬 게이트웨이** | **LiteLLM Proxy** | `--litellm-csv LiteLLM_SpendLogs.csv` (`--litellm-split-local`) | CSV / JSONL RO | 프록시 토큰, 비용, `response_time` 기반 `tok/s` |
| **커스텀 로컬 서버** | **vLLM / llama-server** | `--custom-jsonl usage.jsonl` *(단독 추론 엔진은 기본 히스토리 DB가 없으므로 프록시/래퍼 로그 입력)* | JSONL RO | 정규화 또는 OpenAI `usage` 형식 JSONL + `tps` |
| **구독제 CLI** | **CC · AGY · Codex** | `~/.claude`, `~/.gemini/antigravity-cli`, `~/.codex` (환경변수 `CLAUDE_CONFIG_DIR`/`AGY_HOME`/`CODEX_HOME` 포함 자동 감지) | JSONL RO | 토큰, 캐시 정규화, 사고/추론, 도구 DNA, 병렬 스웜 |

> **로컬 추론 엔진(`Ollama` / `llama-server` / `vLLM`) 참고**: 추론 엔진 단독은 기본적으로 과거 일자별 토큰 DB를 디스크에 저장하지 않습니다. 앞단에 **OpenCode · Cline/Roo · LM Studio · Open WebUI · LiteLLM**을 물려 쓰셨다면 지금 당장 2026년 기록을 뽑을 수 있습니다.

---

## 3. 대시보드 & 고화질 카드 이미지 스튜디오 (v3.4)

### 0-설치 브라우저 내장 Card Export Studio
생성된 `dashboard.html`을 Chrome/Edge에서 열고 상단 **`📸 카드 선별 스튜디오`** 버튼을 누르면 Playwright 설치 없이도 원하는 카드만 골라 바로 고화질 이미지를 추출할 수 있습니다:
- **네이티브 2×/3× HiDPI 래스터화**: 1× 업스케일이 아닌 SVG/CSS 네이티브 고배율 래스터화 + 불투명 RGB 경량 출력으로 한글·숫자·SVG 차트가 또렷하게 저장됩니다.
- **높이 기준 균등 분할(`1장` / `2·3·4장 균등` / `자동 균등`)**: 초장문 통짤 업로드 시 커뮤니티·SNS 서버의 강제 리사이즈/재압축을 막고, 선택한 카드 순서를 유지한 채 각 장의 높이가 가장 균형 잡히도록 자동 분할 저장합니다(`카드별 개별 저장` 지원).
- **자유로운 선별·정렬·판형 리플로우**: 최대 30개 독립 카드 클릭 선별 + 단일 카드 즉시 저장 · `✨ 자동 정렬(스토리+2단 스마트 빈패킹)` ↔ `✋ 직접 순서(드래그/↑↓/카드별 전폭·반폭 전환)` · 커뮤니티 최적 `900px` 1단 / `1080px` 2단 / 모바일 `740px` / 와이드 `1360px` / `PNG·WebP` / `Playwright CLI 명령 복사`.

### 선택 사항: Playwright CLI 자동 캡처
```bash
pip install playwright && playwright install chromium

# 커뮤니티 최적(900px 1단 2× · 2200px 자동 분할) 캡처:
python3 capture_screenshots.py --html dashboard.html --preset community --cards preset:community --split-height 2200 --out-dir screenshots

# 커뮤니티 2단(1080px) / 전체 11섹션 일괄 캡처 / 사용 가능 카드 목록:
python3 capture_screenshots.py --html dashboard.html --preset community2 --cards poster,quarters,models_rank,tools_dna,roi --split-height 2200
python3 capture_screenshots.py --html dashboard.html --out-dir screenshots
python3 capture_screenshots.py --html dashboard.html --list-cards
```

### 기타 핵심 대시보드 기능
- **동적 N축 프로바이더 UI**: 감지된 백엔드에 맞춰 필터 버튼·스택 차트·레이더·심층 카드 자동 구성.
- **3모드 인터랙티브 ROI 시뮬레이터**: **로컬 전기세 모드**(소비전력 `W` × 가동시간 × `원/kWh`) · **API 실지출 모드**(`actual_usd`) · **구독제 ROI 모드**.
- **Graceful Degradation**: 일간 CSV 전용 시 7×24 히트맵 자동 안내 · 도구 호출 0건 시 Top Models 전폭 확장 · `tok/s` 실측 시 로컬 GPU 모델별 출력 속도 랭킹(Median·P90) 자동 활성화.

---

## 4. 프라이버시 & 자동 테스트

- **100% READ ONLY**: 모든 SQLite DB(`?mode=ro`), JSONL, CSV/ZIP은 읽기 전용으로만 접근합니다.
- **로컬 GGUF 경로 자동 익명화**: `/home/<user>/models/Qwen3.5-27B.gguf` 같은 절대 경로가 로그에 남아도 파일명(`Qwen3.5-27B.gguf`)만 남깁니다.
- **자동 감사 & 단위 테스트**:
```bash
python3 -m unittest discover -s tests -v
python3 privacy_audit.py data/stats_2026.json dashboard.html
```

---

## License

Licensed under the **MIT + NO CLAUDE License (`MITNC-1.0`)**. See [LICENSE](LICENSE) for full terms.
