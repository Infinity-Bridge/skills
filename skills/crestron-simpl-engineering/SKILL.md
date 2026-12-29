---
name: crestron-simpl-engineering
version: 1.6.0
license: MIT
compatibility: "Local .smw/.usp/.umc workflows are standalone (Windows + Crestron SIMPL Windows / SPlusCC / CmSmplLt + Python 3.10+ stdlib). Live SIMPLAccess ops optionally use InfinityBridge MCP (?profile=simpl)."
description: "Edit, validate, compile, and triage Crestron SIMPL Windows programs (.smw, .lpz, .umc/.cmc) via CmSmplLt, import/sync CH5 Contract Extenders (.chd) from Crestron Construct, and operate live SIMPLAccess processors (signals, debugger, IPT -P:<slot>, PROGLOAD) via MCP ?profile=simpl. For greenfield SIMPL+ (.usp) or SIMPL# (.clz) creation/signing, use `crestron-simplplus-simplsharp`."
---

# Crestron SIMPL Engineering

> **Standalone local engineering:** Inspecting, editing, validating, compiling (`.smw`, `.usp`, `.umc`/`.cmc`), and inspecting `.lpz` artifacts work **100% locally without InfinityBridge**. InfinityBridge MCP (`?profile=simpl`) is only required for live remote `SIMPLAccess` signals, debugger watch, uploads, and `PROGLOAD`.

Use this skill for end-to-end SIMPL Windows engineering on Windows alongside the InfinityBridge Cloud MCP (`https://infinity.homecontrol.cl/mcp?profile=simpl`). For general fleet/project operations use `infinitybridge-field-ops`; for Crestron Home OS `4.12+`, CWS v2, and WebDriver `:4490` use `crestron-home-engineering`; for standalone SIMPL+ (`.usp`/`.ush`) & SIMPL# (`.sln`/`.csproj`/`.clz`) authoring and custom 3-Series build/signing scripts use `crestron-simplplus-simplsharp`; for Ubiquiti UniFi VLANs, Control Subnet vs Control VLAN, CIP/SCIP/WSS firewall ports, DM NAX/NVX AVoIP, and Lutron LEAP/LIP networking use `networking` (all distributed in `Infinity-Bridge/skills`).

## Safety & Hardware Guardrails

1. **Resolve credentials from env/DPAPI only**: `INFINITY_API_KEY` or `%USERPROFILE%\.infinitybridge\agent-api-key.dpapi` (PowerShell `ConvertTo-SecureString` hex). Never print, log, or commit secrets.
2. **Processor boundaries**:
   - Confirm exact target processor UUID, model, project, and active program slots before any write.
   - Pin read-only/blocked targets via `INFINITY_READONLY_PIDS` / `INFINITY_FORBIDDEN_PIDS` when using `scripts/mcp_simpl_lab.py`.
   - AI writes and `ib_console_write` (`PROGRESET`, `PROGLOAD`, `REBOOT`) require an effectively writable project. Cloud (`PATCH /api/projects/{id}`) blocks `ibk_` AI clients from modifying `ai_read_only` in **either** direction (`403 project_ai_read_only`); ask an interactive human `owner`/`admin` to unlock via the **Standalone AI Access Popup** (removed from Project Settings) in Cloud UI or Proxy GPUI `v0.2.25` (`1..1440` min, max `24h` sliding auto-relock). Safe read queries including `IPT -P:<slot>` and `ip_scan` work while read-only.
   - Use an isolated lab slot (e.g. `/program03`) for new `.lpz` experiments before touching production/main slots.
3. **No auto-retry on `202` / `PROGLOAD`**: `signal_write` returns `202` (`retrySafe: false`); `PROGLOAD -P:<slot>` disconnect means unknown outcome until verified. Always re-upload the sidecar `.zig` after `PROGLOAD`.
4. **Cross-slot IP-ID hygiene**: before assigning any Ethernet device IP-ID on a multi-slot processor, check `IPT -P:<slot>` on **all** slots (`Exclusive device` collision leaves `IPT` as `NOT REG`).
5. **Batch console triage, pooled SSH/SFTP & zero auth-retry (`retrySafe: false`)**:
   - **Always batch multiple console queries** in a single `ib_diagnostics(action="console", commands=["PROGCOMMENTS:<slot>", "APPSTAT -P:<slot>", "IPT -P:<slot> -T", "ERRLOG"])` call (`1..16` commands) over Cloud's **Persistent SSH Shell Pool (`90s` idle TTL, strict per-`(pid, targetId)` FIFO `maxConcurrent = 1`)** — protects 3-Series (`RMC3`/`CP3`) sockets and 4-Series `sshd` from parallel/iterative connection storms.
   - **Pooled SFTP reuse (`120s` idle TTL, `maxConcurrent = 1`)**: `.lpz`/`.cpz`/`.zig` transfers (`ib_files_read`/`ib_files_write`/`program_upload`/`symbols`) reuse warm SFTP sessions rather than churning SSH handshakes.
   - **Immediate STOP on auth/lockout errors**: on `401 authentication_failed`, `409 credential_auth_locked`, `429 target_auth_cooldown`, `409 ssh_password_expired`, or target HTTP `401`/`403`, **STOP immediately** (no retry loops, no `CTP -> SSH` double attempt on invalid password, never cycle `credentialMode` or guess `credentialId`). Escalate to the human operator to update/verify credentials in Cloud Device Credentials Vault.
