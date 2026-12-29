# WebDriver `:4490`, Logic Wiring, Driver Lifecycle & Operational Console

## 1. InfinityBridge Main WebDriver (`:4490`)

Use `ib_webdriver_read` and `ib_webdriver_mutate` for InfinityBridge-managed integrations inside Crestron Home:

- **Read presets** (`ib_webdriver_read`, 12 total):
  - `config_export` — full driver configuration (supports `section`, `paginate: true` anti-413 paging)
  - `entities_export` — entities inventory (use pagination on large projects)
  - `lutron_overview` — Lutron HomeWorks QSX state and commissioning processors (`includeDetails?`)
  - `ir_overview` — `.ir` files and IR thermostat mappings
  - `integrations_overview` — compact summary across all 11 integrations (`summaryOnly: true` by default)
  - `logic_overview`, `custom_tiles_overview`, `thermostats_overview`, `vacation_away_overview`, `dsc_overview`, `cctv_overview`, `health_snapshot` — targeted domain overviews and WebDriver health snapshot (MCP v1.2.0)
- **Safe mutations** (`ib_webdriver_mutate`):
  - Always sends `X-IB-Strict-Revision: 1` (even without a body) and injects `expectedRevision` into plain-object JSON bodies.
  - Supports `dryRun: true` (full gate/path/body validation without executing), optional `preSnapshot` / `preSnapshotPath` read before mutating, and automatic post-write `readback` / `readbackPath`.
  - On HTTP `409`, re-read the resource, take the new revision, and retry — never force-overwrite.
  - Supports binary payloads via `bodyBase64` + `contentType` (e.g. `.ir` uploads).
  - Never request `/reveal` endpoints (including `/api/organizations/provisioning-defaults/reveal` — permanently hard-denied for AI/MCP with `403`).
  - For subordinate SSH/SFTP targets (`ib_files_read`, `ib_files_write`, `ib_diagnostics`, `ib_console_write`), pass optional `targetId` + `credentialMode: "primary" | "org-chdevice" | "saved"` (plus `credentialId` UUID when `"saved"`) so Cloud resolves vaulted credentials server-side without ever exposing plaintext passwords (keeping `IBAdmin` as primary on the processor).

### 1.1 Create, Read, Update & Trigger Logic Blocks (`:4490`)

> Contracts verified against `Router.cs`, `LogicComponentBase.cs`, `LogicSignalConfiguration.cs`, `LogicToggleComponent.cs`, and `LogicTimerConfiguration.cs`. IDs (`comp-7f3a1b9c`) are illustrative placeholders.

**Create a logic block** (`POST /api/components` via `ib_webdriver_mutate`; `sourceAreaName` is rejected on this endpoint):

Request JSON:
```json
{
  "name": "Hallway Motion Timer",
  "type": "logic.timer",
  "initialConfig": {
    "schemaVersion": 1,
    "name": "Hallway Motion Timer",
    "durationSeconds": 180,
    "isRepeated": false
  }
}
```

Response JSON (`201 Created`):
```json
{
  "controllerId": "comp-7f3a1b9c"
}
```

**Read configuration** (`GET /api/components/comp-7f3a1b9c/configuration` via `ib_webdriver_read`):

Response JSON (`200 OK`):
```json
{
  "schemaVersion": 1,
  "revision": 0,
  "name": "Hallway Motion Timer",
  "durationSeconds": 180,
  "isRepeated": false
}
```
> For `tile.custom` and `control.autoofftoggle`, both `GET` and `PUT` wrap the payload as `{ "component": { ... }, "processorUtc": "..." }`.

**Update configuration with strict optimistic concurrency** (`PUT /api/components/comp-7f3a1b9c/configuration` via `ib_webdriver_mutate`):

`ib_webdriver_mutate` automatically sends `X-IB-Strict-Revision: 1` and injects `expectedRevision` into plain-object JSON bodies. Both `{ "configuration": { ... }, "expectedRevision": 0 }` and flat config fields with `"expectedRevision": 0` are accepted; `signalNames` allows at most `64` entries with keys `<= 64` chars and values `<= 80` chars.

