# SIMPL+ (`.usp`/`.ush`) & SIMPL# (`.clz`) Engineering

> Full authoring guides, `.sln`/`.csproj` templates, custom 3-Series build/signing architecture (without VS2008), and standalone CLI builders (`new_simplsharp_project.py`, `build_simplsharp_clz.py`, `build_simplplus.py`) live in companion pack **`crestron-simplplus-simplsharp`** (`/skills/crestron-simplplus-simplsharp/manifest.json`). Keep this page as the quick checklist inside `.smw` workflows.

## SIMPL+ Rules That Prevent Build & Runtime Failures
- Treat `<module>.usp` as canonical source (CRLF, ASCII headers). **Never** hand-edit `.ush`.
- Single-pass dual-target compile:
  ```powershell
  & 'C:\Program Files (x86)\Crestron\Simpl\SPlusCC.exe' \rebuild '<abs>.usp' \target series3 series4
  ```
  *(Quirk: `SPlusCC.exe` can return exit code `116` even after printing two clean `Total Error(s): 0` / `Total Warning(s): 0` summaries and emitting the `.ush`. Check both summaries + output file existence.)*
- In `#BEGIN_PARAMETER_PROPERTIES`, declare `propBounds` (or `propList`) **before** `propDefaultValue` (`SPlusCC` emits `Error 1325` otherwise).
- Always call `WaitForInitializationComplete()` in `Function Main()` before `RegisterDelegate()` or invoking SIMPL# constructors/methods.
- `_SKIP_` padding: separate visual cue groups with `_SKIP_` and pad parameter lists with `max(inputs, outputs) + 1` leading `_SKIP_` entries so parameter labels don't collide with input cues in SIMPL Windows.
- Timing: `Delay()`, `Pulse()`, `Wait()` take **hundredths of a second** (`10` = 100 ms). `unitTime` properties use seconds literals (`0.01s` = `1t`).
- Arrays are inclusive zero-based (`INTEGER a[15]` -> `0..15`). `STRING s[8][50]` is 9 strings of 50 bytes.
- Never place unbounded loops in `Function Main()`.

## SIMPL# (`.clz`) Checklist
- Target **CF 3.5** (`C:\Program Files (x86)\Microsoft.NET\SDK\CompactFramework\v3.5\WindowsCE`, `v3.5\csc.exe`, MSBuild `/tv:3.5`) for shared Series 3/4 CLZs.
- **`Crestron.SimplSharp.Cryptography.HMACSHA256` does NOT implement `IDisposable`**: never wrap it in `using (...)` (`CS1674` on CF 3.5). Do not let desktop test stubs inherit from `System.Security.Cryptography.HMACSHA256` or they mask CF 3.5 build failures.
- **SIMPLink `BridgeOrchestrator.BindAsInstance()`**: device `.usp` `Main()` may execute before `Bridge.Main()`, queuing devices in `_pendingDevices`; `ImportDevices()` must preserve both `_devices` and `_pendingDevices`. Each `Device_ID` must be globally unique per Bridge.
- Keep public delegates/methods restricted to SIMPL+-compatible primitives (`ushort`, `int`, `SimplSharpString`, no generics/nullables/managed DTOs).
- Sign CF 3.5 assemblies via Crestron's official `SIMPLSharpService.VerifyAssembly` path (`CSharpCompiler.dll`, `Crestron.Tools.SIMPLSharp.Services.dll`, `Ionic.Zip.dll`, `Mono.Cecil.dll`, x86 host).
- Timing in SIMPL#: reuse `CTimer` (`Reset`/`Stop`, offload native callbacks to `ThreadPool`) for sub-second precision; use `DriverScheduler` only for `>= 250 ms` cadences.
- Package deterministically with `manifest.info`, gzipped `manifest.ser`, `<Assembly>.config`, signed `<Assembly>.dll`, required SDK DLLs, and `SimplSharpData.dat(.der)`.
- Never overwrite build toolchain lockfiles silently when Python or SDK versions change; update deliberately after verification.
