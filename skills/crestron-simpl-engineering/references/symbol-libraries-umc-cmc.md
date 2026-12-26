# User Symbol Libraries (`.umc` / `.cmc`)

## Directory Layout (`smpwin.ini`)
SIMPL Windows resolves user libraries from:
- `UserMacros`: `C:\Users\Public\Documents\Crestron\SIMPL\Usrmacro` (`.umc` user modules)
- `UserSPlus`: `C:\Users\Public\Documents\Crestron\SIMPL\Usrsplus` (`.usp`/`.ush`/`.clz`)
- `UserDB`: `C:\Users\Public\Documents\Crestron\UserDB` (user IR/device databases)
- `ProgramDefault`: `C:\Users\Public\Documents\Crestron\SIMPL\Programs`

Projects may keep `.usp`/`.ush`/`.clz` next to the `.smw` (project folder) and pass the project folder to `ReloadTheLibrariesWithOptions(0, 1, <projectDir>)` for reproducible builds.

## `.umc` (User Module) vs `.cmc` (Crestron Module)
- **`.umc`**: Editable User Macro in the same `ObjTp` text format as `.smw`, using an internal `DefineArguments` block (`SmC=157`, `Nm=DefineArguments`) to expose external inputs, outputs, and parameters.
- **`.cmc`**: Built-in Crestron Module shipped inside `C:\Program Files (x86)\Crestron\Cresdb\Modules\` (`Sgntr=CresMacro`). Treat as read-only reference; copy to a `.umc` via `CmSmplLt.CopyCrestronModuleToUser(strCrestronModule, strDestination)` if customization is required.
- **Instantiating `.umc`/`.cmc` in `.smw`:** do not guess `SmC` numbers in raw text — insert via `CmSmplLt.SmpWinLt` or clone an instance already saved by SIMPL Windows to keep exact `SmC`, pin counts, and parameter ordering. After editing any `.umc`, `.usp`, or `.clz`, call `RefreshSymbolLibWithOptions` or `ReloadTheLibrariesWithOptions(0, 1, <projectDir>)` and re-check `.smw` completeness before compiling.

## `CmSmplLt.SmpWinLt` APIs for Module Libraries
Verified against `CmSmplLt.tlb` (`ISmpWinLt`):
- **Create / metadata:** `NewUserModule(lSymTreeCat)`, `GetModuleDefArgHandle()`, `SetModuleComment(sComment)`, `SetModulePrivateComment(sPvtComment)`, `SetModuleHint(sHint)`, `SetModuleProgrammer(sProgrammer)`, `SetModuleDealer(sDealer)`, `SetModuleSymbolTreeCategory(lSymTreeCat)`, `SetModuleTargetControlSystems(lTgtCtrlSysMask)`, `SetModuleDeviceFamilyAndType(sDvcFamily, sDvcType)`, `SetModuleMfg(sMfg)`, `SetModuleModel(sModel)`, `SetModuleTemplate(sTemplate)`, `SetModulePDFHelpFile(sPDFFile)`.
- **Folders / refresh / copy:** `getUserMacroFolder()`, `setUserMacroFolder(strFolder)`, `getUserSplusFolder()`, `setUserSplusFolder(strFolder)`, `getCrestronMacroFolder()`, `getCrestronDBFolder()`, `getUserDBFolder()`, `RefreshSymbolLibWithOptions(sProjPath, lDontClearErrLogInRefresh)`, `ReloadTheLibrariesWithOptions(iRefreshSymOnly, lDontClearErrLogInRefresh, sProjPath)`, `CopyCrestronModuleToUser(strCrestronModule, strDestination)`, `CopyIRToUserDB(strCrestronIRFile, strDestination)`, `buildCresMacroTioFile()`.
- **Symbols / signals / params:** `addSymbol(symbolCode, parentSymbolHandle, comment)`, `addSymbolByName(symbolName, parentSymbolHandle, comment)`, `addSymbolByCode(symbolCode, parentSymbolHandle, comment)`, `AddSymbolNoComment(lSymCode, lPrntHandle, lOrder)`, `GetSymCodeFromLibName(sName)`, `addSignal(signalName)`, `AddSignalGivenType(signalName, lType)`, `CreateSignalAtHandle(sSigName, lSigType, lSigHandle, lCheckForExisiting)`, `getSignalHandleByName(signalName)`, `connectSignal(signalHandle, symbolHandle, smplCCue)`, `connectSignalWithReplace(signalHandle, symbolHandle, cue, replaceFlag)`, `ConnectUnitIO(lSymHandle, lListType, lWhich, lSigNum, lReplaceFlag, lKeepPropsFlag)`, `setParameter(param, symbolHandle, smplCCue)`, `SetUnitParameter(lSymHandle, lWhich, sParameter)`, `SetParameterProps(...)`, `getSymbolCompletenessFlag(symbolHandle)`, `getSymbolAllCues(iSymbolCode, iDirection, iSigType)`, `getSymbolCue(symbolHandle, inputOutputParam, number)`, `getTopSymbolHandle()`.
- **Ethernet / IO devices:** `addIODevice(slotCode, iodevCode, commaSeparatedAddress, deviceName, addDefaultDevicesFlag)`, `addIODeviceToHandle(slotHandle, iodevCode, deviceName, addDefaultDevicesFlag)`, `getSymbolHandle(iodevHandle)`, `GetMaxEtherNetDvcs()`, `GetEtherNetDeviceHandle(lIndex)`, `GetDvcAtIpId(sIpId)`, `GetIPDvcID(iDvcHandle)`, `SetIPAddress(iDvcHandle, sIPAddr)`, `GetEthernetPort(lDvcHandle)`, `SetEthernetPort(lDvcHandle, sPort)`, `SetEthernetPortAsTCP(lDvcHandle, lTCPFlag)`, `setUIProject(iDeviceHandle, strUIProject)`, `connectDeviceToMacro(dvcHandle, macroSymHandle, forceSignalName, deviceTakesPrecedenceFlag)`.

## Verified Recipe: Create a `.umc` User Module from Scratch
Run in **32-bit PowerShell (`SysWOW64`) with `-STA`**:
```powershell
$sw = New-Object -ComObject 'CmSmplLt.SmpWinLt'
try {
  $null = $sw.InitSmpWinLite(); $sw.Hide()
  $sw.setUserMacroFolder($outDir)
  $null = $sw.NewUserModule(46) # 46 = Miscellaneous/custom tree category
  $sw.SetModuleComment('Reusable helper module')
  $sw.SetModuleHint('Short tooltip')
  $sw.SetModuleProgrammer('Engineering')
  $sw.SetModuleTargetControlSystems(0) # keep/adjust target mask per SIMPL UI

  $defArg = $sw.GetModuleDefArgHandle() # ObjTp=Sm, SmC=157, Nm=DefineArguments
  $logic  = $sw.getTopSymbolHandle()    # Logic folder (SmC=156)

  # Add internal Buffer (SmC=20) under Logic and wire external cues via DefineArguments
  $buf = $sw.addSymbolByCode(20, $logic, 'Gate inputs')
  $en  = $sw.AddSignalGivenType('Enable', 1) # digital (verify lType via GetSignalType on a sample program)
  $in  = $sw.AddSignalGivenType('In_1', 1)
  $out = $sw.AddSignalGivenType('Out_1', 1)

  $null = $sw.connectSignal($en,  $defArg, 'i1') # cue names match DefineArguments list
  $null = $sw.connectSignal($en,  $buf,    'enable')
  $null = $sw.connectSignal($in,  $defArg, 'i2')
  $null = $sw.connectSignal($in,  $buf,    'i1')
  $null = $sw.connectSignal($out, $buf,    'o1')
  $null = $sw.connectSignal($out, $defArg, 'o1')

  # Optional parameter metadata on DefineArguments (1-indexed cue)
  # $sw.SetParameterProps($defArg, 1, ...)
  $null = $sw.saveAs((Join-Path $outDir 'MyHelper_v1.0.umc'))
  $null = $sw.ReloadTheLibrariesWithOptions(0, 1, $outDir)
} finally {
  try { $null = $sw.closeProgram() } catch {}
  [Runtime.InteropServices.Marshal]::ReleaseComObject($sw) | Out-Null
}
```
> Always verify `AddSignalGivenType` `lType` values and `DefineArguments` cue numbering against a `.umc` saved by SIMPL Windows (`inspect` in `smw_tool.py`), then re-save/compile a host `.smw` via `compile_simpl.py smw` to confirm zero `LGCMCVT294` incomplete symbols.

### Minimal `.umc` `DefineArguments` Block (`ObjTp=Sm`)
Inside a `.umc` file (identical `ObjTp` text format to `.smw`), `DefineArguments` declares the external interface:
```ini
[
ObjTp=Sm
H=5
SmC=157
Nm=DefineArguments
ObjVer=1
SmVr=1247
CF=2
n1I=2
n2I=1
n1O=1
mI=3
mO=2
tO=2
mP=2
I1=4
I2=5
I3=6
O1=7
O2=8
P1=
P2=MyDefault
]
```
- `n1I` = digital input count, `n2I` = List2 (analog + serial) input count, `mI` = total inputs wired.
- `n1O` = digital output count, `mO`/`tO` = total outputs (`tO` matches expanded output count).
- `P1` is always Reference Name (`""`); `P2..PmP` are exposed module parameters (digital/analog/serial types inferred from internal `Sg` handles and `DefineArguments` `PrH`/parameter links).
- Never create dangling internal `I*`/`O*` handles — every signal referenced in `DefineArguments` must exist in `ObjTp=Sg` (`H >= 4`).

## Verified `SmC` / `DvC` Catalog (`symlib.tio` & `iodev.tio`)

### Common Logic & Module Symbols (`ObjTp=Sm`)
| Symbol | `SmC` | `SmplCName` | Fixed / Key Cues & Params |
|---|---|---|---|
| Logic folder | `156` | — | `Nm=Logic`, `mC`/`C1..CmC` |
| DefineArguments | `157` | — | `Nm=DefineArguments` (external `.umc` interface) |
| SIMPL+ module | `103` | `<file>.usp` | `Nm=<exact>.usp`, `n1I`/`n2I`/`n1O`/`mI`/`mO`/`tO`/`mP`, `P1=""` |
| Serial I/O (`SIO`) | `101` | `STRINGIO,STRIO,SIO,` | `I1=[rx$]` (Serial), `I2=[enable]` (Dig), `I3..=in#`; `O1=[tx$]` (Serial), `O2..=out#`; `P1=[delimiter]` (String), `P2..=str#` (max 999) |
| Buffer | `20` | `BUFFER,BUF,` | `SymJam=NonExclusive`; `I1=enable`, `I2..=i#`; `O1..=o#` (max 4000) |
| Toggle | `13` | `TOGGLE` | `I1=[set]`, `I2=[reset]`, `I3=clock`; `O1=out`, `O2=[out*]` |
| Interlock | `19` | `INTERLOCK,ILOCK,IL,` | `I1=[clear]`, `I2=[set all]`, `I3..=i#`; `O1..=o#` (max 999) |
| Analog Initialize (`INIT`) | `32` | `INIT` | `I1..=trig#` (Dig), `O1..=aout#` (Analog), `P1..=value#` (Constant, max 999) |
| Analog Equate (`EQU`) | `38` | `EQU` | `SymJam=NonExclusive`; `I1=in` (Analog), `I2=[enable]` (Dig), `O1..=out#` (Dig), `P1..=value#` (Constant, max 999) |

