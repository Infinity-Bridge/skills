#!/usr/bin/env python3
"""Build, inspect, back up, and deploy Crestron Construct / CH5 (.ch5z) projects.

Resolves panel SSH/SFTP passwords ONLY from an environment variable (never CLI/logs).
Touch screen deploys refuse to proceed without a verified backup directory unless
--skip-backup is explicitly passed.
"""
from __future__ import annotations

import argparse
import datetime as dt
import functools
import hashlib
import html
import http.cookiejar
import http.server
import io
import json
import os
import posixpath
import shutil
import ssl
import stat
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
import webbrowser
import zipfile
from pathlib import Path
from typing import Any


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def discover_node_dirs() -> list[Path]:
    dirs: list[Path] = []
    appdata = os.environ.get("APPDATA", "")
    if appdata:
        node_root = Path(appdata) / "crestron-construct" / "AppStorage" / "data" / "ui" / "node"
        if node_root.is_dir():
            for ver_dir in sorted(node_root.iterdir(), reverse=True):
                for sub in ver_dir.glob("node-*"):
                    if (sub / "node.exe").is_file():
                        dirs.append(sub)
    return dirs


def discover_construct_exe() -> Path | None:
    local = os.environ.get("LOCALAPPDATA", "")
    if not local:
        return None
    exe = Path(local) / "Programs" / "Crestron Construct" / "Crestron Construct.exe"
    return exe if exe.is_file() else None


def discover_sdk_zip() -> Path | None:
    appdata = os.environ.get("APPDATA", "")
    if not appdata:
        return None
    staging = Path(appdata) / "crestron-construct" / "AppStorage" / "data" / "ui" / "sdk" / "staging"
    zips = sorted(staging.glob("*.zip"), reverse=True) if staging.is_dir() else []
    return zips[0] if zips else None


def _has_paramiko() -> bool:
    try:
        import paramiko  # noqa: F401
        return True
    except Exception:
        return False


def cmd_env(_: argparse.Namespace) -> int:
    exe = discover_construct_exe()
    sdk = discover_sdk_zip()
    bundled_nodes = [str(p) for p in discover_node_dirs()]
    info = {
        "ok": True,
        "constructExe": str(exe) if exe else None,
        "sdkZip": str(sdk) if sdk else None,
        "bundledNodeDirs": bundled_nodes,
        "systemNode": shutil.which("node"),
        "systemNpm": shutil.which("npm"),
        "ch5Cli": shutil.which("ch5-cli"),
        "openssh": {"ssh": shutil.which("ssh"), "sftp": shutil.which("sftp")},
        "paramikoAvailable": _has_paramiko(),
    }
    print(json.dumps(info, indent=2))
    return 0


def cmd_build(args: argparse.Namespace) -> int:
    project_dir = Path(args.project).resolve()
    if not (project_dir / "package.json").is_file():
        print(json.dumps({"ok": False, "error": "missing_package_json", "path": str(project_dir)}))
        return 1

    env = os.environ.copy()
    selected_node: str | None = None
    if args.node_dir:
        nd = Path(args.node_dir).resolve()
        env["PATH"] = str(nd) + os.pathsep + env.get("PATH", "")
        selected_node = str(nd)
    else:
        bundled = discover_node_dirs()
        if bundled:
            env["PATH"] = str(bundled[0]) + os.pathsep + env.get("PATH", "")
            selected_node = str(bundled[0])

    npm_bin = "npm.cmd" if os.name == "nt" else "npm"
    if selected_node and (Path(selected_node) / npm_bin).is_file():
        npm_cmd = str(Path(selected_node) / npm_bin)
    else:
        npm_cmd = shutil.which(npm_bin) or npm_bin

    install_log_tail: list[str] = []
    if args.install or not (project_dir / "node_modules").is_dir():
        proc_in = subprocess.run(
            [npm_cmd, "install", "--no-audit", "--no-fund"],
            cwd=str(project_dir),
            env=env,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=600,
        )
        install_log_tail = (proc_in.stdout + "\n" + proc_in.stderr).strip().splitlines()[-15:]
        if proc_in.returncode != 0:
            print(json.dumps({
                "ok": False,
                "stage": "npm_install",
                "returnCode": proc_in.returncode,
                "nodeDir": selected_node,
                "logTail": install_log_tail,
            }, indent=2))
            return 1

    proc_b = subprocess.run(
        [npm_cmd, "run", "build:archive"],
        cwd=str(project_dir),
        env=env,
        capture_output=True,
        text=True,
        errors="replace",
        timeout=600,
    )
    build_tail = (proc_b.stdout + "\n" + proc_b.stderr).strip().splitlines()[-25:]
    ch5z_files = sorted((project_dir / "dist").rglob("*.ch5z"), key=lambda p: p.stat().st_mtime, reverse=True) if (project_dir / "dist").is_dir() else []
    if proc_b.returncode != 0 or not ch5z_files:
        print(json.dumps({
            "ok": False,
            "stage": "build_archive",
            "returnCode": proc_b.returncode,
            "nodeDir": selected_node,
            "logTail": build_tail,
        }, indent=2))
        return 1

    ch5z = ch5z_files[0]
    with zipfile.ZipFile(ch5z) as z:
        bad = z.testzip()
        entries = len(z.namelist())
    print(json.dumps({
        "ok": bad is None,
        "nodeDir": selected_node,
        "ch5z": str(ch5z),
        "sizeBytes": ch5z.stat().st_size,
        "sha256": sha256_file(ch5z),
        "zipEntries": entries,
        "corruptEntry": bad,
        "installLogTail": install_log_tail[-5:],
        "buildLogTail": build_tail[-10:],
    }, indent=2))
    return 0 if bad is None else 1


