# Crestron Home CWS v2 JSON Request & Response Recipes

Exact verified DTOs and end-to-end JSON payloads for `ib_cws_read` and `ib_cws_mutate` on Crestron Home OS `4.12+`. Pair with [cws-v2-wire-facts-and-domains.md](cws-v2-wire-facts-and-domains.md).

> All IDs and names below (`52134`, `52042`, `52077`, `52090`, `61001`, `comp-7f3a1b9c`, `Living Room`) are illustrative placeholders. Envelope fields (`Result`, `Error`) match Crestron Home OS `4.12+`.

## 1. Quick DTO Reference

- **Create Room / RoomGroup** (`POST /cws/api/v2/Locations`, `Category`: `"Room" | "RoomGroup"`, optional `ChildLocationIds`; never pass `ParentId` or `IconId`):
  `{ "Name": "Living Room", "Category": "Room", "HiddenFromEndUserUIs": false, "VoiceControlEnabled": true }`
- **Rename Location** (`POST /cws/api/v2/Locations/{id}/Command`):
  `{ "commandName": "cp.locationConfiguration:setName", "parameters": { "name": "New Name" } }`
- **Assign Device to Room** (`POST /cws/api/v2/Devices/{id}/Command`, `null` = Unassigned):
  `{ "commandName": "cp.deviceConfiguration:setLocation", "parameters": { "locationId": 123 } }`
- **Search Drivers** (`POST /cws/api/v2/Devices/-6/Command`, at least one non-empty filter):
  `{ "commandName": "cp.platformDriverController:getDrivers", "parameters": { "filterType": 0, "filterIds": [], "substringFilterTextTokens": ["crestron"], "excludeFilterIds": [] } }`
- **Driver Filter Options** (`POST /cws/api/v2/Devices/-6/Command`):
  `{ "commandName": "cp.platformDriverController:getDriverMetadataFilterOptions", "parameters": { "filterType": 0 } }`
- **List Backups** (`POST /cws/api/v2/Devices/52001/Command`):
  `{ "commandName": "cp.processorBackupRestore:beginConfigurationListRetrieval", "parameters": { "deployCode": "" } }`

## 2. Create Room & Assign Device

`POST /cws/api/v2/Locations` (`readbackPath: "/cws/api/v2/Locations"`):
```json
{ "Name": "Living Room", "Category": "Room", "HiddenFromEndUserUIs": false, "VoiceControlEnabled": true }
```
Response (`200 OK`):
```json
{
  "Result": {
    "Id": 52134, "Name": "Living Room", "Category": "Room",
    "ChildLocationIds": null, "HandlingFlags": [],
    "HiddenFromEndUserUIs": false, "VoiceControlEnabled": true,
    "Commands": [], "PropertyValues": {}
  },
  "Error": null
}
```
Assign device (`POST /cws/api/v2/Devices/52042/Command`, `command: "cp.deviceConfiguration:setLocation"`, `readbackPath: "/cws/api/v2/Devices/52042"`):
```json
{ "commandName": "cp.deviceConfiguration:setLocation", "parameters": { "locationId": 52134 } }
```
Readback (`GET /cws/api/v2/Devices/52042`):
```json
{ "Id": 52042, "Name": "Living Room Dimmer", "Model": "HZ-DIMEX", "UxCategory": "Light", "LocationId": 52134, "ParentDeviceId": 0 }
```

## 3. Create, Update & Recall Scene

`POST /cws/api/v2/Scenes`:
```json
{ "Name": "Evening", "Type": "Light", "DefaultLocation": 52134, "VisibleInLocations": [52134], "AddDevicesInLocation": false }
```
Response (`200 OK`):
```json
{
  "Result": {
    "Id": 61001, "Name": "Evening", "Type": "Light", "IsDeletable": true,
    "DefaultLocation": 52134, "VisibleInLocations": [52134],
    "TargetCount": 0, "Commands": [], "PropertyValues": {}
  },
  "Error": null
}
```
Update targets (`POST /cws/api/v2/Scenes/61001/Command`):
```json
{ "commandName": "cp.scene:updateSceneTargets", "parameters": { "targets": [{ "Id": 52042, "Type": "Light" }] } }
```
Recall (`POST /cws/api/v2/Scenes/61001/Command`):
```json
{ "commandName": "cp.scene:recallScene", "parameters": {} }
```
`GET /cws/api/v2/Scenes` returns `SceneListsDto` (`LightScenes`, `ShadeScenes`, `ClimateScenes`, `MediaScenes`, `EntryScenes`, `SecurityScenes`). OS `4.12+` serializes each category as `List<SceneDto>`; older builds may return `Dictionary<int, SceneDto>`.

