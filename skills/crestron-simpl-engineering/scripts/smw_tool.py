#!/usr/bin/env python3
"""Inspect, validate, and deterministically edit Crestron SIMPL Windows (.smw) files."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple

SIG_TYPE_TO_CODE = {"digital": None, "analog": "2", "serial": "4"}
CODE_TO_SIG_TYPE = {None: "digital", "": "digital", "2": "analog", "4": "serial"}


def parse_smw(path: Path) -> Tuple[List[Dict[str, str]], str]:
    raw = path.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    text = raw.decode("latin1")
    blocks: List[Dict[str, str]] = []
    for match in re.finditer(r"\[\r?\n(.*?)\r?\n\]", text, re.S):
        entry: Dict[str, str] = {}
        order: List[str] = []
        for line in re.split(r"\r?\n", match.group(1)):
            if "=" in line:
                k, v = line.split("=", 1)
                entry[k] = v
                order.append(k)
        entry["_order"] = "\x00".join(order)
        blocks.append(entry)
    return blocks, eol


def dump_smw(blocks: List[Dict[str, str]], eol: str = "\r\n") -> bytes:
    parts: List[str] = []
    for blk in blocks:
        order = blk.get("_order", "").split("\x00") if blk.get("_order") else []
        seen = set()
        lines: List[str] = []
        for k in order:
            if k in blk and k != "_order":
                lines.append(f"{k}={blk[k]}")
                seen.add(k)
        for k, v in blk.items():
            if k != "_order" and k not in seen:
                lines.append(f"{k}={v}")
        parts.append(f"[{eol}{eol.join(lines)}{eol}]")
    return (eol.join(parts) + eol).encode("latin1")


def next_handle(blocks: List[Dict[str, str]], obj_tp: str) -> int:
    vals = [int(b["H"]) for b in blocks if b.get("ObjTp") == obj_tp and b.get("H", "").isdigit()]
    floor = 3 if obj_tp == "Sg" else 0
    return max(vals, default=floor) + 1


def find_block(blocks: List[Dict[str, str]], obj_tp: str, handle: str) -> Dict[str, str] | None:
    return next((b for b in blocks if b.get("ObjTp") == obj_tp and b.get("H") == handle), None)


def find_logic_folder(blocks: List[Dict[str, str]]) -> Dict[str, str]:
    blk = next((b for b in blocks if b.get("ObjTp") == "Sm" and b.get("SmC") == "156" and b.get("Nm") == "Logic"), None)
    if blk is None:
        raise ValueError("Logic folder (ObjTp=Sm, SmC=156) not found")
    return blk


def validate_blocks(blocks: List[Dict[str, str]]) -> List[str]:
    errors: List[str] = []
    handles_by_type: Dict[str, set[str]] = {}
    for idx, b in enumerate(blocks):
        tp = b.get("ObjTp")
        h = b.get("H")
        if tp and h:
            seen = handles_by_type.setdefault(tp, set())
            if h in seen:
                errors.append(f"duplicate handle {tp} H={h} (block {idx})")
            seen.add(h)
    sg_handles = handles_by_type.get("Sg", set())
    sm_handles = handles_by_type.get("Sm", set())
    for b in blocks:
        if b.get("ObjTp") != "Sm":
            continue
        sh = b.get("H", "?")
        mc = int(b["mC"]) if b.get("mC", "").isdigit() else 0
        for i in range(1, mc + 1):
            ch = b.get(f"C{i}")
            if not ch or ch not in sm_handles:
                errors.append(f"Sm H={sh} missing child C{i}={ch}")
        mi = int(b["mI"]) if b.get("mI", "").isdigit() else 0
        for i in range(1, mi + 1):
            sig = b.get(f"I{i}")
            if sig and sig not in {"0", "1", "2", "3"} and sig not in sg_handles:
                errors.append(f"Sm H={sh} I{i}={sig} references missing signal")
        mo = int(b["mO"]) if b.get("mO", "").isdigit() else 0
        for i in range(1, mo + 1):
            sig = b.get(f"O{i}")
            if sig and sig not in {"0", "1", "2", "3"} and sig not in sg_handles:
                errors.append(f"Sm H={sh} O{i}={sig} references missing signal")
        mp = int(b["mP"]) if b.get("mP", "").isdigit() else 0
        for i in range(1, mp + 1):
            if f"P{i}" not in b:
                errors.append(f"Sm H={sh} missing parameter P{i}")
    return errors


def cmd_inspect(args: argparse.Namespace) -> int:
    blocks, _ = parse_smw(args.smw)
    hd = next((b for b in blocks if b.get("ObjTp") == "Hd"), {})
    fs = next((b for b in blocks if b.get("ObjTp") == "FSgntr"), {})
    signals = [
        {"h": int(b["H"]), "name": b.get("Nm", ""), "type": CODE_TO_SIG_TYPE.get(b.get("SgTp"), "unknown")}
        for b in blocks if b.get("ObjTp") == "Sg"
    ]
    logic = find_logic_folder(blocks)
    logic_children = []
    mc = int(logic["mC"]) if logic.get("mC", "").isdigit() else 0
    for i in range(1, mc + 1):
        ch = find_block(blocks, "Sm", logic.get(f"C{i}", ""))
        if ch:
            logic_children.append({
                "h": int(ch["H"]),
                "smC": ch.get("SmC"),
                "name": ch.get("Nm"),
                "inputs": [ch.get(f"I{k}", "") for k in range(1, int(ch.get("mI", "0") or 0) + 1)],
                "outputs": [ch.get(f"O{k}", "") for k in range(1, int(ch.get("mO", "0") or 0) + 1)],
                "params": [ch.get(f"P{k}", "") for k in range(1, int(ch.get("mP", "0") or 0) + 1)],
            })
    print(json.dumps({
        "relVrs": fs.get("RelVrs"),
        "programName": hd.get("PrNm"),
        "programIdTag": hd.get("PIT"),
        "dbVr": hd.get("DbVr"),
        "dvcDbVr": hd.get("DvcDbVr"),
        "processorCode": hd.get("CnC"),
        "blockCount": len(blocks),
        "logicSymbols": logic_children,
        "signals": signals,
        "validationErrors": validate_blocks(blocks),
    }, indent=2))
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    blocks, _ = parse_smw(args.smw)
    errors = validate_blocks(blocks)
    print(json.dumps({"ok": len(errors) == 0, "errors": errors, "blocks": len(blocks)}, indent=2))
    return 0 if not errors else 1


def ensure_signal(blocks: List[Dict[str, str]], name: str, sig_type: str) -> str:
    if name == "_SKIP_":
        return ""
    existing = next((b for b in blocks if b.get("ObjTp") == "Sg" and b.get("Nm") == name), None)
    if existing:
        want = SIG_TYPE_TO_CODE[sig_type]
        if existing.get("SgTp") != want:
            raise ValueError(f"signal '{name}' exists with SgTp={existing.get('SgTp')}, expected {want}")
        return existing["H"]
    h = str(next_handle(blocks, "Sg"))
    blk: Dict[str, str] = {"ObjTp": "Sg", "H": h, "Nm": name}
    code = SIG_TYPE_TO_CODE[sig_type]
    if code:
        blk["SgTp"] = code
    blk["_order"] = "\x00".join(blk.keys())
    blocks.append(blk)
    return h


def cmd_add_signal(args: argparse.Namespace) -> int:
    blocks, eol = parse_smw(args.smw)
    h = ensure_signal(blocks, args.name, args.type)
    errors = validate_blocks(blocks)
    if errors:
        raise ValueError("; ".join(errors))
    out = args.out or args.smw
    out.write_bytes(dump_smw(blocks, eol))
    print(json.dumps({"ok": True, "signal": args.name, "type": args.type, "handle": int(h), "out": str(out)}))
    return 0


def cmd_add_usp(args: argparse.Namespace) -> int:
    blocks, eol = parse_smw(args.smw)
    logic = find_logic_folder(blocks)
    sym_h = str(next_handle(blocks, "Sm"))
    mc = int(logic["mC"]) if logic.get("mC", "").isdigit() else 0
    logic["mC"] = str(mc + 1)
    logic[f"C{mc + 1}"] = sym_h
    if "_order" in logic and f"C{mc + 1}" not in logic["_order"].split("\x00"):
        logic["_order"] += f"\x00C{mc + 1}"

    def _resolve_pin(spec: str) -> str:
        s = spec.strip()
        if not s or s == "_SKIP_" or s.startswith("_SKIP_:"):
            return ""
        if ":" not in s:
            raise ValueError(f"pin spec must be Name:digital|analog|serial (or _SKIP_): {spec}")
        nm, tp = s.split(":", 1)
        if nm == "_SKIP_":
            return ""
        return ensure_signal(blocks, nm, tp)

    inputs = [_resolve_pin(spec) for spec in args.input]
    outputs = [_resolve_pin(spec) for spec in args.output]
    params = [""] + ([""] * max(0, args.skip_params)) + list(args.param)
    smc = "103"
    if args.module.lower().endswith(".umc"):
        smc = "155"
    elif args.module.lower().endswith(".ush"):
        smc = "103"

    blk: Dict[str, str] = {
        "ObjTp": "Sm",
        "H": sym_h,
        "SmC": smc,
        "Nm": args.module,
        "ObjVer": "1",
        "PrH": logic["H"],
        "CF": "2",
    }
    if args.n1i:
        blk["n1I"] = str(args.n1i)
    if args.n2i:
        blk["n2I"] = str(args.n2i)
    if args.n1o:
        blk["n1O"] = str(args.n1o)
    blk["mI"] = str(len(inputs))
    for i, sig_h in enumerate(inputs, 1):
        if sig_h:
            blk[f"I{i}"] = sig_h
    blk["mO"] = str(len(outputs))
    blk["tO"] = str(len(outputs))
    for i, sig_h in enumerate(outputs, 1):
        if sig_h:
            blk[f"O{i}"] = sig_h
    blk["mP"] = str(len(params))
    for i, pval in enumerate(params, 1):
        blk[f"P{i}"] = pval
    blk["_order"] = "\x00".join(blk.keys())
    first_sg = next((i for i, b in enumerate(blocks) if b.get("ObjTp") == "Sg"), len(blocks))
    blocks.insert(first_sg, blk)

    errors = validate_blocks(blocks)
    if errors:
        raise ValueError("; ".join(errors))
    out = args.out or args.smw
    out.write_bytes(dump_smw(blocks, eol))
    print(json.dumps({"ok": True, "symbolHandle": int(sym_h), "module": args.module, "out": str(out)}))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ins = sub.add_parser("inspect")
    p_ins.add_argument("smw", type=Path)
    p_ins.set_defaults(func=cmd_inspect)

    p_val = sub.add_parser("validate")
    p_val.add_argument("smw", type=Path)
    p_val.set_defaults(func=cmd_validate)

    p_sig = sub.add_parser("add-signal")
    p_sig.add_argument("smw", type=Path)
    p_sig.add_argument("--name", required=True)
    p_sig.add_argument("--type", choices=("digital", "analog", "serial"), required=True)
    p_sig.add_argument("--out", type=Path)
    p_sig.set_defaults(func=cmd_add_signal)

    p_usp = sub.add_parser("add-usp")
    p_usp.add_argument("smw", type=Path)
    p_usp.add_argument("--module", required=True, help="Exact .usp, .ush, or .umc filename")
    p_usp.add_argument("--n1i", type=int, default=0)
    p_usp.add_argument("--n2i", type=int, default=0)
    p_usp.add_argument("--n1o", type=int, default=0)
    p_usp.add_argument("--input", action="append", default=[], help="SignalName:digital|analog|serial")
    p_usp.add_argument("--output", action="append", default=[], help="SignalName:digital|analog|serial")
    p_usp.add_argument("--skip-params", type=int, default=0, help="Number of leading _SKIP_ empty parameters after fixed P1")
    p_usp.add_argument("--param", action="append", default=[], help="Parameter value after fixed P1 and skips")
    p_usp.add_argument("--out", type=Path)
    p_usp.set_defaults(func=cmd_add_usp)

    args = parser.parse_args()
    try:
        return args.func(args)
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
