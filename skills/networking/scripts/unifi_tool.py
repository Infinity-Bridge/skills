#!/usr/bin/env python3
"""Stdlib-only CLI for Ubiquiti UniFi Network (Integration API v1 & Local Controller REST API).

Credentials come from environment variables only (never CLI flags):
  - UNIFI_API_KEY       : Official Local Integration API v1 or Site Manager Cloud Connector Proxy
  - UNIFI_USERNAME / UNIFI_PASSWORD : Local Controller REST API (required for port_overrides & poe-cycle)

Mutating commands default to --dry-run; pass --apply to execute.
"""
from __future__ import annotations

import argparse
import getpass
import http.cookiejar
import ipaddress
import json
import os
import re
import selectors
import socket
import ssl
import struct
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

SITE_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
PROFILE_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
MAC_RE = re.compile(r"^([0-9a-fA-F]{2}[:-]){5}[0-9a-fA-F]{2}$")
AVOIP_NAME_RE = re.compile(r"(avoip|nvx|nax|dante|aes67|qsys|q-sys|ndi|av[\s_-]?media)", re.IGNORECASE)
MGMT_NAME_RE = re.compile(r"(default|mgmt|management|infra)", re.IGNORECASE)
AP_MODEL_RE = re.compile(r"^(UAP|U6|U7|UK|UX|UWB)", re.IGNORECASE)
VAULT_DIR = Path.home() / ".unifi-skill" / "profiles"
DEFAULT_TIMEOUT = 20
UBNT_DISCOVERY_PORT = 10001
UBNT_DISCOVERY_PROBE = b"\x01\x00\x00\x00"
UBNT_OUIS = {
    "00:15:6d", "00:27:22", "04:18:d6", "18:e8:29", "1c:0b:8b", "1c:6a:1b",
    "24:5a:4c", "24:a4:3c", "28:70:4e", "44:d9:e7", "60:22:32", "68:72:51",
    "68:d7:9a", "70:a7:41", "74:83:c2", "74:ac:b9", "78:45:58", "78:8a:20",
    "80:2a:a8", "84:78:48", "94:2a:6f", "9c:05:d6", "ac:8b:a9", "b4:fb:e4",
    "d0:21:f9", "d8:b3:70", "dc:9f:db", "e0:63:da", "e4:38:83", "f0:9f:c2",
    "f4:92:bf", "fc:ec:da",
}
DOORBIRD_OUIS = {"1c:ca:e3"}


def eprint(msg: str) -> None:
    print(msg, file=sys.stderr)


def normalize_mac(mac: str) -> str:
    return mac.strip().lower().replace("-", ":")


def validate_host(host: str, allow_http: bool = False) -> str:
    parsed = urllib.parse.urlparse(host.strip().rstrip("/"))
    if parsed.scheme not in ({"https", "http"} if allow_http else {"https"}) or not parsed.netloc:
        raise ValueError(f"Invalid --host URL (use https://<console-ip-or-host>): {host!r}")
    return f"{parsed.scheme}://{parsed.netloc}{parsed.path}".rstrip("/")


def validate_site(site: str) -> str:
    if not SITE_RE.match(site):
        raise ValueError(f"Invalid site identifier: {site!r}")
    return site


def validate_profile(profile: str) -> str:
    if not PROFILE_RE.match(profile):
        raise ValueError(f"Invalid profile name (use A-Z, a-z, 0-9, -, _): {profile!r}")
    return profile


def _dpapi_protect(secret: str) -> str:
    ps = (
        "$ErrorActionPreference='Stop';"
        "$raw=[Console]::In.ReadToEnd();"
        "$sec=ConvertTo-SecureString -String $raw -AsPlainText -Force;"
        "[Console]::Out.Write((ConvertFrom-SecureString -SecureString $sec))"
    )
    res = subprocess.run(["powershell", "-NoProfile", "-Command", ps], input=secret, capture_output=True, text=True, check=True)
    return res.stdout.strip()


def _dpapi_unprotect(blob: str) -> str:
    ps = (
        "$ErrorActionPreference='Stop';"
        "$enc=[Console]::In.ReadToEnd().Trim();"
        "$sec=ConvertTo-SecureString $enc;"
        "$b=[Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec);"
        "try{[Console]::Out.Write([Runtime.InteropServices.Marshal]::PtrToStringBSTR($b))}"
        "finally{[Runtime.InteropServices.Marshal]::ZeroFreeBSTR($b)}"
    )
    res = subprocess.run(["powershell", "-NoProfile", "-Command", ps], input=blob, capture_output=True, text=True, check=True)
    return res.stdout


def _vault_store_secret(profile: str, field: str, secret: str) -> dict[str, str]:
    if sys.platform == "win32":
        return {"scheme": "dpapi", "blob": _dpapi_protect(secret)}
    if sys.platform == "darwin":
        svc = f"infinitybridge.unifi.{profile}.{field}"
        subprocess.run(["security", "add-generic-password", "-U", "-a", profile, "-s", svc, "-w", secret], check=True, capture_output=True)
        return {"scheme": "macos_keychain", "service": svc}
    return {"scheme": "file_0600", "value": secret}


def _vault_load_secret(profile: str, entry: Any) -> str:
    if not isinstance(entry, dict):
        return ""
    scheme = entry.get("scheme")
    if scheme == "dpapi" and sys.platform == "win32":
        return _dpapi_unprotect(str(entry.get("blob", "")))
    if scheme == "macos_keychain" and sys.platform == "darwin":
        svc = str(entry.get("service", ""))
        res = subprocess.run(["security", "find-generic-password", "-a", profile, "-s", svc, "-w"], capture_output=True, text=True, check=True)
        return res.stdout.rstrip("\r\n")
    if scheme == "file_0600":
        return str(entry.get("value", ""))
    return ""


def profile_path(profile: str, vault_dir: Path = VAULT_DIR) -> Path:
    name = validate_profile(profile)
    return vault_dir / f"{name}.json"


