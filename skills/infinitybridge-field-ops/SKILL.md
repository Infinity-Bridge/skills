---
name: infinitybridge-field-ops
description: Operate InfinityBridge Cloud fleet, projects, diagnostics, remote LAN relay (Crestron discovery, RFC1918 IP-range scan, targets, TOFU HTTPS, bounded TCP), SFTP/FileOps, driver deploys, and operational console via 19 MCP tools (8 RO / 2 Safe-Write / 9 Destructive), 6 Resources, and 6 Prompts. Use for general project/processor triage, safe/operational console, subordinate target relay, and driver installs; for Crestron Home CWS v2 commissioning recipes use `crestron-home-engineering`.
version: 1.8.0
license: MIT
compatibility: "Requires InfinityBridge Cloud MCP (/mcp) + INFINITY_API_KEY; optional InfinityBridge Proxy GPUI for LAN-only discovery/sideload."
---

# InfinityBridge Field Ops

Use this skill when operating Crestron Home / SIMPL processors through the InfinityBridge MCP server (`/mcp`). For dedicated Crestron Home OS `4.12+` CWS v2 DTOs, confirmation gates, and commissioning recipes, use `crestron-home-engineering`. For local Windows SIMPL Windows engineering (`.smw`, compile-error triage, `.umc`/`.cmc`, `CmSmplLt`, and Python helpers), use `crestron-simpl-engineering`. For standalone SIMPL+ (`.usp`/`.ush`) & SIMPL# (`.sln`/`.csproj`/`.clz`) creation and custom 3-Series compilation/signing scripts, use `crestron-simplplus-simplsharp`. For Crestron Construct / CH5 touch screen, Crestron ONE, and Web XPanel interfaces (`.ch5z`, `.cse2j`/`.chd` contracts, `Csig.*` reserved joins, offline overlay, theming, and multi-panel isolation), use `crestron-construct-engineering`. For Ubiquiti UniFi Ethernet/WiFi networking, VLANs, switch ports, Zone-Based Firewall, Crestron DM NAX/NVX AVoIP, and Lutron QSX/RA3/Athena L1–L7 diagnostics, use `networking` (all distributed in `Infinity-Bridge/skills`).

## Optional `/mcp` Endpoint Query Params (Multi-Processor Scoping)

Append query params to `https://infinity.homecontrol.cl/mcp` to narrow tool surface or pin a processor per client connection:

| Query Param | Values | Effect |
|---|---|---|
| `?profile=` | `all` (default) \| `home` \| `simpl` | Registers `all`=`19`, `home`=`17`, or `simpl`=`13` tools |
| `?readonly=` | `1`\|`true` (or `0`\|`false`/absent) | Exposes read-only tools only: `all`=`8`, `home`=`7`, `simpl`=`6` |
| `?pid=` | `<processorId>` (<=128 chars) | Sets URL default target `pid` |
| `?lock=` | `1`\|`true` (requires `pid`) | Locks connection to `?pid=`; rejects cross-`pid` calls & `ib_session_target` with `403 target_locked` |

**`pid` resolution precedence:** explicit `pid` arg -> `?pid=` -> `ib_session_target` -> `400 target_required`. Invalid query params return `400 invalid_query_param`.

## Safety Rules (Always Enforce)