6. **Never claim hardware acceptance from a green compile**: local build + validation proves artifact integrity only.

## End-to-End Workflow

1. **Inspect & design**:
   - Check local Crestron paths and compiler versions in [references/local-toolchain.md](references/local-toolchain.md).
   - Inspect existing `.smw` programs with `python scripts/smw_tool.py inspect <file.smw>`.
2. **Author modules & libraries**:
   - SIMPL+ (`.usp` -> `.ush`) & SIMPL# (`.clz`, CF 3.5 / `net472` + Crestron signing): see [references/simpl-plus-and-sharp.md](references/simpl-plus-and-sharp.md).
   - Never hand-edit generated `.ush` files; compile once with `SPlusCC.exe \rebuild <abs.usp> \target series3 series4`.
   - User symbol macros (`.umc`/`.cmc`) and `UserMacro`/`UsrSplus`/`UserDB`: see [references/symbol-libraries-umc-cmc.md](references/symbol-libraries-umc-cmc.md).
3. **Edit `.smw` deterministically**:
   - Follow [references/smw-format-and-editing.md](references/smw-format-and-editing.md).
   - Always edit a working copy, validate `ObjTp` handle uniqueness and folder/pin counts via `scripts/smw_tool.py validate <file.smw>`, or mutate via `CmSmplLt.SmpWinLt` COM x86 STA when adding Crestron DB symbols/devices.
4. **Import & sync CH5 Contract Extenders (`.chd`), Device Extenders, or numeric joins**:
   - Follow [references/signal-naming-convention.md](references/signal-naming-convention.md) for all signal prefixes/suffixes (`TP1_`, `_press`, `_fb`, `_os`, `_lvl_set`, `_txt_fb`, etc.).
   - For **all 4 extender families** across any Crestron equipment (`IsDvcExt=True` Device Extenders via `Helpers6`, `.chd` CH5, `.sgd`/`.ced` Smart Graphics, `.dsj` DSP), use `scripts/extender_tool.py` (`catalog`, `inspect-smw`, `add-device-extender`, `diff-chd`, `snapshot-chd`, `verify-sync`) and [references/all-device-extenders.md](references/all-device-extenders.md).
   - For new Construct / CH5 projects, follow the zero-loss `.chd` import/sync protocol in [references/ch5-contract-extenders.md](references/ch5-contract-extenders.md) (`diff-chd` → `snapshot-chd` → SIMPL Windows `ALT + U` native `Cmiol32.dll` sync → `verify-sync` → `compile_simpl.py smw`). Existing/legacy numeric-join projects (`1..16000`) and hybrid migrations remain fully supported.
5. **Compile, triage logs & validate artifact**:
   - Run `python scripts/compile_simpl.py usp <file.usp>`, `smw <file.smw>`, and `inspect-lpz <file.lpz>`.
   - On any warning/error, follow the closed compile -> log -> fix loop in [references/compile-error-triage.md](references/compile-error-triage.md).
   - Inspect `.dip`, `.smft`, `.zig`, and `boot.bt` (`DeviceDBVersion`, embedded `.sig`, and `SourceArchive`) before any upload.
6. **Deploy, debug & verify live**:
   - Follow [references/simplaccess-runtime-ops.md](references/simplaccess-runtime-ops.md).
   - Use `scripts/mcp_simpl_lab.py` or direct `/mcp?profile=simpl` (`13` tools; `6` with `&readonly=1`) calls: `ib_simpl_read` (`signals`, `programs`, `symbols`, `debugger_watch`, `targets`, `target_snapshot`, `simpl_snapshot`, `simpl_captures`, `programs_proof`, `program_backups`, `project_storage`), `ib_simpl_write` (`signal_write`, `debugger_set_signal`, `program_upload`), `ib_remote_read` (`discover_crestron`, `ip_scan` RFC1918 `/24` max `254` hosts & `1..8` ports with 3-Series concurrency `4` / 4-Series `8` via `capabilities.ipScan` on `SIMPLAccess 0.8.0.0+`, `targets`, `http_get` with TOFU `tlsPinSha256`, `tcp_probe`; Resource `infinitybridge://processor/{pid}/targets`; interactive UI counterparts in Cloud `ProcessorRemoteIpScanPanel` + 1-click Target Registration and Proxy GPUI `v0.2.25` `RemotePage` + Private LAN Browser quick open), `ib_remote_write` (`targets_put`, `http_request`, `tcp_exchange`), `ib_files_read`/`ib_files_write` & `ib_diagnostics`/`ib_console_write` (supporting subordinate `targetId` + `credentialMode: primary | org-chdevice | saved` + `credentialId` UUID server-side), or guided MCP prompts `triage_simpl_slot` and `diagnose_network_and_ipt`.
   - Verify loaded headers with `PROGCOMMENTS:<slot>`, IP table state with `IPT -P:<slot>`, and always send `DBGSIGNAL:<slot> RESET`, `TIME OFF`, `ALL OFF` teardown.