Request JSON:
```json
{
  "expectedRevision": 0,
  "configuration": {
    "schemaVersion": 1,
    "name": "Hallway Motion Timer",
    "durationSeconds": 300,
    "isRepeated": false,
    "signalNames": {
      "timerElapsed": "Auto-Off Elapsed"
    }
  }
}
```

Response JSON (`200 OK`):
```json
{
  "saved": true,
  "revision": 1,
  "configuration": {
    "schemaVersion": 1,
    "revision": 1,
    "name": "Hallway Motion Timer",
    "durationSeconds": 300,
    "isRepeated": false,
    "signalNames": {
      "timerElapsed": "Auto-Off Elapsed"
    }
  }
}
```

Conflict response (`409 Conflict`):
```json
{
  "error": "Configuration revision mismatch. Please reload."
}
```
(Missing or negative `expectedRevision` under `X-IB-Strict-Revision: 1` returns `409` with `"Configuration expectedRevision is required."`.)

Validation error (`400 Bad Request`):
```json
{
  "error": "Signal names must be at most 80 characters."
}
```

**Execute runtime command** (`POST /api/components/comp-7f3a1b9c/command` via `ib_webdriver_mutate`):

Request JSON:
```json
{
  "command": "startTimer"
}
```
For `logic.toggle`, use `"toggleInput"`, `"setInput"`, or `"resetInput"`. Note that `PUT /configuration` on `logic.toggle` preserves the live `isOn` state and only updates configuration fields (`name`, `signalNames`).

**Delete logic block** (`DELETE /api/components/comp-7f3a1b9c`).

#### All 9 Logic Block Types (`type`)

| `type` | Key Config Fields (`schemaVersion: 1`) | Runtime Commands |
|---|---|---|
| `logic.and` | `name`, `signalNames` | `resetAll`, `setInput0..15`, `resetInput0..15`, `toggleInput0..15` |
| `logic.or` | `name`, `signalNames` | `resetAll`, `setInput0..15`, `resetInput0..15`, `toggleInput0..15` |
| `logic.xor` | `name`, `signalNames` | `resetAll`, `setInput0..15`, `resetInput0..15`, `toggleInput0..15` |
| `logic.counter` | `name`, `signalNames`, count/output settings | `count`, `decrement`, `resetCounter`, `setCount` |
| `logic.interlock` | `name`, `signalNames`, output settings | selection/reset commands |
| `logic.toggle` | `name`, `signalNames`, `isOn` (live state preserved on `PUT`) | `toggleInput`, `setInput`, `resetInput` |
| `logic.timer` | `name`, `signalNames`, `durationSeconds` (`1..86400`, default `60`), `isRepeated` | `startTimer`, `resetTimer`, `stopTimer`, `toggleTimer` |
| `logic.oscillator` | `name`, `signalNames`, timing settings | start/stop commands |
| `logic.runontimer` | `name`, `signalNames`, run-on duration settings | trigger/cancel commands |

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

- **Read/list/download**: `ib_files_read` (`targets`, `list`, `stat`, `storage`, `download` `<= 512 KiB`, `utf8|base64`) works even when `projects.ai_read_only = true`, reusing Cloud's **Persistent SFTP Session Pool (`120s` idle TTL, FIFO `maxConcurrent = 1` per `(pid, targetId)`)**.
- **Write/upload/delete**: `ib_files_write` (`upload <= 16 MiB`, `mkdir`, `rename`, `delete`) requires `ai_read_only = false` and shares the same pooled SFTP session.
- **Protected paths (always denied)**: `Data/ThirdParty/InfinityBridge`, `InfinityBridgeIpc`, and `.gateway-*` (orphan `.ibpart` cleanup outside protected prefixes is allowed).