1. **Resolve and confirm the target first**: call `ib_fleet_read(scope="session")` or `ib_fleet_read(scope="processors")` before any write. Never assume a processor ID (`pid`).
2. **Never confuse lab vs production targets**: confirm processor name, MAC, model, and project before mutating state.
3. **Never touch secrets**: ALL `/reveal` endpoints (including device credential `/reveal` and `/api/organizations/provisioning-defaults/reveal`) and plaintext credentials are permanently hard-denied (`403 forbidden_reveal`) for MCP/AI clients. For subordinate SSH/SFTP targets on `ib_diagnostics`, `ib_console_write`, `ib_files_read`, and `ib_files_write` (across both Crestron Home and `SIMPLAccess`), pass `targetId` + `credentialMode` (`"primary" | "org-chdevice" | "saved"`, plus `credentialId` UUID when `"saved"`) so Cloud resolves credentials server-side with zero plaintext exposure. Never ask users to paste `ibk_` API keys or device passwords into chat or logs.
4. **Console, persistent SSH/SFTP pools & mandatory batching**: `ib_diagnostics(action="console")` allows read-only safe queries (`VER`, `UPTIME`, `PROGCOMMENTS:<slot>`, `APPSTAT -P:<slot>`, `IPT -P:<slot>`) even on read-only projects, routing `SIMPLAccess` via SSH even when `connectionEpoch` is passed and falling back to SSH **only** on `409 processor_runtime_action_unavailable` (**never** `CTP -> SSH` double-auth fallback on invalid password). Cloud reuses a **Persistent SSH Shell Pool (90s idle TTL)** and **Persistent SFTP Session Pool (120s idle TTL)** with strict per-`(pid, targetId)` FIFO serialization (`maxConcurrent = 1`). Whenever running multiple console commands on the same device, **always batch via `commands: [...]` (`1..16`)** in a single `ib_diagnostics(action="console")` or `ib_console_write` call — never fire parallel or iterative single-command console/SFTP storms against a Crestron 3-Series or 4-Series processor. Bare `PROGLOAD` is excluded from safe read-only commands — use `ib_console_write` (or `program_upload(confirmLoad=true)`). `ib_console_write` enables `PROGRESET`, `PROGLOAD`, `REBOOT`, `ERRLOG CLEAR`, `CH API ...`, `CH LOGGER ...`, `COMPACT`, `NVRAMTEST`, `HOSTNAME`, `TIMEZONE` **only when the project is effectively writable**. Factory wipes (`RESTORE`, `INITIALIZE`, `FORMAT`, `BETACLEANUP`, `DEL`, password/SSL commands) are permanently hard-denied.
5. **Strict optimistic concurrency**: `ib_webdriver_mutate` always sends `X-IB-Strict-Revision: 1` (even when `body` is omitted) and injects `expectedRevision` into plain-object bodies. On HTTP `409`, re-read and retry with the fresh revision.
6. **Respect `202` with `retrySafe: false`**: driver deploys and `ib_simpl_write(action="signal_write")` are asynchronous — **never** automatically retry a `202` response. Poll status instead.
7. **Protected remote paths**: `ib_files_read` / `ib_files_write` hard-deny `Data/ThirdParty/InfinityBridge`, `InfinityBridgeIpc`, and `.gateway-*` paths (exempting orphan `.ibpart` cleanup outside protected prefixes).
8. **SIMPLAccess boundary**: `ib_simpl_read` / `ib_simpl_write` are strictly for non-Home `SIMPLAccess` processors (Home returns `409`). Debugger watch sessions are bounded (`1000–10000 ms`) and wait for `debugger_stopped` after `RESET` + `TIME OFF` + `ALL OFF` before closing the socket.
9. **Project AI write lock with max-24h sliding auto-relock (`Standalone AI Access Popup`, human-only)**: Each project enforces `effectiveAiReadOnly = ai_read_only || ai_writable_until IS NULL || ai_writable_until <= NOW()` strictly for **`ibk_` API-key / MCP / Proxy AI clients** (human Cloud UI sessions unaffected). Cloud (`PATCH /api/projects/{id}`) rejects **any** `aiReadOnly` change (`true` or `false`) from `ibk_` AI clients with `403 project_ai_read_only`; an interactive human **`owner`/`admin`** locks or unlocks exclusively via the **Standalone AI Access Popup** (removed from Project Settings) in Cloud UI (project header pill or sidebar row) or Proxy GPUI (`v0.2.25` project header pill) for `1..1440` min (max `24h`). Successful MCP writes slide `ai_writable_until` forward by 24h automatically (15-min debounce); idle projects auto-relock to read-only. Read-only projects allow all reads (including `ib_remote_read` & `ip_scan`) & safe console (`IPT -P:<slot>`, `VER`, etc.) and reject writes (including `ib_remote_write`) with `403 project_ai_read_only`. See Cloud's **`/<workspace>/mcp-skills`** page for setup.
10. **Remote LAN relay, Unified Remote Discovery UI, RFC1918 bounds, IP-range scan & TOFU TLS pinning (`ib_remote_read` / `ib_remote_write`)**:
    - `ip_scan` (`POST /api/processors/{pid}/network/ip-scan`, read-only even on `ai_read_only = true` projects, requires processor `capabilities.ipScan` — `InfinityBridge.Remote >= 0.0037.0000` or `InfinityBridge.SimplAccess >= 0.8.0.0`, returning `501 ip_scan_unsupported` otherwise): accepts mutually exclusive `cidr` (e.g. `172.16.105.0/24`) OR `{ startIp, endIp }` strictly inside RFC1918 IPv4 literals (`10/8`, `172.16/12`, `192.168/16`; hard-rejects hostnames, loopback, link-local, multicast, public IPs, and invalid ranges), max `254` hosts (`/24`), `1..8` ports (default `[22, 80, 443, 4490, 41794, 41795]`), `perProbeTimeoutMs` `250..3000` (default `800`), `totalTimeoutMs` `2000..30000` (default `20000`), 1 concurrent scan per processor (`409 ip_scan_in_progress`), platform concurrency `4` on 3-Series (`CF 3.5`) and `8` on 4-Series (`.NET 4.7.2`), and `48 KiB` result frame cap (`truncated: true`). Interactive operator counterparts: Cloud **`ProcessorRemoteIpScanPanel`** (with 1-click Target Registration) and Proxy GPUI `v0.2.25` **`RemotePage`** (Remote IP Scan + Copy IP / SSH / SFTP / **Private LAN Browser** quick open).
    - `targets_put` accepts RFC1918 literal IP targets only (`expectedRevision` + optional `dryRun`). HTTPS target requests enforce `rejectUnauthorized: true` by default — untrusted/self-signed certs fail closed with `409 tls_cert_untrusted` returning the observed leaf SHA-256 fingerprint (`fingerprintSha256`, `subject`, `issuer`, `validTo`) with zero HTTP bytes sent; inspect and explicitly pin via 64-hex `tlsPinSha256` (`409 tls_pin_mismatch` on mismatch). `tcp_exchange` requires `protocol === "tcp"` and `ai_read_only = false`, bounded to `<= 16 KiB` payload and `<= 64 KiB` response (`tcp_probe` is read-only across `tcp|http|https|ssh|sftp`).
