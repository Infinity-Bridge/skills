# Local Crestron Windows Toolchain

Resolve dynamically if running on another Windows workstation.

## Typical Installed Paths & Reference Versions
| Component | Reference Version | Path |
|---|---|---|
| SIMPL Windows | `4.3200.02.01` | `C:\Program Files (x86)\Crestron\Simpl\smpwin.exe` |
| SIMPL+ Cross Compiler CLI | — | `C:\Program Files (x86)\Crestron\Simpl\SPlusCC.exe` |
| SIMPL+ Compiler Front-end | `4.6000.0.0` (S3) / `4.2.2.0` (S2) | `S3_SPls.exe`, `S3_SPlsCplr.dll`, `S3_SPlsDbgr.dll`, `S3_SPlsProj.dll` |
| Headless SMW COM | `4.3200` | `C:\Program Files (x86)\Crestron\Simpl\CmSmplLt.dll` + `C:\Program Files (x86)\Crestron\Toolbox\CmSmplLt.tlb` |
| GUI/CHD Extender Engine | — | `C:\Program Files (x86)\Crestron\Simpl\Cmiol32.dll` (native MFC, invoked by `smpwin.exe`) |
| Device / Symbol DB | `228.70.002.00` | `C:\Program Files (x86)\Crestron\Cresdb\Programming\{symlib2.tio,iodev.tio}` |
| Crestron Database | `228.70.002.00` | `C:\Program Files (x86)\Crestron\Cresdb\` (`Modules\`) |
| Device Database | `200.475.002.00` | Installed in `C:\Program Files (x86)\Crestron\Cresdb\` |
| Crestron Construct IDE / SDK | `2.21.0` | `%LOCALAPPDATA%\Programs\Crestron Construct\`, `%APPDATA%\crestron-construct\AppStorage\data\ui\sdk\staging\2.21.0.zip` (bundled Node `v24.18.0`) |
| SIMPL# / Pro SDK | `2.22.40` (base) | `Cresdb\Programming\Libraries\` |
| Help `.chm` | — | `SIMPL_Windows.chm`, `SIMPLSharpPro.chm`, `Simpl+lr.chm`, `Toolbox.chm`, `Vtpro.chm` |
| MSBuild (VS 2022 Community) | — | `C:\Program Files\Microsoft Visual Studio\2022\Community\MSBuild\Current\Bin\MSBuild.exe` (x64 path, **not** `x86`) |
| CF 3.5 / x86 compilers | — | `C:\Windows\Microsoft.NET\Framework\v3.5\csc.exe`, `v4.0.30319\csc.exe`, `CompactFramework\v3.5\WindowsCE` |
| User dirs (`smpwin.ini`) | — | `C:\Users\Public\Documents\Crestron\{UserDB,SIMPL\Programs,SIMPL\Usrsplus,SIMPL\Usrmacro}` |

## Verified Headless SMW Compilation (`CmSmplLt.SmpWinLt`)
Must run in **32-bit x86 STA** (`C:\Windows\SysWOW64\WindowsPowerShell\v1.0\powershell.exe -STA`):
```powershell
$sw = New-Object -ComObject 'CmSmplLt.SmpWinLt'
$sw.InitSmpWinLite()                              # 0 = OK
$sw.Hide()
$sw.ReloadTheLibrariesWithOptions(0, 1, $projDir) # 0 = OK
$sw.openProgram($smwAbsPath)                      # 0 = OK
$sw.getSMWVersion()
$sw.getCresDBVersion()
$sw.getDeviceDBVersion()
$sw.getLibraryVersion()
$sw.clearErrorLog()
$rc = $sw.compile(0)                              # 0=clean, 1=notice, 2=warning, >=3=error
$cnt = $sw.getErrorLogItemCount()                 # 1-indexed: 1..$cnt
# getErrorLogCode($i), getErrorLogItemSeverityStr($i), getErrorLogItemText($i)
$sw.closeProgram()
```

**Important quirks:**
- Do **not** load `System.IO.Compression.FileSystem` inside the same PowerShell process after `InitSmpWinLite()` — Crestron hooks `AppDomain.AssemblyResolve` and throws `ArgumentOutOfRangeException`. Inspect the emitted `.lpz` in Python (or a separate process).
- `getVersion()` does not exist on `ISmpWinLt`; use `getSMWVersion()`, `getCresDBVersion()`, `getDeviceDBVersion()`, `getLibraryVersion()`.
- `connectSignalWithNameEx(sig, xpSym, 1, cue, 0)` wires `XPanel 2.0` inputs (`list 1`: `fb*`, `an_fb*`, `text-o*`) properly despite returning a negative `-sigHandle`; `list 2` outputs (`press*`, `an_act*`) fail silently via COM, so write `O*` connections directly in `.smw`.
- Always compile on an isolated copy or backup first; inspect `.dip` (`[IPTable]`), `.smft` (`DeviceId`), `.zig` (deflate ZIP containing `<name>.sig`), and `boot.bt` (`DeviceDBVersion`, `RackType`, `ProgramIdTag`, `SourceArchive`, `.sig`) before deploying.
- Always re-upload the sidecar `.zig` after `PROGLOAD -P:<slot>` (loading wipes sidecars).
- **CF 3.5 crypto trap:** `Crestron.SimplSharp.Cryptography.HMACSHA256` does **not** implement `IDisposable` — never wrap it in `using (...)` (`CS1674`).
- Compared to full `smpwin.exe` GUI output, `boot.bt` emitted by `CmSmplLt` leaves `DeviceDBVersion=` blank and omits `SourceArchive` (`_archive.zip`); processors still report `DeviceDB` properly via `PROGCOMMENTS:<slot>`. For strict release gates that require `SourceArchive` + embedded `.sig`, recompile or archive via `smpwin.exe` GUI.
- **Extender API boundary:** `CmSmplLt.SmpWinLt` COM exposes `GetMaxDeviceExtenders(devH)` / `GetDeviceExtender(devH, 1..N)` (1-based) for Device Extenders (`IsDvcExt=True`), but initial `.chd` import (`AddChdToPanel`) and reconciliation (`SmartGraphicsMatching`) live in `Cmiol32.dll` (`smpwin.exe` `ALT + U`). Use `scripts/extender_tool.py` (`catalog`, `inspect-smw`, `add-device-extender`, `diff-chd`, `snapshot-chd`, `verify-sync`) alongside `crestron-construct-engineering`.
