# Compile Error Log & Runtime `ERRLOG` Triage

Always follow a closed loop when compiling Crestron artifacts:
**Edit -> Compile -> Read structured `errors[]` / compiler log -> Classify root cause -> Patch minimal cause -> Recompile -> Confirm `0` errors / `0` warnings.**

## 1. Where Errors Come From

| Stage | Tool / API | How to Read Every Error |
|---|---|---|
| SIMPL# `.clz` | `MSBuild.exe` (`/tv:3.5`) + `Signer.exe` | Inspect `CS####` lines (file, line, col, code) and `VerifyAssembly` / `ValidateAssembly` diagnostics |
| SIMPL+ `.usp` -> `.ush` | `SPlusCC.exe \rebuild <abs.usp> \target series3 series4` | Parse both target summaries (`Compiling for 3-Series Output:` and `4-Series Output:`), `Error ####`, `Warning ####`, `Total Error(s):` |
| SIMPL Windows `.smw` -> `.lpz` | `CmSmplLt.SmpWinLt` (`compile_simpl.py smw`) | Read `compiler.compileRc`, `compiler.highestSeverity` (`0=clean, 1=notice, 2=warning, >=3=error`), and 1-indexed `getErrorLogItemCount()` -> `code`, `severity`, `text` |
| Live Processor | `ERRLOG` / `PROGCOMMENTS:<slot>` / `IPT -P:<slot>` | Check last lines after `PROGLOAD -P:<slot>` for `[App <slot>]` exceptions, IP-ID conflicts, or missing symbols |

## 2. Common Errors & Exact Repairs

### `CmSmplLt.SmpWinLt` (`openProgram` / `compile(0)`)
- **`openProgram` returns non-zero (e.g. `3`)**: run `getErrorLogItemCount()` immediately (implemented in `scripts/compile_simpl.py smw`). Typical causes:
  - Duplicate `H` handle inside the same `ObjTp` namespace -> run `scripts/smw_tool.py validate <file.smw>`.
  - `ObjTp=Sg` handle `< 4` (`1..3` are reserved: const `0`=`1`, const `1`=`2`) -> allocate `Sg` starting at `4`.
  - `ObjTp=Sg` block placed **before** `ObjTp=Sm` blocks -> move all `Sm` blocks before the first `Sg`.
  - Broken `Logic` folder `mC`/`C1..CmC` count or missing `P1..PmP`.
- **`SWIN103` (`cnctrldb22000.mdb`)**: Crestron DB/DeviceDB COM environment failed to load -> launch in **32-bit x86 STA** PowerShell (`SysWOW64\WindowsPowerShell\v1.0\powershell.exe -STA`) and run `InitSmpWinLite()` + `ReloadTheLibrariesWithOptions(0, 1, $projDir)` before `openProgram()`.
- **`compileRc=3` / `LGCMCVT294 Program contains incomplete symbols`**:
  - Unwired `STRING_INPUT` (e.g. optional `Device_ID$`/`Device_Name$`) -> tie to a shared `//__serial_reserved__` (`SgTp=4`) signal.
  - Device Extenders (`IsDvcExt=True`, e.g., `SmC=633`) missing `n1I`/`n1O` (for `MinVariable*` definitions) or carrying an erroneous `mP=1` when `NumFixedParams=0` -> add/verify with `scripts/extender_tool.py add-device-extender` & `catalog --extender <code>`.
  - Uncompiled fabricated `ObjTp=CHD` symbols (`CF=1`) or `GUI Extenders need resynced` / duplicate `Control Join Id` -> validate `.chd` with `scripts/extender_tool.py diff-chd`, snapshot via `snapshot-chd`, run native sync in SIMPL Windows (`ALT + U` *Manage/Sync GUI Extenders*), then `verify-sync`.
  - Missing `XPanel` `O*` outputs or `P*` parameter entries -> verify `doCompletenessCheck($symHandle)` returns `2` (`complete=2`) for every symbol before calling `compile(0)`.
  - Unused `_SKIP_` mismatch between `.smw` and regenerated `.ush` -> re-inspect `.ush` cue order and re-align `I*`/`O*`/`P*`.
- **`System.IO.Compression.FileSystem` throws `ArgumentOutOfRangeException`**: Crestron hooked `AssemblyResolve` inside the PowerShell process after `InitSmpWinLite()`. Inspect `.lpz` in a separate Python process (`compile_simpl.py inspect-lpz`).

