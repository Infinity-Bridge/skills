# Configure Pro & Crestron Home CWS v2 Playbook

Concise operational playbook for `ib_cws_read`, `ib_cws_mutate`, and desktop **Configure Pro** handoff (`ib_configure_pro_open`) on Crestron Home OS `4.12+` (validated against `CP4-R` and `MC4-R` running `ProgramVersion: "4.012.0194"`).

> For full DTOs and request/response JSON examples, use `crestron-home-engineering` (`cws-v2-wire-facts-and-domains.md`, `cws-v2-json-recipes.md`).

---

## 1. Transport, Policy & Pitfalls

1. **Direct Cloud transport & presets (default):** `ib_cws_read` and `ib_cws_mutate` default to `route="cloud"` over `/api/tunnel/configure` (no Proxy GPUI required). Supported `ib_cws_read` presets: `audit`, `system_health`, `device_capabilities`, `drivers`, `backups`, `programming_summary`, plus domain presets `rooms_and_devices`, `media_and_climate`, `scenes_and_sequences`, `network_and_updates`, and `oobe_readiness`. Read the live CWS policy catalog via MCP Resource `infinitybridge://cws/catalog`. Use `route="proxy_lan"` + `lanIp` only for LAN-only targets.
2. **Denylist policy & safer mutations (project must be unlocked by an interactive human `owner`/`admin` via the Standalone AI Access Popup — max `24h` / `1..1440` min, outside Project Settings):**
   - Standard CWS v2 & ~560 extended `cp.*` commands run directly. `body` must be a JSON object, and `command` must match `body.CommandName` (`400 cws_command_mismatch` otherwise).
   - **Safer mutations (MCP v1.2.0):** `ib_cws_mutate` supports `dryRun: true` (full gate/path/body validation without executing), optional `preSnapshot` / `preSnapshotPath` read before mutating, and automatic post-write `readback` / `readbackPath`. Error responses include structured `code`, `status`, `message`, and `nextAction` hints.
   - **17 confirmation-required commands** return `403 cws_confirmation_required` unless `confirm: true` + exact `confirmCommand`.
   - **4 permanently forbidden categories** (`beginFactoryReset`, non-GET `cp.userAccounts:*`, `updateWebAuthenticationToken`, `submitOrder`) always return `403 cws_permanently_forbidden`.
   - `degradeToConfigurePro` defaults to `false`; call `ib_configure_pro_open` explicitly when needed.
3. **Readback rule:** `POST /cws/api/v2/.../Command` wraps every payload in `{ Result, Error }`; check `Error === null`. `Error.ErrorCode` is a string enum (`"Unspecified"`, `"InvalidArgument"`, `"InvalidOperation"`, `"Authentication"`, `"Timeout"`, `"Processing"`, `"FirmwareOutOfDate"`).
4. **Media route pitfall:** always use lowercase `/cws/api/v2/media/` (`MediaDto { Connections, Zones, Sources }`). `/cws/api/v2/Media/Zones` silently returns `200` `ServerVersionInfo` and is blocked with `400`.

---

## 2. Domain Checklists (B–F)

