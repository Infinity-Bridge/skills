# WebDriver Integrations (`:4490`)

Use this reference when reading or modifying InfinityBridge Main's local WebDriver API (`:4490`) via Cloud proxy (`/api/proxy/{pid}/...`) or Proxy GPUI LAN forwarding (`webdriver.forward`).

## Transport & Queue Guarantees

The MCP request queue automatically enforces:

- **Max 2 concurrent requests per `pid`** to protect Crestron 4-series HTTP threads.
- **Auto-pagination anti-413**: keeps responses comfortably below the Cloud proxy gzip ceiling (`< 184 KiB`).
- **No automatic retry on `202` / `retrySafe: false`**.
- **`X-IB-Strict-Revision: 1`** on mutating requests (sent even when `body` is omitted), and `expectedRevision` injected into plain-object bodies so missing or stale revisions are rejected with HTTP `409` instead of silently overwriting concurrent changes.
- **Hard-deny on `/reveal` and non-safe `/console`** (`COMMAND_RISK_LEVELS === "safe"` enforced against `@infinitybridge/contracts`).

## Read Workflow (`ib_webdriver_read`)

- Always read component state and current `revision` before mutating.
- Supported path prefixes: `/api/...` (excluding `/api/auth/crestron-login`, `/api/auth/initialize`, `/api/auth/infinity-adm/handoff`, and any `/reveal` path).
- Presets (12 total):
  - Core & Integrations: `config_export`, `entities_export`, `lutron_overview` (default `/api/lutron/state` + `/api/lutron/commissioning/processors`; pass `includeDetails: true` for extra detail routes), `ir_overview`, `integrations_overview` (compact read-only state across all 11 integrations: Lutron, DSC, RainBird, DoorBird, Hikvision, Dahua, PowerView, Bond, IR, Native Shades, and discovered `mode.vacation` components; `summaryOnly: true` by default, capped at 3 vacation components).
  - Domain Overviews & Health (MCP v1.2.0): `logic_overview`, `custom_tiles_overview`, `thermostats_overview`, `vacation_away_overview`, `dsc_overview`, `cctv_overview`, `health_snapshot`.
- Integration read routes are `/api/integrations/programming` and `/api/<integration>/state` (e.g. `/api/lutron/state`, `/api/dsc/state`, `/api/rainbird/state`, `/api/doorbird/state`, `/api/dahua/state`, `/api/hikvision/state`, `/api/powerview/state`, `/api/bond/state`, `/api/irthermostat/state`), `/api/native-shades/list`, and `/api/components/{id}/vacation` — there is no monolithic `/api/integrations` route.
- When reading large exports (`/api/system/config/export`), pass `section=config|entities`, `offset`, and `limit` (or let auto-pagination iterate via `paginate`).

## Mutate Workflow (`ib_webdriver_mutate`)

1. Read the target component (`ib_webdriver_read`) and record its current `revision`.
2. Send `ib_webdriver_mutate` with `method` (`POST` | `PUT` | `PATCH` | `DELETE`), `path`, optional `body` / `bodyBase64` / `contentType` (used for `.ir` binary uploads via `/api/irthermostat/files?fileName=<name>.ir`), optional `expectedRevision` (injected into plain-object `body`; `X-IB-Strict-Revision: 1` is always sent even when `body` is omitted), and optional `route` / `pid`. Covers logic blocks (`PUT /api/components/{id}/configuration`, not `PATCH` `name`), `.ir` sideload/inspect, IR thermostat CRUD, `/api/organizer/*` room assignment, and Lutron writes. Cloud `/api/proxy` forwards `X-IB-Strict-Revision: 1` when its exact value is `"1"`.
   - **Safer mutations (MCP v1.2.0):** pass `dryRun: true` to run full gate/path/body validation without executing the mutation; pass `preSnapshot` / `preSnapshotPath` to capture pre-change state before mutating; and pass `readback` / `readbackPath` for automatic post-write verification.
3. After a cold-swap driver restart (`Native`/`DSC`), allow a 2–3 minute boot window before resuming reads/mutations.
4. Handle responses accurately (errors include structured `code`, `status`, `message`, and actionable `nextAction` hints):
   - **`200`/`201`**: verify updated fields and new `revision` from response (or follow-up read).
   - **`202`**: asynchronous operation (`retrySafe: false`) — do not re-submit; poll status.
   - **`400` (`invalid_field`)**: fix field type/schema mismatch and re-send once.
   - **`409`**: revision conflict — re-read the component, merge intended changes cleanly, and retry with the latest `revision`.
   - **`403`**: denied by `projects.ai_read_only = true` (`403 project_ai_read_only`), `?lock=1` mismatch (`403 target_locked`), or hard-deny rule.

## Integrations Catalog (`:4490`)

> Route allowlists below reflect Cloud proxy admission rules. Endpoints marked **local-only** exist on `:4490` via `route="proxy_lan"` but are not forwarded through the Cloud proxy.

