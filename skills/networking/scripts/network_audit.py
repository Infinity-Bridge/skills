#!/usr/bin/env python3
"""Offline UniFi AV/Automation Compliance Auditor, Blueprint Generator & Protocol Lookup CLI.

Stdlib Python 3.10+ only. Zero external dependencies.
"""
from __future__ import annotations

import argparse
import ipaddress
import json
import re
import sys
from pathlib import Path
from typing import Any

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "equipment-protocols.json"
DM_NAX_INTERNAL_NET = ipaddress.ip_network("10.10.10.0/24")
DANTE_AES67_NET = ipaddress.ip_network("239.69.0.0/16")

AVOIP_RE = re.compile(r"(avoip|nvx|nax|dante|aes67|qsys|q-sys|ndi|av[\s_-]?media)", re.IGNORECASE)
CONTROL_RE = re.compile(r"(control|automation|crestron|lutron|lighting)", re.IGNORECASE)
GUEST_RE = re.compile(r"(guest|visitor|hotspot)", re.IGNORECASE)
AP_MODEL_RE = re.compile(r"^(UAP|U6|U7|UK|UX|UWB)", re.IGNORECASE)
UDM_SWITCH_RE = re.compile(r"^(UDM|UDMPRO|UDMSE|UDMPM|UDM-Pro|UDM-SE)", re.IGNORECASE)
FLEX_MINI_RE = re.compile(r"USW-?Flex-?Mini|USMINI", re.IGNORECASE)
PRO_AV_SUPPORTED_RE = re.compile(
    r"^(EAV|ECS|USW-?Enterprise|USW-?Pro|USWPro|USW-?AGG-?PRO|USW-?Pro-?Aggregation)",
    re.IGNORECASE,
)


def load_catalog(path: Path = DATA_PATH) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def normalize_mac(mac: str) -> str:
    return mac.strip().lower().replace("-", ":")


