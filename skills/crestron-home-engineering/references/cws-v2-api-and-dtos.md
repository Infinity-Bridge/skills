# Crestron Home CWS v2 API, Verified Wire Facts & DTOs

Reference for `ib_cws_read` and `ib_cws_mutate` against Crestron Home OS `4.12+` (validated live on `CP4-R` and `MC4-R` running `ProgramVersion: "4.012.0194"`).

## 1. Transport & MCP Presets

- **Default route (`route="cloud"`)**: InfinityBridge Cloud opens a direct loopback WS tunnel to `/api/tunnel/configure` (`Authorization: Bearer <proxyJwt>`, `x-configure-credit-flow-control: 1`) over `ConfigureProRelay` — **no Proxy GPUI required**.
- **Fallback route (`route="proxy_lan"`)**: requires local Proxy GPUI + `lanIp` for processors unreachable from Cloud.

### `ib_cws_read` Presets
| Preset | Behavior |
|---|---|
| `audit` | Batch GET of 8 default CWS domains over **1 shared tunnel session** (~2.5s vs ~11.5s via Proxy). Set `summaryOnly: true` to trim payloads. |
| `device_capabilities` | Lists devices with capability metadata (`deviceId`, `includeCommands`, `includeProperties`). |
| `drivers` | Queries gateway `-6`: with `query` calls `cp.platformDriverController:getDrivers`; without `query` calls `getDriverMetadataFilterOptions`. |
| `backups` | Auto-discovers `controlSystem` device (`UxCategories=cp.deviceUxCategory:controlSystem`, e.g. `52001`) and runs `cp.processorBackupRestore:beginConfigurationListRetrieval` with `{ deployCode: "" }`. |
| `programming_summary` | `GET /cws/api/v2/Programming`. |

### `ib_cws_mutate` Parameters
- `method`, `path`, `command?`, `body?`
- `confirm?`, `confirmCommand?` (for confirmation-gated commands; see `cws-policy-and-confirmations.md`)
- `waitForEvent?`, `waitEventTimeoutMs?` (`1000..30000 ms`, listens on WSS `:49000` over the same tunnel session)
- `readbackPath?` (always recommended as the authoritative state check)

## 2. Verified Crestron Home OS `4.012.0194` Wire Facts & Pitfalls

1. **`GET /cws/api/v2/House` returns HTTP `500`** on OS `4.012.0194`. Excluded from default `audit` — do not rely on it for health checks.
2. **Use lowercase `/cws/api/v2/media/`** (`MediaDto { Connections, Zones, Sources }`). Calling `/cws/api/v2/Media/Zones` silently returns HTTP `200` with `ServerVersionInfo`; MCP actively rejects it with `invalid_media_route`.
3. **Fixed internal gateway & processor device IDs**:
   - `0` — RF / infiNET EX gateway
   - `-4` — Cresnet gateway
   - `-5` — Ethernet discovery/controller gateway
   - `-6` — Driver Management gateway (`cp.platformDriverController:*`)
   - `-7` — Scheduler (`cp.scheduler:*`)
   - `-8` — BACnet gateway
   - `52001` — Processor `controlSystem` (`UxCategory: "cp.deviceUxCategory:controlSystem"`, `ParentDeviceId: null`); hosts `rebootController:reboot`, `cp.processorBackupRestore:*`, `cp.processorDeploy:*`, `cp.processorDateAndRegion:*`, `cp.processorInformation:*`, `cp.processorNetwork:*`. Always discover dynamically via `?UxCategories=cp.deviceUxCategory:controlSystem` in case an installation assigns a different ID.
4. **`GET /cws/api/v2/Devices` shape & `Commands` omission**:
   - Returns a JSON **dictionary** (`Dictionary<int, DeviceDto>`, `{ "<id>": DeviceDto }`), not an array.
   - `Commands` arrays are **only** populated on single-device reads (`/Devices/{id}?IncludeCommands=true`) or filtered queries (`?UxCategories=...`, `?Locations=...`).
   - **Older Remote firmware caveat**: `Remote 0.0032.0000` returns `502 cws_channel_error` on unfiltered `GET /cws/api/v2/Devices` over Cloud relay. Use filtered queries (`?Locations=Unassigned`, `?UxCategories=cp.deviceUxCategory:controlSystem`) or upgrade Remote to `>= 0.0035.0000`.
