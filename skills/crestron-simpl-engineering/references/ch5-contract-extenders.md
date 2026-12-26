# CH5 Contract Extenders (`.chd`) in SIMPL Windows

Crestron Construct / CH5 projects use **Contract Extenders (`.chd`)** as the **default standard for new projects** between the HTML5 UI (`config/contract.cse2j`) and SIMPL Windows (`.smw`). A `.chd` file is the CH5 replacement for VT Pro-e's legacy Smart Graphics `.sgd` file.

> **Existing/legacy numeric-join projects & hybrid migrations:** projects already built on standard numeric joins (`1..16000` on base `TSW-*`, `Crestron App`, `XPanel 2.0 Smart Graphics`) remain **fully supported** without forcing a full rewrite — wire `TP1_Nav_Lighting_press` / `TP1_Nav_Lighting_fb` to base join cues and pair with `Csig.*` reserved joins (`18494`/`18495`). Hybrid projects may run existing numeric joins alongside newly added `.chd` extenders during migration. Follow [signal-naming-convention.md](signal-naming-convention.md) in all modes.

## 1. Supported Ethernet Panel Symbols

Attach `.chd` Contract Extenders to any of the following Ethernet devices in **Configure System**:
- `TSW-570`, `TSW-770`, `TSW-1070` (70-series touch screens)
- `TSW-880`, `TSW-1080`, `TSW-1580`, `TST-1080` (80-series & tabletop)
- `Crestron App` / `Crestron ONE` (iOS & Android)
- `XPanel 2.0 Smart Graphics` / `XPanel 3.0 Crestron HTML5`

Before adding any panel symbol, run `IPT -P:<slot>` across **all** slots (`1..10`) to guarantee a globally unique hex IP-ID.

## 2. How `.chd` Maps 1-to-1 with `contract.cse2j`

Every Contract Generator build emits two lockstep artifacts (from Construct or `ch5_project_tool.py generate-contract`):
- `output/contract/mapping/contract.cse2j` → packaged into the `.ch5z` as `config/contract.cse2j`.
- `output/contract/programming/SIMPL/<ProjectName>.chd` → imported into SIMPL Windows.

Inside the `.chd` file (must pass `Cmiol32.dll::CheckChdIntegrity`):
- `[ObjTp=FSgntr]` declares `Sgntr=CHD`, `RelVrs=1`, `Schema=1`.
- `[ObjTp=Hd]` stores `ContractID`, `CEProjectVer`, `DateTimeUTC`, `ProjectFile`, and `Cmn1=CrestronConstruct.EXE`.
- Root `[ObjTp=Folder]` (`Name=_reserved_`, `H=1`, `MaxChildren=<N>`) declares **`Order1=CHD`, `Child1=1` .. `Order<N>=CHD`, `Child<N>=<N>`** matching `ObjTp=CHD` handles `1..N`.
- Each component creates:
  - `[ObjTp=CHD]` with sequential `H=<idx>` (`1..N`), `ChdCode=<smartObjectId>` (1-based), and `ParentChdFolder=1`.
  - `[ObjTp=Symbol]` with `Code=<smartObjectId>`, globally unique `SmplCName=<Component> (Control Join Id <smartObjectId>)`, `ParentChdFolder=1`, Digital (`InputCue*`/`OutputCue*`), Analog (`InputList2Cue*`/`OutputList2Cue*`), Serial (`InputList3Cue*`/`OutputList3Cue*`), and `ParamCue1=Control Join Id`.
  - `[ObjTp=Dp]` with `H=<idx>` (`1..N`) and `DV=<smartObjectId>d`.

**Critical direction rule:**
- `states` in `contract.cse2j` (`Control System → UI`) are **inputs** (`InputCue*`) on the SIMPL `.chd` extender symbol.
- `events` in `contract.cse2j` (`UI → Control System`) are **outputs** (`OutputCue*`) on the SIMPL `.chd` extender symbol.
- **Lockstep deploy rule:** always compile and deploy `.ch5z` and `.lpz` from the **same** contract version. Mismatched `Control Join Id`s or shifted join indices silently drop feedback or trigger wrong actions.

## 3. Importing a `.chd` File in SIMPL Windows

