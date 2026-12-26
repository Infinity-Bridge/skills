---
name: crestron-home-engineering
version: 1.1.0
license: MIT
compatibility: "Crestron Home OS 4.12+ (standalone API/DTO reference usable without InfinityBridge; live remote automation requires InfinityBridge Cloud MCP ?profile=home)."
description: "Configure, audit, automate, and troubleshoot Crestron Home OS (4.12+) processors via InfinityBridge Cloud MCP (?profile=home) using direct Cloud CWS v2 (ib_cws_read, ib_cws_mutate), WebDriver :4490, SFTP/FileOps, local driver deploy, and operational console without Configure Pro or Proxy GPUI."
---

# Crestron Home Engineering

> **Standalone reference:** CWS v2 DTOs, confirmation rules, and WebDriver `:4490` architecture guides can be used as standalone engineering references without InfinityBridge. Live remote processor operations require InfinityBridge Cloud MCP (`?profile=home`).

Use this skill for end-to-end Crestron Home OS (`4.12+`) commissioning, auditing, and automation through the InfinityBridge Cloud MCP (`https://infinity.homecontrol.cl/mcp?profile=home`). For general fleet/project operations use `infinitybridge-field-ops` (`/skills/infinitybridge-field-ops/manifest.json`); for SIMPL Windows (`.smw`, `.usp`/`.ush`, `.clz`, `.umc`/`.cmc`) use `crestron-simpl-engineering` (`/skills/crestron-simpl-engineering/manifest.json`).

## Endpoint & Scoping

| URL | Tools | Effect |
|---|---|---|
| `/mcp?profile=home` | `15` | Crestron Home surface (excludes `ib_simpl_read`/`ib_simpl_write`) |
| `/mcp?profile=home&readonly=1` | `6` | Read-only Home tools (`ib_fleet_read`, `ib_proxy_read`, `ib_diagnostics`, `ib_webdriver_read`, `ib_cws_read`, `ib_files_read`) |
| `/mcp?profile=home&pid=<uuid>&lock=1` | `15` | Locks connection to one processor (`403 target_locked` on cross-`pid` calls) |

`pid` precedence: explicit `pid` arg -> URL `?pid=` -> `ib_session_target` -> `400 target_required`.

## Core Safety & Access Rules

1. **Credentials from env/DPAPI only**: resolve `ibk_` API keys from `INFINITY_API_KEY` or `%USERPROFILE%\.infinitybridge\agent-api-key.dpapi`. Never print, log, or commit keys, passwords, or `Crestron-RestAPI-AuthKey` values.
2. **Single per-project `projects.ai_read_only` flag** (default `true`, **AI clients only**):
   - Applies strictly to `ibk_` API-key / MCP / Proxy AI clients (enforced across `/mcp`, direct REST writes `/console`, `/signals`, `/simpl-snapshot`, `/targets`, `/sftp`, `/file-operations`, and Proxy GPUI; human Cloud UI sessions are unaffected).
   - `true`: allows all reads (`ib_fleet_read`, `ib_webdriver_read`, direct CWS reads, SFTP reads, safe console) and blocks mutations with `403 project_ai_read_only`.
   - `false`: enables direct writes, driver deploys, operational console commands (`ib_console_write`), and CWS v2 mutations with zero HITL modals or timed leases (Proxy Kill Switch still halts everything). See Cloud's **`/<workspace>/mcp-skills`** page for client setup and skill downloads.
