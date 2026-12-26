#!/usr/bin/env python3
"""Scaffold, generate contracts (.cse2j/.chd), and validate Crestron Construct / CH5 projects.

Python 3.10+ stdlib only. Auto-discovers installed Crestron Construct SDK 2.21.x
for crestron-template.zip and schema.json when not explicitly passed.
"""
from __future__ import annotations

import argparse
import datetime as dt
import io
import json
import os
import re
import shutil
import sys
import uuid
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

COMPONENT_WEIGHTS: dict[str, int] = {
    "ch5-button": 1,
    "ch5-toggle": 1,
    "ch5-slider": 2,
    "ch5-slider-button": 1,
    "ch5-image": 1,
    "ch5-text": 1,
    "ch5-datetime": 2,
    "ch5-jointotext-boolean": 1,
    "ch5-jointotext-numeric": 1,
    "ch5-jointotext-string": 1,
    "ch5-qrcode": 2,
    "ch5-html-div": 1,
    "ch5-advanced-button": 6,
    "ch5-tab-button": 6,
    "ch5-dpad": 6,
    "ch5-color-chip": 3,
    "ch5-color-picker": 8,
    "ch5-modal-dialog": 6,
    "ch5-overlay-panel": 6,
    "ch5-media-player": 10,
    "ch5-spinner": 5,
    "ch5-textinput": 4,
    "ch5-segmented-gauge": 4,
    "ch5-signal-level-gauge": 3,
    "ch5-wifi-signal-level-gauge": 3,
    "ch5-keypad": 25,
    "ch5-list": 25,
    "ch5-select": 20,
    "ch5-button-list": 22,
    "ch5-subpage-reference-list": 30,
    "ch5-background": 35,
    "ch5-video-switcher": 30,
    "ch5-video": 18,
}

PAGE_WEIGHT_WARN = 120

EVENT_SUFFIXES = ("_press", "_rel", "_hold", "_set", "_cmd", "_tx", "_trig", "_tog", "_en", "_dis")
STATE_SUFFIXES = ("_fb", "_vis", "_show", "_en", "_dis", "_busy", "_err")
PANEL_PREFIX_RE = re.compile(r"^(TP\d+_|MOB\d+_|WP\d+_|XP\d+_)", re.IGNORECASE)

DEFAULT_CONTRACT_SPEC: dict[str, Any] = {
    "name": "DemoUI",
    "version": "1.0.0.0",
    "components": {
        "Nav": {
            "events": {"boolean": ["Home_press", "Lighting_press", "Audio_press", "Settings_press"]},
            "states": {"boolean": ["Home_fb", "Lighting_fb", "Audio_fb", "Settings_fb"]},
        },
        "Room": {
            "events": {"boolean": ["Select_Room1_press", "Select_Room2_press"]},
            "states": {
                "boolean": ["Select_Room1_fb", "Select_Room2_fb"],
                "string": ["Active_Name_txt_fb"],
            },
        },
        "Lighting": {
            "events": {
                "boolean": ["Scene_On_press", "Scene_Off_press", "Zone1_tog_press"],
                "numeric": ["Zone1_lvl_set"],
            },
            "states": {
                "boolean": ["Scene_On_fb", "Scene_Off_fb", "Zone1_tog_fb"],
                "numeric": ["Zone1_lvl_fb"],
            },
        },
        "Audio": {
            "events": {
                "boolean": ["Mute_tog_press", "Vol_Up_press", "Vol_Down_press"],
                "numeric": ["Vol_lvl_set"],
            },
            "states": {
                "boolean": ["Mute_fb"],
                "numeric": ["Vol_lvl_fb"],
                "string": ["Source_Name_txt_fb"],
            },
        },
    },
}

DEFAULT_NUMERIC_JOIN_MAP: list[dict[str, Any]] = [
    {"type": "digital", "joinId": 1, "signal": "TP1_Nav_Home", "notes": "press=1, fb=1"},
    {"type": "digital", "joinId": 2, "signal": "TP1_Nav_Lighting", "notes": "press=2, fb=2"},
    {"type": "digital", "joinId": 3, "signal": "TP1_Nav_Audio", "notes": "press=3, fb=3"},
    {"type": "digital", "joinId": 4, "signal": "TP1_Nav_Settings", "notes": "press=4, fb=4"},
    {"type": "digital", "joinId": 10, "signal": "TP1_Room_Select_1", "notes": "press=10, fb=10"},
    {"type": "digital", "joinId": 11, "signal": "TP1_Room_Select_2", "notes": "press=11, fb=11"},
    {"type": "digital", "joinId": 20, "signal": "TP1_Lighting_Scene_On", "notes": "press=20, fb=20"},
    {"type": "digital", "joinId": 21, "signal": "TP1_Lighting_Scene_Off", "notes": "press=21, fb=21"},
    {"type": "digital", "joinId": 22, "signal": "TP1_Lighting_Zone1_tog", "notes": "press=22, fb=22"},
    {"type": "digital", "joinId": 30, "signal": "TP1_Audio_Mute_tog", "notes": "press=30, fb=30"},
    {"type": "digital", "joinId": 31, "signal": "TP1_Audio_Vol_Down", "notes": "press=31"},
    {"type": "digital", "joinId": 32, "signal": "TP1_Audio_Vol_Up", "notes": "press=32"},
    {"type": "analog", "joinId": 1, "signal": "TP1_Lighting_Zone1_lvl", "notes": "set=1, fb=1"},
    {"type": "analog", "joinId": 2, "signal": "TP1_Audio_Vol_lvl", "notes": "set=2, fb=2"},
    {"type": "serial", "joinId": 1, "signal": "TP1_Room_Active_Name_txt_fb", "notes": "fb=1"},
    {"type": "serial", "joinId": 2, "signal": "TP1_Audio_Source_Name_txt_fb", "notes": "fb=2"},
]

DEVICE_BREAKPOINTS_SCSS = """// Responsive breakpoints aligned with Crestron Construct resolutionData.json
// Note: Construct emits max-width with MQ_SLOP_PX = 1 (e.g. 1280px -> 1281px).
$bp-tsw-570-w: 641px;
$bp-tsw-770-w: 1281px;
$bp-tsw-1580-w: 1921px;
$bp-phone-portrait-w: 480px;
$bp-phone-landscape-h: 460px;

.ch5-demo-page {
  min-height: 100%;
  padding: max(16px, env(safe-area-inset-top)) max(16px, env(safe-area-inset-right))
    max(16px, env(safe-area-inset-bottom)) max(16px, env(safe-area-inset-left));
  display: grid;
  gap: 12px;
  box-sizing: border-box;
}

.ch5-demo-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 12px;
}

.ch5-demo-btn {
  min-height: 52px;
  min-width: 48px;
}

@media (max-width: $bp-tsw-570-w) {
  .ch5-demo-page { padding: 8px; gap: 8px; }
  .ch5-demo-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
}

@media (max-width: $bp-phone-portrait-w) {
  .ch5-demo-grid { grid-template-columns: 1fr; }
}

@media (max-height: $bp-phone-landscape-h) and (orientation: landscape) {
  .ch5-demo-page { padding: 8px; }
  .ch5-demo-btn { min-height: 44px; }
}
"""