11. **Zero Auth-Retry & Device Lockout Protection (`retrySafe: false`)**: On `401 authentication_failed`, `409 credential_auth_locked`, `429 target_auth_cooldown`, `409 ssh_password_expired`, or target HTTP `401`/`403` on `ib_remote_*`, **STOP IMMEDIATELY**. Never retry in a loop, never cycle `credentialMode` (`primary` -> `org-chdevice` -> `saved`), and never guess `credentialId` UUIDs — Crestron 4-Series PAM/sshd, Lutron QSX (3 min), DoorBird, and AV web UIs lock out the account/IP after 3–5 failed logins. Escalate to the human operator to update/verify credentials in the Cloud Device Credentials Vault (which reactively clears the auth circuit-breaker).

## Tool Map (19 Zero-Legacy MCP Tools — MCP v1.5.0 / `@infinitybridge/contracts` `4.6.1`)

Error responses return structured `{ code, status, message, nextAction, retrySafe? }` hints (including `credential_auth_locked`, `target_auth_cooldown`, `authentication_failed`, `ssh_password_expired`, `tls_cert_untrusted`, `tls_pin_mismatch`, `ssh_host_key_untrusted`, `target_not_authorized`, `ip_scan_in_progress`, `ip_scan_unsupported`, and `gateway_scan_already_running`); oversized payloads truncate cleanly with structural counts and a summary instead of failing mid-JSON.

