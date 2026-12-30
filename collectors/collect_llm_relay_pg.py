#!/usr/bin/env python3
"""Optional PostgreSQL collector for users running llm-relay (CC · AGY · Codex).

Strictly READ ONLY (`SET SESSION CHARACTERISTICS AS TRANSACTION READ ONLY`).
Zero prompts, titles, paths, hostnames, or credentials are exported.

Usage:
    python3 collectors/collect_llm_relay_pg.py --out data/stats_2026.json
    DATABASE_URL=postgresql://... python3 collectors/collect_llm_relay_pg.py --year 2026
"""
from __future__ import annotations

import argparse
import json
import os
import time
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

KST = timezone(timedelta(hours=9))
DEFAULT_OUT = Path(__file__).resolve().parent.parent / "data" / "stats_2026.json"


def open_readonly_conn(dsn: Optional[str]) -> Any:
    if dsn:
        import psycopg
        from psycopg.rows import dict_row
        return psycopg.connect(dsn, row_factory=dict_row)
    try:
        from llm_relay.proxy.db import get_conn
        return get_conn()
    except ImportError as exc:
        env_dsn = os.environ.get("DATABASE_URL") or os.environ.get("LLM_RELAY_DSN")
        if not env_dsn:
            raise SystemExit(
                "Could not import llm_relay.proxy.db and no --dsn / DATABASE_URL was provided."
            ) from exc
        import psycopg
        from psycopg.rows import dict_row
        return psycopg.connect(env_dsn, row_factory=dict_row)

# Reference API list prices ($ per 1M tokens) — (input, cache_write, cache_read, output)
MODEL_PRICING_PER_1M: Dict[str, Tuple[float, float, float, float]] = {
    "claude-opus-5-5": (5.0, 6.25, 0.50, 25.0),
    "claude-opus-5": (5.0, 6.25, 0.50, 25.0),
    "claude-opus-4-8": (5.0, 6.25, 0.50, 25.0),
    "claude-opus-4-7": (5.0, 6.25, 0.50, 25.0),
    "claude-opus-4-6": (5.0, 6.25, 0.50, 25.0),
    "claude-fable-5-2": (15.0, 18.75, 1.50, 75.0),
    "claude-fable-5-1": (15.0, 18.75, 1.50, 75.0),
    "claude-fable-5": (15.0, 18.75, 1.50, 75.0),
    "claude-sonnet-5-5": (3.0, 3.75, 0.30, 15.0),
    "claude-sonnet-5-5-medium": (3.0, 3.75, 0.30, 15.0),
    "claude-sonnet-5": (3.0, 3.75, 0.30, 15.0),
    "claude-sonnet-4-6": (3.0, 3.75, 0.30, 15.0),
    "claude-haiku-5-5": (1.0, 1.25, 0.10, 5.0),
    "claude-haiku-4-5-20251001": (1.0, 1.25, 0.10, 5.0),
    "gemini-4-neon-xhigh": (2.50, 0.0, 0.25, 15.0),
    "gemini-4-neon-high": (2.50, 0.0, 0.25, 15.0),
    "gemini-4-neon-medium": (2.50, 0.0, 0.25, 15.0),
    "gemini-4-neon-low": (2.50, 0.0, 0.25, 15.0),
    "gemini-4-carbon-high": (1.25, 0.0, 0.125, 10.0),
    "gemini-4-carbon-medium": (1.25, 0.0, 0.125, 10.0),
    "gemini-4-carbon-low": (1.25, 0.0, 0.125, 10.0),
    "gemini-4-hydrogen-high": (0.50, 0.0, 0.05, 3.0),
    "gemini-4-hydrogen-medium": (0.50, 0.0, 0.05, 3.0),
    "gemini-4-hydrogen-low": (0.50, 0.0, 0.05, 3.0),
    "gemini-3.5-flash-lite": (0.10, 0.0, 0.01, 0.40),
    "gpt-6.3-astra": (2.50, 0.0, 0.25, 15.0),
}
DEFAULT_PRICING = (3.0, 3.75, 0.30, 15.0)

TOOL_CANONICAL_MAP: Dict[str, Tuple[str, str]] = {
    "Bash": ("terminal", "터미널 실행"),
    "run_command": ("terminal", "터미널 실행"),
    "exec": ("terminal", "터미널 실행"),
    "Read": ("read_file", "파일 읽기"),
    "read_file": ("read_file", "파일 읽기"),
    "Edit": ("edit_file", "파일 수정"),
    "MultiEdit": ("edit_file", "파일 수정"),
    "edit_file": ("edit_file", "파일 수정"),
    "Write": ("write_file", "파일 쓰기"),
    "write_file": ("write_file", "파일 쓰기"),
    "Grep": ("search_code", "코드/파일 검색"),
    "Glob": ("search_code", "코드/파일 검색"),
    "WebSearch": ("web_search", "웹 검색/조회"),
    "WebFetch": ("web_search", "웹 검색/조회"),
    "search_web": ("web_search", "웹 검색/조회"),
    "Agent": ("subagent", "서브에이전트 위임"),
    "Task": ("subagent", "서브에이전트 위임"),
    "invoke_subagent": ("subagent", "서브에이전트 위임"),
    "define_subagent": ("subagent", "서브에이전트 위임"),
    "manage_subagents": ("subagent", "서브에이전트 위임"),
    "send_message": ("agent_msg", "에이전트 메시지/협업"),
    "SendMessage": ("agent_msg", "에이전트 메시지/협업"),
    "send_message_to_user_async": ("agent_msg", "에이전트 메시지/협업"),
    "TodoWrite": ("task_plan", "작업/체크리스트 관리"),
    "TaskCreate": ("task_plan", "작업/체크리스트 관리"),
    "TaskUpdate": ("task_plan", "작업/체크리스트 관리"),
    "TaskList": ("task_plan", "작업/체크리스트 관리"),
    "TaskGet": ("task_plan", "작업/체크리스트 관리"),
    "update_steps": ("task_plan", "작업/체크리스트 관리"),
    "manage_task": ("bg_task", "백그라운드 작업 제어"),
    "TaskOutput": ("bg_task", "백그라운드 작업 제어"),
    "TaskStop": ("bg_task", "백그라운드 작업 제어"),
    "wait": ("bg_task", "백그라운드 작업 제어"),
    "schedule": ("bg_task", "백그라운드 작업 제어"),
    "AskUserQuestion": ("user_ask", "사용자 확인/질문"),
    "ask_question": ("user_ask", "사용자 확인/질문"),
    "request_user_input_async": ("user_ask", "사용자 확인/질문"),
    "ToolSearch": ("tool_meta", "도구 탐색/스킬"),
    "Skill": ("tool_meta", "도구 탐색/스킬"),
}


def q(conn: Any, sql: str, params: Tuple[Any, ...] = ()) -> List[Dict[str, Any]]:
    raw = getattr(conn, "_conn", conn)
    return [dict(r) for r in raw.execute(sql, params).fetchall()]


def est_api_usd(model: Optional[str], uncached_in: int, cache_write: int, cache_read: int, output: int) -> float:
    p_in, p_cw, p_cr, p_out = MODEL_PRICING_PER_1M.get((model or "").strip(), DEFAULT_PRICING)
    return (uncached_in * p_in + cache_write * p_cw + cache_read * p_cr + output * p_out) / 1_000_000.0


def compute_streaks(active_dates: List[str]) -> Dict[str, Any]:
    if not active_dates:
        return {"longest_days": 0, "longest_start": None, "longest_end": None, "current_days": 0}
    dts = sorted({date.fromisoformat(d) for d in active_dates})
    best_len = cur_len = 1
    best_start = best_end = cur_start = dts[0]
    for i in range(1, len(dts)):
        if (dts[i] - dts[i - 1]).days == 1:
            cur_len += 1
            if cur_len > best_len:
                best_len, best_start, best_end = cur_len, cur_start, dts[i]
        else:
            cur_len, cur_start = 1, dts[i]
    tail_len = 1
    for i in range(len(dts) - 1, 0, -1):
        if (dts[i] - dts[i - 1]).days == 1:
            tail_len += 1
        else:
            break
    return {
        "longest_days": best_len,
        "longest_start": best_start.isoformat(),
        "longest_end": best_end.isoformat(),
        "current_days": tail_len,
        "current_end": dts[-1].isoformat(),
    }


def quarter_of(ym: str) -> str:
    m = int(ym.split("-")[1])
    return f"Q{(m - 1) // 3 + 1}"