def _find_json_in_zip(z: zipfile.ZipFile, suffix: str) -> dict[str, Any] | None:
    for n in z.namelist():
        if n.lower().endswith(suffix.lower()):
            try:
                return json.loads(z.read(n).decode("utf-8-sig"))
            except Exception:
                return None
    return None


def cmd_inspect(args: argparse.Namespace) -> int:
    ch5z = Path(args.ch5z).resolve()
    if not ch5z.is_file():
        print(json.dumps({"ok": False, "error": "file_not_found", "path": str(ch5z)}))
        return 1

    with zipfile.ZipFile(ch5z) as z:
        names = z.namelist()
        bad = z.testzip()
        # CH5Z often wraps a nested project archive (.ch5 / .zip)
        inner_zips = [n for n in names if n.lower().endswith((".ch5", ".zip"))]
        pc = _find_json_in_zip(z, "project-config.json")
        contract = _find_json_in_zip(z, "contract.cse2j")
        manifest = _find_json_in_zip(z, "app.manifest.json")
        has_index = any(n.lower().endswith("index.html") for n in names)

        if (pc is None or contract is None) and inner_zips:
            import io
            for iz_name in inner_zips:
                try:
                    with zipfile.ZipFile(io.BytesIO(z.read(iz_name))) as iz:
                        pc = pc or _find_json_in_zip(iz, "project-config.json")
                        contract = contract or _find_json_in_zip(iz, "contract.cse2j")
                        manifest = manifest or _find_json_in_zip(iz, "app.manifest.json")
                        has_index = has_index or any(n.lower().endswith("index.html") for n in iz.namelist())
                except Exception:
                    pass

    print(json.dumps({
        "ok": bad is None,
        "ch5z": str(ch5z),
        "sizeBytes": ch5z.stat().st_size,
        "sha256": sha256_file(ch5z),
        "entryCount": len(names),
        "innerArchives": inner_zips,
        "hasIndexHtml": has_index,
        "hasProjectConfig": pc is not None,
        "hasContract": contract is not None,
        "hasAppManifest": manifest is not None,
        "projectName": pc.get("projectName") if pc else None,
        "useWebXPanel": pc.get("useWebXPanel") if pc else None,
        "pages": [p.get("pageName") for p in pc.get("content", {}).get("pages", [])] if pc else [],
        "contractName": contract.get("name") if contract else None,
        "contractSchemaVersion": contract.get("schema_version") if contract else None,
        "appManifest": manifest,
        "corruptEntry": bad,
    }, indent=2))
    return 0 if bad is None else 1


def _connect_paramiko(host: str, port: int, user: str, password_env: str):
    import paramiko
    pwd = os.environ.get(password_env, "")
    if not pwd:
        raise RuntimeError(f"Environment variable '{password_env}' is unset or empty")
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(hostname=host, port=port, username=user, password=pwd, timeout=15, look_for_keys=False, allow_agent=False)
    return client


def _ssh_exec(client, command: str) -> str:
    _, stdout, stderr = client.exec_command(command, timeout=30)
    out = stdout.read().decode("utf-8", errors="replace")
    err = stderr.read().decode("utf-8", errors="replace")
    return (out + ("\n" + err if err.strip() else "")).strip()


def _sftp_download_tree(sftp, remote_dir: str, local_dir: Path, manifest_entries: list[dict[str, Any]]) -> None:
    local_dir.mkdir(parents=True, exist_ok=True)
    for attr in sftp.listdir_attr(remote_dir):
        rpath = posixpath.join(remote_dir, attr.filename)
        lpath = local_dir / attr.filename
        if stat.S_ISDIR(attr.st_mode or 0):
            _sftp_download_tree(sftp, rpath, lpath, manifest_entries)
        else:
            sftp.get(rpath, str(lpath))
            manifest_entries.append({
                "remotePath": rpath,
                "localPath": str(lpath),
                "sizeBytes": lpath.stat().st_size,
                "sha256": sha256_file(lpath),
            })


def cmd_backup_panel(args: argparse.Namespace) -> int:
    ts = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    safe_host = args.host.replace(":", "_").replace(".", "_")
    backup_dir = Path(args.out).resolve() / f"{safe_host}_{ts}"
    backup_dir.mkdir(parents=True, exist_ok=True)

    client = _connect_paramiko(args.host, args.port, args.user, args.password_env)
    try:
        state = {cmd: _ssh_exec(client, cmd) for cmd in ("VER", "IPT", "APPMODE", "HOSTNAME")}
        (backup_dir / "panel-state.json").write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")

        sftp = client.open_sftp()
        files: list[dict[str, Any]] = []
        remote_root = "/display"
        try:
            _sftp_download_tree(sftp, remote_root, backup_dir / "display", files)
        except Exception as exc:
            sftp.close()
            print(json.dumps({"ok": False, "error": f"sftp_backup_failed: {exc}", "backupDir": str(backup_dir)}))
            return 1
        sftp.close()
    finally:
        client.close()

    manifest = {
        "ok": True,
        "host": args.host,
        "timestamp": ts,
        "remoteRoot": "/display",
        "fileCount": len(files),
        "files": files,
    }
    (backup_dir / "backup-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": True, "backupDir": str(backup_dir), "fileCount": len(files)}, indent=2))
    return 0


