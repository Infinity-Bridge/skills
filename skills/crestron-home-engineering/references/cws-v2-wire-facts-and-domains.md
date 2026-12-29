# Crestron Home CWS v2 Wire Facts & Domain Recipes

Reference for `ib_cws_read` and `ib_cws_mutate` on Crestron Home OS `4.12+` (validated against `CP4-R` and `MC4-R` running `ProgramVersion: "4.012.0194"`). For complete request/response JSON payloads, see [cws-v2-json-recipes.md](cws-v2-json-recipes.md).

## 1. Transport & MCP Presets

- **Default route (`route="cloud"`)**: InfinityBridge Cloud opens a direct loopback WS tunnel to `/api/tunnel/configure` (`Authorization: Bearer <proxyJwt>`, `x-configure-credit-flow-control: 1`) over `ConfigureProRelay` — **no Proxy GPUI required**.
- **Fallback route (`route="proxy_lan"`)**: requires local Proxy GPUI + `lanIp` for processors unreachable from Cloud.

### `ib_cws_read` Presets
| Preset | Behavior |
|---|---|
| `audit` | Batch GET of 8 default CWS domains over **1 shared tunnel session**. Set `summaryOnly: true` to trim payloads. Supports optional `auditDomains` entries `system_info` and `logs`. |
| `system_health` | Reads `GET /cws/api/v2`, `controlSystem` read-only property groups (`cp.processorInformation*`, `cp.processorNetwork*`, `cp.processorSoftwareUpdate*`, sanitized non-secret `cp.userAccounts*`), and `cp.processorOperations:getAvailableLogs` over **1 shared tunnel session**. |
| `device_capabilities` | Lists devices with capability metadata (`deviceId`, `includeCommands`, `includeProperties`). |
| `drivers` | Queries gateway `-6`: with `query` calls `cp.platformDriverController:getDrivers`; without `query` calls `getDriverMetadataFilterOptions`. |
| `backups` | Auto-discovers `controlSystem` device (`UxCategories=cp.deviceUxCategory:controlSystem`, e.g. `52001`) and runs `cp.processorBackupRestore:beginConfigurationListRetrieval` with `{ deployCode: "" }`. |
| `programming_summary` | `GET /cws/api/v2/Programming`. |
| `rooms_and_devices` | Locations and device assignments snapshot (`Locations` + `Devices`). |
| `media_and_climate` | Audio/media routing (`/cws/api/v2/media/`) and climate/thermostat devices snapshot. |
| `scenes_and_sequences` | Scenes, groups, quick actions, and sequence programming overview. |
| `network_and_updates` | Network properties and OS/device software update state. |
| `oobe_readiness` | OOBE/commissioning readiness summary (agreement, system/dealer metadata, region, accounts status). |

### `ib_cws_mutate` Parameters
- `method`, `path`, `command?`, `body?` (must be a JSON object — stringified JSON is rejected)
- `command` vs `body.CommandName` must match (case-insensitive) or MCP rejects with `400 cws_command_mismatch` (`400 cws_command_required` if neither supplied on `/Command` calls).
- `confirm?`, `confirmCommand?` (for the 17 confirmation-gated commands; see [cws-policy-and-confirmations.md](cws-policy-and-confirmations.md) or MCP Resource `infinitybridge://cws/catalog`)
- `dryRun?` (`true` validates all gates, paths, and body without executing the mutation)
- `preSnapshot?`, `preSnapshotPath?` (optional read captured before mutating)
- `waitForEvent?`, `waitEventTimeoutMs?` (`1000..30000 ms`, listens on WSS `:49000` over the same tunnel session)
- `readback?`, `readbackPath?` (automatic post-write readback; always recommended as the authoritative state check)
- Error responses include structured `code`, `status`, `message`, and actionable `nextAction` hints.

## 2. Verified Crestron Home OS `4.012.0194` Wire Facts & Pitfalls

1. **`GET /cws/api/v2/House` returns HTTP `500`** on OS `4.012.0194`. Excluded from default `audit`.
2. **Use lowercase `/cws/api/v2/media/`** (`MediaDto { Connections, Zones, Sources }`). Calling `/cws/api/v2/Media/Zones` silently returns HTTP `200` with `ServerVersionInfo`; MCP actively rejects it with `400`.
3. **Fixed internal gateway & processor device IDs** (negative IDs supported via `/-?\d+/`):
   - `0` — RF / infiNET EX gateway
   - `-4` — Cresnet gateway
   - `-5` — Ethernet discovery/controller gateway
   - `-6` — Driver Management gateway (`cp.platformDriverController:*`)
   - `-7` — Scheduler (`cp.scheduler:*`)
   - `-8` — BACnet gateway
   - `52001` — Typical `controlSystem` (`UxCategory: "cp.deviceUxCategory:controlSystem"`, `ParentDeviceId: null`); always discover dynamically via `?UxCategories=cp.deviceUxCategory:controlSystem`.
4. **`GET /cws/api/v2/Devices` shape & `Commands` omission**:
   - Returns a JSON **dictionary** (`Dictionary<int, DeviceDto>`, `{ "<id>": DeviceDto }`), not an array.
   - `Commands` arrays populate only on single-device reads (`/Devices/{id}?IncludeCommands=true`) or filtered queries (`?UxCategories=...`, `?Locations=...`).
   - Older Remote firmware (`0.0032.0000`) returns `502 cws_channel_error` on unfiltered `GET /cws/api/v2/Devices` over Cloud relay; use filtered queries or upgrade Remote.
