# Projects and Onboarding

Use this reference when creating/updating projects, auditing fleet readiness, or onboarding Crestron Home / SIMPL processors.

## Listing, Creating & Managing Projects (`ib_fleet_read` / `ib_projects_write`)

1. Call `ib_fleet_read(scope="projects")` (and `scope="project_categories"` for valid category IDs) to inspect existing projects, processor counts, and equipment counts.
2. Call `ib_fleet_read(scope="project", projectId=...)` to verify assigned processors before modifying metadata.
3. Call `ib_projects_write(action="create", name=..., categoryId=..., ...)` with optional `contacts`, `address`, `notes`, and an `idempotencyKey` to avoid duplicates on retry.
4. Call `ib_projects_write(action="update", projectId=..., ...)` to edit `address`, `notes`, or `contacts` only (`PATCH /api/projects/{id}` rejects `name` and `categoryId`).
5. **Expanded project & fleet management actions (`ib_projects_write`, requires `ai_read_only = false` + explicit `confirm` where applicable):**
   - `update_processor` — update processor metadata/assignment fields.
   - `assign_license` / `unassign_license` — manage processor license entitlements (inspect first via `ib_fleet_read(scope="licenses")` and `scope="processor_entitlements"`).
   - `set_telemetry_policy` — update telemetry settings (inspect first via `ib_fleet_read(scope="telemetry_policy")`).
   - `refresh_inventory` — trigger a project inventory refresh.
   - `verify_device_credential` — trigger server-side credential verification without exposing secrets. **Zero auth-retry rule (`retrySafe: false`):** if verification or any SSH/SFTP/console/remote call returns `401 authentication_failed`, `409 credential_auth_locked`, `429 target_auth_cooldown`, `409 ssh_password_expired`, or target HTTP `401`/`403`, **STOP immediately** — never retry `verify_device_credential` in a loop, never cycle `credentialMode`, and never guess `credentialId` UUIDs. Inspect `ib_fleet_read(scope="device_alarms")` / `scope="device_credentials_status"` and escalate to the human operator to update/verify the credential in Cloud Device Credentials Vault (saving updated credentials reactively clears the circuit-breaker lock and resolves vault alarms without lockout risk).
   - `device_hardware_operation` — invoke governed device hardware actions (confirm target and check `project_inventory_actions` first).
6. For destructive removal, call `ib_project_delete` **only after explicit user confirmation** with `confirm: true` **and** exact `confirmName` (plus optional `deleteProgramBackups` / `expectedProcessorCount`).

### Additional `ib_fleet_read` Scopes (MCP v1.2.0)

| Scope | Purpose & Bounds |
|---|---|
| `project_categories`, `cloud_status` | Organization project categories and Cloud service/relay status |
| `licenses`, `processor_entitlements`, `processor_agents` | Org license pool, per-processor entitlements, and connected agents |
| `telemetry_policy`, `infinity_adm_status` | Processor/org telemetry policy and Infinity ADM status |
| `check_mac`, `claim_status` | Pre-onboarding MAC lookup and processor claim readiness |
| `provisioning_defaults`, `device_credentials_status` | Non-secret provisioning defaults and credential status metadata (never returns secrets; `/reveal` remains permanently hard-denied) |
| `device_alarms`, `project_inventory_actions` | Active device alarms and available inventory actions |
| `device_events`, `project_inventory_events` | **Bounded SSE snapshots** (`durationMs`, `maxEvents`) — never unbounded streams |
| `program_backups`, `project_storage` | Project-level program backup archive list and storage usage |
| `project_health_sweep` | **Bounded multi-processor sweep** (`maxProcessors`) across a project |

> For cache-friendly read-only lookups (0 Postgres polling, respects `?lock=1`), clients can also read MCP Resources `infinitybridge://fleet/processors`, `infinitybridge://processor/{pid}/summary`, `infinitybridge://processor/{pid}/config-export`, `infinitybridge://processor/{pid}/targets`, and `infinitybridge://project/{projectId}/inventory` (plus `infinitybridge://cws/catalog`), or invoke guided prompts `audit_processor_health`, `diagnose_network_and_ipt`, and `audit_project_inventory_and_alarms`.

## Processor Discovery & Target Selection