MAX_EXTRACT_BYTES = 256 * 1024 * 1024


def _safe_extract_zip(zf: zipfile.ZipFile, dest: Path, max_bytes: int = MAX_EXTRACT_BYTES) -> None:
    root = dest.resolve()
    total = 0
    for info in zf.infolist():
        target = (root / info.filename).resolve()
        if root not in target.parents and target != root:
            raise RuntimeError(f"Unsafe zip entry rejected: {info.filename}")
        if info.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        else:
            if info.file_size > max_bytes or (total + info.file_size) > max_bytes:
                raise RuntimeError(f"Archive exceeds {max_bytes} byte extraction limit")
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info, "r") as src, target.open("wb") as out:
                while True:
                    chunk = src.read(65536)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > max_bytes:
                        raise RuntimeError(f"Archive exceeded {max_bytes} byte extraction limit")
                    out.write(chunk)


def _resolve_preview_root(project: str | None, ch5z: str | None, tmp_dir: Path) -> Path:
    if bool(project) == bool(ch5z):
        raise ValueError("Specify exactly one of --project or --ch5z")
    if project:
        p = Path(project).resolve()
        for rel in ("dist/prod/Shell", "dist/dev/Shell"):
            cand = p / rel
            if (cand / "index.html").is_file():
                return cand
        raise FileNotFoundError(f"No built index.html under {p}/dist/(prod|dev)/Shell")
    zp = Path(ch5z).resolve()
    if not zp.is_file():
        raise FileNotFoundError(f"ch5z not found: {zp}")
    extract_dir = tmp_dir / "ch5z"
    extract_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zp) as z:
        _safe_extract_zip(z, extract_dir)
    if (extract_dir / "index.html").is_file():
        return extract_dir
    inner_archives = sorted(list(extract_dir.rglob("*.ch5")) + list(extract_dir.rglob("*.zip")))
    for ia in inner_archives:
        sub = tmp_dir / f"inner_{ia.stem}"
        sub.mkdir(parents=True, exist_ok=True)
        try:
            with zipfile.ZipFile(ia) as iz:
                _safe_extract_zip(iz, sub)
        except zipfile.BadZipFile:
            continue
        hit = next(sub.rglob("index.html"), None)
        if hit:
            return hit.parent
    hit = next(extract_dir.rglob("index.html"), None)
    if hit:
        return hit.parent
    raise FileNotFoundError(f"index.html not found inside {zp}")