BUILTIN_RESERVED_JOINS: dict[str, dict[str, int | None]] = {
    "states": {
        "Csig.All_Control_Systems_Online_fb": 18494,
        "Csig.Control_Systems_Offline_fb": 18495,
        "Csig.Backlight_On_fb": 17229,
        "Csig.Backlight_Off_fb": 17230,
        "Csig.Standby_Timeout_fb": 17203,
        "Csig.Ip_Address_fb": 17300,
        "Csig.Key_Click_Volume_fb": 17300,
        "Csig.All_Audio_Volume_fb": 17307,
        "Csig.System_WiFi_IP_Address_fb": 18226,
        "Csig.System_Media_Mute_fb": 18438,
        "Csig.System_Media_Unmute_fb": 18439,
        "Csig.Muted_fb": 27237,
        "Csig.Screensaver_on_fb": 29100,
        "Csig.Screensaver_off_fb": 29101,
        "Csig.Touch_Activity": None,
        "Csig.State_Synchronization": None,
        "Csig.Platform_Info": None,
        "Csig.Time": None,
    },
    "events": {
        "Csig.Standby_Timeout": 17203,
        "Csig.Backlight_On": 17229,
        "Csig.Backlight_Off": 17230,
        "Csig.Enter_Setup": 17242,
        "Csig.All_Audio_Volume": 17307,
        "Csig.All_Audio_Volume_Up": 17329,
        "Csig.All_Audio_Volume_Down": 17330,
        "Csig.System_Media_Mute": 18438,
        "Csig.System_Media_Unmute": 18439,
        "Csig.Muted": 27237,
        "Csig.Browser_URL": 28601,
        "Csig.Screensaver_on": 29100,
        "Csig.Screensaver_off": 29101,
        "Csig.Hard_Button_1.Press": None,
        "Csig.Hard_Button_2.Press": None,
        "Csig.Hard_Button_3.Press": None,
        "Csig.Hard_Button_4.Press": None,
        "Csig.Hard_Button_5.Press": None,
        "Csig.Reset_Activity_Timer": None,
        "Csig.Touch_Activity": None,
    },
}

OFFLINE_OVERLAY_HTML = """<div id="ch5-offline-overlay"
     class="ch5-offline-overlay"
     role="alertdialog"
     aria-modal="true"
     aria-live="assertive"
     data-ch5-show="Csig.Control_Systems_Offline_fb"
     data-ch5-noshow-type="display">
  <div class="ch5-offline-card">
    <div class="ch5-offline-spinner" aria-hidden="true"></div>
    <h2 class="ch5-offline-title">Control System Offline</h2>
    <p id="ch5-offline-detail" class="ch5-offline-detail">Waiting for connection to processor...</p>
    <div class="ch5-offline-meta">
      <span class="ch5-offline-meta-label">Panel IP:</span>
      <ch5-text receivestatelabel="Csig.Ip_Address_fb" label="N/A"></ch5-text>
    </div>
    <ch5-button class="ch5-offline-setup-btn" label="Panel Setup" sendeventonclick="Csig.Enter_Setup"></ch5-button>
  </div>
</div>
"""

OFFLINE_OVERLAY_SCSS = """.ch5-offline-overlay {
  position: fixed;
  inset: 0;
  z-index: 99999;
  display: none;
  align-items: center;
  justify-content: center;
  padding: 24px;
  background: rgba(11, 17, 32, 0.94);
  color: var(--theme-colors--theme-body-font-color, #f8fafc);
  box-sizing: border-box;
}

.ch5-offline-overlay.is-offline {
  display: flex;
}

.ch5-offline-card {
  width: min(100%, 440px);
  padding: 32px 28px;
  border-radius: 14px;
  background: var(--theme-colors--primary-background-color, #111827);
  border: 1px solid var(--theme-colors--theme-border-color, #334155);
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  gap: 14px;
}

.ch5-offline-spinner {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  border: 4px solid rgba(148, 163, 184, 0.3);
  border-top-color: var(--theme-colors--default-background-color, #0ea5e9);
  animation: ch5-offline-spin 1s linear infinite;
}

@keyframes ch5-offline-spin {
  to { transform: rotate(360deg); }
}

.ch5-offline-title {
  margin: 0;
  font-size: 1.4rem;
  font-weight: 600;
}

.ch5-offline-detail {
  margin: 0;
  font-size: 0.95rem;
  opacity: 0.85;
}

.ch5-offline-meta {
  display: flex;
  gap: 8px;
  align-items: center;
  font-size: 0.9rem;
  opacity: 0.8;
}

.ch5-offline-setup-btn {
  min-width: 140px;
  min-height: 48px;
}

body.is-webxpanel .ch5-offline-setup-btn {
  display: none;
}
"""

OFFLINE_OVERLAY_JS = """(function () {
  var GRACE_MS = 3000;
  var SIG_OFFLINE = 'Csig.Control_Systems_Offline_fb';
  var SIG_ONLINE = 'Csig.All_Control_Systems_Online_fb';
  var graceTimer = null;
  var isOnline = false;
  var subOfflineId = null;
  var subOnlineId = null;

  function getOverlay() {
    return document.getElementById('ch5-offline-overlay');
  }

  function setOfflineState(offline, reason) {
    var el = getOverlay();
    if (!el) return;
    el.classList.toggle('is-offline', Boolean(offline));
    var detail = document.getElementById('ch5-offline-detail');
    if (detail && reason) {
      detail.textContent = reason;
    }
  }

  function scheduleOffline(reason) {
    if (isOnline) return;
    if (graceTimer) clearTimeout(graceTimer);
    graceTimer = setTimeout(function () {
      if (!isOnline) setOfflineState(true, reason);
    }, GRACE_MS);
  }

  function markOnline() {
    isOnline = true;
    if (graceTimer) {
      clearTimeout(graceTimer);
      graceTimer = null;
    }
    setOfflineState(false, 'Connected');
  }

  function bindWebXPanel() {
    var wx = window.WebXPanel && (window.WebXPanel.default || window.WebXPanel);
    if (!wx || !wx.isActive) return;
    if (document.body) document.body.classList.add('is-webxpanel');
    var ev = wx.WebXPanelEvents || {};
    var onConnect = function () { markOnline(); };
    var onDisconnect = function (label) {
      return function () {
        isOnline = false;
        setOfflineState(true, label);
      };
    };
    if (ev.CONNECT_CIP) wx.addEventListener(ev.CONNECT_CIP, onConnect);
    if (ev.DISCONNECT_CIP) wx.addEventListener(ev.DISCONNECT_CIP, onDisconnect('Processor CIP session disconnected. Reconnecting...'));
    if (ev.DISCONNECT_WS) wx.addEventListener(ev.DISCONNECT_WS, onDisconnect('WebSocket disconnected. Reconnecting...'));
    if (ev.ERROR_WS) wx.addEventListener(ev.ERROR_WS, onDisconnect('WebSocket connection error.'));
    if (ev.NOT_AUTHORIZED) wx.addEventListener(ev.NOT_AUTHORIZED, onDisconnect('WebXPanel authentication required.'));
  }

  function cleanup() {
    if (graceTimer) {
      clearTimeout(graceTimer);
      graceTimer = null;
    }
    if (window.CrComLib && typeof window.CrComLib.unsubscribeState === 'function') {
      if (subOfflineId !== null) window.CrComLib.unsubscribeState('b', SIG_OFFLINE, subOfflineId);
      if (subOnlineId !== null) window.CrComLib.unsubscribeState('b', SIG_ONLINE, subOnlineId);
    }
    subOfflineId = null;
    subOnlineId = null;
  }

  function init() {
    bindWebXPanel();
    scheduleOffline('Waiting for connection to processor...');
    if (window.CrComLib && typeof window.CrComLib.subscribeState === 'function') {
      subOfflineId = window.CrComLib.subscribeState('b', SIG_OFFLINE, function (val) {
        if (val) {
          isOnline = false;
          setOfflineState(true, 'Control system reported offline.');
        } else {
          markOnline();
        }
      });
      subOnlineId = window.CrComLib.subscribeState('b', SIG_ONLINE, function (val) {
        if (val) {
          markOnline();
        } else {
          isOnline = false;
          scheduleOffline('Control system connection lost. Reconnecting...');
        }
      });
    }
    window.addEventListener('pagehide', cleanup, { once: true });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init, { once: true });
  } else {
    init();
  }
})();
"""