def audit_snapshot(snap: dict[str, Any]) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []

    def add(severity: str, check: str, target: str, message: str, fix: str) -> None:
        findings.append({"severity": severity, "check": check, "target": target, "message": message, "fix": fix})

    networks: list[dict[str, Any]] = snap.get("networks") or []
    devices: list[dict[str, Any]] = snap.get("devices") or []
    wlans: list[dict[str, Any]] = snap.get("wlans") or []

    valid_net_ids = {str(n.get("_id")) for n in networks if n.get("_id")}
    net_by_id = {str(n.get("_id")): n for n in networks if n.get("_id")}
    avoip_ids = {nid for nid, n in net_by_id.items() if AVOIP_RE.search(str(n.get("name", "")))}
    control_ids = {nid for nid, n in net_by_id.items() if CONTROL_RE.search(str(n.get("name", "")))}

    ap_macs = {
        normalize_mac(str(d.get("mac", "")))
        for d in devices
        if d.get("type") == "uap" or AP_MODEL_RE.match(str(d.get("model", "")))
    }

    # 1. VLAN-level multicast & mDNS checks
    for n in networks:
        name = str(n.get("name", "unnamed"))
        vid = n.get("vlan", 1)
        nid = str(n.get("_id", ""))
        igmp = bool(n.get("igmp_snooping"))
        fastleave = n.get("igmp_fastleave")
        mdns = bool(n.get("mdns_enabled"))
        subnet_raw = n.get("ip_subnet")
        if isinstance(subnet_raw, str) and "/" in subnet_raw:
            try:
                vlan_net = ipaddress.ip_network(subnet_raw, strict=False)
                if isinstance(vlan_net, ipaddress.IPv4Network) and vlan_net.overlaps(DM_NAX_INTERNAL_NET):
                    add("CRITICAL", "DM_NAX_INTERNAL_SUBNET_CONFLICT", f"{name} (VLAN {vid}, {subnet_raw})", "Subnet overlaps 10.10.10.0/24 reserved internally by Crestron DM NAX bridging (causes routing loops/drops).", "Renumber this VLAN away from 10.10.10.0/24 (e.g. 10.20.0.0/24, 10.30.0.0/24).")
            except ValueError:
                pass
        if nid in avoip_ids:
            if not igmp:
                add("CRITICAL", "AVOIP_IGMP_SNOOPING_OFF", f"{name} (VLAN {vid})", "IGMP Snooping is OFF on AVoIP VLAN (multicast will flood all ports).", "Enable IGMP Snooping + manual single IGMP Querier + Fast Leave on AVoIP VLAN.")
            if fastleave is False:
                add("WARN", "AVOIP_FAST_LEAVE_OFF", f"{name} (VLAN {vid})", "IGMP Fast Leave is OFF on AVoIP VLAN (causes 10-15s NVX switching blanking).", "Enable IGMP Fast Leave on AVoIP endpoint ports.")
            if mdns:
                add("WARN", "AVOIP_MDNS_ENABLED", f"{name} (VLAN {vid})", "mDNS Proxy is enabled on AVoIP VLAN (risks cross-VLAN bleed impacting PTPv2).", "Exclude AVoIP VLAN from Gateway mDNS Proxy.")
        elif nid in control_ids:
            if igmp and not n.get("igmp_querier_switches"):
                add("WARN", "CONTROL_LUTRON_IGMP_SNOOPING", f"{name} (VLAN {vid})", "IGMP Snooping is ON on Control/Lutron VLAN without an explicit Querier (breaks Lutron 224.0.37.42 UDP 2647 & mDNS).", "Disable IGMP Snooping on pure Control/Lutron VLAN, or configure a manual IGMP Querier + forward unknown multicast.")

    # 2. Switch RSTP, hardware suitability, AP AVoIP leakage, PoE, Port Isolation, stale IDs
    switches = [d for d in devices if d.get("type") == "usw"]
    stp_priorities = [d.get("stp_priority") for d in switches if d.get("stp_priority") is not None]
    if len(switches) >= 2 and stp_priorities and all(int(p) == 32768 for p in stp_priorities):
        add("WARN", "RSTP_PRIORITY_FLAT", "Site Switches", "All switches are at default RSTP priority 32768 (risk of random root election / Sonos takeover).", "Set deterministic RSTP priorities: Core 4096, Distribution 8192, Access 16384+.")

    for d in devices:
        dname = str(d.get("name") or d.get("model") or d.get("mac") or "device")
        model = str(d.get("model") or "")
        dtype = str(d.get("type") or "")
        overrides = {o.get("port_idx"): o for o in (d.get("port_overrides") or []) if isinstance(o, dict)}
        lldp_by_port = {r.get("local_port_idx"): r for r in (d.get("lldp_table") or []) if isinstance(r, dict)}

        # Check orphaned excluded_networkconf_ids
        stale_ports = []
        for idx, ov in overrides.items():
            excl = ov.get("excluded_networkconf_ids")
            if isinstance(excl, list) and any(i not in valid_net_ids for i in excl):
                stale_ports.append(idx)
        if stale_ports:
            add("WARN", "ORPHANED_EXCLUDED_VLANS", dname, f"Ports {stale_ports} reference deleted VLAN IDs in excluded_networkconf_ids (causes HTTP 400 api.err.InvalidExcludedNetworkConf on API updates).", "Re-apply ports with unifi_tool.py set-port (auto-purges stale IDs).")

        # Check PoE headroom
        budget = d.get("total_max_power")
        port_table = d.get("port_table") or []
        if isinstance(budget, (int, float)) and budget > 0 and port_table:
            draw = sum(float(p.get("poe_power") or 0.0) for p in port_table if p.get("poe_enable"))
            pct = (draw / float(budget)) * 100.0
            if pct >= 90.0:
                add("CRITICAL", "POE_BUDGET_CRITICAL", dname, f"PoE utilization is {draw:.1f}W / {budget:.1f}W ({pct:.0f}% — brownout risk).", "Offload PoE+ / PoE++ gear or enable LLDP-MED for Crestron TSW panels.")
            elif pct >= 80.0:
                add("WARN", "POE_BUDGET_HIGH", dname, f"PoE utilization is {draw:.1f}W / {budget:.1f}W ({pct:.0f}% — below 20% headroom target).", "Maintain 20-30% PoE headroom; verify LLDP-MED is ON.")

        # Check Flex-Mini in AV/infra role
        if FLEX_MINI_RE.search(model):
            add("WARN", "FLEX_MINI_HARDWARE_LIMIT", dname, f"{model} lacks STP/RSTP, LACP, and custom multi-VLAN trunks.", "Do not use USW-Flex-Mini in AV racks, AP uplinks, or loop-risk zones.")

        # Check UDM built-in switch carrying AVoIP
        uses_avoip = False
        for p in port_table:
            idx = p.get("port_idx")
            ov = overrides.get(idx, {})
            native_id = str(ov.get("native_networkconf_id") or "")
            tv_mgmt = str(ov.get("tagged_vlan_mgmt") or "auto")
            excl_set = set(ov.get("excluded_networkconf_ids") or [])

            if native_id in avoip_ids or (avoip_ids and tv_mgmt == "custom" and bool(avoip_ids - excl_set)):
                uses_avoip = True

            # Detect AP port
            lldp = lldp_by_port.get(idx, {})
            cid = normalize_mac(str(lldp.get("chassis_id") or ""))
            is_ap_port = cid in ap_macs or bool(re.search(r"\b(ap|u6|u7|wifi|wap)\b", str(ov.get("name") or p.get("name") or ""), re.I))
            if is_ap_port and avoip_ids:
                allows_avoip = (
                    native_id in avoip_ids
                    or tv_mgmt in {"auto", "all"}
                    or (tv_mgmt == "custom" and bool(avoip_ids - excl_set))
                )
                if allows_avoip:
                    add("CRITICAL", "AP_TRUNK_AVOIP_LEAKAGE", f"{dname} port {idx}", "AP-facing port allows AVoIP VLAN (multicast will flood WiFi and collapse AP airtime).", "Set Tagged VLAN Management = Custom on AP ports and exclude AVoIP VLAN.")

            # Port Isolation on Control/AVoIP/AP ports
            if ov.get("isolation") is True and (native_id in control_ids or native_id in avoip_ids or is_ap_port):
                add("CRITICAL", "PORT_ISOLATION_ON_AV_PORT", f"{dname} port {idx}", "Port Isolation is enabled on a Control/AVoIP/AP port (blocks L2 Lutron 224.0.37.42, Crestron CIP, and roaming).", "Disable Port Isolation on all Control, AVoIP, and AP ports.")

        if UDM_SWITCH_RE.match(model) and uses_avoip:
            add("CRITICAL", "UDM_BUILTIN_SWITCH_AVOIP", dname, f"AVoIP VLAN assigned on {model} built-in 8-port switch (1 Gbps shared CPU uplink, no LACP/enterprise STP).", "Move AVoIP and Core switching to an external USW Pro / Pro Max / Enterprise switch via 10G SFP+.")

        if dtype == "usw" and uses_avoip and not PRO_AV_SUPPORTED_RE.match(model):
            add("WARN", "AVOIP_UNSUPPORTED_SWITCH_MODEL", dname, f"Switch model {model} carries AVoIP VLAN but is not in Ubiquiti's Pro AV supported switch list.", "Use USW Pro / Pro Max / Pro HD / Pro XG / Enterprise / EAV / Pro Aggregation for AVoIP QoS & IGMP Querier.")

        # Check Wireless Meshing on APs
        if dtype == "uap" and d.get("mesh_sta_vap_enabled") is True:
            add("WARN", "WIFI_MESHING_ENABLED", dname, "Wireless Meshing is enabled on AP (risk of wired-to-wireless STP loops when APs are hardwired).", "Disable Wireless Meshing globally if all APs are hardwired.")

    # 3. WiFi SSID checks
    for w in wlans:
        sname = str(w.get("name") or "SSID")
        if w.get("enabled") is False:
            continue
        is_guest = bool(w.get("is_guest")) or bool(GUEST_RE.search(sname))
        if not is_guest:
            if w.get("bc_filter_enabled") is True:
                add("CRITICAL", "WIFI_MULTICAST_BROADCAST_CONTROL", sname, "Multicast & Broadcast Control is ON on non-Guest SSID (blocks Crestron, Lutron, Sonos, AirPlay discovery).", "Disable Multicast & Broadcast Control on Main/Control/IoT SSIDs.")
            if w.get("l2_isolation") is True:
                add("CRITICAL", "WIFI_CLIENT_ISOLATION", sname, "Client Device Isolation is ON on non-Guest SSID (breaks local app/AirPlay/Sonos peer traffic).", "Disable Client Device Isolation on Main/Control/IoT SSIDs.")
        else:
            guest_net = net_by_id.get(str(w.get("networkconf_id") or ""))
            if guest_net and guest_net.get("mdns_enabled") and w.get("bc_filter_enabled") is True:
                add("WARN", "GUEST_AIRPLAY_BLOCKED_BY_BC_FILTER", sname, "Guest VLAN has mDNS Proxy ON (for AirPlay/Spotify to NAX) but SSID Multicast & Broadcast Control is ON (drops mDNS announcements).", "Disable Multicast & Broadcast Control on Guest SSID while keeping Client Device Isolation ON.")
        if w.get("minrssi_enabled") is True:
            add("WARN", "WIFI_MIN_RSSI_ENABLED", sname, "Minimum RSSI is enabled (forced de-auths drop Crestron CIP sockets and cause reconnect loops).", "Disable Minimum RSSI; tune 2.4/5 GHz Tx power and 802.11v instead.")
        if CONTROL_RE.search(sname):
            if w.get("uapsd_enabled") is True:
                add("WARN", "WIFI_CONTROL_UAPSD_ON", sname, "UAPSD power save is ON on Control SSID (can drop Crestron TST-1080 CIP keepalives).", "Disable UAPSD on dedicated Control SSID.")
            if w.get("pmf_mode") == "required" or w.get("wpa3_support") is True:
                add("WARN", "WIFI_CONTROL_WPA3_PMF", sname, "WPA3/PMF enabled on Control SSID (can break legacy touchpanels / TST-1080 onboarding).", "Use WPA2-Personal (AES) with PMF Disabled on Control/IoT SSIDs.")

    # 4. DoorBird DHCP-only fixed IP check (if clients/users included in snapshot)
    for c in (snap.get("clients") or []) + (snap.get("users") or []):
        mac = normalize_mac(str(c.get("mac") or ""))
        if mac.startswith("1c:ca:e3") and not c.get("use_fixedip"):
            cname = str(c.get("name") or c.get("hostname") or mac)
            add("WARN", "DOORBIRD_WITHOUT_FIXED_IP", cname, f"DoorBird ({mac}) has no UniFi DHCP Fixed IP reservation (DoorBird has no static IP UI; IP drift will break Crestron Home/SIP/ONVIF).", "Reserve a Fixed IP via 'unifi_tool.py set-fixed-ip --mac <mac> --ip <ip> --vlan <vlan> --apply'.")

    order = {"CRITICAL": 0, "WARN": 1, "INFO": 2}
    findings.sort(key=lambda x: (order.get(x["severity"], 9), x["check"], x["target"]))
    return findings