- **Cloud fleet**: call `ib_fleet_read(scope="processors")` or `ib_fleet_read(scope="processor", pid=...)`. Check:
  - `presenceStatus`: `"online" | "offline" | "unverified"`
  - `product`: `"home-driver" | "simplaccess"`
  - `cloudEligible`, `canUseConfigureProxy`, `driverVersion`, `firmwareVersion`
  - `connectionEpoch`: required when dispatching diagnostic console or driver updates.
- **Local LAN discovery & diagnostics**: call `ib_proxy_read(action="lan_discover")`, `ib_proxy_read(action="lan_probe", ip=...)`, or `ib_proxy_read(action="lan_diagnostics", ...)` (Proxy Agent op `lan.diagnostics` on `@infinitybridge/contracts` `4.6.1`, introduced in `4.5.0`: probes whitelisted LAN ports `[22, 443, 4490, 49000]` with latency + TLS cert SHA-256 fingerprint on `:443`/`:4490`, plus read-only staged `.pkg` metadata). Routes through the user's connected InfinityBridge Proxy GPUI (`v0.2.25`) over `/api/ws/proxy-agent`.
- Always confirm target identity (project name, processor name, MAC, model, IP) before switching write targets with `ib_session_target(action="set", pid=...)` (note: if the connection uses `?lock=1&pid=<id>`, switching targets returns `403 target_locked`).
- When present in Cloud API responses, `ib_fleet_read(scope="processor")` / `ib_fleet_read(scope="project")` surface non-secret `ibAdminStatus` (with sensitive keys stripped) and boolean `provisioningDefaultsConfigured`. If absent from the API payload, MCP omits those keys rather than synthesizing defaults.

## Remote LAN Discovery, Subordinate Targets & Relay (`ib_remote_read` / `ib_remote_write`, MCP v1.3.0 / v1.4.0)

Both Crestron Home (`home-driver`) and `SIMPLAccess` processors support unified remote LAN discovery, bounded IP-range scanning, and subordinate target relay through Cloud without needing a local Proxy GPUI:

| Tool & Action | Backend Endpoint | Purpose & Guardrails |
|---|---|---|
| `ib_remote_read` `discover_crestron` | `POST /api/processors/{pid}/sftp/discover` | Read-only discovery of Ethernet Crestron devices, Cresnet devices, and IP Table entries (`includeEthernet?`, `includeCresnet?`, `includeIpTable?`, `timeoutMs?` `1..15000`; auto-attaches `x-processor-connection-epoch`). Works on both Home & `SIMPLAccess`. |
| `ib_remote_read` `ip_scan` | `POST /api/processors/{pid}/network/ip-scan` | Read-only RFC1918 IPv4 CIDR/range TCP port scanner (works even on `ai_read_only = true` projects; requires processor capability `"ipScan"` — returns `501 ip_scan_unsupported` otherwise). Mutually exclusive `cidr` (e.g. `172.16.105.0/24`) OR `{ startIp, endIp }`, max `254` hosts (`/24`), `1..8` ports (default `[22, 80, 443, 4490, 41794, 41795]`), `perProbeTimeoutMs` `250..3000` (default `800`), `totalTimeoutMs` `2000..30000` (default `20000`). |
| `ib_remote_read` `targets` | `GET /api/processors/{pid}/targets` | Lists registered subordinate LAN targets, current `revision`, `delivery`, and `capabilities` (also readable via MCP Resource `infinitybridge://processor/{pid}/targets`). |
| `ib_remote_read` `http_get` | `POST /api/processors/{pid}/targets/{targetId}/request` (`GET\|HEAD`) | Read-only HTTP/HTTPS fetch through the processor (`path`, `headers?`, `protocol?`, `tlsPinSha256?`, `responseEncoding: utf8\|base64`). Keeps `rejectUnauthorized: true` by default; untrusted/self-signed certs fail closed with `409 tls_cert_untrusted` returning observed `{ fingerprintSha256, subject, issuer, validTo }` (zero HTTP bytes sent). Re-run with exact 64-hex `tlsPinSha256` for TOFU pinning (`409 tls_pin_mismatch` on mismatch). |
| `ib_remote_read` `tcp_probe` | `POST /api/processors/{pid}/targets/{targetId}/tcp` (`action: "probe"`) | Read-only TCP reachability + `latencyMs` + optional passive banner (`readBanner?`, `bannerTimeoutMs?` `100..1500`, `timeoutMs?` `500..10000`) across target protocols `tcp \| http \| https \| ssh \| sftp`. |
| `ib_remote_write` `targets_put` | `PUT /api/processors/{pid}/targets` | Requires `ai_read_only = false`. Updates subordinate LAN targets (**RFC1918 literal IPs only**), using `expectedRevision` (auto-fetched if omitted) and optional `dryRun: true`. |
| `ib_remote_write` `http_request` | `POST /api/processors/{pid}/targets/{targetId}/request` (`POST\|PUT\|PATCH\|DELETE`) | Requires `ai_read_only = false`. Mutating HTTP/HTTPS request with optional `tlsPinSha256` TOFU pin and `dryRun: true`. |
| `ib_remote_write` `tcp_exchange` | `POST /api/processors/{pid}/targets/{targetId}/tcp` (`action: "exchange"`) | Requires `ai_read_only = false` and `protocol === "tcp"`. Sends bounded `payloadText` / `payloadBase64` (`<= 16 KiB`) and reads bounded response (`maxResponseBytes` `1..65536`, `<= 64 KiB`, `timeoutMs` `500..10000`, `dryRun?`). |