### `SPlusCC.exe` (`.usp` -> `.ush`)
- **`Error 1325 - propBounds must be declared before using propDefaultValue`**: move `propBounds` (or `propList`) **above** `propDefaultValue` inside `#BEGIN_PARAMETER_PROPERTIES`.
- **Exit code `116` with clean output**: normal quirk for dual-target `SPlusCC.exe` (`\target series3 series4`). Treat as PASS **only** when both `Compiling for 3-Series Output:` and `Compiling for 4-Series Output:` show `Total Error(s): 0`, `Total Warning(s): 0`, and the `.ush` exists on disk.
- **LF line endings / non-ASCII header errors**: normalize `.usp` to CRLF and keep `#HELP_BEGIN/#HELP_END` and banner comments strictly ASCII.
- **Missing `.clz` / unknown `#USER_SIMPLSHARP_LIBRARY`**: copy the matching `.clz` into the same working directory as the `.usp` before invoking `SPlusCC.exe`.
- **Symbol parameter collisions in SIMPL Windows**: check `_SKIP_` padding (`max(inputs, outputs) + 1` leading `_SKIP_` parameters).

### SIMPL# CF 3.5 (`MSBuild`) & Official Signing
- **`error CS1674: 'Crestron.SimplSharp.Cryptography.HMACSHA256': ... must be implicitly convertible to 'System.IDisposable'`**: Crestron's `HMACSHA256` does **not** implement `IDisposable` -> remove `using (...)` and ensure desktop test stubs do not inherit from `System.Security.Cryptography.HMACSHA256`.
- **`CS0246` / `mscorlib` mismatch / 3-Series sandbox rejects DLL**: verify `/tv:3.5`, `<NoStdLib>true</NoStdLib>`, `<TargetCompactFramework>true</TargetCompactFramework>`, and `CscToolPath` pointing to `Framework\v3.5\csc.exe` (never Roslyn).
- **`VerifyAssembly returned false` in `Signer.exe`**: inspect the printed `ValidateAssembly` errors (forbidden namespaces/PInvoke/C# 8+ IL or missing `AssemblyInfoAttribute` sandbox hash). Confirm x86 `csc.exe v4.0.30319` built `Signer.exe` and the thumbprint matches Crestron's signer (`258CCE9B7DA79C8D5C33431BDA2DD32CB64AEC7D`).

### Live Processor `ERRLOG` & `IPT -P:<slot>`
- **`Exclusive device Slot-0X.IP-ID-YY is in use by Program 0Z` / `IPT` shows `NOT REG`**: check `IPT -P:1..10` across all slots, move both `P3Ethernet` wrapper (`PrH=260`) and device block (`DvC=2836`) to an unused hex IP-ID, recompile, verify `.dip`/`smft`, and confirm `IPT -P:<slot>` reports `Gway OFFLINE` (not `NOT REG`).
- **Devices report `Registered_Devices_Count_Fb=0` / `Is_Initialized_fb=0`**: check `ERRLOG` for duplicate `Device_ID` rejections (global first-wins per Bridge) and verify `BridgeOrchestrator.ImportDevices()` transfers `_pendingDevices` when device `.usp` `Main()` runs before `Bridge.Main()`.
- **Missing symbols after `PROGLOAD -P:<slot>`**: `PROGLOAD` wipes sidecar `.zig` files -> always re-upload `<program>.zig` after `PROGLOAD`.
- **Stale `Classic*.dll` hashes or wrong DLL after `.clz` rebuild**: verify SHA-256 of embedded DLLs inside `<program>.lpz` **before** uploading, then check `PROGCOMMENTS:<slot>` (`Compiled On`, `DeviceDB`, `Friendly Name`) after load.

## 3. Minimal Triage Loop Example
```powershell
python scripts/smw_tool.py validate .\Program.smw
python scripts/compile_simpl.py smw .\Program.smw
# If ok=false: read .compiler.errors[], fix the first root-cause error (downstream errors cascade),
# re-run smw_tool.py validate -> compile_simpl.py smw until compileRc=0 and highestSeverity=0.
python scripts/compile_simpl.py inspect-lpz .\Program.lpz
```