### Ethernet Devices & Paired Logic Symbols (`iodev.tio` + `symlib.tio`)
| Device / Symbol | `DvC` (`iodev.tio`) | `SmC` (`symlib.tio`) | Cues / Params / Notes |
|---|---|---|---|
| 3-Series TCP/IP EISC | `3823` | `4356` (`EISC`) | `dig-o#`/`dig-i#`, `an_o#`/`an_i#`, `serial-o#`/`serial-i#` (`Min=32`, `Max=4001` each, `NonExclusive`) |
| EISC (Packed) | `232` | `1160` (`ETP-3000`) | Legacy packed framing (`InputList2Cue1=[~UNUSED2~]`, `an_o#` starts at `List2Cue2`); Rev1 symbol is `SmC=297` |
| EISC Server | *(pair w/ IP slot)* | `6417` (`EISC Server`) | `fb#`/`press#`, `an_fb#`/`an_act#`, `serial-o#`/`serial-i#` (`Max=4000`, `NonExclusive`) |
| XPanel 2.0 Smart Graphics | `2836` | `3333` | Default `Ad=03`, `IPA=127.0.0.1`; `fb#`/`press#`, `an_fb#`/`an_act#`, `text-o#`/`text-i#`, `P1=PermanentStringSize` (Constant) |
| TCP/IP Client | `200` | `269` (`TCPIP_CLIENT`) | `I1=Connect`, `O1=Connect-F`, `List3`: `TX$`/`RX$` (Serial), `P1=Port` (Constant) |
| TCP/IP Server | `270` | `333` (`TCPIP_SERVER`) | `O1=Connect-F`, `List3`: `I1=[~UNUSED~]`, `I2=TX$`, `O1=RX$` (Serial), `P1=Port` (Constant) |