5. **Response envelope & version padding**:
   - `POST /cws/api/v2/.../Command` wraps results in `{ Result, Error }`. Check `Error === null`.
   - `Error.ErrorCode` is a **string enum**: `"Unspecified"`, `"InvalidArgument"`, `"InvalidOperation"`, `"Authentication"`, `"Timeout"`, `"Processing"`, `"FirmwareOutOfDate"`.
   - `ProgramVersion` is zero-padded (`"4.012.0194"` -> semver `4.12.194`).
6. **WSS `:49000` (`waitForEvent`) server-side auth**: Cloud MCP automatically resolves encrypted credentials from the processor's Cloud vault (`device-login` primary -> up to 1 additional verified `device-login` -> `device-password` primary) and authenticates the `:49000` stream server-side for **all** MCP clients (never returning passwords, `WebApiToken`, or `RestV2Token` — only `eventAuthenticated: true|false`). Always pair mutations with `readbackPath` as the authoritative state check.

## 3. Exact Verified Request DTOs

- **Create Room / RoomGroup** (`POST /cws/api/v2/Locations`):
  ```json
  { "Name": "Living Room", "Category": "Room", "HiddenFromEndUserUIs": false, "VoiceControlEnabled": true }
  ```
  (`Category`: `"Room" | "RoomGroup"`; optional `ChildLocationIds`. Do **not** pass `ParentId` or `IconId`.)
- **Rename Location** (`POST /cws/api/v2/Locations/{id}/Command`):
  ```json
  { "commandName": "cp.locationConfiguration:setName", "parameters": { "name": "New Name" } }
  ```
- **Assign Device to Room** (`POST /cws/api/v2/Devices/{id}/Command`):
  ```json
  { "commandName": "cp.deviceConfiguration:setLocation", "parameters": { "locationId": 123 } }
  ```
  (`locationId: null` moves to Unassigned.)
- **Search Drivers** (`POST /cws/api/v2/Devices/-6/Command`):
  ```json
  { "commandName": "cp.platformDriverController:getDrivers", "parameters": { "filterType": 0, "filterIds": [], "substringFilterTextTokens": ["crestron"], "excludeFilterIds": [] } }
  ```
  At least one of `filterIds` or `substringFilterTextTokens` must be non-empty.
- **Driver Filter Options** (`POST /cws/api/v2/Devices/-6/Command`):
  ```json
  { "commandName": "cp.platformDriverController:getDriverMetadataFilterOptions", "parameters": { "filterType": 0 } }
  ```
- **List Backups** (`POST /cws/api/v2/Devices/52001/Command`):
  ```json
  { "commandName": "cp.processorBackupRestore:beginConfigurationListRetrieval", "parameters": { "deployCode": "" } }
  ```
  Returns an operation UUID string.

## 4. End-to-End JSON Examples (Request + Response)

> All IDs and names below (`52134`, `52042`, `52077`, `52090`, `61001`, `comp-7f3a1b9c`, `Living Room`) are illustrative placeholders. Envelope fields (`Result`, `Error`) match Crestron Home OS `4.12+` CWS v2 responses.

### 4.1 Create Room (and Rename)

Call `ib_cws_mutate` with `method: "POST"`, `path: "/cws/api/v2/Locations"`, `readbackPath: "/cws/api/v2/Locations"`.

Request JSON:
```json
{
  "Name": "Living Room",
  "Category": "Room",
  "HiddenFromEndUserUIs": false,
  "VoiceControlEnabled": true
}
```

Response JSON (`200 OK`):
```json
{
  "Result": {
    "Id": 52134,
    "Name": "Living Room",
    "Category": "Room",
    "ChildLocationIds": null,
    "HandlingFlags": [],
    "HiddenFromEndUserUIs": false,
    "VoiceControlEnabled": true,
    "Commands": [],
    "PropertyValues": {}
  },
  "Error": null
}
```

Follow-up rename (`POST /cws/api/v2/Locations/52134/Command`):

