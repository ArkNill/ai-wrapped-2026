#!/usr/bin/env python3
"""Generate v3.3 Universal, Homelab & Card Export Studio 2026 AI Wrapped Dashboard (HTML).

Supports:
  - Subscription CLIs (Claude Code · Antigravity · OpenAI Codex CLI)
  - Local / Homelab setups (OpenCode · Cline/Roo · LM Studio · Open WebUI · Local LLM proxies)
  - API Gateways & Exports (OpenRouter · DeepSeek API · LiteLLM)
  - Built-in Zero-Dependency Card Export Studio (card picker, auto/manual layout & sort,
    community/mobile 900px reflow, single/merged/auto-split high-DPI PNG & WebP export)
  - 100% backward compatible with v1 stats_2026.json and full llm-relay PG stats
  - Automatic Graceful Degradation hides unavailable optional sections cleanly

Usage:
    python3 build_dashboard.py
    python3 build_dashboard.py --input data/stats_2026.json --out dashboard.html
"""
from __future__ import annotations

import argparse
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DATA = BASE_DIR / "data" / "stats_2026.json"
DEFAULT_HTML = BASE_DIR / "dashboard.html"

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>2026 AI Wrapped — Universal &amp; Homelab Usage Dashboard</title>
<style>
  :root {
    --bg: #0a0e17;
    --bg-elev: #111623;
    --bg-card: #131926;
    --border: rgba(255, 255, 255, 0.075);
    --border-strong: rgba(255, 255, 255, 0.14);
    --text: #f1f5fb;
    --text-2: #9aa7bd;
    --text-3: #6b7890;

    --gold: #f5b942;
    --pink: #eb6aa8;
    --mint: #4cd48c;
    --sky: #58a6ff;
    --indigo: #8b7cf6;
    --lime: #9ce04b;
    --cyan: #56c4f5;
    --orange: #f0883e;
    --red: #f46868;

    --cc: #f0883e;
    --agy: #58a6ff;
    --codex: #4cd48c;

    --radius-lg: 18px;
    --radius-md: 14px;
  }

  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    background: var(--bg); color: var(--text);
    font-family: 'Inter', 'Noto Sans CJK KR', 'Noto Sans KR', -apple-system, BlinkMacSystemFont, sans-serif;
    -webkit-font-smoothing: antialiased; line-height: 1.45;
    word-break: keep-all; overflow-wrap: break-word;
  }
  .num { font-variant-numeric: tabular-nums; letter-spacing: -0.025em; }
  .mono { font-family: 'JetBrains Mono', 'Noto Sans Mono CJK KR', ui-monospace, monospace; font-variant-numeric: tabular-nums; }
  .hidden { display: none !important; }

  .page { max-width: 1440px; margin: 0 auto; padding: 20px 24px 44px; }
  body.screenshot-mode .page { padding: 18px 20px 24px; }
  body.screenshot-mode .no-screenshot { display: none !important; }
  body.hide-api-est .api-est-only { display: none !important; }

  /* Control bar */
  .control-bar {
    display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
    gap: 10px 14px; background: rgba(19, 25, 38, 0.94); border: 1px solid var(--border-strong);
    border-radius: var(--radius-md); padding: 10px 14px; margin-bottom: 18px;
    position: sticky; top: 10px; z-index: 50; backdrop-filter: blur(12px);
  }
  .ctrl-group { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
  .ctrl-label { font-size: 11px; font-weight: 700; color: var(--text-3); text-transform: uppercase; letter-spacing: 0.06em; margin-right: 3px; }
  .seg-btn {
    background: rgba(255, 255, 255, 0.04); border: 1px solid var(--border); color: var(--text-2);
    font-size: 12px; font-weight: 700; padding: 5px 11px; border-radius: 8px; cursor: pointer;
    transition: all 0.14s ease; font-family: inherit;
  }
  .seg-btn:hover { color: var(--text); border-color: var(--border-strong); }
  .seg-btn.active { background: rgba(88, 166, 255, 0.2); border-color: rgba(88, 166, 255, 0.55); color: #fff; }

  .capture-block { background: var(--bg); padding: 14px 12px; border-radius: 20px; margin-bottom: 18px; }
  .sec-bar { display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; padding: 0 4px; gap: 10px; flex-wrap: wrap; }
  .sec-title { display: flex; align-items: center; gap: 9px; font-size: 16px; font-weight: 800; letter-spacing: -0.02em; color: var(--text); }
  .sec-badge {
    font-size: 11px; font-weight: 700; padding: 3px 9px; border-radius: 999px;
    background: rgba(255, 255, 255, 0.06); color: var(--text-2); border: 1px solid var(--border); white-space: nowrap;
  }

  /* 0. ONE-SHOT SUMMARY POSTER */
  .poster-card {
    position: relative; overflow: hidden; border-radius: 22px; padding: 26px 30px 24px;
    background: radial-gradient(circle at 86% 12%, rgba(139, 124, 246, 0.28), transparent 44%),
                radial-gradient(circle at 12% 88%, rgba(240, 136, 62, 0.22), transparent 46%),
                radial-gradient(circle at 50% 50%, rgba(76, 212, 140, 0.08), transparent 55%),
                linear-gradient(135deg, #101625 0%, #0b101b 100%);
    border: 1px solid rgba(255, 255, 255, 0.14);
    box-shadow: 0 20px 50px rgba(0, 0, 0, 0.55);
  }
  .poster-card::before {
    content: ""; position: absolute; top: 0; left: 0; right: 0; height: 3.5px;
    background: linear-gradient(90deg, #f0883e 0%, #eb6aa8 35%, #8b7cf6 68%, #4cd48c 100%);
  }
  .poster-top { display: flex; justify-content: space-between; align-items: flex-start; gap: 24px; margin-bottom: 18px; }
  .poster-kicker { font-size: 12px; font-weight: 800; letter-spacing: 0.12em; text-transform: uppercase; color: var(--gold); margin-bottom: 4px; }
  .poster-big { font-size: 62px; font-weight: 900; line-height: 0.98; letter-spacing: -0.04em; background: linear-gradient(95deg, #ffffff 0%, #ffe3b0 48%, #a6d5ff 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
  .poster-arch { text-align: right; max-width: 470px; }
  .poster-tier { display: inline-block; font-size: 11px; font-weight: 900; letter-spacing: 0.08em; padding: 4px 10px; border-radius: 999px; background: rgba(245, 185, 66, 0.16); border: 1px solid rgba(245, 185, 66, 0.45); color: var(--gold); margin-bottom: 6px; }
  .poster-title { font-size: 23px; font-weight: 900; color: #fff; letter-spacing: -0.025em; }
  .poster-sub { font-size: 12.5px; color: var(--text-2); margin-top: 4px; }
  .poster-axis-bar { height: 12px; border-radius: 999px; overflow: hidden; display: flex; background: rgba(255,255,255,0.06); margin-bottom: 16px; }
  .poster-mid { display: grid; grid-template-columns: 1.55fr 1fr; gap: 16px; align-items: center; margin-bottom: 16px; }
  .poster-stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
  .poster-stat { background: rgba(255,255,255,0.035); border: 1px solid rgba(255,255,255,0.07); border-radius: 12px; padding: 10px 12px; }
  .poster-stat-k { font-size: 11px; color: var(--text-3); font-weight: 700; }
  .poster-stat-v { font-size: 20px; font-weight: 900; color: #fff; margin-top: 2px; }
  .poster-badges { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 8px; padding-top: 14px; border-top: 1px solid rgba(255,255,255,0.08); }
  .p-badge { display: flex; align-items: center; gap: 8px; background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.07); border-radius: 10px; padding: 7px 10px; }
  .p-badge.locked { opacity: 0.35; }
  .p-badge-dot { width: 10px; height: 10px; border-radius: 50%; flex-shrink: 0; }
  .p-badge-t { font-size: 12px; font-weight: 800; color: #fff; }
  .p-badge-d { font-size: 10.5px; color: var(--text-2); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

  /* 1. HERO BANNER */
  .hero {
    position: relative; overflow: hidden; border-radius: var(--radius-lg); padding: 24px 28px 22px; margin-bottom: 14px;
    background: linear-gradient(108deg, #e08c3b 0%, #db6473 34%, #b94cc7 68%, #6c61f4 100%);
    box-shadow: 0 14px 36px rgba(0, 0, 0, 0.42), inset 0 1px 0 rgba(255, 255, 255, 0.28);
    display: flex; justify-content: space-between; align-items: flex-start; gap: 24px;
  }
  .hero.homelab-theme {
    background: linear-gradient(108deg, #1b7f5a 0%, #1d8aa3 38%, #5b57d6 74%, #9b4dca 100%);
  }
  .hero::after {
    content: ""; position: absolute; inset: 0; pointer-events: none;
    background: radial-gradient(circle at 82% 18%, rgba(255, 255, 255, 0.16), transparent 46%),
                radial-gradient(circle at 12% 95%, rgba(0, 0, 0, 0.16), transparent 55%);
  }
  .hero-left, .hero-right { position: relative; z-index: 1; }
  .hero-eyebrow { font-size: 14px; font-weight: 700; color: rgba(255, 255, 255, 0.92); display: flex; align-items: center; gap: 8px; margin-bottom: 4px; flex-wrap: wrap; }
  .hero-tag { font-size: 11px; font-weight: 700; padding: 2px 8px; border-radius: 999px; background: rgba(0, 0, 0, 0.22); border: 1px solid rgba(255, 255, 255, 0.22); color: #fff; }
  .hero-big { display: flex; align-items: baseline; gap: 10px; margin-bottom: 4px; }
  .hero-number { font-size: 56px; font-weight: 900; line-height: 1.02; color: #fff; letter-spacing: -0.035em; text-shadow: 0 2px 16px rgba(0, 0, 0, 0.18); }
  .hero-unit { font-size: 21px; font-weight: 800; color: rgba(255, 255, 255, 0.93); }
  .hero-sub { font-size: 14px; font-weight: 600; color: rgba(255, 255, 255, 0.9); margin-bottom: 14px; }
  .hero-pills { display: flex; flex-wrap: wrap; gap: 8px; }
  .hero-pill {
    display: inline-flex; align-items: center; gap: 6px; padding: 6px 13px; border-radius: 999px;
    background: rgba(255, 255, 255, 0.15); border: 1px solid rgba(255, 255, 255, 0.28);
    backdrop-filter: blur(8px); font-size: 12.5px; font-weight: 700; color: #fff;
  }
  .hero-pill svg { width: 14px; height: 14px; opacity: 0.92; flex-shrink: 0; }
  .hero-right { text-align: right; min-width: 260px; display: flex; flex-direction: column; align-items: flex-end; justify-content: space-between; align-self: stretch; }
  .hero-live-top { display: flex; align-items: center; justify-content: flex-end; gap: 8px; }
  .hero-dot { width: 8px; height: 8px; border-radius: 50%; background: #fff; box-shadow: 0 0 12px #fff; }
  .hero-right-num { font-size: 46px; font-weight: 900; line-height: 1; color: #fff; letter-spacing: -0.03em; }
  .hero-right-sub { font-size: 13.5px; font-weight: 700; color: rgba(255, 255, 255, 0.92); margin-top: 4px; }
  .hero-right-meta { font-size: 12px; font-weight: 600; color: rgba(255, 255, 255, 0.82); margin-top: 2px; }
  .hero-right-chips { margin-top: 14px; display: flex; gap: 6px; justify-content: flex-end; flex-wrap: wrap; }
  .hero-chip-sm { font-size: 11px; font-weight: 700; padding: 4px 9px; border-radius: 8px; background: rgba(10, 14, 23, 0.28); border: 1px solid rgba(255, 255, 255, 0.22); color: rgba(255, 255, 255, 0.95); }

  /* 8 KPI CARDS */
  .kpi-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; margin-bottom: 14px; }
  .kpi-card {
    position: relative; border-radius: var(--radius-md); padding: 15px 16px 13px;
    border: 1px solid var(--c-border, var(--border));
    background: linear-gradient(155deg, var(--c-bg-a, #171d2c) 0%, var(--c-bg-b, #111622) 72%);
    display: flex; flex-direction: column; justify-content: space-between; min-height: 154px; overflow: hidden;
  }
  .kpi-top { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 10px; }
  .kpi-title-wrap { display: flex; align-items: center; gap: 9px; }
  .kpi-icon { width: 30px; height: 30px; border-radius: 9px; display: grid; place-items: center; background: var(--c-icon-bg); color: #0b0f18; flex-shrink: 0; }
  .kpi-icon svg { width: 16px; height: 16px; }
  .kpi-label { font-size: 13px; font-weight: 700; color: #d6dfee; }
  .kpi-delta { font-size: 11px; font-weight: 800; padding: 3px 8px; border-radius: 999px; background: rgba(76, 212, 140, 0.13); color: #5ee39a; white-space: nowrap; }
  .kpi-delta.warn { background: rgba(240, 136, 62, 0.15); color: #f6a360; }
  .kpi-delta.info { background: rgba(88, 166, 255, 0.15); color: #7bb9ff; }
  .kpi-body { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-bottom: 10px; }
  .kpi-value { font-size: 30px; font-weight: 900; line-height: 1.08; color: #fff; }
  .kpi-sub { font-size: 11.8px; font-weight: 500; color: var(--text-2); margin-top: 3px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .kpi-spark { display: flex; align-items: flex-end; gap: 4px; height: 28px; padding-top: 4px; }
  .spark-bar { flex: 1; border-radius: 3px 3px 1.5px 1.5px; min-height: 3px; opacity: 0.58; }
  .spark-bar.peak { opacity: 1; filter: brightness(1.18); }

  .t-gold   { --c-bg-a: rgba(245, 185, 66, 0.15);  --c-bg-b: #121723; --c-border: rgba(245, 185, 66, 0.25);  --c-icon-bg: linear-gradient(135deg, #f9d16b, #d89726); }
  .t-pink   { --c-bg-a: rgba(235, 106, 168, 0.15); --c-bg-b: #121723; --c-border: rgba(235, 106, 168, 0.25); --c-icon-bg: linear-gradient(135deg, #f48cc0, #c84b86); }
  .t-mint   { --c-bg-a: rgba(76, 212, 140, 0.14);  --c-bg-b: #121723; --c-border: rgba(76, 212, 140, 0.25);  --c-icon-bg: linear-gradient(135deg, #74e9a8, #30a969); }
  .t-sky    { --c-bg-a: rgba(88, 166, 255, 0.14);  --c-bg-b: #121723; --c-border: rgba(88, 166, 255, 0.25);  --c-icon-bg: linear-gradient(135deg, #86c0ff, #3680df); }
  .t-indigo { --c-bg-a: rgba(139, 124, 246, 0.15); --c-bg-b: #121723; --c-border: rgba(139, 124, 246, 0.25); --c-icon-bg: linear-gradient(135deg, #aea3ff, #6c5ce7); }
  .t-lime   { --c-bg-a: rgba(156, 224, 75, 0.15);  --c-bg-b: #121723; --c-border: rgba(156, 224, 75, 0.26);  --c-icon-bg: linear-gradient(135deg, #bdf073, #78bc29); }
  .t-cyan   { --c-bg-a: rgba(86, 196, 245, 0.14);  --c-bg-b: #121723; --c-border: rgba(86, 196, 245, 0.25);  --c-icon-bg: linear-gradient(135deg, #87dbff, #2f9cd6); }
  .t-orange { --c-bg-a: rgba(240, 136, 62, 0.15);  --c-bg-b: #121723; --c-border: rgba(240, 136, 62, 0.26);  --c-icon-bg: linear-gradient(135deg, #f8ab6c, #d4691f); }

  /* GRIDS & PANELS */
  .grid-2-wide { display: grid; grid-template-columns: 1.58fr 1fr; gap: 14px; }
  .grid-2-eq   { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }
  .grid-3-eq   { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }
  .grid-4-eq   { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; }

  .panel { background: var(--bg-card); border: 1px solid var(--border); border-radius: var(--radius-lg); padding: 17px 19px; position: relative; overflow: hidden; }
  .panel.top-gold::before   { content: ""; position: absolute; top: 0; left: 0; right: 0; height: 2.5px; background: linear-gradient(90deg, #f5b942 0%, #f0883e 45%, #8b7cf6 100%); }
  .panel.top-mint::before   { content: ""; position: absolute; top: 0; left: 0; right: 0; height: 2.5px; background: linear-gradient(90deg, #4cd48c 0%, #56c4f5 60%, #8b7cf6 100%); }
  .panel.top-purple::before { content: ""; position: absolute; top: 0; left: 0; right: 0; height: 2.5px; background: linear-gradient(90deg, #eb6aa8 0%, #8b7cf6 55%, #58a6ff 100%); }
  .panel.top-orange::before { content: ""; position: absolute; top: 0; left: 0; right: 0; height: 2.5px; background: linear-gradient(90deg, #f0883e 0%, #f5b942 60%, #4cd48c 100%); }
  .panel.top-cyan::before   { content: ""; position: absolute; top: 0; left: 0; right: 0; height: 2.5px; background: linear-gradient(90deg, #56c4f5 0%, #58a6ff 55%, #4cd48c 100%); }

  .panel-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-bottom: 13px; flex-wrap: wrap; }
  .panel-title { display: flex; align-items: center; gap: 9px; font-size: 15px; font-weight: 800; color: var(--text); }
  .panel-icon { width: 28px; height: 28px; border-radius: 8px; display: grid; place-items: center; background: rgba(255, 255, 255, 0.07); flex-shrink: 0; }
  .panel-icon svg { width: 15px; height: 15px; }
  .pill-tabs { display: inline-flex; background: rgba(255, 255, 255, 0.04); border: 1px solid var(--border); border-radius: 9px; padding: 2px; gap: 2px; }
  .pill-tab { border: none; background: transparent; color: var(--text-2); font-size: 11px; font-weight: 700; padding: 4px 9px; border-radius: 7px; cursor: pointer; font-family: inherit; }
  .pill-tab.active { background: rgba(255, 255, 255, 0.13); color: #fff; }
  .trend-footer { margin-top: 10px; padding-top: 10px; border-top: 1px solid var(--border); display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px; font-size: 12px; color: var(--text-2); }
  .legend-inline { display: flex; flex-wrap: wrap; align-items: center; gap: 11px; }
  .leg-item { display: inline-flex; align-items: center; gap: 5px; font-size: 11.5px; font-weight: 600; color: var(--text-2); }
  .leg-dot { width: 9px; height: 9px; border-radius: 3px; flex-shrink: 0; }

  /* Composition */
  .comp-wrap { display: flex; align-items: center; gap: 20px; padding: 4px 2px; }
  .comp-donut { position: relative; width: 170px; height: 170px; flex-shrink: 0; }
  .comp-center { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; pointer-events: none; }
  .comp-center-val { font-size: 27px; font-weight: 900; color: #fff; line-height: 1.05; }
  .comp-center-lbl { font-size: 11.5px; font-weight: 600; color: var(--text-2); margin-top: 2px; }
  .comp-list { flex: 1; display: flex; flex-direction: column; gap: 10px; }
  .comp-row { display: grid; grid-template-columns: 1fr auto 52px; align-items: center; gap: 8px; font-size: 13px; }
  .comp-name { display: flex; align-items: center; gap: 8px; font-weight: 700; color: var(--text); }
  .comp-val { font-weight: 800; color: #fff; text-align: right; }
  .comp-pct { font-weight: 700; color: var(--text-2); text-align: right; }
  .comp-note { margin-top: 12px; padding-top: 10px; border-top: 1px solid var(--border); font-size: 11.8px; color: var(--text-2); line-height: 1.5; }

  /* Quarter cards & Milestones */
  .q-card { background: var(--bg-card); border: 1px solid var(--border); border-radius: var(--radius-md); padding: 14px 16px; position: relative; overflow: hidden; }
  .q-card.peak-q { border-color: rgba(245, 185, 66, 0.42); background: linear-gradient(155deg, rgba(245, 185, 66, 0.13) 0%, #131926 65%); }
  .q-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px; }
  .q-name { font-size: 14px; font-weight: 900; color: #fff; }
  .q-sub-m { font-size: 11px; color: var(--text-3); font-weight: 600; margin-left: 5px; }
  .q-big { font-size: 28px; font-weight: 900; color: #fff; line-height: 1.05; margin-bottom: 8px; }
  .q-bar { height: 6px; border-radius: 999px; background: rgba(255,255,255,0.07); overflow: hidden; display: flex; margin-bottom: 10px; }
  .q-meta-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 4px 10px; font-size: 11.5px; color: var(--text-2); }
  .q-meta-grid strong { color: var(--text); font-weight: 700; }
  .ms-timeline { display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 8px; margin-top: 12px; padding-top: 12px; border-top: 1px solid var(--border); }
  .ms-node { background: rgba(255,255,255,0.03); border: 1px solid var(--border); border-radius: 10px; padding: 9px 10px; }
  .ms-node.major { border-color: rgba(245,185,66,0.45); background: rgba(245,185,66,0.09); }
  .ms-badge { font-size: 15px; font-weight: 900; color: #fff; }
  .ms-node.major .ms-badge { color: var(--gold); }
  .ms-date { font-size: 11.5px; font-weight: 700; color: var(--text-2); margin-top: 2px; }
  .ms-delta { font-size: 10.5px; font-weight: 700; color: var(--mint); margin-top: 3px; }

  /* Top 10 Days & Quantiles */
  .top10-panel { display: flex; flex-direction: column; }
  .top10-body { display: flex; flex-direction: column; flex: 1; }
  .top10-row { display: grid; grid-template-columns: 24px 96px 1fr 72px 60px; align-items: center; gap: 8px; padding: 7.5px 2px; border-bottom: 1px solid rgba(255,255,255,0.045); font-size: 12px; }
  .top10-row:last-child { border-bottom: none; }
  .top10-summary-strip { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-top: auto; padding-top: 12px; border-top: 1px solid var(--border); }
  .quant-strip { display: grid; grid-template-columns: repeat(6, 1fr); gap: 6px; margin-top: 10px; padding-top: 10px; border-top: 1px solid var(--border); }
  .q-box { background: rgba(255,255,255,0.028); border: 1px solid rgba(255,255,255,0.05); border-radius: 8px; padding: 6px 8px; text-align: center; }
  .q-box-k { font-size: 10px; color: var(--text-3); font-weight: 700; }
  .q-box-v { font-size: 13px; color: #fff; font-weight: 900; margin-top: 1px; }

  /* Archetype & Achievements */
  .ach-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
  .ach-card {
    display: flex; align-items: center; gap: 9px; padding: 10px 10px; border-radius: 11px;
    background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.07);
  }
  .ach-card.locked { opacity: 0.36; filter: grayscale(0.8); }
  .ach-ico { width: 30px; height: 30px; border-radius: 9px; display: grid; place-items: center; flex-shrink: 0; color: #0b0f18; font-weight: 900; }
  .ach-t { font-size: 12.2px; font-weight: 800; color: #fff; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .ach-d { font-size: 10.6px; color: var(--text-2); margin-top: 2px; line-height: 1.35; }

  /* Tool DNA strip */
  .dna-bar { height: 14px; border-radius: 999px; overflow: hidden; display: flex; background: rgba(255,255,255,0.06); margin-bottom: 8px; }
  .dna-legs { display: flex; flex-wrap: wrap; gap: 8px 14px; margin-bottom: 12px; padding-bottom: 10px; border-bottom: 1px solid var(--border); font-size: 11.5px; }

  /* Dynamic Provider Deep Cards & Evo */
  .sub-card { background: var(--bg-card); border: 1px solid var(--border); border-radius: var(--radius-lg); padding: 17px 18px; position: relative; overflow: hidden; }
  .sub-card::before { content: ""; position: absolute; top: 0; left: 0; right: 0; height: 3px; background: linear-gradient(90deg, var(--p-col, #58a6ff), rgba(255,255,255,0.42)); }
  .sub-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 10px; margin-bottom: 10px; }
  .sub-name { font-size: 16px; font-weight: 900; color: #fff; }
  .sub-period { font-size: 11.5px; color: var(--text-2); margin-top: 2px; font-weight: 600; }
  .sub-share-pill { font-size: 12px; font-weight: 800; padding: 4px 10px; border-radius: 999px; white-space: nowrap; }
  .sub-big-row { display: flex; align-items: baseline; justify-content: space-between; margin-bottom: 9px; gap: 8px; }
  .sub-big { font-size: 31px; font-weight: 900; color: #fff; line-height: 1; }
  .sub-model-chip { font-size: 11px; font-weight: 700; padding: 3px 8px; border-radius: 6px; background: rgba(255, 255, 255, 0.06); color: var(--text-2); max-width: 170px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .sub-bar-track { height: 7px; border-radius: 999px; background: rgba(255, 255, 255, 0.07); overflow: hidden; margin-bottom: 12px; display: flex; }
  .sub-stats { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 7px 10px; }
  .sub-kv { background: rgba(255, 255, 255, 0.025); border: 1px solid rgba(255, 255, 255, 0.045); border-radius: 9px; padding: 7px 10px; }
  .sub-k { font-size: 10.8px; color: var(--text-3); font-weight: 600; }
  .sub-v { font-size: 13.5px; color: var(--text); font-weight: 800; margin-top: 2px; }
  .sub-footnote { margin-top: 9px; font-size: 11px; color: var(--text-3); line-height: 1.4; }

  .evo-row { display: grid; grid-template-columns: 48px 1fr 70px 185px; align-items: center; gap: 10px; padding: 5.5px 0; border-bottom: 1px solid rgba(255,255,255,0.04); }
  .evo-row:last-child { border-bottom: none; }
  .evo-bar { height: 18px; border-radius: 6px; overflow: hidden; display: flex; background: rgba(255,255,255,0.05); }
  .evo-seg { height: 100%; display: flex; align-items: center; justify-content: center; font-size: 10px; font-weight: 800; color: rgba(10,14,23,0.92); overflow: hidden; white-space: nowrap; }

  /* Highlights & Heatmaps */
  .grid-hl { display: grid; grid-template-columns: 0.92fr 1.28fr; gap: 14px; align-items: stretch; }
  .hl-list { display: flex; flex-direction: column; gap: 10px; }
  .hl-row { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 8px 10px; border-radius: 12px; background: rgba(255, 255, 255, 0.022); border: 1px solid rgba(255, 255, 255, 0.04); }
  .hl-left { display: flex; align-items: center; gap: 11px; min-width: 0; }
  .hl-ico { width: 36px; height: 36px; border-radius: 50%; display: grid; place-items: center; flex-shrink: 0; color: #fff; box-shadow: 0 4px 14px rgba(0, 0, 0, 0.28); }
  .hl-ico svg { width: 17px; height: 17px; }
  .hl-k { font-size: 11.5px; font-weight: 600; color: var(--text-2); }
  .hl-sub { font-size: 13px; font-weight: 800; color: #fff; margin-top: 1px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .hl-val { font-size: 17.5px; font-weight: 900; white-space: nowrap; text-align: right; }
  .hm-stack { display: flex; flex-direction: column; gap: 14px; }
  .cal-legend { display: flex; align-items: center; gap: 5px; font-size: 11px; color: var(--text-3); }
  .cal-swatch { width: 11px; height: 11px; border-radius: 3px; }
  .circ-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px; margin-top: 10px; padding-top: 10px; border-top: 1px solid var(--border); }
  .circ-box { background: rgba(255,255,255,0.025); border: 1px solid rgba(255,255,255,0.05); border-radius: 10px; padding: 9px 11px; }
  .circ-top { display: flex; justify-content: space-between; font-size: 12px; font-weight: 800; margin-bottom: 6px; }
  .circ-bar { height: 10px; border-radius: 999px; overflow: hidden; display: flex; margin-bottom: 6px; }
  .circ-legs { display: flex; justify-content: space-between; font-size: 10.5px; color: var(--text-2); gap: 4px; }

  /* Histograms, Scale, Speed, Tools, Models, Telemetry */
  .scale-card { background: linear-gradient(155deg, rgba(255,255,255,0.045) 0%, #121723 80%); border: 1px solid var(--border); border-radius: var(--radius-md); padding: 14px 16px; }
  .scale-eyebrow { font-size: 11px; font-weight: 800; color: var(--text-3); text-transform: uppercase; letter-spacing: 0.04em; margin-bottom: 4px; }
  .scale-big { font-size: 25px; font-weight: 900; color: #fff; line-height: 1.1; margin-bottom: 4px; }
  .scale-desc { font-size: 11.8px; color: var(--text-2); line-height: 1.45; }

  .h-row { display: grid; grid-template-columns: 74px 1fr 78px 46px; align-items: center; gap: 9px; padding: 5.5px 0; font-size: 12px; }
  .h-lbl { font-weight: 700; color: var(--text-2); }
  .h-track { height: 13px; border-radius: 6px; background: rgba(255,255,255,0.055); overflow: hidden; display: flex; }
  .h-val { font-weight: 800; color: #fff; text-align: right; }
  .h-pct { font-weight: 700; color: var(--text-3); text-align: right; }

  .spd-row { display: grid; grid-template-columns: 185px 1fr 72px 70px; align-items: center; gap: 10px; padding: 5.5px 0; border-bottom: 1px solid rgba(255,255,255,0.04); font-size: 12px; }
  .spd-row:last-child { border-bottom: none; }
  .spd-track { height: 12px; border-radius: 6px; background: rgba(255,255,255,0.05); position: relative; overflow: hidden; }
  .spd-p90 { position: absolute; top: 0; left: 0; height: 100%; opacity: 0.3; border-radius: 6px; }
  .spd-med { position: absolute; top: 0; left: 0; height: 100%; border-radius: 6px; }

  .ver-strip { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }
  .ver-chip { font-size: 11px; font-weight: 700; padding: 4px 8px; border-radius: 7px; background: rgba(255,255,255,0.04); border: 1px solid var(--border); color: var(--text-2); }
  .ver-chip.major { background: rgba(240,136,62,0.16); border-color: rgba(240,136,62,0.45); color: #f8b279; }

  .grid-tm { display: grid; grid-template-columns: 1fr 1.08fr; gap: 14px; align-items: start; }
  .tool-row { display: grid; grid-template-columns: 24px 30px minmax(115px, 1.05fr) 1.35fr 66px 58px; align-items: center; gap: 10px; padding: 7px 4px; border-bottom: 1px solid rgba(255, 255, 255, 0.045); }
  .tool-row:last-child { border-bottom: none; }
  .tool-rank { font-size: 12.5px; font-weight: 800; color: var(--text-3); text-align: center; }
  .tool-ico { width: 28px; height: 28px; border-radius: 8px; display: grid; place-items: center; color: #fff; }
  .tool-name-wrap { min-width: 0; }
  .tool-name { font-size: 13px; font-weight: 800; color: #fff; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .tool-meta { font-size: 10.5px; color: var(--text-3); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .bar-track { height: 8px; border-radius: 999px; background: rgba(255, 255, 255, 0.06); overflow: hidden; }
  .bar-fill { height: 100%; border-radius: 999px; }
  .tool-calls { font-size: 13px; font-weight: 800; color: #fff; text-align: right; }
  .tool-err { font-size: 12px; font-weight: 700; color: #e87777; text-align: right; }
  .tool-err.ok { color: var(--text-3); }

  .model-row { display: grid; grid-template-columns: 78px minmax(150px, 1.25fr) 1fr 78px 52px; align-items: center; gap: 10px; padding: 7px 4px; border-bottom: 1px solid rgba(255, 255, 255, 0.045); }
  .model-row:last-child { border-bottom: none; }
  .prov-tag { font-size: 10.2px; font-weight: 800; padding: 2px 6px; border-radius: 6px; text-align: center; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .model-name { font-size: 12.5px; font-weight: 800; color: #fff; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .model-sub { font-size: 10.5px; color: var(--text-3); }
  .model-tok { font-size: 13px; font-weight: 800; color: #fff; text-align: right; }
  .model-cache { font-size: 11.5px; font-weight: 700; color: var(--mint); text-align: right; }

  .tel-card { background: var(--bg-card); border: 1px solid var(--border); border-radius: var(--radius-md); padding: 14px 16px; }
  .tel-head { font-size: 12px; font-weight: 800; color: var(--text-2); margin-bottom: 6px; display: flex; justify-content: space-between; }
  .tel-big { font-size: 24px; font-weight: 900; color: #fff; margin-bottom: 8px; }
  .tel-lines { display: flex; flex-direction: column; gap: 4px; font-size: 11.5px; color: var(--text-2); }
  .tel-line { display: flex; justify-content: space-between; gap: 8px; }
  .tel-line strong { color: var(--text); font-weight: 700; }
  .grid-tel-bottom { display: grid; grid-template-columns: 1.22fr 1fr; gap: 14px; }
  .api-row { display: grid; grid-template-columns: 108px 1fr 96px 56px; align-items: center; gap: 10px; padding: 7px 0; border-bottom: 1px solid rgba(255, 255, 255, 0.05); }
  .api-row:last-child { border-bottom: none; }
  .roi-inputs { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; margin-top: 10px; padding-top: 10px; border-top: 1px solid var(--border); }
  .roi-inp-box { background: rgba(255,255,255,0.03); border: 1px solid var(--border); border-radius: 9px; padding: 7px 9px; }
  .roi-inp-box label { display: block; font-size: 10.5px; font-weight: 700; color: var(--text-3); margin-bottom: 3px; }
  .roi-inp-box input { width: 100%; background: rgba(0,0,0,0.28); border: 1px solid var(--border-strong); border-radius: 6px; color: #fff; font-size: 12.5px; font-weight: 800; padding: 3px 6px; font-family: inherit; }
  .empty-note { padding: 18px 14px; border-radius: 12px; background: rgba(255,255,255,0.025); border: 1px dashed rgba(255,255,255,0.12); color: var(--text-2); font-size: 12.2px; text-align: center; line-height: 1.55; }

  .footer {
    margin-top: 12px; padding: 12px 16px; background: rgba(19, 25, 38, 0.65); border: 1px solid var(--border);
    border-radius: 12px; font-size: 11.5px; color: var(--text-3); display: flex; flex-wrap: wrap;
    justify-content: space-between; gap: 8px 18px; line-height: 1.55;
  }

  @media (max-width: 1120px) {
    .page .kpi-grid, .page .grid-4-eq, .page .ms-timeline, .page .poster-badges { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .page .grid-3-eq, .page .grid-2-wide, .page .grid-2-eq, .page .grid-hl, .page .grid-tm, .page .grid-tel-bottom, .page .poster-mid { grid-template-columns: 1fr; }
  }

  /* ================= CARD EXPORT STUDIO & REFLOW ENGINE ================= */
  .seg-btn.studio-btn {
    background: linear-gradient(135deg, rgba(139, 124, 246, 0.28), rgba(88, 166, 255, 0.26));
    border-color: rgba(139, 124, 246, 0.62); color: #fff;
  }
  .seg-btn.studio-btn:hover { background: linear-gradient(135deg, rgba(139, 124, 246, 0.42), rgba(88, 166, 255, 0.38)); }
  .seg-btn.studio-btn.active { background: linear-gradient(135deg, #7c6bf2, #3b8ef0); border-color: #a9b8ff; box-shadow: 0 0 16px rgba(124, 107, 242, 0.38); }

  body.card-pick-mode { padding-bottom: 86px; }
  body.card-pick-mode [data-card-id] {
    position: relative; cursor: pointer;
    outline: 2px dashed rgba(139, 124, 246, 0.34); outline-offset: 3px;
    transition: outline-color 0.14s ease, box-shadow 0.14s ease, transform 0.14s ease;
  }
  body.card-pick-mode [data-card-id]:hover { outline-color: rgba(88, 166, 255, 0.85); }
  body.card-pick-mode [data-card-id].card-picked {
    outline: 2.5px solid #4cd48c; outline-offset: 3px;
    box-shadow: 0 0 0 4px rgba(76, 212, 140, 0.15);
  }
  .card-pick-bar {
    display: none; position: absolute; top: 8px; right: 8px; z-index: 30;
    align-items: center; gap: 5px;
    background: rgba(10, 14, 23, 0.90); border: 1px solid rgba(255, 255, 255, 0.22);
    border-radius: 999px; padding: 3px 5px; box-shadow: 0 6px 18px rgba(0, 0, 0, 0.55);
  }
  body.card-pick-mode [data-card-id] > .card-pick-bar { display: inline-flex; }
  .cp-pill {
    border: none; background: rgba(255, 255, 255, 0.08); color: #e2eaf8;
    font-size: 11px; font-weight: 800; padding: 4px 9px; border-radius: 999px; cursor: pointer; font-family: inherit;
    display: inline-flex; align-items: center; gap: 4px; white-space: nowrap;
  }
  .cp-pill:hover { background: rgba(88, 166, 255, 0.28); color: #fff; }
  .cp-pill.picked { background: #2eb872; color: #06120c; }
  .cp-pill.quick { background: rgba(245, 185, 66, 0.16); color: #ffd67a; }
  .cp-pill.quick:hover { background: rgba(245, 185, 66, 0.34); color: #fff; }

  .studio-dock {
    position: fixed; bottom: 16px; left: 50%; transform: translateX(-50%); z-index: 90;
    display: flex; align-items: center; gap: 8px; flex-wrap: wrap; justify-content: center;
    background: rgba(14, 19, 31, 0.96); border: 1px solid rgba(139, 124, 246, 0.55);
    border-radius: 16px; padding: 10px 14px; max-width: calc(100vw - 24px);
    box-shadow: 0 18px 48px rgba(0, 0, 0, 0.68);
  }
  .dock-count {
    font-size: 12.5px; font-weight: 900; color: #fff;
    padding: 5px 10px; border-radius: 10px; background: rgba(76, 212, 140, 0.18); border: 1px solid rgba(76, 212, 140, 0.45);
  }
  .dock-cta {
    border: none; background: linear-gradient(135deg, #58a6ff, #8b7cf6); color: #fff;
    font-size: 12.5px; font-weight: 900; padding: 7px 14px; border-radius: 10px; cursor: pointer; font-family: inherit;
    box-shadow: 0 4px 16px rgba(88, 166, 255, 0.35);
  }
  .dock-cta:hover { filter: brightness(1.08); }
  .dock-cta:disabled { opacity: 0.42; cursor: not-allowed; filter: none; }

  .studio-modal {
    position: fixed; inset: 0; z-index: 200; background: rgba(5, 8, 15, 0.86);
    display: flex; align-items: stretch; justify-content: center; padding: 16px;
  }
  .studio-shell {
    width: 100%; max-width: 1580px; height: 100%; background: #0c111d;
    border: 1px solid rgba(255, 255, 255, 0.14); border-radius: 18px;
    display: flex; flex-direction: column; overflow: hidden; box-shadow: 0 28px 80px rgba(0, 0, 0, 0.72);
  }
  .studio-head {
    display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
    padding: 12px 18px; background: #111827; border-bottom: 1px solid var(--border-strong);
  }
  .studio-head-title { display: flex; align-items: center; gap: 10px; font-size: 15px; font-weight: 900; color: #fff; }
  .studio-body { flex: 1; min-height: 0; display: grid; grid-template-columns: 388px 1fr; }
  .studio-side {
    border-right: 1px solid var(--border); background: #0f1523;
    overflow-y: auto; padding: 14px; display: flex; flex-direction: column; gap: 12px;
  }
  .st-box {
    background: rgba(255, 255, 255, 0.028); border: 1px solid var(--border);
    border-radius: 12px; padding: 11px 12px;
  }
  .st-box-head {
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
    font-size: 11.5px; font-weight: 800; color: var(--text-2); margin-bottom: 8px; letter-spacing: 0.02em;
  }
  .st-chip-row { display: flex; flex-wrap: wrap; gap: 5px; }
  .st-btn {
    border: 1px solid var(--border); background: rgba(255, 255, 255, 0.04); color: var(--text-2);
    font-size: 11.3px; font-weight: 700; padding: 5px 9px; border-radius: 8px; cursor: pointer; font-family: inherit;
    transition: all 0.12s ease;
  }
  .st-btn:hover { color: #fff; border-color: var(--border-strong); background: rgba(255, 255, 255, 0.08); }
  .st-btn.active { background: rgba(88, 166, 255, 0.22); border-color: rgba(88, 166, 255, 0.6); color: #fff; }
  .st-btn.mint { background: rgba(76, 212, 140, 0.16); border-color: rgba(76, 212, 140, 0.5); color: #8af0b8; }
  .st-btn.gold { background: rgba(245, 185, 66, 0.16); border-color: rgba(245, 185, 66, 0.5); color: #ffe09a; }
  .st-row { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-top: 7px; font-size: 11.5px; color: var(--text-2); }
  .st-row input[type="range"] { flex: 1; accent-color: #58a6ff; }
  .st-row input[type="text"] {
    flex: 1; background: rgba(0, 0, 0, 0.34); border: 1px solid var(--border-strong);
    color: #fff; border-radius: 7px; padding: 4px 8px; font-size: 11.8px; font-family: inherit;
  }
  .st-check { display: inline-flex; align-items: center; gap: 6px; font-size: 11.5px; color: var(--text-2); cursor: pointer; user-select: none; }
  .st-check input { accent-color: #4cd48c; }

  .sel-list { display: flex; flex-direction: column; gap: 6px; }
  .sel-item {
    display: flex; align-items: center; gap: 6px; padding: 6px 8px; border-radius: 9px;
    background: rgba(255, 255, 255, 0.04); border: 1px solid rgba(255, 255, 255, 0.08);
    cursor: grab; user-select: none;
  }
  .sel-item.dragging { opacity: 0.45; border-color: #58a6ff; }
  .sel-item.drag-over { border-color: #4cd48c; box-shadow: inset 0 2px 0 #4cd48c; }
  .sel-drag { color: var(--text-3); font-size: 12px; padding: 0 2px; }
  .sel-ord { width: 20px; height: 20px; border-radius: 6px; background: rgba(88, 166, 255, 0.22); color: #fff; font-size: 10.5px; font-weight: 900; display: grid; place-items: center; flex-shrink: 0; }
  .sel-info { flex: 1; min-width: 0; }
  .sel-name { font-size: 11.8px; font-weight: 800; color: #fff; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .sel-sec { font-size: 10px; color: var(--text-3); }
  .sel-acts { display: flex; align-items: center; gap: 3px; flex-shrink: 0; }
  .sel-mini {
    border: 1px solid var(--border); background: rgba(255, 255, 255, 0.04); color: var(--text-2);
    font-size: 10.2px; font-weight: 800; padding: 2px 6px; border-radius: 6px; cursor: pointer; font-family: inherit;
  }
  .sel-mini:hover { color: #fff; border-color: var(--border-strong); }
  .sel-mini.span-full { background: rgba(139, 124, 246, 0.24); border-color: rgba(139, 124, 246, 0.55); color: #dcd5ff; }
  .sel-mini.span-half { background: rgba(76, 212, 140, 0.20); border-color: rgba(76, 212, 140, 0.50); color: #9bf3c2; }
  .sel-mini.rm:hover { background: rgba(244, 104, 104, 0.25); border-color: rgba(244, 104, 104, 0.6); color: #ffb5b5; }

  .cat-palette { display: flex; flex-direction: column; gap: 4px; max-height: 230px; overflow-y: auto; padding-right: 2px; }
  .cat-item {
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
    padding: 5px 8px; border-radius: 8px; background: rgba(255, 255, 255, 0.025);
    border: 1px solid rgba(255, 255, 255, 0.06); cursor: pointer; font-size: 11.4px;
  }
  .cat-item:hover { background: rgba(255, 255, 255, 0.06); }
  .cat-item.on { border-color: rgba(76, 212, 140, 0.5); background: rgba(76, 212, 140, 0.10); }

  .studio-main { display: flex; flex-direction: column; min-width: 0; min-height: 0; background: #070b13; }
  .studio-bar {
    display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
    padding: 9px 14px; background: #0d1320; border-bottom: 1px solid var(--border); font-size: 11.8px; color: var(--text-2);
  }
  .studio-preview-scroll {
    flex: 1; min-height: 0; overflow: auto; padding: 22px;
    display: flex; flex-direction: column; align-items: center;
    background-image: radial-gradient(rgba(255,255,255,0.055) 1px, transparent 1px);
    background-size: 18px 18px;
  }
  .studio-preview-frame { transform-origin: top center; transition: transform 0.14s ease; }
  .studio-footer-bar {
    display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
    padding: 11px 16px; background: #111827; border-top: 1px solid var(--border-strong);
  }
  .studio-status { font-size: 12px; color: var(--mint); font-weight: 700; min-height: 18px; }
  .studio-actions { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }

  .split-cut-line {
    grid-column: 1 / -1; display: flex; align-items: center; gap: 8px; margin: 2px 0;
    color: #ffd67a; font-size: 11px; font-weight: 800; letter-spacing: 0.03em;
  }
  .split-cut-line::before, .split-cut-line::after {
    content: ""; flex: 1; height: 1px; border-top: 1.5px dashed rgba(245, 185, 66, 0.55);
  }

  /* Export Board & Width-Aware Reflow (Community 900px / Mobile 740px / Half-Col) */
  .export-board {
    background: var(--bg); color: var(--text); border-radius: 18px;
    box-sizing: border-box; font-family: 'Inter', 'Noto Sans CJK KR', 'Noto Sans KR', -apple-system, BlinkMacSystemFont, sans-serif;
  }
  .export-board-header {
    display: flex; align-items: baseline; justify-content: space-between; gap: 12px; flex-wrap: wrap;
    padding-bottom: 12px; margin-bottom: 14px; border-bottom: 1px solid rgba(255, 255, 255, 0.10);
  }
  .export-board-title { font-size: 20px; font-weight: 900; color: #fff; letter-spacing: -0.025em; }
  .export-board-sub { font-size: 11.8px; font-weight: 700; color: var(--text-2); }
  .export-board-grid { display: grid; align-items: stretch; }
  .export-board-grid.cols-1 { grid-template-columns: minmax(0, 1fr); }
  .export-board-grid.cols-2 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .export-cell { min-width: 0; display: flex; flex-direction: column; }
  .export-cell.span-full { grid-column: 1 / -1; }
  .export-cell > .panel, .export-cell > .poster-card { flex: 1; display: flex; flex-direction: column; }
  .export-cell.span-full .hl-list { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 9px; }
  .export-cell-half .comp-wrap { flex: 1; justify-content: center; }
  .export-cell-half #api-est-body { flex: 1; display: flex; flex-direction: column; justify-content: center; }
  .export-group-wrap {
    background: rgba(19, 25, 38, 0.72); border: 1px solid var(--border);
    border-radius: var(--radius-lg); padding: 14px 16px;
  }
  .export-group-head {
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
    font-size: 14px; font-weight: 800; color: #fff; margin-bottom: 11px;
  }
  .export-board-footer {
    margin-top: 14px; padding-top: 10px; border-top: 1px solid rgba(255, 255, 255, 0.08);
    display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px;
    font-size: 11px; color: var(--text-3);
  }

  /* Safe foreignObject rendering overrides */
  .export-render-root .poster-big {
    background: none !important; -webkit-background-clip: border-box !important;
    -webkit-text-fill-color: #fff2d4 !important; color: #fff2d4 !important;
    text-shadow: 0 3px 20px rgba(245, 185, 66, 0.34);
  }
  .export-render-root .hero { margin-bottom: 0 !important; gap: 12px; padding: 22px 22px; }
  .export-render-root .hero-right { min-width: 195px; }
  .export-render-root .hero-pills { gap: 5px; }
  .export-render-root .hero-pill { backdrop-filter: none !important; background: rgba(10, 14, 23, 0.28) !important; padding: 5px 9px; font-size: 11.6px; gap: 4px; white-space: nowrap; }
  .export-render-root .no-screenshot, .export-render-root .card-pick-bar, .export-render-root .pill-tabs { display: none !important; }
  .export-render-root [data-card-id] { outline: none !important; box-shadow: none !important; cursor: default !important; }
  .export-render-root .poster-card { box-shadow: 0 12px 30px rgba(0, 0, 0, 0.45) !important; }
  .export-render-root .kpi-grid, .export-render-root .export-group-wrap > div { margin-bottom: 0 !important; }

  /* Narrow (Community <=980px) container reflow */
  .export-w-narrow .poster-card { padding: 20px 22px 18px; }
  .export-w-narrow .poster-top { flex-direction: column; gap: 12px; margin-bottom: 14px; }
  .export-w-narrow .poster-arch { text-align: left; max-width: none; }
  .export-w-narrow .poster-big { font-size: 50px; }
  .export-w-narrow .poster-mid { grid-template-columns: 1fr; gap: 12px; }
  .export-w-narrow .poster-badges { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .export-w-narrow .hero { flex-direction: column; gap: 14px; padding: 20px 22px; }
  .export-w-narrow .hero-number { font-size: 46px; }
  .export-w-narrow .hero-right { text-align: left; align-items: flex-start; min-width: 0; width: 100%; padding-top: 12px; border-top: 1px solid rgba(255,255,255,0.2); }
  .export-w-narrow .hero-right-chips { justify-content: flex-start; margin-top: 8px; }
  .export-w-narrow .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)) !important; }
  .export-w-narrow .grid-4-eq { grid-template-columns: repeat(2, minmax(0, 1fr)) !important; }
  .export-w-narrow .grid-3-eq { grid-template-columns: repeat(2, minmax(0, 1fr)) !important; }
  .export-w-narrow .ms-timeline { grid-template-columns: repeat(4, minmax(0, 1fr)) !important; }
  .export-w-narrow .evo-row { grid-template-columns: 44px 1fr 64px 145px; gap: 8px; }
  .export-w-narrow .spd-row { grid-template-columns: 155px 1fr 66px 64px; gap: 8px; }
  .export-w-narrow .tool-row { grid-template-columns: 22px 26px minmax(98px, 1fr) 1.15fr 58px 50px; gap: 8px; }
  .export-w-narrow .model-row { grid-template-columns: 82px minmax(130px, 1.2fr) 0.85fr 70px 48px; gap: 8px; }

  /* Compact (Mobile <=780px) container reflow */
  .export-w-compact .poster-big { font-size: 42px; }
  .export-w-compact .poster-stats { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .export-w-compact .grid-3-eq { grid-template-columns: 1fr !important; }
  .export-w-compact .ms-timeline { grid-template-columns: repeat(2, minmax(0, 1fr)) !important; }
  .export-w-compact .circ-grid { grid-template-columns: 1fr; }
  .export-w-compact .quant-strip { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .export-w-compact .evo-row { grid-template-columns: 40px 1fr 58px 115px; font-size: 11px; }
  .export-w-compact .spd-row { grid-template-columns: 125px 1fr 56px 56px; font-size: 11.2px; }
  .export-w-compact .export-cell.span-full .hl-list { grid-template-columns: 1fr; }

  /* Half-width cell inside 2-col board */
  .export-cell-half .comp-wrap { flex-direction: column; align-items: stretch; gap: 12px; }
  .export-cell-half .comp-donut { margin: 0 auto; width: 150px; height: 150px; }
  .export-cell-half .quant-strip { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .export-cell-half .top10-row { grid-template-columns: 20px 84px 1fr 62px 50px; gap: 6px; font-size: 11.3px; }
  .export-cell-half .tool-row { grid-template-columns: 20px 26px minmax(88px, 1fr) 0.9fr 54px 44px; gap: 6px; }
  .export-cell-half .model-row { grid-template-columns: 58px minmax(105px, 1.2fr) 0.75fr 62px 44px; gap: 6px; }
  .export-cell-half .spd-row { grid-template-columns: 122px 1fr 56px 54px; gap: 6px; font-size: 11.2px; }
  .export-cell-half .api-row { grid-template-columns: 82px 1fr 74px 46px; gap: 6px; }
  .export-cell-half .kpi-grid, .export-cell-half .grid-4-eq, .export-cell-half .grid-3-eq { grid-template-columns: 1fr !important; }
  .export-cell-half .poster-top { flex-direction: column; gap: 10px; }
  .export-cell-half .poster-arch { text-align: left; max-width: none; }
  .export-cell-half .poster-big { font-size: 38px; }
  .export-cell-half .poster-mid, .export-cell-half .poster-badges { grid-template-columns: 1fr; }
  .export-cell-half .hero { flex-direction: column; gap: 12px; }
  .export-cell-half .hero-right { text-align: left; align-items: flex-start; min-width: 0; }
  .export-cell-half .ms-timeline { grid-template-columns: repeat(2, minmax(0, 1fr)); }

  .studio-toast {
    position: fixed; top: 20px; left: 50%; transform: translateX(-50%); z-index: 300;
    background: rgba(15, 23, 38, 0.96); border: 1px solid rgba(76, 212, 140, 0.65);
    color: #e8fff2; font-size: 12.5px; font-weight: 800; padding: 9px 16px; border-radius: 12px;
    box-shadow: 0 12px 34px rgba(0, 0, 0, 0.6); pointer-events: none;
  }

  #export-measure-host { position: fixed; left: -99999px; top: 0; pointer-events: none; opacity: 0; z-index: -1; }
  #cli-board-stage { margin: 0 auto; }
  body.cli-board-mode .page { display: none !important; }
  body.cli-board-mode .studio-dock, body.cli-board-mode .studio-modal { display: none !important; }

  @media (max-width: 980px) {
    .studio-body { grid-template-columns: 1fr; grid-template-rows: 46% 54%; }
    .studio-side { border-right: none; border-bottom: 1px solid var(--border); }
  }
</style>
</head>
<body>
<div class="page">

  <!-- Interactive Control Bar -->
  <div class="control-bar no-screenshot">
    <div class="ctrl-group" id="mode-ctrl-group">
      <span class="ctrl-label">기간</span>
      <button class="seg-btn active" data-mode="full_2026">2026 전체 (아카이브 포함)</button>
      <button class="seg-btn" data-mode="pg_only">PG 정본만</button>
    </div>
    <div class="ctrl-group" id="prov-ctrl-group"></div>
    <div class="ctrl-group">
      <button class="seg-btn active" id="btn-api-est">비용·환산 참고치 ON</button>
      <button class="seg-btn studio-btn" id="btn-card-studio">📸 카드 선별 스튜디오</button>
      <button class="seg-btn" id="btn-ss-mode">스샷 클린 모드</button>
    </div>
  </div>

  <!-- 0. ONE-SHOT SHAREABLE SUMMARY POSTER -->
  <section class="capture-block" id="capture-poster">
    <div class="poster-card" id="poster-card" data-card-id="poster"></div>
  </section>

  <!-- 1. OVERVIEW: HERO + 8 KPIs + FULL-YEAR TREND + COMPOSITION -->
  <section class="capture-block" id="capture-overview">
    <div class="hero" id="hero-banner" data-card-id="hero"></div>
    <div class="kpi-grid" id="kpi-grid" data-card-id="kpis"></div>
    <div class="grid-2-wide">
      <div class="panel top-gold" id="card-trend" data-card-id="trend">
        <div class="panel-head">
          <div class="panel-title">
            <span class="panel-icon" style="color:var(--gold)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M3 3v18h18"/><rect x="7" y="10" width="3" height="7" rx="1"/><rect x="12" y="6" width="3" height="11" rx="1"/><rect x="17" y="13" width="3" height="4" rx="1"/></svg></span>
            <span id="trend-panel-title">토큰 추이</span>
            <span class="sec-badge" id="trend-range-badge"></span>
          </div>
          <div style="display:flex;gap:6px;flex-wrap:wrap;">
            <div class="pill-tabs" id="trend-span-tabs">
              <button class="pill-tab" data-span="quarter">분기</button>
              <button class="pill-tab" data-span="month">월간</button>
              <button class="pill-tab active" data-span="week">주간</button>
              <button class="pill-tab" data-span="all">일별 전체</button>
              <button class="pill-tab" data-span="90">최근 90일</button>
            </div>
            <div class="pill-tabs" id="trend-metric-tabs">
              <button class="pill-tab active" data-metric="provider" id="trend-metric-prov-btn">소스별</button>
              <button class="pill-tab" data-metric="type">유형별</button>
              <button class="pill-tab" data-metric="uncached">미캐시</button>
              <button class="pill-tab" data-metric="output">출력</button>
            </div>
          </div>
        </div>
        <div id="trend-chart-wrap"></div>
        <div class="trend-footer" id="trend-footer"></div>
      </div>

      <div class="panel top-mint" id="card-composition" data-card-id="composition">
        <div class="panel-head">
          <div class="panel-title">
            <span class="panel-icon" style="color:var(--mint)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M21.21 15.89A10 10 0 1 1 8 2.83"/><path d="M22 12A10 10 0 0 0 12 2v10z"/></svg></span>
            <span>토큰 구성</span>
          </div>
          <span class="sec-badge" id="comp-scope-badge"></span>
        </div>
        <div id="comp-body"></div>
      </div>
    </div>
  </section>

  <!-- 2. QUARTERS (Q1-Q4) + MONTHLY MIGRATION + CUMULATIVE MILESTONES -->
  <section class="capture-block" id="capture-quarters-months">
    <div class="sec-bar">
      <div class="sec-title">
        <span id="qm-sec-title">2026 분기별(Q1~Q4) · 월별 통합 결산 &amp; 누적 돌파 마일스톤</span>
        <span class="sec-badge">Quarterly &amp; Monthly Growth</span>
      </div>
      <span class="sec-badge" id="qm-range-label"></span>
    </div>
    <div class="grid-4-eq" id="quarter-cards" data-card-id="quarters" style="margin-bottom:14px;"></div>
    <div class="panel top-purple" id="card-monthly" data-card-id="monthly">
      <div class="panel-head">
        <div class="panel-title">
          <span class="panel-icon" style="color:var(--indigo)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg></span>
          <span id="qm-monthly-title">월별 토큰 추이 &amp; 스택 변화 + 누적 돌파 속도</span>
        </div>
        <div class="legend-inline" id="monthly-legend"></div>
      </div>
      <div id="monthly-chart-wrap"></div>
      <div class="ms-timeline" id="milestone-timeline"></div>
    </div>
  </section>

  <!-- 3. GROWTH S-CURVE + 7d/30d MOVING AVERAGE + TOP 10 PEAK DAYS -->
  <section class="capture-block" id="capture-growth-velocity">
    <div class="sec-bar">
      <div class="sec-title">
        <span>누적 토큰 S-Curve 가속도 · 이동평균(7d / 30d MA) &amp; Top 10 메가 데이</span>
        <span class="sec-badge">Growth Velocity &amp; Hall of Fame</span>
      </div>
      <span class="sec-badge" id="vel-summary-badge"></span>
    </div>
    <div class="grid-2-wide">
      <div style="display:flex;flex-direction:column;gap:14px;">
        <div class="panel top-gold" id="card-scurve" data-card-id="scurve">
          <div class="panel-head">
            <div class="panel-title">
              <span class="panel-icon" style="color:var(--gold)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M3 17l6-6 4 4 8-8"/><polyline points="17 7 21 7 21 11"/></svg></span>
              <span id="scurve-title">2026 누적 토큰 성장 곡선 (Cumulative S-Curve)</span>
            </div>
            <span class="sec-badge" id="scurve-end-badge"></span>
          </div>
          <div id="scurve-wrap"></div>
        </div>

        <div class="panel top-cyan" id="card-ma-quantiles" data-card-id="ma_quantiles">
          <div class="panel-head">
            <div class="panel-title">
              <span class="panel-icon" style="color:var(--cyan)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg></span>
              <span>일일 사용량 가속도 (7일 · 30일 이동평균) &amp; 일별 분위 분포</span>
            </div>
            <div class="legend-inline">
              <span class="leg-item"><span class="leg-dot" style="background:var(--gold)"></span>7d MA</span>
              <span class="leg-item"><span class="leg-dot" style="background:var(--cyan)"></span>30d MA</span>
            </div>
          </div>
          <div id="ma-chart-wrap"></div>
          <div class="quant-strip" id="quantiles-strip"></div>
        </div>
      </div>

      <div class="panel top-orange top10-panel" id="card-top10" data-card-id="top10">
        <div class="panel-head">
          <div class="panel-title">
            <span class="panel-icon" style="color:var(--orange)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M6 9H4.5a2.5 2.5 0 0 1 0-5H6"/><path d="M18 9h1.5a2.5 2.5 0 0 0 0-5H18"/><path d="M4 22h16"/><path d="M10 14.66V17c0 .55-.47.98-.97 1.21C7.85 18.75 7 20.24 7 22"/><path d="M14 14.66V17c0 .55.47.98.97 1.21C16.15 18.75 17 20.24 17 22"/><path d="M18 2H6v7a6 6 0 0 0 12 0V2Z"/></svg></span>
            <span>Top 10 메가 데이 명예의 전당</span>
          </div>
          <span class="sec-badge">단일 일자 최고 기록</span>
        </div>
        <div class="top10-body" id="top10-days-wrap"></div>
      </div>
    </div>
  </section>

  <!-- 4. ROLE RADAR + WEEKLY CONCURRENCY + ACHIEVEMENTS -->
  <section class="capture-block" id="capture-radar-archetype">
    <div class="sec-bar">
      <div class="sec-title">
        <span id="radar-sec-title">역할 분담 6차원 레이더 · 동시 실행 진화 &amp; 업적 배지</span>
        <span class="sec-badge">Role Profile &amp; Achievements</span>
      </div>
      <span class="sec-badge" id="ach-count-badge"></span>
    </div>
    <div class="grid-3-eq">
      <div class="panel top-purple" id="card-radar" data-card-id="radar">
        <div class="panel-head">
          <div class="panel-title">
            <span class="panel-icon" style="color:var(--indigo)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><polygon points="12 2 22 8.5 22 15.5 12 22 2 15.5 2 8.5 12 2"/></svg></span>
            <span>역할 분담 레이더</span>
          </div>
          <div class="legend-inline" id="radar-legend"></div>
        </div>
        <div id="radar-wrap"></div>
      </div>

      <div class="panel top-mint" id="card-concurrency" data-card-id="concurrency">
        <div class="panel-head">
          <div class="panel-title">
            <span class="panel-icon" style="color:var(--mint)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><rect x="9" y="2" width="6" height="5" rx="1"/><rect x="2" y="17" width="6" height="5" rx="1"/><rect x="16" y="17" width="6" height="5" rx="1"/><path d="M12 7v5M5 17v-3a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v3"/></svg></span>
            <span>주간 최대 동시 실행 진화</span>
          </div>
          <span class="sec-badge" id="swarm-peak-badge"></span>
        </div>
        <div id="concurrency-evo-wrap"></div>
      </div>

      <div class="panel top-gold" id="card-achievements" data-card-id="achievements">
        <div class="panel-head">
          <div class="panel-title">
            <span class="panel-icon" style="color:var(--gold)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="12" cy="8" r="6"/><path d="M15.477 12.89L17 22l-5-3-5 3 1.523-9.11"/></svg></span>
            <span id="ach-panel-title">2026 업적 배지 (Achievements)</span>
          </div>
        </div>
        <div class="ach-grid" id="achievements-grid"></div>
      </div>
    </div>
  </section>

  <!-- 5. PROVIDER DEEP CARDS + MONTHLY MODEL EVOLUTION -->
  <section class="capture-block" id="capture-subscriptions">
    <div class="sec-bar">
      <div class="sec-title">
        <span id="sub-sec-title">프로바이더 심층 비교 &amp; 2026 주력 모델 세대 교체 연대기</span>
        <span class="sec-badge" id="sub-sec-provs"></span>
      </div>
      <span class="sec-badge" id="sub-sec-kind">Multi-Backend Analytics</span>
    </div>
    <div class="grid-3-eq" id="sub-cards" data-card-id="providers" style="margin-bottom:14px;"></div>
    <div class="panel top-cyan" id="card-model-evo" data-card-id="model_evo">
      <div class="panel-head">
        <div class="panel-title">
          <span class="panel-icon" style="color:var(--cyan)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><rect x="3" y="3" width="18" height="18" rx="2"/><line x1="3" y1="9" x2="21" y2="9"/><line x1="3" y1="15" x2="21" y2="15"/></svg></span>
          <span>월별 주력 모델 세대 교체 연대기</span>
        </div>
        <span class="sec-badge">월별 토큰 점유율 100% 기준</span>
      </div>
      <div id="model-evo-wrap"></div>
    </div>
  </section>

  <!-- 6. HIGHLIGHTS + CALENDAR HEATMAP + 7x24 HEATMAP + CIRCADIAN -->
  <section class="capture-block" id="capture-highlights">
    <div class="grid-hl">
      <div class="panel top-purple" id="card-highlights" data-card-id="highlights">
        <div class="panel-head">
          <div class="panel-title">
            <span class="panel-icon" style="color:#c59cff"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M12 3l1.9 5.8L20 11l-6.1 2.2L12 19l-1.9-5.8L4 11l6.1-2.2z"/></svg></span>
            <span>주요 항목 (Highlights)</span>
          </div>
          <span class="sec-badge">익명화 실측</span>
        </div>
        <div class="hl-list" id="highlights-list"></div>
      </div>

      <div class="hm-stack">
        <div class="panel top-mint" id="card-cal-heatmap" data-card-id="cal_heatmap">
          <div class="panel-head">
            <div class="panel-title">
              <span class="panel-icon" style="color:var(--mint)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg></span>
              <span id="cal-panel-title">연간 일별 활동 히트맵</span>
              <span class="sec-badge" id="cal-summary-badge"></span>
            </div>
            <div class="cal-legend">
              <span>적음</span><span class="cal-swatch" style="background:#182032"></span><span class="cal-swatch" style="background:#1d4d3e"></span><span class="cal-swatch" style="background:#267e59"></span><span class="cal-swatch" style="background:#38b578"></span><span class="cal-swatch" style="background:#6ef2a9"></span><span>폭발</span>
            </div>
          </div>
          <div id="calendar-heatmap-wrap"></div>
        </div>

        <div class="panel top-gold" id="card-dow-heatmap" data-card-id="dow_heatmap">
          <div class="panel-head">
            <div class="panel-title">
              <span class="panel-icon" style="color:var(--gold)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15.5 14"/></svg></span>
              <span>요일 × 시간대 분포 (7×24) &amp; 평일·주말 생체리듬</span>
            </div>
            <span class="sec-badge" id="dow-peak-badge"></span>
          </div>
          <div id="dow-heatmap-wrap"></div>
          <div class="circ-grid" id="circadian-wrap"></div>
        </div>
      </div>
    </div>
  </section>

  <!-- 7. CONTEXT DEPTH + CACHE EFFICIENCY + SESSION PARETO + HUMAN SCALE -->
  <section class="capture-block" id="capture-context-sessions">
    <div class="sec-bar">
      <div class="sec-title">
        <span>컨텍스트 엔지니어링 · 캐시 효율 분포 · 세션 파레토 &amp; 인간 스케일 환산</span>
        <span class="sec-badge">Deep Workload Anatomy</span>
      </div>
      <span class="sec-badge">전수 호출 분포 분석</span>
    </div>
    <div class="grid-3-eq" style="margin-bottom:14px;">
      <div class="panel top-cyan" id="card-ctx-hist" data-card-id="ctx_hist">
        <div class="panel-head">
          <div class="panel-title"><span class="panel-icon" style="color:var(--cyan)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg></span><span>컨텍스트 깊이 분포</span></div>
          <span class="sec-badge" id="ctx-200k-badge"></span>
        </div>
        <div id="ctx-hist-wrap"></div>
      </div>
      <div class="panel top-mint" id="card-cache-hist" data-card-id="cache_hist">
        <div class="panel-head">
          <div class="panel-title"><span class="panel-icon" style="color:var(--mint)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4"/></svg></span><span>캐시 적중률 분포</span></div>
          <span class="sec-badge" id="cache-95-badge"></span>
        </div>
        <div id="cache-hist-wrap"></div>
      </div>
      <div class="panel top-purple" id="card-session-hist" data-card-id="session_hist">
        <div class="panel-head">
          <div class="panel-title"><span class="panel-icon" style="color:var(--indigo)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/></svg></span><span>세션 깊이 파레토 (호출 수)</span></div>
          <span class="sec-badge" id="pareto-badge"></span>
        </div>
        <div id="session-hist-wrap"></div>
      </div>
    </div>
    <div class="grid-4-eq" id="human-scale-cards" data-card-id="human_scale"></div>
  </section>

  <!-- 8. MODEL SPEED EVOLUTION + LATENCY + HTTP RELIABILITY + CLI VERSIONS -->
  <section class="capture-block" id="capture-speed-reliability">
    <div class="sec-bar">
      <div class="sec-title">
        <span id="speed-sec-title">모델 출력 속도 실측 · 응답 레이턴시 &amp; 신뢰성</span>
        <span class="sec-badge">Performance &amp; Throughput</span>
      </div>
      <span class="sec-badge">실측 Median / P90 tok/s</span>
    </div>
    <div class="grid-2-wide" id="speed-main-grid">
      <div class="panel top-cyan" id="card-speed-rank" data-card-id="speed_rank">
        <div class="panel-head">
          <div class="panel-title"><span class="panel-icon" style="color:var(--cyan)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M12 14l4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/></svg></span><span>모델별 출력 속도 랭킹 (Median · P90 tok/s)</span></div>
          <span class="sec-badge" id="speed-rank-badge">실측 추론 속도</span>
        </div>
        <div id="speed-rank-wrap"></div>
      </div>
      <div id="speed-right-col" style="display:flex;flex-direction:column;gap:14px;">
        <div class="panel top-gold" id="latency-panel" data-card-id="latency">
          <div class="panel-head">
            <div class="panel-title"><span class="panel-icon" style="color:var(--gold)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15 15"/></svg></span><span>응답 레이턴시 분포 &amp; HTTP 신뢰성</span></div>
            <span class="sec-badge" id="http-ok-badge"></span>
          </div>
          <div id="latency-http-wrap"></div>
        </div>
        <div class="panel top-orange" id="versions-panel" data-card-id="versions">
          <div class="panel-head">
            <div class="panel-title"><span class="panel-icon" style="color:var(--orange)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg></span><span>CLI 버전 업그레이드 연대기</span></div>
            <span class="sec-badge" id="ver-count-badge"></span>
          </div>
          <div id="versions-wrap"></div>
        </div>
      </div>
    </div>
  </section>

  <!-- 9. TOP TOOLS (+ 5-PILLAR TOOL DNA) + TOP MODELS -->
  <section class="capture-block" id="capture-tools-models">
    <div class="grid-tm" id="tm-grid">
      <div class="panel top-orange" id="tools-panel" data-card-id="tools_dna">
        <div class="panel-head">
          <div class="panel-title">
            <span class="panel-icon" style="color:var(--cyan)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/></svg></span>
            <span>Top tools &amp; 행동 DNA</span>
            <span class="sec-badge" id="tools-total-badge"></span>
            <span class="sec-badge" id="tools-burst-badge" style="color:var(--gold);border-color:rgba(245,185,66,0.35)"></span>
          </div>
          <div class="pill-tabs" id="tools-mode-tabs">
            <button class="pill-tab active" data-tmode="canonical">통합 카테고리</button>
            <button class="pill-tab" data-tmode="raw">원본 도구 Top 16</button>
          </div>
        </div>
        <div id="tool-dna-wrap"></div>
        <div id="tools-list"></div>
      </div>

      <div class="panel top-gold" id="card-models-rank" data-card-id="models_rank">
        <div class="panel-head">
          <div class="panel-title">
            <span class="panel-icon" style="color:var(--gold)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg></span>
            <span>Top models (전체 랭킹)</span>
          </div>
          <span class="sec-badge" id="models-count-badge"></span>
        </div>
        <div id="models-list"></div>
      </div>
    </div>
  </section>

  <!-- 10. HARNESS TELEMETRY + QUOTA + INTERACTIVE ROI / HOMELAB ELECTRICITY SIMULATOR -->
  <section class="capture-block" id="capture-telemetry">
    <div class="sec-bar">
      <div class="sec-title">
        <span id="tel-sec-title">비용 환산 · 구독제 / 로컬 홈랩 전기세 ROI 분석</span>
        <span class="sec-badge" id="tel-sec-badge">Interactive Value Simulator</span>
      </div>
      <span class="sec-badge">100% READ-ONLY Local Telemetry</span>
    </div>
    <div class="grid-4-eq" id="tel-cards" data-card-id="tel_cards" style="margin-bottom:14px;"></div>
    <div class="grid-tel-bottom" id="tel-bottom-grid">
      <div class="panel top-mint" id="quota-panel" data-card-id="quota">
        <div class="panel-head">
          <div class="panel-title"><span class="panel-icon" style="color:var(--mint)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M22 12h-4l-3 9L9 3l-3 9H2"/></svg></span><span>구독 쿼터 일별 최저 잔여율 추이 (AGY · Codex)</span></div>
          <div class="legend-inline">
            <span class="leg-item"><span class="leg-dot" style="background:var(--sky)"></span>AGY 5h</span>
            <span class="leg-item"><span class="leg-dot" style="background:var(--indigo)"></span>AGY Weekly</span>
            <span class="leg-item"><span class="leg-dot" style="background:var(--mint)"></span>Codex Weekly</span>
          </div>
        </div>
        <div id="quota-chart-wrap"></div>
      </div>

      <div class="panel top-gold api-est-only" id="api-est-panel" data-card-id="roi">
        <div class="panel-head">
          <div class="panel-title"><span class="panel-icon" style="color:var(--gold)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><line x1="12" y1="1" x2="12" y2="23"/><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/></svg></span><span id="roi-panel-title">API 환산 &amp; 비용 효율 시뮬레이터</span></div>
          <div class="pill-tabs no-screenshot" id="roi-mode-tabs">
            <button class="pill-tab" data-roimode="sub">구독제 ROI</button>
            <button class="pill-tab" data-roimode="local">로컬 전기세</button>
            <button class="pill-tab" data-roimode="api">API 실지출</button>
          </div>
        </div>
        <div id="api-est-body"></div>
      </div>
    </div>
  </section>

  <footer class="footer" id="footer-notes"></footer>
</div>

<!-- Floating Card Picker Dock -->
<div class="studio-dock hidden no-screenshot" id="studio-dock">
  <span class="dock-count" id="dock-count">선택 0개</span>
  <button class="st-btn" data-quick-preset="community">커뮤니티 추천</button>
  <button class="st-btn" data-quick-preset="homelab">홈랩 자랑</button>
  <button class="st-btn" data-quick-preset="core3">핵심 3장</button>
  <button class="st-btn" id="dock-clear-btn">비우기</button>
  <button class="dock-cta" id="dock-open-studio">🎨 배치·미리보기 &amp; 이미지 뽑기</button>
  <button class="st-btn" id="dock-close-btn">선별 종료</button>
</div>

<!-- Card Export Studio Modal -->
<div class="studio-modal hidden no-screenshot" id="studio-modal">
  <div class="studio-shell">
    <div class="studio-head">
      <div class="studio-head-title">
        <span>📸 카드 선별 · 정렬 &amp; 고화질 이미지 내보내기 스튜디오</span>
        <span class="sec-badge" id="studio-head-badge">커뮤니티·블로그 최적화</span>
      </div>
      <div style="display:flex;gap:8px;align-items:center;">
        <button class="st-btn" id="studio-back-pick">← 본문에서 카드 더 고르기</button>
        <button class="st-btn" id="studio-close-btn">닫기 (ESC)</button>
      </div>
    </div>

    <div class="studio-body">
      <div class="studio-side">
        <div class="st-box">
          <div class="st-box-head">
            <span>1. 추천 조합 프리셋</span>
            <button class="sel-mini rm" id="st-clear-all">전체 해제</button>
          </div>
          <div class="st-chip-row" id="st-card-presets">
            <button class="st-btn gold" data-card-preset="community">커뮤니티 추천</button>
            <button class="st-btn" data-card-preset="core3">핵심 3장</button>
            <button class="st-btn mint" data-card-preset="homelab">로컬 홈랩</button>
            <button class="st-btn" data-card-preset="hardcore">하드코어 스탯</button>
            <button class="st-btn" data-card-preset="all">전체 담기</button>
          </div>
        </div>

        <div class="st-box">
          <div class="st-box-head">
            <span>2. 판형 · 정렬 · 화질 설정</span>
            <span class="mono" id="st-width-val" style="color:#fff">900px</span>
          </div>
          <div class="st-chip-row" id="st-layout-presets" style="margin-bottom:6px;">
            <button class="st-btn active" data-lpreset="community" title="PC 웹·모바일 모두 글씨가 크고 선명하게 읽히는 공용 권장 폭">PC·모바일 공용 (900px)</button>
            <button class="st-btn" data-lpreset="community2" title="PC 웹 2단 대시보드용 (모바일에서는 글씨가 다소 작을 수 있음)">PC 2단 (1080px)</button>
            <button class="st-btn" data-lpreset="mobile" title="스마트폰 세로 화면에 꽉 차는 큰 글씨">모바일 전용 (740px)</button>
            <button class="st-btn" data-lpreset="wide" title="데스크톱 와이드 포스터">와이드 (1360px)</button>
          </div>
          <div class="st-row">
            <span style="min-width:52px">가로 폭</span>
            <input type="range" id="st-width-slider" min="680" max="1560" step="20" value="900" />
          </div>
          <div class="st-row">
            <span>열 배치</span>
            <div class="st-chip-row">
              <button class="st-btn active" data-st-cols="1">1단 세로 (큰 글씨)</button>
              <button class="st-btn" data-st-cols="2">2단 스마트</button>
            </div>
          </div>
          <div class="st-row">
            <span>카드 정렬</span>
            <div class="st-chip-row">
              <button class="st-btn active" data-st-sort="auto">✨ 자동 정렬</button>
              <button class="st-btn" data-st-sort="manual">✋ 직접 순서</button>
              <button class="st-btn mint" id="st-apply-autosort" title="현재 목록에 자동 스토리·짝맞춤 순서를 적용하고 수동 미세조정 상태로 전환">정렬 적용</button>
            </div>
          </div>
          <div class="st-row" id="st-orphan-row">
            <label class="st-check"><input type="checkbox" id="st-orphan-expand" checked /> 2단에서 홀로 남은 카드 자동 전폭 채움</label>
          </div>
          <div class="st-row">
            <span>간격 / 여백</span>
            <div class="st-chip-row">
              <button class="st-btn" data-st-gap="10">촘촘</button>
              <button class="st-btn active" data-st-gap="16">보통</button>
              <button class="st-btn" data-st-gap="24">여유</button>
            </div>
          </div>
          <div class="st-row">
            <span>해상도 배율</span>
            <div class="st-chip-row">
              <button class="st-btn" data-st-scale="1.5" title="가벼운 용량">1.5× 경량</button>
              <button class="st-btn active" data-st-scale="2" title="웹·모바일 공유 시 다운샘플링·재압축 손실이 가장 적은 최적 화질">2× 웹·모바일 최적</button>
              <button class="st-btn" data-st-scale="3" title="4K 원본 보관·인쇄용 (커뮤니티 업로드 시 과다 축소될 수 있음)">3× 4K 보관용</button>
            </div>
          </div>
          <div class="st-row">
            <span>파일 포맷</span>
            <div class="st-chip-row">
              <button class="st-btn active" data-st-fmt="png">PNG (무손실)</button>
              <button class="st-btn" data-st-fmt="webp">WebP (경량)</button>
            </div>
          </div>
          <div class="st-row">
            <span>분할 방식</span>
            <div class="st-chip-row">
              <button class="st-btn" data-st-split="1">1장 통짤</button>
              <button class="st-btn" data-st-split="2" title="선택한 카드를 순서 유지하며 높이 기준으로 2장 균등 분할">2장 균등</button>
              <button class="st-btn" data-st-split="3" title="높이 기준 3장 균등 분할">3장 균등</button>
              <button class="st-btn" data-st-split="4" title="높이 기준 4장 균등 분할">4장 균등</button>
              <button class="st-btn active" data-st-split="auto" title="2200px 기준 적정 장수를 계산해 모든 장을 균등 분할">자동 균등</button>
            </div>
          </div>
          <div class="st-row" style="margin-top:8px;">
            <label class="st-check"><input type="checkbox" id="st-show-header" /> 상단 제목</label>
            <input type="text" id="st-header-title" value="2026 AI Wrapped — 핵심 결산" placeholder="커스텀 제목" />
          </div>
          <div class="st-row">
            <label class="st-check"><input type="checkbox" id="st-show-footer" checked /> 하단 날짜·Privacy Clean 워터마크 표시</label>
          </div>
        </div>

        <div class="st-box">
          <div class="st-box-head">
            <span>3. 선택 카드 순서 · 개별 폭 조정 (<span id="st-sel-count">0</span>)</span>
            <span style="font-size:10px;color:var(--text-3)">드래그 또는 ↑↓</span>
          </div>
          <div class="sel-list" id="st-sel-list"></div>
        </div>

        <div class="st-box">
          <div class="st-box-head">
            <span>4. 전체 카드 추가 / 제거</span>
            <span style="font-size:10px;color:var(--text-3)" id="st-avail-count"></span>
          </div>
          <div class="cat-palette" id="st-cat-palette"></div>
        </div>
      </div>

      <div class="studio-main">
        <div class="studio-bar">
          <div id="st-dim-info" class="mono">출력 크기 계산 중...</div>
          <div class="st-chip-row">
            <span style="font-size:11px;color:var(--text-3);align-self:center;">미리보기 줌</span>
            <button class="st-btn active" data-st-zoom="fit">자동 맞춤</button>
            <button class="st-btn" data-st-zoom="1">100%</button>
            <button class="st-btn" data-st-zoom="0.75">75%</button>
            <button class="st-btn" data-st-zoom="0.55">55%</button>
          </div>
        </div>
        <div class="studio-preview-scroll" id="st-preview-scroll">
          <div class="studio-preview-frame" id="st-preview-frame"></div>
        </div>
        <div class="studio-footer-bar">
          <div class="studio-status" id="st-status">원하는 카드를 고르고 저장 버튼을 누르세요.</div>
          <div class="studio-actions">
            <button class="st-btn" id="st-copy-cli" title="Playwright CLI로 동일 레이아웃 초고화질 캡처">⌨️ CLI 명령 복사</button>
            <button class="st-btn" id="st-copy-img" title="1장 합본을 클립보드로 복사">📋 클립보드 복사</button>
            <button class="st-btn gold" id="st-dl-individual">📚 카드별 개별 저장</button>
            <button class="dock-cta" id="st-dl-board">📥 이미지 저장</button>
          </div>
        </div>
      </div>
    </div>
  </div>
</div>

<div id="export-measure-host"></div>
<div id="cli-board-stage" class="hidden"></div>
<div class="studio-toast hidden" id="studio-toast"></div>

<script id="stats-data" type="application/json">__STATS_JSON__</script>
<script>
(() => {
  const DATA = JSON.parse(document.getElementById("stats-data").textContent);

  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, c => ({ "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;" }[c]));
  const hexToRgba = (hex, a) => {
    const m = /^#?([0-9a-f]{6})$/i.exec(hex || "#58a6ff");
    if (!m) return `rgba(88,166,255,${a})`;
    const n = parseInt(m[1], 16);
    return `rgba(${(n>>16)&255},${(n>>8)&255},${n&255},${a})`;
  };

  const DEFAULT_PROV_CATALOG = {
    cc:         { name: "Claude Code",   short: "CC",         color: "#f0883e", kind: "subscription" },
    agy:        { name: "Antigravity",   short: "AGY",        color: "#58a6ff", kind: "subscription" },
    codex:      { name: "Codex CLI",     short: "Codex",      color: "#4cd48c", kind: "subscription" },
    opencode:   { name: "OpenCode",      short: "OpenCode",   color: "#a371f7", kind: "agent" },
    cline:      { name: "Cline / Roo",   short: "Cline/Roo",  color: "#f778ba", kind: "agent" },
    lmstudio:   { name: "LM Studio",     short: "LM Studio",  color: "#56c4f5", kind: "local" },
    openwebui:  { name: "Open WebUI",    short: "OpenWebUI",  color: "#3fb950", kind: "local" },
    local:      { name: "Local LLM",     short: "Local",      color: "#39d353", kind: "local" },
    openrouter: { name: "OpenRouter",    short: "OpenRouter", color: "#f5b942", kind: "api" },
    deepseek:   { name: "DeepSeek API",  short: "DeepSeek",   color: "#4d8eff", kind: "api" },
    litellm:    { name: "LiteLLM Proxy", short: "LiteLLM",    color: "#d2a8ff", kind: "gateway" },
  };
  const FALLBACK_COLORS = ["#f0883e", "#58a6ff", "#4cd48c", "#a371f7", "#f778ba", "#f5b942", "#56c4f5", "#9ce04b"];

  // Build unified dynamic provider registry (100% backward compatible with v1 JSON)
  const rawProviders = DATA.summaries.full_2026.providers || {};
  const metaOrder = Array.isArray(DATA.meta?.provider_order) && DATA.meta.provider_order.length
    ? DATA.meta.provider_order
    : Object.keys(rawProviders).filter(k => (rawProviders[k]?.total || 0) > 0);
  const ACTIVE_PROVS = metaOrder.filter(k => rawProviders[k] && rawProviders[k].total > 0);
  if (!ACTIVE_PROVS.length) ACTIVE_PROVS.push(...Object.keys(rawProviders).slice(0, 3));

  const PROV_META = {};
  const allKnownKeys = [...new Set([...ACTIVE_PROVS, ...Object.keys(rawProviders), "cc", "agy", "codex"])];
  allKnownKeys.forEach((k, idx) => {
    const fromMeta = DATA.meta?.provider_meta?.[k];
    const fromCat = DEFAULT_PROV_CATALOG[k];
    PROV_META[k] = {
      name: fromMeta?.name || fromCat?.name || k.toUpperCase(),
      short: fromMeta?.short || fromCat?.short || k.slice(0, 10),
      color: fromMeta?.color || fromCat?.color || FALLBACK_COLORS[idx % FALLBACK_COLORS.length],
      kind: fromMeta?.kind || fromCat?.kind || "custom",
      range: fromMeta?.range || "",
    };
  });

  const IS_SUB_ONLY = ACTIVE_PROVS.every(k => PROV_META[k].kind === "subscription");
  const HAS_LOCAL = ACTIVE_PROVS.some(k => ["local", "agent", "gateway"].includes(PROV_META[k].kind));
  const HAS_ACTUAL_USD = (DATA.summaries.full_2026.totals.actual_usd || 0) > 0;
  const HAS_HOURLY = DATA.meta?.has_hourly_timestamps !== false;

  const defaultRoiMode = HAS_LOCAL && !IS_SUB_ONLY ? "local" : (HAS_ACTUAL_USD && !IS_SUB_ONLY ? "api" : "sub");
  const initSubSpend = {};
  ACTIVE_PROVS.forEach(k => { initSubSpend[k] = k === "cc" ? 2200 : (k === "agy" ? 250 : (k === "codex" ? 200 : 0)); });
  const initHours = Math.max(1, Math.round((DATA.highlights?.active_hours_pg?.total_hours || 100) + (DATA.highlights?.active_hours_pg?.cc_archive_hours || 0)));

  const state = {
    mode: "full_2026",
    provider: "all",
    trendSpan: "week",
    trendMetric: "provider",
    toolsMode: "canonical",
    roiMode: defaultRoiMode,
    showApiEst: true,
    screenshotMode: false,
    subSpend: initSubSpend,
    localWatts: 350,
    kwhKrw: 200,
    fxKrw: 1400,
    localHours: initHours,
  };

  if (!DATA.meta?.cc_archive_available) {
    const mg = document.getElementById("mode-ctrl-group");
    if (mg) mg.classList.add("hidden");
  }

  const DOW_KO = ["월", "화", "수", "목", "금", "토", "일"];
  const DOW_EN = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

  const MODEL_COLORS = {
    "claude-opus-5-5": "#f0883e", "claude-opus-4-6": "#d96b27", "claude-opus-4-7": "#e89b48",
    "claude-opus-4-8": "#f5b942", "claude-opus-5": "#e07b54", "claude-fable-5-2": "#eb6aa8",
    "claude-fable-5-1": "#c95bb8", "claude-fable-5": "#9e5ce6", "gemini-4-neon-xhigh": "#58a6ff",
    "gemini-4-carbon-high": "#56c4f5", "gpt-6.3-astra": "#4cd48c", "gpt-5.4": "#4cd48c",
    "claude-haiku-4-5-20251001": "#7e8ca4", "claude-sonnet-5": "#8b7cf6", "other": "#465166",
  };
  const MODEL_HASH_PALETTE = ["#58a6ff", "#4cd48c", "#f5b942", "#a371f7", "#eb6aa8", "#56c4f5", "#f0883e", "#9ce04b", "#d2a8ff", "#3fb950", "#ff7b72", "#79c0ff"];
  const modelColor = (m) => {
    if (MODEL_COLORS[m]) return MODEL_COLORS[m];
    const lm = String(m || "").toLowerCase();
    if (lm.includes("deepseek-r1") || lm.includes("reasoner")) return "#4d8eff";
    if (lm.includes("deepseek")) return "#56c4f5";
    if (lm.includes("qwen")) return "#a371f7";
    if (lm.includes("glm")) return "#4cd48c";
    if (lm.includes("llama")) return "#f0883e";
    if (lm.includes("gemma")) return "#eb6aa8";
    if (lm.includes("kimi") || lm.includes("minimax")) return "#f5b942";
    let h = 0;
    for (let i = 0; i < lm.length; i++) h = ((h << 5) - h + lm.charCodeAt(i)) | 0;
    return MODEL_HASH_PALETTE[Math.abs(h) % MODEL_HASH_PALETTE.length];
  };
  const shortModel = (m) => String(m || "")
    .replace(/^[^/]+\//, "")
    .replace(/\.gguf$/i, "")
    .replace("claude-", "")
    .replace("-20251001", "")
    .replace("gemini-4-", "g4-")
    .replace("gpt-6.3-", "");

  const fmtInt = (n) => Math.round(n || 0).toLocaleString("en-US");
  const fmtTok = (n, forceM = false) => {
    const v = Number(n || 0);
    if (forceM) return (v / 1e6).toLocaleString("en-US", { maximumFractionDigits: 1, minimumFractionDigits: 1 }) + "M";
    if (v >= 1e9) return (v / 1e9).toFixed(2) + "B";
    if (v >= 1e6) return (v / 1e6).toFixed(1) + "M";
    if (v >= 1e3) return (v / 1e3).toFixed(1) + "K";
    return String(Math.round(v));
  };
  const fmtCount = (n) => {
    const v = Number(n || 0);
    if (v >= 1e6) return (v / 1e6).toFixed(2) + "M";
    if (v >= 1e3) return (v / 1e3).toFixed(1) + "k";
    return String(Math.round(v));
  };
  const fmtUsd = (n) => {
    const v = Number(n || 0);
    if (v > 0 && v < 100) return "$" + v.toFixed(2);
    return "$" + Math.round(v).toLocaleString("en-US");
  };
  const fmtKrwApprox = (usd) => {
    const krw = (usd || 0) * state.fxKrw;
    if (krw >= 1e8) return "약 " + (krw / 1e8).toFixed(2) + "억 원";
    if (krw >= 1e4) return "약 " + Math.round(krw / 1e4).toLocaleString("en-US") + "만 원";
    return "약 " + Math.round(krw).toLocaleString("en-US") + "원";
  };

  const ZERO_DAY = { calls:0, sessions:0, uncached_in:0, cache_write:0, cache_read:0, output:0, total:0 };
  const getDayProv = (d, pk, includeArch) => {
    if (pk === "cc" && !includeArch && d.cc_source === "archive") return ZERO_DAY;
    return d.by_provider?.[pk] || d[pk] || ZERO_DAY;
  };
  const getBucketProvVal = (b, pk) => {
    if (b.by_provider && b.by_provider[pk] !== undefined) return b.by_provider[pk];
    if (b[`${pk}_total`] !== undefined) return b[`${pk}_total`];
    if (b[pk] !== undefined) return b[pk];
    return 0;
  };
  const getOverallSpeed = () => {
    const sr = DATA.speed_and_reasoning || {};
    if (sr.overall?.med_tps) return sr.overall;
    if (sr.cc?.med_tps) return { med_tps: sr.cc.med_tps, p90_tps: sr.cc.p90_tps, samples: sr.cc.samples };
    for (const pk of ACTIVE_PROVS) {
      const sp = sr.by_provider?.[pk] || sr[pk];
      if (sp?.med_tps) return sp;
    }
    return null;
  };

  function buildControlBar() {
    const grp = document.getElementById("prov-ctrl-group");
    if (!grp) return;
    const lbl = IS_SUB_ONLY ? "구독" : "소스";
    const allLbl = ACTIVE_PROVS.length > 1 ? `${ACTIVE_PROVS.length}축 통합` : "전체";
    grp.innerHTML = `<span class="ctrl-label">${lbl}</span>`
      + `<button class="seg-btn ${state.provider === "all" ? "active" : ""}" data-prov="all">${allLbl}</button>`
      + ACTIVE_PROVS.map(k => {
        const m = PROV_META[k], isAct = state.provider === k;
        const st = isAct ? `style="background:${hexToRgba(m.color, 0.22)};border-color:${hexToRgba(m.color, 0.65)}"` : "";
        return `<button class="seg-btn ${isAct ? "active" : ""}" data-prov="${esc(k)}" ${st}>${esc(m.name)}</button>`;
      }).join("");
    grp.querySelectorAll("[data-prov]").forEach(btn => btn.addEventListener("click", () => {
      state.provider = btn.dataset.prov;
      buildControlBar();
      renderAll();
    }));

    const mProvBtn = document.getElementById("trend-metric-prov-btn");
    if (mProvBtn) mProvBtn.textContent = IS_SUB_ONLY ? `${ACTIVE_PROVS.length}축 구독별` : "소스별";
    const legHtml = ACTIVE_PROVS.map(k => `<span class="leg-item"><span class="leg-dot" style="background:${PROV_META[k].color}"></span>${esc(PROV_META[k].short)}</span>`).join("");
    const ml = document.getElementById("monthly-legend");
    if (ml) ml.innerHTML = ACTIVE_PROVS.map(k => `<span class="leg-item"><span class="leg-dot" style="background:${PROV_META[k].color}"></span>${esc(PROV_META[k].name)}</span>`).join("");
    const rl = document.getElementById("radar-legend");
    if (rl) rl.innerHTML = legHtml;
  }

  function getFilteredDaily() {
    const includeArch = state.mode === "full_2026";
    return DATA.daily_series.map((d) => {
      const by_provider = {};
      for (const pk of ACTIVE_PROVS) by_provider[pk] = getDayProv(d, pk, includeArch);
      let sel;
      if (state.provider === "all") {
        sel = { calls:0, sessions:0, uncached_in:0, cache_write:0, cache_read:0, output:0, total:0 };
        for (const pk of ACTIVE_PROVS) {
          const p = by_provider[pk];
          sel.calls += p.calls; sel.sessions += p.sessions;
          sel.uncached_in += p.uncached_in; sel.cache_write += p.cache_write;
          sel.cache_read += p.cache_read; sel.output += p.output; sel.total += p.total;
        }
      } else {
        sel = by_provider[state.provider] || ZERO_DAY;
      }
      return { date: d.date, dow: d.dow, week: d.week, quarter: d.quarter, cc_source: d.cc_source, by_provider, sel, med_tps: d.med_tps };
    });
  }
  function getScopeSummary() {
    const base = DATA.summaries[state.mode];
    return state.provider === "all" ? base.totals : (base.providers[state.provider] || base.totals);
  }
  function getMonthlySparks(daily) {
    const byYm = new Map();
    for (const d of daily) {
      const ym = d.date.slice(0, 7);
      if (state.mode === "pg_only" && DATA.meta.cc_archive_available && ym < `${DATA.meta.year}-04`) continue;
      let m = byYm.get(ym);
      if (!m) { m = { ym, total:0, output:0, cache_read:0, cache_write:0, uncached_in:0, calls:0, tpsSum:0, tpsN:0 }; byYm.set(ym, m); }
      m.total += d.sel.total; m.output += d.sel.output; m.cache_read += d.sel.cache_read;
      m.cache_write += d.sel.cache_write; m.uncached_in += d.sel.uncached_in; m.calls += d.sel.calls;
      if (d.med_tps) { m.tpsSum += d.med_tps; m.tpsN += 1; }
    }
    const vals = [...byYm.values()];
    const firstNonZero = vals.findIndex(v => v.total > 0);
    return (firstNonZero >= 0 ? vals.slice(firstNonZero) : vals).map((m) => {
      const inp = m.uncached_in + m.cache_write + m.cache_read;
      return { ...m, cache_hit: inp > 0 ? (m.cache_read * 100 / inp) : 0, med_tps: m.tpsN > 0 ? (m.tpsSum / m.tpsN) : 0 };
    });
  }
  function renderSpark(values, color, forceMax = null) {
    const valid = values.filter(v => v !== null && v !== undefined && v > 0);
    const maxV = forceMax || Math.max(...valid, 1);
    let peakIdx = -1, peakVal = -1;
    values.forEach((v, i) => { if (v !== null && v !== undefined && v >= peakVal && v > 0) { peakVal = v; peakIdx = i; } });
    return `<div class="kpi-spark">${values.map((v, i) => {
      if (v === null || v === undefined || v <= 0)
        return `<div class="spark-bar" style="height:10%;background:rgba(255,255,255,0.14);opacity:0.35"></div>`;
      const h = Math.max(12, Math.round((v / maxV) * 100));
      return `<div class="${i === peakIdx || i === values.length - 1 ? "spark-bar peak" : "spark-bar"}" style="height:${h}%;background:${color}"></div>`;
    }).join("")}</div>`;
  }

  /* 0. ONE-SHOT SUMMARY POSTER */
  function renderPoster() {
    const sum = DATA.summaries[state.mode];
    const t = sum.totals, p = sum.providers, arch = DATA.archetype;
    const peakConc = DATA.highlights.concurrency_top5[0]?.concurrent_sessions || 0;
    const totalHours = Math.round(DATA.highlights.active_hours_pg.total_hours + (state.mode === "full_2026" ? (DATA.highlights.active_hours_pg.cc_archive_hours || 0) : 0));
    const monthly = sum.monthly;
    const maxM = Math.max(...monthly.map(m => m.total), 1);
    const ovSpd = getOverallSpeed();

    const miniBars = `<svg viewBox="0 0 430 120" width="100%" style="display:block">
      ${monthly.map((m, i) => {
        const sw = 420 / Math.max(monthly.length, 1), bw = Math.min(26, sw * 0.65);
        const cx = 5 + i * sw + sw / 2, x = cx - bw / 2;
        let y = 98, rects = "";
        ACTIVE_PROVS.forEach(pk => {
          const v = getBucketProvVal(m, pk);
          if (v <= 0) return;
          const h = Math.max(1.5, (v / maxM) * 84);
          y -= h;
          rects += `<rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${bw.toFixed(1)}" height="${h.toFixed(1)}" rx="3" fill="${PROV_META[pk].color}"/>`;
        });
        return rects + `<text x="${cx.toFixed(1)}" y="114" text-anchor="middle" fill="#8290a8" font-size="9.5" font-weight="700" class="num">${parseInt(m.ym.slice(5),10)}월</text>`;
      }).join("")}
    </svg>`;

    const activeProvHtml = ACTIVE_PROVS
      .map(k => `<span style="color:${PROV_META[k].color}">${esc(PROV_META[k].short)} ${p[k].share_pct.toFixed(1)}%</span>`).join(" · ");
    const peakMonthly = monthly.length ? monthly.reduce((a,b)=>b.total>a.total?b:a, monthly[0]) : null;
    const editionKind = IS_SUB_ONLY ? "SUBSCRIPTION EDITION" : (HAS_LOCAL ? "HOMELAB & UNIVERSAL EDITION" : "MULTI-BACKEND EDITION");
    const axisLabel = ACTIVE_PROVS.length === 1 ? `${PROV_META[ACTIVE_PROVS[0]].name.toUpperCase()} EDITION` : `${ACTIVE_PROVS.length}-AXIS ${editionKind}`;
    const stat2Right = DATA.tools.total_tool_calls > 0 ? `/ ${fmtCount(DATA.tools.total_tool_calls)}` : (ovSpd ? `· ${ovSpd.med_tps} t/s` : `· ${fmtInt(t.sessions)}세션`);
    const stat2Lbl = DATA.tools.total_tool_calls > 0 ? "모델 호출 / 도구 호출" : (ovSpd ? "모델 호출 / 추론 속도" : "모델 호출 / 세션");
    const stat4Val = peakConc > 0 ? `${fmtTok(sum.busiest_day_tokens.total)} <span style="font-size:13px;color:var(--indigo)">/ ${peakConc}세션</span>` : `${fmtTok(sum.busiest_day_tokens.total)} <span style="font-size:13px;color:var(--indigo)">(${sum.busiest_day_tokens.date?.slice(5) || "-"})</span>`;
    const stat4Lbl = peakConc > 0 ? "최고 일간 / 최대 동시" : "최고 일간 기록";

    document.getElementById("poster-card").innerHTML = `
      <div class="poster-top">
        <div>
          <div class="poster-kicker">${DATA.meta.year} AI WRAPPED · ${esc(axisLabel)}</div>
          <div class="poster-big num">${fmtTok(t.total)} <span style="font-size:26px;font-weight:800">TOKENS</span></div>
          <div style="font-size:13px;color:var(--text-2);margin-top:6px;font-weight:600" class="num">
            ${t.first_date} ~ ${t.last_date} &nbsp;·&nbsp; ${activeProvHtml}
          </div>
        </div>
        <div class="poster-arch">
          <div class="poster-tier">${esc(arch.badge)}</div>
          <div class="poster-title">${esc(arch.title)}</div>
          <div class="poster-sub">${esc(arch.subtitle)}</div>
        </div>
      </div>

      <div class="poster-axis-bar">
        ${ACTIVE_PROVS.map(k => `<div style="width:${p[k].share_pct}%;background:${PROV_META[k].color}"></div>`).join("")}
      </div>

      <div class="poster-mid">
        <div class="poster-stats">
          <div class="poster-stat"><div class="poster-stat-k">활성일 / 최장 스트릭</div><div class="poster-stat-v num">${t.active_days}일 <span style="font-size:13px;color:var(--orange)">(${sum.streaks.longest_days}d🔥)</span></div></div>
          <div class="poster-stat"><div class="poster-stat-k">${stat2Lbl}</div><div class="poster-stat-v num">${fmtCount(t.calls)} <span style="font-size:13px;color:var(--sky)">${stat2Right}</span></div></div>
          <div class="poster-stat"><div class="poster-stat-k">캐시 적중률 / 출력</div><div class="poster-stat-v num" style="color:var(--mint)">${t.cache_hit_pct.toFixed(1)}% <span style="font-size:13px;color:var(--pink)">/ ${fmtTok(t.output)}</span></div></div>
          <div class="poster-stat"><div class="poster-stat-k">${stat4Lbl}</div><div class="poster-stat-v num">${stat4Val}</div></div>
          <div class="poster-stat"><div class="poster-stat-k">추정 총 가동 시간</div><div class="poster-stat-v num">~${fmtInt(totalHours)}h <span style="font-size:13px;color:var(--text-2)">(${fmtInt(t.sessions)}세션)</span></div></div>
          <div class="poster-stat"><div class="poster-stat-k">출력 도서 환산 / Q4 비중</div><div class="poster-stat-v num">~${fmtInt(t.output/1e5)}권 <span style="font-size:13px;color:var(--gold)">/ ${sum.quarters.find(q=>q.quarter==="Q4")?.share_pct||0}%</span></div></div>
        </div>
        <div style="background:rgba(255,255,255,0.025);border:1px solid rgba(255,255,255,0.06);border-radius:14px;padding:10px 12px;">
          <div style="display:flex;justify-content:space-between;font-size:11px;font-weight:700;color:var(--text-2);margin-bottom:4px">
            <span>월별 토큰 추이</span>
            <span class="num" style="color:var(--gold)">${peakMonthly ? `피크 ${parseInt(peakMonthly.ym.slice(5),10)}월 ${fmtTok(maxM)}` : ""}</span>
          </div>
          ${miniBars}
        </div>
      </div>

      <div class="poster-badges">
        ${arch.achievements.map(a => `
          <div class="p-badge ${a.unlocked ? "" : "locked"}">
            <span class="p-badge-dot" style="background:${a.color}"></span>
            <div style="min-width:0"><div class="p-badge-t">${esc(a.title)}</div><div class="p-badge-d num">${esc(a.desc)}</div></div>
          </div>
        `).join("")}
      </div>
    `;
  }

  /* 1. HERO + 8 KPIs + TREND + COMPOSITION */
  function renderHero(daily) {
    const s = getScopeSummary(), sum = DATA.summaries[state.mode];
    const peakDay = daily.reduce((best, d) => (d.sel.total > best.total ? { date: d.date, total: d.sel.total, calls: d.sel.calls } : best), { date: "-", total: 0, calls: 0 });
    const peakConc = DATA.highlights.concurrency_top5[0] || { concurrent_sessions: 0 };
    const totalHours = Math.round(DATA.highlights.active_hours_pg.total_hours + (state.mode === "full_2026" ? (DATA.highlights.active_hours_pg.cc_archive_hours || 0) : 0));
    const provNamesShort = ACTIVE_PROVS.map(k => PROV_META[k].short).join(" · ");
    const scopeTitle = state.provider === "all"
      ? `${DATA.meta.year} 연간 총결산 · ${provNamesShort} (${ACTIVE_PROVS.length}축 통합)`
      : `${DATA.meta.year} 연간 결산 · ${PROV_META[state.provider].name}`;
    const q4 = sum.quarters.find(q => q.quarter === "Q4");
    const ovSpd = getOverallSpeed();
    const heroEl = document.getElementById("hero-banner");
    heroEl.classList.toggle("homelab-theme", HAS_LOCAL && !IS_SUB_ONLY);

    const costChip = (s.actual_usd || 0) > 0
      ? `실지출 ${fmtUsd(s.actual_usd)} (API 정가 ~${fmtUsd(s.api_usd_est)})`
      : `API 환산 ~${fmtUsd(s.api_usd_est)}`;

    heroEl.innerHTML = `
      <div class="hero-left">
        <div class="hero-eyebrow"><span>${esc(scopeTitle)}</span><span class="hero-tag">${s.first_date || "-"} ~ ${s.last_date || "-"}</span></div>
        <div class="hero-big">
          <span class="hero-number num">${fmtTok(s.total)}</span><span class="hero-unit">토큰</span>
          <span style="font-size:15px;font-weight:700;opacity:0.86;margin-left:4px;" class="num">(${fmtTok(s.total, true)})</span>
        </div>
        <div class="hero-sub num">출력 ${fmtTok(s.output)} · ${fmtCount(s.calls)} 모델 호출 · 캐시 적중 ${s.cache_hit_pct.toFixed(1)}% · 총 ${fmtInt(s.sessions)} 세션 · Q4 집중도 ${q4 ? q4.share_pct : 0}%</div>
        <div class="hero-pills">
          <span class="hero-pill num"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/></svg>활성 ${s.active_days}일</span>
          <span class="hero-pill num"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M3 3v18h18"/><path d="M7 14l4-4 4 4 5-6"/></svg>일평균 ${fmtTok(s.daily_avg_tokens)}</span>
          ${ovSpd?.med_tps ? `<span class="hero-pill num"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>중앙값 ${ovSpd.med_tps} tok/s</span>` : ""}
          <span class="hero-pill num"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z"/></svg>최장 ${sum.streaks.longest_days}일 연속</span>
          <span class="hero-pill num"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>추정 가동 ~${fmtInt(totalHours)}h</span>
        </div>
      </div>
      <div class="hero-right">
        <div>
          <div class="hero-live-top"><span class="hero-dot"></span><svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.4"><path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z"/></svg><span class="hero-right-num num">${fmtTok(peakDay.total)}</span></div>
          <div class="hero-right-sub num">일 최고 토큰 · ${peakDay.date}</div>
          <div class="hero-right-meta num">${fmtInt(peakDay.calls)}회 호출${peakConc.concurrent_sessions > 0 ? ` · 최대 동시 ${peakConc.concurrent_sessions} 세션` : ""}</div>
        </div>
        <div class="hero-right-chips">
          ${ACTIVE_PROVS.map(k => `<span class="hero-chip-sm">${esc(PROV_META[k].short)} ${sum.providers[k].share_pct.toFixed(1)}%</span>`).join("")}
          <span class="hero-chip-sm api-est-only">${costChip}</span>
        </div>
      </div>
    `;
  }

  function renderKPIs(daily) {
    const s = getScopeSummary(), sparks = getMonthlySparks(daily), totalIn = s.total_input || 1;
    const sr = DATA.speed_and_reasoning || {};
    const ccSpeed = sr.cc || {}, agySpeed = sr.agy || {};
    const totalReas = sr.total_reasoning_tokens ?? (sr.codex?.reasoning_tokens || 0);
    const half = Math.max(1, Math.floor(sparks.length / 2));
    const h1 = sparks.slice(0, half).reduce((a, b) => a + b.total, 0), h2 = sparks.slice(half).reduce((a, b) => a + b.total, 0);
    const growthPct = h1 > 0 ? Math.round(((h2 - h1) / h1) * 100) : 0;
    const r = 17, circ = 2 * Math.PI * r, dash = circ * (s.cache_hit_pct / 100);
    const ovSpd = getOverallSpeed();
    const maxPeakCtx = Math.max(
      ccSpeed.peak_ctx || 0, agySpeed.peak_ctx || 0, sr.codex?.peak_ctx || 0,
      ...ACTIVE_PROVS.map(pk => sr.by_provider?.[pk]?.peak_ctx || 0)
    );

    const outSub = agySpeed.thinking_tokens_est
      ? `사고·추론 포함 (AGY~${fmtTok(agySpeed.thinking_tokens_est)} · 추론 ${fmtTok(totalReas)})`
      : (totalReas > 0 ? `평균 ${fmtTok(s.avg_output_per_call)} / call · 추론 ${fmtTok(totalReas)}` : `평균 ${fmtTok(s.avg_output_per_call)} / call`);

    const cards = [
      { theme: "t-gold", label: "총 토큰", badge: growthPct > 0 ? `↗ H2 +${growthPct}%` : `${DATA.meta.year} 누적`, badgeCls: "",
        val: fmtTok(s.total), sub: `일평균 ${fmtTok(s.daily_avg_tokens)} · ${fmtTok(s.total, true)}`,
        spark: renderSpark(sparks.map(m => m.total), "#f5b942"), icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3"><circle cx="12" cy="12" r="9"/><path d="M12 7v10M9 9.5h4.5a2 2 0 0 1 0 4H9"/></svg>` },
      { theme: "t-pink", label: "출력", badge: `${(s.output * 100 / Math.max(s.total, 1)).toFixed(2)}%`, badgeCls: "info",
        val: fmtTok(s.output), sub: outSub,
        spark: renderSpark(sparks.map(m => m.output), "#eb6aa8"), icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3"><path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4Z"/></svg>` },
      { theme: "t-mint", label: "캐시 읽기", badge: `${(s.cache_read * 100 / totalIn).toFixed(1)}% of in`, badgeCls: "",
        val: fmtTok(s.cache_read), sub: `총 입력 ${fmtTok(totalIn)} 중 캐시 히트`,
        spark: renderSpark(sparks.map(m => m.cache_read), "#4cd48c"), icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3"><ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.66 3.58 3 8 3s8-1.34 8-3V5"/><path d="M4 12c0 1.66 3.58 3 8 3s8-1.34 8-3"/></svg>` },
      { theme: "t-sky", label: "캐시 쓰기", badge: `${(s.cache_write * 100 / totalIn).toFixed(2)}% of in`, badgeCls: "info",
        val: fmtTok(s.cache_write), sub: ccSpeed.eph_1h_tokens ? `CC 1h TTL ${fmtTok(ccSpeed.eph_1h_tokens)} · 신규 캐싱` : "프롬프트 캐시 신규 기록",
        spark: renderSpark(sparks.map(m => m.cache_write), "#58a6ff"), icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3"><path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z"/><polyline points="17 21 17 13 7 13 7 21"/></svg>` },
      { theme: "t-indigo", label: "새 입력", badge: `${(s.uncached_in * 100 / totalIn).toFixed(2)}% of in`, badgeCls: "info",
        val: fmtTok(s.uncached_in), sub: "캐시 미적중 순수 신규 입력 (정규화)",
        spark: renderSpark(sparks.map(m => m.uncached_in), "#8b7cf6"), icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>` },
      { theme: "t-lime", label: "캐시 적중률", badge: s.cache_hit_pct >= 90 ? "초고효율" : (s.cache_hit_pct >= 60 ? "우수" : "표준"), badgeCls: "",
        val: `${s.cache_hit_pct.toFixed(1)}%`, sub: `Input ${fmtTok(totalIn)}`,
        extraRight: `<svg width="44" height="44" viewBox="0 0 44 44" style="flex-shrink:0"><circle cx="22" cy="22" r="${r}" fill="none" stroke="rgba(255,255,255,0.12)" stroke-width="4.5"/><circle cx="22" cy="22" r="${r}" fill="none" stroke="#9ce04b" stroke-width="4.5" stroke-dasharray="${dash.toFixed(1)} ${circ.toFixed(1)}" stroke-linecap="round" transform="rotate(-90 22 22)"/></svg>`,
        spark: renderSpark(sparks.map(m => m.cache_hit), "#9ce04b", 100), icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4"/></svg>` },
      ovSpd?.med_tps
        ? { theme: "t-cyan", label: "출력 속도", badge: agySpeed.med_tps ? `AGY ${agySpeed.med_tps} tok/s` : `${fmtCount(ovSpd.samples || 0)} 표본`, badgeCls: "info",
            val: `${ovSpd.med_tps} <span style="font-size:14px;font-weight:700;color:var(--text-2)">tok/s</span>`, sub: `Median ${ovSpd.med_tps} · P90 ${ovSpd.p90_tps || ovSpd.med_tps} tok/s`,
            spark: renderSpark(sparks.map(m => (m.med_tps > 0 ? m.med_tps : null)), "#56c4f5"), icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3"><path d="M12 14l4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/></svg>` }
        : { theme: "t-cyan", label: "평균 컨텍스트", badge: `피크 ${fmtTok(maxPeakCtx)}`, badgeCls: "info",
            val: fmtTok(s.avg_input_per_call), sub: `호출당 평균 입력 · 출력 ${fmtTok(s.avg_output_per_call)}`,
            spark: renderSpark(sparks.map(m => m.calls > 0 ? (m.uncached_in+m.cache_read+m.cache_write)/m.calls : 0), "#56c4f5"), icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3"><path d="M12 14l4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/></svg>` },
      { theme: "t-orange", label: "모델 호출", badge: DATA.tools.total_tool_calls > 0 ? `도구 ${fmtCount(DATA.tools.total_tool_calls)}` : `${fmtInt(s.sessions)} 세션`, badgeCls: "warn",
        val: fmtCount(s.calls), sub: `${fmtTok(s.avg_input_per_call)} input / call · ${fmtInt(s.sessions)} 세션`,
        spark: renderSpark(sparks.map(m => m.calls), "#f0883e"), icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3"><polyline points="17 1 21 5 17 9"/><path d="M3 11V9a4 4 0 0 1 4-4h14"/><polyline points="7 23 3 19 7 15"/><path d="M21 13v2a4 4 0 0 1-4 4H3"/></svg>` },
    ];
    document.getElementById("kpi-grid").innerHTML = cards.map((c) => `
      <div class="kpi-card ${c.theme}">
        <div><div class="kpi-top"><div class="kpi-title-wrap"><div class="kpi-icon">${c.icon}</div><span class="kpi-label">${c.label}</span></div><span class="kpi-delta ${c.badgeCls} num">${c.badge}</span></div>
        <div class="kpi-body"><div style="min-width:0"><div class="kpi-value num">${c.val}</div><div class="kpi-sub num">${c.sub}</div></div>${c.extraRight || ""}</div></div>
        ${c.spark}
      </div>
    `).join("");
  }

  function renderTrend(daily) {
    const sum = DATA.summaries[state.mode];
    const titleEl = document.getElementById("trend-panel-title");
    if (titleEl) titleEl.textContent = `토큰 추이 (${ACTIVE_PROVS.length}축 통합)`;

    const extractByP = (obj) => {
      const m = {};
      ACTIVE_PROVS.forEach(pk => { m[pk] = getBucketProvVal(obj, pk); });
      return m;
    };

    let buckets = [];
    if (state.trendSpan === "quarter") {
      buckets = sum.quarters.filter(q => q.total > 0).map(q => ({ label: q.quarter, fullLabel: `${q.quarter} (${q.start_date.slice(5)}~${q.end_date.slice(5)})`, byP: extractByP(q), cr: q.cache_read, cw: q.cache_write, uin: q.uncached_in, out: q.output, total: q.total }));
      document.getElementById("trend-range-badge").textContent = "분기별 (Q1 ~ Q4)";
    } else if (state.trendSpan === "month") {
      buckets = sum.monthly.map(m => ({ label: `${parseInt(m.ym.slice(5), 10)}월`, fullLabel: m.ym, byP: extractByP(m), cr: m.cache_read, cw: m.cache_write, uin: m.uncached_in, out: m.output, total: m.total }));
      document.getElementById("trend-range-badge").textContent = `월간 (${sum.monthly.length}개월)`;
    } else if (state.trendSpan === "week") {
      buckets = sum.weekly.map(w => ({ label: w.start_date.slice(5).replace(/^0/, "").replace("-0", "/").replace("-", "/"), fullLabel: `${w.week} (${w.start_date.slice(5)})`, byP: extractByP(w), cr: w.cache_read, cw: w.cache_write, uin: w.uncached_in, out: w.output, total: w.total }));
      document.getElementById("trend-range-badge").textContent = `${DATA.meta.year} 전체 · 주간 ${buckets.length}주`;
    } else {
      const start = sum.totals.first_date || `${DATA.meta.year}-01-01`;
      const sl = state.trendSpan === "90" ? daily.slice(-90) : daily.filter(d => d.date >= start);
      buckets = sl.map(d => {
        const byP = {};
        ACTIVE_PROVS.forEach(pk => { byP[pk] = d.by_provider[pk]?.total || 0; });
        return { label: d.date.slice(5).replace(/^0/, "").replace("-0", "/").replace("-", "/"), fullLabel: d.date, byP, cr: d.sel.cache_read, cw: d.sel.cache_write, uin: d.sel.uncached_in, out: d.sel.output, total: d.sel.total };
      });
      document.getElementById("trend-range-badge").textContent = state.trendSpan === "90" ? "최근 90일 일별" : `일별 전체 (${buckets.length}일)`;
    }

    const series = buckets.map((b) => {
      if (state.trendMetric === "provider") {
        const segs = ACTIVE_PROVS.map(pk => ({ v: b.byP[pk] || 0, c: PROV_META[pk].color }));
        return { ...b, val: segs.reduce((a, s) => a + s.v, 0), segs };
      }
      if (state.trendMetric === "uncached") return { ...b, val: b.uin + b.cw, segs: [{ v: b.uin, c: "#8b7cf6" }, { v: b.cw, c: "#58a6ff" }] };
      if (state.trendMetric === "output") return { ...b, val: b.out, segs: [{ v: b.out, c: "#eb6aa8" }] };
      return { ...b, val: b.total, segs: [{ v: b.cr, c: "#4cd48c" }, { v: b.cw, c: "#58a6ff" }, { v: b.uin, c: "#8b7cf6" }, { v: b.out, c: "#eb6aa8" }] };
    });

    const W = 790, H = 228, padL = 54, padR = 14, padT = 16, padB = 26, plotW = W - padL - padR, plotH = H - padT - padB;
    const maxV = Math.max(...series.map(s => s.val), 1), n = series.length, step = plotW / Math.max(n, 1);
    const barW = n <= 4 ? Math.min(82, step * 0.5) : (n <= 12 ? Math.min(42, step * 0.62) : Math.max(1.6, Math.min(13, step * 0.72)));

    let svg = `<svg viewBox="0 0 ${W} ${H}" width="100%" style="display:block;overflow:visible">`;
    [0, 0.5, 1].forEach((t) => {
      const y = padT + plotH * (1 - t);
      svg += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="rgba(255,255,255,0.08)" stroke-dasharray="${t === 0 ? "" : "3 3"}"/>`;
      if (t > 0) svg += `<text x="${padL - 8}" y="${y + 4}" text-anchor="end" fill="#77849c" font-size="10.5" font-weight="600" class="num">${fmtTok(maxV * t)}</text>`;
    });
    series.forEach((item, idx) => {
      const cx = padL + idx * step + step / 2, x = cx - barW / 2;
      let yCur = padT + plotH;
      for (const seg of item.segs) {
        if (seg.v <= 0) continue;
        const h = (seg.v / maxV) * plotH;
        yCur -= h;
        svg += `<rect x="${x.toFixed(1)}" y="${yCur.toFixed(1)}" width="${barW.toFixed(1)}" height="${Math.max(h, 0.9).toFixed(1)}" rx="${barW > 4 ? 2 : 0.7}" fill="${seg.c}"><title>${esc(item.fullLabel)}: ${fmtTok(item.val)}</title></rect>`;
      }
      if (n <= 12) svg += `<text x="${cx.toFixed(1)}" y="${(yCur - 5).toFixed(1)}" text-anchor="middle" fill="#dce4f2" font-size="10.5" font-weight="800" class="num">${fmtTok(item.val)}</text>`;
    });
    const labelEvery = n <= 12 ? 1 : Math.max(1, Math.floor(n / 9));
    series.forEach((item, idx) => {
      if (idx % labelEvery === 0 || idx === n - 1) {
        if (n > 12 && idx !== n - 1 && (n - 1 - idx) < labelEvery * 0.55) return;
        const cx = padL + idx * step + step / 2, isLast = idx === n - 1;
        svg += `<text x="${cx.toFixed(1)}" y="${H - 6}" text-anchor="middle" fill="${isLast ? "#fff" : "#77849c"}" font-size="10.5" font-weight="${isLast ? "800" : "600"}" class="num">${item.label}</text>`;
      }
    });
    svg += `</svg>`;
    document.getElementById("trend-chart-wrap").innerHTML = svg;

    const peak = series.reduce((a, b) => (b.val > a.val ? b : a), series[0] || { fullLabel: "-", val: 0 });
    const latest = series.at(-1) || { fullLabel: "-", val: 0 };
    const legends = state.trendMetric === "provider"
      ? ACTIVE_PROVS.map(k => `<span class="leg-item"><span class="leg-dot" style="background:${PROV_META[k].color}"></span>${esc(PROV_META[k].name)}</span>`).join("")
      : state.trendMetric === "uncached"
      ? `<span class="leg-item"><span class="leg-dot" style="background:var(--indigo)"></span>새 입력</span><span class="leg-item"><span class="leg-dot" style="background:var(--sky)"></span>캐시 쓰기</span>`
      : state.trendMetric === "output"
      ? `<span class="leg-item"><span class="leg-dot" style="background:var(--pink)"></span>출력</span>`
      : `<span class="leg-item"><span class="leg-dot" style="background:var(--mint)"></span>캐시 읽기</span><span class="leg-item"><span class="leg-dot" style="background:var(--sky)"></span>캐시 쓰기</span><span class="leg-item"><span class="leg-dot" style="background:var(--indigo)"></span>새 입력</span><span class="leg-item"><span class="leg-dot" style="background:var(--pink)"></span>출력</span>`;
    document.getElementById("trend-footer").innerHTML = `<div class="num"><strong style="color:#fff">최근 ${esc(latest.fullLabel)}</strong> ${fmtTok(latest.val)} &nbsp;·&nbsp; <strong style="color:var(--gold)">피크 ${esc(peak.fullLabel)}</strong> ${fmtTok(peak.val)}</div><div class="legend-inline">${legends}</div>`;
  }

  function renderComposition() {
    const s = getScopeSummary(), total = Math.max(s.total, 1);
    const items = [
      { label: "출력", val: s.output, color: "#eb6aa8" },
      { label: "새 입력", val: s.uncached_in, color: "#8b7cf6" },
      { label: "캐시 쓰기", val: s.cache_write, color: "#58a6ff" },
      { label: "캐시 읽기", val: s.cache_read, color: "#4cd48c" },
    ];
    const R = 66, C = 2 * Math.PI * R;
    let offset = 0;
    const arcs = items.map((it) => {
      const len = (it.val / total) * C;
      const seg = `<circle cx="85" cy="85" r="${R}" fill="none" stroke="${it.color}" stroke-width="22" stroke-dasharray="${Math.max(len - 1.5, 0).toFixed(2)} ${C.toFixed(2)}" stroke-dashoffset="${(-offset).toFixed(2)}" transform="rotate(-90 85 85)"/>`;
      offset += len;
      return seg;
    }).join("");
    document.getElementById("comp-scope-badge").textContent = state.provider === "all" ? `${ACTIVE_PROVS.length}축 정규화 합산` : PROV_META[state.provider].name;
    document.getElementById("comp-body").innerHTML = `
      <div class="comp-wrap">
        <div class="comp-donut"><svg width="170" height="170" viewBox="0 0 170 170"><circle cx="85" cy="85" r="${R}" fill="none" stroke="rgba(255,255,255,0.06)" stroke-width="22"/>${arcs}</svg>
          <div class="comp-center"><div class="comp-center-val num">${s.cache_hit_pct.toFixed(1)}%</div><div class="comp-center-lbl">캐시 적중</div></div>
        </div>
        <div class="comp-list">${items.map(it => `<div class="comp-row"><span class="comp-name"><span class="leg-dot" style="background:${it.color}"></span>${it.label}</span><span class="comp-val num">${fmtTok(it.val)}</span><span class="comp-pct num">${(it.val*100/total).toFixed(1)}%</span></div>`).join("")}</div>
      </div>
      <div class="comp-note">입력 100토큰 중 <strong style="color:#fff">${Math.round(s.cache_hit_pct)}토큰</strong>이 프롬프트·KV 캐시에서 즉시 적중했습니다. (OpenAI/OpenRouter/OpenCode 캐시 중복 사전 분리 정규화 적용)</div>
    `;
  }

  /* 2. QUARTERS & MONTHS & MILESTONES */
  function renderQuartersAndMonths() {
    const sum = DATA.summaries[state.mode], qLabels = { Q1: "1~3월", Q2: "4~6월", Q3: "7~9월", Q4: "10~12월" };
    document.getElementById("qm-range-label").textContent = `${sum.totals.first_date} ~ ${sum.totals.last_date} · Q1~Q4 통합`;
    const maxQ = Math.max(...sum.quarters.map(q => q.total), 1);
    document.getElementById("quarter-cards").innerHTML = sum.quarters.map((q) => {
      const isPeak = q.total === maxQ && q.total > 0, tot = Math.max(q.total, 1);
      const qoqHtml = q.qoq_pct === null ? `<span class="kpi-delta info num">기준 분기</span>` : (q.qoq_pct >= 0 ? `<span class="kpi-delta num">↗ +${q.qoq_pct.toFixed(0)}% QoQ</span>` : `<span class="kpi-delta warn num">↘ ${q.qoq_pct.toFixed(0)}% QoQ</span>`);
      const qBarSegs = ACTIVE_PROVS.map(pk => `<div style="width:${(getBucketProvVal(q, pk)*100/tot).toFixed(1)}%;background:${PROV_META[pk].color}"></div>`).join("");
      return `
        <div class="q-card ${isPeak ? "peak-q" : ""}">
          <div class="q-head"><div><span class="q-name">${q.quarter}</span><span class="q-sub-m">${qLabels[q.quarter]}</span></div>${q.total > 0 ? qoqHtml : `<span class="kpi-delta info">미수집</span>`}</div>
          <div class="q-big num">${q.total > 0 ? fmtTok(q.total) : "—"} <span style="font-size:13px;font-weight:700;color:var(--text-2)">(${q.share_pct}%)</span></div>
          <div class="q-bar">${qBarSegs}</div>
          <div class="q-meta-grid num"><div>활성일 <strong>${q.active_days}일</strong></div><div>호출 <strong>${fmtCount(q.calls)}</strong></div><div>캐시율 <strong style="color:var(--mint)">${q.cache_hit_pct.toFixed(1)}%</strong></div><div>평균 컨텍스트 <strong>${fmtTok(q.avg_ctx)}</strong></div></div>
        </div>
      `;
    }).join("");

    const monthly = sum.monthly;
    const firstM = monthly.length ? parseInt(monthly[0].ym.slice(5), 10) : 1;
    const lastM = monthly.length ? parseInt(monthly.at(-1).ym.slice(5), 10) : 12;
    const qmTitle = document.getElementById("qm-sec-title");
    if (qmTitle) qmTitle.textContent = `${DATA.meta.year} 분기별(Q1~Q4) · 월별(${firstM}~${lastM}월) 통합 결산 & 누적 돌파 마일스톤`;
    const qmMTitle = document.getElementById("qm-monthly-title");
    if (qmMTitle) qmMTitle.textContent = `월별 토큰 추이 & 백엔드 스택 변화 (${firstM}월 → ${lastM}월) + 누적 돌파 속도`;
    const W = 1320, H = 205, padL = 56, padR = 20, padT = 24, padB = 34, plotW = W - padL - padR, plotH = H - padT - padB;
    const maxM = Math.max(...monthly.map(m => m.total), 1), step = plotW / Math.max(monthly.length, 1), barW = Math.min(72, step * 0.56);
    let svg = `<svg viewBox="0 0 ${W} ${H}" width="100%" style="display:block">`;
    [0, 0.25, 0.5, 0.75, 1].forEach((t) => {
      const y = padT + plotH * (1 - t);
      svg += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="rgba(255,255,255,0.07)" stroke-dasharray="${t === 0 ? "" : "3 3"}"/>`;
      if (t > 0) svg += `<text x="${padL - 8}" y="${y + 4}" text-anchor="end" fill="#77849c" font-size="11" font-weight="600" class="num">${fmtTok(maxM * t)}</text>`;
    });
    monthly.forEach((m, i) => {
      const cx = padL + i * step + step / 2, x = cx - barW / 2;
      let yCur = padT + plotH;
      ACTIVE_PROVS.forEach((pk) => {
        const v = getBucketProvVal(m, pk);
        if (v <= 0) return;
        const h = (v / maxM) * plotH;
        yCur -= h;
        svg += `<rect x="${x.toFixed(1)}" y="${yCur.toFixed(1)}" width="${barW.toFixed(1)}" height="${Math.max(h, 1.5).toFixed(1)}" rx="3" fill="${PROV_META[pk].color}"/>`;
      });
      svg += `<text x="${cx.toFixed(1)}" y="${(yCur - 6).toFixed(1)}" text-anchor="middle" fill="#fff" font-size="12" font-weight="800" class="num">${fmtTok(m.total)}</text>`;
      svg += `<text x="${cx.toFixed(1)}" y="${H - 16}" text-anchor="middle" fill="#c7d2e4" font-size="12" font-weight="800" class="num">${m.ym.slice(5)}월</text>`;
      svg += `<text x="${cx.toFixed(1)}" y="${H - 3}" text-anchor="middle" fill="#6f7d95" font-size="10" font-weight="600" class="num">${m.active_days}d · ${fmtCount(m.calls)}</text>`;
    });
    svg += `</svg>`;
    document.getElementById("monthly-chart-wrap").innerHTML = svg;

    const ms = sum.milestones || [];
    const tl = document.getElementById("milestone-timeline");
    if (!ms.length) {
      tl.classList.add("hidden");
    } else {
      tl.classList.remove("hidden");
      tl.style.gridTemplateColumns = `repeat(${Math.min(ms.length, 7)}, minmax(0, 1fr))`;
      tl.innerHTML = ms.map((m, i) => `
        <div class="ms-node ${["10B", "100B", "125B"].includes(m.label) || i === ms.length - 1 ? "major" : ""}">
          <div class="ms-badge num">${esc(m.label)} 돌파</div>
          <div class="ms-date num">${m.date}</div>
          <div class="ms-delta num">${i === 0 ? `시작 후 ${m.days_from_start}일` : `+${m.days_from_prev}일 소요`}</div>
        </div>
      `).join("");
    }
  }

  /* 3. CUMULATIVE S-CURVE + 7d/30d MA + TOP 10 PEAK DAYS */
  function renderGrowthVelocity() {
    const sum = DATA.summaries[state.mode];
    const vs = sum.velocity_series || [];
    const ms = sum.milestones || [];
    if (!vs.length) return;
    const maxCum = Math.max(vs.at(-1).cum, 1);
    const peakMa7 = Math.max(...vs.map(v => v.ma7), 1);
    document.getElementById("vel-summary-badge").textContent = `7일 이동평균 최고 ${fmtTok(peakMa7)}/일`;
    document.getElementById("scurve-end-badge").textContent = `최종 누적 ${fmtTok(maxCum)}`;
    const scT = document.getElementById("scurve-title");
    if (scT) scT.textContent = `${DATA.meta.year} 누적 토큰 성장 곡선 (Cumulative S-Curve)`;

    const W = 790, H = 185, padL = 54, padR = 18, padT = 18, padB = 24, pW = W - padL - padR, pH = H - padT - padB;
    const xOf = (i) => padL + (vs.length > 1 ? (i / (vs.length - 1)) * pW : pW / 2);
    const yCum = (v) => padT + pH * (1 - v / maxCum);
    const pts = vs.map((v, i) => `${xOf(i).toFixed(1)},${yCum(v.cum).toFixed(1)}`).join(" ");
    const area = `${padL},${padT + pH} ${pts} ${xOf(vs.length - 1).toFixed(1)},${padT + pH}`;

    let ssvg = `<svg viewBox="0 0 ${W} ${H}" width="100%" style="display:block">
      <defs><linearGradient id="scGrad" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#f5b942" stop-opacity="0.42"/><stop offset="100%" stop-color="#f5b942" stop-opacity="0.02"/></linearGradient></defs>`;
    [0, 0.25, 0.5, 0.75, 1].forEach(t => {
      const y = padT + pH * (1 - t);
      ssvg += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="rgba(255,255,255,0.07)" stroke-dasharray="${t===0?"":"3 3"}"/>`;
      if (t > 0) ssvg += `<text x="${padL - 8}" y="${y + 3.5}" text-anchor="end" fill="#77849c" font-size="10" font-weight="600" class="num">${fmtTok(maxCum * t)}</text>`;
    });
    ssvg += `<polygon points="${area}" fill="url(#scGrad)"/><polyline points="${pts}" fill="none" stroke="#f5b942" stroke-width="2.6" stroke-linejoin="round"/>`;

    const idxByDate = new Map(vs.map((v, i) => [v.date, i]));
    const stdPins = ms.filter(m => ["10B", "25B", "50B", "100B", "125B"].includes(m.label));
    let pinnedMs = stdPins.length >= 2 ? stdPins : ms;
    if (pinnedMs.length > 5) {
      const idxs = [0, 1, 2, 3, 4].map(k => Math.round(k * (pinnedMs.length - 1) / 4));
      pinnedMs = [...new Set(idxs)].map(k => pinnedMs[k]);
    }
    let lastPinX = -999;
    pinnedMs.forEach(m => {
      const i = idxByDate.get(m.date);
      if (i === undefined) return;
      const x = xOf(i), y = yCum(vs[i].cum);
      if (x - lastPinX < 58 && m !== pinnedMs.at(-1)) return;
      lastPinX = x;
      const anchor = x < padL + 95 ? "start" : "end";
      const dx = anchor === "start" ? 7 : -6;
      const isHighlight = m.label === "100B" || (pinnedMs.length > 1 && m === pinnedMs.at(-1) && !stdPins.length);
      ssvg += `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="4.2" fill="#0a0e17" stroke="${isHighlight?"#4cd48c":"#f5b942"}" stroke-width="2.2"/>`;
      ssvg += `<text x="${(x + dx).toFixed(1)}" y="${(y - 8).toFixed(1)}" text-anchor="${anchor}" fill="${isHighlight?"#6ef2a9":"#ffe199"}" font-size="10" font-weight="800" class="num">${esc(m.label)} (${m.date.slice(5)})</text>`;
    });

    const stepX = Math.max(1, Math.floor(vs.length / 8));
    vs.forEach((v, i) => {
      if (i % stepX === 0 || i === vs.length - 1) {
        if (i !== vs.length - 1 && vs.length - 1 - i < stepX * 0.5) return;
        ssvg += `<text x="${xOf(i).toFixed(1)}" y="${H - 5}" text-anchor="middle" fill="#77849c" font-size="10" font-weight="600" class="num">${v.date.slice(5).replace("-","/")}</text>`;
      }
    });
    ssvg += `</svg>`;
    document.getElementById("scurve-wrap").innerHTML = ssvg;

    const maxDaily = Math.max(...vs.map(v => v.total), 1);
    const Hm = 165, pHm = Hm - padT - padB;
    const yD = (v) => padT + pHm * (1 - v / maxDaily);
    const pts7 = vs.map((v, i) => `${xOf(i).toFixed(1)},${yD(v.ma7).toFixed(1)}`).join(" ");
    const pts30 = vs.map((v, i) => `${xOf(i).toFixed(1)},${yD(v.ma30).toFixed(1)}`).join(" ");
    const bw = Math.max(1.2, pW / vs.length * 0.75);

    let msvg = `<svg viewBox="0 0 ${W} ${Hm}" width="100%" style="display:block">`;
    [0, 0.5, 1].forEach(t => {
      const y = padT + pHm * (1 - t);
      msvg += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="rgba(255,255,255,0.07)" stroke-dasharray="${t===0?"":"3 3"}"/>`;
      if (t > 0) msvg += `<text x="${padL - 8}" y="${y + 3.5}" text-anchor="end" fill="#77849c" font-size="10" font-weight="600" class="num">${fmtTok(maxDaily * t)}</text>`;
    });
    vs.forEach((v, i) => {
      if (v.total <= 0) return;
      const h = (v.total / maxDaily) * pHm;
      msvg += `<rect x="${(xOf(i) - bw/2).toFixed(1)}" y="${(padT + pHm - h).toFixed(1)}" width="${bw.toFixed(1)}" height="${Math.max(h, 0.8).toFixed(1)}" fill="rgba(139,124,246,0.26)"/>`;
    });
    msvg += `<polyline points="${pts30}" fill="none" stroke="#56c4f5" stroke-width="2.4" stroke-linejoin="round"/><polyline points="${pts7}" fill="none" stroke="#f5b942" stroke-width="2.2" stroke-linejoin="round"/>`;
    vs.forEach((v, i) => {
      if (i % stepX === 0 || i === vs.length - 1) {
        if (i !== vs.length - 1 && vs.length - 1 - i < stepX * 0.5) return;
        msvg += `<text x="${xOf(i).toFixed(1)}" y="${Hm - 5}" text-anchor="middle" fill="#77849c" font-size="10" font-weight="600" class="num">${v.date.slice(5).replace("-","/")}</text>`;
      }
    });
    msvg += `</svg>`;
    document.getElementById("ma-chart-wrap").innerHTML = msvg;

    const dq = sum.daily_quantiles || {};
    document.getElementById("quantiles-strip").innerHTML = [
      ["P25", dq.p25], ["중앙값", dq.median], ["평균", dq.mean], ["P75", dq.p75], ["P90", dq.p90], ["최고", dq.max]
    ].map(([k, v], idx) => `<div class="q-box"><div class="q-box-k">${k}</div><div class="q-box-v num" style="${idx===5?"color:var(--gold)":""}">${fmtTok(v)}</div></div>`).join("");

    const top10 = sum.top10_days || [];
    const maxT10 = Math.max(...top10.map(d => d.total), 1);
    const t10Sum = top10.reduce((a, b) => a + b.total, 0);
    const t10Share = (t10Sum * 100 / Math.max(sum.totals.total, 1)).toFixed(1);
    const t10Avg = top10.length ? t10Sum / top10.length : 0;
    const t10Q4 = top10.filter(d => parseInt(d.date.slice(5, 7), 10) >= 10).length;
    document.getElementById("top10-days-wrap").innerHTML = `<div>${top10.map((d, i) => {
      const segs = ACTIVE_PROVS.map(pk => {
        const v = getBucketProvVal(d, pk);
        return v > 0 ? `<div style="width:${(v * 100 / maxT10).toFixed(1)}%;background:${PROV_META[pk].color}"></div>` : "";
      }).join("");
      return `
        <div class="top10-row">
          <span class="num" style="font-weight:900;color:${i<3?"var(--gold)":"var(--text-3)"}">${i + 1}</span>
          <span class="mono" style="font-weight:800;color:#fff">${d.date.slice(5)} <span style="color:var(--text-3);font-weight:600">(${DOW_KO[d.dow]})</span></span>
          <div class="h-track" style="height:10px">${segs}</div>
          <span class="num" style="font-weight:900;color:#fff;text-align:right">${fmtTok(d.total)}</span>
          <span class="num" style="font-size:11px;color:var(--text-2);text-align:right">${fmtCount(d.calls)}</span>
        </div>
      `;
    }).join("")}</div>
    <div class="top10-summary-strip">
      <div class="q-box"><div class="q-box-k">Top ${top10.length} 합계</div><div class="q-box-v num" style="color:var(--gold)">${fmtTok(t10Sum)}</div></div>
      <div class="q-box"><div class="q-box-k">연간 비중</div><div class="q-box-v num">${t10Share}%</div></div>
      <div class="q-box"><div class="q-box-k">${t10Q4 >= Math.ceil(top10.length * 0.7) ? "Q4 집중도" : "Top 10 일평균"}</div><div class="q-box-v num" style="color:var(--mint)">${t10Q4 >= Math.ceil(top10.length * 0.7) ? `${t10Q4} / ${top10.length}일` : fmtTok(t10Avg)}</div></div>
    </div>`;
  }

  /* 4. ROLE RADAR + WEEKLY CONCURRENCY + ACHIEVEMENTS */
  function renderRadarArchetypeSwarm() {
    const rd = DATA.distributions.radar_3axis;
    const arch = DATA.archetype;
    document.getElementById("ach-count-badge").textContent = `업적 ${arch.unlocked_count} / ${arch.total_count} 언락`;
    const rSec = document.getElementById("radar-sec-title");
    if (rSec) rSec.textContent = `${ACTIVE_PROVS.length}축 역할 분담 6차원 레이더 · 동시 실행 진화 & ${DATA.meta.year} 업적 배지`;
    const aT = document.getElementById("ach-panel-title");
    if (aT) aT.textContent = `${DATA.meta.year} 업적 배지 (Achievements)`;

    const cx = 185, cy = 148, R = 96, axes = rd.axes, N = axes.length;
    const pt = (idx, pct) => {
      const ang = -Math.PI / 2 + (idx * 2 * Math.PI) / N;
      const rad = (pct / 100) * R;
      return [cx + Math.cos(ang) * rad, cy + Math.sin(ang) * rad];
    };
    let rsvg = `<svg viewBox="0 0 370 295" width="100%" style="display:block;max-height:280px;margin:0 auto">`;
    [25, 50, 75, 100].forEach(lvl => {
      const poly = axes.map((_, i) => pt(i, lvl).map(n => n.toFixed(1)).join(",")).join(" ");
      rsvg += `<polygon points="${poly}" fill="none" stroke="rgba(255,255,255,0.09)" stroke-width="1"/>`;
    });
    axes.forEach((lbl, i) => {
      const [x, y] = pt(i, 100), [lx, ly] = pt(i, 124);
      rsvg += `<line x1="${cx}" y1="${cy}" x2="${x.toFixed(1)}" y2="${y.toFixed(1)}" stroke="rgba(255,255,255,0.09)"/>`;
      rsvg += `<text x="${lx.toFixed(1)}" y="${(ly + 4).toFixed(1)}" text-anchor="middle" fill="#b8c4d9" font-size="11" font-weight="700">${esc(lbl)}</text>`;
    });
    ACTIVE_PROVS.slice(0, 5).forEach(pk => {
      const vals = rd.series?.[pk] || [];
      if (!vals.length || vals.every(v => v === 0)) return;
      const col = PROV_META[pk].color;
      const poly = vals.map((v, i) => pt(i, Math.max(v, 5)).map(n => n.toFixed(1)).join(",")).join(" ");
      rsvg += `<polygon points="${poly}" fill="${hexToRgba(col, 0.22)}" stroke="${col}" stroke-width="2.2"/>`;
      vals.forEach((v, i) => {
        const [x, y] = pt(i, Math.max(v, 5));
        rsvg += `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="3.2" fill="${col}"/>`;
      });
    });
    rsvg += `</svg>`;
    const provSum = DATA.summaries[state.mode].providers;
    const activeRadarNotes = ACTIVE_PROVS.slice(0, 4).map(pk => {
      const ps = provSum[pk], m = PROV_META[pk];
      return `<strong style="color:${m.color}">${esc(m.short)}</strong> ${fmtTok(ps.total)} (캐시 ${ps.cache_hit_pct.toFixed(0)}%)`;
    });
    document.getElementById("radar-wrap").innerHTML = rsvg + `
      <div style="font-size:11px;color:var(--text-2);line-height:1.55;margin-top:4px">${activeRadarNotes.join(" · ")}</div>
    `;

    // Weekly Concurrency Evolution
    const wc = DATA.distributions.weekly_concurrency || [];
    if (!wc.length || !HAS_HOURLY) {
      document.getElementById("swarm-peak-badge").textContent = "시간별 로그 없음";
      document.getElementById("concurrency-evo-wrap").innerHTML = `<div class="empty-note">일간 집계 CSV 소스에서는 5분 창 동시 실행 이력이 제공되지 않습니다.<br/>OpenCode · Cline/Roo · LM Studio · CLI 로그를 함께 수집하면 자동 활성화됩니다.</div>`;
    } else {
      const maxC = Math.max(...wc.map(w => w.max_conc), 1);
      document.getElementById("swarm-peak-badge").textContent = `피크 동시 ${maxC}세션`;
      const W = 400, H = 235, padL = 32, padR = 10, padT = 16, padB = 26, pW = W - padL - padR, pH = H - padT - padB;
      const sw = pW / Math.max(wc.length, 1), bw = Math.max(3, Math.min(11, sw * 0.72));
      let csvg = `<svg viewBox="0 0 ${W} ${H}" width="100%" style="display:block">`;
      [0, 0.5, 1].forEach(t => {
        const y = padT + pH * (1 - t);
        csvg += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="rgba(255,255,255,0.08)" stroke-dasharray="${t===0?"":"3 3"}"/>`;
        if (t > 0) csvg += `<text x="${padL - 6}" y="${y + 3.5}" text-anchor="end" fill="#77849c" font-size="10" font-weight="600" class="num">${Math.round(maxC * t)}</text>`;
      });
      wc.forEach((w, i) => {
        const x = padL + i * sw + (sw - bw) / 2;
        const h = (w.max_conc / maxC) * pH;
        let domP = ACTIVE_PROVS[0], domN = -1;
        ACTIVE_PROVS.forEach(pk => {
          const n = w.by_provider?.[pk] ?? (pk === "cc" ? w.max_cc : pk === "agy" ? w.max_agy : pk === "codex" ? w.max_codex : 0) ?? 0;
          if (n > domN) { domN = n; domP = pk; }
        });
        const col = PROV_META[domP]?.color || "#58a6ff";
        csvg += `<rect x="${x.toFixed(1)}" y="${(padT + pH - h).toFixed(1)}" width="${bw.toFixed(1)}" height="${Math.max(h, 2).toFixed(1)}" rx="2" fill="${col}"><title>${w.week} (${w.week_start}): 최대 동시 ${w.max_conc} (평균 ${w.avg_conc})</title></rect>`;
      });
      const st = Math.max(1, Math.floor(wc.length / 5));
      wc.forEach((w, i) => {
        if (i % st === 0 || i === wc.length - 1) {
          if (i !== wc.length - 1 && wc.length - 1 - i < st * 0.5) return;
          csvg += `<text x="${(padL + i * sw + sw/2).toFixed(1)}" y="${H - 6}" text-anchor="middle" fill="${i===wc.length-1?"#fff":"#77849c"}" font-size="10" font-weight="700" class="num">${w.week_start.slice(5).replace("-","/")}</text>`;
        }
      });
      csvg += `</svg>`;
      const peakW = wc.reduce((best, w) => (w.max_conc >= best.max_conc ? w : best), wc[0]);
      const earlySlice = wc.slice(0, Math.max(1, Math.floor(wc.length / 3)));
      const earlyMed = earlySlice.length ? earlySlice.map(w => w.max_conc).sort((a,b)=>a-b)[Math.floor(earlySlice.length/2)] : 1;
      const peakProvs = ACTIVE_PROVS.filter(pk => (peakW.by_provider?.[pk] ?? (pk==="cc"?peakW.max_cc:pk==="agy"?peakW.max_agy:pk==="codex"?peakW.max_codex:0)) > 0).map(pk => PROV_META[pk].short).join("+");
      document.getElementById("concurrency-evo-wrap").innerHTML = csvg + `
        <div style="font-size:11px;color:var(--text-2);line-height:1.55;margin-top:6px">
          5분 창 기준 주간 최대 동시 활성 세션 수 · 초기 중앙 ${earlyMed}세션 → 피크 <strong style="color:var(--mint)">${esc(peakProvs ? peakProvs + " " : "")}${maxC}세션</strong>
        </div>
      `;
    }

    const achGlyph = (ic) => {
      const s = 'width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4"';
      if (ic === "trophy") return `<svg ${s}><path d="M6 9H4.5a2.5 2.5 0 0 1 0-5H6"/><path d="M18 9h1.5a2.5 2.5 0 0 0 0-5H18"/><path d="M4 22h16"/><path d="M18 2H6v7a6 6 0 0 0 12 0V2Z"/></svg>`;
      if (ic === "zap") return `<svg ${s}><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>`;
      if (ic === "flame") return `<svg ${s}><path d="M12 2c.5 3.5-2 5.5-2 8a4 4 0 0 0 8 0c0-3-2-5-2-8 2.5 2 5 5.2 5 9a9 9 0 1 1-18 0c0-3.5 2-6.5 4.5-8.5z"/></svg>`;
      if (ic === "swarm") return `<svg ${s}><rect x="9" y="2" width="6" height="5" rx="1"/><rect x="2" y="17" width="6" height="5" rx="1"/><rect x="16" y="17" width="6" height="5" rx="1"/><path d="M12 7v5M5 17v-3a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v3"/></svg>`;
      if (ic === "book") return `<svg ${s}><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>`;
      return `<svg ${s}><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>`;
    };
    document.getElementById("achievements-grid").innerHTML = arch.achievements.map(a => `
      <div class="ach-card ${a.unlocked ? "" : "locked"}">
        <div class="ach-ico" style="background:${a.color}">${achGlyph(a.icon)}</div>
        <div style="min-width:0"><div class="ach-t">${esc(a.title)}</div><div class="ach-d num">${esc(a.desc)}</div></div>
      </div>
    `).join("");
  }

  /* 5. PROVIDER DEEP CARDS & MODEL EVOLUTION */
  function renderSubscriptionsAndEvo() {
    const sum = DATA.summaries[state.mode], provs = sum.providers, sr = DATA.speed_and_reasoning || {};
    const subTitle = document.getElementById("sub-sec-title");
    if (subTitle) subTitle.textContent = IS_SUB_ONLY
      ? `구독제 ${ACTIVE_PROVS.length}축 심층 비교 & ${DATA.meta.year} 주력 모델 세대 교체 연대기`
      : `로컬 · API · 에이전트 심층 비교 & ${DATA.meta.year} 주력 모델 세대 교체 연대기`;
    const subProvs = document.getElementById("sub-sec-provs");
    if (subProvs) subProvs.textContent = ACTIVE_PROVS.map(k => PROV_META[k].name).join(" · ");
    const subKind = document.getElementById("sub-sec-kind");
    if (subKind) subKind.textContent = IS_SUB_ONLY ? "Flat-Rate Subscriptions" : (HAS_LOCAL ? "Homelab + Cloud Hybrid" : "API & Agents");

    const qbAgy5 = DATA.harness_telemetry?.quota_buckets?.find(b => b.bucket_id === "gemini-5h");
    const qbCdx = DATA.harness_telemetry?.quota_buckets?.find(b => b.provider === "openai-codex");
    const agySubRow = (DATA.highlights.subagents || []).find(s => s.provider === "antigravity-cli");
    const agySubPctStr = agySubRow && agySubRow.total_sessions > 0 ? `${(agySubRow.subagent_sessions * 100 / agySubRow.total_sessions).toFixed(1)}%` : null;

    const mainM = (pk) => {
      const top = DATA.models.filter(m => m.provider === pk && m.model !== "(unknown)").sort((a,b) => b.total - a.total)[0];
      return top ? shortModel(top.model) : "—";
    };
    const extraFor = (pk) => {
      const sp = sr.by_provider?.[pk] || sr[pk] || {};
      const kind = PROV_META[pk].kind;
      if (pk === "cc") return {
        extraK: sr.cc?.med_tps ? "속도 / 한도 거절" : "단일 피크 컨텍스트",
        extraV: sr.cc?.med_tps ? `${Number(sr.cc.med_tps).toFixed(2)} tok/s · 429 ${fmtInt(sr.cc.http_429_calls)}회` : `피크 ${fmtTok(sr.cc?.peak_ctx || 0)}`,
        note: DATA.meta.cc_archive_available && state.mode === "full_2026" ? "2~3월 RO 아카이브 + 4~12월 PG 정본 무중복 합산" : "로컬 실측 집계",
      };
      if (pk === "agy") return {
        extraK: qbAgy5 ? "서브에이전트 / 쿼터" : "단일 피크 컨텍스트",
        extraV: qbAgy5 ? `${agySubPctStr || "—"} · 5h 최저 ${qbAgy5.min_remaining_pct}%` : `피크 ${fmtTok(sr.agy?.peak_ctx || 0)}`,
        note: DATA.harness_telemetry ? "사고(Thinking) 포함 출력 · 0% 락아웃 0회" : "사고(Thinking) 포함 출력 · 로컬 실측",
      };
      if (pk === "codex") return {
        extraK: qbCdx ? "추론 비중 / 쿼터" : "추론 출력 비중",
        extraV: `${sr.codex?.reasoning_pct_of_out || 0}%${qbCdx ? ` · Weekly ${qbCdx.min_remaining_pct}%` : ""}`,
        note: "OpenAI input 내 cache_read 중복 분리 보정 완료",
      };
      if (sp.med_tps) return {
        extraK: "실측 출력 속도",
        extraV: `${sp.med_tps} tok/s (P90 ${sp.p90_tps || sp.med_tps})`,
        note: kind === "local" ? "로컬 GPU 추론 실측 · 외부 API 과금 $0" : "로컬 DB·로그 실측 집계",
      };
      if ((sp.reasoning_tokens || 0) > 0) return {
        extraK: "추론 토큰 비중",
        extraV: `${fmtTok(sp.reasoning_tokens)} (${sp.reasoning_pct_of_out || 0}%)`,
        note: kind === "api" ? "API 사용량 내역 정규화 집계" : "로컬 에이전트 DB 읽기 전용 집계",
      };
      return {
        extraK: "단일 피크 컨텍스트",
        extraV: `피크 ${fmtTok(sp.peak_ctx || 0)}`,
        note: kind === "local" ? "로컬 호스팅 모델 · API 과금 $0" : (kind === "api" ? "API 종량제/CSV 정규화 집계" : "로컬 DB·로그 읽기 전용 집계"),
      };
    };

    const cols = Math.min(ACTIVE_PROVS.length, 3);
    const subEl = document.getElementById("sub-cards");
    subEl.style.gridTemplateColumns = `repeat(${Math.max(1, cols)}, minmax(0, 1fr))`;
    subEl.innerHTML = ACTIVE_PROVS.map((pk) => {
      const p = provs[pk], meta = PROV_META[pk], ex = extraFor(pk), tot = Math.max(p.total, 1);
      const isLocal = meta.kind === "local";
      const hasActual = (p.actual_usd || 0) > 0;
      const costRowLbl = isLocal ? "클라우드 API 환산 절감액" : (hasActual ? "실제 기록 비용 / 정가 환산" : "API 정가 환산 참고치");
      const costRowVal = hasActual
        ? `${fmtUsd(p.actual_usd)} <span style="font-size:11px;color:var(--text-2);font-weight:600">(정가 ~${fmtUsd(p.api_usd_est)})</span>`
        : `~${fmtUsd(p.api_usd_est)} <span style="font-size:11px;color:var(--text-2);font-weight:600">(${fmtKrwApprox(p.api_usd_est)})</span>`;
      return `
        <div class="sub-card" style="--p-col:${meta.color}">
          <div class="sub-head">
            <div><div class="sub-name">${esc(meta.name)}</div><div class="sub-period num">${p.first_date || "-"} ~ ${p.last_date || "-"} · ${p.active_days}일 활성</div></div>
            <span class="sub-share-pill num" style="background:${hexToRgba(meta.color, 0.17)};color:${meta.color}">${p.share_pct.toFixed(1)}% 비중</span>
          </div>
          <div class="sub-big-row"><span class="sub-big num">${fmtTok(p.total)}</span><span class="sub-model-chip mono" title="${esc(mainM(pk))}">${esc(mainM(pk))}</span></div>
          <div class="sub-bar-track"><div style="width:${(p.cache_read*100/tot).toFixed(1)}%;background:#4cd48c"></div><div style="width:${(p.cache_write*100/tot).toFixed(1)}%;background:#58a6ff"></div><div style="width:${(p.uncached_in*100/tot).toFixed(1)}%;background:#8b7cf6"></div><div style="width:${(p.output*100/tot).toFixed(1)}%;background:#eb6aa8"></div></div>
          <div class="sub-stats">
            <div class="sub-kv"><div class="sub-k">호출 / 세션</div><div class="sub-v num">${fmtCount(p.calls)} · ${fmtInt(p.sessions)}</div></div>
            <div class="sub-kv"><div class="sub-k">일평균 토큰</div><div class="sub-v num">${fmtTok(p.daily_avg_tokens)} / 일</div></div>
            <div class="sub-kv"><div class="sub-k">캐시 적중률</div><div class="sub-v num" style="color:var(--mint)">${p.cache_hit_pct.toFixed(1)}%</div></div>
            <div class="sub-kv"><div class="sub-k">평균 입력 / 호출</div><div class="sub-v num">${fmtTok(p.avg_input_per_call)}</div></div>
            <div class="sub-kv"><div class="sub-k">출력 토큰</div><div class="sub-v num" style="color:var(--pink)">${fmtTok(p.output)}</div></div>
            <div class="sub-kv"><div class="sub-k">${ex.extraK}</div><div class="sub-v num">${ex.extraV}</div></div>
            <div class="sub-kv api-est-only" style="grid-column:span 2;display:flex;justify-content:space-between;align-items:center;"><span class="sub-k">${costRowLbl}</span><span class="sub-v num" style="color:var(--gold)">${costRowVal}</span></div>
          </div>
          <div class="sub-footnote">${esc(ex.note)}</div>
        </div>
      `;
    }).join("");

    const evo = DATA.distributions.monthly_model_evolution.filter(e => state.mode === "full_2026" || !DATA.meta.cc_archive_available || e.ym >= `${DATA.meta.year}-04`);
    document.getElementById("model-evo-wrap").innerHTML = evo.map((e) => {
      const lead = e.top_models[0];
      return `
        <div class="evo-row">
          <span class="num" style="font-size:12px;font-weight:800;color:var(--text-2)">${e.ym.slice(5)}월</span>
          <div class="evo-bar">${e.top_models.map(tm => `<div class="evo-seg" style="width:${tm.pct}%;background:${modelColor(tm.model)}" title="${esc(tm.model)}: ${fmtTok(tm.tokens)} (${Number(tm.pct).toFixed(1)}%)">${tm.pct >= 11 ? esc(shortModel(tm.model)) + " " + Math.round(tm.pct) + "%" : ""}</div>`).join("")}</div>
          <span class="num" style="font-size:12px;font-weight:800;color:#fff;text-align:right">${fmtTok(e.total)}</span>
          <span class="mono" style="font-size:11px;color:var(--text-2);text-align:right;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">1위 ${esc(shortModel(lead.model))} (${Number(lead.pct).toFixed(1)}%)</span>
        </div>
      `;
    }).join("");
  }

  /* 6. HIGHLIGHTS + HEATMAPS + CIRCADIAN */
  function renderHighlightsAndHeatmaps(daily) {
    const sum = DATA.summaries[state.mode], hl = DATA.highlights, sr = DATA.speed_and_reasoning || {};
    const bt = sum.busiest_day_tokens, bc = sum.busiest_day_calls;
    const conc = hl.concurrency_top5[0] || { bucket_kst: "-", concurrent_sessions: 0 };
    const mostCallsSess = hl.session_records.find(r => r.kind === "most_calls") || { start_date: "-", prov: "-", hours: 0, tokens: 0, calls: 0 };
    const longSess = hl.session_records.find(r => r.kind === "longest_active") || { start_date: "-", prov: "-", hours: 0, tokens: 0, calls: 0 };
    const pkSlot = hl.peak_slot_tokens || { dow: 0, hour: 0, tokens: 0, calls: 0 };
    const peakCtx = Math.max(sr.cc?.peak_ctx||0, sr.agy?.peak_ctx||0, sr.codex?.peak_ctx||0, ...ACTIVE_PROVS.map(k => sr.by_provider?.[k]?.peak_ctx || 0));
    const peakOut = Math.max(sr.cc?.peak_out||0, sr.agy?.peak_out||0, sr.codex?.peak_out||0, ...ACTIVE_PROVS.map(k => sr.by_provider?.[k]?.peak_out || 0));
    const totalHours = Math.round(hl.active_hours_pg.total_hours + (state.mode === "full_2026" ? (hl.active_hours_pg.cc_archive_hours || 0) : 0));

    const concParts = ACTIVE_PROVS.map(pk => {
      const n = conc.by_provider?.[pk] ?? (pk==="cc"?conc.cc_sess:pk==="agy"?conc.agy_sess:pk==="codex"?conc.codex_sess:0) ?? 0;
      return n > 0 ? `${PROV_META[pk].short} ${n}` : null;
    }).filter(Boolean).join(" + ");

    const rows = [
      { bg: "linear-gradient(135deg,#f59f45,#e05353)", color: "#f59f45", k: "가장 바쁜 날 (토큰)", sub: `${bt.date} · ${fmtCount(bt.calls)} 호출`, val: fmtTok(bt.total), ico: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z"/></svg>` },
      { bg: "linear-gradient(135deg,#5a8dee,#705cf6)", color: "#7aaeff", k: "가장 바쁜 날 (호출)", sub: `${bc.date} · ${fmtTok(bc.total)} 토큰`, val: `${fmtCount(bc.calls)}회`, ico: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><rect x="3" y="4" width="18" height="18" rx="2"/><path d="M8 2v4M16 2v4M3 10h18"/></svg>` },
      { bg: "linear-gradient(135deg,#b56cf5,#7d4ce0)", color: "#c995ff", k: "최대 동시 실행 (5분 창)", sub: conc.concurrent_sessions > 0 ? `${conc.bucket_kst}${concParts ? ` · ${concParts}` : ""}` : "시간별 타임스탬프 미포함", val: conc.concurrent_sessions > 0 ? `에이전트 ${conc.concurrent_sessions}개` : "—", ico: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><rect x="9" y="2" width="6" height="5" rx="1"/><rect x="2" y="17" width="6" height="5" rx="1"/><rect x="16" y="17" width="6" height="5" rx="1"/><path d="M12 7v5M5 17v-3a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v3"/></svg>` },
      { bg: "linear-gradient(135deg,#47c2f5,#3b7de8)", color: "#68d2ff", k: "가장 대화가 많았던 세션", sub: `${mostCallsSess.start_date} (${PROV_META[mostCallsSess.prov]?.short || String(mostCallsSess.prov).toUpperCase()}) · ${mostCallsSess.hours}h · ${fmtTok(mostCallsSess.tokens)}`, val: `${fmtInt(mostCallsSess.calls)} 호출`, ico: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>` },
      { bg: "linear-gradient(135deg,#eb6aa8,#c9436d)", color: "#f585ba", k: "가장 길었던 집중 세션", sub: `${longSess.start_date} (${PROV_META[longSess.prov]?.short || String(longSess.prov).toUpperCase()}) · ${fmtInt(longSess.calls)} 호출 · ${fmtTok(longSess.tokens)}`, val: `${longSess.hours}시간`, ico: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="12" cy="13" r="8"/><path d="M12 9v4l2.5 2.5"/><path d="M9 2h6"/></svg>` },
      { bg: "linear-gradient(135deg,#3fd18c,#1f9f7b)", color: "#5be6a2", k: "최대 단일 컨텍스트 / 출력", sub: "단일 호출 실측 피크", val: `${fmtTok(peakCtx)} / ${fmtTok(peakOut)}`, ico: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/><polyline points="16 7 22 7 22 13"/></svg>` },
      { bg: "linear-gradient(135deg,#f5c442,#e88d2c)", color: "#f9cf58", k: "가장 활발한 시간대", sub: HAS_HOURLY && pkSlot.tokens > 0 ? `${DOW_KO[pkSlot.dow]}요일 · ${fmtTok(pkSlot.tokens)} (${fmtCount(pkSlot.calls)} 호출)` : "일간 집계 소스", val: HAS_HOURLY && pkSlot.tokens > 0 ? `${DOW_EN[pkSlot.dow]} ${String(pkSlot.hour).padStart(2, "0")}:00` : "—", ico: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2"/></svg>` },
      { bg: "linear-gradient(135deg,#ff6b6b,#f0883e)", color: "#ff8c75", k: "최장 연속 스트릭 · 총 가동", sub: `${sum.streaks.longest_start} ~ ${sum.streaks.longest_end} · 추정 ~${fmtInt(totalHours)}h`, val: `${sum.streaks.longest_days}일 연속`, ico: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M12 2c.5 3.5-2 5.5-2 8a4 4 0 0 0 8 0c0-3-2-5-2-8 2.5 2 5 5.2 5 9a9 9 0 1 1-18 0c0-3.5 2-6.5 4.5-8.5z"/></svg>` },
    ];
    document.getElementById("highlights-list").innerHTML = rows.map(r => `<div class="hl-row"><div class="hl-left"><div class="hl-ico" style="background:${r.bg}">${r.ico}</div><div style="min-width:0"><div class="hl-k">${r.k}</div><div class="hl-sub num">${esc(r.sub)}</div></div></div><div class="hl-val num" style="color:${r.color}">${r.val}</div></div>`).join("");

    const calTitle = document.getElementById("cal-panel-title");
    if (calTitle) calTitle.textContent = `${DATA.meta.year} 연간 일별 활동 히트맵`;
    const activeVals = daily.map(d => d.sel.total).filter(v => v > 0).sort((a, b) => a - b);
    const q25 = activeVals[Math.floor(activeVals.length * 0.25)] || 1, q50 = activeVals[Math.floor(activeVals.length * 0.55)] || 1, q80 = activeVals[Math.floor(activeVals.length * 0.82)] || 1;
    document.getElementById("cal-summary-badge").textContent = `${activeVals.length} / ${daily.length}일 활성 (${(activeVals.length * 100 / Math.max(daily.length, 1)).toFixed(1)}%)`;
    const startDow = daily[0].dow, cell = 12, gap = 2.6, step = cell + gap, padL = 24, padT = 18, weeks = Math.ceil((startDow + daily.length) / 7);
    let csvg = `<svg viewBox="0 0 ${padL + weeks * step + 6} ${padT + 7 * step + 4}" width="100%" style="display:block">`;
    [0, 2, 4, 6].forEach(r => { csvg += `<text x="0" y="${(padT + r * step + 9.5).toFixed(1)}" fill="#6f7d95" font-size="9.5" font-weight="700">${DOW_KO[r]}</text>`; });
    const seenM = new Set();
    daily.forEach((d, idx) => {
      const pos = startDow + idx, w = Math.floor(pos / 7), r = pos % 7, x = padL + w * step, y = padT + r * step, ym = d.date.slice(0, 7);
      if (!seenM.has(ym) && d.date.slice(8) <= "07") { seenM.add(ym); csvg += `<text x="${x.toFixed(1)}" y="11" fill="#8e9cb5" font-size="9.5" font-weight="700">${parseInt(ym.slice(5), 10)}월</text>`; }
      const v = d.sel.total, fill = v <= 0 ? "#182032" : (v < q25 ? "#1d4d3e" : (v < q50 ? "#267e59" : (v < q80 ? "#38b578" : "#6ef2a9")));
      csvg += `<rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${cell}" height="${cell}" rx="2.6" fill="${fill}"><title>${d.date}: ${fmtTok(v)}</title></rect>`;
    });
    document.getElementById("calendar-heatmap-wrap").innerHTML = csvg + `</svg>`;

    if (!HAS_HOURLY || pkSlot.tokens <= 0) {
      document.getElementById("dow-peak-badge").textContent = "일간 집계 전용";
      document.getElementById("dow-heatmap-wrap").innerHTML = `<div class="empty-note">일간 집계 CSV 데이터만 포함되어 있어 시간대별(7×24) 분포는 표시되지 않습니다.<br/>로컬 에이전트(OpenCode · Cline/Roo · LM Studio · Open WebUI · CLI) 로그를 함께 수집하면 자동 활성화됩니다.</div>`;
      document.getElementById("circadian-wrap").innerHTML = "";
    } else {
      const hm = DATA.heatmap_7x24;
      let maxSlot = 1;
      for (let r = 0; r < 7; r++) for (let h = 0; h < 24; h++) maxSlot = Math.max(maxSlot, hm[r][h].tokens);
      document.getElementById("dow-peak-badge").textContent = `피크 ${DOW_KO[pkSlot.dow]} ${String(pkSlot.hour).padStart(2, "0")}:00 (${fmtTok(pkSlot.tokens)})`;
      const hw = 740, hh = 176, hPadL = 28, hPadT = 10, hPadB = 20, cw = (hw - hPadL - 6) / 24, ch = (hh - hPadT - hPadB) / 7;
      let hsvg = `<svg viewBox="0 0 ${hw} ${hh}" width="100%" style="display:block">`;
      for (let h = 0; h < 24; h += 2) hsvg += `<text x="${(hPadL + h * cw + cw / 2).toFixed(1)}" y="${hh - 4}" text-anchor="middle" fill="#77849c" font-size="10" font-weight="700" class="num">${String(h).padStart(2, "0")}시</text>`;
      for (let r = 0; r < 7; r++) {
        hsvg += `<text x="0" y="${(hPadT + r * ch + ch * 0.7).toFixed(1)}" fill="#8e9cb5" font-size="10.5" font-weight="700">${DOW_KO[r]}</text>`;
        for (let h = 0; h < 24; h++) {
          const ratio = hm[r][h].tokens / maxSlot;
          const fill = ratio <= 0 ? "#182032" : (ratio < 0.18 ? "rgba(88,166,255,0.22)" : (ratio < 0.38 ? "rgba(139,124,246,0.48)" : (ratio < 0.62 ? "rgba(235,106,168,0.68)" : (ratio < 0.84 ? "rgba(240,136,62,0.86)" : "#f5b942"))));
          hsvg += `<rect x="${(hPadL + h * cw + 1.5).toFixed(1)}" y="${(hPadT + r * ch + 1.5).toFixed(1)}" width="${(cw - 3).toFixed(1)}" height="${(ch - 3).toFixed(1)}" rx="3.5" fill="${fill}" ${r===pkSlot.dow&&h===pkSlot.hour?'stroke="#fff" stroke-width="1.6"':""}/>`;
        }
      }
      document.getElementById("dow-heatmap-wrap").innerHTML = hsvg + `</svg>`;

      const circ = DATA.distributions.circadian, grandC = Math.max(circ.weekday.total + circ.weekend.total, 1);
      document.getElementById("circadian-wrap").innerHTML = [{ key: "weekday", title: "평일 (월~금)", color: "#58a6ff" }, { key: "weekend", title: "주말 (토~일)", color: "#eb6aa8" }].map(c => {
        const d = circ[c.key], t = Math.max(d.total, 1);
        const p1 = (d.dawn*100/t).toFixed(1), p2 = (d.morning*100/t).toFixed(1), p3 = (d.afternoon*100/t).toFixed(1), p4 = (d.evening*100/t).toFixed(1);
        return `<div class="circ-box"><div class="circ-top"><span>${c.title}</span><span class="num" style="color:${c.color}">${fmtTok(d.total)} (${(d.total*100/grandC).toFixed(1)}%)</span></div><div class="circ-bar"><div style="width:${p1}%;background:#5c6b89"></div><div style="width:${p2}%;background:#56c4f5"></div><div style="width:${p3}%;background:#f5b942"></div><div style="width:${p4}%;background:#8b7cf6"></div></div><div class="circ-legs num"><span>새벽 ${p1}%</span><span>오전 ${p2}%</span><span style="color:#f5b942">오후 ${p3}%</span><span style="color:#b4a7ff">저녁 ${p4}%</span></div></div>`;
      }).join("");
    }
  }

  /* 7. CONTEXT + CACHE + SESSION PARETO + HUMAN SCALE */
  function renderContextSessionsScale() {
    const dist = DATA.distributions;
    const ctx = dist.context_depth, ctxTot = ctx.reduce((a, b) => a + b.calls, 0) || 1, ctx200 = ctx.filter(b => b.ord >= 5).reduce((a, b) => a + b.calls, 0), maxCtx = Math.max(...ctx.map(b => b.calls), 1);
    document.getElementById("ctx-200k-badge").textContent = `200K+ ${(ctx200*100/ctxTot).toFixed(1)}% (${fmtCount(ctx200)})`;
    document.getElementById("ctx-hist-wrap").innerHTML = ctx.map(b => {
      const segs = ACTIVE_PROVS.map(pk => {
        const v = getBucketProvVal(b, pk);
        return v > 0 ? `<div style="width:${(v*100/maxCtx).toFixed(1)}%;background:${PROV_META[pk].color}"></div>` : "";
      }).join("");
      return `<div class="h-row"><span class="h-lbl mono">${esc(b.label)}</span><div class="h-track">${segs}</div><span class="h-val num">${fmtInt(b.calls)}</span><span class="h-pct num">${(b.calls*100/ctxTot).toFixed(1)}%</span></div>`;
    }).join("") + `<div style="margin-top:8px;font-size:11px;color:var(--text-3)" class="num">500K+ 초장문 호출 <strong style="color:#fff">${fmtInt(ctx.filter(b=>b.ord>=7).reduce((a,b)=>a+b.calls,0))}회</strong> · 750K~1M <strong style="color:var(--gold)">${fmtInt(ctx.find(b=>b.ord===8)?.calls||0)}회</strong></div>`;

    const ch = dist.cache_efficiency, chTot = ch.reduce((a, b) => a + b.calls, 0) || 1, ch95 = ch.filter(b => b.ord >= 5).reduce((a, b) => a + b.calls, 0), maxCh = Math.max(...ch.map(b => b.calls), 1);
    const chCols = ["#f46868", "#f0883e", "#f5b942", "#56c4f5", "#4cd48c", "#9ce04b"];
    document.getElementById("cache-95-badge").textContent = `95%+ ${(ch95*100/chTot).toFixed(1)}%`;
    document.getElementById("cache-hist-wrap").innerHTML = ch.map((b, i) => `<div class="h-row"><span class="h-lbl mono">${esc(b.label)}</span><div class="h-track"><div style="width:${b.calls > 0 ? Math.max(2, b.calls*100/maxCh).toFixed(1) : 0}%;background:${chCols[i]}"></div></div><span class="h-val num">${fmtInt(b.calls)}</span><span class="h-pct num">${(b.calls*100/chTot).toFixed(1)}%</span></div>`).join("") + `<div style="margin-top:8px;font-size:11px;color:var(--text-3)" class="num">전체 호출의 <strong style="color:var(--lime)">${((ch.find(b=>b.ord===6)?.calls||0)*100/chTot).toFixed(1)}%</strong>가 99% 이상 초고효율 캐시 적중</div>`;

    const sd = dist.session_depth, sTot = sd.reduce((a, b) => a + b.sessions, 0) || 1, cTot = sd.reduce((a, b) => a + b.total_calls, 0) || 1;
    const deepCalls = sd.filter(b => b.ord >= 5).reduce((a, b) => a + b.total_calls, 0), deepSess = sd.filter(b => b.ord >= 5).reduce((a, b) => a + b.sessions, 0), maxCallB = Math.max(...sd.map(b => b.total_calls), 1);
    document.getElementById("pareto-badge").textContent = `상위 ${(deepSess*100/sTot).toFixed(1)}% → ${(deepCalls*100/cTot).toFixed(1)}% 호출`;
    document.getElementById("session-hist-wrap").innerHTML = sd.map(b => `<div class="h-row"><span class="h-lbl mono">${esc(b.label)}회</span><div class="h-track"><div style="width:${b.total_calls > 0 ? Math.max(2, b.total_calls*100/maxCallB).toFixed(1) : 0}%;background:linear-gradient(90deg,#8b7cf6,#eb6aa8)"></div></div><span class="h-val num">${fmtInt(b.sessions)}세션</span><span class="h-pct num">${(b.total_calls*100/cTot).toFixed(0)}%</span></div>`).join("") + `<div style="margin-top:8px;font-size:11px;color:var(--text-3)" class="num">우측 %는 전체 호출 점유율 · 500+ 메가세션 <strong style="color:#fff">${fmtInt(sd.find(b=>b.ord===6)?.sessions||0)}개</strong>가 ${((sd.find(b=>b.ord===6)?.total_calls||0)*100/cTot).toFixed(1)}% 차지</div>`;

    const tot = DATA.summaries[state.mode].totals, sr = DATA.speed_and_reasoning || {};
    const ccSp = sr.cc || {}, agySp = sr.agy || {}, totalReas = sr.total_reasoning_tokens ?? (sr.codex?.reasoning_tokens || 0);
    const booksOut = Math.round(tot.output / 100000), booksTotal = Math.round(tot.total / 100000);
    const manuscriptPages = Math.round((agySp.thinking_chars || 0) / 200);
    const ccThinkPct = ccSp.total_turns ? (ccSp.thinking_turns * 100 / ccSp.total_turns).toFixed(1) : null;
    const thinkBig = ccThinkPct !== null
      ? `${ccThinkPct}% <span style="font-size:14px;color:var(--text-2)">CC 사고 발동</span>`
      : (agySp.thinking_chars > 0 ? `${(agySp.thinking_chars/1e6).toFixed(1)}M자 <span style="font-size:14px;color:var(--text-2)">AGY 사고</span>`
        : `${fmtTok(totalReas)} <span style="font-size:14px;color:var(--text-2)">추론 토큰</span>`);
    const thinkSubParts = [];
    if (ccSp.thinking_turns > 0) thinkSubParts.push(`CC ${fmtCount(ccSp.thinking_turns)}턴 사고`);
    if (agySp.thinking_chars > 0) thinkSubParts.push(`AGY 사고 텍스트 ${(agySp.thinking_chars/1e6).toFixed(1)}M자 (원고지 ${(manuscriptPages/10000).toFixed(1)}만&nbsp;매)`);
    if (totalReas > 0 && !ccThinkPct) thinkSubParts.push(`전체 출력 중 추론 ${(totalReas*100/Math.max(tot.output,1)).toFixed(1)}%`);
    const reqGb = ccSp.req_gib ? Math.round(ccSp.req_gib * 1.073741824) : 0;

    document.getElementById("human-scale-cards").innerHTML = `
      <div class="scale-card"><div class="scale-eyebrow" style="color:var(--sky)">${ccSp.req_gib ? "JSON API 업로드 트래픽" : "누적 처리 텍스트 환산"}</div><div class="scale-big num">${ccSp.req_gib ? `${ccSp.req_gib} GiB` : `~${(tot.total*4/1073741824).toFixed(1)} GiB`}</div><div class="scale-desc num">${ccSp.req_gib ? `CC 프록시 순수 요청 JSON만 약 ${fmtInt(reqGb)} GB 전송 (응답 ${ccSp.resp_gib} GiB)` : "토큰당 약 4바이트 기준 순수 텍스트 환산 크기"}</div></div>
      <div class="scale-card"><div class="scale-eyebrow" style="color:var(--gold)">${ccSp.total_wait_hours ? "누적 AI 응답 대기 시간" : "추정 총 가동 시간"}</div><div class="scale-big num">${ccSp.total_wait_hours ? `${fmtInt(ccSp.total_wait_hours)}h <span style="font-size:14px;color:var(--text-2)">(${(ccSp.total_wait_hours/24).toFixed(1)}일)</span>` : `~${fmtInt(DATA.highlights.active_hours_pg.total_hours)}h`}</div><div class="scale-desc num">${ccSp.total_wait_hours ? `60초+ 장고 호출 ${fmtInt(ccSp.calls_over_60s)}회 · 단일 최장 ${(ccSp.max_latency_s/60).toFixed(1)}분` : "실측 5분 활성 버킷·출력량 기반 추정 작업 시간"}</div></div>
      <div class="scale-card"><div class="scale-eyebrow" style="color:var(--pink)">도서 환산 스케일 (10만 tok/권)</div><div class="scale-big num">출력 ~${fmtInt(booksOut)}권</div><div class="scale-desc num">생성 출력만 장편소설 ${fmtInt(booksOut)}권 · 처리 총량 약 ${booksTotal >= 10000 ? `${(booksTotal/10000).toFixed(0)}만` : fmtInt(booksTotal)} 권</div></div>
      <div class="scale-card"><div class="scale-eyebrow" style="color:var(--mint)">Extended Thinking · 추론량</div><div class="scale-big num">${thinkBig}</div><div class="scale-desc num">${thinkSubParts.join(" · ") || "추론·사고 턴 로그 미포함"}</div></div>
    `;
  }

  /* 8. SPEED & RELIABILITY & VERSIONS (Graceful Degradation!) */
  function renderSpeedReliabilityVersions() {
    const sec = document.getElementById("capture-speed-reliability");
    const sr = DATA.speed_and_reasoning || {};
    if (!sr.model_speed_rank || sr.model_speed_rank.length === 0) {
      sec.classList.add("hidden");
      return;
    }
    sec.classList.remove("hidden");
    const rank = sr.model_speed_rank, maxP90 = Math.max(...rank.map(r => r.p90_tps || r.med_tps), 1);
    document.getElementById("speed-rank-wrap").innerHTML = rank.map(m => {
      const col = PROV_META[m.provider]?.color || modelColor(m.model);
      return `<div class="spd-row"><div class="mono" style="font-weight:800;color:#fff;white-space:nowrap;overflow:hidden;text-overflow:ellipsis" title="${esc(m.model)}">${esc(shortModel(m.model))}</div><div class="spd-track"><div class="spd-p90" style="width:${Math.max(3,(m.p90_tps||m.med_tps)*100/maxP90).toFixed(1)}%;background:${col}"></div><div class="spd-med" style="width:${Math.max(3,m.med_tps*100/maxP90).toFixed(1)}%;background:${col}"></div></div><span class="num" style="font-weight:900;color:#fff;text-align:right">${Number(m.med_tps).toFixed(1)} <span style="font-size:10px;color:var(--text-3)">med</span></span><span class="num" style="font-weight:700;color:var(--text-2);text-align:right">${Number(m.p90_tps || m.med_tps).toFixed(1)} <span style="font-size:10px;color:var(--text-3)">p90</span></span></div>`;
    }).join("") + `<div style="margin-top:8px;font-size:11px;color:var(--text-3)">진한 막대 = 중앙값(Median), 연한 막대 = 상위 10%(P90) tok/s · 실측 추론 속도</div>`;

    const lat = sr.latency_buckets || [], http = sr.http_status_dist || [], vers = DATA.distributions.cc_versions || [];
    const hasLat = lat.length > 0 || http.length > 0;
    const hasVer = vers.length > 0;
    const rightCol = document.getElementById("speed-right-col");
    const mainGrid = document.getElementById("speed-main-grid");
    const sTitle = document.getElementById("speed-sec-title");

    if (!hasLat && !hasVer) {
      rightCol.classList.add("hidden");
      mainGrid.style.gridTemplateColumns = "1fr";
      if (sTitle) sTitle.textContent = `${DATA.meta.year} 모델 출력 속도 실측 랭킹 (로컬 GPU · 추론 백엔드)`;
    } else {
      rightCol.classList.remove("hidden");
      mainGrid.style.gridTemplateColumns = "";
      if (sTitle) sTitle.textContent = `${DATA.meta.year} 모델 출력 속도 진화 · 응답 레이턴시 · HTTP 신뢰성 & CLI 버전 연대기`;
      document.getElementById("latency-panel").classList.toggle("hidden", !hasLat);
      document.getElementById("versions-panel").classList.toggle("hidden", !hasVer);
      if (hasLat) {
        const latTot = lat.reduce((a, b) => a + b.calls, 0) || 1, maxLat = Math.max(...lat.map(b => b.calls), 1);
        const httpTot = http.reduce((a, b) => a + b.calls, 0) || 1, ok200 = http.find(x => x.status_code === 200)?.calls || 0;
        document.getElementById("http-ok-badge").textContent = `200 OK ${(ok200*100/httpTot).toFixed(2)}%`;
        const errChips = http.filter(x => x.status_code !== 200).slice(0, 7).map(x => `<span class="ver-chip num" style="${x.status_code===429||x.status_code===529?"border-color:rgba(244,104,104,0.4);color:#f69393":""}">${x.status_code}: ${fmtInt(x.calls)}</span>`).join("");
        document.getElementById("latency-http-wrap").innerHTML = lat.map((b, i) => `<div class="h-row" style="grid-template-columns:62px 1fr 72px 44px;padding:4px 0;"><span class="h-lbl mono">${esc(b.label)}</span><div class="h-track"><div style="width:${Math.max(2, b.calls*100/maxLat).toFixed(1)}%;background:${i>=4?"#f0883e":"#56c4f5"}"></div></div><span class="h-val num">${fmtInt(b.calls)}</span><span class="h-pct num">${(b.calls*100/latTot).toFixed(1)}%</span></div>`).join("") + `<div style="margin-top:8px;padding-top:8px;border-top:1px solid var(--border);font-size:11px;color:var(--text-2);font-weight:700">HTTP 비정상 응답 (${fmtInt(httpTot - ok200)}건 / ${((httpTot-ok200)*100/httpTot).toFixed(2)}%)</div><div class="ver-strip">${errChips}</div>`;
      }
      if (hasVer) {
        document.getElementById("ver-count-badge").textContent = `총 ${vers.length}개 버전 (${vers[0].cc_version} → ${vers.at(-1).cc_version})`;
        const majorVers = vers.filter(v => v.n >= 3000 || v === vers[0] || v === vers.at(-1));
        document.getElementById("versions-wrap").innerHTML = `<div style="font-size:12px;color:var(--text-2);margin-bottom:6px"><code class="mono" style="color:#fff">v${esc(vers[0].cc_version)}</code> → <code class="mono" style="color:var(--gold)">v${esc(vers.at(-1).cc_version)}</code> 총 <strong style="color:#fff">${vers.length}회</strong> 업그레이드</div><div class="ver-strip">${majorVers.map(v => `<span class="ver-chip ${v.n>=20000?"major":""} mono">v${esc(v.cc_version)} <span style="opacity:0.7">(${v.first_d.slice(5)} · ${fmtCount(v.n)})</span></span>`).join("")}</div>`;
      }
    }
  }

  /* 9. TOP TOOLS (+ 5-PILLAR TOOL DNA) + TOP MODELS */
  function renderToolsAndModels() {
    const tools = DATA.tools || { canonical_top: [], raw_top: [], total_tool_calls: 0 };
    const agySp = DATA.speed_and_reasoning?.agy || {};
    const toolsPanel = document.getElementById("tools-panel");
    const tmGrid = document.getElementById("tm-grid");

    if (!tools.total_tool_calls) {
      toolsPanel.classList.add("hidden");
      tmGrid.style.gridTemplateColumns = "1fr";
    } else {
      toolsPanel.classList.remove("hidden");
      tmGrid.style.gridTemplateColumns = "";
      document.getElementById("tools-total-badge").textContent = `총 ${fmtCount(tools.total_tool_calls)} 호출`;
      const burstEl = document.getElementById("tools-burst-badge");
      if (agySp.max_tool_burst) { burstEl.textContent = `최대 ${agySp.max_tool_burst}병렬/턴`; burstEl.classList.remove("hidden"); }
      else { burstEl.classList.add("hidden"); }

      const dna = DATA.distributions.tool_dna || [];
      const dnaTot = dna.reduce((a, b) => a + b.calls, 0) || 1;
      document.getElementById("tool-dna-wrap").innerHTML = dna.length ? `
        <div class="dna-bar">${dna.map(d => `<div style="width:${(d.calls*100/dnaTot).toFixed(1)}%;background:${d.color}" title="${esc(d.label)}: ${fmtCount(d.calls)}"></div>`).join("")}</div>
        <div class="dna-legs num">${dna.map(d => `<span class="leg-item"><span class="leg-dot" style="background:${d.color}"></span>${esc(d.label)} <strong style="color:#fff">${(d.calls*100/dnaTot).toFixed(1)}%</strong></span>`).join("")}</div>
      ` : "";

      const icoColors = ["#e0863a", "#5298f2", "#8b7cf6", "#3bc487", "#e3639d", "#50b8e6", "#d99b32", "#7588a8", "#9ce04b", "#f07654", "#6e8cf5", "#43bfa5"];
      const icoGlyph = (label) => {
        const s = 'width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"';
        const l = String(label || "").toLowerCase();
        if (l.includes("터미널") || ["bash", "run_command", "exec", "shell", "execute_command"].includes(l)) return `<svg ${s}><polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/></svg>`;
        if (l.includes("읽기") || ["read", "read_file", "readfile"].includes(l)) return `<svg ${s}><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="8" y1="13" x2="16" y2="13"/><line x1="8" y1="17" x2="13" y2="17"/></svg>`;
        if (l.includes("수정") || ["edit", "edit_file", "apply_patch"].includes(l)) return `<svg ${s}><path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4z"/></svg>`;
        if (l.includes("쓰기") || ["write", "write_file"].includes(l)) return `<svg ${s}><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><line x1="12" y1="11" x2="12" y2="17"/><line x1="9" y1="14" x2="15" y2="14"/></svg>`;
        if (l.includes("웹") || ["websearch", "webfetch", "search_web"].includes(l)) return `<svg ${s}><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>`;
        if (l.includes("검색") || ["grep", "glob", "search_files"].includes(l)) return `<svg ${s}><circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>`;
        if (l.includes("에이전트") || l.includes("위임") || l.includes("subagent") || l === "agent" || l === "task") return `<svg ${s}><rect x="9" y="2" width="6" height="5" rx="1"/><rect x="2" y="17" width="6" height="5" rx="1"/><rect x="16" y="17" width="6" height="5" rx="1"/><path d="M12 7v5M5 17v-3a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v3"/></svg>`;
        if (l.includes("작업") || l.includes("체크")) return `<svg ${s}><polyline points="9 11 12 14 22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/></svg>`;
        return `<svg ${s}><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09"/></svg>`;
      };

      if (state.toolsMode === "canonical") {
        const list = tools.canonical_top.slice(0, 12), maxC = Math.max(...list.map(t => t.calls), 1);
        document.getElementById("tools-list").innerHTML = list.map((t, i) => {
          const bg = icoColors[i % icoColors.length];
          const parts = ACTIVE_PROVS.map(pk => {
            const cnt = t.by_provider?.[pk] ?? t[`${pk}_calls`] ?? 0;
            return cnt > 0 ? `${PROV_META[pk].short} ${fmtCount(cnt)}` : null;
          }).filter(Boolean);
          return `<div class="tool-row"><span class="tool-rank num">${i + 1}</span><span class="tool-ico" style="background:${bg}">${icoGlyph(t.label)}</span><div class="tool-name-wrap"><div class="tool-name">${esc(t.label)}</div><div class="tool-meta num">${esc(parts.join(" · "))}</div></div><div class="bar-track"><div class="bar-fill" style="width:${Math.max(2.2, t.calls*100/maxC).toFixed(1)}%;background:linear-gradient(90deg,${bg},#f5b942)"></div></div><span class="tool-calls num">${fmtCount(t.calls)}</span>${t.err_pct !== null ? `<span class="tool-err num">× ${t.err_pct.toFixed(1)}%</span>` : `<span class="tool-err ok num">—</span>`}</div>`;
        }).join("");
      } else {
        const list = tools.raw_top.filter(t => state.provider === "all" || t.provider === state.provider).slice(0, 14), maxC = Math.max(...list.map(t => t.calls), 1);
        document.getElementById("tools-list").innerHTML = list.map((t, i) => {
          const pcol = PROV_META[t.provider]?.color || "#f0883e";
          return `<div class="tool-row"><span class="tool-rank num">${i + 1}</span><span class="tool-ico" style="background:${pcol}">${icoGlyph(t.tool)}</span><div class="tool-name-wrap"><div class="tool-name mono">${esc(t.tool)}</div><div class="tool-meta">${esc(PROV_META[t.provider]?.name || t.provider)}</div></div><div class="bar-track"><div class="bar-fill" style="width:${Math.max(2.2, t.calls*100/maxC).toFixed(1)}%;background:${pcol}"></div></div><span class="tool-calls num">${fmtCount(t.calls)}</span>${t.err_pct !== null ? `<span class="tool-err num">× ${t.err_pct.toFixed(1)}%</span>` : `<span class="tool-err ok num">—</span>`}</div>`;
        }).join("");
      }
    }

    const includeArch = state.mode === "full_2026";
    const models = DATA.models.filter(m => state.provider === "all" || m.provider === state.provider).map(m => {
      const calls = m.calls + (includeArch ? (m.archive_calls || 0) : 0);
      const uIn = m.uncached_in + (includeArch ? (m.archive_uncached_in || 0) : 0);
      const cw = m.cache_write + (includeArch ? (m.archive_cache_write || 0) : 0);
      const cr = m.cache_read + (includeArch ? (m.archive_cache_read || 0) : 0);
      const out = m.output + (includeArch ? (m.archive_output || 0) : 0);
      const tot = uIn + cw + cr + out, totIn = uIn + cw + cr;
      return { ...m, calls, tot, cacheHit: totIn > 0 ? (cr * 100 / totIn) : 0, firstD: (includeArch && m.first_date_with_archive) ? m.first_date_with_archive : m.first_date };
    }).filter(m => m.tot > 0 && m.model !== "(unknown)").sort((a, b) => b.tot - a.tot);

    document.getElementById("models-count-badge").textContent = `${models.length}개 모델 운용`;
    const topModels = models.slice(0, 14), maxMT = Math.max(...topModels.map(m => m.tot), 1);
    document.getElementById("models-list").innerHTML = topModels.map(m => {
      const pm = PROV_META[m.provider] || { short: m.provider, color: "#8b7cf6" };
      const tpsBadge = m.med_tps ? ` · ${m.med_tps} t/s` : "";
      return `<div class="model-row"><span class="prov-tag" style="background:${hexToRgba(pm.color, 0.18)};color:${pm.color}">${esc(pm.short)}</span><div style="min-width:0"><div class="model-name mono" title="${esc(m.model)}">${esc(m.model)}</div><div class="model-sub num">${m.firstD.slice(5)}~${m.last_date.slice(5)} · ${fmtCount(m.calls)} 호출${tpsBadge}</div></div><div class="bar-track"><div class="bar-fill" style="width:${Math.max(2.2, m.tot*100/maxMT).toFixed(1)}%;background:${pm.color}"></div></div><span class="model-tok num">${fmtTok(m.tot)}</span><span class="model-cache num">${m.cacheHit.toFixed(0)}%</span></div>`;
    }).join("");
  }

  /* 10. HARNESS TELEMETRY + QUOTA + 3-MODE ROI / HOMELAB ELECTRICITY SIMULATOR */
  function renderTelemetry() {
    const ht = DATA.harness_telemetry;
    const telCardsEl = document.getElementById("tel-cards");
    const quotaPanelEl = document.getElementById("quota-panel");
    const bottomGridEl = document.getElementById("tel-bottom-grid");
    const telTitleEl = document.getElementById("tel-sec-title");
    const telBadgeEl = document.getElementById("tel-sec-badge");

    if (!ht) {
      if (telTitleEl) telTitleEl.textContent = HAS_LOCAL && !IS_SUB_ONLY
        ? "클라우드 API 환산 절감액 · 로컬 홈랩 전기세 & 비용 ROI 시뮬레이터"
        : "API 종량제 환산 & 구독제 / 실지출 ROI 분석";
      if (telBadgeEl) telBadgeEl.textContent = HAS_LOCAL && !IS_SUB_ONLY ? "Homelab & API Value Simulator" : "Subscription & API Value Simulator";
      telCardsEl.classList.add("hidden");
      quotaPanelEl.classList.add("hidden");
      bottomGridEl.style.gridTemplateColumns = "1fr";
      renderRoiPanel();
      return;
    }

    if (telTitleEl) telTitleEl.textContent = "하네스 · 프록시 · 구독 쿼터 텔레메트리 & 구독제 ROI 분석";
    if (telBadgeEl) telBadgeEl.textContent = "Engineering Metrics & Value";
    telCardsEl.classList.remove("hidden");
    quotaPanelEl.classList.remove("hidden");
    bottomGridEl.style.gridTemplateColumns = "";

    const cd = ht.cache_diagnostics, cp = ht.compaction, bg = ht.budget, rl = ht.cc_ratelimit_headers;
    const agySub = (DATA.highlights.subagents || []).find(s => s.provider === "antigravity-cli") || { total_sessions: 0, subagent_sessions: 0 };
    const realDels = (ht.delegations || []).filter(d => !["test", "a", "b"].includes(d.cli_id));
    const delTotal = realDels.reduce((a, b) => a + b.runs, 0);
    const cliShort = { "antigravity-cli": "AGY", "claude-code": "CC", "gemini-cli": "Gemini", "openai-codex": "Codex" };
    const topDels = realDels.slice(0, 2).map(d => `${cliShort[d.cli_id] || d.cli_id} ${fmtInt(d.runs)}`);
    const restDel = realDels.slice(2).reduce((a, b) => a + b.runs, 0);
    if (restDel > 0) topDels.push(`기타 ${fmtInt(restDel)}`);
    const delBreakdown = topDels.length ? ` (${topDels.join(" · ")})` : "";
    const qbAgy5 = ht.quota_buckets.find(b => b.bucket_id === "gemini-5h"), qbAgyW = ht.quota_buckets.find(b => b.bucket_id === "gemini-weekly"), qbCdxW = ht.quota_buckets.find(b => b.bucket_id === "codex:primary");

    telCardsEl.innerHTML = `
      <div class="tel-card"><div class="tel-head"><span>프롬프트 캐시 진단</span><span style="color:var(--mint)">CC Proxy</span></div><div class="tel-big num">${fmtCount(cd.total_checks)} <span style="font-size:13px;color:var(--text-2);font-weight:700">검사</span></div><div class="tel-lines num"><div class="tel-line"><span>도구 재정렬 보정</span><strong>${fmtInt(cd.tools_reordered_count)}회</strong></div><div class="tel-line"><span>1h TTL 캐시 주입</span><strong>${fmtInt(cd.ttl_injected_count)}회</strong></div><div class="tel-line"><span>프리픽스 드리프트 감지</span><strong>${fmtInt(cd.drifted_count)}회</strong></div></div></div>
      <div class="tel-card"><div class="tel-head"><span>컨텍스트 컴팩션 · 버짓</span><span style="color:var(--sky)">Memory Ops</span></div><div class="tel-big num">${fmtCount(cp.total_events)} <span style="font-size:13px;color:var(--text-2);font-weight:700">컴팩션</span></div><div class="tel-lines num"><div class="tel-line"><span>단일 세션 최다 / 평균</span><strong>${fmtInt(cp.max_in_one_session)}회 / ${cp.avg_per_session}회</strong></div><div class="tel-line"><span>누적 정리 메시지</span><strong>${fmtInt(cp.total_dropped_msgs)}건</strong></div><div class="tel-line"><span>버짓 트렁케이션</span><strong>${fmtInt(bg.truncated_events)}회</strong></div></div></div>
      <div class="tel-card"><div class="tel-head"><span>구독 쿼터 &amp; 한도 실측</span><span style="color:var(--gold)">Rate Limits</span></div><div class="tel-big num">${fmtInt(rl.rejected_5h_or_7d)} <span style="font-size:13px;color:var(--text-2);font-weight:700">CC 한도 도달</span></div><div class="tel-lines num"><div class="tel-line"><span>CC 5h / 7d 최고 소진</span><strong>${Math.round((rl.max_5h_util||0)*100)}% / ${Math.round((rl.max_7d_util||0)*100)}%</strong></div><div class="tel-line"><span>AGY 5h / 주간 최저 잔여</span><strong style="color:var(--sky)">${qbAgy5?.min_remaining_pct}% / ${qbAgyW?.min_remaining_pct}%</strong></div><div class="tel-line"><span>Codex 주간 최저 잔여</span><strong style="color:var(--mint)">${qbCdxW?.min_remaining_pct}% (락아웃 0회)</strong></div></div></div>
      <div class="tel-card"><div class="tel-head"><span>서브에이전트 &amp; 병렬 스웜</span><span style="color:var(--indigo)">Orchestration</span></div><div class="tel-big num">${(agySub.subagent_sessions * 100 / Math.max(agySub.total_sessions, 1)).toFixed(1)}% <span style="font-size:13px;color:var(--text-2);font-weight:700">AGY 서브비율</span></div><div class="tel-lines num"><div class="tel-line"><span>단일 부모 최대 스폰</span><strong style="color:var(--gold)">${DATA.highlights.max_subagent_fanout}개 서브에이전트</strong></div><div class="tel-line"><span>4+ 병렬 도구 버스트</span><strong>${fmtInt(DATA.speed_and_reasoning.agy.burst_4plus)}회 (최대 ${DATA.speed_and_reasoning.agy.max_tool_burst})</strong></div><div class="tel-line"><span>멀티 CLI 위임 실행</span><strong>${fmtInt(delTotal)}건${delBreakdown}</strong></div></div></div>
    `;

    const qd = ht.quota_daily || [], dates = [...new Set(qd.map(r => r.date))].sort(), byKey = {};
    for (const r of qd) byKey[`${r.bucket_id}|${r.date}`] = r.min_rem_pct;
    const W = 740, H = 200, padL = 42, padR = 24, padT = 12, padB = 26, pW = W - padL - padR, pH = H - padT - padB;
    const xOf = (i) => padL + (dates.length > 1 ? (i / (dates.length - 1)) * pW : pW / 2), yOf = (pct) => padT + pH * (1 - pct / 100);
    let qsvg = `<svg viewBox="0 0 ${W} ${H}" width="100%" style="display:block">`;
    [0, 25, 50, 75, 100].forEach(v => { const y = yOf(v); qsvg += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="${v===25?"rgba(244,104,104,0.28)":"rgba(255,255,255,0.07)"}" stroke-dasharray="${v===0?"":"3 3"}"/><text x="${padL-7}" y="${y+3.5}" text-anchor="end" fill="#77849c" font-size="10" font-weight="600" class="num">${v}%</text>`; });
    [{ id: "gemini-5h", color: "#58a6ff", w: 2.0 }, { id: "gemini-weekly", color: "#8b7cf6", w: 2.4 }, { id: "codex:primary", color: "#4cd48c", w: 2.6 }].forEach(ln => {
      let dPath = "", dots = "", started = false;
      dates.forEach((dt, i) => {
        const val = byKey[`${ln.id}|${dt}`];
        if (val === undefined) { started = false; return; }
        const x = xOf(i), y = yOf(val);
        dPath += `${started ? "L" : "M"}${x.toFixed(1)},${y.toFixed(1)} `;
        started = true;
        dots += `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="2.7" fill="${ln.color}"/>`;
      });
      if (dPath) qsvg += `<path d="${dPath}" fill="none" stroke="${ln.color}" stroke-width="${ln.w}" stroke-linecap="round" stroke-linejoin="round"/>${dots}`;
    });
    const tickStep = Math.max(1, Math.floor(dates.length / 7));
    dates.forEach((dt, i) => { if (i % tickStep === 0 || i === dates.length - 1) { if (i !== dates.length - 1 && dates.length - 1 - i < tickStep * 0.5) return; qsvg += `<text x="${xOf(i).toFixed(1)}" y="${H-6}" text-anchor="middle" fill="${i===dates.length-1?"#fff":"#77849c"}" font-size="10" font-weight="700" class="num">${dt.slice(5).replace("-","/")}</text>`; } });
    document.getElementById("quota-chart-wrap").innerHTML = qsvg + `</svg>`;
    renderRoiPanel();
  }

  function renderRoiPanel() {
    const sum = DATA.summaries[state.mode], totalUsd = sum.totals.api_usd_est || 0;
    document.querySelectorAll("[data-roimode]").forEach(b => b.classList.toggle("active", b.dataset.roimode === state.roiMode));
    const titleEl = document.getElementById("roi-panel-title");
    const rows = ACTIVE_PROVS.map(pk => ({
      pk, k: PROV_META[pk].name, usd: sum.providers[pk]?.api_usd_est || 0,
      actual: sum.providers[pk]?.actual_usd || 0, c: PROV_META[pk].color,
    }));

    if (state.roiMode === "local") {
      if (titleEl) titleEl.textContent = "로컬 홈랩 전기요금 vs 클라우드 API 환산 절감액";
      const kwh = (state.localWatts / 1000.0) * state.localHours;
      const elecKrw = kwh * state.kwhKrw;
      const elecUsd = Math.max(0.01, elecKrw / Math.max(state.fxKrw, 1));
      const apiActual = sum.totals.actual_usd || 0;
      const totalOutOfPocketUsd = elecUsd + apiActual;
      const saveMult = (totalUsd / Math.max(totalOutOfPocketUsd, 0.01)).toFixed(1);
      const netSaveUsd = Math.max(0, totalUsd - totalOutOfPocketUsd);

      document.getElementById("api-est-body").innerHTML = `
        <div style="display:flex;align-items:baseline;justify-content:space-between;margin-bottom:10px;gap:10px;flex-wrap:wrap;">
          <div>
            <div style="font-size:28px;font-weight:900;color:var(--mint);line-height:1" class="num">~${fmtUsd(netSaveUsd)} 절감</div>
            <div style="font-size:11.5px;color:var(--text-2);margin-top:3px;font-weight:600" class="num">API 정가 ~${fmtUsd(totalUsd)} (${fmtKrwApprox(totalUsd)}) · 추정 전기료 ${fmtInt(elecKrw)}원 (${kwh.toFixed(0)} kWh)${apiActual > 0 ? ` + API 실지출 ${fmtUsd(apiActual)}` : ""}</div>
          </div>
          <div style="text-align:right">
            <div style="font-size:20px;font-weight:900;color:var(--gold);line-height:1" class="num">${saveMult}× 효율</div>
            <div style="font-size:11px;color:var(--text-2);margin-top:2px" class="num">${state.localWatts}W × ${fmtInt(state.localHours)}h @ ${state.kwhKrw}원/kWh</div>
          </div>
        </div>
        ${rows.map(r => `<div class="api-row"><span style="font-size:12px;font-weight:800;color:#fff;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${esc(r.k)}</span><div class="bar-track"><div class="bar-fill" style="width:${(totalUsd>0?r.usd*100/totalUsd:0).toFixed(1)}%;background:${r.c}"></div></div><span class="num" style="font-size:13px;font-weight:800;color:#fff;text-align:right">${fmtUsd(r.usd)}</span><span class="num" style="font-size:11.5px;font-weight:700;color:var(--text-2);text-align:right">${(totalUsd>0?r.usd*100/totalUsd:0).toFixed(1)}%</span></div>`).join("")}
        <div class="roi-inputs no-screenshot">
          <div class="roi-inp-box"><label>추론 평균 전력 (W)</label><input type="number" id="inp-watts" value="${state.localWatts}" min="20" step="25"></div>
          <div class="roi-inp-box"><label>전기요금 단가 (원/kWh)</label><input type="number" id="inp-kwh" value="${state.kwhKrw}" min="50" step="10"></div>
          <div class="roi-inp-box"><label>추론 가동 시간 (h)</label><input type="number" id="inp-lhrs" value="${state.localHours}" min="1" step="10"></div>
        </div>
        <div style="margin-top:8px;font-size:10.8px;color:var(--text-3);line-height:1.45">* GPU·시스템 평균 소비전력과 가동 시간을 직접 조정해 홈랩 전기세 대비 클라우드 API 환산 절감액을 즉시 계산할 수 있습니다. (하드웨어 감가상각 미포함)</div>
      `;
      document.getElementById("inp-watts")?.addEventListener("change", e => { state.localWatts = Math.max(1, Number(e.target.value) || 350); renderRoiPanel(); });
      document.getElementById("inp-kwh")?.addEventListener("change", e => { state.kwhKrw = Math.max(1, Number(e.target.value) || 200); renderRoiPanel(); });
      document.getElementById("inp-lhrs")?.addEventListener("change", e => { state.localHours = Math.max(1, Number(e.target.value) || 1); renderRoiPanel(); });
      return;
    }

    if (state.roiMode === "api") {
      if (titleEl) titleEl.textContent = "API 실제 과금액 vs 정가 환산 효율";
      const actualTot = sum.totals.actual_usd || 0;
      const effSpend = Math.max(0.01, actualTot);
      const tokPerDollar = actualTot > 0 ? fmtTok(sum.totals.total / effSpend) : "—";
      document.getElementById("api-est-body").innerHTML = `
        <div style="display:flex;align-items:baseline;justify-content:space-between;margin-bottom:10px;gap:10px;flex-wrap:wrap;">
          <div>
            <div style="font-size:28px;font-weight:900;color:var(--sky);line-height:1" class="num">${actualTot > 0 ? fmtUsd(actualTot) : "기록 없음"}</div>
            <div style="font-size:11.5px;color:var(--text-2);margin-top:3px;font-weight:600" class="num">${actualTot > 0 ? `${fmtKrwApprox(actualTot)} 실지출 (정가 환산 참고 ~${fmtUsd(totalUsd)})` : `로그/CSV에 cost 필드 미포함 · 정가 환산 참고 ~${fmtUsd(totalUsd)}`}</div>
          </div>
          <div style="text-align:right">
            <div style="font-size:20px;font-weight:900;color:var(--mint);line-height:1" class="num">${actualTot > 0 ? `$1당 ${tokPerDollar}` : `${fmtUsd(totalUsd)}`}</div>
            <div style="font-size:11px;color:var(--text-2);margin-top:2px" class="num">${actualTot > 0 ? "실제 과금 기준 토큰 효율" : "API 정가 추정치"}</div>
          </div>
        </div>
        ${rows.map(r => {
          const val = actualTot > 0 ? r.actual : r.usd;
          const denom = actualTot > 0 ? actualTot : Math.max(totalUsd, 1);
          return `<div class="api-row"><span style="font-size:12px;font-weight:800;color:#fff;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${esc(r.k)}</span><div class="bar-track"><div class="bar-fill" style="width:${(val*100/denom).toFixed(1)}%;background:${r.c}"></div></div><span class="num" style="font-size:13px;font-weight:800;color:#fff;text-align:right">${fmtUsd(val)}</span><span class="num" style="font-size:11.5px;font-weight:700;color:var(--text-2);text-align:right">${(val*100/denom).toFixed(1)}%</span></div>`;
        }).join("")}
        <div style="margin-top:8px;font-size:10.8px;color:var(--text-3);line-height:1.45">* OpenRouter CSV · DeepSeek CSV · Cline/Roo · OpenCode · LiteLLM 로그의 실제 <code class="mono">cost</code> 합산을 표시합니다.</div>
      `;
      return;
    }

    // Subscription ROI mode
    if (titleEl) titleEl.textContent = "API 종량제 환산 & 구독제 효율 참고";
    const totalSpend = Math.max(1, ACTIVE_PROVS.reduce((a, k) => a + (Number(state.subSpend[k]) || 0), 0));
    const roiMult = (totalUsd / totalSpend).toFixed(1), tokPerDollar = fmtTok(sum.totals.total / totalSpend);
    const inpCols = Math.min(ACTIVE_PROVS.length, 4);
    document.getElementById("api-est-body").innerHTML = `
      <div style="display:flex;align-items:baseline;justify-content:space-between;margin-bottom:10px;gap:10px;flex-wrap:wrap;">
        <div><div style="font-size:28px;font-weight:900;color:var(--gold);line-height:1" class="num">~${fmtUsd(totalUsd)}</div><div style="font-size:11.5px;color:var(--text-2);margin-top:3px;font-weight:600" class="num">${fmtKrwApprox(totalUsd)} 상당 (API 정가 참고 추정)</div></div>
        <div style="text-align:right"><div style="font-size:20px;font-weight:900;color:var(--mint);line-height:1" class="num">${roiMult}× 가치</div><div style="font-size:11px;color:var(--text-2);margin-top:2px" class="num">예시 지출 ${fmtUsd(totalSpend)} · $1당 ${tokPerDollar}</div></div>
      </div>
      ${rows.map(r => `<div class="api-row"><span style="font-size:12px;font-weight:800;color:#fff;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${esc(r.k)}</span><div class="bar-track"><div class="bar-fill" style="width:${(totalUsd>0?r.usd*100/totalUsd:0).toFixed(1)}%;background:${r.c}"></div></div><span class="num" style="font-size:13px;font-weight:800;color:#fff;text-align:right">${fmtUsd(r.usd)}</span><span class="num" style="font-size:11.5px;font-weight:700;color:var(--text-2);text-align:right">${(totalUsd>0?r.usd*100/totalUsd:0).toFixed(1)}%</span></div>`).join("")}
      <div class="roi-inputs no-screenshot" style="grid-template-columns:repeat(${Math.max(1, inpCols)}, minmax(0, 1fr))">
        ${ACTIVE_PROVS.map(k => `<div class="roi-inp-box"><label>${esc(PROV_META[k].short)} 연간 구독료 ($)</label><input type="number" id="inp-sub-${esc(k)}" value="${state.subSpend[k] || 0}" min="0" step="10"></div>`).join("")}
      </div>
      <div style="margin-top:8px;font-size:10.8px;color:var(--text-3);line-height:1.45">* 상단 배수(${roiMult}×)는 연간 합산 지출 예시(${fmtUsd(totalSpend)}) 기준이며, 웹에서 실제 구독료/비용을 입력해 즉시 조정할 수 있습니다.</div>
    `;
    ACTIVE_PROVS.forEach(k => {
      const el = document.getElementById("inp-sub-" + k);
      if (el) el.addEventListener("change", ev => { state.subSpend[k] = Number(ev.target.value) || 0; renderRoiPanel(); });
    });
  }

  function renderFooter() {
    let provRanges = "";
    if (DATA.meta?.provider_meta) {
      provRanges = ACTIVE_PROVS.map(pk => {
        const r = PROV_META[pk].range || `${DATA.summaries[state.mode].providers[pk]?.first_date || "-"} ~ ${DATA.summaries[state.mode].providers[pk]?.last_date || "-"}`;
        return `${PROV_META[pk].short}(${r})`;
      }).join(" · ");
    } else {
      provRanges = [
        ["CC", DATA.meta.cc_pg_range],
        ["AGY", DATA.meta.agy_pg_range],
        ["Codex", DATA.meta.codex_pg_range ? `${DATA.meta.codex_pg_range}, 캐시 중복 분리 보정` : null],
      ].filter(([, r]) => r && r !== "- ~ -" && r !== "-").map(([k, r]) => `${k}(${r})`).join(" · ");
    }
    document.getElementById("footer-notes").innerHTML = `
      <div><strong style="color:var(--text-2)">${DATA.meta.year} AI Wrapped</strong> · 생성 ${esc(DATA.meta.generated_at_kst)}${provRanges ? ` · ${esc(provRanges)}` : ""}</div>
      <div><strong style="color:var(--mint)">Privacy Clean</strong> · 프롬프트·세션 제목·경로·호스트명·계정 정보 0건 포함</div>
    `;
  }

  function renderAll() {
    document.body.classList.toggle("screenshot-mode", state.screenshotMode);
    document.body.classList.toggle("hide-api-est", !state.showApiEst);
    const daily = getFilteredDaily();
    renderPoster();
    renderHero(daily);
    renderKPIs(daily);
    renderTrend(daily);
    renderComposition();
    renderQuartersAndMonths();
    renderGrowthVelocity();
    renderRadarArchetypeSwarm();
    renderSubscriptionsAndEvo();
    renderHighlightsAndHeatmaps(daily);
    renderContextSessionsScale();
    renderSpeedReliabilityVersions();
    renderToolsAndModels();
    renderTelemetry();
    renderFooter();
    if (typeof syncCardPickerUI === "function") syncCardPickerUI();
    if (typeof studioState !== "undefined" && studioState.modalOpen) renderStudioModal();
  }

  /* ==================== CARD EXPORT STUDIO ENGINE ==================== */
  const CARD_CATALOG = [
    { id: "poster",       sec: "0. 포스터",      title: "원샷 요약 포스터",              elId: "poster-card",       naturalSpan: "full", wrapTitle: null,                      storyOrder: 10 },
    { id: "hero",         sec: "1. 개요",        title: "히어로 배너 (총 토큰·스트릭)",   elId: "hero-banner",       naturalSpan: "full", wrapTitle: null,                      storyOrder: 20 },
    { id: "kpis",         sec: "1. 개요",        title: "핵심 KPI 8종 카드",            elId: "kpi-grid",          naturalSpan: "full", wrapTitle: "핵심 KPI 요약",            storyOrder: 30 },
    { id: "quarters",     sec: "2. 분기·월별",   title: "분기별 결산 (Q1~Q4)",          elId: "quarter-cards",     naturalSpan: "full", wrapTitle: "2026 분기별 결산 (Q1~Q4)", storyOrder: 40 },
    { id: "monthly",      sec: "2. 분기·월별",   title: "월별 추이 & 누적 마일스톤",      elId: "card-monthly",      naturalSpan: "full", wrapTitle: null,                      storyOrder: 50 },
    { id: "trend",        sec: "1. 개요",        title: "토큰 추이 차트",               elId: "card-trend",        naturalSpan: "full", wrapTitle: null,                      storyOrder: 60 },
    { id: "composition",  sec: "1. 개요",        title: "토큰 구성 도넛",               elId: "card-composition",  naturalSpan: "half", wrapTitle: null,                      storyOrder: 70 },
    { id: "top10",        sec: "3. 성장·Top10",  title: "Top 10 메가 데이",            elId: "card-top10",        naturalSpan: "half", wrapTitle: null,                      storyOrder: 80 },
    { id: "scurve",       sec: "3. 성장·Top10",  title: "누적 토큰 S-Curve",           elId: "card-scurve",       naturalSpan: "half", wrapTitle: null,                      storyOrder: 90 },
    { id: "ma_quantiles", sec: "3. 성장·Top10",  title: "7d/30d 이동평균 & 일별 분위",   elId: "card-ma-quantiles", naturalSpan: "half", wrapTitle: null,                      storyOrder: 100 },
    { id: "providers",    sec: "5. 프로바이더",  title: "프로바이더 심층 비교",          elId: "sub-cards",         naturalSpan: "full", wrapTitle: "프로바이더 심층 비교",      storyOrder: 110 },
    { id: "model_evo",    sec: "5. 프로바이더",  title: "월별 주력 모델 세대 교체",       elId: "card-model-evo",    naturalSpan: "full", wrapTitle: null,                      storyOrder: 120 },
    { id: "models_rank",  sec: "9. 도구·모델",   title: "Top models 전체 랭킹",        elId: "card-models-rank",  naturalSpan: "half", wrapTitle: null,                      storyOrder: 130 },
    { id: "tools_dna",    sec: "9. 도구·모델",   title: "Top tools & 행동 DNA",        elId: "tools-panel",       naturalSpan: "half", wrapTitle: null,                      storyOrder: 140 },
    { id: "speed_rank",   sec: "8. 성능·신뢰성", title: "모델 출력 속도 랭킹 (tok/s)",   elId: "card-speed-rank",   naturalSpan: "full", wrapTitle: null,                      storyOrder: 150 },
    { id: "highlights",   sec: "6. 하이라이트",  title: "주요 항목 (Highlights)",       elId: "card-highlights",   naturalSpan: "full", wrapTitle: null,                      storyOrder: 160 },
    { id: "achievements", sec: "4. 역할·배지",   title: "2026 업적 배지",              elId: "card-achievements", naturalSpan: "half", wrapTitle: null,                      storyOrder: 170 },
    { id: "radar",        sec: "4. 역할·배지",   title: "역할 분담 6차원 레이더",        elId: "card-radar",        naturalSpan: "half", wrapTitle: null,                      storyOrder: 180 },
    { id: "concurrency",  sec: "4. 역할·배지",   title: "주간 최대 동시 실행 진화",       elId: "card-concurrency",  naturalSpan: "half", wrapTitle: null,                      storyOrder: 190 },
    { id: "cal_heatmap",  sec: "6. 하이라이트",  title: "연간 일별 활동 히트맵",         elId: "card-cal-heatmap",  naturalSpan: "full", wrapTitle: null,                      storyOrder: 200 },
    { id: "dow_heatmap",  sec: "6. 하이라이트",  title: "요일×시간대(7×24) & 생체리듬",  elId: "card-dow-heatmap",  naturalSpan: "full", wrapTitle: null,                      storyOrder: 210 },
    { id: "ctx_hist",     sec: "7. 워크로드",    title: "컨텍스트 깊이 분포",           elId: "card-ctx-hist",     naturalSpan: "half", wrapTitle: null,                      storyOrder: 220 },
    { id: "cache_hist",   sec: "7. 워크로드",    title: "캐시 적중률 분포",             elId: "card-cache-hist",   naturalSpan: "half", wrapTitle: null,                      storyOrder: 230 },
    { id: "session_hist", sec: "7. 워크로드",    title: "세션 깊이 파레토",             elId: "card-session-hist", naturalSpan: "half", wrapTitle: null,                      storyOrder: 240 },
    { id: "human_scale",  sec: "7. 워크로드",    title: "인간 스케일 환산",             elId: "human-scale-cards", naturalSpan: "full", wrapTitle: "인간 스케일 환산",         storyOrder: 250 },
    { id: "latency",      sec: "8. 성능·신뢰성", title: "응답 레이턴시 & HTTP 신뢰성",   elId: "latency-panel",     naturalSpan: "half", wrapTitle: null,                      storyOrder: 260 },
    { id: "versions",     sec: "8. 성능·신뢰성", title: "CLI 버전 업그레이드 연대기",    elId: "versions-panel",    naturalSpan: "half", wrapTitle: null,                      storyOrder: 270 },
    { id: "tel_cards",    sec: "10. 비용·ROI",   title: "하네스 텔레메트리 요약",        elId: "tel-cards",         naturalSpan: "full", wrapTitle: "하네스 텔레메트리 요약",    storyOrder: 280 },
    { id: "quota",        sec: "10. 비용·ROI",   title: "구독 쿼터 최저 잔여율 추이",    elId: "quota-panel",       naturalSpan: "half", wrapTitle: null,                      storyOrder: 290 },
    { id: "roi",          sec: "10. 비용·ROI",   title: "비용 환산 · ROI / 전기세",     elId: "api-est-panel",     naturalSpan: "half", wrapTitle: null,                      storyOrder: 300 },
  ];
  const CARD_BY_ID = Object.fromEntries(CARD_CATALOG.map(c => [c.id, c]));

  const CARD_PRESETS = {
    community: ["poster", "quarters", "models_rank", "tools_dna", "roi"],
    core3:     ["poster", "monthly", "models_rank"],
    homelab:   ["poster", "providers", "speed_rank", "models_rank", "roi"],
    hardcore:  ["hero", "kpis", "top10", "cal_heatmap", "dow_heatmap", "tools_dna", "models_rank", "roi"],
  };

  const LAYOUT_PRESETS = {
    community:  { width: 900,  cols: 1, label: "PC·모바일 공용 (900px · 1단)" },
    community2: { width: 1080, cols: 2, label: "PC 2단 (1080px)" },
    mobile:     { width: 740,  cols: 1, label: "모바일 전용 (740px · 1단)" },
    wide:       { width: 1360, cols: 2, label: "와이드 포스터 (1360px · 2단)" },
  };

  const studioState = {
    pickMode: false,
    modalOpen: false,
    selected: [],
    layoutPreset: "community",
    width: 900,
    cols: 1,
    sortMode: "auto",
    orphanAutoExpand: true,
    gap: 16,
    pad: 20,
    scale: 2,
    format: "png",
    splitMode: "auto", // "1" | "2" | "3" | "4" | "auto" (height-balanced)
    splitHeight: 2200,
    showHeader: false,
    headerTitle: `${DATA.meta.year} AI Wrapped — 핵심 결산`,
    showFooter: true,
    zoom: "fit",
    busy: false,
  };

  let toastTimer = null;
  function showToast(msg) {
    const el = document.getElementById("studio-toast");
    if (!el) return;
    el.textContent = msg;
    el.classList.remove("hidden");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.add("hidden"), 2800);
  }

  function setStudioStatus(msg, isErr = false) {
    const el = document.getElementById("st-status");
    if (!el) return;
    el.textContent = msg;
    el.style.color = isErr ? "var(--red)" : "var(--mint)";
  }

  function isCardAvailable(cardDef) {
    const el = document.getElementById(cardDef.elId);
    if (!el) return false;
    if (el.classList.contains("hidden")) return false;
    if (el.classList.contains("api-est-only") && !state.showApiEst) return false;
    const sec = el.closest(".capture-block");
    if (sec && sec.classList.contains("hidden")) return false;
    const parentCol = el.parentElement;
    if (parentCol && parentCol.classList.contains("hidden")) return false;
    return el.innerHTML.trim().length > 0;
  }

  function getAvailableCards() {
    return CARD_CATALOG.filter(isCardAvailable);
  }

  function pruneUnavailableSelected() {
    const avail = new Set(getAvailableCards().map(c => c.id));
    studioState.selected = studioState.selected.filter(item => avail.has(item.id));
  }

  function applyCardPreset(presetKey) {
    const avail = getAvailableCards();
    const availIds = new Set(avail.map(c => c.id));
    let ids = [];
    if (presetKey === "all") {
      ids = avail.map(c => c.id);
    } else if (CARD_PRESETS[presetKey]) {
      ids = CARD_PRESETS[presetKey].filter(id => availIds.has(id));
      if (!ids.length) ids = avail.slice(0, 4).map(c => c.id);
    }
    studioState.selected = ids.map(id => ({ id, spanOverride: "auto" }));
    syncCardPickerUI();
    if (studioState.modalOpen) renderStudioModal();
    showToast(`${studioState.selected.length}개 카드 프리셋 적용됨`);
  }

  function toggleCardSelection(cardId) {
    const idx = studioState.selected.findIndex(x => x.id === cardId);
    if (idx >= 0) {
      studioState.selected.splice(idx, 1);
    } else {
      studioState.selected.push({ id: cardId, spanOverride: "auto" });
    }
    syncCardPickerUI();
    if (studioState.modalOpen) renderStudioModal();
  }

  function getEffectiveSpan(item, cols) {
    if (cols === 1) return "full";
    if (item.spanOverride === "full" || item.spanOverride === "half") return item.spanOverride;
    const def = CARD_BY_ID[item.id];
    return def?.naturalSpan === "half" ? "half" : "full";
  }

  function computeOrderedItems(items, cols, sortMode, orphanAutoExpand) {
    const valid = items.filter(it => CARD_BY_ID[it.id]);
    let ordered = valid.map(it => ({ ...it, def: CARD_BY_ID[it.id] }));

    if (sortMode === "auto") {
      ordered.sort((a, b) => a.def.storyOrder - b.def.storyOrder);
      if (cols === 2) {
        const packed = [];
        const used = new Set();
        for (let i = 0; i < ordered.length; i++) {
          if (used.has(i)) continue;
          const cur = ordered[i];
          const curSpan = getEffectiveSpan(cur, 2);
          if (curSpan === "full") {
            packed.push(cur);
            used.add(i);
          } else {
            let pairIdx = -1;
            for (let j = i + 1; j < ordered.length; j++) {
              if (!used.has(j) && getEffectiveSpan(ordered[j], 2) === "half") {
                pairIdx = j;
                break;
              }
            }
            packed.push(cur);
            used.add(i);
            if (pairIdx !== -1) {
              packed.push(ordered[pairIdx]);
              used.add(pairIdx);
            }
          }
        }
        ordered = packed;
      }
    }

    const rows = [];
    let pendingHalf = null;
    for (const item of ordered) {
      const sp = getEffectiveSpan(item, cols);
      if (cols === 1 || sp === "full") {
        if (pendingHalf) {
          rows.push([{ ...pendingHalf, renderSpan: orphanAutoExpand ? "full" : "half" }]);
          pendingHalf = null;
        }
        rows.push([{ ...item, renderSpan: "full" }]);
      } else {
        if (!pendingHalf) {
          pendingHalf = item;
        } else {
          rows.push([
            { ...pendingHalf, renderSpan: "half" },
            { ...item, renderSpan: "half" },
          ]);
          pendingHalf = null;
        }
      }
    }
    if (pendingHalf) {
      rows.push([{ ...pendingHalf, renderSpan: orphanAutoExpand ? "full" : "half" }]);
    }
    return { ordered, rows };
  }

  function sanitizeNodeForExport(origEl) {
    const clone = origEl.cloneNode(true);
    const origInputs = origEl.querySelectorAll("input, textarea, select");
    const cloneInputs = clone.querySelectorAll("input, textarea, select");
    origInputs.forEach((inp, i) => {
      const ci = cloneInputs[i];
      if (!ci) return;
      if (inp.type === "checkbox" || inp.type === "radio") {
        if (inp.checked) ci.setAttribute("checked", "checked");
        else ci.removeAttribute("checked");
      } else {
        ci.setAttribute("value", inp.value);
      }
    });
    clone.querySelectorAll(".no-screenshot, .card-pick-bar").forEach(n => n.remove());
    clone.removeAttribute("id");
    clone.removeAttribute("data-card-id");
    clone.classList.remove("card-picked");
    return clone;
  }

  function buildExportCell(item) {
    const origEl = document.getElementById(item.def.elId);
    const cell = document.createElement("div");
    cell.className = "export-cell " + (item.renderSpan === "full" ? "span-full" : "export-cell-half");
    cell.dataset.exportCard = item.id;
    if (!origEl) return cell;

    const cloned = sanitizeNodeForExport(origEl);
    if (item.def.wrapTitle) {
      const wrap = document.createElement("div");
      wrap.className = "export-group-wrap";
      const hd = document.createElement("div");
      hd.className = "export-group-head";
      hd.innerHTML = `<span>${esc(item.def.wrapTitle)}</span><span class="sec-badge">${esc(item.def.sec)}</span>`;
      wrap.appendChild(hd);
      wrap.appendChild(cloned);
      cell.appendChild(wrap);
    } else {
      cell.appendChild(cloned);
    }
    return cell;
  }

  function buildBoardElement(opts, rowSubset = null, partInfo = null) {
    const width = Math.max(640, Math.min(1800, Number(opts.width) || 900));
    const cols = Number(opts.cols) === 2 ? 2 : 1;
    const gap = Math.max(6, Math.min(36, Number(opts.gap) || 16));
    const pad = Math.max(8, Math.min(40, Number(opts.pad) || 20));
    const { rows } = rowSubset
      ? { rows: rowSubset }
      : computeOrderedItems(opts.items, cols, opts.sortMode || "auto", opts.orphanAutoExpand !== false);

    const board = document.createElement("div");
    board.className = "export-board export-render-root";
    if (width <= 980) board.classList.add("export-w-narrow");
    if (width <= 780) board.classList.add("export-w-compact");
    board.style.width = `${width}px`;
    board.style.padding = `${pad}px`;

    if (opts.showHeader) {
      const hd = document.createElement("div");
      hd.className = "export-board-header";
      const ttl = (opts.headerTitle || `${DATA.meta.year} AI Wrapped`).trim();
      const isFirst = !partInfo || partInfo.index === 0;
      const scopeTxt = isFirst
        ? `${DATA.meta.first_active_date} ~ ${DATA.meta.last_active_date}`
          + (state.provider !== "all" && PROV_META[state.provider] ? ` · ${PROV_META[state.provider].name}` : "")
          + (partInfo && partInfo.total > 1 ? ` · Part 1/${partInfo.total}` : "")
        : `Part ${partInfo.index + 1} / ${partInfo.total}`;
      hd.innerHTML = `<div class="export-board-title"${isFirst ? "" : ' style="font-size:15px;color:var(--text-2)"'}>${esc(ttl)}</div><div class="export-board-sub mono">${esc(scopeTxt)}</div>`;
      board.appendChild(hd);
    }

    const grid = document.createElement("div");
    grid.className = `export-board-grid cols-${cols}`;
    grid.style.gap = `${gap}px`;
    rows.forEach((row, ri) => {
      row.forEach(item => {
        const cell = buildExportCell(item);
        cell.dataset.rowIdx = String(ri);
        grid.appendChild(cell);
      });
    });
    board.appendChild(grid);

    if (opts.showFooter) {
      const ft = document.createElement("div");
      ft.className = "export-board-footer";
      const partTag = partInfo && partInfo.total > 1 ? ` · <strong style="color:#ffd67a">Part ${partInfo.index + 1}/${partInfo.total}</strong>` : "";
      ft.innerHTML = `<span><strong style="color:var(--text-2)">${DATA.meta.year} AI Wrapped</strong> · ${esc(DATA.meta.first_active_date)} ~ ${esc(DATA.meta.last_active_date)}${partTag}</span><span><strong style="color:var(--mint)">Privacy Clean</strong> · 100% Local RO</span>`;
      board.appendChild(ft);
    }
    return { board, rows };
  }

  function measureBoardHeight(boardEl) {
    const host = document.getElementById("export-measure-host");
    host.innerHTML = "";
    host.appendChild(boardEl);
    const h = Math.ceil(boardEl.getBoundingClientRect().height);
    const rowHeights = [];
    const grid = boardEl.querySelector(".export-board-grid");
    if (grid) {
      const rowMap = new Map();
      Array.from(grid.children).forEach(ch => {
        const ri = Number(ch.dataset.rowIdx ?? 0);
        const rh = Math.ceil(ch.getBoundingClientRect().height);
        rowMap.set(ri, Math.max(rowMap.get(ri) || 0, rh));
      });
      Array.from(rowMap.keys()).sort((a, b) => a - b).forEach(k => rowHeights.push(rowMap.get(k)));
    }
    host.innerHTML = "";
    return { height: Math.max(100, h), rowHeights };
  }

  function computeBalancedPartition(rows, rowHeights, numParts, gap, overhead) {
    const n = rows.length;
    const k = Math.max(1, Math.min(numParts, n));
    if (k <= 1) {
      const totalH = overhead + rowHeights.reduce((a, b) => a + b, 0) + gap * Math.max(0, n - 1);
      return { chunks: [rows], estHeights: [Math.ceil(totalH)] };
    }
    const h = rows.map((_, i) => rowHeights[i] || 420);
    const pref = [0];
    for (let i = 0; i < n; i++) pref.push(pref[i] + h[i]);
    const segH = (i, j) => overhead + (pref[j] - pref[i]) + gap * Math.max(0, j - i - 1);
    const ideal = overhead + (pref[n] + gap * Math.max(0, n - k)) / k;

    const INF = 1e18;
    const dpVar = Array.from({ length: k + 1 }, () => Array(n + 1).fill(INF));
    const dpMax = Array.from({ length: k + 1 }, () => Array(n + 1).fill(INF));
    const prev = Array.from({ length: k + 1 }, () => Array(n + 1).fill(-1));
    dpVar[0][0] = 0;
    dpMax[0][0] = 0;

    for (let p = 1; p <= k; p++) {
      for (let j = p; j <= n - (k - p); j++) {
        for (let i = p - 1; i < j; i++) {
          const sh = segH(i, j);
          const cVar = dpVar[p - 1][i] + (sh - ideal) * (sh - ideal);
          const cMax = Math.max(dpMax[p - 1][i], sh);
          if (cVar < dpVar[p][j] - 1e-6 || (Math.abs(cVar - dpVar[p][j]) <= 1e-6 && cMax < dpMax[p][j])) {
            dpVar[p][j] = cVar;
            dpMax[p][j] = cMax;
            prev[p][j] = i;
          }
        }
      }
    }

    const slices = [];
    let cur = n;
    for (let p = k; p >= 1; p--) {
      const start = prev[p][cur];
      slices.push([start, cur]);
      cur = start;
    }
    slices.reverse();
    return {
      chunks: slices.map(([s, e]) => rows.slice(s, e)),
      estHeights: slices.map(([s, e]) => Math.ceil(segH(s, e))),
    };
  }

  function computeSplitPlan(rows, rowHeights, splitMode, maxH, gap, overhead) {
    const n = rows.length;
    if (n <= 1 || splitMode === "1" || splitMode === 1) {
      return computeBalancedPartition(rows, rowHeights, 1, gap, overhead);
    }
    if (splitMode === "2" || splitMode === "3" || splitMode === "4" || (typeof splitMode === "number" && splitMode >= 2)) {
      return computeBalancedPartition(rows, rowHeights, Number(splitMode), gap, overhead);
    }
    // "auto": pick minimum balanced part count so average/max height stays near maxH (default 2200px)
    const cap = maxH > 0 ? maxH : 2200;
    const totalH = overhead + rowHeights.reduce((a, b) => a + b, 0) + gap * Math.max(0, n - 1);
    const targetK = Math.max(1, Math.min(n, Math.ceil(totalH / cap)));
    return computeBalancedPartition(rows, rowHeights, targetK, gap, overhead);
  }

  function getAllInlineStyles() {
    return Array.from(document.querySelectorAll("style")).map(s => s.textContent || "").join("\n");
  }

  function computeEffectiveScale(W, H, requestedScale) {
    const MAX_DIM = 15800;
    const MAX_AREA = 64000000;
    return Math.max(1, Math.min(requestedScale, MAX_DIM / W, MAX_DIM / H, Math.sqrt(MAX_AREA / (W * H))));
  }

  function renderElementToBlob(boardEl, scale = 2, format = "png") {
    return new Promise((resolve, reject) => {
      const host = document.getElementById("export-measure-host");
      host.innerHTML = "";
      host.appendChild(boardEl);
      const rect = boardEl.getBoundingClientRect();
      const W = Math.max(100, Math.ceil(rect.width));
      const H = Math.max(100, Math.ceil(rect.height));

      const effScale = computeEffectiveScale(W, H, scale);
      const cw = Math.ceil(W * effScale);
      const ch = Math.ceil(H * effScale);

      const xhtmlDoc = document.implementation.createDocument("http://www.w3.org/1999/xhtml", "html", null);
      const head = xhtmlDoc.createElementNS("http://www.w3.org/1999/xhtml", "head");
      const styleEl = xhtmlDoc.createElementNS("http://www.w3.org/1999/xhtml", "style");
      // Rasterize SVG/foreignObject natively at cw x ch via CSS zoom so Chromium/Safari/Firefox
      // hint fonts and strokes at full HiDPI pixel resolution instead of upscaling a 1x bitmap.
      styleEl.textContent = getAllInlineStyles()
        + `\nhtml, body { margin: 0 !important; padding: 0 !important; background: #0a0e17 !important; overflow: hidden !important; -webkit-font-smoothing: antialiased; text-rendering: geometricPrecision; }`
        + `\nbody { width: ${W}px !important; zoom: ${effScale} !important; }`;
      head.appendChild(styleEl);

      const body = xhtmlDoc.createElementNS("http://www.w3.org/1999/xhtml", "body");
      const cls = ["screenshot-mode", "export-canvas-body"];
      if (!state.showApiEst) cls.push("hide-api-est");
      body.setAttribute("class", cls.join(" "));
      body.appendChild(xhtmlDoc.importNode(boardEl, true));

      xhtmlDoc.documentElement.appendChild(head);
      xhtmlDoc.documentElement.appendChild(body);
      host.innerHTML = "";

      const serialized = new XMLSerializer().serializeToString(xhtmlDoc.documentElement);
      const svgStr = `<svg xmlns="http://www.w3.org/2000/svg" width="${cw}" height="${ch}" viewBox="0 0 ${cw} ${ch}"><foreignObject x="0" y="0" width="${cw}" height="${ch}">${serialized}</foreignObject></svg>`;

      const img = new Image();
      img.onload = () => {
        try {
          const canvas = document.createElement("canvas");
          canvas.width = cw;
          canvas.height = ch;
          const ctx = canvas.getContext("2d", { alpha: false });
          ctx.imageSmoothingEnabled = true;
          ctx.imageSmoothingQuality = "high";
          ctx.fillStyle = "#0a0e17";
          ctx.fillRect(0, 0, cw, ch);
          ctx.drawImage(img, 0, 0, cw, ch);
          const mime = format === "webp" ? "image/webp" : "image/png";
          const qual = format === "webp" ? 0.95 : undefined;
          canvas.toBlob(blob => {
            if (!blob) return reject(new Error("Canvas toBlob returned null"));
            resolve({ blob, width: W, height: H, pixelWidth: cw, pixelHeight: ch, effScale });
          }, mime, qual);
        } catch (err) {
          reject(err);
        }
      };
      img.onerror = () => reject(new Error("SVG foreignObject image load failed"));
      img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svgStr);
    });
  }

  function triggerBlobDownload(blob, filename) {
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 4000);
  }

  async function exportSingleCardQuick(cardId) {
    const def = CARD_BY_ID[cardId];
    if (!def) return;
    showToast(`📷 "${def.title}" 렌더링 중...`);
    try {
      const { board } = buildBoardElement({
        items: [{ id: cardId, spanOverride: "full" }],
        width: studioState.width,
        cols: 1,
        sortMode: "manual",
        gap: studioState.gap,
        pad: studioState.pad,
        showHeader: false,
        showFooter: studioState.showFooter,
      });
      const res = await renderElementToBlob(board, studioState.scale, studioState.format);
      const ext = studioState.format === "webp" ? "webp" : "png";
      triggerBlobDownload(res.blob, `ai_wrapped_${DATA.meta.year}_${cardId}.${ext}`);
      showToast(`저장 완료: ${def.title} (${res.pixelWidth}×${res.pixelHeight}px)`);
    } catch (e) {
      showToast(`저장 실패: ${e.message}`);
    }
  }

  function syncCardPickerUI() {
    pruneUnavailableSelected();
    document.body.classList.toggle("card-pick-mode", studioState.pickMode);
    const studioBtn = document.getElementById("btn-card-studio");
    if (studioBtn) {
      studioBtn.classList.toggle("active", studioState.pickMode || studioState.modalOpen);
      studioBtn.textContent = studioState.selected.length
        ? `📸 카드 선별 스튜디오 (${studioState.selected.length})`
        : "📸 카드 선별 스튜디오";
    }
    const dock = document.getElementById("studio-dock");
    if (dock) dock.classList.toggle("hidden", !studioState.pickMode || studioState.modalOpen);
    const cnt = document.getElementById("dock-count");
    if (cnt) cnt.textContent = `선택 ${studioState.selected.length}개`;
    const openBtn = document.getElementById("dock-open-studio");
    if (openBtn) openBtn.disabled = studioState.selected.length === 0;

    const orderMap = new Map(studioState.selected.map((it, idx) => [it.id, idx + 1]));
    CARD_CATALOG.forEach(def => {
      const el = document.getElementById(def.elId);
      if (!el) return;
      const ord = orderMap.get(def.id);
      el.classList.toggle("card-picked", !!ord);
      let bar = el.querySelector(":scope > .card-pick-bar");
      if (!bar) {
        bar = document.createElement("div");
        bar.className = "card-pick-bar no-screenshot";
        bar.innerHTML = `<button type="button" class="cp-pill" data-cp-toggle="${def.id}"></button><button type="button" class="cp-pill quick" data-cp-quick="${def.id}" title="이 카드만 바로 이미지 저장">📷</button>`;
        bar.querySelector("[data-cp-toggle]").addEventListener("click", ev => {
          ev.stopPropagation();
          toggleCardSelection(def.id);
        });
        bar.querySelector("[data-cp-quick]").addEventListener("click", ev => {
          ev.stopPropagation();
          exportSingleCardQuick(def.id);
        });
        el.appendChild(bar);
      }
      const tBtn = bar.querySelector("[data-cp-toggle]");
      if (tBtn) {
        tBtn.classList.toggle("picked", !!ord);
        tBtn.textContent = ord ? `#${ord} ✓ 선택됨` : "+ 담기";
      }
    });
  }

  CARD_CATALOG.forEach(def => {
    const el = document.getElementById(def.elId);
    if (!el) return;
    el.addEventListener("click", ev => {
      if (!studioState.pickMode) return;
      if (ev.target.closest("button, input, a, .pill-tabs, .card-pick-bar")) return;
      ev.preventDefault();
      toggleCardSelection(def.id);
    });
  });

  function buildCliCommand() {
    const { ordered } = computeOrderedItems(studioState.selected, studioState.cols, studioState.sortMode, studioState.orphanAutoExpand);
    const cardIds = ordered.map(x => x.id).join(",");
    const parts = [
      "python3 capture_screenshots.py",
      `--cards ${cardIds || "poster,quarters,models_rank,roi"}`,
      `--width ${studioState.width}`,
      `--cols ${studioState.cols}`,
      `--scale ${Math.max(1, Math.round(studioState.scale))}`,
      `--gap ${studioState.gap}`,
      `--pad ${studioState.pad}`,
      `--sort ${studioState.sortMode}`,
    ];
    if (studioState.splitMode === "1") parts.push("--merge");
    else if (studioState.splitMode === "auto") parts.push(`--split-height ${studioState.splitHeight || 2200}`);
    else parts.push(`--split-count ${studioState.splitMode}`);
    if (studioState.showHeader) parts.push(`--header-title "${studioState.headerTitle.replace(/"/g, "")}"`);
    if (!studioState.showFooter) parts.push("--no-footer");
    if (state.provider !== "all") parts.push(`--provider ${state.provider}`);
    if (!state.showApiEst) parts.push("--hide-api-est");
    const spans = ordered.filter(x => x.spanOverride !== "auto").map(x => `${x.id}:${x.spanOverride}`);
    if (spans.length && studioState.cols === 2) parts.push(`--spans ${spans.join(",")}`);
    return parts.join(" ");
  }

  let dragSrcIdx = -1;

  function renderStudioModal() {
    pruneUnavailableSelected();
    const modal = document.getElementById("studio-modal");
    if (!modal) return;
    modal.classList.toggle("hidden", !studioState.modalOpen);
    if (!studioState.modalOpen) return;

    document.getElementById("st-width-val").textContent = `${studioState.width}px`;
    document.getElementById("st-width-slider").value = String(studioState.width);
    document.querySelectorAll("[data-lpreset]").forEach(b => b.classList.toggle("active", b.dataset.lpreset === studioState.layoutPreset));
    document.querySelectorAll("[data-st-cols]").forEach(b => b.classList.toggle("active", Number(b.dataset.stCols) === studioState.cols));
    document.querySelectorAll("[data-st-sort]").forEach(b => b.classList.toggle("active", b.dataset.stSort === studioState.sortMode));
    document.querySelectorAll("[data-st-gap]").forEach(b => b.classList.toggle("active", Number(b.dataset.stGap) === studioState.gap));
    document.querySelectorAll("[data-st-scale]").forEach(b => b.classList.toggle("active", Number(b.dataset.stScale) === studioState.scale));
    document.querySelectorAll("[data-st-fmt]").forEach(b => b.classList.toggle("active", b.dataset.stFmt === studioState.format));
    document.querySelectorAll("[data-st-split]").forEach(b => b.classList.toggle("active", String(b.dataset.stSplit) === String(studioState.splitMode)));
    document.querySelectorAll("[data-st-zoom]").forEach(b => b.classList.toggle("active", String(b.dataset.stZoom) === String(studioState.zoom)));
    document.getElementById("st-orphan-row").classList.toggle("hidden", studioState.cols !== 2);
    document.getElementById("st-orphan-expand").checked = studioState.orphanAutoExpand;
    document.getElementById("st-show-header").checked = studioState.showHeader;
    document.getElementById("st-header-title").value = studioState.headerTitle;
    document.getElementById("st-show-footer").checked = studioState.showFooter;

    const { ordered, rows } = computeOrderedItems(studioState.selected, studioState.cols, studioState.sortMode, studioState.orphanAutoExpand);
    document.getElementById("st-sel-count").textContent = String(ordered.length);

    const selList = document.getElementById("st-sel-list");
    if (!ordered.length) {
      selList.innerHTML = `<div class="empty-note" style="padding:12px">선택된 카드가 없습니다.<br/>위 추천 프리셋을 누르거나 아래 목록에서 카드를 담아주세요.</div>`;
    } else {
      const displayItems = studioState.sortMode === "auto" ? ordered : studioState.selected.map(it => ({ ...it, def: CARD_BY_ID[it.id] }));
      selList.innerHTML = displayItems.map((it, idx) => {
        const effSpan = getEffectiveSpan(it, studioState.cols);
        const spanLbl = it.spanOverride === "auto" ? (effSpan === "full" ? "자동·전폭" : "자동·반폭") : (it.spanOverride === "full" ? "전폭" : "반폭");
        const spanCls = it.spanOverride === "full" ? "span-full" : (it.spanOverride === "half" ? "span-half" : "");
        return `
          <div class="sel-item" draggable="true" data-sel-idx="${idx}" data-sel-id="${esc(it.id)}">
            <span class="sel-drag" title="드래그해서 순서 변경">⠿</span>
            <span class="sel-ord">${idx + 1}</span>
            <div class="sel-info">
              <div class="sel-name">${esc(it.def.title)}</div>
              <div class="sel-sec">${esc(it.def.sec)}</div>
            </div>
            <div class="sel-acts">
              ${studioState.cols === 2 ? `<button class="sel-mini ${spanCls}" data-act="span" data-id="${esc(it.id)}" title="폭 전환: 자동 → 전폭 → 반폭">${spanLbl}</button>` : ""}
              <button class="sel-mini" data-act="up" data-id="${esc(it.id)}" ${idx === 0 ? "disabled" : ""} title="위로">↑</button>
              <button class="sel-mini" data-act="down" data-id="${esc(it.id)}" ${idx === displayItems.length - 1 ? "disabled" : ""} title="아래로">↓</button>
              <button class="sel-mini rm" data-act="rm" data-id="${esc(it.id)}" title="제거">×</button>
            </div>
          </div>`;
      }).join("");

      const materializeOrder = () => {
        if (studioState.sortMode === "auto") {
          studioState.selected = ordered.map(x => ({ id: x.id, spanOverride: x.spanOverride }));
          studioState.sortMode = "manual";
        }
      };

      selList.querySelectorAll("[data-act]").forEach(btn => btn.addEventListener("click", ev => {
        ev.stopPropagation();
        const act = btn.dataset.act, cid = btn.dataset.id;
        if (act === "rm") {
          studioState.selected = studioState.selected.filter(x => x.id !== cid);
          syncCardPickerUI();
          renderStudioModal();
          return;
        }
        if (act === "span") {
          const t = studioState.selected.find(x => x.id === cid);
          if (t) t.spanOverride = t.spanOverride === "auto" ? "full" : (t.spanOverride === "full" ? "half" : "auto");
          renderStudioModal();
          return;
        }
        materializeOrder();
        const i = studioState.selected.findIndex(x => x.id === cid);
        if (i < 0) return;
        if (act === "up" && i > 0) {
          [studioState.selected[i - 1], studioState.selected[i]] = [studioState.selected[i], studioState.selected[i - 1]];
        } else if (act === "down" && i < studioState.selected.length - 1) {
          [studioState.selected[i + 1], studioState.selected[i]] = [studioState.selected[i], studioState.selected[i + 1]];
        }
        syncCardPickerUI();
        renderStudioModal();
      }));

      selList.querySelectorAll(".sel-item").forEach(rowEl => {
        rowEl.addEventListener("dragstart", () => {
          dragSrcIdx = Number(rowEl.dataset.selIdx);
          rowEl.classList.add("dragging");
        });
        rowEl.addEventListener("dragend", () => {
          rowEl.classList.remove("dragging");
          selList.querySelectorAll(".sel-item").forEach(r => r.classList.remove("drag-over"));
        });
        rowEl.addEventListener("dragover", ev => {
          ev.preventDefault();
          rowEl.classList.add("drag-over");
        });
        rowEl.addEventListener("dragleave", () => rowEl.classList.remove("drag-over"));
        rowEl.addEventListener("drop", ev => {
          ev.preventDefault();
          const dstIdx = Number(rowEl.dataset.selIdx);
          if (dragSrcIdx < 0 || dragSrcIdx === dstIdx) return;
          materializeOrder();
          const [moved] = studioState.selected.splice(dragSrcIdx, 1);
          studioState.selected.splice(dstIdx, 0, moved);
          dragSrcIdx = -1;
          syncCardPickerUI();
          renderStudioModal();
        });
      });
    }

    const avail = getAvailableCards();
    document.getElementById("st-avail-count").textContent = `${avail.length}개 사용 가능`;
    const selSet = new Set(studioState.selected.map(x => x.id));
    const pal = document.getElementById("st-cat-palette");
    pal.innerHTML = avail.map(c => {
      const on = selSet.has(c.id);
      return `<div class="cat-item ${on ? "on" : ""}" data-pal-id="${esc(c.id)}">
        <span><strong style="color:${on ? "#8af0b8" : "#fff"}">${on ? "✓ " : "+ "}</strong>${esc(c.title)}</span>
        <span style="font-size:10px;color:var(--text-3);white-space:nowrap">${esc(c.sec)}</span>
      </div>`;
    }).join("");
    pal.querySelectorAll("[data-pal-id]").forEach(el => el.addEventListener("click", () => toggleCardSelection(el.dataset.palId)));

    const frame = document.getElementById("st-preview-frame");
    const dimEl = document.getElementById("st-dim-info");
    const dlBoardBtn = document.getElementById("st-dl-board");
    const dlIndBtn = document.getElementById("st-dl-individual");
    const copyImgBtn = document.getElementById("st-copy-img");

    if (!ordered.length) {
      frame.innerHTML = `<div class="empty-note" style="width:460px;margin-top:60px;padding:28px">왼쪽에서 카드를 선택하거나 <strong>[커뮤니티 추천]</strong> 프리셋을 눌러<br/>실시간 출력 보드를 미리 확인하세요.</div>`;
      frame.style.transform = "none";
      dimEl.textContent = "선택된 카드 없음";
      dlBoardBtn.disabled = true;
      dlIndBtn.disabled = true;
      copyImgBtn.disabled = true;
      return;
    }

    dlBoardBtn.disabled = studioState.busy;
    dlIndBtn.disabled = studioState.busy;
    copyImgBtn.disabled = studioState.busy;

    const opts = {
      items: studioState.selected,
      width: studioState.width,
      cols: studioState.cols,
      sortMode: studioState.sortMode,
      orphanAutoExpand: studioState.orphanAutoExpand,
      gap: studioState.gap,
      pad: studioState.pad,
      showHeader: studioState.showHeader,
      headerTitle: studioState.headerTitle,
      showFooter: studioState.showFooter,
    };

    const { board: measureBoard } = buildBoardElement(opts);
    const measured = measureBoardHeight(measureBoard);
    const overhead = studioState.pad * 2 + (studioState.showHeader ? 54 : 0) + (studioState.showFooter ? 36 : 0);
    const { chunks, estHeights } = computeSplitPlan(rows, measured.rowHeights, studioState.splitMode, studioState.splitHeight, studioState.gap, overhead);

    const { board: previewBoard } = buildBoardElement(opts);
    if (chunks.length > 1) {
      const grid = previewBoard.querySelector(".export-board-grid");
      if (grid) {
        let cellCursor = 0;
        for (let ci = 0; ci < chunks.length - 1; ci++) {
          const cardsInChunk = chunks[ci].reduce((a, r) => a + r.length, 0);
          const nextCards = chunks[ci + 1].reduce((a, r) => a + r.length, 0);
          cellCursor += cardsInChunk;
          const targetChild = grid.children[cellCursor];
          if (targetChild) {
            const cut = document.createElement("div");
            cut.className = "split-cut-line no-screenshot";
            const h1 = Math.ceil(estHeights[ci] * studioState.scale);
            const h2 = Math.ceil(estHeights[ci + 1] * studioState.scale);
            cut.textContent = `✂️ Part ${ci + 1} 끝 (${cardsInChunk}카드 · ~${h1}px)  /  Part ${ci + 2} 시작 (${nextCards}카드 · ~${h2}px)`;
            grid.insertBefore(cut, targetChild);
            cellCursor += 1;
          }
        }
      }
    }

    frame.innerHTML = "";
    frame.appendChild(previewBoard);

    const scrollBox = document.getElementById("st-preview-scroll");
    const availW = Math.max(320, (scrollBox?.clientWidth || 960) - 48);
    const zoomFactor = studioState.zoom === "fit"
      ? Math.min(1, availW / studioState.width)
      : Number(studioState.zoom) || 1;
    frame.style.transform = zoomFactor < 0.999 ? `scale(${zoomFactor.toFixed(3)})` : "none";
    frame.style.height = `${Math.ceil(measured.height * zoomFactor)}px`;

    const maxPartH = Math.max(...estHeights);
    const minEffSc = Math.min(...estHeights.map(eh => computeEffectiveScale(studioState.width, eh, studioState.scale)));
    const pxW = Math.ceil(studioState.width * minEffSc);
    const fmtUp = studioState.format.toUpperCase();
    const scTxt = minEffSc < studioState.scale - 0.05 ? `${studioState.scale}×→${minEffSc.toFixed(2)}×` : `${studioState.scale}×`;
    if (chunks.length > 1) {
      const partSummary = estHeights.map((eh, idx) => `P${idx + 1}: ${pxW}×${Math.ceil(eh * minEffSc)}px`).join(" · ");
      dimEl.textContent = `✂️ ${chunks.length}장 균등 (${scTxt} ${fmtUp}) · ${partSummary}`;
    } else {
      const pxH = Math.ceil(maxPartH * minEffSc);
      const warn = minEffSc < studioState.scale - 0.05
        ? " · ⚠ 캔버스 한계 축소(균등 분할 권장)"
        : (pxH > 4800 ? " · ⚠ 세로 장문(2장 균등 분할 권장)" : "");
      dimEl.textContent = `1장 통짤 · 출력 ${pxW}×${pxH}px (${scTxt} ${fmtUp})${warn}`;
    }
    dlBoardBtn.textContent = chunks.length > 1
      ? `✂️ ${chunks.length}장 균등 저장 (${fmtUp})`
      : `📥 1장 합본 저장 (${fmtUp})`;
    dlIndBtn.textContent = `📚 카드별 개별 저장 (${ordered.length}장)`;
  }

  async function runBoardExport(mode) {
    if (studioState.busy || !studioState.selected.length) return;
    studioState.busy = true;
    const ext = studioState.format === "webp" ? "webp" : "png";
    const stamp = DATA.meta.last_active_date || String(DATA.meta.year);
    const opts = {
      items: studioState.selected,
      width: studioState.width,
      cols: studioState.cols,
      sortMode: studioState.sortMode,
      orphanAutoExpand: studioState.orphanAutoExpand,
      gap: studioState.gap,
      pad: studioState.pad,
      showHeader: studioState.showHeader,
      headerTitle: studioState.headerTitle,
      showFooter: studioState.showFooter,
    };

    try {
      if (mode === "individual") {
        const { ordered } = computeOrderedItems(opts.items, opts.cols, opts.sortMode, opts.orphanAutoExpand);
        for (let i = 0; i < ordered.length; i++) {
          const it = ordered[i];
          setStudioStatus(`카드 개별 렌더링 중 (${i + 1}/${ordered.length}): ${it.def.title}...`);
          const { board } = buildBoardElement({ ...opts, items: [{ id: it.id, spanOverride: "full" }], cols: 1, sortMode: "manual", showHeader: false });
          const res = await renderElementToBlob(board, studioState.scale, studioState.format);
          const num = String(i + 1).padStart(2, "0");
          triggerBlobDownload(res.blob, `ai_wrapped_${stamp}_${num}_${it.id}.${ext}`);
          if (i < ordered.length - 1) await new Promise(r => setTimeout(r, 240));
        }
        setStudioStatus(`✅ 카드별 개별 저장 완료 (${ordered.length}장, 폭 ${Math.round(studioState.width * studioState.scale)}px)`);
        showToast(`${ordered.length}장 개별 이미지 저장 완료!`);
      } else if (mode === "clipboard") {
        if (!window.isSecureContext || !navigator.clipboard || typeof ClipboardItem === "undefined") {
          setStudioStatus("⚠ HTTP 환경에서는 클립보드 이미지 복사가 브라우저 정책상 제한됩니다. [1장 합본 저장]을 이용해 주세요.", true);
          return;
        }
        setStudioStatus("클립보드용 PNG 렌더링 중...");
        const { board } = buildBoardElement(opts);
        const res = await renderElementToBlob(board, studioState.scale, "png");
        await navigator.clipboard.write([new ClipboardItem({ "image/png": res.blob })]);
        setStudioStatus(`✅ 클립보드 복사 완료 (${res.pixelWidth}×${res.pixelHeight}px) — Ctrl+V로 바로 붙여넣기 가능!`);
        showToast("클립보드에 고화질 PNG가 복사되었습니다!");
      } else {
        const { rows } = computeOrderedItems(opts.items, opts.cols, opts.sortMode, opts.orphanAutoExpand);
        const { board: mBoard } = buildBoardElement(opts);
        const measured = measureBoardHeight(mBoard);
        const overhead = studioState.pad * 2 + (studioState.showHeader ? 54 : 0) + (studioState.showFooter ? 36 : 0);
        const { chunks } = computeSplitPlan(rows, measured.rowHeights, studioState.splitMode, studioState.splitHeight, studioState.gap, overhead);

        let minEffScale = studioState.scale;
        const partLogs = [];
        for (let ci = 0; ci < chunks.length; ci++) {
          setStudioStatus(chunks.length > 1 ? `균등 분할 렌더링 중 (${ci + 1}/${chunks.length})...` : "네이티브 고화질 합본 렌더링 중...");
          const { board } = buildBoardElement(opts, chunks[ci], { index: ci, total: chunks.length });
          const res = await renderElementToBlob(board, studioState.scale, studioState.format);
          minEffScale = Math.min(minEffScale, res.effScale);
          const mb = (res.blob.size / (1024 * 1024)).toFixed(2);
          partLogs.push(`P${ci + 1} ${res.pixelWidth}×${res.pixelHeight}px (${mb}MB)`);
          const suffix = chunks.length > 1 ? `_part${String(ci + 1).padStart(2, "0")}` : "_board";
          triggerBlobDownload(res.blob, `ai_wrapped_${stamp}${suffix}.${ext}`);
          if (ci < chunks.length - 1) await new Promise(r => setTimeout(r, 260));
        }
        const scaleNote = minEffScale < studioState.scale - 0.05
          ? `⚠ ${minEffScale.toFixed(2)}× 자동조정`
          : `${studioState.scale}× ${studioState.format.toUpperCase()}`;
        setStudioStatus(chunks.length > 1
          ? `✅ ${chunks.length}장 균등 저장 [${scaleNote}]: ${partLogs.join(" · ")}`
          : `✅ 1장 합본 저장 [${scaleNote}]: ${partLogs[0]}`);
        showToast(chunks.length > 1 ? `${chunks.length}장 균등 분할 저장 완료!` : "합본 이미지 저장 완료!");
      }
    } catch (err) {
      setStudioStatus(`❌ 내보내기 오류: ${err.message} (CLI 명령 복사로 Playwright 캡처를 사용해 주세요)`, true);
    } finally {
      studioState.busy = false;
    }
  }

  function wireStudioEvents() {
    document.getElementById("btn-card-studio").addEventListener("click", () => {
      studioState.pickMode = !studioState.pickMode;
      if (studioState.pickMode && !studioState.selected.length) {
        applyCardPreset(HAS_LOCAL && !IS_SUB_ONLY ? "homelab" : "community");
      } else {
        syncCardPickerUI();
      }
      if (studioState.pickMode) showToast("원하는 카드를 클릭해 담거나 하단 [배치·미리보기]를 누르세요!");
    });
    document.getElementById("dock-open-studio").addEventListener("click", () => {
      studioState.modalOpen = true;
      renderStudioModal();
    });
    document.getElementById("dock-clear-btn").addEventListener("click", () => {
      studioState.selected = [];
      syncCardPickerUI();
    });
    document.getElementById("dock-close-btn").addEventListener("click", () => {
      studioState.pickMode = false;
      syncCardPickerUI();
    });
    document.querySelectorAll("[data-quick-preset]").forEach(b => b.addEventListener("click", () => applyCardPreset(b.dataset.quickPreset)));
    document.querySelectorAll("[data-card-preset]").forEach(b => b.addEventListener("click", () => applyCardPreset(b.dataset.cardPreset)));
    document.getElementById("st-clear-all").addEventListener("click", () => { studioState.selected = []; syncCardPickerUI(); renderStudioModal(); });
    document.getElementById("studio-close-btn").addEventListener("click", () => { studioState.modalOpen = false; renderStudioModal(); syncCardPickerUI(); });
    document.getElementById("studio-back-pick").addEventListener("click", () => { studioState.modalOpen = false; studioState.pickMode = true; renderStudioModal(); syncCardPickerUI(); });
    document.getElementById("studio-modal").addEventListener("click", ev => { if (ev.target.id === "studio-modal") { studioState.modalOpen = false; renderStudioModal(); syncCardPickerUI(); } });
    document.addEventListener("keydown", ev => { if (ev.key === "Escape" && studioState.modalOpen) { studioState.modalOpen = false; renderStudioModal(); syncCardPickerUI(); } });

    document.querySelectorAll("[data-lpreset]").forEach(b => b.addEventListener("click", () => {
      const p = LAYOUT_PRESETS[b.dataset.lpreset];
      if (!p) return;
      studioState.layoutPreset = b.dataset.lpreset;
      studioState.width = p.width;
      studioState.cols = p.cols;
      renderStudioModal();
    }));
    document.getElementById("st-width-slider").addEventListener("input", ev => {
      studioState.layoutPreset = "custom";
      studioState.width = Number(ev.target.value) || 900;
      renderStudioModal();
    });
    document.querySelectorAll("[data-st-cols]").forEach(b => b.addEventListener("click", () => {
      studioState.layoutPreset = "custom";
      studioState.cols = Number(b.dataset.stCols);
      renderStudioModal();
    }));
    document.querySelectorAll("[data-st-sort]").forEach(b => b.addEventListener("click", () => {
      studioState.sortMode = b.dataset.stSort;
      renderStudioModal();
    }));
    document.getElementById("st-apply-autosort").addEventListener("click", () => {
      const { ordered } = computeOrderedItems(studioState.selected, studioState.cols, "auto", studioState.orphanAutoExpand);
      studioState.selected = ordered.map(x => ({ id: x.id, spanOverride: x.spanOverride }));
      studioState.sortMode = "manual";
      syncCardPickerUI();
      renderStudioModal();
      showToast("자동 정렬 순서를 적용했습니다. 이제 드래그/↑↓로 미세 조정하세요!");
    });
    document.getElementById("st-orphan-expand").addEventListener("change", ev => { studioState.orphanAutoExpand = ev.target.checked; renderStudioModal(); });
    document.querySelectorAll("[data-st-gap]").forEach(b => b.addEventListener("click", () => {
      const g = Number(b.dataset.stGap);
      studioState.gap = g;
      studioState.pad = g + 4;
      renderStudioModal();
    }));
    document.querySelectorAll("[data-st-scale]").forEach(b => b.addEventListener("click", () => { studioState.scale = Number(b.dataset.stScale); renderStudioModal(); }));
    document.querySelectorAll("[data-st-fmt]").forEach(b => b.addEventListener("click", () => { studioState.format = b.dataset.stFmt; renderStudioModal(); }));
    document.querySelectorAll("[data-st-split]").forEach(b => b.addEventListener("click", () => { studioState.splitMode = String(b.dataset.stSplit); renderStudioModal(); }));
    document.querySelectorAll("[data-st-zoom]").forEach(b => b.addEventListener("click", () => { studioState.zoom = b.dataset.stZoom; renderStudioModal(); }));
    document.getElementById("st-show-header").addEventListener("change", ev => { studioState.showHeader = ev.target.checked; renderStudioModal(); });
    document.getElementById("st-header-title").addEventListener("input", ev => { studioState.headerTitle = ev.target.value; if (studioState.showHeader) renderStudioModal(); });
    document.getElementById("st-show-footer").addEventListener("change", ev => { studioState.showFooter = ev.target.checked; renderStudioModal(); });

    document.getElementById("st-dl-board").addEventListener("click", () => runBoardExport("board"));
    document.getElementById("st-dl-individual").addEventListener("click", () => runBoardExport("individual"));
    document.getElementById("st-copy-img").addEventListener("click", () => runBoardExport("clipboard"));
    document.getElementById("st-copy-cli").addEventListener("click", async () => {
      const cmd = buildCliCommand();
      try {
        if (navigator.clipboard?.writeText) await navigator.clipboard.writeText(cmd);
        else {
          const ta = document.createElement("textarea");
          ta.value = cmd;
          document.body.appendChild(ta);
          ta.select();
          document.execCommand("copy");
          ta.remove();
        }
        setStudioStatus(`✅ CLI 명령 복사 완료: ${cmd}`);
        showToast("Playwright CLI 명령어가 복사되었습니다!");
      } catch (_) {
        setStudioStatus(`CLI 명령: ${cmd}`);
      }
    });
  }

  buildControlBar();
  wireStudioEvents();
  document.querySelectorAll("[data-mode]").forEach(btn => btn.addEventListener("click", () => { state.mode = btn.dataset.mode; document.querySelectorAll("[data-mode]").forEach(b => b.classList.toggle("active", b === btn)); renderAll(); }));
  document.querySelectorAll("[data-span]").forEach(btn => btn.addEventListener("click", () => { state.trendSpan = btn.dataset.span; document.querySelectorAll("[data-span]").forEach(b => b.classList.toggle("active", b === btn)); renderTrend(getFilteredDaily()); }));
  document.querySelectorAll("[data-metric]").forEach(btn => btn.addEventListener("click", () => { state.trendMetric = btn.dataset.metric; document.querySelectorAll("[data-metric]").forEach(b => b.classList.toggle("active", b === btn)); renderTrend(getFilteredDaily()); }));
  document.querySelectorAll("[data-tmode]").forEach(btn => btn.addEventListener("click", () => { state.toolsMode = btn.dataset.tmode; document.querySelectorAll("[data-tmode]").forEach(b => b.classList.toggle("active", b === btn)); renderToolsAndModels(); }));
  document.querySelectorAll("[data-roimode]").forEach(btn => btn.addEventListener("click", () => { state.roiMode = btn.dataset.roimode; renderRoiPanel(); }));
  document.getElementById("btn-api-est").addEventListener("click", (e) => { state.showApiEst = !state.showApiEst; e.currentTarget.classList.toggle("active", state.showApiEst); e.currentTarget.textContent = state.showApiEst ? "비용·환산 참고치 ON" : "비용·환산 참고치 OFF"; renderAll(); });
  document.getElementById("btn-ss-mode").addEventListener("click", () => { state.screenshotMode = true; renderAll(); });

  window.DASH_API = {
    setMode(m) { state.mode = m; renderAll(); },
    setProvider(p) { state.provider = p; buildControlBar(); renderAll(); },
    setTrendSpan(s) { state.trendSpan = s; renderAll(); },
    setTrendMetric(m) { state.trendMetric = m; renderAll(); },
    setToolsMode(m) { state.toolsMode = m; renderAll(); },
    setRoiMode(m) { state.roiMode = m; renderRoiPanel(); },
    setShowApiEst(v) { state.showApiEst = !!v; renderAll(); },
    setScreenshotMode(v) { state.screenshotMode = !!v; renderAll(); },
    getAvailableCards() {
      return getAvailableCards().map(c => ({ id: c.id, title: c.title, sec: c.sec, naturalSpan: c.naturalSpan }));
    },
    openCardStudio(preset) {
      studioState.pickMode = true;
      if (preset) applyCardPreset(preset);
      else if (!studioState.selected.length) applyCardPreset(HAS_LOCAL && !IS_SUB_ONLY ? "homelab" : "community");
      studioState.modalOpen = true;
      syncCardPickerUI();
      renderStudioModal();
    },
    async exportBoardDataUrl(opts = {}) {
      const availSet = new Set(getAvailableCards().map(c => c.id));
      const ids = (opts.cards || studioState.selected.map(x => x.id)).filter(id => availSet.has(id));
      const spanMap = opts.spans || {};
      const items = ids.map(id => ({ id, spanOverride: spanMap[id] || "auto" }));
      const { board } = buildBoardElement({
        items,
        width: opts.width || studioState.width,
        cols: opts.cols || studioState.cols,
        sortMode: opts.sortMode || studioState.sortMode,
        orphanAutoExpand: opts.orphanAutoExpand !== false,
        gap: opts.gap || studioState.gap,
        pad: opts.pad || studioState.pad,
        showHeader: !!opts.showHeader,
        headerTitle: opts.headerTitle || studioState.headerTitle,
        showFooter: opts.showFooter !== false,
      });
      const res = await renderElementToBlob(board, opts.scale || 2, opts.format || "png");
      const dataUrl = await new Promise((ok, ng) => {
        const fr = new FileReader();
        fr.onload = () => ok(fr.result);
        fr.onerror = ng;
        fr.readAsDataURL(res.blob);
      });
      return { dataUrl, size: res.blob.size, width: res.width, height: res.height, pixelWidth: res.pixelWidth, pixelHeight: res.pixelHeight, effScale: res.effScale };
    },
    renderCustomBoard(opts = {}) {
      const availSet = new Set(getAvailableCards().map(c => c.id));
      const ids = (opts.cards || []).filter(id => availSet.has(id));
      const spanMap = opts.spans || {};
      const items = ids.map(id => ({ id, spanOverride: spanMap[id] || "auto" }));
      const bOpts = {
        items,
        width: opts.width || 900,
        cols: opts.cols || 1,
        sortMode: opts.sortMode || "auto",
        orphanAutoExpand: opts.orphanAutoExpand !== false,
        gap: opts.gap || 16,
        pad: opts.pad || 20,
        showHeader: !!opts.showHeader,
        headerTitle: opts.headerTitle || `${DATA.meta.year} AI Wrapped`,
        showFooter: opts.showFooter !== false,
      };
      const { rows } = computeOrderedItems(bOpts.items, bOpts.cols, bOpts.sortMode, bOpts.orphanAutoExpand);
      const { board: mBoard } = buildBoardElement(bOpts);
      const measured = measureBoardHeight(mBoard);
      const overhead = bOpts.pad * 2 + (bOpts.showHeader ? 54 : 0) + (bOpts.showFooter ? 36 : 0);
      const splitCount = Number(opts.splitCount) || 0;
      const splitH = Number(opts.splitHeight) || 0;
      const splitMode = splitCount >= 2 ? String(splitCount) : (splitH > 0 ? "auto" : "1");
      const { chunks } = computeSplitPlan(rows, measured.rowHeights, splitMode, splitH || 2200, bOpts.gap, overhead);

      const stage = document.getElementById("cli-board-stage");
      stage.innerHTML = "";
      stage.classList.remove("hidden");
      document.body.classList.add("cli-board-mode", "export-canvas-body");

      chunks.forEach((chunkRows, idx) => {
        const { board } = buildBoardElement(bOpts, chunkRows, { index: idx, total: chunks.length });
        board.classList.add("cli-board-part");
        board.dataset.partIndex = String(idx);
        board.style.margin = "0 auto 24px";
        stage.appendChild(board);
      });
      return { parts: chunks.length, cardCount: ids.length, width: bOpts.width };
    },
    exitCustomBoard() {
      const stage = document.getElementById("cli-board-stage");
      if (stage) { stage.innerHTML = ""; stage.classList.add("hidden"); }
      document.body.classList.remove("cli-board-mode", "export-canvas-body");
    },
  };

  renderAll();
})();
</script>
</body>
</html>
"""


def build_dashboard_html(input_path: Path, out_path: Path) -> int:
    if not input_path.is_file():
        raise FileNotFoundError(f"Stats JSON not found: {input_path}")
    safe_json = input_path.read_text(encoding="utf-8").replace("</", "<\\/")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(HTML_TEMPLATE.replace("__STATS_JSON__", safe_json), encoding="utf-8")
    return out_path.stat().st_size


def main() -> None:
    parser = argparse.ArgumentParser(description="Build self-contained 2026 AI Wrapped dashboard HTML.")
    parser.add_argument("--input", type=Path, default=DEFAULT_DATA, help="Path to stats JSON")
    parser.add_argument("--out", type=Path, default=DEFAULT_HTML, help="Path to output HTML")
    args = parser.parse_args()
    size = build_dashboard_html(args.input, args.out)
    print(f"Built v3.4 Universal, Homelab & Native HiDPI Card Studio -> {args.out} ({size:,} bytes)")


if __name__ == "__main__":
    main()