def generate_plan(preset: str) -> dict[str, Any]:
    if preset in {"minimal", "residential", "small"}:
        vlans = [
            {"vlan": 1, "name": "Main-Control", "subnet": "10.10.0.1/24", "igmp_snooping": False, "mdns_proxy": True, "ap_trunk": "native", "zbf_zone": "Internal", "notes": "UniFi + Crestron + Lutron (IGMP OFF for 224.0.37.42) + DM NAX Adapter 1 + DoorBird (MAC Allowlist on outdoor port) + owner WiFi/iPads/AppleTV/Sonos"},
            {"vlan": 30, "name": "AVoIP", "subnet": "10.30.0.1/24", "igmp_snooping": True, "igmp_fastleave": True, "igmp_querier": "manual_core_switch", "unknown_multicast": "mrouter_ports", "mdns_proxy": False, "ap_trunk": "NEVER", "zbf_zone": "AVoIP", "notes": "Wired-only DM NVX, DM NAX Adapter 2 (AoIP/AES67), Dante, Q-SYS (Pro AV QoS on endpoints + trunks)"},
            {"vlan": 70, "name": "Guest", "subnet": "10.70.0.1/24", "igmp_snooping": False, "mdns_proxy": True, "ap_trunk": "tagged", "zbf_zone": "Guest_Media", "notes": "Isolated Guest WiFi with AirPlay 2 & Spotify Connect allowed ONLY to NAX_Streaming_Targets IP group"},
        ]
        if preset == "small":
            vlans = [v for v in vlans if v["vlan"] != 30]
        return {
            "preset": preset,
            "vlans": vlans,
            "rstp_priorities": {"core_aggregation": 4096, "distribution": 8192, "access_edge": 16384},
            "zbf_key_policies": [
                {"src": "Guest_Media (70)", "dst": "Gateway", "action": "ALLOW", "ports": "UDP 67/68, 53, 5353 (mDNS); TCP 53 (BLOCK TCP 22,80,443)"},
                {"src": "Guest_Media (70)", "dst": "Internal: NAX_Streaming_Targets", "action": "BLOCK", "ports": "TCP 22,80,443,41794-41796,49000,49200,50001 (protect NAX Web/SSH/CIP)"},
                {"src": "Guest_Media (70)", "dst": "Internal: NAX_Streaming_Targets", "action": "ALLOW", "ports": "TCP 4070,5000,7000,7100,57621,49152-65535; UDP 5353,6000-6005,49152-65535 (AirPlay 2 + Spotify Connect)", "auto_return": True},
                {"src": "Guest_Media (70)", "dst": "Internal (1) & AVoIP (30)", "action": "BLOCK", "ports": "ALL"},
                {"src": "Guest_Media (70)", "dst": "External (WAN)", "action": "ALLOW", "ports": "ALL"},
                {"src": "Internal (1)", "dst": "AVoIP (30)", "action": "ALLOW", "ports": "TCP 22,443,41794-41796", "auto_return": True},
                {"src": "AVoIP (30)", "dst": "External/Internal/Guest_Media", "action": "BLOCK", "ports": "ALL"},
            ],
            "ssids": [
                {"name": "Main", "vlan": 1, "bands": "5GHz+6GHz (or 2.4/5/6)", "security": "WPA2/WPA3", "bc_filter": False, "client_isolation": False, "min_rssi": False},
                {"name": "Control-IoT", "vlan": 1, "bands": "5GHz-only (TST-1080) or 2.4GHz (legacy IoT)", "security": "WPA2-AES (PMF OFF)", "uapsd": False, "fast_roaming_80211r": False, "bc_filter": False},
                {"name": "Guest", "vlan": 70, "bands": "2.4+5GHz", "security": "WPA2", "client_isolation": True, "bc_filter": False, "notes": "bc_filter=False allows mDNS AirPlay 2 / Spotify Connect to NAX_Streaming_Targets"},
            ],
        }
    vlans = [
        {"vlan": 1, "name": "Management", "subnet": "10.10.0.1/24", "igmp_snooping": False, "mdns_proxy": False, "ap_trunk": "native", "zbf_zone": "Internal"},
        {"vlan": 20, "name": "Control", "subnet": "10.20.0.1/24", "igmp_snooping": False, "mdns_proxy": True, "ap_trunk": "only_if_tst1080", "zbf_zone": "Control", "notes": "Crestron + Lutron QSX/RA3 (IGMP Snooping OFF for 224.0.37.42)"},
        {"vlan": 30, "name": "AVoIP", "subnet": "10.30.0.1/24", "igmp_snooping": True, "igmp_fastleave": True, "igmp_querier": "manual_core_switch", "unknown_multicast": "mrouter_ports", "mdns_proxy": False, "ap_trunk": "NEVER", "zbf_zone": "AVoIP", "notes": "DM NVX, DM NAX media NIC, Dante, AES67 (Pro AV QoS on endpoints + trunks)"},
        {"vlan": 40, "name": "Security", "subnet": "10.40.0.1/24", "igmp_snooping": False, "mdns_proxy": False, "ap_trunk": "off", "zbf_zone": "Security"},
        {"vlan": 50, "name": "Main", "subnet": "10.50.0.1/24", "igmp_snooping": False, "mdns_proxy": True, "ap_trunk": "tagged", "zbf_zone": "Internal"},
        {"vlan": 60, "name": "IoT", "subnet": "10.60.0.1/24", "igmp_snooping": False, "mdns_proxy": True, "ap_trunk": "tagged", "zbf_zone": "IoT"},
        {"vlan": 70, "name": "Guest", "subnet": "10.70.0.1/24", "igmp_snooping": False, "mdns_proxy": True, "ap_trunk": "tagged", "zbf_zone": "Guest_Media"},
    ]
    return {
        "preset": preset,
        "vlans": vlans,
        "rstp_priorities": {"core_aggregation": 4096, "distribution": 8192, "access_edge": 16384},
        "zbf_key_policies": [
            {"src": "Internal (50)", "dst": "Control (20)", "action": "ALLOW", "ports": "TCP 443,41796,49200,50001,8081,8083", "auto_return": True},
            {"src": "Admin/Mgmt", "dst": "Control (20)", "action": "ALLOW", "ports": "TCP 22,443,41796,49000,8081,8083,8902,4548", "auto_return": True},
            {"src": "Control (20)", "dst": "AVoIP (30)", "action": "ALLOW", "ports": "TCP 22,443,41794-41796", "auto_return": True},
            {"src": "Guest_Media (70)", "dst": "Control: NAX_Streaming_Targets", "action": "ALLOW", "ports": "TCP 4070,5000,7000,7100,57621,49152-65535; UDP 5353,6000-6005,49152-65535 (after blocking 22,80,443,41794-41796,50001)", "auto_return": True},
            {"src": "Internal/Control/IoT/Guest", "dst": "Gateway & Peers", "action": "ALLOW", "ports": "UDP 5353 (mDNS)", "auto_return": False},
            {"src": "Control (20)", "dst": "External (WAN)", "action": "ALLOW", "ports": "TCP 443,8883,7443,80; UDP 123", "auto_return": True},
            {"src": "AVoIP (30)", "dst": "External/Internal/IoT/Guest_Media", "action": "BLOCK", "ports": "ALL"},
        ],
        "ssids": [
            {"name": "Trusted", "vlan": 50, "bands": "5GHz+6GHz", "security": "WPA2/WPA3", "bc_filter": False, "client_isolation": False, "min_rssi": False},
            {"name": "Control-AV", "vlan": 20, "bands": "5GHz-only", "security": "WPA2-AES (PMF OFF)", "uapsd": False, "fast_roaming_80211r": False, "bss_transition_80211v": True, "min_rssi": False},
            {"name": "IoT", "vlan": 60, "bands": "2.4GHz-only", "security": "WPA2-AES (PMF OFF)", "uapsd": False, "fast_roaming_80211r": False, "bc_filter": False},
            {"name": "Guest", "vlan": 70, "bands": "2.4+5GHz", "security": "WPA2", "client_isolation": True, "bc_filter": False},
        ],
    }