1. Open the `.smw` program in SIMPL Windows.
2. Add the target touch screen / app / XPanel symbol in **Configure System** and assign its unique hex IP-ID.
3. Open **Manage GUI Extenders** using **`ALT + U`** (or **Project → Manage GUI Extenders**, or right-click the touch screen symbol in **Program View**).
4. Click **Browse** and select `output/contract/programming/SIMPL/<ProjectName>.chd`.
5. Assign the `.chd` file to the target touch screen(s) and click **Commit Changes**.
6. SIMPL populates a dedicated GUI Extender folder directly beneath each assigned touch screen symbol containing one extender symbol per contract component (`Nav`, `Room`, `Lighting`, `Audio`, etc.).

## 4. Synchronizing `.chd` Changes from Construct

Whenever the UI project updates its contract and rebuilds `.chd` + `.cse2j`:
1. In SIMPL Windows, either **open the `.smw`** (SIMPL detects timestamp/`ContractID` changes automatically and prompts to sync) or run **Sync GUI Extenders** (right-click the touch screen in **Program View** or open `ALT + U`).
2. **Added components / signals** are appended cleanly to the extender tree/symbol with blank signal cues ready to wire.
3. **Removed or renamed components** are commented out (`//`) by SIMPL so existing programs do not lose signal history or immediately break compilation. If an extender cannot be matched automatically, SIMPL opens the **Unmatched Extenders** dialog so you can remap signals manually.
4. **Commented extenders cannot be uncommented manually** in SIMPL Windows — if a component was removed by mistake, restore it in Construct/contract spec, regenerate `.chd`, and run **Sync GUI Extenders** again.
5. Recompile the `.lpz` (verify `compileRc=0`, zero duplicate Control Join ID warnings) and re-archive/deploy `.ch5z` together.

## 5. Multi-Panel Isolation with `.chd` Extenders

Attach the **same `.chd` file** to every touch screen symbol (`TP1`, `TP2`, `MOB1`, WebXPanel), then isolate all panel-local state using [signal-naming-convention.md](signal-naming-convention.md):
- Prefix every signal wired to a panel's extender folder with its panel ID (`TP1_Nav_Lighting_press`, `TP2_Nav_Lighting_press`, `TP1_Nav_Lighting_fb`, `TP2_Nav_Lighting_fb`).
- Use `_os` for One Shot pulses (e.g., `TP1_Room_Switch_os`), `_lvl_set`/`_lvl_fb` for analogs, and `_txt_fb` for serial display strings.
- Route each panel's navigation / popup / room-select signals through its **own** `Interlock` (`_il`, Tier 1 isolation).
- Route shared room/device controls through per-panel `CCROSS` (`ControlID` unique per panel) + per-room/source `ECROSS` (`EquipmentID` unique per room/source) + `ECCONNECT` (Tier 2 isolation, disconnect-before-connect).
- Run `ch5_multipanel_check.py audit-smw <program.smw> --panels TP1_,TP2_` (from `crestron-construct-engineering`) to verify zero leaked shared signals across panel prefixes.

## 6. Reserved Joins (`18494`/`18495`) vs SIMPL Device Extenders

- **Offline Overlay detection is autonomous on the panel/WebXPanel:** CH5 monitors `Csig.All_Control_Systems_Online_fb` (`18494`) and `Csig.Control_Systems_Offline_fb` (`18495`) natively without requiring a SIMPL heartbeat oscillator or custom offline join.
- Use **SIMPL Device Extenders** (e.g., *System Control*, *Backlight*, *Audio*, *Ethernet Reserved Joins*) only when the **control program** needs to command or monitor touch screen hardware state (e.g., waking all room panels, setting standby timeout, reading panel IP/MAC). Never duplicate `18494`/`18495` inside the `.chd` contract.

## 7. Programmatic & DLL Architecture (`Cmiol32.dll` vs `CmSmplLt.dll` vs `smpwin.exe`)

Understanding the exact Crestron DLL boundary prevents corrupting `.smw` files or losing wired signals:

