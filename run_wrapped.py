#!/usr/bin/env python3
"""Zero-dependency One-Shot LLM-First Pipeline for AI Wrapped 2026.

Designed so any AI coding agent (or human) can run a complete, safe, privacy-audited
end-to-end 2026 AI Wrapped generation in at most 2 commands:

  1) Fast read-only environment discovery (<0.3s, writes nothing):
       python3 run_wrapped.py --discover --json

  2) Full one-shot pipeline (collect -> build HTML -> mandatory privacy_audit gate ->
     Playwright community-ready 2x split PNGs or zero-install Browser Card Studio fallback):
       python3 run_wrapped.py --json

Exit codes:
  0 = Success (status="ok" with PNGs, or status="ok_browser_studio" if Playwright absent)
  2 = Invalid arguments / missing explicit input
  3 = No usage data found (status="no_data")
  4 = Privacy audit FAILED (hard gate — stops before screenshots!)
  5 = Unexpected build/capture error
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import build_dashboard as bd  # noqa: E402
import collect_local as cl  # noqa: E402
import privacy_audit as pa  # noqa: E402


def fmt_tokens(n: float) -> str:
    if n >= 1e9:
        return f"{n / 1e9:.2f}B"
    if n >= 1e6:
        return f"{n / 1e6:.1f}M"
    if n >= 1e3:
        return f"{n / 1e3:.1f}K"
    return str(int(round(n)))


def _resolve_providers(payload: Dict[str, Any]) -> tuple[List[str], Dict[str, Dict[str, Any]]]:
    meta = payload.get("meta", {})
    provs = payload.get("summaries", {}).get("full_2026", {}).get("providers", {})
    porder = list(meta.get("provider_order") or [])
    if not porder:
        porder = [p for p in cl.LEGACY_PROVS if p in provs] + [p for p in provs if p not in cl.LEGACY_PROVS]
    pmeta = dict(cl.PROVIDER_CATALOG)
    pmeta.update(meta.get("provider_meta") or {})
    return porder, pmeta


def choose_auto_card_preset(payload: Dict[str, Any]) -> str:
    porder, pmeta = _resolve_providers(payload)
    provs = payload.get("summaries", {}).get("full_2026", {}).get("providers", {})
    active = [p for p in porder if provs.get(p, {}).get("total", 0) > 0]
    has_local = any(pmeta.get(p, {}).get("kind") in ("local", "agent") for p in active)
    sub_only = bool(active) and all(pmeta.get(p, {}).get("kind") == "subscription" for p in active)
    return "homelab" if (has_local and not sub_only) else "community"


def summarize_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    s = payload.get("summaries", {}).get("full_2026", {})
    t = s.get("totals", {})
    meta = payload.get("meta", {})
    porder, pmeta = _resolve_providers(payload)
    provs = s.get("providers", {})
    prov_summary = []
    for pk in porder:
        pd = provs.get(pk, {})
        if pd.get("total", 0) > 0:
            prov_summary.append({
                "id": pk,
                "name": pmeta.get(pk, {}).get("name", pk),
                "kind": pmeta.get(pk, {}).get("kind", "other"),
                "total_tokens": pd.get("total", 0),
                "total_human": fmt_tokens(pd.get("total", 0)),
                "share_pct": pd.get("share_pct", 0.0),
                "calls": pd.get("calls", 0),
                "actual_usd": pd.get("actual_usd", 0.0),
            })
    top_models = [
        {"model": m.get("model"), "provider": m.get("provider"), "total_human": fmt_tokens(m.get("total", 0)), "calls": m.get("calls", 0)}
        for m in payload.get("models", [])[:5]
    ]
    sr = payload.get("speed_and_reasoning", {}).get("overall", {})
    return {
        "year": meta.get("year"),
        "date_range": f"{meta.get('first_active_date', '-')} ~ {meta.get('last_active_date', '-')}",
        "total_tokens": t.get("total", 0),
        "total_tokens_human": fmt_tokens(t.get("total", 0)),
        "output_tokens": t.get("output", 0),
        "output_tokens_human": fmt_tokens(t.get("output", 0)),
        "calls": t.get("calls", 0),
        "active_days": t.get("active_days", 0),
        "longest_streak_days": s.get("streaks", {}).get("longest_days", 0),
        "cache_hit_pct": t.get("cache_hit_pct", 0.0),
        "actual_usd": t.get("actual_usd", 0.0),
        "api_usd_est": t.get("api_usd_est", 0.0),
        "median_tps": sr.get("med_tps"),
        "providers": prov_summary,
        "top_models": top_models,
        "archetype": payload.get("archetype", {}).get("title"),
    }


def run_capture_subprocess(
    html_path: Path,
    screenshots_dir: Path,
    mode: str,
    cards_arg: str,
    split_height: int,
    scale: int,
    hide_api_est: bool,
    prefix: str,
) -> Dict[str, Any]:
    cmd = [
        sys.executable,
        str(ROOT / "capture_screenshots.py"),
        "--html", str(html_path),
        "--out-dir", str(screenshots_dir),
        "--scale", str(scale),
        "--json-summary",
    ]
    if hide_api_est:
        cmd.append("--hide-api-est")

    if mode in ("community", "community2", "mobile", "wide"):
        cmd.extend(["--preset", mode, "--cards", cards_arg, "--prefix", prefix])
        if split_height > 0:
            cmd.extend(["--split-height", str(split_height)])
        else:
            cmd.append("--merge")
    elif mode == "sections":
        pass  # default section batch mode
    else:
        raise ValueError(f"Unsupported capture mode: {mode}")

    proc = subprocess.run(cmd, capture_output=True, text=True)
    raw = (proc.stdout or "").strip()
    parsed: Optional[Dict[str, Any]] = None
    if raw:
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            parsed = None

    if proc.returncode == 2 and parsed and parsed.get("status") == "playwright_missing":
        return {"status": "skipped_no_playwright", "reason": parsed.get("error"), "files": []}
    if proc.returncode != 0:
        err_msg = (proc.stderr or raw or f"exit code {proc.returncode}").strip()
        if "Executable doesn't exist" in err_msg or "playwright install" in err_msg.lower():
            return {
                "status": "skipped_no_chromium",
                "reason": "Playwright package is installed, but Chromium browser binary is missing. Run 'playwright install chromium' or use the built-in Card Export Studio in dashboard.html.",
                "files": [],
            }
        return {"status": "capture_error", "reason": err_msg[:600], "files": []}
    return parsed or {"status": "ok", "files": []}


def emit_result(result: Dict[str, Any], as_json: bool) -> None:
    if as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    status = result.get("status")
    print(f"[AI Wrapped 2026] status={status}")
    if result.get("summary"):
        sm = result["summary"]
        provs = ", ".join(f"{p['name']} {p['share_pct']}%" for p in sm.get("providers", []))
        print(f"  Tokens: {sm['total_tokens_human']} ({sm['calls']:,} calls, {sm['active_days']} active days, cache {sm['cache_hit_pct']}%)")
        if provs:
            print(f"  Providers: {provs}")
    if result.get("html_path"):
        print(f"  Dashboard HTML: {result['html_path']}")
    pa_info = result.get("privacy_audit")
    if pa_info:
        print(f"  Privacy Audit: {'PASS (0 findings)' if pa_info.get('passed') else 'FAIL (' + str(pa_info.get('total_findings')) + ' findings)'}")
    ss = result.get("screenshots")
    if ss:
        print(f"  Screenshots ({ss.get('status')}): {len(ss.get('files', []))} file(s)")
        for f in ss.get("files", []):
            print(f"    - {f['path']} ({f['width']}x{f['height']}px, {f['bytes']:,} B)")
    if result.get("message"):
        print(f"  Note: {result['message']}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="LLM-First One-Shot AI Wrapped 2026 pipeline (discover -> collect RO -> build -> privacy audit -> high-res PNG)."
    )
    cl.add_collector_args(parser)
    parser.add_argument("--discover", action="store_true", help="Fast RO environment discovery only (writes nothing)")
    parser.add_argument("--include-detected-downloads", action="store_true", help="Also include OpenRouter/DeepSeek/LiteLLM/OpenWebUI files found in ~/Downloads or common paths")
    parser.add_argument("--demo", choices=("homelab", "sub"), default=None, help="Run full pipeline on bundled synthetic demo stats (for quick verification)")
    parser.add_argument("--stats-out", type=Path, default=Path("data/stats_2026.json"), help="Output stats JSON path")
    parser.add_argument("--html-out", type=Path, default=Path("dashboard.html"), help="Output standalone HTML path")
    parser.add_argument("--screenshots-dir", type=Path, default=Path("screenshots"), help="Output PNG directory")
    parser.add_argument(
        "--screenshots",
        choices=("auto", "community", "community2", "mobile", "wide", "sections", "both", "none"),
        default="auto",
        help="Screenshot export mode (default: auto = community 900px 1-col 2x split@2200px if Playwright ready)",
    )
    parser.add_argument("--cards", default="auto", help="Cards for board screenshot: auto, preset:community, preset:homelab, all, or comma IDs")
    parser.add_argument("--split-height", type=int, default=2200, help="Auto-split CSS height in px to prevent community recompression (0 = single board)")
    parser.add_argument("--scale", type=int, default=2, help="Screenshot pixel scale (default 2)")
    parser.add_argument("--hide-api-est", action="store_true", help="Hide API USD reference estimates in screenshots")
    parser.add_argument("--json", action="store_true", help="Print structured JSON summary to stdout")
    args = parser.parse_args()

    if args.discover:
        info = cl.discover_environment()
        if args.json:
            print(json.dumps(info, ensure_ascii=False, indent=2))
        else:
            print(f"[Discovery] OS={info['platform']} Python={info['python_version']} PlaywrightReady={info['playwright']['ready']}")
            print(f"  Detected auto sources: {', '.join(info['detected_source_ids']) or '(none)'}")
            if info["optional_candidates"]:
                print(f"  Optional candidates ({len(info['optional_candidates'])}):")
                for c in info["optional_candidates"]:
                    print(f"    {c['flag']} {c['path']}")
            print(f"  Recommended command: {info['recommended_command']}")
        return 0

    # 1. Collect (or load demo)
    counts: Dict[str, int] = {}
    if args.demo:
        demo_file = ROOT / "examples" / ("demo_homelab_stats.json" if args.demo == "homelab" else "demo_stats.json")
        if not demo_file.is_file():
            emit_result({"status": "error", "message": f"Demo stats file missing: {demo_file}"}, args.json)
            return 2
        payload = json.loads(demo_file.read_text(encoding="utf-8"))
        args.stats_out.parent.mkdir(parents=True, exist_ok=True)
        args.stats_out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        counts = {"demo": 1}
    else:
        if args.include_detected_downloads:
            disc = cl.discover_environment()
            for cand in disc.get("optional_candidates", []):
                fl = cand["flag"]
                p = cand["path"]
                if fl == "--openwebui-db" and p not in args.openwebui_db:
                    args.openwebui_db.append(p)
                elif fl == "--openrouter-csv" and p not in args.openrouter_csv:
                    args.openrouter_csv.append(p)
                elif fl == "--deepseek-csv" and p not in args.deepseek_csv:
                    args.deepseek_csv.append(p)
                elif fl == "--litellm-csv" and p not in args.litellm_csv:
                    args.litellm_csv.append(p)
        try:
            payload, counts = cl.collect_from_args(args)
        except cl.NoUsageDataError:
            disc = cl.discover_environment()
            emit_result({
                "status": "no_data",
                "message": "No 2026 AI usage records were found in auto-detected locations. Pass explicit paths (--openwebui-db, --openrouter-csv, --deepseek-csv, --litellm-csv, --custom-jsonl, --opencode-dir, --claude-dir, --codex-dir) or try '--demo homelab'.",
                "counts": {},
                "optional_candidates": disc.get("optional_candidates", []),
            }, args.json)
            return 3
        totals = payload.get("summaries", {}).get("full_2026", {}).get("totals", {})
        if totals.get("calls", 0) <= 0:
            disc = cl.discover_environment()
            emit_result({
                "status": "no_data",
                "message": "No 2026 AI usage records were found in auto-detected locations. Pass explicit paths (--openwebui-db, --openrouter-csv, --deepseek-csv, --litellm-csv, --custom-jsonl, --opencode-dir, --claude-dir, --codex-dir) or try '--demo homelab'.",
                "counts": counts,
                "optional_candidates": disc.get("optional_candidates", []),
            }, args.json)
            return 3
        args.stats_out.parent.mkdir(parents=True, exist_ok=True)
        args.stats_out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    # 2. Build standalone HTML
    try:
        html_bytes = bd.build_dashboard_html(args.stats_out, args.html_out)
    except Exception as exc:
        emit_result({"status": "error", "stage": "build_dashboard", "message": str(exc)}, args.json)
        return 5

    # 3. Mandatory Privacy Audit Gate (hard stop on any finding!)
    json_issues = pa.audit_file(args.stats_out)
    html_issues = pa.audit_file(args.html_out)
    total_findings = len(json_issues) + len(html_issues)
    audit_report = {
        "passed": total_findings == 0,
        "total_findings": total_findings,
        "stats_findings": json_issues[:15],
        "html_findings": html_issues[:15],
    }
    if not audit_report["passed"]:
        emit_result({
            "status": "privacy_failed",
            "message": "HARD GATE: Privacy audit detected potential PII/path/secret/UUID findings. Screenshot export aborted. Fix findings before sharing.",
            "stats_path": str(args.stats_out),
            "html_path": str(args.html_out),
            "privacy_audit": audit_report,
        }, args.json)
        return 4

    # 4. Screenshots (Playwright if ready, else graceful Browser Card Studio fallback)
    auto_card_preset = choose_auto_card_preset(payload)
    cards_arg = f"preset:{auto_card_preset}" if args.cards == "auto" else args.cards
    ss_result: Dict[str, Any] = {"status": "skipped_by_flag", "files": []}
    overall_status = "ok"

    if args.screenshots != "none":
        eff_mode = "community" if args.screenshots == "auto" else args.screenshots
        if eff_mode == "both":
            r1 = run_capture_subprocess(args.html_out, args.screenshots_dir, "community", cards_arg, args.split_height, args.scale, args.hide_api_est, prefix="community")
            if r1.get("status") == "ok":
                r2 = run_capture_subprocess(args.html_out, args.screenshots_dir, "sections", cards_arg, 0, args.scale, args.hide_api_est, prefix="section")
                ss_result = {
                    "status": "ok" if r2.get("status") == "ok" else r2.get("status"),
                    "mode": "both",
                    "card_preset": auto_card_preset,
                    "files": r1.get("files", []) + r2.get("files", []),
                }
            else:
                ss_result = r1
        else:
            prefix = eff_mode if eff_mode in ("community", "community2", "mobile", "wide") else "section"
            ss_result = run_capture_subprocess(args.html_out, args.screenshots_dir, eff_mode, cards_arg, args.split_height, args.scale, args.hide_api_est, prefix=prefix)
            ss_result["card_preset"] = auto_card_preset

        if ss_result.get("status") in ("skipped_no_playwright", "skipped_no_chromium"):
            overall_status = "ok_browser_studio"
        elif ss_result.get("status") == "capture_error":
            emit_result({
                "status": "error",
                "stage": "capture_screenshots",
                "stats_path": str(args.stats_out),
                "html_path": str(args.html_out),
                "privacy_audit": audit_report,
                "screenshots": ss_result,
                "message": ss_result.get("reason", "Screenshot capture failed"),
            }, args.json)
            return 5

    browser_studio_hint = (
        f"Open {args.html_out} in Chrome/Edge and click '📸 카드 선별 스튜디오' to pick/reorder cards "
        "and export native 2x/3x PNG or WebP directly with zero installation."
    )
    result: Dict[str, Any] = {
        "status": overall_status,
        "stats_path": str(args.stats_out),
        "html_path": str(args.html_out),
        "html_bytes": html_bytes,
        "counts": counts,
        "privacy_audit": audit_report,
        "summary": summarize_payload(payload),
        "screenshots": ss_result,
        "browser_studio_hint": browser_studio_hint,
    }
    emit_result(result, args.json)
    return 0


if __name__ == "__main__":
    sys.exit(main())
