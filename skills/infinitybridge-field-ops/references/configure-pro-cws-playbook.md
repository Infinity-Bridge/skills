# Configure Pro & Crestron Home CWS v2 Playbook

Use this playbook whenever reading, auditing, or safely mutating Crestron Home OS (`4.12.x`) via CWS v2 (`ib_cws_read`, `ib_cws_mutate`) or degrading to desktop **Configure Pro** (`ib_configure_pro_open`).

Source catalog: `crestron/docs/CWS-V2-CONFIGURE-PRO-CATALOG.md`  
Zod v4 schemas: InfinityBridge Cloud's CWS v2 Zod v4 schema pack (`4.12.x`, validated live on `CP4-R` testing and `MC4-R` showroom running `ProgramVersion: "4.012.0194"`).

---

## 1. Safety & Version Gates (Always Apply)

1. **Direct Cloud transport (default):** `ib_cws_read` and `ib_cws_mutate` default to `route="cloud"`, communicating directly with `ConfigureProRelay` over `/api/tunnel/configure` (no Proxy GPUI required!). Pass `route="proxy_lan"` + `lanIp` only for LAN-only targets.
   - `ib_cws_read` supports `preset: "audit" | "device_capabilities" | "drivers" | "backups" | "programming_summary"`, plus `includeCommands` / `includeProperties` / `deviceId`.
   - `ib_cws_mutate` supports optional **`waitForEvent`** (and `waitEventTimeoutMs`, `1000..30000 ms`) over WSS `:49000` on the same tunnel session, automatically authenticated server-side via the encrypted Cloud device vault (`eventAuthenticated: true|false`, zero passwords or tokens exposed to any MCP client).
2. **Denylist-based policy (`projects.ai_read_only = false` required for AI client writes; human Cloud UI unaffected):**
   - **Standard CWS v2 & ~560 extended `cp.*` commands:** allowed automatically (`cp.keypadConfiguration*`, `cp.light*`, `cp.shade*`, `cp.daliGroup*`, `cp.device*`, `cp.driver*`, `cp.ioPorts*`, `cp.power*`, `cp.camera*`, `cp.security*`, `cp.pool*`, `cp.bacnet*`, `cp.lutron*`, `cp.meetingSpace*`, `cp.variables:*`, `QuickActions`, etc.) without manual `allowTier2`/`backupTaken`/`homeOsVersion` flags. If `homeOsVersion` is explicitly provided, it must be `>= 4.12.0`.
   - **Confirmation-required high-impact commands (17 total; `403 cws_confirmation_required` unless `confirm: true` AND exact `confirmCommand` match):** `beginSoftwareDownload`, `beginSoftwareUpdate`, `beginUpdateConnectedDevices`, `beginUpdateManagedDevices`, `removeDevice`, `beginConfigurationRestore`, `beginUpdateNetworkProperties`, `importDeployCode`, HomeKit/Voice pairing commands, `deleteAllSequenceSteps`, `cp.scheduler:deleteAllEvents`, `beginReboot`, and `rebootController:reboot`.
   - **Permanently forbidden (`403 cws_permanently_forbidden`):** `beginFactoryReset`, any non-GET `cp.userAccounts:*` write, `updateWebAuthenticationToken`, and `submitOrder` (paid keypad engraving).
3. **Readback rule:** `POST /cws/api/v2/.../Command` wraps every payload in `{ Result, Error }`. Always check `Error === null`; remember `Error.ErrorCode` is a **string enum** (`"Unspecified"`, `"InvalidArgument"`, `"InvalidOperation"`, `"Authentication"`, `"Timeout"`, `"Processing"`, `"FirmwareOutOfDate"`).
4. **Watch the `/media/` pitfall:** **ALWAYS** request lowercase `/cws/api/v2/media/` (returns `MediaDto { Connections, Zones, Sources }`). Calling `/cws/api/v2/Media/Zones` silently returns HTTP `200` with `ServerVersionInfo`!

---

## 2. Domain Recipes (A–F)