| Layer | Capabilities | Limitation |
|---|---|---|
| **`CmSmplLt.SmpWinLt` COM** (x86 STA, `CmSmplLt.dll`) | Enumerates Device Extenders (`GetMaxDeviceExtenders(devH)`, `GetDeviceExtender(devH, 1..N)`), calls `ResyncSmartGraphics` / `ResyncChdSymbolCodes` / `CopyCHD2` internally, saves & compiles `.smw` -> `.lpz` (`compileRc=0`). | Does **NOT** expose initial `.chd` import (`AddChdToPanel`) or interactive unmatched-extender mapping (`SmartGraphicsMatching`). |
| **`Cmiol32.dll`** (native MFC C++ DLL driven by `smpwin.exe`) | Owns full `.chd` parsing (`loadGuiExtenders`, `CheckChdIntegrity`), project-local `.chd2` copy, `AddChdToPanel`, `RefreshChdPanel`, `SmartGraphicsMatching` (by GUID / `SmplCName` / Type+Name+ID), and `SaveResyncGuiDataItem` (`ObjTp=ResyncGUI`). | Not COM-exposed; invoked by SIMPL Windows (`smpwin.exe`). |
| **`.smw` Storage Anatomy** | `Dv` carries `VtpH=1`; `ObjTp=VTP` stores `GuiExtType=2`, `ContractID`, `DateTimeUTC`, `SGDFile=<prog>_<name>.chd2`, `VTPFile=<src>.chd`, `TSAddr=<hex>`; `ObjTp=CHD` links `SmH`, `SimplCName`, `ChdMod`; `ObjTp=Sm` carries `ChdH=`; optional `SmC=6774` (`GUI Extender SUBFOLDER`); `ObjTp=ResyncGUI` records reconciliation metadata. | **Never raw-fabricate uncompiled `ObjTp=CHD` symbols** in `.smw` — without `CcmSymbolLib::loadGuiExtenders` registration, SIMPL marks them `CF=1` (`LGCMCVT294`). |

### Zero-Loss `.chd` Import & Sync Protocol

1. **Validate `.chd` integrity & preview impact:**
   ```powershell
   python scripts/extender_tool.py diff-chd --smw Program.smw --chd output\contract\programming\SIMPL\MyUI.chd
   ```
   Verifies `CheckChdIntegrity` rules (`Order* == Child* == MaxChildren`, `NumSymbols == NumCHDs`, unique `SmplCName`, valid `ParentChdFolder`) and lists every added/removed/changed component plus wired `.smw` signals at risk of being commented out.
2. **Snapshot pre-sync wiring:**
   ```powershell
   python scripts/extender_tool.py snapshot-chd --smw Program.smw --out pre_chd_snapshot.json
   ```
3. **Run SIMPL Windows native `Cmiol32.dll` import/sync** (manually or via GUI automation on `smpwin.exe`):
   - Initial attach: **`ALT + U`** → Browse `.chd` → assign panel(s) → **Commit Changes**.
   - Update/resync: open `.smw` (auto-detects `ContractID`/`DateTimeUTC` delta) or right-click panel → **Sync GUI Extenders**. Save `.smw` so the `.chd2` sidecar updates cleanly.
4. **Verify zero signal loss & compile headless:**
   ```powershell
   python scripts/extender_tool.py verify-sync --smw Program.smw --snapshot pre_chd_snapshot.json --chd MyUI.chd
   python scripts/compile_simpl.py smw Program.smw --save
   ```

For **Device Extenders** (`IsDvcExt=True`, e.g., *Ethernet Offline Manager.*, *Activity Detection.*, *TSW-770 Reserved Joins*), use `extender_tool.py add-device-extender` directly (see [all-device-extenders.md](all-device-extenders.md)).

## 8. `.smw` / `.chd` Compile Pitfalls & Triage

| Symptom | Cause | Fix |
|---|---|---|
| `GUI Extenders that have duplicate Smart Object IDs` / `duplicate Control Join IDs` | Two components share the same `ChdCode` / `Code` | Regenerate `.chd` with unique 1-based `smartObjectId` per component, then **Sync GUI Extenders**. |
| `Could Not Find any GUI Extender Definitions` | Non-native or corrupted `.chd` missing `ObjTp=FSgntr` (`Sgntr=CHD`) or `ObjTp=CHD` blocks | Rebuild via Construct Contract Generator or `ch5_project_tool.py generate-contract` (CRLF line endings). |
| Panel sends button presses but shows zero feedback highlight | Mismatched `.ch5z` vs `.lpz`, or flat `signals.states` in `contract.cse2j` | Validate `contract.cse2j` (`signals.states[type][smartObjectId][joinId] -> "Comp.Sig"`), re-sync `.chd`, and deploy `.ch5z` + `.lpz` together. |
| Plain `XPanel 2.0` receives presses, UI feedback lands on `fb2`/`fb5` | `.chd` was not imported on the `XPanel 2.0` symbol in SIMPL | Import `.chd` via `ALT + U` onto the `XPanel 2.0` / `XPanel 3.0` symbol and wire its extender cues. |