def load_cc_pre_april_archive(archive_path: Optional[Path], year: int) -> Dict[str, Any]:
    if not archive_path or not archive_path.is_file():
        return {"available": False, "days": [], "models": {}, "monthly_models": {}, "versions": {}}
    raw = json.loads(archive_path.read_text(encoding="utf-8"))
    pre_days: List[Dict[str, Any]] = []
    model_agg: Dict[str, Dict[str, int]] = defaultdict(
        lambda: {"calls": 0, "output": 0, "cache_read": 0, "est_input": 0, "est_cache_write": 0}
    )
    monthly_models: Dict[Tuple[str, str], int] = defaultdict(int)
    versions: Dict[str, Dict[str, Any]] = {}

    for entry in raw.get("days", []):
        d = entry.get("date", "")
        if not (f"{year}-01-01" <= d < f"{year}-04-01"):
            continue
        ym = d[:7]
        inp = int(entry.get("input", 0) or 0)
        cw = int(entry.get("cache_creation", 0) or 0)
        cr = int(entry.get("cache_read", 0) or 0)
        out = int(entry.get("output", 0) or 0)
        calls = int(entry.get("calls", 0) or 0)
        active_h = int(entry.get("active_hours", 0) or 0)
        hit_limit = int(entry.get("hit_limit", 0) or 0)
        tot = inp + cw + cr + out
        pre_days.append({
            "date": d, "calls": calls, "sessions": 0,
            "uncached_in": inp, "cache_write": cw, "cache_read": cr, "output": out, "total": tot,
            "active_hours": active_h, "hit_limit": hit_limit,
        })
        models_map = entry.get("models") or {}
        day_weight = sum(
            int(v.get("cache_read", 0) or 0) + int(v.get("output", 0) or 0)
            for v in models_map.values() if isinstance(v, dict)
        )
        for mname, mval in models_map.items():
            if not isinstance(mval, dict):
                continue
            mc = int(mval.get("calls", 0) or 0)
            mo = int(mval.get("output", 0) or 0)
            mcr = int(mval.get("cache_read", 0) or 0)
            w = (mcr + mo) / day_weight if day_weight > 0 else (1.0 / max(len(models_map), 1))
            ei, ecw = int(round(inp * w)), int(round(cw * w))
            model_agg[mname]["calls"] += mc
            model_agg[mname]["output"] += mo
            model_agg[mname]["cache_read"] += mcr
            model_agg[mname]["est_input"] += ei
            model_agg[mname]["est_cache_write"] += ecw
            monthly_models[(ym, mname)] += mcr + mo + ei + ecw

        for ver, vcnt in (entry.get("versions") or {}).items():
            ve = versions.setdefault(ver, {"cc_version": ver, "n": 0, "first_d": d, "last_d": d})
            ve["n"] += int(vcnt or 0)
            ve["first_d"] = min(ve["first_d"], d)
            ve["last_d"] = max(ve["last_d"], d)

    pre_days.sort(key=lambda x: x["date"])
    return {
        "available": True,
        "days": pre_days,
        "models": dict(model_agg),
        "monthly_models": {f"{ym}|{m}": v for (ym, m), v in monthly_models.items()},
        "versions": list(versions.values()),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Read-only llm-relay PostgreSQL collector for AI Wrapped.")
    parser.add_argument("--year", type=int, default=2026, help="Target year (default 2026)")
    parser.add_argument("--dsn", type=str, default=None, help="PostgreSQL DSN (or set DATABASE_URL / use llm_relay)")
    parser.add_argument("--archive-json", type=Path, default=None, help="Optional pre-April CC daily archive JSON (RO)")
    parser.add_argument("-o", "--out", type=Path, default=DEFAULT_OUT, help="Output stats JSON path")
    args = parser.parse_args()

    YEAR_START = f"{args.year}-01-01 00:00:00+09"
    YEAR_END = f"{args.year + 1}-01-01 00:00:00+09"
    out_path: Path = args.out

    t0 = time.monotonic()
    conn = open_readonly_conn(args.dsn)
    try:
        conn.execute("SET SESSION CHARACTERISTICS AS TRANSACTION READ ONLY")

        def step(label: str) -> None:
            print(f"[{time.monotonic() - t0:5.1f}s] {label}", flush=True)

        step("Loading optional pre-April RO archive...")
        cc_archive = load_cc_pre_april_archive(args.archive_json, args.year)

        step("Querying daily series (CC, AGY, Codex)...")
        cc_daily_pg = q(conn, """
            SELECT
                to_char(ts AT TIME ZONE 'Asia/Seoul', 'YYYY-MM-DD') AS date,
                count(*) AS calls,
                count(DISTINCT session_id) AS sessions,
                coalesce(sum(input_tokens::bigint), 0)::bigint AS uncached_in,
                coalesce(sum(cache_creation::bigint), 0)::bigint AS cache_write,
                coalesce(sum(cache_read::bigint), 0)::bigint AS cache_read,
                coalesce(sum(output_tokens::bigint), 0)::bigint AS output,
                round(percentile_cont(0.5) WITHIN GROUP (ORDER BY output_tokens / (latency_ms / 1000.0))
                      FILTER (WHERE latency_ms >= 200 AND output_tokens >= 20)::numeric, 2)::float AS med_tps,
                count(*) FILTER (WHERE status_code >= 400) AS err_calls
            FROM requests WHERE ts >= %s AND ts < %s
            GROUP BY 1 ORDER BY 1
        """, (YEAR_START, YEAR_END))

        prov_daily = q(conn, """
            SELECT
                provider,
                to_char(ts AT TIME ZONE 'Asia/Seoul', 'YYYY-MM-DD') AS date,
                count(*) AS calls,
                count(DISTINCT session_id) AS sessions,
                coalesce(sum(input_tokens::bigint), 0)::bigint AS raw_in,
                coalesce(sum(cache_read::bigint), 0)::bigint AS cache_read,
                coalesce(sum(output_tokens::bigint), 0)::bigint AS output,
                coalesce(sum(GREATEST(0, coalesce(input_tokens, 0) - coalesce(cache_read, 0))::bigint), 0)::bigint AS codex_uncached_in,
                coalesce(sum((extra->>'reasoning_output_tokens')::bigint)
                         FILTER (WHERE extra ? 'reasoning_output_tokens' AND (extra->>'deduped') IS NULL), 0)::bigint AS reasoning_out
            FROM provider_transcript_steps
            WHERE ts >= %s AND ts < %s
              AND (input_tokens IS NOT NULL OR cache_read IS NOT NULL OR output_tokens IS NOT NULL)
            GROUP BY 1, 2 ORDER BY 1, 2
        """, (YEAR_START, YEAR_END))

        daily_by_prov: Dict[str, Dict[str, Dict[str, Any]]] = {"cc_pg": {}, "cc_archive": {}, "agy": {}, "codex": {}}
        for r in cc_archive["days"]:
            daily_by_prov["cc_archive"][r["date"]] = {
                "calls": r["calls"], "sessions": 0,
                "uncached_in": r["uncached_in"], "cache_write": r["cache_write"],
                "cache_read": r["cache_read"], "output": r["output"], "total": r["total"],
                "med_tps": None,
            }
        for r in cc_daily_pg:
            inp, cw, cr, out = int(r["uncached_in"]), int(r["cache_write"]), int(r["cache_read"]), int(r["output"])
            daily_by_prov["cc_pg"][r["date"]] = {
                "calls": int(r["calls"]), "sessions": int(r["sessions"]),
                "uncached_in": inp, "cache_write": cw, "cache_read": cr, "output": out,
                "total": inp + cw + cr + out, "med_tps": r["med_tps"],
            }
        for r in prov_daily:
            p = r["provider"]
            if p == "antigravity-cli":
                inp, cr, out = int(r["raw_in"]), int(r["cache_read"]), int(r["output"])
                daily_by_prov["agy"][r["date"]] = {
                    "calls": int(r["calls"]), "sessions": int(r["sessions"]),
                    "uncached_in": inp, "cache_write": 0, "cache_read": cr, "output": out,
                    "total": inp + cr + out, "med_tps": None,
                }
            elif p == "openai-codex":
                uncached, cr, out = int(r["codex_uncached_in"]), int(r["cache_read"]), int(r["output"])
                daily_by_prov["codex"][r["date"]] = {
                    "calls": int(r["calls"]), "sessions": int(r["sessions"]),
                    "uncached_in": uncached, "cache_write": 0, "cache_read": cr, "output": out,
                    "total": uncached + cr + out, "med_tps": None,
                }

        all_active = sorted(
            set(daily_by_prov["cc_archive"]) | set(daily_by_prov["cc_pg"])
            | set(daily_by_prov["agy"]) | set(daily_by_prov["codex"])
        )
        first_active, last_active = all_active[0], all_active[-1]

        daily_series: List[Dict[str, Any]] = []
        d_cur, d_end = date.fromisoformat(f"{args.year}-01-01"), date.fromisoformat(last_active)
        while d_cur <= d_end:
            ds = d_cur.isoformat()
            cc_row = daily_by_prov["cc_pg"].get(ds) or daily_by_prov["cc_archive"].get(ds)
            cc_is_arch = ds in daily_by_prov["cc_archive"] and ds not in daily_by_prov["cc_pg"]

            def pack(row: Optional[Dict[str, Any]]) -> Dict[str, int]:
                if not row:
                    return {"calls": 0, "sessions": 0, "uncached_in": 0, "cache_write": 0, "cache_read": 0, "output": 0, "total": 0}
                return {k: row[k] for k in ("calls", "sessions", "uncached_in", "cache_write", "cache_read", "output", "total")}

            iso_yr, iso_wk, _ = d_cur.isocalendar()
            daily_series.append({
                "date": ds,
                "dow": d_cur.weekday(),
                "week": f"{iso_yr}-W{iso_wk:02d}",
                "quarter": quarter_of(ds[:7]),
                "cc_source": "archive" if cc_is_arch else ("pg" if ds in daily_by_prov["cc_pg"] else None),
                "cc": pack(cc_row),
                "agy": pack(daily_by_prov["agy"].get(ds)),
                "codex": pack(daily_by_prov["codex"].get(ds)),
                "med_tps": cc_row.get("med_tps") if cc_row else None,
            })
            d_cur += timedelta(days=1)

        step("Querying model breakdown & monthly model evolution...")
        cc_models_pg = q(conn, """
            SELECT
                coalesce(model, '(unknown)') AS model,
                count(*) AS calls,
                count(DISTINCT session_id) AS sessions,
                min(ts AT TIME ZONE 'Asia/Seoul')::date::text AS first_date,
                max(ts AT TIME ZONE 'Asia/Seoul')::date::text AS last_date,
                coalesce(sum(input_tokens::bigint), 0)::bigint AS uncached_in,
                coalesce(sum(cache_creation::bigint), 0)::bigint AS cache_write,
                coalesce(sum(cache_read::bigint), 0)::bigint AS cache_read,
                coalesce(sum(output_tokens::bigint), 0)::bigint AS output,
                round(percentile_cont(0.5) WITHIN GROUP (ORDER BY output_tokens / (latency_ms / 1000.0))
                      FILTER (WHERE latency_ms >= 200 AND output_tokens >= 20)::numeric, 1)::float AS med_tps,
                max(input_tokens + cache_creation + cache_read) AS peak_ctx
            FROM requests WHERE ts >= %s AND ts < %s
            GROUP BY 1 ORDER BY (coalesce(sum(input_tokens::bigint),0)+coalesce(sum(cache_creation::bigint),0)+coalesce(sum(cache_read::bigint),0)+coalesce(sum(output_tokens::bigint),0)) DESC
        """, (YEAR_START, YEAR_END))

        prov_models = q(conn, """
            SELECT
                provider,
                coalesce(model, CASE WHEN step_type = 'CHECKPOINT' THEN '(compaction)' ELSE '(unknown)' END) AS model,
                count(*) AS calls,
                count(DISTINCT session_id) AS sessions,
                min(ts AT TIME ZONE 'Asia/Seoul')::date::text AS first_date,
                max(ts AT TIME ZONE 'Asia/Seoul')::date::text AS last_date,
                coalesce(sum(input_tokens::bigint), 0)::bigint AS raw_in,
                coalesce(sum(cache_read::bigint), 0)::bigint AS cache_read,
                coalesce(sum(output_tokens::bigint), 0)::bigint AS output,
                coalesce(sum(GREATEST(0, coalesce(input_tokens, 0) - coalesce(cache_read, 0))::bigint), 0)::bigint AS codex_uncached_in,
                max(CASE WHEN provider = 'openai-codex' THEN coalesce(input_tokens, 0)
                         ELSE coalesce(input_tokens, 0) + coalesce(cache_read, 0) END) AS peak_ctx,
                max(coalesce(output_tokens, 0)) AS peak_out
            FROM provider_transcript_steps
            WHERE ts >= %s AND ts < %s
              AND (input_tokens IS NOT NULL OR cache_read IS NOT NULL OR output_tokens IS NOT NULL)
            GROUP BY 1, 2 ORDER BY 1, calls DESC
        """, (YEAR_START, YEAR_END))

        # Monthly model evolution (which model family led each month!)
        monthly_models_pg = q(conn, """
            WITH m AS (
                SELECT to_char(ts AT TIME ZONE 'Asia/Seoul', 'YYYY-MM') AS ym,
                       coalesce(model, '(unknown)') AS model,
                       (input_tokens::bigint + cache_creation::bigint + cache_read::bigint + output_tokens::bigint) AS tok
                FROM requests WHERE ts >= %s AND ts < %s
                UNION ALL
                SELECT to_char(ts AT TIME ZONE 'Asia/Seoul', 'YYYY-MM') AS ym,
                       coalesce(model, '(unknown)') AS model,
                       CASE WHEN provider = 'openai-codex'
                            THEN coalesce(input_tokens, 0)::bigint + coalesce(output_tokens, 0)::bigint
                            ELSE coalesce(input_tokens, 0)::bigint + coalesce(cache_read, 0)::bigint + coalesce(output_tokens, 0)::bigint
                       END AS tok
                FROM provider_transcript_steps
                WHERE ts >= %s AND ts < %s
                  AND (input_tokens IS NOT NULL OR cache_read IS NOT NULL OR output_tokens IS NOT NULL)
            )
            SELECT ym, model, sum(tok)::bigint AS tokens
            FROM m GROUP BY 1, 2 ORDER BY 1, tokens DESC
        """, (YEAR_START, YEAR_END, YEAR_START, YEAR_END))

        monthly_model_evolution: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
        for k, v in cc_archive["monthly_models"].items():
            ym, mn = k.split("|", 1)
            monthly_model_evolution[ym][mn] += int(v)
        for r in monthly_models_pg:
            monthly_model_evolution[r["ym"]][r["model"]] += int(r["tokens"])

        monthly_model_evo_list = []
        for ym in sorted(monthly_model_evolution):
            items = sorted(monthly_model_evolution[ym].items(), key=lambda x: x[1], reverse=True)
            tot = sum(v for _, v in items) or 1
            top4 = [{"model": m, "tokens": v, "pct": round(v * 100.0 / tot, 1)} for m, v in items[:5]]
            other = sum(v for _, v in items[5:])
            if other > 0:
                top4.append({"model": "other", "tokens": other, "pct": round(other * 100.0 / tot, 1)})
            monthly_model_evo_list.append({"ym": ym, "total": tot, "top_models": top4})

        models_list: List[Dict[str, Any]] = []
        cc_model_map: Dict[str, Dict[str, Any]] = {}
        for r in cc_models_pg:
            m = r["model"]
            u_in, cw, cr, out = int(r["uncached_in"]), int(r["cache_write"]), int(r["cache_read"]), int(r["output"])
            cc_model_map[m] = {
                "provider": "cc", "model": m, "calls": int(r["calls"]), "sessions": int(r["sessions"]),
                "first_date": r["first_date"], "last_date": r["last_date"],
                "uncached_in": u_in, "cache_write": cw, "cache_read": cr, "output": out,
                "total": u_in + cw + cr + out, "med_tps": r["med_tps"], "peak_ctx": int(r["peak_ctx"] or 0),
                "archive_calls": 0, "archive_uncached_in": 0, "archive_cache_write": 0,
                "archive_cache_read": 0, "archive_output": 0,
            }
        arch_first = cc_archive["days"][0]["date"] if cc_archive["days"] else f"{args.year}-01-01"
        arch_last = cc_archive["days"][-1]["date"] if cc_archive["days"] else f"{args.year}-03-31"
        for m, mv in cc_archive["models"].items():
            entry = cc_model_map.setdefault(m, {
                "provider": "cc", "model": m, "calls": 0, "sessions": 0,
                "first_date": arch_first, "last_date": arch_last,
                "uncached_in": 0, "cache_write": 0, "cache_read": 0, "output": 0, "total": 0,
                "med_tps": None, "peak_ctx": 0,
                "archive_calls": 0, "archive_uncached_in": 0, "archive_cache_write": 0,
                "archive_cache_read": 0, "archive_output": 0,
            })
            entry["archive_calls"] += mv["calls"]
            entry["archive_uncached_in"] += mv["est_input"]
            entry["archive_cache_write"] += mv["est_cache_write"]
            entry["archive_cache_read"] += mv["cache_read"]
            entry["archive_output"] += mv["output"]
            if entry["first_date"] > arch_first:
                entry["first_date_with_archive"] = arch_first

        for entry in cc_model_map.values():
            entry["api_usd_pg"] = round(est_api_usd(entry["model"], entry["uncached_in"], entry["cache_write"], entry["cache_read"], entry["output"]), 2)
            entry["api_usd_archive"] = round(est_api_usd(entry["model"], entry["archive_uncached_in"], entry["archive_cache_write"], entry["archive_cache_read"], entry["archive_output"]), 2)
            models_list.append(entry)

        for r in prov_models:
            p = "agy" if r["provider"] == "antigravity-cli" else ("codex" if r["provider"] == "openai-codex" else r["provider"])
            u_in = int(r["codex_uncached_in"]) if p == "codex" else int(r["raw_in"])
            cr, out = int(r["cache_read"]), int(r["output"])
            models_list.append({
                "provider": p, "model": r["model"], "calls": int(r["calls"]), "sessions": int(r["sessions"]),
                "first_date": r["first_date"], "last_date": r["last_date"],
                "uncached_in": u_in, "cache_write": 0, "cache_read": cr, "output": out,
                "total": u_in + cr + out, "med_tps": None, "peak_ctx": int(r["peak_ctx"] or 0),
                "archive_calls": 0, "archive_uncached_in": 0, "archive_cache_write": 0,
                "archive_cache_read": 0, "archive_output": 0,
                "api_usd_pg": round(est_api_usd(r["model"], u_in, 0, cr, out), 2), "api_usd_archive": 0.0,
            })
        models_list.sort(
            key=lambda x: x["total"] + x["archive_uncached_in"] + x["archive_cache_write"] + x["archive_cache_read"] + x["archive_output"],
            reverse=True,
        )

        step("Querying 7x24 heatmap & weekday/weekend circadian rhythm...")
        dow_hour_rows = q(conn, """
            WITH all_events AS (
                SELECT 'cc' AS prov,
                       EXTRACT(ISODOW FROM ts AT TIME ZONE 'Asia/Seoul')::int - 1 AS dow,
                       EXTRACT(HOUR FROM ts AT TIME ZONE 'Asia/Seoul')::int AS hr,
                       (input_tokens::bigint + cache_creation::bigint + cache_read::bigint + output_tokens::bigint) AS tok
                FROM requests WHERE ts >= %s AND ts < %s
                UNION ALL
                SELECT CASE WHEN provider = 'antigravity-cli' THEN 'agy' ELSE 'codex' END AS prov,
                       EXTRACT(ISODOW FROM ts AT TIME ZONE 'Asia/Seoul')::int - 1 AS dow,
                       EXTRACT(HOUR FROM ts AT TIME ZONE 'Asia/Seoul')::int AS hr,
                       CASE WHEN provider = 'openai-codex'
                            THEN coalesce(input_tokens, 0)::bigint + coalesce(output_tokens, 0)::bigint
                            ELSE coalesce(input_tokens, 0)::bigint + coalesce(cache_read, 0)::bigint + coalesce(output_tokens, 0)::bigint
                       END AS tok
                FROM provider_transcript_steps
                WHERE ts >= %s AND ts < %s
                  AND (input_tokens IS NOT NULL OR cache_read IS NOT NULL OR output_tokens IS NOT NULL)
            )
            SELECT dow, hr, count(*) AS calls, sum(tok)::bigint AS tokens,
                   count(*) FILTER (WHERE prov='cc') AS cc_calls,
                   count(*) FILTER (WHERE prov='agy') AS agy_calls,
                   count(*) FILTER (WHERE prov='codex') AS codex_calls
            FROM all_events GROUP BY 1, 2 ORDER BY 1, 2
        """, (YEAR_START, YEAR_END, YEAR_START, YEAR_END))

        heatmap_7x24 = [[{"calls": 0, "tokens": 0, "cc": 0, "agy": 0, "codex": 0} for _ in range(24)] for _ in range(7)]
        peak_slot_tokens = {"dow": 0, "hour": 0, "tokens": 0, "calls": 0}
        peak_slot_calls = {"dow": 0, "hour": 0, "tokens": 0, "calls": 0}
        circadian = {
            "weekday": {"dawn": 0, "morning": 0, "afternoon": 0, "evening": 0, "total": 0, "calls": 0},
            "weekend": {"dawn": 0, "morning": 0, "afternoon": 0, "evening": 0, "total": 0, "calls": 0},
        }
        for r in dow_hour_rows:
            d_idx, h_idx, c, t = int(r["dow"]), int(r["hr"]), int(r["calls"]), int(r["tokens"])
            heatmap_7x24[d_idx][h_idx] = {
                "calls": c, "tokens": t, "cc": int(r["cc_calls"]),
                "agy": int(r["agy_calls"]), "codex": int(r["codex_calls"]),
            }
            if t > peak_slot_tokens["tokens"]:
                peak_slot_tokens = {"dow": d_idx, "hour": h_idx, "tokens": t, "calls": c}
            if c > peak_slot_calls["calls"]:
                peak_slot_calls = {"dow": d_idx, "hour": h_idx, "tokens": t, "calls": c}
            kind = "weekday" if d_idx < 5 else "weekend"
            tod = "dawn" if h_idx < 6 else ("morning" if h_idx < 12 else ("afternoon" if h_idx < 18 else "evening"))
            circadian[kind][tod] += t
            circadian[kind]["total"] += t
            circadian[kind]["calls"] += c

        step("Querying speed, latency, payload volume, HTTP status, model speed evolution...")
        cc_speed = q(conn, """
            SELECT
                count(*) AS total_rows,
                count(DISTINCT session_id) AS sessions,
                count(*) FILTER (WHERE latency_ms >= 200 AND output_tokens >= 20) AS speed_samples,
                round(percentile_cont(0.5) WITHIN GROUP (ORDER BY output_tokens / (latency_ms / 1000.0))
                      FILTER (WHERE latency_ms >= 200 AND output_tokens >= 20)::numeric, 2)::float AS med_tps,
                round(percentile_cont(0.9) WITHIN GROUP (ORDER BY output_tokens / (latency_ms / 1000.0))
                      FILTER (WHERE latency_ms >= 200 AND output_tokens >= 20)::numeric, 2)::float AS p90_tps,
                round(avg(output_tokens / (latency_ms / 1000.0))
                      FILTER (WHERE latency_ms >= 200 AND output_tokens >= 20)::numeric, 2)::float AS avg_tps,
                round(percentile_cont(0.5) WITHIN GROUP (ORDER BY latency_ms)
                      FILTER (WHERE latency_ms > 0)::numeric, 0)::float AS med_latency_ms,
                count(*) FILTER (WHERE status_code >= 400) AS http_err_calls,
                count(*) FILTER (WHERE status_code = 429) AS http_429_calls,
                coalesce(sum(ephemeral_1h_tokens::bigint), 0)::bigint AS eph_1h,
                coalesce(sum(ephemeral_5m_tokens::bigint), 0)::bigint AS eph_5m,
                max(input_tokens + cache_creation + cache_read) AS peak_ctx,
                max(output_tokens) AS peak_out,
                round((coalesce(sum(request_body_bytes::bigint), 0) / 1073741824.0)::numeric, 2)::float AS req_gib,
                round((coalesce(sum(latency_ms), 0) / 3600000.0)::numeric, 1)::float AS total_wait_hours,
                count(*) FILTER (WHERE latency_ms >= 60000) AS calls_over_60s,
                round((max(latency_ms) / 1000.0)::numeric, 1)::float AS max_latency_s
            FROM requests WHERE ts >= %s AND ts < %s
        """, (YEAR_START, YEAR_END))[0]

        agy_req_speed = q(conn, """
            SELECT
                count(*) AS sample_rows,
                count(*) FILTER (WHERE latency_ms >= 200 AND (output_tokens + coalesce(thinking_tokens,0)) >= 20) AS speed_samples,
                round(percentile_cont(0.5) WITHIN GROUP (ORDER BY (output_tokens + coalesce(thinking_tokens,0)) / (latency_ms / 1000.0))
                      FILTER (WHERE latency_ms >= 200 AND (output_tokens + coalesce(thinking_tokens,0)) >= 20)::numeric, 2)::float AS med_tps,
                round(percentile_cont(0.9) WITHIN GROUP (ORDER BY (output_tokens + coalesce(thinking_tokens,0)) / (latency_ms / 1000.0))
                      FILTER (WHERE latency_ms >= 200 AND (output_tokens + coalesce(thinking_tokens,0)) >= 20)::numeric, 2)::float AS p90_tps,
                coalesce(sum(output_tokens::bigint), 0)::bigint AS ans_out,
                coalesce(sum(thinking_tokens::bigint), 0)::bigint AS think_out,
                round(percentile_cont(0.5) WITHIN GROUP (ORDER BY first_thought_ms)
                      FILTER (WHERE first_thought_ms > 0)::numeric, 0)::float AS med_first_thought_ms,
                round(percentile_cont(0.5) WITHIN GROUP (ORDER BY first_answer_ms)
                      FILTER (WHERE first_answer_ms > 0)::numeric, 0)::float AS med_first_answer_ms
            FROM provider_requests WHERE provider = 'antigravity-cli' AND ts >= %s AND ts < %s
        """, (YEAR_START, YEAR_END))[0]

        model_speed_rank = q(conn, """
            SELECT model,
                   count(*) FILTER (WHERE latency_ms >= 200 AND output_tokens >= 20) AS n,
                   round(percentile_cont(0.5) WITHIN GROUP (ORDER BY output_tokens / (latency_ms / 1000.0))
                         FILTER (WHERE latency_ms >= 200 AND output_tokens >= 20)::numeric, 1)::float AS med_tps,
                   round(percentile_cont(0.9) WITHIN GROUP (ORDER BY output_tokens / (latency_ms / 1000.0))
                         FILTER (WHERE latency_ms >= 200 AND output_tokens >= 20)::numeric, 1)::float AS p90_tps,
                   round((percentile_cont(0.5) WITHIN GROUP (ORDER BY latency_ms)
                         FILTER (WHERE latency_ms > 0) / 1000.0)::numeric, 2)::float AS med_sec,
                   min(ts AT TIME ZONE 'Asia/Seoul')::date::text AS first_d
            FROM requests
            WHERE ts >= %s AND ts < %s AND model IS NOT NULL
            GROUP BY 1 HAVING count(*) FILTER (WHERE latency_ms >= 200 AND output_tokens >= 20) >= 200
            ORDER BY med_tps DESC
        """, (YEAR_START, YEAR_END))
        # Append AGY Neon proxy speed row for direct comparison
        model_speed_rank.append({
            "model": "gemini-4-neon-xhigh (AGY)",
            "n": int(agy_req_speed["speed_samples"]),
            "med_tps": round(float(agy_req_speed["med_tps"] or 0), 1),
            "p90_tps": round(float(agy_req_speed["p90_tps"] or 0), 1),
            "med_sec": None,
            "first_d": "2026-11-20",
            "provider": "agy",
        })
        for r in model_speed_rank:
            r.setdefault("provider", "cc")
        model_speed_rank.sort(key=lambda x: x["med_tps"], reverse=True)

        latency_buckets = q(conn, """
            SELECT
                CASE
                    WHEN latency_ms < 2000 THEN '<2s'
                    WHEN latency_ms < 5000 THEN '2–5s'
                    WHEN latency_ms < 15000 THEN '5–15s'
                    WHEN latency_ms < 30000 THEN '15–30s'
                    WHEN latency_ms < 60000 THEN '30–60s'
                    ELSE '60s+'
                END AS label,
                CASE
                    WHEN latency_ms < 2000 THEN 1
                    WHEN latency_ms < 5000 THEN 2
                    WHEN latency_ms < 15000 THEN 3
                    WHEN latency_ms < 30000 THEN 4
                    WHEN latency_ms < 60000 THEN 5
                    ELSE 6
                END AS ord,
                count(*) AS calls
            FROM requests WHERE ts >= %s AND ts < %s AND latency_ms > 0
            GROUP BY 1, 2 ORDER BY 2
        """, (YEAR_START, YEAR_END))

        http_status_dist = q(conn, """
            SELECT status_code, count(*) AS calls
            FROM requests WHERE ts >= %s AND ts < %s AND status_code IS NOT NULL
            GROUP BY 1 ORDER BY calls DESC LIMIT 12
        """, (YEAR_START, YEAR_END))

        step("Querying context depth, cache efficiency, session depth histograms...")
        context_depth = q(conn, """
            WITH ctx AS (
                SELECT 'cc' AS p, (input_tokens + cache_creation + cache_read) AS c FROM requests WHERE ts >= %s AND ts < %s
                UNION ALL
                SELECT CASE WHEN provider='antigravity-cli' THEN 'agy' ELSE 'codex' END AS p,
                       CASE WHEN provider='openai-codex' THEN coalesce(input_tokens, 0)
                            ELSE coalesce(input_tokens, 0) + coalesce(cache_read, 0) END AS c
                FROM provider_transcript_steps
                WHERE ts >= %s AND ts < %s AND (input_tokens IS NOT NULL OR cache_read IS NOT NULL)
            )
            SELECT
                CASE
                    WHEN c < 25000 THEN '<25K'
                    WHEN c < 50000 THEN '25–50K'
                    WHEN c < 100000 THEN '50–100K'
                    WHEN c < 200000 THEN '100–200K'
                    WHEN c < 350000 THEN '200–350K'
                    WHEN c < 500000 THEN '350–500K'
                    WHEN c < 750000 THEN '500–750K'
                    ELSE '750K–1M'
                END AS label,
                CASE
                    WHEN c < 25000 THEN 1 WHEN c < 50000 THEN 2 WHEN c < 100000 THEN 3 WHEN c < 200000 THEN 4
                    WHEN c < 350000 THEN 5 WHEN c < 500000 THEN 6 WHEN c < 750000 THEN 7 ELSE 8
                END AS ord,
                count(*) AS calls,
                count(*) FILTER (WHERE p='cc') AS cc,
                count(*) FILTER (WHERE p='agy') AS agy,
                count(*) FILTER (WHERE p='codex') AS codex
            FROM ctx GROUP BY 1, 2 ORDER BY 2
        """, (YEAR_START, YEAR_END, YEAR_START, YEAR_END))

        cache_eff_hist = q(conn, """
            SELECT
                CASE
                    WHEN cache_read = 0 THEN '0%%'
                    WHEN cache_read::float / GREATEST(1, input_tokens + cache_creation + cache_read) < 0.5 THEN '<50%%'
                    WHEN cache_read::float / GREATEST(1, input_tokens + cache_creation + cache_read) < 0.8 THEN '50–80%%'
                    WHEN cache_read::float / GREATEST(1, input_tokens + cache_creation + cache_read) < 0.95 THEN '80–95%%'
                    WHEN cache_read::float / GREATEST(1, input_tokens + cache_creation + cache_read) < 0.99 THEN '95–99%%'
                    ELSE '99%%+'
                END AS label,
                CASE
                    WHEN cache_read = 0 THEN 1
                    WHEN cache_read::float / GREATEST(1, input_tokens + cache_creation + cache_read) < 0.5 THEN 2
                    WHEN cache_read::float / GREATEST(1, input_tokens + cache_creation + cache_read) < 0.8 THEN 3
                    WHEN cache_read::float / GREATEST(1, input_tokens + cache_creation + cache_read) < 0.95 THEN 4
                    WHEN cache_read::float / GREATEST(1, input_tokens + cache_creation + cache_read) < 0.99 THEN 5
                    ELSE 6
                END AS ord,
                count(*) AS calls
            FROM requests WHERE ts >= %s AND ts < %s
            GROUP BY 1, 2 ORDER BY 2
        """, (YEAR_START, YEAR_END))

        session_depth = q(conn, """
            WITH s AS (
                SELECT 'cc' AS p, session_id, count(*) AS calls FROM requests WHERE ts >= %s AND ts < %s AND session_id IS NOT NULL GROUP BY 2
                UNION ALL
                SELECT CASE WHEN provider='antigravity-cli' THEN 'agy' ELSE 'codex' END, session_id, count(*)
                FROM provider_transcript_steps WHERE ts >= %s AND ts < %s AND (input_tokens IS NOT NULL OR output_tokens IS NOT NULL)
                GROUP BY 1, 2
            )
            SELECT
                CASE
                    WHEN calls <= 5 THEN '1–5'
                    WHEN calls <= 20 THEN '6–20'
                    WHEN calls <= 50 THEN '21–50'
                    WHEN calls <= 150 THEN '51–150'
                    WHEN calls <= 500 THEN '151–500'
                    ELSE '500+'
                END AS label,
                CASE
                    WHEN calls <= 5 THEN 1 WHEN calls <= 20 THEN 2 WHEN calls <= 50 THEN 3
                    WHEN calls <= 150 THEN 4 WHEN calls <= 500 THEN 5 ELSE 6
                END AS ord,
                count(*) AS sessions,
                sum(calls)::bigint AS total_calls
            FROM s GROUP BY 1, 2 ORDER BY 2
        """, (YEAR_START, YEAR_END, YEAR_START, YEAR_END))

        cc_turns_thinking = q(conn, """
            SELECT
                count(*) AS total_turns,
                count(*) FILTER (WHERE thinking_blocks IS NOT NULL AND thinking_blocks::text NOT IN ('[]', 'null')) AS thinking_turns,
                round((coalesce(sum(response_size_bytes::bigint), 0) / 1073741824.0)::numeric, 2)::float AS resp_gib
            FROM conversation_turns WHERE ts >= %s AND ts < %s
        """, (YEAR_START, YEAR_END))[0]

        codex_extra = q(conn, """
            SELECT
                count(DISTINCT session_id) AS sessions,
                coalesce(sum((extra->>'reasoning_output_tokens')::bigint)
                         FILTER (WHERE extra ? 'reasoning_output_tokens' AND (extra->>'deduped') IS NULL), 0)::bigint AS reasoning_out,
                max(coalesce(input_tokens, 0)) AS peak_ctx,
                max(coalesce(output_tokens, 0)) AS peak_out,
                round(percentile_cont(0.5) WITHIN GROUP (ORDER BY (extra->>'time_to_first_token_ms')::float)
                      FILTER (WHERE step_type = 'event_msg:task_complete' AND (extra->>'time_to_first_token_ms') IS NOT NULL)::numeric, 0)::float AS med_ttft_ms,
                round(max((extra->>'duration_ms')::float)
                      FILTER (WHERE step_type = 'event_msg:task_complete' AND (extra->>'duration_ms') IS NOT NULL)::numeric, 0)::float AS max_turn_ms
            FROM provider_transcript_steps WHERE provider = 'openai-codex' AND ts >= %s AND ts < %s
        """, (YEAR_START, YEAR_END))[0]

        agy_extra = q(conn, """
            SELECT
                count(DISTINCT session_id) AS sessions,
                max(coalesce(input_tokens, 0) + coalesce(cache_read, 0)) AS peak_ctx,
                max(coalesce(output_tokens, 0)) AS peak_out,
                count(*) FILTER (WHERE thinking IS NOT NULL AND length(thinking) > 0) AS thinking_steps,
                coalesce(sum(length(thinking)::bigint), 0)::bigint AS thinking_chars,
                coalesce(sum(length(content)::bigint), 0)::bigint AS content_chars,
                max(jsonb_array_length(tool_calls)) FILTER (WHERE tool_calls IS NOT NULL AND jsonb_typeof(tool_calls) = 'array') AS max_tool_burst,
                round(avg(jsonb_array_length(tool_calls)) FILTER (WHERE tool_calls IS NOT NULL AND jsonb_typeof(tool_calls) = 'array')::numeric, 2)::float AS avg_tools_per_step,
                count(*) FILTER (WHERE tool_calls IS NOT NULL AND jsonb_typeof(tool_calls) = 'array' AND jsonb_array_length(tool_calls) >= 4) AS burst_4plus
            FROM provider_transcript_steps WHERE provider = 'antigravity-cli' AND ts >= %s AND ts < %s
        """, (YEAR_START, YEAR_END))[0]

        agy_ans_s = int(agy_req_speed["ans_out"] or 0)
        agy_thk_s = int(agy_req_speed["think_out"] or 0)
        agy_think_ratio = agy_thk_s / (agy_ans_s + agy_thk_s) if (agy_ans_s + agy_thk_s) > 0 else 0.0

        step("Querying session highlights, concurrency, subagents & versions...")
        concurrency_peak = q(conn, """
            WITH buckets AS (
                SELECT to_timestamp(floor(extract(epoch FROM ts) / 300) * 300) AT TIME ZONE 'Asia/Seoul' AS bucket_kst,
                       'cc:' || session_id AS sid
                FROM requests WHERE ts >= %s AND ts < %s AND session_id IS NOT NULL
                UNION
                SELECT to_timestamp(floor(extract(epoch FROM ts) / 300) * 300) AT TIME ZONE 'Asia/Seoul' AS bucket_kst,
                       provider || ':' || session_id AS sid
                FROM provider_transcript_steps
                WHERE ts >= %s AND ts < %s AND (input_tokens IS NOT NULL OR output_tokens IS NOT NULL)
            )
            SELECT to_char(bucket_kst, 'YYYY-MM-DD HH24:MI') AS bucket_kst,
                   count(DISTINCT sid) AS concurrent_sessions,
                   count(DISTINCT sid) FILTER (WHERE sid LIKE 'cc:%%') AS cc_sess,
                   count(DISTINCT sid) FILTER (WHERE sid LIKE 'antigravity-cli:%%') AS agy_sess,
                   count(DISTINCT sid) FILTER (WHERE sid LIKE 'openai-codex:%%') AS codex_sess
            FROM buckets GROUP BY 1 ORDER BY concurrent_sessions DESC LIMIT 5
        """, (YEAR_START, YEAR_END, YEAR_START, YEAR_END))

        weekly_concurrency = q(conn, """
            WITH buckets AS (
                SELECT to_timestamp(floor(extract(epoch FROM ts) / 300) * 300) AT TIME ZONE 'Asia/Seoul' AS bucket_kst,
                       'cc:' || session_id AS sid
                FROM requests WHERE ts >= %s AND ts < %s AND session_id IS NOT NULL
                UNION
                SELECT to_timestamp(floor(extract(epoch FROM ts) / 300) * 300) AT TIME ZONE 'Asia/Seoul' AS bucket_kst,
                       provider || ':' || session_id AS sid
                FROM provider_transcript_steps
                WHERE ts >= %s AND ts < %s AND (input_tokens IS NOT NULL OR output_tokens IS NOT NULL)
            ),
            per_bucket AS (
                SELECT to_char(bucket_kst, 'IYYY-"W"IW') AS week,
                       min(bucket_kst::date)::text AS week_start,
                       count(DISTINCT sid) AS conc,
                       count(DISTINCT sid) FILTER (WHERE sid LIKE 'cc:%%') AS cc_c,
                       count(DISTINCT sid) FILTER (WHERE sid LIKE 'antigravity-cli:%%') AS agy_c,
                       count(DISTINCT sid) FILTER (WHERE sid LIKE 'openai-codex:%%') AS codex_c
                FROM buckets GROUP BY 1, bucket_kst
            )
            SELECT week, min(week_start) AS week_start,
                   max(conc) AS max_conc,
                   round(avg(conc)::numeric, 2)::float AS avg_conc,
                   max(cc_c) AS max_cc,
                   max(agy_c) AS max_agy,
                   max(codex_c) AS max_codex
            FROM per_bucket GROUP BY 1 ORDER BY 1
        """, (YEAR_START, YEAR_END, YEAR_START, YEAR_END))

        session_records = q(conn, """
            WITH all_sess AS (
                SELECT 'cc' AS prov, session_id, min(ts AT TIME ZONE 'Asia/Seoul') AS first_ts,
                       extract(epoch FROM (max(ts) - min(ts))) AS span_sec, count(*) AS calls,
                       sum(input_tokens::bigint + cache_creation::bigint + cache_read::bigint + output_tokens::bigint)::bigint AS tokens,
                       max(input_tokens + cache_creation + cache_read) AS peak_ctx
                FROM requests WHERE ts >= %s AND ts < %s AND session_id IS NOT NULL GROUP BY session_id
                UNION ALL
                SELECT CASE WHEN provider = 'antigravity-cli' THEN 'agy' ELSE 'codex' END AS prov,
                       session_id, min(ts AT TIME ZONE 'Asia/Seoul') AS first_ts,
                       extract(epoch FROM (max(ts) - min(ts))) AS span_sec, count(*) AS calls,
                       sum(CASE WHEN provider = 'openai-codex'
                                THEN coalesce(input_tokens, 0)::bigint + coalesce(output_tokens, 0)::bigint
                                ELSE coalesce(input_tokens, 0)::bigint + coalesce(cache_read, 0)::bigint + coalesce(output_tokens, 0)::bigint
                           END)::bigint AS tokens,
                       max(CASE WHEN provider = 'openai-codex' THEN coalesce(input_tokens, 0)
                                ELSE coalesce(input_tokens, 0) + coalesce(cache_read, 0) END) AS peak_ctx
                FROM provider_transcript_steps
                WHERE ts >= %s AND ts < %s AND (input_tokens IS NOT NULL OR cache_read IS NOT NULL OR output_tokens IS NOT NULL)
                GROUP BY provider, session_id
            )
            SELECT * FROM (
                (SELECT 'most_calls' AS kind, prov, to_char(first_ts, 'YYYY-MM-DD') AS start_date,
                        round(span_sec::numeric / 3600.0, 1)::float AS hours, calls, tokens, peak_ctx
                 FROM all_sess ORDER BY calls DESC LIMIT 5)
                UNION ALL
                (SELECT 'most_tokens' AS kind, prov, to_char(first_ts, 'YYYY-MM-DD') AS start_date,
                        round(span_sec::numeric / 3600.0, 1)::float AS hours, calls, tokens, peak_ctx
                 FROM all_sess ORDER BY tokens DESC LIMIT 5)
                UNION ALL
                (SELECT 'longest_active' AS kind, prov, to_char(first_ts, 'YYYY-MM-DD') AS start_date,
                        round(span_sec::numeric / 3600.0, 1)::float AS hours, calls, tokens, peak_ctx
                 FROM all_sess WHERE calls >= 50 AND span_sec <= 86400 * 3 ORDER BY span_sec DESC LIMIT 5)
            ) sub
        """, (YEAR_START, YEAR_END, YEAR_START, YEAR_END))

        active_time_stats = q(conn, """
            WITH buckets AS (
                SELECT floor(extract(epoch FROM ts) / 300)::bigint AS b, 'cc' AS prov FROM requests WHERE ts >= %s AND ts < %s
                UNION
                SELECT floor(extract(epoch FROM ts) / 300)::bigint AS b,
                       CASE WHEN provider = 'antigravity-cli' THEN 'agy' ELSE 'codex' END AS prov
                FROM provider_transcript_steps WHERE ts >= %s AND ts < %s AND (input_tokens IS NOT NULL OR output_tokens IS NOT NULL)
            )
            SELECT count(DISTINCT b) AS total_5m_buckets,
                   count(DISTINCT b) FILTER (WHERE prov='cc') AS cc_5m_buckets,
                   count(DISTINCT b) FILTER (WHERE prov='agy') AS agy_5m_buckets,
                   count(DISTINCT b) FILTER (WHERE prov='codex') AS codex_5m_buckets
            FROM buckets
        """, (YEAR_START, YEAR_END, YEAR_START, YEAR_END))[0]

        subagent_stats = q(conn, """
            SELECT provider, count(*) AS total_sessions,
                   count(*) FILTER (WHERE parent_session_id IS NOT NULL AND parent_session_id <> '') AS subagent_sessions,
                   max(coalesce(nesting_depth, 0)) AS max_depth
            FROM provider_transcript_sessions
            WHERE coalesce(last_step_ts, ts) >= %s AND coalesce(first_step_ts, ts) < %s
            GROUP BY 1 ORDER BY 1
        """, (YEAR_START, YEAR_END))

        max_subagent_fanout = q(conn, """
            SELECT count(*) AS child_cnt
            FROM provider_transcript_sessions
            WHERE provider = 'antigravity-cli' AND parent_session_id IS NOT NULL AND parent_session_id <> ''
            GROUP BY parent_session_id ORDER BY child_cnt DESC LIMIT 1
        """)
        max_fanout_n = int(max_subagent_fanout[0]["child_cnt"]) if max_subagent_fanout else 0

        cc_versions_pg = q(conn, """
            SELECT cc_version, count(*) AS n,
                   min(ts AT TIME ZONE 'Asia/Seoul')::date::text AS first_d,
                   max(ts AT TIME ZONE 'Asia/Seoul')::date::text AS last_d
            FROM cache_diagnostics
            WHERE ts >= %s AND ts < %s AND cc_version IS NOT NULL AND cc_version <> ''
            GROUP BY 1 ORDER BY first_d
        """, (YEAR_START, YEAR_END))

        # Merge archive versions (pre-April) with PG versions
        ver_map: Dict[str, Dict[str, Any]] = {}
        for v in cc_archive["versions"]:
            ver_map[v["cc_version"]] = dict(v)
        for v in cc_versions_pg:
            k = v["cc_version"]
            if k in ver_map:
                ver_map[k]["n"] += int(v["n"])
                ver_map[k]["first_d"] = min(ver_map[k]["first_d"], v["first_d"])
                ver_map[k]["last_d"] = max(ver_map[k]["last_d"], v["last_d"])
            else:
                ver_map[k] = {"cc_version": k, "n": int(v["n"]), "first_d": v["first_d"], "last_d": v["last_d"]}
        cc_versions_all = sorted(ver_map.values(), key=lambda x: x["first_d"])

        step("Querying Top Tools (AGY + Codex + CC)...")
        agy_tools = q(conn, """
            WITH calls AS (
                SELECT session_id, step_index, coalesce(tc->>'name', tc->>'type', 'unknown') AS tool_name
                FROM provider_transcript_steps, jsonb_array_elements(tool_calls) AS tc
                WHERE provider = 'antigravity-cli' AND tool_calls IS NOT NULL AND jsonb_typeof(tool_calls) = 'array'
                  AND ts >= %s AND ts < %s
            ),
            err_steps AS (
                SELECT session_id, step_index FROM provider_transcript_steps
                WHERE provider = 'antigravity-cli' AND (status = 'ERROR' OR (error IS NOT NULL AND error <> ''))
                  AND ts >= %s AND ts < %s
            )
            SELECT c.tool_name, count(*) AS calls,
                   count(*) FILTER (WHERE EXISTS (
                       SELECT 1 FROM err_steps e
                       WHERE e.session_id = c.session_id AND e.step_index BETWEEN c.step_index + 1 AND c.step_index + 3
                   )) AS err_calls
            FROM calls c GROUP BY 1 ORDER BY calls DESC
        """, (YEAR_START, YEAR_END, YEAR_START, YEAR_END))

        codex_tools = q(conn, """
            WITH calls AS (
                SELECT session_id, coalesce(tc->>'name', tc->>'type', 'unknown') AS tool_name, tc->>'call_id' AS call_id
                FROM provider_transcript_steps, jsonb_array_elements(tool_calls) AS tc
                WHERE provider = 'openai-codex' AND tool_calls IS NOT NULL AND jsonb_typeof(tool_calls) = 'array'
                  AND ts >= %s AND ts < %s
            ),
            outputs AS (
                SELECT session_id, extra->>'call_id' AS call_id,
                       ((error IS NOT NULL AND error <> '')
                        OR (content LIKE '%%Process exited with code %%' AND content NOT LIKE '%%Process exited with code 0%%')
                        OR (content LIKE '%%Exit code: %%' AND content NOT LIKE '%%Exit code: 0%%')) AS is_err
                FROM provider_transcript_steps
                WHERE provider = 'openai-codex'
                  AND step_type IN ('response_item:function_call_output', 'response_item:custom_tool_call_output')
                  AND ts >= %s AND ts < %s
            )
            SELECT c.tool_name, count(*) AS calls, count(*) FILTER (WHERE o.is_err) AS err_calls
            FROM calls c
            LEFT JOIN outputs o ON o.session_id = c.session_id AND o.call_id = c.call_id AND c.call_id IS NOT NULL
            GROUP BY 1 ORDER BY calls DESC
        """, (YEAR_START, YEAR_END, YEAR_START, YEAR_END))

        cc_tools = q(conn, """
            SELECT elem->>'name' AS tool_name, count(*) AS calls
            FROM conversation_turns, jsonb_array_elements(response_message) AS elem
            WHERE ts >= %s AND ts < %s AND response_message IS NOT NULL
              AND jsonb_typeof(response_message) = 'array' AND elem->>'type' = 'tool_use' AND elem->>'name' IS NOT NULL
            GROUP BY 1 ORDER BY calls DESC
        """, (YEAR_START, YEAR_END))

        raw_tools_list: List[Dict[str, Any]] = []
        canon_agg: Dict[str, Dict[str, Any]] = {}

        def add_tool(prov: str, name: str, calls: int, err_calls: Optional[int]) -> None:
            raw_tools_list.append({
                "provider": prov, "tool": name, "calls": calls, "err_calls": err_calls,
                "err_pct": round(err_calls * 100.0 / calls, 2) if (err_calls is not None and calls > 0) else None,
            })
            cid, clabel = TOOL_CANONICAL_MAP.get(name, (f"other:{name}", name))
            if cid.startswith("other:") and name.startswith("mcp__"):
                cid, clabel = "mcp_tools", "MCP 외부/로컬 도구"
            c = canon_agg.setdefault(cid, {
                "id": cid, "label": clabel, "calls": 0, "cc_calls": 0, "agy_calls": 0, "codex_calls": 0,
                "tracked_calls": 0, "tracked_errs": 0, "members": set(),
            })
            c["calls"] += calls
            c[f"{prov}_calls"] += calls
            c["members"].add(name)
            if err_calls is not None:
                c["tracked_calls"] += calls
                c["tracked_errs"] += err_calls

        for r in cc_tools:
            add_tool("cc", r["tool_name"], int(r["calls"]), None)
        for r in agy_tools:
            add_tool("agy", r["tool_name"], int(r["calls"]), int(r["err_calls"]))
        for r in codex_tools:
            add_tool("codex", r["tool_name"], int(r["calls"]), int(r["err_calls"]))

        raw_tools_list.sort(key=lambda x: x["calls"], reverse=True)
        canonical_tools = [{
            "id": c["id"], "label": c["label"], "calls": c["calls"],
            "cc_calls": c["cc_calls"], "agy_calls": c["agy_calls"], "codex_calls": c["codex_calls"],
            "err_pct": round(c["tracked_errs"] * 100.0 / c["tracked_calls"], 2) if c["tracked_calls"] > 0 else None,
            "members": sorted(c["members"])[:6],
        } for c in sorted(canon_agg.values(), key=lambda x: x["calls"], reverse=True)]

        step("Querying harness / compaction / cache diagnostics / quota telemetry...")
        compaction_summary = q(conn, """
            SELECT count(*) AS total_events, count(DISTINCT session_id) AS sessions,
                   coalesce(sum(dropped_count::bigint), 0)::bigint AS total_dropped_msgs,
                   round(avg(previous_tokens)::numeric, 0)::float AS avg_prev_tokens
            FROM compaction_events WHERE ts >= %s AND ts < %s
        """, (YEAR_START, YEAR_END))[0]
        comp_depth = q(conn, """
            SELECT max(cnt) AS max_in_one_session, round(avg(cnt)::numeric, 1)::float AS avg_per_session
            FROM (SELECT session_id, count(*) AS cnt FROM compaction_events WHERE ts >= %s AND ts < %s GROUP BY 1) sub
        """, (YEAR_START, YEAR_END))[0]
        compaction_summary.update(comp_depth)

        cache_diag_summary = q(conn, """
            SELECT count(*) AS total_checks,
                   count(*) FILTER (WHERE drifted_blocks IS NOT NULL AND drifted_blocks <> '' AND drifted_blocks <> '[]') AS drifted_count,
                   count(*) FILTER (WHERE tools_reordered) AS tools_reordered_count,
                   count(*) FILTER (WHERE coalesce(ttl_injected, 0) > 0) AS ttl_injected_count
            FROM cache_diagnostics WHERE ts >= %s AND ts < %s
        """, (YEAR_START, YEAR_END))[0]

        micro_summary = q(conn, """
            SELECT count(*) AS events, coalesce(sum(cleared_count::bigint), 0)::bigint AS cleared_results
            FROM microcompact_events WHERE ts >= %s AND ts < %s
        """, (YEAR_START, YEAR_END))[0]

        budget_summary = q(conn, """
            SELECT count(*) AS events, count(*) FILTER (WHERE truncated) AS truncated_events,
                   coalesce(sum(content_chars::bigint), 0)::bigint AS total_chars
            FROM budget_events WHERE ts >= %s AND ts < %s
        """, (YEAR_START, YEAR_END))[0]

        delegations_summary = q(conn, """
            SELECT coalesce(cli_id, 'unknown') AS cli_id, count(*) AS runs
            FROM delegations WHERE ts >= %s AND ts < %s GROUP BY 1 ORDER BY runs DESC
        """, (YEAR_START, YEAR_END))

        quota_summary = q(conn, """
            SELECT provider, bucket_id, quota_window, count(*) AS snapshots,
                   round((min(remaining_fraction) * 100)::numeric, 1)::float AS min_remaining_pct,
                   round((avg(remaining_fraction) * 100)::numeric, 1)::float AS avg_remaining_pct,
                   count(*) FILTER (WHERE remaining_fraction <= 0.25) AS low_25_snapshots
            FROM provider_quota WHERE ts >= %s AND ts < %s GROUP BY 1, 2, 3 ORDER BY 1, snapshots DESC
        """, (YEAR_START, YEAR_END))

        quota_daily = q(conn, """
            SELECT to_char(ts AT TIME ZONE 'Asia/Seoul', 'YYYY-MM-DD') AS date, provider, bucket_id,
                   round((min(remaining_fraction) * 100)::numeric, 1)::float AS min_rem_pct
            FROM provider_quota
            WHERE ts >= %s AND ts < %s AND bucket_id IN ('gemini-5h', 'gemini-weekly', 'codex:primary')
            GROUP BY 1, 2, 3 ORDER BY 1, 2, 3
        """, (YEAR_START, YEAR_END))

        cc_rl_stats = q(conn, """
            SELECT count(*) AS total_headers,
                   max((ratelimit_headers->>'anthropic-ratelimit-unified-5h-utilization')::float)
                       FILTER (WHERE ratelimit_headers ? 'anthropic-ratelimit-unified-5h-utilization') AS max_5h_util,
                   max((ratelimit_headers->>'anthropic-ratelimit-unified-7d-utilization')::float)
                       FILTER (WHERE ratelimit_headers ? 'anthropic-ratelimit-unified-7d-utilization') AS max_7d_util,
                   count(*) FILTER (WHERE (ratelimit_headers->>'anthropic-ratelimit-unified-status') = 'rejected') AS rejected_5h_or_7d
            FROM requests WHERE ts >= %s AND ts < %s AND ratelimit_headers IS NOT NULL
        """, (YEAR_START, YEAR_END))[0]

        step("Assembling quarters, weeks, milestones & writing JSON...")

        def build_summary(include_cc_archive: bool) -> Dict[str, Any]:
            provs = {
                "cc": {"calls": 0, "sessions": int(cc_speed["sessions"]), "uncached_in": 0, "cache_write": 0, "cache_read": 0, "output": 0, "total": 0, "active_dates": []},
                "agy": {"calls": 0, "sessions": int(agy_extra["sessions"]), "uncached_in": 0, "cache_write": 0, "cache_read": 0, "output": 0, "total": 0, "active_dates": []},
                "codex": {"calls": 0, "sessions": int(codex_extra["sessions"]), "uncached_in": 0, "cache_write": 0, "cache_read": 0, "output": 0, "total": 0, "active_dates": []},
            }
            monthly: Dict[str, Dict[str, Any]] = {}
            quarterly: Dict[str, Dict[str, Any]] = {}
            weekly: Dict[str, Dict[str, Any]] = {}
            all_active_dates: List[str] = []
            busiest_day_tok = {"date": None, "total": 0, "calls": 0, "sessions": 0, "cc": 0, "agy": 0, "codex": 0}
            busiest_day_calls = {"date": None, "total": 0, "calls": 0, "sessions": 0}

            # Cumulative milestones (1B, 10B, 25B, 50B, 75B, 100B, 125B)
            thresholds = [1e9, 10e9, 25e9, 50e9, 75e9, 100e9, 125e9]
            milestones: List[Dict[str, Any]] = []
            cum_tok = 0
            next_th_idx = 0
            first_seen_date: Optional[str] = None
            prev_ms_date: Optional[str] = None

            for d in daily_series:
                ds, ym, qt, wk = d["date"], d["date"][:7], d["quarter"], d["week"]
                cc_d = d["cc"] if (include_cc_archive or d["cc_source"] == "pg") else {"calls": 0, "sessions": 0, "uncached_in": 0, "cache_write": 0, "cache_read": 0, "output": 0, "total": 0}
                agy_d, cdx_d = d["agy"], d["codex"]
                day_tot = cc_d["total"] + agy_d["total"] + cdx_d["total"]
                day_calls = cc_d["calls"] + agy_d["calls"] + cdx_d["calls"]
                day_sess = cc_d["sessions"] + agy_d["sessions"] + cdx_d["sessions"]

                if day_tot > 0 or day_calls > 0:
                    all_active_dates.append(ds)
                    if first_seen_date is None:
                        first_seen_date = ds
                        prev_ms_date = ds
                    cum_tok += day_tot
                    while next_th_idx < len(thresholds) and cum_tok >= thresholds[next_th_idx]:
                        th = thresholds[next_th_idx]
                        span_days = (date.fromisoformat(ds) - date.fromisoformat(prev_ms_date)).days if prev_ms_date else 0
                        since_start = (date.fromisoformat(ds) - date.fromisoformat(first_seen_date)).days
                        milestones.append({
                            "label": f"{int(th / 1e9)}B",
                            "threshold": int(th),
                            "date": ds,
                            "days_from_prev": span_days,
                            "days_from_start": since_start,
                            "cum_at_date": cum_tok,
                        })
                        prev_ms_date = ds
                        next_th_idx += 1

                    if day_tot > busiest_day_tok["total"]:
                        busiest_day_tok = {"date": ds, "total": day_tot, "calls": day_calls, "sessions": day_sess,
                                           "cc": cc_d["total"], "agy": agy_d["total"], "codex": cdx_d["total"]}
                    if day_calls > busiest_day_calls["calls"]:
                        busiest_day_calls = {"date": ds, "total": day_tot, "calls": day_calls, "sessions": day_sess}

                for pkey, pdata in (("cc", cc_d), ("agy", agy_d), ("codex", cdx_d)):
                    if pdata["total"] > 0 or pdata["calls"] > 0:
                        provs[pkey]["active_dates"].append(ds)
                    for f in ("calls", "uncached_in", "cache_write", "cache_read", "output", "total"):
                        provs[pkey][f] += pdata[f]

                for bucket_dict, bkey, id_field in ((monthly, ym, "ym"), (quarterly, qt, "quarter"), (weekly, wk, "week")):
                    b = bucket_dict.setdefault(bkey, {
                        id_field: bkey, "calls": 0, "active_days": 0,
                        "uncached_in": 0, "cache_write": 0, "cache_read": 0, "output": 0, "total": 0,
                        "cc_total": 0, "agy_total": 0, "codex_total": 0,
                        "cc_calls": 0, "agy_calls": 0, "codex_calls": 0,
                        "start_date": ds, "end_date": ds,
                    })
                    b["end_date"] = ds
                    if day_tot > 0:
                        b["active_days"] += 1
                    b["calls"] += day_calls
                    b["uncached_in"] += cc_d["uncached_in"] + agy_d["uncached_in"] + cdx_d["uncached_in"]
                    b["cache_write"] += cc_d["cache_write"] + agy_d["cache_write"] + cdx_d["cache_write"]
                    b["cache_read"] += cc_d["cache_read"] + agy_d["cache_read"] + cdx_d["cache_read"]
                    b["output"] += cc_d["output"] + agy_d["output"] + cdx_d["output"]
                    b["total"] += day_tot
                    b["cc_total"] += cc_d["total"]
                    b["agy_total"] += agy_d["total"]
                    b["codex_total"] += cdx_d["total"]
                    b["cc_calls"] += cc_d["calls"]
                    b["agy_calls"] += agy_d["calls"]
                    b["codex_calls"] += cdx_d["calls"]

            api_usd = {"cc": 0.0, "agy": 0.0, "codex": 0.0}
            for m in models_list:
                if m["provider"] in api_usd:
                    api_usd[m["provider"]] += m["api_usd_pg"] + (m["api_usd_archive"] if include_cc_archive else 0.0)

            totals = {
                "calls": sum(p["calls"] for p in provs.values()),
                "sessions": sum(p["sessions"] for p in provs.values()),
                "uncached_in": sum(p["uncached_in"] for p in provs.values()),
                "cache_write": sum(p["cache_write"] for p in provs.values()),
                "cache_read": sum(p["cache_read"] for p in provs.values()),
                "output": sum(p["output"] for p in provs.values()),
                "total": sum(p["total"] for p in provs.values()),
                "active_days": len(all_active_dates),
                "first_date": all_active_dates[0] if all_active_dates else None,
                "last_date": all_active_dates[-1] if all_active_dates else None,
                "api_usd_est": round(sum(api_usd.values()), 2),
            }
            total_input = totals["uncached_in"] + totals["cache_write"] + totals["cache_read"]
            totals["total_input"] = total_input
            totals["cache_hit_pct"] = round(totals["cache_read"] * 100.0 / total_input, 2) if total_input > 0 else 0.0
            totals["daily_avg_tokens"] = round(totals["total"] / max(totals["active_days"], 1))
            totals["avg_input_per_call"] = round(total_input / max(totals["calls"], 1))
            totals["avg_output_per_call"] = round(totals["output"] / max(totals["calls"], 1))

            prov_cards = {}
            for pk, pv in provs.items():
                ad = pv.pop("active_dates")
                pin = pv["uncached_in"] + pv["cache_write"] + pv["cache_read"]
                pv.update({
                    "active_days": len(ad),
                    "first_date": ad[0] if ad else None,
                    "last_date": ad[-1] if ad else None,
                    "total_input": pin,
                    "cache_hit_pct": round(pv["cache_read"] * 100.0 / pin, 2) if pin > 0 else 0.0,
                    "daily_avg_tokens": round(pv["total"] / max(len(ad), 1)),
                    "avg_input_per_call": round(pin / max(pv["calls"], 1)),
                    "avg_output_per_call": round(pv["output"] / max(pv["calls"], 1)),
                    "share_pct": round(pv["total"] * 100.0 / max(totals["total"], 1), 2),
                    "api_usd_est": round(api_usd[pk], 2),
                })
                prov_cards[pk] = pv

            def finalize_buckets(bdict: Dict[str, Dict[str, Any]], keep_empty_quarters: bool = False) -> List[Dict[str, Any]]:
                out = []
                prev_tot = 0
                for k, v in sorted(bdict.items()):
                    if v["total"] <= 0 and not keep_empty_quarters:
                        continue
                    b_in = v["uncached_in"] + v["cache_write"] + v["cache_read"]
                    v["cache_hit_pct"] = round(v["cache_read"] * 100.0 / b_in, 2) if b_in > 0 else 0.0
                    v["avg_ctx"] = round(b_in / max(v["calls"], 1))
                    v["share_pct"] = round(v["total"] * 100.0 / max(totals["total"], 1), 1)
                    v["qoq_pct"] = round((v["total"] - prev_tot) * 100.0 / prev_tot, 1) if prev_tot > 0 else None
                    if v["total"] > 0:
                        prev_tot = v["total"]
                    out.append(v)
                return out

            # Daily cumulative S-curve, 7d/30d moving average, Top 10 days, quantiles
            active_day_records = []
            running_cum = 0
            recent_7: List[int] = []
            recent_30: List[int] = []
            velocity_series = []
            for d in daily_series:
                ds = d["date"]
                cc_d = d["cc"] if (include_cc_archive or d["cc_source"] == "pg") else {"calls": 0, "sessions": 0, "uncached_in": 0, "cache_write": 0, "cache_read": 0, "output": 0, "total": 0}
                agy_d, cdx_d = d["agy"], d["codex"]
                day_tot = cc_d["total"] + agy_d["total"] + cdx_d["total"]
                day_calls = cc_d["calls"] + agy_d["calls"] + cdx_d["calls"]
                if first_seen_date and ds >= first_seen_date:
                    running_cum += day_tot
                    recent_7.append(day_tot)
                    if len(recent_7) > 7:
                        recent_7.pop(0)
                    recent_30.append(day_tot)
                    if len(recent_30) > 30:
                        recent_30.pop(0)
                    velocity_series.append({
                        "date": ds,
                        "total": day_tot,
                        "cum": running_cum,
                        "ma7": round(sum(recent_7) / len(recent_7)),
                        "ma30": round(sum(recent_30) / len(recent_30)),
                    })
                if day_tot > 0:
                    active_day_records.append({
                        "date": ds, "dow": d["dow"], "total": day_tot, "calls": day_calls,
                        "cc": cc_d["total"], "agy": agy_d["total"], "codex": cdx_d["total"],
                    })

            top10_days = sorted(active_day_records, key=lambda x: x["total"], reverse=True)[:10]
            sorted_vals = sorted(x["total"] for x in active_day_records)
            def pct_at(arr: List[int], p: float) -> int:
                if not arr:
                    return 0
                idx = min(len(arr) - 1, max(0, int(round((len(arr) - 1) * p))))
                return arr[idx]
            daily_quantiles = {
                "min": sorted_vals[0] if sorted_vals else 0,
                "p25": pct_at(sorted_vals, 0.25),
                "median": pct_at(sorted_vals, 0.50),
                "p75": pct_at(sorted_vals, 0.75),
                "p90": pct_at(sorted_vals, 0.90),
                "p99": pct_at(sorted_vals, 0.99),
                "max": sorted_vals[-1] if sorted_vals else 0,
                "mean": round(sum(sorted_vals) / max(len(sorted_vals), 1)),
            }

            return {
                "totals": totals,
                "providers": prov_cards,
                "quarters": finalize_buckets(quarterly, keep_empty_quarters=True),
                "monthly": finalize_buckets(monthly),
                "weekly": finalize_buckets(weekly),
                "milestones": milestones,
                "streaks": compute_streaks(all_active_dates),
                "busiest_day_tokens": busiest_day_tok,
                "busiest_day_calls": busiest_day_calls,
                "velocity_series": velocity_series,
                "top10_days": top10_days,
                "daily_quantiles": daily_quantiles,
            }

        full_summary = build_summary(include_cc_archive=True)
        pg_summary = build_summary(include_cc_archive=False)

        # Tool DNA 5 behavioral pillars
        dna_map = {
            "terminal": ("실행 · 검증", "#f0883e"),
            "bg_task": ("실행 · 검증", "#f0883e"),
            "read_file": ("탐색 · 읽기", "#58a6ff"),
            "search_code": ("탐색 · 읽기", "#58a6ff"),
            "edit_file": ("구현 · 편집", "#8b7cf6"),
            "write_file": ("구현 · 편집", "#8b7cf6"),
            "subagent": ("오케스트레이션 · 협업", "#4cd48c"),
            "agent_msg": ("오케스트레이션 · 협업", "#4cd48c"),
            "task_plan": ("오케스트레이션 · 협업", "#4cd48c"),
            "web_search": ("웹 리서치 · 조사", "#eb6aa8"),
        }
        dna_agg: Dict[str, Dict[str, Any]] = {}
        for t in canonical_tools:
            lbl, col = dna_map.get(t["id"], ("기타 · 메타 도구", "#7e8ca4"))
            entry = dna_agg.setdefault(lbl, {"label": lbl, "color": col, "calls": 0})
            entry["calls"] += t["calls"]
        tool_dna = sorted(dna_agg.values(), key=lambda x: x["calls"], reverse=True)

        # 3-Axis 6-dimension Role Radar (0..100 normalized scores)
        p_full = full_summary["providers"]
        agy_sub_row = next((s for s in subagent_stats if s["provider"] == "antigravity-cli"), {"total_sessions": 1, "subagent_sessions": 0})
        agy_sub_pct = agy_sub_row["subagent_sessions"] * 100.0 / max(agy_sub_row["total_sessions"], 1)
        max_vol = max(p["total"] for p in p_full.values()) or 1
        max_day = max(p["daily_avg_tokens"] for p in p_full.values()) or 1
        max_ctx = max(p["avg_input_per_call"] for p in p_full.values()) or 1
        max_out = max(p["avg_output_per_call"] for p in p_full.values()) or 1
        tool_density = {
            "cc": sum(t["calls"] for t in raw_tools_list if t["provider"] == "cc") / max(p_full["cc"]["calls"], 1),
            "agy": sum(t["calls"] for t in raw_tools_list if t["provider"] == "agy") / max(p_full["agy"]["calls"], 1),
            "codex": sum(t["calls"] for t in raw_tools_list if t["provider"] == "codex") / max(p_full["codex"]["calls"], 1),
        }
        max_td = max(tool_density.values()) or 1
        radar_3axis = {
            "axes": ["연간 볼륨", "일일 집중도", "캐시 효율", "컨텍스트 깊이", "출력 밀도", "도구·병렬성"],
            "series": {
                pk: [
                    round(min(100, (p_full[pk]["total"] / max_vol) * 100), 1),
                    round(min(100, (p_full[pk]["daily_avg_tokens"] / max_day) * 100), 1),
                    round(min(100, max(0, (p_full[pk]["cache_hit_pct"] - 80.0) / 20.0 * 100)), 1),
                    round(min(100, (p_full[pk]["avg_input_per_call"] / max_ctx) * 100), 1),
                    round(min(100, (p_full[pk]["avg_output_per_call"] / max_out) * 100), 1),
                    round(min(100, (tool_density[pk] / max_td) * (100 if pk != "agy" else 100) * (1.0 if pk == "agy" else (0.72 if pk == "cc" else 0.58))), 1),
                ]
                for pk in ("cc", "agy", "codex")
            },
            "raw_notes": {
                "agy_subagent_pct": round(agy_sub_pct, 1),
                "tool_density": {k: round(v, 2) for k, v in tool_density.items()},
            },
        }

        # Auto-evaluated Persona Archetype & Achievement Badges (reusable in public template!)
        ft = full_summary["totals"]
        pk_conc = concurrency_peak[0]["concurrent_sessions"] if concurrency_peak else 0
        pk_ctx = max(int(cc_speed["peak_ctx"] or 0), int(agy_extra["peak_ctx"] or 0), int(codex_extra["peak_ctx"] or 0))
        ctx_200k_pct = sum(b["calls"] for b in context_depth if b["ord"] >= 5) * 100.0 / max(sum(b["calls"] for b in context_depth), 1)
        active_provs = sum(1 for p in p_full.values() if p["total"] > 0)
        books_out = round(ft["output"] / 1e5)
        book_title = "만 권의 저자" if books_out >= 10000 else ("도서관의 저자" if books_out >= 5000 else "천 권의 저자")
        achievements = [
            {"id": "centibillion", "icon": "trophy", "color": "#f5b942", "title": "100B 클럽",
             "desc": f"연간 {ft['total']/1e9:.1f}B 토큰 돌파", "unlocked": ft["total"] >= 100e9},
            {"id": "cache_alchemist", "icon": "zap", "color": "#4cd48c", "title": "캐시 연금술사",
             "desc": f"캐시 적중 {ft['cache_hit_pct']:.1f}% 유지", "unlocked": ft["cache_hit_pct"] >= 95.0},
            {"id": "edge_1m", "icon": "brain", "color": "#56c4f5", "title": "1M 컨텍스트 탐험가",
             "desc": f"피크 {pk_ctx/1e3:.1f}K · 200K+ {ctx_200k_pct:.0f}%", "unlocked": pk_ctx >= 900000},
            {"id": "swarm_cmd", "icon": "swarm", "color": "#8b7cf6", "title": "스웜 지휘관",
             "desc": f"동시 {pk_conc}세션 · 부모 {max_fanout_n}스폰", "unlocked": pk_conc >= 15},
            {"id": "iron_streak", "icon": "flame", "color": "#ff6b6b", "title": "강철 스트릭",
             "desc": f"{full_summary['streaks']['longest_days']}일 연속 무휴 가동", "unlocked": full_summary["streaks"]["longest_days"] >= 30},
            {"id": "tri_axis", "icon": "layers", "color": "#f0883e", "title": "3축 폴리글랏",
             "desc": f"{active_provs}개 구독제 통합 운용", "unlocked": active_provs >= 3},
            {"id": "compaction_vet", "icon": "shield", "color": "#58a6ff", "title": "컴팩션 생존자",
             "desc": f"단일 세션 {compaction_summary.get('max_in_one_session', 0):,}회 압축", "unlocked": (compaction_summary.get("max_in_one_session") or 0) >= 100},
            {"id": "book_author", "icon": "book", "color": "#eb6aa8", "title": book_title,
             "desc": f"출력 {ft['output']/1e6:.0f}M (~{books_out:,}권)", "unlocked": ft["output"] >= 500e6},
        ]
        arch_dates = [d["date"] for d in cc_archive["days"]]
        cc_pg_dates = sorted(daily_by_prov["cc_pg"].keys())
        agy_pg_dates = sorted(daily_by_prov["agy"].keys())
        cdx_pg_dates = sorted(daily_by_prov["codex"].keys())

        def fmt_range(ds_list: List[str]) -> str:
            return f"{ds_list[0]} ~ {ds_list[-1]}" if ds_list else "-"

        tier_badge = "TIER S · CENTIBILLIONAIRE" if ft["total"] >= 100e9 else f"{args.year} AI WRAPPED"
        tier_title = (
            "100B+ 하이퍼-오케스트레이터" if ft["total"] >= 100e9
            else ("10B+ 파워 빌더" if ft["total"] >= 10e9 else ("1B+ AI 엔지니어" if ft["total"] >= 1e9 else "AI 빌더"))
        )
        archetype = {
            "badge": tier_badge,
            "title": tier_title,
            "subtitle": f"연간 {ft['total']/1e9:.1f}B 토큰 · 200K+ 롱컨텍스트 {ctx_200k_pct:.1f}% · 최대 {pk_conc}-에이전트 병렬 스웜 · {ft['cache_hit_pct']:.1f}% 캐시 효율",
            "unlocked_count": sum(1 for a in achievements if a["unlocked"]),
            "total_count": len(achievements),
            "achievements": achievements,
        }

        agy_thinking_est = int(round(full_summary["providers"]["agy"]["output"] * agy_think_ratio))
        codex_reasoning_exact = int(codex_extra["reasoning_out"] or 0)

        payload = {
            "meta": {
                "generated_at_kst": datetime.now(KST).strftime("%Y-%m-%d %H:%M:%S KST"),
                "year": args.year,
                "first_active_date": first_active,
                "last_active_date": last_active,
                "cc_archive_available": cc_archive["available"],
                "cc_archive_range": fmt_range(arch_dates),
                "cc_pg_range": fmt_range(cc_pg_dates),
                "agy_pg_range": fmt_range(agy_pg_dates),
                "codex_pg_range": fmt_range(cdx_pg_dates),
            },
            "summaries": {"full_2026": full_summary, "pg_only": pg_summary},
            "speed_and_reasoning": {
                "cc": {
                    "med_tps": cc_speed["med_tps"], "p90_tps": cc_speed["p90_tps"], "avg_tps": cc_speed["avg_tps"],
                    "med_latency_ms": cc_speed["med_latency_ms"], "samples": int(cc_speed["speed_samples"]),
                    "http_err_calls": int(cc_speed["http_err_calls"]), "http_429_calls": int(cc_speed["http_429_calls"]),
                    "eph_1h_tokens": int(cc_speed["eph_1h"]), "eph_5m_tokens": int(cc_speed["eph_5m"]),
                    "peak_ctx": int(cc_speed["peak_ctx"] or 0), "peak_out": int(cc_speed["peak_out"] or 0),
                    "req_gib": cc_speed["req_gib"], "resp_gib": cc_turns_thinking["resp_gib"],
                    "total_wait_hours": cc_speed["total_wait_hours"],
                    "calls_over_60s": int(cc_speed["calls_over_60s"]),
                    "max_latency_s": cc_speed["max_latency_s"],
                    "thinking_turns": int(cc_turns_thinking["thinking_turns"]),
                    "total_turns": int(cc_turns_thinking["total_turns"]),
                },
                "agy": {
                    "med_tps": agy_req_speed["med_tps"], "p90_tps": agy_req_speed["p90_tps"],
                    "samples": int(agy_req_speed["speed_samples"]),
                    "med_first_thought_ms": agy_req_speed["med_first_thought_ms"],
                    "med_first_answer_ms": agy_req_speed["med_first_answer_ms"],
                    "thinking_ratio_sample": round(agy_think_ratio * 100, 1),
                    "thinking_tokens_est": agy_thinking_est,
                    "thinking_steps": int(agy_extra["thinking_steps"] or 0),
                    "thinking_chars": int(agy_extra["thinking_chars"] or 0),
                    "content_chars": int(agy_extra["content_chars"] or 0),
                    "peak_ctx": int(agy_extra["peak_ctx"] or 0), "peak_out": int(agy_extra["peak_out"] or 0),
                    "max_tool_burst": int(agy_extra["max_tool_burst"] or 0),
                    "avg_tools_per_step": agy_extra["avg_tools_per_step"],
                    "burst_4plus": int(agy_extra["burst_4plus"] or 0),
                },
                "codex": {
                    "reasoning_tokens": codex_reasoning_exact,
                    "reasoning_pct_of_out": round(codex_reasoning_exact * 100.0 / max(full_summary["providers"]["codex"]["output"], 1), 1),
                    "med_ttft_ms": codex_extra["med_ttft_ms"], "max_turn_ms": codex_extra["max_turn_ms"],
                    "peak_ctx": int(codex_extra["peak_ctx"] or 0), "peak_out": int(codex_extra["peak_out"] or 0),
                },
                "model_speed_rank": model_speed_rank,
                "latency_buckets": latency_buckets,
                "http_status_dist": http_status_dist,
            },
            "distributions": {
                "context_depth": context_depth,
                "cache_efficiency": cache_eff_hist,
                "session_depth": session_depth,
                "circadian": circadian,
                "monthly_model_evolution": monthly_model_evo_list,
                "cc_versions": cc_versions_all,
                "weekly_concurrency": weekly_concurrency,
                "tool_dna": tool_dna,
                "radar_3axis": radar_3axis,
            },
            "archetype": archetype,
            "highlights": {
                "concurrency_top5": concurrency_peak,
                "session_records": session_records,
                "peak_slot_tokens": peak_slot_tokens,
                "peak_slot_calls": peak_slot_calls,
                "active_hours_pg": {
                    "total_hours": round(int(active_time_stats["total_5m_buckets"]) * 5 / 60.0, 1),
                    "cc_hours": round(int(active_time_stats["cc_5m_buckets"]) * 5 / 60.0, 1),
                    "agy_hours": round(int(active_time_stats["agy_5m_buckets"]) * 5 / 60.0, 1),
                    "codex_hours": round(int(active_time_stats["codex_5m_buckets"]) * 5 / 60.0, 1),
                    "cc_archive_hours": sum(d.get("active_hours", 0) for d in cc_archive["days"]),
                },
                "subagents": subagent_stats,
                "max_subagent_fanout": max_fanout_n,
            },
            "daily_series": daily_series,
            "heatmap_7x24": heatmap_7x24,
            "models": models_list,
            "tools": {
                "canonical_top": canonical_tools[:24],
                "raw_top": raw_tools_list[:40],
                "total_tool_calls": sum(t["calls"] for t in raw_tools_list),
                "by_provider_totals": {
                    "cc": sum(t["calls"] for t in raw_tools_list if t["provider"] == "cc"),
                    "agy": sum(t["calls"] for t in raw_tools_list if t["provider"] == "agy"),
                    "codex": sum(t["calls"] for t in raw_tools_list if t["provider"] == "codex"),
                },
            },
            "harness_telemetry": {
                "compaction": compaction_summary,
                "microcompact": micro_summary,
                "budget": budget_summary,
                "cache_diagnostics": cache_diag_summary,
                "delegations": delegations_summary,
                "quota_buckets": quota_summary,
                "quota_daily": quota_daily,
                "cc_ratelimit_headers": cc_rl_stats,
            },
        }

        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
        step(f"DONE -> {out_path} ({out_path.stat().st_size:,} bytes)")
        print("QUARTERS (FULL):", [(x["quarter"], round(x["total"]/1e9, 2), x["qoq_pct"], x["share_pct"]) for x in full_summary["quarters"]])
        print("MILESTONES:", [(m["label"], m["date"], m["days_from_prev"]) for m in full_summary["milestones"]])
        if cc_versions_all:
            print("CC VERSIONS:", len(cc_versions_all), cc_versions_all[0]["cc_version"], "->", cc_versions_all[-1]["cc_version"])
    finally:
        conn.close()


if __name__ == "__main__":
    main()