### A. Auth, WSS `:49000` & Token Rotation
- Obtain `Crestron-RestAPI-AuthKey` via `POST /cws/api/v2/login` or the first WSS `:49000` auth frame (`AuthenticationResponse.RestV2Token`).
- Rotate `RestV2Token` by calling `GET /cws/api/v2/login` at **80%** of remaining JWT lifetime (20% margin before `exp`), matching Configure Pro `ServerConnection.cs`.
- Subscribe to WSS `:49000` frames by `"EventType"` (e.g. `cp.types:operationStatusChanged`, `cp.device:configurationChanged`).
- Note: never print tokens, auth keys, or passwords in logs or chat.

### B. Rooms & Levels (`Locations`)
1. Audit: `GET /cws/api/v2/Locations` (read-only).
2. Create/rename: `POST /cws/api/v2/Locations` or `PUT /cws/api/v2/Locations/{id}` + readback `GET /cws/api/v2/Locations`.
3. Move device to room: `POST /cws/api/v2/Devices/{id}/Command` with `cp.deviceConfiguration:setLocation` `{ "locationId": <id | null> }` + readback `GET /cws/api/v2/Devices/{id}`.
4. Delete room: `DELETE /cws/api/v2/Locations/{id}` — verify zero attached devices/scenes/groups first and take backup.

### C. Hardware Discovery, Acquisition & Driver Controller
Fixed internal gateway device IDs: `0` (RF/infiNET EX), `-4` (Cresnet), `-5` (Ethernet), `-6` (Driver Management), `-7` (Scheduler), `-8` (BACnet).
1. Audit unassigned devices: `GET /cws/api/v2/Devices?Locations=Unassigned` (read-only). Remember response is a JSON **object** `{ "<id>": DeviceDto }`, not an array.
2. Refresh & inspect drivers (Device `-6`):
   - Read: `cp.platformDriverController:getDrivers`, `getIsDriversRefreshInProgress`, `findUnloadReloadDriversAffectedDevices`.
   - Write: `refreshDrivers` / `beginLocalDriverRefresh` -> wait for WSS `driversRefreshCompleted` -> `prepareDriverForUse` -> `commissionDevice` / `beginReloadDrivers`.
3. Ethernet discovery (Device `-5`):
   - Read: `cp.platformEthernetDiscovery:searchAddresses`, `cp.platformController:managedDevicesExtended`.
   - Write: `cp.platform:refreshDevices`, `startIdentifyingManagedDevice` / `stopIdentifyingManagedDevice`, `addSearchAddress`, `addSearchRange`, `commissionManagedDevice`, `repairManagedDevice`.
4. Wireless RF (Device `0`):
   - Read: `channels`, `availableChannels`, `networkIdentifiers`.
   - Write: `setChannel` / `autoSelectChannel` (causes brief RF drop — backup first).

### D. Audio Zones & Media Rooms (DM-NAX / SWAMP / DM)
1. Audit graph: `GET /cws/api/v2/media/` (read-only) -> inspect `Connections[]`, `Zones[]`, `Sources[]`.
2. Standard adjustments: `cp.mediaSource:setName`, `setEnabled`; `cp.mediaZone:setSourcesAvailable`, `setDefaultSource`, `setAutoSelectFrom`, `setUseLastRoutedSourceAsDefaultSource`.
3. Matrix wiring (backup recommended + `>= 4.12.0` gate when `homeOsVersion` specified):
   - Check compatible endpoints first via `cp.media:getAllCompatibleConnectors` and `cp.mediaZone:findRoutableEndpoints`.
   - Connect via `cp.media:connectDevices`, `connectDeviceToZone`, or `connectDeviceToDestination`.
   - Disconnect via `cp.media:disconnect` passing exact `ConnectionDto`.
   - Audio routing options: `cp.mediaZone:setAudioEndpointForSource`, `setPowerOnPreferredAudioDestination`, `cp.mediaZoneRoutingConfiguration:setAudioFollowsVideo`.

