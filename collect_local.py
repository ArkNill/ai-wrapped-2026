#!/usr/bin/env python3
"""Zero-dependency Universal & Homelab local log collector for 2026 AI Wrapped.

Uses Python 3 standard library ONLY (no pip install, no external database required).
Strictly READ ONLY against local CLI transcripts, agent SQLite DBs, and CSV/ZIP exports:
  Subscriptions / Coding CLIs:
    - Claude Code:     ~/.claude/projects/**/*.jsonl (and optional --claude-dir)
    - Antigravity:     ~/.gemini/antigravity-cli/brain/**/.system_generated/logs/transcript*.jsonl
    - OpenAI Codex:    ~/.codex/sessions/**/rollout-*.jsonl
  Local / Homelab Agents & Frontends:
    - OpenCode:        ~/.local/share/opencode/opencode.db (SQLite RO) & exported JSON
    - Cline / Roo:     VS Code/Cursor globalStorage/{saoudrizwan.claude-dev,rooveterinaryinc.roo-cline}/tasks/*/ui_messages.json
    - LM Studio:       ~/.lmstudio/conversations/**/*.json (with real tok/s speed metrics)
    - Open WebUI:      webui.db (SQLite RO) or exported chats JSON (with Ollama tok/s metrics)
  API Gateways / CSV / Custom Logs:
    - OpenRouter:      --openrouter-csv <activity_or_logs.csv>
    - DeepSeek API:    --deepseek-csv <usage.csv|usage.zip>
    - LiteLLM Proxy:   --litellm-csv <LiteLLM_SpendLogs.csv|.jsonl>
    - Custom Local:    --custom-jsonl <normalized_or_openai_usage.jsonl>

Privacy guarantee:
  Only dates, hours, sanitized model names, standard tool names, and numerical token/call/speed/cost
  metrics are aggregated. Zero prompts, titles, file paths, hostnames, emails, secrets, or session UUIDs
  are emitted. Always verify with: python3 privacy_audit.py data/stats_2026.json dashboard.html
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import io
import json
import os
import platform
import re
import sqlite3
import sys
import zipfile
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

DEFAULT_TZ_OFFSET_HOURS = 9  # Asia/Seoul (KST); override with --tz-offset

PROVIDER_CATALOG: Dict[str, Dict[str, str]] = {
    "cc":         {"name": "Claude Code",   "short": "CC",         "color": "#f0883e", "kind": "subscription"},
    "agy":        {"name": "Antigravity",   "short": "AGY",        "color": "#58a6ff", "kind": "subscription"},
    "codex":      {"name": "Codex CLI",     "short": "Codex",      "color": "#4cd48c", "kind": "subscription"},
    "opencode":   {"name": "OpenCode",      "short": "OpenCode",   "color": "#a371f7", "kind": "agent"},
    "cline":      {"name": "Cline / Roo",   "short": "Cline/Roo",  "color": "#f778ba", "kind": "agent"},
    "lmstudio":   {"name": "LM Studio",     "short": "LM Studio",  "color": "#56c4f5", "kind": "local"},
    "openwebui":  {"name": "Open WebUI",    "short": "OpenWebUI",  "color": "#3fb950", "kind": "local"},
    "local":      {"name": "Local LLM",     "short": "Local",      "color": "#39d353", "kind": "local"},
    "openrouter": {"name": "OpenRouter",    "short": "OpenRouter", "color": "#f5b942", "kind": "api"},
    "deepseek":   {"name": "DeepSeek API",  "short": "DeepSeek",   "color": "#4d8eff", "kind": "api"},
    "litellm":    {"name": "LiteLLM Proxy", "short": "LiteLLM",    "color": "#d2a8ff", "kind": "gateway"},
}
LEGACY_PROVS: Tuple[str, ...] = ("cc", "agy", "codex")
FALLBACK_PALETTE: Tuple[str, ...] = ("#e0863a", "#58a6ff", "#4cd48c", "#a371f7", "#f778ba", "#f5b942", "#56c4f5", "#9ce04b")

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
    "deepseek-reasoner": (0.55, 0.0, 0.14, 2.19),
    "deepseek-r1": (0.55, 0.0, 0.14, 2.19),
    "deepseek-chat": (0.27, 0.0, 0.07, 1.10),
    "deepseek-v3": (0.27, 0.0, 0.07, 1.10),
}
FAMILY_PRICING_PER_1M: List[Tuple[str, Tuple[float, float, float, float]]] = [
    ("deepseek-r1", (0.55, 0.0, 0.14, 2.19)),
    ("deepseek-reasoner", (0.55, 0.0, 0.14, 2.19)),
    ("deepseek", (0.27, 0.0, 0.07, 1.10)),
    ("qwen", (0.40, 0.0, 0.08, 1.20)),
    ("glm", (0.45, 0.0, 0.09, 1.50)),
    ("kimi", (0.50, 0.0, 0.10, 1.80)),
    ("minimax", (0.45, 0.0, 0.09, 1.50)),
    ("llama", (0.35, 0.0, 0.07, 1.00)),
    ("gemma", (0.20, 0.0, 0.04, 0.60)),
    ("mistral", (0.30, 0.0, 0.06, 0.90)),
    ("devstral", (0.30, 0.0, 0.06, 0.90)),
    ("codestral", (0.30, 0.0, 0.06, 0.90)),
    ("gpt-oss", (0.25, 0.0, 0.05, 0.80)),
    ("claude-opus", (5.0, 6.25, 0.50, 25.0)),
    ("claude-sonnet", (3.0, 3.75, 0.30, 15.0)),
    ("claude-haiku", (1.0, 1.25, 0.10, 5.0)),
    ("gemini", (1.25, 0.0, 0.125, 10.0)),
    ("gpt-5", (2.0, 0.0, 0.20, 12.0)),
    ("gpt-4o", (2.50, 0.0, 0.25, 10.0)),
]
DEFAULT_PRICING = (3.0, 3.75, 0.30, 15.0)

TOOL_CANONICAL_MAP: Dict[str, Tuple[str, str]] = {
    "Bash": ("terminal", "터미널 실행"),
    "bash": ("terminal", "터미널 실행"),
    "run_command": ("terminal", "터미널 실행"),
    "exec": ("terminal", "터미널 실행"),
    "shell": ("terminal", "터미널 실행"),
    "execute_command": ("terminal", "터미널 실행"),
    "run_terminal_cmd": ("terminal", "터미널 실행"),
    "Read": ("read_file", "파일 읽기"),
    "read": ("read_file", "파일 읽기"),
    "read_file": ("read_file", "파일 읽기"),
    "readFile": ("read_file", "파일 읽기"),
    "view_file": ("read_file", "파일 읽기"),
    "list_files": ("read_file", "파일 읽기"),
    "listFilesTopLevel": ("read_file", "파일 읽기"),
    "listFilesRecursive": ("read_file", "파일 읽기"),
    "list_code_definition_names": ("read_file", "파일 읽기"),
    "Edit": ("edit_file", "파일 수정"),
    "edit": ("edit_file", "파일 수정"),
    "MultiEdit": ("edit_file", "파일 수정"),
    "edit_file": ("edit_file", "파일 수정"),
    "editedExistingFile": ("edit_file", "파일 수정"),
    "replace_in_file": ("edit_file", "파일 수정"),
    "apply_patch": ("edit_file", "파일 수정"),
    "apply_diff": ("edit_file", "파일 수정"),
    "patch": ("edit_file", "파일 수정"),
    "Write": ("write_file", "파일 쓰기"),
    "write": ("write_file", "파일 쓰기"),
    "write_file": ("write_file", "파일 쓰기"),
    "write_to_file": ("write_file", "파일 쓰기"),
    "newFileCreated": ("write_file", "파일 쓰기"),
    "Grep": ("search_code", "코드/파일 검색"),
    "grep": ("search_code", "코드/파일 검색"),
    "Glob": ("search_code", "코드/파일 검색"),
    "glob": ("search_code", "코드/파일 검색"),
    "search_files": ("search_code", "코드/파일 검색"),
    "searchFiles": ("search_code", "코드/파일 검색"),
    "codebase_search": ("search_code", "코드/파일 검색"),
    "WebSearch": ("web_search", "웹 검색/조회"),
    "WebFetch": ("web_search", "웹 검색/조회"),
    "search_web": ("web_search", "웹 검색/조회"),
    "webfetch": ("web_search", "웹 검색/조회"),
    "websearch": ("web_search", "웹 검색/조회"),
    "browser_action": ("web_search", "웹 검색/조회"),
    "Agent": ("subagent", "서브에이전트 위임"),
    "Task": ("subagent", "서브에이전트 위임"),
    "task": ("subagent", "서브에이전트 위임"),
    "new_task": ("subagent", "서브에이전트 위임"),
    "invoke_subagent": ("subagent", "서브에이전트 위임"),
    "define_subagent": ("subagent", "서브에이전트 위임"),
    "manage_subagents": ("subagent", "서브에이전트 위임"),
    "send_message": ("agent_msg", "에이전트 메시지/협업"),
    "SendMessage": ("agent_msg", "에이전트 메시지/협업"),
    "TodoWrite": ("task_plan", "작업/체크리스트 관리"),
    "todowrite": ("task_plan", "작업/체크리스트 관리"),
    "todoread": ("task_plan", "작업/체크리스트 관리"),
    "TaskCreate": ("task_plan", "작업/체크리스트 관리"),
    "TaskUpdate": ("task_plan", "작업/체크리스트 관리"),
    "update_steps": ("task_plan", "작업/체크리스트 관리"),
    "attempt_completion": ("task_plan", "작업/체크리스트 관리"),
    "manage_task": ("bg_task", "백그라운드 작업 제어"),
    "wait": ("bg_task", "백그라운드 작업 제어"),
    "AskUserQuestion": ("user_ask", "사용자 확인/질문"),
    "ask_question": ("user_ask", "사용자 확인/질문"),
    "ask_followup_question": ("user_ask", "사용자 확인/질문"),
}
TOOL_CANONICAL_LOWER: Dict[str, Tuple[str, str]] = {k.lower(): v for k, v in TOOL_CANONICAL_MAP.items()}

_ISO_DT_RE = re.compile(r"(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2}:\d{2})(\.\d+)?(Z|z|[+-]\d{2}:?\d{2})?")
_DATE_ONLY_RE = re.compile(r"^(\d{4})[-/](\d{2})[-/](\d{2})$")
_UNIX_PATH_RE = re.compile(r"/(?:home|Users|mnt|data|opt|var|tmp|srv|root)/", re.I)
_WIN_PATH_RE = re.compile(r"^[A-Za-z]:\\")
_UUID_RE = re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I)
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_IP_RE = re.compile(r"\b(?:192\.168\.\d+\.\d+|100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d+\.\d+)\b")

LOCAL_PROVIDER_HINTS = ("ollama", "lmstudio", "lm-studio", "llama", "llamacpp", "llama-server", "vllm", "sglang", "local", "kobold", "mlx", "tabby", "exllama")


def provider_meta_for(prov: str, idx: int = 0) -> Dict[str, str]:
    if prov in PROVIDER_CATALOG:
        return dict(PROVIDER_CATALOG[prov])
    col = FALLBACK_PALETTE[idx % len(FALLBACK_PALETTE)]
    short = prov[:12]
    return {"name": prov.replace("-", " ").replace("_", " ").title(), "short": short, "color": col, "kind": "custom"}


def sanitize_model_name(raw: Any) -> str:
    """Strip filesystem paths, UUIDs, emails, and private IPs from local GGUF/model IDs."""
    if not raw or not isinstance(raw, str):
        return "(unknown)"
    s = raw.strip()
    if not s:
        return "(unknown)"
    if _WIN_PATH_RE.match(s) or "\\" in s:
        s = s.replace("\\", "/").rsplit("/", 1)[-1]
    elif _UNIX_PATH_RE.search(s) or s.startswith("/") or s.startswith("~/"):
        s = s.rsplit("/", 1)[-1]
    s = _UUID_RE.sub("id", s)
    s = _EMAIL_RE.sub("redacted", s)
    s = _IP_RE.sub("local", s)
    return s[:96] or "(unknown)"


def sanitize_tool_name(raw: Any) -> str:
    if not raw or not isinstance(raw, str):
        return ""
    s = raw.strip()
    if not s:
        return ""
    if s.startswith("mcp__") or s.startswith("mcp_") or "mcp__" in s:
        return "mcp_external_tool"
    if _WIN_PATH_RE.match(s) or _UNIX_PATH_RE.search(s) or "/" in s or "\\" in s:
        s = s.replace("\\", "/").rsplit("/", 1)[-1]
    s = _UUID_RE.sub("id", s)
    s = _EMAIL_RE.sub("redacted", s)
    return s[:64]


def parse_ts_with_precision(val: Any, tz: timezone) -> Tuple[Optional[datetime], bool]:
    """Return (aware datetime in target tz, has_hourly_precision)."""
    if isinstance(val, (int, float)) and val > 1_500_000_000:
        ts = float(val)
        if ts > 1e12:
            ts /= 1000.0
        return datetime.fromtimestamp(ts, tz=timezone.utc).astimezone(tz), True
    if not isinstance(val, str):
        return None, False
    s = val.strip()
    if not s:
        return None, False
    if s.isdigit() and len(s) >= 10:
        return parse_ts_with_precision(int(s), tz)
    m = _ISO_DT_RE.match(s)
    if m:
        try:
            dt = datetime.strptime(f"{m.group(1)}T{m.group(2)}", "%Y-%m-%dT%H:%M:%S")
        except ValueError:
            return None, False
        off = m.group(4)
        if not off or off in ("Z", "z"):
            dt = dt.replace(tzinfo=timezone.utc)
        else:
            digits = off[1:].replace(":", "")
            delta = timedelta(hours=int(digits[:2]), minutes=int(digits[2:]))
            dt = dt.replace(tzinfo=timezone(delta if off[0] == "+" else -delta))
        return dt.astimezone(tz), True
    md = _DATE_ONLY_RE.match(s)
    if md:
        try:
            dt = datetime(int(md.group(1)), int(md.group(2)), int(md.group(3)), 12, 0, 0, tzinfo=tz)
            return dt, False
        except ValueError:
            return None, False
    return None, False


def parse_ts(val: Any, tz: timezone) -> Optional[datetime]:
    dt, _ = parse_ts_with_precision(val, tz)
    return dt


def to_int(val: Any) -> int:
    if val is None or val == "":
        return 0
    if isinstance(val, bool):
        return 0
    if isinstance(val, (int, float)):
        return int(round(val))
    try:
        return int(round(float(str(val).replace(",", "").strip())))
    except ValueError:
        return 0


def to_float(val: Any) -> float:
    if val is None or val == "" or isinstance(val, bool):
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    try:
        return float(str(val).replace("$", "").replace(",", "").strip())
    except ValueError:
        return 0.0


def est_api_usd(model: str, u_in: int, cw: int, cr: int, out: int) -> float:
    key = model.lower()
    pricing = MODEL_PRICING_PER_1M.get(model) or MODEL_PRICING_PER_1M.get(key)
    if not pricing:
        base = key.rsplit("/", 1)[-1].split(":", 1)[0]
        pricing = MODEL_PRICING_PER_1M.get(base)
    if not pricing:
        for fam, rates in FAMILY_PRICING_PER_1M:
            if fam in key:
                pricing = rates
                break
    p_in, p_cw, p_cr, p_out = pricing or DEFAULT_PRICING
    return (u_in * p_in + cw * p_cw + cr * p_cr + out * p_out) / 1_000_000.0


def quarter_of(ym: str) -> str:
    return f"Q{(int(ym.split('-')[1]) - 1) // 3 + 1}"


def pct_sorted(vals: Sequence[float], p: float) -> float:
    if not vals:
        return 0.0
    idx = min(len(vals) - 1, max(0, int(round((len(vals) - 1) * p))))
    return float(vals[idx])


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
    return {
        "longest_days": best,
        "longest_start": bs.isoformat(),
        "longest_end": be.isoformat(),
        "current_days": tail,
        "current_end": dts[-1].isoformat(),
    }


def classify_sub_provider(raw_prov: str, default_prov: str) -> str:
    lp = (raw_prov or "").strip().lower()
    if not lp:
        return default_prov
    if any(h in lp for h in LOCAL_PROVIDER_HINTS):
        return "local"
    if "openrouter" in lp:
        return "openrouter"
    if "deepseek" in lp:
        return "deepseek"
    if "anthropic" in lp or "claude" in lp:
        return "cc"
    if "google" in lp or "gemini" in lp or "antigravity" in lp:
        return "agy"
    if "openai" in lp or "codex" in lp:
        return "codex"
    return default_prov


class Accumulator:
    def __init__(self, year: int, tz: timezone) -> None:
        self.year = year
        self.tz = tz
        self.providers_seen: Set[str] = set()
        self.daily: Dict[Tuple[str, str], Dict[str, Any]] = {}
        self.models: Dict[Tuple[str, str], Dict[str, Any]] = {}
        self.monthly_models: Dict[Tuple[str, str], int] = defaultdict(int)
        self.heatmap: List[List[Dict[str, Any]]] = [
            [{"calls": 0, "tokens": 0, "by_provider": defaultdict(int)} for _ in range(24)]
            for _ in range(7)
        ]
        self.circadian = {
            "weekday": {"dawn": 0, "morning": 0, "afternoon": 0, "evening": 0, "total": 0, "calls": 0},
            "weekend": {"dawn": 0, "morning": 0, "afternoon": 0, "evening": 0, "total": 0, "calls": 0},
        }
        self.ctx_buckets: Dict[int, Dict[str, Any]] = {
            1: {"label": "<25K", "ord": 1, "calls": 0, "by_provider": defaultdict(int)},
            2: {"label": "25–50K", "ord": 2, "calls": 0, "by_provider": defaultdict(int)},
            3: {"label": "50–100K", "ord": 3, "calls": 0, "by_provider": defaultdict(int)},
            4: {"label": "100–200K", "ord": 4, "calls": 0, "by_provider": defaultdict(int)},
            5: {"label": "200–350K", "ord": 5, "calls": 0, "by_provider": defaultdict(int)},
            6: {"label": "350–500K", "ord": 6, "calls": 0, "by_provider": defaultdict(int)},
            7: {"label": "500–750K", "ord": 7, "calls": 0, "by_provider": defaultdict(int)},
            8: {"label": "750K–1M", "ord": 8, "calls": 0, "by_provider": defaultdict(int)},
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
        self.peak_ctx: Dict[str, int] = defaultdict(int)
        self.peak_out: Dict[str, int] = defaultdict(int)
        self.reasoning_by_prov: Dict[str, int] = defaultdict(int)
        self.tps_by_prov: Dict[str, List[float]] = defaultdict(list)
        self.tps_all: List[float] = []
        self.has_hourly_timestamps: bool = False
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
        *,
        calls_count: int = 1,
        has_time: bool = True,
        tps: Optional[float] = None,
        actual_cost_usd: Optional[float] = None,
        reasoning_tokens: int = 0,
    ) -> None:
        if dt.year != self.year:
            return
        u_in, cw, cr, out = max(0, u_in), max(0, cw), max(0, cr), max(0, out)
        calls_count = max(1, calls_count)
        tot = u_in + cw + cr + out
        if tot == 0:
            return
        prov = prov.strip().lower() or "custom"
        model = sanitize_model_name(model)
        self.providers_seen.add(prov)

        ds = dt.strftime("%Y-%m-%d")
        ym = ds[:7]
        dow, hr = dt.weekday(), dt.hour
        tot_in = u_in + cw + cr
        cost_val = max(0.0, float(actual_cost_usd)) if actual_cost_usd is not None else 0.0
        valid_tps = float(tps) if (tps is not None and 0.5 <= float(tps) <= 2000.0) else None
        reas = max(0, reasoning_tokens)
        if reas > 0:
            self.reasoning_by_prov[prov] += reas
            if prov == "codex":
                self.codex_reasoning_tok += reas

        d = self.daily.setdefault((prov, ds), {
            "calls": 0, "sessions": set(), "uncached_in": 0, "cache_write": 0, "cache_read": 0,
            "output": 0, "total": 0, "actual_usd": 0.0, "tps_samples": [],
        })
        d["calls"] += calls_count
        d["sessions"].add(sid)
        d["uncached_in"] += u_in
        d["cache_write"] += cw
        d["cache_read"] += cr
        d["output"] += out
        d["total"] += tot
        d["actual_usd"] += cost_val
        if valid_tps is not None and len(d["tps_samples"]) < 4000:
            d["tps_samples"].append(valid_tps)

        m = self.models.setdefault((prov, model), {
            "provider": prov, "model": model, "calls": 0, "sessions": set(),
            "first_date": ds, "last_date": ds, "uncached_in": 0, "cache_write": 0,
            "cache_read": 0, "output": 0, "total": 0, "peak_ctx": 0,
            "actual_usd": 0.0, "tps_samples": [],
        })
        m["calls"] += calls_count
        m["sessions"].add(sid)
        m["first_date"] = min(m["first_date"], ds)
        m["last_date"] = max(m["last_date"], ds)
        m["uncached_in"] += u_in
        m["cache_write"] += cw
        m["cache_read"] += cr
        m["output"] += out
        m["total"] += tot
        avg_in_call = round(tot_in / calls_count)
        avg_out_call = round(out / calls_count)
        m["peak_ctx"] = max(m["peak_ctx"], avg_in_call)
        m["actual_usd"] += cost_val
        if valid_tps is not None:
            if len(m["tps_samples"]) < 5000:
                m["tps_samples"].append(valid_tps)
            if len(self.tps_by_prov[prov]) < 20000:
                self.tps_by_prov[prov].append(valid_tps)
            if len(self.tps_all) < 40000:
                self.tps_all.append(valid_tps)

        self.monthly_models[(ym, model)] += tot

        if has_time:
            self.has_hourly_timestamps = True
            cell = self.heatmap[dow][hr]
            cell["calls"] += calls_count
            cell["tokens"] += tot
            cell["by_provider"][prov] += calls_count

            ckind = "weekday" if dow < 5 else "weekend"
            tod = "dawn" if hr < 6 else ("morning" if hr < 12 else ("afternoon" if hr < 18 else "evening"))
            self.circadian[ckind][tod] += tot
            self.circadian[ckind]["total"] += tot
            self.circadian[ckind]["calls"] += calls_count

        ord_c = (1 if avg_in_call < 25000 else 2 if avg_in_call < 50000 else 3 if avg_in_call < 100000 else
                 4 if avg_in_call < 200000 else 5 if avg_in_call < 350000 else 6 if avg_in_call < 500000 else
                 7 if avg_in_call < 750000 else 8)
        self.ctx_buckets[ord_c]["calls"] += calls_count
        self.ctx_buckets[ord_c]["by_provider"][prov] += calls_count

        if tot_in > 0:
            ratio = cr / tot_in
            ord_ch = 1 if cr == 0 else (2 if ratio < 0.5 else 3 if ratio < 0.8 else 4 if ratio < 0.95 else 5 if ratio < 0.99 else 6)
            self.cache_buckets[ord_ch]["calls"] += calls_count

        self.peak_ctx[prov] = max(self.peak_ctx[prov], avg_in_call)
        self.peak_out[prov] = max(self.peak_out[prov], avg_out_call)

        ep = dt.timestamp()
        s = self.sessions.setdefault((prov, sid), {
            "prov": prov, "first": ep, "last": ep, "start_date": ds, "calls": 0, "tokens": 0, "peak_ctx": 0,
        })
        s["first"] = min(s["first"], ep)
        s["last"] = max(s["last"], ep)
        s["start_date"] = min(s["start_date"], ds)
        s["calls"] += calls_count
        s["tokens"] += tot
        s["peak_ctx"] = max(s["peak_ctx"], avg_in_call)

        if has_time:
            b5 = int(ep // 300)
            self.buckets_5m[b5].add(f"{prov}:{sid}")
            if b5 not in self.buckets_5m_ts:
                self.buckets_5m_ts[b5] = datetime.fromtimestamp(b5 * 300, tz=timezone.utc).astimezone(self.tz)

    def add_tool(self, prov: str, name: str, is_err: bool = False) -> None:
        clean = sanitize_tool_name(name)
        if not clean:
            return
        prov = prov.strip().lower() or "custom"
        t = self.tools[(prov, clean)]
        t["calls"] += 1
        if is_err:
            t["err"] += 1


# ---------------------------------------------------------------------------
# 1. Subscription CLIs (Claude Code · Antigravity · OpenAI Codex)
# ---------------------------------------------------------------------------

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
                                to_int(usage.get("input_tokens")),
                                to_int(usage.get("cache_creation_input_tokens")),
                                to_int(usage.get("cache_read_input_tokens")),
                                to_int(usage.get("output_tokens")),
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
                        acc.add_call("agy", sid, dt, model, to_int(inp), 0, to_int(cr), to_int(out))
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
                                sig = tuple(to_int(tot_usage.get(k)) for k in ("input_tokens", "cached_input_tokens", "output_tokens", "total_tokens")) if isinstance(tot_usage, dict) else None
                                if sig and sig == last_total_sig:
                                    continue
                                if sig:
                                    last_total_sig = sig
                                raw_in = to_int(usage.get("input_tokens"))
                                cr = to_int(usage.get("cached_input_tokens"))
                                out = to_int(usage.get("output_tokens"))
                                reas = to_int(usage.get("reasoning_output_tokens"))
                                # OpenAI Responses API: input_tokens INCLUDES cached_input_tokens
                                u_in = max(0, raw_in - cr)
                                acc.add_call("codex", sid, dt, active_model, u_in, 0, cr, out, reasoning_tokens=reas)
            except OSError:
                continue
    return files


# ---------------------------------------------------------------------------
# 2. Local / Homelab Agents & Frontends (OpenCode · Cline/Roo · LM Studio · Open WebUI)
# ---------------------------------------------------------------------------

def _normalize_opencode_tokens(tok: Dict[str, Any]) -> Tuple[int, int, int, int, int]:
    """Return (uncached_in, cache_write, cache_read, output_total, reasoning) without double-counting."""
    inp = to_int(tok.get("input") or tok.get("prompt"))
    out = to_int(tok.get("output") or tok.get("completion"))
    reas = to_int(tok.get("reasoning"))
    cache = tok.get("cache") if isinstance(tok.get("cache"), dict) else {}
    cr = to_int(cache.get("read") if cache else tok.get("cache_read"))
    cw = to_int(cache.get("write") if cache else tok.get("cache_write"))
    total_hint = to_int(tok.get("total"))

    # Disambiguate whether reasoning is separate from output using total_hint when present
    if total_hint > 0 and reas > 0:
        err_sep = abs((inp + out + reas + cr + cw) - total_hint)
        err_inc = abs((inp + out + cr + cw) - total_hint)
        out_total = out + reas if err_sep < err_inc else out
    else:
        out_total = out

    # Disambiguate whether input already includes cache_read
    if total_hint > 0 and cr > 0 and inp >= cr:
        err_sub = abs(((inp - cr) + out_total + cr + cw) - total_hint)
        err_keep = abs((inp + out_total + cr + cw) - total_hint)
        u_in = max(0, inp - cr) if err_sub < err_keep else inp
    else:
        u_in = inp
    return u_in, cw, cr, out_total, reas


def _open_sqlite_ro(db_path: Path) -> Optional[sqlite3.Connection]:
    try:
        return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=2.0)
    except sqlite3.Error:
        try:
            return sqlite3.connect(f"file:{db_path}?mode=ro&immutable=1", uri=True, timeout=2.0)
        except sqlite3.Error:
            return None


def scan_opencode(roots: Iterable[Path], acc: Accumulator, split_provider: bool = False) -> int:
    """Scan OpenCode SQLite (opencode.db), legacy storage JSON, and exported session JSONs (RO)."""
    sources = 0
    for root in roots:
        if not root.exists():
            continue
        # Direct exported session JSON file or directory of exported JSONs
        if root.is_file() and root.suffix.lower() == ".json":
            sources += _scan_opencode_export_json(root, acc, split_provider)
            continue
        db_path = root if (root.is_file() and root.suffix.lower() in (".db", ".sqlite", ".sqlite3")) else (root / "opencode.db")
        if db_path.is_file():
            conn = _open_sqlite_ro(db_path)
            if conn is not None:
                sources += 1
                try:
                    _scan_opencode_db(conn, acc, split_provider)
                finally:
                    conn.close()
        # Legacy ~/.local/share/opencode/storage/{message,part} JSON tree
        storage_dir = root / "storage"
        if storage_dir.is_dir():
            sources += _scan_opencode_legacy_storage(storage_dir, acc, split_provider)
    return sources


def _scan_opencode_db(conn: sqlite3.Connection, acc: Accumulator, split_provider: bool) -> None:
    cur = conn.cursor()
    tables = {r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}

    # Map message_id -> (session_id, model, provider_id, dt, cost, tokens_dict)
    msg_meta: Dict[str, Dict[str, Any]] = {}
    msg_table = "message" if "message" in tables else ("session_message" if "session_message" in tables else None)
    if msg_table:
        cols = {r[1] for r in cur.execute(f"PRAGMA table_info({msg_table})").fetchall()}
        if "data" in cols:
            id_col = "id" if "id" in cols else "rowid"
            sid_col = "session_id" if "session_id" in cols else "''"
            ts_col = "time_created" if "time_created" in cols else ("created_at" if "created_at" in cols else "NULL")
            for row in cur.execute(f"SELECT {id_col}, {sid_col}, {ts_col}, data FROM {msg_table}"):
                mid, sid, t_raw, data_s = str(row[0]), str(row[1] or "oc"), row[2], row[3]
                try:
                    data = json.loads(data_s) if isinstance(data_s, str) else {}
                except ValueError:
                    continue
                if not isinstance(data, dict):
                    continue
                role = data.get("role")
                if role and role != "assistant":
                    continue
                t_obj = data.get("time") if isinstance(data.get("time"), dict) else {}
                dt = parse_ts(t_obj.get("completed") or t_obj.get("created") or t_raw, acc.tz)
                prov_raw = str(data.get("providerID") or data.get("provider") or "")
                model_raw = str(data.get("modelID") or data.get("model") or "(unknown)")
                model_disp = f"{prov_raw}/{model_raw}" if (prov_raw and "/" not in model_raw and not _UNIX_PATH_RE.search(model_raw)) else model_raw
                tps = None
                if t_obj.get("created") and t_obj.get("completed"):
                    dur_s = (to_float(t_obj["completed"]) - to_float(t_obj["created"])) / (1000.0 if to_float(t_obj["created"]) > 1e12 else 1.0)
                    tok_d = data.get("tokens") if isinstance(data.get("tokens"), dict) else {}
                    out_n = to_int(tok_d.get("output"))
                    if dur_s >= 0.3 and out_n >= 20:
                        tps = out_n / dur_s
                msg_meta[mid] = {
                    "sid": sid,
                    "prov": classify_sub_provider(prov_raw, "opencode") if split_provider else "opencode",
                    "model": model_disp,
                    "dt": dt,
                    "cost": to_float(data.get("cost")) if data.get("cost") is not None else None,
                    "tokens": data.get("tokens") if isinstance(data.get("tokens"), dict) else None,
                    "tps": tps,
                }

    # Scan part table for granular step-finish tokens + tool calls (avoids double-counting with message)
    mids_with_step_tokens: Set[str] = set()
    if "part" in tables:
        pcols = {r[1] for r in cur.execute("PRAGMA table_info(part)").fetchall()}
        if "data" in pcols:
            mid_col = "message_id" if "message_id" in pcols else "''"
            sid_col = "session_id" if "session_id" in pcols else "''"
            ts_col = "time_created" if "time_created" in pcols else "NULL"
            for row in cur.execute(f"SELECT {mid_col}, {sid_col}, {ts_col}, data FROM part"):
                mid, sid_p, t_raw, data_s = str(row[0] or ""), str(row[1] or ""), row[2], row[3]
                try:
                    pdata = json.loads(data_s) if isinstance(data_s, str) else {}
                except ValueError:
                    continue
                if not isinstance(pdata, dict):
                    continue
                mm = msg_meta.get(mid, {})
                prov = mm.get("prov") or "opencode"
                sid = mm.get("sid") or sid_p or "oc"
                dt = parse_ts(t_raw, acc.tz) or mm.get("dt")
                ptype = pdata.get("type")
                if ptype == "tool" and dt and dt.year == acc.year:
                    acc.add_tool(prov, str(pdata.get("tool") or pdata.get("name") or ""))
                elif ptype == "step-finish" and isinstance(pdata.get("tokens"), dict) and dt:
                    u_in, cw, cr, out_t, reas = _normalize_opencode_tokens(pdata["tokens"])
                    if u_in + cw + cr + out_t > 0:
                        mids_with_step_tokens.add(mid)
                        cost = to_float(pdata.get("cost")) if pdata.get("cost") is not None else None
                        acc.add_call(
                            prov, sid, dt, mm.get("model") or "(unknown)",
                            u_in, cw, cr, out_t,
                            actual_cost_usd=cost, reasoning_tokens=reas,
                        )

    # Fallback: messages that have tokens directly on message.data (and no step-finish rows)
    recorded_any = bool(mids_with_step_tokens)
    for mid, mm in msg_meta.items():
        if mid in mids_with_step_tokens or not mm.get("tokens") or not mm.get("dt"):
            continue
        u_in, cw, cr, out_t, reas = _normalize_opencode_tokens(mm["tokens"])
        if u_in + cw + cr + out_t > 0:
            recorded_any = True
            acc.add_call(
                mm["prov"], mm["sid"], mm["dt"], mm["model"],
                u_in, cw, cr, out_t,
                tps=mm.get("tps"), actual_cost_usd=mm.get("cost"), reasoning_tokens=reas,
            )

    # Final fallback: session-level aggregate columns if message/part had no token rows
    if not recorded_any and "session" in tables:
        scols = {r[1] for r in cur.execute("PRAGMA table_info(session)").fetchall()}
        if {"tokens_input", "tokens_output"} <= scols:
            ts_col = "time_updated" if "time_updated" in scols else ("time_created" if "time_created" in scols else "NULL")
            cr_col = "tokens_cache_read" if "tokens_cache_read" in scols else "0"
            cw_col = "tokens_cache_write" if "tokens_cache_write" in scols else "0"
            re_col = "tokens_reasoning" if "tokens_reasoning" in scols else "0"
            co_col = "cost" if "cost" in scols else "0"
            for row in cur.execute(f"SELECT id, {ts_col}, tokens_input, tokens_output, {cr_col}, {cw_col}, {re_col}, {co_col} FROM session"):
                dt = parse_ts(row[1], acc.tz)
                if not dt:
                    continue
                acc.add_call(
                    "opencode", str(row[0]), dt, "(opencode-session)",
                    to_int(row[2]), to_int(row[5]), to_int(row[4]), to_int(row[3]),
                    actual_cost_usd=to_float(row[7]), reasoning_tokens=to_int(row[6]),
                )


def _scan_opencode_legacy_storage(storage_dir: Path, acc: Accumulator, split_provider: bool) -> int:
    msg_dir = storage_dir / "message"
    if not msg_dir.is_dir():
        return 0
    files = 0
    for p in msg_dir.rglob("*.json"):
        files += 1
        try:
            data = json.loads(p.read_text(encoding="utf-8", errors="replace"))
        except (OSError, ValueError):
            continue
        if not isinstance(data, dict) or data.get("role") != "assistant":
            continue
        tok = data.get("tokens")
        if not isinstance(tok, dict):
            continue
        t_obj = data.get("time") if isinstance(data.get("time"), dict) else {}
        dt = parse_ts(t_obj.get("completed") or t_obj.get("created"), acc.tz)
        if not dt:
            continue
        prov_raw = str(data.get("providerID") or data.get("provider") or "")
        model_raw = str(data.get("modelID") or data.get("model") or "(unknown)")
        prov = classify_sub_provider(prov_raw, "opencode") if split_provider else "opencode"
        u_in, cw, cr, out_t, reas = _normalize_opencode_tokens(tok)
        acc.add_call(
            prov, str(data.get("sessionID") or p.parent.name), dt, model_raw,
            u_in, cw, cr, out_t,
            actual_cost_usd=to_float(data.get("cost")) if data.get("cost") is not None else None,
            reasoning_tokens=reas,
        )
    return files


def _scan_opencode_export_json(path: Path, acc: Accumulator, split_provider: bool) -> int:
    try:
        doc = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, ValueError):
        return 0
    if not isinstance(doc, dict):
        return 0
    sid = str((doc.get("info") or {}).get("id") or path.stem)
    for item in doc.get("messages") or []:
        if not isinstance(item, dict):
            continue
        info = item.get("info") if isinstance(item.get("info"), dict) else item
        if info.get("role") != "assistant":
            continue
        t_obj = info.get("time") if isinstance(info.get("time"), dict) else {}
        dt = parse_ts(t_obj.get("completed") or t_obj.get("created"), acc.tz)
        if not dt:
            continue
        prov_raw = str(info.get("providerID") or info.get("provider") or "")
        model_raw = str(info.get("modelID") or info.get("model") or "(unknown)")
        prov = classify_sub_provider(prov_raw, "opencode") if split_provider else "opencode"
        for part in item.get("parts") or []:
            if isinstance(part, dict) and part.get("type") == "tool" and dt.year == acc.year:
                acc.add_tool(prov, str(part.get("tool") or part.get("name") or ""))
        if isinstance(info.get("tokens"), dict):
            u_in, cw, cr, out_t, reas = _normalize_opencode_tokens(info["tokens"])
            acc.add_call(
                prov, sid, dt, model_raw, u_in, cw, cr, out_t,
                actual_cost_usd=to_float(info.get("cost")) if info.get("cost") is not None else None,
                reasoning_tokens=reas,
            )
    return 1


def scan_cline_roo(roots: Iterable[Path], acc: Accumulator) -> int:
    """Scan Cline / Roo Code VS Code globalStorage tasks/*/ui_messages.json (RO)."""
    files = 0
    for root in roots:
        tasks_dir = root / "tasks" if (root / "tasks").is_dir() else root
        if not tasks_dir.is_dir():
            continue
        for ui_path in tasks_dir.rglob("ui_messages.json"):
            files += 1
            sid = ui_path.parent.name
            default_model = "(cline-model)"
            meta_path = ui_path.parent / "task_metadata.json"
            if meta_path.is_file():
                try:
                    meta_doc = json.loads(meta_path.read_text(encoding="utf-8", errors="replace"))
                    mu = meta_doc.get("model_usage") if isinstance(meta_doc, dict) else None
                    if isinstance(mu, list) and mu and isinstance(mu[-1], dict):
                        mid = mu[-1].get("model_id") or mu[-1].get("modelId")
                        if mid:
                            default_model = str(mid)
                except (OSError, ValueError):
                    pass
            try:
                msgs = json.loads(ui_path.read_text(encoding="utf-8", errors="replace"))
            except (OSError, ValueError):
                continue
            if not isinstance(msgs, list):
                continue
            for m in msgs:
                if not isinstance(m, dict):
                    continue
                dt = parse_ts(m.get("ts"), acc.tz)
                if not dt or dt.year != acc.year:
                    continue
                say, ask = m.get("say"), m.get("ask")
                txt = m.get("text")
                parsed_txt: Optional[Dict[str, Any]] = None
                if isinstance(txt, str) and txt.startswith("{"):
                    try:
                        cand = json.loads(txt)
                        if isinstance(cand, dict):
                            parsed_txt = cand
                    except ValueError:
                        pass
                if say == "api_req_started" and parsed_txt:
                    u_in = to_int(parsed_txt.get("tokensIn"))
                    out = to_int(parsed_txt.get("tokensOut"))
                    cw = to_int(parsed_txt.get("cacheWrites"))
                    cr = to_int(parsed_txt.get("cacheReads"))
                    cost = to_float(parsed_txt.get("cost")) if parsed_txt.get("cost") is not None else None
                    mdl = str(parsed_txt.get("model") or parsed_txt.get("modelId") or default_model)
                    acc.add_call("cline", sid, dt, mdl, u_in, cw, cr, out, actual_cost_usd=cost)
                elif m.get("tokensIn") is not None or m.get("tokensOut") is not None:
                    acc.add_call(
                        "cline", sid, dt, str(m.get("model") or default_model),
                        to_int(m.get("tokensIn")), to_int(m.get("cacheWrites")),
                        to_int(m.get("cacheReads")), to_int(m.get("tokensOut")),
                        actual_cost_usd=to_float(m.get("cost")) if m.get("cost") is not None else None,
                    )
                if (say == "tool" or ask == "tool") and parsed_txt and parsed_txt.get("tool"):
                    acc.add_tool("cline", str(parsed_txt["tool"]))
                elif say == "command" or ask == "command":
                    acc.add_tool("cline", "execute_command")
    return files


def scan_lmstudio(roots: Iterable[Path], acc: Accumulator) -> int:
    """Scan LM Studio local conversation JSONs (~/.lmstudio/conversations, RO)."""
    files = 0
    for root in roots:
        if not root.is_dir():
            continue
        for p in root.rglob("*.json"):
            if p.name.startswith("."):
                continue
            try:
                doc = json.loads(p.read_text(encoding="utf-8", errors="replace"))
            except (OSError, ValueError):
                continue
            if not isinstance(doc, dict) or not isinstance(doc.get("messages"), list):
                continue
            files += 1
            sid = p.stem
            conv_ts = doc.get("lastUsedAt") or doc.get("createdAt")
            conv_model = (doc.get("lastUsedModel") or {}).get("identifier") if isinstance(doc.get("lastUsedModel"), dict) else None
            for msg in doc["messages"]:
                if not isinstance(msg, dict):
                    continue
                versions = msg.get("versions")
                if isinstance(versions, list) and versions:
                    sel_idx = to_int(msg.get("currentlySelected"))
                    ver = versions[sel_idx] if 0 <= sel_idx < len(versions) else versions[-1]
                    if not isinstance(ver, dict) or ver.get("role") != "assistant":
                        continue
                    steps = ver.get("steps") if isinstance(ver.get("steps"), list) else [ver]
                    for st in steps:
                        if not isinstance(st, dict):
                            continue
                        gi = st.get("genInfo") if isinstance(st.get("genInfo"), dict) else {}
                        stats = gi.get("stats") if isinstance(gi.get("stats"), dict) else (st.get("stats") if isinstance(st.get("stats"), dict) else {})
                        if not stats:
                            continue
                        prompt_t = to_int(stats.get("promptTokensCount"))
                        out_t = to_int(stats.get("predictedTokensCount"))
                        if prompt_t + out_t <= 0:
                            continue
                        tps_v = to_float(stats.get("tokensPerSecond")) or None
                        mdl = gi.get("indexedModelIdentifier") or gi.get("identifier") or conv_model or "(lmstudio-local)"
                        dt = parse_ts(st.get("createdAt") or ver.get("createdAt") or conv_ts, acc.tz)
                        if dt:
                            acc.add_call("lmstudio", sid, dt, str(mdl), prompt_t, 0, 0, out_t, tps=tps_v, actual_cost_usd=0.0)
                elif msg.get("role") == "assistant":
                    stats = msg.get("stats") if isinstance(msg.get("stats"), dict) else {}
                    prompt_t = to_int(stats.get("promptTokensCount") or msg.get("promptTokensCount"))
                    out_t = to_int(stats.get("predictedTokensCount") or msg.get("predictedTokensCount"))
                    if prompt_t + out_t <= 0:
                        continue
                    tps_v = to_float(stats.get("tokensPerSecond")) or None
                    mdl = msg.get("model") or conv_model or "(lmstudio-local)"
                    dt = parse_ts(msg.get("createdAt") or msg.get("timestamp") or conv_ts, acc.tz)
                    if dt:
                        acc.add_call("lmstudio", sid, dt, str(mdl), prompt_t, 0, 0, out_t, tps=tps_v, actual_cost_usd=0.0)
    return files


def _ingest_openwebui_chat(sid: str, chat_obj: Dict[str, Any], fallback_ts: Any, acc: Accumulator) -> None:
    models_hdr = chat_obj.get("models") if isinstance(chat_obj.get("models"), list) else []
    default_model = str(models_hdr[0]) if models_hdr else "(openwebui-model)"
    hist = chat_obj.get("history") if isinstance(chat_obj.get("history"), dict) else {}
    msgs_raw = hist.get("messages") if isinstance(hist.get("messages"), dict) else chat_obj.get("messages")
    msg_iter: Iterable[Any] = msgs_raw.values() if isinstance(msgs_raw, dict) else (msgs_raw if isinstance(msgs_raw, list) else [])
    for m in msg_iter:
        if not isinstance(m, dict) or m.get("role") != "assistant":
            continue
        usage = m.get("usage") if isinstance(m.get("usage"), dict) else {}
        info = m.get("info") if isinstance(m.get("info"), dict) else {}
        merged = {**info, **usage}
        if not merged:
            continue
        dt = parse_ts(m.get("timestamp") or fallback_ts, acc.tz)
        if not dt:
            continue
        mdl = str(m.get("model") or m.get("modelName") or default_model)
        # Support both OpenAI-style usage and Ollama-style eval counts
        raw_in = to_int(merged.get("prompt_tokens") or merged.get("prompt_eval_count") or merged.get("input_tokens"))
        out = to_int(merged.get("completion_tokens") or merged.get("eval_count") or merged.get("output_tokens"))
        ptd = merged.get("prompt_tokens_details") if isinstance(merged.get("prompt_tokens_details"), dict) else {}
        ctd = merged.get("completion_tokens_details") if isinstance(merged.get("completion_tokens_details"), dict) else {}
        cr = to_int(ptd.get("cached_tokens") or merged.get("cache_read_input_tokens") or merged.get("prompt_cache_hit_tokens"))
        cw = to_int(merged.get("cache_creation_input_tokens"))
        reas = to_int(ctd.get("reasoning_tokens") or merged.get("reasoning_tokens"))
        u_in = max(0, raw_in - cr) if (cr > 0 and raw_in >= cr) else raw_in
        tps = None
        eval_dur = to_float(merged.get("eval_duration"))
        if eval_dur > 1e6 and out >= 10:  # Ollama nanoseconds
            tps = out / (eval_dur / 1e9)
        elif to_float(merged.get("response_token/s")) > 0:
            tps = to_float(merged.get("response_token/s"))
        acc.add_call("openwebui", sid, dt, mdl, u_in, cw, cr, out, tps=tps, reasoning_tokens=reas)


def scan_openwebui(paths: Iterable[Path], acc: Accumulator) -> int:
    """Scan Open WebUI webui.db (SQLite RO) or exported chats JSON."""
    sources = 0
    for p in paths:
        if not p.is_file():
            continue
        if p.suffix.lower() in (".db", ".sqlite", ".sqlite3"):
            conn = _open_sqlite_ro(p)
            if conn is None:
                continue
            sources += 1
            try:
                cur = conn.cursor()
                tables = {r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
                if "chat" in tables:
                    for row in cur.execute("SELECT id, created_at, updated_at, chat FROM chat"):
                        try:
                            chat_obj = json.loads(row[3]) if isinstance(row[3], str) else {}
                        except ValueError:
                            continue
                        if isinstance(chat_obj, dict):
                            _ingest_openwebui_chat(str(row[0]), chat_obj, row[2] or row[1], acc)
            finally:
                conn.close()
        elif p.suffix.lower() == ".json":
            try:
                doc = json.loads(p.read_text(encoding="utf-8", errors="replace"))
            except (OSError, ValueError):
                continue
            items = doc if isinstance(doc, list) else ([doc] if isinstance(doc, dict) else [])
            sources += 1
            for idx, item in enumerate(items):
                if not isinstance(item, dict):
                    continue
                chat_obj = item.get("chat") if isinstance(item.get("chat"), dict) else item
                _ingest_openwebui_chat(str(item.get("id") or f"owui-{idx}"), chat_obj, item.get("updated_at") or item.get("created_at"), acc)
    return sources


# ---------------------------------------------------------------------------
# 3. API Gateways & Exports (OpenRouter CSV · DeepSeek CSV/ZIP · LiteLLM · Custom JSONL)
# ---------------------------------------------------------------------------

def _norm_header(h: str) -> str:
    return re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "_", h.strip().lower()).strip("_")


def _pick_col(row: Dict[str, str], keys: Sequence[str]) -> str:
    for k in keys:
        if k in row and row[k] not in (None, ""):
            return row[k]
    return ""


def _iter_csv_rows(path: Path) -> Iterable[Dict[str, str]]:
    """Yield normalized-key dicts from a .csv or from all .csv entries inside a .zip (RO, in-memory)."""
    def parse_text(text: str) -> Iterable[Dict[str, str]]:
        reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff")))
        if not reader.fieldnames:
            return
        for raw in reader:
            yield {_norm_header(k): (v or "").strip() for k, v in raw.items() if k is not None}

    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path, "r") as zf:
            for name in zf.namelist():
                if name.lower().endswith(".csv") and not name.startswith("__MACOSX/"):
                    yield from parse_text(zf.read(name).decode("utf-8", errors="replace"))
    else:
        yield from parse_text(path.read_text(encoding="utf-8", errors="replace"))


def scan_openrouter_csv(paths: Iterable[Path], acc: Accumulator) -> int:
    """Scan OpenRouter Activity CSV or Generation Logs CSV (RO)."""
    files = 0
    for p in paths:
        if not p.is_file():
            continue
        files += 1
        for idx, row in enumerate(_iter_csv_rows(p)):
            dt, has_time = parse_ts_with_precision(
                _pick_col(row, ("created_at", "timestamp", "date", "time", "day")), acc.tz
            )
            if not dt or dt.year != acc.year:
                continue
            mdl = _pick_col(row, ("model_permaslug", "model", "model_id", "variant")) or "(openrouter-model)"
            prompt = to_int(_pick_col(row, ("tokens_prompt", "native_tokens_prompt", "prompt_tokens", "input_tokens")))
            comp = to_int(_pick_col(row, ("tokens_completion", "native_tokens_completion", "completion_tokens", "output_tokens")))
            reas = to_int(_pick_col(row, ("tokens_reasoning", "native_tokens_reasoning", "reasoning_tokens")))
            cached = to_int(_pick_col(row, ("tokens_cached", "native_tokens_cached", "cached_tokens", "cache_read_tokens")))
            reqs = max(1, to_int(_pick_col(row, ("requests", "count", "calls"))))
            cost_s = _pick_col(row, ("usage", "cost_total", "total_cost", "cost", "spend"))
            cost = to_float(cost_s) if cost_s else None
            gen_ms = to_float(_pick_col(row, ("generation_time_ms", "generation_time")))
            tps = (comp / (gen_ms / 1000.0)) if (gen_ms >= 200 and comp >= 20 and reqs == 1) else None
            u_in = max(0, prompt - cached) if (cached > 0 and prompt >= cached) else prompt
            sid = f"or-{dt.strftime('%Y%m%d')}-{idx if has_time else mdl}"
            acc.add_call(
                "openrouter", sid, dt, mdl, u_in, 0, cached, comp,
                calls_count=reqs, has_time=has_time, tps=tps, actual_cost_usd=cost, reasoning_tokens=reas,
            )
    return files


def scan_deepseek_csv(paths: Iterable[Path], acc: Accumulator) -> int:
    """Scan DeepSeek API Platform usage CSV or ZIP archive (RO)."""
    files = 0
    for p in paths:
        if not p.is_file():
            continue
        files += 1
        for idx, row in enumerate(_iter_csv_rows(p)):
            dt, has_time = parse_ts_with_precision(
                _pick_col(row, ("date", "time", "created_at", "timestamp", "日期", "时间")), acc.tz
            )
            if not dt or dt.year != acc.year:
                continue
            mdl = _pick_col(row, ("model", "model_name", "模型")) or "deepseek-chat"
            cr = to_int(_pick_col(row, ("prompt_cache_hit_tokens", "cache_hit_tokens", "input_cache_hit_tokens", "cache_hit", "缓存命中")))
            u_in = to_int(_pick_col(row, ("prompt_cache_miss_tokens", "cache_miss_tokens", "input_cache_miss_tokens", "cache_miss", "缓存未命中")))
            if u_in == 0:
                raw_in = to_int(_pick_col(row, ("prompt_tokens", "input_tokens")))
                u_in = max(0, raw_in - cr) if (cr > 0 and raw_in >= cr) else raw_in
            out = to_int(_pick_col(row, ("completion_tokens", "output_tokens", "输出")))
            reqs = max(1, to_int(_pick_col(row, ("requests", "count", "calls", "请求数"))))
            cost_s = _pick_col(row, ("cost", "total_cost", "amount", "usd", "费用"))
            cost = to_float(cost_s) if cost_s else None
            sid = f"ds-{dt.strftime('%Y%m%d')}-{idx if has_time else mdl}"
            acc.add_call(
                "deepseek", sid, dt, mdl, u_in, 0, cr, out,
                calls_count=reqs, has_time=has_time, actual_cost_usd=cost,
            )
    return files


def scan_litellm_logs(paths: Iterable[Path], acc: Accumulator, split_local: bool = False) -> int:
    """Scan LiteLLM_SpendLogs exported as CSV or JSONL (RO)."""
    files = 0
    for p in paths:
        if not p.is_file():
            continue
        files += 1
        rows: List[Dict[str, Any]] = []
        if p.suffix.lower() in (".jsonl", ".ndjson", ".json"):
            text = p.read_text(encoding="utf-8", errors="replace")
            if p.suffix.lower() == ".json":
                try:
                    parsed = json.loads(text)
                    rows = parsed if isinstance(parsed, list) else []
                except ValueError:
                    rows = []
            else:
                for line in text.splitlines():
                    if line.strip():
                        try:
                            obj = json.loads(line)
                            if isinstance(obj, dict):
                                rows.append(obj)
                        except ValueError:
                            continue
            rows = [{_norm_header(k): v for k, v in r.items()} for r in rows]
        else:
            rows = list(_iter_csv_rows(p))
        for idx, row in enumerate(rows):
            dt, has_time = parse_ts_with_precision(
                row.get("starttime") or row.get("start_time") or row.get("created_at") or row.get("timestamp") or row.get("date"),
                acc.tz,
            )
            if not dt or dt.year != acc.year:
                continue
            mdl = str(row.get("model") or row.get("model_group") or "(litellm-model)")
            prov_raw = str(row.get("custom_llm_provider") or row.get("provider") or "")
            prov = classify_sub_provider(prov_raw, "litellm") if split_local else "litellm"
            raw_in = to_int(row.get("prompt_tokens") or row.get("input_tokens"))
            out = to_int(row.get("completion_tokens") or row.get("output_tokens"))
            cr = to_int(row.get("cache_read_input_tokens") or row.get("cached_tokens"))
            cw = to_int(row.get("cache_creation_input_tokens"))
            u_in = max(0, raw_in - cr) if (cr > 0 and raw_in >= cr) else raw_in
            cost = to_float(row.get("spend") or row.get("cost")) if (row.get("spend") not in (None, "") or row.get("cost") not in (None, "")) else None
            resp_s = to_float(row.get("response_time") or row.get("latency_s"))
            tps = (out / resp_s) if (resp_s >= 0.3 and out >= 20) else None
            sid = str(row.get("session_id") or f"llm-{dt.strftime('%Y%m%d')}-{idx}")
            acc.add_call(prov, sid, dt, mdl, u_in, cw, cr, out, has_time=has_time, tps=tps, actual_cost_usd=cost)
    return files


def scan_custom_jsonl(paths: Iterable[Path], acc: Accumulator) -> int:
    """Scan generic local proxy / llama-server / vLLM normalized JSONL (RO)."""
    files = 0
    for p in paths:
        if not p.is_file():
            continue
        files += 1
        try:
            with p.open("r", encoding="utf-8", errors="replace") as fh:
                for idx, line in enumerate(fh):
                    if not line.strip():
                        continue
                    try:
                        obj = json.loads(line)
                    except ValueError:
                        continue
                    if not isinstance(obj, dict):
                        continue
                    dt, has_time = parse_ts_with_precision(obj.get("timestamp") or obj.get("created_at") or obj.get("date"), acc.tz)
                    if not dt or dt.year != acc.year:
                        continue
                    prov = str(obj.get("provider") or "local").strip().lower()
                    mdl = str(obj.get("model") or "(local-model)")
                    usage = obj.get("usage") if isinstance(obj.get("usage"), dict) else obj
                    ptd = usage.get("prompt_tokens_details") if isinstance(usage.get("prompt_tokens_details"), dict) else {}
                    ctd = usage.get("completion_tokens_details") if isinstance(usage.get("completion_tokens_details"), dict) else {}
                    cr = to_int(usage.get("cache_read") or usage.get("cached_tokens") or ptd.get("cached_tokens"))
                    cw = to_int(usage.get("cache_write") or usage.get("cache_creation_input_tokens"))
                    if usage.get("uncached_in") is not None:
                        u_in = to_int(usage.get("uncached_in"))
                    else:
                        raw_in = to_int(usage.get("prompt_tokens") or usage.get("input_tokens"))
                        u_in = max(0, raw_in - cr) if (cr > 0 and raw_in >= cr) else raw_in
                    out = to_int(usage.get("output") or usage.get("completion_tokens") or usage.get("output_tokens"))
                    reas = to_int(usage.get("reasoning_tokens") or ctd.get("reasoning_tokens"))
                    tps_v = to_float(obj.get("tps") or obj.get("tokens_per_second")) or None
                    cost_v = to_float(obj.get("cost_usd")) if obj.get("cost_usd") is not None else None
                    sid = str(obj.get("session_id") or f"custom-{dt.strftime('%Y%m%d')}-{idx}")
                    acc.add_call(
                        prov, sid, dt, mdl, u_in, cw, cr, out,
                        calls_count=max(1, to_int(obj.get("calls") or 1)),
                        has_time=has_time, tps=tps_v, actual_cost_usd=cost_v, reasoning_tokens=reas,
                    )
                    tools_v = obj.get("tools") or ([obj["tool"]] if obj.get("tool") else [])
                    if isinstance(tools_v, list):
                        for tn in tools_v:
                            acc.add_tool(prov, str(tn))
        except OSError:
            continue
    return files


# ---------------------------------------------------------------------------
# Payload Builder (Schema v2 + 100% v1 Backward Compatible)
# ---------------------------------------------------------------------------

class NoUsageDataError(RuntimeError):
    """Raised when zero usage records match the target year across scanned sources."""


def build_payload(acc: Accumulator) -> Dict[str, Any]:
    all_dates = sorted({ds for _, ds in acc.daily.keys()})
    if not all_dates:
        raise NoUsageDataError(f"No {acc.year} token records found in scanned local directories/files.")
    first_d, last_d = all_dates[0], all_dates[-1]

    # Determine provider set (active + legacy zero-stubs for 100% v1 schema compatibility)
    prov_totals_pre: Dict[str, int] = defaultdict(int)
    for (p, _), row in acc.daily.items():
        prov_totals_pre[p] += row["total"]
    active_provs = [p for p, _ in sorted(prov_totals_pre.items(), key=lambda x: (-x[1], x[0])) if prov_totals_pre[p] > 0]
    all_provs = list(active_provs)
    for lp in LEGACY_PROVS:
        if lp not in all_provs:
            all_provs.append(lp)

    def pack_daily_prov(p: str, ds: str) -> Dict[str, int]:
        row = acc.daily.get((p, ds))
        if not row:
            return {"calls": 0, "sessions": 0, "uncached_in": 0, "cache_write": 0, "cache_read": 0, "output": 0, "total": 0}
        return {
            "calls": row["calls"], "sessions": len(row["sessions"]),
            "uncached_in": row["uncached_in"], "cache_write": row["cache_write"],
            "cache_read": row["cache_read"], "output": row["output"], "total": row["total"],
        }

    daily_series = []
    cur, end = date.fromisoformat(f"{acc.year}-01-01"), date.fromisoformat(last_d)
    while cur <= end:
        ds = cur.isoformat()
        iso_yr, iso_wk, _ = cur.isocalendar()
        by_p = {p: pack_daily_prov(p, ds) for p in all_provs}
        day_tps_all: List[float] = []
        for p in active_provs:
            r = acc.daily.get((p, ds))
            if r and r["tps_samples"]:
                day_tps_all.extend(r["tps_samples"])
        day_med_tps = round(pct_sorted(sorted(day_tps_all), 0.5), 1) if day_tps_all else None
        entry: Dict[str, Any] = {
            "date": ds, "dow": cur.weekday(), "week": f"{iso_yr}-W{iso_wk:02d}", "quarter": quarter_of(ds[:7]),
            "cc_source": "local" if ("cc", ds) in acc.daily else None,
            "by_provider": {p: by_p[p] for p in active_provs},
            "cc": by_p["cc"], "agy": by_p["agy"], "codex": by_p["codex"],
            "med_tps": day_med_tps,
        }
        daily_series.append(entry)
        cur += timedelta(days=1)

    # Models + Speed Ranking
    models_list = []
    speed_rank = []
    for (prov, mname), m in acc.models.items():
        usd = round(est_api_usd(mname, m["uncached_in"], m["cache_write"], m["cache_read"], m["output"]), 2)
        tps_s = sorted(m["tps_samples"])
        med_tps = round(pct_sorted(tps_s, 0.5), 1) if tps_s else None
        p90_tps = round(pct_sorted(tps_s, 0.9), 1) if tps_s else None
        models_list.append({
            "provider": prov, "model": mname, "calls": m["calls"], "sessions": len(m["sessions"]),
            "first_date": m["first_date"], "last_date": m["last_date"],
            "uncached_in": m["uncached_in"], "cache_write": m["cache_write"],
            "cache_read": m["cache_read"], "output": m["output"], "total": m["total"],
            "med_tps": med_tps, "p90_tps": p90_tps, "peak_ctx": m["peak_ctx"],
            "archive_calls": 0, "archive_uncached_in": 0, "archive_cache_write": 0, "archive_cache_read": 0, "archive_output": 0,
            "api_usd_pg": usd, "api_usd_archive": 0.0, "actual_usd": round(m["actual_usd"], 4),
        })
        if len(tps_s) >= 3 and med_tps:
            speed_rank.append({
                "provider": prov, "model": mname, "med_tps": med_tps, "p90_tps": p90_tps or med_tps, "samples": len(tps_s),
            })
    models_list.sort(key=lambda x: x["total"], reverse=True)
    speed_rank.sort(key=lambda x: x["med_tps"], reverse=True)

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
    provs: Dict[str, Dict[str, Any]] = {
        p: {"calls": 0, "sessions": 0, "uncached_in": 0, "cache_write": 0, "cache_read": 0, "output": 0, "total": 0, "active_dates": [], "actual_usd": 0.0}
        for p in all_provs
    }
    for (p, _), _s in acc.sessions.items():
        if p in provs:
            provs[p]["sessions"] += 1

    def new_bucket(fid: str, bkey: str, ds_start: str) -> Dict[str, Any]:
        return {
            fid: bkey, "calls": 0, "active_days": 0, "uncached_in": 0, "cache_write": 0, "cache_read": 0,
            "output": 0, "total": 0, "by_provider": {p: 0 for p in active_provs},
            "cc_total": 0, "agy_total": 0, "codex_total": 0, "cc_calls": 0, "agy_calls": 0, "codex_calls": 0,
            "start_date": ds_start, "end_date": ds_start,
        }

    monthly: Dict[str, Any] = {}
    quarterly: Dict[str, Any] = {
        qname: new_bucket("quarter", qname, f"{acc.year}-{(qi * 3) + 1:02d}-01")
        for qi, qname in enumerate(("Q1", "Q2", "Q3", "Q4"))
    }
    weekly: Dict[str, Any] = {}
    active_dates, velocity, active_recs, milestones = [], [], [], []
    grand_est_total = sum(sum(d["by_provider"][p]["total"] for p in active_provs) for d in daily_series)
    if grand_est_total < 100e6:
        thresholds = [1e6, 5e6, 10e6, 25e6, 50e6, 75e6]
    elif grand_est_total < 1e9:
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
    busiest_tok: Dict[str, Any] = {"date": None, "total": 0, "calls": 0, "sessions": 0, "cc": 0, "agy": 0, "codex": 0, "by_provider": {}}
    busiest_calls = {"date": None, "total": 0, "calls": 0, "sessions": 0}

    def fmt_ms_label(th_val: float) -> str:
        if th_val >= 1e9:
            b = th_val / 1e9
            return f"{b:.1f}B" if b % 1 else f"{int(b)}B"
        return f"{int(th_val / 1e6)}M"

    for d in daily_series:
        ds, ym, qt, wk = d["date"], d["date"][:7], d["quarter"], d["week"]
        bp = d["by_provider"]
        dtot = sum(bp[p]["total"] for p in active_provs)
        dcalls = sum(bp[p]["calls"] for p in active_provs)
        dsess = sum(bp[p]["sessions"] for p in active_provs)
        if dtot > 0:
            active_dates.append(ds)
            active_recs.append({
                "date": ds, "dow": d["dow"], "total": dtot, "calls": dcalls,
                "cc": d["cc"]["total"], "agy": d["agy"]["total"], "codex": d["codex"]["total"],
                "by_provider": {p: bp[p]["total"] for p in active_provs if bp[p]["total"] > 0},
            })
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
                busiest_tok = {
                    "date": ds, "total": dtot, "calls": dcalls, "sessions": dsess,
                    "cc": d["cc"]["total"], "agy": d["agy"]["total"], "codex": d["codex"]["total"],
                    "by_provider": {p: bp[p]["total"] for p in active_provs if bp[p]["total"] > 0},
                }
            if dcalls > busiest_calls["calls"]:
                busiest_calls = {"date": ds, "total": dtot, "calls": dcalls, "sessions": dsess}
        if first_seen and ds >= first_seen:
            r7.append(dtot)
            if len(r7) > 7:
                r7.pop(0)
            r30.append(dtot)
            if len(r30) > 30:
                r30.pop(0)
            velocity.append({"date": ds, "total": dtot, "cum": cum, "ma7": round(sum(r7) / len(r7)), "ma30": round(sum(r30) / len(r30))})

        for pk in active_provs:
            if bp[pk]["total"] > 0:
                provs[pk]["active_dates"].append(ds)
            for f in ("calls", "uncached_in", "cache_write", "cache_read", "output", "total"):
                provs[pk][f] += bp[pk][f]
            row_raw = acc.daily.get((pk, ds))
            if row_raw:
                provs[pk]["actual_usd"] += row_raw["actual_usd"]

        for bdict, bkey, fid in ((monthly, ym, "ym"), (quarterly, qt, "quarter"), (weekly, wk, "week")):
            b = bdict.setdefault(bkey, new_bucket(fid, bkey, ds))
            b["end_date"] = ds
            if dtot > 0:
                b["active_days"] += 1
            b["calls"] += dcalls
            for f in ("uncached_in", "cache_write", "cache_read", "output", "total"):
                b[f] += sum(bp[p][f] for p in active_provs)
            for pk in active_provs:
                b["by_provider"][pk] += bp[pk]["total"]
            b["cc_total"] += d["cc"]["total"]
            b["agy_total"] += d["agy"]["total"]
            b["codex_total"] += d["codex"]["total"]
            b["cc_calls"] += d["cc"]["calls"]
            b["agy_calls"] += d["agy"]["calls"]
            b["codex_calls"] += d["codex"]["calls"]

    api_usd: Dict[str, float] = defaultdict(float)
    for m in models_list:
        api_usd[m["provider"]] += m["api_usd_pg"]

    totals = {
        "calls": sum(provs[p]["calls"] for p in active_provs),
        "sessions": sum(provs[p]["sessions"] for p in active_provs),
        "uncached_in": sum(provs[p]["uncached_in"] for p in active_provs),
        "cache_write": sum(provs[p]["cache_write"] for p in active_provs),
        "cache_read": sum(provs[p]["cache_read"] for p in active_provs),
        "output": sum(provs[p]["output"] for p in active_provs),
        "total": sum(provs[p]["total"] for p in active_provs),
        "active_days": len(active_dates), "first_date": active_dates[0], "last_date": active_dates[-1],
        "api_usd_est": round(sum(api_usd.values()), 2),
        "actual_usd": round(sum(provs[p]["actual_usd"] for p in active_provs), 4),
    }
    tin = totals["uncached_in"] + totals["cache_write"] + totals["cache_read"]
    totals["total_input"] = tin
    totals["cache_hit_pct"] = round(totals["cache_read"] * 100.0 / max(tin, 1), 2)
    totals["daily_avg_tokens"] = round(totals["total"] / max(totals["active_days"], 1))
    totals["avg_input_per_call"] = round(tin / max(totals["calls"], 1))
    totals["avg_output_per_call"] = round(totals["output"] / max(totals["calls"], 1))

    prov_cards: Dict[str, Any] = {}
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
            "actual_usd": round(pv["actual_usd"], 4),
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
        by_p_c: Dict[str, int] = defaultdict(int)
        for x in sids:
            by_p_c[x.split(":", 1)[0]] += 1
        conc_list.append({
            "bucket_kst": dt.strftime("%Y-%m-%d %H:%M"), "concurrent_sessions": len(sids),
            "cc_sess": by_p_c.get("cc", 0), "agy_sess": by_p_c.get("agy", 0), "codex_sess": by_p_c.get("codex", 0),
            "by_provider": dict(by_p_c),
        })
        iy, iw, _ = dt.isocalendar()
        wk = f"{iy}-W{iw:02d}"
        wc = wk_conc.setdefault(wk, {
            "week": wk, "week_start": dt.strftime("%Y-%m-%d"), "max_conc": 0, "sum": 0, "n": 0,
            "max_cc": 0, "max_agy": 0, "max_codex": 0, "by_provider": defaultdict(int),
        })
        wc["week_start"] = min(wc["week_start"], dt.strftime("%Y-%m-%d"))
        wc["max_conc"] = max(wc["max_conc"], len(sids))
        wc["sum"] += len(sids)
        wc["n"] += 1
        wc["max_cc"] = max(wc["max_cc"], by_p_c.get("cc", 0))
        wc["max_agy"] = max(wc["max_agy"], by_p_c.get("agy", 0))
        wc["max_codex"] = max(wc["max_codex"], by_p_c.get("codex", 0))
        for pk, cnt in by_p_c.items():
            wc["by_provider"][pk] = max(wc["by_provider"][pk], cnt)
    conc_list.sort(key=lambda x: x["concurrent_sessions"], reverse=True)
    weekly_concurrency = [
        {k: (dict(v) if k == "by_provider" else v) for k, v in w.items() if k not in ("sum", "n")}
        | {"avg_conc": round(w["sum"] / max(w["n"], 1), 2)}
        for _, w in sorted(wk_conc.items())
    ]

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
        cid, clbl = TOOL_CANONICAL_MAP.get(name) or TOOL_CANONICAL_LOWER.get(name.lower()) or (f"other:{name}", name)
        c = canon.setdefault(cid, {
            "id": cid, "label": clbl, "calls": 0, "cc_calls": 0, "agy_calls": 0, "codex_calls": 0,
            "by_provider": defaultdict(int), "err_pct": None, "members": set(),
        })
        c["calls"] += tv["calls"]
        c["by_provider"][prov] += tv["calls"]
        if prov in LEGACY_PROVS:
            c[f"{prov}_calls"] += tv["calls"]
        c["members"].add(name)
    raw_tools.sort(key=lambda x: x["calls"], reverse=True)
    canonical_tools = [
        {**c, "by_provider": dict(c["by_provider"]), "members": sorted(c["members"])[:6]}
        for c in sorted(canon.values(), key=lambda x: x["calls"], reverse=True)
    ]
    dna_map = {
        "terminal": ("실행 · 검증", "#f0883e"), "bg_task": ("실행 · 검증", "#f0883e"),
        "read_file": ("탐색 · 읽기", "#58a6ff"), "search_code": ("탐색 · 읽기", "#58a6ff"),
        "edit_file": ("구현 · 편집", "#8b7cf6"), "write_file": ("구현 · 편집", "#8b7cf6"),
        "subagent": ("오케스트레이션 · 협업", "#4cd48c"), "agent_msg": ("오케스트레이션 · 협업", "#4cd48c"),
        "task_plan": ("오케스트레이션 · 협업", "#4cd48c"), "web_search": ("웹 리서치 · 조사", "#eb6aa8"),
    }
    dna_agg: Dict[str, Any] = {}
    for t in canonical_tools:
        lbl, col = dna_map.get(t["id"], ("기타 · 메타 도구", "#7e8ca4"))
        e = dna_agg.setdefault(lbl, {"label": lbl, "color": col, "calls": 0})
        e["calls"] += t["calls"]

    # Heatmap & Context buckets serialization
    heatmap_out = []
    pk_slot = {"dow": 0, "hour": 0, "tokens": 0, "calls": 0}
    for r in range(7):
        row_out = []
        for h in range(24):
            cell = acc.heatmap[r][h]
            bp_c = dict(cell["by_provider"])
            row_out.append({
                "calls": cell["calls"], "tokens": cell["tokens"],
                "cc": bp_c.get("cc", 0), "agy": bp_c.get("agy", 0), "codex": bp_c.get("codex", 0),
                "by_provider": bp_c,
            })
            if cell["tokens"] > pk_slot["tokens"]:
                pk_slot = {"dow": r, "hour": h, "tokens": cell["tokens"], "calls": cell["calls"]}
        heatmap_out.append(row_out)

    ctx_list = []
    for b in acc.ctx_buckets.values():
        bp_b = dict(b["by_provider"])
        ctx_list.append({
            "label": b["label"], "ord": b["ord"], "calls": b["calls"],
            "cc": bp_b.get("cc", 0), "agy": bp_b.get("agy", 0), "codex": bp_b.get("codex", 0),
            "by_provider": bp_b,
        })

    # Quantiles & Top10
    top10 = sorted(active_recs, key=lambda x: x["total"], reverse=True)[:10]
    sv = sorted(x["total"] for x in active_recs)
    pct_at = lambda p: sv[min(len(sv) - 1, max(0, int(round((len(sv) - 1) * p))))] if sv else 0
    quantiles = {
        "min": sv[0] if sv else 0, "p25": pct_at(0.25), "median": pct_at(0.5),
        "p75": pct_at(0.75), "p90": pct_at(0.9), "p99": pct_at(0.99),
        "max": sv[-1] if sv else 0, "mean": round(sum(sv) / max(len(sv), 1)),
    }

    summary = {
        "totals": totals, "providers": prov_cards,
        "quarters": fin(quarterly, keep_empty=True), "monthly": fin(monthly), "weekly": fin(weekly),
        "milestones": milestones, "streaks": compute_streaks(active_dates),
        "busiest_day_tokens": busiest_tok, "busiest_day_calls": busiest_calls,
        "velocity_series": velocity, "top10_days": top10, "daily_quantiles": quantiles,
    }

    # Provider metadata registry
    provider_meta: Dict[str, Dict[str, Any]] = {}
    for idx, pk in enumerate(active_provs):
        pm = provider_meta_for(pk, idx)
        pcard = prov_cards[pk]
        pm["range"] = f"{pcard['first_date'] or '-'} ~ {pcard['last_date'] or '-'}"
        provider_meta[pk] = pm

    has_local_prov = any(provider_meta[p]["kind"] in ("local", "agent", "gateway") for p in active_provs)
    all_sub_prov = all(provider_meta[p]["kind"] == "subscription" for p in active_provs)

    # Active hours (5m buckets if timestamped, else conservative estimate for daily-only CSVs)
    if acc.has_hourly_timestamps and acc.buckets_5m:
        est_hours = round(len(acc.buckets_5m) * 5 / 60.0, 1)
    else:
        med_tps_est = pct_sorted(sorted(acc.tps_all), 0.5) if acc.tps_all else 35.0
        est_hours = round(max(totals["active_days"] * 0.5, totals["output"] / max(med_tps_est * 3600.0, 1.0)), 1)

    # Auto Persona & Achievements
    pk_conc = conc_list[0]["concurrent_sessions"] if conc_list else 0
    pk_ctx = max(acc.peak_ctx.values() or [0])
    ctx200 = sum(b["calls"] for b in ctx_list if b["ord"] >= 5) * 100.0 / max(sum(b["calls"] for b in ctx_list), 1)
    books_out = round(totals["output"] / 1e5)
    book_title = "만 권의 저자" if books_out >= 10000 else ("도서관의 저자" if books_out >= 5000 else ("천 권의 저자" if books_out >= 1000 else "장편 작가"))
    if has_local_prov and totals["total"] >= 10e9:
        tier_title = "홈랩 하이퍼-오케스트레이터"
    elif has_local_prov and totals["total"] >= 1e9:
        tier_title = "로컬 홈랩 파워 빌더"
    elif totals["total"] >= 100e9:
        tier_title = "100B+ 하이퍼-오케스트레이터"
    elif totals["total"] >= 10e9:
        tier_title = "10B+ 파워 빌더"
    elif totals["total"] >= 1e9:
        tier_title = "1B+ AI 엔지니어"
    else:
        tier_title = "AI 빌더"

    tps_all_sorted = sorted(acc.tps_all)
    overall_med_tps = round(pct_sorted(tps_all_sorted, 0.5), 1) if tps_all_sorted else None
    overall_p90_tps = round(pct_sorted(tps_all_sorted, 0.9), 1) if tps_all_sorted else None

    multi_lbl = "멀티 구독 폴리글랏" if all_sub_prov else "멀티 모델 폴리글랏"
    multi_desc = f"{len(active_provs)}개 {'구독제' if all_sub_prov else '소스/백엔드'} 통합 운용"
    achievements = [
        {"id": "centibillion", "icon": "trophy", "color": "#f5b942", "title": "100B 클럽" if totals["total"] >= 100e9 else ("10B 클럽" if totals["total"] >= 10e9 else "1B 클럽"), "desc": f"연간 {totals['total']/1e9:.2f}B 토큰", "unlocked": totals["total"] >= 1e9},
        {"id": "cache_alchemist", "icon": "zap", "color": "#4cd48c", "title": "캐시 연금술사", "desc": f"캐시 적중 {totals['cache_hit_pct']:.1f}%", "unlocked": totals["cache_hit_pct"] >= 80.0},
        {"id": "edge_1m", "icon": "brain", "color": "#56c4f5", "title": "롱컨텍스트 마스터", "desc": f"피크 {pk_ctx/1e3:.0f}K · 200K+ {ctx200:.0f}%", "unlocked": pk_ctx >= 100000},
        {"id": "swarm_cmd", "icon": "swarm", "color": "#8b7cf6", "title": "로컬 추론 레이서" if (overall_med_tps and pk_conc < 5) else "멀티세션 지휘관", "desc": f"중앙 {overall_med_tps} tok/s (P90 {overall_p90_tps})" if (overall_med_tps and pk_conc < 5) else f"동시 {pk_conc}세션 운용", "unlocked": (overall_med_tps or 0) >= 30 or pk_conc >= 5},
        {"id": "iron_streak", "icon": "flame", "color": "#ff6b6b", "title": "강철 스트릭", "desc": f"{summary['streaks']['longest_days']}일 연속 가동", "unlocked": summary["streaks"]["longest_days"] >= 14},
        {"id": "tri_axis", "icon": "layers", "color": "#f0883e", "title": multi_lbl, "desc": multi_desc, "unlocked": len(active_provs) >= 2},
        {"id": "tool_smith", "icon": "shield", "color": "#58a6ff", "title": "도구 마스터" if raw_tools else "모델 컬렉터", "desc": f"도구 {sum(t['calls'] for t in raw_tools):,}회 호출" if raw_tools else f"모델 {len(models_list)}종 운용", "unlocked": sum(t["calls"] for t in raw_tools) >= 1000 or len(models_list) >= 5},
        {"id": "book_author", "icon": "book", "color": "#eb6aa8", "title": book_title, "desc": f"출력 {totals['output']/1e6:.1f}M (~{books_out:,}권)", "unlocked": totals["output"] >= 50e6},
    ]

    # Radar (dynamic across all active providers)
    max_vol = max((prov_cards[p]["total"] for p in active_provs), default=1) or 1
    max_day = max((prov_cards[p]["daily_avg_tokens"] for p in active_provs), default=1) or 1
    max_ctx = max((prov_cards[p]["avg_input_per_call"] for p in active_provs), default=1) or 1
    max_out = max((prov_cards[p]["avg_output_per_call"] for p in active_provs), default=1) or 1
    td = {pk: sum(t["calls"] for t in raw_tools if t["provider"] == pk) / max(prov_cards[pk]["calls"], 1) for pk in all_provs}
    max_td = max(td.values()) or 1
    radar_series: Dict[str, List[float]] = {}
    for pk in all_provs:
        pc = prov_cards[pk]
        if pc["total"] <= 0:
            radar_series[pk] = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
        else:
            cache_score = round(min(100.0, max(10.0, pc["cache_hit_pct"])), 1) if not all_sub_prov else round(max(0.0, (pc["cache_hit_pct"] - 80.0) / 20.0 * 100.0), 1)
            radar_series[pk] = [
                round(pc["total"] * 100.0 / max_vol, 1),
                round(pc["daily_avg_tokens"] * 100.0 / max_day, 1),
                cache_score,
                round(pc["avg_input_per_call"] * 100.0 / max_ctx, 1),
                round(pc["avg_output_per_call"] * 100.0 / max_out, 1),
                round(td[pk] * 100.0 / max_td, 1),
            ]

    # Speed & reasoning per provider
    sr_out: Dict[str, Any] = {
        "overall": {"med_tps": overall_med_tps, "p90_tps": overall_p90_tps, "samples": len(tps_all_sorted)},
        "cc": {
            "med_tps": None, "p90_tps": None, "avg_tps": None, "samples": 0, "http_429_calls": 0, "eph_1h_tokens": 0,
            "peak_ctx": acc.peak_ctx["cc"], "peak_out": acc.peak_out["cc"], "req_gib": None, "resp_gib": None,
            "total_wait_hours": None, "calls_over_60s": 0, "max_latency_s": None,
            "thinking_turns": acc.thinking_turns_cc, "total_turns": acc.total_turns_cc,
        },
        "agy": {
            "med_tps": None, "p90_tps": None, "samples": 0, "thinking_tokens_est": 0,
            "thinking_chars": acc.agy_thinking_chars, "peak_ctx": acc.peak_ctx["agy"], "peak_out": acc.peak_out["agy"],
            "max_tool_burst": acc.agy_max_burst, "burst_4plus": acc.agy_burst_4plus,
        },
        "codex": {
            "reasoning_tokens": acc.codex_reasoning_tok,
            "reasoning_pct_of_out": round(acc.codex_reasoning_tok * 100.0 / max(prov_cards["codex"]["output"], 1), 1),
            "peak_ctx": acc.peak_ctx["codex"], "peak_out": acc.peak_out["codex"],
        },
        "by_provider": {},
        "total_reasoning_tokens": sum(acc.reasoning_by_prov.values()),
        "model_speed_rank": speed_rank[:14], "latency_buckets": [], "http_status_dist": [],
    }
    for pk in active_provs:
        ts = sorted(acc.tps_by_prov.get(pk, []))
        med_p = round(pct_sorted(ts, 0.5), 1) if ts else None
        p90_p = round(pct_sorted(ts, 0.9), 1) if ts else None
        reas_p = acc.reasoning_by_prov.get(pk, 0)
        sr_out["by_provider"][pk] = {
            "med_tps": med_p, "p90_tps": p90_p, "samples": len(ts),
            "peak_ctx": acc.peak_ctx[pk], "peak_out": acc.peak_out[pk],
            "reasoning_tokens": reas_p,
            "reasoning_pct_of_out": round(reas_p * 100.0 / max(prov_cards[pk]["output"], 1), 1),
        }
        if pk in ("cc", "agy") and med_p is not None:
            sr_out[pk]["med_tps"] = med_p
            sr_out[pk]["p90_tps"] = p90_p
            sr_out[pk]["samples"] = len(ts)

    return {
        "meta": {
            "schema_version": 2,
            "generated_at_kst": datetime.now(acc.tz).strftime("%Y-%m-%d %H:%M:%S"),
            "year": acc.year, "first_active_date": first_d, "last_active_date": last_d,
            "source_mode": "local_universal",
            "has_hourly_timestamps": acc.has_hourly_timestamps,
            "provider_order": active_provs,
            "provider_meta": provider_meta,
            "cc_archive_available": False,
            "cc_archive_range": "-",
            "cc_pg_range": f"{prov_cards['cc']['first_date'] or '-'} ~ {prov_cards['cc']['last_date'] or '-'}",
            "agy_pg_range": f"{prov_cards['agy']['first_date'] or '-'} ~ {prov_cards['agy']['last_date'] or '-'}",
            "codex_pg_range": f"{prov_cards['codex']['first_date'] or '-'} ~ {prov_cards['codex']['last_date'] or '-'}",
        },
        "summaries": {"full_2026": summary, "pg_only": summary},
        "speed_and_reasoning": sr_out,
        "distributions": {
            "context_depth": ctx_list, "cache_efficiency": list(acc.cache_buckets.values()),
            "session_depth": list(sdepth.values()), "circadian": acc.circadian,
            "monthly_model_evolution": evo_list, "cc_versions": [],
            "weekly_concurrency": weekly_concurrency, "tool_dna": sorted(dna_agg.values(), key=lambda x: x["calls"], reverse=True),
            "radar_3axis": {
                "axes": ["연간 볼륨", "일일 집중도", "캐시 효율", "컨텍스트 깊이", "출력 밀도", "도구 밀도"],
                "series": radar_series,
            },
        },
        "archetype": {
            "badge": f"{acc.year} {'HOMELAB' if has_local_prov else 'AI'} WRAPPED",
            "title": tier_title,
            "subtitle": f"{acc.year}년 {totals['total']/1e9:.2f}B 토큰 · {totals['active_days']}일 활성 · 캐시 적중 {totals['cache_hit_pct']:.1f}%",
            "unlocked_count": sum(1 for a in achievements if a["unlocked"]),
            "total_count": len(achievements), "achievements": achievements,
        },
        "highlights": {
            "concurrency_top5": conc_list[:5], "session_records": sess_records,
            "peak_slot_tokens": pk_slot, "peak_slot_calls": pk_slot,
            "active_hours_pg": {"total_hours": est_hours, "cc_hours": 0, "agy_hours": 0, "codex_hours": 0, "cc_archive_hours": 0},
            "subagents": [], "max_subagent_fanout": 0,
        },
        "daily_series": daily_series, "heatmap_7x24": heatmap_out, "models": models_list,
        "tools": {"canonical_top": canonical_tools[:24], "raw_top": raw_tools[:40], "total_tool_calls": sum(t["calls"] for t in raw_tools)},
        "harness_telemetry": None,
    }


def _dedup_paths(paths: Iterable[Path]) -> List[Path]:
    seen: Set[str] = set()
    out: List[Path] = []
    for p in paths:
        try:
            key = str(p.expanduser().resolve())
        except OSError:
            key = str(p.expanduser())
        if key not in seen:
            seen.add(key)
            out.append(p.expanduser())
    return out


def default_claude_roots(home: Optional[Path] = None, env: Optional[Dict[str, str]] = None) -> List[Path]:
    h = home or Path.home()
    e = env if env is not None else os.environ
    cands: List[Path] = []
    if e.get("CLAUDE_CONFIG_DIR"):
        cands.append(Path(e["CLAUDE_CONFIG_DIR"]))
    cands.append(h / ".claude")
    return _dedup_paths(cands)


def default_agy_root(home: Optional[Path] = None, env: Optional[Dict[str, str]] = None) -> Path:
    h = home or Path.home()
    e = env if env is not None else os.environ
    if e.get("AGY_HOME"):
        return Path(e["AGY_HOME"]).expanduser()
    return h / ".gemini" / "antigravity-cli"


def default_codex_roots(home: Optional[Path] = None, env: Optional[Dict[str, str]] = None) -> List[Path]:
    h = home or Path.home()
    e = env if env is not None else os.environ
    cands: List[Path] = []
    if e.get("CODEX_HOME"):
        cands.append(Path(e["CODEX_HOME"]))
    cands.append(h / ".codex")
    return _dedup_paths(cands)


def default_opencode_roots(home: Optional[Path] = None, env: Optional[Dict[str, str]] = None) -> List[Path]:
    h = home or Path.home()
    e = env if env is not None else os.environ
    out: List[Path] = []
    if e.get("OPENCODE_DATA"):
        out.append(Path(e["OPENCODE_DATA"]).expanduser())
    xdg = Path(e.get("XDG_DATA_HOME") or (h / ".local" / "share")).expanduser()
    out.append(xdg / "opencode")
    return _dedup_paths(out)


def default_cline_roots(home: Optional[Path] = None, env: Optional[Dict[str, str]] = None) -> List[Path]:
    h = home or Path.home()
    e = env if env is not None else os.environ
    bases = [
        h / ".config" / "Code" / "User" / "globalStorage",
        h / ".config" / "Cursor" / "User" / "globalStorage",
        h / "Library" / "Application Support" / "Code" / "User" / "globalStorage",
        h / "Library" / "Application Support" / "Cursor" / "User" / "globalStorage",
    ]
    if e.get("APPDATA"):
        bases.append(Path(e["APPDATA"]) / "Code" / "User" / "globalStorage")
        bases.append(Path(e["APPDATA"]) / "Cursor" / "User" / "globalStorage")
    exts = ("saoudrizwan.claude-dev", "rooveterinaryinc.roo-cline")
    return _dedup_paths(b / ext for b in bases for ext in exts if (b / ext).is_dir())


def default_lmstudio_roots(home: Optional[Path] = None) -> List[Path]:
    h = home or Path.home()
    cands = [h / ".lmstudio" / "conversations", h / ".cache" / "lm-studio" / "conversations"]
    return _dedup_paths(c for c in cands if c.is_dir())


def default_openwebui_candidates(home: Optional[Path] = None) -> List[Path]:
    h = home or Path.home()
    cands = [
        h / "open-webui" / "data" / "webui.db",
        h / ".open-webui" / "webui.db",
        h / "open-webui" / "webui.db",
        h / ".local" / "share" / "open-webui" / "webui.db",
    ]
    return _dedup_paths(c for c in cands if c.is_file())


def discover_downloads_candidates(downloads_dir: Optional[Path] = None) -> List[Dict[str, str]]:
    """Shallow, filename-only RO scan of ~/Downloads (maxdepth=1, capped at 500 entries)."""
    d = downloads_dir if downloads_dir is not None else (Path.home() / "Downloads")
    if not d.is_dir():
        return []
    found: List[Dict[str, str]] = []
    try:
        entries = list(d.iterdir())[:500]
    except OSError:
        return []
    for entry in sorted(entries, key=lambda p: p.name.lower()):
        if not entry.is_file():
            continue
        nl = entry.name.lower()
        flag: Optional[str] = None
        src_id: Optional[str] = None
        if "openrouter" in nl and nl.endswith(".csv"):
            flag, src_id = "--openrouter-csv", "openrouter"
        elif "deepseek" in nl and (nl.endswith(".csv") or nl.endswith(".zip")):
            flag, src_id = "--deepseek-csv", "deepseek"
        elif "litellm" in nl and "spend" in nl and (nl.endswith(".csv") or nl.endswith(".jsonl")):
            flag, src_id = "--litellm-csv", "litellm"
        elif ("openwebui" in nl or "open-webui" in nl or nl == "webui.db") and (nl.endswith(".db") or nl.endswith(".json")):
            flag, src_id = "--openwebui-db", "openwebui"
        if flag and src_id:
            found.append({"source": src_id, "flag": flag, "path": str(entry), "filename": entry.name})
    return found


def _quick_count_files(roots: Sequence[Path], rel_sub: str, pattern: str, limit: int = 50) -> Tuple[int, List[str]]:
    count = 0
    matched_roots: List[str] = []
    for r in roots:
        target = (r / rel_sub) if rel_sub else r
        if not target.exists():
            continue
        hit_here = False
        if target.is_file():
            count += 1
            hit_here = True
        else:
            try:
                for p in target.rglob(pattern):
                    if p.is_file():
                        count += 1
                        hit_here = True
                        if count >= limit:
                            break
            except OSError:
                continue
        if hit_here:
            matched_roots.append(str(r))
        if count >= limit:
            break
    return count, matched_roots


def detect_playwright_status(home: Optional[Path] = None, env: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    """Fast zero-launch check for Playwright package and cached Chromium binary."""
    installed = importlib.util.find_spec("playwright") is not None
    chromium_cached = False
    if installed:
        h = home or Path.home()
        e = env if env is not None else os.environ
        cache_dirs = []
        if e.get("PLAYWRIGHT_BROWSERS_PATH"):
            cache_dirs.append(Path(e["PLAYWRIGHT_BROWSERS_PATH"]).expanduser())
        cache_dirs.extend([
            h / ".cache" / "ms-playwright",
            h / "Library" / "Caches" / "ms-playwright",
        ])
        if e.get("LOCALAPPDATA"):
            cache_dirs.append(Path(e["LOCALAPPDATA"]) / "ms-playwright")
        for cd in cache_dirs:
            if cd.is_dir():
                try:
                    if any(p.name.startswith("chromium") for p in cd.iterdir()):
                        chromium_cached = True
                        break
                except OSError:
                    pass
    return {"installed": installed, "chromium_cached": chromium_cached, "ready": bool(installed and chromium_cached)}


def discover_environment(
    home_dir: Optional[Path] = None,
    downloads_dir: Optional[Path] = None,
    env: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """Fast (<0.3s) strictly read-only environment discovery for LLM agents and users."""
    h = (home_dir or Path.home()).expanduser()
    e = env if env is not None else os.environ
    dl = downloads_dir if downloads_dir is not None else (h / "Downloads")

    cc_roots = default_claude_roots(h, e)
    agy_root = default_agy_root(h, e)
    cdx_roots = default_codex_roots(h, e)
    oc_roots = default_opencode_roots(h, e)
    cline_roots = default_cline_roots(h, e)
    lms_roots = default_lmstudio_roots(h)
    owui_files = default_openwebui_candidates(h)

    cc_cnt, cc_hit = _quick_count_files(cc_roots, "projects", "*.jsonl")
    agy_cnt, agy_hit = _quick_count_files([agy_root], "brain", "transcript*.jsonl")
    cdx_cnt, cdx_hit = _quick_count_files(cdx_roots, "sessions", "rollout-*.jsonl")

    oc_cnt = 0
    oc_hit: List[str] = []
    for r in oc_roots:
        if (r / "opencode.db").is_file():
            oc_cnt += 1
            oc_hit.append(str(r / "opencode.db"))
        elif r.is_dir():
            c2, _ = _quick_count_files([r], "", "*.json", limit=20)
            if c2:
                oc_cnt += c2
                oc_hit.append(str(r))

    cline_cnt, cline_hit = _quick_count_files(cline_roots, "tasks", "ui_messages.json")
    lms_cnt, lms_hit = _quick_count_files(lms_roots, "", "*.json")

    auto_sources = [
        {"id": "cc",       "name": "Claude Code", "kind": "subscription", "found": cc_cnt > 0,    "sample_files": cc_cnt,    "paths": cc_hit},
        {"id": "agy",      "name": "Antigravity", "kind": "subscription", "found": agy_cnt > 0,   "sample_files": agy_cnt,   "paths": agy_hit},
        {"id": "codex",    "name": "Codex CLI",   "kind": "subscription", "found": cdx_cnt > 0,   "sample_files": cdx_cnt,   "paths": cdx_hit},
        {"id": "opencode", "name": "OpenCode",    "kind": "agent",        "found": oc_cnt > 0,    "sample_files": oc_cnt,    "paths": oc_hit},
        {"id": "cline",    "name": "Cline / Roo", "kind": "agent",        "found": cline_cnt > 0, "sample_files": cline_cnt, "paths": cline_hit},
        {"id": "lmstudio", "name": "LM Studio",   "kind": "local",        "found": lms_cnt > 0,   "sample_files": lms_cnt,   "paths": lms_hit},
    ]

    optional_candidates: List[Dict[str, str]] = [
        {"source": "openwebui", "flag": "--openwebui-db", "path": str(p), "filename": p.name}
        for p in owui_files
    ]
    seen_opt = {c["path"] for c in optional_candidates}
    for cand in discover_downloads_candidates(dl):
        if cand["path"] not in seen_opt:
            optional_candidates.append(cand)
            seen_opt.add(cand["path"])

    detected_ids = [s["id"] for s in auto_sources if s["found"]]
    has_any_auto = len(detected_ids) > 0
    has_local = any(s["found"] and s["kind"] in ("local", "agent") for s in auto_sources) or any(
        c["source"] == "openwebui" for c in optional_candidates
    )
    sub_only = has_any_auto and all(s["kind"] == "subscription" for s in auto_sources if s["found"]) and not optional_candidates
    rec_card_preset = "homelab" if (has_local and not sub_only) else "community"

    cmd_parts = ["python3", "run_wrapped.py", "--json"]
    if optional_candidates:
        cmd_parts.insert(2, "--include-detected-downloads")

    pw = detect_playwright_status(h, e)
    return {
        "schema": "ai-wrapped-discover/v1",
        "platform": platform.system(),
        "python_version": platform.python_version(),
        "playwright": pw,
        "auto_sources": auto_sources,
        "detected_source_ids": detected_ids,
        "optional_candidates": optional_candidates,
        "has_any_auto_source": has_any_auto,
        "has_any_source": has_any_auto or len(optional_candidates) > 0,
        "has_local_source": has_local,
        "recommended_card_preset": rec_card_preset,
        "recommended_command": " ".join(cmd_parts),
    }


def add_collector_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--year", type=int, default=2026)
    parser.add_argument("--tz-offset", type=float, default=DEFAULT_TZ_OFFSET_HOURS, help="Timezone offset hours from UTC (default +9 KST)")
    # Subscription CLIs
    parser.add_argument("--claude-dir", action="append", default=[], help="Claude Code config dir (default: ~/.claude)")
    parser.add_argument("--agy-dir", type=Path, default=None, help="Antigravity data dir (default: ~/.gemini/antigravity-cli)")
    parser.add_argument("--codex-dir", action="append", default=[], help="Codex home dir (default: ~/.codex)")
    # Local / Homelab Agents & Frontends
    parser.add_argument("--opencode-dir", action="append", default=[], help="OpenCode data dir, opencode.db, or session export JSON")
    parser.add_argument("--opencode-split-provider", action="store_true", help="Split OpenCode records by providerID (local/openrouter/deepseek/etc.)")
    parser.add_argument("--cline-dir", action="append", default=[], help="Cline or Roo Code globalStorage dir (contains tasks/)")
    parser.add_argument("--lmstudio-dir", action="append", default=[], help="LM Studio conversations dir (default: ~/.lmstudio/conversations)")
    parser.add_argument("--openwebui-db", action="append", default=[], help="Open WebUI webui.db SQLite file or exported chats JSON")
    # API CSV/ZIP & Custom Proxy Logs
    parser.add_argument("--openrouter-csv", action="append", default=[], help="OpenRouter Activity or Logs CSV file")
    parser.add_argument("--deepseek-csv", action="append", default=[], help="DeepSeek Platform usage CSV or ZIP file")
    parser.add_argument("--litellm-csv", action="append", default=[], help="LiteLLM_SpendLogs CSV or JSONL file")
    parser.add_argument("--litellm-split-local", action="store_true", help="Split LiteLLM logs by custom_llm_provider (local/deepseek/openrouter/etc.)")
    parser.add_argument("--custom-jsonl", action="append", default=[], help="Custom local proxy / llama-server / vLLM JSONL log")
    parser.add_argument("--no-auto-detect", action="store_true", help="Only scan paths explicitly passed via flags")


def collect_from_args(args: argparse.Namespace) -> Tuple[Dict[str, Any], Dict[str, int]]:
    tz = timezone(timedelta(hours=args.tz_offset))
    acc = Accumulator(args.year, tz)

    auto = not args.no_auto_detect
    cc_roots = [Path(p).expanduser() for p in args.claude_dir] if args.claude_dir else (default_claude_roots() if auto else [])
    if args.agy_dir is not None:
        agy_root = args.agy_dir.expanduser()
    elif auto:
        agy_root = default_agy_root()
    else:
        agy_root = Path("/nonexistent")
    cdx_roots = [Path(p).expanduser() for p in args.codex_dir] if args.codex_dir else (default_codex_roots() if auto else [])
    oc_roots = [Path(p).expanduser() for p in args.opencode_dir] if args.opencode_dir else (default_opencode_roots() if auto else [])
    cline_roots = [Path(p).expanduser() for p in args.cline_dir] if args.cline_dir else (default_cline_roots() if auto else [])
    lms_roots = [Path(p).expanduser() for p in args.lmstudio_dir] if args.lmstudio_dir else (default_lmstudio_roots() if auto else [])
    owui_paths = [Path(p).expanduser() for p in args.openwebui_db]
    or_paths = [Path(p).expanduser() for p in args.openrouter_csv]
    ds_paths = [Path(p).expanduser() for p in args.deepseek_csv]
    ll_paths = [Path(p).expanduser() for p in args.litellm_csv]
    cu_paths = [Path(p).expanduser() for p in args.custom_jsonl]

    counts = {
        "CC": scan_claude_code(cc_roots, acc),
        "AGY": scan_antigravity(agy_root, acc),
        "Codex": scan_codex(cdx_roots, acc),
        "OpenCode": scan_opencode(oc_roots, acc, split_provider=args.opencode_split_provider),
        "Cline/Roo": scan_cline_roo(cline_roots, acc),
        "LMStudio": scan_lmstudio(lms_roots, acc),
        "OpenWebUI": scan_openwebui(owui_paths, acc),
        "OpenRouter": scan_openrouter_csv(or_paths, acc),
        "DeepSeek": scan_deepseek_csv(ds_paths, acc),
        "LiteLLM": scan_litellm_logs(ll_paths, acc, split_local=args.litellm_split_local),
        "Custom": scan_custom_jsonl(cu_paths, acc),
    }
    return build_payload(acc), counts


def main() -> None:
    parser = argparse.ArgumentParser(description="Zero-dependency Universal & Homelab 2026 AI usage collector (RO).")
    add_collector_args(parser)
    parser.add_argument("--discover", action="store_true", help="Fast RO discovery of available local logs/DBs/Downloads (writes nothing)")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON summary to stdout")
    parser.add_argument("-o", "--out", type=Path, default=Path("data/stats_2026.json"))
    args = parser.parse_args()

    if args.discover:
        info = discover_environment()
        if args.json:
            print(json.dumps(info, ensure_ascii=False, indent=2))
        else:
            print(f"[AI Wrapped 2026 Discovery] OS={info['platform']} | Python={info['python_version']} | Playwright={'READY' if info['playwright']['ready'] else ('INSTALLED' if info['playwright']['installed'] else 'NOT INSTALLED')}")
            for s in info["auto_sources"]:
                mark = "FOUND" if s["found"] else "  -  "
                cnt = f"({s['sample_files']}+ files)" if s["sample_files"] >= 50 else (f"({s['sample_files']} files)" if s["sample_files"] else "")
                print(f"  [{mark}] {s['name']:14s} {cnt}")
            if info["optional_candidates"]:
                print("Optional candidates (Open WebUI / Downloads):")
                for c in info["optional_candidates"]:
                    print(f"  {c['flag']} {c['path']}")
            print(f"Recommended preset: {info['recommended_card_preset']}")
            print(f"Recommended command: {info['recommended_command']}")
        return

    try:
        payload, counts = collect_from_args(args)
    except NoUsageDataError as exc:
        if args.json:
            print(json.dumps({"status": "no_data", "message": str(exc)}, ensure_ascii=False, indent=2))
        else:
            print(str(exc), file=sys.stderr)
        sys.exit(3)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    t = payload["summaries"]["full_2026"]["totals"]
    provs_str = " · ".join(payload["meta"]["provider_order"])
    if args.json:
        print(json.dumps({
            "status": "ok" if t["calls"] > 0 else "no_data",
            "out": str(args.out),
            "counts": counts,
            "total_tokens": t["total"],
            "calls": t["calls"],
            "active_days": t["active_days"],
            "providers": payload["meta"]["provider_order"],
        }, ensure_ascii=False, indent=2))
    else:
        found_str = ", ".join(f"{k}: {v}" for k, v in counts.items() if v > 0 or k in ("CC", "AGY", "Codex"))
        print(f"Scanned sources -> {found_str}")
        print(f"Wrote {args.out} ({t['total']/1e9:.2f}B tokens | {t['calls']:,} calls | {t['active_days']} active days | providers: {provs_str})")


if __name__ == "__main__":
    main()
