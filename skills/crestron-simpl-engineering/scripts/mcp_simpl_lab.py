#!/usr/bin/env python3
"""Safe MCP ?profile=simpl CLI runner for InfinityBridge SIMPLAccess operations.

Resolves ibk_ from INFINITY_API_KEY or %USERPROFILE%\\.infinitybridge\\agent-api-key.dpapi
in memory only (never prints or logs keys). Optional env target guards:
- INFINITY_FORBIDDEN_PIDS: comma-separated processor UUIDs blocked for all calls
- INFINITY_READONLY_PIDS: comma-separated processor UUIDs blocked for writes unless --allow-non-lab
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path
from typing import Any, Dict, Set

DEFAULT_URL = "https://infinity.homecontrol.cl/mcp?profile=simpl"
WRITE_TOOLS = {"ib_simpl_write", "ib_files_write", "ib_console_write", "ib_project_delete", "ib_projects_write"}


def env_pid_set(name: str) -> Set[str]:
    return {item.strip().lower() for item in os.environ.get(name, "").split(",") if item.strip()}


def resolve_api_key() -> str:
    env_key = os.environ.get("INFINITY_API_KEY", "").strip()
    if env_key:
        if not env_key.startswith("ibk_"):
            raise RuntimeError("INFINITY_API_KEY must start with ibk_")
        return env_key
    dpapi = Path.home() / ".infinitybridge" / "agent-api-key.dpapi"
    if not dpapi.is_file():
        raise RuntimeError(f"Missing {dpapi} and INFINITY_API_KEY is unset")
    ps = (
        "$ErrorActionPreference='Stop';"
        f"$sec=ConvertTo-SecureString ((Get-Content -Raw -LiteralPath '{str(dpapi).replace(chr(39), chr(39)*2)}').Trim());"
        "$b=[Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec);"
        "try{[Console]::Out.Write([Runtime.InteropServices.Marshal]::PtrToStringBSTR($b))}"
        "finally{[Runtime.InteropServices.Marshal]::ZeroFreeBSTR($b)}"
    )
    res = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, check=True)
    key = res.stdout.strip()
    if not key.startswith("ibk_"):
        raise RuntimeError("Decrypted DPAPI key has invalid prefix")
    return key


def parse_mcp_body(raw: str) -> Dict[str, Any]:
    data_lines = [line[5:].strip() for line in raw.splitlines() if line.startswith("data:")]
    data_lines = [l for l in data_lines if l and l != "[DONE]"]
    return json.loads(data_lines[-1] if data_lines else raw)


def call_tool(url: str, key: str, tool: str, args: Dict[str, Any]) -> Dict[str, Any]:
    payload = json.dumps({
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": tool, "arguments": args},
    }).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        method="POST",
        headers={
            "Authorization": f"Bearer {key}",
            "Accept": "application/json, text/event-stream",
            "Content-Type": "application/json",
            "User-Agent": "InfinityBridge-SIMPL-Skill/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=45) as resp:
        body = resp.read().decode("utf-8")
    rpc = parse_mcp_body(body)
    text = rpc.get("result", {}).get("content", [{}])[0].get("text", "{}")
    return json.loads(text)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--tool", required=True)
    parser.add_argument("--args", default="{}", help="JSON arguments object")
    parser.add_argument("--args-file", type=Path, help="Read JSON arguments object from file (safe in PowerShell 5.1)")
    parser.add_argument("--allow-non-lab", action="store_true")
    args = parser.parse_args()

    raw_args = args.args_file.read_text(encoding="utf-8-sig") if args.args_file else args.args
    tool_args = json.loads(raw_args)
    pid = str(tool_args.get("pid", "")).lower()
    if pid and pid in env_pid_set("INFINITY_FORBIDDEN_PIDS"):
        print(json.dumps({"ok": False, "error": "forbidden_target"}), file=sys.stderr)
        return 2
    if args.tool in WRITE_TOOLS and pid and pid in env_pid_set("INFINITY_READONLY_PIDS") and not args.allow_non_lab:
        print(json.dumps({"ok": False, "error": "readonly_target_requires_explicit_flag"}), file=sys.stderr)
        return 2
    try:
        key = resolve_api_key()
        result = call_tool(args.url, key, args.tool, tool_args)
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}), file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0 if result.get("ok", True) else 1


if __name__ == "__main__":
    raise SystemExit(main())
