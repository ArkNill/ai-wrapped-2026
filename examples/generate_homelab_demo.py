#!/usr/bin/env python3
"""Generate a 100% synthetic Homelab & Multi-Backend demo_homelab_stats.json.

Demonstrates:
  - OpenCode (Local Qwen3.5 / GLM agentic coding with tools)
  - LM Studio (Local GPU chat with real tok/s throughput metrics)
  - OpenRouter (Pay-as-you-go API gateway with actual_usd)
  - DeepSeek API (Reasoning & cache-hit tracking with actual_usd)
Zero real user data; fixed RNG seed for deterministic reproducibility.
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


def generate_homelab_demo(out_path: Path) -> None:
    rng = random.Random(20260777)
    tz = timezone(timedelta(hours=9))
    acc = Accumulator(year=2026, tz=tz)

    start_d = date(2026, 2, 1)
    end_d = date(2026, 12, 30)

    oc_models = [("ollama/qwen3.5-35b-a3b", 0.56), ("llamacpp/glm-4.7-flash-q4km", 0.28), ("ollama/devstral-24b", 0.16)]
    lms_models = [("qwen3.5-27b-q4_k_m.gguf", 0.52, 68.0), ("gemma-3-27b-q4_k_m.gguf", 0.28, 79.0), ("llama-4-scout-q4_k_m.gguf", 0.20, 54.0)]
    or_models = [("anthropic/claude-sonnet-4.6", 0.45), ("google/gemini-2.5-pro", 0.35), ("qwen/qwen3-235b-a22b", 0.20)]
    ds_models = [("deepseek-reasoner", 0.58), ("deepseek-chat", 0.42)]

    oc_tools = [("bash", 0.34), ("read", 0.26), ("edit", 0.18), ("grep", 0.11), ("write", 0.06), ("task", 0.03), ("webfetch", 0.02)]

    def pick_w(choices):
        r = rng.random()
        s = 0.0
        for row in choices:
            s += row[1]
            if r <= s:
                return row
        return choices[-1]

    wd_hours = [2, 1, 0.5, 0.3, 0.2, 0.4, 0.8, 1.5, 3, 6, 8, 9, 6, 9, 11, 12, 11, 8, 9, 11, 13, 12, 8, 5]
    we_hours = [4, 3, 1.5, 0.8, 0.4, 0.4, 0.6, 1, 2, 4, 6, 7, 7, 8, 10, 11, 11, 10, 11, 12, 12, 10, 8, 6]

    sess_seq = 0
    cur = start_d
    while cur <= end_d:
        m = cur.month
        dow = cur.weekday()
        in_streak = date(2026, 11, 1) <= cur <= date(2026, 11, 28)
        if not in_streak and rng.random() > (0.72 if dow < 5 else 0.58):
            cur += timedelta(days=1)
            continue

        q = (m - 1) // 3 + 1
        scale = {1: 0.6, 2: 0.9, 3: 1.2, 4: 2.1}[q]
        day_provs = ["lmstudio", "deepseek"]
        if m >= 4:
            day_provs.append("opencode")
        if m >= 6:
            day_provs.append("openrouter")

        hw = wd_hours if dow < 5 else we_hours
        n_sess = max(1, int(round(rng.uniform(1.5, 4.0) * scale)))
        peak_h = rng.choices(range(24), weights=hw, k=1)[0]

        for si in range(n_sess):
            sess_seq += 1
            prov = rng.choice(day_provs)
            sid = f"hl-{prov}-{sess_seq:05d}"
            sh = peak_h if (si < 4 and m >= 10) else rng.choices(range(24), weights=hw, k=1)[0]
            dt = datetime(cur.year, cur.month, cur.day, sh, rng.randint(0, 54), rng.randint(0, 59), tzinfo=tz)
            turns = rng.randint(4, 28) if prov != "opencode" else rng.randint(8, 65)
            ctx = rng.randint(6_000, 28_000)

            for ti in range(turns):
                dt = dt + timedelta(seconds=rng.randint(15, 75))
                if dt.year != 2026:
                    break
                ctx = min(180_000, ctx + rng.randint(800, 3_500))
                if prov == "opencode":
                    mdl = pick_w(oc_models)[0]
                    cr = int(ctx * rng.uniform(0.78, 0.95)) if ti > 0 else 0
                    u_in = max(300, ctx - cr)
                    out = rng.randint(350, 1_800)
                    tps = rng.uniform(48.0, 92.0)
                    acc.add_call("opencode", sid, dt, mdl, u_in, 0, cr, out, tps=tps, actual_cost_usd=0.0)
                    for _ in range(rng.randint(1, 2)):
                        acc.add_tool("opencode", pick_w(oc_tools)[0])
                elif prov == "lmstudio":
                    row = pick_w(lms_models)
                    mdl, base_tps = row[0], row[2]
                    cr = int(ctx * rng.uniform(0.60, 0.88)) if ti > 0 else 0
                    u_in = max(250, ctx - cr)
                    out = rng.randint(300, 1_400)
                    tps = max(18.0, rng.gauss(base_tps, base_tps * 0.14))
                    acc.add_call("lmstudio", sid, dt, mdl, u_in, 0, cr, out, tps=tps, actual_cost_usd=0.0)
                elif prov == "openrouter":
                    mdl = pick_w(or_models)[0]
                    cr = int(ctx * rng.uniform(0.65, 0.90)) if ti > 0 else 0
                    u_in = max(400, ctx - cr)
                    out = rng.randint(400, 1_900)
                    cost = (u_in * 1.2 + cr * 0.12 + out * 5.0) / 1e6
                    acc.add_call("openrouter", sid, dt, mdl, u_in, 0, cr, out, actual_cost_usd=cost)
                else:
                    mdl = pick_w(ds_models)[0]
                    cr = int(ctx * rng.uniform(0.75, 0.94)) if ti > 0 else 0
                    u_in = max(300, ctx - cr)
                    out = rng.randint(500, 2_400)
                    reas = int(out * rng.uniform(0.35, 0.65)) if "reasoner" in mdl else 0
                    cost = (u_in * 0.40 + cr * 0.10 + out * 1.60) / 1e6
                    acc.add_call("deepseek", sid, dt, mdl, u_in, 0, cr, out, actual_cost_usd=cost, reasoning_tokens=reas)

        cur += timedelta(days=1)

    payload = build_payload(acc)
    payload["meta"]["generated_at_kst"] = "2026-12-31 15:00:00 KST (Synthetic Homelab Demo)"
    payload["meta"]["source_mode"] = "synthetic_homelab_demo"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    t = payload["summaries"]["full_2026"]["totals"]
    provs = " · ".join(f"{k} {payload['summaries']['full_2026']['providers'][k]['share_pct']}%" for k in payload["meta"]["provider_order"])
    print(f"Generated homelab demo -> {out_path} ({out_path.stat().st_size:,} B) | Total {t['total']/1e9:.2f}B | {provs} | actual ${t['actual_usd']:.2f}")


if __name__ == "__main__":
    generate_homelab_demo(ROOT / "examples" / "demo_homelab_stats.json")
