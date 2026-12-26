# Lutron Integration Reference (HomeWorks QSX / LEAP)

Covers the **InfinityBridge.Main** Lutron LEAP integration (`/api/lutron/*`), verified against `crestron/home-driver/Drivers/InfinityBridge.Main/Integrations/Lutron/{ApiHandler.cs,Api/*.cs}` and `crestron/home-driver/API/Lutron/`.

> **Read-only overview preset:** `ib_webdriver_read(preset="lutron_overview")` fetches the deduplicated default paths through the shared max-2/`pid` queue:
> - Default (`includeDetails` omitted/`false`): `/api/lutron/state` and `/api/lutron/commissioning/processors` (`LUTRON_OVERVIEW_PATHS`).
> - With `includeDetails: true`: also fetches `LUTRON_DETAIL_PATHS` (`/api/lutron/areamap`, `/api/lutron/bindings`, `/api/lutron/timeclockevents`, `/api/lutron/variables`).

---

## 1. Protocol & Operational Gotchas (HomeWorks QSX)

| Topic | Behavior / Gotcha |
|---|---|
| Transport & Framing | TCP/TLS LEAP with CRLF framing and 30 s heartbeat (`Transport.cs`). |
| Auth Lockout | **Failed login locks out the QSX session for ~3 minutes.** Never retry login in a loop; close socket and wait. |
| Subscriptions | Subscriptions die on socket close; on reconnect the driver re-applies login, client settings, and subscriptions (`requiredSubscriptions` vs `activeSubscriptions`). |
| No-Echo Rule | Never resend to the QSX a state change received from a subscription (prevents feedback loops). |
| Paging | Large projects require `ContinuationToken` paging during discovery (`discoveryInProgress`, `discoveryComplete`, `discoveryTimedOut`). |
| Raw Endpoint | `POST /api/lutron/raw` is **fire-and-forget** (no response payload captured). |
| Time / TimeZone | QSX accepts `/system` updates for time/TZ but does **not** report TimeZone back on read `/system`. |
| DMX Zones | DMX zones arrive as `Dimmed` with levels `0–100`. |
| Enums & Fades | LEAP enums serialize **by name** (not integer). Fade format in v1 is `"hh:mm:ss"` (e.g. `"00:00:04"`). Resource IDs are strings like `"/zone/28360"` (or `"/zone/xid:{xid}"`). |
| Unverified Items | `/occupancygroup/status`, `/areascene`, `/area/{id}/associatedcontrolstation`, `GoToTilt`/`FanSpeed`/`Activate`, white tuning (`GoToWhiteTuningLevel` vs `GoToWhiteTuning`), and scene `DeactivateDevice` are flagged unverified in `12-driver-notes-gotchas.md` — test before relying on them. |

---

## 2. Read-Only Endpoints (`GET`, Cloud-Proxy Allowlisted)

| Endpoint | Query Keys | Purpose |
|---|---|---|
| `/api/lutron/state` | — | Full integration snapshot (connection, discovery, counts, areas, bindings, children, keypads, timeclocks, variables, occupancy, scenes, `bridgeInfo`, `systemInfo`, `sunriseSunset`, `autoSync`). |
| `/api/lutron/command-receipts` | `limit`, `since`, `id`, `deviceid` | Command receipt diagnostics + inbound queue depth & P95/P99 latency ticks (`inboundQueue`). |
| `/api/lutron/areamap` | — | Lutron area → Crestron Home area mappings (`lutronArea`, `chArea`). |
| `/api/lutron/bindings` | — | Multi-zone / keypad / CCO / relay bindings with controller IDs and sync status. |
| `/api/lutron/commissioning/processors` | — | Project/commissioning Lutron processor inventory. |
| `/api/lutron/mdnsscan` | — | Current mDNS scan state and discovered QSX processors. |
| `/api/lutron/timeclockevents` | — | Discovered timeclock events with schedules, astronomic offsets, dates, exceptions, and `isEnabled`. |
| `/api/lutron/variables` | — | Discovered Lutron variables with states, `activeStateHref`, `isVacationMode`, `isSecurityMode`. |

