---
name: infinitybridge-field-ops
description: Operate InfinityBridge Crestron Home and SIMPL processors safely via 17 consolidated MCP tools, Cloud proxy, SSH operational console, and local InfinityBridge Proxy GPUI. Covers fleet/project reads, diagnostics, WebDriver/Lutron/IR thermostats, protected SFTP/FileOps, SIMPLAccess signals/debugger/programs, PROGRESET/PROGLOAD/REBOOT, local driver deploy, and CWS v2 workflows.
version: 1.2.0
license: MIT
compatibility: "Requires InfinityBridge Cloud MCP (/mcp) + INFINITY_API_KEY; optional InfinityBridge Proxy GPUI for LAN-only discovery/sideload."
---

# InfinityBridge Field Ops

Use this skill when operating Crestron Home / SIMPL processors through the InfinityBridge MCP server (`/mcp`). For dedicated Crestron Home OS `4.12+` CWS v2 DTOs, confirmation gates, and commissioning recipes, fetch `crestron-home-engineering` (`/skills/crestron-home-engineering/manifest.json`). For local Windows SIMPL Windows engineering (`.smw`, compile-error triage, `.umc`/`.cmc`, `CmSmplLt`, and Python helpers), fetch `crestron-simpl-engineering` (`/skills/crestron-simpl-engineering/manifest.json`). For standalone SIMPL+ (`.usp`/`.ush`) & SIMPL# (`.sln`/`.csproj`/`.clz`) creation and custom 3-Series compilation/signing scripts, fetch `crestron-simplplus-simplsharp` (`/skills/crestron-simplplus-simplsharp/manifest.json`).

## Optional `/mcp` Endpoint Query Params (Multi-Processor Scoping)

Append query params to `https://infinity.homecontrol.cl/mcp` to narrow tool surface or pin a processor per client connection:

| Query Param | Values | Effect |
|---|---|---|
| `?profile=` | `all` (default) \| `home` \| `simpl` | Registers `all`=`17`, `home`=`15`, or `simpl`=`11` tools |
| `?readonly=` | `1`\|`true` (or `0`\|`false`/absent) | Exposes read-only tools only: `all`=`7`, `home`=`6`, `simpl`=`5` |
| `?pid=` | `<processorId>` (<=128 chars) | Sets URL default target `pid` |
| `?lock=` | `1`\|`true` (requires `pid`) | Locks connection to `?pid=`; rejects cross-`pid` calls & `ib_session_target` with `403 target_locked` |

**`pid` resolution precedence:** explicit `pid` arg -> `?pid=` -> `ib_session_target` -> `400 target_required`. Invalid query params return `400 invalid_query_param`.

## Safety Rules (Always Enforce)