## 4. Create & Edit Sequence (`POST /cws/api/v2/Programming/Command`)

1. Discover entities with events:
```json
{ "commandName": "cp.programming:getProgrammableEntitiesWithEvents", "parameters": { "locationId": 52134 } }
```
2. Resolve block ID (inspect exact `eventInfo`/`trigger` via `getProgrammableEvents` first):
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
Response:
```json
{ "Result": { "ProgrammingBlockId": "blk-9c4e2a10", "Steps": [] }, "Error": null }
```
3. Append command step (verify operations with `cp.programming:getSequenceOperations`):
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
4. Execute & verify (`cp.programming:runSequence` / `cp.programming:getSequenceProgrammingBlockById`):
```json
{ "commandName": "cp.programming:runSequence", "parameters": { "programmingBlockId": "blk-9c4e2a10" } }
```

## 5. Configure Keypad Buttons

1. Inspect capabilities first (`GET /cws/api/v2/Devices/52077?IncludeCommands=true&IncludeProperties=true`):
```json
{ "Id": 52077, "Name": "Entry Keypad", "Model": "HZ-KPCN", "UxCategory": "Keypad", "LocationId": 52134, "Commands": [{ "Name": "cp.keypadConfiguration:setButtonAction" }], "PropertyValues": {} }
```
2. Read button actions (`POST /cws/api/v2/Programming/Command`):
```json
{
  "commandName": "cp.programming:getModeActionItems",
  "parameters": { "programmableEntity": { "Id": 52077, "ComponentId": "button-1", "EntityType": "Button" } }
}
```
3. Set mode & attach action item (use exact values from `getAvailableModes` / `getModeAvailableActionItems`):
```json
{
  "commandName": "cp.programming:setMode",
  "parameters": { "programmableEntity": { "Id": 52077, "ComponentId": "button-1", "EntityType": "Button" }, "mode": "SceneToggle" }
}
```
```json
{
  "commandName": "cp.programming:addModeActionItem",
  "parameters": { "programmableEntity": { "Id": 52077, "ComponentId": "button-1", "EntityType": "Button" }, "actionItem": { "Id": 61001, "EntityType": "Scene" } }
}
```
4. Hardware-level button config (`POST /cws/api/v2/Devices/52077/Command`):
```json
{ "commandName": "cp.keypadConfiguration:setButtonAction", "parameters": { "buttonId": 1, "action": "RecallScene" } }
```
Read back with `cp.programming:getModeActionItems`. `cp.processorKeypadEngravingOrdering:submitOrder` is permanently forbidden via MCP.

## 6. Audio / Media Zones (`GET /cws/api/v2/media/`)

> Always use lowercase `/cws/api/v2/media/` (`MediaDto { Connections, Zones, Sources }`). `/cws/api/v2/Media/Zones` silently returns `ServerVersionInfo` and is blocked by MCP (`400 invalid_media_route`).

1. Inspect media topology (`GET /cws/api/v2/media/`):
   Returns `Connections[]`, `Zones[]` (keyed by location ID), and `Sources[]`.
2. Check compatible connectors (`POST /cws/api/v2/media/Command`):
```json
{ "commandName": "cp.media:getAllCompatibleConnectors", "parameters": {} }
```
3. Check routable endpoints for a room zone (`POST /cws/api/v2/media/52134/Command`):
```json
{ "commandName": "cp.mediaZone:findRoutableEndpoints", "parameters": {} }
```
4. Rename or enable a source (`POST /cws/api/v2/media/60010/Command`):
```json
{ "commandName": "cp.mediaSource:setName", "parameters": { "name": "Streaming Player 1" } }
```
```json
{ "commandName": "cp.mediaSource:setEnabled", "parameters": { "enabled": true } }
```
5. Configure available sources & default source for a room (`POST /cws/api/v2/media/52134/Command`):
```json
{ "commandName": "cp.mediaZone:setSourcesAvailable", "parameters": { "sourceIds": [60010, 60011] } }
```
```json
{ "commandName": "cp.mediaZone:setDefaultSource", "parameters": { "sourceId": 60010 } }
```
6. Route a device/source to a zone (`POST /cws/api/v2/media/Command`) and read back `GET /cws/api/v2/media/`:
```json
{ "commandName": "cp.media:connectDeviceToZone", "parameters": { "sourceDeviceId": 60010, "zoneId": 52134 } }
```
Verify updated routing in `Connections[]` and `Zones[]` via `readbackPath: "/cws/api/v2/media/"`.

