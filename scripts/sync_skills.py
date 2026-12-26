#!/usr/bin/env python3
"""Idempotent updater for CrestronSkills directly from GitHub.

Stdlib-only (Python 3.10+). Downloads the repository zip archive from GitHub
(branch or tag), verifies extracted files against local directories via SHA-256,
removes orphaned files atomically, and records installed state in
<target>/.crestron-skills-state.json.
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

DEFAULT_REPO = "Infinity-Bridge/CrestronSkills"
DEFAULT_REF = "main"
STATE_FILENAME = ".crestron-skills-state.json"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def http_get(url: str, timeout: int = 45) -> bytes:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "CrestronSkills-Sync/2.0",
            "Cache-Control": "no-cache",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def download_repo_zip(repo: str, ref: str, is_tag: bool | None) -> tuple[bytes, str]:
    candidates: list[str] = []
    if is_tag is True:
        candidates.append(f"https://github.com/{repo}/archive/refs/tags/{ref}.zip")
    elif is_tag is False:
        candidates.append(f"https://github.com/{repo}/archive/refs/heads/{ref}.zip")
    elif ref.startswith("v") and len(ref) > 1 and ref[1].isdigit():
        candidates.append(f"https://github.com/{repo}/archive/refs/tags/{ref}.zip")
        candidates.append(f"https://github.com/{repo}/archive/refs/heads/{ref}.zip")
    else:
        candidates.append(f"https://github.com/{repo}/archive/refs/heads/{ref}.zip")
        candidates.append(f"https://github.com/{repo}/archive/refs/tags/{ref}.zip")

    last_err: Exception | None = None
    for url in candidates:
        try:
            return http_get(url), url
        except urllib.error.URLError as exc:
            last_err = exc
    raise RuntimeError(f"Failed downloading {repo}@{ref}: {last_err}")


def extract_skills_map(zip_bytes: bytes) -> dict[str, dict[str, bytes]]:
    skills: dict[str, dict[str, bytes]] = {}
    with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            parts = info.filename.replace("\\", "/").split("/")
            if len(parts) < 4 or parts[1] != "skills":
                continue
            skill_name = parts[2]
            rel_parts = parts[3:]
            if not skill_name or skill_name.startswith(".") or ".." in parts:
                continue
            if any(p in {"", ".", ".."} or p.startswith(".") or p == "__pycache__" for p in rel_parts):
                continue
            rel = "/".join(rel_parts)
            if rel.lower().endswith((".pyc", ".pyo")):
                continue
            skills.setdefault(skill_name, {})[rel] = zf.read(info)
    return {k: v for k, v in sorted(skills.items()) if "SKILL.md" in v}


def parse_version(skill_md: bytes) -> str:
    text = skill_md.decode("utf-8", errors="replace")
    for line in text.splitlines():
        if line.startswith("version:"):
            return line.split(":", 1)[1].strip().strip("\"'")
    return "0.0.0"


def compare_local(skill_dir: Path, files: dict[str, bytes]) -> tuple[bool, list[str]]:
    if not skill_dir.is_dir():
        return False, ["missing"]
    reasons: list[str] = []
    expected = set(files.keys())
    for rel, content in sorted(files.items()):
        fp = skill_dir / Path(*rel.split("/"))
        if not fp.is_file():
            reasons.append(f"missing:{rel}")
        elif sha256_file(fp) != sha256_bytes(content):
            reasons.append(f"diff:{rel}")
    for path in skill_dir.rglob("*"):
        if not path.is_file():
            continue
        if "__pycache__" in path.parts or path.suffix.lower() in {".pyc", ".pyo"}:
            continue
        rel = path.relative_to(skill_dir).as_posix()
        if rel not in expected:
            reasons.append(f"orphan:{rel}")
    return len(reasons) == 0, reasons


def install_skill_atomic(target_dir: Path, name: str, files: dict[str, bytes]) -> None:
    target_dir.mkdir(parents=True, exist_ok=True)
    skill_dir = target_dir / name
    with tempfile.TemporaryDirectory(prefix=f".{name}-", dir=str(target_dir)) as tmp_root:
        staged = Path(tmp_root) / name
        staged.mkdir(parents=True, exist_ok=True)
        staged_root = staged.resolve()
        for rel, content in files.items():
            out = (staged / Path(*rel.split("/"))).resolve()
            if staged_root not in out.parents:
                raise RuntimeError(f"Unsafe path rejected: {name}/{rel}")
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(content)
        backup = Path(tmp_root) / f"{name}.old"
        if skill_dir.exists():
            os.replace(skill_dir, backup)
        try:
            os.replace(staged, skill_dir)
        except Exception:
            if backup.exists() and not skill_dir.exists():
                os.replace(backup, skill_dir)
            raise


def load_state(target_dir: Path) -> dict[str, Any]:
    state_path = target_dir / STATE_FILENAME
    if not state_path.is_file():
        return {"schemaVersion": 2, "skills": {}}
    try:
        data = json.loads(state_path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("skills"), dict):
            return data
    except Exception:
        pass
    return {"schemaVersion": 2, "skills": {}}


def save_state(target_dir: Path, state: dict[str, Any]) -> None:
    target_dir.mkdir(parents=True, exist_ok=True)
    state_path = target_dir / STATE_FILENAME
    tmp = state_path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, state_path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Sync CrestronSkills directly from GitHub.")
    parser.add_argument("--repo", default=DEFAULT_REPO, help=f"GitHub owner/repo (default: {DEFAULT_REPO})")
    parser.add_argument("--ref", default=DEFAULT_REF, help=f"Branch or tag ref (default: {DEFAULT_REF})")
    parser.add_argument("--tag", action="store_true", help="Treat --ref strictly as a Git tag")
    parser.add_argument(
        "--target",
        default=str(Path.home() / ".agents" / "skills"),
        help="Destination skills directory (default: ~/.agents/skills)",
    )
    parser.add_argument("--skill", action="append", default=[], help="Skill name to sync (repeatable; default: all)")
    parser.add_argument("--check", action="store_true", help="Check for drift without modifying files (exit 1 if outdated)")
    args = parser.parse_args(argv)

    zip_bytes, source_url = download_repo_zip(args.repo, args.ref, True if args.tag else None)
    all_skills = extract_skills_map(zip_bytes)
    names = sorted(all_skills.keys())
    if args.skill:
        wanted = set(args.skill)
        missing = sorted(wanted - set(names))
        if missing:
            print(json.dumps({"ok": False, "error": "unknown_skills", "missing": missing}), file=sys.stderr)
            return 2
        names = [n for n in names if n in wanted]

    target_dir = Path(args.target).expanduser()
    state = load_state(target_dir)
    results: list[dict[str, Any]] = []
    outdated = False
    for name in names:
        files = all_skills[name]
        version = parse_version(files["SKILL.md"])
        ok, reasons = compare_local(target_dir / name, files)
        if ok:
            status = "up_to_date"
        elif args.check:
            status = "outdated"
            outdated = True
        else:
            install_skill_atomic(target_dir, name, files)
            status = "updated"
        results.append({"name": name, "version": version, "status": status, "reasons": reasons})
        if not args.check:
            state["skills"][name] = {
                "version": version,
                "ref": args.ref,
                "fileCount": len(files),
            }

    if not args.check:
        state["repo"] = args.repo
        state["ref"] = args.ref
        state["sourceUrl"] = source_url
        save_state(target_dir, state)

    print(json.dumps({"ok": True, "repo": args.repo, "ref": args.ref, "target": str(target_dir), "results": results}, indent=2))
    return 1 if (args.check and outdated) else 0


if __name__ == "__main__":
    raise SystemExit(main())
