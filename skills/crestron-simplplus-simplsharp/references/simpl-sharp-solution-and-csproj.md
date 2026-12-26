# SIMPL# Solution, `.csproj`, Signing & Deterministic `.clz` Packaging

Crestron SIMPL# libraries used by SIMPL+ modules (`.usp`) target **Compact Framework 3.5** (`v3.5`, `NoStdLib=true`) so one signed DLL and `.clz` run on both 3-Series and 4-Series processors.

## Solution & Project Layout
```text
MyLib/
  MyLib.sln
  MyLib/
    MyLib.csproj
    Properties/AssemblyInfo.cs
    ExampleModule.cs
  SIMPL/
    MyLib_Example_v1.0.usp
```
Generate this layout automatically with `scripts/new_simplsharp_project.py --name MyLib --out ./MyLib --with-usp`.

## Required CF 3.5 `.csproj` Properties
- `<TargetFrameworkVersion>v3.5</TargetFrameworkVersion>`
- `<NoStdLib>true</NoStdLib>`
- `<GenerateAssemblyInfo>false</GenerateAssemblyInfo>` (provide `Properties/AssemblyInfo.cs`)
- `<CscToolPath>$(WINDIR)\Microsoft.NET\Framework\v3.5</CscToolPath>` and `<CscToolExe>csc.exe</CscToolExe>` — **critical:** VS2022 Roslyn emits IL rejected by the 3-Series sandbox.
- `<TargetCompactFramework>true</TargetCompactFramework>`
- References (`<Private>False</Private>` for CF runtime): `mscorlib.dll`, `System.dll`, `System.Core.dll` from `C:\Program Files (x86)\Microsoft.NET\SDK\CompactFramework\v3.5\WindowsCE\`.
- Crestron SDK references (`<Private>True</Private>`): `SimplSharpHelperInterface.dll`, `SimplSharpCustomAttributesInterface.dll` (under `Cresdb\Programming\Libraries\Required References\`), `SimplSharpCryptographyInterface.dll`, and optionally `SimplSharpReflectionInterface.dll` (under `Cresdb\Programming\Libraries\`).
- MSBuild invocation (x64 VS2022 path):
  ```powershell
  & 'C:\Program Files\Microsoft Visual Studio\2022\Community\MSBuild\Current\Bin\MSBuild.exe' `
    MyLib.csproj /tv:3.5 /t:Rebuild /p:Configuration=Debug /p:Platform=AnyCPU `
    "/p:FrameworkPathOverride=C:\Program Files (x86)\Microsoft.NET\SDK\CompactFramework\v3.5\WindowsCE" `
    "/p:CompactFrameworkPath=C:\Program Files (x86)\Microsoft.NET\SDK\CompactFramework\v3.5\WindowsCE" `
    "/p:CscToolPath=C:\Windows\Microsoft.NET\Framework\v3.5" /p:CscToolExe=csc.exe /v:m /nologo
  ```

## C# / Compact Framework 3.5 Constraints
- Write **C# 3.0** compatible code: no `async/await`, string interpolation (`$""`), `nameof`, `?.`, `using var`, expression-bodied members, tuples, nullable reference types, or `System.Text.Json`.
- **`Crestron.SimplSharp.Cryptography.HMACSHA256` does NOT implement `IDisposable`** — never wrap it in `using (...)` (`error CS1674`).
- **No `AssemblyFileVersion` attribute on CF 3.5** — omit `[assembly: AssemblyFileVersion(...)]` in `Properties/AssemblyInfo.cs` (`error CS0246`); keep `[assembly: AssemblyVersion("...")]` only.
- Keep assembly versions synchronized across `.csproj`, `Properties/AssemblyInfo.cs`, and `.usp` filenames/`#SYMBOL_NAME` when releasing.
- **Debug vs Release:** compile `Debug` during development/testing; publish only `Release` builds.