### Driver Deployment Options
1. **Official Cloud release OTA (preferred)**: `ib_driver_deploy(mode="cloud_release")`. Returns `202` (`retrySafe: false`) — poll status, never auto-retry.
2. **Local Proxy install / dev sideload**: `ib_driver_deploy(mode="proxy_install")` or `proxy_sideload_dev` (requires connected Proxy GPUI `0.2.21+`, current `0.2.25`, and `projects.ai_read_only = false`; zero timed leases or HITL modals).
3. **Manual CWS v2 refresh/swap lifecycle** (when sideloading a `.pkg` to `/user/ThirdPartyDrivers/Import`):
   - Upload `.pkg` via `ib_files_write(action="upload")` (or Proxy sideload).
   - Run `cp.platformDriverController:beginLocalDriverRefresh` on device `-6`.
   - Poll `cp.platformDriverController:getIsDriversRefreshInProgress` until `false`.
   - Inspect new driver via `ib_cws_read(preset="drivers", query="<name>")`.
   - Call `cp.platformDriverController:prepareDriverForUse` and `beginSwapDriverForAllEligibleDevices` (check `findUnloadReloadDriversAffectedDevices` first).

## 5. Operational Console & SSH Caveats

> For the complete Crestron Home (`CH` / `PYNG` / C-Wolf) console reference — including the mandatory `ENABLEPROGRAMCMD`/`DISABLEPROGRAMCMD` gate, all 36 live `CH` subsystems, the 9 live `CH API` nodes (and 11 phantom `CH API` warnings replaced in `@infinitybridge/contracts 4.6.1`), 652 `CH` tree commands, 199 direct commands (107 hidden), and 102 hidden legacy loggers — see [console-commands-crestron-home.md](console-commands-crestron-home.md). For underlying 4-Series Linux OS commands, see [console-commands-4series.md](../../crestron-simpl-engineering/references/console-commands-4series.md).

- **Read-only diagnostics & `commands: [...]` batching** (`ib_diagnostics(action="console")`): runs the allowlisted safe queries (`VER`, `UPTIME`, `ERRLOG`, `PROGCOMMENTS:<slot>`, `APPSTAT -P:<slot>`, `IPT -P:<slot>`, etc.; bare `PROGLOAD` is excluded) even on `ai_read_only = true` projects, falling back to SSH **only** on `409 processor_runtime_action_unavailable` (**no `CTP -> SSH` double-auth attempt on invalid password**). Always batch multiple commands via `commands: [...]` (`1..16`) over Cloud's **Persistent SSH Shell Pool (`90s` idle TTL, strict per-`(pid, targetId)` FIFO `maxConcurrent = 1`)** rather than firing parallel or iterative single-command SSH storms.
- **Write console** (`ib_console_write`, requires `ai_read_only = false`):
  - `action: "console"` — allows `ERRLOG CLEAR`, `CH API ...`, `CH LOGGER ...`, `COMPACT`, `NVRAMTEST`, `HOSTNAME`, `TIMEZONE` (supports `commands: [...]` `1..16` batching over the Persistent SSH Shell Pool).
  - `action: "reboot" | "progreset" | "progload"` — requires `confirm: true`.
  - Factory wipes (`RESTORE`, `INITIALIZE`, `FORMAT`, `BETACLEANUP`, `DEL`, password/SSL commands) are permanently hard-denied.
- **Zero auth-retry / circuit-breaker (`retrySafe: false`) across SSH, SFTP, CTP, CWS WSS `:49000`, and `ib_remote_*`:** on `401 authentication_failed`, `409 credential_auth_locked`, `429 target_auth_cooldown`, `409 ssh_password_expired`, or target HTTP `401`/`403`, **STOP IMMEDIATELY**. Never retry in a loop, never cycle `credentialMode` (`primary` -> `org-chdevice` -> `saved`), and never guess `credentialId` UUIDs — Crestron 4-Series PAM/sshd, Lutron QSX (3 min), DoorBird, and AV web UIs lock out accounts/IPs after 3–5 failed logins. Escalate to the human operator to update/verify credentials in Cloud Device Credentials Vault (which reactively clears the circuit-breaker).
- **`409 ssh_password_expired` & `IBAdmin` auto-finalization**: Cloud automatically finalizes Crestron 4-series `IBAdmin` temporary SSH passwords both at initial provisioning and on first interactive SSH shell, persisting the permanent password to the encrypted Cloud vault. `409 ssh_password_expired` remains as a safety guard for non-managed/human accounts — rotate those on the device (or use direct Cloud CWS v2 `rebootController:reboot` with confirmation).
