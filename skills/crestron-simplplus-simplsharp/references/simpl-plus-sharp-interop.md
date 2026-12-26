# SIMPL+ ↔ SIMPL# Interop & Concurrency Rules

## `.clz` Placement & Library Resolution
- `#USER_SIMPLSHARP_LIBRARY "Vendor.LibraryName"` takes the **assembly name without `.clz`** (or DLL extension).
- Place the matching `.clz` either **next to the `.usp`/`.smw` project files** (recommended for reproducible Git builds, matching `ReloadTheLibrariesWithOptions(0, 1, <projectDir>)`) or in `C:\Users\Public\Documents\Crestron\SIMPL\Usrsplus`. Keep `.clz` versions in sync across both locations — stale duplicates in `Usrsplus` shadow project-local builds during `SPlusCC` or SIMPL Windows refreshes.
- Use `#INCLUDEPATH` / `#USER_LIBRARY` only for `.usl` SIMPL+ function/constant libraries, never for `.clz` binaries.

## Public Boundary Rules
Keep the `.usp` ↔ `.clz` contract narrow, scalar, and deterministic:
- **Allowed public types:** `ushort` (`INTEGER`), `short` (`SIGNED_INTEGER`), `uint` (`LONG_INTEGER`), `int` (`SIGNED_LONG_INTEGER`), `string`, `SimplSharpString`, parameterless constructors (required for SIMPL+ object declarations), and delegates whose arguments are scalars or `SimplSharpString`. Always guard `SimplSharpString` against `null` before calling `.ToString()`.
- **Forbidden across the boundary:** generic types, nullable types (`int?`), collections (`List<T>`, `Dictionary<K,V>`), complex managed DTOs, async `Task`, or `out`/`ref` managed objects.
- **Array caveats:** avoid jagged/multi-dimensional or dynamically resized managed arrays across the boundary; prefer indexed scalar calls (`SetItem(ushort index, SimplSharpString value)`) or flat delimited strings when lengths vary.
- **`RegisterDelegate` vs `RegisterEvent`:** prefer explicit C# `delegate` properties (`public delegate void StatusCallback(ushort isReady, SimplSharpString message);`) with `RegisterDelegate(g_Module, OnStatus, HandleStatus)` and `Callback Function` for clean scalar/`SimplSharpString` marshaling. Use `RegisterEvent(g_Module, EventName, Handler)` only when consuming C# `event EventHandler<T>` members whose handler accepts `(ClassName sender, EventArgs args)` — verify both signatures match exactly or `SPlusCC` rejects the binding. Hook delegates/events in `.usp` `Function Main()` **after** `WaitForInitializationComplete()`:
  ```c
  Callback Function HandleStatus(INTEGER isReady, STRING message)
  {
      Is_Ready_Fb = isReady;
      Status_Fb$ = message;
  }

  Function Main()
  {
      WaitForInitializationComplete();
      RegisterDelegate(g_Module, OnStatus, HandleStatus);
      g_Module.Initialize(Device_ID);
  }
  ```
- Log a warning if a duplicate `RegisterDelegate` replaces an existing handler.
- Remember SIMPL+ passes 16-bit unsigned integers (`ushort`, `0..65535`); convert signed/percentage/tenths scaling explicitly at the boundary and document units in `#HELP_BEGIN`.

## Singleton / Registration Ordering (`BindAsInstance` Pattern)
SIMPL Windows does **not** guarantee `Bridge.Main()` runs before device module `Main()` functions:
- If device modules call `Orchestrator.Instance.Register(this)` before the Bridge runs `BindAsInstance()`, queue those devices in a `_pendingDevices` list on the temporary instance.
- Inside `ImportDevices(source)`, transfer **both** `_devices` and `_pendingDevices` (never hold nested locks across two instances).
- When `Bridge.Initialize()` finishes starting, flush `_pendingDevices` and fire per-device `OnInitialized(1)` callbacks.
- Enforce globally unique `Device_ID`s per Bridge (first-wins; reject duplicates with an explicit error log).
- Gate outbound state updates on registration acceptance so unregistered modules never emit traffic.

## Thread Safety & Timing
- Use `Crestron.SimplSharp.CTimer` directly for sub-second timing (reusing the instance via `Reset(dueMs)` / `Stop()`); use coarser schedulers (`>= 250 ms`) only for polling/watchdogs/reconnects.
- **Never** acquire domain locks inside native `CTimer` callbacks or call `Stop()`/`Reset()`/`Dispose()` while holding domain locks. Dispatch native ticks to `ThreadPool.QueueUserWorkItem` with a generation/token check to reject stale ticks.
- Avoid blocking sleeps or unbounded retry loops in SIMPL+ events or callbacks; never hold locks across socket/HTTP I/O.
- Keep cryptographic checks (`HMACSHA256` with constant-time comparison, minimum key length checks) inside the managed SIMPL# layer, never as bypassable flags in `.usp`.
- On 3-Series, `CrestronEnvironment.TickCount` is a signed 32-bit int that wraps negative after ~24.85 days; wrap it with a monotonic 64-bit accumulator if computing uptimes or deadlines.

## Desktop Unit Tests Without Masking CF 3.5 Bugs
When building `.NET` host test harnesses with SDK stubs:
- Match exact Crestron signatures and **interfaces** — specifically, stub `Crestron.SimplSharp.Cryptography.HMACSHA256` as a sealed class with **no `IDisposable`** (do **not** inherit from `System.Security.Cryptography.HMACSHA256`, or desktop tests will pass while CF 3.5 fails with `CS1674`).
- Test replay/sequence validation, `BindAsInstance()` preserving `_pendingDevices`, duplicate `Device_ID` rejection, buffer fragmentation, and stale-timer generation rejection.
- Keep a clean CF 3.5 compile (`scripts/build_simplsharp_clz.py`) + dual-target `.usp` compile (`scripts/build_simplplus.py`) in CI/review; never treat a desktop harness pass as CF 3.5 or hardware acceptance.

## Toolchain Reproducibility
- Pin MSBuild, CF 3.5 `csc.exe`, x86 `csc.exe`, `SPlusCC.exe`, Crestron SDK DLLs, and `Signer.cs` hashes in a lockfile for production builds.
- Never silently regenerate a toolchain lockfile on Python/OS upgrades; update intentionally and record the new artifact SHA-256.
