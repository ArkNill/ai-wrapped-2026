#!/usr/bin/env python3
"""Standard-library unit & end-to-end tests for collect_local.py, build_dashboard.py, and privacy_audit.py."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from datetime import timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import collect_local as cl  # noqa: E402
import privacy_audit as pa  # noqa: E402


class TestCollectLocal(unittest.TestCase):
    def test_codex_cache_subtraction_and_dedup(self) -> None:
        """OpenAI/Codex input_tokens includes cached_input_tokens and must NOT double-count."""
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            sdir = root / "sessions" / "2026" / "12" / "20"
            sdir.mkdir(parents=True)
            rollout = sdir / "rollout-2026-12-20T10-00-00-demo.jsonl"
            lines = [
                {"timestamp": "2026-12-20T01:00:00Z", "type": "turn_context", "payload": {"model": "gpt-6.3-astra"}},
                {"timestamp": "2026-12-20T01:00:05Z", "type": "response_item", "payload": {"type": "function_call", "name": "exec"}},
                {
                    "timestamp": "2026-12-20T01:00:10Z",
                    "type": "event_msg",
                    "payload": {
                        "type": "token_count",
                        "info": {
                            "last_token_usage": {
                                "input_tokens": 100_000,
                                "cached_input_tokens": 92_000,
                                "output_tokens": 1_500,
                                "reasoning_output_tokens": 300,
                            },
                            "total_token_usage": {
                                "input_tokens": 100_000,
                                "cached_input_tokens": 92_000,
                                "output_tokens": 1_500,
                                "total_tokens": 101_500,
                            },
                        },
                    },
                },
                # Duplicate heartbeat with identical total_token_usage (must be skipped!)
                {
                    "timestamp": "2026-12-20T01:00:12Z",
                    "type": "event_msg",
                    "payload": {
                        "type": "token_count",
                        "info": {
                            "last_token_usage": {
                                "input_tokens": 100_000,
                                "cached_input_tokens": 92_000,
                                "output_tokens": 1_500,
                                "reasoning_output_tokens": 300,
                            },
                            "total_token_usage": {
                                "input_tokens": 100_000,
                                "cached_input_tokens": 92_000,
                                "output_tokens": 1_500,
                                "total_tokens": 101_500,
                            },
                        },
                    },
                },
            ]
            rollout.write_text("\n".join(json.dumps(x) for x in lines), encoding="utf-8")

            acc = cl.Accumulator(2026, timezone(timedelta(hours=9)))
            self.assertEqual(cl.scan_codex([root], acc), 1)
            payload = cl.build_payload(acc)
            cdx = payload["summaries"]["full_2026"]["providers"]["codex"]

            self.assertEqual(cdx["calls"], 1)
            self.assertEqual(cdx["uncached_in"], 8_000)   # 100_000 - 92_000
            self.assertEqual(cdx["cache_read"], 92_000)
            self.assertEqual(cdx["output"], 1_500)
            self.assertEqual(cdx["total"], 101_500)       # NOT 193_500!
            self.assertAlmostEqual(cdx["cache_hit_pct"], 92.0, places=1)
            self.assertEqual(payload["speed_and_reasoning"]["codex"]["reasoning_tokens"], 300)
            self.assertEqual(payload["tools"]["total_tool_calls"], 1)

    def test_claude_year_filter_and_msg_dedup_and_mcp_mask(self) -> None:
        """2025 Claude Code records must not leak into 2026 tools/thinking; duplicate msg.id is deduped; mcp__ masked."""
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            pdir = root / "projects" / "proj-a"
            pdir.mkdir(parents=True)
            jsonl = pdir / "sess1.jsonl"
            lines = [
                # 2025 record — must be completely ignored for year=2026
                {
                    "type": "assistant",
                    "timestamp": "2025-12-31T10:00:00Z",
                    "sessionId": "old-2025",
                    "message": {
                        "id": "msg_2025",
                        "model": "claude-opus-4-6",
                        "usage": {"input_tokens": 5000, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 10000, "output_tokens": 500},
                        "content": [{"type": "thinking", "thinking": "old"}, {"type": "tool_use", "name": "Bash"}],
                    },
                },
                # 2026 record
                {
                    "type": "assistant",
                    "timestamp": "2026-06-15T05:00:00Z",
                    "sessionId": "s2026",
                    "message": {
                        "id": "msg_2026_1",
                        "model": "claude-opus-5-5",
                        "usage": {"input_tokens": 2000, "cache_creation_input_tokens": 3000, "cache_read_input_tokens": 95000, "output_tokens": 1200},
                        "content": [
                            {"type": "thinking", "thinking": "reasoning"},
                            {"type": "tool_use", "name": "mcp__private_server__secret_tool"},
                        ],
                    },
                },
                # Duplicate message id (streaming chunk repeat) — must be skipped
                {
                    "type": "assistant",
                    "timestamp": "2026-06-15T05:00:01Z",
                    "sessionId": "s2026",
                    "message": {
                        "id": "msg_2026_1",
                        "model": "claude-opus-5-5",
                        "usage": {"input_tokens": 2000, "cache_creation_input_tokens": 3000, "cache_read_input_tokens": 95000, "output_tokens": 1200},
                        "content": [{"type": "tool_use", "name": "Bash"}],
                    },
                },
            ]
            jsonl.write_text("\n".join(json.dumps(x) for x in lines), encoding="utf-8")

            acc = cl.Accumulator(2026, timezone(timedelta(hours=9)))
            self.assertEqual(cl.scan_claude_code([root], acc), 1)
            payload = cl.build_payload(acc)
            cc = payload["summaries"]["full_2026"]["providers"]["cc"]

            self.assertEqual(cc["calls"], 1)
            self.assertEqual(cc["total"], 101_200)
            self.assertEqual(payload["speed_and_reasoning"]["cc"]["total_turns"], 1)
            self.assertEqual(payload["speed_and_reasoning"]["cc"]["thinking_turns"], 1)
            raw_tool_names = [t["tool"] for t in payload["tools"]["raw_top"]]
            self.assertEqual(raw_tool_names, ["mcp_external_tool"])
            self.assertEqual(len(payload["summaries"]["full_2026"]["quarters"]), 4)

    def test_antigravity_fallback_and_end_to_end_pipeline(self) -> None:
        """Antigravity transcript.jsonl fallback + end-to-end build_dashboard.py + privacy_audit.py PASS."""
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            agy_root = base / "agy"
            fake_uuid = "-".join(["11111111", "2222", "3333", "4444", "555555555555"])
            conv1 = agy_root / "brain" / fake_uuid / ".system_generated" / "logs"
            conv1.mkdir(parents=True)
            # Only transcript.jsonl present (fallback path)
            (conv1 / "transcript.jsonl").write_text(
                json.dumps({
                    "created_at": "2026-11-25T08:30:00Z",
                    "model": "gemini-4-neon-xhigh",
                    "input_tokens": 5_000,
                    "cache_read_tokens": 195_000,
                    "output_tokens": 4_200,
                    "thinking": "a" * 4000,
                    "tool_calls": [{"name": "read_file"}, {"name": "read_file"}, {"name": "run_command"}, {"name": "edit_file"}],
                }) + "\n",
                encoding="utf-8",
            )

            stats_out = base / "stats_2026.json"
            html_out = base / "dashboard.html"

            r1 = subprocess.run(
                [sys.executable, str(ROOT / "collect_local.py"), "--claude-dir", str(base / "none_cc"), "--agy-dir", str(agy_root), "--codex-dir", str(base / "none_cdx"), "-o", str(stats_out)],
                capture_output=True, text=True, check=True,
            )
            self.assertIn("AGY: 1", r1.stdout)

            data = json.loads(stats_out.read_text(encoding="utf-8"))
            self.assertEqual(data["summaries"]["full_2026"]["providers"]["agy"]["total"], 204_200)
            self.assertEqual(data["speed_and_reasoning"]["agy"]["max_tool_burst"], 4)
            self.assertEqual(data["speed_and_reasoning"]["agy"]["burst_4plus"], 1)
            self.assertEqual(data["speed_and_reasoning"]["agy"]["thinking_chars"], 4000)
            self.assertIsNone(data["harness_telemetry"])

            subprocess.run(
                [sys.executable, str(ROOT / "build_dashboard.py"), "--input", str(stats_out), "--out", str(html_out)],
                capture_output=True, text=True, check=True,
            )
            self.assertTrue(html_out.is_file())
            self.assertEqual(pa.audit_file(stats_out), [])
            self.assertEqual(pa.audit_file(html_out), [])
            # Ensure conversation UUID was NOT leaked into stats or HTML!
            self.assertNotIn(fake_uuid, stats_out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