def save_profile_record(
    profile: str,
    host: str | None = None,
    site: str = "default",
    console_id: str | None = None,
    username: str | None = None,
    password: str | None = None,
    api_key: str | None = None,
    insecure: bool = False,
    vault_dir: Path = VAULT_DIR,
) -> dict[str, Any]:
    path = profile_path(profile, vault_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    rec: dict[str, Any] = {
        "profile": profile,
        "host": host or "",
        "site": validate_site(site),
        "console_id": console_id or "",
        "username": username or "",
        "insecure": bool(insecure),
        "secrets": {},
    }
    if password:
        rec["secrets"]["password"] = _vault_store_secret(profile, "password", password)
    if api_key:
        rec["secrets"]["api_key"] = _vault_store_secret(profile, "api_key", api_key)
    path.write_text(json.dumps(rec, indent=2), encoding="utf-8")
    if sys.platform != "win32":
        os.chmod(path, 0o600)
    return {
        "profile": profile,
        "path": str(path),
        "host": rec["host"],
        "site": rec["site"],
        "username": rec["username"],
        "has_password": "password" in rec["secrets"],
        "has_api_key": "api_key" in rec["secrets"],
        "storage": next((v.get("scheme") for v in rec["secrets"].values()), "none"),
    }


def load_profile_record(profile: str, vault_dir: Path = VAULT_DIR) -> dict[str, Any] | None:
    path = profile_path(profile, vault_dir)
    if not path.is_file():
        return None
    rec = json.loads(path.read_text(encoding="utf-8"))
    secrets = rec.get("secrets") or {}
    return {
        "profile": profile,
        "host": rec.get("host") or "",
        "site": rec.get("site") or "default",
        "console_id": rec.get("console_id") or "",
        "username": rec.get("username") or "",
        "insecure": bool(rec.get("insecure")),
        "password": _vault_load_secret(profile, secrets.get("password")),
        "api_key": _vault_load_secret(profile, secrets.get("api_key")),
    }


def list_profile_summaries(vault_dir: Path = VAULT_DIR) -> list[dict[str, Any]]:
    if not vault_dir.is_dir():
        return []
    out: list[dict[str, Any]] = []
    for fp in sorted(vault_dir.glob("*.json")):
        try:
            rec = json.loads(fp.read_text(encoding="utf-8"))
            secrets = rec.get("secrets") or {}
            out.append(
                {
                    "profile": rec.get("profile") or fp.stem,
                    "host": rec.get("host") or "",
                    "site": rec.get("site") or "default",
                    "console_id": rec.get("console_id") or "",
                    "username": rec.get("username") or "",
                    "has_password": "password" in secrets,
                    "has_api_key": "api_key" in secrets,
                    "storage": next((v.get("scheme") for v in secrets.values()), "none"),
                }
            )
        except Exception:
            continue
    return out


def parse_port_spec(spec: str) -> list[int]:
    ports: set[int] = set()
    for part in spec.split(","):
        token = part.strip()
        if not token:
            continue
        if "-" in token:
            a_str, b_str = token.split("-", 1)
            a, b = int(a_str), int(b_str)
            if a < 1 or b > 128 or a > b:
                raise ValueError(f"Invalid port range: {token!r}")
            ports.update(range(a, b + 1))
        else:
            p = int(token)
            if p < 1 or p > 128:
                raise ValueError(f"Invalid port index: {p}")
            ports.add(p)
    if not ports:
        raise ValueError("No valid port indices parsed")
    return sorted(ports)


def build_ssl_context(insecure: bool) -> ssl.SSLContext:
    if insecure:
        eprint("[WARN] TLS certificate verification disabled (--insecure). Use only on trusted local LAN.")
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        return ctx
    return ssl.create_default_context()


class UniFiClient:
    def __init__(
        self,
        host: str,
        site: str = "default",
        mode: str = "auto",
        console_id: str | None = None,
        insecure: bool = False,
        timeout: int = DEFAULT_TIMEOUT,
        api_key: str | None = None,
        username: str | None = None,
        password: str | None = None,
    ) -> None:
        self.host = host
        self.site = validate_site(site)
        self.console_id = console_id
        self.timeout = timeout
        self.ssl_ctx = build_ssl_context(insecure)
        self.api_key = (os.environ.get("UNIFI_API_KEY", "").strip() or (api_key or "").strip())
        self._username = (os.environ.get("UNIFI_USERNAME", "").strip() or (username or "").strip())
        self._password = (os.environ.get("UNIFI_PASSWORD", "") or (password or ""))
        self.mode = self._resolve_mode(mode)
        self.is_unifi_os = True
        self.csrf_token: str | None = None
        self.cookie_jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.cookie_jar),
            urllib.request.HTTPSHandler(context=self.ssl_ctx),
        )
        self._logged_in = False

    def _resolve_mode(self, mode: str) -> str:
        if mode in {"integration", "controller"}:
            return mode
        if self.console_id or (self.api_key and not self._username):
            return "integration"
        return "controller"

    @property
    def controller_prefix(self) -> str:
        return "/proxy/network" if self.is_unifi_os else ""

    @property
    def integration_base(self) -> str:
        if self.console_id:
            if not re.match(r"^[A-Za-z0-9:_-]{1,128}$", self.console_id):
                raise ValueError(f"Invalid --console-id: {self.console_id!r}")
            return f"https://api.ui.com/v1/connector/consoles/{self.console_id}/proxy/network/integration/v1"
        return f"{self.host}/proxy/network/integration/v1"

    def _request_json(
        self,
        method: str,
        url: str,
        payload: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> tuple[int, dict[str, str], Any]:
        req_headers = {"Accept": "application/json", "User-Agent": "InfinityBridge-UniFi-CLI/1.0"}
        if headers:
            req_headers.update(headers)
        data = None
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            req_headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, headers=req_headers, method=method)
        try:
            with self.opener.open(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                resp_headers = {k.lower(): v for k, v in resp.headers.items()}
                body = json.loads(raw) if raw.strip() else {}
                return resp.status, resp_headers, body
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"HTTP {exc.code} {method} {url}: {err_body[:400]}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"Network error {method} {url}: {exc.reason}") from exc

    def login_controller(self) -> None:
        if self._logged_in:
            return
        user = self._username
        pwd = self._password
        if not user:
            if not sys.stdin.isatty():
                raise RuntimeError("Missing UniFi credentials. Run 'python scripts/unifi_tool.py auth-save --profile default' in your local terminal (outside chat) or set UNIFI_USERNAME/UNIFI_PASSWORD.")
            user = input("UniFi local-only username: ").strip()
        if not pwd:
            if not sys.stdin.isatty():
                raise RuntimeError("Missing UniFi password. Run 'python scripts/unifi_tool.py auth-save --profile default' in your local terminal (outside chat) or set UNIFI_PASSWORD.")
            pwd = getpass.getpass("UniFi local-only password: ")

        for is_os, path in ((True, "/api/auth/login"), (False, "/api/login")):
            try:
                _, hdrs, _ = self._request_json("POST", f"{self.host}{path}", {"username": user, "password": pwd})
                self.is_unifi_os = is_os
                self.csrf_token = hdrs.get("x-csrf-token") or hdrs.get("x-updated-csrf-token")
                self._logged_in = True
                return
            except RuntimeError as exc:
                if is_os and ("HTTP 404" in str(exc) or "HTTP 405" in str(exc)):
                    continue
                raise

    def integration_req(self, method: str, rel_path: str, payload: dict[str, Any] | None = None) -> Any:
        if not self.api_key:
            raise RuntimeError("Set UNIFI_API_KEY env var for Official Integration API v1.")
        url = f"{self.integration_base}/{rel_path.lstrip('/')}"
        _, _, body = self._request_json(method, url, payload, headers={"X-API-Key": self.api_key})
        return body

    def controller_req(self, method: str, rel_path: str, payload: dict[str, Any] | None = None, v2: bool = False) -> Any:
        self.login_controller()
        base = f"{self.host}{self.controller_prefix}"
        url = f"{base}/v2/api/site/{self.site}/{rel_path.lstrip('/')}" if v2 else f"{base}/api/s/{self.site}/{rel_path.lstrip('/')}"
        hdrs = {"X-CSRF-Token": self.csrf_token} if (self.csrf_token and method != "GET") else {}
        _, resp_hdrs, body = self._request_json(method, url, payload, headers=hdrs)
        if resp_hdrs.get("x-csrf-token"):
            self.csrf_token = resp_hdrs["x-csrf-token"]
        return body

    def resolve_integration_site_id(self) -> str:
        res = self.integration_req("GET", "sites")
        items = res.get("data", []) if isinstance(res, dict) else []
        for s in items:
            if self.site in {s.get("id"), s.get("internalReference"), s.get("name")}:
                return str(s["id"])
        if len(items) == 1:
            return str(items[0]["id"])
        raise RuntimeError(f"Site {self.site!r} not found in Integration API /sites")


def resolve_vlan(networks: list[dict[str, Any]], selector: str) -> dict[str, Any]:
    sel = selector.strip()
    if sel.isdigit():
        vid = int(sel)
        for n in networks:
            n_vid = n.get("vlan") if n.get("vlan_enabled") or n.get("vlan") else 1
            if n_vid == vid:
                return n
            if vid == 1 and (n.get("attr_no_delete") or n.get("vlan") in (None, "", 0, 1)):
                return n
    for n in networks:
        if str(n.get("_id", "")) == sel or str(n.get("name", "")).lower() == sel.lower():
            return n
    raise ValueError(f"VLAN {selector!r} not found in site networkconf")


def resolve_switch(devices: list[dict[str, Any]], selector: str) -> dict[str, Any]:
    sel = selector.strip()
    sel_mac = normalize_mac(sel) if MAC_RE.match(sel) else None
    matches: list[dict[str, Any]] = []
    for d in devices:
        if d.get("type") not in {"usw", "udm", "uxg", "ugw"}:
            continue
        if sel_mac and normalize_mac(str(d.get("mac", ""))) == sel_mac:
            return d
        if str(d.get("_id", "")) == sel or str(d.get("name", "")).lower() == sel.lower():
            matches.append(d)
        elif sel.lower() in str(d.get("name", "")).lower() or sel.lower() in str(d.get("model", "")).lower():
            matches.append(d)
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        names = ", ".join(f"{m.get('name')} ({m.get('mac')})" for m in matches)
        raise ValueError(f"Ambiguous switch selector {selector!r}; matches: {names}")
    raise ValueError(f"Switch {selector!r} not found")


def detect_ap_ports(switch_dev: dict[str, Any], all_devices: list[dict[str, Any]]) -> set[int]:
    ap_macs = {
        normalize_mac(str(d.get("mac", "")))
        for d in all_devices
        if d.get("type") == "uap" or AP_MODEL_RE.match(str(d.get("model", "")))
    }
    ap_ports: set[int] = set()
    for row in switch_dev.get("lldp_table", []) or []:
        cid = normalize_mac(str(row.get("chassis_id", "")))
        sys_name = str(row.get("chassis_name", "")) + " " + str(row.get("chassis_descr", ""))
        pidx = row.get("local_port_idx")
        if isinstance(pidx, int) and (cid in ap_macs or re.search(r"\b(U6|U7|UAP|UniFi AP)\b", sys_name, re.I)):
            ap_ports.add(pidx)
    for p in switch_dev.get("port_table", []) or []:
        pidx = p.get("port_idx")
        if not isinstance(pidx, int):
            continue
        if re.search(r"\b(ap|u6|u7|wifi|wap)\b", str(p.get("name", "")), re.I):
            ap_ports.add(pidx)
    return ap_ports


def build_port_overrides(
    switch_dev: dict[str, Any],
    networks: list[dict[str, Any]],
    port_indices: list[int],
    native_vlan_selector: str,
    tagged_mode: str,
    allow_vlans: list[str] | None = None,
    poe_mode: str | None = None,
    port_name: str | None = None,
    all_devices: list[dict[str, Any]] | None = None,
    allow_uplink: bool = False,
    allow_avoip_on_ap: bool = False,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Build sanitized port_overrides with uplink, AP-AVoIP, and stale-ID guards."""
    valid_net_ids = {str(n["_id"]) for n in networks if n.get("_id")}
    native_net = resolve_vlan(networks, native_vlan_selector)
    native_id = str(native_net["_id"])
    avoip_ids = {str(n["_id"]) for n in networks if n.get("_id") and AVOIP_NAME_RE.search(str(n.get("name", "")))}
    mgmt_ids = {
        str(n["_id"])
        for n in networks
        if n.get("_id") and (n.get("attr_no_delete") or n.get("vlan") in (None, "", 0, 1) or MGMT_NAME_RE.search(str(n.get("name", ""))))
    }

    port_table_by_idx = {p.get("port_idx"): p for p in (switch_dev.get("port_table") or []) if isinstance(p.get("port_idx"), int)}
    ap_ports = detect_ap_ports(switch_dev, all_devices or [])

    excluded_ids: list[str] = []
    if tagged_mode == "block_all":
        forward, tv_mgmt = "native", "block_all"
    elif tagged_mode == "allow_all":
        forward, tv_mgmt = "all", "auto"
    elif tagged_mode == "custom":
        forward, tv_mgmt = "customize", "custom"
        allowed_ids = {native_id}
        for sel in (allow_vlans or []):
            allowed_ids.add(str(resolve_vlan(networks, sel)["_id"]))
        excluded_ids = sorted(nid for nid in valid_net_ids if nid not in allowed_ids)
    else:
        raise ValueError(f"Unsupported tagged mode: {tagged_mode!r}")

    effective_tagged = (
        set()
        if tagged_mode == "block_all"
        else (valid_net_ids - {native_id} if tagged_mode == "allow_all" else valid_net_ids - set(excluded_ids) - {native_id})
    )

    warnings: list[str] = []
    for pidx in port_indices:
        pinfo = port_table_by_idx.get(pidx, {})
        if pinfo.get("is_uplink") and not allow_uplink:
            if native_id not in mgmt_ids or tagged_mode == "block_all":
                raise ValueError(
                    f"Refusing to modify uplink port {pidx} (could cut off switch management). Re-run with --allow-uplink if intentional."
                )
        if pidx in ap_ports and not allow_avoip_on_ap:
            leaked = (effective_tagged | {native_id}) & avoip_ids
            if leaked:
                raise ValueError(
                    f"Refusing to expose AVoIP VLAN on AP port {pidx} (risk of multicast WiFi collapse). Exclude AVoIP or pass --allow-avoip-on-ap."
                )

    existing_by_idx: dict[int, dict[str, Any]] = {}
    purged_stale = 0
    for ov in switch_dev.get("port_overrides") or []:
        if not isinstance(ov, dict) or not isinstance(ov.get("port_idx"), int):
            continue
        cleaned = dict(ov)
        if isinstance(cleaned.get("excluded_networkconf_ids"), list):
            before = len(cleaned["excluded_networkconf_ids"])
            cleaned["excluded_networkconf_ids"] = [i for i in cleaned["excluded_networkconf_ids"] if i in valid_net_ids]
            purged_stale += before - len(cleaned["excluded_networkconf_ids"])
        existing_by_idx[cleaned["port_idx"]] = cleaned
    if purged_stale:
        warnings.append(f"Auto-purged {purged_stale} orphaned excluded_networkconf_ids to avoid api.err.InvalidExcludedNetworkConf.")

    for pidx in port_indices:
        entry = dict(existing_by_idx.get(pidx, {"port_idx": pidx}))
        entry["port_idx"] = pidx
        entry["setting_preference"] = "manual"
        entry["forward"] = forward
        entry["tagged_vlan_mgmt"] = tv_mgmt
        entry["native_networkconf_id"] = native_id
        if tagged_mode == "custom":
            entry["excluded_networkconf_ids"] = excluded_ids
        else:
            entry.pop("excluded_networkconf_ids", None)
        if poe_mode:
            entry["poe_mode"] = poe_mode
        if port_name:
            entry["name"] = port_name if len(port_indices) == 1 else f"{port_name}-{pidx}"
        existing_by_idx[pidx] = entry

    return [existing_by_idx[k] for k in sorted(existing_by_idx)], warnings


def parse_ubnt_tlv(packet: bytes, sender_ip: str = "") -> dict[str, Any] | None:
    """Parse Ubiquiti L2 Discovery v1/v2 TLV payload (UDP 10001)."""
    if len(packet) < 4:
        return None
    ver, cmd, total_len = struct.unpack("!BBH", packet[:4])
    if ver not in (1, 2) or cmd != 0 or len(packet) < 4 + total_len:
        return None
    info: dict[str, Any] = {"source_ip": sender_ip, "protocol_version": ver}
    pos, end = 4, 4 + total_len
    while pos + 3 <= end:
        t_type, t_len = struct.unpack("!BH", packet[pos : pos + 3])
        pos += 3
        if pos + t_len > end:
            break
        val = packet[pos : pos + t_len]
        pos += t_len
        if t_type == 0x01 and t_len == 6:
            info["mac"] = ":".join(f"{b:02x}" for b in val)
        elif t_type == 0x02 and t_len == 10:
            info.setdefault("mac", ":".join(f"{b:02x}" for b in val[:6]))
            info["ip"] = ".".join(str(b) for b in val[6:10])
        elif t_type == 0x03:
            info["firmware"] = val.decode("utf-8", errors="replace").strip("\x00")
        elif t_type == 0x0A and t_len == 4:
            info["uptime_s"] = struct.unpack("!I", val)[0]
        elif t_type == 0x0B:
            info["hostname"] = val.decode("utf-8", errors="replace").strip("\x00")
        elif t_type == 0x0C:
            info["model_short"] = val.decode("utf-8", errors="replace").strip("\x00")
        elif t_type == 0x14:
            info["model"] = val.decode("utf-8", errors="replace").strip("\x00")
    info.setdefault("ip", sender_ip)
    return info


def local_ipv4_addresses() -> list[str]:
    ips: set[str] = set()
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if ip and not ip.startswith("127.") and not ip.startswith("169.254."):
                ips.add(ip)
    except OSError:
        pass
    if not ips:
        ips.add("0.0.0.0")
    return sorted(ips)


def discover_l2_udp(timeout_s: float = 2.5, bind_ip: str | None = None) -> list[dict[str, Any]]:
    bind_ips = [bind_ip] if bind_ip else local_ipv4_addresses()
    found: dict[str, dict[str, Any]] = {}
    sel = selectors.DefaultSelector()
    sockets: list[tuple[socket.socket, str]] = []
    try:
        for bip in bind_ips:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                sock.bind((bip, 0))
                sock.setblocking(False)
                sock.sendto(UBNT_DISCOVERY_PROBE, ("255.255.255.255", UBNT_DISCOVERY_PORT))
                sel.register(sock, selectors.EVENT_READ, data=bip)
                sockets.append((sock, bip))
            except OSError:
                sock.close()
        deadline = time.monotonic() + max(0.5, min(timeout_s, 10.0))
        while sockets and time.monotonic() < deadline:
            remaining = max(0.05, deadline - time.monotonic())
            for key, _ in sel.select(timeout=min(0.25, remaining)):
                sock = key.fileobj  # type: ignore[assignment]
                bip = str(key.data)
                try:
                    data, (rip, _) = sock.recvfrom(4096)
                except OSError:
                    continue
                parsed = parse_ubnt_tlv(data, rip)
                if parsed:
                    parsed["discovered_via"] = bip
                    found[str(parsed.get("mac") or rip)] = parsed
    finally:
        sel.close()
        for sock, _ in sockets:
            sock.close()
    return sorted(found.values(), key=lambda x: str(x.get("ip", "")))


def parse_arp_by_ouis(arp_text: str, ouis: set[str], source_label: str) -> list[dict[str, str]]:
    matches: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    pattern = re.compile(r"(\d{1,3}(?:\.\d{1,3}){3}).*?((?:[0-9a-fA-F]{2}[:-]){5}[0-9a-fA-F]{2})")
    for line in arp_text.splitlines():
        m = pattern.search(line)
        if not m:
            continue
        ip_s, mac_s = m.group(1), normalize_mac(m.group(2))
        if mac_s[:8] in ouis and (ip_s, mac_s) not in seen:
            seen.add((ip_s, mac_s))
            matches.append({"ip": ip_s, "mac": mac_s, "oui": mac_s[:8], "source": source_label})
    return sorted(matches, key=lambda x: x["ip"])


def parse_arp_ubnt(arp_text: str) -> list[dict[str, str]]:
    return parse_arp_by_ouis(arp_text, UBNT_OUIS, "arp_oui")


def parse_arp_doorbird(arp_text: str) -> list[dict[str, str]]:
    return parse_arp_by_ouis(arp_text, DOORBIRD_OUIS, "arp_doorbird_oui")


def read_arp_text() -> str:
    try:
        proc = subprocess.run(["arp", "-a"], capture_output=True, timeout=5, check=False)
        return (proc.stdout or b"").decode("utf-8", errors="replace")
    except OSError:
        return ""


def discover_arp() -> list[dict[str, str]]:
    return parse_arp_ubnt(read_arp_text())


def cmd_auth_save(args: argparse.Namespace) -> dict[str, Any]:
    profile = validate_profile(args.profile)
    if args.from_env:
        host = args.host or os.environ.get("UNIFI_HOST", "").strip()
        username = os.environ.get("UNIFI_USERNAME", "").strip()
        password = os.environ.get("UNIFI_PASSWORD", "")
        api_key = os.environ.get("UNIFI_API_KEY", "").strip()
    else:
        if not sys.stdin.isatty():
            raise RuntimeError("auth-save requires an interactive local terminal (never enter passwords in AI chat). Run this command in your own terminal, or pass --from-env.")
        host = args.host or input("UniFi Console URL (e.g. https://192.168.1.1, leave blank for Cloud-only): ").strip()
        username = input("Local-Only Admin username (leave blank if using API key only): ").strip()
        password = getpass.getpass("Local-Only Admin password (hidden, blank to skip): ") if username else ""
        api_key = getpass.getpass("UniFi API Key (hidden, blank to skip): ").strip()
    if host:
        host = validate_host(host, allow_http=args.allow_http)
    if not password and not api_key:
        raise ValueError("Provide at least a local password or an API key.")
    return save_profile_record(
        profile=profile,
        host=host,
        site=args.site,
        console_id=args.console_id,
        username=username,
        password=password,
        api_key=api_key,
        insecure=args.insecure,
    )


def cmd_auth_delete(args: argparse.Namespace) -> dict[str, Any]:
    path = profile_path(args.profile)
    if not path.is_file():
        return {"profile": args.profile, "deleted": False, "reason": "not_found"}
    if sys.platform == "darwin":
        for field in ("password", "api_key"):
            subprocess.run(["security", "delete-generic-password", "-a", args.profile, "-s", f"infinitybridge.unifi.{args.profile}.{field}"], capture_output=True, check=False)
    path.unlink()
    return {"profile": args.profile, "deleted": True}


def cmd_discover(args: argparse.Namespace) -> dict[str, Any]:
    out: dict[str, Any] = {}
    if not args.cloud_only:
        arp_text = read_arp_text()
        out["l2_udp_10001"] = discover_l2_udp(timeout_s=args.timeout, bind_ip=args.bind_ip)
        out["arp_ubiquiti_oui"] = parse_arp_ubnt(arp_text)
        out["arp_doorbird_oui"] = parse_arp_doorbird(arp_text)
    if args.cloud or args.cloud_only:
        api_key = os.environ.get("UNIFI_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError("Set UNIFI_API_KEY env var for --cloud Site Manager discovery (unifi.ui.com/settings/api-keys).")
        req = urllib.request.Request(
            "https://api.ui.com/v1/hosts",
            headers={"X-API-Key": api_key, "Accept": "application/json", "User-Agent": "InfinityBridge-UniFi-CLI/1.0"},
        )
        with urllib.request.urlopen(req, timeout=DEFAULT_TIMEOUT, context=build_ssl_context(False)) as resp:
            out["cloud_hosts"] = json.loads(resp.read().decode("utf-8", errors="replace"))
    return out


def cmd_sites(client: UniFiClient, _args: argparse.Namespace) -> Any:
    if client.mode == "integration":
        return client.integration_req("GET", "sites")
    client.login_controller()
    _, _, body = client._request_json("GET", f"{client.host}{client.controller_prefix}/api/self/sites")
    return body.get("data", body)


def cmd_vlans(client: UniFiClient, _args: argparse.Namespace) -> Any:
    if client.mode == "integration":
        sid = client.resolve_integration_site_id()
        return client.integration_req("GET", f"sites/{sid}/networks")
    nets = client.controller_req("GET", "rest/networkconf").get("data", [])
    return [
        {
            "_id": n.get("_id"),
            "name": n.get("name"),
            "purpose": n.get("purpose"),
            "vlan": n.get("vlan", 1),
            "ip_subnet": n.get("ip_subnet"),
            "igmp_snooping": n.get("igmp_snooping"),
            "igmp_fastleave": n.get("igmp_fastleave"),
            "mdns_enabled": n.get("mdns_enabled"),
            "dhcpd_enabled": n.get("dhcpd_enabled"),
        }
        for n in nets
    ]


def cmd_devices(client: UniFiClient, _args: argparse.Namespace) -> Any:
    if client.mode == "integration":
        sid = client.resolve_integration_site_id()
        return client.integration_req("GET", f"sites/{sid}/devices")
    devs = client.controller_req("GET", "stat/device").get("data", [])
    out = []
    for d in devs:
        poe_ports = [p for p in (d.get("port_table") or []) if p.get("poe_enable")]
        poe_draw = round(sum(float(p.get("poe_power") or 0.0) for p in poe_ports), 2)
        out.append(
            {
                "_id": d.get("_id"),
                "name": d.get("name"),
                "model": d.get("model"),
                "type": d.get("type"),
                "mac": d.get("mac"),
                "ip": d.get("ip"),
                "version": d.get("version"),
                "stp_priority": d.get("stp_priority"),
                "poe_draw_w": poe_draw,
                "poe_budget_w": d.get("total_max_power"),
            }
        )
    return out


def cmd_ports(client: UniFiClient, args: argparse.Namespace) -> Any:
    nets = client.controller_req("GET", "rest/networkconf").get("data", [])
    net_by_id = {str(n.get("_id")): f"{n.get('name')} (VLAN {n.get('vlan', 1)})" for n in nets}
    devs = client.controller_req("GET", "stat/device").get("data", [])
    sw = resolve_switch(devs, args.switch)
    ov_by_idx = {o.get("port_idx"): o for o in (sw.get("port_overrides") or []) if isinstance(o, dict)}
    lldp_by_idx = {r.get("local_port_idx"): r for r in (sw.get("lldp_table") or []) if isinstance(r, dict)}
    rows = []
    for p in sw.get("port_table") or []:
        idx = p.get("port_idx")
        ov = ov_by_idx.get(idx, {})
        lldp = lldp_by_idx.get(idx, {})
        rows.append(
            {
                "port_idx": idx,
                "name": ov.get("name") or p.get("name"),
                "up": p.get("up"),
                "speed": p.get("speed"),
                "is_uplink": bool(p.get("is_uplink")),
                "native_vlan": net_by_id.get(str(ov.get("native_networkconf_id", "")), "default"),
                "tagged_vlan_mgmt": ov.get("tagged_vlan_mgmt", "auto"),
                "poe_mode": ov.get("poe_mode") or p.get("poe_mode"),
                "poe_w": p.get("poe_power"),
                "stp_state": p.get("stp_state"),
                "lldp_neighbor": lldp.get("chassis_name") or lldp.get("chassis_id"),
            }
        )
    return {"switch": sw.get("name"), "model": sw.get("model"), "mac": sw.get("mac"), "ports": rows}


def cmd_port_profiles(client: UniFiClient, _args: argparse.Namespace) -> Any:
    return client.controller_req("GET", "rest/portconf").get("data", [])


def cmd_clients(client: UniFiClient, args: argparse.Namespace) -> Any:
    if client.mode == "integration":
        sid = client.resolve_integration_site_id()
        return client.integration_req("GET", f"sites/{sid}/clients")
    sta = client.controller_req("GET", "stat/sta").get("data", [])
    out = []
    q = (args.query or "").lower()
    for c in sta:
        vlan = c.get("vlan")
        if args.vlan is not None and vlan != args.vlan:
            continue
        blob = f"{c.get('name','')} {c.get('hostname','')} {c.get('ip','')} {c.get('mac','')} {c.get('oui','')}".lower()
        if q and q not in blob:
            continue
        out.append(
            {
                "name": c.get("name") or c.get("hostname"),
                "ip": c.get("ip"),
                "mac": c.get("mac"),
                "oui": c.get("oui"),
                "vlan": vlan,
                "wired": bool(c.get("is_wired")),
                "sw_port": c.get("sw_port"),
                "sw_mac": c.get("sw_mac"),
                "essid": c.get("essid"),
                "rssi": c.get("rssi"),
            }
        )
    return out


def cmd_firewall(client: UniFiClient, _args: argparse.Namespace) -> Any:
    if client.mode == "integration":
        sid = client.resolve_integration_site_id()
        return {
            "zones": client.integration_req("GET", f"sites/{sid}/firewall/zones"),
            "policies": client.integration_req("GET", f"sites/{sid}/firewall/policies"),
        }
    zones = client.controller_req("GET", "firewall/zone", v2=True)
    policies = client.controller_req("GET", "firewall-policies", v2=True)
    return {"zones": zones, "policies": policies}


def cmd_export_snapshot(client: UniFiClient, args: argparse.Namespace) -> Any:
    if client.mode == "integration":
        sid = client.resolve_integration_site_id()
        snap = {
            "source": "integration_v1",
            "site": client.site,
            "networks": client.integration_req("GET", f"sites/{sid}/networks").get("data", []),
            "devices": client.integration_req("GET", f"sites/{sid}/devices").get("data", []),
            "wlans": client.integration_req("GET", f"sites/{sid}/wifi-broadcasts").get("data", []),
            "firewall_zones": client.integration_req("GET", f"sites/{sid}/firewall/zones").get("data", []),
            "firewall_policies": client.integration_req("GET", f"sites/{sid}/firewall/policies").get("data", []),
        }
    else:
        fw_zones: Any = []
        fw_policies: Any = []
        try:
            fw_zones = client.controller_req("GET", "firewall/zone", v2=True)
            fw_policies = client.controller_req("GET", "firewall-policies", v2=True)
        except RuntimeError:
            pass
        wlans = client.controller_req("GET", "rest/wlanconf").get("data", [])
        sanitized_wlans = [{k: v for k, v in w.items() if "passphrase" not in k.lower() and "secret" not in k.lower()} for w in wlans]
        snap = {
            "source": "controller_rest",
            "site": client.site,
            "networks": client.controller_req("GET", "rest/networkconf").get("data", []),
            "port_profiles": client.controller_req("GET", "rest/portconf").get("data", []),
            "devices": client.controller_req("GET", "stat/device").get("data", []),
            "users": client.controller_req("GET", "rest/user").get("data", []),
            "wlans": sanitized_wlans,
            "firewall_zones": fw_zones,
            "firewall_policies": fw_policies,
        }
    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(snap, indent=2), encoding="utf-8")
    return {"saved": str(out_path), "counts": {k: len(v) for k, v in snap.items() if isinstance(v, list)}}


def cmd_create_vlan(client: UniFiClient, args: argparse.Namespace) -> Any:
    if not (1 <= args.vlan_id <= 4094):
        raise ValueError("vlan-id must be 1..4094")
    iface = ipaddress.ip_interface(args.subnet)
    payload: dict[str, Any] = {
        "name": args.name,
        "purpose": args.purpose,
        "vlan_enabled": True,
        "vlan": args.vlan_id,
        "ip_subnet": str(iface),
        "dhcpd_enabled": args.dhcp == "on",
        "igmp_snooping": args.igmp_snooping == "on",
        "mdns_enabled": args.mdns == "on",
    }
    if not args.apply:
        return {"dry_run": True, "endpoint": "POST rest/networkconf", "payload": payload}
    return client.controller_req("POST", "rest/networkconf", payload)


def cmd_set_port(client: UniFiClient, args: argparse.Namespace) -> Any:
    port_indices = parse_port_spec(args.ports)
    nets = client.controller_req("GET", "rest/networkconf").get("data", [])
    devs = client.controller_req("GET", "stat/device").get("data", [])
    sw = resolve_switch(devs, args.switch)
    allow_list = [x.strip() for x in args.allow_vlans.split(",") if x.strip()] if args.allow_vlans else None
    new_overrides, warnings = build_port_overrides(
        switch_dev=sw,
        networks=nets,
        port_indices=port_indices,
        native_vlan_selector=args.native_vlan,
        tagged_mode=args.tagged,
        allow_vlans=allow_list,
        poe_mode=args.poe,
        port_name=args.name,
        all_devices=devs,
        allow_uplink=args.allow_uplink,
        allow_avoip_on_ap=args.allow_avoip_on_ap,
    )
    sw_id = sw["_id"]
    changed = [o for o in new_overrides if o["port_idx"] in set(port_indices)]
    if not args.apply:
        return {
            "dry_run": True,
            "switch": sw.get("name"),
            "endpoint": f"PUT rest/device/{sw_id}",
            "warnings": warnings,
            "changed_ports": changed,
        }
    res = client.controller_req("PUT", f"rest/device/{sw_id}", {"port_overrides": new_overrides})
    return {"applied": True, "switch": sw.get("name"), "warnings": warnings, "changed_ports": changed, "response_meta": res.get("meta")}


def build_fixed_ip_plan(
    mac: str,
    fixed_ip: str,
    vlan_selector: str,
    networks: list[dict[str, Any]],
    users: list[dict[str, Any]],
    name: str | None = None,
) -> dict[str, Any]:
    """Validate and construct UniFi rest/user DHCP reservation payload (PUT or POST)."""
    if not MAC_RE.match(mac.strip()):
        raise ValueError(f"Invalid MAC address: {mac!r}")
    norm_mac = normalize_mac(mac)
    ip_obj = ipaddress.IPv4Address(fixed_ip.strip())
    net = resolve_vlan(networks, vlan_selector)
    net_id = str(net["_id"])
    subnet_raw = net.get("ip_subnet")
    if isinstance(subnet_raw, str) and "/" in subnet_raw:
        vlan_cidr = ipaddress.ip_network(subnet_raw, strict=False)
        if ip_obj not in vlan_cidr:
            raise ValueError(f"Fixed IP {ip_obj} is outside target VLAN {net.get('name')} subnet ({vlan_cidr}).")
        gw_ip = ipaddress.ip_interface(subnet_raw).ip
        if ip_obj == gw_ip:
            raise ValueError(f"Fixed IP {ip_obj} conflicts with VLAN gateway IP ({gw_ip}).")

    existing_user = None
    for u in users:
        u_mac = normalize_mac(str(u.get("mac", "")))
        if u_mac == norm_mac:
            existing_user = u
        elif u.get("use_fixedip") and str(u.get("fixed_ip", "")).strip() == str(ip_obj):
            raise ValueError(f"Fixed IP {ip_obj} is already reserved for MAC {u_mac} ({u.get('name') or 'unnamed'}).")

    payload: dict[str, Any] = {"use_fixedip": True, "fixed_ip": str(ip_obj), "network_id": net_id}
    if name:
        payload["name"] = name
    if existing_user and existing_user.get("_id"):
        return {"method": "PUT", "endpoint": f"rest/user/{existing_user['_id']}", "mac": norm_mac, "vlan": net.get("name"), "payload": payload}
    payload["mac"] = norm_mac
    return {"method": "POST", "endpoint": "rest/user", "mac": norm_mac, "vlan": net.get("name"), "payload": payload}


def cmd_fixed_ips(client: UniFiClient, _args: argparse.Namespace) -> Any:
    nets = client.controller_req("GET", "rest/networkconf").get("data", [])
    net_by_id = {str(n.get("_id")): f"{n.get('name')} (VLAN {n.get('vlan', 1)})" for n in nets}
    users = client.controller_req("GET", "rest/user").get("data", [])
    return [
        {
            "_id": u.get("_id"),
            "name": u.get("name") or u.get("hostname"),
            "mac": u.get("mac"),
            "fixed_ip": u.get("fixed_ip"),
            "network": net_by_id.get(str(u.get("network_id", "")), u.get("network_id")),
            "oui": u.get("oui"),
        }
        for u in users
        if u.get("use_fixedip")
    ]


def cmd_set_fixed_ip(client: UniFiClient, args: argparse.Namespace) -> Any:
    nets = client.controller_req("GET", "rest/networkconf").get("data", [])
    users = client.controller_req("GET", "rest/user").get("data", [])
    plan = build_fixed_ip_plan(args.mac, args.ip, args.vlan, nets, users, name=args.name)
    if not args.apply:
        return {"dry_run": True, **plan}
    res = client.controller_req(plan["method"], plan["endpoint"], plan["payload"])
    return {"applied": True, **plan, "response_meta": res.get("meta")}


def cmd_poe_cycle(client: UniFiClient, args: argparse.Namespace) -> Any:
    if not (1 <= args.port <= 128):
        raise ValueError("port must be 1..128")
    devs = client.controller_req("GET", "stat/device").get("data", [])
    sw = resolve_switch(devs, args.switch)
    payload = {"cmd": "power-cycle", "mac": normalize_mac(str(sw["mac"])), "port_idx": args.port}
    if not args.apply:
        return {"dry_run": True, "switch": sw.get("name"), "endpoint": "POST cmd/devmgr", "payload": payload}
    return client.controller_req("POST", "cmd/devmgr", payload)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Ubiquiti UniFi Network CLI (Discovery, Encrypted OS Vault, Integration API v1 & Controller REST API)")
    p.add_argument("--profile", help="Saved encrypted OS vault profile name (from 'auth-save', or UNIFI_PROFILE env)")
    p.add_argument("--host", help="Console URL, e.g. https://192.168.1.1 (optional if stored in --profile or using 'discover')")
    p.add_argument("--site", help="UniFi site slug or ID (default: profile site or 'default')")
    p.add_argument("--mode", choices=["auto", "integration", "controller"], default="auto")
    p.add_argument("--console-id", help="Site Manager Cloud Connector consoleId (uses api.ui.com)")
    p.add_argument("--insecure", action="store_true", help="Disable TLS cert verification for self-signed local consoles")
    p.add_argument("--allow-http", action="store_true", help="Allow http:// URLs (testing only)")

    sub = p.add_subparsers(dest="cmd", required=True)
    sp_as = sub.add_parser("auth-save", help="Save credentials securely into OS vault (Windows DPAPI / macOS Keychain) outside AI chat")
    sp_as.add_argument("--profile", default="default", help="Profile name (e.g. default, casa-norte)")
    sp_as.add_argument("--from-env", action="store_true", help="Import UNIFI_HOST/USERNAME/PASSWORD/API_KEY from current shell env")

    sub.add_parser("auth-list", help="List saved vault profiles (metadata only; never prints secrets)")

    sp_ad = sub.add_parser("auth-delete", help="Delete a saved encrypted vault profile")
    sp_ad.add_argument("--profile", required=True)

    sp_disc = sub.add_parser("discover", help="Find Ubiquiti UniFi gear on LAN (UDP 10001 + ARP OUI) or Cloud (--cloud)")
    sp_disc.add_argument("--timeout", type=float, default=2.5, help="UDP 10001 listen timeout seconds (default: 2.5)")
    sp_disc.add_argument("--bind-ip", default=None, help="Specific local interface IP (default: auto-scan all active IPv4 interfaces)")
    sp_disc.add_argument("--cloud", action="store_true", help="Also list remote consoles via api.ui.com/v1/hosts (UNIFI_API_KEY)")
    sp_disc.add_argument("--cloud-only", action="store_true", help="Only query api.ui.com/v1/hosts")

    sub.add_parser("sites", help="List sites")
    sub.add_parser("vlans", help="List VLANs/networks")
    sub.add_parser("devices", help="List switches, gateways, APs")

    sp_ports = sub.add_parser("ports", help="Inspect switch ports, VLANs, PoE & LLDP")
    sp_ports.add_argument("--switch", required=True, help="Switch name, model substring, MAC, or _id")

    sub.add_parser("port-profiles", help="List switch port profiles (rest/portconf)")

    sp_cli = sub.add_parser("clients", help="List active clients")
    sp_cli.add_argument("--vlan", type=int)
    sp_cli.add_argument("--query")

    sub.add_parser("firewall", help="List Zone-Based Firewall zones & policies")

    sp_snap = sub.add_parser("export-snapshot", help="Export sanitized read-only site JSON snapshot for network_audit.py")
    sp_snap.add_argument("--out", required=True, help="Output JSON path")

    sp_vlan = sub.add_parser("create-vlan", help="Create a VLAN (dry-run unless --apply)")
    sp_vlan.add_argument("--name", required=True)
    sp_vlan.add_argument("--vlan-id", type=int, required=True)
    sp_vlan.add_argument("--subnet", required=True, help="Gateway CIDR, e.g. 10.20.0.1/24")
    sp_vlan.add_argument("--purpose", choices=["corporate", "guest", "vlan-only"], default="corporate")
    sp_vlan.add_argument("--igmp-snooping", choices=["on", "off"], default="off")
    sp_vlan.add_argument("--mdns", choices=["on", "off"], default="on")
    sp_vlan.add_argument("--dhcp", choices=["on", "off"], default="on")
    sp_vlan.add_argument("--apply", action="store_true")

    sp_set = sub.add_parser("set-port", help="Assign native/tagged VLANs & PoE to switch ports (dry-run unless --apply)")
    sp_set.add_argument("--switch", required=True)
    sp_set.add_argument("--ports", required=True, help="Port list/ranges, e.g. 1-8,12")
    sp_set.add_argument("--native-vlan", required=True, help="VLAN ID, name, or _id")
    sp_set.add_argument("--tagged", choices=["block_all", "allow_all", "custom"], required=True)
    sp_set.add_argument("--allow-vlans", help="CSV of allowed tagged VLAN IDs/names (when --tagged custom)")
    sp_set.add_argument("--poe", choices=["auto", "off", "passthrough", "pasv24"])
    sp_set.add_argument("--name", help="Port label prefix")
    sp_set.add_argument("--allow-uplink", action="store_true", help="Override uplink safety guard")
    sp_set.add_argument("--allow-avoip-on-ap", action="store_true", help="Override AP AVoIP leakage guard")
    sp_set.add_argument("--apply", action="store_true")

    sp_poe = sub.add_parser("poe-cycle", help="Power-cycle a PoE switch port (dry-run unless --apply)")
    sp_poe.add_argument("--switch", required=True)
    sp_poe.add_argument("--port", type=int, required=True)
    sp_poe.add_argument("--apply", action="store_true")

    sub.add_parser("fixed-ips", help="List UniFi DHCP reservations (fixed IPs)")

    sp_fip = sub.add_parser("set-fixed-ip", help="Create/update a UniFi DHCP reservation by MAC (ideal for DoorBird/Crestron/Lutron; dry-run unless --apply)")
    sp_fip.add_argument("--mac", required=True, help="Client MAC address, e.g. 1c:ca:e3:aa:bb:cc")
    sp_fip.add_argument("--ip", required=True, help="Reserved IPv4 address inside target VLAN subnet")
    sp_fip.add_argument("--vlan", required=True, help="Target VLAN ID, name, or _id")
    sp_fip.add_argument("--name", help="Client display name, e.g. DoorBird-Porton")
    sp_fip.add_argument("--apply", action="store_true")
    return p


DISPATCH = {
    "sites": cmd_sites,
    "vlans": cmd_vlans,
    "devices": cmd_devices,
    "ports": cmd_ports,
    "port-profiles": cmd_port_profiles,
    "clients": cmd_clients,
    "firewall": cmd_firewall,
    "export-snapshot": cmd_export_snapshot,
    "create-vlan": cmd_create_vlan,
    "set-port": cmd_set_port,
    "poe-cycle": cmd_poe_cycle,
    "fixed-ips": cmd_fixed_ips,
    "set-fixed-ip": cmd_set_fixed_ip,
}


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.cmd == "auth-save":
            args.site = args.site or "default"
            print(json.dumps(cmd_auth_save(args), indent=2))
            return 0
        if args.cmd == "auth-list":
            print(json.dumps(list_profile_summaries(), indent=2))
            return 0
        if args.cmd == "auth-delete":
            print(json.dumps(cmd_auth_delete(args), indent=2))
            return 0

        prof_name = args.profile or os.environ.get("UNIFI_PROFILE", "").strip() or None
        prof = load_profile_record(prof_name) if prof_name else load_profile_record("default")
        if prof_name and prof is None:
            raise ValueError(f"Profile {prof_name!r} not found. Run 'auth-save --profile {prof_name}' in your local terminal.")

        if args.cmd == "discover":
            if prof and prof.get("api_key") and not os.environ.get("UNIFI_API_KEY"):
                os.environ["UNIFI_API_KEY"] = prof["api_key"]
            print(json.dumps(cmd_discover(args), indent=2))
            return 0

        eff_host = args.host or (prof.get("host") if prof else "") or ""
        eff_console = args.console_id or (prof.get("console_id") if prof else "") or None
        eff_site = args.site or (prof.get("site") if prof else "default") or "default"
        eff_insecure = bool(args.insecure or (prof.get("insecure") if prof else False))

        if not eff_host and not eff_console:
            raise ValueError("--host (or --profile / --console-id) is required; run 'discover' to find UniFi consoles.")
        host = validate_host(eff_host, allow_http=args.allow_http) if eff_host else "https://api.ui.com"
        client = UniFiClient(
            host=host,
            site=eff_site,
            mode=args.mode,
            console_id=eff_console,
            insecure=eff_insecure,
            api_key=prof.get("api_key") if prof else None,
            username=prof.get("username") if prof else None,
            password=prof.get("password") if prof else None,
        )
        result = DISPATCH[args.cmd](client, args)
        print(json.dumps(result, indent=2))
        return 0
    except Exception as exc:
        eprint(f"[ERROR] {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