def lookup_catalog(
    catalog: dict[str, Any],
    vendor: str | None = None,
    port: int | None = None,
    query: str | None = None,
) -> list[dict[str, Any]]:
    vendors = catalog.get("vendors", {})
    q = (query or "").lower()
    results: list[dict[str, Any]] = []
    for vkey, vdata in vendors.items():
        if vendor and vendor.lower() not in {vkey.lower(), str(vdata.get("displayName", "")).lower()} and vendor.lower() not in vkey.lower():
            continue
        if port is not None:
            for item in vdata.get("ports", []):
                if item.get("port") == port:
                    results.append({"vendor": vkey, "kind": "port", **item})
            continue
        if q:
            for item in vdata.get("ports", []):
                if q in json.dumps(item).lower():
                    results.append({"vendor": vkey, "kind": "port", **item})
            for item in vdata.get("multicastGroups", []):
                if q in json.dumps(item).lower():
                    results.append({"vendor": vkey, "kind": "multicast", **item})
            for item in vdata.get("poe", []):
                if q in json.dumps(item).lower():
                    results.append({"vendor": vkey, "kind": "poe", **item})
            if q in json.dumps(vdata.get("dscp", {})).lower():
                results.append({"vendor": vkey, "kind": "dscp", "dscp": vdata["dscp"]})
            if q in json.dumps(vdata.get("hardwareCaveats", [])).lower():
                results.append({"vendor": vkey, "kind": "caveats", "items": vdata["hardwareCaveats"]})
        else:
            results.append({"vendor": vkey, **vdata})
    return results