Request JSON:
```json
{
  "commandName": "cp.locationConfiguration:setName",
  "parameters": {
    "name": "Great Room"
  }
}
```

Response JSON (`200 OK`):
```json
{
  "Result": null,
  "Error": null
}
```

### 4.2 Assign Device to Room

Call `ib_cws_mutate` with `method: "POST"`, `path: "/cws/api/v2/Devices/52042/Command"`, `command: "cp.deviceConfiguration:setLocation"`, `readbackPath: "/cws/api/v2/Devices/52042"`. Pass `"locationId": null` to move the device back to Unassigned.

Request JSON:
```json
{
  "commandName": "cp.deviceConfiguration:setLocation",
  "parameters": {
    "locationId": 52134
  }
}
```

Response JSON (`200 OK`):
```json
{
  "Result": null,
  "Error": null
}
```

Readback JSON (`GET /cws/api/v2/Devices/52042`):
```json
{
  "Id": 52042,
  "Name": "Living Room Dimmer",
  "Model": "HZ-DIMEX",
  "UxCategory": "Light",
  "LocationId": 52134,
  "ParentDeviceId": 0
}
```

### 4.3 Create & Edit Scene

**Create scene** (`POST /cws/api/v2/Scenes`):

Request JSON:
```json
{
  "Name": "Evening",
  "Type": "Light",
  "DefaultLocation": 52134,
  "VisibleInLocations": [52134],
  "AddDevicesInLocation": false
}
```

Response JSON (`200 OK`):
```json
{
  "Result": {
    "Id": 61001,
    "Name": "Evening",
    "Type": "Light",
    "IsDeletable": true,
    "DefaultLocation": 52134,
    "VisibleInLocations": [52134],
    "TargetCount": 0,
    "Commands": [],
    "PropertyValues": {}
  },
  "Error": null
}
```

**Update scene targets** (`POST /cws/api/v2/Scenes/61001/Command`):

Request JSON:
```json
{
  "commandName": "cp.scene:updateSceneTargets",
  "parameters": {
    "targets": [
      { "Id": 52042, "Type": "Light" }
    ]
  }
}
```

Response JSON (`200 OK`):
```json
{
  "Result": null,
  "Error": null
}
```

**Recall scene** (`POST /cws/api/v2/Scenes/61001/Command`):

Request JSON:
```json
{
  "commandName": "cp.scene:recallScene",
  "parameters": {}
}
```

Response JSON (`200 OK`):
```json
{
  "Result": null,
  "Error": null
}
```

**Readback note** (`GET /cws/api/v2/Scenes`): returns `SceneListsDto`:
```json
{
  "LightScenes": [
    {
      "Id": 61001,
      "Name": "Evening",
      "Type": "Light",
      "DefaultLocation": 52134,
      "VisibleInLocations": [52134],
      "TargetCount": 1
    }
  ],
  "ShadeScenes": [],
  "ClimateScenes": [],
  "MediaScenes": [],
  "EntryScenes": [],
  "SecurityScenes": []
}
```
OS `4.12+` serializes each category as a JSON array (`List<SceneDto>`); older builds may serialize `Dictionary<int, SceneDto>`.

### 4.4 Create & Edit Sequence (Programming Block)

All sequence operations go through `POST /cws/api/v2/Programming/Command`.

**Step 1 — Discover programmable entities with events:**

Request JSON:
```json
{
  "commandName": "cp.programming:getProgrammableEntitiesWithEvents",
  "parameters": {
    "locationId": 52134
  }
}
```

Response JSON (`200 OK`):
```json
{
  "Result": [
    {
      "Id": 52090,
      "ComponentId": "comp-7f3a1b9c",
      "Name": "Hallway Motion Timer",
      "LocationId": 52134,
      "EntityType": "Device"
    }
  ],
  "Error": null
}
```

**Step 2 — Resolve programming block for an event** (always inspect the exact `eventInfo` and `trigger` shapes returned by `cp.programming:getProgrammableEvents` and `cp.programming:getSequenceOperations` first):

Request JSON:
```json
{
  "commandName": "cp.programming:getSequenceProgrammingBlock",
  "parameters": {
    "programmableEntity": { "Id": 52090, "EntityType": "Device" },
    "eventInfo": { "Id": "timerElapsed" },
    "trigger": "OnEvent"
  }
}
```