def find_construct_sdk_zip() -> Path | None:
    appdata = os.environ.get("APPDATA", "")
    if not appdata:
        return None
    staging = Path(appdata) / "crestron-construct" / "AppStorage" / "data" / "ui" / "sdk" / "staging"
    if not staging.is_dir():
        return None
    zips = sorted(staging.glob("*.zip"), reverse=True)
    return zips[0] if zips else None


def load_schema_from_path_or_sdk(schema_path: Path | None) -> dict[str, Any]:
    if schema_path:
        return json.loads(schema_path.read_text(encoding="utf-8-sig"))
    sdk_zip = find_construct_sdk_zip()
    if not sdk_zip:
        raise FileNotFoundError("Could not locate Crestron Construct SDK zip; pass --schema explicitly.")
    with zipfile.ZipFile(sdk_zip) as z:
        for name in z.namelist():
            if name.endswith("/data/schema.json"):
                return json.loads(z.read(name).decode("utf-8-sig"))
    raise FileNotFoundError(f"data/schema.json not found inside {sdk_zip}")


def load_reserved_joins() -> dict[str, set[str]]:
    catalog: dict[str, set[str]] = {
        "states": set(BUILTIN_RESERVED_JOINS["states"].keys()),
        "events": set(BUILTIN_RESERVED_JOINS["events"].keys()),
    }
    appdata = os.environ.get("APPDATA", "")
    if not appdata:
        return catalog
    rj_path = (
        Path(appdata)
        / "crestron-construct"
        / "AppStorage"
        / "Plugins"
        / "Server"
        / "UiEditor"
        / "Import"
        / "IMPORT_RESOURCES"
        / "ReservedJoinTemplates"
        / "ReservedJoins.json"
    )
    if not rj_path.is_file():
        return catalog
    try:
        data = json.loads(rj_path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError):
        return catalog
    prefix = data.get("prefix", "Csig.")
    for dev_def in (data.get("devices") or {}).values():
        if not isinstance(dev_def, dict):
            continue
        for sig_type in ("boolean", "numeric", "string"):
            st_bucket = (dev_def.get("states") or {}).get(sig_type) or {}
            for item in st_bucket.values():
                if isinstance(item, dict) and item.get("signalName"):
                    catalog["states"].add(f"{prefix}{item['signalName']}")
            ev_bucket = (dev_def.get("events") or {}).get(sig_type) or {}
            for sig_name in ev_bucket.keys():
                if sig_name:
                    catalog["events"].add(f"{prefix}{sig_name}")
    return catalog


def build_contract_artifacts(spec: dict[str, Any], out_dir: Path) -> dict[str, Any]:
    name = spec.get("name", "ConstructUI")
    version = spec.get("version", "1.0.0.0")
    ts = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    contract_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f"crestron-contract:{name}:{version}"))

    signals: dict[str, dict[str, Any]] = {
        "states": {"boolean": {}, "numeric": {}, "string": {}},
        "events": {"boolean": {}, "numeric": {}, "string": {}},
    }
    join_map: list[dict[str, Any]] = []
    chd_blocks: list[str] = []

    components: dict[str, Any] = spec.get("components", {})
    used_so_ids: set[int] = set()
    next_so_id = 1
    order_lines: list[str] = []
    for comp_idx, (comp_name, comp_def) in enumerate(components.items(), start=1):
        explicit_so = comp_def.get("smartObjectId")
        if explicit_so is not None:
            so_id = int(explicit_so)
            if so_id < 1 or so_id in used_so_ids:
                raise ValueError(f"Invalid or duplicate smartObjectId {so_id} on component '{comp_name}'")
        else:
            while next_so_id in used_so_ids:
                next_so_id += 1
            so_id = next_so_id
            next_so_id += 1
        used_so_ids.add(so_id)
        so_key = str(so_id)

        comp_events = comp_def.get("events", {})
        comp_states = comp_def.get("states", {})
        dig_in: list[str] = []
        ana_in: list[str] = []
        ser_in: list[str] = []
        dig_out: list[str] = []
        ana_out: list[str] = []
        ser_out: list[str] = []

        for direction, bucket in (("states", comp_states), ("events", comp_events)):
            for sig_type in ("boolean", "numeric", "string"):
                jid = 1
                for sig_name in bucket.get(sig_type, []):
                    full = f"{comp_name}.{sig_name}"
                    if direction == "events":
                        signals["events"][sig_type][full] = {
                            "joinId": jid,
                            "smartObjectId": so_id,
                        }
                    else:
                        signals["states"][sig_type].setdefault(so_key, {})[str(jid)] = full
                    join_map.append({
                        "signal": full,
                        "direction": direction,
                        "type": sig_type,
                        "smartObjectId": so_id,
                        "joinId": jid,
                        "simplDirection": "input_to_panel" if direction == "states" else "output_from_panel",
                    })
                    if direction == "states":
                        if sig_type == "boolean":
                            dig_in.append(sig_name)
                        elif sig_type == "numeric":
                            ana_in.append(sig_name)
                        else:
                            ser_in.append(sig_name)
                    else:
                        if sig_type == "boolean":
                            dig_out.append(sig_name)
                        elif sig_type == "numeric":
                            ana_out.append(sig_name)
                        else:
                            ser_out.append(sig_name)
                    jid += 1

        order_lines.append(f"Order{comp_idx}=CHD")
        order_lines.append(f"Child{comp_idx}={comp_idx}")

        sym_lines = [
            "[",
            "ObjTp=Symbol",
            f"Name={comp_name}",
            f"SmplCName={comp_name} (Control Join Id {so_id})",
            f"Code={so_id}",
            "SMWRev=4.28.00",
            "Expand=expand_randomly",
            f"MinVariableInputs={len(dig_in)}",
            f"MaxVariableInputs={len(dig_in)}",
            f"MinVariableOutputs={len(dig_out)}",
            f"MaxVariableOutputs={len(dig_out)}",
            f"MinVariableInputsList2={len(ana_in)}",
            f"MaxVariableInputsList2={len(ana_in)}",
            f"MinVariableOutputsList2={len(ana_out)}",
            f"MaxVariableOutputsList2={len(ana_out)}",
            f"MinVariableInputsList3={len(ser_in)}",
            f"MaxVariableInputsList3={len(ser_in)}",
            f"MinVariableOutputsList3={len(ser_out)}",
            f"MaxVariableOutputsList3={len(ser_out)}",
        ]
        for idx, sn in enumerate(dig_in, start=1):
            sym_lines.extend([f"InputCue{idx}={sn}", f"InputSigType{idx}=Digital"])
        for idx, sn in enumerate(dig_out, start=1):
            sym_lines.extend([f"OutputCue{idx}={sn}", f"OutputSigType{idx}=Digital"])
        for idx, sn in enumerate(ana_in, start=1):
            sym_lines.extend([f"InputList2Cue{idx}={sn}", f"InputList2SigType{idx}=Analog"])
        for idx, sn in enumerate(ana_out, start=1):
            sym_lines.extend([f"OutputList2Cue{idx}={sn}", f"OutputList2SigType{idx}=Analog"])
        for idx, sn in enumerate(ser_in, start=1):
            sym_lines.extend([f"InputList3Cue{idx}={sn}", f"InputList3SigType{idx}=Serial"])
        for idx, sn in enumerate(ser_out, start=1):
            sym_lines.extend([f"OutputList3Cue{idx}={sn}", f"OutputList3SigType{idx}=Serial"])
        sym_lines.extend([
            "ParamCue1=Control Join Id",
            "ParamSigType1=Constant",
            "ParentChdFolder=1",
            "]",
        ])

        chd_blocks.append("\r\n".join([
            "[",
            "ObjTp=CHD",
            f"H={comp_idx}",
            f"ChdCode={so_id}",
            "ParentChdFolder=1",
            "]",
            *sym_lines,
            "[",
            "ObjTp=Dp",
            "Tp=1",
            "HD=TRUE",
            "NF=1",
            "DNF=1",
            "EncFmt=0",
            "DVLF=1",
            "Sgn=0",
            f"H={comp_idx}",
            f"DV={so_id}d",
            "]",
        ]))

    cse2j = {
        "name": name,
        "timestamp": ts,
        "version": version,
        "schema_version": 1,
        "extra_value": f"Program for {name}",
        "signals": signals,
    }
    cse2j_path = out_dir / "config" / "contract.cse2j"
    cse2j_path.parent.mkdir(parents=True, exist_ok=True)
    cse2j_path.write_text(json.dumps(cse2j, indent=2) + "\n", encoding="utf-8")

    chd_path = out_dir / "output" / "contract" / "programming" / "SIMPL" / f"{name}.chd"
    chd_path.parent.mkdir(parents=True, exist_ok=True)
    chd_header = "\r\n".join([
        "[",
        "ObjTp=FSgntr",
        "Sgntr=CHD",
        "RelVrs=1",
        "Schema=1",
        "]",
        "[",
        "ObjTp=Hd",
        "Schema=1",
        f"ProjectFile={name}.cuip",
        f"ContractID={contract_id}",
        f"CEProjectVer={version}",
        f"DateTimeUTC={ts}",
        "Cmn1=CrestronConstruct.EXE",
        "]",
        "[",
        "ObjTp=Folder",
        "Name=_reserved_",
        "Hint=reserved to define hierarchy directly under the touch screen",
        "H=1",
        f"MaxChildren={len(components)}",
        *order_lines,
        "]",
    ])
    chd_content = chd_header + ("\r\n" + "\r\n".join(chd_blocks) if chd_blocks else "") + "\r\n"
    with chd_path.open("w", encoding="utf-8", newline="") as fh:
        fh.write(chd_content)

    join_map_path = out_dir / "output" / "contract" / "join-map.json"
    join_map_path.write_text(
        json.dumps({"name": name, "version": version, "contractMode": "extender", "signals": join_map}, indent=2) + "\n",
        encoding="utf-8",
    )

    return {
        "ok": True,
        "name": name,
        "contractMode": "extender",
        "cse2j": str(cse2j_path),
        "chd": str(chd_path),
        "joinMap": str(join_map_path),
        "componentCount": len(components),
        "signalCount": len(join_map),
    }