For dedicated guides, see [lutron-integration.md](lutron-integration.md) (Lutron HomeWorks QSX), [ir-thermostats-and-files.md](ir-thermostats-and-files.md) (`.ir` files & IR thermostats), and `crestron-home-engineering` (`references/home-webdriver-drivers-and-ops.md` for the 9 Logic Blocks).

### Organizer (`/api/organizer*`)

- **Reads:** `GET /api/organizer` (full inventory), `GET /api/organizer/locations` (rooms & levels), `GET /api/organizer/components/{controllerId}/assignment?roomId=<posInt>` (assignment preview).
- **Writes:**
  - `POST /api/organizer/locations` — create a room (`{ "kind": "room", "name": "Office", "levelId": 10 }`) or level (`{ "kind": "level", "name": "Second Floor", "roomIds": [52134] }`).
  - `POST /api/organizer/move` — move native/driver devices (`{ "destinationRoomId": 52134, "devices": [{ "id": 52042, "expectedRoomId": 52100, "identity": "<44-char-identity-hash>" }] }`); reconciles Crestron rooms after move.
  - `POST /api/organizer/components/{controllerId}/assignment` — assign a component to a room (`{ "roomId": 52134 }`).

### DSC Neo / PowerSeries (`/api/dsc/*`)

- **Reads:** `GET /api/dsc/state`, `/api/dsc/discovery`, `/api/dsc/session/cooldown`, `/api/dsc/session/overview?panelIp=<ip>&refresh=true|false`.
- **Writes (Cloud-allowlisted):** `POST /api/dsc/{enable,disable,device/toggle,purge,discovery/start,discovery/stop,session/overview,session/configure}`.
- **Key payload fields:** `panelIp`, `commPassword`, `timeout` (`3000..60000` ms), `partitionNames`, `zoneNames`. For `session/configure`: `session` (`1..4`), `targetIp`, `tcpPort` (`1..65535`), `udpPort?`, `account?`, `expectedSessionRevision`, `confirmReplaceDestination`.
- **Caveat:** `/api/dsc/interrupts` is **local-only** (not in the Cloud proxy allowlist).

### RainBird (`/api/rainbird/*`)

- **Reads:** `GET /api/rainbird/state`, `/api/rainbird/discovery`, `/api/rainbird/diag`.
- **Writes (Cloud-allowlisted):** `POST /api/rainbird/{connect,remove,enable,disable,device/toggle,purge,recover,assign,unassign,zone/start,stop,raindelay,zone/rename,pause,resume,settings,program/run,diag,discovery/start,discovery/stop}`.
- **Key payload fields:**
  - `connect`: `deviceId?`/`id?`, `name`, `host`/`ip`, `password`/`devicePassword`.
  - `assign`: `deviceId`, `zone`, `name?`, `roomName?`; `unassign`: `controllerId`.
  - `zone/start`: `deviceId`, `zone` (`>= 1`), `minutes` (`1..240`); `stop`: `deviceId`.
  - `raindelay`: `deviceId`, `days` (`0..14`).
  - `zone/rename`: `deviceId`, `zone`, `name?`, `roomName?`.
  - `pause`: `deviceId`, `minutes` (`1..1440`), `zones?: number[]`; `resume`: `deviceId`.
  - `settings`: `deviceId`, `waterBudget`/`waterBudgetPercent` (`0..200`), `exposeValvesInRooms?: boolean`.
  - `program/run`: `deviceId`, `program`; `recover`: `deviceId` -> `{"recovering":true}`.

### DoorBird (`/api/doorbird/*`)

- **Reads:** `GET /api/doorbird/{devices,status,state,discovery,discovered,staging?device=<id>,snapshot?device=<id>&deviceId=<id>&t=<ts>}`.
- **Writes (Cloud-allowlisted):** `POST /api/doorbird/{connect,disconnect,enable,disable,device/toggle,purge,remove,provision,publish,assign-relay,assign,assign-sensor,unassign,trigger-relay,sip-call,sip-hangup,recover-ip,scan,stop-scan,discovery/start,discovery/stop}`.
- **Key payload fields:**
  - `connect`: `deviceId?`/`id?`, `name`, `ip`, `port` (default `80`), `user`, `password`, `adminUser?`, `adminPassword?`, `sipTarget?`, `sipTargetIps?`, `buttonSipTargets?`, `prioritizeApp?`.
  - `assign` / `assign-relay` / `assign-sensor`: `deviceId`, `kind`/`resourceType`, `endpoint`/`resourceId`/`relayId`, `name?`, `componentType` (e.g. `"native.gate"`), `uxCategory?`, `feedbackMode?`, `accessInterrupt?`, `roomName?`; `unassign`: `controllerId`.
  - `trigger-relay`: `deviceId`, `relayId` (default `"1"`).
  - `scan`: `timeoutMs` (default `60000`).