### E. Climate / HVAC & Thermostats
1. Audit thermostats: `GET /cws/api/v2/Devices?UxCategories=Thermostat` (read-only).
2. Setpoint/mode updates: `thermostat:setHeatSetpoint`, `setCoolSetpoint`, `setAutoSetpoint`, `setMode`, `setScheduleMode`, `setFanMode`, `setFanSpeed`.
3. Hardware configuration: `cp.thermostatDeviceConfiguration:setEnableFanControl`, `setHeatCoolDeadBandType`, `setOutdoorTemperatureSensorDevice`, `thermostatDeviceConfiguration:setTemperatureScale`, `setFailsafeTemperature`, `setHeatAnticipator`, `setMainValveTimeDelay`, `setTemperatureSensorOffset`.
4. `cp.scheduler:deleteAllEvents` requires explicit `confirm: true` + `confirmCommand` (never run without user confirmation).

### F. Scenes, Groups & Wiring InfinityBridge Main's 9 Logic Blocks
1. Audit: `GET /cws/api/v2/Groups` (`ShadeGroups`, `LightGroups` maps), `GET /cws/api/v2/Scenes` (`SceneListsDto` — handle array OR map per category), `GET /cws/api/v2/QuickActions`.
2. Groups/Scenes writes: `cp.group:{setGroupName,addMember,removeMember}`, `cp.scene:{recallScene,setName,setSceneType,setVisibleInLocations,setSceneDetails,updateSceneTargets,updateSceneDefinition}`.
3. Wiring InfinityBridge Main's 9 Logic Blocks into Crestron Home Sequences (`POST /cws/api/v2/Programming/Command`):
   - Call `cp.programming:getProgrammableEntitiesWithEvents` to locate the InfinityBridge logic entity ID.
   - Call `cp.programming:getProgrammableEvents` to verify the exact `RegisterRenameableEvent` IDs:
     - `logic.and`: `andOutputSet`, `nandOutputSet`
     - `logic.or`: `orOutputSet`, `norOutputSet`
     - `logic.xor`: `xorOutputSet`, `xnorOutputSet`
     - `logic.counter`: `triggerReset`, `triggerOutput1..10`, `countChanged`
     - `logic.interlock`: `outputReset`, `output1..10High`, `output1..10Low`, `selectionChanged`
     - `logic.toggle`: `outputHigh`, `outputLow`
     - `logic.timer`: `timerStarted`, `timerElapsed`, `timerReset`, `timerStopped`
     - `logic.oscillator`: `oscillatorStarted`, `oscillatorStopped`, `outputHigh`, `outputLow`
     - `logic.runontimer`: `ended`
   - Read target operations via `cp.programming:getSequenceProgrammableEntities` & `getSequenceOperations`.
   - Add sequence step via `cp.programming:createSequenceCommandStep` and verify with `getSequenceProgrammingBlockById`.
   - Test execution safely via `cp.programming:runSequence`.
   - `cp.programming:deleteAllSequenceSteps` requires explicit `confirm: true` + `confirmCommand` (never run without user confirmation).

---

## 3. Troubleshooting & Degradation Table

| Symptom | Cause | Action |
|---|---|---|
| `401` `"Missing authentication key."` | Expired or missing `Crestron-RestAPI-AuthKey` | Re-login via `POST /cws/api/v2/login` or refresh at 80% TTL |
| `200` returning `ServerVersionInfo` on a sub-route | Wrong path casing/shape (e.g. `/Media/Zones`) | Use exact Configure Pro path (`/cws/api/v2/media/`) |
| `403 project_ai_read_only` | Project has `ai_read_only = true` for `ibk_` AI clients | Enable writes in Cloud project settings (human Cloud UI unaffected) |
| `403 cws_confirmation_required` | High-impact op missing confirmation | Get user confirmation, pass `confirm: true` + exact `confirmCommand` |
| `403 cws_permanently_forbidden` | Permanently forbidden command (`beginFactoryReset`, non-GET `cp.userAccounts:*`, `updateWebAuthenticationToken`, `submitOrder`) | Perform manually in Configure Pro via `ib_configure_pro_open` |
| `403 home_os_version_unsupported` | Explicitly supplied `homeOsVersion < 4.12.0` | Read-only allowed; call `ib_configure_pro_open` for gated changes |
| `Error.ErrorCode === "Processing"` | Async driver/backup op in flight | Poll WSS `:49000` `cp.types:operationStatusChanged` instead of retrying |
