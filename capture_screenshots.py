#!/usr/bin/env python3
"""Render 2026 AI Wrapped dashboard.html with Playwright Chromium (2x/3x Retina) into shareable PNGs.

Supports:
  - Full section batch capture (default, backward compatible)
  - Card-level custom board capture (--cards, --preset community/community2/mobile/wide)
  - Auto/manual card ordering, 1-col / 2-col smart layout, merged board (--merge),
    per-card export, and height-bounded auto-split (--split-height) for community posts.
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None  # type: ignore[assignment]

BASE_DIR = Path(__file__).resolve().parent
HTML_PATH = BASE_DIR / "dashboard.html"
OUT_DIR = BASE_DIR / "screenshots"

SECTIONS = [
    ("poster", "00_summary_poster.png", "#capture-poster"),
    ("overview", "01_overview_3axis.png", "#capture-overview"),
    ("quarters", "02_quarters_and_months.png", "#capture-quarters-months"),
    ("growth", "03_growth_velocity_top10.png", "#capture-growth-velocity"),
    ("radar", "04_radar_archetype_swarm.png", "#capture-radar-archetype"),
    ("subscriptions", "05_subscriptions_and_model_evo.png", "#capture-subscriptions"),
    ("highlights", "06_highlights_and_heatmaps.png", "#capture-highlights"),
    ("context", "07_context_sessions_scale.png", "#capture-context-sessions"),
    ("speed", "08_speed_reliability_versions.png", "#capture-speed-reliability"),
    ("tools", "09_tools_dna_and_models.png", "#capture-tools-models"),
    ("telemetry", "10_harness_quota_roi.png", "#capture-telemetry"),
]

PRESETS = {
    "community":  {"width": 900,  "cols": 1, "gap": 16, "pad": 20, "scale": 2},
    "community2": {"width": 1080, "cols": 2, "gap": 14, "pad": 18, "scale": 2},
    "mobile":     {"width": 740,  "cols": 1, "gap": 14, "pad": 16, "scale": 2},
    "wide":       {"width": 1360, "cols": 2, "gap": 16, "pad": 22, "scale": 2},
    "desktop":    {"width": 1480, "cols": 2, "gap": 16, "pad": 22, "scale": 2},
}

CARD_PRESETS = {
    "community": ["poster", "quarters", "models_rank", "tools_dna", "roi"],
    "core3":     ["poster", "monthly", "models_rank"],
    "homelab":   ["poster", "providers", "speed_rank", "models_rank", "roi"],
    "hardcore":  ["hero", "kpis", "top10", "cal_heatmap", "dow_heatmap", "tools_dna", "models_rank", "roi"],
}


def read_png_dims(path: Path) -> Tuple[int, int]:
    try:
        hdr = path.read_bytes()[:24]
        if len(hdr) >= 24 and hdr[:8] == b"\x89PNG\r\n\x1a\n" and hdr[12:16] == b"IHDR":
            w, h = struct.unpack(">II", hdr[16:24])
            return int(w), int(h)
    except OSError:
        pass
    return 0, 0


def parse_spans(raw: str) -> Dict[str, str]:
    out: Dict[str, str] = {}
    if not raw:
        return out
    for tok in raw.split(","):
        tok = tok.strip()
        if ":" not in tok:
            continue
        cid, sp = tok.split(":", 1)
        cid, sp = cid.strip(), sp.strip().lower()
        if cid and sp in ("auto", "full", "half"):
            out[cid] = sp
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Capture 2026 AI Wrapped dashboard screenshots via Playwright.")
    parser.add_argument("--html", type=Path, default=HTML_PATH, help="Path to dashboard HTML")
    parser.add_argument("--out-dir", type=Path, default=OUT_DIR, help="Directory for output PNGs")
    parser.add_argument("--preset", choices=tuple(PRESETS.keys()), default=None, help="Layout preset (e.g. community=900px 1-col 2x)")
    parser.add_argument("--width", type=int, default=None, help="Viewport / board width in CSS px (default 1480, or preset width)")
    parser.add_argument("--scale", type=int, default=None, help="Device scale factor (default 2)")
    parser.add_argument("--mode", choices=("full_2026", "pg_only"), default="full_2026")
    parser.add_argument("--provider", default="all", help="Provider filter (all or provider id e.g. cc, agy, codex, opencode, lmstudio)")
    parser.add_argument("--hide-api-est", action="store_true", help="Hide API USD reference estimates")
    parser.add_argument("--sections", default="", help="Comma-separated section keys to capture in section mode")
    parser.add_argument("--cards", default="", help="Comma-separated card IDs (or 'all' / 'preset:community') for Card Studio mode")
    parser.add_argument("--list-cards", action="store_true", help="List available card IDs in this dashboard HTML and exit")
    parser.add_argument("--cols", type=int, choices=(1, 2), default=None, help="Board columns in --cards mode (1 or 2)")
    parser.add_argument("--sort", choices=("auto", "manual"), default="auto", help="Card ordering in --cards mode")
    parser.add_argument("--spans", default="", help="Per-card span overrides in 2-col mode (e.g. roi:full,models_rank:half)")
    parser.add_argument("--gap", type=int, default=None, help="Card gap in px in --cards mode")
    parser.add_argument("--pad", type=int, default=None, help="Outer padding in px in --cards mode")
    parser.add_argument("--merge", action="store_true", help="Export selected --cards as a single merged board PNG")
    parser.add_argument("--split-count", type=int, default=0, help="Split merged board evenly into N height-balanced images (e.g. 2, 3, 4)")
    parser.add_argument("--split-height", type=int, default=0, help="Auto-split merged board into height-balanced parts targeting this CSS height (e.g. 2200)")
    parser.add_argument("--header-title", default="", help="Optional header banner title on merged/split board")
    parser.add_argument("--no-footer", action="store_true", help="Hide footer watermark on custom board")
    parser.add_argument("--prefix", default="custom", help="Filename prefix for --cards outputs (default: custom)")
    parser.add_argument("--json-summary", action="store_true", help="Print machine-readable JSON summary to stdout")
    args = parser.parse_args()

    def emit_log(msg: str) -> None:
        if not args.json_summary:
            print(msg)

    if sync_playwright is None:
        hint = "Playwright is not installed. Open dashboard.html in Chrome/Edge and click 'Card Studio' for zero-install 2x PNG export, or run: pip install playwright && playwright install chromium"
        if args.json_summary:
            print(json.dumps({"status": "playwright_missing", "error": hint, "files": []}, ensure_ascii=False, indent=2))
        else:
            print(f"[INFO] {hint}", file=sys.stderr)
        sys.exit(2)

    if not args.html.is_file():
        raise FileNotFoundError(f"Dashboard HTML not found: {args.html}")

    pconf = PRESETS[args.preset] if args.preset else {}
    width = args.width if args.width is not None else pconf.get("width", 1480)
    scale = args.scale if args.scale is not None else pconf.get("scale", 2)
    cols = args.cols if args.cols is not None else pconf.get("cols", 1 if args.cards else 2)
    gap = args.gap if args.gap is not None else pconf.get("gap", 16)
    pad = args.pad if args.pad is not None else pconf.get("pad", 20)

    url = args.html.resolve().as_uri()
    saved_files: List[Dict[str, Any]] = []

    def record_file(out_path: Path, note: str = "") -> None:
        sz = out_path.stat().st_size
        pw, ph = read_png_dims(out_path)
        saved_files.append({"path": str(out_path), "filename": out_path.name, "width": pw, "height": ph, "bytes": sz})
        extra = f" {note}" if note else ""
        emit_log(f"Saved {out_path} ({sz:,} bytes, {pw}x{ph}px){extra}")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": max(width + 40, 1024), "height": 960},
            device_scale_factor=scale,
        )
        page = context.new_page()
        page.goto(url, wait_until="networkidle")
        page.wait_for_timeout(450)

        page.evaluate(
            """([mode, provider, hideApi]) => {
                if (window.DASH_API) {
                    window.DASH_API.setMode(mode);
                    window.DASH_API.setProvider(provider);
                    window.DASH_API.setShowApiEst(!hideApi);
                    window.DASH_API.setScreenshotMode(true);
                }
            }""",
            [args.mode, args.provider, args.hide_api_est],
        )
        page.wait_for_timeout(300)

        if args.list_cards:
            cards = page.evaluate("() => window.DASH_API?.getAvailableCards ? window.DASH_API.getAvailableCards() : []")
            if args.json_summary:
                print(json.dumps({"status": "ok", "cards": cards}, ensure_ascii=False, indent=2))
            else:
                print(f"Available cards ({len(cards)}):")
                for c in cards:
                    print(f"  {c['id']:14s} [{c['naturalSpan']:4s}] {c['sec']} — {c['title']}")
            browser.close()
            return

        args.out_dir.mkdir(parents=True, exist_ok=True)

        if args.cards:
            avail_cards = page.evaluate("() => window.DASH_API?.getAvailableCards ? window.DASH_API.getAvailableCards() : []")
            avail_ids = [c["id"] for c in avail_cards]
            avail_set = set(avail_ids)
            raw_cards = args.cards.strip()
            if raw_cards == "all":
                selected_ids: List[str] = avail_ids
            elif raw_cards.startswith("preset:"):
                pkey = raw_cards.split(":", 1)[1].strip()
                selected_ids = [cid for cid in CARD_PRESETS.get(pkey, []) if cid in avail_set]
            else:
                selected_ids = [cid.strip() for cid in raw_cards.split(",") if cid.strip() in avail_set]
            if not selected_ids:
                raise SystemExit(f"No valid available cards matched: {args.cards}. Run with --list-cards to inspect.")

            spans = parse_spans(args.spans)
            if args.merge or args.split_height > 0 or args.split_count >= 2:
                meta = page.evaluate(
                    """(opts) => window.DASH_API.renderCustomBoard(opts)""",
                    {
                        "cards": selected_ids,
                        "width": width,
                        "cols": cols,
                        "sortMode": args.sort,
                        "gap": gap,
                        "pad": pad,
                        "splitCount": args.split_count,
                        "splitHeight": args.split_height,
                        "showHeader": bool(args.header_title),
                        "headerTitle": args.header_title,
                        "showFooter": not args.no_footer,
                        "spans": spans,
                    },
                )
                page.wait_for_timeout(250)
                parts = page.locator("#cli-board-stage .cli-board-part")
                n_parts = parts.count()
                for idx in range(n_parts):
                    suffix = f"_part{idx + 1:02d}" if n_parts > 1 else "_board"
                    out_path = args.out_dir / f"{args.prefix}{suffix}.png"
                    parts.nth(idx).screenshot(path=str(out_path))
                    record_file(out_path, f"[width={width}px @{scale}x]")
                emit_log(f"Board capture complete: {meta.get('cardCount', len(selected_ids))} cards across {n_parts} image(s).")
            else:
                for idx, cid in enumerate(selected_ids, 1):
                    page.evaluate(
                        """(opts) => window.DASH_API.renderCustomBoard(opts)""",
                        {
                            "cards": [cid],
                            "width": width,
                            "cols": 1,
                            "sortMode": "manual",
                            "gap": gap,
                            "pad": pad,
                            "splitHeight": 0,
                            "showHeader": False,
                            "showFooter": not args.no_footer,
                        },
                    )
                    page.wait_for_timeout(150)
                    out_path = args.out_dir / f"{args.prefix}_{idx:02d}_{cid}.png"
                    page.locator("#cli-board-stage .cli-board-part").first.screenshot(path=str(out_path))
                    record_file(out_path)
            browser.close()
            if args.json_summary:
                print(json.dumps({
                    "status": "ok",
                    "mode": "cards",
                    "preset": args.preset,
                    "width": width,
                    "cols": cols,
                    "scale": scale,
                    "split_height": args.split_height,
                    "cards": selected_ids,
                    "files": saved_files,
                }, ensure_ascii=False, indent=2))
            return

        # Standard section batch mode
        section_filter = {s.strip() for s in args.sections.split(",") if s.strip()} if args.sections else None
        if not section_filter:
            full_out = args.out_dir / "00_full_dashboard.png"
            page.screenshot(path=str(full_out), full_page=True)
            record_file(full_out)

        for key, fname, selector in SECTIONS:
            if section_filter and key not in section_filter:
                continue
            el = page.locator(selector)
            if el.count() == 0 or not el.is_visible():
                continue
            out_path = args.out_dir / fname
            el.screenshot(path=str(out_path))
            record_file(out_path)

        browser.close()
        if args.json_summary:
            print(json.dumps({
                "status": "ok",
                "mode": "sections",
                "width": width,
                "scale": scale,
                "files": saved_files,
            }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