3. **Direct Cloud transport default**: `ib_cws_read` and `ib_cws_mutate` default to `route="cloud"` over `ConfigureProRelay` (`/api/tunnel/configure`) with **zero Proxy GPUI required**. Pass `route="proxy_lan"` + `lanIp` only for LAN-only targets not reachable via Cloud relay.
4. **Denylist policy & confirmations**: standard CWS v2 edits (~700 `cp.*` commands) run directly when `ai_read_only=false`. **17 high-impact commands** (OS/firmware updates, `removeDevice`, restore, network/deploy, HomeKit/Voice, bulk delete, reboot) require explicit `confirm: true` + exact `confirmCommand`. **4 categories** (`beginFactoryReset`, non-GET `cp.userAccounts:*`, `updateWebAuthenticationToken`, `submitOrder`) are permanently hard-denied. See [references/cws-policy-and-confirmations.md](references/cws-policy-and-confirmations.md).
5. **No auto-retry on HTTP `202` (`retrySafe: false`)**: driver deploys and async ops return `202`; poll status instead of retrying.
6. **Strict optimistic concurrency on WebDriver `:4490`**: `ib_webdriver_mutate` always sends `X-IB-Strict-Revision: 1` and injects `expectedRevision` into plain-object bodies. On `409`, re-read and retry with the fresh revision.
7. **Protected SFTP paths**: `ib_files_read`/`ib_files_write` hard-deny `Data/ThirdParty/InfinityBridge`, `InfinityBridgeIpc`, and `.gateway-*`.

## End-to-End Crestron Home Workflow

1. **Discover & pin target**: call `ib_fleet_read(scope="processors")` to confirm UUID, model (`CP4-R`/`MC4-R`), Home OS version (`>= 4.12.0`), and `ai_read_only` state. Bind with `ib_session_target(action="set", pid="<uuid>")` (unless pinned via `?pid=`/`?lock=1`).
2. **Audit via direct Cloud CWS v2 (`route="cloud"`)**:
   - Fast health sweep (8 domains in 1 tunnel session, ~2.5s): `ib_cws_read(preset="audit", summaryOnly=true)`.
   - Targeted presets: `device_capabilities`, `drivers` (optional `query`), `backups` (auto-discovers `controlSystem` device `52001`), `programming_summary`.
   - WebDriver state (InfinityBridge Main `:4490`): `ib_webdriver_read` presets `config_export`, `entities_export`, `lutron_overview`, `ir_overview`.
3. **Mutate & verify**:
   - Native Crestron Home config: `ib_cws_mutate` with optional `waitForEvent` (`waitEventTimeoutMs: 1000..30000`, server-side Cloud vault WSS `:49000` auth returning `eventAuthenticated: true|false` with zero credential/token leakage) and `readbackPath`. Always treat HTTP readback (`Error === null` + verified state) as authoritative.
   - Logic blocks, Organizer rooms, Lutron QSX, IR thermostats, `.ir` binaries: `ib_webdriver_mutate` with `expectedRevision`.
   - Third-party driver updates: `ib_driver_deploy` (`cloud_release` | `proxy_install` | `proxy_sideload_dev`) or `/user/ThirdPartyDrivers/Import` + CWS local driver refresh/swap.
4. **Recover or escalate**:
   - Safe console diagnostics: `ib_diagnostics(action="console")` (works on read-only projects).
   - Operational commands (`ai_read_only=false`): `ib_console_write` (`REBOOT`, `ERRLOG CLEAR`, `CH API ...`, `CH LOGGER ...`, `COMPACT`).
   - Permanently forbidden ops or uncertified OS (`< 4.12.0`): open desktop Configure Pro with `ib_configure_pro_open`.

## References

- [references/cws-v2-api-and-dtos.md](references/cws-v2-api-and-dtos.md) — Direct Cloud CWS v2 transport, presets, verified OS `4.012.0194` wire facts & pitfalls, exact DTOs, end-to-end JSON request/response examples (rooms, device assignment, scenes, sequences, keypad buttons), Domain A–F recipes, and WSS `:49000` event caveats.
- [references/cws-policy-and-confirmations.md](references/cws-policy-and-confirmations.md) — `projects.ai_read_only` model, denylist architecture, all 17 confirmation-required commands, permanently forbidden commands, and Configure Pro handoff rules.
- [references/home-webdriver-drivers-and-ops.md](references/home-webdriver-drivers-and-ops.md) — WebDriver `:4490` API & 9 Logic Blocks (with create/read/update/strict-revision JSON examples and Sequence wiring), Lutron/IR workflows, SFTP/FileOps protected paths, local driver refresh/swap lifecycle, and operational console (`409 ssh_password_expired`).
