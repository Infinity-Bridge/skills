# IR Thermostats & Processor File Operations (`ib_webdriver_*`, `ib_files_read`, `ib_files_write`)

Covers:
1. **InfinityBridge.Main IR Thermostat API** (`/api/irthermostat/*`), operated via **`ib_webdriver_read` (`preset: "ir_overview"`)** and **`ib_webdriver_mutate`** (`bodyBase64` + `contentType` for `.ir` binary uploads), plus room assignment via Organizer and exact error codes.
2. **Server-side SFTP/FileOps** (**`ib_files_read` / `ib_files_write`** — Persistent SFTP Session Pool (`120s` idle TTL), anti-lockout zero auth-retry, and `PROTECTED_REMOTE_PATH_PREFIXES`).

---

## 1. IR Thermostat Integration (via `ib_webdriver_read` / `ib_webdriver_mutate`)

All `/api/irthermostat/*` endpoints below are allowlisted through the Cloud HTTP proxy.

### 1.1 IR File Management (`/api/irthermostat/files`)

| Action | Method & Path | Payload / Query | Success | Errors |
|---|---|---|---|---|
| `list_files` | `GET /api/irthermostat/files` | Optional query `filename`, `type` | `200` `{ files: [...] }` | — |
| Get file | `GET /api/irthermostat/files/{fileId}` | `fileId` must be a UUID | `200` file JSON | `400`, `404` |
| `upload_ir` | `POST /api/irthermostat/files?fileName=<name>.ir` | Raw binary bytes (`contentType: "application/octet-stream"`, passed as `bodyBase64` to `ib_webdriver_mutate`). `fileName` ≤ 128 chars, ends with `.ir`, no `/`, `\`, or `..`. | `201` file JSON | `400` bad name, `409` already exists, `413` too large |
| `replace_ir` | `PUT` or `POST /api/irthermostat/files/{fileId}/content` | Optional `?fileName=<name>.ir` + raw bytes. **Blocked if file is referenced by any thermostat.** | `200` file JSON | `400`, `404`, `409` (`"IR file is in use"`), `413` |
| Download | `GET /api/irthermostat/files/{fileId}/download` | — | `200` binary + `ETag: "<sha256>"` | `404`, `409` |
| `delete_ir` | `DELETE /api/irthermostat/files/{fileId}` | **Blocked if referenced by any thermostat.** | `200` `{"deleted":true}` | `400`, `404`, `409` (`"IR file is in use"`) |

File JSON fields include: `id`/`fileId`, `originalName`/`fileName`, `storedName`, `sizeBytes`, `sha256`, `createdUtc`, `parseSucceeded`, `parseError`, `commandCount`, `hasOff`, `detectedUnit` (`"C"`/`"F"`/`null`), `detectedMinSetpoint`, `detectedMaxSetpoint`, `supportedModes`, `supportedFanSpeeds`, `completeMatrix`, `missingState`, `unrecognizedCount`, `unrecognizedCommands` (top 10), `ambiguousStates` (top 10), `inUse`, `contentType`.

### 1.2 Ports & Matrix Inspection

- **`list_ports`**: `GET /api/irthermostat/ports` → `200` `{ ports: [...] }`  
  Key fields: `portId` (`"<deviceId>:<portNumber>"`, positive integers), `hardwareKey`, `deviceId`, `portNumber`, `name`, `address`, `isProcessor`, `deviceModel`, `deviceName`, `deviceAlias`, `deviceIpAddress`, `deviceSerialNumber`, `available`, `hardwareAvailable`, `inUse`, `occupiedBy`, `externalOccupiedBy`, `ownerControllerIds`.
- **`inspect_ir`**: `POST /api/irthermostat/inspect`  
  Body:
  ```json
  {
    "outputs": [{ "portId": "12:1", "fileId": "<uuid>" }],
    "controllerId": "<optional existing id>",
    "supportedModes": ["Off", "Heat", "Cool", "Auto"],
    "supportedFanSpeeds": ["Auto", "Low", "Medium", "High"]
  }
  ```
  Rules: `1..MaximumOutputs` entries in `outputs`; do **not** mix `outputs` with legacy top-level `portId`/`fileId`. Returns `200` with `completeMatrix`, `missingState`, `error`, `unit`, `minSetpoint`, `maxSetpoint`, `defaultSetpoint`, `range` (`{ min, max, step: 1, scale }`), `availableModes`, `availableFanSpeeds`, `supportedModes`, `supportedFanSpeeds`, `unrecognizedCount`, `unrecognizedCommands`, `ambiguousStates`, and per-output `outputs[]`.  
  Errors: `400` (invalid port/UUID/capability/duplicate port), `404` (`IR file not found` / `IR thermostat not found`), `409` (port linked/unavailable/occupied). Output errors include `{ error, portId, outputIndex }`.

### 1.3 Thermostat CRUD, Enable/Disable & Commands

- **`list_thermostats`**: `GET /api/irthermostat/thermostats` (or `/api/irthermostat/state`) → `200` `{ enabled, thermostats: [...] }`.
- **`enable` / `disable`**: `POST /api/irthermostat/enable` | `POST /api/irthermostat/disable` → `200` `{ enabled, thermostats: [...] }`.
- **`create_thermostat`**: `POST /api/irthermostat/thermostats` → `201` thermostat JSON.  
  - **Forbidden fields:** do **not** send `unit`, `minSetpoint`, or `maxSetpoint` — all three are auto-derived from the `.ir` file(s) (`400` if supplied).
  - Fields: `outputs` (required), optional `name`, `supportedModes`, `supportedFanSpeeds`, `currentSetpoint` (whole degree in detected range), `scheduleEnabled` (bool), `snoozeEnabled` (bool; effective only when `scheduleEnabled === true`), `showInSummary` (bool).
  - Returns `400` on incomplete IR matrix, parse error, or invalid setpoint; `404` on missing file; `409` on port/binding conflict.
- **`update_thermostat`**: `PATCH` or `PUT /api/irthermostat/thermostats/{controllerId}` → `200` thermostat JSON (same forbidden derived fields; changing `outputs` resets `supportedModes`/`supportedFanSpeeds` unless resent).
- **`delete_thermostat`** (`destructiveHint: true`): `DELETE /api/irthermostat/thermostats/{controllerId}` → `200` `{"deleted":true}` (`404` if missing).
- **`command`**: `POST /api/irthermostat/thermostats/{controllerId}/command` → `200` thermostat JSON.  
  Canonical commands & parameters:
  - `setMode` (alias `mode`): `{ command: "setMode", mode: "Off"|"Heat"|"Cool"|"Auto" }` (or `value`)
  - `setFanSpeed` (alias `fanSpeed`): `{ command: "setFanSpeed", fanSpeed: "Auto"|"Low"|"Medium"|"High" }` (or `value`)
  - `setHeatSetpoint` / `setCoolSetpoint` / `setAutoSetpoint` (aliases `heatSetpoint`/`coolSetpoint`/`autoSetpoint`, plus `setpoint`/`temperature` resolving from active mode): `{ command: "...", setpointTemperature: <int> }` (also accepts `setpoint`, `temperature`, `value`)
  - Errors: `400` (unsupported command/mode/fan/out-of-range setpoint), `404` (component missing), `409` (partial/failed IR transmission — includes `sentOutputCount`, `totalOutputCount`, and per-output `transmissionState`/`transmissionError`).

### 1.4 Room Assignment Workflow (Organizer)

When creating a thermostat with a room target, assign it via `ib_webdriver_mutate` using the Cloud-allowlisted Organizer endpoints:
1. `GET /api/organizer/locations` — resolve `roomId` (positive integer) from `roomName`.
2. `POST /api/organizer/components/{controllerId}/assignment` — assign the created thermostat controller ID to the resolved room.
3. Read back `GET /api/organizer/components/{controllerId}/assignment?roomId=<id>` or thermostat `chRoomPath` / `roomSyncStatus` to confirm placement.

---

## 2. Processor File Operations & SFTP (`ib_files_read`, `ib_files_write`)

### 2.1 Session & Security Model

- `ib_files_read` / `ib_files_write` reuse Cloud's **Persistent SFTP Session Pool (`120s` idle TTL)** backed by vaulted credentials via `POST /api/processors/{pid}/sftp/session`:
  ```json
  {
    "targetId": "self",
    "credentialSelection": { "mode": "primary" },
    "nativeProtocol": "sftp"
  }
  ```
- **Strict serialization & anti-storm reuse:** pooled SFTP sessions are scoped strictly per tenant/target and enforce per-`(pid, targetId)` FIFO serialization (`maxConcurrent = 1`). Consecutive file operations (`list`, `stat`, `storage`, `download`, `upload`, `mkdir`, `rename`, `delete`) reuse the warm session within the `120s` idle TTL rather than spawning parallel SSH/SFTP storms against 3-Series/4-Series processors. Direct raw REST callers that manually create a non-pooled session must still close it in `finally` via `DELETE /api/processors/{pid}/sftp/session` with `x-sftp-session`.
- **Subordinate SSH/SFTP target credentials (both Crestron Home & `SIMPLAccess`):** `ib_files_read`, `ib_files_write`, `ib_diagnostics`, and `ib_console_write` accept an optional subordinate `targetId` plus `credentialMode: "primary" | "org-chdevice" | "saved"` (and `credentialId` UUID when `credentialMode === "saved"`). Cloud resolves vaulted credentials strictly server-side with **zero plaintext secrets** exposed to AI/MCP clients.
- **Unified subordinate target registry:** manage registered subordinate LAN targets across both Crestron Home and `SIMPLAccess` via `ib_remote_read(action="targets")` / `ib_remote_write(action="targets_put")` (`GET`/`PUT /api/processors/{pid}/targets`, RFC1918 literal IPs only) or MCP Resource `infinitybridge://processor/{pid}/targets`; use `ib_files_read(action="targets")` (`GET /api/processors/{pid}/sftp/targets`) to inspect SFTP-capable targets and `binary.v2` capabilities.
- Every file call passes header `x-sftp-session: <sessionId>`.
- **Zero Auth-Retry & Device Lockout Protection (`retrySafe: false`):** auth/lockout errors mapped by the backend include `401 authentication_failed`, `409 credential_auth_locked`, `429 target_auth_cooldown`, `409 ssh_password_expired`, `409 native_session_required`, `403 forbidden`, `409 ssh_host_key_untrusted`, `426 binary_upgrade_required`, `503 processor_offline`, and `502 native_connection_failed`. On `401 authentication_failed`, `409 credential_auth_locked`, `429 target_auth_cooldown`, or `409 ssh_password_expired`, **STOP IMMEDIATELY** — never retry in a loop, never cycle `credentialMode` (`primary` -> `org-chdevice` -> `saved`), and never guess `credentialId` UUIDs (Crestron 4-Series PAM/sshd locks out accounts/IPs after 3–5 failed attempts). Escalate to the human operator to update/verify credentials in the Cloud Device Credentials Vault.
- Never expose or log vaulted passwords or session secrets.