1. **Resolve and confirm the target first**: call `ib_fleet_read(scope="session")` or `ib_fleet_read(scope="processors")` before any write. Never assume a processor ID (`pid`).
2. **Never confuse testing vs showroom/production**: confirm processor name, MAC, model, and project before mutating state.
3. **Never touch secrets**: `/reveal` endpoints and plaintext credentials are hard-denied. Never ask users to paste `ibk_` API keys or device passwords into chat or logs.
4. **Console & operational commands**: `ib_diagnostics(action="console")` allows read-only safe queries (`VER`, `UPTIME`, `PROGCOMMENTS:<slot>`, `APPSTAT -P:<slot>`, etc.) even on read-only projects, routing `SIMPLAccess` via SSH even when `connectionEpoch` is passed and falling back to SSH on `CTP authentication failed` or `409 processor_runtime_action_unavailable`. Bare `PROGLOAD` is excluded from safe read-only commands — use `ib_console_write` (or `program_upload(confirmLoad=true)`). `ib_console_write` enables `PROGRESET`, `PROGLOAD`, `REBOOT`, `ERRLOG CLEAR`, `CH API ...`, `CH LOGGER ...`, `COMPACT`, `NVRAMTEST`, `HOSTNAME`, `TIMEZONE` **only when `projects.ai_read_only = false`**. Factory wipes (`RESTORE`, `INITIALIZE`, `FORMAT`, `BETACLEANUP`, `DEL`, password/SSL commands) are permanently hard-denied.
5. **Strict optimistic concurrency**: `ib_webdriver_mutate` always sends `X-IB-Strict-Revision: 1` (even when `body` is omitted) and injects `expectedRevision` into plain-object bodies. On HTTP `409`, re-read and retry with the fresh revision.
6. **Respect `202` with `retrySafe: false`**: driver deploys and `ib_simpl_write(action="signal_write")` are asynchronous — **never** automatically retry a `202` response. Poll status instead.
7. **Protected remote paths**: `ib_files_read` / `ib_files_write` hard-deny `Data/ThirdParty/InfinityBridge`, `InfinityBridgeIpc`, and `.gateway-*` paths (exempting orphan `.ibpart` cleanup outside protected prefixes).
8. **SIMPLAccess boundary**: `ib_simpl_read` / `ib_simpl_write` are strictly for non-Home `SIMPLAccess` processors (Home returns `409`). Debugger watch sessions are bounded (`1000–10000 ms`) and wait for `debugger_stopped` after `RESET` + `TIME OFF` + `ALL OFF` before closing the socket.
9. **Single per-project `ai_read_only` flag (AI clients only)**: Each project carries a single boolean `projects.ai_read_only` (default `true`), scoped strictly to **`ibk_` API-key / MCP / Proxy AI clients** (enforced across `/mcp`, direct REST writes `/console`, `/signals`, `/simpl-snapshot`, `/targets`, `/sftp`, `/file-operations`, and Proxy GPUI; human Cloud UI sessions are unaffected). When `true`, AI clients can run reads (`GET`, `HEAD`, CWS reads, SFTP reads, safe console) and get `403 project_ai_read_only` on mutations/operational commands. When `false`, writes, driver deploys, `PROGRESET`, `PROGLOAD`, `REBOOT`, and operational console commands execute directly with zero HITL modals or timed leases (Proxy Kill Switch still halts everything). See Cloud's **`/<workspace>/mcp-skills`** page for client setup and skill downloads.

## Tool Map (17 Zero-Legacy MCP Tools)

### Read-Only Tools (7)
| Tool | Profiles | Summary |
|---|---|---|
| `ib_fleet_read` | `all\|home\|simpl` | `scope: session \| projects \| project \| project_inventory \| processors \| processor \| driver_updates_check \| driver_updates_status` |
| `ib_proxy_read` | `all\|home\|simpl` | `action: status \| lan_discover \| lan_probe \| driver_install_plan \| driver_install_status` |
| `ib_diagnostics` | `all\|home\|simpl` | `action: logs \| metrics \| list_safe_commands \| console` (`52` safe commands; bare `PROGLOAD` excluded) |
| `ib_webdriver_read` | `all\|home` | `path?` or `preset: config_export \| entities_export \| lutron_overview \| ir_overview` (`includeDetails?`, `paginate?`, `section?`, `route?`, `pid?`) |
| `ib_cws_read` | `all\|home` | Direct Cloud default (`route='cloud'`, no Proxy needed): `path?`, `auditDomains?`, or `preset: audit \| device_capabilities \| drivers \| backups \| programming_summary` (`deviceId?`, `includeCommands?`, `includeProperties?`, `summaryOnly`) |
| `ib_files_read` | `all\|home\|simpl` | `action: targets \| list \| stat \| storage \| download` (`<= 512 KiB`, `encoding: utf8 \| base64`) |
| `ib_simpl_read` | `all\|simpl` | Non-Home (`409` on Home): `action: signals \| symbols \| programs \| debugger_watch` |

### Safe-Write Tools (3)
| Tool | Profiles | Summary |
|---|---|---|
| `ib_session_target` | `all\|home\|simpl` | `action: set \| clear` (`403 target_locked` if `?lock=1`) |
| `ib_configure_pro_open` | `all\|home` | Opens Configure Pro loopback tunnel & reloads AddressBook `:43127` |
| `ib_projects_write` | `all\|home\|simpl` | `action: create \| update` (`update` accepts `address`/`notes`/`contacts` only) |

