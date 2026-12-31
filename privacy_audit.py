#!/usr/bin/env python3
"""Zero-dependency privacy & secret-leak auditor for stats JSON / dashboard HTML.

Run before publishing or sharing screenshots/JSON on communities or GitHub:
    python3 privacy_audit.py data/stats_2026.json
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any, List, Tuple

FORBIDDEN_KEYS = frozenset({
    "prompt", "prompts", "last_user_prompt", "title", "session_title", "preview",
    "content", "thinking", "cwd", "working_dir", "workspace_uris", "file_path",
    "email", "username", "hostname", "api_key", "token", "secret", "password",
})

PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
    ("unix_home_path", re.compile(r"/(?:home|Users)/[A-Za-z0-9._-]+/")),
    ("win_user_path", re.compile(r"[A-Za-z]:\\Users\\[^\\\"\s]+")),
    ("email", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
    ("api_key_sk", re.compile(r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{18,}\b")),
    ("github_pat", re.compile(r"\b(?:ghp|gho|github_pat)_[A-Za-z0-9_]{20,}\b")),
    ("google_key", re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b")),
    ("private_ip", re.compile(r"\b(?:192\.168\.\d+\.\d+|100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d+\.\d+)\b")),
    ("uuid_session", re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I)),
]


def walk_json(obj: Any, path: str, findings: List[str]) -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            kl = str(k).lower()
            if kl in FORBIDDEN_KEYS and v not in (None, "", []):
                # Allow archetype/achievement display titles
                if not (kl == "title" and (path.startswith("$.archetype") or ".achievements[" in path)):
                    findings.append(f"forbidden_key at {path}.{k}")
            walk_json(v, f"{path}.{k}", findings)
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            walk_json(item, f"{path}[{idx}]", findings)
    elif isinstance(obj, str):
        for pname, regex in PATTERNS:
            if regex.search(obj):
                findings.append(f"pattern:{pname} at {path}")


def audit_file(target: Path) -> List[str]:
    text = target.read_text(encoding="utf-8", errors="replace")
    findings: List[str] = []
    if target.suffix.lower() == ".json":
        data = json.loads(text)
        walk_json(data, "$", findings)
    else:
        for pname, regex in PATTERNS:
            for m in regex.finditer(text):
                findings.append(f"pattern:{pname} (match len={len(m.group(0))})")
                if len(findings) >= 20:
                    return findings
    return findings


def main(argv: List[str]) -> int:
    args = [a for a in argv[1:] if a != "--json"]
    as_json = "--json" in argv[1:]
    if not args:
        print("Usage: python3 privacy_audit.py [--json] <stats.json> [dashboard.html ...]", file=sys.stderr)
        return 2
    all_ok = True
    report_files = []
    total_findings = 0
    for raw in args:
        p = Path(raw)
        if not p.is_file():
            all_ok = False
            report_files.append({"path": str(p), "passed": False, "error": "missing_file", "findings": ["missing_file"]})
            if not as_json:
                print(f"[ERROR] Missing file: {p}", file=sys.stderr)
            continue
        issues = audit_file(p)
        total_findings += len(issues)
        passed = len(issues) == 0
        if not passed:
            all_ok = False
        report_files.append({"path": str(p), "passed": passed, "findings_count": len(issues), "findings": issues[:15]})
        if not as_json:
            if issues:
                print(f"[FAIL] {p}: {len(issues)} privacy finding(s):")
                for item in issues[:15]:
                    print(f"  - {item}")
            else:
                print(f"[PASS] {p}: 0 PII/path/secret/UUID findings")
    if as_json:
        print(json.dumps({"passed": all_ok, "total_findings": total_findings, "files": report_files}, ensure_ascii=False, indent=2))
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
