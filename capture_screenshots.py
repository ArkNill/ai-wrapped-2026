#!/usr/bin/env python3
"""Render v3 Ultimate Edition dashboard.html with Playwright Chromium (2x Retina) into shareable PNGs."""
from __future__ import annotations

import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent
HTML_PATH = BASE_DIR / "dashboard.html"
OUT_DIR = BASE_DIR / "screenshots"

SECTIONS = [
    ("00_summary_poster.png", "#capture-poster"),
    ("01_overview_3axis.png", "#capture-overview"),
    ("02_quarters_and_months.png", "#capture-quarters-months"),
    ("03_growth_velocity_top10.png", "#capture-growth-velocity"),
    ("04_radar_archetype_swarm.png", "#capture-radar-archetype"),
    ("05_subscriptions_and_model_evo.png", "#capture-subscriptions"),
    ("06_highlights_and_heatmaps.png", "#capture-highlights"),
    ("07_context_sessions_scale.png", "#capture-context-sessions"),
    ("08_speed_reliability_versions.png", "#capture-speed-reliability"),
    ("09_tools_dna_and_models.png", "#capture-tools-models"),
    ("10_harness_quota_roi.png", "#capture-telemetry"),
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Capture 2026 v3 dashboard screenshots via Playwright.")
    parser.add_argument("--html", type=Path, default=HTML_PATH, help="Path to dashboard HTML")
    parser.add_argument("--out-dir", type=Path, default=OUT_DIR, help="Directory for output PNGs")
    parser.add_argument("--width", type=int, default=1480, help="Viewport width in CSS px (default 1480)")
    parser.add_argument("--scale", type=int, default=2, help="Device scale factor (default 2)")
    parser.add_argument("--mode", choices=("full_2026", "pg_only"), default="full_2026")
    parser.add_argument("--provider", choices=("all", "cc", "agy", "codex"), default="all")
    parser.add_argument("--hide-api-est", action="store_true", help="Hide API USD reference estimates")
    args = parser.parse_args()

    if not args.html.is_file():
        raise FileNotFoundError(f"Dashboard HTML not found: {args.html}")

    args.out_dir.mkdir(parents=True, exist_ok=True)
    url = args.html.resolve().as_uri()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": args.width, "height": 960},
            device_scale_factor=args.scale,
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

        full_out = args.out_dir / "00_full_dashboard.png"
        page.screenshot(path=str(full_out), full_page=True)
        print(f"Saved {full_out} ({full_out.stat().st_size:,} bytes)")

        for fname, selector in SECTIONS:
            el = page.locator(selector)
            if el.count() == 0 or not el.is_visible():
                continue
            out_path = args.out_dir / fname
            el.screenshot(path=str(out_path))
            print(f"Saved {out_path} ({out_path.stat().st_size:,} bytes)")

        browser.close()


if __name__ == "__main__":
    main()