def multicast_ip_to_mac(ip: ipaddress.IPv4Address) -> str:
    b = ip.packed
    return f"01:00:5e:{b[1] & 0x7F:02x}:{b[2]:02x}:{b[3]:02x}"


def check_nax_multicast(
    ips: list[str],
    channels: int = 2,
    sample_rate: int = 48000,
    bit_depth: int = 24,
    packet_time_ms: float = 1.0,
) -> dict[str, Any]:
    if channels < 1 or channels > 64 or packet_time_ms <= 0:
        raise ValueError("Invalid channels (1..64) or packet_time_ms (>0)")
    entries: list[dict[str, Any]] = []
    by_mac: dict[str, list[str]] = {}
    issues: list[dict[str, str]] = []

    for raw in ips:
        addr = ipaddress.IPv4Address(raw.strip())
        if not addr.is_multicast:
            raise ValueError(f"{raw!r} is not an IPv4 multicast address (224.0.0.0/4)")
        mac = multicast_ip_to_mac(addr)
        by_mac.setdefault(mac, []).append(str(addr))
        in_dante = addr in DANTE_AES67_NET
        b = addr.packed
        link_local_alias = (b[1] & 0x7F) == 0 and b[2] == 0
        entries.append({"ip": str(addr), "mac": mac, "in_dante_aes67_range": in_dante, "link_local_mac_alias": link_local_alias})
        if link_local_alias:
            issues.append({"severity": "CRITICAL", "check": "MULTICAST_LINK_LOCAL_MAC_ALIAS", "target": str(addr), "message": f"{addr} folds to {mac} (01:00:5e:00:00:xx link-local control range) and floods switch CPU/ports."})
        if in_dante:
            issues.append({"severity": "WARN", "check": "DANTE_AES67_RANGE_OVERLAP", "target": str(addr), "message": f"{addr} falls inside Dante AES67 default 239.69.0.0/16 — ensure intentional Dante flow and no DM NAX collision."})

    for mac, group_ips in by_mac.items():
        if len(group_ips) > 1:
            issues.append({"severity": "CRITICAL", "check": "MULTICAST_MAC_ALIAS_COLLISION", "target": ", ".join(group_ips), "message": f"32:1 MAC aliasing collision on {mac} — switches will cross-pollute these streams."})

    pkts_per_sec = 1000.0 / packet_time_ms
    samples_per_pkt = sample_rate * (packet_time_ms / 1000.0)
    payload_bytes = channels * samples_per_pkt * (bit_depth / 8.0)
    wire_bytes = payload_bytes + 78.0  # Eth(18)+IP(20)+UDP(8)+RTP(12)+IFG/Preamble(20)
    per_stream_mbps = round((wire_bytes * 8.0 * pkts_per_sec) / 1_000_000.0, 3)
    return {
        "streams": entries,
        "bandwidth": {
            "channels": channels,
            "sample_rate_hz": sample_rate,
            "bit_depth": bit_depth,
            "packet_time_ms": packet_time_ms,
            "per_stream_mbps": per_stream_mbps,
            "total_mbps": round(per_stream_mbps * len(entries), 3),
        },
        "issues": issues,
    }