*(Auth/token rotation is handled server-side by Cloud's encrypted vault and tunnel relay — MCP clients never manage `RestV2Token` or `Crestron-RestAPI-AuthKey` directly.)*

### B. Rooms & Levels (`Locations`)
1. Read: `GET /cws/api/v2/Locations`.
2. Create/rename: `POST /cws/api/v2/Locations` or `PUT /cws/api/v2/Locations/{id}` + readback.
3. Assign device: `POST /cws/api/v2/Devices/{id}/Command` (`cp.deviceConfiguration:setLocation`, `{ "locationId": <id | null> }`) + readback.
4. Delete room: `DELETE /cws/api/v2/Locations/{id}` after verifying zero attached devices/scenes/groups.

### C. Hardware Discovery, Acquisition & Driver Controller
Fixed internal gateway IDs: `0` (RF/infiNET EX), `-4` (Cresnet), `-5` (Ethernet), `-6` (Driver Management), `-7` (Scheduler), `-8` (BACnet).
- Audit unassigned: `GET /cws/api/v2/Devices?Locations=Unassigned` (object keyed by ID, not an array).
- Drivers (`-6`): `getDrivers`, `getIsDriversRefreshInProgress`, `findUnloadReloadDriversAffectedDevices`; writes: `refreshDrivers` / `beginLocalDriverRefresh` -> `prepareDriverForUse` -> `commissionDevice` / `beginReloadDrivers`.
- Ethernet (`-5`): `searchAddresses`, `managedDevicesExtended`, `refreshDevices`, `startIdentifyingManagedDevice`, `commissionManagedDevice`, `repairManagedDevice`.
- RF (`0`): `channels`, `availableChannels`, `networkIdentifiers`, `setChannel` / `autoSelectChannel` (brief RF drop).

### D. Audio Zones & Media Rooms
- Read: `GET /cws/api/v2/media/` -> `Connections[]`, `Zones[]`, `Sources[]`.
- Check compatibility via `getAllCompatibleConnectors` and `findRoutableEndpoints` before `connectDevices`, `connectDeviceToZone`, `connectDeviceToDestination`, or `disconnect`.

### E. Climate / HVAC & Thermostats
- Read: `GET /cws/api/v2/Devices?UxCategories=Thermostat`.
- Updates: `thermostat:{setHeatSetpoint,setCoolSetpoint,setAutoSetpoint,setMode,setScheduleMode,setFanMode,setFanSpeed}` and `cp.thermostatDeviceConfiguration:*`.
- `cp.scheduler:deleteAllEvents` requires `confirm: true` + `confirmCommand`.

### F. Scenes, Groups & Wiring InfinityBridge Main's 9 Logic Blocks
- Read: `GET /cws/api/v2/Groups`, `GET /cws/api/v2/Scenes` (`SceneListsDto`), `GET /cws/api/v2/QuickActions`.
- Locate logic events via `cp.programming:getProgrammableEntitiesWithEvents` and `getProgrammableEvents`:
  - `logic.and`: `andOutputSet`, `nandOutputSet` | `logic.or`: `orOutputSet`, `norOutputSet` | `logic.xor`: `xorOutputSet`, `xnorOutputSet`
  - `logic.counter`: `triggerReset`, `triggerOutput1..10`, `countChanged`
  - `logic.interlock`: `outputReset`, `output1..10High`, `output1..10Low`, `selectionChanged`
  - `logic.toggle`: `outputHigh`, `outputLow` | `logic.timer`: `timerStarted`, `timerElapsed`, `timerReset`, `timerStopped`
  - `logic.oscillator`: `oscillatorStarted`, `oscillatorStopped`, `outputHigh`, `outputLow` | `logic.runontimer`: `ended`
- Wire via `cp.programming:createSequenceCommandStep` + verify with `getSequenceProgrammingBlockById` + test via `runSequence`.
- `cp.programming:deleteAllSequenceSteps` requires `confirm: true` + `confirmCommand`.

---

## 3. Troubleshooting Table

| Symptom | Cause | Action |
|---|---|---|
| `400` on `/Media/Zones` | Wrong casing/shape | Use lowercase `/cws/api/v2/media/` |
| `400 cws_command_mismatch` | `command` arg ≠ `body.CommandName` | Align both or omit redundant arg |
| `403 project_ai_read_only` | Project effectively read-only (AI clients cannot change `ai_read_only`) | Ask an interactive human `owner`/`admin` to unlock via the **Standalone AI Access Popup** in Cloud UI (project header pill / sidebar row) or Proxy GPUI `v0.2.25` (`1..1440` min, max `24h`) |
| `403 cws_confirmation_required` | High-impact op missing confirmation | Get user confirmation, pass `confirm: true` + exact `confirmCommand` |
| `403 cws_permanently_forbidden` | Hard-denied command | Use Configure Pro (`ib_configure_pro_open`) |
| `403 home_os_version_unsupported` | Explicitly supplied `homeOsVersion < 4.12.0` | Use read-only or call `ib_configure_pro_open` |
| `Error.ErrorCode === "Processing"` | Async operation running | Poll/wait instead of retrying |
