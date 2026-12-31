#!/usr/bin/env python3
"""Standard-library unit & end-to-end tests for Universal & Homelab collect_local.py, build_dashboard.py, and privacy_audit.py."""
from __future__ import annotations

import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
import zipfile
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
                [sys.executable, str(ROOT / "collect_local.py"), "--no-auto-detect", "--agy-dir", str(agy_root), "-o", str(stats_out)],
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
            self.assertNotIn(fake_uuid, stats_out.read_text(encoding="utf-8"))

    def test_opencode_sqlite_part_dedup_and_tools(self) -> None:
        """OpenCode opencode.db prefers part step-finish over message aggregate (no 2x count) and extracts tools."""
        with tempfile.TemporaryDirectory() as td:
            oc_dir = Path(td)
            db = oc_dir / "opencode.db"
            conn = sqlite3.connect(db)
            conn.executescript("""
                CREATE TABLE session (id TEXT PRIMARY KEY, time_created INT, time_updated INT);
                CREATE TABLE message (id TEXT PRIMARY KEY, session_id TEXT, time_created INT, time_updated INT, data TEXT);
                CREATE TABLE part (id TEXT PRIMARY KEY, message_id TEXT, session_id TEXT, time_created INT, data TEXT);
            """)
            ts_ms = 1781510400000  # 2026-06-15T08:00:00Z
            conn.execute("INSERT INTO session VALUES ('s1', ?, ?)", (ts_ms, ts_ms))
            # Message with both message-level tokens AND step-finish part -> must NOT double-count!
            msg1 = {
                "role": "assistant", "providerID": "ollama", "modelID": "qwen3.5-35b-a3b",
                "time": {"created": ts_ms, "completed": ts_ms + 5000},
                "tokens": {"total": 25000, "input": 4000, "output": 1000, "reasoning": 0, "cache": {"read": 20000, "write": 0}},
                "cost": 0.0,
            }
            conn.execute("INSERT INTO message VALUES ('m1', 's1', ?, ?, ?)", (ts_ms, ts_ms + 5000, json.dumps(msg1)))
            part_step = {
                "type": "step-finish",
                "tokens": {"total": 25000, "input": 4000, "output": 1000, "reasoning": 200, "cache": {"read": 20000, "write": 0}},
                "cost": 0.0,
            }
            part_tool = {"type": "tool", "tool": "bash"}
            conn.execute("INSERT INTO part VALUES ('p1', 'm1', 's1', ?, ?)", (ts_ms + 2000, json.dumps(part_step)))
            conn.execute("INSERT INTO part VALUES ('p2', 'm1', 's1', ?, ?)", (ts_ms + 1000, json.dumps(part_tool)))
            conn.commit()
            conn.close()

            acc = cl.Accumulator(2026, timezone(timedelta(hours=9)))
            self.assertEqual(cl.scan_opencode([oc_dir], acc), 1)
            payload = cl.build_payload(acc)
            oc = payload["summaries"]["full_2026"]["providers"]["opencode"]
            self.assertEqual(oc["calls"], 1)
            self.assertEqual(oc["total"], 25_000)
            self.assertEqual(oc["cache_read"], 20_000)
            self.assertEqual(payload["tools"]["total_tool_calls"], 1)
            self.assertIn("opencode", payload["meta"]["provider_order"])

            # Verify --opencode-split-provider maps ollama -> local
            acc2 = cl.Accumulator(2026, timezone(timedelta(hours=9)))
            cl.scan_opencode([oc_dir], acc2, split_provider=True)
            p2 = cl.build_payload(acc2)
            self.assertIn("local", p2["meta"]["provider_order"])
            self.assertEqual(p2["summaries"]["full_2026"]["providers"]["local"]["total"], 25_000)

    def test_cline_roo_and_lmstudio_with_path_sanitization(self) -> None:
        """Cline ui_messages.json + LM Studio conversations JSON (with real tok/s and GGUF path privacy sanitization)."""
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            # Cline task
            task_dir = base / "cline" / "tasks" / "1781510400000"
            task_dir.mkdir(parents=True)
            (task_dir / "task_metadata.json").write_text(json.dumps({"model_usage": [{"model_id": "deepseek/deepseek-r1"}]}), encoding="utf-8")
            (task_dir / "ui_messages.json").write_text(json.dumps([
                {"ts": 1781510400000, "type": "say", "say": "api_req_started", "text": json.dumps({"tokensIn": 3000, "tokensOut": 900, "cacheReads": 12000, "cacheWrites": 0, "cost": 0.015})},
                {"ts": 1781510405000, "type": "ask", "ask": "tool", "text": json.dumps({"tool": "readFile"})},
            ]), encoding="utf-8")

            # LM Studio conversations with private home path in model identifier (must be stripped!)
            lms_dir = base / "lmstudio"
            lms_dir.mkdir(parents=True)
            for i in range(4):
                (lms_dir / f"conv_{i}.conversation.json").write_text(json.dumps({
                    "createdAt": 1781510400000 + i * 60000,
                    "messages": [{
                        "currentlySelected": 0,
                        "versions": [{
                            "role": "assistant",
                            "steps": [{
                                "genInfo": {
                                    "indexedModelIdentifier": "/home/secretuser/models/Qwen3.5-27B-Q4_K_M.gguf",
                                    "stats": {"promptTokensCount": 8000, "predictedTokensCount": 600, "tokensPerSecond": 65.0 + i * 2},
                                }
                            }],
                        }],
                    }],
                }), encoding="utf-8")

            acc = cl.Accumulator(2026, timezone(timedelta(hours=9)))
            self.assertEqual(cl.scan_cline_roo([base / "cline"], acc), 1)
            self.assertEqual(cl.scan_lmstudio([lms_dir], acc), 4)
            payload = cl.build_payload(acc)

            self.assertEqual(payload["summaries"]["full_2026"]["providers"]["cline"]["total"], 15_900)
            self.assertAlmostEqual(payload["summaries"]["full_2026"]["providers"]["cline"]["actual_usd"], 0.015, places=4)
            self.assertEqual(payload["summaries"]["full_2026"]["providers"]["lmstudio"]["calls"], 4)
            self.assertTrue(len(payload["speed_and_reasoning"]["model_speed_rank"]) >= 1)
            self.assertAlmostEqual(payload["speed_and_reasoning"]["overall"]["med_tps"], 67.0, delta=2.0)

            out_json = base / "out.json"
            out_json.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
            self.assertNotIn("secretuser", out_json.read_text(encoding="utf-8"))
            self.assertEqual(pa.audit_file(out_json), [])

    def test_openwebui_sqlite_ollama_tps(self) -> None:
        """Open WebUI webui.db parses Ollama eval_count/eval_duration tok/s and OpenAI usage cleanly."""
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "webui.db"
            conn = sqlite3.connect(db)
            conn.execute("CREATE TABLE chat (id TEXT PRIMARY KEY, created_at INT, updated_at INT, chat TEXT)")
            chat_blob = {
                "models": ["qwen3.5:32b"],
                "history": {
                    "messages": {
                        "a1": {"role": "assistant", "timestamp": 1781510400, "model": "qwen3.5:32b", "info": {"prompt_eval_count": 4000, "eval_count": 500, "eval_duration": 10_000_000_000}},
                        "a2": {"role": "assistant", "timestamp": 1781510500, "model": "qwen3.5:32b", "info": {"prompt_eval_count": 6000, "eval_count": 600, "eval_duration": 10_000_000_000}},
                        "a3": {"role": "assistant", "timestamp": 1781510600, "model": "qwen3.5:32b", "info": {"prompt_eval_count": 7000, "eval_count": 550, "eval_duration": 10_000_000_000}},
                    }
                },
            }
            conn.execute("INSERT INTO chat VALUES ('c1', 1781510400, 1781510600, ?)", (json.dumps(chat_blob),))
            conn.commit()
            conn.close()

            acc = cl.Accumulator(2026, timezone(timedelta(hours=9)))
            self.assertEqual(cl.scan_openwebui([db], acc), 1)
            payload = cl.build_payload(acc)
            ow = payload["summaries"]["full_2026"]["providers"]["openwebui"]
            self.assertEqual(ow["calls"], 3)
            self.assertEqual(ow["total"], 18_650)
            self.assertAlmostEqual(payload["speed_and_reasoning"]["overall"]["med_tps"], 55.0, places=1)

    def test_openrouter_csv_and_deepseek_zip_daily_only(self) -> None:
        """OpenRouter Activity CSV + DeepSeek ZIP import cleanly with actual_usd, cache math, and has_hourly=False."""
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            or_csv = base / "openrouter_activity.csv"
            or_csv.write_text(
                "date,model_permaslug,requests,tokens_prompt,tokens_completion,tokens_cached,tokens_reasoning,usage\n"
                "2026-10-10,deepseek/deepseek-r1,15,200000,30000,150000,12000,0.42\n",
                encoding="utf-8",
            )
            ds_zip = base / "deepseek_usage.zip"
            with zipfile.ZipFile(ds_zip, "w") as zf:
                zf.writestr(
                    "usage_2026_11.csv",
                    "date,model,requests,prompt_cache_hit_tokens,prompt_cache_miss_tokens,completion_tokens,cost\n"
                    "2026-11-12,deepseek-chat,25,300000,50000,40000,0.18\n",
                )

            stats_out = base / "api_stats.json"
            html_out = base / "api_dash.html"
            subprocess.run(
                [
                    sys.executable, str(ROOT / "collect_local.py"), "--no-auto-detect",
                    "--openrouter-csv", str(or_csv), "--deepseek-csv", str(ds_zip), "-o", str(stats_out),
                ],
                capture_output=True, text=True, check=True,
            )
            data = json.loads(stats_out.read_text(encoding="utf-8"))
            self.assertFalse(data["meta"]["has_hourly_timestamps"])
            self.assertEqual(data["summaries"]["full_2026"]["providers"]["openrouter"]["uncached_in"], 50_000)
            self.assertEqual(data["summaries"]["full_2026"]["providers"]["openrouter"]["cache_read"], 150_000)
            self.assertEqual(data["summaries"]["full_2026"]["providers"]["deepseek"]["total"], 390_000)
            self.assertAlmostEqual(data["summaries"]["full_2026"]["totals"]["actual_usd"], 0.60, places=2)

            subprocess.run(
                [sys.executable, str(ROOT / "build_dashboard.py"), "--input", str(stats_out), "--out", str(html_out)],
                capture_output=True, text=True, check=True,
            )
            self.assertEqual(pa.audit_file(stats_out), [])
            self.assertEqual(pa.audit_file(html_out), [])

    def test_litellm_csv_and_custom_jsonl(self) -> None:
        """LiteLLM SpendLogs CSV + generic custom local proxy JSONL parse accurately."""
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            ll_csv = base / "litellm_spend.csv"
            ll_csv.write_text(
                "startTime,model,custom_llm_provider,prompt_tokens,completion_tokens,cache_read_input_tokens,spend,response_time\n"
                "2026-08-20T14:00:00Z,qwen3.5-27b,hosted_vllm,10000,500,6000,0.0,8.0\n",
                encoding="utf-8",
            )
            cu_jsonl = base / "llama_server_usage.jsonl"
            cu_jsonl.write_text(
                json.dumps({
                    "timestamp": "2026-08-20T15:00:00Z", "provider": "local",
                    "model": "/data/models/Qwen3.5-35B-A3B.gguf",
                    "usage": {"prompt_tokens": 12000, "completion_tokens": 800, "prompt_tokens_details": {"cached_tokens": 9000}},
                    "tps": 84.5, "cost_usd": 0.0,
                }) + "\n",
                encoding="utf-8",
            )

            acc = cl.Accumulator(2026, timezone(timedelta(hours=9)))
            self.assertEqual(cl.scan_litellm_logs([ll_csv], acc), 1)
            self.assertEqual(cl.scan_custom_jsonl([cu_jsonl], acc), 1)
            payload = cl.build_payload(acc)
            self.assertEqual(payload["summaries"]["full_2026"]["providers"]["litellm"]["uncached_in"], 4_000)
            self.assertEqual(payload["summaries"]["full_2026"]["providers"]["local"]["uncached_in"], 3_000)
            self.assertEqual(payload["summaries"]["full_2026"]["providers"]["local"]["cache_read"], 9_000)
            model_names = [m["model"] for m in payload["models"]]
            self.assertIn("Qwen3.5-35B-A3B.gguf", model_names)
            self.assertFalse(any("/data/" in m for m in model_names))

    def test_discover_environment_isolated(self) -> None:
        """discover_environment() detects local sources & Downloads candidates strictly RO in isolated temp HOME."""
        with tempfile.TemporaryDirectory() as td:
            home = Path(td)
            # OpenCode DB + LM Studio conv + OpenWebUI DB + Downloads CSV/ZIP (+ unrelated file)
            oc_dir = home / ".local" / "share" / "opencode"
            oc_dir.mkdir(parents=True)
            (oc_dir / "opencode.db").write_bytes(b"")
            lms_dir = home / ".lmstudio" / "conversations"
            lms_dir.mkdir(parents=True)
            (lms_dir / "c1.conversation.json").write_text("{}", encoding="utf-8")
            ow_dir = home / "open-webui" / "data"
            ow_dir.mkdir(parents=True)
            (ow_dir / "webui.db").write_bytes(b"")
            dl_dir = home / "Downloads"
            dl_dir.mkdir(parents=True)
            (dl_dir / "openrouter_activity_2026.csv").write_text("date\n", encoding="utf-8")
            (dl_dir / "deepseek_usage_2026.zip").write_bytes(b"")
            (dl_dir / "unrelated_budget.csv").write_text("x\n", encoding="utf-8")

            info = cl.discover_environment(home_dir=home, downloads_dir=dl_dir, env={})
            self.assertEqual(info["schema"], "ai-wrapped-discover/v1")
            self.assertIn("opencode", info["detected_source_ids"])
            self.assertIn("lmstudio", info["detected_source_ids"])
            self.assertTrue(info["has_local_source"])
            self.assertEqual(info["recommended_card_preset"], "homelab")
            opt_flags = {(c["source"], c["flag"]) for c in info["optional_candidates"]}
            self.assertIn(("openwebui", "--openwebui-db"), opt_flags)
            self.assertIn(("openrouter", "--openrouter-csv"), opt_flags)
            self.assertIn(("deepseek", "--deepseek-csv"), opt_flags)
            self.assertFalse(any("unrelated_budget" in c["filename"] for c in info["optional_candidates"]))
            self.assertIn("--include-detected-downloads", info["recommended_command"])

    def test_run_wrapped_oneshot_and_exit_codes(self) -> None:
        """run_wrapped.py returns exit 3 on no_data and exit 0 with privacy PASS JSON on demo/real inputs."""
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            # 1) No-data guard -> exit code 3
            r_empty = subprocess.run(
                [
                    sys.executable, "-B", str(ROOT / "run_wrapped.py"),
                    "--no-auto-detect", "--screenshots", "none", "--json",
                    "--stats-out", str(base / "empty.json"), "--html-out", str(base / "empty.html"),
                ],
                capture_output=True, text=True,
            )
            self.assertEqual(r_empty.returncode, 3)
            empty_doc = json.loads(r_empty.stdout)
            self.assertEqual(empty_doc["status"], "no_data")

            # 2) Demo homelab one-shot (no screenshots) -> exit code 0 + privacy PASS + rich JSON summary
            r_demo = subprocess.run(
                [
                    sys.executable, "-B", str(ROOT / "run_wrapped.py"),
                    "--demo", "homelab", "--screenshots", "none", "--json",
                    "--stats-out", str(base / "demo.json"), "--html-out", str(base / "demo.html"),
                ],
                capture_output=True, text=True,
            )
            self.assertEqual(r_demo.returncode, 0, msg=r_demo.stderr)
            demo_doc = json.loads(r_demo.stdout)
            self.assertEqual(demo_doc["status"], "ok")
            self.assertTrue(demo_doc["privacy_audit"]["passed"])
            self.assertEqual(demo_doc["privacy_audit"]["total_findings"], 0)
            self.assertGreater(demo_doc["summary"]["total_tokens"], 0)
            self.assertGreaterEqual(len(demo_doc["summary"]["providers"]), 4)
            self.assertTrue((base / "demo.html").is_file())

            # 3) v1 demo backward compatibility in summary.providers + Playwright-absent fallback
            import os
            env_nopw = dict(os.environ)
            env_nopw["PYTHONNOUSERSITE"] = "1"
            r_sub = subprocess.run(
                [
                    sys.executable, "-B", str(ROOT / "run_wrapped.py"),
                    "--demo", "sub", "--screenshots", "auto", "--json",
                    "--stats-out", str(base / "sub.json"), "--html-out", str(base / "sub.html"),
                    "--screenshots-dir", str(base / "sub_shots"),
                ],
                capture_output=True, text=True, env=env_nopw,
            )
            self.assertEqual(r_sub.returncode, 0, msg=r_sub.stderr)
            sub_doc = json.loads(r_sub.stdout)
            self.assertIn(sub_doc["status"], ("ok", "ok_browser_studio"))
            self.assertEqual(len(sub_doc["summary"]["providers"]), 3)
            self.assertGreater(sub_doc["summary"]["api_usd_est"], 0)

    def test_privacy_audit_json_mode(self) -> None:
        """privacy_audit.py --json returns exit 0 on clean JSON and exit 1 with findings on leaky JSON."""
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            clean = base / "clean.json"
            clean.write_text(json.dumps({"meta": {"year": 2026}, "models": [{"model": "qwen3.5-27b"}]}), encoding="utf-8")
            leaky = base / "leaky.json"
            leaky.write_text(json.dumps({"meta": {"note": "/home/alice/secret.txt", "contact": "alice@example.com"}}), encoding="utf-8")

            r_ok = subprocess.run([sys.executable, "-B", str(ROOT / "privacy_audit.py"), "--json", str(clean)], capture_output=True, text=True)
            self.assertEqual(r_ok.returncode, 0)
            self.assertTrue(json.loads(r_ok.stdout)["passed"])

            r_bad = subprocess.run([sys.executable, "-B", str(ROOT / "privacy_audit.py"), "--json", str(leaky)], capture_output=True, text=True)
            self.assertEqual(r_bad.returncode, 1)
            bad_doc = json.loads(r_bad.stdout)
            self.assertFalse(bad_doc["passed"])
            self.assertGreaterEqual(bad_doc["total_findings"], 2)


if __name__ == "__main__":
    unittest.main()