def format_findings_md(findings: list[dict[str, Any]]) -> str:
    if not findings:
        return "# UniFi AV Compliance Audit\n\nNo issues found."
    lines = ["# UniFi AV Compliance Audit", "", "| Severity | Check | Target | Finding | Remediation |", "| :--- | :--- | :--- | :--- | :--- |"]
    for f in findings:
        lines.append(f"| **{f['severity']}** | `{f['check']}` | {f['target']} | {f['message']} | {f['fix']} |")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="UniFi AV/Automation Compliance Auditor, Planner & Protocol Lookup")
    sub = p.add_subparsers(dest="cmd", required=True)

    sp_aud = sub.add_parser("audit", help="Audit an exported UniFi site JSON snapshot")
    sp_aud.add_argument("--snapshot", required=True, help="Path to JSON exported by unifi_tool.py export-snapshot")
    sp_aud.add_argument("--format", choices=["md", "json"], default="md")
    sp_aud.add_argument("--fail-on", choices=["critical", "warn", "none"], default="none")

    sp_plan = sub.add_parser("plan", help="Generate a reference VLAN/ZBF/RSTP/WiFi blueprint")
    sp_plan.add_argument("--preset", choices=["minimal", "residential", "small", "enterprise", "commercial"], default="minimal")
    sp_plan.add_argument("--out", help="Optional output JSON file path")

    sp_look = sub.add_parser("lookup", help="Query data/equipment-protocols.json")
    sp_look.add_argument("--vendor", help="Filter by vendor key (crestron, crestron-avoip, lutron, dante-aes67, unifi)")
    sp_look.add_argument("--port", type=int, help="Exact TCP/UDP port number")
    sp_look.add_argument("--query", help="Free-text search (e.g. PTPv2, LEAP, 224.0.37.42, LLDP)")

    sp_nax = sub.add_parser("nax-check", help="Validate DM NAX/AES67 multicast IPs for 32:1 MAC aliasing, link-local traps & bandwidth")
    sp_nax.add_argument("--ips", required=True, help="CSV of IPv4 multicast addresses, e.g. 239.8.0.1,239.8.0.3")
    sp_nax.add_argument("--channels", type=int, default=2, help="Audio channels per stream (default: 2)")
    sp_nax.add_argument("--packet-time-ms", type=float, default=1.0, help="AES67 packet time in ms (default: 1.0 for Dante interop)")

    args = p.parse_args(argv)
    if args.cmd == "audit":
        snap = json.loads(Path(args.snapshot).read_text(encoding="utf-8"))
        findings = audit_snapshot(snap)
        print(json.dumps(findings, indent=2) if args.format == "json" else format_findings_md(findings))
        if args.fail_on == "critical" and any(f["severity"] == "CRITICAL" for f in findings):
            return 2
        if args.fail_on == "warn" and any(f["severity"] in {"CRITICAL", "WARN"} for f in findings):
            return 2
        return 0
    if args.cmd == "plan":
        plan = generate_plan(args.preset)
        text = json.dumps(plan, indent=2)
        if args.out:
            out = Path(args.out).resolve()
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(text, encoding="utf-8")
            print(f"Wrote blueprint to {out}")
        else:
            print(text)
        return 0
    if args.cmd == "lookup":
        res = lookup_catalog(load_catalog(), vendor=args.vendor, port=args.port, query=args.query)
        print(json.dumps(res, indent=2))
        return 0
    if args.cmd == "nax-check":
        ip_list = [x.strip() for x in args.ips.split(",") if x.strip()]
        res = check_nax_multicast(ip_list, channels=args.channels, packet_time_ms=args.packet_time_ms)
        print(json.dumps(res, indent=2))
        return 2 if any(i["severity"] == "CRITICAL" for i in res["issues"]) else 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
