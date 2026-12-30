#!/usr/bin/env python3
"""Generate v3 ULTIMATE EDITION self-contained 2026 AI Wrapped Dashboard (HTML).

Supports both full llm-relay PG stats and zero-dependency local JSONL stats
(automatic graceful degradation hides optional telemetry panels when absent).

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
<title>2026 AI Wrapped — CC · AGY · Codex 3축 통합 총결산 대시보드 (v3)</title>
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
  .seg-btn.active[data-prov="cc"] { background: rgba(240, 136, 62, 0.22); border-color: rgba(240, 136, 62, 0.65); }
  .seg-btn.active[data-prov="agy"] { background: rgba(88, 166, 255, 0.22); border-color: rgba(88, 166, 255, 0.65); }
  .seg-btn.active[data-prov="codex"] { background: rgba(76, 212, 140, 0.22); border-color: rgba(76, 212, 140, 0.65); }

  .capture-block { background: var(--bg); padding: 14px 12px; border-radius: 20px; margin-bottom: 18px; }
  .sec-bar { display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; padding: 0 4px; gap: 10px; flex-wrap: wrap; }
  .sec-title { display: flex; align-items: center; gap: 9px; font-size: 16px; font-weight: 800; letter-spacing: -0.02em; color: var(--text); }
  .sec-badge {
    font-size: 11px; font-weight: 700; padding: 3px 9px; border-radius: 999px;
    background: rgba(255, 255, 255, 0.06); color: var(--text-2); border: 1px solid var(--border); white-space: nowrap;
  }

  /* 0. ONE-SHOT SUMMARY POSTER (Shareable 16:9 Thumbnail Card) */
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

  /* Top 10 Days & Quantiles (NEW v3) */
  .top10-panel { display: flex; flex-direction: column; }
  .top10-body { display: flex; flex-direction: column; flex: 1; }
  .top10-row { display: grid; grid-template-columns: 24px 96px 1fr 72px 60px; align-items: center; gap: 8px; padding: 7.5px 2px; border-bottom: 1px solid rgba(255,255,255,0.045); font-size: 12px; }
  .top10-row:last-child { border-bottom: none; }
  .top10-summary-strip { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-top: auto; padding-top: 12px; border-top: 1px solid var(--border); }
  .quant-strip { display: grid; grid-template-columns: repeat(6, 1fr); gap: 6px; margin-top: 10px; padding-top: 10px; border-top: 1px solid var(--border); }
  .q-box { background: rgba(255,255,255,0.028); border: 1px solid rgba(255,255,255,0.05); border-radius: 8px; padding: 6px 8px; text-align: center; }
  .q-box-k { font-size: 10px; color: var(--text-3); font-weight: 700; }
  .q-box-v { font-size: 13px; color: #fff; font-weight: 900; margin-top: 1px; }

  /* Archetype & Achievements (NEW v3) */
  .ach-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
  .ach-card {
    display: flex; align-items: center; gap: 9px; padding: 10px 10px; border-radius: 11px;
    background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.07);
  }
  .ach-card.locked { opacity: 0.36; filter: grayscale(0.8); }
  .ach-ico { width: 30px; height: 30px; border-radius: 9px; display: grid; place-items: center; flex-shrink: 0; color: #0b0f18; font-weight: 900; }
  .ach-t { font-size: 12.2px; font-weight: 800; color: #fff; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .ach-d { font-size: 10.6px; color: var(--text-2); margin-top: 2px; line-height: 1.35; }

  /* Tool DNA strip (NEW v3) */
  .dna-bar { height: 14px; border-radius: 999px; overflow: hidden; display: flex; background: rgba(255,255,255,0.06); margin-bottom: 8px; }
  .dna-legs { display: flex; flex-wrap: wrap; gap: 8px 14px; margin-bottom: 12px; padding-bottom: 10px; border-bottom: 1px solid var(--border); font-size: 11.5px; }

  /* Subscription 3-way & Evo */
  .sub-card { background: var(--bg-card); border: 1px solid var(--border); border-radius: var(--radius-lg); padding: 17px 18px; position: relative; overflow: hidden; }
  .sub-card.cc::before    { content: ""; position: absolute; top: 0; left: 0; right: 0; height: 3px; background: linear-gradient(90deg, #f0883e, #f5b942); }
  .sub-card.agy::before   { content: ""; position: absolute; top: 0; left: 0; right: 0; height: 3px; background: linear-gradient(90deg, #58a6ff, #8b7cf6); }
  .sub-card.codex::before { content: ""; position: absolute; top: 0; left: 0; right: 0; height: 3px; background: linear-gradient(90deg, #4cd48c, #56c4f5); }
  .sub-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 10px; margin-bottom: 10px; }
  .sub-name { font-size: 16px; font-weight: 900; color: #fff; }
  .sub-period { font-size: 11.5px; color: var(--text-2); margin-top: 2px; font-weight: 600; }
  .sub-share-pill { font-size: 12px; font-weight: 800; padding: 4px 10px; border-radius: 999px; }
  .sub-card.cc .sub-share-pill    { background: rgba(240, 136, 62, 0.17); color: #f8a768; }
  .sub-card.agy .sub-share-pill   { background: rgba(88, 166, 255, 0.17); color: #82bfff; }
  .sub-card.codex .sub-share-pill { background: rgba(76, 212, 140, 0.17); color: #6de6a4; }
  .sub-big-row { display: flex; align-items: baseline; justify-content: space-between; margin-bottom: 9px; gap: 8px; }
  .sub-big { font-size: 31px; font-weight: 900; color: #fff; line-height: 1; }
  .sub-model-chip { font-size: 11px; font-weight: 700; padding: 3px 8px; border-radius: 6px; background: rgba(255, 255, 255, 0.06); color: var(--text-2); }
  .sub-bar-track { height: 7px; border-radius: 999px; background: rgba(255, 255, 255, 0.07); overflow: hidden; margin-bottom: 12px; display: flex; }
  .sub-stats { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 7px 10px; }
  .sub-kv { background: rgba(255, 255, 255, 0.025); border: 1px solid rgba(255, 255, 255, 0.045); border-radius: 9px; padding: 7px 10px; }
  .sub-k { font-size: 10.8px; color: var(--text-3); font-weight: 600; }
  .sub-v { font-size: 13.5px; color: var(--text); font-weight: 800; margin-top: 2px; }
  .sub-footnote { margin-top: 9px; font-size: 11px; color: var(--text-3); line-height: 1.4; }

  .evo-row { display: grid; grid-template-columns: 48px 1fr 70px 180px; align-items: center; gap: 10px; padding: 5.5px 0; border-bottom: 1px solid rgba(255,255,255,0.04); }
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

  .spd-row { display: grid; grid-template-columns: 165px 1fr 68px 66px; align-items: center; gap: 10px; padding: 5.5px 0; border-bottom: 1px solid rgba(255,255,255,0.04); font-size: 12px; }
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

  .model-row { display: grid; grid-template-columns: 52px minmax(150px, 1.25fr) 1fr 78px 52px; align-items: center; gap: 10px; padding: 7px 4px; border-bottom: 1px solid rgba(255, 255, 255, 0.045); }
  .model-row:last-child { border-bottom: none; }
  .prov-tag { font-size: 10.5px; font-weight: 800; padding: 2px 7px; border-radius: 6px; text-align: center; text-transform: uppercase; }
  .prov-tag.cc    { background: rgba(240, 136, 62, 0.17); color: #f8a768; }
  .prov-tag.agy   { background: rgba(88, 166, 255, 0.17); color: #82bfff; }
  .prov-tag.codex { background: rgba(76, 212, 140, 0.17); color: #6de6a4; }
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
  .api-row { display: grid; grid-template-columns: 94px 1fr 94px 52px; align-items: center; gap: 10px; padding: 7px 0; border-bottom: 1px solid rgba(255, 255, 255, 0.05); }
  .api-row:last-child { border-bottom: none; }
  .roi-inputs { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-top: 10px; padding-top: 10px; border-top: 1px solid var(--border); }
  .roi-inp-box { background: rgba(255,255,255,0.03); border: 1px solid var(--border); border-radius: 9px; padding: 7px 9px; }
  .roi-inp-box label { display: block; font-size: 10.5px; font-weight: 700; color: var(--text-3); margin-bottom: 3px; }
  .roi-inp-box input { width: 100%; background: rgba(0,0,0,0.28); border: 1px solid var(--border-strong); border-radius: 6px; color: #fff; font-size: 12.5px; font-weight: 800; padding: 3px 6px; font-family: inherit; }

  .footer {
    margin-top: 12px; padding: 12px 16px; background: rgba(19, 25, 38, 0.65); border: 1px solid var(--border);
    border-radius: 12px; font-size: 11.5px; color: var(--text-3); display: flex; flex-wrap: wrap;
    justify-content: space-between; gap: 8px 18px; line-height: 1.55;
  }

  @media (max-width: 1120px) {
    .kpi-grid, .grid-4-eq, .ms-timeline, .poster-badges { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .grid-3-eq, .grid-2-wide, .grid-2-eq, .grid-hl, .grid-tm, .grid-tel-bottom, .poster-mid { grid-template-columns: 1fr; }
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
      <button class="seg-btn" data-mode="pg_only">PG 정본만 (4/1~12/30)</button>
    </div>
    <div class="ctrl-group">
      <span class="ctrl-label">구독</span>
      <button class="seg-btn active" data-prov="all">3축 통합</button>
      <button class="seg-btn" data-prov="cc">Claude Code</button>
      <button class="seg-btn" data-prov="agy">Antigravity</button>
      <button class="seg-btn" data-prov="codex">Codex CLI</button>
    </div>
    <div class="ctrl-group">
      <button class="seg-btn active" id="btn-api-est">API 환산 참고치 ON</button>
      <button class="seg-btn" id="btn-ss-mode">스샷 클린 모드</button>
    </div>
  </div>

  <!-- 0. ONE-SHOT SHAREABLE SUMMARY POSTER -->
  <section class="capture-block" id="capture-poster">
    <div class="poster-card" id="poster-card"></div>
  </section>

  <!-- 1. OVERVIEW: HERO + 8 KPIs + 3-AXIS FULL-YEAR TREND + COMPOSITION -->
  <section class="capture-block" id="capture-overview">
    <div class="hero" id="hero-banner"></div>
    <div class="kpi-grid" id="kpi-grid"></div>
    <div class="grid-2-wide">
      <div class="panel top-gold">
        <div class="panel-head">
          <div class="panel-title">
            <span class="panel-icon" style="color:var(--gold)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M3 3v18h18"/><rect x="7" y="10" width="3" height="7" rx="1"/><rect x="12" y="6" width="3" height="11" rx="1"/><rect x="17" y="13" width="3" height="4" rx="1"/></svg></span>
            <span>토큰 추이 (3축 통합)</span>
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
              <button class="pill-tab active" data-metric="provider">3축 구독별</button>
              <button class="pill-tab" data-metric="type">유형별</button>
              <button class="pill-tab" data-metric="uncached">미캐시</button>
              <button class="pill-tab" data-metric="output">출력</button>
            </div>
          </div>
        </div>
        <div id="trend-chart-wrap"></div>
        <div class="trend-footer" id="trend-footer"></div>
      </div>

      <div class="panel top-mint">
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

  <!-- 2. QUARTERS (Q1-Q4) + MONTHLY 3-AXIS MIGRATION + CUMULATIVE MILESTONES -->
  <section class="capture-block" id="capture-quarters-months">
    <div class="sec-bar">
      <div class="sec-title">
        <span id="qm-sec-title">2026 분기별(Q1~Q4) · 월별 3축 통합 결산 &amp; 누적 돌파 마일스톤</span>
        <span class="sec-badge">Quarterly &amp; Monthly Growth</span>
      </div>
      <span class="sec-badge" id="qm-range-label"></span>
    </div>
    <div class="grid-4-eq" id="quarter-cards" style="margin-bottom:14px;"></div>
    <div class="panel top-purple">
      <div class="panel-head">
        <div class="panel-title">
          <span class="panel-icon" style="color:var(--indigo)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg></span>
          <span id="qm-monthly-title">월별 토큰 추이 &amp; 3축 스택 대이동 + 누적 돌파 속도</span>
        </div>
        <div class="legend-inline">
          <span class="leg-item"><span class="leg-dot" style="background:var(--cc)"></span>Claude Code</span>
          <span class="leg-item"><span class="leg-dot" style="background:var(--agy)"></span>Antigravity</span>
          <span class="leg-item"><span class="leg-dot" style="background:var(--codex)"></span>Codex CLI</span>
        </div>
      </div>
      <div id="monthly-chart-wrap"></div>
      <div class="ms-timeline" id="milestone-timeline"></div>
    </div>
  </section>

  <!-- 3. GROWTH S-CURVE + 7d/30d MOVING AVERAGE + TOP 10 PEAK DAYS (NEW v3) -->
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
        <div class="panel top-gold">
          <div class="panel-head">
            <div class="panel-title">
              <span class="panel-icon" style="color:var(--gold)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M3 17l6-6 4 4 8-8"/><polyline points="17 7 21 7 21 11"/></svg></span>
              <span>2026 누적 토큰 성장 곡선 (Cumulative S-Curve)</span>
            </div>
            <span class="sec-badge" id="scurve-end-badge"></span>
          </div>
          <div id="scurve-wrap"></div>
        </div>

        <div class="panel top-cyan">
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

      <div class="panel top-orange top10-panel">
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

  <!-- 4. 3-AXIS ROLE RADAR + WEEKLY SWARM CONCURRENCY + ARCHETYPE & BADGES (NEW v3) -->
  <section class="capture-block" id="capture-radar-archetype">
    <div class="sec-bar">
      <div class="sec-title">
        <span>3축 역할 분담 6차원 레이더 · 에이전트 스웜 동시성 진화 &amp; 2026 업적 배지</span>
        <span class="sec-badge">Role Profile &amp; Achievements</span>
      </div>
      <span class="sec-badge" id="ach-count-badge"></span>
    </div>
    <div class="grid-3-eq">
      <div class="panel top-purple">
        <div class="panel-head">
          <div class="panel-title">
            <span class="panel-icon" style="color:var(--indigo)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><polygon points="12 2 22 8.5 22 15.5 12 22 2 15.5 2 8.5 12 2"/></svg></span>
            <span>3축 역할 분담 레이더</span>
          </div>
          <div class="legend-inline">
            <span class="leg-item"><span class="leg-dot" style="background:var(--cc)"></span>CC</span>
            <span class="leg-item"><span class="leg-dot" style="background:var(--agy)"></span>AGY</span>
            <span class="leg-item"><span class="leg-dot" style="background:var(--codex)"></span>Codex</span>
          </div>
        </div>
        <div id="radar-wrap"></div>
      </div>

      <div class="panel top-mint">
        <div class="panel-head">
          <div class="panel-title">
            <span class="panel-icon" style="color:var(--mint)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><rect x="9" y="2" width="6" height="5" rx="1"/><rect x="2" y="17" width="6" height="5" rx="1"/><rect x="16" y="17" width="6" height="5" rx="1"/><path d="M12 7v5M5 17v-3a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v3"/></svg></span>
            <span>주간 최대 동시 실행 진화</span>
          </div>
          <span class="sec-badge" id="swarm-peak-badge"></span>
        </div>
        <div id="concurrency-evo-wrap"></div>
      </div>

      <div class="panel top-gold">
        <div class="panel-head">
          <div class="panel-title">
            <span class="panel-icon" style="color:var(--gold)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="12" cy="8" r="6"/><path d="M15.477 12.89L17 22l-5-3-5 3 1.523-9.11"/></svg></span>
            <span>2026 업적 배지 (Achievements)</span>
          </div>
        </div>
        <div class="ach-grid" id="achievements-grid"></div>
      </div>
    </div>
  </section>

  <!-- 5. SUBSCRIPTION 3-WAY DEEP CARDS + MONTHLY MODEL EVOLUTION -->
  <section class="capture-block" id="capture-subscriptions">
    <div class="sec-bar">
      <div class="sec-title">
        <span>구독제 3축 심층 비교 &amp; 2026 주력 모델 세대 교체 연대기</span>
        <span class="sec-badge">Claude Code · Antigravity · OpenAI Codex</span>
      </div>
      <span class="sec-badge">Flat-Rate Subscriptions</span>
    </div>
    <div class="grid-3-eq" id="sub-cards" style="margin-bottom:14px;"></div>
    <div class="panel top-cyan">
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
      <div class="panel top-purple">
        <div class="panel-head">
          <div class="panel-title">
            <span class="panel-icon" style="color:#c59cff"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M12 3l1.9 5.8L20 11l-6.1 2.2L12 19l-1.9-5.8L4 11l6.1-2.2z"/></svg></span>
            <span>주요 항목 (2026 Highlights)</span>
          </div>
          <span class="sec-badge">익명화 실측</span>
        </div>
        <div class="hl-list" id="highlights-list"></div>
      </div>

      <div class="hm-stack">
        <div class="panel top-mint">
          <div class="panel-head">
            <div class="panel-title">
              <span class="panel-icon" style="color:var(--mint)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg></span>
              <span>2026 연간 일별 활동 히트맵</span>
              <span class="sec-badge" id="cal-summary-badge"></span>
            </div>
            <div class="cal-legend">
              <span>적음</span><span class="cal-swatch" style="background:#182032"></span><span class="cal-swatch" style="background:#1d4d3e"></span><span class="cal-swatch" style="background:#267e59"></span><span class="cal-swatch" style="background:#38b578"></span><span class="cal-swatch" style="background:#6ef2a9"></span><span>폭발</span>
            </div>
          </div>
          <div id="calendar-heatmap-wrap"></div>
        </div>

        <div class="panel top-gold">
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
      <div class="panel top-cyan">
        <div class="panel-head">
          <div class="panel-title"><span class="panel-icon" style="color:var(--cyan)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg></span><span>컨텍스트 깊이 분포 (3축)</span></div>
          <span class="sec-badge" id="ctx-200k-badge"></span>
        </div>
        <div id="ctx-hist-wrap"></div>
      </div>
      <div class="panel top-mint">
        <div class="panel-head">
          <div class="panel-title"><span class="panel-icon" style="color:var(--mint)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4"/></svg></span><span>캐시 적중률 분포</span></div>
          <span class="sec-badge" id="cache-95-badge"></span>
        </div>
        <div id="cache-hist-wrap"></div>
      </div>
      <div class="panel top-purple">
        <div class="panel-head">
          <div class="panel-title"><span class="panel-icon" style="color:var(--indigo)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/></svg></span><span>세션 깊이 파레토 (호출 수)</span></div>
          <span class="sec-badge" id="pareto-badge"></span>
        </div>
        <div id="session-hist-wrap"></div>
      </div>
    </div>
    <div class="grid-4-eq" id="human-scale-cards"></div>
  </section>

  <!-- 8. MODEL SPEED EVOLUTION + LATENCY + HTTP RELIABILITY + CLI VERSIONS (auto-hidden if local JSONL without latency) -->
  <section class="capture-block" id="capture-speed-reliability">
    <div class="sec-bar">
      <div class="sec-title">
        <span>2026 모델 출력 속도 진화 · 응답 레이턴시 · HTTP 신뢰성 &amp; CLI 버전 연대기</span>
        <span class="sec-badge">Performance &amp; Reliability</span>
      </div>
      <span class="sec-badge">실측 Median / P90 tok/s</span>
    </div>
    <div class="grid-2-wide">
      <div class="panel top-cyan">
        <div class="panel-head">
          <div class="panel-title"><span class="panel-icon" style="color:var(--cyan)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M12 14l4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/></svg></span><span>모델별 출력 속도 랭킹 (Median · P90 tok/s)</span></div>
          <span class="sec-badge">세대별 속도 진화 실측</span>
        </div>
        <div id="speed-rank-wrap"></div>
      </div>
      <div style="display:flex;flex-direction:column;gap:14px;">
        <div class="panel top-gold">
          <div class="panel-head">
            <div class="panel-title"><span class="panel-icon" style="color:var(--gold)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15 15"/></svg></span><span>응답 레이턴시 분포 &amp; HTTP 신뢰성</span></div>
            <span class="sec-badge" id="http-ok-badge"></span>
          </div>
          <div id="latency-http-wrap"></div>
        </div>
        <div class="panel top-orange">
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
    <div class="grid-tm">
      <div class="panel top-orange">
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

      <div class="panel top-gold">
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

  <!-- 10. HARNESS TELEMETRY + QUOTA + INTERACTIVE SUBSCRIPTION ROI -->
  <section class="capture-block" id="capture-telemetry">
    <div class="sec-bar">
      <div class="sec-title">
        <span id="tel-sec-title">하네스 · 프록시 · 구독 쿼터 텔레메트리 &amp; 구독제 ROI 분석</span>
        <span class="sec-badge" id="tel-sec-badge">Engineering Metrics &amp; Value</span>
      </div>
      <span class="sec-badge">100% READ-ONLY Local Telemetry</span>
    </div>
    <div class="grid-4-eq" id="tel-cards" style="margin-bottom:14px;"></div>
    <div class="grid-tel-bottom" id="tel-bottom-grid">
      <div class="panel top-mint" id="quota-panel">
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

      <div class="panel top-gold api-est-only" id="api-est-panel">
        <div class="panel-head">
          <div class="panel-title"><span class="panel-icon" style="color:var(--gold)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><line x1="12" y1="1" x2="12" y2="23"/><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/></svg></span><span>API 종량제 환산 &amp; 구독제 효율 참고</span></div>
          <span class="sec-badge">인터랙티브 시뮬레이터</span>
        </div>
        <div id="api-est-body"></div>
      </div>
    </div>
  </section>

  <footer class="footer" id="footer-notes"></footer>
</div>

<script id="stats-data" type="application/json">__STATS_JSON__</script>
<script>
(() => {
  const DATA = JSON.parse(document.getElementById("stats-data").textContent);

  const state = {
    mode: "full_2026",
    provider: "all",
    trendSpan: "week",
    trendMetric: "provider",
    toolsMode: "canonical",
    showApiEst: true,
    screenshotMode: false,
    subSpend: { cc: 2200, agy: 250, codex: 200 },
  };

  if (!DATA.meta?.cc_archive_available) {
    const mg = document.getElementById("mode-ctrl-group");
    if (mg) mg.classList.add("hidden");
  }

  const DOW_KO = ["월", "화", "수", "목", "금", "토", "일"];
  const DOW_EN = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
  const PROV_META = {
    cc:    { name: "Claude Code", short: "CC",    color: "#f0883e" },
    agy:   { name: "Antigravity", short: "AGY",   color: "#58a6ff" },
    codex: { name: "Codex CLI",   short: "Codex", color: "#4cd48c" },
  };
  const MODEL_COLORS = {
    "claude-opus-5-5": "#f0883e", "claude-opus-4-6": "#d96b27", "claude-opus-4-7": "#e89b48",
    "claude-opus-4-8": "#f5b942", "claude-opus-5": "#e07b54", "claude-fable-5-2": "#eb6aa8",
    "claude-fable-5-1": "#c95bb8", "claude-fable-5": "#9e5ce6", "gemini-4-neon-xhigh": "#58a6ff",
    "gemini-4-carbon-high": "#56c4f5", "gpt-6.3-astra": "#4cd48c", "gpt-5.4": "#4cd48c",
    "claude-haiku-4-5-20251001": "#7e8ca4", "claude-sonnet-5": "#8b7cf6", "other": "#465166",
  };
  const modelColor = (m) => MODEL_COLORS[m] || "#687791";
  const shortModel = (m) => m.replace("claude-", "").replace("-20251001", "").replace("gemini-4-", "g4-").replace("gpt-6.3-", "");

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
  const fmtUsd = (n) => "$" + Math.round(n || 0).toLocaleString("en-US");
  const fmtKrwApprox = (usd) => {
    const krw = (usd || 0) * 1400;
    if (krw >= 1e8) return "약 " + (krw / 1e8).toFixed(2) + "억 원";
    if (krw >= 1e4) return "약 " + Math.round(krw / 1e4).toLocaleString("en-US") + "만 원";
    return "약 " + Math.round(krw).toLocaleString("en-US") + "원";
  };

  function getFilteredDaily() {
    const includeArch = state.mode === "full_2026";
    return DATA.daily_series.map((d) => {
      const cc = (includeArch || d.cc_source !== "archive") ? d.cc : { calls:0, sessions:0, uncached_in:0, cache_write:0, cache_read:0, output:0, total:0 };
      const agy = d.agy, codex = d.codex;
      const sel = state.provider === "all" ? {
        calls: cc.calls + agy.calls + codex.calls, sessions: cc.sessions + agy.sessions + codex.sessions,
        uncached_in: cc.uncached_in + agy.uncached_in + codex.uncached_in, cache_write: cc.cache_write + agy.cache_write + codex.cache_write,
        cache_read: cc.cache_read + agy.cache_read + codex.cache_read, output: cc.output + agy.output + codex.output,
        total: cc.total + agy.total + codex.total,
      } : (state.provider === "cc" ? cc : (state.provider === "agy" ? agy : codex));
      return { date: d.date, dow: d.dow, week: d.week, quarter: d.quarter, cc_source: d.cc_source, cc, agy, codex, sel, med_tps: d.med_tps };
    });
  }
  function getScopeSummary() {
    const base = DATA.summaries[state.mode];
    return state.provider === "all" ? base.totals : base.providers[state.provider];
  }
  function getMonthlySparks(daily) {
    const byYm = new Map();
    for (const d of daily) {
      const ym = d.date.slice(0, 7);
      if (state.mode === "pg_only" && DATA.meta.cc_archive_available && ym < "2026-04") continue;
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

    const miniBars = `<svg viewBox="0 0 430 120" width="100%" style="display:block">
      ${monthly.map((m, i) => {
        const sw = 420 / Math.max(monthly.length, 1), bw = Math.min(26, sw * 0.65);
        const cx = 5 + i * sw + sw / 2, x = cx - bw / 2;
        let y = 98;
        let rects = "";
        [{ v: m.cc_total, c: "#f0883e" }, { v: m.agy_total, c: "#58a6ff" }, { v: m.codex_total, c: "#4cd48c" }].forEach(sg => {
          if (sg.v <= 0) return;
          const h = Math.max(1.5, (sg.v / maxM) * 84);
          y -= h;
          rects += `<rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${bw.toFixed(1)}" height="${h.toFixed(1)}" rx="3" fill="${sg.c}"/>`;
        });
        return rects + `<text x="${cx.toFixed(1)}" y="114" text-anchor="middle" fill="#8290a8" font-size="9.5" font-weight="700" class="num">${parseInt(m.ym.slice(5),10)}월</text>`;
      }).join("")}
    </svg>`;

    const activeProvShares = ["cc", "agy", "codex"].filter(k => p[k].total > 0);
    const activeProvHtml = (activeProvShares.length ? activeProvShares : ["cc", "agy", "codex"])
      .map(k => `<span style="color:var(--${k})">${PROV_META[k].short} ${p[k].share_pct.toFixed(1)}%</span>`).join(" · ");
    const peakMonthly = monthly.length ? monthly.reduce((a,b)=>b.total>a.total?b:a, monthly[0]) : null;
    const axisLabel = activeProvShares.length === 1 ? `${PROV_META[activeProvShares[0]].name.toUpperCase()} EDITION` : `${activeProvShares.length}-AXIS SUBSCRIPTION EDITION`;

    document.getElementById("poster-card").innerHTML = `
      <div class="poster-top">
        <div>
          <div class="poster-kicker">${DATA.meta.year} AI WRAPPED · ${axisLabel}</div>
          <div class="poster-big num">${fmtTok(t.total)} <span style="font-size:26px;font-weight:800">TOKENS</span></div>
          <div style="font-size:13px;color:var(--text-2);margin-top:6px;font-weight:600" class="num">
            ${t.first_date} ~ ${t.last_date} &nbsp;·&nbsp; ${activeProvHtml}
          </div>
        </div>
        <div class="poster-arch">
          <div class="poster-tier">${arch.badge}</div>
          <div class="poster-title">${arch.title}</div>
          <div class="poster-sub">${arch.subtitle}</div>
        </div>
      </div>

      <div class="poster-axis-bar">
        <div style="width:${p.cc.share_pct}%;background:var(--cc)"></div>
        <div style="width:${p.agy.share_pct}%;background:var(--agy)"></div>
        <div style="width:${p.codex.share_pct}%;background:var(--codex)"></div>
      </div>

      <div class="poster-mid">
        <div class="poster-stats">
          <div class="poster-stat"><div class="poster-stat-k">활성일 / 최장 스트릭</div><div class="poster-stat-v num">${t.active_days}일 <span style="font-size:13px;color:var(--orange)">(${sum.streaks.longest_days}d🔥)</span></div></div>
          <div class="poster-stat"><div class="poster-stat-k">모델 호출 / 도구 호출</div><div class="poster-stat-v num">${fmtCount(t.calls)} <span style="font-size:13px;color:var(--sky)">/ ${fmtCount(DATA.tools.total_tool_calls)}</span></div></div>
          <div class="poster-stat"><div class="poster-stat-k">캐시 적중률 / 출력</div><div class="poster-stat-v num" style="color:var(--mint)">${t.cache_hit_pct.toFixed(1)}% <span style="font-size:13px;color:var(--pink)">/ ${fmtTok(t.output)}</span></div></div>
          <div class="poster-stat"><div class="poster-stat-k">최고 일간 / 최대 동시</div><div class="poster-stat-v num">${fmtTok(sum.busiest_day_tokens.total)} <span style="font-size:13px;color:var(--indigo)">/ ${peakConc}세션</span></div></div>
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
            <div style="min-width:0"><div class="p-badge-t">${a.title}</div><div class="p-badge-d num">${a.desc}</div></div>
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
    const scopeTitle = state.provider === "all" ? `${DATA.meta.year} 연간 총결산 · CC · AGY · Codex 3축 통합` : `${DATA.meta.year} 연간 결산 · ${PROV_META[state.provider].name}`;
    const q4 = sum.quarters.find(q => q.quarter === "Q4");
    const ccMed = DATA.speed_and_reasoning?.cc?.med_tps;

    document.getElementById("hero-banner").innerHTML = `
      <div class="hero-left">
        <div class="hero-eyebrow"><span>${scopeTitle}</span><span class="hero-tag">${s.first_date || "-"} ~ ${s.last_date || "-"}</span></div>
        <div class="hero-big">
          <span class="hero-number num">${fmtTok(s.total)}</span><span class="hero-unit">토큰</span>
          <span style="font-size:15px;font-weight:700;opacity:0.86;margin-left:4px;" class="num">(${fmtTok(s.total, true)})</span>
        </div>
        <div class="hero-sub num">출력 ${fmtTok(s.output)} · ${fmtCount(s.calls)} 모델 호출 · 캐시 적중 ${s.cache_hit_pct.toFixed(1)}% · 총 ${fmtInt(s.sessions)} 세션 · Q4 집중도 ${q4 ? q4.share_pct : 0}%</div>
        <div class="hero-pills">
          <span class="hero-pill num"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/></svg>활성 ${s.active_days}일</span>
          <span class="hero-pill num"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M3 3v18h18"/><path d="M7 14l4-4 4 4 5-6"/></svg>일평균 ${fmtTok(s.daily_avg_tokens)}</span>
          ${ccMed ? `<span class="hero-pill num"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>중앙값 ${ccMed} tok/s</span>` : ""}
          <span class="hero-pill num"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z"/></svg>최장 ${sum.streaks.longest_days}일 연속</span>
          <span class="hero-pill num"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>추정 가동 ~${fmtInt(totalHours)}h</span>
        </div>
      </div>
      <div class="hero-right">
        <div>
          <div class="hero-live-top"><span class="hero-dot"></span><svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.4"><path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z"/></svg><span class="hero-right-num num">${fmtTok(peakDay.total)}</span></div>
          <div class="hero-right-sub num">일 최고 토큰 · ${peakDay.date}</div>
          <div class="hero-right-meta num">${fmtInt(peakDay.calls)}회 호출 · 최대 동시 ${peakConc.concurrent_sessions} 세션</div>
        </div>
        <div class="hero-right-chips">
          ${["cc", "agy", "codex"].filter(k => sum.providers[k].total > 0).map(k => `<span class="hero-chip-sm">${PROV_META[k].short} ${sum.providers[k].share_pct.toFixed(1)}%</span>`).join("")}
          <span class="hero-chip-sm api-est-only">API 환산 ~${fmtUsd(s.api_usd_est)}</span>
        </div>
      </div>
    `;
  }

  function renderKPIs(daily) {
    const s = getScopeSummary(), sparks = getMonthlySparks(daily), totalIn = s.total_input || 1;
    const ccSpeed = DATA.speed_and_reasoning.cc, agySpeed = DATA.speed_and_reasoning.agy, codexReas = DATA.speed_and_reasoning.codex.reasoning_tokens || 0;
    const half = Math.max(1, Math.floor(sparks.length / 2));
    const h1 = sparks.slice(0, half).reduce((a, b) => a + b.total, 0), h2 = sparks.slice(half).reduce((a, b) => a + b.total, 0);
    const growthPct = h1 > 0 ? Math.round(((h2 - h1) / h1) * 100) : 0;
    const r = 17, circ = 2 * Math.PI * r, dash = circ * (s.cache_hit_pct / 100);
    const hasSpeed = !!ccSpeed.med_tps;

    const cards = [
      { theme: "t-gold", label: "총 토큰", badge: growthPct > 0 ? `↗ H2 +${growthPct}%` : `${DATA.meta.year} 누적`, badgeCls: "",
        val: fmtTok(s.total), sub: `일평균 ${fmtTok(s.daily_avg_tokens)} · ${fmtTok(s.total, true)}`,
        spark: renderSpark(sparks.map(m => m.total), "#f5b942"), icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3"><circle cx="12" cy="12" r="9"/><path d="M12 7v10M9 9.5h4.5a2 2 0 0 1 0 4H9"/></svg>` },
      { theme: "t-pink", label: "출력", badge: `${(s.output * 100 / Math.max(s.total, 1)).toFixed(2)}%`, badgeCls: "info",
        val: fmtTok(s.output), sub: agySpeed.thinking_tokens_est ? `사고·추론 포함 (AGY~${fmtTok(agySpeed.thinking_tokens_est)} · Codex ${fmtTok(codexReas)})` : `평균 ${fmtTok(s.avg_output_per_call)} / call · Codex 추론 ${fmtTok(codexReas)}`,
        spark: renderSpark(sparks.map(m => m.output), "#eb6aa8"), icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3"><path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4Z"/></svg>` },
      { theme: "t-mint", label: "캐시 읽기", badge: `${(s.cache_read * 100 / totalIn).toFixed(1)}% of in`, badgeCls: "",
        val: fmtTok(s.cache_read), sub: `총 입력 ${fmtTok(totalIn)} 중 캐시 히트`,
        spark: renderSpark(sparks.map(m => m.cache_read), "#4cd48c"), icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3"><ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.66 3.58 3 8 3s8-1.34 8-3V5"/><path d="M4 12c0 1.66 3.58 3 8 3s8-1.34 8-3"/></svg>` },
      { theme: "t-sky", label: "캐시 쓰기", badge: `${(s.cache_write * 100 / totalIn).toFixed(2)}% of in`, badgeCls: "info",
        val: fmtTok(s.cache_write), sub: ccSpeed.eph_1h_tokens ? `CC 1h TTL ${fmtTok(ccSpeed.eph_1h_tokens)} · 신규 캐싱` : "프롬프트 캐시 신규 기록",
        spark: renderSpark(sparks.map(m => m.cache_write), "#58a6ff"), icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3"><path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z"/><polyline points="17 21 17 13 7 13 7 21"/></svg>` },
      { theme: "t-indigo", label: "새 입력", badge: `${(s.uncached_in * 100 / totalIn).toFixed(2)}% of in`, badgeCls: "info",
        val: fmtTok(s.uncached_in), sub: "캐시 미적중 순수 신규 입력 (Codex 보정)",
        spark: renderSpark(sparks.map(m => m.uncached_in), "#8b7cf6"), icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>` },
      { theme: "t-lime", label: "캐시 적중률", badge: s.cache_hit_pct >= 95 ? "초고효율" : "정상", badgeCls: "",
        val: `${s.cache_hit_pct.toFixed(1)}%`, sub: `Input ${fmtTok(totalIn)}`,
        extraRight: `<svg width="44" height="44" viewBox="0 0 44 44" style="flex-shrink:0"><circle cx="22" cy="22" r="${r}" fill="none" stroke="rgba(255,255,255,0.12)" stroke-width="4.5"/><circle cx="22" cy="22" r="${r}" fill="none" stroke="#9ce04b" stroke-width="4.5" stroke-dasharray="${dash.toFixed(1)} ${circ.toFixed(1)}" stroke-linecap="round" transform="rotate(-90 22 22)"/></svg>`,
        spark: renderSpark(sparks.map(m => m.cache_hit), "#9ce04b", 100), icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4"/></svg>` },
      hasSpeed
        ? { theme: "t-cyan", label: "출력 속도", badge: agySpeed.med_tps ? `AGY ${agySpeed.med_tps} tok/s` : "실측", badgeCls: "info",
            val: `${ccSpeed.med_tps} <span style="font-size:14px;font-weight:700;color:var(--text-2)">tok/s</span>`, sub: `Median ${ccSpeed.med_tps} · P90 ${ccSpeed.p90_tps} tok/s`,
            spark: renderSpark(sparks.map(m => (m.med_tps > 0 ? m.med_tps : null)), "#56c4f5"), icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3"><path d="M12 14l4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/></svg>` }
        : { theme: "t-cyan", label: "평균 컨텍스트", badge: `피크 ${fmtTok(Math.max(ccSpeed.peak_ctx||0, agySpeed.peak_ctx||0, DATA.speed_and_reasoning.codex.peak_ctx||0))}`, badgeCls: "info",
            val: fmtTok(s.avg_input_per_call), sub: `호출당 평균 입력 · 출력 ${fmtTok(s.avg_output_per_call)}`,
            spark: renderSpark(sparks.map(m => m.calls > 0 ? (m.uncached_in+m.cache_read+m.cache_write)/m.calls : 0), "#56c4f5"), icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3"><path d="M12 14l4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/></svg>` },
      { theme: "t-orange", label: "모델 호출", badge: `도구 ${fmtCount(DATA.tools.total_tool_calls)}`, badgeCls: "warn",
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
    let buckets = [];
    if (state.trendSpan === "quarter") {
      buckets = sum.quarters.filter(q => q.total > 0).map(q => ({ label: q.quarter, fullLabel: `${q.quarter} (${q.start_date.slice(5)}~${q.end_date.slice(5)})`, cc: q.cc_total, agy: q.agy_total, codex: q.codex_total, cr: q.cache_read, cw: q.cache_write, uin: q.uncached_in, out: q.output, total: q.total }));
      document.getElementById("trend-range-badge").textContent = "분기별 (Q1 ~ Q4)";
    } else if (state.trendSpan === "month") {
      buckets = sum.monthly.map(m => ({ label: `${parseInt(m.ym.slice(5), 10)}월`, fullLabel: m.ym, cc: m.cc_total, agy: m.agy_total, codex: m.codex_total, cr: m.cache_read, cw: m.cache_write, uin: m.uncached_in, out: m.output, total: m.total }));
      document.getElementById("trend-range-badge").textContent = `월간 (${sum.monthly.length}개월)`;
    } else if (state.trendSpan === "week") {
      buckets = sum.weekly.map(w => ({ label: w.start_date.slice(5).replace(/^0/, "").replace("-0", "/").replace("-", "/"), fullLabel: `${w.week} (${w.start_date.slice(5)})`, cc: w.cc_total, agy: w.agy_total, codex: w.codex_total, cr: w.cache_read, cw: w.cache_write, uin: w.uncached_in, out: w.output, total: w.total }));
      document.getElementById("trend-range-badge").textContent = `${DATA.meta.year} 전체 · 주간 ${buckets.length}주`;
    } else {
      const start = sum.totals.first_date || `${DATA.meta.year}-01-01`;
      const sl = state.trendSpan === "90" ? daily.slice(-90) : daily.filter(d => d.date >= start);
      buckets = sl.map(d => ({ label: d.date.slice(5).replace(/^0/, "").replace("-0", "/").replace("-", "/"), fullLabel: d.date, cc: d.cc.total, agy: d.agy.total, codex: d.codex.total, cr: d.sel.cache_read, cw: d.sel.cache_write, uin: d.sel.uncached_in, out: d.sel.output, total: d.sel.total }));
      document.getElementById("trend-range-badge").textContent = state.trendSpan === "90" ? "최근 90일 일별" : `일별 전체 (${buckets.length}일)`;
    }

    const series = buckets.map((b) => {
      if (state.trendMetric === "provider") return { ...b, val: b.cc + b.agy + b.codex, segs: [{ v: b.cc, c: "#f0883e" }, { v: b.agy, c: "#58a6ff" }, { v: b.codex, c: "#4cd48c" }] };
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
        svg += `<rect x="${x.toFixed(1)}" y="${yCur.toFixed(1)}" width="${barW.toFixed(1)}" height="${Math.max(h, 0.9).toFixed(1)}" rx="${barW > 4 ? 2 : 0.7}" fill="${seg.c}"><title>${item.fullLabel}: ${fmtTok(item.val)}</title></rect>`;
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
      ? `<span class="leg-item"><span class="leg-dot" style="background:var(--cc)"></span>Claude Code</span><span class="leg-item"><span class="leg-dot" style="background:var(--agy)"></span>Antigravity</span><span class="leg-item"><span class="leg-dot" style="background:var(--codex)"></span>Codex CLI</span>`
      : state.trendMetric === "uncached"
      ? `<span class="leg-item"><span class="leg-dot" style="background:var(--indigo)"></span>새 입력</span><span class="leg-item"><span class="leg-dot" style="background:var(--sky)"></span>캐시 쓰기</span>`
      : state.trendMetric === "output"
      ? `<span class="leg-item"><span class="leg-dot" style="background:var(--pink)"></span>출력</span>`
      : `<span class="leg-item"><span class="leg-dot" style="background:var(--mint)"></span>캐시 읽기</span><span class="leg-item"><span class="leg-dot" style="background:var(--sky)"></span>캐시 쓰기</span><span class="leg-item"><span class="leg-dot" style="background:var(--indigo)"></span>새 입력</span><span class="leg-item"><span class="leg-dot" style="background:var(--pink)"></span>출력</span>`;
    document.getElementById("trend-footer").innerHTML = `<div class="num"><strong style="color:#fff">최근 ${latest.fullLabel}</strong> ${fmtTok(latest.val)} &nbsp;·&nbsp; <strong style="color:var(--gold)">피크 ${peak.fullLabel}</strong> ${fmtTok(peak.val)}</div><div class="legend-inline">${legends}</div>`;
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
    document.getElementById("comp-scope-badge").textContent = state.provider === "all" ? "3축 정규화 합산" : PROV_META[state.provider].name;
    document.getElementById("comp-body").innerHTML = `
      <div class="comp-wrap">
        <div class="comp-donut"><svg width="170" height="170" viewBox="0 0 170 170"><circle cx="85" cy="85" r="${R}" fill="none" stroke="rgba(255,255,255,0.06)" stroke-width="22"/>${arcs}</svg>
          <div class="comp-center"><div class="comp-center-val num">${s.cache_hit_pct.toFixed(1)}%</div><div class="comp-center-lbl">캐시 적중</div></div>
        </div>
        <div class="comp-list">${items.map(it => `<div class="comp-row"><span class="comp-name"><span class="leg-dot" style="background:${it.color}"></span>${it.label}</span><span class="comp-val num">${fmtTok(it.val)}</span><span class="comp-pct num">${(it.val*100/total).toFixed(1)}%</span></div>`).join("")}</div>
      </div>
      <div class="comp-note">입력 100토큰 중 <strong style="color:#fff">${Math.round(s.cache_hit_pct)}토큰</strong>이 프롬프트 캐시에서 즉시 적중했습니다. (Codex <code class="mono">input_tokens</code> 내 캐시 중복분 사전 분리 정규화 적용)</div>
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
      return `
        <div class="q-card ${isPeak ? "peak-q" : ""}">
          <div class="q-head"><div><span class="q-name">${q.quarter}</span><span class="q-sub-m">${qLabels[q.quarter]}</span></div>${q.total > 0 ? qoqHtml : `<span class="kpi-delta info">미수집</span>`}</div>
          <div class="q-big num">${q.total > 0 ? fmtTok(q.total) : "—"} <span style="font-size:13px;font-weight:700;color:var(--text-2)">(${q.share_pct}%)</span></div>
          <div class="q-bar"><div style="width:${(q.cc_total*100/tot).toFixed(1)}%;background:var(--cc)"></div><div style="width:${(q.agy_total*100/tot).toFixed(1)}%;background:var(--agy)"></div><div style="width:${(q.codex_total*100/tot).toFixed(1)}%;background:var(--codex)"></div></div>
          <div class="q-meta-grid num"><div>활성일 <strong>${q.active_days}일</strong></div><div>호출 <strong>${fmtCount(q.calls)}</strong></div><div>캐시율 <strong style="color:var(--mint)">${q.cache_hit_pct.toFixed(1)}%</strong></div><div>평균 컨텍스트 <strong>${fmtTok(q.avg_ctx)}</strong></div></div>
        </div>
      `;
    }).join("");

    const monthly = sum.monthly;
    const firstM = monthly.length ? parseInt(monthly[0].ym.slice(5), 10) : 1;
    const lastM = monthly.length ? parseInt(monthly.at(-1).ym.slice(5), 10) : 12;
    const qmTitle = document.getElementById("qm-sec-title");
    if (qmTitle) qmTitle.textContent = `${DATA.meta.year} 분기별(Q1~Q4) · 월별(${firstM}~${lastM}월) 3축 통합 결산 & 누적 돌파 마일스톤`;
    const qmMTitle = document.getElementById("qm-monthly-title");
    if (qmMTitle) qmMTitle.textContent = `월별 토큰 추이 & 3축 스택 대이동 (${firstM}월 → ${lastM}월) + 누적 돌파 속도`;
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
      [{ v: m.cc_total, c: "#f0883e" }, { v: m.agy_total, c: "#58a6ff" }, { v: m.codex_total, c: "#4cd48c" }].forEach((sg) => {
        if (sg.v <= 0) return;
        const h = (sg.v / maxM) * plotH;
        yCur -= h;
        svg += `<rect x="${x.toFixed(1)}" y="${yCur.toFixed(1)}" width="${barW.toFixed(1)}" height="${Math.max(h, 1.5).toFixed(1)}" rx="3" fill="${sg.c}"/>`;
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
      tl.style.gridTemplateColumns = `repeat(${Math.max(ms.length, 1)}, minmax(0, 1fr))`;
      tl.innerHTML = ms.map((m, i) => `
        <div class="ms-node ${["10B", "100B", "125B"].includes(m.label) || i === ms.length - 1 ? "major" : ""}">
          <div class="ms-badge num">${m.label} 돌파</div>
          <div class="ms-date num">${m.date}</div>
          <div class="ms-delta num">${i === 0 ? `시작 후 ${m.days_from_start}일` : `+${m.days_from_prev}일 소요`}</div>
        </div>
      `).join("");
    }
  }

  /* 3. NEW v3: CUMULATIVE S-CURVE + 7d/30d MA + TOP 10 PEAK DAYS */
  function renderGrowthVelocity() {
    const sum = DATA.summaries[state.mode];
    const vs = sum.velocity_series || [];
    const ms = sum.milestones || [];
    if (!vs.length) return;
    const maxCum = Math.max(vs.at(-1).cum, 1);
    const peakMa7 = Math.max(...vs.map(v => v.ma7), 1);
    document.getElementById("vel-summary-badge").textContent = `7일 이동평균 최고 ${fmtTok(peakMa7)}/일`;
    document.getElementById("scurve-end-badge").textContent = `최종 누적 ${fmtTok(maxCum)}`;

    // S-curve SVG
    const W = 790, H = 185, padL = 54, padR = 18, padT = 18, padB = 24, pW = W - padL - padR, pH = H - padT - padB;
    const xOf = (i) => padL + (vs.length > 1 ? (i / (vs.length - 1)) * pW : pW / 2);
    const yCum = (v) => padT + pH * (1 - v / maxCum);
    let pts = vs.map((v, i) => `${xOf(i).toFixed(1)},${yCum(v.cum).toFixed(1)}`).join(" ");
    let area = `${padL},${padT + pH} ${pts} ${xOf(vs.length - 1).toFixed(1)},${padT + pH}`;

    let ssvg = `<svg viewBox="0 0 ${W} ${H}" width="100%" style="display:block">
      <defs><linearGradient id="scGrad" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#f5b942" stop-opacity="0.42"/><stop offset="100%" stop-color="#f5b942" stop-opacity="0.02"/></linearGradient></defs>`;
    [0, 0.25, 0.5, 0.75, 1].forEach(t => {
      const y = padT + pH * (1 - t);
      ssvg += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="rgba(255,255,255,0.07)" stroke-dasharray="${t===0?"":"3 3"}"/>`;
      if (t > 0) ssvg += `<text x="${padL - 8}" y="${y + 3.5}" text-anchor="end" fill="#77849c" font-size="10" font-weight="600" class="num">${fmtTok(maxCum * t)}</text>`;
    });
    ssvg += `<polygon points="${area}" fill="url(#scGrad)"/>`;
    ssvg += `<polyline points="${pts}" fill="none" stroke="#f5b942" stroke-width="2.6" stroke-linejoin="round"/>`;

    // Pin milestone markers onto S-curve (adaptive for any token scale)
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
      ssvg += `<text x="${(x + dx).toFixed(1)}" y="${(y - 8).toFixed(1)}" text-anchor="${anchor}" fill="${isHighlight?"#6ef2a9":"#ffe199"}" font-size="10" font-weight="800" class="num">${m.label} (${m.date.slice(5)})</text>`;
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

    // 7d / 30d Moving Average SVG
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
    msvg += `<polyline points="${pts30}" fill="none" stroke="#56c4f5" stroke-width="2.4" stroke-linejoin="round"/>`;
    msvg += `<polyline points="${pts7}" fill="none" stroke="#f5b942" stroke-width="2.2" stroke-linejoin="round"/>`;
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

    // Top 10 Days
    const top10 = sum.top10_days || [];
    const maxT10 = Math.max(...top10.map(d => d.total), 1);
    const t10Sum = top10.reduce((a, b) => a + b.total, 0);
    const t10Share = (t10Sum * 100 / Math.max(sum.totals.total, 1)).toFixed(1);
    const t10Avg = top10.length ? t10Sum / top10.length : 0;
    const t10Q4 = top10.filter(d => parseInt(d.date.slice(5, 7), 10) >= 10).length;
    document.getElementById("top10-days-wrap").innerHTML = `<div>${top10.map((d, i) => {
      const wCC = (d.cc * 100 / maxT10).toFixed(1), wAgy = (d.agy * 100 / maxT10).toFixed(1), wCdx = (d.codex * 100 / maxT10).toFixed(1);
      return `
        <div class="top10-row">
          <span class="num" style="font-weight:900;color:${i<3?"var(--gold)":"var(--text-3)"}">${i + 1}</span>
          <span class="mono" style="font-weight:800;color:#fff">${d.date.slice(5)} <span style="color:var(--text-3);font-weight:600">(${DOW_KO[d.dow]})</span></span>
          <div class="h-track" style="height:10px"><div style="width:${wCC}%;background:var(--cc)"></div><div style="width:${wAgy}%;background:var(--agy)"></div><div style="width:${wCdx}%;background:var(--codex)"></div></div>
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

  /* 4. NEW v3: 3-AXIS ROLE RADAR + WEEKLY SWARM CONCURRENCY + ACHIEVEMENTS */
  function renderRadarArchetypeSwarm() {
    const rd = DATA.distributions.radar_3axis;
    const arch = DATA.archetype;
    document.getElementById("ach-count-badge").textContent = `업적 ${arch.unlocked_count} / ${arch.total_count} 언락`;

    // SVG Hexagonal Radar Chart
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
      rsvg += `<text x="${lx.toFixed(1)}" y="${(ly + 4).toFixed(1)}" text-anchor="middle" fill="#b8c4d9" font-size="11" font-weight="700">${lbl}</text>`;
    });
    [
      { k: "cc", stroke: "#f0883e", fill: "rgba(240,136,62,0.22)" },
      { k: "agy", stroke: "#58a6ff", fill: "rgba(88,166,255,0.24)" },
      { k: "codex", stroke: "#4cd48c", fill: "rgba(76,212,140,0.24)" },
    ].forEach(s => {
      const vals = rd.series[s.k] || [];
      if (vals.every(v => v === 0)) return;
      const poly = vals.map((v, i) => pt(i, Math.max(v, 5)).map(n => n.toFixed(1)).join(",")).join(" ");
      rsvg += `<polygon points="${poly}" fill="${s.fill}" stroke="${s.stroke}" stroke-width="2.2"/>`;
      vals.forEach((v, i) => {
        const [x, y] = pt(i, Math.max(v, 5));
        rsvg += `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="3.2" fill="${s.stroke}"/>`;
      });
    });
    rsvg += `</svg>`;
    const provSum = DATA.summaries[state.mode].providers;
    const activeRadarNotes = [];
    if (provSum.cc.total > 0) activeRadarNotes.push(`<strong style="color:var(--cc)">CC</strong> ${fmtTok(provSum.cc.total)} · 평균 ${fmtTok(provSum.cc.avg_input_per_call)} 컨텍스트`);
    if (provSum.agy.total > 0) activeRadarNotes.push(`<strong style="color:var(--agy)">AGY</strong> 출력 ${fmtTok(provSum.agy.avg_output_per_call)}/호출${rd.raw_notes?.agy_subagent_pct ? ` · 서브 ${rd.raw_notes.agy_subagent_pct}%` : ""}`);
    if (provSum.codex.total > 0) activeRadarNotes.push(`<strong style="color:var(--codex)">Codex</strong> 캐시 ${provSum.codex.cache_hit_pct.toFixed(1)}% 효율`);
    document.getElementById("radar-wrap").innerHTML = rsvg + `
      <div style="font-size:11px;color:var(--text-2);line-height:1.55;margin-top:4px">${activeRadarNotes.join(" · ")}</div>
    `;

    // Weekly Concurrency Evolution
    const wc = DATA.distributions.weekly_concurrency || [];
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
      const col = w.max_agy > 0 ? (w.max_codex > 0 ? "#4cd48c" : "#58a6ff") : "#f0883e";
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
    const peakW = wc.reduce((best, w) => (w.max_conc >= best.max_conc ? w : best), wc[0] || { max_conc: 0, max_cc: 0, max_agy: 0, max_codex: 0, week_start: "" });
    const earlySlice = wc.slice(0, Math.max(1, Math.floor(wc.length / 3)));
    const earlyMed = earlySlice.length ? earlySlice.map(w => w.max_conc).sort((a,b)=>a-b)[Math.floor(earlySlice.length/2)] : 1;
    const peakProvs = [["CC", peakW.max_cc], ["AGY", peakW.max_agy], ["Codex", peakW.max_codex]].filter(([,n]) => n > 0).map(([k]) => k).join("+");
    document.getElementById("concurrency-evo-wrap").innerHTML = csvg + `
      <div style="font-size:11px;color:var(--text-2);line-height:1.55;margin-top:6px">
        5분 창 기준 주간 최대 동시 활성 세션 수 · 초기 중앙 ${earlyMed}세션 → 피크 <strong style="color:var(--mint)">${peakProvs ? peakProvs + " " : ""}${maxC}세션 병렬 스웜</strong>
      </div>
    `;

    // Achievements 8 Grid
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
        <div style="min-width:0"><div class="ach-t">${a.title}</div><div class="ach-d num">${a.desc}</div></div>
      </div>
    `).join("");
  }

  /* 5. SUBSCRIPTIONS & MODEL EVOLUTION */
  function renderSubscriptionsAndEvo() {
    const sum = DATA.summaries[state.mode], provs = sum.providers;
    const qbAgy5 = DATA.harness_telemetry?.quota_buckets?.find(b => b.bucket_id === "gemini-5h");
    const qbCdx = DATA.harness_telemetry?.quota_buckets?.find(b => b.provider === "openai-codex");
    const mainM = (pk) => {
      const top = DATA.models.filter(m => m.provider === pk && m.model !== "(unknown)").sort((a,b) => b.total - a.total)[0];
      return top ? shortModel(top.model) : "—";
    };
    const agySubRow = (DATA.highlights.subagents || []).find(s => s.provider === "antigravity-cli");
    const agySubPctStr = agySubRow && agySubRow.total_sessions > 0 ? `${(agySubRow.subagent_sessions * 100 / agySubRow.total_sessions).toFixed(1)}%` : null;
    const extras = {
      cc: { extraK: DATA.speed_and_reasoning.cc.med_tps ? "속도 / 한도 거절" : "단일 피크 컨텍스트", extraV: DATA.speed_and_reasoning.cc.med_tps ? `${Number(DATA.speed_and_reasoning.cc.med_tps).toFixed(2)} tok/s · 429 ${fmtInt(DATA.speed_and_reasoning.cc.http_429_calls)}회` : `피크 ${fmtTok(DATA.speed_and_reasoning.cc.peak_ctx)}`, note: DATA.meta.cc_archive_available && state.mode === "full_2026" ? "2~3월 RO 아카이브 + 4~12월 PG 정본 무중복 합산" : "로컬 실측 집계" },
      agy: { extraK: qbAgy5 ? "서브에이전트 / 쿼터" : "단일 피크 컨텍스트", extraV: qbAgy5 ? `${agySubPctStr || "—"} · 5h 최저 ${qbAgy5.min_remaining_pct}%` : `피크 ${fmtTok(DATA.speed_and_reasoning.agy.peak_ctx)}`, note: DATA.harness_telemetry ? "사고(Thinking) 포함 출력 · 0% 락아웃 0회" : "사고(Thinking) 포함 출력 · 로컬 실측" },
      codex: { extraK: qbCdx ? "추론 비중 / 쿼터" : "추론 출력 비중", extraV: `${DATA.speed_and_reasoning.codex.reasoning_pct_of_out}%${qbCdx ? ` · Weekly ${qbCdx.min_remaining_pct}%` : ""}`, note: "OpenAI input 내 cache_read 중복 분리 보정 완료" },
    };
    const activeSubProvs = ["cc", "agy", "codex"].filter(pk => provs[pk].total > 0);
    const subList = activeSubProvs.length ? activeSubProvs : ["cc", "agy", "codex"];
    const subEl = document.getElementById("sub-cards");
    subEl.style.gridTemplateColumns = `repeat(${subList.length}, minmax(0, 1fr))`;
    subEl.innerHTML = subList.map((pk) => {
      const p = provs[pk], meta = PROV_META[pk], ex = extras[pk], tot = Math.max(p.total, 1);
      return `
        <div class="sub-card ${pk}">
          <div class="sub-head">
            <div><div class="sub-name">${meta.name}</div><div class="sub-period num">${p.first_date || "-"} ~ ${p.last_date || "-"} · ${p.active_days}일 활성</div></div>
            <span class="sub-share-pill num">${p.share_pct.toFixed(1)}% 비중</span>
          </div>
          <div class="sub-big-row"><span class="sub-big num">${fmtTok(p.total)}</span><span class="sub-model-chip mono">${mainM(pk)}</span></div>
          <div class="sub-bar-track"><div style="width:${(p.cache_read*100/tot).toFixed(1)}%;background:#4cd48c"></div><div style="width:${(p.cache_write*100/tot).toFixed(1)}%;background:#58a6ff"></div><div style="width:${(p.uncached_in*100/tot).toFixed(1)}%;background:#8b7cf6"></div><div style="width:${(p.output*100/tot).toFixed(1)}%;background:#eb6aa8"></div></div>
          <div class="sub-stats">
            <div class="sub-kv"><div class="sub-k">호출 / 세션</div><div class="sub-v num">${fmtCount(p.calls)} · ${fmtInt(p.sessions)}</div></div>
            <div class="sub-kv"><div class="sub-k">일평균 토큰</div><div class="sub-v num">${fmtTok(p.daily_avg_tokens)} / 일</div></div>
            <div class="sub-kv"><div class="sub-k">캐시 적중률</div><div class="sub-v num" style="color:var(--mint)">${p.cache_hit_pct.toFixed(1)}%</div></div>
            <div class="sub-kv"><div class="sub-k">평균 입력 / 호출</div><div class="sub-v num">${fmtTok(p.avg_input_per_call)}</div></div>
            <div class="sub-kv"><div class="sub-k">출력 토큰</div><div class="sub-v num" style="color:var(--pink)">${fmtTok(p.output)}</div></div>
            <div class="sub-kv"><div class="sub-k">${ex.extraK}</div><div class="sub-v num">${ex.extraV}</div></div>
            <div class="sub-kv api-est-only" style="grid-column:span 2;display:flex;justify-content:space-between;align-items:center;"><span class="sub-k">API 정가 환산 참고치</span><span class="sub-v num" style="color:var(--gold)">~${fmtUsd(p.api_usd_est)} <span style="font-size:11px;color:var(--text-2);font-weight:600">(${fmtKrwApprox(p.api_usd_est)})</span></span></div>
          </div>
          <div class="sub-footnote">${ex.note}</div>
        </div>
      `;
    }).join("");

    const evo = DATA.distributions.monthly_model_evolution.filter(e => state.mode === "full_2026" || !DATA.meta.cc_archive_available || e.ym >= "2026-04");
    document.getElementById("model-evo-wrap").innerHTML = evo.map((e) => {
      const lead = e.top_models[0];
      return `
        <div class="evo-row">
          <span class="num" style="font-size:12px;font-weight:800;color:var(--text-2)">${e.ym.slice(5)}월</span>
          <div class="evo-bar">${e.top_models.map(tm => `<div class="evo-seg" style="width:${tm.pct}%;background:${modelColor(tm.model)}" title="${tm.model}: ${fmtTok(tm.tokens)} (${Number(tm.pct).toFixed(1)}%)">${tm.pct >= 11 ? shortModel(tm.model) + " " + Math.round(tm.pct) + "%" : ""}</div>`).join("")}</div>
          <span class="num" style="font-size:12px;font-weight:800;color:#fff;text-align:right">${fmtTok(e.total)}</span>
          <span class="mono" style="font-size:11px;color:var(--text-2);text-align:right;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">1위 ${shortModel(lead.model)} (${Number(lead.pct).toFixed(1)}%)</span>
        </div>
      `;
    }).join("");
  }

  /* 6. HIGHLIGHTS + HEATMAPS + CIRCADIAN */
  function renderHighlightsAndHeatmaps(daily) {
    const sum = DATA.summaries[state.mode], hl = DATA.highlights;
    const bt = sum.busiest_day_tokens, bc = sum.busiest_day_calls, conc = hl.concurrency_top5[0] || { bucket_kst: "-", concurrent_sessions: 0, agy_sess: 0, codex_sess: 0 };
    const mostCallsSess = hl.session_records.find(r => r.kind === "most_calls") || { start_date: "-", prov: "-", hours: 0, tokens: 0, calls: 0 };
    const longSess = hl.session_records.find(r => r.kind === "longest_active") || { start_date: "-", prov: "-", hours: 0, tokens: 0, calls: 0 };
    const pkSlot = hl.peak_slot_tokens;
    const peakCtx = Math.max(DATA.speed_and_reasoning.cc.peak_ctx||0, DATA.speed_and_reasoning.agy.peak_ctx||0, DATA.speed_and_reasoning.codex.peak_ctx||0);
    const peakOut = Math.max(DATA.speed_and_reasoning.cc.peak_out||0, DATA.speed_and_reasoning.agy.peak_out||0, DATA.speed_and_reasoning.codex.peak_out||0);
    const totalHours = Math.round(hl.active_hours_pg.total_hours + (state.mode === "full_2026" ? (hl.active_hours_pg.cc_archive_hours || 0) : 0));

    const concParts = [["CC", conc.cc_sess], ["AGY", conc.agy_sess], ["Codex", conc.codex_sess]].filter(([, n]) => n > 0).map(([k, n]) => `${k} ${n}`).join(" + ");
    const rows = [
      { bg: "linear-gradient(135deg,#f59f45,#e05353)", color: "#f59f45", k: "가장 바쁜 날 (토큰)", sub: `${bt.date} · ${fmtCount(bt.calls)} 호출`, val: fmtTok(bt.total), ico: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z"/></svg>` },
      { bg: "linear-gradient(135deg,#5a8dee,#705cf6)", color: "#7aaeff", k: "가장 바쁜 날 (호출)", sub: `${bc.date} · ${fmtTok(bc.total)} 토큰`, val: `${fmtCount(bc.calls)}회`, ico: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><rect x="3" y="4" width="18" height="18" rx="2"/><path d="M8 2v4M16 2v4M3 10h18"/></svg>` },
      { bg: "linear-gradient(135deg,#b56cf5,#7d4ce0)", color: "#c995ff", k: "최대 동시 실행 (5분 창)", sub: `${conc.bucket_kst}${concParts ? ` · ${concParts}` : ""}`, val: `에이전트 ${conc.concurrent_sessions}개`, ico: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><rect x="9" y="2" width="6" height="5" rx="1"/><rect x="2" y="17" width="6" height="5" rx="1"/><rect x="16" y="17" width="6" height="5" rx="1"/><path d="M12 7v5M5 17v-3a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v3"/></svg>` },
      { bg: "linear-gradient(135deg,#47c2f5,#3b7de8)", color: "#68d2ff", k: "가장 대화가 많았던 세션", sub: `${mostCallsSess.start_date} (${String(mostCallsSess.prov).toUpperCase()}) · ${mostCallsSess.hours}h · ${fmtTok(mostCallsSess.tokens)}`, val: `${fmtInt(mostCallsSess.calls)} 호출`, ico: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>` },
      { bg: "linear-gradient(135deg,#eb6aa8,#c9436d)", color: "#f585ba", k: "가장 길었던 집중 세션", sub: `${longSess.start_date} (${String(longSess.prov).toUpperCase()}) · ${fmtInt(longSess.calls)} 호출 · ${fmtTok(longSess.tokens)}`, val: `${longSess.hours}시간`, ico: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="12" cy="13" r="8"/><path d="M12 9v4l2.5 2.5"/><path d="M9 2h6"/></svg>` },
      { bg: "linear-gradient(135deg,#3fd18c,#1f9f7b)", color: "#5be6a2", k: "최대 단일 컨텍스트 / 출력", sub: "단일 호출 실측 피크", val: `${fmtTok(peakCtx)} / ${fmtTok(peakOut)}`, ico: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/><polyline points="16 7 22 7 22 13"/></svg>` },
      { bg: "linear-gradient(135deg,#f5c442,#e88d2c)", color: "#f9cf58", k: "가장 활발한 시간대", sub: `${DOW_KO[pkSlot.dow]}요일 · ${fmtTok(pkSlot.tokens)} (${fmtCount(pkSlot.calls)} 호출)`, val: `${DOW_EN[pkSlot.dow]} ${String(pkSlot.hour).padStart(2, "0")}:00`, ico: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2"/></svg>` },
      { bg: "linear-gradient(135deg,#ff6b6b,#f0883e)", color: "#ff8c75", k: "최장 연속 스트릭 · 총 가동", sub: `${sum.streaks.longest_start} ~ ${sum.streaks.longest_end} · 추정 ~${fmtInt(totalHours)}h`, val: `${sum.streaks.longest_days}일 연속`, ico: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M12 2c.5 3.5-2 5.5-2 8a4 4 0 0 0 8 0c0-3-2-5-2-8 2.5 2 5 5.2 5 9a9 9 0 1 1-18 0c0-3.5 2-6.5 4.5-8.5z"/></svg>` },
    ];
    document.getElementById("highlights-list").innerHTML = rows.map(r => `<div class="hl-row"><div class="hl-left"><div class="hl-ico" style="background:${r.bg}">${r.ico}</div><div style="min-width:0"><div class="hl-k">${r.k}</div><div class="hl-sub num">${r.sub}</div></div></div><div class="hl-val num" style="color:${r.color}">${r.val}</div></div>`).join("");

    const activeVals = daily.map(d => d.sel.total).filter(v => v > 0).sort((a, b) => a - b);
    const q25 = activeVals[Math.floor(activeVals.length * 0.25)] || 1, q50 = activeVals[Math.floor(activeVals.length * 0.55)] || 1, q80 = activeVals[Math.floor(activeVals.length * 0.82)] || 1;
    document.getElementById("cal-summary-badge").textContent = `${activeVals.length} / ${daily.length}일 활성 (${(activeVals.length * 100 / daily.length).toFixed(1)}%)`;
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

  /* 7. CONTEXT + CACHE + SESSION PARETO + HUMAN SCALE */
  function renderContextSessionsScale() {
    const dist = DATA.distributions;
    const ctx = dist.context_depth, ctxTot = ctx.reduce((a, b) => a + b.calls, 0) || 1, ctx200 = ctx.filter(b => b.ord >= 5).reduce((a, b) => a + b.calls, 0), maxCtx = Math.max(...ctx.map(b => b.calls), 1);
    document.getElementById("ctx-200k-badge").textContent = `200K+ ${(ctx200*100/ctxTot).toFixed(1)}% (${fmtCount(ctx200)})`;
    document.getElementById("ctx-hist-wrap").innerHTML = ctx.map(b => `<div class="h-row"><span class="h-lbl mono">${b.label}</span><div class="h-track"><div style="width:${(b.cc*100/maxCtx).toFixed(1)}%;background:var(--cc)"></div><div style="width:${(b.agy*100/maxCtx).toFixed(1)}%;background:var(--agy)"></div><div style="width:${(b.codex*100/maxCtx).toFixed(1)}%;background:var(--codex)"></div></div><span class="h-val num">${fmtInt(b.calls)}</span><span class="h-pct num">${(b.calls*100/ctxTot).toFixed(1)}%</span></div>`).join("") + `<div style="margin-top:8px;font-size:11px;color:var(--text-3)" class="num">500K+ 초장문 호출 <strong style="color:#fff">${fmtInt(ctx.filter(b=>b.ord>=7).reduce((a,b)=>a+b.calls,0))}회</strong> · 750K~1M <strong style="color:var(--gold)">${fmtInt(ctx.find(b=>b.ord===8)?.calls||0)}회</strong></div>`;

    const ch = dist.cache_efficiency, chTot = ch.reduce((a, b) => a + b.calls, 0) || 1, ch95 = ch.filter(b => b.ord >= 5).reduce((a, b) => a + b.calls, 0), maxCh = Math.max(...ch.map(b => b.calls), 1);
    const chCols = ["#f46868", "#f0883e", "#f5b942", "#56c4f5", "#4cd48c", "#9ce04b"];
    document.getElementById("cache-95-badge").textContent = `95%+ ${(ch95*100/chTot).toFixed(1)}%`;
    document.getElementById("cache-hist-wrap").innerHTML = ch.map((b, i) => `<div class="h-row"><span class="h-lbl mono">${b.label}</span><div class="h-track"><div style="width:${b.calls > 0 ? Math.max(2, b.calls*100/maxCh).toFixed(1) : 0}%;background:${chCols[i]}"></div></div><span class="h-val num">${fmtInt(b.calls)}</span><span class="h-pct num">${(b.calls*100/chTot).toFixed(1)}%</span></div>`).join("") + `<div style="margin-top:8px;font-size:11px;color:var(--text-3)" class="num">전체 호출의 <strong style="color:var(--lime)">${((ch.find(b=>b.ord===6)?.calls||0)*100/chTot).toFixed(1)}%</strong>가 99% 이상 초고효율 캐시 적중</div>`;

    const sd = dist.session_depth, sTot = sd.reduce((a, b) => a + b.sessions, 0) || 1, cTot = sd.reduce((a, b) => a + b.total_calls, 0) || 1;
    const deepCalls = sd.filter(b => b.ord >= 5).reduce((a, b) => a + b.total_calls, 0), deepSess = sd.filter(b => b.ord >= 5).reduce((a, b) => a + b.sessions, 0), maxCallB = Math.max(...sd.map(b => b.total_calls), 1);
    document.getElementById("pareto-badge").textContent = `상위 ${(deepSess*100/sTot).toFixed(1)}% → ${(deepCalls*100/cTot).toFixed(1)}% 호출`;
    document.getElementById("session-hist-wrap").innerHTML = sd.map(b => `<div class="h-row"><span class="h-lbl mono">${b.label}회</span><div class="h-track"><div style="width:${b.total_calls > 0 ? Math.max(2, b.total_calls*100/maxCallB).toFixed(1) : 0}%;background:linear-gradient(90deg,#8b7cf6,#eb6aa8)"></div></div><span class="h-val num">${fmtInt(b.sessions)}세션</span><span class="h-pct num">${(b.total_calls*100/cTot).toFixed(0)}%</span></div>`).join("") + `<div style="margin-top:8px;font-size:11px;color:var(--text-3)" class="num">우측 %는 전체 호출 점유율 · 500+ 메가세션 <strong style="color:#fff">${fmtInt(sd.find(b=>b.ord===6)?.sessions||0)}개</strong>가 ${((sd.find(b=>b.ord===6)?.total_calls||0)*100/cTot).toFixed(1)}% 차지</div>`;

    const tot = DATA.summaries[state.mode].totals, ccSp = DATA.speed_and_reasoning.cc, agySp = DATA.speed_and_reasoning.agy, cdxSp = DATA.speed_and_reasoning.codex;
    const booksOut = Math.round(tot.output / 100000), booksTotal = Math.round(tot.total / 100000);
    const manuscriptPages = Math.round((agySp.thinking_chars || 0) / 200);
    const ccThinkPct = ccSp.total_turns ? (ccSp.thinking_turns * 100 / ccSp.total_turns).toFixed(1) : null;
    const thinkBig = ccThinkPct !== null
      ? `${ccThinkPct}% <span style="font-size:14px;color:var(--text-2)">CC 사고 발동</span>`
      : (agySp.thinking_chars > 0 ? `${(agySp.thinking_chars/1e6).toFixed(1)}M자 <span style="font-size:14px;color:var(--text-2)">AGY 사고</span>`
        : `${fmtTok(cdxSp.reasoning_tokens || 0)} <span style="font-size:14px;color:var(--text-2)">추론 토큰</span>`);
    const thinkSubParts = [];
    if (ccSp.thinking_turns > 0) thinkSubParts.push(`CC ${fmtCount(ccSp.thinking_turns)}턴 사고`);
    if (agySp.thinking_chars > 0) thinkSubParts.push(`AGY 사고 텍스트 ${(agySp.thinking_chars/1e6).toFixed(1)}M자 (원고지 ${(manuscriptPages/10000).toFixed(1)}만&nbsp;매)`);
    if (!thinkSubParts.length && cdxSp.reasoning_tokens > 0) thinkSubParts.push(`Codex 추론 출력 비중 ${cdxSp.reasoning_pct_of_out}%`);
    const reqGb = ccSp.req_gib ? Math.round(ccSp.req_gib * 1.073741824) : 0;

    document.getElementById("human-scale-cards").innerHTML = `
      <div class="scale-card"><div class="scale-eyebrow" style="color:var(--sky)">${ccSp.req_gib ? "JSON API 업로드 트래픽" : "누적 처리 텍스트 환산"}</div><div class="scale-big num">${ccSp.req_gib ? `${ccSp.req_gib} GiB` : `~${(tot.total*4/1073741824).toFixed(0)} GiB`}</div><div class="scale-desc num">${ccSp.req_gib ? `CC 프록시 순수 요청 JSON만 약 ${fmtInt(reqGb)} GB 전송 (응답 ${ccSp.resp_gib} GiB)` : "토큰당 약 4바이트 기준 순수 텍스트 환산 크기"}</div></div>
      <div class="scale-card"><div class="scale-eyebrow" style="color:var(--gold)">${ccSp.total_wait_hours ? "누적 AI 응답 대기 시간" : "추정 총 가동 시간"}</div><div class="scale-big num">${ccSp.total_wait_hours ? `${fmtInt(ccSp.total_wait_hours)}h <span style="font-size:14px;color:var(--text-2)">(${(ccSp.total_wait_hours/24).toFixed(1)}일)</span>` : `~${fmtInt(DATA.highlights.active_hours_pg.total_hours)}h`}</div><div class="scale-desc num">${ccSp.total_wait_hours ? `60초+ 장고 호출 ${fmtInt(ccSp.calls_over_60s)}회 · 단일 최장 ${(ccSp.max_latency_s/60).toFixed(1)}분` : "5분 활성 버킷 기준 실측 작업 시간"}</div></div>
      <div class="scale-card"><div class="scale-eyebrow" style="color:var(--pink)">도서 환산 스케일 (10만 tok/권)</div><div class="scale-big num">출력 ~${fmtInt(booksOut)}권</div><div class="scale-desc num">생성 출력만 장편소설 ${fmtInt(booksOut)}권 · 처리 총량 약 ${booksTotal >= 10000 ? `${(booksTotal/10000).toFixed(0)}만` : fmtInt(booksTotal)} 권</div></div>
      <div class="scale-card"><div class="scale-eyebrow" style="color:var(--mint)">Extended Thinking · 사고량</div><div class="scale-big num">${thinkBig}</div><div class="scale-desc num">${thinkSubParts.join(" · ") || "추론·사고 턴 로그 미포함"}</div></div>
    `;
  }

  /* 8. SPEED & RELIABILITY & VERSIONS (Graceful Degradation!) */
  function renderSpeedReliabilityVersions() {
    const sec = document.getElementById("capture-speed-reliability");
    const sr = DATA.speed_and_reasoning;
    if (!sr.model_speed_rank || sr.model_speed_rank.length === 0) {
      sec.classList.add("hidden");
      return;
    }
    sec.classList.remove("hidden");
    const rank = sr.model_speed_rank, maxP90 = Math.max(...rank.map(r => r.p90_tps || r.med_tps), 1);
    document.getElementById("speed-rank-wrap").innerHTML = rank.map(m => {
      const col = m.provider === "agy" ? "#58a6ff" : (m.model.includes("haiku") ? "#4cd48c" : (m.model.includes("fable") ? "#eb6aa8" : "#f0883e"));
      return `<div class="spd-row"><div class="mono" style="font-weight:800;color:#fff;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${m.model.replace("claude-", "")}</div><div class="spd-track"><div class="spd-p90" style="width:${Math.max(3,(m.p90_tps||m.med_tps)*100/maxP90).toFixed(1)}%;background:${col}"></div><div class="spd-med" style="width:${Math.max(3,m.med_tps*100/maxP90).toFixed(1)}%;background:${col}"></div></div><span class="num" style="font-weight:900;color:#fff;text-align:right">${Number(m.med_tps).toFixed(1)} <span style="font-size:10px;color:var(--text-3)">med</span></span><span class="num" style="font-weight:700;color:var(--text-2);text-align:right">${Number(m.p90_tps).toFixed(1)} <span style="font-size:10px;color:var(--text-3)">p90</span></span></div>`;
    }).join("") + `<div style="margin-top:8px;font-size:11px;color:var(--text-3)">진한 막대 = 중앙값(Median), 연한 막대 = 상위 10%(P90) tok/s · 표본 200회+ 모델 실측</div>`;

    const lat = sr.latency_buckets || [], latTot = lat.reduce((a, b) => a + b.calls, 0) || 1, maxLat = Math.max(...lat.map(b => b.calls), 1);
    const http = sr.http_status_dist || [], httpTot = http.reduce((a, b) => a + b.calls, 0) || 1, ok200 = http.find(x => x.status_code === 200)?.calls || 0;
    document.getElementById("http-ok-badge").textContent = `200 OK ${(ok200*100/httpTot).toFixed(2)}%`;
    const errChips = http.filter(x => x.status_code !== 200).slice(0, 7).map(x => `<span class="ver-chip num" style="${x.status_code===429||x.status_code===529?"border-color:rgba(244,104,104,0.4);color:#f69393":""}">${x.status_code}: ${fmtInt(x.calls)}</span>`).join("");
    document.getElementById("latency-http-wrap").innerHTML = lat.map((b, i) => `<div class="h-row" style="grid-template-columns:62px 1fr 72px 44px;padding:4px 0;"><span class="h-lbl mono">${b.label}</span><div class="h-track"><div style="width:${Math.max(2, b.calls*100/maxLat).toFixed(1)}%;background:${i>=4?"#f0883e":"#56c4f5"}"></div></div><span class="h-val num">${fmtInt(b.calls)}</span><span class="h-pct num">${(b.calls*100/latTot).toFixed(1)}%</span></div>`).join("") + `<div style="margin-top:8px;padding-top:8px;border-top:1px solid var(--border);font-size:11px;color:var(--text-2);font-weight:700">HTTP 비정상 응답 (${fmtInt(httpTot - ok200)}건 / ${((httpTot-ok200)*100/httpTot).toFixed(2)}%)</div><div class="ver-strip">${errChips}</div>`;

    const vers = DATA.distributions.cc_versions || [];
    document.getElementById("ver-count-badge").textContent = vers.length ? `총 ${vers.length}개 버전 (${vers[0].cc_version} → ${vers.at(-1).cc_version})` : "미수집";
    const majorVers = vers.filter(v => v.n >= 3000 || v === vers[0] || v === vers.at(-1));
    document.getElementById("versions-wrap").innerHTML = vers.length
      ? `<div style="font-size:12px;color:var(--text-2);margin-bottom:6px">2월 <code class="mono" style="color:#fff">v${vers[0].cc_version}</code> → 12월 <code class="mono" style="color:var(--gold)">v${vers.at(-1).cc_version}</code> 총 <strong style="color:#fff">${vers.length}회</strong> 업그레이드</div><div class="ver-strip">${majorVers.map(v => `<span class="ver-chip ${v.n>=20000?"major":""} mono">v${v.cc_version} <span style="opacity:0.7">(${v.first_d.slice(5)} · ${fmtCount(v.n)})</span></span>`).join("")}</div>`
      : `<div style="font-size:12px;color:var(--text-3)">CLI 버전 기록 없음</div>`;
  }

  /* 9. TOP TOOLS + 5-PILLAR TOOL DNA + TOP MODELS */
  function renderToolsAndModels() {
    const tools = DATA.tools, agySp = DATA.speed_and_reasoning.agy;
    document.getElementById("tools-total-badge").textContent = `총 ${fmtCount(tools.total_tool_calls)} 호출`;
    const burstEl = document.getElementById("tools-burst-badge");
    if (agySp.max_tool_burst) { burstEl.textContent = `최대 ${agySp.max_tool_burst}병렬/턴`; burstEl.classList.remove("hidden"); }
    else { burstEl.classList.add("hidden"); }

    // 5-Pillar Tool DNA
    const dna = DATA.distributions.tool_dna || [];
    const dnaTot = dna.reduce((a, b) => a + b.calls, 0) || 1;
    document.getElementById("tool-dna-wrap").innerHTML = dna.length ? `
      <div class="dna-bar">${dna.map(d => `<div style="width:${(d.calls*100/dnaTot).toFixed(1)}%;background:${d.color}" title="${d.label}: ${fmtCount(d.calls)}"></div>`).join("")}</div>
      <div class="dna-legs num">${dna.map(d => `<span class="leg-item"><span class="leg-dot" style="background:${d.color}"></span>${d.label} <strong style="color:#fff">${(d.calls*100/dnaTot).toFixed(1)}%</strong></span>`).join("")}</div>
    ` : "";

    const icoColors = ["#e0863a", "#5298f2", "#8b7cf6", "#3bc487", "#e3639d", "#50b8e6", "#d99b32", "#7588a8", "#9ce04b", "#f07654", "#6e8cf5", "#43bfa5"];
    const icoGlyph = (label) => {
      const s = 'width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"';
      if (label.includes("터미널") || ["Bash", "run_command", "exec", "shell"].includes(label)) return `<svg ${s}><polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/></svg>`;
      if (label.includes("읽기") || ["Read", "read_file"].includes(label)) return `<svg ${s}><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="8" y1="13" x2="16" y2="13"/><line x1="8" y1="17" x2="13" y2="17"/></svg>`;
      if (label.includes("수정") || ["Edit", "edit_file"].includes(label)) return `<svg ${s}><path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4z"/></svg>`;
      if (label.includes("쓰기") || ["Write", "write_file"].includes(label)) return `<svg ${s}><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><line x1="12" y1="11" x2="12" y2="17"/><line x1="9" y1="14" x2="15" y2="14"/></svg>`;
      if (label.includes("웹") || ["WebSearch", "WebFetch", "search_web"].includes(label)) return `<svg ${s}><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>`;
      if (label.includes("검색") || ["Grep", "Glob"].includes(label)) return `<svg ${s}><circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>`;
      if (label.includes("에이전트") || label.includes("위임") || label.includes("subagent") || label === "Agent") return `<svg ${s}><rect x="9" y="2" width="6" height="5" rx="1"/><rect x="2" y="17" width="6" height="5" rx="1"/><rect x="16" y="17" width="6" height="5" rx="1"/><path d="M12 7v5M5 17v-3a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v3"/></svg>`;
      if (label.includes("작업") || label.includes("체크")) return `<svg ${s}><polyline points="9 11 12 14 22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/></svg>`;
      return `<svg ${s}><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09"/></svg>`;
    };

    if (state.toolsMode === "canonical") {
      const list = tools.canonical_top.slice(0, 12), maxC = Math.max(...list.map(t => t.calls), 1);
      document.getElementById("tools-list").innerHTML = list.map((t, i) => {
        const bg = icoColors[i % icoColors.length], parts = [];
        if (t.cc_calls) parts.push(`CC ${fmtCount(t.cc_calls)}`);
        if (t.agy_calls) parts.push(`AGY ${fmtCount(t.agy_calls)}`);
        if (t.codex_calls) parts.push(`Codex ${fmtCount(t.codex_calls)}`);
        return `<div class="tool-row"><span class="tool-rank num">${i + 1}</span><span class="tool-ico" style="background:${bg}">${icoGlyph(t.label)}</span><div class="tool-name-wrap"><div class="tool-name">${t.label}</div><div class="tool-meta num">${parts.join(" · ")}</div></div><div class="bar-track"><div class="bar-fill" style="width:${Math.max(2.2, t.calls*100/maxC).toFixed(1)}%;background:linear-gradient(90deg,${bg},#f5b942)"></div></div><span class="tool-calls num">${fmtCount(t.calls)}</span>${t.err_pct !== null ? `<span class="tool-err num">× ${t.err_pct.toFixed(1)}%</span>` : `<span class="tool-err ok num">—</span>`}</div>`;
      }).join("");
    } else {
      const list = tools.raw_top.filter(t => state.provider === "all" || t.provider === state.provider).slice(0, 14), maxC = Math.max(...list.map(t => t.calls), 1);
      document.getElementById("tools-list").innerHTML = list.map((t, i) => {
        const pcol = PROV_META[t.provider]?.color || "#f0883e";
        return `<div class="tool-row"><span class="tool-rank num">${i + 1}</span><span class="tool-ico" style="background:${pcol}">${icoGlyph(t.tool)}</span><div class="tool-name-wrap"><div class="tool-name mono">${t.tool}</div><div class="tool-meta">${PROV_META[t.provider]?.name || t.provider}</div></div><div class="bar-track"><div class="bar-fill" style="width:${Math.max(2.2, t.calls*100/maxC).toFixed(1)}%;background:${pcol}"></div></div><span class="tool-calls num">${fmtCount(t.calls)}</span>${t.err_pct !== null ? `<span class="tool-err num">× ${t.err_pct.toFixed(1)}%</span>` : `<span class="tool-err ok num">—</span>`}</div>`;
      }).join("");
    }

    const includeArch = state.mode === "full_2026";
    const models = DATA.models.filter(m => state.provider === "all" || m.provider === state.provider).map(m => {
      const calls = m.calls + (includeArch ? m.archive_calls : 0);
      const uIn = m.uncached_in + (includeArch ? m.archive_uncached_in : 0), cw = m.cache_write + (includeArch ? m.archive_cache_write : 0), cr = m.cache_read + (includeArch ? m.archive_cache_read : 0), out = m.output + (includeArch ? m.archive_output : 0);
      const tot = uIn + cw + cr + out, totIn = uIn + cw + cr;
      return { ...m, calls, tot, cacheHit: totIn > 0 ? (cr * 100 / totIn) : 0, firstD: (includeArch && m.first_date_with_archive) ? m.first_date_with_archive : m.first_date };
    }).filter(m => m.tot > 0 && m.model !== "(unknown)").sort((a, b) => b.tot - a.tot);

    document.getElementById("models-count-badge").textContent = `${models.length}개 모델 운용`;
    const topModels = models.slice(0, 14), maxMT = Math.max(...topModels.map(m => m.tot), 1);
    document.getElementById("models-list").innerHTML = topModels.map(m => `<div class="model-row"><span class="prov-tag ${m.provider}">${PROV_META[m.provider]?.short || m.provider}</span><div style="min-width:0"><div class="model-name mono">${m.model}</div><div class="model-sub num">${m.firstD.slice(5)}~${m.last_date.slice(5)} · ${fmtCount(m.calls)} 호출</div></div><div class="bar-track"><div class="bar-fill" style="width:${Math.max(2.2, m.tot*100/maxMT).toFixed(1)}%;background:${PROV_META[m.provider]?.color || "#8b7cf6"}"></div></div><span class="model-tok num">${fmtTok(m.tot)}</span><span class="model-cache num">${m.cacheHit.toFixed(0)}%</span></div>`).join("");
  }

  /* 10. HARNESS TELEMETRY + QUOTA + ROI SIMULATOR (Graceful Degradation!) */
  function renderTelemetry() {
    const ht = DATA.harness_telemetry;
    const telCardsEl = document.getElementById("tel-cards");
    const quotaPanelEl = document.getElementById("quota-panel");
    const bottomGridEl = document.getElementById("tel-bottom-grid");

    const telTitleEl = document.getElementById("tel-sec-title");
    const telBadgeEl = document.getElementById("tel-sec-badge");
    if (!ht) {
      if (telTitleEl) telTitleEl.textContent = "API 종량제 환산 & 구독제 ROI 분석";
      if (telBadgeEl) telBadgeEl.textContent = "Subscription Value Simulator";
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
    const agySub = DATA.highlights.subagents.find(s => s.provider === "antigravity-cli") || { total_sessions: 0, subagent_sessions: 0 };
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
    const sum = DATA.summaries[state.mode], totalUsd = sum.totals.api_usd_est;
    const totalSpend = Math.max(1, (Number(state.subSpend.cc)||0) + (Number(state.subSpend.agy)||0) + (Number(state.subSpend.codex)||0));
    const roiMult = (totalUsd / totalSpend).toFixed(1), tokPerDollar = fmtTok(sum.totals.total / totalSpend);
    const rows = [
      { k: "Claude Code", usd: sum.providers.cc.api_usd_est, c: "#f0883e" },
      { k: "Antigravity", usd: sum.providers.agy.api_usd_est, c: "#58a6ff" },
      { k: "Codex CLI",   usd: sum.providers.codex.api_usd_est, c: "#4cd48c" },
    ];
    document.getElementById("api-est-body").innerHTML = `
      <div style="display:flex;align-items:baseline;justify-content:space-between;margin-bottom:10px;gap:10px;flex-wrap:wrap;">
        <div><div style="font-size:28px;font-weight:900;color:var(--gold);line-height:1" class="num">~${fmtUsd(totalUsd)}</div><div style="font-size:11.5px;color:var(--text-2);margin-top:3px;font-weight:600" class="num">${fmtKrwApprox(totalUsd)} 상당 (API 정가 참고 추정)</div></div>
        <div style="text-align:right"><div style="font-size:20px;font-weight:900;color:var(--mint);line-height:1" class="num">${roiMult}× 가치</div><div style="font-size:11px;color:var(--text-2);margin-top:2px" class="num">예시 지출 ${fmtUsd(totalSpend)} · $1당 ${tokPerDollar}</div></div>
      </div>
      ${rows.map(r => `<div class="api-row"><span style="font-size:12px;font-weight:800;color:#fff">${r.k}</span><div class="bar-track"><div class="bar-fill" style="width:${(totalUsd>0?r.usd*100/totalUsd:0).toFixed(1)}%;background:${r.c}"></div></div><span class="num" style="font-size:13px;font-weight:800;color:#fff;text-align:right">${fmtUsd(r.usd)}</span><span class="num" style="font-size:11.5px;font-weight:700;color:var(--text-2);text-align:right">${(totalUsd>0?r.usd*100/totalUsd:0).toFixed(1)}%</span></div>`).join("")}
      <div class="roi-inputs no-screenshot">
        <div class="roi-inp-box"><label>CC 연간 구독료 ($)</label><input type="number" id="inp-cc" value="${state.subSpend.cc}" min="0" step="20"></div>
        <div class="roi-inp-box"><label>AGY 연간 구독료 ($)</label><input type="number" id="inp-agy" value="${state.subSpend.agy}" min="0" step="10"></div>
        <div class="roi-inp-box"><label>Codex 연간 구독료 ($)</label><input type="number" id="inp-codex" value="${state.subSpend.codex}" min="0" step="20"></div>
      </div>
      <div style="margin-top:8px;font-size:10.8px;color:var(--text-3);line-height:1.45">* 상단 배수(${roiMult}×)는 연간 합산 구독료 예시(${fmtUsd(totalSpend)}) 기준이며, 웹에서 실제 구독료를 입력해 즉시 조정할 수 있습니다.</div>
    `;
    ["cc", "agy", "codex"].forEach(k => { const el = document.getElementById("inp-" + k); if (el) el.addEventListener("change", ev => { state.subSpend[k] = Number(ev.target.value) || 0; renderRoiPanel(); }); });
  }

  function renderFooter() {
    const provRanges = [
      ["CC", DATA.meta.cc_pg_range],
      ["AGY", DATA.meta.agy_pg_range],
      ["Codex", DATA.meta.codex_pg_range ? `${DATA.meta.codex_pg_range}, 캐시 중복 분리 보정` : null],
    ].filter(([, r]) => r && r !== "- ~ -" && r !== "-").map(([k, r]) => `${k}(${r})`).join(" · ");
    document.getElementById("footer-notes").innerHTML = `
      <div><strong style="color:var(--text-2)">${DATA.meta.year} AI Wrapped</strong> · 생성 ${DATA.meta.generated_at_kst}${provRanges ? ` · ${provRanges}` : ""}</div>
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
  }

  document.querySelectorAll("[data-mode]").forEach(btn => btn.addEventListener("click", () => { state.mode = btn.dataset.mode; document.querySelectorAll("[data-mode]").forEach(b => b.classList.toggle("active", b === btn)); renderAll(); }));
  document.querySelectorAll("[data-prov]").forEach(btn => btn.addEventListener("click", () => { state.provider = btn.dataset.prov; document.querySelectorAll("[data-prov]").forEach(b => b.classList.toggle("active", b === btn)); renderAll(); }));
  document.querySelectorAll("[data-span]").forEach(btn => btn.addEventListener("click", () => { state.trendSpan = btn.dataset.span; document.querySelectorAll("[data-span]").forEach(b => b.classList.toggle("active", b === btn)); renderTrend(getFilteredDaily()); }));
  document.querySelectorAll("[data-metric]").forEach(btn => btn.addEventListener("click", () => { state.trendMetric = btn.dataset.metric; document.querySelectorAll("[data-metric]").forEach(b => b.classList.toggle("active", b === btn)); renderTrend(getFilteredDaily()); }));
  document.querySelectorAll("[data-tmode]").forEach(btn => btn.addEventListener("click", () => { state.toolsMode = btn.dataset.tmode; document.querySelectorAll("[data-tmode]").forEach(b => b.classList.toggle("active", b === btn)); renderToolsAndModels(); }));
  document.getElementById("btn-api-est").addEventListener("click", (e) => { state.showApiEst = !state.showApiEst; e.currentTarget.classList.toggle("active", state.showApiEst); e.currentTarget.textContent = state.showApiEst ? "API 환산 참고치 ON" : "API 환산 참고치 OFF"; renderAll(); });
  document.getElementById("btn-ss-mode").addEventListener("click", () => { state.screenshotMode = true; renderAll(); });

  window.DASH_API = {
    setMode(m) { state.mode = m; renderAll(); },
    setProvider(p) { state.provider = p; renderAll(); },
    setTrendSpan(s) { state.trendSpan = s; renderAll(); },
    setTrendMetric(m) { state.trendMetric = m; renderAll(); },
    setToolsMode(m) { state.toolsMode = m; renderAll(); },
    setShowApiEst(v) { state.showApiEst = !!v; renderAll(); },
    setScreenshotMode(v) { state.screenshotMode = !!v; renderAll(); },
  };

  renderAll();
})();
</script>
</body>
</html>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Build self-contained 2026 AI Wrapped dashboard HTML.")
    parser.add_argument("--input", type=Path, default=DEFAULT_DATA, help="Path to stats JSON")
    parser.add_argument("--out", type=Path, default=DEFAULT_HTML, help="Path to output HTML")
    args = parser.parse_args()
    if not args.input.is_file():
        raise FileNotFoundError(f"Stats JSON not found: {args.input}")
    safe_json = args.input.read_text(encoding="utf-8").replace("</", "<\\/")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(HTML_TEMPLATE.replace("__STATS_JSON__", safe_json), encoding="utf-8")
    print(f"Built v3 Ultimate Edition -> {args.out} ({args.out.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