### Read-Only Tools (8)
| Tool | Profiles | Summary |
|---|---|---|
| `ib_fleet_read` | `all\|home\|simpl` | `scope: session \| projects \| project \| project_inventory \| processors \| processor \| driver_updates_check \| driver_updates_status \| project_categories \| licenses \| processor_entitlements \| processor_agents \| telemetry_policy \| cloud_status \| check_mac \| claim_status \| provisioning_defaults \| device_alarms \| device_events \| project_inventory_events \| project_inventory_actions \| device_credentials_status \| infinity_adm_status \| program_backups \| project_storage \| project_health_sweep` (`device_events` & `project_inventory_events` are bounded SSE snapshots via `durationMs`/`maxEvents`; `project_health_sweep` is bounded via `maxProcessors`; `provisioning_defaults` & `device_credentials_status` never return secrets — `/reveal` remains permanently hard-denied; `processor`/`project` surface non-secret `ibAdminStatus` / `provisioningDefaultsConfigured` when present) |
| `ib_proxy_read` | `all\|home\|simpl` | `action: status \| lan_discover \| lan_probe \| lan_diagnostics \| driver_install_plan \| driver_install_status` (`lan_diagnostics` dispatches Proxy Agent op `lan.diagnostics` on `@infinitybridge/contracts` `4.6.1`, introduced in `4.5.0`: probes whitelisted LAN ports `[22, 443, 4490, 49000]` with latency + TLS cert SHA-256 fingerprint on `:443`/`:4490`, plus read-only staged `.pkg` metadata) |
| `ib_diagnostics` | `all\|home\|simpl` | `action: logs \| metrics \| list_safe_commands \| console` (safe zero-arg catalog + 4 slot read patterns: `PROGCOMMENTS:<1-10>`, `APPSTAT -P:<1-10>`, `IPT -P:<1-10\|ALL> [-T]`, `IPTABLE -P:<1-10\|ALL> [-T]`; call `list_safe_commands` for the live list; bare `PROGLOAD` excluded; **batch multiple commands via `commands: [...]` (`1..16`)** over the Persistent SSH Shell Pool `90s` idle TTL, FIFO `maxConcurrent = 1` per `(pid, targetId)`; zero `CTP -> SSH` fallback on invalid password; optional subordinate SSH `targetId`, `credentialMode: primary \| org-chdevice \| saved`, `credentialId` UUID) |
| `ib_webdriver_read` | `all\|home` | `path?` or `preset: config_export \| entities_export \| lutron_overview \| ir_overview \| integrations_overview \| logic_overview \| custom_tiles_overview \| thermostats_overview \| vacation_away_overview \| dsc_overview \| cctv_overview \| health_snapshot` (`includeDetails?`, `summaryOnly?`, `paginate?`, `section?`, `route?`, `pid?`) |
| `ib_cws_read` | `all\|home` | Direct Cloud default (`route='cloud'`, no Proxy needed): `path?`, `auditDomains?` (incl. `system_info`, `logs`), or `preset: audit \| system_health \| device_capabilities \| drivers \| backups \| programming_summary \| rooms_and_devices \| media_and_climate \| scenes_and_sequences \| network_and_updates \| oobe_readiness` (`deviceId?`, `includeCommands?`, `includeProperties?`, `summaryOnly`) |
| `ib_files_read` | `all\|home\|simpl` | `action: targets \| list \| stat \| storage \| download` (`<= 512 KiB`, `encoding: utf8 \| base64`; reuses Persistent SFTP Session Pool `120s` idle TTL, FIFO `maxConcurrent = 1` per `(pid, targetId)`; zero auth-retry on `401`/`409`/`429`; optional `targetId`, `credentialMode: primary \| org-chdevice \| saved`, `credentialId` UUID) |
| `ib_simpl_read` | `all\|simpl` | Non-Home (`409` on Home): `action: signals \| symbols \| programs \| debugger_watch \| targets \| target_snapshot \| simpl_snapshot \| simpl_captures \| programs_proof \| program_backups \| project_storage` |
| `ib_remote_read` | `all\|home\|simpl` | Unified Crestron Home & `SIMPLAccess` remote LAN relay (read-only): `action: discover_crestron` (`POST /sftp/discover` — Ethernet Crestron, Cresnet, IP Table) `\| ip_scan` (`POST /network/ip-scan`, requires `"ipScan"` capability, mutually exclusive RFC1918 `cidr` or `{ startIp, endIp }` max `254` hosts `/24`, `1..8` ports default `[22, 80, 443, 4490, 41794, 41795]`, `perProbeTimeoutMs` `250..3000`, `totalTimeoutMs` `2000..30000`, concurrency `4` 3-Series / `8` 4-Series, `48 KiB` cap) `\| targets` (`GET /targets`) `\| http_get` (`GET\|HEAD` via `/targets/{targetId}/request`, optional `tlsPinSha256` TOFU pin, `409 tls_cert_untrusted` returns observed SHA-256 fingerprint, `responseEncoding: utf8 \| base64`) `\| tcp_probe` (`POST /targets/{targetId}/tcp` connect latency + optional passive banner) |