def _page_html(page_name: str, join_mode: str = "contract") -> str:
    if join_mode == "numeric":
        if page_name == "home":
            return """<section class="ch5-demo-page" id="home-page">
  <header>
    <ch5-text receivestatelabel="1" label="Room Control"></ch5-text>
  </header>
  <div class="ch5-demo-grid">
    <ch5-button class="ch5-demo-btn" label="Room 1" sendeventonclick="10" receivestateselected="10"></ch5-button>
    <ch5-button class="ch5-demo-btn" label="Room 2" sendeventonclick="11" receivestateselected="11"></ch5-button>
    <ch5-button class="ch5-demo-btn" label="Lighting" sendeventonclick="2" receivestateselected="2"></ch5-button>
    <ch5-button class="ch5-demo-btn" label="Audio" sendeventonclick="3" receivestateselected="3"></ch5-button>
  </div>
</section>
"""
        if page_name == "lighting":
            return """<section class="ch5-demo-page" id="lighting-page">
  <div class="ch5-demo-grid">
    <ch5-button class="ch5-demo-btn" label="Lights On" sendeventonclick="20" receivestateselected="20"></ch5-button>
    <ch5-button class="ch5-demo-btn" label="Lights Off" sendeventonclick="21" receivestateselected="21"></ch5-button>
    <ch5-toggle label="Zone 1" sendeventonclick="22" receivestatevalue="22"></ch5-toggle>
  </div>
  <div>
    <ch5-slider min="0" max="65535" step="655" sendeventonchange="1" receivestatevalue="1"></ch5-slider>
  </div>
</section>
"""
        if page_name == "audio":
            return """<section class="ch5-demo-page" id="audio-page">
  <header>
    <ch5-text receivestatelabel="2" label="Audio"></ch5-text>
  </header>
  <div class="ch5-demo-grid">
    <ch5-button class="ch5-demo-btn" label="Mute" sendeventonclick="30" receivestateselected="30"></ch5-button>
    <ch5-button class="ch5-demo-btn" label="Vol -" sendeventonclick="31"></ch5-button>
    <ch5-button class="ch5-demo-btn" label="Vol +" sendeventonclick="32"></ch5-button>
  </div>
  <div>
    <ch5-slider min="0" max="65535" step="655" sendeventonchange="2" receivestatevalue="2"></ch5-slider>
  </div>
</section>
"""
        return f"""<section class="ch5-demo-page" id="{page_name}-page">
  <ch5-text label="{page_name.title()}"></ch5-text>
  <ch5-datetime display24hourformat="true"></ch5-datetime>
</section>
"""

    if page_name == "home":
        return """<section class="ch5-demo-page" id="home-page">
  <header>
    <ch5-text receivestatelabel="Room.Active_Name_txt_fb" label="Room Control"></ch5-text>
  </header>
  <div class="ch5-demo-grid">
    <ch5-button class="ch5-demo-btn" label="Room 1" sendeventonclick="Room.Select_Room1_press" receivestateselected="Room.Select_Room1_fb"></ch5-button>
    <ch5-button class="ch5-demo-btn" label="Room 2" sendeventonclick="Room.Select_Room2_press" receivestateselected="Room.Select_Room2_fb"></ch5-button>
    <ch5-button class="ch5-demo-btn" label="Lighting" sendeventonclick="Nav.Lighting_press" receivestateselected="Nav.Lighting_fb"></ch5-button>
    <ch5-button class="ch5-demo-btn" label="Audio" sendeventonclick="Nav.Audio_press" receivestateselected="Nav.Audio_fb"></ch5-button>
  </div>
</section>
"""
    if page_name == "lighting":
        return """<section class="ch5-demo-page" id="lighting-page">
  <div class="ch5-demo-grid">
    <ch5-button class="ch5-demo-btn" label="Lights On" sendeventonclick="Lighting.Scene_On_press" receivestateselected="Lighting.Scene_On_fb"></ch5-button>
    <ch5-button class="ch5-demo-btn" label="Lights Off" sendeventonclick="Lighting.Scene_Off_press" receivestateselected="Lighting.Scene_Off_fb"></ch5-button>
    <ch5-toggle label="Zone 1" sendeventonclick="Lighting.Zone1_tog_press" receivestatevalue="Lighting.Zone1_tog_fb"></ch5-toggle>
  </div>
  <div>
    <ch5-slider min="0" max="65535" step="655" sendeventonchange="Lighting.Zone1_lvl_set" receivestatevalue="Lighting.Zone1_lvl_fb"></ch5-slider>
  </div>
</section>
"""
    if page_name == "audio":
        return """<section class="ch5-demo-page" id="audio-page">
  <header>
    <ch5-text receivestatelabel="Audio.Source_Name_txt_fb" label="Audio"></ch5-text>
  </header>
  <div class="ch5-demo-grid">
    <ch5-button class="ch5-demo-btn" label="Mute" sendeventonclick="Audio.Mute_tog_press" receivestateselected="Audio.Mute_fb"></ch5-button>
    <ch5-button class="ch5-demo-btn" label="Vol -" sendeventonclick="Audio.Vol_Down_press"></ch5-button>
    <ch5-button class="ch5-demo-btn" label="Vol +" sendeventonclick="Audio.Vol_Up_press"></ch5-button>
  </div>
  <div>
    <ch5-slider min="0" max="65535" step="655" sendeventonchange="Audio.Vol_lvl_set" receivestatevalue="Audio.Vol_lvl_fb"></ch5-slider>
  </div>
</section>
"""
    return f"""<section class="ch5-demo-page" id="{page_name}-page">
  <ch5-text label="{page_name.title()}"></ch5-text>
  <ch5-datetime display24hourformat="true"></ch5-datetime>
</section>
"""


