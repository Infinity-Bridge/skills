#!/usr/bin/env python3
"""Compile SIMPL+ (.usp) modules via SPlusCC and SIMPL Windows (.smw) via CmSmplLt x86 COM."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path

_PF86 = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"))
_WINDIR = Path(os.environ.get("WINDIR", r"C:\Windows"))
SPLUSCC = _PF86 / "Crestron" / "Simpl" / "SPlusCC.exe"
PS_X86 = _WINDIR / "SysWOW64" / "WindowsPowerShell" / "v1.0" / "powershell.exe"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def ensure_crlf(path: Path) -> None:
    raw = path.read_bytes()
    norm = raw.replace(b"\r\n", b"\n").replace(b"\r", b"\n").replace(b"\n", b"\r\n")
    if not norm.endswith(b"\r\n"):
        norm += b"\r\n"
    if norm != raw:
        path.write_bytes(norm)


def compile_usp(usp: Path, targets: list[str], timeout_sec: int = 180) -> dict:
    ensure_crlf(usp)
    abs_usp = usp.resolve()
    cmd = [str(SPLUSCC), r"\rebuild", str(abs_usp), r"\target", *targets]
    proc = subprocess.run(
        cmd,
        cwd=str(abs_usp.parent),
        capture_output=True,
        text=True,
        errors="replace",
        timeout=timeout_sec,
    )
    out = (proc.stdout or "") + "\n" + (proc.stderr or "")
    ush = abs_usp.with_suffix(".ush")
    clean_count = out.count("Total Error(s): 0")
    # Exit code 116 is a known SPlusCC quirk when targets emit warnings or zero-error summaries.
    ok = (proc.returncode == 0 or (proc.returncode == 116 and clean_count >= len(targets))) and ush.is_file()
    return {
        "ok": ok,
        "usp": str(abs_usp),
        "ush": str(ush) if ush.is_file() else None,
        "returnCode": proc.returncode,
        "warningsPresent": proc.returncode == 116,
        "zeroErrorSummaries": clean_count,
        "outputTail": out.strip().splitlines()[-12:],
    }


def inspect_lpz(lpz: Path) -> dict:
    with zipfile.ZipFile(lpz) as z:
        names = z.namelist()
        boot_raw = z.read("boot.bt").decode("utf-8", errors="replace") if "boot.bt" in names else ""
        boot = {}
        for line in boot_raw.replace("\r", "\n").splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                boot[k] = v
        sigs = [n for n in names if n.lower().endswith(".sig")]
        zips = [n for n in names if n.lower().endswith("_archive.zip")]
        return {
            "lpz": str(lpz),
            "sizeBytes": lpz.stat().st_size,
            "sha256": sha256_file(lpz),
            "entryCount": len(names),
            "rackType": boot.get("RackType"),
            "programIdTag": boot.get("FriendlyName") or boot.get("ProgramIdTag"),
            "smwFileName": boot.get("SMWFileName"),
            "binFileName": boot.get("BinFileName"),
            "deviceDbVersion": boot.get("DeviceDBVersion"),
            "cresDbVersion": boot.get("CresDBVersion"),
            "sourceEnvironmentVersion": boot.get("SourceEnvironmentVersion"),
            "sourceArchive": boot.get("SourceArchive"),
            "embeddedSigs": sigs,
            "embeddedArchives": zips,
            "bootKeys": sorted(boot.keys()),
        }


def compile_smw(smw: Path, save_before_compile: bool = False, timeout_sec: int = 300) -> dict:
    abs_smw = smw.resolve()
    lpz = abs_smw.with_suffix(".lpz")
    sig = abs_smw.with_suffix(".sig")
    prev_lpz_mtime_ns = lpz.stat().st_mtime_ns if lpz.is_file() else None
    prev_lpz_sha256 = sha256_file(lpz) if lpz.is_file() else None

    proj_dir = str(abs_smw.parent).replace("'", "''")
    smw_esc = str(abs_smw).replace("'", "''")
    save_line = "$null = $sw.save();" if save_before_compile else ""
    ps_script = f"""