### `CmSmplLt` Flow for Ethernet Devices (EISC, XPanel 2.0, TCP/IP Client/Server)
1. Locate the processor's Ethernet slot handle (e.g. `GetEtherNetDeviceHandle` / `findDeviceOfType`), and verify target hex IP-ID is unused across **all** slots (`IPT -P:<slot>` live and `GetDvcAtIpId("<hex>")` in the open `.smw`).
2. Attach device: `$dv = $sw.addIODeviceToHandle($ethSlot, $dvC, 'MyDevice', 0)` (or `addIODevice` with slot code + comma-separated address).
3. Configure addressing:
   - **EISC / TCP/IP Client:** `$sw.SetIPAddress($dv, '192.0.2.10')` (or `127.0.0.1` for local server/XPanel), plus `$sw.SetEthernetPort($symOrDv, '5000')` / `$sw.SetEthernetPortAsTCP($dv, 1)`.
   - **XPanel 2.0:** `$sw.setUIProject($dv, 'Panel.vtz')` and set `PermanentStringSize` on `$sym = $sw.getSymbolHandle($dv)` via `setParameter('255d', $sym, 'PermanentStringSize')`.
   - **TCP/IP Client / Server:** set `Port` via `setParameter('5000d', $sym, 'Port')` on `$sym = $sw.getSymbolHandle($dv)`. Note `TCP/IP Server` has `[~UNUSED~]` at `InputList3Cue1`, so `TX$` is `List3` index 2.
4. Wire cues on `$sym = $sw.getSymbolHandle($dv)` with `connectSignal` / `ConnectUnitIO`, save, and run `compile_simpl.py smw` to verify `.dip`, `.smft`, and zero `LGCMCVT294` errors.

## Rules
- Prefer keeping project-local `.usp`/`.ush`/`.clz`/`.umc` beside the `.smw` for reproducible builds in Git.
- Never overwrite files in `C:\Program Files (x86)\Crestron\Cresdb\Modules\`.
- Validate any `.umc` dependency is present in the project folder or `_archive.zip` when archiving/compiling.