### Remote IP-Range Scanner (`ip_scan`) Limits, Errors & Workflow Chaining

- **Hard RFC1918 & resource limits (`@infinitybridge/contracts` `4.6.1`):**
  - Strictly literal dotted-decimal IPv4 inside RFC1918 (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`). Hard-rejects hostnames, leading zeros, IPv6, loopback (`127.0.0.0/8`), link-local (`169.254.0.0/16`), multicast (`224.0.0.0/4`), `0.0.0.0/8`, public IPs, `startIp > endIp`, and network/broadcast-only ranges (`/31` or single-host `.0`/`.255`).
  - Max **`254` hosts** (`/24`), **`1..8` deduplicated ports** (`1..65535`, default `[22, 80, 443, 4490, 41794, 41795]`), `perProbeTimeoutMs: 250..3000` (default `800`), `totalTimeoutMs: 2000..30000` (default `20000`).
  - **1 concurrent scan per processor** (Cloud Valkey distributed lock + processor exclusive guard -> `409 ip_scan_in_progress` / `gateway_scan_already_running`).
  - **Platform concurrency:** `4` workers on 3-Series (`CF 3.5`) and `8` workers on 4-Series (`.NET 4.7.2`), reported in `platformConcurrency`.
  - **Result frame cap:** `48 KiB` (`49152` bytes); sets `truncated: true` if `totalTimeoutMs` expires or the payload cap is reached. Client abort/timeout sends `ip-scan-cancel` and closes the discovery channel cleanly.
- **Error codes:** `400` RFC1918/range/port/timeout validation rejection codes (validated client-side before dispatch as well), `409 ip_scan_in_progress` (scan already running on `pid`), `501 ip_scan_unsupported` (processor driver/firmware lacks `"ipScan"` capability).
- **Recommended end-to-end chaining:**
  1. Discover active LAN hosts and open ports with `ib_remote_read(action="ip_scan", cidr="172.16.105.0/24")` (requires `capabilities.ipScan`: `InfinityBridge.Remote >= 0.0037.0000` / `Main >= 0.0087.0000` or `InfinityBridge.SimplAccess >= 0.8.0.0`) and/or Crestron Ethernet/Cresnet/IP Table via `action="discover_crestron"`.
  2. Register selected RFC1918 hosts as subordinate targets with `ib_remote_write(action="targets_put", dryRun=true)` then live `targets_put` (`expectedRevision`).
  3. Inspect or operate registered targets via `ib_remote_read(action="http_get" | "tcp_probe")`, `ib_remote_write(action="http_request" | "tcp_exchange")`, or subordinate SSH/SFTP (`ib_diagnostics`, `ib_console_write`, `ib_files_read`, `ib_files_write` with `targetId` + `credentialMode`).
- **Unified Remote Discovery UI (interactive operator workflows):**
  - **InfinityBridge Cloud UI:** `ProcessorRemoteIpScanPanel` exposes Remote IP-Range Scan (gated on `capabilities.ipScan`, with CIDR/range validation and cancel) plus **1-click Target Registration** directly from discovered hosts.
  - **InfinityBridge Proxy GPUI (`v0.2.25`):** `RemotePage` provides a unified **Crestron Discovery | Remote IP Scan** view with real abort/cancel, Copy IP, SSH/SFTP launch, and **Private LAN Browser** quick open for discovered HTTP/HTTPS endpoints.

## Health & Onboarding Verification

1. **CWS v2 system health & OOBE readiness (1 tunnel session each)**: call `ib_cws_read(preset="system_health")` to read `ServerVersionInfo`, `controlSystem` property groups (`cp.processorInformation*`, `cp.processorNetwork*`, `cp.processorSoftwareUpdate*`, sanitized non-secret `cp.userAccounts*`), and `cp.processorOperations:getAvailableLogs` (or `auditDomains=["system_info", "logs"]`). For onboarding checks, call `ib_cws_read(preset="oobe_readiness")` and `ib_cws_read(preset="network_and_updates")`.
2. **WebDriver health & integrations snapshot**: call `ib_webdriver_read(preset="health_snapshot")` or `ib_webdriver_read(preset="integrations_overview")` (`summaryOnly=true` by default) to inspect status/counts across all 11 integrations (Lutron, DSC, RainBird, DoorBird, Hikvision, Dahua, PowerView, Bond, IR, Native Shades, and discovered `mode.vacation` components) in one bounded call.
3. **Backup & fleet readiness**: call `ib_cws_read(preset="backups")` before any firmware, network, or topology change, and `ib_fleet_read(scope="project_health_sweep", projectId=..., maxProcessors=...)` for a bounded project-wide check.

## Sanitized Configuration Export & Inventory

- Use `ib_fleet_read(scope="project_inventory", projectId=...)` to inspect Cloud project inventory.
- Use `ib_webdriver_read(preset="config_export")` or `ib_webdriver_read(preset="entities_export")` to pull a sanitized processor export (`GET /api/system/config/export?section=config|entities&offset=&limit=`).
- Each export page stays strictly under the Cloud proxy gzip ceiling (`< 184 KiB`). Use the queue's auto-pagination rather than requesting monolithic payloads.
- Credential reveal endpoints (including device `/reveal`, `/api/organizations/provisioning-defaults/reveal`, and `/api/projects/{id}/provisioning-defaults/reveal`) are permanently blocked by MCP and Cloud policy (`403 forbidden_reveal`).

## Org Provisioning Defaults & Project Overrides

- Organizations can configure default Crestron Home OOBE settings (dealer/support metadata, `chdevice` common device password, `clientdevice` UI password, optional `advanceduser` password, 6-digit `globalPincode`, `timezoneId`, `latitude`/`longitude`, and `myCrestronCollectionEnabled`).
- Individual projects may define optional nullable **project overrides**; non-null project values take precedence over org defaults when resolving effective settings or authenticating subordinate SSH/SFTP targets across both Crestron Home and `SIMPLAccess` via server-side `credentialMode` (`"primary" | "org-chdevice" | "saved"`, plus `credentialId` UUID when `"saved"`).
- Applied account credentials (`chdevice`, `clientdevice`, `advanceduser`) are stored in Cloud's encrypted vault alongside `IBAdmin` without replacing `IBAdmin` as the processor's primary credential.
- **Auth circuit-breaker & vault alarm handling (`409 credential_auth_locked` / `429 target_auth_cooldown`):** if a vaulted credential or org/project override fails authentication, Cloud trips the auth circuit-breaker (`retrySafe: false`) so repeat requests fail fast with zero network packets sent to the device. Never loop or cycle `credentialMode` (`primary` -> `org-chdevice` -> `saved`) to probe passwords; report the alarm/status to a human operator so they can update credentials in Cloud Device Credentials Vault (or provisioning defaults), which reactively clears the lockout state.
- MCP/AI clients can never call `/reveal` on org defaults or project overrides; human `owner`/`admin`/`member` sessions use audited `Cache-Control: no-store` reveal in Cloud UI or Proxy GPUI.