## References & Scripts

- [references/local-toolchain.md](references/local-toolchain.md) — Windows paths, DB versions, `SPlusCC.exe`, `MSBuild`, `CmSmplLt.SmpWinLt`.
- [references/signal-naming-convention.md](references/signal-naming-convention.md) — canonical signal nomenclature (`TP1_`, `Rm1_`, `Sys_`, `_press`, `_fb`, `_lvl`, `_idx`, `_txt`, `_os`, `_il`, `_tog`, `_sr`, `_buf`, `_dly`, `_eq`, `_init`, `_not`, `_db`, `_ramp`, `_busy`, `_err`) for SIMPL and panel-agnostic contracts.
- [references/all-device-extenders.md](references/all-device-extenders.md) — all 4 SIMPL extender families, `symlib2.tio`/`iodev.tio` `Helpers6` catalog across equipment types, and deterministic Device Extender `.smw` insertion rules.
- [references/ch5-contract-extenders.md](references/ch5-contract-extenders.md) — `Cmiol32.dll` vs `CmSmplLt.dll` architecture, zero-loss `.chd` import/sync protocol (`ALT + U`), `.chd2` / `ObjTp=VTP` / `ObjTp=CHD` anatomy, numeric-join legacy/hybrid compatibility, multi-panel isolation, and reserved joins (`18494`/`18495`) vs Device Extenders.
- [references/compile-error-triage.md](references/compile-error-triage.md) — closed compile -> log -> fix loop for `SPlusCC`, `CmSmplLt`, `MSBuild`/`Signer`, and `.lpz`/`boot.bt` failures.
- [references/smw-format-and-editing.md](references/smw-format-and-editing.md) — `ObjTp` blocks, `Sm`/`Sg`/`Cm` rules, XPanel IP-IDs, `//__serial_reserved__`.
- [references/simpl-plus-and-sharp.md](references/simpl-plus-and-sharp.md) — `.usp`/`.ush` `_SKIP_` rules, dual-target `SPlusCC`, CF 3.5 `HMACSHA256` & `.clz` packaging.
- [references/symbol-libraries-umc-cmc.md](references/symbol-libraries-umc-cmc.md) — `.umc`/`.cmc` user modules, `smpwin.ini` folders, `CmSmplLt` module APIs.
- [references/simplaccess-runtime-ops.md](references/simplaccess-runtime-ops.md) — MCP `?profile=simpl` contracts, WSS frame order, `PROGLOAD` & slot safety.
- [references/console-commands-3series.md](references/console-commands-3series.md) — Complete 3-Series console reference: all 219 live CP3N `HELP ALL` commands, `HIDHELP`/hidden power-user commands, Crestron Toolbox (`CMVPTLib32.dll`/`Devices.rzinis`) templates, and verified myth-busters.
- [references/console-commands-4series.md](references/console-commands-4series.md) — Complete 4-Series Linux OS console reference: 183 live OS commands, `HELP BACNET` (25) + `HELP CRESTIMERENG` (3), 43 live-verified hidden OS commands (`HIDHELP` alias gotcha), Linux/Control Subnet/XiO commands, SSH `*` globbing gotcha, and 3-Series vs 4-Series diff matrix.
- [scripts/smw_tool.py](scripts/smw_tool.py) — inspect, validate, add signals/SIMPL+ modules in `.smw`.
- [scripts/extender_tool.py](scripts/extender_tool.py) — `catalog` (`symlib2.tio` `Helpers6` across all devices), `inspect-smw` (all 4 extender families), `add-device-extender`, `diff-chd` (`CheckChdIntegrity`), `snapshot-chd`, and `verify-sync`.
- [scripts/compile_simpl.py](scripts/compile_simpl.py) — build/verify `.usp`/`.smw` and inspect `.lpz` `boot.bt`.
- [scripts/mcp_simpl_lab.py](scripts/mcp_simpl_lab.py) — safe MCP CLI runner (DPAPI auth, env target guards).