### 2.2 `PROTECTED_REMOTE_PATH_PREFIXES` (Hard-Denied)

Defined by the InfinityBridge FileOps contract (`isProtectedRemotePath()`):
- `Data/ThirdParty/InfinityBridge`
- `/Data/ThirdParty/InfinityBridge`
- `InfinityBridgeIpc`
- `/InfinityBridgeIpc`

Case-insensitive segment-prefix matching normalizes `\` → `/` and resolves `.` / `..`. Mutations targeting protected prefixes or `.gateway-*` internal files **must fail closed** with `403` / `PROTECTED_PATH`.  
*(Exception in contracts: orphaned upload staging files matching `.ibupload-<hex>.ibpart` or `.gateway-gpui-<hex>.ibpart` **outside** protected prefixes may be deleted for cleanup.)*

### 2.3 File Operation Contract (`POST /api/processors/{pid}/file-operations`)

| Tool & Action | Backend Path / Behavior | Bounds & Notes |
|---|---|---|
| `ib_files_read` `targets` | `GET /api/processors/{pid}/sftp/targets` | Lists authorized SFTP targets and capabilities (`binary.v2`). |
| `ib_files_read` `list` | `GET /api/processors/{pid}/sftp/list` | Directory listing for target path. |
| `ib_files_read` `stat` | `GET /api/processors/{pid}/sftp/stat` | Entry metadata & `entryVersion` for optimistic concurrency. |
| `ib_files_read` `storage` | `GET /api/processors/{pid}/sftp/storage` | Storage free/used metrics. |
| `ib_files_read` `download` | `POST .../file-operations` (`kind: "download"`) → `GET .../{operationId}/download` | Bounded to **≤ 512 KiB** in MCP (`encoding: "utf8" \| "base64"`). |
| `ib_files_write` `upload` | `POST .../file-operations` (`kind: "upload"`) → `upload` | Accepts `contentBase64` or `contentText` (**≤ 16 MiB** in MCP; platform cap 512 MiB). Supports `expectedVersions` (`destination` + `content` SHA-256) and `namePolicy: "keep_both"`. |
| `ib_files_write` `mkdir` | `POST .../file-operations` (`kind: "mkdir"`) | Creates directory; denied on protected paths. |
| `ib_files_write` `rename` | `POST .../file-operations` (`kind: "move"`) | Source & destination checked against `PROTECTED_REMOTE_PATH_PREFIXES`. |
| `ib_files_write` `delete` | `POST .../file-operations` (`kind: "delete"`) | `destructiveHint: true`; denied on protected paths. |

Async states: `queued` / `waiting_resource` (`202`), `admitted` (`201`), `transferring`, `confirming`, `cancel_requested`, `cancelled`, `completed`, `failed`, `unknown` (never blindly replay an `unknown` mutation ACK).

### 2.4 Common Workflow: Sideload an IR Thermostat

1. `ib_webdriver_read(preset="ir_overview")` (or `path="/api/irthermostat/ports"`) — pick an available `<deviceId>:<portNumber>`.
2. `ib_webdriver_mutate(method="POST", path="/api/irthermostat/files?fileName=ac_living.ir", bodyBase64="...", contentType="application/octet-stream")` — save `fileId`.
3. `ib_webdriver_mutate(method="POST", path="/api/irthermostat/inspect", body={ outputs: [{ portId, fileId }] })` — verify `completeMatrix === true` and inspect `detectedUnit`/range/modes.
4. `ib_webdriver_mutate(method="POST", path="/api/irthermostat/thermostats", body={ name: "Living AC", outputs: [{ portId, fileId }] })`, then resolve `roomId` via `GET /api/organizer/locations` and assign via `POST /api/organizer/components/{controllerId}/assignment`.
5. Test one safe `command` (`POST /api/irthermostat/thermostats/{controllerId}/command` with `setMode` / `setCoolSetpoint`) and confirm `outputs[].transmissionState === "sent"`.
