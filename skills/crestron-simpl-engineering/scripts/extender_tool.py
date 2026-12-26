#!/usr/bin/env python3
"""Inspect, catalog, validate, diff, and add Crestron SIMPL Windows extenders.

Covers all 4 SIMPL extender families:
  1. Device Extenders (IsDvcExt=True in symlib2.tio via Helpers6 / Helpers)
  2. CH5 Contract GUI Extenders (.chd / .chd2, GuiExtType=2)
  3. Smart Graphics GUI Extenders (.sgd / .ced, GuiExtType=1)
  4. DSP Extenders (.dsj / Resync)

Python 3.10+ stdlib only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import smw_tool  # noqa: E402

DEFAULT_SYMLIB = Path(r"C:\Program Files (x86)\Crestron\Cresdb\Programming\symlib2.tio")
DEFAULT_IODEV = Path(r"C:\Program Files (x86)\Crestron\Cresdb\Programming\iodev.tio")

TIO_BLOCK_RE = re.compile(r"\[BEGIN\]\r?\n(.*?)\r?\n\[END\]", re.S)


def _parse_kv(body: str) -> dict[str, str]:
    d: dict[str, str] = {}
    for line in re.split(r"\r?\n", body):
        s = line.strip()
        if not s or s.startswith(";") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        d[k.strip()] = v.strip()
    return d


def load_symlib(path: Path) -> tuple[dict[str, dict[str, str]], dict[str, list[dict[str, str]]]]:
    if not path.is_file():
        raise FileNotFoundError(f"symlib not found: {path}")
    raw = path.read_text(encoding="latin1", errors="ignore")
    by_code: dict[str, dict[str, str]] = {}
    by_name: dict[str, list[dict[str, str]]] = {}
    for m in TIO_BLOCK_RE.finditer(raw):
        kv = _parse_kv(m.group(1))
        if kv.get("ObjTp") != "Symbol":
            continue
        code = kv.get("Code")
        name = kv.get("Name")
        if code:
            by_code[code] = kv
        if name:
            by_name.setdefault(name.lower(), []).append(kv)
    return by_code, by_name


def load_iodev(path: Path) -> tuple[dict[str, dict[str, str]], dict[str, list[dict[str, str]]]]:
    if not path.is_file():
        return {}, {}
    raw = path.read_text(encoding="latin1", errors="ignore")
    by_code: dict[str, dict[str, str]] = {}
    by_name: dict[str, list[dict[str, str]]] = {}
    for m in TIO_BLOCK_RE.finditer(raw):
        kv = _parse_kv(m.group(1))
        if kv.get("ObjTp") != "IoDevice":
            continue
        code = kv.get("Code")
        name = kv.get("Name")
        if code:
            by_code[code] = kv
        if name:
            by_name.setdefault(name.lower(), []).append(kv)
    return by_code, by_name


def _extract_cues(kv: dict[str, str], prefix: str, sig_prefix: str | None = None) -> list[dict[str, Any]]:
    pat = re.compile(rf"^{re.escape(prefix)}(\d+)$")
    found: list[tuple[int, str]] = []
    for k, v in kv.items():
        m = pat.match(k)
        if m:
            found.append((int(m.group(1)), v))
    found.sort(key=lambda t: t[0])
    out: list[dict[str, Any]] = []
    for idx, cue in found:
        item: dict[str, Any] = {"index": idx, "cue": cue}
        if sig_prefix:
            st = kv.get(f"{sig_prefix}{idx}")
            if st:
                item["sigType"] = st
        out.append(item)
    return out


def _int_or_zero(kv: dict[str, str], key: str) -> int:
    val = kv.get(key, "")
    return int(val) if val.isdigit() else 0


def _parse_helpers(val: str) -> list[str]:
    return [x.strip() for x in val.split(",") if x.strip().isdigit()]


def _extender_summary(kv: dict[str, str]) -> dict[str, Any]:
    return {
        "code": kv.get("Code"),
        "name": kv.get("Name"),
        "isDeviceExtender": kv.get("IsDvcExt") == "True",
        "deviceCode": kv.get("DeviceCode"),
        "programTree": kv.get("ProgramTree"),
        "minVarIn": _int_or_zero(kv, "MinVariableInputs"),
        "maxVarIn": _int_or_zero(kv, "MaxVariableInputs"),
        "minVarOut": _int_or_zero(kv, "MinVariableOutputs"),
        "maxVarOut": _int_or_zero(kv, "MaxVariableOutputs"),
        "minVarInL2": _int_or_zero(kv, "MinVariableInputsList2"),
        "maxVarInL2": _int_or_zero(kv, "MaxVariableInputsList2"),
        "minVarOutL2": _int_or_zero(kv, "MinVariableOutputsList2"),
        "maxVarOutL2": _int_or_zero(kv, "MaxVariableOutputsList2"),
        "minVarInL3": _int_or_zero(kv, "MinVariableInputsList3"),
        "maxVarInL3": _int_or_zero(kv, "MaxVariableInputsList3"),
        "minVarOutL3": _int_or_zero(kv, "MinVariableOutputsList3"),
        "maxVarOutL3": _int_or_zero(kv, "MaxVariableOutputsList3"),
        "numFixedIn": _int_or_zero(kv, "NumFixedInputs"),
        "numFixedOut": _int_or_zero(kv, "NumFixedOutputs"),
        "numFixedInL2": _int_or_zero(kv, "NumFixedInputsList2"),
        "numFixedOutL2": _int_or_zero(kv, "NumFixedOutputsList2"),
        "numFixedParams": _int_or_zero(kv, "NumFixedParams"),
        "hint": kv.get("Hint"),
    }


def _extender_detail(kv: dict[str, str]) -> dict[str, Any]:
    d = _extender_summary(kv)
    d["inputCues"] = _extract_cues(kv, "InputCue", "InputSigType")
    d["outputCues"] = _extract_cues(kv, "OutputCue", "OutputSigType")
    d["inputList2Cues"] = _extract_cues(kv, "InputList2Cue", "InputList2SigType")
    d["outputList2Cues"] = _extract_cues(kv, "OutputList2Cue", "OutputList2SigType")
    d["inputList3Cues"] = _extract_cues(kv, "InputList3Cue", "InputList3SigType")
    d["outputList3Cues"] = _extract_cues(kv, "OutputList3Cue", "OutputList3SigType")
    d["paramCues"] = _extract_cues(kv, "ParamCue", "ParamSigType")
    return d


def _resolve_device_symbol(
    query: str,
    sym_by_code: dict[str, dict[str, str]],
    sym_by_name: dict[str, list[dict[str, str]]],
    io_by_code: dict[str, dict[str, str]],
    io_by_name: dict[str, list[dict[str, str]]],
) -> dict[str, str] | None:
    if query.isdigit():
        if query in sym_by_code and (sym_by_code[query].get("Helpers6") or sym_by_code[query].get("Helpers")):
            return sym_by_code[query]
        io_kv = io_by_code.get(query)
        if io_kv and io_kv.get("SymbolCode") in sym_by_code:
            return sym_by_code[io_kv["SymbolCode"]]
        return sym_by_code.get(query)
    ql = query.lower()
    if ql in sym_by_name:
        for kv in sym_by_name[ql]:
            if kv.get("Helpers6") or kv.get("Helpers"):
                return kv
        return sym_by_name[ql][0]
    if ql in io_by_name:
        for io_kv in io_by_name[ql]:
            sc = io_kv.get("SymbolCode")
            if sc and sc in sym_by_code:
                return sym_by_code[sc]
    # Substring fallback preferring symbols with Helpers6/Helpers
    matches = [kv for nm, lst in sym_by_name.items() if ql in nm for kv in lst if kv.get("Helpers6") or kv.get("Helpers")]
    if matches:
        return matches[0]
    matches = [kv for nm, lst in sym_by_name.items() if ql in nm for kv in lst]
    return matches[0] if matches else None


def cmd_catalog(args: argparse.Namespace) -> int:
    sym_by_code, sym_by_name = load_symlib(args.symlib)
    if args.list_categories:
        dvc_ext_count = sum(1 for kv in sym_by_code.values() if kv.get("IsDvcExt") == "True")
        with_helpers6 = sum(1 for kv in sym_by_code.values() if kv.get("Helpers6"))
        with_helpers = sum(1 for kv in sym_by_code.values() if kv.get("Helpers"))
        print(json.dumps({
            "ok": True,
            "symlib": str(args.symlib),
            "symbolCount": len(sym_by_code),
            "deviceExtenderCount": dvc_ext_count,
            "symbolsWithHelpers6": with_helpers6,
            "symbolsWithHelpers": with_helpers,
            "families": [
                {"id": "device_extender", "marker": "IsDvcExt=True", "series34Key": "Helpers6", "series2Key": "Helpers"},
                {"id": "ch5_chd", "marker": "ObjTp=VTP (GuiExtType=2) + ObjTp=CHD + .chd2", "subfolderSmC": 6774},
                {"id": "smart_graphics_sgd", "marker": "ObjTp=VTP (GuiExtType=1) + CedH + .sgd2/.ced"},
                {"id": "dsp_dsj", "marker": "ObjTp=DSJ + ObjTp=Resync + .dsj"},
            ],
        }, indent=2))
        return 0

    if args.extender:
        q = args.extender.strip()
        kv = sym_by_code.get(q) if q.isdigit() else None
        if not kv:
            ql = q.lower()
            exact = sym_by_name.get(ql, [])
            kv = next((x for x in exact if x.get("IsDvcExt") == "True"), exact[0] if exact else None)
        if not kv:
            ql = q.lower()
            cands = [x for nm, lst in sym_by_name.items() if ql in nm for x in lst if x.get("IsDvcExt") == "True"]
            kv = cands[0] if cands else None
        if not kv:
            print(json.dumps({"ok": False, "error": f"extender_not_found:{q}"}))
            return 1
        print(json.dumps({"ok": True, "extender": _extender_detail(kv)}, indent=2))
        return 0

    if args.device:
        io_by_code, io_by_name = load_iodev(args.iodev)
        dev_kv = _resolve_device_symbol(args.device.strip(), sym_by_code, sym_by_name, io_by_code, io_by_name)
        if not dev_kv:
            print(json.dumps({"ok": False, "error": f"device_not_found:{args.device}"}))
            return 1
        h6 = _parse_helpers(dev_kv.get("Helpers6", ""))
        h2 = _parse_helpers(dev_kv.get("Helpers", ""))
        seen: set[str] = set()
        ext_list = []
        for code in h6 + [c for c in h2 if c not in h6]:
            if code in seen:
                continue
            seen.add(code)
            ekv = sym_by_code.get(code)
            if ekv:
                item = _extender_summary(ekv)
                item["inHelpers6"] = code in h6
                item["inHelpers2"] = code in h2
                ext_list.append(item)
            else:
                ext_list.append({"code": code, "name": None, "inHelpers6": code in h6, "inHelpers2": code in h2})
        print(json.dumps({
            "ok": True,
            "device": {
                "name": dev_kv.get("Name"),
                "symbolCode": dev_kv.get("Code"),
                "deviceCode": dev_kv.get("DeviceCode"),
                "programTree": dev_kv.get("ProgramTree"),
            },
            "extenderCount": len(ext_list),
            "extenders": ext_list,
        }, indent=2))
        return 0

    print(json.dumps({"ok": False, "error": "specify --device, --extender, or --list-categories"}))
    return 1


def _sig_map_from_smw(blocks: list[dict[str, str]]) -> dict[str, str]:
    smap = {"0": "0", "1": "0", "2": "1", "3": ""}
    for b in blocks:
        if b.get("ObjTp") == "Sg" and b.get("H"):
            smap[b["H"]] = b.get("Nm", "")
    return smap


def _wired_cues(blk: dict[str, str], smap: dict[str, str]) -> dict[str, dict[str, str]]:
    ins: dict[str, str] = {}
    outs: dict[str, str] = {}
    mi = _int_or_zero(blk, "mI")
    mo = _int_or_zero(blk, "mO")
    for i in range(1, mi + 1):
        h = blk.get(f"I{i}", "")
        if h:
            ins[str(i)] = smap.get(h, f"<missing:{h}>")
    for i in range(1, mo + 1):
        h = blk.get(f"O{i}", "")
        if h:
            outs[str(i)] = smap.get(h, f"<missing:{h}>")
    return {"inputs": ins, "outputs": outs}


def parse_chd_file(path: Path) -> dict[str, Any]:
    blocks, _ = smw_tool.parse_smw(path)
    fs = next((b for b in blocks if b.get("ObjTp") == "FSgntr"), {})
    hd = next((b for b in blocks if b.get("ObjTp") == "Hd"), {})
    folders = [b for b in blocks if b.get("ObjTp") == "Folder"]
    chds = [b for b in blocks if b.get("ObjTp") == "CHD"]
    syms = [b for b in blocks if b.get("ObjTp") == "Symbol"]
    dps = [b for b in blocks if b.get("ObjTp") == "Dp"]

    integrity_errors: list[str] = []
    if fs.get("Sgntr") != "CHD":
        integrity_errors.append(f"FSgntr Sgntr='{fs.get('Sgntr')}', expected 'CHD'")
    if len(syms) != len(chds):
        integrity_errors.append(f"Number of Symbols ({len(syms)}) != number of CHDs ({len(chds)})")

    folder_handles = {f.get("H") for f in folders if f.get("H")}
    chd_handles = {c.get("H") for c in chds if c.get("H")}
    seen_smpl_cnames: dict[str, str] = {}

    for f in folders:
        fname = f.get("Name", "?")
        max_c = _int_or_zero(f, "MaxChildren")
        orders = [(int(k[5:]), v) for k, v in f.items() if re.match(r"^Order\d+$", k)]
        children = [(int(k[5:]), v) for k, v in f.items() if re.match(r"^Child\d+$", k)]
        if len(orders) != len(children):
            integrity_errors.append(f"Folder [{fname}]: Order count ({len(orders)}) != Child count ({len(children)})")
        if max_c and len(children) != max_c:
            integrity_errors.append(f"Folder [{fname}]: Child count ({len(children)}) != MaxChildren ({max_c})")
        ord_map = dict(orders)
        for idx, ch_h in children:
            kind = ord_map.get(idx)
            if kind == "CHD" and ch_h not in chd_handles:
                integrity_errors.append(f"Folder [{fname}]: Child{idx}={ch_h} (CHD) does not exist")
            elif kind == "Folder" and ch_h not in folder_handles:
                integrity_errors.append(f"Folder [{fname}]: Child{idx}={ch_h} (Folder) does not exist")
            elif kind not in ("CHD", "Folder", None):
                integrity_errors.append(f"Folder [{fname}]: invalid Order{idx}={kind}")
        pf = f.get("ParentChdFolder")
        if pf and pf not in folder_handles:
            integrity_errors.append(f"Folder [{fname}]: ParentChdFolder={pf} does not exist")

    components: dict[str, dict[str, Any]] = {}
    for s in syms:
        name = s.get("Name", "?")
        scn = s.get("SmplCName", "")
        code = s.get("Code", "")
        if scn in seen_smpl_cnames:
            integrity_errors.append(f"Duplicate SmplCName '{scn}' on Code={seen_smpl_cnames[scn]} and Code={code}")
        elif scn:
            seen_smpl_cnames[scn] = code
        pf = s.get("ParentChdFolder")
        if pf and pf not in folder_handles:
            integrity_errors.append(f"Symbol [{name}]: ParentChdFolder={pf} does not exist")
        elif not pf and folder_handles:
            integrity_errors.append(f"Symbol [{name}]: missing ParentChdFolder")

        components[name] = {
            "name": name,
            "smplCName": scn,
            "controlJoinId": code,
            "parentChdFolder": pf,
            "digitalIn": [c["cue"] for c in _extract_cues(s, "InputCue")],
            "digitalOut": [c["cue"] for c in _extract_cues(s, "OutputCue")],
            "analogIn": [c["cue"] for c in _extract_cues(s, "InputList2Cue")],
            "analogOut": [c["cue"] for c in _extract_cues(s, "OutputList2Cue")],
            "serialIn": [c["cue"] for c in _extract_cues(s, "InputList3Cue")],
            "serialOut": [c["cue"] for c in _extract_cues(s, "OutputList3Cue")],
        }

    return {
        "path": str(path),
        "signature": fs.get("Sgntr"),
        "schema": hd.get("Schema"),
        "projectFile": hd.get("ProjectFile"),
        "contractId": hd.get("ContractID"),
        "version": hd.get("CEProjectVer"),
        "dateTimeUTC": hd.get("DateTimeUTC"),
        "folderCount": len(folders),
        "chdCount": len(chds),
        "symbolCount": len(syms),
        "dpCount": len(dps),
        "components": components,
        "integrityErrors": integrity_errors,
    }


def cmd_inspect_smw(args: argparse.Namespace) -> int:
    smw_path = args.smw.resolve()
    blocks, _ = smw_tool.parse_smw(smw_path)
    smap = _sig_map_from_smw(blocks)
    sym_by_code, _ = load_symlib(args.symlib)
    sm_by_h = {b.get("H", ""): b for b in blocks if b.get("ObjTp") == "Sm"}
    dv_by_h = {b.get("H", ""): b for b in blocks if b.get("ObjTp") == "Dv"}

    device_extenders: list[dict[str, Any]] = []
    subfolders: list[dict[str, Any]] = []
    chd_symbols: list[dict[str, Any]] = []
    ced_symbols: list[dict[str, Any]] = []

    for b in blocks:
        if b.get("ObjTp") != "Sm":
            continue
        smc = b.get("SmC", "")
        prh = b.get("PrH", "")
        parent_nm = sm_by_h.get(prh, {}).get("Nm")
        nm = b.get("Nm", "")
        if smc == "6774":
            subfolders.append({"h": b.get("H"), "name": nm, "prH": prh, "parent": parent_nm})
        if "ChdH" in b:
            chd_symbols.append({
                "h": b.get("H"),
                "chdH": b.get("ChdH"),
                "name": nm,
                "commentedOut": nm.startswith("//"),
                "prH": prh,
                "cf": b.get("CF"),
                "controlJoinId": b.get("P1"),
                "wired": _wired_cues(b, smap),
            })
        elif "CedH" in b:
            ced_symbols.append({
                "h": b.get("H"),
                "cedH": b.get("CedH"),
                "name": nm,
                "commentedOut": nm.startswith("//"),
                "prH": prh,
                "cf": b.get("CF"),
            })
        else:
            meta = sym_by_code.get(smc)
            if meta and meta.get("IsDvcExt") == "True":
                device_extenders.append({
                    "h": b.get("H"),
                    "smC": smc,
                    "name": nm or meta.get("Name"),
                    "prH": prh,
                    "parent": parent_nm,
                    "cf": b.get("CF"),
                    "wired": _wired_cues(b, smap),
                })

    ch5_vtps: list[dict[str, Any]] = []
    sg_vtps: list[dict[str, Any]] = []
    for b in blocks:
        if b.get("ObjTp") != "VTP":
            continue
        dvh = b.get("DvH", "")
        dv = dv_by_h.get(dvh, {})
        sgd_file = b.get("SGDFile", "")
        vtp_file = b.get("VTPFile", "")
        sidecar = (smw_path.parent / sgd_file) if sgd_file else None
        src_path = Path(vtp_file) if vtp_file else None
        entry = {
            "h": b.get("H"),
            "dvH": dvh,
            "deviceName": dv.get("Nm"),
            "ipId": dv.get("Ad") or b.get("TSAddr"),
            "guiExtType": b.get("GuiExtType"),
            "contractId": b.get("ContractID"),
            "vtpGuid": b.get("VtpGuid"),
            "dateTimeUTC": b.get("DateTimeUTC"),
            "sgdFile": sgd_file,
            "sidecarExists": bool(sidecar and sidecar.is_file()),
            "vtpFile": vtp_file,
            "sourceExists": bool(src_path and src_path.is_file()),
        }
        if b.get("GuiExtType") == "2" or sgd_file.lower().endswith(".chd2") or b.get("ContractID"):
            ch5_vtps.append(entry)
        else:
            sg_vtps.append(entry)

    chd_objs = [{k: v for k, v in b.items() if k != "_order"} for b in blocks if b.get("ObjTp") == "CHD"]
    dsj_objs = [{k: v for k, v in b.items() if k != "_order"} for b in blocks if b.get("ObjTp") in ("DSJ", "Resync", "ResyncGUI")]

    print(json.dumps({
        "ok": True,
        "smw": str(smw_path),
        "deviceExtenders": device_extenders,
        "ch5ChdExtenders": {
            "vtpEntries": ch5_vtps,
            "chdObjects": chd_objs,
            "subfolders": subfolders,
            "symbols": chd_symbols,
            "commentedOutCount": sum(1 for s in chd_symbols if s["commentedOut"]),
        },
        "smartGraphicsExtenders": {
            "vtpEntries": sg_vtps,
            "symbols": ced_symbols,
        },
        "dspAndResync": dsj_objs,
    }, indent=2))
    return 0


def _parse_cue_spec(spec: str) -> tuple[int, str, str]:
    if "=" not in spec or ":" not in spec.split("=", 1)[1]:
        raise ValueError(f"cue spec must be <idx>=<SignalName>:<digital|analog|serial>: {spec}")
    idx_s, rest = spec.split("=", 1)
    nm, tp = rest.split(":", 1)
    return int(idx_s), nm, tp


def cmd_add_device_extender(args: argparse.Namespace) -> int:
    smw_path = args.smw.resolve()
    sym_by_code, _ = load_symlib(args.symlib)
    ext_code = str(args.code).strip()
    ext_kv = sym_by_code.get(ext_code)
    if not ext_kv or ext_kv.get("IsDvcExt") != "True":
        print(json.dumps({"ok": False, "error": f"not_a_device_extender:{ext_code}"}))
        return 1

    blocks, eol = smw_tool.parse_smw(smw_path)
    parent = smw_tool.find_block(blocks, "Sm", str(args.parent_sm))
    if not parent:
        print(json.dumps({"ok": False, "error": f"parent_sm_not_found:{args.parent_sm}"}))
        return 1

    parent_kv = sym_by_code.get(parent.get("SmC", ""))
    if parent_kv and not args.force:
        allowed = set(_parse_helpers(parent_kv.get("Helpers6", "")) + _parse_helpers(parent_kv.get("Helpers", "")))
        if allowed and ext_code not in allowed:
            print(json.dumps({
                "ok": False,
                "error": "extender_not_allowed_for_parent",
                "parentSmC": parent.get("SmC"),
                "parentName": parent_kv.get("Name"),
                "extenderCode": ext_code,
                "hint": "Check Helpers6 via 'catalog --device' or pass --force",
            }))
            return 1

    in_cues = {c["index"]: c["cue"] for c in _extract_cues(ext_kv, "InputCue")}
    out_cues = {c["index"]: c["cue"] for c in _extract_cues(ext_kv, "OutputCue")}
    in_map: dict[int, str] = {}
    out_map: dict[int, str] = {}
    param_map: dict[int, str] = {}

    for spec in args.input:
        idx, nm, tp = _parse_cue_spec(spec)
        if in_cues.get(idx) == "[~UNUSED2~]":
            raise ValueError(f"Input index {idx} on extender {ext_code} is [~UNUSED2~]")
        in_map[idx] = smw_tool.ensure_signal(blocks, nm, tp)
    for spec in args.output:
        idx, nm, tp = _parse_cue_spec(spec)
        if out_cues.get(idx) == "[~UNUSED2~]":
            raise ValueError(f"Output index {idx} on extender {ext_code} is [~UNUSED2~]")
        out_map[idx] = smw_tool.ensure_signal(blocks, nm, tp)
    for spec in args.param:
        if "=" not in spec:
            raise ValueError(f"param spec must be <idx>=<value>: {spec}")
        idx_s, val = spec.split("=", 1)
        param_map[int(idx_s)] = val

    min_vi = _int_or_zero(ext_kv, "MinVariableInputs")
    min_vo = _int_or_zero(ext_kv, "MinVariableOutputs")
    min_vi2 = _int_or_zero(ext_kv, "MinVariableInputsList2")
    min_vo2 = _int_or_zero(ext_kv, "MinVariableOutputsList2")
    num_fi = _int_or_zero(ext_kv, "NumFixedInputs")
    num_fo = _int_or_zero(ext_kv, "NumFixedOutputs")
    num_fi2 = _int_or_zero(ext_kv, "NumFixedInputsList2")
    num_fo2 = _int_or_zero(ext_kv, "NumFixedOutputsList2")
    num_fp = _int_or_zero(ext_kv, "NumFixedParams")

    mi = max([min_vi, num_fi, num_fi2, min_vi2, *in_map.keys()], default=0)
    mo = max([min_vo, num_fo, num_fo2, min_vo2, *out_map.keys()], default=0)
    mp = max([num_fp, *param_map.keys()], default=0)

    new_h = str(smw_tool.next_handle(blocks, "Sm"))
    ext_blk: dict[str, str] = {
        "ObjTp": "Sm",
        "H": new_h,
        "SmC": ext_code,
        "ObjVer": "1",
        "PrH": str(args.parent_sm),
        "CF": "2",
    }
    if min_vi > 0:
        ext_blk["n1I"] = str(max(min_vi, *(k for k in in_map.keys() if k <= max(min_vi, len(in_cues))) if in_map else [min_vi]))
    if min_vi2 > 0:
        ext_blk["n2I"] = str(min_vi2)
    if min_vo > 0:
        ext_blk["n1O"] = str(max(min_vo, *(k for k in out_map.keys() if k <= max(min_vo, len(out_cues))) if out_map else [min_vo]))
    if min_vo2 > 0:
        ext_blk["n2O"] = str(min_vo2)
    if mi > 0:
        ext_blk["mI"] = str(mi)
        for idx in sorted(in_map):
            ext_blk[f"I{idx}"] = in_map[idx]
    if mo > 0:
        ext_blk["mO"] = str(mo)
        ext_blk["tO"] = str(mo)
        for idx in sorted(out_map):
            ext_blk[f"O{idx}"] = out_map[idx]
    if mp > 0:
        ext_blk["mP"] = str(mp)
        for idx in range(1, mp + 1):
            ext_blk[f"P{idx}"] = param_map.get(idx, "")
    ext_blk["_order"] = "\x00".join(ext_blk.keys())

    mc = _int_or_zero(parent, "mC")
    parent["mC"] = str(mc + 1)
    parent[f"C{mc + 1}"] = new_h
    if "_order" in parent and f"C{mc + 1}" not in parent["_order"].split("\x00"):
        parent["_order"] += f"\x00C{mc + 1}"

    first_sg = next((i for i, b in enumerate(blocks) if b.get("ObjTp") == "Sg"), len(blocks))
    blocks.insert(first_sg, ext_blk)

    errors = smw_tool.validate_blocks(blocks)
    if errors:
        print(json.dumps({"ok": False, "errors": errors}))
        return 1

    out_path = args.out.resolve() if args.out else smw_path
    out_path.write_bytes(smw_tool.dump_smw(blocks, eol))
    print(json.dumps({
        "ok": True,
        "handle": int(new_h),
        "smC": ext_code,
        "name": ext_kv.get("Name"),
        "parentSm": int(args.parent_sm),
        "out": str(out_path),
    }, indent=2))
    return 0


def _diff_lists(old_list: list[str], new_list: list[str]) -> dict[str, list[str]]:
    oset, nset = set(old_list), set(new_list)
    return {
        "added": [x for x in new_list if x not in oset],
        "removed": [x for x in old_list if x not in nset],
    }


def cmd_diff_chd(args: argparse.Namespace) -> int:
    new_path = (args.new_chd or args.chd).resolve() if (args.new_chd or args.chd) else None
    if not new_path or not new_path.is_file():
        print(json.dumps({"ok": False, "error": "missing_new_chd"}))
        return 1
    new_chd = parse_chd_file(new_path)

    old_chd: dict[str, Any] | None = None
    smw_wired_by_comp: dict[str, list[str]] = {}
    if args.old_chd:
        old_chd = parse_chd_file(args.old_chd.resolve())
    elif args.smw:
        smw_path = args.smw.resolve()
        blocks, _ = smw_tool.parse_smw(smw_path)
        smap = _sig_map_from_smw(blocks)
        for b in blocks:
            if b.get("ObjTp") == "Sm" and "ChdH" in b:
                w = _wired_cues(b, smap)
                sigs = list(w["inputs"].values()) + list(w["outputs"].values())
                if sigs:
                    smw_wired_by_comp.setdefault(b.get("Nm", ""), []).extend(sigs)
        vtp = next((b for b in blocks if b.get("ObjTp") == "VTP" and b.get("SGDFile", "").lower().endswith(".chd2")), None)
        if vtp:
            sidecar = smw_path.parent / vtp["SGDFile"]
            if sidecar.is_file():
                old_chd = parse_chd_file(sidecar)
        if old_chd is None:
            # Synthesize minimal component map from .smw ObjTp=CHD + Sm blocks
            comps: dict[str, dict[str, Any]] = {}
            chd_map = {b.get("H"): b for b in blocks if b.get("ObjTp") == "CHD"}
            for b in blocks:
                if b.get("ObjTp") == "Sm" and "ChdH" in b:
                    ci = chd_map.get(b.get("ChdH"), {})
                    nm = ci.get("ChdMod") or b.get("Nm", "?")
                    comps[nm] = {
                        "name": nm,
                        "smplCName": ci.get("SimplCName", ""),
                        "controlJoinId": b.get("P1", "").rstrip("d"),
                        "digitalIn": [], "digitalOut": [], "analogIn": [], "analogOut": [], "serialIn": [], "serialOut": [],
                    }
            old_chd = {"path": str(smw_path), "contractId": None, "dateTimeUTC": None, "components": comps, "integrityErrors": []}
    else:
        print(json.dumps({"ok": False, "error": "specify --old-chd or --smw"}))
        return 1

    old_c = old_chd["components"]
    new_c = new_chd["components"]
    added_comps = sorted(set(new_c) - set(old_c))
    removed_comps = sorted(set(old_c) - set(new_c))
    changed_comps: list[dict[str, Any]] = []
    for name in sorted(set(old_c) & set(new_c)):
        oc, nc = old_c[name], new_c[name]
        cue_diffs = {}
        for k in ("digitalIn", "digitalOut", "analogIn", "analogOut", "serialIn", "serialOut"):
            dl = _diff_lists(oc.get(k, []), nc.get(k, []))
            if dl["added"] or dl["removed"]:
                cue_diffs[k] = dl
        id_changed = oc.get("controlJoinId") != nc.get("controlJoinId")
        if cue_diffs or id_changed:
            changed_comps.append({
                "component": name,
                "controlJoinIdChanged": id_changed,
                "oldControlJoinId": oc.get("controlJoinId"),
                "newControlJoinId": nc.get("controlJoinId"),
                "cueChanges": cue_diffs,
            })

    comment_out_risk = {c: smw_wired_by_comp.get(c, []) for c in removed_comps if smw_wired_by_comp.get(c)}
    integrity_errors = list(new_chd["integrityErrors"])
    print(json.dumps({
        "ok": len(integrity_errors) == 0,
        "contractIdChanged": old_chd.get("contractId") != new_chd.get("contractId"),
        "oldContractId": old_chd.get("contractId"),
        "newContractId": new_chd.get("contractId"),
        "oldDateTimeUTC": old_chd.get("dateTimeUTC"),
        "newDateTimeUTC": new_chd.get("dateTimeUTC"),
        "addedComponents": added_comps,
        "removedComponents": removed_comps,
        "changedComponents": changed_comps,
        "commentOutRiskSignals": comment_out_risk,
        "integrityErrors": integrity_errors,
    }, indent=2))
    return 0 if not integrity_errors else 1


def _build_chd_snapshot(smw_path: Path) -> dict[str, Any]:
    blocks, _ = smw_tool.parse_smw(smw_path)
    smap = _sig_map_from_smw(blocks)
    vtps = [{k: v for k, v in b.items() if k != "_order"} for b in blocks if b.get("ObjTp") == "VTP"]
    chds = [{k: v for k, v in b.items() if k != "_order"} for b in blocks if b.get("ObjTp") == "CHD"]
    syms: list[dict[str, Any]] = []
    for b in blocks:
        if b.get("ObjTp") == "Sm" and "ChdH" in b:
            nm = b.get("Nm", "")
            syms.append({
                "h": b.get("H"),
                "chdH": b.get("ChdH"),
                "name": nm,
                "commentedOut": nm.startswith("//"),
                "prH": b.get("PrH"),
                "cf": b.get("CF"),
                "controlJoinId": b.get("P1", "").rstrip("d"),
                "wired": _wired_cues(b, smap),
            })
    return {"smw": str(smw_path), "vtpEntries": vtps, "chdObjects": chds, "symbols": syms}


def cmd_snapshot_chd(args: argparse.Namespace) -> int:
    snap = _build_chd_snapshot(args.smw.resolve())
    out = args.out.resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(snap, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": True, "snapshot": str(out), "symbolCount": len(snap["symbols"]), "vtpCount": len(snap["vtpEntries"])}, indent=2))
    return 0


def cmd_verify_sync(args: argparse.Namespace) -> int:
    smw_path = args.smw.resolve()
    pre = json.loads(args.snapshot.resolve().read_text(encoding="utf-8-sig"))
    post = _build_chd_snapshot(smw_path)
    new_chd = parse_chd_file(args.chd.resolve())

    pre_by_key = {(s["prH"], s["name"].lstrip("/")): s for s in pre.get("symbols", [])}
    post_by_key = {(s["prH"], s["name"].lstrip("/")): s for s in post.get("symbols", [])}

    lost_connections: list[dict[str, Any]] = []
    newly_commented: list[str] = []
    for key, ps in pre_by_key.items():
        if key not in post_by_key:
            lost_connections.append({"key": list(key), "reason": "symbol_missing_after_sync", "preWired": ps["wired"]})
            continue
        ns = post_by_key[key]
        if ns["commentedOut"] and not ps["commentedOut"]:
            newly_commented.append(ns["name"])
            continue
        for side in ("inputs", "outputs"):
            for idx, sig in ps["wired"][side].items():
                if ns["wired"][side].get(idx) != sig:
                    lost_connections.append({
                        "key": list(key),
                        "side": side,
                        "index": idx,
                        "before": sig,
                        "after": ns["wired"][side].get(idx),
                    })

    vtp_updated = False
    sidecar_match = False
    target_cid = new_chd.get("contractId")
    for vtp in post.get("vtpEntries", []):
        if vtp.get("ContractID") == target_cid:
            vtp_updated = True
        sgd = vtp.get("SGDFile", "")
        if sgd:
            sc_path = smw_path.parent / sgd
            if sc_path.is_file():
                sc_parsed = parse_chd_file(sc_path)
                if sc_parsed.get("contractId") == target_cid and sc_parsed.get("dateTimeUTC") == new_chd.get("dateTimeUTC"):
                    sidecar_match = True

    ok = len(lost_connections) == 0 and len(new_chd["integrityErrors"]) == 0
    print(json.dumps({
        "ok": ok,
        "lostConnections": lost_connections,
        "newlyCommentedOut": newly_commented,
        "vtpContractIdMatched": vtp_updated,
        "sidecarChd2Matched": sidecar_match,
        "chdIntegrityErrors": new_chd["integrityErrors"],
    }, indent=2))
    return 0 if ok else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_cat = sub.add_parser("catalog", help="Query symlib2.tio/iodev.tio for device extenders across all equipment types")
    p_cat.add_argument("--device", help="Device name or code (e.g. TSW-770, CEN-GWEXER, 'XPanel 3.0 Crestron HTML5')")
    p_cat.add_argument("--extender", help="Extender SmC code or name (e.g. 633 or 'Ethernet Offline Manager.')")
    p_cat.add_argument("--list-categories", action="store_true")
    p_cat.add_argument("--symlib", type=Path, default=DEFAULT_SYMLIB)
    p_cat.add_argument("--iodev", type=Path, default=DEFAULT_IODEV)
    p_cat.set_defaults(func=cmd_catalog)

    p_ins = sub.add_parser("inspect-smw", help="Report all 4 extender families inside an .smw file")
    p_ins.add_argument("smw", type=Path)
    p_ins.add_argument("--symlib", type=Path, default=DEFAULT_SYMLIB)
    p_ins.set_defaults(func=cmd_inspect_smw)

    p_add = sub.add_parser("add-device-extender", help="Deterministically add a Device Extender (IsDvcExt=True) to a parent Sm handle")
    p_add.add_argument("smw", type=Path)
    p_add.add_argument("--parent-sm", type=int, required=True)
    p_add.add_argument("--code", required=True, help="Extender SmC code (from 'catalog --device')")
    p_add.add_argument("--input", action="append", default=[], help="<idx>=<SignalName>:<digital|analog|serial>")
    p_add.add_argument("--output", action="append", default=[], help="<idx>=<SignalName>:<digital|analog|serial>")
    p_add.add_argument("--param", action="append", default=[], help="<idx>=<value>")
    p_add.add_argument("--force", action="store_true")
    p_add.add_argument("--out", type=Path)
    p_add.add_argument("--symlib", type=Path, default=DEFAULT_SYMLIB)
    p_add.set_defaults(func=cmd_add_device_extender)

    p_diff = sub.add_parser("diff-chd", help="Validate .chd integrity and diff against an older .chd or .smw")
    p_diff.add_argument("--smw", type=Path)
    p_diff.add_argument("--old-chd", type=Path)
    p_diff.add_argument("--new-chd", type=Path)
    p_diff.add_argument("--chd", type=Path)
    p_diff.set_defaults(func=cmd_diff_chd)

    p_sn = sub.add_parser("snapshot-chd", help="Snapshot CHD extender wiring before running SIMPL Windows sync")
    p_sn.add_argument("--smw", type=Path, required=True)
    p_sn.add_argument("--out", type=Path, required=True)
    p_sn.set_defaults(func=cmd_snapshot_chd)

    p_vs = sub.add_parser("verify-sync", help="Verify zero signal loss after SIMPL Windows CHD sync")
    p_vs.add_argument("--smw", type=Path, required=True)
    p_vs.add_argument("--snapshot", type=Path, required=True)
    p_vs.add_argument("--chd", type=Path, required=True)
    p_vs.set_defaults(func=cmd_verify_sync)

    args = parser.parse_args()
    try:
        return args.func(args)
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
