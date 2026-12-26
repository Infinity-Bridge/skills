# All Crestron SIMPL Extender Families & Device Extender Catalog

SIMPL Windows uses **four distinct extender families** across Crestron equipment (touch screens, XPanels, mobile apps, gateways, processors, AV/DM-NVX endpoints, shades, DSPs). Use `scripts/extender_tool.py` to query `symlib2.tio`/`iodev.tio` and inspect all four families inside any `.smw`.

## 1. The 4 SIMPL Extender Families

| Family | `.smw` / Database Marker | Sidecar File | Best Tooling |
|---|---|---|---|
| **1. Device Extenders** | `IsDvcExt=True` in `symlib2.tio` (`Helpers6` / `Helpers` on parent device) | None (native DB symbol) | `extender_tool.py catalog` & `add-device-extender` (verified `compileRc=0`) |
| **2. CH5 Contract GUI Extenders** | `ObjTp=VTP` (`GuiExtType=2`) + `ObjTp=CHD` + `ObjTp=Sm` (`ChdH=`) + `SmC=6774` subfolders | `.chd` (source) & `<prog>_<name>.chd2` (project copy) | `extender_tool.py diff-chd` / `snapshot-chd` / `verify-sync` + SIMPL `ALT + U` (*Sync GUI Extenders*) |
| **3. Smart Graphics GUI Extenders** | `ObjTp=VTP` (`GuiExtType=1`) + `ObjTp=Sm` (`CedH=`) | `.sgd` / `.ced` / `.sgd2` | `extender_tool.py inspect-smw` + SIMPL `ALT + U` |
| **4. DSP Extenders** | `ObjTp=DSJ` + `ObjTp=Resync` / `ResyncGUI` | `.dsj` | `extender_tool.py inspect-smw` |

## 2. Database Discovery (`symlib2.tio` & `iodev.tio`)

- `iodev.tio` maps hardware `Code` (e.g., `6393` = `TSW-770`) to `SymbolCode` (`6838`).
- `symlib2.tio` stores `1,407` `IsDvcExt=True` symbols and lists each device's allowed extenders in:
  - **`Helpers6=`** — 3-Series / 4-Series processors (authoritative modern list).
  - **`Helpers=`** — legacy 2-Series list.
- In `CmSmplLt.SmpWinLt` COM (x86 STA), `GetMaxDeviceExtenders(devH)` and `GetDeviceExtender(devH, idx)` use **1-based indexing** (`1..maxExt`) and operate on the **device handle** (`GetEtherNetDeviceHandle(i)`), not the symbol code.

## 3. Verified Device Extenders by Equipment Type (`Helpers6`)

| Equipment | `SmC` | Extenders | Representative Codes |
|---|---|---|---|
| `TSW-770` | `6838` | **22** | `392` Sleep/Wake, `465` Packet Transmission, `633` Ethernet Offline Manager., `1069` Activity Detection., `3020` Simulate Packet Reception, `6842`–`6857` (App Control, Audio/Auth/Auto Update/Button Toolbar/Ethernet/Screen Saver/System 1–3/Touch Detection/USB LED/Voice/VOIP/Zoom Room), `7099` System4, `7211` RF Reader |
| `TSW-1070` | `6840` | **22** | Same 22 categories (`6858`–`6873`, `7100`, `7212`) |
| `TSW-1080` | `18536` | **18** | `392`, `465`, `633`, `1069`, `3020`, `18538`–`18554` (App Control, Audio/Auth/Auto Update/Toolbar/Ethernet/Screen Saver/System 1/3/4/Touch/USB LED/VOIP) |
| `XPanel 3.0 Crestron HTML5` | `7140` | **5** | `465` Packet Transmission, `633` Ethernet Offline Manager., `1069` Activity Detection., `3020` Simulate Packet Reception, `3055` Device Attributes |
| `XPanel 2.0 Smart Graphics` | `3333` | **5** | `465`, `633`, `1069`, `3020`, `3055` |
| `Crestron App` | `4195` | **9** | `465`, `633`, `3020`, `4569` Functions, `4317` VOIP, `5240` PinPoint, `5295` Ethernet, `5774` Touch Detection, `6233` Audio |
| `CEN-GWEXER` | `5406` | **9** | `465`, `633`, `1069`, `2071` TEST EXTENDER, `3020`, `5695` Setup Info, `5696` Link State., `5699`/`5700` Success/Failure Counts |
| `CP4 Remote Ethernet Processing` | `7116` | **3** | `465` Packet Transmission, `511` Ethernet Offline Manager, `3020` Simulate Packet Reception |
| `CP4 Cresnet` | `6579` | **1** | `5405` Shade Group |

> Note: `633` (`Ethernet Offline Manager.`) vs `511` (`Ethernet Offline Manager`) are distinct DB entries with the same cues (`I1=[~UNUSED2~]`, `I2=update-request`, `O1=offline`). Always pick the exact code listed in the parent device's `Helpers6`.

## 4. Exact `.smw` Insertion Rules for Device Extenders

1. **Always check `symlib2.tio` cues first:**
   ```powershell
   python scripts/extender_tool.py catalog --device "TSW-770"
   python scripts/extender_tool.py catalog --extender 633
   ```
2. **Variable vs Fixed cue counts:**
   - If the extender defines `MinVariableInputs`/`MinVariableOutputs` (like `633`!), **you MUST emit `n1I`/`n1O`** (and `n2I`/`n2O` for List 2). Omitting them leaves `CF=1` / `LGCMCVT294 Program contains incomplete symbols`.
   - Never wire `[~UNUSED2~]` placeholder slots (e.g., `I1` on `633`, `O1` on `1069`).
   - **Omit `mP` entirely when `NumFixedParams=0`** (e.g., `633` has 0 parameters; `1069` has `NumFixedParams=1` `P1=Time` e.g. `5s`).
3. **Deterministic CLI workflow:**
   ```powershell
   python scripts/extender_tool.py add-device-extender Program.smw `
     --parent-sm 25 --code 633 `
     --input 2=XP1_Update_Req_press:digital `
     --output 1=XP1_Offline_fb:digital
   python scripts/compile_simpl.py smw Program.smw --save
   ```
4. **Inspect all 4 extender families in any `.smw`:**
   ```powershell
   python scripts/extender_tool.py inspect-smw Program.smw
   ```
