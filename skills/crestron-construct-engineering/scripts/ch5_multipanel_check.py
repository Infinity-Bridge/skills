#!/usr/bin/env python3
"""Audit Crestron SIMPL Windows (.smw) programs for multi-panel isolation & Crosspoint hygiene.

Python 3.10+ stdlib only. Checks:
1. Navigation / page / subpage / popup / modal / menu signals are NOT shared across panel prefixes.
2. Presence and ID uniqueness of CCROSS (Control Crosspoint Routing), ECROSS (Equipment Crosspoint Routing),
   and ECCONNECT (Equipment/Control Crosspoint Connect).
3. Ethernet touchpanel / UI IP-ID uniqueness.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

DEFAULT_NAV_KEYWORDS = ("nav", "page", "subpage", "popup", "modal", "menu", "drawer", "tab")
PANEL_DEVICE_HINTS = ("tsw-", "ts-", "tst-", "xpanel", "crestron app", "crestron one", "html5", "ipad", "iphone")


def parse_smw_blocks(path: Path) -> list[dict[str, str]]:
    text = path.read_text(encoding="latin-1", errors="replace")
    blocks: list[dict[str, str]] = []
    cur: dict[str, str] | None = None
    for raw_line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        line = raw_line.strip()
        if line == "[":
            cur = {}
        elif line == "]":
            if cur is not None:
                blocks.append(cur)
                cur = None
        elif cur is not None and "=" in line:
            k, v = line.split("=", 1)
            cur[k.strip()] = v.strip()
    return blocks


def audit_smw(smw_path: Path, panel_prefixes: list[str], nav_keywords: list[str]) -> dict[str, Any]:
    blocks = parse_smw_blocks(smw_path)
    sg_map: dict[str, str] = {}
    symbols: list[dict[str, str]] = []
    devices: list[dict[str, str]] = []

    for b in blocks:
        tp = b.get("ObjTp")
        if tp == "Sg" and "H" in b and "Nm" in b:
            sg_map[b["H"]] = b["Nm"]
        elif tp == "Sm":
            symbols.append(b)
        elif tp == "Dv":
            devices.append(b)

    # Track which panel prefixes reference each signal handle
    sig_refs_by_panel: dict[str, set[str]] = {}
    ccross_ids: list[tuple[str, str]] = []
    ecross_ids: list[tuple[str, str]] = []
    ecconnect_count = 0

    for sm in symbols:
        nm = sm.get("Nm", "")
        nm_low = nm.lower()
        sm_handle = sm.get("H", "?")
        if "control crosspoint routing" in nm_low or nm_low == "ccross":
            cid = sm.get("P1", "")
            ccross_ids.append((sm_handle, cid))
        elif "equipment crosspoint routing" in nm_low or nm_low == "ecross":
            eid = sm.get("P1", "")
            ecross_ids.append((sm_handle, eid))
        elif "crosspoint connect" in nm_low or nm_low == "ecconnect":
            ecconnect_count += 1

        sym_sigs: list[str] = []
        for k, v in sm.items():
            if re.match(r"^[IO]\d+$", k) and v in sg_map:
                sym_sigs.append(sg_map[v])

        # Determine if this symbol belongs directly to a panel prefix
        matched_prefixes = {
            p for p in panel_prefixes
            if nm.lower().startswith(p.lower()) or any(s.lower().startswith(p.lower()) for s in sym_sigs)
        }
        if len(matched_prefixes) > 1:
            # A single symbol wired to multiple panel prefixes is only a leak if it shares nav/popup signals
            for s in sym_sigs:
                sl = s.lower()
                if any(kw in sl for kw in nav_keywords):
                    sig_refs_by_panel.setdefault(s, set()).update(matched_prefixes)
        elif len(matched_prefixes) == 1:
            pref = next(iter(matched_prefixes))
            for s in sym_sigs:
                sl = s.lower()
                if any(kw in sl for kw in nav_keywords) and not sl.startswith(tuple(p.lower() for p in panel_prefixes)):
                    sig_refs_by_panel.setdefault(s, set()).add(pref)

    nav_leaks = [
        {"signal": sig, "panels": sorted(panels)}
        for sig, panels in sorted(sig_refs_by_panel.items())
        if len(panels) > 1
    ]

    # Check duplicate Crosspoint IDs
    violations: list[str] = []
    warnings: list[str] = []

    for leak in nav_leaks:
        violations.append(f"Shared nav/popup signal '{leak['signal']}' used by panels {leak['panels']}")

    for label, id_list in (("CCROSS ControlID", ccross_ids), ("ECROSS EquipmentID", ecross_ids)):
        seen: dict[str, list[str]] = {}
        for h, val in id_list:
            if not val:
                warnings.append(f"{label} on symbol H={h} is blank")
                continue
            seen.setdefault(val, []).append(h)
        for val, handles in seen.items():
            if len(handles) > 1:
                violations.append(f"Duplicate {label} '{val}' on symbols H={handles}")

    # Check duplicate panel Ethernet IP-IDs (best effort on Dv blocks)
    seen_ipids: dict[str, list[str]] = {}
    panel_devices: list[dict[str, str]] = []
    for dv in devices:
        dnm = dv.get("Nm", "")
        ad = dv.get("Ad", "")
        if any(h in dnm.lower() for h in PANEL_DEVICE_HINTS) and ad:
            panel_devices.append({"handle": dv.get("H", ""), "name": dnm, "ipId": ad.upper()})
            seen_ipids.setdefault(ad.upper(), []).append(dnm)
    for ipid, names in seen_ipids.items():
        if len(names) > 1:
            violations.append(f"Duplicate panel IP-ID 0x{ipid} used by {names}")

    if len(panel_prefixes) >= 2 and not (ccross_ids and ecross_ids and ecconnect_count):
        warnings.append(
            "Multi-panel program lacks complete CCROSS/ECROSS/ECCONNECT routing "
            f"(ccross={len(ccross_ids)}, ecross={len(ecross_ids)}, ecconnect={ecconnect_count}); "
            "Tier 1 nav isolation may still be valid if rooms are statically dedicated."
        )

    return {
        "ok": len(violations) == 0,
        "smw": str(smw_path),
        "panels": panel_prefixes,
        "symbolCount": len(symbols),
        "signalCount": len(sg_map),
        "panelDevices": panel_devices,
        "crosspoints": {
            "ccross": [{"handle": h, "controlId": v} for h, v in ccross_ids],
            "ecross": [{"handle": h, "equipmentId": v} for h, v in ecross_ids],
            "ecconnectCount": ecconnect_count,
        },
        "navLeaks": nav_leaks,
        "violations": violations,
        "warnings": warnings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("audit-smw", help="Audit .smw file for multi-panel isolation and Crosspoint IDs")
    p.add_argument("smw")
    p.add_argument("--panels", required=True, help="Comma-separated panel signal prefixes, e.g. TP1_,TP2_")
    p.add_argument("--nav-keywords", default=",".join(DEFAULT_NAV_KEYWORDS))
    args = parser.parse_args()

    smw_path = Path(args.smw).resolve()
    if not smw_path.is_file():
        print(json.dumps({"ok": False, "error": "smw_not_found", "path": str(smw_path)}))
        return 1

    panels = [x.strip() for x in args.panels.split(",") if x.strip()]
    kws = [x.strip().lower() for x in args.nav_keywords.split(",") if x.strip()]
    res = audit_smw(smw_path, panels, kws)
    print(json.dumps(res, indent=2))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