### Destructive Tools (7)
| Tool | Profiles | Summary |
|---|---|---|
| `ib_project_delete` | `all\|home\|simpl` | Requires `confirm: true` + exact `confirmName` |
| `ib_driver_deploy` | `all\|home` | `mode: cloud_release \| proxy_install \| proxy_sideload_dev` |
| `ib_webdriver_mutate` | `all\|home` | `method`, `path`, `body?`, `bodyBase64?`, `contentType?`, `expectedRevision?`, `route?`, `pid?` (logic, `.ir`, thermostats, Organizer, Lutron) |
| `ib_cws_mutate` | `all\|home` | Direct Cloud default (`route='cloud'`); denylist across ~700 `cp.*` cmds; `confirm: true` + `confirmCommand` for firmware/OS updates, `removeDevice`, restore, network, HomeKit/Voice, bulk delete, reboot; WSS `:49000` `waitForEvent` authenticated server-side via encrypted Cloud vault (`eventAuthenticated: true\|false`, zero token/password leak) |
| `ib_files_write` | `all\|home\|simpl` | `action: upload \| mkdir \| rename \| delete` (`upload <= 16 MiB`, protected-path guard) |
| `ib_simpl_write` | `all\|simpl` | Non-Home (`409` on Home): `action: signal_write` (numeric `0\|1` for `digital`, `400 invalid_signal_value`) `\| debugger_set_signal \| program_upload` (`confirmLoad: true` runs `PROGLOAD -P:<slot>` via SSH) |
| `ib_console_write` | `all\|home\|simpl` | Requires `projects.ai_read_only = false`: `action: console \| reboot \| progreset \| progload` (`confirm: true` for reboot/progreset/progload; factory wipes hard-denied) |

## Reference Guides (8 Files Total)

Read only the reference relevant to your current task:

- [references/projects-and-onboarding.md](references/projects-and-onboarding.md) — projects, processor discovery, onboarding checks, and sanitized config export.
- [references/local-driver-install-and-dev-deploy.md](references/local-driver-install-and-dev-deploy.md) — official Cloud updates vs local `.pkg` sideloading for lab/testing processors (and release admission rules).
- [references/webdriver-integrations.md](references/webdriver-integrations.md) — WebDriver `:4490` API patterns, pagination anti-413, `X-IB-Strict-Revision: 1`, HTTP `400`/`409` handling, and integrations catalog (Organizer, DSC, RainBird, DoorBird, Hikvision/Dahua, PowerView/Bond, Vacation Mode, Native Shades, Hardware Aliases).
- [references/configure-pro-cws-playbook.md](references/configure-pro-cws-playbook.md) — Crestron Home CWS v2 catalog, tiering, version gate, and Configure Pro degradation guidance.
- [references/lutron-integration.md](references/lutron-integration.md) — Lutron HomeWorks QSX integration (`state`, `commissioning/processors`, optional `includeDetails` routes).
- [references/ir-thermostats-and-files.md](references/ir-thermostats-and-files.md) — `.ir` sideload/inspect/replace, thermostat CRUD + Organizer room assignment via `ib_webdriver_mutate`, and `ib_files_read`/`ib_files_write` SFTP workflows.
- [references/simpl-debugger-and-programs.md](references/simpl-debugger-and-programs.md) — non-Home SIMPLAccess signals, `.sig`/`.zig` symbols, bounded WSS debugger watch + confirmed `debugger_stopped` shutdown, and program slot uploads.

## Standard Operating Flow

1. Call `ib_proxy_read(action="status")` (if local LAN work is needed) and `ib_fleet_read(scope="processors")` to confirm target identity and online/presence state.
2. Bind target with `ib_session_target(action="set", pid="<uuid>")` (unless pinned via `?pid=`/`?lock=1`).
3. Read current state first (`ib_fleet_read`, `ib_webdriver_read`, `ib_cws_read`, `ib_files_read`, or `ib_simpl_read`).
4. Plan and explain mutations before executing; use `expectedRevision` on WebDriver mutations, `confirm`+`confirmCommand` on confirmation-gated CWS ops, and `confirmLoad: true` for SIMPL program loads.
5. Verify post-change state with a readback call and report exact outcomes, warnings, or async `taskId`/`commandId`.