### Safe-Write Tools (2)
| Tool | Profiles | Summary |
|---|---|---|
| `ib_session_target` | `all\|home\|simpl` | `action: set \| clear` (`403 target_locked` if `?lock=1`) |
| `ib_configure_pro_open` | `all\|home` | Opens Configure Pro loopback tunnel & reloads AddressBook `:43127` |

### Destructive Tools (9)
| Tool | Profiles | Summary |
|---|---|---|
| `ib_projects_write` | `all\|home\|simpl` | `action: create \| update \| set_ai_read_only \| update_processor \| assign_license \| unassign_license \| set_telemetry_policy \| refresh_inventory \| verify_device_credential \| device_hardware_operation` (governed by `ai_read_only = false` + explicit `confirm` where applicable; note `set_ai_read_only` is hard-blocked with `403 project_ai_read_only` for `ibk_` AI clients in both directions — ask an interactive human `owner`/`admin` to lock/unlock via the **Standalone AI Access Popup** in Cloud UI or Proxy GPUI `v0.2.25`, `1..1440` min, max `24h`) |
| `ib_project_delete` | `all\|home\|simpl` | Requires `confirm: true` + exact `confirmName` + writable project |
| `ib_driver_deploy` | `all\|home` | `mode: cloud_release \| proxy_install \| proxy_sideload_dev` |
| `ib_webdriver_mutate` | `all\|home` | `method`, `path`, `body?`, `bodyBase64?`, `contentType?`, `expectedRevision?`, `dryRun?` (full gate/path/body validation without mutating), `preSnapshot?`/`preSnapshotPath?`, `readback?`/`readbackPath?` (automatic post-write readback), `route?`, `pid?` (logic, `.ir`, thermostats, Organizer, Lutron) |
| `ib_cws_mutate` | `all\|home` | Direct Cloud default (`route='cloud'`); denylist across ~700 `cp.*` cmds; `body` must be JSON object; `command` must match `body.CommandName`; `confirm: true` + `confirmCommand` for 17 high-impact ops; supports `dryRun: true`, optional `preSnapshot`/`preSnapshotPath`, and post-write `readback`/`readbackPath`; `degradeToConfigurePro: false` by default |
| `ib_files_write` | `all\|home\|simpl` | `action: upload \| mkdir \| rename \| delete` (`upload <= 16 MiB`, protected-path guard; reuses Persistent SFTP Session Pool `120s` idle TTL, FIFO `maxConcurrent = 1` per `(pid, targetId)`; zero auth-retry on `401`/`409`/`429`; optional `targetId`, `credentialMode: primary \| org-chdevice \| saved`, `credentialId` UUID) |
| `ib_simpl_write` | `all\|simpl` | Non-Home (`409` on Home): `action: signal_write` (numeric `0\|1` for `digital`, `400 invalid_signal_value`) `\| debugger_set_signal \| program_upload` (`confirmLoad: true` runs `PROGLOAD -P:<slot>` via SSH) |
| `ib_console_write` | `all\|home\|simpl` | Requires effectively writable project: `action: console \| reboot \| progreset \| progload` (`confirm: true` for reboot/progreset/progload; **batch multiple commands via `commands: [...]` (`1..16`)** over the Persistent SSH Shell Pool `90s` idle TTL, FIFO `maxConcurrent = 1` per `(pid, targetId)`; zero auth-retry on `401`/`409`/`429`; factory wipes hard-denied; optional subordinate SSH `targetId`, `credentialMode: primary \| org-chdevice \| saved`, `credentialId` UUID) |
| `ib_remote_write` | `all\|home\|simpl` | Unified Crestron Home & `SIMPLAccess` remote LAN relay (`ai_read_only = false`): `action: targets_put` (`PUT /targets`, RFC1918 literal IPs only, `expectedRevision`, `dryRun`) `\| http_request` (`POST\|PUT\|PATCH\|DELETE` via `/targets/{targetId}/request`, optional `tlsPinSha256`, `dryRun`) `\| tcp_exchange` (`POST /targets/{targetId}/tcp`, `protocol="tcp"`, payload `<= 16 KiB`, response `<= 64 KiB`, `dryRun`) |