def cmd_scaffold(args: argparse.Namespace) -> int:
    out_dir = Path(args.out).resolve()
    if out_dir.exists() and any(out_dir.iterdir()) and not args.force:
        print(json.dumps({"ok": False, "error": "output_dir_not_empty", "path": str(out_dir)}))
        return 1
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.template_zip:
        tpl_bytes = Path(args.template_zip).read_bytes()
    else:
        sdk_zip = find_construct_sdk_zip()
        if not sdk_zip:
            print(json.dumps({"ok": False, "error": "construct_sdk_not_found"}))
            return 1
        with zipfile.ZipFile(sdk_zip) as z:
            tpl_entry = next((n for n in z.namelist() if n.endswith("templates/crestron-template.zip")), None)
            if not tpl_entry:
                print(json.dumps({"ok": False, "error": "crestron_template_not_in_sdk"}))
                return 1
            tpl_bytes = z.read(tpl_entry)

    out_root = out_dir.resolve()
    max_extract_bytes = 256 * 1024 * 1024
    extracted_total = 0
    with zipfile.ZipFile(io.BytesIO(tpl_bytes)) as tz:
        for info in tz.infolist():
            target = (out_root / info.filename).resolve()
            if out_root not in target.parents and target != out_root:
                raise RuntimeError(f"Unsafe zip entry rejected: {info.filename}")
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                if info.file_size > max_extract_bytes or (extracted_total + info.file_size) > max_extract_bytes:
                    raise RuntimeError(f"Template archive exceeds {max_extract_bytes} byte extraction limit")
                target.parent.mkdir(parents=True, exist_ok=True)
                with tz.open(info, "r") as src, target.open("wb") as out:
                    while True:
                        chunk = src.read(65536)
                        if not chunk:
                            break
                        extracted_total += len(chunk)
                        if extracted_total > max_extract_bytes:
                            raise RuntimeError(f"Template archive exceeded {max_extract_bytes} byte extraction limit")
                        out.write(chunk)

    join_mode = getattr(args, "join_mode", "contract")
    contract_res: dict[str, Any] | None = None
    numeric_map_path: str | None = None
    if join_mode == "contract":
        spec = json.loads(Path(args.contract).read_text(encoding="utf-8-sig")) if args.contract else dict(DEFAULT_CONTRACT_SPEC)
        spec["name"] = args.name
        contract_res = build_contract_artifacts(spec, out_dir)
    else:
        nm_path = out_dir / "output" / "numeric-join-map.json"
        nm_path.parent.mkdir(parents=True, exist_ok=True)
        nm_path.write_text(
            json.dumps({"name": args.name, "joinMode": "numeric", "joins": DEFAULT_NUMERIC_JOIN_MAP}, indent=2) + "\n",
            encoding="utf-8",
        )
        numeric_map_path = str(nm_path)
        stale_cse2j = out_dir / "config" / "contract.cse2j"
        if stale_cse2j.is_file():
            stale_cse2j.unlink()

    pkg_path = out_dir / "package.json"
    pkg = json.loads(pkg_path.read_text(encoding="utf-8-sig"))
    safe_pkg_name = re.sub(r"[^a-z0-9-]+", "-", args.name.lower()).strip("-") or "construct-ui"
    pkg["name"] = safe_pkg_name
    contract_flag = " -c config/contract.cse2j" if join_mode == "contract" else ""
    pkg["scripts"]["build:archive"] = (
        f"npm run build:prod && npx ch5-cli archive -p {safe_pkg_name} -P samplesource=Shell "
        f"-d dist/prod/Shell -o dist/prod{contract_flag}"
    )
    pkg_path.write_text(json.dumps(pkg, indent=2) + "\n", encoding="utf-8")

    pages = [
        ("home", "Home", "fa-solid fa-house", 1),
        ("lighting", "Lighting", "fa-solid fa-lightbulb", 2),
        ("audio", "Audio", "fa-solid fa-volume-high", 3),
        ("settings", "Settings", "fa-solid fa-gear", 4),
    ]
    pc_path = out_dir / "app" / "project-config.json"
    pc = json.loads(pc_path.read_text(encoding="utf-8-sig"))
    pc["projectName"] = safe_pkg_name
    pc["selectedTheme"] = "dark-theme"
    pc["useWebXPanel"] = True
    pc["content"]["$defaultView"] = "home"
    pc["content"]["pages"] = []
    for pname, label, icon_cls, seq in pages:
        pdir = out_dir / "app" / "project" / "components" / "pages" / pname
        pdir.mkdir(parents=True, exist_ok=True)
        (pdir / f"{pname}.html").write_text(_page_html(pname, join_mode), encoding="utf-8")
        (pdir / f"{pname}.scss").write_text(f"#{pname}-page {{ display: grid; }}\n", encoding="utf-8")
        (pdir / f"{pname}.js").write_text(f"// {pname} page lifecycle module\n", encoding="utf-8")
        pc["content"]["pages"].append({
            "pageName": pname,
            "fullPath": f"./app/project/components/pages/{pname}/",
            "fileName": f"{pname}.html",
            "standAloneView": False,
            "cachePage": True,
            "preloadPage": pname == "home",
            "triggerViewChildProperties": {},
            "navigation": {
                "sequence": seq,
                "label": label,
                "isI18nLabel": False,
                "iconClass": icon_cls,
                "iconUrl": "",
                "iconPosition": "top",
            },
            "animation": {
                "transitionIn": "",
                "transitionOut": "",
                "transitionDuration": "",
                "transitionDelay": "",
            },
        })
    pc_path.write_text(json.dumps(pc, indent=2) + "\n", encoding="utf-8")

    scss_dir = out_dir / "app" / "project" / "assets" / "scss"
    scss_dir.mkdir(parents=True, exist_ok=True)
    (scss_dir / "_responsive-devices.scss").write_text(DEVICE_BREAKPOINTS_SCSS, encoding="utf-8")
    main_scss = scss_dir / "_main.scss"
    existing_scss = main_scss.read_text(encoding="utf-8-sig") if main_scss.is_file() else ""
    if "_responsive-devices" not in existing_scss:
        main_scss.write_text(existing_scss + '\n@import "responsive-devices";\n', encoding="utf-8")

    # Mandatory Reserved-Join-driven Offline Overlay widget
    offline_dir = out_dir / "app" / "project" / "components" / "widgets" / "offline-overlay"
    offline_dir.mkdir(parents=True, exist_ok=True)
    (offline_dir / "offline-overlay.html").write_text(OFFLINE_OVERLAY_HTML, encoding="utf-8")
    (offline_dir / "offline-overlay.scss").write_text(OFFLINE_OVERLAY_SCSS, encoding="utf-8")
    (offline_dir / "offline-overlay.js").write_text(OFFLINE_OVERLAY_JS, encoding="utf-8")

    index_path = out_dir / "app" / "index.html"
    if index_path.is_file():
        idx_html = index_path.read_text(encoding="utf-8-sig")
        snippet = (
            '  <ch5-import-htmlsnippet id="offline-overlay-widget"\n'
            '    url="./app/project/components/widgets/offline-overlay/offline-overlay.html">\n'
            '  </ch5-import-htmlsnippet>'
        )
        if "offline-overlay-widget" not in idx_html:
            marker = '<div id="widgets-and-standalone-pages">'
            if marker in idx_html:
                idx_html = idx_html.replace(marker, f"{marker}\n{snippet}", 1)
            else:
                idx_html = idx_html.replace("</body>", f"{snippet}\n</body>", 1)
            index_path.write_text(idx_html, encoding="utf-8")

    devices = [d.strip() for d in args.devices.split(",") if d.strip()]
    out_payload: dict[str, Any] = {
        "ok": True,
        "projectDir": str(out_dir),
        "packageName": safe_pkg_name,
        "joinMode": join_mode,
        "contractMode": "extender" if join_mode == "contract" else "numeric",
        "offlineOverlay": "app/project/components/widgets/offline-overlay/offline-overlay.html",
        "devices": devices,
        "pages": [p[0] for p in pages],
    }
    if contract_res is not None:
        out_payload["contract"] = contract_res
    if numeric_map_path is not None:
        out_payload["numericJoinMap"] = numeric_map_path
    print(json.dumps(out_payload, indent=2))
    return 0