> **Admission note:** `GET /api/lutron/autosync/config` exists in `AutoSyncApi.cs` but is **not** currently in `cloud/src/lib/processorHomeHttpAdmission.ts`. Use `autoSync` inside `GET /api/lutron/state` when reading via Cloud proxy.

---

## 3. Interpreting `GET /api/lutron/state`

| Top-Level Section | Key Fields & Meaning |
|---|---|
| Connection & Auth | `enabled`, `connected`, `host`, `port`, `authMode`, `username`, `hasCertificate`, `hasPassword`, `configurationPending`, `configurationError`, `status` (e.g. `"Disabled"`), `lastError`, `linkCode`, `pairingInProgress`, `lastConnectedUtcTicks`. |
| Discovery | `discoveryComplete`, `discoveryInProgress`, `discoveryTimedOut`, `totalDiscoveredCount`, `lightCount`, `shadeCount`, `motorCount`, `switchCount`, `fanCount`, `otherCount`, `physicalPositionCount`, `simulatedPositionCount`, `discoveryCounts` (`zones`, `occupancyGroups`, `stations`, `buttonGroups`, `buttons`, `virtualButtons`, `leds`, `timeclockEvents`, `variables`, `scenes`). |
| Health & Sync | `zoneSync`, `keypadSync`, `autoSync`, `heartbeatDiagnostics` (`generation`, `heartbeatTickCount`, `heartbeatWrittenCount`, `heartbeatResponseCount`, `heartbeatTimeoutCount`, `awaitingPingResponse`, `outboundQueueDepth`, `droppedCommandsCount`, `supersededCommandsCount`, `subscriptionErrors`, `lastDisconnectReason`). |
| Subscriptions | `requiredSubscriptions` & `activeSubscriptions` (`needsZones`, `needsOccupancy`, `needsTimeclocks`, `needsVariables`, `requiredButtonHrefs`, `requiredLedHrefs`). Compare both to spot missing subscriptions after reconnect. |
| Zones (`discovered[]`) | `zoneId`, `name`, `sourceAreaName`, `kind`, `category`/`categoryName`/`categoryKey`, `level`, `tilt`, `estimatedTilt`, `switchedLevel`, `fanSpeed`, `colorTemperature`, `supportsColorTemperature`, `supportsIndependentLevelChannel`, `physicalSupportsPosition`, `supportsTilt`, `tiltMode`, `online`, `chArea`, `chRoomPath`, `roomSyncStatus`, `isMapped`, `mappedControllerId`, `mappedType`, `mappedShadeType`, `mappedSimulatePosition`, `positionTravelTimeSeconds`. |
| Mapped Children (`children[]`) | `controllerId`, `zoneId`, `bindingId`, `bindingMode`, `memberZoneIds`, `name`, `level`, `online`, `type`, `fadeSeconds`, `shadeType`, `closingDirection`, `supportsPosition`, `simulatePosition`, `supportsTilt`, `tiltFeedbackQuality`, `tiltPosition`, `chRoomPath`. |
| Bindings (`bindings[]`) | Includes `controllerId`, `online`; for button bindings also `operationStatus`, `missingSourceHrefs`, `sourceProjectMismatch`. |
| Keypads / Occupancy | `stations[]`, `buttonGroups[]`, `buttons[]` (`engraving`, `associatedLedHref`, `lastEvent`), `virtualButtons[]`, `leds[]` (`state`, `rawState`, `observationValid`, `observationGeneration`), `occupancy[]` (`occupancyStatus`, `isMapped`, `mappedControllerId`, `roomSyncStatus`). |
| Timeclocks & Variables | `timeclocks[]`, `timeclockEvents[]` (`scheduleType`, `eventType`, `astronomicType`, `astronomicOffset`, `hour`, `minute`, `activeDays`, `dates`, `exceptionDates`, `disabledDates`, `isEnabled`, `displaySchedule`), `variables[]` (`variableTypeName`, `isVacationMode`, `isSecurityMode`, `activeStateName`, `states[]`). |
| System Metadata | `bridgeInfo`, `systemInfo`, `sunriseSunset`, `scenes[]` (`href`, `areaHref`, `name`, `isActive`). |

