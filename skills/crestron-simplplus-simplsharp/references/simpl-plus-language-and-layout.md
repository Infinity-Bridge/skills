# SIMPL+ Language, Symbol Layout & Compilation Rules

SIMPL+ (`.usp`) compiles to a Crestron logic symbol (`.ush`). SIMPL Windows still owns hardware definitions, signal routing, and program hosting.

## Module Structure & Header Rules
- Keep canonical `.usp` sources **Windows CRLF (`\r\n`)** with **ASCII-only** headers and `#HELP_BEGIN/#HELP_END` blocks.
- Keep filename, `#SYMBOL_NAME`, and `Version History` synchronized (e.g. `Vendor.Product_Device_v1.0.usp` / `"Vendor Product Device v1.0"`).
- Use one uniform `#CATEGORY "46" "Your Folder Name"` across modules in the same suite.
- Recommended compiler directives at top:
  - `#DEFAULT_VOLATILE` (or `#DEFAULT_NONVOLATILE` only when persistence is explicitly validated on startup)
  - `#ENABLE_STACK_CHECKING`
  - `#ENABLE_TRACE`
  - `#USER_SIMPLSHARP_LIBRARY "Vendor.LibraryName"` (library assembly name, without `.clz`)
- In `#HELP_BEGIN/#HELP_END`: describe what the module does, list `INPUTS:` / `OUTPUTS:` / `PARAMETERS:` with units and defaults, and document any program-wide singleton constraints (e.g. one Bridge per program) or immutable IDs.

## Parameter Properties (`#BEGIN_PARAMETER_PROPERTIES`)
- **Critical compiler rule:** declare `propBounds` (or `propList`) **before** `propDefaultValue`; reversing them triggers `SPlusCC` `Error 1325`.
- Duration parameters: use `propValidUnits = unitTime;` + `propDefaultUnit = unitTime;` with seconds literal (`propDefaultValue = 0.01s;` renders as `1t` in SIMPL Windows, matching `Delay()` units).
- For numeric parameters, document scaling at the pin (`0..65535`, `0..100`, tenths of a degree, etc.).

## Symbol Layout in SIMPL Windows: `_SKIP_` Padding
SIMPL Windows stacks inputs, outputs, and parameters from the top edge. Unpadded parameters collide with input cue labels row by row.
1. Place one visual cue group per declaration line; end every group except the last with `_SKIP_`.
2. Pad the parameter list with **`max(inputs, outputs) + 1` leading `_SKIP_` entries**, counting scalar cues, `_SKIP_` rows, and expanded array slots (e.g. `Out[10, 10]` = 11 rows).
3. Keep one `_SKIP_` between parameter groups.
4. `_SKIP_` is reserved, case-insensitive, compiles to an unnamed `[~UNUSED~]` row, has no defaults block in `.ush`, and must never be referenced in code.
5. Adding or removing a `_SKIP_` renumbers every subsequent pin — regenerate `.ush` and re-check `.smw` wiring.

## Lifecycle & Multitasking Semantics
- Always call `WaitForInitializationComplete()` in `Function Main()` before `RegisterDelegate()`, instantiating/initializing SIMPL# objects, or sending outbound signals.
- Never place unbounded loops in `Function Main()`.
- Events (`PUSH`, `RELEASE`, `CHANGE`) are OS-triggered and can multitask; treat globals as shared state and keep callbacks short and re-entrant-safe.
- `PUSH` = rising edge, `RELEASE` = falling edge, `CHANGE` = digital/analog/string/buffer change.
- User functions must be defined before their first call and return at most one scalar.

## Types, Arrays, Strings, Buffers & Timing
- **Digital:** `0` / `1`. **Analog:** unsigned 16-bit `0..65535`.
- **Arrays:** inclusive and zero-based (`INTEGER a[15]` has indices `0..15`). `STRING cmds[8][50]` is 9 elements of 50 bytes each.
- **Strings / Buffers:** `STRING_INPUT` and `BUFFER_INPUT` require bounded capacities (`STRING_OUTPUT` has no size). In `BUFFER_INPUT` handlers, drain with `getc()` in a loop, preserve partial frames, and handle multiple complete frames arriving in one wave. Use `MakeString`, `itoa`, `chr`, `byte`, `len`, `Find`, `Mid` (do not assume C/C++ formatting).
- **Timing:** `Delay()`, `Pulse()`, and `Wait()` operate in **hundredths of a second** (`Pulse(10, out)` = 100 ms, **not** 10 ms). All yield a task switch; cancel/retime named waits when newer commands supersede older sequences.
- **`NONVOLATILE`:** validate restored values before using them; apply safe defaults when empty or out of range.
- **SIMPL+ libraries (`.usl`):** `#USER_LIBRARY` / `#CRESTRON_LIBRARY` / `#INCLUDEPATH` hold functions and constants only — no `Main()`, I/O, events, or global variables.

## Dual-Target Compilation (`SPlusCC.exe`)
Use `scripts/build_simplplus.py` or run directly:
```powershell
& 'C:\Program Files (x86)\Crestron\Simpl\SPlusCC.exe' \rebuild '<abs>.usp' \target series3 series4
```
- **Quirk:** `SPlusCC.exe` often returns exit code `116` even after printing clean `Total Error(s): 0` and `Total Warning(s): 0` summaries for both 3-Series and 4-Series and writing the `.ush`. Accept `116` **only** when both summaries pass and the `.ush` exists.
- Never hand-edit generated `.ush` files.