Response JSON (`200 OK`):
```json
{
  "Result": {
    "ProgrammingBlockId": "blk-9c4e2a10",
    "Steps": []
  },
  "Error": null
}
```

**Step 3 — Append a command step:**

Request JSON:
```json
{
  "commandName": "cp.programming:createSequenceCommandStep",
  "parameters": {
    "programmingBlockId": "blk-9c4e2a10",
    "programmableEntity": { "Id": 52042, "EntityType": "Light" },
    "operationId": "light:setLevel",
    "operationArguments": { "level": 0 },
    "position": 0
  }
}
```

Response JSON (`200 OK`):
```json
{
  "Result": {
    "StepId": "step-01",
    "Position": 0
  },
  "Error": null
}
```

**Step 4 — Run / verify sequence:**

Request JSON:
```json
{
  "commandName": "cp.programming:runSequence",
  "parameters": {
    "programmingBlockId": "blk-9c4e2a10"
  }
}
```

Response JSON (`200 OK`):
```json
{
  "Result": null,
  "Error": null
}
```

Verify stored steps with `cp.programming:getSequenceProgrammingBlockById` (`{ "programmingBlockId": "blk-9c4e2a10" }`).

### 4.5 Configure Keypad Buttons

Crestron Home exposes **two complementary surfaces** for keypads. Exact button identifiers, modes, and `cp.keypadConfiguration*` descriptors vary by keypad model (Horizon, Cameo, Palladiom, etc.), so **always inspect the device first**.

**Step 1 — Inspect keypad capabilities & exact commands** (`GET /cws/api/v2/Devices/52077?IncludeCommands=true&IncludeProperties=true`):

Response JSON (abbreviated `200 OK`):
```json
{
  "Id": 52077,
  "Name": "Entry Keypad",
  "Model": "HZ-KPCN",
  "UxCategory": "Keypad",
  "LocationId": 52134,
  "Commands": [
    { "Name": "cp.keypadConfiguration:setButtonAction" }
  ],
  "PropertyValues": {}
}
```

**Step 2 — Inspect & configure button programming mode / actions** (`POST /cws/api/v2/Programming/Command`):

Read available modes (`getAvailableModes`), current mode (`getMode`), and action items (`getModeActionItems`):
```json
{
  "commandName": "cp.programming:getModeActionItems",
  "parameters": {
    "programmableEntity": {
      "Id": 52077,
      "ComponentId": "button-1",
      "EntityType": "Button"
    }
  }
}
```

Set button mode (`cp.programming:setMode`) and attach an action item (`cp.programming:addModeActionItem`), using exact identifiers returned by `getAvailableModes` and `getModeAvailableActionItems`:

Request JSON (`setMode`):
```json
{
  "commandName": "cp.programming:setMode",
  "parameters": {
    "programmableEntity": {
      "Id": 52077,
      "ComponentId": "button-1",
      "EntityType": "Button"
    },
    "mode": "SceneToggle"
  }
}
```

Response JSON (`200 OK`):
```json
{
  "Result": null,
  "Error": null
}
```

Request JSON (`addModeActionItem`):
```json
{
  "commandName": "cp.programming:addModeActionItem",
  "parameters": {
    "programmableEntity": {
      "Id": 52077,
      "ComponentId": "button-1",
      "EntityType": "Button"
    },
    "actionItem": {
      "Id": 61001,
      "EntityType": "Scene"
    }
  }
}
```

Response JSON (`200 OK`):
```json
{
  "Result": null,
  "Error": null
}
```

Read back with `cp.programming:getModeActionItems` to confirm the stored binding.

**Step 3 — Hardware-level keypad configuration** (`POST /cws/api/v2/Devices/52077/Command`):

Execute the model-specific `cp.keypadConfiguration:*` command discovered in Step 1 (e.g. button behavior, LED feedback, or backlight settings):

Request JSON:
```json
{
  "commandName": "cp.keypadConfiguration:setButtonAction",
  "parameters": {
    "buttonId": 1,
    "action": "RecallScene"
  }
}
```

