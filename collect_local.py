#!/usr/bin/env python3
"""Zero-dependency local log collector for 2026 AI Wrapped (CC · AGY · Codex).

Uses Python 3 standard library ONLY (no pip install, no database required).
Strictly READ ONLY against local CLI transcript directories:
  - Claude Code:   ~/.claude/projects/**/*.jsonl (and optional ~/.claude-*/projects)
  - Antigravity:   ~/.gemini/antigravity-cli/brain/**/.system_generated/logs/transcript_full.jsonl
  - OpenAI Codex:  ~/.codex/sessions/**/rollout-*.jsonl

Privacy guarantee:
  Only dates, hours, model names, standard tool names, and numerical token/call counts
  are aggregated. Zero prompts, titles, file paths, hostnames, or session UUIDs are emitted.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

DEFAULT_TZ_OFFSET_HOURS = 9  # Asia/Seoul (KST); override with --tz-offset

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
    "claude-sonnet-5": (3.0, 3.75, 0.30, 15.0),
    "claude-sonnet-4-6": (3.0, 3.75, 0.30, 15.0),
    "claude-haiku-5-5": (1.0, 1.25, 0.10, 5.0),
    "claude-haiku-4-5-20251001": (1.0, 1.25, 0.10, 5.0),
    "gemini-4-neon-xhigh": (2.50, 0.0, 0.25, 15.0),
    "gemini-4-neon-high": (2.50, 0.0, 0.25, 15.0),
    "gemini-4-neon-medium": (2.50, 0.0, 0.25, 15.0),
    "gemini-4-neon-low": (2.50, 0.0, 0.25, 15.0),
    "gemini-4-carbon-high": (1.25, 0.0, 0.125, 10.0),
    "gemini-4-hydrogen-high": (0.50, 0.0, 0.05, 3.0),
    "gpt-6.3-astra": (2.50, 0.0, 0.25, 15.0),
    "gpt-5.4": (2.50, 0.0, 0.25, 15.0),
    "gpt-5.3-codex": (2.0, 0.0, 0.20, 12.0),
    "gpt-5.2-codex": (2.0, 0.0, 0.20, 12.0),
}
DEFAULT_PRICING = (3.0, 3.75, 0.30, 15.0)

TOOL_CANONICAL_MAP: Dict[str, Tuple[str, str]] = {
    "Bash": ("terminal", "터미널 실행"),
    "run_command": ("terminal", "터미널 실행"),
    "exec": ("terminal", "터미널 실행"),
    "shell": ("terminal", "터미널 실행"),
    "Read": ("read_file", "파일 읽기"),
    "read_file": ("read_file", "파일 읽기"),
    "Edit": ("edit_file", "파일 수정"),
    "MultiEdit": ("edit_file", "파일 수정"),
    "edit_file": ("edit_file", "파일 수정"),
    "apply_patch": ("edit_file", "파일 수정"),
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
    "TodoWrite": ("task_plan", "작업/체크리스트 관리"),
    "TaskCreate": ("task_plan", "작업/체크리스트 관리"),
    "TaskUpdate": ("task_plan", "작업/체크리스트 관리"),
    "update_steps": ("task_plan", "작업/체크리스트 관리"),
    "manage_task": ("bg_task", "백그라운드 작업 제어"),
    "wait": ("bg_task", "백그라운드 작업 제어"),
    "AskUserQuestion": ("user_ask", "사용자 확인/질문"),
    "ask_question": ("user_ask", "사용자 확인/질문"),
}

_ISO_RE = re.compile(r"(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2}:\d{2})(\.\d+)?(Z|z|[+-]\d{2}:?\d{2})?")


def parse_ts(val: Any, tz: timezone) -> Optional[datetime]:
    if isinstance(val, (int, float)) and val > 1_500_000_000:
        if val > 1e12:
            val /= 1000.0
        return datetime.fromtimestamp(val, tz=timezone.utc).astimezone(tz)
    if not isinstance(val, str):
        return None
    m = _ISO_RE.match(val.strip())
    if not m:
        return None
    try:
        dt = datetime.strptime(f"{m.group(1)}T{m.group(2)}", "%Y-%m-%dT%H:%M:%S")
    except ValueError:
        return None
    off = m.group(4)
    if not off or off in ("Z", "z"):
        dt = dt.replace(tzinfo=timezone.utc)
    else:
        digits = off[1:].replace(":", "")
        delta = timedelta(hours=int(digits[:2]), minutes=int(digits[2:]))
        dt = dt.replace(tzinfo=timezone(delta if off[0] == "+" else -delta))
    return dt.astimezone(tz)


def est_api_usd(model: str, u_in: int, cw: int, cr: int, out: int) -> float:
    p_in, p_cw, p_cr, p_out = MODEL_PRICING_PER_1M.get(model, DEFAULT_PRICING)
    return (u_in * p_in + cw * p_cw + cr * p_cr + out * p_out) / 1_000_000.0


def quarter_of(ym: str) -> str:
    return f"Q{(int(ym.split('-')[1]) - 1) // 3 + 1}"


def compute_streaks(dates: List[str]) -> Dict[str, Any]:
    if not dates:
        return {"longest_days": 0, "longest_start": None, "longest_end": None, "current_days": 0}
    dts = sorted({date.fromisoformat(d) for d in dates})
    best = cur = 1
    bs = be = cs = dts[0]
    for i in range(1, len(dts)):
        if (dts[i] - dts[i - 1]).days == 1:
            cur += 1
            if cur > best:
                best, bs, be = cur, cs, dts[i]
        else:
            cur, cs = 1, dts[i]
    tail = 1
    for i in range(len(dts) - 1, 0, -1):
        if (dts[i] - dts[i - 1]).days == 1:
            tail += 1
        else:
            break
    return {"longest_days": best, "longest_start": bs.isoformat(), "longest_end": be.isoformat(), "current_days": tail, "current_end": dts[-1].isoformat()}


class Accumulator:
    def __init__(self, year: int, tz: timezone) -> None:
        self.year = year
        self.tz = tz
        self.daily: Dict[Tuple[str, str], Dict[str, Any]] = {}
        self.models: Dict[Tuple[str, str], Dict[str, Any]] = {}
        self.monthly_models: Dict[Tuple[str, str], int] = defaultdict(int)
        self.heatmap = [[{"calls": 0, "tokens": 0, "cc": 0, "agy": 0, "codex": 0} for _ in range(24)] for _ in range(7)]
        self.circadian = {
            "weekday": {"dawn": 0, "morning": 0, "afternoon": 0, "evening": 0, "total": 0, "calls": 0},
            "weekend": {"dawn": 0, "morning": 0, "afternoon": 0, "evening": 0, "total": 0, "calls": 0},
        }
        self.ctx_buckets: Dict[int, Dict[str, Any]] = {
            1: {"label": "<25K", "ord": 1, "calls": 0, "cc": 0, "agy": 0, "codex": 0},
            2: {"label": "25–50K", "ord": 2, "calls": 0, "cc": 0, "agy": 0, "codex": 0},
            3: {"label": "50–100K", "ord": 3, "calls": 0, "cc": 0, "agy": 0, "codex": 0},
            4: {"label": "100–200K", "ord": 4, "calls": 0, "cc": 0, "agy": 0, "codex": 0},
            5: {"label": "200–350K", "ord": 5, "calls": 0, "cc": 0, "agy": 0, "codex": 0},
            6: {"label": "350–500K", "ord": 6, "calls": 0, "cc": 0, "agy": 0, "codex": 0},
            7: {"label": "500–750K", "ord": 7, "calls": 0, "cc": 0, "agy": 0, "codex": 0},
            8: {"label": "750K–1M", "ord": 8, "calls": 0, "cc": 0, "agy": 0, "codex": 0},
        }
        self.cache_buckets: Dict[int, Dict[str, Any]] = {
            1: {"label": "0%", "ord": 1, "calls": 0},
            2: {"label": "<50%", "ord": 2, "calls": 0},
            3: {"label": "50–80%", "ord": 3, "calls": 0},
            4: {"label": "80–95%", "ord": 4, "calls": 0},
            5: {"label": "95–99%", "ord": 5, "calls": 0},
            6: {"label": "99%+", "ord": 6, "calls": 0},
        }
        self.sessions: Dict[Tuple[str, str], Dict[str, Any]] = {}
        self.buckets_5m: Dict[int, Set[str]] = defaultdict(set)
        self.buckets_5m_ts: Dict[int, datetime] = {}
        self.tools: Dict[Tuple[str, str], Dict[str, int]] = defaultdict(lambda: {"calls": 0, "err": 0})
        self.peak_ctx = {"cc": 0, "agy": 0, "codex": 0}
        self.peak_out = {"cc": 0, "agy": 0, "codex": 0}
        self.thinking_turns_cc = 0
        self.total_turns_cc = 0
        self.agy_thinking_chars = 0
        self.agy_max_burst = 0
        self.agy_burst_4plus = 0
        self.codex_reasoning_tok = 0
        self.seen_cc_msg_ids: Set[str] = set()

    def add_call(
        self,
        prov: str,
        sid: str,
        dt: datetime,
        model: str,
        u_in: int,
        cw: int,
        cr: int,
        out: int,
    ) -> None:
        if dt.year != self.year:
            return
        u_in, cw, cr, out = max(0, u_in), max(0, cw), max(0, cr), max(0, out)
        tot = u_in + cw + cr + out
        if tot == 0:
            return
        ds = dt.strftime("%Y-%m-%d")
        ym = ds[:7]
        dow, hr = dt.weekday(), dt.hour
        tot_in = u_in + cw + cr

        d = self.daily.setdefault((prov, ds), {
            "calls": 0, "sessions": set(), "uncached_in": 0, "cache_write": 0, "cache_read": 0, "output": 0, "total": 0
        })
        d["calls"] += 1
        d["sessions"].add(sid)
        d["uncached_in"] += u_in
        d["cache_write"] += cw
        d["cache_read"] += cr
        d["output"] += out
        d["total"] += tot

        m = self.models.setdefault((prov, model), {
            "provider": prov, "model": model, "calls": 0, "sessions": set(),
            "first_date": ds, "last_date": ds, "uncached_in": 0, "cache_write": 0, "cache_read": 0, "output": 0, "total": 0, "peak_ctx": 0,
        })
        m["calls"] += 1
        m["sessions"].add(sid)
        m["first_date"] = min(m["first_date"], ds)
        m["last_date"] = max(m["last_date"], ds)
        m["uncached_in"] += u_in
        m["cache_write"] += cw
        m["cache_read"] += cr
        m["output"] += out
        m["total"] += tot
        m["peak_ctx"] = max(m["peak_ctx"], tot_in)

        self.monthly_models[(ym, model)] += tot

        cell = self.heatmap[dow][hr]
        cell["calls"] += 1
        cell["tokens"] += tot
        cell[prov] += 1

        ckind = "weekday" if dow < 5 else "weekend"
        tod = "dawn" if hr < 6 else ("morning" if hr < 12 else ("afternoon" if hr < 18 else "evening"))
        self.circadian[ckind][tod] += tot
        self.circadian[ckind]["total"] += tot
        self.circadian[ckind]["calls"] += 1

        ord_c = (1 if tot_in < 25000 else 2 if tot_in < 50000 else 3 if tot_in < 100000 else
                 4 if tot_in < 200000 else 5 if tot_in < 350000 else 6 if tot_in < 500000 else
                 7 if tot_in < 750000 else 8)
        self.ctx_buckets[ord_c]["calls"] += 1
        self.ctx_buckets[ord_c][prov] += 1

        if tot_in > 0:
            ratio = cr / tot_in
            ord_ch = 1 if cr == 0 else (2 if ratio < 0.5 else 3 if ratio < 0.8 else 4 if ratio < 0.95 else 5 if ratio < 0.99 else 6)
            self.cache_buckets[ord_ch]["calls"] += 1

        self.peak_ctx[prov] = max(self.peak_ctx[prov], tot_in)
        self.peak_out[prov] = max(self.peak_out[prov], out)

        ep = dt.timestamp()
        s = self.sessions.setdefault((prov, sid), {"prov": prov, "first": ep, "last": ep, "start_date": ds, "calls": 0, "tokens": 0, "peak_ctx": 0})
        s["first"] = min(s["first"], ep)
        s["last"] = max(s["last"], ep)
        s["start_date"] = min(s["start_date"], ds)
        s["calls"] += 1
        s["tokens"] += tot
        s["peak_ctx"] = max(s["peak_ctx"], tot_in)

        b5 = int(ep // 300)
        self.buckets_5m[b5].add(f"{prov}:{sid}")
        if b5 not in self.buckets_5m_ts:
            self.buckets_5m_ts[b5] = datetime.fromtimestamp(b5 * 300, tz=timezone.utc).astimezone(self.tz)

    def add_tool(self, prov: str, name: str, is_err: bool = False) -> None:
        if not name:
            return
        if name.startswith("mcp__"):
            name = "mcp_external_tool"
        t = self.tools[(prov, name)]
        t["calls"] += 1
        if is_err:
            t["err"] += 1


def scan_claude_code(roots: Iterable[Path], acc: Accumulator) -> int:
    files = 0
    for root in roots:
        proj = root / "projects"
        if not proj.is_dir():
            continue
        for p in proj.rglob("*.jsonl"):
            files += 1
            sid = p.stem
            try:
                with p.open("r", encoding="utf-8", errors="replace") as fh:
                    for line in fh:
                        if not line.strip():
                            continue
                        try:
                            obj = json.loads(line)
                        except ValueError:
                            continue
                        if not isinstance(obj, dict) or obj.get("type") != "assistant":
                            continue
                        msg = obj.get("message")
                        if not isinstance(msg, dict):
                            continue
                        mid = msg.get("id")
                        if isinstance(mid, str):
                            if mid in acc.seen_cc_msg_ids:
                                continue
                            acc.seen_cc_msg_ids.add(mid)
                        dt = parse_ts(obj.get("timestamp"), acc.tz)
                        if not dt or dt.year != acc.year:
                            continue
                        usage = msg.get("usage")
                        if isinstance(usage, dict):
                            acc.total_turns_cc += 1
                            acc.add_call(
                                "cc", str(obj.get("sessionId") or sid), dt,
                                str(msg.get("model") or "(unknown)"),
                                int(usage.get("input_tokens") or 0),
                                int(usage.get("cache_creation_input_tokens") or 0),
                                int(usage.get("cache_read_input_tokens") or 0),
                                int(usage.get("output_tokens") or 0),
                            )
                        content = msg.get("content")
                        if isinstance(content, list):
                            has_think = False
                            for blk in content:
                                if not isinstance(blk, dict):
                                    continue
                                bt = blk.get("type")
                                if bt == "thinking":
                                    has_think = True
                                elif bt == "tool_use":
                                    acc.add_tool("cc", str(blk.get("name") or ""))
                            if has_think:
                                acc.thinking_turns_cc += 1
            except OSError:
                continue
    return files


def scan_antigravity(root: Path, acc: Accumulator) -> int:
    brain = root / "brain"
    if not brain.is_dir():
        return 0
    files = 0
    for conv_dir in sorted(brain.iterdir()):
        if not conv_dir.is_dir():
            continue
        logs_dir = conv_dir / ".system_generated" / "logs"
        p = logs_dir / "transcript_full.jsonl"
        if not p.is_file():
            p = logs_dir / "transcript.jsonl"
        if not p.is_file():
            continue
        files += 1
        sid = conv_dir.name
        try:
            with p.open("r", encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    if not line.strip():
                        continue
                    try:
                        obj = json.loads(line)
                    except ValueError:
                        continue
                    if not isinstance(obj, dict):
                        continue
                    dt = parse_ts(obj.get("created_at") or obj.get("timestamp"), acc.tz)
                    if not dt or dt.year != acc.year:
                        continue
                    th = obj.get("thinking")
                    if isinstance(th, str):
                        acc.agy_thinking_chars += len(th)
                    tcs = obj.get("tool_calls")
                    if isinstance(tcs, list) and tcs:
                        acc.agy_max_burst = max(acc.agy_max_burst, len(tcs))
                        if len(tcs) >= 4:
                            acc.agy_burst_4plus += 1
                        for tc in tcs:
                            if isinstance(tc, dict):
                                acc.add_tool("agy", str(tc.get("name") or ""))
                    inp, cr, out = obj.get("input_tokens"), obj.get("cache_read_tokens"), obj.get("output_tokens")
                    if inp is not None or cr is not None or out is not None:
                        model = str(obj.get("model") or ("(compaction)" if obj.get("type") == "CHECKPOINT" else "(unknown)"))
                        acc.add_call("agy", sid, dt, model, int(inp or 0), 0, int(cr or 0), int(out or 0))
        except OSError:
            continue
    return files


def scan_codex(roots: Iterable[Path], acc: Accumulator) -> int:
    files = 0
    for root in roots:
        sess_dir = root / "sessions"
        if not sess_dir.is_dir():
            continue
        for p in sess_dir.rglob("rollout-*.jsonl"):
            files += 1
            sid = p.stem
            active_model = "(unknown)"
            last_total_sig = None
            try:
                with p.open("r", encoding="utf-8", errors="replace") as fh:
                    for line in fh:
                        if not line.strip():
                            continue
                        try:
                            obj = json.loads(line)
                        except ValueError:
                            continue
                        if not isinstance(obj, dict):
                            continue
                        dt = parse_ts(obj.get("timestamp"), acc.tz)
                        tp = obj.get("type")
                        pl = obj.get("payload") if isinstance(obj.get("payload"), dict) else {}
                        if tp == "turn_context" and isinstance(pl.get("model"), str):
                            active_model = pl["model"]
                        elif tp == "response_item" and pl.get("type") in ("function_call", "custom_tool_call") and dt and dt.year == acc.year:
                            acc.add_tool("codex", str(pl.get("name") or pl.get("type") or ""))
                        elif tp in ("token_usage_record", "event_msg") and dt:
                            usage = None
                            tot_usage = None
                            if tp == "token_usage_record":
                                if isinstance(pl.get("model"), str):
                                    active_model = pl["model"]
                                usage = pl.get("usage")
                                tot_usage = pl.get("thread_token_usage")
                            elif pl.get("type") == "token_count":
                                info = pl.get("info") if isinstance(pl.get("info"), dict) else {}
                                usage = info.get("last_token_usage")
                                tot_usage = info.get("total_token_usage")
                            if isinstance(usage, dict):
                                sig = tuple(int(tot_usage.get(k) or 0) for k in ("input_tokens", "cached_input_tokens", "output_tokens", "total_tokens")) if isinstance(tot_usage, dict) else None
                                if sig and sig == last_total_sig:
                                    continue
                                if sig:
                                    last_total_sig = sig
                                raw_in = int(usage.get("input_tokens") or 0)
                                cr = int(usage.get("cached_input_tokens") or 0)
                                out = int(usage.get("output_tokens") or 0)
                                reas = int(usage.get("reasoning_output_tokens") or 0)
                                # OpenAI Responses API: input_tokens INCLUDES cached_input_tokens
                                u_in = max(0, raw_in - cr)
                                if dt.year == acc.year:
                                    acc.codex_reasoning_tok += reas
                                acc.add_call("codex", sid, dt, active_model, u_in, 0, cr, out)
            except OSError:
                continue
    return files


def build_payload(acc: Accumulator) -> Dict[str, Any]:
    all_dates = sorted({ds for _, ds in acc.daily.keys()})
    if not all_dates:
        raise SystemExit(f"No {acc.year} token records found in scanned local directories.")
    first_d, last_d = all_dates[0], all_dates[-1]

    daily_series = []
    cur, end = date.fromisoformat(f"{acc.year}-01-01"), date.fromisoformat(last_d)
    while cur <= end:
        ds = cur.isoformat()
        iso_yr, iso_wk, _ = cur.isocalendar()

        def pack(p: str) -> Dict[str, int]:
            row = acc.daily.get((p, ds))
            if not row:
                return {"calls": 0, "sessions": 0, "uncached_in": 0, "cache_write": 0, "cache_read": 0, "output": 0, "total": 0}
            return {
                "calls": row["calls"], "sessions": len(row["sessions"]),
                "uncached_in": row["uncached_in"], "cache_write": row["cache_write"],
                "cache_read": row["cache_read"], "output": row["output"], "total": row["total"],
            }

        daily_series.append({
            "date": ds, "dow": cur.weekday(), "week": f"{iso_yr}-W{iso_wk:02d}", "quarter": quarter_of(ds[:7]),
            "cc_source": "local" if ("cc", ds) in acc.daily else None,
            "cc": pack("cc"), "agy": pack("agy"), "codex": pack("codex"), "med_tps": None,
        })
        cur += timedelta(days=1)

    # Models
    models_list = []
    for (prov, mname), m in acc.models.items():
        usd = round(est_api_usd(mname, m["uncached_in"], m["cache_write"], m["cache_read"], m["output"]), 2)
        models_list.append({
            "provider": prov, "model": mname, "calls": m["calls"], "sessions": len(m["sessions"]),
            "first_date": m["first_date"], "last_date": m["last_date"],
            "uncached_in": m["uncached_in"], "cache_write": m["cache_write"],
            "cache_read": m["cache_read"], "output": m["output"], "total": m["total"],
            "med_tps": None, "peak_ctx": m["peak_ctx"],
            "archive_calls": 0, "archive_uncached_in": 0, "archive_cache_write": 0, "archive_cache_read": 0, "archive_output": 0,
            "api_usd_pg": usd, "api_usd_archive": 0.0,
        })
    models_list.sort(key=lambda x: x["total"], reverse=True)

    # Monthly model evolution
    mm_by_ym: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for (ym, mn), v in acc.monthly_models.items():
        mm_by_ym[ym][mn] += v
    evo_list = []
    for ym in sorted(mm_by_ym):
        items = sorted(mm_by_ym[ym].items(), key=lambda x: x[1], reverse=True)
        tot = sum(v for _, v in items) or 1
        top = [{"model": m, "tokens": v, "pct": round(v * 100.0 / tot, 1)} for m, v in items[:5]]
        oth = sum(v for _, v in items[5:])
        if oth > 0:
            top.append({"model": "other", "tokens": oth, "pct": round(oth * 100.0 / tot, 1)})
        evo_list.append({"ym": ym, "total": tot, "top_models": top})

    # Summaries
    provs = {p: {"calls": 0, "sessions": 0, "uncached_in": 0, "cache_write": 0, "cache_read": 0, "output": 0, "total": 0, "active_dates": []} for p in ("cc", "agy", "codex")}
    for (p, _), s in acc.sessions.items():
        provs[p]["sessions"] += 1
    monthly: Dict[str, Any] = {}
    quarterly: Dict[str, Any] = {
        qname: {
            "quarter": qname, "calls": 0, "active_days": 0, "uncached_in": 0, "cache_write": 0, "cache_read": 0, "output": 0, "total": 0,
            "cc_total": 0, "agy_total": 0, "codex_total": 0, "cc_calls": 0, "agy_calls": 0, "codex_calls": 0,
            "start_date": f"{acc.year}-{(qi*3)+1:02d}-01", "end_date": f"{acc.year}-{(qi*3)+1:02d}-01",
        }
        for qi, qname in enumerate(("Q1", "Q2", "Q3", "Q4"))
    }
    weekly: Dict[str, Any] = {}
    active_dates, velocity, active_recs, milestones = [], [], [], []
    grand_est_total = sum(d["cc"]["total"] + d["agy"]["total"] + d["codex"]["total"] for d in daily_series)
    if grand_est_total < 1e9:
        thresholds = [10e6, 50e6, 100e6, 250e6, 500e6, 750e6]
    elif grand_est_total < 10e9:
        thresholds = [100e6, 500e6, 1e9, 2.5e9, 5e9, 7.5e9]
    elif grand_est_total < 30e9:
        thresholds = [500e6, 1e9, 2.5e9, 5e9, 7.5e9, 10e9, 15e9, 20e9, 25e9]
    else:
        thresholds = [1e9, 10e9, 25e9, 50e9, 75e9, 100e9, 125e9, 150e9, 200e9]
    cum = 0
    th_i = 0
    first_seen = prev_ms = None
    r7: List[int] = []
    r30: List[int] = []
    busiest_tok = {"date": None, "total": 0, "calls": 0, "sessions": 0, "cc": 0, "agy": 0, "codex": 0}
    busiest_calls = {"date": None, "total": 0, "calls": 0, "sessions": 0}

    def fmt_ms_label(th_val: float) -> str:
        if th_val >= 1e9:
            b = th_val / 1e9
            return f"{b:.1f}B" if b % 1 else f"{int(b)}B"
        return f"{int(th_val / 1e6)}M"

    for d in daily_series:
        ds, ym, qt, wk = d["date"], d["date"][:7], d["quarter"], d["week"]
        dtot = d["cc"]["total"] + d["agy"]["total"] + d["codex"]["total"]
        dcalls = d["cc"]["calls"] + d["agy"]["calls"] + d["codex"]["calls"]
        dsess = d["cc"]["sessions"] + d["agy"]["sessions"] + d["codex"]["sessions"]
        if dtot > 0:
            active_dates.append(ds)
            active_recs.append({"date": ds, "dow": d["dow"], "total": dtot, "calls": dcalls, "cc": d["cc"]["total"], "agy": d["agy"]["total"], "codex": d["codex"]["total"]})
            if first_seen is None:
                first_seen = prev_ms = ds
            cum += dtot
            while th_i < len(thresholds) and cum >= thresholds[th_i]:
                th = thresholds[th_i]
                milestones.append({
                    "label": fmt_ms_label(th), "threshold": int(th), "date": ds,
                    "days_from_prev": (date.fromisoformat(ds) - date.fromisoformat(prev_ms)).days,
                    "days_from_start": (date.fromisoformat(ds) - date.fromisoformat(first_seen)).days,
                    "cum_at_date": cum,
                })
                prev_ms = ds
                th_i += 1
            if dtot > busiest_tok["total"]:
                busiest_tok = {"date": ds, "total": dtot, "calls": dcalls, "sessions": dsess, "cc": d["cc"]["total"], "agy": d["agy"]["total"], "codex": d["codex"]["total"]}
            if dcalls > busiest_calls["calls"]:
                busiest_calls = {"date": ds, "total": dtot, "calls": dcalls, "sessions": dsess}
        if first_seen and ds >= first_seen:
            r7.append(dtot)
            if len(r7) > 7:
                r7.pop(0)
            r30.append(dtot)
            if len(r30) > 30:
                r30.pop(0)
            velocity.append({"date": ds, "total": dtot, "cum": cum, "ma7": round(sum(r7)/len(r7)), "ma30": round(sum(r30)/len(r30))})

        for pk in ("cc", "agy", "codex"):
            if d[pk]["total"] > 0:
                provs[pk]["active_dates"].append(ds)
            for f in ("calls", "uncached_in", "cache_write", "cache_read", "output", "total"):
                provs[pk][f] += d[pk][f]
        for bdict, bkey, fid in ((monthly, ym, "ym"), (quarterly, qt, "quarter"), (weekly, wk, "week")):
            b = bdict.setdefault(bkey, {
                fid: bkey, "calls": 0, "active_days": 0, "uncached_in": 0, "cache_write": 0, "cache_read": 0, "output": 0, "total": 0,
                "cc_total": 0, "agy_total": 0, "codex_total": 0, "cc_calls": 0, "agy_calls": 0, "codex_calls": 0, "start_date": ds, "end_date": ds,
            })
            b["end_date"] = ds
            if dtot > 0:
                b["active_days"] += 1
            b["calls"] += dcalls
            for f in ("uncached_in", "cache_write", "cache_read", "output", "total"):
                b[f] += d["cc"][f] + d["agy"][f] + d["codex"][f]
            b["cc_total"] += d["cc"]["total"]
            b["agy_total"] += d["agy"]["total"]
            b["codex_total"] += d["codex"]["total"]
            b["cc_calls"] += d["cc"]["calls"]
            b["agy_calls"] += d["agy"]["calls"]
            b["codex_calls"] += d["codex"]["calls"]

    api_usd = {"cc": 0.0, "agy": 0.0, "codex": 0.0}
    for m in models_list:
        api_usd[m["provider"]] += m["api_usd_pg"]

    totals = {
        "calls": sum(p["calls"] for p in provs.values()),
        "sessions": sum(p["sessions"] for p in provs.values()),
        "uncached_in": sum(p["uncached_in"] for p in provs.values()),
        "cache_write": sum(p["cache_write"] for p in provs.values()),
        "cache_read": sum(p["cache_read"] for p in provs.values()),
        "output": sum(p["output"] for p in provs.values()),
        "total": sum(p["total"] for p in provs.values()),
        "active_days": len(active_dates), "first_date": active_dates[0], "last_date": active_dates[-1],
        "api_usd_est": round(sum(api_usd.values()), 2),
    }
    tin = totals["uncached_in"] + totals["cache_write"] + totals["cache_read"]
    totals["total_input"] = tin
    totals["cache_hit_pct"] = round(totals["cache_read"] * 100.0 / max(tin, 1), 2)
    totals["daily_avg_tokens"] = round(totals["total"] / max(totals["active_days"], 1))
    totals["avg_input_per_call"] = round(tin / max(totals["calls"], 1))
    totals["avg_output_per_call"] = round(totals["output"] / max(totals["calls"], 1))

    prov_cards = {}
    for pk, pv in provs.items():
        ad = pv.pop("active_dates")
        pin = pv["uncached_in"] + pv["cache_write"] + pv["cache_read"]
        pv.update({
            "active_days": len(ad), "first_date": ad[0] if ad else None, "last_date": ad[-1] if ad else None,
            "total_input": pin, "cache_hit_pct": round(pv["cache_read"] * 100.0 / max(pin, 1), 2) if pin else 0.0,
            "daily_avg_tokens": round(pv["total"] / max(len(ad), 1)) if ad else 0,
            "avg_input_per_call": round(pin / max(pv["calls"], 1)) if pv["calls"] else 0,
            "avg_output_per_call": round(pv["output"] / max(pv["calls"], 1)) if pv["calls"] else 0,
            "share_pct": round(pv["total"] * 100.0 / max(totals["total"], 1), 2),
            "api_usd_est": round(api_usd[pk], 2),
        })
        prov_cards[pk] = pv

    def fin(bdict: Dict[str, Any], keep_empty: bool = False) -> List[Dict[str, Any]]:
        out, prev = [], 0
        for _, v in sorted(bdict.items()):
            if v["total"] <= 0 and not keep_empty:
                continue
            bin_ = v["uncached_in"] + v["cache_write"] + v["cache_read"]
            v["cache_hit_pct"] = round(v["cache_read"] * 100.0 / max(bin_, 1), 2) if bin_ else 0.0
            v["avg_ctx"] = round(bin_ / max(v["calls"], 1)) if v["calls"] else 0
            v["share_pct"] = round(v["total"] * 100.0 / max(totals["total"], 1), 1)
            v["qoq_pct"] = round((v["total"] - prev) * 100.0 / prev, 1) if prev > 0 else None
            if v["total"] > 0:
                prev = v["total"]
            out.append(v)
        return out

    # Concurrency & Session depth
    conc_list = []
    wk_conc: Dict[str, Dict[str, Any]] = {}
    for b5, sids in acc.buckets_5m.items():
        dt = acc.buckets_5m_ts[b5]
        c_cc = sum(1 for x in sids if x.startswith("cc:"))
        c_agy = sum(1 for x in sids if x.startswith("agy:"))
        c_cdx = sum(1 for x in sids if x.startswith("codex:"))
        conc_list.append({"bucket_kst": dt.strftime("%Y-%m-%d %H:%M"), "concurrent_sessions": len(sids), "cc_sess": c_cc, "agy_sess": c_agy, "codex_sess": c_cdx})
        iy, iw, _ = dt.isocalendar()
        wk = f"{iy}-W{iw:02d}"
        wc = wk_conc.setdefault(wk, {"week": wk, "week_start": dt.strftime("%Y-%m-%d"), "max_conc": 0, "sum": 0, "n": 0, "max_cc": 0, "max_agy": 0, "max_codex": 0})
        wc["week_start"] = min(wc["week_start"], dt.strftime("%Y-%m-%d"))
        wc["max_conc"] = max(wc["max_conc"], len(sids))
        wc["sum"] += len(sids)
        wc["n"] += 1
        wc["max_cc"] = max(wc["max_cc"], c_cc)
        wc["max_agy"] = max(wc["max_agy"], c_agy)
        wc["max_codex"] = max(wc["max_codex"], c_cdx)
    conc_list.sort(key=lambda x: x["concurrent_sessions"], reverse=True)
    weekly_concurrency = [{k: v for k, v in w.items() if k not in ("sum", "n")} | {"avg_conc": round(w["sum"]/max(w["n"], 1), 2)} for _, w in sorted(wk_conc.items())]

    sess_vals = list(acc.sessions.values())
    sess_records = []
    long_cands = [x for x in sess_vals if x["calls"] >= 20 and (x["last"] - x["first"]) <= 86400 * 3]
    if not long_cands:
        long_cands = [x for x in sess_vals if x["calls"] >= 2 and (x["last"] - x["first"]) <= 86400 * 3]
    if not long_cands:
        long_cands = sess_vals
    for kind, key_fn, pool in (
        ("most_calls", lambda x: x["calls"], sess_vals),
        ("most_tokens", lambda x: x["tokens"], sess_vals),
        ("longest_active", lambda x: x["last"] - x["first"], long_cands),
    ):
        for s in sorted(pool, key=key_fn, reverse=True)[:5]:
            sess_records.append({
                "kind": kind, "prov": s["prov"], "start_date": s["start_date"],
                "hours": round((s["last"] - s["first"]) / 3600.0, 1),
                "calls": s["calls"], "tokens": s["tokens"], "peak_ctx": s["peak_ctx"],
            })

    sdepth = {
        1: {"label": "1–5", "ord": 1, "sessions": 0, "total_calls": 0},
        2: {"label": "6–20", "ord": 2, "sessions": 0, "total_calls": 0},
        3: {"label": "21–50", "ord": 3, "sessions": 0, "total_calls": 0},
        4: {"label": "51–150", "ord": 4, "sessions": 0, "total_calls": 0},
        5: {"label": "151–500", "ord": 5, "sessions": 0, "total_calls": 0},
        6: {"label": "500+", "ord": 6, "sessions": 0, "total_calls": 0},
    }
    for s in sess_vals:
        c = s["calls"]
        ob = 1 if c <= 5 else 2 if c <= 20 else 3 if c <= 50 else 4 if c <= 150 else 5 if c <= 500 else 6
        sdepth[ob]["sessions"] += 1
        sdepth[ob]["total_calls"] += c

    # Tools & DNA
    raw_tools, canon = [], {}
    for (prov, name), tv in acc.tools.items():
        raw_tools.append({"provider": prov, "tool": name, "calls": tv["calls"], "err_calls": None, "err_pct": None})
        cid, clbl = TOOL_CANONICAL_MAP.get(name, (f"other:{name}", name))
        c = canon.setdefault(cid, {"id": cid, "label": clbl, "calls": 0, "cc_calls": 0, "agy_calls": 0, "codex_calls": 0, "err_pct": None, "members": set()})
        c["calls"] += tv["calls"]
        c[f"{prov}_calls"] += tv["calls"]
        c["members"].add(name)
    raw_tools.sort(key=lambda x: x["calls"], reverse=True)
    canonical_tools = [{**c, "members": sorted(c["members"])[:6]} for c in sorted(canon.values(), key=lambda x: x["calls"], reverse=True)]
    dna_map = {"terminal": ("실행 · 검증", "#f0883e"), "bg_task": ("실행 · 검증", "#f0883e"), "read_file": ("탐색 · 읽기", "#58a6ff"), "search_code": ("탐색 · 읽기", "#58a6ff"), "edit_file": ("구현 · 편집", "#8b7cf6"), "write_file": ("구현 · 편집", "#8b7cf6"), "subagent": ("오케스트레이션 · 협업", "#4cd48c"), "agent_msg": ("오케스트레이션 · 협업", "#4cd48c"), "task_plan": ("오케스트레이션 · 협업", "#4cd48c"), "web_search": ("웹 리서치 · 조사", "#eb6aa8")}
    dna_agg: Dict[str, Any] = {}
    for t in canonical_tools:
        lbl, col = dna_map.get(t["id"], ("기타 · 메타 도구", "#7e8ca4"))
        e = dna_agg.setdefault(lbl, {"label": lbl, "color": col, "calls": 0})
        e["calls"] += t["calls"]

    # Peak slot
    pk_slot = {"dow": 0, "hour": 0, "tokens": 0, "calls": 0}
    for r in range(7):
        for h in range(24):
            if acc.heatmap[r][h]["tokens"] > pk_slot["tokens"]:
                pk_slot = {"dow": r, "hour": h, "tokens": acc.heatmap[r][h]["tokens"], "calls": acc.heatmap[r][h]["calls"]}

    # Quantiles & Top10
    top10 = sorted(active_recs, key=lambda x: x["total"], reverse=True)[:10]
    sv = sorted(x["total"] for x in active_recs)
    pct_at = lambda p: sv[min(len(sv)-1, max(0, int(round((len(sv)-1)*p))))] if sv else 0
    quantiles = {"min": sv[0] if sv else 0, "p25": pct_at(0.25), "median": pct_at(0.5), "p75": pct_at(0.75), "p90": pct_at(0.9), "p99": pct_at(0.99), "max": sv[-1] if sv else 0, "mean": round(sum(sv)/max(len(sv), 1))}

    summary = {
        "totals": totals, "providers": prov_cards,
        "quarters": fin(quarterly, keep_empty=True), "monthly": fin(monthly), "weekly": fin(weekly),
        "milestones": milestones, "streaks": compute_streaks(active_dates),
        "busiest_day_tokens": busiest_tok, "busiest_day_calls": busiest_calls,
        "velocity_series": velocity, "top10_days": top10, "daily_quantiles": quantiles,
    }

    # Auto Persona & Achievements
    pk_conc = conc_list[0]["concurrent_sessions"] if conc_list else 0
    pk_ctx = max(acc.peak_ctx.values() or [0])
    ctx_list = list(acc.ctx_buckets.values())
    ctx200 = sum(b["calls"] for b in ctx_list if b["ord"] >= 5) * 100.0 / max(sum(b["calls"] for b in ctx_list), 1)
    active_provs = sum(1 for p in prov_cards.values() if p["total"] > 0)
    books_out = round(totals["output"] / 1e5)
    book_title = "만 권의 저자" if books_out >= 10000 else ("도서관의 저자" if books_out >= 5000 else ("천 권의 저자" if books_out >= 1000 else "장편 작가"))
    tier_title = "100B+ 하이퍼-오케스트레이터" if totals["total"] >= 100e9 else ("10B+ 파워 빌더" if totals["total"] >= 10e9 else ("1B+ AI 엔지니어" if totals["total"] >= 1e9 else "AI 빌더"))
    achievements = [
        {"id": "centibillion", "icon": "trophy", "color": "#f5b942", "title": "100B 클럽" if totals["total"] >= 100e9 else "10B 클럽", "desc": f"연간 {totals['total']/1e9:.2f}B 토큰", "unlocked": totals["total"] >= 10e9},
        {"id": "cache_alchemist", "icon": "zap", "color": "#4cd48c", "title": "캐시 연금술사", "desc": f"캐시 적중 {totals['cache_hit_pct']:.1f}%", "unlocked": totals["cache_hit_pct"] >= 90.0},
        {"id": "edge_1m", "icon": "brain", "color": "#56c4f5", "title": "롱컨텍스트 마스터", "desc": f"피크 {pk_ctx/1e3:.0f}K · 200K+ {ctx200:.0f}%", "unlocked": pk_ctx >= 200000},
        {"id": "swarm_cmd", "icon": "swarm", "color": "#8b7cf6", "title": "멀티세션 지휘관", "desc": f"동시 {pk_conc}세션 운용", "unlocked": pk_conc >= 5},
        {"id": "iron_streak", "icon": "flame", "color": "#ff6b6b", "title": "강철 스트릭", "desc": f"{summary['streaks']['longest_days']}일 연속 가동", "unlocked": summary["streaks"]["longest_days"] >= 14},
        {"id": "tri_axis", "icon": "layers", "color": "#f0883e", "title": "멀티 구독 폴리글랏", "desc": f"{active_provs}개 구독제 운용", "unlocked": active_provs >= 2},
        {"id": "tool_smith", "icon": "shield", "color": "#58a6ff", "title": "도구 마스터", "desc": f"도구 {sum(t['calls'] for t in raw_tools):,}회 호출", "unlocked": sum(t["calls"] for t in raw_tools) >= 10000},
        {"id": "book_author", "icon": "book", "color": "#eb6aa8", "title": book_title, "desc": f"출력 {totals['output']/1e6:.1f}M (~{books_out:,}권)", "unlocked": totals["output"] >= 100e6},
    ]

    max_vol = max((p["total"] for p in prov_cards.values()), default=1) or 1
    max_day = max((p["daily_avg_tokens"] for p in prov_cards.values()), default=1) or 1
    max_ctx = max((p["avg_input_per_call"] for p in prov_cards.values()), default=1) or 1
    max_out = max((p["avg_output_per_call"] for p in prov_cards.values()), default=1) or 1
    td = {pk: sum(t["calls"] for t in raw_tools if t["provider"] == pk) / max(prov_cards[pk]["calls"], 1) for pk in ("cc", "agy", "codex")}
    max_td = max(td.values()) or 1

    return {
        "meta": {
            "generated_at_kst": datetime.now(acc.tz).strftime("%Y-%m-%d %H:%M:%S"),
            "year": acc.year, "first_active_date": first_d, "last_active_date": last_d,
            "source_mode": "local_jsonl", "cc_archive_available": False,
            "cc_archive_range": "-", "cc_pg_range": f"{prov_cards['cc']['first_date'] or '-'} ~ {prov_cards['cc']['last_date'] or '-'}",
            "agy_pg_range": f"{prov_cards['agy']['first_date'] or '-'} ~ {prov_cards['agy']['last_date'] or '-'}",
            "codex_pg_range": f"{prov_cards['codex']['first_date'] or '-'} ~ {prov_cards['codex']['last_date'] or '-'}",
        },
        "summaries": {"full_2026": summary, "pg_only": summary},
        "speed_and_reasoning": {
            "cc": {"med_tps": None, "p90_tps": None, "avg_tps": None, "samples": 0, "http_429_calls": 0, "eph_1h_tokens": 0, "peak_ctx": acc.peak_ctx["cc"], "peak_out": acc.peak_out["cc"], "req_gib": None, "resp_gib": None, "total_wait_hours": None, "calls_over_60s": 0, "max_latency_s": None, "thinking_turns": acc.thinking_turns_cc, "total_turns": acc.total_turns_cc},
            "agy": {"med_tps": None, "p90_tps": None, "samples": 0, "thinking_tokens_est": 0, "thinking_chars": acc.agy_thinking_chars, "peak_ctx": acc.peak_ctx["agy"], "peak_out": acc.peak_out["agy"], "max_tool_burst": acc.agy_max_burst, "burst_4plus": acc.agy_burst_4plus},
            "codex": {"reasoning_tokens": acc.codex_reasoning_tok, "reasoning_pct_of_out": round(acc.codex_reasoning_tok * 100.0 / max(prov_cards["codex"]["output"], 1), 1), "peak_ctx": acc.peak_ctx["codex"], "peak_out": acc.peak_out["codex"]},
            "model_speed_rank": [], "latency_buckets": [], "http_status_dist": [],
        },
        "distributions": {
            "context_depth": ctx_list, "cache_efficiency": list(acc.cache_buckets.values()),
            "session_depth": list(sdepth.values()), "circadian": acc.circadian,
            "monthly_model_evolution": evo_list, "cc_versions": [],
            "weekly_concurrency": weekly_concurrency, "tool_dna": sorted(dna_agg.values(), key=lambda x: x["calls"], reverse=True),
            "radar_3axis": {
                "axes": ["연간 볼륨", "일일 집중도", "캐시 효율", "컨텍스트 깊이", "출력 밀도", "도구 밀도"],
                "series": {pk: [round(prov_cards[pk]["total"]*100/max_vol,1), round(prov_cards[pk]["daily_avg_tokens"]*100/max_day,1), round(max(0,(prov_cards[pk]["cache_hit_pct"]-80)/20*100),1) if prov_cards[pk]["total"] else 0, round(prov_cards[pk]["avg_input_per_call"]*100/max_ctx,1), round(prov_cards[pk]["avg_output_per_call"]*100/max_out,1), round(td[pk]*100/max_td,1)] for pk in ("cc", "agy", "codex")},
            },
        },
        "archetype": {"badge": f"{acc.year} AI WRAPPED", "title": tier_title, "subtitle": f"{acc.year}년 {totals['total']/1e9:.2f}B 토큰 · {totals['active_days']}일 활성 · 캐시 적중 {totals['cache_hit_pct']:.1f}%", "unlocked_count": sum(1 for a in achievements if a["unlocked"]), "total_count": len(achievements), "achievements": achievements},
        "highlights": {
            "concurrency_top5": conc_list[:5], "session_records": sess_records,
            "peak_slot_tokens": pk_slot, "peak_slot_calls": pk_slot,
            "active_hours_pg": {"total_hours": round(len(acc.buckets_5m)*5/60.0, 1), "cc_hours": 0, "agy_hours": 0, "codex_hours": 0, "cc_archive_hours": 0},
            "subagents": [], "max_subagent_fanout": 0,
        },
        "daily_series": daily_series, "heatmap_7x24": acc.heatmap, "models": models_list,
        "tools": {"canonical_top": canonical_tools[:24], "raw_top": raw_tools[:40], "total_tool_calls": sum(t["calls"] for t in raw_tools)},
        "harness_telemetry": None,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Zero-dependency local 2026 AI usage collector (RO).")
    parser.add_argument("--year", type=int, default=2026)
    parser.add_argument("--tz-offset", type=float, default=DEFAULT_TZ_OFFSET_HOURS, help="Timezone offset hours from UTC (default +9 KST)")
    parser.add_argument("--claude-dir", action="append", default=[], help="Claude Code config dir (default: ~/.claude)")
    parser.add_argument("--agy-dir", type=Path, default=Path.home() / ".gemini" / "antigravity-cli")
    parser.add_argument("--codex-dir", action="append", default=[], help="Codex home dir (default: ~/.codex)")
    parser.add_argument("-o", "--out", type=Path, default=Path("data/stats_2026.json"))
    args = parser.parse_args()

    tz = timezone(timedelta(hours=args.tz_offset))
    acc = Accumulator(args.year, tz)

    cc_roots = [Path(p).expanduser() for p in args.claude_dir] if args.claude_dir else [Path.home() / ".claude"]
    cdx_roots = [Path(p).expanduser() for p in args.codex_dir] if args.codex_dir else [Path.home() / ".codex"]

    n_cc = scan_claude_code(cc_roots, acc)
    n_agy = scan_antigravity(args.agy_dir.expanduser(), acc)
    n_cdx = scan_codex(cdx_roots, acc)
    print(f"Scanned files -> CC: {n_cc}, AGY: {n_agy}, Codex: {n_cdx}")

    payload = build_payload(acc)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    t = payload["summaries"]["full_2026"]["totals"]
    print(f"Wrote {args.out} ({t['total']/1e9:.2f}B tokens | {t['calls']:,} calls | {t['active_days']} active days)")


if __name__ == "__main__":
    main()