### MCP Resources (6, Read-Only: 2 Static + 4 Templates)

Cache-friendly read-only resources (0 Postgres polling; enforce `?lock=1` target pinning):

| URI | Summary |
|---|---|
| `infinitybridge://fleet/processors` | Fleet processor list and presence metadata |
| `infinitybridge://processor/{pid}/summary` | Target processor detail, product, firmware/driver versions, and lock state |
| `infinitybridge://processor/{pid}/config-export` | Sanitized processor configuration export |
| `infinitybridge://processor/{pid}/targets` | Subordinate LAN targets registry, revision, delivery status, and capabilities |
| `infinitybridge://project/{projectId}/inventory` | Project equipment & device inventory snapshot |
| `infinitybridge://cws/catalog` | CWS v2 policy catalog (confirmation-required & permanently forbidden commands) |

### MCP Prompts (6 Guided Field-Ops Workflows)

| Prompt | Arguments | Purpose |
|---|---|---|
| `audit_processor_health` | `pid?`, `includeLogs?` | End-to-end processor health, presence, firmware, and optional log sweep |
| `diagnose_network_and_ipt` | `pid?`, `slot?` | Network/LAN diagnostics (`lan_diagnostics`) and `IPT -P:<slot>` triage |
| `commission_home_room_and_logic` | `pid?`, `roomName?`, `goal?` | Crestron Home room/device commissioning and WebDriver `:4490` logic wiring |
| `plan_driver_upgrade` | `pid?`, `targetPackage?` | Compatibility, release check, backup readiness, and driver upgrade plan |
| `triage_simpl_slot` | `pid?`, `slot?`, `symptom?` | Non-Home `SIMPLAccess` slot signals, symbols, `PROGCOMMENTS`/`IPT`, and bounded debugger triage |
| `audit_project_inventory_and_alarms` | `projectId?` | Project inventory, alarms, bounded event snapshot, and multi-processor health sweep |

## Reference Guides (7 Files)

Read only the reference relevant to your current task:

