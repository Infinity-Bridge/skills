---
name: crestron-home-engineering
version: 1.4.0
license: MIT
compatibility: "Crestron Home OS 4.12+ (standalone API/DTO reference usable without InfinityBridge; live remote automation requires InfinityBridge Cloud MCP ?profile=home)."
description: "Crestron Home OS 4.12+ CWS v2 DTOs, JSON recipes (rooms, devices, scenes, sequences, keypads), confirmation gates, and WebDriver :4490 logic-block commissioning. Use specifically for native Crestron Home programming/API work; for general fleet/project/console/SFTP ops use `infinitybridge-field-ops`."
---

# Crestron Home Engineering

> **Standalone reference:** CWS v2 DTOs, confirmation rules, and WebDriver `:4490` architecture guides can be used as standalone engineering references without InfinityBridge. Live remote processor operations require InfinityBridge Cloud MCP (`?profile=home`).

Use this skill for end-to-end Crestron Home OS (`4.12+`) commissioning, auditing, and automation through the InfinityBridge Cloud MCP (`https://infinity.homecontrol.cl/mcp?profile=home`). For general fleet/project operations use companion skill `infinitybridge-field-ops`; for SIMPL Windows (`.smw`, `.usp`/`.ush`, `.clz`, `.umc`/`.cmc`) use `crestron-simpl-engineering`; for Crestron Construct / CH5 interfaces (`.ch5z`, `.cse2j`/`.chd` contracts, `Csig.*` reserved joins, offline overlay) use `crestron-construct-engineering`; for Ubiquiti UniFi Ethernet/WiFi infrastructure (VLANs, Zone-Based Firewall ports `50001`/`41796`/`49000`/`443`, Crestron DM NAX/NVX AVoIP, and Lutron QSX/RA3 LEAP `8081` & `224.0.37.42` multicast) use `networking` (all distributed in `Infinity-Bridge/skills`).

## Endpoint & Scoping

| URL | Tools | Effect |
|---|---|---|
| `/mcp?profile=home` | `17` | Crestron Home surface (excludes `ib_simpl_read`/`ib_simpl_write`) |
| `/mcp?profile=home&readonly=1` | `7` | Read-only Home tools (`ib_fleet_read`, `ib_proxy_read`, `ib_diagnostics`, `ib_webdriver_read`, `ib_cws_read`, `ib_files_read`, `ib_remote_read`) |
| `/mcp?profile=home&pid=<uuid>&lock=1` | `17` | Locks connection to one processor (`403 target_locked` on cross-`pid` calls) |

`pid` precedence: explicit `pid` arg -> URL `?pid=` -> `ib_session_target` -> `400 target_required`.

## Core Safety & Access Rules

1. **Credentials from env/DPAPI only**: resolve `ibk_` API keys from `INFINITY_API_KEY` or `%USERPROFILE%\.infinitybridge\agent-api-key.dpapi`. Never print, log, or commit keys, passwords, or `Crestron-RestAPI-AuthKey` values.
2. **Project AI write lock with 24h sliding auto-relock (`Standalone AI Access Popup`, human-only)** (AI clients only; human Cloud UI unaffected):
   - Effective read-only: `ai_read_only || ai_writable_until IS NULL || ai_writable_until <= NOW()`.
   - When read-only: all reads (`ib_cws_read`, `ib_webdriver_read`, `ib_files_read`, `ib_remote_read`, safe console) work; mutations (including `ib_remote_write`) fail with `403 project_ai_read_only`.
   - Cloud (`PATCH /api/projects/{id}`) blocks `ibk_` AI clients from modifying `ai_read_only` in **either** direction (`403 project_ai_read_only`); an interactive human `owner`/`admin` locks or unlocks exclusively via the **Standalone AI Access Popup** (removed from Project Settings) in Cloud UI or Proxy GPUI `v0.2.25` (`1..1440` min, max `24h`). Successful MCP writes slide the window forward by 24h automatically.
