# WebDriver `:4490`, Logic Wiring, Driver Lifecycle & Operational Console

## 1. InfinityBridge Main WebDriver (`:4490`)

Use `ib_webdriver_read` and `ib_webdriver_mutate` for InfinityBridge-managed integrations inside Crestron Home:

- **Read presets** (`ib_webdriver_read`):
  - `config_export` — full driver configuration (supports `section`, `paginate: true` anti-413 paging)
  - `entities_export` — entities inventory (use pagination on large projects)
  - `lutron_overview` — Lutron HomeWorks QSX state and commissioning processors (`includeDetails?`)
  - `ir_overview` — `.ir` files and IR thermostat mappings
- **Safe mutations** (`ib_webdriver_mutate`):
  - Always sends `X-IB-Strict-Revision: 1` (even without a body) and injects `expectedRevision` into plain-object JSON bodies.
  - On HTTP `409`, re-read the resource, take the new revision, and retry — never force-overwrite.
  - Supports binary payloads via `bodyBase64` + `contentType` (e.g. `.ir` uploads).
  - Never request `/reveal` endpoints (hard-denied).

## 2. Wiring InfinityBridge Main's 9 Logic Blocks into Crestron Home Sequences

Execute via `ib_cws_mutate` on `POST /cws/api/v2/Programming/Command`:

1. Locate the InfinityBridge logic entity ID with `cp.programming:getProgrammableEntitiesWithEvents`.
2. Verify exact `RegisterRenameableEvent` IDs with `cp.programming:getProgrammableEvents`:
   - `logic.and`: `andOutputSet`, `nandOutputSet`
   - `logic.or`: `orOutputSet`, `norOutputSet`
   - `logic.xor`: `xorOutputSet`, `xnorOutputSet`
   - `logic.counter`: `triggerReset`, `triggerOutput1..10`, `countChanged`
   - `logic.interlock`: `outputReset`, `output1..10High`, `output1..10Low`, `selectionChanged`
   - `logic.toggle`: `outputHigh`, `outputLow`
   - `logic.timer`: `timerStarted`, `timerElapsed`, `timerReset`, `timerStopped`
   - `logic.oscillator`: `oscillatorStarted`, `oscillatorStopped`, `outputHigh`, `outputLow`
   - `logic.runontimer`: `ended`
3. Inspect target operations via `cp.programming:getSequenceProgrammableEntities` and `getSequenceOperations`.
4. Add step with `cp.programming:createSequenceCommandStep` and verify via `getSequenceProgrammingBlockById`.
5. Test safely with `cp.programming:runSequence`. Never invoke `cp.programming:deleteAllSequenceSteps` without explicit user confirmation (`confirm: true` + `confirmCommand`).

## 3. Organizer, Lutron QSX & IR Thermostats

- **Organizer rooms & IR thermostats**: manage room assignment, thermostat CRUD, and `.ir` sideload/replace via `ib_webdriver_mutate`. Always verify with `ib_webdriver_read(preset="ir_overview")` or `config_export` readback.
- **Lutron HomeWorks QSX**: audit `ib_webdriver_read(preset="lutron_overview")` before modifying commissioning processor mappings or integration bindings.

## 4. SFTP / FileOps & Third-Party Driver Deployment

- **Read/list/download**: `ib_files_read` (`targets`, `list`, `stat`, `storage`, `download` `<= 512 KiB`, `utf8|base64`) works even when `projects.ai_read_only = true`.
- **Write/upload/delete**: `ib_files_write` (`upload <= 16 MiB`, `mkdir`, `rename`, `delete`) requires `ai_read_only = false`.
- **Protected paths (always denied)**: `Data/ThirdParty/InfinityBridge`, `InfinityBridgeIpc`, and `.gateway-*` (orphan `.ibpart` cleanup outside protected prefixes is allowed).

### Driver Deployment Options
1. **Official Cloud release OTA (preferred)**: `ib_driver_deploy(mode="cloud_release")`. Returns `202` (`retrySafe: false`) — poll status, never auto-retry.
2. **Local Proxy install / dev sideload**: `ib_driver_deploy(mode="proxy_install")` or `proxy_sideload_dev` (requires connected Proxy GPUI `0.2.21+` and `projects.ai_read_only = false`; zero timed leases or HITL modals).
3. **Manual CWS v2 refresh/swap lifecycle** (when sideloading a `.pkg` to `/user/ThirdPartyDrivers/Import`):
   - Upload `.pkg` via `ib_files_write(action="upload")` (or Proxy sideload).
   - Run `cp.platformDriverController:beginLocalDriverRefresh` on device `-6`.
   - Poll `cp.platformDriverController:getIsDriversRefreshInProgress` until `false`.
   - Inspect new driver via `ib_cws_read(preset="drivers", query="<name>")`.
   - Call `cp.platformDriverController:prepareDriverForUse` and `beginSwapDriverForAllEligibleDevices` (check `findUnloadReloadDriversAffectedDevices` first).

## 5. Operational Console & SSH Caveats

- **Read-only diagnostics** (`ib_diagnostics(action="console")`): runs the `52` allowlisted safe queries (`VER`, `UPTIME`, `ERRLOG`, `PROGCOMMENTS:<slot>`, `APPSTAT -P:<slot>`, etc.; bare `PROGLOAD` is excluded) even on `ai_read_only = true` projects, with automatic SSH fallback on `CTP authentication failed` or `409 processor_runtime_action_unavailable`.
- **Write console** (`ib_console_write`, requires `ai_read_only = false`):
  - `action: "console"` — allows `ERRLOG CLEAR`, `CH API ...`, `CH LOGGER ...`, `COMPACT`, `NVRAMTEST`, `HOSTNAME`, `TIMEZONE`.
  - `action: "reboot" | "progreset" | "progload"` — requires `confirm: true`.
  - Factory wipes (`RESTORE`, `INITIALIZE`, `FORMAT`, `BETACLEANUP`, `DEL`, password/SSL commands) are permanently hard-denied.
- **`409 ssh_password_expired` & `IBAdmin` auto-finalization**: Cloud automatically finalizes Crestron 4-series `IBAdmin` temporary SSH passwords both at initial provisioning (`driverInfinityAdmSync.ts`) and on first interactive SSH shell (`terminalHub.ts`), persisting the permanent password to the encrypted Cloud vault. `409 ssh_password_expired` remains as a safety guard for non-managed/human accounts — rotate those on the device (or use direct Cloud CWS v2 `rebootController:reboot` with confirmation).