- [references/projects-and-onboarding.md](references/projects-and-onboarding.md) — projects, processor discovery, onboarding checks, and sanitized config export.
- [references/local-driver-install-and-dev-deploy.md](references/local-driver-install-and-dev-deploy.md) — official Cloud updates vs local `.pkg` sideloading for lab processors (and release admission rules).
- [references/webdriver-integrations.md](references/webdriver-integrations.md) — WebDriver `:4490` API patterns, pagination anti-413, `X-IB-Strict-Revision: 1`, HTTP `400`/`409` handling, and integrations catalog (Organizer, DSC, RainBird, DoorBird, Hikvision/Dahua, PowerView/Bond, Vacation Mode, Native Shades, Hardware Aliases).
- [references/configure-pro-cws-playbook.md](references/configure-pro-cws-playbook.md) — Crestron Home CWS v2 catalog, tiering, version gate, and Configure Pro degradation guidance.
- [references/lutron-integration.md](references/lutron-integration.md) — Lutron HomeWorks QSX integration (`state`, `commissioning/processors`, optional `includeDetails` routes).
- [references/ir-thermostats-and-files.md](references/ir-thermostats-and-files.md) — `.ir` sideload/inspect/replace, thermostat CRUD + Organizer room assignment via `ib_webdriver_mutate`, and `ib_files_read`/`ib_files_write` SFTP workflows.
- [references/simpl-debugger-and-programs.md](references/simpl-debugger-and-programs.md) — non-Home SIMPLAccess signals, `.sig`/`.zig` symbols, bounded WSS debugger watch + confirmed `debugger_stopped` shutdown, and program slot uploads.

### Companion Crestron Console Command References

- [3-Series Console Reference](../crestron-simpl-engineering/references/console-commands-3series.md) — all 219 live CP3N `HELP ALL` commands, `HIDHELP`/hidden diagnostics, Toolbox templates, and verified myth-busters.
- [4-Series Console Reference](../crestron-simpl-engineering/references/console-commands-4series.md) — 183 live CP4-R OS commands, `HELP BACNET` (25) + `HELP CRESTIMERENG` (3), 43 live-verified hidden OS commands, Linux/Control Subnet/XiO commands, SSH `*` globbing gotcha, and 3-Series vs 4-Series diff.
- [Crestron Home (`CH` / C-Wolf) Console Reference](../crestron-home-engineering/references/console-commands-crestron-home.md) — mandatory `ENABLEPROGRAMCMD`/`DISABLEPROGRAMCMD` gate, 36 live `CH` subsystems, 9 live `CH API` nodes (plus 11 phantom `CH API` warnings replaced in `@infinitybridge/contracts 4.6.1`), 652 `CH` tree commands, 199 direct commands (107 hidden), and 102 hidden legacy debug loggers.

## Standard Operating Flow

1. Call `ib_proxy_read(action="status")` (if local LAN work is needed) and `ib_fleet_read(scope="processors")` to confirm target identity and online/presence state.
2. Bind target with `ib_session_target(action="set", pid="<uuid>")` (unless pinned via `?pid=`/`?lock=1`).
3. Read current state first (`ib_fleet_read`, `ib_webdriver_read`, `ib_cws_read`, `ib_files_read`, `ib_simpl_read`, `ib_remote_read`, or read-only MCP Resources `infinitybridge://...`).
4. Plan and explain mutations before executing; use `dryRun: true` and optional `preSnapshot`/`preSnapshotPath` on `ib_webdriver_mutate`/`ib_cws_mutate` (or `dryRun: true` on `ib_remote_write`) when validating risky writes, `expectedRevision` on WebDriver and `targets_put` mutations, `confirm`+`confirmCommand` on confirmation-gated CWS ops, and `confirmLoad: true` for SIMPL program loads.
5. Verify post-change state via automatic `readback`/`readbackPath` (or a follow-up read) and report exact outcomes, warnings, `nextAction` hints on error, or async `taskId`/`commandId`.