3. **Direct Cloud transport default**: `ib_cws_read` and `ib_cws_mutate` default to `route="cloud"` over `ConfigureProRelay` (`/api/tunnel/configure`) with **zero Proxy GPUI required**. Pass `route="proxy_lan"` + `lanIp` only for LAN-only targets not reachable via Cloud relay.
4. **Denylist policy & confirmations**: standard CWS v2 edits (~700 `cp.*` commands) run directly when writable. `body` must be a JSON object and `command` must match `body.CommandName` (case-insensitive). **17 high-impact commands** require explicit `confirm: true` + exact `confirmCommand`. **4 categories** are permanently hard-denied. `degradeToConfigurePro` defaults to `false`. See [references/cws-policy-and-confirmations.md](references/cws-policy-and-confirmations.md).
5. **No auto-retry on HTTP `202` (`retrySafe: false`)**: driver deploys and async ops return `202`; poll status instead of retrying.
6. **Strict optimistic concurrency on WebDriver `:4490`**: `ib_webdriver_mutate` always sends `X-IB-Strict-Revision: 1` and injects `expectedRevision` into plain-object bodies. On `409`, re-read and retry with the fresh revision.
7. **Protected SFTP paths & subordinate credentials**: `ib_files_read`/`ib_files_write` hard-deny `Data/ThirdParty/InfinityBridge`, `InfinityBridgeIpc`, and `.gateway-*`. Subordinate SSH/SFTP targets (`ib_diagnostics`, `ib_console_write`, `ib_files_read`, `ib_files_write`) support `targetId` + `credentialMode: "primary" | "org-chdevice" | "saved"` (+ `credentialId` UUID server-side, zero plaintext secrets).
8. **Subordinate LAN remote relay, IP-range scan & Unified Remote Discovery UI (`ib_remote_read` / `ib_remote_write`)**: `discover_crestron` (Ethernet/Cresnet/IP Table), `ip_scan` (`POST /api/processors/{pid}/network/ip-scan`, read-only even when locked, requires `capabilities.ipScan` on `InfinityBridge.Remote >= 0.0037.0000` / `Main >= 0.0087.0000`, mutually exclusive RFC1918 `cidr` or `{ startIp, endIp }` max `254` hosts `/24`, `1..8` ports default `[22, 80, 443, 4490, 41794, 41795]`, 4-Series concurrency `8`, `48 KiB` cap, `409 ip_scan_in_progress` / `501 ip_scan_unsupported`), `targets` / `targets_put` (RFC1918 literal IPs only, `expectedRevision`, `dryRun`; also MCP Resource `infinitybridge://processor/{pid}/targets`), `http_get` / `http_request` (TOFU `tlsPinSha256`; `409 tls_cert_untrusted` returns observed SHA-256 fingerprint with zero HTTP bytes sent), and bounded `tcp_probe` / `tcp_exchange` (`<= 16 KiB` payload, `<= 64 KiB` response). Chain `ip_scan` -> `targets_put` -> `http_get`/`tcp_probe`/SSH/SFTP. Interactive UI counterparts: Cloud `ProcessorRemoteIpScanPanel` (with 1-click Target Registration) and Proxy GPUI `v0.2.25` `RemotePage` (Remote IP Scan + Private LAN Browser quick open).
9. **Zero Auth-Retry Circuit-Breaker & Persistent SSH/SFTP Pooling (`retrySafe: false`)**:
   - **Zero auth-retry across SSH, SFTP, CTP, CWS WSS `:49000`, and `ib_remote_*`:** on `401 authentication_failed`, `409 credential_auth_locked`, `429 target_auth_cooldown`, `409 ssh_password_expired`, or target HTTP `401`/`403`, **STOP IMMEDIATELY**. Cloud eliminates `CTP -> SSH` double-auth attempts on invalid password; never retry in a loop, never cycle `credentialMode` (`primary` -> `org-chdevice` -> `saved`), and never guess `credentialId` UUIDs (Crestron 4-Series PAM/sshd, Lutron QSX 3-min lockout, DoorBird, and AV web UIs lock out after 3–5 failed logins). Escalate to the human operator to update/verify credentials in Cloud Device Credentials Vault.
   - **Persistent SSH Shell Pool (`90s` idle TTL), Persistent SFTP Session Pool (`120s` idle TTL) & `commands: [...]` batching:** Cloud serializes console/SFTP access strictly per `(pid, targetId)` FIFO (`maxConcurrent = 1`). Whenever running multiple console commands on a processor or subordinate target, **always batch via `commands: [...]` (`1..16`)** in one `ib_diagnostics(action="console")` or `ib_console_write` call — never fire parallel or iterative single-command console/SFTP storms.

## End-to-End Crestron Home Workflow