def cmd_generate_contract(args: argparse.Namespace) -> int:
    spec = json.loads(Path(args.spec).read_text(encoding="utf-8-sig"))
    res = build_contract_artifacts(spec, Path(args.out).resolve())
    print(json.dumps(res, indent=2))
    return 0


class CH5HTMLScanner(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tags: list[tuple[str, dict[str, str | None]]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tags.append((tag.lower(), {k.lower(): v for k, v in attrs}))


def cmd_validate(args: argparse.Namespace) -> int:
    project_dir = Path(args.project).resolve()
    errors: list[str] = []
    warnings: list[str] = []

    join_mode = getattr(args, "join_mode", "auto")
    if args.allow_numeric_joins and join_mode in ("auto", "contract"):
        join_mode = "hybrid"

    pc_path = project_dir / "app" / "project-config.json"
    cse2j_path = project_dir / "config" / "contract.cse2j"
    hb_path = project_dir / "app" / "hard-buttons.json"

    for req_p in (pc_path, hb_path):
        if not req_p.is_file():
            errors.append(f"Missing required file: {req_p.relative_to(project_dir)}")
    if join_mode == "contract" and not cse2j_path.is_file():
        errors.append(f"Missing required file: {cse2j_path.relative_to(project_dir)}")

    pc = json.loads(pc_path.read_text(encoding="utf-8-sig")) if pc_path.is_file() else {}
    contract = json.loads(cse2j_path.read_text(encoding="utf-8-sig")) if cse2j_path.is_file() else {}

    schema = load_schema_from_path_or_sdk(Path(args.schema) if args.schema else None)
    valid_elements: dict[str, set[str]] = {}
    for el in schema.get("ch5Elements", {}).get("elements", []):
        doc0 = (el.get("documentation") or [""])[0]
        tag = el.get("tagName") or ""
        if not tag:
            m = re.search(r"<(ch5-[a-z0-9-]+)>", doc0)
            tag = m.group(1) if m else ""
        if tag:
            valid_elements[tag.lower()] = {a.get("name", "").lower() for a in el.get("attributes", []) if a.get("name")}
    common_attrs = {a.get("name", "").lower() for a in schema.get("htmlElements", {}).get("common", {}).get("attributes", []) if a.get("name")}
    common_attrs.update({"id", "class", "style", "role", "tabindex", "title", "data-ch5-i18n", "data-ch5-show", "data-ch5-noshow-type"})

    reserved_joins = load_reserved_joins()
    reserved_joins_used: set[str] = set()
    numeric_joins_used: set[str] = set()
    nomenclature_warnings: list[str] = []
    contract_events: set[str] = set()
    contract_states: set[str] = set()
    if contract:
        raw_ev = contract.get("signals", {}).get("events", {})
        raw_st = contract.get("signals", {}).get("states", {})
        for t in ("boolean", "numeric", "string"):
            ev_bucket = raw_ev.get(t, {})
            if isinstance(ev_bucket, dict):
                contract_events.update(ev_bucket.keys())
            st_bucket = raw_st.get(t, {})
            if not isinstance(st_bucket, dict):
                errors.append(f"config/contract.cse2j: signals.states.{t} must be an object keyed by smartObjectId")
                continue
            for so_key, inner in st_bucket.items():
                if not re.match(r"^\d+$", str(so_key)) or not isinstance(inner, dict) or "joinId" in inner:
                    errors.append(
                        f"config/contract.cse2j: signals.states.{t}['{so_key}'] is flat; "
                        "must be nested as signals.states.<type>.<smartObjectId>.<joinId> = '<Contract.Signal>' "
                        "for CrComLib/WebXPanel incoming state resolution"
                    )
                    continue
                for jid_key, sig_name in inner.items():
                    if not re.match(r"^\d+$", str(jid_key)) or not isinstance(sig_name, str):
                        errors.append(
                            f"config/contract.cse2j: signals.states.{t}['{so_key}']['{jid_key}'] must map joinId -> string signal name"
                        )
                    else:
                        contract_states.add(sig_name)
    all_contract_sigs = contract_events | contract_states
    used_contract_sigs: set[str] = set()

    # Contract signal nomenclature audit (panel-agnostic + lowercase role suffixes)
    for sig_full in sorted(contract_events):
        parts = sig_full.split(".", 1)
        comp_part = parts[0]
        sig_part = parts[-1]
        if PANEL_PREFIX_RE.match(comp_part) or PANEL_PREFIX_RE.match(sig_part):
            nomenclature_warnings.append(
                f"Event '{sig_full}': avoid panel prefix (TP#/MOB#/WP#/XP#) inside contract; apply panel prefixes in SIMPL Windows"
            )
        if not sig_part.endswith(EVENT_SUFFIXES):
            nomenclature_warnings.append(
                f"Event '{sig_full}': should end with lowercase event suffix {EVENT_SUFFIXES}"
            )
    for sig_full in sorted(contract_states):
        parts = sig_full.split(".", 1)
        comp_part = parts[0]
        sig_part = parts[-1]
        if PANEL_PREFIX_RE.match(comp_part) or PANEL_PREFIX_RE.match(sig_part):
            nomenclature_warnings.append(
                f"State '{sig_full}': avoid panel prefix (TP#/MOB#/WP#/XP#) inside contract; apply panel prefixes in SIMPL Windows"
            )
        if not sig_part.endswith(STATE_SUFFIXES):
            nomenclature_warnings.append(
                f"State '{sig_full}': should end with lowercase state suffix {STATE_SUFFIXES}"
            )

    chd_dir = project_dir / "output" / "contract" / "programming" / "SIMPL"
    chd_files = sorted(chd_dir.glob("*.chd")) if chd_dir.is_dir() else []
    chd_present = len(chd_files) > 0
    if not chd_present and (join_mode == "contract" or (join_mode in ("auto", "hybrid") and all_contract_sigs)):
        warnings.append("No SIMPL .chd Contract Extender found under output/contract/programming/SIMPL/; regenerate with generate-contract")

    if pc:
        pages = pc.get("content", {}).get("pages", [])
        default_view = pc.get("content", {}).get("$defaultView")
        page_names = [p.get("pageName") for p in pages]
        if default_view and default_view not in page_names:
            errors.append(f"$defaultView '{default_view}' not found in content.pages")
        for p in pages:
            for req_key in ("pageName", "fullPath", "fileName", "standAloneView", "cachePage", "preloadPage"):
                if req_key not in p:
                    errors.append(f"project-config page '{p.get('pageName', '?')}' missing '{req_key}'")
            html_file = project_dir / p.get("fullPath", "").lstrip("./") / p.get("fileName", "")
            if not html_file.is_file():
                errors.append(f"Missing page HTML: {html_file}")

    def _check_signal_binding(rel: str, tag: str, attr: str, val: str, direction: str) -> None:
        if not val:
            return
        if re.match(r"^\d+$", val):
            jid = int(val)
            numeric_joins_used.add(val)
            if jid < 1 or jid > 65535:
                errors.append(f"{rel}: <{tag} {attr}='{val}'> numeric join out of valid range (1..16000)")
                return
            if jid >= 17000:
                warnings.append(
                    f"{rel}: <{tag} {attr}='{val}'> is in reserved join range (>=17000); prefer named Csig.* reserved join"
                )
            elif jid > 16000:
                errors.append(f"{rel}: <{tag} {attr}='{val}'> numeric join out of standard range (1..16000)")
                return
            if join_mode == "contract":
                errors.append(
                    f"{rel}: <{tag} {attr}='{val}'> uses a raw numeric join in strict --join-mode contract; "
                    "use a Contract Extender signal, Csig.* reserved join, or --join-mode numeric|hybrid"
                )
            elif join_mode == "auto" and all_contract_sigs:
                warnings.append(
                    f"{rel}: <{tag} {attr}='{val}'> mixes numeric join with contract.cse2j (detected hybrid mode)"
                )
            return
        if val.startswith("Csig."):
            reserved_joins_used.add(val)
            if val not in reserved_joins[direction]:
                warnings.append(f"{rel}: <{tag} {attr}='{val}'> is not in known {direction} Csig.* reserved joins catalog")
            return
        if "." in val:
            used_contract_sigs.add(val)
            target_set = contract_events if direction == "events" else contract_states
            if all_contract_sigs and val not in target_set:
                errors.append(f"{rel}: <{tag} {attr}='{val}'> missing from contract {direction}")

    page_reports: list[dict[str, Any]] = []
    pages_root = project_dir / "app" / "project" / "components"
    html_files = sorted(pages_root.rglob("*.html")) if pages_root.is_dir() else []
    for hf in html_files:
        scanner = CH5HTMLScanner()
        scanner.feed(hf.read_text(encoding="utf-8-sig"))
        weight = 0
        ch5_count = 0
        rel = hf.relative_to(project_dir).as_posix()
        for tag, attrs in scanner.tags:
            if not tag.startswith("ch5-"):
                d_show = attrs.get("data-ch5-show")
                if d_show:
                    _check_signal_binding(rel, tag, "data-ch5-show", d_show, "states")
                continue
            ch5_count += 1
            if tag not in valid_elements:
                errors.append(f"{rel}: unknown CH5 element <{tag}>")
                continue
            weight += COMPONENT_WEIGHTS.get(tag, 2)
            if tag == "ch5-background":
                warnings.append(f"{rel}: <ch5-background> has weight 35; use CSS background unless video punch-through is required")
            allowed = valid_elements[tag] | common_attrs
            for attr, val in attrs.items():
                if attr.startswith("data-") or attr.startswith("aria-") or attr in allowed:
                    if not val:
                        continue
                    if attr.startswith("sendevent"):
                        _check_signal_binding(rel, tag, attr, val, "events")
                    elif attr.startswith("receivestate") or attr == "data-ch5-show":
                        _check_signal_binding(rel, tag, attr, val, "states")
                else:
                    warnings.append(f"{rel}: attribute '{attr}' on <{tag}> not in schema.json")
        if weight > PAGE_WEIGHT_WARN:
            warnings.append(f"{rel}: component weight {weight} exceeds 70-series budget ({PAGE_WEIGHT_WARN})")
        page_reports.append({"file": rel, "ch5Elements": ch5_count, "weight": weight})

    # Mandatory Offline Overlay check (Reserved Join 18495 / 18494)
    offline_tokens = (
        "Csig.Control_Systems_Offline_fb",
        "Csig.All_Control_Systems_Online_fb",
        "18495",
        "18494",
    )
    offline_files: list[str] = []
    scan_candidates = list(html_files)
    if pages_root.is_dir():
        scan_candidates.extend(sorted(pages_root.rglob("*.js")))
    idx_file = project_dir / "app" / "index.html"
    if idx_file.is_file():
        scan_candidates.append(idx_file)
    for fp in scan_candidates:
        ftxt = fp.read_text(encoding="utf-8-sig", errors="ignore")
        if any(tok in ftxt for tok in offline_tokens):
            offline_files.append(fp.relative_to(project_dir).as_posix())
    if not offline_files:
        errors.append(
            "Missing mandatory offline page/popup bound to Csig.Control_Systems_Offline_fb (18495) / "
            "Csig.All_Control_Systems_Online_fb (18494)"
        )

    unused = sorted(all_contract_sigs - used_contract_sigs)
    if unused:
        warnings.append(f"Unused contract signals ({len(unused)}): {', '.join(unused[:8])}{'...' if len(unused) > 8 else ''}")

    # SPA performance & theming audit
    assets_dir = project_dir / "app" / "project" / "assets"
    project_asset_bytes = 0
    large_assets: list[dict[str, Any]] = []
    if assets_dir.is_dir():
        for fp in sorted(assets_dir.rglob("*")):
            if not fp.is_file():
                continue
            sz = fp.stat().st_size
            project_asset_bytes += sz
            if sz > 512 * 1024:
                rel_a = fp.relative_to(project_dir).as_posix()
                large_assets.append({"file": rel_a, "sizeBytes": sz})
                warnings.append(f"{rel_a}: asset is {sz // 1024} KiB (> 512 KiB); compress or convert to WebP/SVG")

    proj_root = project_dir / "app" / "project"
    if proj_root.is_dir():
        for style_fp in sorted(list(proj_root.rglob("*.scss")) + list(proj_root.rglob("*.css"))):
            if "backdrop-filter" in style_fp.read_text(encoding="utf-8", errors="ignore").lower():
                warnings.append(f"{style_fp.relative_to(project_dir).as_posix()}: uses backdrop-filter (heavy on 70-series GPU)")
        for js_fp in sorted(proj_root.rglob("*.js")):
            jtxt = js_fp.read_text(encoding="utf-8", errors="ignore")
            if "subscribeState(" in jtxt and "unsubscribeState(" not in jtxt:
                warnings.append(f"{js_fp.relative_to(project_dir).as_posix()}: subscribeState() without unsubscribeState() (listener leak risk)")

    custom_themes_dir = project_dir / "app" / "project" / "assets" / "scss" / "custom-themes"
    custom_themes = sorted(p.stem for p in custom_themes_dir.glob("*.css")) if custom_themes_dir.is_dir() else []
    preload_page_count = sum(1 for p in pc.get("content", {}).get("pages", []) if p.get("preloadPage") is True) if pc else 0
    if preload_page_count > 1:
        warnings.append(f"preloadPage is true on {preload_page_count} pages; prefer preloading only $defaultView")

    if used_contract_sigs and numeric_joins_used:
        detected_join_mode = "hybrid"
    elif numeric_joins_used and not all_contract_sigs:
        detected_join_mode = "numeric"
    elif numeric_joins_used:
        detected_join_mode = "hybrid"
    else:
        detected_join_mode = "contract" if all_contract_sigs else "numeric"

    ok = len(errors) == 0
    print(json.dumps({
        "ok": ok,
        "projectDir": str(project_dir),
        "schemaVersion": schema.get("version"),
        "joinMode": join_mode,
        "detectedJoinMode": detected_join_mode,
        "contractMode": "extender" if detected_join_mode == "contract" else detected_join_mode,
        "chdPresent": chd_present,
        "pages": page_reports,
        "contractSignalCount": len(all_contract_sigs),
        "usedContractSignalCount": len(used_contract_sigs),
        "numericJoinsUsed": sorted(numeric_joins_used, key=int),
        "reservedJoinsUsed": sorted(reserved_joins_used),
        "offlineGuard": {
            "present": len(offline_files) > 0,
            "files": offline_files,
        },
        "spaAudit": {
            "projectAssetBytes": project_asset_bytes,
            "largeAssets": large_assets,
            "customThemes": custom_themes,
            "preloadPageCount": preload_page_count,
        },
        "nomenclatureWarnings": nomenclature_warnings,
        "errors": errors,
        "warnings": warnings,
    }, indent=2))
    return 0 if ok else 1


def cmd_create_theme(args: argparse.Namespace) -> int:
    if not re.match(r"^[a-zA-Z0-9_-]+$", args.name):
        print(json.dumps({"ok": False, "error": "invalid_theme_name", "message": "Use only letters, digits, '-' or '_'."}))
        return 1
    project_dir = Path(args.project).resolve()
    pc_path = project_dir / "app" / "project-config.json"
    if not pc_path.is_file():
        print(json.dumps({"ok": False, "error": "missing_project_config", "path": str(pc_path)}))
        return 1

    if args.base == "light":
        defaults = {
            "bg": "#f5f7fa",
            "surface": "#ffffff",
            "accent": "#0284c7",
            "accent_pressed": "#0369a1",
            "text": "#0f172a",
            "border": "#cbd5e1",
        }
    else:
        defaults = {
            "bg": "#0b1120",
            "surface": "#111827",
            "accent": "#0ea5e9",
            "accent_pressed": "#0284c7",
            "text": "#f8fafc",
            "border": "#334155",
        }

    bg = args.bg or defaults["bg"]
    surface = args.surface or defaults["surface"]
    accent = args.accent or defaults["accent"]
    accent_pressed = args.accent_pressed or defaults["accent_pressed"]
    text = args.text or defaults["text"]
    border = args.border or defaults["border"]
    logo_url = args.logo_url or f"./app/template/assets/img/ch5-logo-{'light' if args.base == 'light' else 'dark'}.svg"

    css = f"""/* Custom Crestron Construct / CH5 Theme: {args.name} (base: {args.base}) */
.{args.name}, [data-theme={args.name}] {{
  --theme-colors--theme-body-font-color: {text};
  --theme-colors--theme-header-font-color: {text};
  --theme-colors--theme-background-color: {bg};
  --theme-colors--theme-border-color: {border};
  --theme-fonts--font-size: 16px;
  --theme-fonts--font-style: normal;
  --theme-fonts--font-weight: normal;
  --theme-others--disabled-opacity: 0.5;
  --theme-others--scrollbar-width: 7px;
  --theme-others--scrollbar-border-radius: 10px;
  --theme-others--scrollbar-track-color: rgba(0, 0, 0, 0.12);
  --theme-others--scrollbar-thumb-color: {border};
  --theme-colors--default-background-color: {accent};
  --theme-colors--default-border-color: {accent};
  --theme-colors--default-font-color: #ffffff;
  --theme-colors--default-pressed-background-color: {accent_pressed};
  --theme-colors--default-pressed-border-color: {accent};
  --theme-colors--default-pressed-font-color: #ffffff;
  --theme-colors--default-selected-background-color: {accent_pressed};
  --theme-colors--default-selected-border-color: {accent};
  --theme-colors--default-selected-font-color: #ffffff;
  --theme-colors--primary-background-color: {surface};
  --theme-colors--primary-border-color: {border};
  --theme-colors--primary-font-color: {text};
  --theme-colors--primary-pressed-background-color: {accent};
  --theme-colors--primary-pressed-border-color: {accent};
  --theme-colors--primary-pressed-font-color: #ffffff;
  --theme-colors--primary-selected-background-color: {accent_pressed};
  --theme-colors--primary-selected-border-color: {accent};
  --theme-colors--primary-selected-font-color: #ffffff;
}}
"""
    theme_dir = project_dir / "app" / "project" / "assets" / "scss" / "custom-themes"
    theme_dir.mkdir(parents=True, exist_ok=True)
    css_path = theme_dir / f"{args.name}.css"
    css_path.write_text(css, encoding="utf-8")

    pc = json.loads(pc_path.read_text(encoding="utf-8-sig"))
    themes = pc.setdefault("themes", [])
    entry = {
        "name": args.name,
        "brandLogo": {"url": logo_url, "alt": f"{args.name} Logo", "receiveStateUrl": ""},
    }
    replaced = False
    for idx, t in enumerate(themes):
        if t.get("name") == args.name:
            themes[idx] = entry
            replaced = True
            break
    if not replaced:
        themes.append(entry)
    if args.set_default:
        pc["selectedTheme"] = args.name
    pc_path.write_text(json.dumps(pc, indent=2) + "\n", encoding="utf-8")

    print(json.dumps({
        "ok": True,
        "themeName": args.name,
        "base": args.base,
        "cssPath": str(css_path),
        "selectedTheme": pc.get("selectedTheme"),
        "registeredThemes": [t.get("name") for t in themes],
    }, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_sc = sub.add_parser("scaffold", help="Scaffold a Construct/CH5 project from installed SDK template")
    p_sc.add_argument("--name", required=True)
    p_sc.add_argument("--out", required=True)
    p_sc.add_argument("--template-zip")
    p_sc.add_argument("--devices", default="TSW-770,TSW-1070,CrestronOne")
    p_sc.add_argument("--contract", help="Optional JSON contract spec file")
    p_sc.add_argument("--join-mode", choices=("contract", "numeric"), default="contract", help="contract (default, .cse2j + .chd) or numeric (legacy standard joins 1..16000)")
    p_sc.add_argument("--force", action="store_true")
    p_sc.set_defaults(func=cmd_scaffold)

    p_ct = sub.add_parser("generate-contract", help="Generate config/contract.cse2j, SIMPL .chd, and join-map.json")
    p_ct.add_argument("--spec", required=True)
    p_ct.add_argument("--out", required=True)
    p_ct.set_defaults(func=cmd_generate_contract)

    p_va = sub.add_parser("validate", help="Validate project-config, contract/numeric joins, nomenclature, reserved joins, offline guard, CH5 schema, and SPA health")
    p_va.add_argument("--project", required=True)
    p_va.add_argument("--schema")
    p_va.add_argument("--join-mode", choices=("auto", "contract", "numeric", "hybrid"), default="auto", help="Join validation mode (auto detects contract, numeric, or hybrid)")
    p_va.add_argument("--allow-numeric-joins", action="store_true", help="Alias promoting auto/contract validation to hybrid mode")
    p_va.set_defaults(func=cmd_validate)

    p_th = sub.add_parser("create-theme", help="Generate a custom Construct/CH5 theme CSS and register it in project-config.json")
    p_th.add_argument("--project", required=True)
    p_th.add_argument("--name", required=True)
    p_th.add_argument("--base", choices=("dark", "light"), default="dark")
    p_th.add_argument("--bg")
    p_th.add_argument("--surface")
    p_th.add_argument("--accent")
    p_th.add_argument("--accent-pressed")
    p_th.add_argument("--text")
    p_th.add_argument("--border")
    p_th.add_argument("--logo-url")
    p_th.add_argument("--set-default", action="store_true")
    p_th.set_defaults(func=cmd_create_theme)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