5. **Response envelope & version padding**:
   - `POST /cws/api/v2/.../Command` wraps results in `{ Result, Error }`. Check `Error === null`.
   - `Error.ErrorCode` is a **string enum**: `"Unspecified"`, `"InvalidArgument"`, `"InvalidOperation"`, `"Authentication"`, `"Timeout"`, `"Processing"`, `"FirmwareOutOfDate"`.
   - `ProgramVersion` is zero-padded (`"4.012.0194"` -> semver `4.12.194`).
6. **WSS `:49000` (`waitForEvent`) server-side auth**: Cloud MCP resolves encrypted credentials from the processor's Cloud vault and authenticates `:49000` server-side (returning `eventAuthenticated: true|false`, never exposing passwords or tokens). Always pair mutations with `readbackPath`.

## 3. Domain A–F Quick Recipes

| Domain | Read / Audit | Common Mutations |
|---|---|---|
| **A. System & Backups** | `GET /cws/api/v2`, `preset="backups"`, `cp.processorOperations:getAvailableLogs` | `cp.processorBackupRestore:beginBackupOperation`; `cp.processorOperations:beginReboot` / `rebootController:reboot` (confirm-gated) |
| **B. Locations / Rooms** | `GET /cws/api/v2/Locations` | `POST /Locations`, `PUT /Locations/{id}`, `cp.locationConfiguration:setName`, `cp.deviceConfiguration:setLocation`, `DELETE /Locations/{id}` (verify 0 attached devices first) |
| **C. Discovery & Drivers** | `GET /Devices?Locations=Unassigned`, `preset="drivers"`, `cp.platformDriverController:getIsDriversRefreshInProgress`, `cp.platformEthernetDiscovery:searchAddresses` | `cp.platform:refreshDevices`, `startIdentifyingManagedDevice`, `cp.platformEthernetDiscovery:addSearchAddress`, `beginLocalDriverRefresh` -> `prepareDriverForUse` -> `beginSwapDriverForAllEligibleDevices` |
| **D. Media / Audio Zones** | `GET /cws/api/v2/media/`, `cp.media:getAllCompatibleConnectors`, `cp.mediaZone:findRoutableEndpoints` | `cp.mediaSource:{setName,setEnabled}`, `cp.mediaZone:{setSourcesAvailable,setDefaultSource,setAutoSelectFrom,setAudioEndpointForSource}`, `cp.media:connectDeviceToZone`, `disconnect` |
| **E. Climate / HVAC** | `GET /cws/api/v2/Devices?UxCategories=Thermostat` | `thermostat:{setHeatSetpoint,setCoolSetpoint,setAutoSetpoint,setMode,setScheduleMode,setFanMode,setFanSpeed}`, `cp.thermostatDeviceConfiguration:*` |
| **F. Programming, Scenes & Extended `cp.*`** | `GET /cws/api/v2/Groups`, `GET /cws/api/v2/Scenes`, `GET /cws/api/v2/QuickActions`, `GET /cws/api/v2/Programming` | `cp.group:{setGroupName,addMember,removeMember}`, `cp.scene:{recallScene,setName,updateSceneTargets}`, `cp.variables:*`, `cp.programming:createSequenceCommandStep`, `runSequence`, plus `cp.keypadConfiguration*`, `cp.light*`, `cp.shade*`, `cp.daliGroup*`, `cp.power*`, `cp.camera*`, `cp.security*`, `cp.ioPorts*`, `cp.pool*`, `cp.bacnet*`, `cp.lutron*`, `cp.meetingSpace*` |

## 4. Error & Recovery Table

| Error / Symptom | Meaning | Action |
|---|---|---|
| `400 invalid_media_route` | Requested `/Media/Zones` (silent fallthrough) | Use lowercase `/cws/api/v2/media/` |
| `400 cws_command_mismatch` | `command` arg ≠ `body.CommandName` | Align both or supply only one |
| `403 project_ai_read_only` | Project is effectively read-only (`ai_read_only` or expired 24h window; AI clients cannot toggle `ai_read_only`) | Ask an interactive human `owner`/`admin` to unlock via the **Standalone AI Access Popup** in Cloud UI or Proxy GPUI `v0.2.25` (`1..1440` min, max `24h`, outside Project Settings) |
| `403 cws_confirmation_required` | High-impact command missing confirmation | Obtain user confirmation, pass `confirm: true` + exact `confirmCommand` |
| `403 cws_permanently_forbidden` | Hard-denied command | Perform manually in Configure Pro (`ib_configure_pro_open`) |
| `422` missing DTO field | Crestron Home rejected command parameters | Verify exact payload shape in [cws-v2-json-recipes.md](cws-v2-json-recipes.md) or `/Devices/{id}?IncludeCommands=true` |
| `502 cws_channel_error` on `GET /Devices` | Older Remote (`0.0032.0000`) relay quirk | Use filtered query or upgrade Remote |
| `Error.ErrorCode === "Processing"` | Async operation running on processor | Wait/poll status — do **not** retry |
