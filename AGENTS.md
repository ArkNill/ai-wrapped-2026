# AI Agent Autonomous Execution Guide (`AGENTS.md`)

When a user points you to this repository (`https://github.com/ArkNill/ai-wrapped-2026`) and asks to generate their **2026 AI Wrapped dashboard** and **shareable high-res PNG images** (for communities, blogs, or SNS), follow this exact protocol.

**Goal**: Zero guesswork, zero unsafe scans, zero privacy leaks, minimal user questions (0 questions when logs are auto-detected).

---

## 1. Hard Safety & Privacy Invariants (NEVER VIOLATE)

1. **100% READ ONLY on user logs/DBs**: Never modify, vacuum, move, or delete any file under `~/.claude`, `~/.gemini`, `~/.codex`, `~/.local/share/opencode`, `~/.lmstudio`, VS Code/Cursor `globalStorage`, `webui.db`, or `~/Downloads`.
2. **Never read raw prompt/secret contents directly**: Do NOT inspect conversation transcripts, `.env`, `~/.ssh`, API keys, or credentials. Always use `run_wrapped.py` / `collect_local.py`, which aggregates strictly numerical counts, timestamps, sanitized model names, and canonical tool names.
3. **Never run unbounded filesystem scans**: Do NOT run `find /` or broad `find ~`. Use `python3 run_wrapped.py --discover --json` (bounded, <0.3s, RO).
4. **Mandatory Privacy Gate**: Never skip `privacy_audit.py`. `run_wrapped.py` enforces it automatically and halts with exit code `4` if any PII/path/secret/UUID is found.
5. **Local-only**: Never upload, commit, or push the user's `data/stats_2026.json`, `dashboard.html`, or `screenshots/`.

---

## 2. Exact Autonomous Protocol (2 Commands)

If this repository is not yet cloned locally, clone it first into a clean local folder (e.g. `git clone https://github.com/ArkNill/ai-wrapped-2026.git && cd ai-wrapped-2026`).

### Step 1 — Fast Read-Only Environment Discovery (<0.3s, writes nothing)
```bash
python3 run_wrapped.py --discover --json
```
Inspect the returned JSON fields:
- `detected_source_ids`: auto-detected local sources (`cc`, `agy`, `codex`, `opencode`, `cline`, `lmstudio`)
- `optional_candidates`: detected `webui.db` or `~/Downloads` CSV/ZIP exports (`openrouter`, `deepseek`, `litellm`, `openwebui`)
- `playwright.ready`: whether Playwright + Chromium is installed for CLI PNG capture
- `recommended_command`: ready-to-run Step 2 command

### Step 2 — Decision Tree (Minimize Questions!)
- **Case A (`has_any_auto_source == true` and `optional_candidates` is empty)**:
  Run Step 3 immediately with **0 questions**:
  ```bash
  python3 run_wrapped.py --json
  ```
- **Case B (`optional_candidates` is non-empty)**:
  Include detected OpenRouter/DeepSeek/LiteLLM/OpenWebUI candidates cleanly in one shot:
  ```bash
  python3 run_wrapped.py --include-detected-downloads --json
  ```
  *(If the user explicitly named specific CSV/DB paths in their prompt, pass them via `--openrouter-csv`, `--deepseek-csv`, `--openwebui-db`, `--litellm-csv`, `--custom-jsonl`.)*
- **Case C (`has_any_source == false` — nothing detected)**:
  Ask the user **ONE concise question** listing supported inputs they might have (`--openwebui-db`, `--openrouter-csv`, `--deepseek-csv`, `--litellm-csv`, `--custom-jsonl`, `--opencode-dir`, `--claude-dir`, `--codex-dir`, `--lmstudio-dir`), and mention they can preview immediately with `python3 run_wrapped.py --demo homelab --json`.

### Step 3 — Verify Result & Handle Exit Codes

| Exit Code | JSON `status` | Meaning & Required Action |
|---|---|---|
| `0` | `"ok"` | **Done!** HTML built, `privacy_audit` 0 findings PASS, high-res 2× community-ready split PNGs saved in `screenshots/`. Report summary & file paths. |
| `0` | `"ok_browser_studio"` | **HTML Done & Privacy PASS**, Playwright/Chromium not installed. Do NOT auto-install packages without user permission. Tell the user they can open `dashboard.html` in Chrome/Edge and click **`📸 카드 선별 스튜디오`** for zero-install native 2×/3× PNG/WebP export — OR ask if they want Playwright installed. |
| `3` | `"no_data"` | Sources existed but had 0 records in target `--year`. Check if user wants a different `--year` or explicit paths. |
| `4` | `"privacy_failed"` | **HARD STOP.** Inspect `privacy_audit.stats_findings` / `html_findings` (categories only), fix the leak, and re-run until exit code `0`. |
| `2` / `5` | `"error"` | Check `stage` and `message` in JSON output and resolve before retrying. |

---

## 3. Optional Customization Flags (When User Asks)

- **Different layout preset**: `--screenshots community` (default, 900px 1-col 2× split@2200px), `community2` (1080px 2-col), `mobile` (740px), `wide` (1360px), `sections` (all 11 sections), `both`, or `none`.
- **Balanced split vs single image**: `--split-height 2200` (default, automatically chooses balanced part count to prevent recompression), `--split-count 2` (or `3`/`4` for exact height-balanced N-part split), or `--split-height 0` (single tall PNG).
- **Specific cards**: First run `python3 capture_screenshots.py --html dashboard.html --list-cards --json-summary`, then pass `--cards poster,quarters,models_rank,roi` (or `preset:community` / `preset:homelab` / `preset:core3` / `preset:hardcore` / `all`).
- **Hide API USD estimates**: Add `--hide-api-est`.
- **Split OpenCode by backend provider**: Add `--opencode-split-provider` (separates local Ollama/llama.cpp vs OpenRouter/DeepSeek).
- **Timezone**: Default `+9` (KST); override with `--tz-offset` (e.g. `0` for UTC, `-8` for PST).

---

## 4. Final Response Format to User

Report concisely using the JSON returned by `run_wrapped.py --json`:
1. **Headline Stats**: Total tokens, calls, active days, longest streak, cache hit %, output tokens, median `tok/s` (if local), and provider shares.
2. **Privacy Audit**: Confirm `PASS (0 findings)`.
3. **Output Files**: Exact paths to `dashboard.html` and every generated PNG (with resolution & size).
4. **Customization Tip**: Remind the user they can open `dashboard.html` in Chrome/Edge and click **`📸 카드 선별 스튜디오`** to cherry-pick, drag-reorder, adjust 1-col/2-col widths, and export native 2×/3× PNG/WebP images directly.