- **Caveat:** `turn-on-light`, `intercom-targets`, and the `/event` webhook are **local-only** (not in the Cloud proxy allowlist).

### Hikvision & Dahua CCTV (`/api/hikvision/*`, `/api/dahua/*`)

Identical route surface for both vendors:

- **Reads:** `GET /api/{hikvision|dahua}/state`, `/api/{hikvision|dahua}/discovery`.
- **Writes (Cloud-allowlisted):** `POST /api/{hikvision|dahua}/{connect,remove,enable,disable,device/toggle,purge,recover,assign,unassign,discovery/start,discovery/stop}`.
- **`connect` payload differences:**
  - **Hikvision:** `{ "deviceId"?, "name", "host", "scheme"?: "http"|"https", "port"?, "username", "password" }`
  - **Dahua:** `{ "deviceId"?, "name", "host", "httpPort"?: 80, "tcpPort"?: 5000, "username", "password", "eventMode"?: "httpEvents" }`
- **Shared ops:** `assign` (`{ "deviceId", "channelId": 1, "eventType", "name"?, "roomName"? }`, `channelId > 0`, exposes camera event sensor as a Crestron Home child), `unassign` (`{ "controllerId" }`), `recover` (`{ "deviceId" }` -> async MAC-based IP recovery returning `{"recovering":true}`).

### PowerView & Bond (`/api/powerview/*`, `/api/bond/*`)

Shared `BridgeDevices` API handler for Hunter Douglas PowerView and Bond Bridge:

- **Reads:** `GET /api/{powerview|bond}/state`, `/api/{powerview|bond}/discovery`.
- **Writes (Cloud-allowlisted):** `POST /api/{powerview|bond}/{discovery/start,discovery/stop,test-connection,connect,remove,enable,disable,device/toggle,refresh,import,unimport}`.
- **Key payload fields:** `remove`/`refresh` (`{ "bridgeId", "wait"? }`), `device/toggle` (`{ "bridgeId", "enabled" }`), `import` (`{ "bridgeId", "endpoints"? }` -> returns state + `createdControllerIds`), `unimport` (`{ "controllerId" }`).
- **Errors:** `422` (`PowerViewProtocolException`, `bond_token_rejected`), `409` (`BridgeHomeSyncBlockedException` or disabled bridge).
- **Caveat:** `command` (`{ "bridgeId", "endpointId", "command", "value"? }`) and `update-endpoint` (`{ "controllerId", "name"?, "shadeType"?, "closingDirection"? }`) are **local-only** (`route="proxy_lan"`), not in the Cloud proxy allowlist.

### Local-Only vs Cloud-Allowlisted Summary

| Integration | Cloud-allowlisted via `route="cloud"` | Local-only (`route="proxy_lan"` only) |
|---|---|---|
| **DSC** | `state`, `discovery`, `session/cooldown`, `session/overview`, `enable`, `disable`, `device/toggle`, `purge`, `discovery/{start,stop}`, `session/configure` | `/api/dsc/interrupts` |
| **DoorBird** | `devices`, `status`, `state`, `discovery`, `discovered`, `staging`, `snapshot`, `connect`, `disconnect`, `enable`, `disable`, `device/toggle`, `purge`, `remove`, `provision`, `publish`, `assign*`, `unassign`, `trigger-relay`, `sip-{call,hangup}`, `recover-ip`, `scan`, `stop-scan`, `discovery/{start,stop}` | `turn-on-light`, `intercom-targets`, `/event` webhook |
| **PowerView & Bond** | `state`, `discovery`, `discovery/{start,stop}`, `test-connection`, `connect`, `remove`, `enable`, `disable`, `device/toggle`, `refresh`, `import`, `unimport` | `command`, `update-endpoint` |
| **RainBird, Hikvision, Dahua** | All listed `state`/`discovery` reads and management POST actions above | — |
| **Vacation Mode** | `GET ""`, `catalog`; `POST deadline-preview`, `activate`, `disable`, `retry`, `{disable,include}/{lighting,climate}`; `PATCH end`; `PUT configuration/{climate,tile,lighting}` | — |
| **Native Shades** | `GET list`; `POST inject`, `restore`, `remove` | — |

### Other `:4490` Surfaces (Quick Reference)

- **Vacation Mode:** `GET /api/components/{id}/vacation[|/catalog]`, `POST .../vacation/{deadline-preview,activate,disable,retry,disable/lighting,disable/climate,include/lighting,include/climate}`, `PATCH .../vacation/end`, `PUT .../vacation/configuration/{climate,tile,lighting}`.
- **Native Shades:** `GET /api/native-shades/list`, `POST /api/native-shades/{inject,restore,remove}`.
- **Hardware Aliases:** `GET|PUT|DELETE /api/hardware/aliases[/{id}]`.
