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
