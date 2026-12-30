#!/usr/bin/env python3
"""Generate a 100% synthetic, privacy-clean demo_stats.json using collect_local.Accumulator.

Zero real user data: every date, token count, model share, tool call, and session
is procedurally synthesized with a fixed RNG seed so all charts are mathematically
self-consistent while demonstrating Graceful Degradation (local JSONL mode).
"""
from __future__ import annotations

import json
import random
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from collect_local import Accumulator, build_payload  # noqa: E402


def generate_demo(out_path: Path) -> None:
    rng = random.Random(20261231)
    tz = timezone(timedelta(hours=9))
    acc = Accumulator(year=2026, tz=tz)

    start_d = date(2026, 1, 12)
    end_d = date(2026, 12, 28)

    cc_models_by_q = {
        1: [("claude-opus-4-6", 0.72), ("claude-haiku-4-5-20251001", 0.28)],
        2: [("claude-opus-4-7", 0.58), ("claude-sonnet-4-6", 0.30), ("claude-opus-4-6", 0.12)],
        3: [("claude-opus-4-8", 0.55), ("claude-sonnet-5", 0.35), ("claude-haiku-4-5-20251001", 0.10)],
        4: [("claude-opus-5-5", 0.65), ("claude-sonnet-5-5", 0.25), ("claude-haiku-5-5", 0.10)],
    }
    agy_models = [("gemini-4-neon-xhigh", 0.78), ("gemini-4-carbon-high", 0.16), ("gemini-4-hydrogen-high", 0.06)]
    cdx_models = [("gpt-6.3-astra", 0.74), ("gpt-5.4", 0.26)]

    cc_tools = [("Bash", 0.36), ("Read", 0.24), ("Edit", 0.16), ("Grep", 0.09), ("Write", 0.05), ("WebSearch", 0.04), ("Agent", 0.03), ("TodoWrite", 0.03)]
    agy_tools = [("run_command", 0.32), ("read_file", 0.30), ("edit_file", 0.12), ("write_file", 0.07), ("search_web", 0.07), ("invoke_subagent", 0.06), ("update_steps", 0.04), ("send_message", 0.02)]
    cdx_tools = [("exec", 0.56), ("apply_patch", 0.28), ("wait", 0.10), ("mcp__docs_lookup", 0.06)]

    def pick_weighted(choices):
        r = rng.random()
        s = 0.0
        for item, w in choices:
            s += w
            if r <= s:
                return item
        return choices[-1][0]

    # Active hour weights (weekday daytime/evening focus, weekend evening focus)
    wd_hours = [1, 1, 0.4, 0.2, 0.2, 0.3, 0.8, 1.5, 3, 6, 9, 10, 7, 10, 12, 13, 12, 9, 7, 6, 7, 6, 4, 2]
    we_hours = [3, 2, 1, 0.5, 0.3, 0.3, 0.5, 1, 1.5, 3, 5, 6, 6, 7, 8, 9, 9, 10, 11, 12, 12, 10, 7, 5]

    sess_seq = 0
    cur = start_d
    while cur <= end_d:
        month = cur.month
        dow = cur.weekday()
        # Keep a realistic ~26-day streak in autumn + organic active rate (~68%)
        in_streak = date(2026, 10, 18) <= cur <= date(2026, 11, 24)
        base_prob = 0.78 if dow < 5 else 0.46
        if month >= 10:
            base_prob = min(0.92, base_prob + 0.15)
        if not in_streak and rng.random() > base_prob:
            cur += timedelta(days=1)
            continue

        # Seasonal growth factor: gentle Q1-Q3, strong Q4 multi-agent ramp
        q = (month - 1) // 3 + 1
        scale = {1: 0.55, 2: 0.85, 3: 1.05, 4: 2.35}[q]
        if month == 12:
            scale = 3.1
        # Occasional sprint day
        sprint = 2.2 if rng.random() < 0.08 else 1.0

        # Active providers evolve across the year
        day_provs = []
        if month <= 11 or rng.random() < 0.75:
            day_provs.append("cc")
        if month >= 7:
            day_provs.append("agy")
        if month >= 10:
            day_provs.append("codex")

        h_weights = wd_hours if dow < 5 else we_hours
        n_sessions = max(1, int(round(rng.uniform(1.2, 3.8) * scale * (1.2 if sprint > 1 else 1.0))))
        if month == 12 and sprint > 1:
            n_sessions = min(14, n_sessions + 4)

        # Concentrate some sessions in overlapping 5m slots for realistic multi-agent concurrency
        peak_hour = rng.choices(range(24), weights=h_weights, k=1)[0]

        for si in range(n_sessions):
            sess_seq += 1
            prov = rng.choice(day_provs)
            sid = f"demo-{prov}-{sess_seq:05d}"
            start_h = peak_hour if (si < 6 and month >= 11) else rng.choices(range(24), weights=h_weights, k=1)[0]
            start_m = rng.randint(0, 54)
            dt = datetime(cur.year, cur.month, cur.day, start_h, start_m, rng.randint(0, 59), tzinfo=tz)

            # Heavy-tailed session length
            roll = rng.random()
            if roll < 0.30:
                turns = rng.randint(2, 6)
            elif roll < 0.68:
                turns = rng.randint(10, 35)
            elif roll < 0.90:
                turns = rng.randint(40, 120)
            else:
                turns = rng.randint(160, 420)

            model = (
                pick_weighted(cc_models_by_q[q]) if prov == "cc"
                else (pick_weighted(agy_models) if prov == "agy" else pick_weighted(cdx_models))
            )
            ctx_len = rng.randint(14_000, 55_000)

            for ti in range(turns):
                step_sec = rng.randint(18, 95)
                dt = dt + timedelta(seconds=step_sec)
                if dt.year != 2026:
                    break

                ctx_len = min(480_000 if prov != "cc" else 680_000, ctx_len + rng.randint(1_200, 6_500))
                if ctx_len > 360_000 and rng.random() < 0.14:
                    ctx_len = rng.randint(55_000, 110_000)  # compaction reset

                if ti == 0 or rng.random() < 0.06:
                    cr = 0
                    cw = int(ctx_len * 0.72) if prov == "cc" else 0
                    u_in = max(500, ctx_len - cw)
                else:
                    hit_rate = rng.uniform(0.93, 0.996) if prov != "agy" else rng.uniform(0.89, 0.985)
                    cr = int(ctx_len * hit_rate)
                    rem = max(300, ctx_len - cr)
                    cw = int(rem * 0.55) if prov == "cc" else 0
                    u_in = max(200, rem - cw)

                out = int(rng.uniform(450, 2_800) * (1.8 if prov == "agy" else (0.75 if prov == "codex" else 1.0)))
                acc.add_call(prov, sid, dt, model, u_in, cw, cr, out)

                if prov == "cc":
                    acc.total_turns_cc += 1
                    if rng.random() < 0.54:
                        acc.thinking_turns_cc += 1
                    for _ in range(rng.randint(1, 2)):
                        acc.add_tool("cc", pick_weighted(cc_tools))
                elif prov == "agy":
                    if rng.random() < 0.65:
                        acc.agy_thinking_chars += rng.randint(600, 3_400)
                    burst = rng.choices([1, 2, 3, 5, 8], weights=[0.42, 0.28, 0.16, 0.10, 0.04], k=1)[0]
                    acc.agy_max_burst = max(acc.agy_max_burst, burst)
                    if burst >= 4:
                        acc.agy_burst_4plus += 1
                    for _ in range(burst):
                        acc.add_tool("agy", pick_weighted(agy_tools))
                else:
                    acc.codex_reasoning_tok += int(out * rng.uniform(0.10, 0.28))
                    if rng.random() < 0.85:
                        acc.add_tool("codex", pick_weighted(cdx_tools))

        cur += timedelta(days=1)

    payload = build_payload(acc)
    payload["meta"]["generated_at_kst"] = "2026-12-30 12:00:00 KST (Synthetic Demo)"
    payload["meta"]["source_mode"] = "synthetic_demo"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    t = payload["summaries"]["full_2026"]["totals"]
    p = payload["summaries"]["full_2026"]["providers"]
    print(
        f"Generated synthetic demo -> {out_path} ({out_path.stat().st_size:,} B) | "
        f"Total {t['total']/1e9:.2f}B | CC {p['cc']['share_pct']}% · AGY {p['agy']['share_pct']}% · Codex {p['codex']['share_pct']}% | "
        f"{t['active_days']} active days | {t['calls']:,} calls"
    )


if __name__ == "__main__":
    generate_demo(ROOT / "examples" / "demo_stats.json")
