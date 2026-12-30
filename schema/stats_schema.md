# Standard Stats JSON Schema (`stats_2026.json`)

Any custom collector (Cursor, Cline, Windsurf, OpenCode, Gemini CLI, local vLLM/llama.cpp proxy, etc.) can feed `build_dashboard.py` simply by emitting this JSON shape.

## Token Normalization Contract (CRITICAL)
To compare providers fairly without 2× cache inflation:
- **`uncached_in`**: Prompt tokens that missed cache.
  - Claude Code / Anthropic: `input_tokens` (already excludes cache)
  - Antigravity / Gemini: `input_tokens` (already excludes `cache_read_tokens`)
  - OpenAI / Codex Responses API: `max(0, input_tokens - cached_input_tokens)` (**must subtract!**)
- **`cache_write`**: Cache creation tokens (`0` when provider does not bill/log cache creation separately)
- **`cache_read`**: Prompt cache read tokens
- **`output`**: Completion tokens (includes reasoning/thinking when not separated)
- **`total`**: `uncached_in + cache_write + cache_read + output`
- **`cache_hit_pct`**: `cache_read / (uncached_in + cache_write + cache_read) * 100`

## Top-Level Keys
| Key | Required | Notes |
|---|---|---|
| `meta` | Yes | `year`, `generated_at_kst`, `first_active_date`, `last_active_date`, `cc_archive_available` (bool) |
| `summaries.full_2026` | Yes | `totals`, `providers` (`cc`, `agy`, `codex`), `quarters`, `monthly`, `weekly`, `milestones`, `streaks`, `busiest_day_tokens`, `busiest_day_calls`, `velocity_series`, `top10_days`, `daily_quantiles` |
| `summaries.pg_only` | Yes | Same shape as `full_2026` (can alias `full_2026` when no split archive exists) |
| `daily_series` | Yes | Daily spine from `YYYY-01-01` to latest date with `{date, dow, week, quarter, cc, agy, codex, med_tps}` |
| `heatmap_7x24` | Yes | `7 × 24` matrix (`dow 0=Mon..6=Sun`, `hour 0..23`) of `{calls, tokens}` |
| `models` | Yes | Array of `{provider, model, calls, sessions, first_date, last_date, uncached_in, cache_write, cache_read, output, total, api_usd_pg, archive_*}` |
| `tools` | Yes | `{canonical_top, raw_top, total_tool_calls}` |
| `distributions` | Yes | `context_depth`, `cache_efficiency`, `session_depth`, `circadian`, `monthly_model_evolution`, `weekly_concurrency`, `tool_dna`, `radar_3axis`, `cc_versions` (optional `[]`) |
| `archetype` | Yes | `{badge, title, subtitle, unlocked_count, total_count, achievements[]}` |
| `highlights` | Yes | `concurrency_top5`, `session_records`, `peak_slot_tokens`, `active_hours_pg`, `subagents`, `max_subagent_fanout` |
| `speed_and_reasoning` | Yes | Per-provider `peak_ctx`, `peak_out`, plus optional `med_tps`/`p90_tps` and `model_speed_rank` (`[]` auto-hides Section 8) |
| `harness_telemetry` | Optional | `null` auto-hides Harness/Quota cards while keeping the Subscription ROI simulator |

## Privacy Contract
Must pass `python3 privacy_audit.py data/stats_2026.json` with **0 findings**:
no prompts, no session titles, no filesystem paths, no emails, no secrets, no raw session UUIDs.