Response JSON (`200 OK`):
```json
{
  "Result": null,
  "Error": null
}
```

> `cp.processorKeypadEngravingOrdering:submitOrder` is permanently forbidden via MCP. Always verify keypad parameter names against Step 1's `Commands` metadata before mutating.

## 5. Domain A–F Quick Recipes

| Domain | Read / Audit | Common Mutations |
|---|---|---|
| **A. System & Backups** | `GET /cws/api/v2`, `preset="backups"`, `cp.processorOperations:getAvailableLogs` | `cp.processorBackupRestore:beginBackupOperation`; `cp.processorOperations:beginReboot` / `rebootController:reboot` (confirm-gated) |
| **B. Locations / Rooms** | `GET /cws/api/v2/Locations` | `POST /Locations`, `PUT /Locations/{id}`, `cp.locationConfiguration:setName`, `cp.deviceConfiguration:setLocation`, `DELETE /Locations/{id}` (verify 0 attached devices first) |
| **C. Discovery & Drivers** | `GET /Devices?Locations=Unassigned`, `preset="drivers"`, `cp.platformDriverController:getIsDriversRefreshInProgress`, `cp.platformEthernetDiscovery:searchAddresses` | `cp.platform:refreshDevices`, `startIdentifyingManagedDevice`, `cp.platformEthernetDiscovery:addSearchAddress`, `beginLocalDriverRefresh` -> `prepareDriverForUse` -> `beginSwapDriverForAllEligibleDevices` |
| **D. Media / Audio Zones** | `GET /cws/api/v2/media/`, `cp.media:getAllCompatibleConnectors`, `cp.mediaZone:findRoutableEndpoints` | `cp.mediaSource:{setName,setEnabled}`, `cp.mediaZone:{setSourcesAvailable,setDefaultSource,setAutoSelectFrom,setAudioEndpointForSource}`, `cp.media:connectDeviceToZone`, `disconnect` |
| **E. Climate / HVAC** | `GET /cws/api/v2/Devices?UxCategories=Thermostat` | `thermostat:{setHeatSetpoint,setCoolSetpoint,setAutoSetpoint,setMode,setScheduleMode,setFanMode,setFanSpeed}`, `cp.thermostatDeviceConfiguration:*` |
| **F. Programming, Scenes & Extended `cp.*`** | `GET /cws/api/v2/Groups`, `GET /cws/api/v2/Scenes`, `GET /cws/api/v2/QuickActions`, `GET /cws/api/v2/Programming` | `cp.group:{setGroupName,addMember,removeMember}`, `cp.scene:{recallScene,setName,updateSceneTargets}`, `cp.variables:*`, `cp.programming:createSequenceCommandStep`, `runSequence`, plus `cp.keypadConfiguration*`, `cp.light*`, `cp.shade*`, `cp.daliGroup*`, `cp.power*`, `cp.camera*`, `cp.security*`, `cp.ioPorts*`, `cp.pool*`, `cp.bacnet*`, `cp.lutron*`, `cp.meetingSpace*` |

## 6. Error & Recovery Table

| Error / Symptom | Meaning | Action |
|---|---|---|
| `400 invalid_media_route` | Requested `/Media/Zones` (silent fallthrough) | Use lowercase `/cws/api/v2/media/` |
| `403 project_ai_read_only` | Project has `ai_read_only = true` | Enable writes in Cloud project settings (never bypass) |
| `403 cws_confirmation_required` | High-impact command missing confirmation | Obtain user confirmation, pass `confirm: true` + exact `confirmCommand` |
| `403 cws_permanently_forbidden` | Hard-denied command | Perform manually in Configure Pro (`ib_configure_pro_open`) |
| `422` missing DTO field | Crestron Home rejected command parameters | Verify exact payload shape in Section 3 or inspect `/Devices/{id}?IncludeCommands=true` |
| `502 cws_channel_error` on `GET /Devices` | Older Remote (`0.0032.0000`) relay quirk | Use filtered query (`?Locations=Unassigned` or `?UxCategories=...`) or upgrade Remote |
| `Error.ErrorCode === "Processing"` | Async operation running on processor | Wait/poll status — do **not** retry |
