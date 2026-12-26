# SIMPL+ ↔ SIMPL# Interop & Concurrency Rules

For CF 3.5 TCP/UDP/HTTP networking examples and `SimplSharpNewtonsoft.dll` JSON parsing, see [cf35-networking-and-json.md](cf35-networking-and-json.md).

## `.clz` Placement & Library Resolution
- `#USER_SIMPLSHARP_LIBRARY "Vendor.LibraryName"` takes the **assembly name without `.clz`** (or DLL extension).
- Place the matching `.clz` either **next to the `.usp`/`.smw` project files** (recommended for reproducible Git builds, matching `ReloadTheLibrariesWithOptions(0, 1, <projectDir>)`) or in `C:\Users\Public\Documents\Crestron\SIMPL\Usrsplus`. Keep `.clz` versions in sync — stale duplicates in `Usrsplus` shadow project-local builds during `SPlusCC` or SIMPL Windows refreshes.
- Use `#INCLUDEPATH` / `#USER_LIBRARY` only for `.usl` SIMPL+ function/constant libraries, never for `.clz` binaries.

## Public Boundary Rules
Keep the `.usp` ↔ `.clz` contract narrow, scalar, and deterministic:
- **Allowed public types:** `ushort` (`INTEGER`), `short` (`SIGNED_INTEGER`), `uint` (`LONG_INTEGER`), `int` (`SIGNED_LONG_INTEGER`), `string`, `SimplSharpString`, parameterless constructors, and delegates whose arguments are scalars or `SimplSharpString`. Always guard `SimplSharpString` against `null` before calling `.ToString()`.
- **Forbidden across the boundary:** generic types, nullable types (`int?`), collections (`List<T>`, `Dictionary<K,V>`), complex managed DTOs, async `Task`, or `out`/`ref` managed objects.
- **Array caveats:** avoid jagged/multi-dimensional or dynamically resized managed arrays across the boundary; prefer indexed scalar calls or flat delimited strings.
- **`RegisterDelegate` vs `RegisterEvent`:** prefer explicit C# `delegate` properties with `RegisterDelegate(g_Module, OnStatus, HandleStatus)` and `Callback Function`. Use `RegisterEvent(g_Module, EventName, Handler)` only for `event EventHandler<T>` members matching `(ClassName sender, EventArgs args)`. Hook in `Function Main()` **after** `WaitForInitializationComplete()`:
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
- Remember SIMPL+ passes 16-bit unsigned integers (`ushort`, `0..65535`); document scaling/units in `#HELP_BEGIN`.

## Singleton / Registration Ordering (`BindAsInstance` Pattern)
SIMPL Windows does **not** guarantee `Bridge.Main()` runs before device module `Main()` functions:
- If device modules call `Orchestrator.Instance.Register(this)` before the Bridge runs `BindAsInstance()`, queue those devices in `_pendingDevices` on the temporary instance.
- Inside `ImportDevices(source)`, transfer **both** `_devices` and `_pendingDevices` (never hold nested locks across two instances).
- When `Bridge.Initialize()` finishes starting, flush `_pendingDevices` and fire per-device `OnInitialized(1)` callbacks.
- Enforce globally unique `Device_ID`s per Bridge (first-wins; reject duplicates with an explicit error log).

## Thread Safety, `CCriticalSection`, `CTimer` & Monotonic Time
- Use `Crestron.SimplSharp.CTimer` directly for sub-second timing (reusing the instance via `Reset(dueMs)` / `Stop()`); use coarser schedulers (`>= 250 ms`) for polling/watchdogs/reconnects.
- **Never** acquire domain locks inside native `CTimer` callbacks or call `Stop()`/`Reset()`/`Dispose()` while holding domain locks. Dispatch native ticks with `CrestronInvoke.BeginInvoke` (`CrestronThreadPool` is internal on CF 3.5; raw `ThreadPool` may be rejected by 3-Series sandboxes) using a generation counter to reject stale ticks.
- Avoid blocking sleeps or unbounded retry loops in SIMPL+ events; never hold locks across socket/HTTP I/O.
- Keep cryptographic checks (`HMACSHA256` with constant-time comparison) inside the managed SIMPL# layer, never as bypassable flags in `.usp`.
- On 3-Series, `CrestronEnvironment.TickCount` wraps negative after ~24.85 days; wrap it with a monotonic 64-bit accumulator.