## 7. Climate / HVAC & Thermostats (`UxCategories=Thermostat`)

1. Discover thermostats with full capabilities (`GET /cws/api/v2/Devices?UxCategories=Thermostat&IncludeCommands=true&IncludeProperties=true`):
   Returns a dictionary keyed by device ID (`Dictionary<int, DeviceDto>`).
2. Set operating mode (`POST /cws/api/v2/Devices/52088/Command`, `readbackPath: "/cws/api/v2/Devices/52088?IncludeProperties=true"`):
```json
{ "commandName": "thermostat:setMode", "parameters": { "mode": "Auto" } }
```
3. Set heat / cool / auto setpoints (verify exact unit & bounds from device `PropertyValues` first):
```json
{ "commandName": "thermostat:setHeatSetpoint", "parameters": { "setpoint": 20.5 } }
```
```json
{ "commandName": "thermostat:setCoolSetpoint", "parameters": { "setpoint": 24.0 } }
```
4. Configure fan mode or schedule mode:
```json
{ "commandName": "thermostat:setFanMode", "parameters": { "fanMode": "Auto" } }
```
```json
{ "commandName": "thermostat:setScheduleMode", "parameters": { "scheduleMode": "Hold" } }
```
Always inspect `PropertyValues` on readback (`Error === null`). Never invoke `cp.scheduler:deleteAllEvents` without explicit user confirmation (`confirm: true` + `confirmCommand`).

## 8. Backup & Restore (`controlSystem` Device, e.g. `52001`)

1. Discover `controlSystem` device dynamically (`GET /cws/api/v2/Devices?UxCategories=cp.deviceUxCategory:controlSystem&IncludeCommands=true&IncludeProperties=true`), or call `ib_cws_read(preset="system_health")`.
2. List existing backups (`POST /cws/api/v2/Devices/52001/Command`, Tier-0 read-only; also available via `ib_cws_read(preset="backups")`):
```json
{ "commandName": "cp.processorBackupRestore:beginConfigurationListRetrieval", "parameters": { "deployCode": "" } }
```
3. Trigger a new backup (`POST /cws/api/v2/Devices/52001/Command`, Tier-1 safe write with `waitForEvent: ["cp.types:operationStatusChanged"]`):
```json
{ "commandName": "cp.processorBackupRestore:beginBackupOperation", "parameters": { "operation": "backupConfiguration" } }
```
Valid `operation` values: `"backupLog"` (`0`), `"backupConfiguration"` (`1`), `"backupGoldenConfiguration"` (`2`).
Confirm completion (`VerifiedStatus: Passed`) via a follow-up `beginConfigurationListRetrieval` (note: WSS event `cp.processorBackupRestore:configurationListChanged` requires `RegisteredWithMyCrestron: true`). Always use singular `/Command` (never `/Commands`, which silently returns `ServerVersionInfo`).
4. **Restore a backup** (high-impact confirmation-gated — requires explicit user approval, `confirm: true`, and exact `confirmCommand`):
```json
{
  "pid": "<processor-uuid>",
  "method": "POST",
  "path": "/cws/api/v2/Devices/52001/Command",
  "command": "cp.processorBackupRestore:beginConfigurationRestore",
  "confirm": true,
  "confirmCommand": "cp.processorBackupRestore:beginConfigurationRestore",
  "body": { "commandName": "cp.processorBackupRestore:beginConfigurationRestore", "parameters": { "deployCode": "", "configurationId": "<id>", "filename": "<exact-backup-filename>" } }
}
```
> Restoring overwrites the active processor configuration and triggers a restart. Always verify the exact `configurationId` and `filename` from `configurationListChanged` first.

## 9. System Health Readback (Single Tunnel Session)

Use `ib_cws_read(preset="system_health")` to read `GET /cws/api/v2`, `controlSystem` read-only property groups (`cp.processorInformation*`, `cp.processorNetwork*`, `cp.processorSoftwareUpdate*`, sanitized non-secret `cp.userAccounts*`), and `cp.processorOperations:getAvailableLogs` over **one shared ConfigureProRelay tunnel session**. Secret-bearing keys (`password`, `pin`, `pincode`, `secret`, `token`, `authKey`, `privateKey`, `hash`, `salt`) are stripped before returning.
