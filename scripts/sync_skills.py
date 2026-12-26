#!/usr/bin/env python3
"""Idempotent updater for CrestronSkills from InfinityBridge Cloud /skills/* mirror.

Stdlib-only (Python 3.10+). Downloads versioned zip archives, verifies SHA-256
for archives and extracted files, removes orphaned files atomically, and tracks
installed versions in <target>/.crestron-skills-state.json.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import shutil
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from typing import Any

DEFAULT_BASE_URL = "https://infinity.homecontrol.cl"
STATE_FILENAME = ".crestron-skills-state.json"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def http_get(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "CrestronSkills-Sync/1.0",
            "Cache-Control": "no-cache",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def load_state(target_dir: Path) -> dict[str, Any]:
    state_path = target_dir / STATE_FILENAME
    if not state_path.is_file():
        return {"schemaVersion": 1, "skills": {}}
    try:
        data = json.loads(state_path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("skills"), dict):
            return data
    except Exception:
        pass
    return {"schemaVersion": 1, "skills": {}}


def save_state(target_dir: Path, state: dict[str, Any]) -> None:
    target_dir.mkdir(parents=True, exist_ok=True)
    state_path = target_dir / STATE_FILENAME
    tmp = state_path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, state_path)


def verify_local_skill(skill_dir: Path, remote_skill: dict[str, Any]) -> tuple[bool, list[str]]:
    if not skill_dir.is_dir():
        return False, ["missing"]
    reasons: list[str] = []
    expected_paths: set[str] = set()
    for entry in remote_skill.get("files", []):
        rel = entry["path"]
        expected_paths.add(rel)
        local_file = skill_dir / Path(*rel.split("/"))
        if not local_file.is_file():
            reasons.append(f"missing:{rel}")
        elif sha256_file(local_file) != entry["sha256"]:
            reasons.append(f"diff:{rel}")
    for path in skill_dir.rglob("*"):
        if not path.is_file():
            continue
        if "__pycache__" in path.parts or path.suffix.lower() in {".pyc", ".pyo"}:
            continue
        rel = path.relative_to(skill_dir).as_posix()
        if rel not in expected_paths:
            reasons.append(f"orphan:{rel}")
    return len(reasons) == 0, reasons


def safe_extract_skill_zip(zip_bytes: bytes, skill_name: str, dest_dir: Path) -> None:
    prefix = f"{skill_name}/"
    with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
        for info in zf.infolist():
            name = info.filename.replace("\\", "/")
            if not name.startswith(prefix) or name == prefix:
                continue
            rel = name[len(prefix) :]
            if not rel or rel.startswith("/") or ".." in rel.split("/") or "\x00" in rel:
                raise RuntimeError(f"Unsafe zip member rejected: {info.filename}")
            if info.is_dir():
                (dest_dir / Path(*rel.split("/"))).mkdir(parents=True, exist_ok=True)
                continue
            out_path = (dest_dir / Path(*rel.split("/"))).resolve()
            dest_root = dest_dir.resolve()
            if dest_root not in out_path.parents:
                raise RuntimeError(f"Zip slip rejected: {info.filename}")
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_bytes(zf.read(info))


def sync_one(base_url: str, remote_skill: dict[str, Any], target_dir: Path, check_only: bool) -> dict[str, Any]:
    name = remote_skill["name"]
    version = remote_skill["version"]
    skill_dir = target_dir / name
    ok, reasons = verify_local_skill(skill_dir, remote_skill)
    if ok:
        return {"name": name, "version": version, "status": "up_to_date", "reasons": []}
    if check_only:
        return {"name": name, "version": version, "status": "outdated", "reasons": reasons}

    zip_meta = remote_skill["archives"]["zip"]
    urls = [base_url.rstrip("/") + zip_meta["url"]]
    if zip_meta.get("latestUrl"):
        urls.append(base_url.rstrip("/") + zip_meta["latestUrl"])

    zip_bytes: bytes | None = None
    last_err: Exception | None = None
    for url in urls:
        try:
            zip_bytes = http_get(url)
            break
        except urllib.error.URLError as exc:
            last_err = exc
    if zip_bytes is None:
        raise RuntimeError(f"Failed downloading {name}: {last_err}")

    actual_sha = sha256_bytes(zip_bytes)
    if actual_sha != zip_meta["sha256"]:
        raise RuntimeError(
            f"SHA-256 mismatch for {name} v{version}: expected {zip_meta['sha256']}, got {actual_sha}"
        )

    target_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=f".{name}-", dir=str(target_dir)) as tmp_root:
        staged = Path(tmp_root) / name
        staged.mkdir(parents=True, exist_ok=True)
        safe_extract_skill_zip(zip_bytes, name, staged)
        ok_staged, staged_reasons = verify_local_skill(staged, remote_skill)
        if not ok_staged:
            raise RuntimeError(f"Extracted {name} failed verification: {staged_reasons}")
        backup = Path(tmp_root) / f"{name}.old"
        if skill_dir.exists():
            os.replace(skill_dir, backup)
        try:
            os.replace(staged, skill_dir)
        except Exception:
            if backup.exists() and not skill_dir.exists():
                os.replace(backup, skill_dir)
            raise

    return {"name": name, "version": version, "status": "updated", "reasons": reasons}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Sync CrestronSkills from InfinityBridge Cloud mirror.")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL, help=f"Mirror origin (default: {DEFAULT_BASE_URL})")
    parser.add_argument(
        "--target",
        default=str(Path.home() / ".agents" / "skills"),
        help="Destination skills directory (default: ~/.agents/skills)",
    )
    parser.add_argument("--skill", action="append", default=[], help="Skill name to sync (repeatable; default: all)")
    parser.add_argument("--check", action="store_true", help="Check for drift without modifying files (exit 1 if outdated)")
    args = parser.parse_args(argv)

    base_url = args.base_url.rstrip("/")
    target_dir = Path(args.target).expanduser()
    manifest = json.loads(http_get(f"{base_url}/skills/manifest.json").decode("utf-8"))
    skills = manifest.get("skills", [])
    if args.skill:
        wanted = set(args.skill)
        skills = [s for s in skills if s.get("name") in wanted]
        missing = sorted(wanted - {s.get("name") for s in skills})
        if missing:
            print(json.dumps({"ok": False, "error": "unknown_skills", "missing": missing}), file=sys.stderr)
            return 2

    state = load_state(target_dir)
    results: list[dict[str, Any]] = []
    outdated = False
    for remote in skills:
        res = sync_one(base_url, remote, target_dir, args.check)
        results.append(res)
        if res["status"] == "outdated":
            outdated = True
        if not args.check:
            state["skills"][remote["name"]] = {
                "version": remote["version"],
                "etag": remote["etag"],
                "zipSha256": remote["archives"]["zip"]["sha256"],
            }
    if not args.check:
        state["baseUrl"] = base_url
        save_state(target_dir, state)

    print(json.dumps({"ok": True, "target": str(target_dir), "results": results}, indent=2))
    return 1 if (args.check and outdated) else 0


if __name__ == "__main__":
    raise SystemExit(main())
