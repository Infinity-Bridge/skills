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

## Symbol Layout in SIMPL Windows: `_SKIP_` Padding (Visual Alignment)
SIMPL Windows draws inputs (left), outputs (right), and parameters (center/bottom of symbol face) stacked from row 1 downward. Without leading `_SKIP_` entries in the parameter list, **parameters sit directly on top of input/output cue rows and cover or shift them**.

### Row-Counting Rules
1. Put one visual cue group per declaration line and terminate every group (except the last) with `_SKIP_`.
2. Count **every visible row** on each side: scalar cues + `_SKIP_` blank rows + expanded array slots (e.g., `Out[10, 10]` or `Level[10]` with 1-based display occupies **10** rows for `[10]` or **`11` rows** if index `0` is expanded — check the generated `.ush` `MinVariable*`/`MaxVariable*` to be exact!).
3. Pad the **parameter list** with **`max(totalInputRows, totalOutputRows) + 1`** leading `_SKIP_` entries so the first parameter begins cleanly below the tallest cue column with one blank separator row.
4. Put one `_SKIP_` between distinct parameter groups (e.g., identity vs timing/tuning).
5. `_SKIP_` is reserved, case-insensitive, compiles to an unnamed `[~UNUSED~]` row, takes no `#BEGIN_PARAMETER_PROPERTIES` entry, and must never be referenced in code.
6. Adding/removing any `_SKIP_` renumbers every subsequent pin — always recompile `.ush` and re-verify `.smw` wiring.

### Ready-to-Use `_SKIP_` Layout Example (Verified Row Alignment)
```text
Row  Left (Inputs)           Right (Outputs)         Parameters (padded!)
---  ---------------------   ---------------------   -----------------------
 1   Enable      [Dig]       Online_Fb   [Dig]       _SKIP_ (1)
 2   _SKIP_                  _SKIP_                  _SKIP_ (2)
 3   Set_Level   [Ana]       Level_Fb    [Ana]       _SKIP_ (3)
 4   _SKIP_                  _SKIP_                  _SKIP_ (4)
 5   Cmd$        [Ser]       Status_Fb$  [Ser]       _SKIP_ (5)
 6   (empty)                 (empty)                 _SKIP_ (6 = max(5,5)+1)
 7                                                   Device_ID   [Param]
 8                                                   _SKIP_
 9                                                   Poll_Ms     [Param]
```
```c
DIGITAL_INPUT  Enable, _SKIP_;
ANALOG_INPUT   Set_Level, _SKIP_;
STRING_INPUT   Cmd$[128];              // 5 total input rows

DIGITAL_OUTPUT Online_Fb, _SKIP_;
ANALOG_OUTPUT  Level_Fb, _SKIP_;
STRING_OUTPUT  Status_Fb$;             // 5 total output rows

// max(5, 5) + 1 = 6 leading _SKIP_ entries -> clears both cue columns completely
STRING_PARAMETER  _SKIP_, _SKIP_, _SKIP_, _SKIP_, _SKIP_, _SKIP_, Device_ID[32], _SKIP_;
INTEGER_PARAMETER Poll_Ms;

#BEGIN_PARAMETER_PROPERTIES Device_ID
  propValidUnits = unitString;
  propDefaultUnit = unitString;
  propDefaultValue = "dev_1";
#END_PARAMETER_PROPERTIES

#BEGIN_PARAMETER_PROPERTIES Poll_Ms
  propValidUnits = unitDecimal;
  propDefaultUnit = unitDecimal;
  propBounds = 100d, 60000d;           // propBounds BEFORE propDefaultValue!
  propDefaultValue = 1000d;
#END_PARAMETER_PROPERTIES
```
> **Note:** `build_simplplus.py` reports active non-`_SKIP_` cue counts in `ushSummary`; inspect the generated `.ush` (`InputCue*`, `InputList2Cue*`, `ParamCue*`) when auditing exact row numbers (`ParamCue1` is always `[Reference Name]`).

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

## Ready-to-Use Pattern: `BUFFER_INPUT` + `THREADSAFE` + `Gather()`
Use `THREADSAFE CHANGE` on `BUFFER_INPUT` so only one parser thread drains the queue at a time (prevents interleaved frames on 3-Series/4-Series multitasking):