1. **Discover & pin target**: call `ib_fleet_read(scope="processors")` to confirm UUID, model (`CP4-R`/`MC4-R`), Home OS version (`>= 4.12.0`), and `ai_read_only` state. Bind with `ib_session_target(action="set", pid="<uuid>")` (unless pinned via `?pid=`/`?lock=1`).
2. **Audit via direct Cloud CWS v2 (`route="cloud"`)**:
   - Fast health sweep (8 domains in 1 tunnel session, ~2.5s): `ib_cws_read(preset="audit", summaryOnly=true)`.
   - Single-tunnel control-system health (`ServerVersionInfo` + `processorInformation`/`Network`/`SoftwareUpdate`/sanitized `userAccounts` + `getAvailableLogs`): `ib_cws_read(preset="system_health")`.
   - Targeted presets: `device_capabilities`, `drivers` (optional `query`), `backups` (auto-discovers `controlSystem` device), `programming_summary`, plus domain presets `rooms_and_devices`, `media_and_climate`, `scenes_and_sequences`, `network_and_updates`, and `oobe_readiness`. Read the live CWS policy catalog via MCP Resource `infinitybridge://cws/catalog` (or run guided prompt `commission_home_room_and_logic`).
   - WebDriver state (InfinityBridge Main `:4490`): `ib_webdriver_read` presets `config_export`, `entities_export`, `lutron_overview`, `ir_overview`, `integrations_overview`, `logic_overview`, `custom_tiles_overview`, `thermostats_overview`, `vacation_away_overview`, `dsc_overview`, `cctv_overview`, `health_snapshot`.
3. **Mutate & verify**:
   - Native Crestron Home config: `ib_cws_mutate` with optional `dryRun: true` (validates gates/path/body without executing), optional `preSnapshot` / `preSnapshotPath`, `waitForEvent` (`waitEventTimeoutMs: 1000..30000`, server-side Cloud vault WSS `:49000` auth returning `eventAuthenticated: true|false` with zero credential/token leakage), and automatic post-write `readback` / `readbackPath`. Always treat HTTP readback (`Error === null` + verified state) as authoritative.
   - Logic blocks, Organizer rooms, Lutron QSX, IR thermostats, `.ir` binaries: `ib_webdriver_mutate` with `expectedRevision`, optional `dryRun: true`, `preSnapshot` / `preSnapshotPath`, and automatic `readback` / `readbackPath`.
   - Third-party driver updates: `ib_driver_deploy` (`cloud_release` | `proxy_install` | `proxy_sideload_dev`) or `/user/ThirdPartyDrivers/Import` + CWS local driver refresh/swap.
4. **Recover or escalate**:
   - Safe console diagnostics: `ib_diagnostics(action="console")` (works on read-only projects). For direct SSH Crestron Home (`CH` / `PYNG` / `CCD*`) diagnostics, remember `ENABLEPROGRAMCMD` is required (and always restore `DISABLEPROGRAMCMD` afterward) — see [references/console-commands-crestron-home.md](references/console-commands-crestron-home.md).
   - Operational commands (`ai_read_only=false`): `ib_console_write` (`REBOOT`, `ERRLOG CLEAR`, `CH API ...`, `CH LOGGER ...`, `COMPACT`).
   - Permanently forbidden ops or uncertified OS (`< 4.12.0`): open desktop Configure Pro with `ib_configure_pro_open`.

## References

- [references/oobe-and-commissioning.md](references/oobe-and-commissioning.md) — Verified OOBE & initial commissioning contract (call order, exact endpoints/DTOs, `chdevice`/`clientdevice`, dealer info validation rules, and post-setup readbacks).
- [references/cws-v2-wire-facts-and-domains.md](references/cws-v2-wire-facts-and-domains.md) — Direct Cloud CWS v2 transport, presets, verified OS `4.012.0194` wire facts & pitfalls, Domain A–F recipes, and error recovery.
- [references/cws-v2-json-recipes.md](references/cws-v2-json-recipes.md) — Exact DTOs and end-to-end JSON request/response examples (rooms, device assignment, scenes, sequences, keypad buttons, audio/media, climate, backup/restore, system health).
- [references/cws-policy-and-confirmations.md](references/cws-policy-and-confirmations.md) — Human-only Standalone AI Access Popup + 24h sliding auto-relock, denylist architecture, all 17 confirmation-required commands, permanently forbidden commands, and Configure Pro handoff rules.
- [references/home-webdriver-drivers-and-ops.md](references/home-webdriver-drivers-and-ops.md) — WebDriver `:4490` API & 9 Logic Blocks, Lutron/IR workflows, SFTP/FileOps protected paths, local driver refresh/swap lifecycle, and operational console (`409 ssh_password_expired`).
- [references/console-commands-crestron-home.md](references/console-commands-crestron-home.md) — Complete Crestron Home (`CH` / `PYNG` / C-Wolf) Console Command Reference: mandatory `ENABLEPROGRAMCMD`/`DISABLEPROGRAMCMD` gate, 36 live `CH` subsystems, 9 live `CH API` nodes (plus 11 phantom `CH API` warnings replaced in `@infinitybridge/contracts 4.6.1`), 652 `CH` tree commands, 199 direct C-Wolf commands (107 hidden), and 102 hidden legacy debug loggers. *(For underlying 4-Series Linux OS commands, see [console-commands-4series.md](../crestron-simpl-engineering/references/console-commands-4series.md).)*