## Dual Series 3 / Series 4 Embedded Engine Architecture
When one shared `.clz` needs modern TLS 1.2+ / `System.Net.WebSockets` on 4-Series and legacy 3-Series firmware APIs on 3-Series:
1. Compile the public **CF 3.5 carrier/ABI assembly** first (`InfinityBridge`-style narrow internal transport contract, zero references to modern assemblies).
2. Compile, `patch`, and `sign` optional transport engine DLLs against that contract:
   - **`ManagedTransport` (`net472`):** compiled with VS2022 Roslyn against `Reference Assemblies\Microsoft\Framework\.NETFramework\v4.7.2` and `SimplSharpHelperInterface.dll` (plus `SimplSharpReflectionInterface.dll` in the carrier), then patched and officially signed via `VerifyAssembly`.
   - **`ClassicTransport` / `ClassicCurrentTransport` (CF 3.5, optional):** compiled with `v3.5\csc.exe` against local-only signed vendor firmware reference assemblies (`ManagedOpenSslLibrary.dll`, `ManagedUtilitiesCE.dll`, `ManagedUtilities.dll`). These vendor DLLs are **compile inputs only** — never redistribute them inside the `.clz`.
3. Rebuild the CF 3.5 carrier with `<EmbeddedResource Include="$(EngineDll)"><LogicalName>...</LogicalName></EmbeddedResource>`, then `patch` and `sign` the carrier DLL.
4. At runtime, 3-Series loads the Classic transport resource and 4-Series loads the signed `net472` resource via reflection.