$ErrorActionPreference='Stop'
$sw = New-Object -ComObject 'CmSmplLt.SmpWinLt'
try {{
  $ri = $sw.InitSmpWinLite()
  $sw.Hide()
  $rl = $sw.ReloadTheLibrariesWithOptions(0, 1, '{proj_dir}')
  $ro = $sw.openProgram('{smw_esc}')
  if ($ro -ne 0) {{
    $cnt = $sw.getErrorLogItemCount()
    $items = @()
    for ($i = 1; $i -le $cnt; $i++) {{
      $items += [ordered]@{{ code = [string]$sw.getErrorLogCode($i); severity = [string]$sw.getErrorLogItemSeverityStr($i); text = [string]$sw.getErrorLogItemText($i) }}
    }}
    ([ordered]@{{ init = $ri; reload = $rl; open = $ro; errors = $items }}) | ConvertTo-Json -Depth 5 -Compress
    exit 2
  }}
  {save_line}
  $sw.clearErrorLog()
  $rc = $sw.compile(0)
  $cnt = $sw.getErrorLogItemCount()
  $items = @()
  for ($i = 1; $i -le $cnt; $i++) {{
    $items += [ordered]@{{
      code = [string]$sw.getErrorLogCode($i)
      severity = [string]$sw.getErrorLogItemSeverityStr($i)
      text = [string]$sw.getErrorLogItemText($i)
    }}
  }}
  $out = [ordered]@{{
    init = $ri
    reload = $rl
    open = $ro
    compileRc = $rc
    highestSeverity = $sw.getErrorLogHighestSeverity()
    smwVersion = [string]$sw.getSMWVersion()
    cresDbVersion = [string]$sw.getCresDBVersion()
    deviceDbVersion = [string]$sw.getDeviceDBVersion()
    libraryVersion = [string]$sw.getLibraryVersion()
    errors = $items
  }}
  $out | ConvertTo-Json -Depth 5 -Compress
}} finally {{
  try {{ $null = $sw.closeProgram() }} catch {{}}
  try {{ [Runtime.InteropServices.Marshal]::ReleaseComObject($sw) | Out-Null }} catch {{}}
}}
"""
    proc = subprocess.run(
        [str(PS_X86), "-STA", "-NoProfile", "-Command", ps_script],
        capture_output=True,
        text=True,
        errors="replace",
        timeout=timeout_sec,
    )
    json_line = next((l for l in reversed((proc.stdout or "").splitlines()) if l.strip().startswith("{")), None)
    if proc.returncode != 0 or not json_line:
        return {
            "ok": False,
            "returnCode": proc.returncode,
            "stdoutTail": (proc.stdout or "").splitlines()[-20:],
            "stderrTail": (proc.stderr or "").splitlines()[-20:],
        }
    meta = json.loads(json_line)
    raw_sev = meta.get("highestSeverity")
    if raw_sev is None:
        return {"ok": False, "error": "missing_highest_severity", "compiler": meta}
    try:
        high_sev = int(raw_sev)
    except (TypeError, ValueError):
        return {"ok": False, "error": f"invalid_highest_severity:{raw_sev}", "compiler": meta}

    compile_rc = meta.get("compileRc")
    lpz_exists = lpz.is_file()
    lpz_updated = False
    if lpz_exists:
        new_mtime_ns = lpz.stat().st_mtime_ns
        new_sha256 = sha256_file(lpz)
        lpz_updated = (prev_lpz_mtime_ns is None) or (new_mtime_ns != prev_lpz_mtime_ns) or (new_sha256 != prev_lpz_sha256)

    lpz_info = inspect_lpz(lpz) if lpz_exists else None
    stale_artifact = lpz_exists and not lpz_updated
    # Reject stale .lpz artifacts and non-zero/missing compile return codes (except known warning code 116).
    rc_ok = compile_rc in (0, 116)
    ok = (high_sev <= 2) and rc_ok and lpz_info is not None and not stale_artifact
    return {
        "ok": ok,
        "staleArtifact": stale_artifact,
        "warningsPresent": compile_rc == 116 or high_sev in (1, 2),
        "compiler": meta,
        "lpz": lpz_info,
        "sigSha256": sha256_file(sig) if sig.is_file() else None,
        "sigSize": sig.stat().st_size if sig.is_file() else None,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_usp = sub.add_parser("usp")
    p_usp.add_argument("usp", type=Path)
    p_usp.add_argument("--targets", default="series3,series4")
    p_usp.add_argument("--timeout", type=int, default=180)

    p_smw = sub.add_parser("smw")
    p_smw.add_argument("smw", type=Path)
    p_smw.add_argument("--save", action="store_true")
    p_smw.add_argument("--timeout", type=int, default=300)

    p_lpz = sub.add_parser("inspect-lpz")
    p_lpz.add_argument("lpz", type=Path)

    args = parser.parse_args()
    if args.cmd == "usp":
        res = compile_usp(args.usp, [t.strip() for t in args.targets.split(",") if t.strip()], timeout_sec=args.timeout)
    elif args.cmd == "smw":
        res = compile_smw(args.smw, args.save, timeout_sec=args.timeout)
    else:
        res = inspect_lpz(args.lpz)
    print(json.dumps(res, indent=2))
    return 0 if res.get("ok", True) else 1


if __name__ == "__main__":
    raise SystemExit(main())