### Ready-to-Use `CCriticalSection` + `CTimer` (C# 3.0 / CF 3.5)
```csharp
using System;
using Crestron.SimplSharp;

public sealed class SafeDebouncer : IDisposable
{
    private readonly CCriticalSection _gate = new CCriticalSection();
    private CTimer _timer;
    private int _generation;
    private bool _disposed;
    private long _lastTickMs;
    private long _monotonicMs;

    public void Schedule(long delayMs)
    {
        CTimer timerToReset = null;
        int gen;
        _gate.Enter();
        try
        {
            if (_disposed) return;
            gen = ++_generation;
            if (_timer == null) _timer = new CTimer(OnTimerTick, gen, delayMs);
            else timerToReset = _timer;
        }
        finally { _gate.Leave(); }
        if (timerToReset != null) timerToReset.Reset(delayMs); // outside lock
    }

    private void OnTimerTick(object state)
    {
        int tickGen = (int)state;
        CrestronInvoke.BeginInvoke(delegate(object unused)
        {
            _gate.Enter();
            try
            {
                if (_disposed || tickGen != _generation) return;
                // state work here; release _gate before any I/O
            }
            finally { _gate.Leave(); }
        }, null);
    }

    public long MonotonicNowMs()
    {
        int raw = CrestronEnvironment.TickCount;
        _gate.Enter();
        try
        {
            uint cur = unchecked((uint)raw), prev = unchecked((uint)_lastTickMs);
            _monotonicMs += unchecked(cur - prev);
            _lastTickMs = cur;
            return _monotonicMs;
        }
        finally { _gate.Leave(); }
    }

    public void Dispose()
    {
        CTimer old;
        _gate.Enter();
        try
        {
            if (_disposed) return;
            _disposed = true; _generation++;
            old = _timer; _timer = null;
        }
        finally { _gate.Leave(); }
        if (old != null) { old.Stop(); old.Dispose(); }
        _gate.Dispose();
    }
}
```
> Use `TryEnter()` when dropping overlapping work is preferred over blocking; always pair `Enter()` with `Leave()` in `try/finally`.

## Frequent `csc.exe` 3.5 / CF 3.5 / `Signer.exe` Errors & Fixes
| Error | Root Cause | Exact Fix |
|---|---|---|
| `error CS1674` on `HMACSHA256` | `Crestron.SimplSharp.Cryptography.HMACSHA256` is not `IDisposable` | Remove `using (...)` and make desktop test stubs non-`IDisposable`. |
| `error CS0246`: `AssemblyFileVersion` | CF 3.5 lacks `AssemblyFileVersionAttribute` | Omit `[assembly: AssemblyFileVersion(...)]`; keep `AssemblyVersion`. |
| `error CS0246` / `CS0234` on `TCPClient` | Wrong namespace or missing reference | Use `Crestron.SimplSharp.CrestronSockets` and `SimplSharpNewtonsoft.dll` for JSON. |
| `error CS0518` / `CS0433` (`mscorlib`) | Desktop `mscorlib` leaked into CF 3.5 compile | Set `<NoStdLib>true</NoStdLib>`, `<TargetCompactFramework>true</TargetCompactFramework>`, and `WindowsCE` paths. |
| `error CS1056` / `CS1002` (`$""`, `?.`, `=>`, `async`) | Modern C# syntax passed to `v3.5\csc.exe` | Write strict **C# 3.0** (`string.Format`, explicit `null` checks, `delegate`). |
| `error CS0012` | Missing Crestron SDK assembly reference | Add `SimplSharpHelperInterface.dll`, `SimplSharpCustomAttributesInterface.dll`, `SimplSharpCryptographyInterface.dll`, or `SimplSharpNewtonsoft.dll`. |
| `VerifyAssembly returned false` | Compiled with Roslyn or signed with `SignAssembly` | Build with `Framework\v3.5\csc.exe`, patch with x86 `Signer.cs` (`Mono.Cecil`), sign via `SIMPLSharpService.VerifyAssembly`. |

## Desktop Unit Tests & Toolchain Reproducibility
- Match exact Crestron signatures and **interfaces** in desktop stubs — stub `Crestron.SimplSharp.Cryptography.HMACSHA256` as a sealed class with **no `IDisposable`**.
- Verify replay/sequence validation, `BindAsInstance()` preserving `_pendingDevices`, duplicate `Device_ID` rejection, buffer fragmentation, and stale-timer generation rejection.
- Pin MSBuild, CF 3.5 `csc.exe`, x86 `csc.exe`, `SPlusCC.exe`, Crestron SDK DLLs, and `Signer.cs` hashes in a lockfile; update intentionally and record the new artifact SHA-256.