```c
#DEFINE_CONSTANT RX_BUF_SIZE 4096
#DEFINE_CONSTANT MSG_MAX_LEN 512
#DEFINE_CONSTANT DELIM       "\x0D\x0A"

BUFFER_INPUT  Rx$[RX_BUF_SIZE];
STRING_OUTPUT Last_Line$;

THREADSAFE CHANGE Rx$
{
    STRING frame[MSG_MAX_LEN];
    WHILE (1)
    {
        frame = Gather(DELIM, Rx$); // blocks inside this single THREADSAFE worker until DELIM arrives
        IF (Len(frame) > Len(DELIM))
        {
            frame = Left(frame, Len(frame) - Len(DELIM));
            Last_Line$ = frame;
        }
    }
}
```
- **Drain-without-blocking alternative (binary / length-prefixed / timeout-safe):** use `WHILE (Find(DELIM, Rx$) > 0) { frame = Remove(DELIM, Rx$); ... }` inside `THREADSAFE CHANGE` or drain byte-by-byte with `getc(Rx$)` into a bounded accumulator — avoid blocking forever if you need to inspect partial frames or handle disconnect cleanup.
- **Overflow guard:** size `RX_BUF_SIZE` at least 2–4x the largest burst. On protocol resync/disconnect, call `ClearBuffer(Rx$)` only after stopping outbound requests.
- **Never** combine `THREADSAFE` with an unguarded secondary `CHANGE Rx$` or `PUSH` handler mutating the same accumulator global without a semaphore (`g_Lock`).
- **4-Series / 3-Series note:** `Gather()` inside `THREADSAFE CHANGE` with `WHILE (1)` is the canonical single-consumer loop (never spawn a new `Gather()` per byte on an unguarded `CHANGE`, which exhausts the thread pool). Always test fragmented arrivals, multi-frame bursts, and oversized lines missing `DELIM`.

## Frequent `SPlusCC.exe` Errors & Fixes
| Error / Symptom | Root Cause | Exact Fix |
|---|---|---|
| Exit code `116` (no errors) | Known dual-target `SPlusCC.exe` quirk | Accept **only** if both `3-Series Output:` and `4-Series Output:` print `Total Error(s): 0`, `Total Warning(s): 0`, and `.ush` exists (`build_simplplus.py` checks all 3). |
| `Error 1325`: `propBounds must be declared before using propDefaultValue` | Wrong property order in `#BEGIN_PARAMETER_PROPERTIES` | Move `propBounds` (or `propList`) **above** `propDefaultValue`. |
| Banner / `#HELP_BEGIN` parse errors or garbled help text | LF-only endings or non-ASCII chars (`—`, accented letters) | Normalize `.usp` to CRLF (`\r\n`) and keep comments/headers strictly ASCII. |
| Missing/unknown symbol or class from `#USER_SIMPLSHARP_LIBRARY` | `.clz` absent next to `.usp`, name mismatch, or stale duplicate in `Usrsplus` | Match `#USER_SIMPLSHARP_LIBRARY "<AssemblyName>"` (no `.clz`), copy latest `.clz` beside `.usp`, and remove stale copies from `C:\Users\Public\Documents\Crestron\SIMPL\Usrsplus`. |
| `RegisterDelegate` / `RegisterEvent` binding error | C# signature does not match `Callback Function` / `EventHandler` | Match exact primitive types (`ushort`=`INTEGER`, `short`=`SIGNED_INTEGER`, `uint`=`LONG_INTEGER`, `int`=`SIGNED_LONG_INTEGER`, `SimplSharpString`=`STRING`); use `RegisterEvent` only for `event EventHandler<T>`. |
| `STRING_INPUT` / `BUFFER_INPUT` missing size error | Declared without `[N]` capacity | Always declare `STRING_INPUT s$[128];` and `BUFFER_INPUT b$[4096];` (`STRING_OUTPUT` takes no size). |
| Unexpected array bounds / runtime index error | Treating arrays as exclusive/1-based | Remember arrays are inclusive zero-based (`INTEGER a[15]` = `0..15`; `STRING s[8][50]` = 9×50 bytes). |
| Runtime `NullReferenceException` / callback lost at boot | Calling SIMPL# or `RegisterDelegate` before init finishes | Call `WaitForInitializationComplete()` first inside `Function Main()` before touching SIMPL# objects or firing outputs. |
| Timing 10× too short/long | Assuming milliseconds in `Delay()` / `Pulse()` / `Wait()` | Units are **hundredths of a second** (`10` = 100 ms; `100` = 1 s). |
| Stale/corrupted `NONVOLATILE` values after reload | Module updated without validating restored state | Default to `#DEFAULT_VOLATILE`; if using `NONVOLATILE`, check bounds/magic sentinel on startup before applying. |
| Wrong `.smw` wiring after editing `.usp` cues | Added/removed cue or `_SKIP_` changed pin indices | Regenerate `.ush`, reload project libraries (`ReloadTheLibrariesWithOptions`), and re-verify `n1I`/`n2I`/`n1O`/`mI`/`mO`/`tO`/`mP` in `.smw`. |

## Dual-Target Compilation (`SPlusCC.exe`)
Use `scripts/build_simplplus.py` or run directly:
```powershell
& 'C:\Program Files (x86)\Crestron\Simpl\SPlusCC.exe' \rebuild '<abs>.usp' \target series3 series4
```
- **Quirk:** `SPlusCC.exe` often returns exit code `116` even after printing clean `Total Error(s): 0` and `Total Warning(s): 0` summaries for both 3-Series and 4-Series and writing the `.ush`. Accept `116` **only** when both summaries pass and the `.ush` exists.
- Never hand-edit generated `.ush` files.
