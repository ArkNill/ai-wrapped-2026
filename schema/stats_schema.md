# Standard Stats JSON Schema (`stats_2026.json`, v2 Universal & Homelab)

Any custom collector (Subscription CLIs, OpenCode, Cline/Roo, LM Studio, Open WebUI, OpenRouter, DeepSeek, LiteLLM, local `vLLM`/`llama-server` proxies, etc.) can feed `build_dashboard.py` simply by emitting this JSON shape. **100% backward compatible with v1 (`cc`/`agy`/`codex`) JSONs.**

## Token Normalization Contract (CRITICAL)
To compare subscription CLIs, local servers, and API gateways fairly without 2× cache inflation:
- **`uncached_in`**: Prompt tokens that missed cache.
  - Claude Code / Anthropic: `input_tokens` (already excludes cache)
  - Antigravity / Gemini: `input_tokens` (already excludes `cache_read_tokens`)
  - OpenAI / Codex / OpenRouter / LiteLLM / Open WebUI: `max(0, prompt_tokens - cached_tokens)` (**must subtract!**)
  - DeepSeek API CSV/usage: `prompt_cache_miss_tokens` (already separated from `prompt_cache_hit_tokens`)
  - OpenCode (`opencode.db`): disambiguates `part(step-finish)` vs `message.data.tokens` (no 2× count) and verifies `reasoning`/`cache` against `tokens.total`.
- **`cache_write`**: Cache creation tokens (`0` when provider does not bill/log cache creation separately)
- **`cache_read`**: Prompt/KV cache read tokens
- **`output`**: Completion tokens (includes reasoning/thinking when not separated)
- **`total`**: `uncached_in + cache_write + cache_read + output`
- **`cache_hit_pct`**: `cache_read / (uncached_in + cache_write + cache_read) * 100`

## Top-Level Keys (v2 Extensions Highlighted)
| Key | Required | Notes |
|---|---|---|
| `meta` | Yes | `schema_version` (`2`), `year`, `generated_at_kst`, `first_active_date`, `last_active_date`, `has_hourly_timestamps` (bool), `provider_order` (`string[]`), `provider_meta` (`{id: {name, short, color, kind, range}}`), `cc_archive_available` (bool) |
| `summaries.full_2026` | Yes | `totals` (incl. `api_usd_est`, `actual_usd`), `providers` (dynamic keys + legacy `cc`/`agy`/`codex` compatible), `quarters`/`monthly`/`weekly` (each supports `by_provider`), `milestones`, `streaks`, `busiest_day_*`, `velocity_series`, `top10_days`, `daily_quantiles` |
| `summaries.pg_only` | Yes | Same shape as `full_2026` (alias `full_2026` when no split archive exists) |
| `daily_series` | Yes | Daily spine from `YYYY-01-01` to latest date with `{date, dow, week, quarter, by_provider: {id: {...}}, med_tps}` |
| `heatmap_7x24` | Yes | `7 × 24` matrix (`dow 0=Mon..6=Sun`, `hour 0..23`) of `{calls, tokens, by_provider}` (gracefully hidden when `has_hourly_timestamps=false`) |
| `models` | Yes | Array of `{provider, model, calls, sessions, first_date, last_date, uncached_in, cache_write, cache_read, output, total, med_tps, p90_tps, api_usd_pg, actual_usd}` |
| `tools` | Yes | `{canonical_top, raw_top, total_tool_calls}` (`0` auto-hides Tools panel and expands Top Models) |
| `distributions` | Yes | `context_depth`, `cache_efficiency`, `session_depth`, `circadian`, `monthly_model_evolution`, `weekly_concurrency`, `tool_dna`, `radar_3axis` (dynamic provider series), `cc_versions` (`[]` auto-hides) |
| `archetype` | Yes | `{badge, title, subtitle, unlocked_count, total_count, achievements[]}` |
| `highlights` | Yes | `concurrency_top5`, `session_records`, `peak_slot_tokens`, `active_hours_pg`, `subagents`, `max_subagent_fanout` |
| `speed_and_reasoning` | Yes | `overall: {med_tps, p90_tps, samples}`, `by_provider`, `total_reasoning_tokens`, `model_speed_rank` (`[]` auto-hides Section 8; non-empty shows local GPU/server speed ranking even without HTTP latency) |
| `harness_telemetry` | Optional | `null` auto-hides Harness/Quota cards while keeping the 3-mode Interactive ROI Simulator (Subscription / Local Homelab Electricity / Actual API Spend) |

## Privacy Contract
Must pass `python3 privacy_audit.py data/stats_2026.json dashboard.html` with **0 findings**:
no prompts, no session titles, no filesystem paths (including local `.gguf` directory prefixes!), no emails, no secrets, no private IPs, no raw session UUIDs.