---

## 4. Mutating Endpoints (`POST` / `DELETE`)

All write routes acquire lifecycle locking appropriately; most `POST` routes run outside the outer lifecycle lock (`IsOutsideLifecycleLock`) to avoid `lifecycle → ticker` deadlocks.

| Group | Endpoints | Notable Body Fields | Statuses |
|---|---|---|---|
| Pairing & Discovery | `POST /api/lutron/pair`, `pairconfirm`, `paircancel`, `mdnsscan`, `DELETE /mdnsscan`, `POST applydiscovered`, `test-connection` | `host`, `ip`/`ipAddress`, `port`/`leapPort`, `authMode`, `username`, `password`, `certificate`, `timeoutMs` | `200`, `202`, `400`, `409` |
| Lifecycle & Config | `POST /api/lutron/config`, `enable`, `disable`, `connect`, `reconnect`, `disconnect`, `rediscover`, `refreshsystem`, `clear`, `purge` | `enabled`, `enable`, `autoSync`, `confirmation` (must match expected token or `"PURGE"` for destructive purge) | `200`, `202`, `400`, `409` |
| Area Map | `POST` / `DELETE /api/lutron/areamap` | `lutronArea`, `chArea` | `200`, `400` |
| Zone Mapping & Control | `POST /api/lutron/map`, `map/fade`, `unmap`, `bindings`, `bindings/unmap`, `command`, `cct`, `identify` | `zoneId`, `controllerId`, `bindingId`, `type`, `name`, `sourceAreaName`, `fadeSeconds`, `level`, `position`, `tilt`, `kelvin`, `transitionTime`, `shadeType`, `closingDirection`, `simulatePosition`, `positionTravelTimeSeconds`, `tiltMode`, `enableMicropulseTilt`, `command`, `uxCategory`, `iconId`, `showInHomePage`, `showInRoomPage`, `verifyHome`, `rollback` | `200`, `400`, `404`, `409`, `503` |
| Scenes, Timeclocks, Variables | `POST /api/lutron/scene`, `timeclock`, `timeclock/toggle`, `timeclock/test`, `variable/set`, `sunrisesunset` | `sceneHref`, `href`, `variableHref`, `stateHref`, `enable`, `date` | `200`, `202`, `400`, `409` |

> **Not currently in Cloud proxy allowlist (`processorHomeHttpAdmission.ts`):** `POST /api/lutron/autosync/{config,preview,run,unignore}`, `POST /api/lutron/occupancy/{map,unmap}`, `POST /api/lutron/button/command`, `POST /api/lutron/raw`, and `POST /api/lutron/reboot`. Use local LAN WebDriver `:4490` via Proxy GPUI (`route="proxy_lan"`) only when `projects.ai_read_only = false` and explicitly authorized; never invoke `reboot` via MCP.

---

## 5. Error States & Safe Diagnostic Workflows

- **Common HTTP errors:** `400` (parse/validation error, JSON `{"error": "..."}`), `404` (`lutron endpoint not found` or missing zone/binding), `409` (conflict/state mismatch/in-use), `503` (dependency unavailable or disconnected), `HomeRenameException` (propagates Crestron Home rename status code).
- **Safe triage workflow:**
  1. Call `ib_webdriver_read(preset="lutron_overview")`.
  2. Check `connected`, `status`, `lastError`, `configurationError`, and `discoveryComplete`.
  3. Compare `requiredSubscriptions` vs `activeSubscriptions` and inspect `heartbeatDiagnostics.subscriptionErrors` and `lastDisconnectReason`.
  4. For slow or dropped actions, read `/api/lutron/command-receipts?limit=50` and check `inboundQueue.waitP95Ticks` / `rejectedCount`.
  5. For keypad issues, inspect `bindings[].missingSourceHrefs`, `bindings[].sourceProjectMismatch`, and `leds[].observationValid`.
  6. Never trigger `purge`, `clear`, or `reboot` automatically, and never spam `pair`/`connect` after an auth error (3-min QSX lockout).
