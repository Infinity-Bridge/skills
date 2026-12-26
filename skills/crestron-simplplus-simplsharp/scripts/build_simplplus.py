#!/usr/bin/env python3
"""Compile one or more Crestron SIMPL+ (.usp) modules via SPlusCC in a single dual-target pass."""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, List


def find_spluscc(explicit: str | None) -> Path:
    if explicit:
        p = Path(explicit)
        if p.is_file():
            return p.resolve()
        raise FileNotFoundError(f"SPlusCC.exe not found: {p}")
    pf86 = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"))
    cand = pf86 / "Crestron" / "Simpl" / "SPlusCC.exe"
    if not cand.is_file():
        raise FileNotFoundError(f"SPlusCC.exe not found: {cand}")
    return cand.resolve()


def normalize_crlf(path: Path) -> bool:
    raw = path.read_bytes()
    norm = raw.replace(b"\r\n", b"\n").replace(b"\r", b"\n").replace(b"\n", b"\r\n")
    if not norm.endswith(b"\r\n"):
        norm += b"\r\n"
    if norm != raw:
        path.write_bytes(norm)
        return True
    return False


def check_ascii_header(text: str) -> List[str]:
    warnings: List[str] = []
    help_match = re.search(r"#HELP_BEGIN(.*?)#HELP_END", text, re.S | re.I)
    if help_match and any(ord(ch) > 127 for ch in help_match.group(1)):
        warnings.append("non-ASCII character found inside #HELP_BEGIN/#HELP_END")
    sym_match = re.search(r'#SYMBOL_NAME\s+"([^"]*)"', text, re.I)
    if sym_match and any(ord(ch) > 127 for ch in sym_match.group(1)):
        warnings.append("non-ASCII character found in #SYMBOL_NAME")
    return warnings


def parse_ush_summary(ush: Path) -> Dict[str, object]:
    text = ush.read_text(encoding="latin1", errors="replace")
    def count_cues(key: str) -> int:
        vals = re.findall(rf"^\s*{key}\d+=(.*)$", text, re.M)
        return sum(1 for v in vals if v.strip() not in ("", "[~UNUSED~]", "[Reference Name]"))
    def grab(k: str) -> str | None:
        m = re.search(rf"^\s*{k}=(.*)$", text, re.M)
        return m.group(1).strip() if m else None
    return {
        "symbolName": grab("Name"),
        "category": grab("Category"),
        "version": grab("Version"),
        "digitalInputs": count_cues("InputCue"),
        "analogSerialInputs": count_cues("InputList2Cue"),
        "digitalOutputs": count_cues("OutputCue"),
        "analogSerialOutputs": count_cues("OutputList2Cue"),
        "parameters": count_cues("ParamCue"),
        "hasSeries3": bool(re.search(r"OutputList2|S3|3-Series|SysRev5=4\.", text)),
        "sizeBytes": ush.stat().st_size,
    }


def compile_one(spluscc: Path, usp: Path, targets: List[str], clz: Path | None) -> Dict[str, object]:
    abs_usp = usp.resolve()
    crlf_fixed = normalize_crlf(abs_usp)
    text = abs_usp.read_text(encoding="latin1", errors="replace")
    header_warnings = check_ascii_header(text)
    if clz:
        target_clz = abs_usp.parent / clz.name
        if clz.resolve() != target_clz.resolve():
            shutil.copy2(clz, target_clz)

    cmd = [str(spluscc), r"\rebuild", str(abs_usp), r"\target", *targets]
    proc = subprocess.run(cmd, cwd=str(abs_usp.parent), capture_output=True, text=True, errors="replace", timeout=180)
    combined = (proc.stdout or "") + "\n" + (proc.stderr or "")
    ush = abs_usp.with_suffix(".ush")

    s3_ok = "series3" not in targets or "Compiling for 3-Series Output:" in combined
    s4_ok = "series4" not in targets or "Compiling for 4-Series Output:" in combined
    zero_err = combined.count("Total Error(s): 0")
    zero_warn = combined.count("Total Warning(s): 0")
    errors = re.findall(r"^(?:Error|ERROR).*$", combined, re.M)
    warnings = re.findall(r"^(?:Warning|WARNING).*$", combined, re.M)
    dual_clean = s3_ok and s4_ok and zero_err == len(targets) and zero_warn == len(targets) and ush.is_file()
    ok = ush.is_file() and (proc.returncode == 0 or (proc.returncode == 116 and dual_clean)) and not errors

    return {
        "ok": ok,
        "usp": str(abs_usp),
        "ush": str(ush) if ush.is_file() else None,
        "returnCode": proc.returncode,
        "quirkExit116Accepted": bool(ok and proc.returncode == 116),
        "crlfNormalized": crlf_fixed,
        "zeroErrorSummaries": zero_err,
        "zeroWarningSummaries": zero_warn,
        "headerWarnings": header_warnings,
        "errors": errors,
        "warnings": warnings,
        "ushSummary": parse_ush_summary(ush) if ush.is_file() else None,
        "outputTail": combined.strip().splitlines()[-16:],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path, help=".usp file or directory containing .usp files")
    parser.add_argument("--targets", default="series3,series4")
    parser.add_argument("--clz", type=Path, help="Optional companion .clz copied beside each .usp")
    parser.add_argument("--spluscc", help="Explicit path to SPlusCC.exe")
    args = parser.parse_args()

    targets = [t.strip().lower() for t in args.targets.split(",") if t.strip()]
    if not targets or any(t not in ("series3", "series4") for t in targets):
        print(json.dumps({"ok": False, "error": "--targets must contain series3 and/or series4"}), file=sys.stderr)
        return 2

    spluscc = find_spluscc(args.spluscc)
    if args.clz and not args.clz.is_file():
        print(json.dumps({"ok": False, "error": f".clz not found: {args.clz}"}), file=sys.stderr)
        return 2

    if args.target.is_file():
        usps = [args.target]
    elif args.target.is_dir():
        usps = sorted(args.target.glob("*.usp"))
    else:
        print(json.dumps({"ok": False, "error": f"target not found: {args.target}"}), file=sys.stderr)
        return 2

    results = [compile_one(spluscc, usp, targets, args.clz) for usp in usps]
    all_ok = bool(results) and all(r["ok"] for r in results)
    print(json.dumps({"ok": all_ok, "count": len(results), "results": results}, indent=2))
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