## Why a Custom 3-Series Build Program Is Required (Without VS2008)
Crestron's official 3-Series SIMPL# toolchain requires obsolete **Visual Studio 2008 SP1**, and standard modern `.NET` builds break at five separate points:
1. **`SW-SIMPL-SHARP-PRO` installer aborts without VS2008 SP1:** check/set `SP = 1` (`REG_DWORD`) under both `HKLM\SOFTWARE\WOW6432Node\Microsoft\DevDiv\VS\Servicing\9.0` and `HKLM\SOFTWARE\Microsoft\DevDiv\VS\Servicing\9.0` before running the licensed dealer installer (`crestron_simpl_sharp_pro_*.exe /VERYSILENT /SUPPRESSMSGBOXES /NORESTART`) so it installs `CSharpCompiler.dll`, `Crestron.Tools.SIMPLSharp.Services.dll`, `Ionic.Zip.dll`, and `Mono.Cecil.dll` into `C:\Program Files (x86)\Crestron\Simpl\`.
2. **VS2022 Roslyn IL is rejected by 3-Series sandboxes:** MSBuild 17.x must invoke `/tv:3.5` with `CscToolPath=%WINDIR%\Microsoft.NET\Framework\v3.5`, `NoStdLib=true`, `TargetCompactFramework=true`, and CF 3.5 WindowsCE reference assemblies.
3. **`CSharpCompiler.SignAssembly` uses the wrong certificate:** `SPlusCC.exe` rejects assemblies signed by `SignAssembly`. You must compile an **x86** `.NET v4.0.30319` bridge (`Signer.cs`) referencing `Mono.Cecil.dll` and invoke `CSharpCompiler.CLZManagementHelper._simplSharpService.VerifyAssembly`.
4. **Metadata & determinism mismatches:** `Mono.Cecil` must inject `AssemblyInfoAttribute`, force empty `Culture` on `mscorlib 2.0.0.0`, pin MVID + `<PrivateImplementationDetails>{MVID}`, and zero the PE timestamp (`peOffset + 8`).
5. **Legacy `.clz` reader & `SPlusCC` quirks:** exact entry order, `ZIP_STORED` entries, DOS `external_attr=32`, UTF-8-BOM `manifest.info` with `ü`, fixed-header gzip `manifest.ser`, ASCII/CRLF `.usp` staging, and exit code `116` accepted **only** when both `3-Series` and `4-Series` summaries report `0` errors and `0` warnings and `.ush` exists.

### Production Custom Builder Architecture (`crestron-clz`)
`scripts/build_simplsharp_clz.py` handles greenfield single-assembly CF 3.5 libraries directly. For multi-engine production libraries, wrap the same pipeline in a full standalone builder CLI with these layers:
- **Subcommands:** `doctor [--json]`, `setup`, `install-prereqs` (VS2008 SP1 bypass + silent installer), `init`, `lock [--verify]`, `build [--configuration Debug|Release] [--verify-reproducible] [--no-publish] [--recover-lock]`, and `run`.
- **Toolchain lockfile (`toolchain.lock.json`, schema 1):** records SHA256/size for all 20 core host/SDK/CF 3.5 inputs (`msbuild`, `csc`, `helperCsc`, `spluscc`, `compiler`, `services`, `ionic`, `cecil`, `cf_*`, `msbuild_rsp`, `helper_system`, `helper_reference`, `custom_attributes`, `data_file`, `data_signature`), optional `managed_*`/`classic_*` inputs, `signer_source` (`Signer.cs`), signer thumbprint, and the Python/zlib runtime fingerprint. Update locks **deliberately**, never silently.
- **Process lock & local cache:** serialize builds with an atomic `O_CREAT|O_EXCL` `.clz-builder.lock` storing PID + OS process-start token (rejects concurrent runs, handles PID reuse safely, fails closed unless `--recover-lock`). Keep resolved host paths in `.clz-builder/toolchain.local.json`.
- **Two-pass reproducibility gate (`--verify-reproducible`):** run two clean builds into fresh staging directories and require byte-identical hashes across `.dll`, `.clz`, `.usp`, and `.ush` before publishing.
- **Single-source `Signer.cs`:** compile the same audited `Signer.cs` into staging (or extract from frozen `sys._MEIPASS`) and include its SHA256 in the MVID and lockfile.

## Metadata Patching & Official Signing (x86 Required)
Crestron's `SPlusCC.exe` rejects assemblies signed by `CSharpCompiler.SignAssembly` — you **must** use `SIMPLSharpService.VerifyAssembly` (built into `scripts/build_simplsharp_clz.py`):
1. Compile `Signer.cs` as **x86** with `C:\Windows\Microsoft.NET\Framework\v4.0.30319\csc.exe` referencing `System.dll` and `C:\Program Files (x86)\Crestron\Simpl\Mono.Cecil.dll`.
2. **Patch:** inject `Crestron.SandboxCustomAttributes.AssemblyInfoAttribute(<sandbox-hash>)`, ensure `mscorlib 2.0.0.0` reference has `Culture = ""` (empty, not `neutral`), set deterministic `Mvid` + `<PrivateImplementationDetails>{MVID}`, and zero the 4-byte PE timestamp at `peOffset + 8`.
3. **Sign:** invoke `CSharpCompiler.CLZManagementHelper._simplSharpService.VerifyAssembly(dllPath)` and assert the embedded X.509 thumbprint equals `258CCE9B7DA79C8D5C33431BDA2DD32CB64AEC7D`. Copy SDK dependency DLLs beside the candidate DLL before calling `VerifyAssembly`. Run `ValidateAssembly` only as best-effort diagnostic inside `try/catch` so diagnostic failures never mask a `VerifyAssembly` rejection (log `Marshal.GetLastWin32Error()` too).

## Deterministic `.clz` Package Format
Crestron's legacy CLZ reader requires exact entry order, metadata, and compression:
- **Leading order:** `<Assembly>.config`, `<Assembly>.dll`, `manifest.info`, `manifest.ser`, then remaining entries sorted alphabetically (`SimplSharpCustomAttributesInterface.dll`, `SimplSharpHelperInterface.dll`, `SimplSharpCryptographyInterface.dll`, optional `SimplSharpReflectionInterface.dll`, `SimplSharpData.dat`, `SimplSharpData.dat.der`).
- **Stored (uncompressed, `ZIP_STORED`):** `manifest.ser`, `SimplSharpData.dat`, `SimplSharpData.dat.der`. All others `ZIP_DEFLATED` level 9.
- **ZIP metadata:** `date_time=(1980, 1, 1, 0, 0, 0)`, `create_system=0`, `external_attr=32` (DOS archive bit — avoid Unix `0o600`), `flag_bits=0`.
- **`manifest.info`:** UTF-8 with BOM (`utf-8-sig`), CRLF, `MainAssembly=<name>:<md5>`, `MainAssemblyMinFirmwareVersion=...`, `MainAssemblyResource=...`, and `ü` line before each dependency triplet (`DependencySource`, `DependencyPath`, `DependencyMainAssembly`).
- **`manifest.ser`:** compact JSON gzipped with fixed header (`\x1f\x8b\x08\x00\x00\x00\x00\x00\x02\xff`) and CRC32/size trailer.
