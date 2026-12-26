# SMW Format & Deterministic Editing

Crestron `.smw` files (SIMPL Windows `4.32.02`) are plain-text CRLF files encoded in Windows-1252/Latin-1 composed of `[` ... `]` key-value blocks keyed by `ObjTp`.

## Core Block Types

| `ObjTp` | Purpose | Key Fields |
|---|---|---|
| `(none)` | File header | `Version=1` |
| `FSgntr` | Signature / version | `Sgntr=SimplWindow`, `RelVrs`, `SavedBy`, `MinSMWVrs`, `MinTIOVrs` |
| `Hd` | Program header | `PrNm`, `DbVr`, `DvcDbVr`, `CnC` (processor code, e.g. `3233`=CP3N), `PIT` (Program ID Tag), `APg`, `FltTmp` |
| `Dv` | Hardware device tree | `H`, `PrH`, `DvC`, `Nm`, `Ad`, `mC`, `C1..CmC` |
| `Cm` | Com/IO settings | `H`, `DvH`, `Ptl`, `BRt`, `Pty`, `SBt`, `DBt` |
| `Sm` | Symbol / folder / module | `H`, `PrH`, `SmC` (`156`=Logic folder, `157`=System folder, `103`=SIMPL+ `.usp`), `Nm`, `mC`/`C1..`, `mI`/`I1..`, `mO`/`O1..`, `mP`/`P1..`, `n1I`/`n2I`/`n1O`/`tO` |
| `Sg` | Signal | `H`, `Nm`, `SgTp` omitted=digital, `2`=analog, `4`=serial |
| `FP` / `Bk` / `Et` | FrontPanel / Bookmarks / Ethernet | Preserve untouched unless changing IP config |
| `VTP` / `CHD` | CH5 / Smart Graphics GUI Extenders | `VTP` (`GuiExtType=2` CH5 `.chd2` or `1` SG `.sgd2`), `CHD` links `SmH`/`SimplCName`/`ChdMod`; see [ch5-contract-extenders.md](ch5-contract-extenders.md) |
| `DSJ` / `Resync` / `ResyncGUI` | DSP Extenders & Sync metadata | Preserved during `Cmiol32.dll` reconciliation; inspect via `scripts/extender_tool.py inspect-smw` |

For signal naming rules see [signal-naming-convention.md](signal-naming-convention.md); for all 4 extender families (`IsDvcExt=True` Device Extenders via `Helpers6`, `.chd`, `.sgd`, `.dsj`) see [all-device-extenders.md](all-device-extenders.md).

## Verified Editing Rules (`ObjTp=Sm` & `Sg`)

1. **Always allocate unique `H` handles** strictly greater than `max(existing H)` for that `ObjTp` namespace (`Sm` and `Sg` are separate; **`Sg` handles start at `4`** because `1..3` are reserved; built-in constants `0` and `1` are referenced directly as handle `1` and handle `2`).
2. **Block ordering**: place all `ObjTp=Sm` blocks **before** `ObjTp=Sg` blocks (matching SIMPL Windows output).
3. **Never leave `Logic` (`SmC=156`) `mC`/`C*` out of sync**: when appending a symbol `H=newSym` under `Logic`, increment `mC` and set `C<mC>=<newSym>`.
4. **Signal types (`ObjTp=Sg`)**:
   - Digital: omit `SgTp`
   - Analog: `SgTp=2`
   - Serial: `SgTp=4`
   - Every signal name referenced by `I*`/`O*` must point to a valid `Sg` handle `H` (or built-in const `1`=`0`, `2`=`1`).
   - Unconnected serial `STRING_INPUT`s (e.g. optional `Device_ID$`/`Device_Name$`) cause `compileRc=3` / `LGCMCVT294 Program contains incomplete symbols`. In SIMPL Windows UI, `//` comments out an unused signal; in raw `.smw` text edits, tie unconnected mandatory `STRING_INPUT`s to a shared `//__serial_reserved__` (`SgTp=4`) signal so type metadata stays explicit and completeness checks pass.
5. **SIMPL+ modules (`SmC=103`)**:
   - `Nm` is the exact `.usp` filename (e.g. `InfinityBridge.SimplAccess_Digital_v1.0.usp`).
   - `I1..ImI` order: all digital inputs (leaving `_SKIP_` empty), then analog/serial inputs (`List2`).
   - `n1I` = digital input count, `n2I` = List2 (analog+serial) input count, `mI` = total input slots wired.
   - `O1..OmO` order: digital outputs, then analog/serial outputs (`List2`). `n1O` = digital output count, `mO`/`tO` = total output slots.
   - `P1..PmP`: `P1` is always Reference Name (`""`), then parameter values in `.ush` order (`_SKIP_` entries are `""`, integers end with `d`, time values end with `s`).
   - **`SIMPLink` `Device_ID` must be globally unique per Bridge** (`_devices` dict is first-wins; never reuse `"1"` across `Light`/`Relay`/`Shade` — e.g. use `light_dim_1`, `relay_1`, `shade_1`, `io_2`).
   - **`.ush` re-import recovery:** whenever a `.usp` adds, removes, or reorders inputs, outputs, parameters, or `_SKIP_` rows, recompile `.ush` via `SPlusCC.exe` / `build_simplplus.py`, reload project libraries (`ReloadTheLibrariesWithOptions(0, 1, <projectDir>)` or Re-sync in SIMPL Windows), and re-verify `n1I`/`n2I`/`n1O`/`mI`/`mO`/`tO`/`mP` and every `I*`/`O*`/`P*` index in `.smw` before compiling `.lpz`.
   - Match the exact contract from the generated `.ush` (`scripts/smw_tool.py` inspects both `.smw` and `.ush`).
6. **`XPanel 2.0 Smart Graphics` (`DvC=2836`, `SmC=3333`) & IP-ID assignment**:
   - Verify target hex IP-ID is unused across **all** slots (`IPT -P:1..10`) before editing; cross-slot collision logs `Exclusive device Slot-0X.IP-ID-YY is in use by Program 0Z` and leaves `IPT` as `NOT REG`.
   - To move an existing Ethernet device's IP-ID, update `Ad=<2-digit hex>` on **both** its `P3Ethernet` wrapper block (`PrH=260`, `Nm=P3Ethernet`) and the device block (`DvC=2836`, `EtH=...`). Leave the `Et` block (`IPA=127.0.0.1`) untouched. Confirm emitted `.dip` (`id0=<hex>`), `.smft` (`DeviceId="<hex>"`), and post-load `IPT -P:<slot>` shows `Gway OFFLINE` (not `NOT REG`).
   - Join offsets in `SmC=3333` (`mI=96`, `mO=64`, `tO=96`): `press1..32` -> `O1..O32`, `fb1..32` -> `I1..I32`, `an_act1..` -> `O33..`, `an_fb1..` -> `I33..`, `text-o1..` -> `I65..`.
7. **When to prefer `CmSmplLt.SmpWinLt` COM over raw text editing**:
   - Adding Crestron database devices/cards (`Dv`), Ethernet/Cresnet IDs, or built-in logic symbols whose `SmC` code or default pins come from `symlib*.tio` / `iodev.tio`.
   - Switching processor models (`replaceControlSystem`) — never search-replace `CP4`->`CP3N` in text.
8. **Always compile & verify**: after any `.smw` edit, run `smw_tool.py validate`, compile via `compile_simpl.py smw` (verifying `doCompletenessCheck=2` and `compileRc=0 highestSev=0`), and inspect `.dip`/`.smft`/`.lpz` DLL hashes before upload.
