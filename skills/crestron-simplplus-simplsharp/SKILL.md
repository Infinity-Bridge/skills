---
name: crestron-simplplus-simplsharp
version: 1.2.1
license: MIT
compatibility: "Standalone (no InfinityBridge required). Windows with Crestron SIMPL Windows / SPlusCC / .NET Framework 3.5 + Python 3.10+ (stdlib only)."
description: "Standalone generator and CF 3.5 builder/signer for greenfield SIMPL+ (.usp/.ush/.usl) modules and SIMPL# (.sln/.csproj/.clz) libraries without VS2008. Use for writing/signing C# 3.0 & SIMPL+ libraries; for editing/compiling `.smw` programs or live SIMPLAccess ops use `crestron-simpl-engineering`."
---

# Crestron SIMPL+ & SIMPL# Engineering

> **Standalone:** This entire skill and all 3 bundled Python CLI scripts work **100% locally without InfinityBridge**.

Use this skill to create solutions/projects (`.sln` + `.csproj`), author `.usp` modules and SIMPL# `.clz` libraries, compile dual-target (`series3` + `series4`) symbols, build/sign/package CF 3.5 assemblies for **3-Series without Visual Studio 2008**, and fix compiler errors. Because Crestron's official 3-Series workflow relies on obsolete VS2008 tooling, compiling modern 3-Series `.clz` libraries requires a custom build/patch/sign/package pipeline (detailed in [references/simpl-sharp-solution-and-csproj.md](references/simpl-sharp-solution-and-csproj.md)). For `.smw` program editing, `CmSmplLt`, `XPanel`, `IP-ID`, compile-error triage, and live `SIMPLAccess` ops, pair with companion skill `crestron-simpl-engineering`; for Crestron Construct / CH5 interfaces (`.ch5z`, `.cse2j`/`.chd` contracts, `Csig.*` reserved joins, offline overlay, and multi-panel isolation), use `crestron-construct-engineering` (`Infinity-Bridge/CrestronSkills`).

## Included CLI Tools (Stdlib-Only Python)

| Script | Purpose |
|---|---|
| [scripts/new_simplsharp_project.py](scripts/new_simplsharp_project.py) | Generates a complete Crestron CF 3.5 `.sln` + `.csproj` + `Properties/AssemblyInfo.cs` + starter class (+ optional matching `.usp`). |
| [scripts/build_simplsharp_clz.py](scripts/build_simplsharp_clz.py) | Compiles CF 3.5 DLL via legacy `v3.5\csc.exe`, embeds/runs x86 `Signer.cs` (`VerifyAssembly`), builds deterministic `.config`, `manifest.info`, gzipped `manifest.ser`, and Crestron-compatible `.clz`. |
| [scripts/build_simplplus.py](scripts/build_simplplus.py) | Normalizes CRLF, checks ASCII headers, runs single-pass `SPlusCC.exe \rebuild <abs.usp> \target series3 series4`, accepts quirk exit `116` only on clean dual summaries, returns JSON + `.ush` metadata. |

## End-to-End Workflow

### 1. Create a New SIMPL# Library (`.sln` + `.csproj` + `.clz`)
```powershell
python scripts/new_simplsharp_project.py --name Acme.MyBridge --out .\Acme.MyBridge --version 1.0.0.0 --with-usp
python scripts/build_simplsharp_clz.py --csproj .\Acme.MyBridge\Acme.MyBridge\Acme.MyBridge.csproj --configuration Debug --out .\Acme.MyBridge\dist
```
- Follow [references/simpl-sharp-solution-and-csproj.md](references/simpl-sharp-solution-and-csproj.md) for MSBuild `/tv:3.5`, `<NoStdLib>true</NoStdLib>`, C# 3.0 / CF 3.5 constraints, dual Series 3 / Series 4 `net472` embedded engine patterns, and exact `.clz` ZIP layout rules.
- **Never** compile CF 3.5 SIMPL# libraries with VS2022 Roslyn (`csc.exe` in `MSBuild\Current\Bin\Roslyn`) — 3-Series sandboxes reject Roslyn IL.
- **Never** wrap `Crestron.SimplSharp.Cryptography.HMACSHA256` in `using (...)` (`CS1674` — it does not implement `IDisposable`).

### 2. Author & Compile SIMPL+ Modules (`.usp` -> `.ush`)
```powershell
python scripts/build_simplplus.py .\Acme.MyBridge\SIMPL\Acme.MyBridge_Example_v1.0.usp --clz .\Acme.MyBridge\dist\Acme.MyBridge.clz
```
- Follow [references/simpl-plus-language-and-layout.md](references/simpl-plus-language-and-layout.md) for headers, `#CATEGORY`, `#HELP_BEGIN/#HELP_END`, `_SKIP_` padding (`max(inputs, outputs) + 1`), `propBounds` before `propDefaultValue`, `WaitForInitializationComplete()`, hundredth-second timing, arrays, strings, buffers, and `.usl` libraries.
- Treat `.usp` as canonical source; **never** hand-edit generated `.ush` files.
- Always compile both targets in a single `SPlusCC.exe` pass (`series3 series4`).

### 3. Design Safe `.usp` ↔ `.clz` Boundaries
- Follow [references/simpl-plus-sharp-interop.md](references/simpl-plus-sharp-interop.md) for primitive-only public delegates/methods, `RegisterDelegate`, `CTimer` vs `DriverScheduler` threading, `BindAsInstance()` + `_pendingDevices` registration deferral, and strict desktop test stubs.
- A green local `.clz`/`.ush` compile proves artifact integrity only — verify loading, signals, and `ERRLOG` on physical Crestron hardware separately.

## References
- [references/simpl-plus-language-and-layout.md](references/simpl-plus-language-and-layout.md) — SIMPL+ syntax, `_SKIP_` layout, timing, arrays, buffers, `.usl`.
- [references/simpl-sharp-solution-and-csproj.md](references/simpl-sharp-solution-and-csproj.md) — `.sln`, CF 3.5 `.csproj`, `AssemblyInfo.cs`, signing, deterministic `.clz` format, `net472` Series 4 engine.
- [references/simpl-plus-sharp-interop.md](references/simpl-plus-sharp-interop.md) — CLZ boundary contract, thread safety, `BindAsInstance()`, strict test stubs, versioning.
- [references/cf35-networking-and-json.md](references/cf35-networking-and-json.md) — CF 3.5 `TCPClient`/`TCPServer`/`UDPServer`, `HttpClient`, and `SimplSharpNewtonsoft.dll` JSON parsing.