def _build_preview_html(host: str, port: int, room_id: str, ipids: list[str], panel_urls: list[str]) -> bytes:
    tls_url = f"https://{host}:{port}"
    primary = panel_urls[0]
    secondary = panel_urls[1] if len(panel_urls) > 1 else panel_urls[0]
    ipid1 = html.escape(ipids[0])
    ipid2 = html.escape(ipids[1] if len(ipids) > 1 else ipids[0])
    tls_esc = html.escape(tls_url, quote=True)
    host_esc = html.escape(host)
    room_esc = html.escape(room_id) if room_id else "(default)"
    urls_json = json.dumps(panel_urls).replace("<", "\\u003c")
    ipids_json = json.dumps(ipids).replace("<", "\\u003c")
    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>CH5 Local PC-to-Processor Preview</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: system-ui, sans-serif; background: #11161c; color: #e6edf3; display: flex; flex-direction: column; height: 100vh; }}
  .bar {{ display: flex; flex-wrap: wrap; align-items: center; gap: 8px; padding: 10px 14px; background: #1b222c; border-bottom: 1px solid #303a48; }}
  .bar button, .bar select {{ background: #263140; color: #e6edf3; border: 1px solid #3d4b5e; border-radius: 6px; padding: 6px 10px; cursor: pointer; font-size: 13px; }}
  .bar button.active {{ background: #2563eb; border-color: #3b82f6; }}
  .tls {{ margin-left: auto; font-size: 12px; background: #3b2f0b; border: 1px solid #8a6d1a; color: #f6d57a; padding: 5px 10px; border-radius: 6px; }}
  .tls a {{ color: #fde68a; font-weight: 600; }}
  .meta {{ font-size: 12px; color: #9fb0c4; padding: 4px 14px; background: #161c24; border-bottom: 1px solid #263140; }}
  .stage {{ flex: 1; display: flex; justify-content: center; align-items: flex-start; gap: 16px; padding: 16px; overflow: auto; }}
  .frame-wrap {{ display: flex; flex-direction: column; align-items: center; gap: 6px; flex-shrink: 0; }}
  .frame-label {{ font-size: 12px; color: #9fb0c4; }}
  iframe {{ border: 2px solid #3d4b5e; border-radius: 8px; background: #000; }}
  .hidden {{ display: none !important; }}
</style>
</head>
<body>
  <div class="bar">
    <strong>CH5 Preview</strong>
    <button data-mode="1280x800" class="active">TSW-770 / 1070 / 880 (1280×800)</button>
    <button data-mode="640x360">TSW-570 (640×360)</button>
    <button data-mode="1920x1080">TSW-1580 (1920×1080)</button>
    <button data-mode="390x751">iPhone Portrait (390×751)</button>
    <button data-mode="814x409">iPhone Landscape (814×409)</button>
    <button data-mode="1180x776">iPad Landscape (1180×776)</button>
    <button data-mode="dual">Dual Panel Side-by-Side ({ipid1} | {ipid2})</button>
    <label>IP-ID: <select id="ipidSel"></select></label>
    <div class="tls">Trust processor WSS cert once before testing: <a href="{tls_esc}" target="_blank" rel="noopener">{tls_esc}</a></div>
  </div>
  <div class="meta">Processor: <b>{host_esc}:{port}</b> | Room: <b>{room_esc}</b> | Verify <code>IPT -P:&lt;slot&gt;</code> shows ONLINE while testing</div>
  <div class="stage">
    <div class="frame-wrap" id="wrap1">
      <div class="frame-label" id="lbl1">Panel 1 ({ipid1})</div>
      <iframe id="f1" width="1280" height="800" src="{html.escape(primary, quote=True)}"></iframe>
    </div>
    <div class="frame-wrap hidden" id="wrap2">
      <div class="frame-label" id="lbl2">Panel 2 ({ipid2})</div>
      <iframe id="f2" width="640" height="400" src="{html.escape(secondary, quote=True)}"></iframe>
    </div>
  </div>
<script>
const panelUrls = {urls_json};
const ipIds = {ipids_json};
const sel = document.getElementById('ipidSel');
ipIds.forEach((id, i) => {{
  const opt = document.createElement('option');
  opt.value = String(i);
  opt.textContent = id;
  sel.appendChild(opt);
}});
const f1 = document.getElementById('f1');
const f2 = document.getElementById('f2');
const wrap2 = document.getElementById('wrap2');
const lbl1 = document.getElementById('lbl1');
sel.addEventListener('change', () => {{
  const idx = Number(sel.value) || 0;
  f1.src = panelUrls[idx];
  lbl1.textContent = 'Panel (' + ipIds[idx] + ')';
}});
document.querySelectorAll('.bar button[data-mode]').forEach(btn => {{
  btn.addEventListener('click', () => {{
    document.querySelectorAll('.bar button[data-mode]').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    const mode = btn.getAttribute('data-mode');
    if (mode === 'dual') {{
      wrap2.classList.remove('hidden');
      f1.width = 640; f1.height = 400;
      f2.width = 640; f2.height = 400;
      f1.src = panelUrls[0];
      f2.src = panelUrls[1] || panelUrls[0];
      lbl1.textContent = 'Panel 1 (' + ipIds[0] + ')';
    }} else {{
      wrap2.classList.add('hidden');
      const [w, h] = mode.split('x');
      f1.width = Number(w);
      f1.height = Number(h);
    }}
  }});
}});
</script>
</body>
</html>
"""
    return doc.encode("utf-8")


def _normalize_hex_ipid(raw: str) -> str:
    s = raw.strip()
    try:
        return f"0x{int(s, 0):02X}"
    except ValueError:
        return s


def cmd_export_pc(args: argparse.Namespace) -> int:
    import re
    ipid = _normalize_hex_ipid(args.ipid)
    raw_name = args.name or (Path(args.project).name if args.project else Path(args.ch5z).stem)
    safe_name = re.sub(r"[^A-Za-z0-9_-]+", "-", raw_name).strip("-") or "CrestronPanel"
    out_base = Path(args.out).resolve()
    out_base.mkdir(parents=True, exist_ok=True)
    tls_url = f"https://{args.host}:{args.port}"
    query = urllib.parse.urlencode({
        "host": args.host,
        "port": str(args.port),
        "ipid": ipid,
        "roomid": args.room_id,
    })

    if args.mode == "webxpanel":
        export_dir = out_base / f"{safe_name}-WebXPanel"
        export_dir.mkdir(parents=True, exist_ok=True)
        proj_slug = safe_name.lower()
        target_url = f"https://{args.host}/{proj_slug}/index.html?{query}"
        bat_path = export_dir / f"Launch-{safe_name}-WebXPanel.bat"
        bat_path.write_text(
            "@echo off\r\n"
            f"set URL={target_url}\r\n"
            "set EDGE=%ProgramFiles(x86)%\\Microsoft\\Edge\\Application\\msedge.exe\r\n"
            "if not exist \"%EDGE%\" set EDGE=%ProgramFiles%\\Microsoft\\Edge\\Application\\msedge.exe\r\n"
            "set CHROME=%ProgramFiles%\\Google\\Chrome\\Application\\chrome.exe\r\n"
            "if exist \"%EDGE%\" (\r\n"
            f"  start \"\" \"%EDGE%\" --app=\"%URL%\" --window-size={args.width},{args.height}\r\n"
            ") else if exist \"%CHROME%\" (\r\n"
            f"  start \"\" \"%CHROME%\" --app=\"%URL%\" --window-size={args.width},{args.height}\r\n"
            ") else (\r\n"
            "  start \"\" \"%URL%\"\r\n"
            ")\r\n",
            encoding="utf-8",
        )
        (export_dir / f"{safe_name}.url").write_text(
            f"[InternetShortcut]\r\nURL={target_url}\r\n", encoding="utf-8"
        )
        (export_dir / f"{safe_name}.webloc").write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
            f'<plist version="1.0"><dict><key>URL</key><string>{html.escape(target_url)}</string></dict></plist>\n',
            encoding="utf-8",
        )
        (export_dir / "Trust-Processor-Cert.bat").write_text(
            f"@echo off\r\nstart \"\" \"{tls_url}\"\r\n", encoding="utf-8"
        )
        (export_dir / "deploy-command.txt").write_text(
            f"npx ch5-cli deploy -H {args.host} -p -t controlsystem {args.ch5z or '<your-project>.ch5z'}\r\n",
            encoding="utf-8",
        )
        print(json.dumps({
            "ok": True,
            "mode": "webxpanel",
            "exportDir": str(export_dir),
            "launchScript": str(bat_path),
            "targetUrl": target_url,
            "tlsAcceptUrl": tls_url,
            "ipId": ipid,
        }, indent=2))
        return 0

    export_dir = out_base / f"{safe_name}-PC-XPanel"
    if export_dir.exists():
        shutil.rmtree(export_dir)
    app_dir = export_dir / "app"
    app_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="ch5-export-") as tmp:
        src_root = _resolve_preview_root(args.project, args.ch5z, Path(tmp))
        shutil.copytree(src_root, app_dir, dirs_exist_ok=True)

    pc_json_path = app_dir / "assets" / "data" / "project-config.json"
    if pc_json_path.is_file():
        pc = json.loads(pc_json_path.read_text(encoding="utf-8-sig"))
        pc["useWebXPanel"] = True
        pc.setdefault("config", {})["controlSystem"] = {
            "host": args.host,
            "port": args.port,
            "ipId": ipid,
            "roomId": args.room_id,
        }
        pc_json_path.write_text(json.dumps(pc, indent=2) + "\n", encoding="utf-8")

    pc_cfg = {
        "name": safe_name,
        "host": args.host,
        "port": args.port,
        "ipId": ipid,
        "roomId": args.room_id,
        "width": args.width,
        "height": args.height,
        "listenPort": args.listen_port,
    }
    (export_dir / "pc-config.json").write_text(json.dumps(pc_cfg, indent=2) + "\n", encoding="utf-8")

    ps_path = export_dir / f"Launch-{safe_name}.ps1"
    ps_script = """param([switch]$NoBrowser)
$ErrorActionPreference = 'Stop'
$baseDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$cfg = Get-Content -Raw -LiteralPath (Join-Path $baseDir 'pc-config.json') | ConvertFrom-Json
$appRoot = [System.IO.Path]::GetFullPath((Join-Path $baseDir 'app'))
$appRootPrefix = $appRoot.TrimEnd([System.IO.Path]::DirectorySeparatorChar) + [System.IO.Path]::DirectorySeparatorChar
$prefix = "http://127.0.0.1:$($cfg.listenPort)/"
$q = "host=$([uri]::EscapeDataString([string]$cfg.host))&port=$($cfg.port)&ipid=$([uri]::EscapeDataString([string]$cfg.ipId))&roomid=$([uri]::EscapeDataString([string]$cfg.roomId))"
$appUrl = "${prefix}index.html?$q"

$mime = @{
  '.html' = 'text/html; charset=utf-8'
  '.htm'  = 'text/html; charset=utf-8'
  '.js'   = 'application/javascript; charset=utf-8'
  '.css'  = 'text/css; charset=utf-8'
  '.json' = 'application/json; charset=utf-8'
  '.cse2j'= 'application/json; charset=utf-8'
  '.svg'  = 'image/svg+xml'
  '.png'  = 'image/png'
  '.jpg'  = 'image/jpeg'
  '.jpeg' = 'image/jpeg'
  '.webp' = 'image/webp'
  '.ico'  = 'image/x-icon'
  '.woff' = 'font/woff'
  '.woff2'= 'font/woff2'
  '.ttf'  = 'font/ttf'
  '.eot'  = 'application/vnd.ms-fontobject'
}

$listener = New-Object System.Net.HttpListener
$listener.Prefixes.Add($prefix)
$listener.Start()
Write-Host "Serving $($cfg.name) at $appUrl (Ctrl+C to stop)"

if (-not $NoBrowser) {
  $edge = @("$env:ProgramFiles(x86)\\Microsoft\\Edge\\Application\\msedge.exe", "$env:ProgramFiles\\Microsoft\\Edge\\Application\\msedge.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
  $chrome = "$env:ProgramFiles\\Google\\Chrome\\Application\\chrome.exe"
  if ($edge) {
    Start-Process -FilePath $edge -ArgumentList "--app=$appUrl", "--window-size=$($cfg.width),$($cfg.height)"
  } elseif (Test-Path $chrome) {
    Start-Process -FilePath $chrome -ArgumentList "--app=$appUrl", "--window-size=$($cfg.width),$($cfg.height)"
  } else {
    Start-Process $appUrl
  }
}

try {
  while ($listener.IsListening) {
    $ctx = $listener.GetContext()
    $reqPath = [uri]::UnescapeDataString($ctx.Request.Url.AbsolutePath).TrimStart('/')
    if ([string]::IsNullOrEmpty($reqPath)) { $reqPath = 'index.html' }
    $fullPath = [System.IO.Path]::GetFullPath((Join-Path $appRoot ($reqPath -replace '/', [System.IO.Path]::DirectorySeparatorChar)))
    if (-not $fullPath.StartsWith($appRootPrefix, [System.StringComparison]::OrdinalIgnoreCase) -or -not (Test-Path -LiteralPath $fullPath -PathType Leaf)) {
      $ctx.Response.StatusCode = 404
      $ctx.Response.Close()
      continue
    }
    $ext = [System.IO.Path]::GetExtension($fullPath).ToLowerInvariant()
    $ctx.Response.ContentType = if ($mime.ContainsKey($ext)) { $mime[$ext] } else { 'application/octet-stream' }
    $bytes = [System.IO.File]::ReadAllBytes($fullPath)
    $ctx.Response.ContentLength64 = $bytes.Length
    $ctx.Response.OutputStream.Write($bytes, 0, $bytes.Length)
    $ctx.Response.Close()
  }
} finally {
  $listener.Stop()
  $listener.Close()
}
"""
    ps_path.write_text(ps_script.replace("\n", "\r\n"), encoding="utf-8")

    bat_path = export_dir / f"Launch-{safe_name}.bat"
    bat_path.write_text(
        f"@echo off\r\npowershell -NoProfile -ExecutionPolicy Bypass -File \"%~dp0Launch-{safe_name}.ps1\"\r\n",
        encoding="utf-8",
    )
    (export_dir / "Trust-Processor-Cert.bat").write_text(
        f"@echo off\r\nstart \"\" \"{tls_url}\"\r\n", encoding="utf-8"
    )
    mac_path = export_dir / f"Launch-{safe_name}.command"
    mac_path.write_text(
        "#!/bin/bash\n"
        "cd \"$(dirname \"$0\")\"\n"
        f"PORT={args.listen_port}\n"
        "python3 -m http.server \"$PORT\" --bind 127.0.0.1 --directory app &\n"
        "SRV_PID=$!\n"
        "trap 'kill $SRV_PID 2>/dev/null' EXIT\n"
        "sleep 1\n"
        f"open \"http://127.0.0.1:$PORT/index.html?{query}\"\n"
        "wait $SRV_PID\n",
        encoding="utf-8",
    )
    (export_dir / "README-PC-User.txt").write_text(
        f"{safe_name} - PC Desktop Touch Panel\n"
        "=====================================\n"
        "EN:\n"
        f"1. First time only: double-click Trust-Processor-Cert.bat and accept the browser warning for {tls_url}.\n"
        f"2. Double-click Launch-{safe_name}.bat (Windows) or Launch-{safe_name}.command (macOS).\n"
        "3. To change processor IP, IP-ID, port, or window size, edit pc-config.json.\n\n"
        "ES:\n"
        f"1. Solo la primera vez: abre Trust-Processor-Cert.bat y acepta el certificado del procesador ({tls_url}).\n"
        f"2. Ejecuta Launch-{safe_name}.bat (Windows) o Launch-{safe_name}.command (macOS).\n"
        "3. Para cambiar IP del procesador, IP-ID, puerto o tamano de ventana, edita pc-config.json.\n",
        encoding="utf-8",
    )

    zip_path_str: str | None = None
    if args.zip:
        zp = out_base / f"{safe_name}-PC-XPanel.zip"
        with zipfile.ZipFile(zp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for fp in sorted(export_dir.rglob("*")):
                if fp.is_file():
                    zf.write(fp, arcname=f"{export_dir.name}/{fp.relative_to(export_dir).as_posix()}")
        zip_path_str = str(zp)

    target_url = f"http://localhost:{args.listen_port}/index.html?{query}"
    print(json.dumps({
        "ok": True,
        "mode": "standalone",
        "exportDir": str(export_dir),
        "zipPath": zip_path_str,
        "launchScript": str(ps_path),
        "launcherBat": str(bat_path),
        "targetUrl": target_url,
        "tlsAcceptUrl": tls_url,
        "ipId": ipid,
    }, indent=2))
    return 0


def _fetch_crestron_ws_token(host: str, user: str, password_env: str) -> str:
    """Authenticate to 4-Series cookie login (or 3-Series Basic fallback) and return WebSocket JWT."""
    import base64
    pwd = os.environ.get(password_env, "")
    if not pwd:
        raise RuntimeError(f"Environment variable '{password_env}' is unset or empty")
    ctx = ssl._create_unverified_context()
    # 1) 4-Series cookie login -> /cws/websocket/getWebSocketToken
    cj = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(cj),
        urllib.request.HTTPSHandler(context=ctx),
    )
    login_url = f"https://{host}/userlogin.html"
    token_url = f"https://{host}/cws/websocket/getWebSocketToken"
    try:
        opener.open(urllib.request.Request(login_url), timeout=6).read()
        data = urllib.parse.urlencode({"login": user, "passwd": pwd}).encode("utf-8")
        req_login = urllib.request.Request(
            login_url,
            data=data,
            headers={"Origin": f"https://{host}", "Referer": login_url},
        )
        opener.open(req_login, timeout=6).read()
        tok = opener.open(urllib.request.Request(token_url, headers={"Accept": "application/json, text/plain"}), timeout=6).read().decode("utf-8", errors="replace").strip()
        if tok and tok.count(".") == 2 and len(tok) > 40:
            return tok
    except Exception:
        pass
    # 2) Fallback: Basic Auth directly on /cws/websocket/getWebSocketToken (3-Series)
    basic = base64.b64encode(f"{user}:{pwd}".encode("utf-8")).decode("ascii")
    req_basic = urllib.request.Request(token_url, headers={"Authorization": f"Basic {basic}", "Accept": "application/json, text/plain"})
    tok = urllib.request.urlopen(req_basic, timeout=6, context=ctx).read().decode("utf-8", errors="replace").strip()
    if tok and tok.count(".") == 2 and len(tok) > 40:
        return tok
    raise RuntimeError("Unexpected token response from /cws/websocket/getWebSocketToken")


def cmd_preview(args: argparse.Namespace) -> int:
    ipids = [_normalize_hex_ipid(x) for x in args.ipids.split(",") if x.strip()]
    if not ipids:
        print(json.dumps({"ok": False, "error": "at_least_one_ipid_required"}))
        return 1
    base = f"http://{args.listen_host}:{args.listen_port}"
    tls_accept_url = f"https://{args.host}:{args.port}"
    preview_url = f"{base}/__preview.html"
    use_token_proxy = bool(args.user and os.environ.get(args.password_env, ""))
    token_proxy_url = f"{base}/__token" if use_token_proxy else None
    panel_urls = []
    for ipid in ipids:
        params = {
            "host": args.host,
            "port": str(args.port),
            "ipid": ipid,
            "roomid": args.room_id,
        }
        if token_proxy_url:
            params["tokenurl"] = token_proxy_url
        panel_urls.append(f"{base}/index.html?" + urllib.parse.urlencode(params))

    with tempfile.TemporaryDirectory(prefix="ch5-preview-") as tmp:
        try:
            serve_root = _resolve_preview_root(args.project, args.ch5z, Path(tmp))
        except Exception as exc:
            print(json.dumps({"ok": False, "error": str(exc)}))
            return 1

        payload = {
            "ok": True,
            "source": "project" if args.project else "ch5z",
            "serveRoot": str(serve_root),
            "tlsAcceptUrl": tls_accept_url,
            "previewUrl": preview_url,
            "tokenProxyEnabled": use_token_proxy,
            "tokenProxyUrl": token_proxy_url,
            "ipIds": ipids,
            "panelUrls": panel_urls,
        }
        print(json.dumps(payload, indent=2), flush=True)
        if args.print_urls_only:
            return 0

        preview_bytes = _build_preview_html(args.host, args.port, args.room_id, ipids, panel_urls)

        class PreviewHandler(http.server.SimpleHTTPRequestHandler):
            def do_GET(self) -> None:  # noqa: N802
                req_path = urllib.parse.urlsplit(self.path).path
                if req_path == "/__preview.html":
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(preview_bytes)))
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    self.wfile.write(preview_bytes)
                    return
                if req_path == "/__token":
                    if not use_token_proxy:
                        self.send_error(404, "Token proxy not configured")
                        return
                    sec_fetch_site = (self.headers.get("Sec-Fetch-Site") or "").strip().lower()
                    req_origin = (self.headers.get("Origin") or "").strip().lower()
                    expected_origin = f"http://{args.listen_host}:{args.listen_port}".lower()
                    if sec_fetch_site == "cross-site" or (req_origin and req_origin != expected_origin):
                        self.send_error(403, "Cross-site token request denied")
                        return
                    try:
                        jwt_bytes = _fetch_crestron_ws_token(args.host, args.user, args.password_env).encode("utf-8")
                    except Exception as exc:
                        err_b = f"token_fetch_failed: {exc}".encode("utf-8")
                        self.send_response(502)
                        self.send_header("Content-Type", "text/plain; charset=utf-8")
                        self.send_header("Content-Length", str(len(err_b)))
                        self.send_header("Cache-Control", "no-store")
                        self.end_headers()
                        self.wfile.write(err_b)
                        return
                    self.send_response(200)
                    self.send_header("Content-Type", "text/plain; charset=utf-8")
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("Content-Length", str(len(jwt_bytes)))
                    self.end_headers()
                    self.wfile.write(jwt_bytes)
                    return
                super().do_GET()

            def log_message(self, fmt: str, *log_args: Any) -> None:
                sys.stderr.write(f"[preview] {fmt % log_args}\n")

        handler = functools.partial(PreviewHandler, directory=str(serve_root))
        server = http.server.ThreadingHTTPServer((args.listen_host, args.listen_port), handler)
        if args.open:
            webbrowser.open(preview_url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()
    return 0


def cmd_deploy(args: argparse.Namespace) -> int:
    ch5z = Path(args.ch5z).resolve()
    if not ch5z.is_file():
        print(json.dumps({"ok": False, "error": "ch5z_not_found", "path": str(ch5z)}))
        return 1

    if args.target == "touchscreen" and not args.skip_backup:
        if not args.backup_dir or not (Path(args.backup_dir) / "backup-manifest.json").is_file():
            print(json.dumps({
                "ok": False,
                "error": "backup_required",
                "message": "Touch screen deploy requires --backup-dir containing backup-manifest.json (or explicit --skip-backup).",
            }))
            return 2

    if args.method == "ch5-cli":
        cli = shutil.which("ch5-cli")
        if not cli:
            print(json.dumps({"ok": False, "error": "ch5_cli_not_found"}))
            return 1
        cmd = [cli, "deploy", "-H", args.host, "-t", args.target, str(ch5z)]
        if args.target in ("mobile", "controlsystem"):
            cmd.insert(2, "-p")
        if args.slow_mode:
            cmd.append("--slow-mode")
        proc = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=300)
        print(json.dumps({
            "ok": proc.returncode == 0,
            "method": "ch5-cli",
            "returnCode": proc.returncode,
            "outputTail": (proc.stdout + "\n" + proc.stderr).strip().splitlines()[-15:],
        }, indent=2))
        return 0 if proc.returncode == 0 else 1

    if args.target != "touchscreen":
        print(json.dumps({"ok": False, "error": "sftp_method_only_for_touchscreen"}))
        return 1

    client = _connect_paramiko(args.host, args.port, args.user, args.password_env)
    try:
        sftp = client.open_sftp()
        remote_path = f"/display/{ch5z.name}"
        sftp.put(str(ch5z), remote_path)
        sftp.close()
        load_out = _ssh_exec(client, "PROJECTLOAD")
    finally:
        client.close()

    print(json.dumps({
        "ok": True,
        "method": "sftp",
        "host": args.host,
        "remotePath": remote_path,
        "projectLoadOutput": load_out,
    }, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_env = sub.add_parser("env", help="Detect Construct install, SDK zip, bundled Node, ch5-cli, SSH")
    p_env.set_defaults(func=cmd_env)

    p_b = sub.add_parser("build", help="Compile project into .ch5z using Construct's bundled Node")
    p_b.add_argument("--project", required=True)
    p_b.add_argument("--install", action="store_true")
    p_b.add_argument("--node-dir")
    p_b.set_defaults(func=cmd_build)

    p_i = sub.add_parser("inspect-ch5z", help="Inspect .ch5z archive contents and embedded metadata")
    p_i.add_argument("ch5z")
    p_i.set_defaults(func=cmd_inspect)

    p_bk = sub.add_parser("backup-panel", help="Back up /display/* and panel state over SSH/SFTP")
    p_bk.add_argument("--host", required=True)
    p_bk.add_argument("--port", type=int, default=22)
    p_bk.add_argument("--user", required=True)
    p_bk.add_argument("--password-env", default="CRESTRON_PANEL_PASSWORD")
    p_bk.add_argument("--out", required=True)
    p_bk.set_defaults(func=cmd_backup_panel)

    p_pr = sub.add_parser("preview", help="Serve built project or .ch5z locally on PC against a live processor (WebXPanel)")
    p_pr.add_argument("--project", help="Project directory with dist/(prod|dev)/Shell")
    p_pr.add_argument("--ch5z", help="Compiled .ch5z archive to extract and serve unmodified")
    p_pr.add_argument("--host", required=True, help="Control processor IP/hostname")
    p_pr.add_argument("--port", type=int, default=49200, help="WebXPanel WSS port (default: 49200)")
    p_pr.add_argument("--ipids", default="0x11,0x12", help="Comma-separated hex IP-IDs (default: 0x11,0x12)")
    p_pr.add_argument("--room-id", default="", help="Optional VC-4 / room ID")
    p_pr.add_argument("--user", default="", help="Optional processor username to enable loopback /__token JWT proxy")
    p_pr.add_argument("--password-env", default="CRESTRON_PANEL_PASSWORD", help="Env var holding processor password for /__token")
    p_pr.add_argument("--listen-host", default="127.0.0.1")
    p_pr.add_argument("--listen-port", type=int, default=8088)
    p_pr.add_argument("--open", action="store_true", help="Open preview URL in default browser")
    p_pr.add_argument("--print-urls-only", action="store_true", help="Validate artifact and print URLs without serving")
    p_pr.set_defaults(func=cmd_preview)

    p_ex = sub.add_parser("export-pc", help="Export end-user PC desktop package (standalone portable or WebXPanel shortcut)")
    p_ex.add_argument("--project", help="Project directory with dist/(prod|dev)/Shell")
    p_ex.add_argument("--ch5z", help="Compiled .ch5z archive to bundle")
    p_ex.add_argument("--host", required=True, help="Control processor IP/hostname")
    p_ex.add_argument("--port", type=int, default=49200, help="WebXPanel WSS port (default: 49200)")
    p_ex.add_argument("--ipid", default="0x11", help="Hex IP-ID for the PC panel (default: 0x11)")
    p_ex.add_argument("--room-id", default="", help="Optional VC-4 / room ID")
    p_ex.add_argument("--name", help="Display/folder name for the exported package")
    p_ex.add_argument("--out", required=True, help="Output directory")
    p_ex.add_argument("--width", type=int, default=1280)
    p_ex.add_argument("--height", type=int, default=800)
    p_ex.add_argument("--listen-port", type=int, default=8765)
    p_ex.add_argument("--mode", choices=("standalone", "webxpanel"), default="standalone")
    p_ex.add_argument("--zip", action="store_true", help="Also emit a distributable .zip (standalone mode)")
    p_ex.set_defaults(func=cmd_export_pc)

    p_dp = sub.add_parser("deploy", help="Deploy .ch5z to touchscreen, mobile, or controlsystem")
    p_dp.add_argument("--ch5z", required=True)
    p_dp.add_argument("--target", choices=("touchscreen", "mobile", "controlsystem"), required=True)
    p_dp.add_argument("--host", required=True)
    p_dp.add_argument("--port", type=int, default=22)
    p_dp.add_argument("--user", default="admin")
    p_dp.add_argument("--password-env", default="CRESTRON_PANEL_PASSWORD")
    p_dp.add_argument("--backup-dir")
    p_dp.add_argument("--slow-mode", action="store_true")
    p_dp.add_argument("--method", choices=("sftp", "ch5-cli"), default="sftp")
    p_dp.add_argument("--skip-backup", action="store_true")
    p_dp.set_defaults(func=cmd_deploy)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
