# Crestron Home (`CH` / `PYNG` / C-Wolf) Console Command Reference

> **Scope:** Strictly Crestron Home OS (`Crestron.Seawolf.dll` / C-Wolf running in `Prog0` / `app00` on CP4-R, MC4-R, DIN-AP4-R, PC4-R). For underlying 4-Series Linux OS commands (`VER -V`, `IPCONFIG`, `NETSTAT`, `ERRLOG`, `TOP`, `TASKSTAT`, `PROGLOAD`, `IPT`, `HELP BACNET`, and 43 hidden OS commands), see `crestron-simpl-engineering` → `references/console-commands-4series.md`.
> **Provenance:** Live-verified on physical **CP4-R** (`v2.8000.00057`, Home OS `4.012.0194`) via `ENABLEPROGRAMCMD` -> `CH -help` (36 subsystems) / `CH API -help` (9 nodes) -> `DISABLEPROGRAMCMD`, combined with complete decompiled C-Wolf (`Crestron.Seawolf.dll` + 27 `Crestron.Tools.Runtime.*.dll` assemblies): **652 `CH` tree commands** (26 hidden), **199 direct `AddNewConsoleCommand`s** (107 hidden), **102 hidden legacy debug loggers**, **5 `CH Experimental`** switches, and **70+ `CH Features`** dev switches.

---

## 1. CRITICAL Prerequisite: `ENABLEPROGRAMCMD` / `DISABLEPROGRAMCMD` Gate

- By default on CP4-R / MC4-R, `ENABLEPROGRAMCMD ?` reports **`Program 0 Command Support DISABLED.`**
- While disabled, **`CH ...`, `PYNG ...`, `CCDINFO`, `CCDLOGGING`, `MEDIAROUTER`, `SONOS`, `CLOUDRELAYREPORT`, and all Program 0 commands silently return an empty `CP4-R>` prompt with ZERO error message!**
- **Mandatory diagnostic protocol:**
  1. Run `ENABLEPROGRAMCMD` (produces no output on success; confirm with `ENABLEPROGRAMCMD ?`).
  2. Run your read-only `CH ...` / `CCD*` diagnostics.
  3. **Always restore `DISABLEPROGRAMCMD`** when finished and verify `ENABLEPROGRAMCMD ?` reports `Program 0 Command Support DISABLED.`
- **Shorthand & Alias:** `PYNG` is an exact alias for `CH` (`PYNG -help` == `CH -help`). Every `CH` node accepts `-?` / `-help` and unambiguous prefix abbreviations (e.g., `CH A` -> `CH API`, `CH API D` -> `CH API Devices`).
- **MCP Boundary:** InfinityBridge Cloud MCP `ib_diagnostics(action="console")` and `ib_console_write` allow only explicit policy-approved commands (e.g., `CH API Devices List`, `CH API Locations List`, `CH LOGGER DRIVERS ...`) and permanently hard-deny factory resets/wipes (`@infinitybridge/contracts 4.6.1` exports `CRESTRON_HOME_PROGRAM_CMD_PREREQUISITE = 'ENABLEPROGRAMCMD'` across all 22 live-verified Crestron Home catalog entries). Always prefer CWS v2 (`ib_cws_read` / `ib_cws_mutate`) over raw console mutations.

---

## 2. Live `CH -help` Top-Level Subsystems (36 Verified on CP4-R OS `4.012.0194`)

| Subsystem | Aliases / Notes | Live `CH -help` Description |
|---|---|---|
| `CH API` | — | Crestron Home API commands |
| `CH BACnet` | — | List all BACnet commands |
| `CH c2nDeviceLibrary` | — | Lists ThirdPartyCresnetDeviceLibrary commands. |
| `CH Cameras` | — | Camera Subsystem commands. |
| `CH Circadian` | — | Lists Circadian Mode commands |
| `CH CloudRelay` | — | Lists Cloud Relay Commands |
| `CH Concierge` | — | Commands for the Concierge service |
| `CH ControlSystem` | — | Control System commands. |
| `CH Devices` | — | Device Subsystem commands. |
| `CH Diagnostics` | — | Lists diagnostics commands |
| `CH Drivers` | — | Lists Device Driver commands |
| `CH Entry` | — | Entry Subsystem commands. |
| `CH ErrorLog` | `ErrLog`, `Err` | Lists logging errors and optionally other log entries from the application and control system logs. |
| `CH Experimental` | — | Manages experimental functionality; Use at your own risk. |
| `CH Features` | — | Development features; Only use if instructed to do so. |
| `CH Gateway` | — | Lists Gateway Commands |
| `CH HealthDashboard` | — | List all Health Dashboard commands |
| `CH ImageStore` | — | Image Store commands. |
| `CH Import` | — | Commands for Logging/Debugging configuration import. |
| `CH Intercom` | — | Intercom Subsystem commands. |
| `CH Interrupts` | — | Lists Interrupts commands |
| `CH KeypadCapability` | — | Lists KeypadCapability configuration commands |
| `CH Locations` | — | Lists Location commands |
| `CH Logger` | `Logging` | Logging related commands |
| `CH Lutron` | — | Lutron system integration functions |
| `CH Media` | — | Media Subsystem commands. |
| `CH PhoenixDeviceManager` | — | Lists PhoenixDeviceManager commands |
| `CH Pools` | — | Pool Subsystem commands. |
| `CH Power` | — | Power Subsystem commands. |
| `CH Programming` | — | List programming-related commands |
| `CH Registry` | — | Lists registry commands |
| `CH RPC` | — | Lists RPC commands |
| `CH Schedule` | — | Commands for the system scheduler |
| `CH SecuritySystems` | — | Security System Subsystem commands. |
| `CH SelfDiagnostics` | — | Commands for the self-diagnostics reporting / monitoring system |
| `CH WebSocketEventServer` | — | Commands for the WebSocket event server |

---

## 3. Live `CH API` Nodes (Exactly 9) & Phantom `CH API` Warning

Live `CH API -help` on CP4-R OS `4.012.0194` exposes **EXACTLY 9 sub-nodes**:

| Live `CH API` Node | Verified Subcommands (`-help`) |
|---|---|
| `CH API Devices` | `List` (filters: `-IncludeProperties`, `-ExcludeProperties`, `-IncludeCommands`, `-ExcludeCommands`, `-UxCategories`, `-Locations`, `-Names`, `-CDID`, `-ParentDeviceIds`, `-ManagedDeviceIds`, `-Manufacturers`, `-Models`, `-SerialNumbers`, `-Controllable`, `-Options`), `Get <Id> -[Options]`, `Command <Id> <json>`, `DumpRestManagedDeviceIdManager`, `RaiseConfigurationChangedEvent`, `RaiseStateChangedEvent` |
| `CH API Groups` | `List`, `Get <Id>`, `Add <json>`, `Command <Id> <json>`, `Delete <Id>` |
| `CH API House` | House-wide REST API contributor (no subcommands listed in `4.012.0194`) |
| `CH API Locations` | `List`, `Get <Id>`, `Add <json>`, `Update <Id> <json>`, `Command <Id> <json>`, `Delete <Id>` |
| `CH API Media` | `List`, `Command <Id> <json>` |
| `CH API MeetingSpaces` | Manage the Meeting Space Subsystem (present on live CP4-R `4.012.0194`) |
| `CH API Programming` | `List`, `Command <json>` |
| `CH API QuickActions` | `List -[RoomId]`, `Get <Id>`, `Add <json>`, `Update <Id> <json>`, `Command <json>`, `Delete <Id>` |
| `CH API Scenes` | `List`, `Get <Id>`, `Add <json>`, `Command <Id> <json>`, `Delete <Id>` |

### Warning: 11 Phantom `CH API` Commands That Do NOT Exist in C-Wolf (Replaced in `@infinitybridge/contracts 4.6.1`)

Do **NOT** send the 11 phantom `CH API` paths below (frequently hallucinated or found in outdated command lists, confirmed absent from both live CP4-R OS `4.012.0194` and decompiled `Crestron.Tools.Runtime.RestApi.dll`).

> **Canonical Catalog Update (`@infinitybridge/contracts 4.6.1`):** All 11 phantom entries were replaced with live-verified C-Wolf commands (23/23 live-verified on physical CP4-R OS `4.012.0194` — 18 `safe` read-only commands executed live + 4 `caution` commands verified via `-help`), and `@infinitybridge/contracts/console-commands` exports `CRESTRON_HOME_PROGRAM_CMD_PREREQUISITE = 'ENABLEPROGRAMCMD'` across all 22 Crestron Home entries.

| Non-Existent `CH API` Command | Verified Status | `@infinitybridge/contracts 4.6.1` Replacement (V1 / V2 Risk) | Additional C-Wolf / OS Equivalents |
|---|---|---|---|
| `CH API Backup Create` | ❌ **NOT FOUND IN C-WOLF** | `CH Diagnostics Upload CONFIG` (`medium` / `caution`) | `CH Import DumpConfig <filename>` |
| `CH API Cloud Status` | ❌ **NOT FOUND IN C-WOLF** | `CH CloudRelay Relay Status` (`safe` / `safe`) | `CloudRelayReport` |
| `CH API Driver Refresh` | ❌ **NOT FOUND IN C-WOLF** | `CH Drivers HostManager Drivers` (`safe` / `safe`) | `CH Devices Scan` / `CH Devices Reload <DeviceId>` |
| `CH API Integrations List` | ❌ **NOT FOUND IN C-WOLF** | `CH Drivers HostedDriverProxy List` (`safe` / `safe`) | `CH API Devices List` / `CCDInfo` |
| `CH API Logs Export` | ❌ **NOT FOUND IN C-WOLF** | `CH Diagnostics Upload LOGS` (`low` / `caution`) | `CH ErrorLog List` |
| `CH API Network Discovery` | ❌ **NOT FOUND IN C-WOLF** | `CH Diagnostics Trace LIST` (`safe` / `safe`) | `DiscoverDevices` / `AutoDiscoverDevices` / `ManuallyDiscoverDevices` / `CH Devices Discover Run` |
| `CH API Pairing Status` | ❌ **NOT FOUND IN C-WOLF** | `CH Gateway Cresnet ListAllGateways` (`safe` / `safe`) | `CH Gateway Cresnet ListKnownDevices` / `CH Gateway Wireless ListKnownDevices` |
| `CH API Sequences List` | ❌ **NOT FOUND IN C-WOLF** | `CH Schedule List` (`safe` / `safe`) | `CH Programming Logic ...` / `CH RPC Scheduler ...` |
| `CH API Subsystems List` | ❌ **NOT FOUND IN C-WOLF** | `CH Registry List` (`safe` / `safe`) | `CH -?` / `CH -help` |
| `CH API System Status` | ❌ **NOT FOUND IN C-WOLF** | `CH Diagnostics threads` (`safe` / `safe`) | `GetSystemInfo` / `CH ControlSystem RestInfo` / `CH Diagnostics HealthReport` |
| `CH API UserProfiles List` | ❌ **NOT FOUND IN C-WOLF** | `CH ErrorLog List` (`safe` / `safe`) | `LISTUSERS` (OS) / `CH RPC House ...` |

---

## 4. Complete C-Wolf `CH` Subsystem Command Tree (652 Decompiled Commands)

> Executed from the Crestron Home console prompt (`MC4-R>`, `CP4-R>`, `DIN-AP4-R>`) after `ENABLEPROGRAMCMD`.
> Supports `-?` / `-help` on any node and unambiguous prefix abbreviations (e.g., `CH A` -> `CH API`).

### `CH <Subsystem>` (5)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH <Subsystem> Events` |  | **RO** | No | Lists all available events | `Crestron.UnifiedPlatform.Shared / EventManager` |
| `CH <Subsystem> Subscribe` | `<subscriberId>` `<eventName>` | **Safe-Write** | No | Subscribe to an event | `Crestron.UnifiedPlatform.Shared / EventManager` |
| `CH <Subsystem> Subscribers` |  | **RO** | No | Lists subscribers with at least 1 event being listened to | `Crestron.UnifiedPlatform.Shared / EventManager` |
| `CH <Subsystem> Subscriptions` | `<subscriberId>` | **RO** | No | Lists events a specific subscriber is listening for | `Crestron.UnifiedPlatform.Shared / EventManager` |
| `CH <Subsystem> Unsubscribe` | `<subscriberId>` `<eventName>` | **Safe-Write** | No | Unsubscribe from an event | `Crestron.UnifiedPlatform.Shared / EventManager` |

### `CH API Devices` (3)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH API Devices Command` |  | **Safe-Write** | No | Executes JSON REST command on a device (<Id> <json>; supports Audio*, Light*, Shade*, etc.) | `Crestron.Tools.Runtime.RestApi / DevicesRestApiCommandContributor` |
| `CH API Devices Get` |  | **RO** | No | Gets device details by ID | `Crestron.Tools.Runtime.RestApi / DevicesRestApiCommandContributor` |
| `CH API Devices List` |  | **RO** | No | Lists devices via RestApi command contributor | `Crestron.Tools.Runtime.RestApi / DevicesRestApiCommandContributor` |

### `CH API Groups` (5)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH API Groups Add` |  | **Safe-Write** | No | Creates a new group | `Crestron.Tools.Runtime.RestApi / GroupsRestApiCommandContributor` |
| `CH API Groups Command` |  | **Safe-Write** | No | Executes group REST command (cp.group:addMember, removeMember, setGroupName) | `Crestron.Tools.Runtime.RestApi / GroupsRestApiCommandContributor` |
| `CH API Groups Delete` |  | **Destructive/Dangerous** | No | Deletes a group | `Crestron.Tools.Runtime.RestApi / GroupsRestApiCommandContributor` |
| `CH API Groups Get` |  | **RO** | No | Gets group details by ID | `Crestron.Tools.Runtime.RestApi / GroupsRestApiCommandContributor` |
| `CH API Groups List` |  | **RO** | No | Lists device/room groups | `Crestron.Tools.Runtime.RestApi / GroupsRestApiCommandContributor` |

### `CH API House` (1)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH API House` |  | **RO** | No | House-wide REST API contributor | `Crestron.Tools.Runtime.RestApi / HouseRestApiCommandContributor` |

### `CH API Locations` (6)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH API Locations Add` |  | **Safe-Write** | No | Creates a new location/room | `Crestron.Tools.Runtime.RestApi / LocationsRestApiCommandContributor` |
| `CH API Locations Command` |  | **Safe-Write** | No | Executes location REST command | `Crestron.Tools.Runtime.RestApi / LocationsRestApiCommandContributor` |
| `CH API Locations Delete` |  | **Destructive/Dangerous** | No | Deletes a location/room | `Crestron.Tools.Runtime.RestApi / LocationsRestApiCommandContributor` |
| `CH API Locations Get` |  | **RO** | No | Gets location details by ID | `Crestron.Tools.Runtime.RestApi / LocationsRestApiCommandContributor` |
| `CH API Locations List` |  | **RO** | No | Lists rooms/locations | `Crestron.Tools.Runtime.RestApi / LocationsRestApiCommandContributor` |
| `CH API Locations Update` |  | **Safe-Write** | No | Updates a location/room | `Crestron.Tools.Runtime.RestApi / LocationsRestApiCommandContributor` |

### `CH API Media` (1)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH API Media` |  | **RO** | No | Media subsystem REST API contributor | `Crestron.Tools.Runtime.RestApi / RestApiController` |

### `CH API Programming` (2)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH API Programming Command` |  | **Safe-Write** | No | Executes programming JSON REST command | `Crestron.Tools.Runtime.RestApi / ProgrammingRestApiCommandContributor` |
| `CH API Programming List` |  | **RO** | No | Lists programming items via REST API | `Crestron.Tools.Runtime.RestApi / ProgrammingRestApiCommandContributor` |

### `CH API QuickActions` (6)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH API QuickActions Add` |  | **Safe-Write** | No | Adds a QuickAction | `Crestron.Tools.Runtime.RestApi / QuickActionsRestApiCommandContributor` |
| `CH API QuickActions Command` |  | **Safe-Write** | No | Executes QuickAction REST command | `Crestron.Tools.Runtime.RestApi / QuickActionsRestApiCommandContributor` |
| `CH API QuickActions Delete` |  | **Destructive/Dangerous** | No | Deletes a QuickAction | `Crestron.Tools.Runtime.RestApi / QuickActionsRestApiCommandContributor` |
| `CH API QuickActions Get` |  | **RO** | No | Gets QuickAction details | `Crestron.Tools.Runtime.RestApi / QuickActionsRestApiCommandContributor` |
| `CH API QuickActions List` |  | **RO** | No | Lists QuickActions | `Crestron.Tools.Runtime.RestApi / QuickActionsRestApiCommandContributor` |
| `CH API QuickActions Update` |  | **Safe-Write** | No | Updates a QuickAction | `Crestron.Tools.Runtime.RestApi / QuickActionsRestApiCommandContributor` |

### `CH API Scenes` (5)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH API Scenes Add` |  | **Safe-Write** | No | Creates a scene | `Crestron.Tools.Runtime.RestApi / ScenesRestApiCommandContributor` |
| `CH API Scenes Command` |  | **Safe-Write** | No | Executes scene REST command (cp.scene:recallScene, setName, updateSceneTargets, etc.) | `Crestron.Tools.Runtime.RestApi / ScenesRestApiCommandContributor` |
| `CH API Scenes Delete` |  | **Destructive/Dangerous** | No | Deletes a scene | `Crestron.Tools.Runtime.RestApi / ScenesRestApiCommandContributor` |
| `CH API Scenes Get` |  | **RO** | No | Gets scene details | `Crestron.Tools.Runtime.RestApi / ScenesRestApiCommandContributor` |
| `CH API Scenes List` |  | **RO** | No | Lists scenes | `Crestron.Tools.Runtime.RestApi / ScenesRestApiCommandContributor` |

### `CH BACnet` (6)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH BACnet ClearProperty` | `<DeviceObjectId>` `<PropertyType>` `<PropertyObjectId>` | **Destructive/Dangerous** | No | For a given Device, writes NULL to the present value for the current priority | `Crestron.Tools.Runtime.BACnet / BACnetManager` |
| `CH BACnet Devices` |  | **Safe-Write** | No | List devices | `Crestron.Tools.Runtime.BACnet / BACnetManager` |
| `CH BACnet ListModes` | `<DeviceObjectId>` | **RO** | No | For a given Device, returns the list of available modes | `Crestron.Tools.Runtime.BACnet / BACnetManager` |
| `CH BACnet ListProperties` | `<DeviceObjectId>` | **RO** | No | For a given Device, returns the list of properties associated with that device | `Crestron.Tools.Runtime.BACnet / BACnetManager` |
| `CH BACnet SetProperty` | `<DeviceObjectId>` `<PropertyType>` `<PropertyObjectId>` `<PropertyValue>` | **Safe-Write** | No | For a given Device, sets the specified property to the specified value. Analog types should have a property value of type uint Binary types should be either "tr | `Crestron.Tools.Runtime.BACnet / BACnetManager` |
| `CH BACnet SetRelinquishDefaultValue` | `<DeviceObjectId>` `<PropertyType>` `<PropertyObjectId>` `<PropertyValue>` | **Safe-Write** | No | For a given Device (arg 1), sets the Relinquish Default of the specified property (args 2 & 3) to the specified value (arg 4). Analog types should have a proper | `Crestron.Tools.Runtime.BACnet / BACnetManager` |

### `CH c2nDeviceLibrary` (9)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH c2nDeviceLibrary CloudPath` |  | **RO** | No | Show current cloud path to Cresnet ThirdPartyKeypads configuration files | `seawolf / ThirdPartyCresnetDeviceLibrary` |
| `CH c2nDeviceLibrary ListChips` |  | **RO** | No | List third party cresnet keypads | `seawolf / ThirdPartyCresnetDeviceLibrary` |
| `CH c2nDeviceLibrary LoadConfiguration` |  | **Safe-Write** | No | Load local version of Cresnet ThirdPartyKeypads configuration file. | `seawolf / ThirdPartyCresnetDeviceLibrary` |
| `CH c2nDeviceLibrary LoadConfigurationFromCloud` |  | **Safe-Write** | No | Load cloud version of Cresnet ThirdPartyKeypads configuration file. | `seawolf / ThirdPartyCresnetDeviceLibrary` |
| `CH c2nDeviceLibrary OverrideCloudPath` | `<path>` | **Destructive/Dangerous** | No | Override default cloud path. Use 'qe' to set to default QE directory | `seawolf / ThirdPartyCresnetDeviceLibrary` |
| `CH c2nDeviceLibrary ResetCloudPath` |  | **Destructive/Dangerous** | No | Clear the override of default cloud path. | `seawolf / ThirdPartyCresnetDeviceLibrary` |
| `CH c2nDeviceLibrary SetAnalogJoin` | `<deviceId>` `<joinNumber>` `<ushort>` | **Safe-Write** | No | Set analog join with data | `seawolf / ThirdPartyCresnetDeviceLibrary` |
| `CH c2nDeviceLibrary SetDigitalJoin` | `<deviceId>` `<joinNumber>` `<boolean>` | **Safe-Write** | No | Set digital join with data | `seawolf / ThirdPartyCresnetDeviceLibrary` |
| `CH c2nDeviceLibrary SetSerialJoin` | `<deviceId>` `<joinNumber>` `<string>` | **Safe-Write** | No | Set serial join with data | `seawolf / ThirdPartyCresnetDeviceLibrary` |

### `CH Cameras` (18)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Cameras AddProfile` | `<Id>` `<Name>` `<Internal Uri>` | **Safe-Write** | No | Adds a profile to the selected camera | `Crestron.Tools.Runtime.Subsystems.Cameras / CameraSubsystem` |
| `CH Cameras Camera` | `<Id>` | **Safe-Write** | No | Prints info for the selected camera | `Crestron.Tools.Runtime.Subsystems.Cameras / CameraSubsystem` |
| `CH Cameras DisablePoll` | `<True/False>` | **Safe-Write** | No | Allows disabling of Camera Polling. | `Crestron.Tools.Runtime.Subsystems.Cameras / CameraSubsystem` |
| `CH Cameras ListAllCameras` |  | **RO** | No | Lists all cameras. | `Crestron.Tools.Runtime.Subsystems.Cameras / CameraSubsystem` |
| `CH Cameras RemoveProfile` | `<Id>` `<Name>` | **Destructive/Dangerous** | No | Removes a profile from the selected camera | `Crestron.Tools.Runtime.Subsystems.Cameras / CameraSubsystem` |
| `CH Cameras SendCommand` | `<Id>` `<Command>` `<TriggerType>` | **Safe-Write** | No | Sends a command to the selected camera. | `Crestron.Tools.Runtime.Subsystems.Cameras / CameraSubsystem` |
| `CH Cameras SetExternalHost` | `<Host>` | **Safe-Write** | No | Change the external host used by camera external URIs. | `Crestron.Tools.Runtime.Subsystems.Cameras / CameraSubsystem` |
| `CH Cameras SetExternalProfile` | `<Id>` `<Name>` | **Safe-Write** | No | Sets the default external profile. | `Crestron.Tools.Runtime.Subsystems.Cameras / CameraSubsystem` |
| `CH Cameras SetExternalSnapshotOverride` | `<Id>` `<True/False>` | **Safe-Write** | No | Change the external snapshot override state the selected camera. | `Crestron.Tools.Runtime.Subsystems.Cameras / CameraSubsystem` |
| `CH Cameras SetExternalSnapshotUri` | `<Id>` `<Uri>` | **Safe-Write** | No | Change the external snapshot Uri of the selected camera. | `Crestron.Tools.Runtime.Subsystems.Cameras / CameraSubsystem` |
| `CH Cameras SetInternalProfile` | `<Id>` `<Name>` | **Safe-Write** | No | Sets the default internal profile. | `Crestron.Tools.Runtime.Subsystems.Cameras / CameraSubsystem` |
| `CH Cameras SetInternalUri` | `<Id>` `<Uri>` | **Safe-Write** | No | Change the internal snapshot Uri of the selected camera | `Crestron.Tools.Runtime.Subsystems.Cameras / CameraSubsystem` |
| `CH Cameras SetMirroring` | `<Id>` `-Horizontal` `-Vertical` | **Safe-Write** | No | Sets the horizontal and/or vertical mirroring of the selected camera. | `Crestron.Tools.Runtime.Subsystems.Cameras / CameraSubsystem` |
| `CH Cameras SetProfilePort` | `<Id>` `<Port>` | **Safe-Write** | No | Sets the profile port. | `Crestron.Tools.Runtime.Subsystems.Cameras / CameraSubsystem` |
| `CH Cameras SetRotation` | `<Id>` `<Rotation (0, 90, 180, or 270)>` | **Safe-Write** | No | Sets the clockwise rotation of the selected camera. | `Crestron.Tools.Runtime.Subsystems.Cameras / CameraSubsystem` |
| `CH Cameras SetSnapshotPort` | `<Id>` `<Port>` | **Safe-Write** | No | Change the snapshot port of the selected camera. | `Crestron.Tools.Runtime.Subsystems.Cameras / CameraSubsystem` |
| `CH Cameras SetStreamAuth` | `<Id>` `<Username>` `<Password>` `<Required>` | **Safe-Write** | No | Change the stream username and password of the selected camera. | `Crestron.Tools.Runtime.Subsystems.Cameras / CameraSubsystem` |
| `CH Cameras Settings` |  | **Safe-Write** | No | Prints settings for the camera subsystem. | `Crestron.Tools.Runtime.Subsystems.Cameras / CameraSubsystem` |

### `CH Circadian` (9)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Circadian EndPreview` | `<RoomId>` | **Safe-Write** | No | Ends the Circadian cycle preview for the loads in the specified room ID. | `Crestron.Tools.Runtime.Subsystems.Interactions / CircadianModeManager` |
| `CH Circadian Fix` |  | **Safe-Write** | No | Ensures all lighting loads are included in all Circadian cycles. | `Crestron.Tools.Runtime.Subsystems.Interactions / CircadianModeManager` |
| `CH Circadian GetCycles` |  | **RO** | No | Gets Circadian cycles | `Crestron.Tools.Runtime.Subsystems.Interactions / CircadianModeManager` |
| `CH Circadian RemoveAllQuarantinedCircadianLoadIds` |  | **Destructive/Dangerous** | No | Removes all circadian load ids which were found in the circadian cycle file, but do not exist in the lighting subsystem. | `Crestron.Tools.Runtime.Subsystems.Interactions / CircadianModeManager` |
| `CH Circadian SetCCTPlotInterval` | `<Interval>` | **Safe-Write** | No | Sets the Solar Sync CCT plot interval in seconds (5 - 30, defaults to {5}) - use invalid value to see current value. | `Crestron.Tools.Runtime.Subsystems.Interactions / CircadianModeManager` |
| `CH Circadian ShowQuarantinedCircadianLoadIds` |  | **RO** | No | Returns a list of circadian load ids which were found in the circadian cycle file, but do not exist in the lighting subsystem. | `Crestron.Tools.Runtime.Subsystems.Interactions / CircadianModeManager` |
| `CH Circadian StartPreview` | `<CycleId>` `<RoomId>` `<PreviewTime>` | **Safe-Write** | No | Starts the Circadian cycle preview. Specify the cycle ID, room ID for the loads, and preview time in seconds (30 - 300, defaults to 60). | `Crestron.Tools.Runtime.Subsystems.Interactions / CircadianModeManager` |
| `CH Circadian SubscribeLoads` | `<Circadian/SolarSync>` `<CycleId>` `<LoadIds>` | **Safe-Write** | No | Subscribes loads to a Circadian/SolarSync cycle. Enter lighting load IDs with comma between. | `Crestron.Tools.Runtime.Subsystems.Interactions / CircadianModeManager` |
| `CH Circadian UnsubscribeLoads` | `<LoadIds>` `<FromIntensity>` `<FromColorTemperature>` | **Safe-Write** | No | Unsubscribes loads from all cycles. Enter lighting load IDs with comma between. Intensity/Color Temperature default to false. | `Crestron.Tools.Runtime.Subsystems.Interactions / CircadianModeManager` |

### `CH CloudRelay` (3)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH CloudRelay Relay CertInfo` |  | **Safe-Write** | No | Displays information from the certificate | `Crestron.CloudRelay / CloudRelayManager` |
| `CH CloudRelay Relay CloudRelayEnv` | `<Environment>` | **Safe-Write** | No | Sets the running environment for cloud relay. | `Crestron.CloudRelay / CloudRelayManager` |
| `CH CloudRelay Relay Status` |  | **RO** | No | Displays Relay Status | `Crestron.CloudRelay / CloudRelayManager` |

### `CH Concierge` (12)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Concierge cancel` | `<Operation>` | **Destructive/Dangerous** | No | Cancels an operation in progress | `seawolf / ConciergeCommandContributor` |
| `CH Concierge devicehealthaction` |  | **Safe-Write** | No | Initiates health actions | `Crestron.Seawolf / Concierge.DeviceHealthAction` |
| `CH Concierge integrationreport` |  | **Safe-Write** | No | Provides the ability to generate a integration report of connected devices | `Crestron.Seawolf / Concierge.IntegrationReport` |
| `CH Concierge listblockedusersandips` |  | **RO** | No | Provides listing of blocked IPs and locked users | `Crestron.Seawolf / Concierge.ListBlockedUsersAndIps` |
| `CH Concierge listconnecteddevices` |  | **RO** | No | Provides the ability to update connected devices | `Crestron.Seawolf / Concierge.ListConnectedDevices` |
| `CH Concierge listdeviceshealth` |  | **RO** | No | Provides device health information | `Crestron.Seawolf / Concierge.ListDevicesHealth` |
| `CH Concierge statusconnecteddevices` |  | **RO** | No | Provides the ability to acquire the status of connected devices | `Crestron.Seawolf / Concierge.StatusConnectedDevices` |
| `CH Concierge unblockips` |  | **Destructive/Dangerous** | No | Unblock a list of IP addresses | `Crestron.Seawolf / Concierge.UnblockIps` |
| `CH Concierge unlockusers` |  | **Destructive/Dangerous** | No | Unlock a list of user accounts | `Crestron.Seawolf / Concierge.UnlockUsers` |
| `CH Concierge updateconnecteddevices` |  | **Safe-Write** | No | Provides the ability to update connected devices | `Crestron.Seawolf / Concierge.UpdateConnectedDevices` |
| `CH Concierge updatefirmware` |  | **Destructive/Dangerous** | No | Initiates a firmware update | `Crestron.Seawolf / Concierge.UpdateFirmware` |
| `CH Concierge updatereleaselevel` |  | **Safe-Write** | No | Initiates a release level update | `Crestron.Seawolf / Concierge.UpdateReleaseLevel` |

### `CH Conferencing` (12)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Conferencing BusinessHours BusinessHours` | `<ZoneId>` | **Safe-Write** | No | Display business hours | `Crestron.Tools.Runtime.Subsystems.Conferencing / ConferencingSubsystem` |
| `CH Conferencing BusinessHours EnableBusinessHour` | `<ZoneId>` `<True/False>` | **Safe-Write** | No | Enable business hours power mode | `Crestron.Tools.Runtime.Subsystems.Conferencing / ConferencingSubsystem` |
| `CH Conferencing BusinessHours EnableOccupancyPowerOff` | `<ZoneId>` `<True/False>` | **Safe-Write** | No | Enable OccupancyPowerOff for business hours power mode | `Crestron.Tools.Runtime.Subsystems.Conferencing / ConferencingSubsystem` |
| `CH Conferencing BusinessHours EnableOccupancyPowerOn` | `<ZoneId>` `<True/False>` | **Safe-Write** | No | Enable OccupancyPowerOn for business hours power mode | `Crestron.Tools.Runtime.Subsystems.Conferencing / ConferencingSubsystem` |
| `CH Conferencing BusinessHours ScheduledBusinessHour` | `<ZoneId>` | **Safe-Write** | No | Retrieves the details of the business hours that are currently in effect | `Crestron.Tools.Runtime.Subsystems.Conferencing / ConferencingSubsystem` |
| `CH Conferencing BusinessHours SetDayOfWeekBusinessHours` | `<ZoneId>` `<DayOfWeek>` `<True/False>` `<Start time (hh:mm:ss)>` `<End time (hh:mm:ss)>` | **Safe-Write** | No | Set/update dayOfWeek business hours | `Crestron.Tools.Runtime.Subsystems.Conferencing / ConferencingSubsystem` |
| `CH Conferencing List` | `<{0}\|{1}\|<IDs...>>` `<Zones>` `<All>` | **RO** | No | Lists specified conferencing objects.For specific objects, specify IDs separated by a commas. For example 12,34,567. | `Crestron.Tools.Runtime.Subsystems.Conferencing / ConferencingSubsystem` |
| `CH Conferencing OccupancyAutoPowerMode` | `<ZoneId/LocationId>` `<True/False>` | **Safe-Write** | No | Auto Power On/Off Media Based on Occupancy | `Crestron.Tools.Runtime.Subsystems.Conferencing / ConferencingSubsystem` |
| `CH Conferencing Zones DisableZone` | `<Zone or Location ID>` | **Safe-Write** | No | Disables the specified zone or location as a Conferencing Zone | `Crestron.Tools.Runtime.Subsystems.Conferencing / ConferencingSubsystem` |
| `CH Conferencing Zones EnableSourcePriority` | `<Location ID>` `<Source ID>` `<Destination ID>` `<Priority>` | **Safe-Write** | No | Sets a routing priority for a source within a specific media zone. | `Crestron.Tools.Runtime.Subsystems.Conferencing / ConferencingSubsystem` |
| `CH Conferencing Zones EnableZone` | `<Location ID>` | **Safe-Write** | No | Enables the specified location as a Conferencing Zone | `Crestron.Tools.Runtime.Subsystems.Conferencing / ConferencingSubsystem` |
| `CH Conferencing Zones ListAvailableSource` | `<Zone or Location ID>` | **RO** | No | Lists available sources for sync detection support. | `Crestron.Tools.Runtime.Subsystems.Conferencing / ConferencingSubsystem` |

### `CH ControlSystem` (7)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH ControlSystem PortInfo` |  | **RO** | No | Show IO port information. | `seawolf / ControlSystem` |
| `CH ControlSystem RestCheckCommand` | `<device id>` `<command>` | **RO** | No | Check if a specified command is available for a device. | `seawolf / ControlSystem` |
| `CH ControlSystem RestInfo` |  | **RO** | No | Show REST API cache information. | `seawolf / ControlSystem` |
| `CH ControlSystem RestMetadata` | `<model>` | **RO** | No | Show REST API metadata information. | `seawolf / ControlSystem` |
| `CH ControlSystem SetKeepProgramRunning` | `<{true}\|{false}>` | **Safe-Write** | No | Sets a flag to keep the Program running in situations where the program attempts to stop itself (like after an Upgrade when running as a Developer). When using  | `seawolf / ControlSystem` |
| `CH ControlSystem SetWaitForExitOrThreadshot` | `-Timeout` | **Safe-Write** | No | Sets a flag to wait for the process to exit and take a thread-shot if it doesn't (waits {10000} ms by default) | `seawolf / ControlSystem` |
| `CH ControlSystem Shutdown` | `-KeepProgramRunning` | **Destructive/Dangerous** | No | Shuts down the System and optionally keeps the Program running. | `seawolf / ControlSystem` |

### `CH Devices` (3)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Devices ColdSwap Add` | `<DeviceId>` `<DriverId>` `<DriverVersion>` | **Destructive/Dangerous** | No | Adds to the list of devices to have their drivers swapped after a reboot. | `devices / DeviceSubsystem` |
| `CH Devices ColdSwap Revert` | `<DeviceId>` | **Destructive/Dangerous** | No | After a failed cold-swap, this will setup the restoration of the previous driver after a reboot. | `devices / DeviceSubsystem` |
| `CH Devices SetOffline` | `<DeviceId>` `<true\|false>` | **Safe-Write** | No | Specifying 'true' forces a device offline until the driver updates its status again; 'false' will revert to using the driver's online status. | `devices / DeviceSubsystem` |

### `CH Diagnostics loadavg.all` (1)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Diagnostics loadavg.all` |  | **RO** | No | Get all load average information (using Linux /proc datasource) | `Crestron.Tools.Runtime.Core.SimplSharp / DiagnosticsManager` |

### `CH Diagnostics meminfo.memfree` (1)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Diagnostics meminfo.memfree` |  | **RO** | No | Get the current memory free (using Linux /proc datasource) | `Crestron.Tools.Runtime.Core.SimplSharp / DiagnosticsManager` |

### `CH Diagnostics meminfo.memtotal` (1)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Diagnostics meminfo.memtotal` |  | **RO** | No | Get the current memory total (using Linux /proc datasource) | `Crestron.Tools.Runtime.Core.SimplSharp / DiagnosticsManager` |

### `CH Diagnostics proc.stat.numthreads` (1)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Diagnostics proc.stat.numthreads` |  | **RO** | No | Get process number of threads (using Linux /proc datasource) | `Crestron.Tools.Runtime.Core.SimplSharp / DiagnosticsManager` |

### `CH Diagnostics proc.stat.utime` (1)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Diagnostics proc.stat.utime` |  | **RO** | No | Get process utime (using Linux /proc datasource) | `Crestron.Tools.Runtime.Core.SimplSharp / DiagnosticsManager` |

### `CH Diagnostics proc.statm.resident` (1)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Diagnostics proc.statm.resident` |  | **RO** | No | Get process resident (using Linux /proc datasource) | `Crestron.Tools.Runtime.Core.SimplSharp / DiagnosticsManager` |

### `CH Diagnostics Reporting` (7)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Diagnostics Reporting Disable` |  | **Safe-Write** | No | Disables the health monitor so that it does not auto-start when the system restarts | `seawolf / SelfDiagnosticReporting` |
| `CH Diagnostics Reporting Enable` |  | **Safe-Write** | No | Enables the health monitor so that it does not auto-start when the system restarts | `seawolf / SelfDiagnosticReporting` |
| `CH Diagnostics Reporting Load` |  | **Safe-Write** | No | Loads configuration settings from disk | `seawolf / SelfDiagnosticReporting` |
| `CH Diagnostics Reporting Save` |  | **Safe-Write** | No | Saves the current configuration settings | `seawolf / SelfDiagnosticReporting` |
| `CH Diagnostics Reporting Start` |  | **Safe-Write** | No | Starts the health monitor | `seawolf / SelfDiagnosticReporting` |
| `CH Diagnostics Reporting Status` |  | **RO** | No | Lists the status of triggers | `seawolf / SelfDiagnosticReporting` |
| `CH Diagnostics Reporting Stop` |  | **Safe-Write** | No | Stops the health monitor | `seawolf / SelfDiagnosticReporting` |

### `CH Diagnostics stat.systemcpu` (1)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Diagnostics stat.systemcpu` |  | **RO** | No | Get system cpu usage (using Linux /proc datasource) | `Crestron.Tools.Runtime.Core.SimplSharp / DiagnosticsManager` |

### `CH Diagnostics stat.usercpu` (1)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Diagnostics stat.usercpu` |  | **RO** | No | Get user cpu usage (using Linux /proc datasource) | `Crestron.Tools.Runtime.Core.SimplSharp / DiagnosticsManager` |

### `CH Diagnostics threads` (1)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Diagnostics threads` | `-full` | **RO** | No | Returns a CPU time report for all threads currently found in the process | `Crestron.Tools.Runtime.Core.SimplSharp / DiagnosticsManager` |

### `CH Diagnostics Trace` (4)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Diagnostics Trace LIST` |  | **RO** | No | Lists all devices. | `seawolf / PacketTrace` |
| `CH Diagnostics Trace NET` | `<network type>` `-A` `-E` `-C` `-S` `-N` | **Safe-Write** | No | Trace based on network type (E)thernet, (C)resnet, (S)lots, (A)ll, or (N)one | `seawolf / PacketTrace` |
| `CH Diagnostics Trace OFF` | `<device key>` | **Safe-Write** | No | Turn tracing off for a specific deivce.  Use ALL to turn trace mode off for all devices. | `seawolf / PacketTrace` |
| `CH Diagnostics Trace ON` | `<device key>` | **Safe-Write** | No | Turn tracing on for a specific device.  Use ALL to turn trace mode on for all devices. | `seawolf / PacketTrace` |

### `CH Diagnostics Upload` (8)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Diagnostics Upload ALL` |  | **Safe-Write** | No | Uploads all options to the Cloud. | `seawolf / DiagnosticUpload` |
| `CH Diagnostics Upload CONFIG` |  | **Safe-Write** | No | Uploads all user config files to the Cloud. | `seawolf / DiagnosticUpload` |
| `CH Diagnostics Upload HEAPSHOT` |  | **RO** | Yes | Uploads heap-shot results to the Cloud. | `seawolf / DiagnosticUpload` |
| `CH Diagnostics Upload LOGS` |  | **Safe-Write** | No | Uploads all logs (activity, commissioning, and plogs) to the Cloud. | `seawolf / DiagnosticUpload` |
| `CH Diagnostics Upload PERIPHERAL` |  | **Safe-Write** | Yes | Uploads peripheral logs to the Cloud. | `seawolf / DiagnosticUpload` |
| `CH Diagnostics Upload SELF` |  | **Safe-Write** | No | Uploads self-test set of console commands to the Cloud. | `seawolf / DiagnosticUpload` |
| `CH Diagnostics Upload STATUS` |  | **RO** | Yes | Displays current upload status of previous requests. | `seawolf / DiagnosticUpload` |
| `CH Diagnostics Upload THREADSHOT` |  | **RO** | Yes | Uploads thread-shot results to the Cloud. | `seawolf / DiagnosticUpload` |

### `CH DM-NVX-38x` (2)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH DM-NVX-38x ClearLayout` | `<deviceId>` | **Destructive/Dangerous** | No | Turns off video windowing for this device/connector | `seawolf / DmNvx38xDevice` |
| `CH DM-NVX-38x SelectLayout` | `<deviceId>` `<windowLayoutId>` | **Safe-Write** | No | Selects the specified video window layout id for this device/connector | `seawolf / DmNvx38xDevice` |

### `CH Drivers AM3X00` (1)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Drivers AM3X00 SetCresNext SetCresNextObject` | `<CresNextObject>` `<Value>` | **Safe-Write** | No | Connect to CresNext | `Crestron.Tools.Runtime.Drivers.SimplSharp / Am3X00Driver` |

### `CH Drivers CresNext` (6)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Drivers CresNext ConnectCresNext` | `<Address>` `<Username>` `<Password>` | **Safe-Write** | No | Connect to CresNext | `runtime_current_0827 / CresNextWebSocketClientCapabilityDecorator` |
| `CH Drivers CresNext DumpCresNext` |  | **RO** | No | Prints out the full CresNext data from the device | `runtime_current_0827 / CresNextWebSocketClientCapabilityDecorator` |
| `CH Drivers CresNext GetObject` | `<IP Address or Hostname>` `<Path  x\\y\\z>` | **RO** | No | Retrieves the CresNext object from the specified path | `runtime_current_0827 / CresNextClient` |
| `CH Drivers CresNext ListObjects` | `<IP Address or Hostname>` | **RO** | No | Lists the objects supported by these commands. | `runtime_current_0827 / CresNextClient` |
| `CH Drivers CresNext Login` | `<IP Address or Hostname>` `<Username>` `<Password>` `<IsValidateDevCert>` | **Safe-Write** | No | Logs into the specified device. | `runtime_current_0827 / CresNextClient` |
| `CH Drivers CresNext SendCresNext` |  | **Safe-Write** | No | Sends CresNext data to the device | `runtime_current_0827 / CresNextWebSocketClientCapabilityDecorator` |

### `CH Drivers HostedDriverProxy` (4)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Drivers HostedDriverProxy Controller Command` | `<DriverId>` `<Command Name>` `<Command Args>` | **Safe-Write** | No | Sends a command to the specified driver instance.Command arguments can be KEY=Value or a JSON dictionary, where KEY is the parameter name. | `ext_current_0827 / UnifiedPlatformDeviceDriver` |
| `CH Drivers HostedDriverProxy Controller Definition` | `<DriverId>` | **RO** | No | Outputs the device definition from the specified driver instance. | `ext_current_0827 / UnifiedPlatformDeviceDriver` |
| `CH Drivers HostedDriverProxy Controller PropertyValues` | `<DriverId>` | **RO** | No | Outputs the values of the properties in the device definition from the specified driver instance. | `ext_current_0827 / UnifiedPlatformDeviceDriver` |
| `CH Drivers HostedDriverProxy List` |  | **RO** | No | Lists all hosted driver proxy instances | `ext_current_0827 / UnifiedPlatformDeviceDriver` |

### `CH Drivers InterProcessor` (21)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Drivers InterProcessor Clear` |  | **Destructive/Dangerous** | No | Disconnect all  driver instances | `Crestron.Tools.Runtime.Drivers.InterProcessor / InterProcessorDriver` |
| `CH Drivers InterProcessor Connect` | `<IP>` `<Port number>` `<Password for clientdevice>` | **Safe-Write** | No | Connect to another processor | `Crestron.Tools.Runtime.Drivers.InterProcessor / InterProcessorDriver` |
| `CH Drivers InterProcessor GetAllScenes` | `<Device Id>` | **RO** | No | Get scene data from remote processor. | `Crestron.Tools.Runtime.Drivers.InterProcessor / InterProcessorDriver` |
| `CH Drivers InterProcessor GetFanLoads` | `<Device Id>` | **RO** | No | Get fan list from another processor | `Crestron.Tools.Runtime.Drivers.InterProcessor / InterProcessorDriver` |
| `CH Drivers InterProcessor GetFanLoadSpeeds` | `<Device Id>` | **RO** | No | Get list of available speeds for fans from another processor | `Crestron.Tools.Runtime.Drivers.InterProcessor / InterProcessorDriver` |
| `CH Drivers InterProcessor GetFanLoadStates` | `<Device Id>` | **RO** | No | Get fan states from another processor, and request the state change event | `Crestron.Tools.Runtime.Drivers.InterProcessor / InterProcessorDriver` |
| `CH Drivers InterProcessor GetLightLoads` | `<Device Id>` | **RO** | No | Get light list from another processor | `Crestron.Tools.Runtime.Drivers.InterProcessor / InterProcessorDriver` |
| `CH Drivers InterProcessor GetLightLoadStates` | `<Device Id>` | **RO** | No | Get light states from another processor, and request the state change event | `Crestron.Tools.Runtime.Drivers.InterProcessor / InterProcessorDriver` |
| `CH Drivers InterProcessor GetRoom` | `<Device Id>` `<roomId>` | **RO** | No | Get room data from room id. | `Crestron.Tools.Runtime.Drivers.InterProcessor / InterProcessorDriver` |
| `CH Drivers InterProcessor GetRoomList` | `<Device Id>` | **RO** | No | Get room list from another processor | `Crestron.Tools.Runtime.Drivers.InterProcessor / InterProcessorDriver` |
| `CH Drivers InterProcessor GetShadeGroups` | `<Device Id>` | **RO** | No | Get Shade Groups from another processr | `Crestron.Tools.Runtime.Drivers.InterProcessor / InterProcessorDriver` |
| `CH Drivers InterProcessor GetShades` | `<Device Id>` | **RO** | No | Get shade list from another processor | `Crestron.Tools.Runtime.Drivers.InterProcessor / InterProcessorDriver` |
| `CH Drivers InterProcessor GetShadeStates` | `<Device Id>` | **RO** | No | Get shade states from another processor, and request the state change event | `Crestron.Tools.Runtime.Drivers.InterProcessor / InterProcessorDriver` |
| `CH Drivers InterProcessor List` |  | **RO** | No | Lists all  driver instances | `Crestron.Tools.Runtime.Drivers.InterProcessor / InterProcessorDriver` |
| `CH Drivers InterProcessor ReadyStatus` | `<Device Id>` | **RO** | No | List the ready status | `Crestron.Tools.Runtime.Drivers.InterProcessor / InterProcessorDriver` |
| `CH Drivers InterProcessor RecallScene` | `<Device Id>` | **Safe-Write** | No | Recall scene in the remote processor. | `Crestron.Tools.Runtime.Drivers.InterProcessor / InterProcessorDriver` |
| `CH Drivers InterProcessor SetDimmerFastOnOff` | `<Device Id>` | **Safe-Write** | No | Set Dimmer fast on/off in another processor | `Crestron.Tools.Runtime.Drivers.InterProcessor / InterProcessorDriver` |
| `CH Drivers InterProcessor SetDimmerOnOff` | `<Device Id>` | **Safe-Write** | No | Set Dimmer level to On/Off in another processor | `Crestron.Tools.Runtime.Drivers.InterProcessor / InterProcessorDriver` |
| `CH Drivers InterProcessor SetFanOnOff` | `<Device Id>` | **Safe-Write** | No | Set fan state change in another processor | `Crestron.Tools.Runtime.Drivers.InterProcessor / InterProcessorDriver` |
| `CH Drivers InterProcessor SetFanSpeed` | `<Device Id>` `<speedId>` | **Safe-Write** | No | Set fan state change in another processor | `Crestron.Tools.Runtime.Drivers.InterProcessor / InterProcessorDriver` |
| `CH Drivers InterProcessor SetLightOnOff` | `<Device Id>` | **Safe-Write** | No | Set light state change in another processor | `Crestron.Tools.Runtime.Drivers.InterProcessor / InterProcessorDriver` |

### `CH Drivers NAX` (20)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Drivers NAX Chimes List` | `<IP ID>` | **RO** | No | List the chimes. | `Crestron.Tools.Runtime.Drivers.SimplSharp / DmNaxDriverBase` |
| `CH Drivers NAX Chimes Play` | `<IP ID>` `<Chime number>` `<Output Numbers>` | **Safe-Write** | No | Plays the chime on the specified outputs. | `Crestron.Tools.Runtime.Drivers.SimplSharp / DmNaxDriverBase` |
| `CH Drivers NAX GetMulticast` |  | **RO** | No | Gets multicast values for each transmitter. | `Crestron.Tools.Runtime.Drivers.SimplSharp / DmNaxDriverBase` |
| `CH Drivers NAX GetStreamingConnectors` |  | **RO** | No | Lists information for streaming connections | `Crestron.Tools.Runtime.Drivers.SimplSharp / DmNaxDriverBase` |
| `CH Drivers NAX List` |  | **RO** | No | Lists all  driver instances | `Crestron.Tools.Runtime.Drivers.SimplSharp / DmNaxDriverBase` |
| `CH Drivers NAX ListPresets` | `<IP ID>` | **Destructive/Dangerous** | No | Prints presets stored on device. | `Crestron.Tools.Runtime.Drivers.SimplSharp / DmNaxDriverBase` |
| `CH Drivers NAX Player FastForward` | `<IP ID>` `<Player Number>` | **Safe-Write** | No | Fast-Forwards the current media on the specified player. | `Crestron.Tools.Runtime.Drivers.SimplSharp / DmNaxDriverBase` |
| `CH Drivers NAX Player LoadStream` | `<IP ID>` `<Player Number>` `<Stream URL>` | **Safe-Write** | No | Loads a stream on the specified player. | `Crestron.Tools.Runtime.Drivers.SimplSharp / DmNaxDriverBase` |
| `CH Drivers NAX Player NextTrack` | `<IP ID>` `<Player Number>` | **Safe-Write** | No | Goes to the next track on the specified player. | `Crestron.Tools.Runtime.Drivers.SimplSharp / DmNaxDriverBase` |
| `CH Drivers NAX Player Pause` | `<IP ID>` `<Player Number>` | **Safe-Write** | No | Pauses the specified player. | `Crestron.Tools.Runtime.Drivers.SimplSharp / DmNaxDriverBase` |
| `CH Drivers NAX Player Play` | `<IP ID>` `<Player Number>` | **Safe-Write** | No | Plays the specified player. | `Crestron.Tools.Runtime.Drivers.SimplSharp / DmNaxDriverBase` |
| `CH Drivers NAX Player PlayStream` | `<IP ID>` `<Player Number>` `<Stream URL>` `-StartingPosition` `-DelayBeforeSeek` `-DelayBeforePlay` | **Safe-Write** | No | Plays a stream on the specified player.StartingPositionPosition (in seconds) from where to start playing.DelayBeforeSeekDelay (in milliseconds) before calling S | `Crestron.Tools.Runtime.Drivers.SimplSharp / DmNaxDriverBase` |
| `CH Drivers NAX Player PreviousTrack` | `<IP ID>` `<Player Number>` | **Safe-Write** | No | Goes to the previous track on the specified player. | `Crestron.Tools.Runtime.Drivers.SimplSharp / DmNaxDriverBase` |
| `CH Drivers NAX Player Rewind` | `<IP ID>` `<Player Number>` | **Safe-Write** | No | Rewinds the current media on the specified player. | `Crestron.Tools.Runtime.Drivers.SimplSharp / DmNaxDriverBase` |
| `CH Drivers NAX Player Seek` | `<IP ID>` `<Player Number>` `<Position>` | **RO** | No | Seeks to a position (in seconds) on the specified player. | `Crestron.Tools.Runtime.Drivers.SimplSharp / DmNaxDriverBase` |
| `CH Drivers NAX Player SelectProfile` | `<IP ID>` `<Player Number>` `<Profile ID>` | **Safe-Write** | No | Sets the Profile ID on the specified player. | `Crestron.Tools.Runtime.Drivers.SimplSharp / DmNaxDriverBase` |
| `CH Drivers NAX Player SelectProvider` | `<IP ID>` `<Player Number>` `<Provider ID>` | **Safe-Write** | No | Sets the Provider ID on the specified player. | `Crestron.Tools.Runtime.Drivers.SimplSharp / DmNaxDriverBase` |
| `CH Drivers NAX Player Stop` | `<IP ID>` `<Player Number>` | **Safe-Write** | No | Stops the specified player. | `Crestron.Tools.Runtime.Drivers.SimplSharp / DmNaxDriverBase` |
| `CH Drivers NAX PrintErrors` |  | **RO** | No | Reports all current device errors. | `Crestron.Tools.Runtime.Drivers.SimplSharp / DmNaxDriverBase` |
| `CH Drivers NAX Versiports` |  | **RO** | No | Prints versiport information. | `Crestron.Tools.Runtime.Drivers.SimplSharp / DmNaxDriverBase` |

### `CH Drivers OAuth` (20)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Drivers OAuth Create` | `<VendorName>` `<ServiceName>` `<Supports Access Token?>` `-RegistrationId` `-BypassStateMachine` | **Safe-Write** | No | Creates an OAuth Registrar for the specified service (if necessary) and begins registration (by default).If already registered, by default, this will verify the | `Crestron.Tools.Runtime.Drivers.Shared / CrestronDriverOAuthRegistrar` |
| `CH Drivers OAuth Delete` | `<VendorName>` `<ServiceName>` `-KeepRegistrationId` | **Destructive/Dangerous** | No | Deletes the OAuth Registrar previous created via the 'Create' command.VendorNameOAuth vendor name as defined by our Cloud.ServiceNameOAuth service name as defin | `Crestron.Tools.Runtime.Drivers.Shared / CrestronDriverOAuthRegistrar` |
| `CH Drivers OAuth FindVendorService` | `<VendorName>` `<ServiceName>` `-BypassStateMachine` | **RO** | No | Finds the OAuth service needed by the Registrar.VendorNameOAuth vendor name as defined by our Cloud.ServiceNameOAuth service name as defined by our Cloud.Bypass | `Crestron.Tools.Runtime.Drivers.Shared / CrestronDriverOAuthRegistrar` |
| `CH Drivers OAuth GetAccessToken` | `<VendorName>` `<ServiceName>` `-BypassStateMachine` `-Refresh` `-DoNotUpdate` | **RO** | No | Retrieves/refreshes the access token for this hardware from the OAuth service.VendorNameOAuth vendor name as defined by our Cloud.ServiceNameOAuth service name  | `Crestron.Tools.Runtime.Drivers.Shared / CrestronDriverOAuthRegistrar` |
| `CH Drivers OAuth GetRegistrationState` | `<VendorName>` `<ServiceName>` `-BypassStateMachine` | **RO** | No | Retrieves the registration state of this hardware for use with the OAuth service.VendorNameOAuth vendor name as defined by our Cloud.ServiceNameOAuth service na | `Crestron.Tools.Runtime.Drivers.Shared / CrestronDriverOAuthRegistrar` |
| `CH Drivers OAuth GetSite` | `<VendorName>` `<ServiceName>` | **RO** | No | Gets the OAuth site being used for registration.VendorNameOAuth vendor name as defined by our Cloud.ServiceNameOAuth service name as defined by our Cloud. | `Crestron.Tools.Runtime.Drivers.Shared / CrestronDriverOAuthRegistrar` |
| `CH Drivers OAuth GetState` | `<VendorName>` `<ServiceName>` | **RO** | No | Retrieves the state of the Registrar.VendorNameOAuth vendor name as defined by our Cloud.ServiceNameOAuth service name as defined by our Cloud. | `Crestron.Tools.Runtime.Drivers.Shared / CrestronDriverOAuthRegistrar` |
| `CH Drivers OAuth Register` | `<VendorName>` `<ServiceName>` `-Force` `-BypassStateMachine` | **Safe-Write** | No | VendorNameOAuth vendor name as defined by our Cloud.ServiceNameOAuth service name as defined by our Cloud.ForceForces registration, even when already in the reg | `Crestron.Tools.Runtime.Drivers.Shared / CrestronDriverOAuthRegistrar` |
| `CH Drivers OAuth RescheduleRefreshAccessToken` | `<VendorName>` `<ServiceName>` `<Timeout>` | **Safe-Write** | No | Reschedules the refreshing of the access token.TimeoutTimeout (in ms) | `Crestron.Tools.Runtime.Drivers.Shared / CrestronDriverOAuthRegistrar` |
| `CH Drivers OAuth Resume` | `<VendorName>` `<ServiceName>` | **Safe-Write** | No | Resumes activity, continuing from the state of the last completed operation.VendorNameOAuth vendor name as defined by our Cloud.ServiceNameOAuth service name as | `Crestron.Tools.Runtime.Drivers.Shared / CrestronDriverOAuthRegistrar` |
| `CH Drivers OAuth SetAccessToken` | `<Access Token>` | **Safe-Write** | No | Sets the access token property. This always bypasses the Registrar's state machine and is only for testing various access tokens directly. Use the value "" to s | `Crestron.Tools.Runtime.Drivers.Shared / CrestronDriverOAuthRegistrar` |
| `CH Drivers OAuth SetAccessTokenExpiration` | `<VendorName>` `<ServiceName>` `<Due Time>` | **Safe-Write** | No | Sets the expiration time the access token, resulting in a reschedule of when the access token is refresh.VendorNameOAuth vendor name as defined by our Cloud.Ser | `Crestron.Tools.Runtime.Drivers.Shared / CrestronDriverOAuthRegistrar` |
| `CH Drivers OAuth SetAccessTokenNextRefresh` | `<VendorName>` `<ServiceName>` `<Due Time>` | **Safe-Write** | No | Sets the next refresh time of the access token, resulting in a reschedule of when the refreshed access token is retrieved from the OAuth service.VendorNameOAuth | `Crestron.Tools.Runtime.Drivers.Shared / CrestronDriverOAuthRegistrar` |
| `CH Drivers OAuth SetRequestMaxTimeout` | `<VendorName>` `<ServiceName>` `<Timeout>` `-Persist` | **Safe-Write** | No | VendorNameOAuth vendor name as defined by our Cloud.ServiceNameOAuth service name as defined by our Cloud.TimeoutTimeout (in ms)PersistRemembers the specified v | `Crestron.Tools.Runtime.Drivers.Shared / CrestronDriverOAuthRegistrar` |
| `CH Drivers OAuth SetRequestTimeout` | `<VendorName>` `<ServiceName>` `<Timeout>` `-Persist` | **Safe-Write** | No | VendorNameOAuth vendor name as defined by our Cloud.ServiceNameOAuth service name as defined by our Cloud.TimeoutTimeout (in ms)PersistRemembers the specified v | `Crestron.Tools.Runtime.Drivers.Shared / CrestronDriverOAuthRegistrar` |
| `CH Drivers OAuth SetSite` | `<VendorName>` `<ServiceName>` `<Prod\|Dev\|QE>` | **Safe-Write** | No | VendorNameOAuth vendor name as defined by our Cloud.ServiceNameOAuth service name as defined by our Cloud. | `Crestron.Tools.Runtime.Drivers.Shared / CrestronDriverOAuthRegistrar` |
| `CH Drivers OAuth SetState` | `<VendorName>` `<ServiceName>` `<\|>` `-BypassStateMachine` | **Safe-Write** | No | Sets the state of the Registrar.VendorNameOAuth vendor name as defined by our Cloud.ServiceNameOAuth service name as defined by our Cloud. | `Crestron.Tools.Runtime.Drivers.Shared / CrestronDriverOAuthRegistrar` |
| `CH Drivers OAuth Stop` | `<VendorName>` `<ServiceName>` | **Safe-Write** | No | Stops all future activity, resting in the state of its last completed operation.VendorNameOAuth vendor name as defined by our Cloud.ServiceNameOAuth service nam | `Crestron.Tools.Runtime.Drivers.Shared / CrestronDriverOAuthRegistrar` |
| `CH Drivers OAuth Unregister` | `<VendorName>` `<ServiceName>` `-Force` `-BypassStateMachine` | **Safe-Write** | No | Unregisters this hardware for use with the OAuth service.VendorNameOAuth vendor name as defined by our Cloud.ServiceNameOAuth service name as defined by our Clo | `Crestron.Tools.Runtime.Drivers.Shared / CrestronDriverOAuthRegistrar` |
| `CH Drivers OAuth WaitForRegistrationStateChange` | `<VendorName>` `<ServiceName>` `-BypassStateMachine` `-Timeout` `-TimeoutEarly` `-Cancel` | **Safe-Write** | No | Executes a long poll waiting for a registration state change associated with this hardware's use with the OAuth service.VendorNameOAuth vendor name as defined b | `Crestron.Tools.Runtime.Drivers.Shared / CrestronDriverOAuthRegistrar` |

### `CH Drivers Pc350` (17)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Drivers Pc350 CyclePower` | `<IP ID>` | **Safe-Write** | No | Power cycles all outlets on the device. | `Crestron.Tools.Runtime.Drivers.SimplSharp / Pc350DriverBase` |
| `CH Drivers Pc350 List` |  | **RO** | No | Lists all  driver instances. | `Crestron.Tools.Runtime.Drivers.SimplSharp / Pc350DriverBase` |
| `CH Drivers Pc350 PowerBank Cycle` | `<IP ID>` `<Power Bank Number>` | **Safe-Write** | No | Power cycles the power bank. | `Crestron.Tools.Runtime.Drivers.SimplSharp / Pc350DriverBase` |
| `CH Drivers Pc350 PowerBank CyclePowerDelay` | `<IP ID>` `<Power Bank Number>` `<Delay>` | **Safe-Write** | No | Sets the cycle power delay for the power bank. | `Crestron.Tools.Runtime.Drivers.SimplSharp / Pc350DriverBase` |
| `CH Drivers Pc350 PowerBank Features` | `<IP ID>` `<Power Bank Number>` | **Safe-Write** | No | Retrieves the supported features of the power bank. | `Crestron.Tools.Runtime.Drivers.SimplSharp / Pc350DriverBase` |
| `CH Drivers Pc350 PowerBank Name` | `<IP ID>` `<Power Bank Number>` `<Name>` | **Safe-Write** | No | Sets the name for the power bank. | `Crestron.Tools.Runtime.Drivers.SimplSharp / Pc350DriverBase` |
| `CH Drivers Pc350 PowerBank Off` | `<IP ID>` `<Power Bank Number>` | **Safe-Write** | No | Turns off the power bank. | `Crestron.Tools.Runtime.Drivers.SimplSharp / Pc350DriverBase` |
| `CH Drivers Pc350 PowerBank On` | `<IP ID>` `<Power Bank Number>` | **Safe-Write** | No | Turns on the power bank. | `Crestron.Tools.Runtime.Drivers.SimplSharp / Pc350DriverBase` |
| `CH Drivers Pc350 PowerBank PowerOnDelay` | `<IP ID>` `<Power Bank Number>` `<Delay>` | **Safe-Write** | No | Sets the power on delay for the power bank. | `Crestron.Tools.Runtime.Drivers.SimplSharp / Pc350DriverBase` |
| `CH Drivers Pc350 PowerBank Status` | `<IP ID>` `<Power Bank Number>` | **RO** | No | Retrieves the status of the power bank. | `Crestron.Tools.Runtime.Drivers.SimplSharp / Pc350DriverBase` |
| `CH Drivers Pc350 PowerBank Toggle` | `<IP ID>` `<Power Bank Number>` | **Safe-Write** | No | Toggles the power bank. | `Crestron.Tools.Runtime.Drivers.SimplSharp / Pc350DriverBase` |
| `CH Drivers Pc350 Report` | `<IP ID>` | **RO** | No | Provides a status report for the  at the specified id. | `Crestron.Tools.Runtime.Drivers.SimplSharp / Pc350DriverBase` |
| `CH Drivers Pc350 ResetEnergy` | `<IP ID>` | **Destructive/Dangerous** | No | Resets the energy consumption for the entire device including all outlets. | `Crestron.Tools.Runtime.Drivers.SimplSharp / Pc350DriverBase` |
| `CH Drivers Pc350 SetOverCurrentThreshold` | `<IP ID>` `<Threshold>` | **Safe-Write** | No | Sets the over current threshold on the device. | `Crestron.Tools.Runtime.Drivers.SimplSharp / Pc350DriverBase` |
| `CH Drivers Pc350 SetOverTemperatureThreshold` | `<IP ID>` `<Threshold>` | **Safe-Write** | No | Sets the over temperature threshold in Celsius | `Crestron.Tools.Runtime.Drivers.SimplSharp / Pc350DriverBase` |
| `CH Drivers Pc350 SetOverVoltageThreshold` | `<IP ID>` `<Threshold>` | **Safe-Write** | No | Sets the over voltage threshold on the device. | `Crestron.Tools.Runtime.Drivers.SimplSharp / Pc350DriverBase` |
| `CH Drivers Pc350 SetUnderVoltageThreshold` | `<IP ID>` `<Threshold>` | **Safe-Write** | No | Sets the under voltage threshold on the device. | `Crestron.Tools.Runtime.Drivers.SimplSharp / Pc350DriverBase` |

### `CH Drivers PcX00` (17)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Drivers PcX00 CyclePower` | `<IP ID>` | **Safe-Write** | No | Power cycles all outlets on the device. | `Crestron.Tools.Runtime.Drivers.SimplSharp / PcX00DriverBase` |
| `CH Drivers PcX00 List` |  | **RO** | No | Lists all  driver instances. | `Crestron.Tools.Runtime.Drivers.SimplSharp / PcX00DriverBase` |
| `CH Drivers PcX00 PowerBank Cycle` | `<IP ID>` `<Power Bank Number>` | **Safe-Write** | No | Power cycles the power bank. | `Crestron.Tools.Runtime.Drivers.SimplSharp / PcX00DriverBase` |
| `CH Drivers PcX00 PowerBank CyclePowerDelay` | `<IP ID>` `<Power Bank Number>` `<Delay>` | **Safe-Write** | No | Sets the cycle power delay for the power bank. | `Crestron.Tools.Runtime.Drivers.SimplSharp / PcX00DriverBase` |
| `CH Drivers PcX00 PowerBank Features` | `<IP ID>` `<Power Bank Number>` | **Safe-Write** | No | Retrieves the supported features of the power bank. | `Crestron.Tools.Runtime.Drivers.SimplSharp / PcX00DriverBase` |
| `CH Drivers PcX00 PowerBank Name` | `<IP ID>` `<Power Bank Number>` `<Name>` | **Safe-Write** | No | Sets the name for the power bank. | `Crestron.Tools.Runtime.Drivers.SimplSharp / PcX00DriverBase` |
| `CH Drivers PcX00 PowerBank Off` | `<IP ID>` `<Power Bank Number>` | **Safe-Write** | No | Turns off the power bank. | `Crestron.Tools.Runtime.Drivers.SimplSharp / PcX00DriverBase` |
| `CH Drivers PcX00 PowerBank On` | `<IP ID>` `<Power Bank Number>` | **Safe-Write** | No | Turns on the power bank. | `Crestron.Tools.Runtime.Drivers.SimplSharp / PcX00DriverBase` |
| `CH Drivers PcX00 PowerBank PowerOnDelay` | `<IP ID>` `<Power Bank Number>` `<Delay>` | **Safe-Write** | No | Sets the power on delay for the power bank. | `Crestron.Tools.Runtime.Drivers.SimplSharp / PcX00DriverBase` |
| `CH Drivers PcX00 PowerBank Status` | `<IP ID>` `<Power Bank Number>` | **RO** | No | Retrieves the status of the power bank. | `Crestron.Tools.Runtime.Drivers.SimplSharp / PcX00DriverBase` |
| `CH Drivers PcX00 PowerBank Toggle` | `<IP ID>` `<Power Bank Number>` | **Safe-Write** | No | Toggles the power bank. | `Crestron.Tools.Runtime.Drivers.SimplSharp / PcX00DriverBase` |
| `CH Drivers PcX00 Report` | `<IP ID>` | **RO** | No | Provides a status report for the  at the specified id. | `Crestron.Tools.Runtime.Drivers.SimplSharp / PcX00DriverBase` |
| `CH Drivers PcX00 ResetEnergy` | `<IP ID>` | **Destructive/Dangerous** | No | Resets the energy consumption for the entire device including all outlets. | `Crestron.Tools.Runtime.Drivers.SimplSharp / PcX00DriverBase` |
| `CH Drivers PcX00 SetOverCurrentThreshold` | `<IP ID>` `<Threshold>` | **Safe-Write** | No | Sets the over current threshold on the device. | `Crestron.Tools.Runtime.Drivers.SimplSharp / PcX00DriverBase` |
| `CH Drivers PcX00 SetOverTemperatureThreshold` | `<IP ID>` `<Threshold>` | **Safe-Write** | No | Sets the over temperature threshold in Celsius | `Crestron.Tools.Runtime.Drivers.SimplSharp / PcX00DriverBase` |
| `CH Drivers PcX00 SetOverVoltageThreshold` | `<IP ID>` `<Threshold>` | **Safe-Write** | No | Sets the over voltage threshold on the device. | `Crestron.Tools.Runtime.Drivers.SimplSharp / PcX00DriverBase` |
| `CH Drivers PcX00 SetUnderVoltageThreshold` | `<IP ID>` `<Threshold>` | **Safe-Write** | No | Sets the under voltage threshold on the device. | `Crestron.Tools.Runtime.Drivers.SimplSharp / PcX00DriverBase` |

### `CH Entry` (26)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Entry AddUser` | `<deviceId>` `<userId>` `<pin>` `<enable>` | **Destructive/Dangerous** | No | Adds user to the device. | `Crestron.Tools.Runtime.Subsystems.Entry / EntrySubsystem` |
| `CH Entry AssociateUser` | `<deviceId>` `<userId>` `<userprofileId>` | **Safe-Write** | No | Associates existing Crestron Home user with a device user. | `Crestron.Tools.Runtime.Subsystems.Entry / EntrySubsystem` |
| `CH Entry Close` | `<Id>` | **Safe-Write** | No | Executes the close command on the device. | `Crestron.Tools.Runtime.Subsystems.Entry / EntrySubsystem` |
| `CH Entry Devices` |  | **Safe-Write** | No | Lists entry subsystem devices. | `Crestron.Tools.Runtime.Subsystems.Entry / EntrySubsystem` |
| `CH Entry DisassociateUser` | `<deviceId>` `<userId>` | **Destructive/Dangerous** | No | Disassociates existing Crestron Home user from a device user. | `Crestron.Tools.Runtime.Subsystems.Entry / EntrySubsystem` |
| `CH Entry GetAllScenes` |  | **RO** | No | Lists all Entry Subsystem scenes. | `Crestron.Tools.Runtime.Subsystems.Entry / EntrySubsystem` |
| `CH Entry GetDeviceScenes` | `<deviceId>` | **RO** | No | Lists scenes for a given Entry Subsystem device. | `Crestron.Tools.Runtime.Subsystems.Entry / EntrySubsystem` |
| `CH Entry GetLastLockEvent` | `<deviceId>` | **RO** | No | Gets the last lock event from the device. | `Crestron.Tools.Runtime.Subsystems.Entry / EntrySubsystem` |
| `CH Entry GetState` | `<Id>` | **RO** | No | Gets the current state of the device. | `Crestron.Tools.Runtime.Subsystems.Entry / EntrySubsystem` |
| `CH Entry GetSupportedFeatures` | `<Id>` | **RO** | No | Gets the supported features for the device. | `Crestron.Tools.Runtime.Subsystems.Entry / EntrySubsystem` |
| `CH Entry GetSupportedLockEventTypes` | `<deviceId>` | **RO** | No | Gets the list of supported last lock event types from the device. | `Crestron.Tools.Runtime.Subsystems.Entry / EntrySubsystem` |
| `CH Entry GetUnassociatedConfigScenes` |  | **RO** | No | The list of scenes from the entry subsystem that are not yet initialized. | `Crestron.Tools.Runtime.Subsystems.Entry / EntrySubsystem` |
| `CH Entry GetUsers` |  | **RO** | No | Gets list of users supported by the subsystem. | `Crestron.Tools.Runtime.Subsystems.Entry / EntrySubsystem` |
| `CH Entry HoldOpen` | `<Id>` | **Safe-Write** | No | Executes the hold open command on the device. | `Crestron.Tools.Runtime.Subsystems.Entry / EntrySubsystem` |
| `CH Entry Lock` | `<Id>` | **Safe-Write** | No | Executes the lock command on the device. | `Crestron.Tools.Runtime.Subsystems.Entry / EntrySubsystem` |
| `CH Entry ModifyUser` | `<deviceId>` `<userId>` `<pin>` `<enable>` | **Destructive/Dangerous** | No | Modifies an existing user on the device. | `Crestron.Tools.Runtime.Subsystems.Entry / EntrySubsystem` |
| `CH Entry Open` | `<Id>` | **Safe-Write** | No | Executes the open command on the device. | `Crestron.Tools.Runtime.Subsystems.Entry / EntrySubsystem` |
| `CH Entry RecallScene` | `<sceneId>` | **Safe-Write** | No | Recalls a given scene. | `Crestron.Tools.Runtime.Subsystems.Entry / EntrySubsystem` |
| `CH Entry RemoveUser` | `<deviceId>` `<userId>` | **Destructive/Dangerous** | No | Removes user from the device. | `Crestron.Tools.Runtime.Subsystems.Entry / EntrySubsystem` |
| `CH Entry SetAutoLock` | `<Id>` `<Enable>` | **Safe-Write** | No | Enables or disables the auto lock feature on the device. | `Crestron.Tools.Runtime.Subsystems.Entry / EntrySubsystem` |
| `CH Entry SetAutoLockDelay` | `<Id>` `<Delay>` | **Safe-Write** | No | Sets the auto lock delay time (in seconds) on the device. | `Crestron.Tools.Runtime.Subsystems.Entry / EntrySubsystem` |
| `CH Entry SetPrivacyMode` | `<Id>` `<Enable>` | **Safe-Write** | No | Enables or disables the privacy mode on the device. | `Crestron.Tools.Runtime.Subsystems.Entry / EntrySubsystem` |
| `CH Entry SetVolumeLevel` | `<Id>` `<Enable>` | **Safe-Write** | No | Sets volume level on the device. | `Crestron.Tools.Runtime.Subsystems.Entry / EntrySubsystem` |
| `CH Entry SetWrongPinCodeEntryLimit` | `<Id>` `<Limit>` | **Safe-Write** | No | Sets the maximum wrong pin code attempts on the device. | `Crestron.Tools.Runtime.Subsystems.Entry / EntrySubsystem` |
| `CH Entry Toggle` | `<Id>` | **Safe-Write** | No | Executes the toggle command on the device. | `Crestron.Tools.Runtime.Subsystems.Entry / EntrySubsystem` |
| `CH Entry Unlock` | `<Id>` `<pin>` | **Destructive/Dangerous** | No | Executes the unlock command on the device. | `Crestron.Tools.Runtime.Subsystems.Entry / EntrySubsystem` |

### `CH ErrorLog` (1)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH ErrorLog List` | `<level>` `-only` `-past` `-range` `-include` `-exclude` `-prefer` | **RO** | No | Lists log entries from system and application logs. Defaults to the current boot for system logs and the current day for application logs. Use the applicable op | `seawolf / LogViewerCommandContributor` |

### `CH Experimental` (2)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Experimental <ExperimentalFeature>` | `<On \| Off>` | **Safe-Write** | No | Turns on/off the experimental functionality '' | `Crestron.Tools.Runtime.Core / FeatureSwitches` |
| `CH Experimental List` |  | **RO** | No | Lists each experimental functionality and its on/off state. | `Crestron.Tools.Runtime.Core / FeatureSwitches` |

### `CH Features` (2)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Features <FeatureSwitch>` | `<On \| Off>` | **Safe-Write** | No | Turns on/off the feature '' | `Crestron.Tools.Runtime.Core / FeatureSwitches` |
| `CH Features Summary` |  | **RO** | No | Outputs the status of each feature switch | `Crestron.Tools.Runtime.Core / FeatureSwitches` |

### `CH Gateway Cresnet` (7)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Gateway Cresnet ListAllGateways` |  | **RO** | No | List all Cresnet gateways in the system | `seawolf / CresnetGateway` |
| `CH Gateway Cresnet ListKnownDevices` |  | **RO** | No | List the devices attached to  gateway. | `seawolf / CresnetGateway` |
| `CH Gateway Cresnet ListUsedChildIds` |  | **RO** | No | List the Ids used by the  gateways Id manager. | `seawolf / CresnetGateway` |
| `CH Gateway Cresnet PowerCycleBranch` | `<Branch>` | **Destructive/Dangerous** | No | Power cycles the Cresnet branch on the  gateway. | `seawolf / CresnetGateway` |
| `CH Gateway Cresnet Reboot` |  | **Destructive/Dangerous** | No | Reboots the  gateway. | `seawolf / CresnetGateway` |
| `CH Gateway Cresnet RebootChildDevice` | `<Branch>` `<HexCnetId>` | **Destructive/Dangerous** | No | Reboots the child device of the  gateway. For gateways that do not have a branch, use 0 (zero). | `seawolf / CresnetGateway` |
| `CH Gateway Cresnet ReRegister` |  | **Destructive/Dangerous** | No | Re-registers the  gateway. | `seawolf / CresnetGateway` |

### `CH Gateway Wireless` (8)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Gateway Wireless BackupTrustCenter` | `<RadioType>` | **Safe-Write** | No | Creates a backup of the trust center for the gateway / radio. | `seawolf / RfExSgGateway` |
| `CH Gateway Wireless Cresnet ListAllGateways` |  | **RO** | No | List all Cresnet gateways in the system | `seawolf / RfExSgGateway` |
| `CH Gateway Wireless DetermineGatewayChannels` |  | **Safe-Write** | No | Force the update of available channels. | `seawolf / RfExSgGateway` |
| `CH Gateway Wireless ListKnownDevices` |  | **RO** | No | List the devices attached to  gateway. | `seawolf / RfExSgGateway` |
| `CH Gateway Wireless ListUsedChildIds` |  | **RO** | No | List the Ids used by the  gateways Id manager. | `seawolf / RfExSgGateway` |
| `CH Gateway Wireless Reboot` |  | **Destructive/Dangerous** | No | Reboots the  gateway. | `seawolf / RfExSgGateway` |
| `CH Gateway Wireless RebootChildDevice` | `<RadioType>` `<HexRfId>` | **Destructive/Dangerous** | No | Reboots the child device of the  gateway. | `seawolf / RfExSgGateway` |
| `CH Gateway Wireless ReRegister` |  | **Destructive/Dangerous** | No | Re-registers the  gateway. | `seawolf / RfExSgGateway` |

### `CH HealthDashboard` (8)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH HealthDashboard Devices` |  | **Safe-Write** | No | List devices | `Crestron.Tools.Runtime.Subsystems.Interactions / DeviceHealthDashboard` |
| `CH HealthDashboard Emulator AddDevice` |  | **Safe-Write** | No | Add emulated device health | `Crestron.Tools.Runtime.Subsystems.Interactions / DeviceHealthDashboard` |
| `CH HealthDashboard Emulator List` |  | **RO** | No | List all emulated device health devices | `Crestron.Tools.Runtime.Subsystems.Interactions / DeviceHealthDashboard` |
| `CH HealthDashboard Emulator RemoveAllDevices` |  | **Destructive/Dangerous** | No | Remove all emulated device health devices | `Crestron.Tools.Runtime.Subsystems.Interactions / DeviceHealthDashboard` |
| `CH HealthDashboard Emulator RemoveDevice` | `<Id of the Emulated Device Health>` | **Destructive/Dangerous** | No | Remove emulated device health at provided Id | `Crestron.Tools.Runtime.Subsystems.Interactions / DeviceHealthDashboard` |
| `CH HealthDashboard Emulator SetState` | `<Id of the Emulated Device Health>` `<New state>` | **Safe-Write** | No | Set state of emulated device health | `Crestron.Tools.Runtime.Subsystems.Interactions / DeviceHealthDashboard` |
| `CH HealthDashboard SetDeviceVisibility` | `<device id>` `<true \| false>` | **Safe-Write** | No | Set device's visibility | `Crestron.Tools.Runtime.Subsystems.Interactions / DeviceHealthDashboard` |
| `CH HealthDashboard SetSleepyDeviceErrorTimeout` | `<timeout (ex '6:12:14')>` | **Safe-Write** | No | Set sleepy device error timeout | `Crestron.Tools.Runtime.Subsystems.Interactions / DeviceHealthDashboard` |

### `CH HrCvMini` (3)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH HrCvMini ResetSubsystemsEnabled` | `<remoteId>` | **Destructive/Dangerous** | No | Resets the shade and lighting support to default. | `seawolf / HrCvMiniRemoteKeypad` |
| `CH HrCvMini SetOverrideSourceList` | `<remoteId>` `<sourceIds>` | **Safe-Write** | No | Sets the button to use a custom image. | `seawolf / HrCvMiniRemoteKeypad` |
| `CH HrCvMini SetSubsystemCustomImage` | `<remoteId>` `<buttonNumber>` `<image>` | **Safe-Write** | No | Sets the button to use a custom image. Use "none" to clear the custom image | `seawolf / HrCvMiniRemoteKeypad` |

### `CH ImageStore` (2)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH ImageStore SetIndirectImage` | `<imageUrl>` | **Safe-Write** | No | Sets the image url as an indirect image. | `Crestron.Tools.Runtime.Components / ImageStore` |
| `CH ImageStore SetSystemImage` | `<imageKey>` `<imageFormat>` `<imageVariant>` `<sizeInMb>` | **Safe-Write** | No | Generates random bytes as a test image and adds/updates it in the Image Store. | `Crestron.Tools.Runtime.Components / ImageStore` |

### `CH Import` (11)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Import ClearDevices` |  | **Destructive/Dangerous** | No | Clears all Devices, Rooms, Room Groups, and Gateways in system. | `seawolf / RpcDeviceInformationBridge` |
| `CH Import DumpConfig` |  | **RO** | No | DumpConfig <filename> | `seawolf / RpcDeviceInformationBridge` |
| `CH Import EraseConfig` |  | **Destructive/Dangerous** | No | Erases all rooms, devices, etc. from configuration. | `seawolf / RpcDeviceInformationBridge` |
| `CH Import GetLightScene` |  | **RO** | No | GetLightScene <sceneId> | `seawolf / RpcDeviceInformationBridge` |
| `CH Import GetLightScenes` |  | **RO** | No | GetLightScenes | `seawolf / RpcDeviceInformationBridge` |
| `CH Import ImportConfigFile` |  | **Destructive/Dangerous** | No | ImportConfigFile <jsonFileName> | `seawolf / RpcDeviceInformationBridge` |
| `CH Import ListDevices` |  | **RO** | No | Lists all Devices in system. | `seawolf / RpcDeviceInformationBridge` |
| `CH Import ListLoadById` |  | **RO** | No | ListLoadById <deviceId> <loadType> | `seawolf / RpcDeviceInformationBridge` |
| `CH Import ListLoads` |  | **RO** | No | ListLoads <deviceId> <loadType> | `seawolf / RpcDeviceInformationBridge` |
| `CH Import PrintMapping` |  | **RO** | No | Prints mapping from import ids to Crestron Home ids | `seawolf / RpcDeviceInformationBridge` |
| `CH Import Report` |  | **RO** | No | Prints import actions from latest import. | `seawolf / RpcDeviceInformationBridge` |

### `CH Intercom` (14)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Intercom List` |  | **RO** | No | Lists all of the pageable room groups in the Intercom Subsystem | `Crestron.Tools.Runtime.Subsystems.Intercom / IntercomSubsystem` |
| `CH Intercom ListCallingDisabledDevices` |  | **RO** | No | Lists all room calling disabled devices in the Intercom Subsystem | `Crestron.Tools.Runtime.Subsystems.Intercom / IntercomSubsystem` |
| `CH Intercom ListPagingAndCallingDisabledDevices` |  | **RO** | No | Lists all paging and room calling disabled devices in the Intercom Subsystem | `Crestron.Tools.Runtime.Subsystems.Intercom / IntercomSubsystem` |
| `CH Intercom ListPagingDisabledDevices` |  | **RO** | No | Lists all paging disabled devices in the Intercom Subsystem | `Crestron.Tools.Runtime.Subsystems.Intercom / IntercomSubsystem` |
| `CH Intercom PagingCallInitializing` | `<DeviceId>` `<CallInitializing>` `<PageableRoomGroupIds>` `<AdditionalPageableRoomIds>` | **Safe-Write** | No | Sets given device in call initializing state | `Crestron.Tools.Runtime.Subsystems.Intercom / IntercomSubsystem` |
| `CH Intercom SetCallable` | `<DeviceId>` `<Callable>` | **Safe-Write** | No | Sets whether or not the given device is available for a call or not | `Crestron.Tools.Runtime.Subsystems.Intercom / IntercomSubsystem` |
| `CH Intercom SetCallingDisabled` | `<CallingDisabled>` | **Safe-Write** | No | Sets whether or not calling is available or not for the entire system | `Crestron.Tools.Runtime.Subsystems.Intercom / IntercomSubsystem` |
| `CH Intercom SetCallStarting` | `<DeviceId>` `<CallStarting>` | **Safe-Write** | No | Sets given device in call starting state | `Crestron.Tools.Runtime.Subsystems.Intercom / IntercomSubsystem` |
| `CH Intercom SetDeviceUuid` | `<DeviceId>` `<DeviceUuid>` | **Safe-Write** | No | Sets DeviceUuid for the given device | `Crestron.Tools.Runtime.Subsystems.Intercom / IntercomSubsystem` |
| `CH Intercom SetIntercomDeviceCallingDisabled` | `<DeviceId>` `<CallingDisabled>` | **Safe-Write** | No | Sets whether or not the given device is available for room calling or not | `Crestron.Tools.Runtime.Subsystems.Intercom / IntercomSubsystem` |
| `CH Intercom SetIntercomDevicePagingDisabled` | `<DeviceId>` `<PagingDisabled>` | **Safe-Write** | No | Sets whether or not the given device is available for paging or not | `Crestron.Tools.Runtime.Subsystems.Intercom / IntercomSubsystem` |
| `CH Intercom SetOnCall` | `<DeviceId>` `<OnCall>` | **Safe-Write** | No | Sets whether or not the given device is on call or not | `Crestron.Tools.Runtime.Subsystems.Intercom / IntercomSubsystem` |
| `CH Intercom SetPagingDisabled` | `<PagingDisabled>` | **Safe-Write** | No | Sets whether or not paging is available or not for the entire system | `Crestron.Tools.Runtime.Subsystems.Intercom / IntercomSubsystem` |
| `CH Intercom SetSipUri` | `<DeviceId>` `<SipUri>` | **Safe-Write** | No | Sets SipUri for the given device | `Crestron.Tools.Runtime.Subsystems.Intercom / IntercomSubsystem` |

### `CH Interrupts` (20)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Interrupts Add` | `<InterruptType>` `<OwnerId>` `<OwnerType>` `<EventType>` `<RoomId/Name>` | **Safe-Write** | No | Adds an interrupt | `Crestron.Tools.Runtime.Subsystems.Interactions / InterruptsMonitor` |
| `CH Interrupts Disable` | `<InterruptId/Message>` `<RoomId/Name>` | **Safe-Write** | No | Disables an interrupt in one or more rooms | `Crestron.Tools.Runtime.Subsystems.Interactions / InterruptsMonitor` |
| `CH Interrupts Dismiss` | `<InterruptId/Message>` | **Safe-Write** | No | Dismiss an interrupt | `Crestron.Tools.Runtime.Subsystems.Interactions / InterruptsMonitor` |
| `CH Interrupts Enable` | `<InterruptId/Message>` `<RoomId/Name>` | **Safe-Write** | No | Enables an interrupt in one or more rooms | `Crestron.Tools.Runtime.Subsystems.Interactions / InterruptsMonitor` |
| `CH Interrupts List` | `<[InterruptId/Message]>` | **RO** | No | Lists specified interrupt, or all | `Crestron.Tools.Runtime.Subsystems.Interactions / InterruptsMonitor` |
| `CH Interrupts ListActive` |  | **RO** | No | Lists all active interrupts | `Crestron.Tools.Runtime.Subsystems.Interactions / InterruptsMonitor` |
| `CH Interrupts ListAuxLoads` |  | **RO** | No | Lists all Auxiliary Device Loads | `Crestron.Tools.Runtime.Subsystems.Interactions / InterruptsMonitor` |
| `CH Interrupts ListDoorLocks` |  | **RO** | No | Lists all Door Lock Loads | `Crestron.Tools.Runtime.Subsystems.Interactions / InterruptsMonitor` |
| `CH Interrupts ListGenericDevices` |  | **RO** | No | Lists all Generic Devices | `Crestron.Tools.Runtime.Subsystems.Interactions / InterruptsMonitor` |
| `CH Interrupts ListManifestDevices` |  | **RO** | No | Lists all Device Manifest Devices | `Crestron.Tools.Runtime.Subsystems.Interactions / InterruptsMonitor` |
| `CH Interrupts ListSecurityLoads` |  | **RO** | No | Lists all Security System Loads | `Crestron.Tools.Runtime.Subsystems.Interactions / InterruptsMonitor` |
| `CH Interrupts Raise` | `<InterruptId/Message>` | **Safe-Write** | No | Raises an interrupt | `Crestron.Tools.Runtime.Subsystems.Interactions / InterruptsMonitor` |
| `CH Interrupts Raise2` | `<InterruptId/Message>` `<InterruptId2/Message2>` | **Safe-Write** | No | Raises two interrupts at once | `Crestron.Tools.Runtime.Subsystems.Interactions / InterruptsMonitor` |
| `CH Interrupts Remove` | `<InterruptId/Message>` | **Destructive/Dangerous** | No | Removes an interrupt | `Crestron.Tools.Runtime.Subsystems.Interactions / InterruptsMonitor` |
| `CH Interrupts SetBypassDoNotDisturb` | `<InterruptId/Message>` `<BypassDoNotDisturb>` | **Safe-Write** | No | Sets BypassDoNotDisturb for an interrupt | `Crestron.Tools.Runtime.Subsystems.Interactions / InterruptsMonitor` |
| `CH Interrupts SetChime` | `<InterruptId/Message>` `<Chime>` | **Safe-Write** | No | Sets Chime for an interrupt | `Crestron.Tools.Runtime.Subsystems.Interactions / InterruptsMonitor` |
| `CH Interrupts SetDuration` | `<InterruptId/Message>` `<Duration>` | **Safe-Write** | No | Sets Duration for an interrupt | `Crestron.Tools.Runtime.Subsystems.Interactions / InterruptsMonitor` |
| `CH Interrupts SetEnabled` | `<InterruptId/Message>` `<Enabled>` | **Safe-Write** | No | Sets Enabled for an interrupt | `Crestron.Tools.Runtime.Subsystems.Interactions / InterruptsMonitor` |
| `CH Interrupts SetMessage` | `<InterruptId/Message>` `<NewInterruptMessage>` | **Safe-Write** | No | Sets Message for an interrupt | `Crestron.Tools.Runtime.Subsystems.Interactions / InterruptsMonitor` |
| `CH Interrupts SetMuteWholeHouse` | `<InterruptId/Message>` `<MuteWholeHouse>` | **Safe-Write** | No | Sets MuteWholeHouse for an interrupt | `Crestron.Tools.Runtime.Subsystems.Interactions / InterruptsMonitor` |

### `CH KeypadCapability` (5)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH KeypadCapability CloudPath` |  | **RO** | No | Show current cloud path to capability configuration files | `seawolf / KeypadCapabilitySettings` |
| `CH KeypadCapability LoadConfiguration` |  | **Safe-Write** | No | Load local version of capability configuration file. | `seawolf / KeypadCapabilitySettings` |
| `CH KeypadCapability LoadConfigurationFromCloud` |  | **Safe-Write** | No | Load cloud version of capability configuration file. File saved locally | `seawolf / KeypadCapabilitySettings` |
| `CH KeypadCapability OverrideCloudPath` | `<path>` | **Destructive/Dangerous** | No | Override default cloud path. Use 'qe' to set to default QE directory | `seawolf / KeypadCapabilitySettings` |
| `CH KeypadCapability ResetCloudPath` |  | **Destructive/Dangerous** | No | Clear the override of default cloud path. | `seawolf / KeypadCapabilitySettings` |

### `CH Locations` (6)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Locations Add` | `<LocationName>` | **Safe-Write** | Yes | Adds a Location | `Crestron.Tools.Runtime.Subsystems.Locations / LocationSubsystem` |
| `CH Locations AddItem` | `<LocationID>` `<Item's RegistryID>` | **Safe-Write** | Yes | Adds an item to a Location | `Crestron.Tools.Runtime.Subsystems.Locations / LocationSubsystem` |
| `CH Locations Delete` | `<LocationID>` | **Destructive/Dangerous** | Yes | Deletes a Location | `Crestron.Tools.Runtime.Subsystems.Locations / LocationSubsystem` |
| `CH Locations List` |  | **RO** | No | Lists all Locations | `Crestron.Tools.Runtime.Subsystems.Locations / LocationSubsystem` |
| `CH Locations ListItems` | `<LocationID>` | **RO** | Yes | List all items in a location | `Crestron.Tools.Runtime.Subsystems.Locations / LocationSubsystem` |
| `CH Locations RemoveItem` | `<LocationID>` `<Item's RegistryID>` | **Destructive/Dangerous** | Yes | Removes an item from a Location | `Crestron.Tools.Runtime.Subsystems.Locations / LocationSubsystem` |

### `CH Logger` (8)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Logger 1stGen <LegacyLogger> GetLevel` |  | **RO** | No | Gets the current logging level | `seawolf / ConsoleDebugStoredState` |
| `CH Logger 1stGen <LegacyLogger> SetLevel` | `<level>` | **Safe-Write** | No | stringBuilder.ToString() | `seawolf / ConsoleDebugStoredState` |
| `CH Logger <Subsystem> List (default)` | `-Scope` | **RO** | No | Lists the logging level of this and any subcategorized loggersScopeIncludes the scope in the listing. | `Crestron.UnifiedPlatform.Core / CategorizedLogger` |
| `CH Logger <Subsystem> SetLevel / SetScope` | `-Depth` `-DoNotPersist` | **Safe-Write** | No | stringBuilder.ToString() | `Crestron.UnifiedPlatform.Core / CategorizedLogger` |
| `CH Logger ActivityLog AddComment` | `<Comment>` | **Safe-Write** | No | Adds a comment to the activity log. | `seawolf / RuntimeLoggerFactory` |
| `CH Logger ByPath` | `<Logger Path>` | **RO** | Yes | Accesses a logger using its fully qualified path. | `Crestron.UnifiedPlatform.Core / InternalLoggerFactory` |
| `CH Logger List (default)` | `-Scope` | **RO** | No | Lists all loggers and their current logging level.ScopeIncludes the scope in the listing. | `Crestron.UnifiedPlatform.Core / InternalLoggerFactory` |
| `CH Logger Search` | `<Partial Name and/or Wildcards>` `-Scope` | **RO** | No | Searches for loggers matching the specified partial name or wildcard pattern (using asterisks).ScopeIncludes the scope in the listing. | `Crestron.UnifiedPlatform.Core / InternalLoggerFactory` |

### `CH Lutron` (6)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Lutron AddLocalTelnetSystem` | `<name>` `<localXmlFileLocation>` | **Safe-Write** | Yes | Add local telnet system | `seawolf / LutronSystemManager` |
| `CH Lutron Connect` | `<ip>` `<port>` | **Safe-Write** | Yes | Connects to a specific system | `seawolf / LutronSystemManager` |
| `CH Lutron Discovery` |  | **Safe-Write** | No | Runs the Lutron system discovery process | `seawolf / LutronSystemManager` |
| `CH Lutron RefreshMetadata` |  | **Safe-Write** | No | Signals a metadata refresh on all Lutron systems currently online | `seawolf / LutronSystemManager` |
| `CH Lutron Support` |  | **Safe-Write** | Yes | Enable / disable Lutron support | `seawolf / LutronSystemManager` |
| `CH Lutron TestPairing` | `<ip>` `<port>` | **Safe-Write** | Yes | Tests pairing with a specific system | `seawolf / LutronSystemManager` |

### `CH Media` (31)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Media Control ExecuteDeviceCommand` | `<DeviceId CommandId ControllerFunction>` | **Safe-Write** | No | Executes a command belonging to a device. Specify the device ID, then the command ID, then either Pulse, High or Low. | `media_subsystem / MediaSubsystem` |
| `CH Media Control ExecuteEndpointCommand` | `<EndpointId CommandId ControllerFunction>` | **Safe-Write** | No | Removes a command belonging to specific device from the endpoint's Commands list | `media_subsystem / MediaSubsystem` |
| `CH Media Control PlayChime` | `<Zone ID>` `<Chime Index>` | **Safe-Write** | No | Plays a chime in the specified zone. | `media_subsystem / MediaSubsystem` |
| `CH Media Control PowerOff` | `<Zone, Destination or Endpoint ID>` | **Safe-Write** | No | Powers off the specified entity. | `media_subsystem / MediaSubsystem` |
| `CH Media Control PowerOn` | `<Zone, Destination or Video Endpoint ID>` | **Safe-Write** | No | Powers on the specified entity. | `media_subsystem / MediaSubsystem` |
| `CH Media Control SetChimeVolume` | `<Zone ID>` `<Volume>` | **Safe-Write** | No | Sets the chime volume in the specified zone. | `media_subsystem / MediaSubsystem` |
| `CH Media Edit AddAccount` | `<User ID>` `<Media Service Provider ID>` `<Type <None \| Login \| OAuth>>` `<Username>` `<Password>` | **Safe-Write** | No | Adds a media service account to the specified user | `media_subsystem / MediaSubsystem` |
| `CH Media Edit AddDeviceAccessory` | `<DeviceId AccessoryId>` | **Safe-Write** | No | Adds the accessory to the device. | `media_subsystem / MediaSubsystem` |
| `CH Media Edit AddEndpointCommand` | `<EndpointId DeviceId CommandId>` | **Safe-Write** | No | Adds a command belonging to specific device to the endpoint's Commands list | `media_subsystem / MediaSubsystem` |
| `CH Media Edit LoadRouteOverrides` |  | **Safe-Write** | No | Reloads the media route overrides file. | `media_subsystem / MediaSubsystem` |
| `CH Media Edit RemoveAccount` | `<<{0}> <{1}>>` `<User ID>` `<Media Service Provider ID>` | **Destructive/Dangerous** | No | Removes a media service account from the specified user | `media_subsystem / MediaSubsystem` |
| `CH Media Edit RemoveDeviceAccessory` | `<DeviceId AccessoryId>` | **Destructive/Dangerous** | No | Removes the accessory from the device. | `media_subsystem / MediaSubsystem` |
| `CH Media Edit RemoveEndpointCommand` | `<EndpointId CommandId>` | **Destructive/Dangerous** | No | Removes a command from the endpoint's Commands list | `media_subsystem / MediaSubsystem` |
| `CH Media Edit SetAudioChannelOverride` | `<<{0}> <{1}> <{2}> <{3}>>` `<Device ID>` `<Input\|Output>` `<Connector Number>` `<Stereo\|StereoDownmix\|Multichannel\|MultichannelDownmix\|None>` | **Safe-Write** | No | Overrides the default audio channel support for the specified connector | `media_subsystem / MediaSubsystem` |
| `CH Media Edit SetAudioFollowsVideo` | `<<{0}> <{1}>>` `<Zone ID\|All>` `<True\|False>` | **Safe-Write** | No | Enables or disables audio follows video functionality for one or all rooms | `media_subsystem / MediaSubsystem` |
| `CH Media Edit SetSourceMergingEnabled` | `<DeviceId>` `<true\|false\|default>` | **Safe-Write** | No | Enables/disables merging of the specified device's sources (if supported) | `media_subsystem / MediaSubsystem` |
| `CH Media Edit SetVolumeDuckingThresholdOverrideLevel` | `<<{0}> <{1}> <{2}>>` `<DeviceId>` `<Audio output number\|All>` `<Volume ducking threshold override level percentage>` | **Safe-Write** | No | Overrides volume ducking threshold level percentage of the specified device's sources (if supported) | `media_subsystem / MediaSubsystem` |
| `CH Media Edit ShowObsoleteConnectors` | `<true\|false\|default>` | **RO** | No | Shows or hides obsolete connectors | `media_subsystem / MediaSubsystem` |
| `CH Media Edit TransferUserData` | `<<{0}> <{1}>>` `<User ID to transfer data to>` `<User ID to transfer data from>` | **Destructive/Dangerous** | No | Transfers user data from one user to another and then deletes the user being transferred from. | `media_subsystem / MediaSubsystem` |
| `CH Media Edit UpdateAccount` | `<User ID>` `<Media Service Provider ID>` `<Type <Login \| OAuth>>` `<Username>` `<Password>` | **Safe-Write** | No | Updates a media service account to the specified user | `media_subsystem / MediaSubsystem` |
| `CH Media Group AddZones` | `<Group ID>` `<Zone IDs>` | **Safe-Write** | No | Adds zones to the specified group. | `media_subsystem / MediaSubsystem` |
| `CH Media Group DeleteGroup` | `<Group ID>` | **Destructive/Dangerous** | No | Stops media in all zones in the group and then ungroups them | `media_subsystem / MediaSubsystem` |
| `CH Media Group GetGroupableZonesForSource` | `<Source ID>` | **RO** | No | Returns a list of zone IDs that can have the selected source, or equivalent source, routed. | `media_subsystem / MediaSubsystem` |
| `CH Media Group GetGroupPreview` | `<Zone IDs>` | **RO** | No | Retrieves information about the group that would be created if the specified zone was used to create a new group. Specify zone ids separated by commas. For exam | `media_subsystem / MediaSubsystem` |
| `CH Media Group Mute` | `<Group ID>` | **Safe-Write** | No | Mutes the audio on any active endpoints in all zones in the group | `media_subsystem / MediaSubsystem` |
| `CH Media Group NewGroup` | `<Zone IDs>` `<Source ID>` `<Favourite ID>` | **Safe-Write** | No | Creates a new group. Specify zone ids separated by commas. For example 52400,52858. | `media_subsystem / MediaSubsystem` |
| `CH Media Group PowerOff` | `<Group ID>` | **Safe-Write** | No | Stops media and power off any devices in all zones in the group | `media_subsystem / MediaSubsystem` |
| `CH Media Group RemoveZones` | `<Group ID>` `<Zone IDs>` | **Destructive/Dangerous** | No | Stops media in the specified zones and removes them from the group. | `media_subsystem / MediaSubsystem` |
| `CH Media Group SetVolume` | `<Group ID>` `<Volume>` | **Safe-Write** | No | Sets the volume to the specified value in all zones in the group. Volume must be between 0-100. | `media_subsystem / MediaSubsystem` |
| `CH Media Group Unmute` | `<Group ID>` | **Safe-Write** | No | Un-mutes the audio on any active endpoints in all zones in the group | `media_subsystem / MediaSubsystem` |
| `CH Media List` | `<{0}\|{1}\|{2}\|{3}\|{4}\|{5}\|{6}\|{7}\|{8}\|{9}\|{10}\|{11}\|<IDs...>>` `<Devices>` `<Sources>` `<Zones>` `<Destinations>` `<Endpoints>` `<Accessories>` `<Commands>` `<Users>` `<ServiceProviders>` `<SourceFavorites>` `<Groups>` `<All>` | **RO** | No | Lists specified media objects.For specific objects, specify IDs separated by a commas. For example 12,34,567. | `media_subsystem / MediaSubsystem` |

### `CH OnvifDiscovery` (4)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH OnvifDiscovery GetProfiles` | `<Xaddr>` `<User>` `<Pass>` | **RO** | No | Get Camera Profiles | `Crestron.Tools.Runtime.Core.SimplSharp / OnvifCameraLibrary` |
| `CH OnvifDiscovery GetSnapshotInfo` | `<Xaddr>` `<User>` `<Pass>` | **RO** | No | Get Camera Snapshot Info | `Crestron.Tools.Runtime.Core.SimplSharp / OnvifCameraLibrary` |
| `CH OnvifDiscovery PtzDebug` | `<Xaddr>` `<User>` `<Pass>` | **Safe-Write** | No | Debug PTZ | `Crestron.Tools.Runtime.Core.SimplSharp / OnvifCameraLibrary` |
| `CH OnvifDiscovery StartDiscovery` |  | **Safe-Write** | No | Start Camera Discovery | `Crestron.Tools.Runtime.Core.SimplSharp / OnvifCameraLibrary` |

### `CH PhoenixDeviceManager` (17)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH PhoenixDeviceManager CheckFirmwareDeletionStatus` |  | **RO** | No | Checks the status of the deletion of the existing download of the firmware on the CPR4. | `seawolf / PhoenixDeviceManager` |
| `CH PhoenixDeviceManager CheckFirmwareDownloadStatus` |  | **RO** | No | Checks the status of the download of firmware to the CPR4. | `seawolf / PhoenixDeviceManager` |
| `CH PhoenixDeviceManager DeleteExistingFirmwareSimulator` |  | **Destructive/Dangerous** | No | Starts the deletion of the existing download of the firmware on the CPR4. | `seawolf / PhoenixDeviceManager` |
| `CH PhoenixDeviceManager EndTestAutoUpdateProcess` |  | **Safe-Write** | No | Attempts to simulate an autoupdate for the specified make and model. | `seawolf / PhoenixDeviceManager` |
| `CH PhoenixDeviceManager GetAllApprovedFirmware` |  | **RO** | No | Returns all approved firmwares. | `seawolf / PhoenixDeviceManager` |
| `CH PhoenixDeviceManager GetAllClients` |  | **RO** | No | Returns all clients in client collection. | `seawolf / PhoenixDeviceManager` |
| `CH PhoenixDeviceManager GetAllTemporaryApprovedFirmware` |  | **RO** | No | Returns all temporary approved firmwares. | `seawolf / PhoenixDeviceManager` |
| `CH PhoenixDeviceManager GetApprovedFirmwareInformation` | `<make>` `<model>` | **RO** | No | Gets the Approved Firmware version. | `seawolf / PhoenixDeviceManager` |
| `CH PhoenixDeviceManager GetCurrentFWUpdatePath` |  | **RO** | No | Returns CurrentUpdateAvailable.firmwareFileName from ProgramUpdater. | `seawolf / PhoenixDeviceManager` |
| `CH PhoenixDeviceManager GetDownloadedFileSize` |  | **RO** | No | Returns the value of the download firmware file (actual). | `seawolf / PhoenixDeviceManager` |
| `CH PhoenixDeviceManager GetDownloadEndTime` |  | **RO** | No | The time the download firmware ended. | `seawolf / PhoenixDeviceManager` |
| `CH PhoenixDeviceManager GetDownloadStartTime` |  | **RO** | No | The time the download firmware started. | `seawolf / PhoenixDeviceManager` |
| `CH PhoenixDeviceManager GetExpectedDownloadedFileSize` |  | **RO** | No | Returns the value of the download firmware file (expected). | `seawolf / PhoenixDeviceManager` |
| `CH PhoenixDeviceManager RevertAllTemporaryApprovedFirmware` |  | **Destructive/Dangerous** | No | Reverts any temporary approved firmwares. | `seawolf / PhoenixDeviceManager` |
| `CH PhoenixDeviceManager SetApprovedFirmwareVersion` | `<make>` `<model>` `<Url>` `<OsVersion>` `<AppVersion>` `<IsTemp>` | **Destructive/Dangerous** | No | Sets the Approved Firmware version. | `seawolf / PhoenixDeviceManager` |
| `CH PhoenixDeviceManager StartDownloadFirmwareSimulator` |  | **Destructive/Dangerous** | No | Starts a download of firmware to the CPR4. | `seawolf / PhoenixDeviceManager` |
| `CH PhoenixDeviceManager StartTestAutoUpdateProcess` | `<make>` `<model>` | **Safe-Write** | No | Attempts to simulate an autoupdate for the specified make and model. | `seawolf / PhoenixDeviceManager` |

### `CH Pools` (34)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Pools Emulator Add` | `-NumberOfPools` `-NoParts` | **Safe-Write** | No | Adds an emulated pool controllerNumberOfPoolsNumber of pools to create (Default: 2) | `Crestron.Tools.Runtime.Subsystems.Pools / PoolSubsystem` |
| `CH Pools Emulator AddPool` | `<Controller Device ID>` `<Pool\|Spa>` `-NoParts` | **Safe-Write** | No | Adds a new pool to the specified emulated pool controller. | `Crestron.Tools.Runtime.Subsystems.Pools / PoolSubsystem` |
| `CH Pools Emulator AddPoolPart` | `<Pool Registry ID>` `<Pool Part Name>` `<Part Type>` `-Units` `-NoProperties` | **Safe-Write** | No | Adds a new, emulated Pool Part.Part Type: \| | `Crestron.Tools.Runtime.Subsystems.Pools / PoolSubsystem` |
| `CH Pools Emulator AddPreset` | `<Pool Controller Registry ID>` `<Name>` | **Destructive/Dangerous** | No | Adds a preset to the emulated pool controller. | `Crestron.Tools.Runtime.Subsystems.Pools / PoolSubsystem` |
| `CH Pools Emulator AddPresetFromPoolId` | `<Pool Registry ID>` `<Preset Name>` | **Destructive/Dangerous** | No | Adds a preset to the emulated pool controller containing the Pool Id. | `Crestron.Tools.Runtime.Subsystems.Pools / PoolSubsystem` |
| `CH Pools Emulator AddProperty` | `<Pool Registry ID>` `<Pool Part ID>` `<Property Key>` `<Property Name>` `<Property Type>` `-Value` `-Units` `-RenderHint` `-MinValue` `-MaxValue` `-StepSize` | **Safe-Write** | No | Add a property to a pool part.Property Type\|ValueInitial value of the propertyMinValueMinimum value of the propertyMaxValueMaximum value of the propertyStepSize | `Crestron.Tools.Runtime.Subsystems.Pools / PoolSubsystem` |
| `CH Pools Emulator AddSection` | `<Pool Registry ID>` `<Section Id>` `<Section Name>` `<Index To Add At>` | **Safe-Write** | No | Adds a section to the emulated pool. | `Crestron.Tools.Runtime.Subsystems.Pools / PoolSubsystem` |
| `CH Pools Emulator Remove` | `<Controller Device ID>` | **Destructive/Dangerous** | No | Removes an emulated pool controller. | `Crestron.Tools.Runtime.Subsystems.Pools / PoolSubsystem` |
| `CH Pools Emulator RemoveAll` |  | **Destructive/Dangerous** | No | Removes all emulated pool controllers. | `Crestron.Tools.Runtime.Subsystems.Pools / PoolSubsystem` |
| `CH Pools Emulator RemovePool` | `<Pool Registry ID>` | **Destructive/Dangerous** | No | Removes a pool from its containing, emulated pool controller. | `Crestron.Tools.Runtime.Subsystems.Pools / PoolSubsystem` |
| `CH Pools Emulator RemovePoolPart` | `<Pool Registry ID>` `<Pool Part ID>` | **Destructive/Dangerous** | No | Removes a pool part from its containing, emulated pool. | `Crestron.Tools.Runtime.Subsystems.Pools / PoolSubsystem` |
| `CH Pools Emulator RemovePreset` | `<Pool Controller Registry ID>` `<Preset ID>` | **Destructive/Dangerous** | No | Removes the preset from the emulated pool controller. | `Crestron.Tools.Runtime.Subsystems.Pools / PoolSubsystem` |
| `CH Pools Emulator RemovePresetFromPoolId` | `<Pool Registry ID>` `<Preset ID>` | **Destructive/Dangerous** | No | Removes the preset from the emulated pool controller containing the Pool Id. | `Crestron.Tools.Runtime.Subsystems.Pools / PoolSubsystem` |
| `CH Pools Emulator RemoveProperty` | `<Pool Registry ID>` `<Pool Part ID>` `<Property Key>` | **Destructive/Dangerous** | No | Removes a property on a Pool Part. | `Crestron.Tools.Runtime.Subsystems.Pools / PoolSubsystem` |
| `CH Pools Emulator RemoveSection` | `<Pool Registry ID>` `<Section Id>` | **Destructive/Dangerous** | No | Removes a section from the emulated pool. | `Crestron.Tools.Runtime.Subsystems.Pools / PoolSubsystem` |
| `CH Pools Emulator Rename` | `<Pool Registry ID>` `<New Name>` | **Destructive/Dangerous** | No | Renames the emulated pool. | `Crestron.Tools.Runtime.Subsystems.Pools / PoolSubsystem` |
| `CH Pools Emulator RenamePart` | `<Pool Registry ID>` `<Pool Part ID>` `<New Name>` | **Destructive/Dangerous** | No | Renames the emulated pool part. | `Crestron.Tools.Runtime.Subsystems.Pools / PoolSubsystem` |
| `CH Pools Emulator RenamePreset` | `<Pool Controller Registry ID>` `<Preset ID>` `<New Name>` | **Destructive/Dangerous** | No | Renames the preset on the emulated pool controller. | `Crestron.Tools.Runtime.Subsystems.Pools / PoolSubsystem` |
| `CH Pools Emulator RenamePresetFromPoolId` | `<Pool Registry ID>` `<Preset ID>` `<New Name>` | **Destructive/Dangerous** | No | Renames the preset from the emulated pool controller containing the Pool Id. | `Crestron.Tools.Runtime.Subsystems.Pools / PoolSubsystem` |
| `CH Pools Emulator RenameSection` | `<Pool Registry ID>` `<Section Id>` `<New Name>` | **Destructive/Dangerous** | No | Renames a section to the emulated pool. | `Crestron.Tools.Runtime.Subsystems.Pools / PoolSubsystem` |
| `CH Pools Emulator SetAllPoolLocations` | `<Location ID>` | **Safe-Write** | No | Set all emulated pools to a location. | `Crestron.Tools.Runtime.Subsystems.Pools / PoolSubsystem` |
| `CH Pools Emulator SetEnabled` | `<Pool Registry ID>` `<true\|false>` | **Safe-Write** | No | Enables/disables the emulated pool. | `Crestron.Tools.Runtime.Subsystems.Pools / PoolSubsystem` |
| `CH Pools Emulator SetIsOnline` | `<Controller Device ID>` `<true\|false>` | **Safe-Write** | No | Sets the emulated pool controller to online or offline. | `Crestron.Tools.Runtime.Subsystems.Pools / PoolSubsystem` |
| `CH Pools Emulator SetPartSectionId` | `<Pool Registry ID>` `<Pool Part ID>` `<New Section ID>` | **Safe-Write** | No | Sets the section ID the emulated pool part. | `Crestron.Tools.Runtime.Subsystems.Pools / PoolSubsystem` |
| `CH Pools Emulator SetProperty` | `<Pool Registry ID>` `<Pool Part ID>` `<Property Key>` `<Value>` | **Safe-Write** | No | Emulates a property change on a pool part. | `Crestron.Tools.Runtime.Subsystems.Pools / PoolSubsystem` |
| `CH Pools Emulator SetPropertyEnabled` | `<Pool Registry ID>` `<Pool Part ID>` `<Property Key>` `<true\|false>` | **Safe-Write** | No | Emulates a pool part property being enabled/disabled. | `Crestron.Tools.Runtime.Subsystems.Pools / PoolSubsystem` |
| `CH Pools Emulator SetPropertyValueAvailable` | `<Pool Registry ID>` `<Pool Part ID>` `<Property Key>` `<true\|false>` | **Safe-Write** | No | Emulates a pool part property's value becoming available/unavailable. | `Crestron.Tools.Runtime.Subsystems.Pools / PoolSubsystem` |
| `CH Pools Emulator UpdateProperty` | `<Pool Registry ID>` `<Pool Part ID>` `<Property Key>` `-Name` `-Value` `-Units` | **Safe-Write** | No | Updates a property definition on a Pool Part.NameUpdated name of the propertyValueNew value of the updated propertyUnits | `Crestron.Tools.Runtime.Subsystems.Pools / PoolSubsystem` |
| `CH Pools List` | `<{0}\|{1}\|{2}\|{3}\|{4}\|{5}\|{6}\|<Pool Registry ID, Pool Part IDs...>>` `<All>` `<Controllers>` `<Pools>` `<Parts>` `<Properties>` `<Presets>` `<Sections>` | **RO** | No | Lists specified pool objects.For specific pools or parts, specify the Pool Registry ID and optionally one or more Pool Part IDs, separated by a commas. For exam | `Crestron.Tools.Runtime.Subsystems.Pools / PoolSubsystem` |
| `CH Pools RenamePart` | `<Pool Registry ID>` `<Pool Part ID>` `<New Name>` | **Destructive/Dangerous** | No | Renames the pool part. | `Crestron.Tools.Runtime.Subsystems.Pools / PoolSubsystem` |
| `CH Pools RenamePool` | `<Pool Registry ID>` `<New Name>` | **Destructive/Dangerous** | No | Renames the pool. | `Crestron.Tools.Runtime.Subsystems.Pools / PoolSubsystem` |
| `CH Pools SetIsVisible` | `<Pool Registry ID>` `<Pool Part ID>` `<true\|false>` | **Safe-Write** | No | Sets a pool part instance's visibility. | `Crestron.Tools.Runtime.Subsystems.Pools / PoolSubsystem` |
| `CH Pools SetLocation` | `<Pool Registry ID>` `<Location ID>` | **Safe-Write** | No | Sets the location a pool controller. | `Crestron.Tools.Runtime.Subsystems.Pools / PoolSubsystem` |
| `CH Pools SetProperty` | `<Pool Registry ID>` `<Pool Part ID>` `<Property Key>` `<Property Value>` | **Safe-Write** | No | Sets a pool part property value. | `Crestron.Tools.Runtime.Subsystems.Pools / PoolSubsystem` |

### `CH Power` (11)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Power Emulator AddPowerController` |  | **Safe-Write** | No | Add emulated power controller | `Crestron.Tools.Runtime.Subsystems.Power / PowerSubsystem` |
| `CH Power Emulator AddRebootableDevice` |  | **Destructive/Dangerous** | No | Add emulated rebootable device | `Crestron.Tools.Runtime.Subsystems.Power / PowerSubsystem` |
| `CH Power Emulator RemoveAllEmulatedPowerControllers` |  | **Destructive/Dangerous** | No | Remove all emulated power controllers | `Crestron.Tools.Runtime.Subsystems.Power / PowerSubsystem` |
| `CH Power Emulator RemoveEmulatedPowerController` | `<Id of the Emulated Power Controller>` | **Destructive/Dangerous** | No | Remove emulated power controller at provided Id | `Crestron.Tools.Runtime.Subsystems.Power / PowerSubsystem` |
| `CH Power Emulator RemoveEmulatedRebootableDevice` | `<Id of the Emulated Power Controller>` | **Destructive/Dangerous** | No | Remove emulated device at provided Id | `Crestron.Tools.Runtime.Subsystems.Power / PowerSubsystem` |
| `CH Power Emulator RemovePowerController` | `<Id of the Subsystem Power Controller>` | **Destructive/Dangerous** | No | Remove underling emulated power controller of the subsystem Power Controller at provided Id | `Crestron.Tools.Runtime.Subsystems.Power / PowerSubsystem` |
| `CH Power PowerControllers AssignDeviceToPowerBank` | `<Power Controller Id>` `<Power Bank Number>` `<Device Id>` | **Safe-Write** | No | Assign device to power bank | `Crestron.Tools.Runtime.Subsystems.Power / PowerSubsystem` |
| `CH Power PowerControllers List` |  | **RO** | No | Lists all of the Power Controllers in the Power Subsystem | `Crestron.Tools.Runtime.Subsystems.Power / PowerSubsystem` |
| `CH Power PowerControllers UnassignDeviceFromPowerBank` | `<Power Controller Id>` `<Power Bank Number>` `<Device Id>` | **Safe-Write** | No | Unassign device from power bank | `Crestron.Tools.Runtime.Subsystems.Power / PowerSubsystem` |
| `CH Power RebootableDevices List` |  | **RO** | No | Lists all of the Rebootable Devices in the Power Subsystem | `Crestron.Tools.Runtime.Subsystems.Power / PowerSubsystem` |
| `CH Power RebootableDevices RebootDevice` | `<DeviceId>` | **Destructive/Dangerous** | No | Reboots the device with the given id | `Crestron.Tools.Runtime.Subsystems.Power / PowerSubsystem` |

### `CH Programming Engine` (5)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Programming Engine ExecuteOperation` | `<Programmable Item Id>` `<Operation Id>` `-parameterId value...parameterId value` | **Safe-Write** | No | Execute the operation by operation id and the target id | `Crestron.Tools.Runtime.Programming / ProgrammingEngine` |
| `CH Programming Engine GetOperations` | `<Programmable Item Id>` | **RO** | No | Get all the operations for the programmable item id | `Crestron.Tools.Runtime.Programming / ProgrammingEngine` |
| `CH Programming Engine ListProgrammableItems` | `-All` | **RO** | No | Lists all programmable objects from the registryAllIncludes objects with no available programming | `Crestron.Tools.Runtime.Programming / ProgrammingEngine` |
| `CH Programming Engine SubscribeToEvent` | `<Programmable Item Id>` `<Event or Feedback Operation Id>` | **Safe-Write** | No | Subscribe to the event for an event or feedback operation | `Crestron.Tools.Runtime.Programming / ProgrammingEngine` |
| `CH Programming Engine UnsubscribeFromEvent` | `<Programmable Item Id>` `<Event or Feedback Operation Id>` | **Safe-Write** | No | Subscribe to the event for an event or feedback operation | `Crestron.Tools.Runtime.Programming / ProgrammingEngine` |

### `CH Programming Logic` (19)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Programming Logic AddConditionComparison` | `<conditionElementId>` `<compareElement>` `<compare>` | **Safe-Write** | No | Sets up a single comparison between two operands | `Crestron.Tools.Runtime.Programming / ProgrammingLogicManager` |
| `CH Programming Logic AddConditionGroup` | `<conditionElementId>` `<compareElement>` `<LogicalJoin>` | **Safe-Write** | No | Sets up a complex comparison model to allow multiple checks combining AND and OR operations | `Crestron.Tools.Runtime.Programming / ProgrammingLogicManager` |
| `CH Programming Logic AddConditionLiteralOperand` | `<conditionOperandId>` `<compareElement>` `<valueType>` `<value>` | **Safe-Write** | No | Sets up a literal value operand - numeric constant, string, etc. | `Crestron.Tools.Runtime.Programming / ProgrammingLogicManager` |
| `CH Programming Logic AddConditionReferenceOperand` | `<conditionOperandId>` `<compareElement>` `<valueType>` `<targetId>` `<operationId>` | **Safe-Write** | No | Sets up a reference operand to obtain a value at runtime from a programmable entity. | `Crestron.Tools.Runtime.Programming / ProgrammingLogicManager` |
| `CH Programming Logic AddKnownVariableValue` | `<variableId>` `<label>` `<value>` | **Safe-Write** | No | Adds an entry to the variable's known list of values | `Crestron.Tools.Runtime.Programming / ProgrammingLogicManager` |
| `CH Programming Logic ChangeKnownVariableValue` | `<variableId>` `<label>` `<newValue>` | **Safe-Write** | No | Updates the underlying value of a known value entry | `Crestron.Tools.Runtime.Programming / ProgrammingLogicManager` |
| `CH Programming Logic CreateBlock` | `<TargetId>` `<EventOperationId>` | **Safe-Write** | No | Creates the specified programming block | `Crestron.Tools.Runtime.Programming / ProgrammingLogicManager` |
| `CH Programming Logic CreateIfStep` | `<ProgrammingBlockId>` `<position>` | **Safe-Write** | No | Creates an IF programming step | `Crestron.Tools.Runtime.Programming / ProgrammingLogicManager` |
| `CH Programming Logic CreateStep` | `<ProgrammingBlockId>` `<position>` `<TargetId>` `<OperationId>` `<Arguments>` | **Safe-Write** | No | Creates a programming step | `Crestron.Tools.Runtime.Programming / ProgrammingLogicManager` |
| `CH Programming Logic CreateVariable` | `<type>` `<ownerid>` `<name>` | **Safe-Write** | No | Creates a variable, optionally assigned to a device as a child entity | `Crestron.Tools.Runtime.Programming / ProgrammingLogicManager` |
| `CH Programming Logic DeleteBlock` | `<ProgrammingBlockId>` | **Destructive/Dangerous** | No | Deletes the specified programming block | `Crestron.Tools.Runtime.Programming / ProgrammingLogicManager` |
| `CH Programming Logic DeleteKnownVariableValue` | `<variableId>` `<label>` | **Destructive/Dangerous** | No | Deletes a known value entry | `Crestron.Tools.Runtime.Programming / ProgrammingLogicManager` |
| `CH Programming Logic DeleteStep` | `<ProgrammingBlockId>` `<StepId>` | **Destructive/Dangerous** | No | Deletes the specified programming step | `Crestron.Tools.Runtime.Programming / ProgrammingLogicManager` |
| `CH Programming Logic DeleteVariable` | `<variableId>` | **Destructive/Dangerous** | No | Deletes a variable | `Crestron.Tools.Runtime.Programming / ProgrammingLogicManager` |
| `CH Programming Logic GetProgramming` | `<TargetId>` `<EventOperationId>` | **RO** | No | Displays all or specific programming blocks | `Crestron.Tools.Runtime.Programming / ProgrammingLogicManager` |
| `CH Programming Logic MoveStep` | `<ProgrammingBlockId>` `<StepId>` `<NewProgrammingBlockId>` `<NewPosition>` | **Safe-Write** | No | Moves a step | `Crestron.Tools.Runtime.Programming / ProgrammingLogicManager` |
| `CH Programming Logic RenameKnownVariableValue` | `<variableId>` `<label>` `<newLabel>` | **Destructive/Dangerous** | No | Updates the displayed label of a known value entry | `Crestron.Tools.Runtime.Programming / ProgrammingLogicManager` |
| `CH Programming Logic RenameVariable` | `<variableId>` `<new name>` | **Destructive/Dangerous** | No | Renames a variable | `Crestron.Tools.Runtime.Programming / ProgrammingLogicManager` |
| `CH Programming Logic SetDefaultKnownVariableValue` | `<variableId>` `<valueLabel>` | **Safe-Write** | No | Sets the initial value of the variable at program startup | `Crestron.Tools.Runtime.Programming / ProgrammingLogicManager` |

### `CH Registry` (4)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Registry List` |  | **RO** | No | Lists all registry objects | `seawolf / PyngRegistry` |
| `CH Registry Print` | `<ID or #[Index]>` `-Depth` | **RO** | No | Prints the object serialized as a string | `seawolf / PyngRegistry` |
| `CH Registry Reload` | `<ID or #[Index]>` | **Safe-Write** | Yes | Reloads a registry object; For indexed objects, use # then the index number. | `seawolf / PyngRegistry` |
| `CH Registry Unload` | `<ID or #[Index]>` | **Destructive/Dangerous** | Yes | Unloads a registry object; For indexed objects, use # then the index number. | `seawolf / PyngRegistry` |

### `CH RemoteServices Media` (4)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH RemoteServices Media List` |  | **RO** | No | Lists all current Remote Service Media Rooms | `Crestron.Tools.Runtime.Rpc / RemoteServiceMediaRoom` |
| `CH RemoteServices Media Test FailNextAudioStream` | `<RoomId>` `-FailCount` | **Safe-Write** | No | Simulates the device failing to start the next requested audio stream.FailCountNumber of times playing an audio stream should fail consecutively. | `Crestron.Tools.Runtime.Rpc / RemoteServiceMediaRoom` |
| `CH RemoteServices Media Test ForceReloadNextStream` | `<RoomId>` | **Safe-Write** | No | Forces reloading of the next requested audio stream, even if it is the same one currently loaded; Ideal for testing seeking a new stream to a position beyond 0  | `Crestron.Tools.Runtime.Rpc / RemoteServiceMediaRoom` |
| `CH RemoteServices Media Test SetAudioStreamPendingStartTimeout` | `<RoomId>` `<Timeout (in ms)>` | **Safe-Write** | No | Sets the timeout (in milliseconds) before considering an audio stream's playback as failed. This does not persist beyond the lifetime of the specified Remote Se | `Crestron.Tools.Runtime.Rpc / RemoteServiceMediaRoom` |

### `CH RPC Cameras` (9)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH RPC Cameras AddCamera` | `<name>` `<internalSnapshotUrl [ username  password ]>` | **Safe-Write** | No | Create camera given basic parameters | `Crestron.Tools.Runtime.Rpc / RpcCamerasManager` |
| `CH RPC Cameras AddCameraJson` | `<json>` | **Safe-Write** | No | Create camera given json model | `Crestron.Tools.Runtime.Rpc / RpcCamerasManager` |
| `CH RPC Cameras DeleteCamera` | `<cameraId>` | **Destructive/Dangerous** | No | Delete camera | `Crestron.Tools.Runtime.Rpc / RpcCamerasManager` |
| `CH RPC Cameras ListAllCameras` |  | **RO** | No | Lists all cameras. | `Crestron.Tools.Runtime.Rpc / RpcCamerasManager` |
| `CH RPC Cameras ModifyCamera` | `<cameraId>` `<json>` | **Safe-Write** | No | Modify camera | `Crestron.Tools.Runtime.Rpc / RpcCamerasManager` |
| `CH RPC Cameras RecallPreset` | `<cameraId>` `<presetId>` | **Destructive/Dangerous** | No | Recall Preset | `Crestron.Tools.Runtime.Rpc / RpcCamerasManager` |
| `CH RPC Cameras RenameCamera` | `<cameraId>` `<newName>` | **Destructive/Dangerous** | No | Rename camera | `Crestron.Tools.Runtime.Rpc / RpcCamerasManager` |
| `CH RPC Cameras SavePreset` | `<cameraId>` `<presetId>` `<name>` | **Destructive/Dangerous** | No | Save Preset | `Crestron.Tools.Runtime.Rpc / RpcCamerasManager` |
| `CH RPC Cameras SendCommand` | `<Id>` `<Command>` `<TriggerType>` | **Safe-Write** | No | Sends a command to the selected camera. | `Crestron.Tools.Runtime.Rpc / RpcCamerasManager` |

### `CH RPC Climate` (13)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH RPC Climate AddThermostatScheduleEvent` | `<Thermostat Id>` `<Schedule Id>` `<Event Name>` `<Is Event Enabled (Y/N)>` `<Days of Week (separated by commas)>` `<Time to Execute (HH:MM:SS)>` `<Heat Setting>` `<Cool Setting>` `<Auto Setting>` | **Safe-Write** | Yes | Adds a new thermostat schedule event. | `Crestron.Tools.Runtime.Rpc / RpcClimateManager` |
| `CH RPC Climate DeleteThermostatScheduleEvent` | `<Thermostat Id>` `<Schedule Id>` `<Event Id>` | **Destructive/Dangerous** | Yes | Removes the thermostat schedule event. | `Crestron.Tools.Runtime.Rpc / RpcClimateManager` |
| `CH RPC Climate ListAllThermostats` |  | **RO** | No | Lists all thermostats. | `Crestron.Tools.Runtime.Rpc / RpcClimateManager` |
| `CH RPC Climate ListAllThermostatStates` |  | **RO** | No | Lists all thermostat states. | `Crestron.Tools.Runtime.Rpc / RpcClimateManager` |
| `CH RPC Climate ListAllThermostatStatesForIds` | `<Thermostat Ids (separated by commas)>` | **RO** | No | Lists all thermostat states for specified thermostat ids. | `Crestron.Tools.Runtime.Rpc / RpcClimateManager` |
| `CH RPC Climate SetActualFanSpeed` | `<Thermostat Id>` `<Fan Speed>` | **Safe-Write** | Yes | Sets the fan speed on the target thermostat to the specified actual fan speed. | `Crestron.Tools.Runtime.Rpc / RpcClimateManager` |
| `CH RPC Climate SetExtraControlMode` | `<Thermostat Id>` `<Extra Control Type>` `<New Setting>` | **Safe-Write** | Yes | Sets the mode of the ThermostatExtraControlType on the target thermostat to the specified setting. | `Crestron.Tools.Runtime.Rpc / RpcClimateManager` |
| `CH RPC Climate SetExtraControlSetpoint` | `<Thermostat Id>` `<Extra Control Type>` `<New Setting>` | **Safe-Write** | Yes | Sets the setpoint of the ThermostatExtraControlType on the target thermostat to the specified setting. | `Crestron.Tools.Runtime.Rpc / RpcClimateManager` |
| `CH RPC Climate SetFanSpeed` | `<Thermostat Id>` `<Fan Speed>` | **Safe-Write** | Yes | Sets the fan speed on the target thermostat to the specified fan speed. | `Crestron.Tools.Runtime.Rpc / RpcClimateManager` |
| `CH RPC Climate SetMode` | `<Thermostat Id>` `<Mode>` | **Safe-Write** | Yes | Sets the target thermostat to the specified mode. | `Crestron.Tools.Runtime.Rpc / RpcClimateManager` |
| `CH RPC Climate SetSetpoint` | `<Thermostat Id>` `<Setpoint Type>` `<New Setting>` | **Safe-Write** | Yes | Sets the target thermostat to the specified set point. | `Crestron.Tools.Runtime.Rpc / RpcClimateManager` |
| `CH RPC Climate SetThermostatScheduleState` | `<Thermostat Id>` `<Schedule Id>` `<Is Event Enabled (Y/N)>` | **Safe-Write** | Yes | Updates the enabled state of the specified schedule on the target thermostat to the specified setting. | `Crestron.Tools.Runtime.Rpc / RpcClimateManager` |
| `CH RPC Climate UpdateThermostatScheduleEvent` | `<Thermostat Id>` `<Schedule Id>` `<Event Id>` `<Event Name>` `<Is Event Enabled (Y/N)>` `<Days of Week (separated by commas)>` `<Time to Execute (HH:MM:SS)>` `<Heat Setting>` `<Cool Setting>` `<Auto Setting>` | **Safe-Write** | Yes | Updates an existing schedule event. | `Crestron.Tools.Runtime.Rpc / RpcClimateManager` |

### `CH RPC Doors` (17)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH RPC Doors AddDoorAccessUser` | `<doorId>` `<userId>` `<pin>` `<enable>` `<schedule>` | **Safe-Write** | No | Adds user to the device. | `Crestron.Tools.Runtime.Rpc / RpcDoorsManager` |
| `CH RPC Doors DeleteDoorAccessUser` | `<doorId>` `<userId>` | **Destructive/Dangerous** | No | Removes user from the device. | `Crestron.Tools.Runtime.Rpc / RpcDoorsManager` |
| `CH RPC Doors ExecuteCommand` |  | **Safe-Write** | No | Executes a door command for the specified doors | `Crestron.Tools.Runtime.Rpc / RpcDoorsManager` |
| `CH RPC Doors ExecuteDoorCommands` |  | **Safe-Write** | No | Executes a door command for the specified doors | `Crestron.Tools.Runtime.Rpc / RpcDoorsManager` |
| `CH RPC Doors GetAllDoorStatesForIds` |  | **RO** | No | Lists all door states for specified door IDs. | `Crestron.Tools.Runtime.Rpc / RpcDoorsManager` |
| `CH RPC Doors GetDoorAccessUsers` | `<doorIds separated by ','>` `<revstamp>` | **RO** | No | Gets list of door access users supported by the system. | `Crestron.Tools.Runtime.Rpc / RpcDoorsManager` |
| `CH RPC Doors GetDoorConfiguration` | `<<doorIds> separated by ','>` `<revstamp>` | **RO** | No | Gets list of door configurations supported by the system. | `Crestron.Tools.Runtime.Rpc / RpcDoorsManager` |
| `CH RPC Doors LinkExistingDoorAccessUser` | `<doorId>` `<userId>` `<userprofileId>` | **Safe-Write** | No | Associates existing Crestron Home user with a device user. | `Crestron.Tools.Runtime.Rpc / RpcDoorsManager` |
| `CH RPC Doors ListAllDoors` |  | **RO** | No | Lists all doors. | `Crestron.Tools.Runtime.Rpc / RpcDoorsManager` |
| `CH RPC Doors ListAllDoorStates` |  | **RO** | No | Lists all door states. | `Crestron.Tools.Runtime.Rpc / RpcDoorsManager` |
| `CH RPC Doors ModifyDoorAccessUser` | `<doorId>` `<userId>` `<name>` `<pin>` `<enable>` `<schedule>` | **Safe-Write** | No | Modifies an existing user on the device. | `Crestron.Tools.Runtime.Rpc / RpcDoorsManager` |
| `CH RPC Doors SetAutoLockDelay` | `<doorId>` `<Delay>` | **Safe-Write** | No | Sets the auto lock delay time (in seconds) on the device. | `Crestron.Tools.Runtime.Rpc / RpcDoorsManager` |
| `CH RPC Doors SetAutoLockEnabled` | `<doorId>` `<Enable>` | **Safe-Write** | No | Enables or disables the auto lock feature on the device. | `Crestron.Tools.Runtime.Rpc / RpcDoorsManager` |
| `CH RPC Doors SetPrivacyModeEnabled` | `<doorId>` `<Enable>` | **Safe-Write** | No | Enables or disables the privacy mode on the device. | `Crestron.Tools.Runtime.Rpc / RpcDoorsManager` |
| `CH RPC Doors SetVolumeLevel` | `<doorId>` `<level>` | **Safe-Write** | No | Sets volume level on the device. | `Crestron.Tools.Runtime.Rpc / RpcDoorsManager` |
| `CH RPC Doors SetWrongPinCodeEntryLimit` | `<doorId>` `<Limit>` | **Safe-Write** | No | Sets the maximum wrong pin code attempts on the device. | `Crestron.Tools.Runtime.Rpc / RpcDoorsManager` |
| `CH RPC Doors UnlinkExistingDoorAccessUser` | `<doorId>` `<userId>` | **Safe-Write** | No | Unlinks an existing Crestron Home user from a device user. | `Crestron.Tools.Runtime.Rpc / RpcDoorsManager` |

### `CH RPC Extensions` (8)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH RPC Extensions DoCommand` | `<DeviceId>` `<CommandName>` `<Param1,Param2,Param3,etc.>` | **Safe-Write** | No | Calls DoCommand on the specified device. | `Crestron.Tools.Runtime.Rpc / RpcCustomDevicesManager` |
| `CH RPC Extensions GetDeviceProperties` | `<DeviceId>` | **RO** | No | Get the properties for the specified device. | `Crestron.Tools.Runtime.Rpc / RpcCustomDevicesManager` |
| `CH RPC Extensions GetDeviceState` | `<DeviceId>` | **RO** | No | Get the property states for the specified device. | `Crestron.Tools.Runtime.Rpc / RpcCustomDevicesManager` |
| `CH RPC Extensions GetDeviceTranslations` | `<DeviceId>` | **RO** | No | Get the translations for the specified device. | `Crestron.Tools.Runtime.Rpc / RpcCustomDevicesManager` |
| `CH RPC Extensions GetDeviceUiDefinition` | `<DeviceId>` | **RO** | No | Get the UI definition for the specified device. | `Crestron.Tools.Runtime.Rpc / RpcCustomDevicesManager` |
| `CH RPC Extensions GetSupportedCulture` | `<DeviceId>` | **RO** | No | Lists all of the supported cultures for the specified device. | `Crestron.Tools.Runtime.Rpc / RpcCustomDevicesManager` |
| `CH RPC Extensions List` |  | **RO** | No | Lists all Extension Devices in the system. | `Crestron.Tools.Runtime.Rpc / RpcCustomDevicesManager` |
| `CH RPC Extensions SetValue` | `<DeviceId>` `<PropertyId>` `<Value>` | **Safe-Write** | No | Calls SetValue on the specified device. | `Crestron.Tools.Runtime.Rpc / RpcCustomDevicesManager` |

### `CH RPC House` (18)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH RPC House BeginCloudPairing` | `<Advanced User Password>` `<CH Name>` `<Token>` | **Safe-Write** | No | Triggers pairing with the provided CH Name and Token. | `Crestron.Tools.Runtime.Rpc / RpcHouseManager` |
| `CH RPC House ClearGlobalPincode` | `<Username>` `<Password>` | **Destructive/Dangerous** | No | Clears the set global pin. | `Crestron.Tools.Runtime.Rpc / RpcHouseManager` |
| `CH RPC House GetAllCircadianCycles` | `-revstamp` | **RO** | No | Retrieves all Circadian Cycles | `Crestron.Tools.Runtime.Rpc / RpcHouseManager` |
| `CH RPC House GetAllRoomGroups` | `-revstamp` | **RO** | No | Retrieves all RPC Room Groups. | `Crestron.Tools.Runtime.Rpc / RpcHouseManager` |
| `CH RPC House GetAllRooms` | `-revstamp` | **RO** | No | Retrieves all RPC Rooms | `Crestron.Tools.Runtime.Rpc / RpcHouseManager` |
| `CH RPC House GetAllRoomStates` | `-revstamp` | **RO** | No | Retrieves all RPC Rooms states | `Crestron.Tools.Runtime.Rpc / RpcHouseManager` |
| `CH RPC House GetDeploymentType` | `-revstamp` | **RO** | No | Retrieves current deployment type for the system | `Crestron.Tools.Runtime.Rpc / RpcHouseManager` |
| `CH RPC House GetGlobalPincodeRules` |  | **RO** | No | Checks rules for creating a global pincode. | `Crestron.Tools.Runtime.Rpc / RpcHouseManager` |
| `CH RPC House GetHouseInformation` | `-ClientType` `-Version` | **RO** | No | Retrieves RPC house information, optionally customized for the specified, known RPC client type.ClientType\|VersionClient version number (e.g. 1.7.0.0) | `Crestron.Tools.Runtime.Rpc / RpcHouseManager` |
| `CH RPC House IsAdvancedUserPasswordEnabled` |  | **RO** | No | Queries if the Advanced User Password is enabled. | `Crestron.Tools.Runtime.Rpc / RpcHouseManager` |
| `CH RPC House IsGlobalPincodeEnabled` |  | **RO** | No | Queries if the Global Pincode is enabled. | `Crestron.Tools.Runtime.Rpc / RpcHouseManager` |
| `CH RPC House SetDeploymentType` | `<Residential\|Commercial>` | **Safe-Write** | No | Set Deployment type for the system. | `Crestron.Tools.Runtime.Rpc / RpcHouseManager` |
| `CH RPC House SetGlobalBranding` | `<true\|false>` | **Safe-Write** | No | Set Global Branding for the system. | `Crestron.Tools.Runtime.Rpc / RpcHouseManager` |
| `CH RPC House SetGlobalPincode` | `<Pincode>` `<Username>` `<Password>` | **Safe-Write** | No | Sets a global pincode if supplied credentials are correct. | `Crestron.Tools.Runtime.Rpc / RpcHouseManager` |
| `CH RPC House SetRoomDoNotDisturb` | `<Room ID>` `<true\|false>` | **Safe-Write** | No | Enables or Disables 'Do Not Disturb' mode in the specified room. | `Crestron.Tools.Runtime.Rpc / RpcHouseManager` |
| `CH RPC House SetRoomName` | `<Room ID>` `<New Name>` | **Safe-Write** | No | Renames the specified room. | `Crestron.Tools.Runtime.Rpc / RpcHouseManager` |
| `CH RPC House ValidateAdvancedUserPassword` | `<Password>` | **RO** | No | Checks if the specified Advanced User Password is valid. | `Crestron.Tools.Runtime.Rpc / RpcHouseManager` |
| `CH RPC House ValidateGlobalPincode` | `<Pincode>` | **RO** | No | Checks if the specified Pincode is valid. | `Crestron.Tools.Runtime.Rpc / RpcHouseManager` |

### `CH RPC InterProcKeypads` (1)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH RPC InterProcKeypads List` |  | **RO** | No | Lists all keypads | `Crestron.Tools.Runtime.Rpc / RpcInterProcKeypadsManager` |

### `CH RPC Interrupts` (1)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH RPC Interrupts List` | `<[InterruptId/Message]>` | **RO** | No | Lists specified interrupt, or all | `Crestron.Tools.Runtime.Rpc / RpcInterruptsManager` |

### `CH RPC Lights` (16)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH RPC Lights CreateScene` | `<name>` `<roomId>` `<loadIdList>` `<visibleInRooms>` `<rampTime>` | **Safe-Write** | No | Creates a lighting scene; enter loadIds and visibleRooms with commas (i.e., 1149,1154,1205) | `Crestron.Tools.Runtime.Rpc / RpcLightsManager` |
| `CH RPC Lights DeleteScene` | `<sceneId>` | **Destructive/Dangerous** | No | Deletes a lighting scene | `Crestron.Tools.Runtime.Rpc / RpcLightsManager` |
| `CH RPC Lights GetLoadsForRoom` | `<roomIds>` `<revstamp>` | **RO** | No | Get light loads for specified room ids, enter room IDs with comma between. | `Crestron.Tools.Runtime.Rpc / RpcLightsManager` |
| `CH RPC Lights GetLoadStatesForRooms` | `<roomIds>` `<revstamp>` | **RO** | No | Get light loads states for specified room ids, enter room IDs with comma between. | `Crestron.Tools.Runtime.Rpc / RpcLightsManager` |
| `CH RPC Lights GetSystemSettings` |  | **RO** | No | Gets the current lighting system settings | `Crestron.Tools.Runtime.Rpc / RpcLightsManager` |
| `CH RPC Lights ListAllLoads` |  | **RO** | No | Lists all light loads. | `Crestron.Tools.Runtime.Rpc / RpcLightsManager` |
| `CH RPC Lights ListAllLoadStates` |  | **RO** | No | Lists all light load states. | `Crestron.Tools.Runtime.Rpc / RpcLightsManager` |
| `CH RPC Lights ListAllScenes` |  | **RO** | No | Lists all lighting scenes | `Crestron.Tools.Runtime.Rpc / RpcLightsManager` |
| `CH RPC Lights LoadListMinTime` | `<minTime>` | **Safe-Write** | No | Sets the minimum aggregation time in milliseconds for load list changes | `Crestron.Tools.Runtime.Rpc / RpcLightsManager` |
| `CH RPC Lights PrintLight` | `<loadIdOrName>` | **RO** | No | Prints the details for a specific Lighting Load given its ID or name | `Crestron.Tools.Runtime.Rpc / RpcLightsManager` |
| `CH RPC Lights SetBaselineSetting` | `<loadIdList>` `<Hue>` `<Saturation>` `<ColorTemperature>` `<WarmDim>` `<TuningMode>` | **Safe-Write** | No | Sets the baseline setting for the specified loads to the specified values | `Crestron.Tools.Runtime.Rpc / RpcLightsManager` |
| `CH RPC Lights SetFollowGlobalDefault` | `<loadIds>` | **Safe-Write** | No | Sets the FollowGlobalDefaultState property | `Crestron.Tools.Runtime.Rpc / RpcLightsManager` |
| `CH RPC Lights SetGlobalBaselineSetting` | `<Hue>` `<Saturation>` `<ColorTemperature>` `<WarmDim>` | **Safe-Write** | No | Sets the global baseline setting to the specified values | `Crestron.Tools.Runtime.Rpc / RpcLightsManager` |
| `CH RPC Lights SetIsRuntimeStatic` | `<loadIds>` `<state>` | **Safe-Write** | No | Sets the IsRuntimeStatic property | `Crestron.Tools.Runtime.Rpc / RpcLightsManager` |
| `CH RPC Lights SetTunableSettingsForRoomsFromLoad` | `<roomIdList>` `<loadId>` | **Safe-Write** | No | Takes the current values of Hue, Saturation, Color Temperature, and Warm Dim, for the load specified in loadId, and applies those same settings to all tunable l | `Crestron.Tools.Runtime.Rpc / RpcLightsManager` |
| `CH RPC Lights StateChangeMinTime` | `<minTime>` | **Safe-Write** | No | Sets the minimum aggregation time in milliseconds for load state changes | `Crestron.Tools.Runtime.Rpc / RpcLightsManager` |

### `CH RPC Media` (3)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH RPC Media Endpoints EndpointMoveCommandToIndex` | `<EndpointId CommandId Index>` | **Safe-Write** | No | Moved the specific command to a new location in the list. | `Crestron.Tools.Runtime.Rpc / RpcMediaManager` |
| `CH RPC Media Endpoints ExecuteEndpointCommand` | `<EndpointId CommandId Pulse\|High\|Low>` | **Safe-Write** | No | Executes a command belonging to an endpoint. Specify the endpoint ID, the command ID, and either Pulse, High or Low. | `Crestron.Tools.Runtime.Rpc / RpcMediaManager` |
| `CH RPC Media List` | `<ProvidersSources\|Rooms\|Endpoints\|All>` `-Rooms` `-ExcludeEndpoints` `-ExcludeEndpointSources` | **RO** | No | Lists specified RPC Media objectsRoomsComma-separated subset of Room IDs to retrieve.ExcludeEndpointsComma-separated Endpoint IDs to filter out.ExcludeEndpointS | `Crestron.Tools.Runtime.Rpc / RpcMediaManager` |

### `CH RPC MediaPresets` (7)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH RPC MediaPresets Bridge GetAllProviders` |  | **RO** | No | Lists all media presets. | `seawolf / RpcMediaPresetsBridge` |
| `CH RPC MediaPresets Presets ListAllPresetGroupHeaders` | `<headersRevstamp>` | **Destructive/Dangerous** | No | Lists all the media preset group headers if revstamp is different from the one provided. | `Crestron.Tools.Runtime.Rpc / RpcMediaPresetsManager` |
| `CH RPC MediaPresets Presets ListAllPresetGroupHeadersForUsers` | `<userIds>` `<headersRevstamp>` | **Destructive/Dangerous** | No | Lists Get all the media preset group headers for a given list of user ids. | `Crestron.Tools.Runtime.Rpc / RpcMediaPresetsManager` |
| `CH RPC MediaPresets Presets ListAllPresets` | `<presetGroupId>` `<setOfProviderIds>` `<presetsListRevstamp>` | **Destructive/Dangerous** | No | Lists all media preset for the group Id. | `Crestron.Tools.Runtime.Rpc / RpcMediaPresetsManager` |
| `CH RPC MediaPresets Presets ListAllProviders` |  | **RO** | No | Lists all of the available providers. | `Crestron.Tools.Runtime.Rpc / RpcMediaPresetsManager` |
| `CH RPC MediaPresets Presets ListAllProviderStations` | `<providerId>` | **RO** | No | Lists all provider stations for the given provider Id. | `Crestron.Tools.Runtime.Rpc / RpcMediaPresetsManager` |
| `CH RPC MediaPresets Presets ListAllSourceProviderIds` |  | **RO** | No | Lists all of the sources and their provider IDs | `Crestron.Tools.Runtime.Rpc / RpcMediaPresetsManager` |

### `CH RPC QuickActions` (16)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH RPC QuickActions Bridge ExecuteQuickAction` | `<quickActionId>` | **Safe-Write** | No | Executes QuickAction | `seawolf / RpcQuickActionsBridge` |
| `CH RPC QuickActions Bridge ExecuteUpdateQuickAction` | `<quickActionId>` `<name>` `<customIconName>` `<visibleInRooms (Rooms separated by '\|')>` | **Safe-Write** | No | Executes UpdateQuickAction | `seawolf / RpcQuickActionsBridge` |
| `CH RPC QuickActions Bridge GetAllQuickActions` |  | **RO** | No | Lists all QuickActions | `seawolf / RpcQuickActionsBridge` |
| `CH RPC QuickActions Bridge GetAllQuickActionsOrder` |  | **RO** | No | Lists all QuickActions Order by room | `seawolf / RpcQuickActionsBridge` |
| `CH RPC QuickActions Bridge RaiseQuickActionChanged` | `<loadId>` | **Safe-Write** | No | Raise QuickActionChanged event for QuickAction Id | `seawolf / RpcQuickActionsBridge` |
| `CH RPC QuickActions Bridge RaiseQuickActionsOrderChanged` |  | **Safe-Write** | No | Raise QuickActionsOrderChanged event | `seawolf / RpcQuickActionsBridge` |
| `CH RPC QuickActions Bridge RaiseQuickActionsOrderUpdated` | `<roomId>` | **Safe-Write** | No | Raise QuickActionsOrderUpdated event | `seawolf / RpcQuickActionsBridge` |
| `CH RPC QuickActions Bridge RaiseQuickActionSystemError` |  | **Safe-Write** | No | Raise QuickActionSystemErrorOccurred event | `seawolf / RpcQuickActionsBridge` |
| `CH RPC QuickActions Bridge SetQuickActionsOrder` | `<roomId>` `<quickActionsOrderingMode>` `<quickActionIds (ids separated by '\|')>` | **Safe-Write** | No | Sets QuickActions order for the specified roomId | `seawolf / RpcQuickActionsBridge` |
| `CH RPC QuickActions Bridge SetQuickActionsOrderingMode` | `<roomId>` `<quickActionsOrderingMode>` | **Safe-Write** | No | Sets QuickActions ordering mode for the specified roomId | `seawolf / RpcQuickActionsBridge` |
| `CH RPC QuickActions ExecuteQuickAction` | `<quickActionId>` | **Safe-Write** | No | Execute a quick action, enter the quick action Id to execute. | `Crestron.Tools.Runtime.Rpc / RpcQuickActionsManager` |
| `CH RPC QuickActions GetAllQuickActionsOrder` |  | **RO** | No | Lists all QuickActions Order by room | `Crestron.Tools.Runtime.Rpc / RpcQuickActionsManager` |
| `CH RPC QuickActions GetQuickActionsForRoom` | `<roomIds>` `<revstamp>` | **RO** | No | Get quick actions for specified room ids, enter room IDs with comma between. | `Crestron.Tools.Runtime.Rpc / RpcQuickActionsManager` |
| `CH RPC QuickActions ListAllQuickActions` |  | **RO** | No | Lists all QuickActions. | `Crestron.Tools.Runtime.Rpc / RpcQuickActionsManager` |
| `CH RPC QuickActions SetQuickActionsOrder` | `<roomId>` `<quickActionsOrderingMode>` `<quickActionIds (ids separated by '\|')>` | **Safe-Write** | No | Sets QuickActions order for the specified roomId | `Crestron.Tools.Runtime.Rpc / RpcQuickActionsManager` |
| `CH RPC QuickActions SetQuickActionsOrderingMode` | `<roomId>` `<quickActionsOrderingMode>` | **Safe-Write** | No | Sets QuickActions ordering mode for the specified roomId | `Crestron.Tools.Runtime.Rpc / RpcQuickActionsManager` |

### `CH RPC Scenes` (8)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH RPC Scenes CreateLightScene` | `<Scene Name>` `<Icon Name>` `<RoomId>` `<LoadId:ApplyBaseline>` `<Ramp Time>` | **Safe-Write** | No | Creates a light sceneRoom IDsComma-separated room IDs (use 'House GetAllRooms' command to get IDs) | `Crestron.Tools.Runtime.Rpc / RpcScenesManager` |
| `CH RPC Scenes GetAllScenes` | `-revstamp` | **RO** | No | Retrieves all RPC Scenes | `Crestron.Tools.Runtime.Rpc / RpcScenesManager` |
| `CH RPC Scenes GetAllSceneStates` | `-revstamp` | **RO** | No | Retrieves all RPC Scene States | `Crestron.Tools.Runtime.Rpc / RpcScenesManager` |
| `CH RPC Scenes GetScenesForRooms` | `<Room IDs>` `-revstamp` | **RO** | No | Retrieves RPC Scenes in the specified roomsRoom IDsComma-separated room IDs (use 'House GetAllRooms' command to get IDs) | `Crestron.Tools.Runtime.Rpc / RpcScenesManager` |
| `CH RPC Scenes GetSceneStatesForRooms` | `<Room IDs>` `-revstamp` | **RO** | No | Retrieves RPC Scene States in the specified roomsRoom IDsComma-separated room IDs (use 'House GetAllRooms' command to get IDs) | `Crestron.Tools.Runtime.Rpc / RpcScenesManager` |
| `CH RPC Scenes RecallScene` | `<SceneId>` `-RecallInstantly` | **Safe-Write** | No | Recalls the specified RPC Scene.RecallInstantlyRecalls the scene instantly (skipping any applicable durations, such as ramp or fade times) | `Crestron.Tools.Runtime.Rpc / RpcScenesManager` |
| `CH RPC Scenes ToggleScene` | `<SceneId>` `-RecallInstantly` | **Safe-Write** | No | Toggles the specified RPC Scene. | `Crestron.Tools.Runtime.Rpc / RpcScenesManager` |
| `CH RPC Scenes UpdateLightScene` | `<Scene Id>` `<Name>` `<Icon Name>` `<Load Id List>` `<Visible In Rooms>` `<Ramp Time>` `-revstamp` | **Safe-Write** | No | Updates existing light scene | `Crestron.Tools.Runtime.Rpc / RpcScenesManager` |

### `CH RPC Scheduler` (2)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH RPC Scheduler ListAllEvents` |  | **RO** | No | Lists all events. | `Crestron.Tools.Runtime.Rpc / RpcScheduleEventsManager` |
| `CH RPC Scheduler ListSchedulerInformation` |  | **RO** | No | Lists scheduler info. | `Crestron.Tools.Runtime.Rpc / RpcScheduleEventsManager` |

### `CH RPC SecuritySystem` (4)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH RPC SecuritySystem GetAllSecuritySystems` | `<securitySystemListRevstamp>` | **RO** | No | Lists all security system security systems. | `Crestron.Tools.Runtime.Rpc / RpcSecuritySystemManager` |
| `CH RPC SecuritySystem GetAllSecuritySystemStates` | `<securitySystemListRevstamp>` | **RO** | No | Lists all security system states. | `Crestron.Tools.Runtime.Rpc / RpcSecuritySystemManager` |
| `CH RPC SecuritySystem GetAllSecuritySystemsV2` | `<securitySystemListRevstamp>` | **RO** | No | Lists all security system security systems. | `Crestron.Tools.Runtime.Rpc / RpcSecuritySystemManager` |
| `CH RPC SecuritySystem GetSecuritySystemStatesForIds` | `<securitySystemIds[]>` `<securitySystemListRevstamp>` | **RO** | No | Lists all security system states for the specified ids. Enter desired Ids followed by commas 1,2,3, etc. | `Crestron.Tools.Runtime.Rpc / RpcSecuritySystemManager` |

### `CH RPC Shades` (8)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH RPC Shades Bridge GetAllLoadsAndStates` |  | **RO** | No | Lists all shades and states. | `seawolf / RpcShadesBridge` |
| `CH RPC Shades Bridge ListAllShadeGroups` |  | **RO** | No | Lists all shade groups. | `seawolf / RpcShadesBridge` |
| `CH RPC Shades GetShadesForGroup` | `<groupId>` `<revstamp>` | **RO** | No | Get shades for specified group id. | `Crestron.Tools.Runtime.Rpc / RpcShadesManager` |
| `CH RPC Shades GetShadesForRoom` | `<roomIds>` `<revstamp>` | **RO** | No | Get shades for specified room ids, enter room IDs with comma between. | `Crestron.Tools.Runtime.Rpc / RpcShadesManager` |
| `CH RPC Shades GetShadeStatesForGroup` | `<groupId>` `<revstamp>` | **RO** | No | Get shades states for specified group id. | `Crestron.Tools.Runtime.Rpc / RpcShadesManager` |
| `CH RPC Shades GetShadeStatesForRooms` | `<roomIds>` `<revstamp>` | **RO** | No | Get shades states for specified room ids, enter room IDs with comma between. | `Crestron.Tools.Runtime.Rpc / RpcShadesManager` |
| `CH RPC Shades ListAllShades` |  | **RO** | No | Lists all shades. | `Crestron.Tools.Runtime.Rpc / RpcShadesManager` |
| `CH RPC Shades ListAllStates` |  | **RO** | No | Lists all shade states. | `Crestron.Tools.Runtime.Rpc / RpcShadesManager` |

### `CH Schedule` (6)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH Schedule DaliReboot` | `<interval (in days)>` `<hour of day (0 to 24)>` | **Destructive/Dangerous** | No | Schedules a periodic reboot of all DIN-DALI-2 units in the configuration | `seawolf / SystemScheduler` |
| `CH Schedule DeleteAll` |  | **Destructive/Dangerous** | No | Delete all events in the system schedule | `seawolf / SystemScheduler` |
| `CH Schedule DisableAll` |  | **Safe-Write** | No | Disables all events in the system schedule | `seawolf / SystemScheduler` |
| `CH Schedule EnableAll` |  | **Safe-Write** | No | Enables all events in the system schedule | `seawolf / SystemScheduler` |
| `CH Schedule List` |  | **RO** | No | Lists the status of triggers | `seawolf / SystemScheduler` |
| `CH Schedule SystemReboot` | `<interval (in days)>` `<hour of day (0 to 24)>` | **Destructive/Dangerous** | No | Schedules a periodic system reboot | `seawolf / SystemScheduler` |

### `CH SecuritySystems` (3)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH SecuritySystems PrintAreaStatusInfo` | `<Id>` | **RO** | No | Print the area status information of the security system given the registry ID. | `Crestron.Tools.Runtime.Subsystems.SecuritySystems / SecuritySystemSubsystem` |
| `CH SecuritySystems PrintKeypadStatus` | `<Id>` | **RO** | No | Print the keypad statuses of the security system given the registry ID. | `Crestron.Tools.Runtime.Subsystems.SecuritySystems / SecuritySystemSubsystem` |
| `CH SecuritySystems PrintSecuritySystemInfo` |  | **RO** | No | Print the basic information of the security system. | `Crestron.Tools.Runtime.Subsystems.SecuritySystems / SecuritySystemSubsystem` |

### `CH WebSocketEventServer` (5)

| Command | Args / Options | Safety | Hidden | Description | Provenance |
|---|---|---|---|---|---|
| `CH WebSocketEventServer ClientList` |  | **RO** | No | Lists connected client information | `seawolf / WebSocketEventServer` |
| `CH WebSocketEventServer DisconnectAll` |  | **Destructive/Dangerous** | No | Disconnects all clients | `seawolf / WebSocketEventServer` |
| `CH WebSocketEventServer DisconnectClient` | `<client id>` | **Destructive/Dangerous** | No | Disconnects a specific client | `seawolf / WebSocketEventServer` |
| `CH WebSocketEventServer GetPort` |  | **RO** | No | Gets the current port number used for the server | `seawolf / WebSocketEventServer` |
| `CH WebSocketEventServer SetPort` | `<new port number>` | **Safe-Write** | No | Sets the port number used for the server. | `seawolf / WebSocketEventServer` |

### `CH Experimental` & `CH Features` Feature Switches

- **`CH Experimental List`** (`RO`) / **`CH Experimental <Feature> <On|Off>`** (`Safe-Write`):
  Public experimental switches: `Conditionals` (`ProgrammingLogicService`), `EthernetDeviceManualDiscoveryMode`, `MediaRoutingBehaviorSettings` (`MuteEndpointAudioViaClearRoute`), `MultiprocessorShades` (`InterProcShades`), `SharableGateway`.
- **`CH Features Summary`** (`RO`) / **`CH Features <Switch> <On|Off>`** (`Destructive/Dangerous` — internal dev flags; many require reboot):
  All 70 switches from `Crestron.Tools.Runtime.Core / FeatureSwitchNames`:
  `AllowBackupsFromSystemImport`, `AlwaysRaiseRestApiEvents`, `ArcConnectors`, `AudioEndpointSwitching`, `BacnetAdvancedModes`, `BacnetCustomModes`, `BacnetRelinquishDefault`, `BlockUnwantedDevices`, `Calling`, `CameoV2CenterButtonSupport`, `CameoV2Support`, `CameraDriverSupport`, `CloudRelayV2`, `ColdSwapRevert`, `ComPortStacking`, `ConferencingAutoRouting`, `CwsForceAuthentication`, `DeploymentType`, `DeviceAutoRecovery`, `DeviceCert`, `DeviceProgrammingDataV2`, `DeviceProgrammingDataV3`, `DeviceProgrammingDataV4`, `DeviceProgrammingDataV5`, `DeviceProgrammingDataV6`, `Dge1000Support`, `DinDliSupport`, `DinTstatFcuNoReboot`, `DisableSonosOAuth`, `EndUserScheduler`, `EngravingTesting`, `EthernetDeviceManualDiscoveryMode`, `FixtureIdentifyTool`, `HdPsSupport`, `HomeKitDeviceRemotes`, `Hz2KeypadDelaySetOverrideFeedback`, `ImprovedSingleRoomPerformance`, `InputSignalDetection`, `InterProcGroupShades`, `InterProcHealthDashboardShades`, `InterProcShades`, `Intercom`, `IpAddressIpTable`, `LineOutVolumeControl`, `LutronLumarisRgb`, `MediaOptimizeRpcTraffic`, `MediaViaVoice`, `MockDinGwdl`, `MockDrivers`, `MultiprocShadeGroups`, `MuteEndpointAudioViaClearRoute`, `NaxAccSyncExtraLogging`, `NvxTransceiver`, `PlogUpload`, `ProgrammingLogicService`, `Rapid`, `ReRegisterNvxIfNotReady`, `RemoteAccessPoC`, `RoomState`, `SecuritySystemDeviceConsole`, `SetCameraStreamCredential`, `ShadeBatteryPercentageReporting`, `SharableGateway`, `ThirdPartyKeypadCustomDisplay`, `UncontrolledAes67Adapter`, `VideoWindowing`, `WebSocketEventServer`, `WholeHouseMedia`, `WriteCommissioningLogToConsole`, `usetestauplugincatalogurl`

### `CH Logger` Subsystems (53+ categories)

Every category under `CH Logger <Category>` (plus `CH Logger Console <On|Off>`, `CH Logger Search <pattern> [-Scope]`, and hidden `CH Logger ByPath <path>`) supports:
- `List [-Scope]` (`RO`)
- `SetLevel <Off|Error|Warning|Info|Debug|Trace> [-Depth] [-DoNotPersist]` (`Safe-Write`)
- `SetScope <scope> [-Depth] [-DoNotPersist]` (`Safe-Write`)

Registered categories: `1stGen`, `2ndQueue`, `ActivityLog`, `BACnet`, `Cameras`, `Circadian`, `CloudRelay`, `Concierge`, `Console`, `ControlSystem`, `Core`, `CresnetHelper`, `CrestronFloorWarming`, `CWS`, `DataStore`, `Devices`, `Diagnostics`, `Drivers`, `Entry`, `ExceptionCaptures`, `Gateway`, `HealthDashboard`, `HomeKit`, `ImageStore`, `Intercom`, `Interrupts`, `Locations`, `LoggerFactory`, `Logging`, `Lutron`, `MainQueue`, `Media`, `Networking`, `NewCloud`, `Pools`, `Power`, `Programming`, `Registry`, `RestApi`, `RPC`, `ScheduledEvents`, `SecuritySystem`, `SelfDiagnostics`, `Setup`, `Shades`, `Storage`, `Subsystems`, `System`, `SystemScheduler`, `TvProviders`, `Upload`, `Users`, `WebSocketEventServer`.

### `CH API Devices Command` Audio REST Methods

Invoked via `CH API Devices Command <deviceId> {"Method":"<Method>","Params":{}}` (`Safe-Write`, provenance: `Crestron.Tools.Runtime.RestApi`):
`AudioLevelLower`, `AudioLevelRaise`, `AudioLevelSetRelative`, `AudioLevelMute`, `AudioLevelUnmute`, `AudioLevelToggleMute`, `AudioLevelConfigurationSetMinimum`, `AudioLevelConfigurationSetMaximum`, `AudioLevelConfigurationSetStartup`, `AudioStereoBalanceSetBalance`, `AudioStereoBalanceSetBalanceToCenter`, `AudioStereoBalanceBalanceLeft`, `AudioStereoBalanceBalanceRight`, `AudioStereoBalanceMonoOn`, `AudioStereoBalanceMonoOff`, `AudioStereoBalanceToggleMono`, `AudioToneSetProfile`, `AudioToneConfigurationSetBassDecibels`, `AudioToneConfigurationSetTrebleDecibels`, `AudioToneConfigurationLowerBass`, `AudioToneConfigurationRaiseBass`, `AudioToneConfigurationLowerTreble`, `AudioToneConfigurationRaiseTreble`, `AudioToneLoudnessOn`, `AudioToneLoudnessOff`, `AudioToneToggleLoudness`, `AudioInputGainSetDecibels`, `AudioInputGainLower`, `AudioInputGainRaise`, `AudioInputGainSetToDefault`, `AudioDrcDrcOn`, `AudioDrcDrcOff`, `AudioDrcToggleDrc`, `AudioDrcSetNightMode`.

---

---

## 5. Direct C-Wolf Console Commands (`AddNewConsoleCommand` — 199 Commands, 107 Hidden)

> Registered directly via `CrestronConsole.AddNewConsoleCommand(...)` on the processor console (program slot 1 / Crestron Home runtime; require `ENABLEPROGRAMCMD`).
> **Note:** Commands marked `Hidden = Yes` pass `bIsCommandHidden: true` and do **NOT** appear in `HELP` or `HELP ALL`!

| Command | Safety | Hidden | Access Level | Help / Args | Provenance |
|---|---|---|---|---|---|
| `AddCresnetDevice` | **Safe-Write** | Yes | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `AddDevicesToRoom` | **Safe-Write** | Yes | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `AddExDevice` | **Safe-Write** | Yes | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `AddGateway` | **Safe-Write** | Yes | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `AddLegacyEthernetDevice` | **Safe-Write** | Yes | `AccessProgrammer` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `AddLoadToRoom` | **Safe-Write** | Yes | `AccessProgrammer` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `AddLoadToScene` | **Safe-Write** | Yes | `AccessProgrammer` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `AddRoom` | **Safe-Write** | No | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `AddRoomGroup` | **Safe-Write** | No | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `AssignRoomToGroup` | **Safe-Write** | No | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `AssocDev` | **Safe-Write** | No | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `AutoDiscoverDevices` | **Safe-Write** | No | `AccessOperator` | Runs ethernet auto discovery workflow. | `seawolf / SeawolfConsoleCommandHelper` |
| `AutoUpdateCmd` | **Safe-Write** | Yes | `AccessOperator` |  | `seawolf / FirmwareAutoUpdateManager` |
| `ButtonEmulationTest` | **Safe-Write** | No | `AccessProgrammer` |  | `seawolf / LutronSystemManager` |
| `CancelReboot` | **Destructive/Dangerous** | No | `AccessOperator` | Cancels the scheduled daily reboot of the control system. | `seawolf / EventManager` |
| `CCDCloudReporter` | **Safe-Write** | No | `AccessProgrammer` | Tests cloud registration | `RADCommon / ABasicDriver` |
| `CCDInfo` | **RO** | No | `AccessProgrammer` | Prints out information regarding all the loaded drivers | `RADCommon / ABasicDriver` |
| `CCDLogging` | **Safe-Write** | No | `AccessProgrammer` | Toggles general logging for the driver | `RADCommon / ABasicDriver` |
| `CCDLoggingLevel` | **Safe-Write** | No | `AccessProgrammer` | Sets the logging level for the driver | `RADCommon / ABasicDriver` |
| `CCDRxDebug` | **Safe-Write** | No | `AccessProgrammer` | Toggles connection transport (RX) logging | `RADCommon / ABasicDriver` |
| `CCDStackTrace` | **Safe-Write** | No | `AccessProgrammer` | Toggles stack trace printing when exceptions occur | `RADCommon / ABasicDriver` |
| `CCDStates` | **RO** | No | `AccessProgrammer` | Prints out driver states | `RADCommon / ABasicDriver` |
| `CCDTxDebug` | **Safe-Write** | No | `AccessProgrammer` | Toggles connection transport (TX) logging | `RADCommon / ABasicDriver` |
| `CH (root)` | **RO** | No | `AccessOperator` | Crestron Home root console command tree (requires ENABLEPROGRAMCMD) | `Crestron.Tools.Runtime.Core.SimplSharp / ConsoleCommandServer` |
| `CheckSignals` | **RO** | No | `AccessOperator` |  | `seawolf / SeawolfConsoleCommandHelper` |
| `CloudRelayReport` | **RO** | No | `AccessOperator` | (undocumented internal) | `Crestron.CloudRelayTransport / CloudRelayServerTransport` |
| `Commissioning` | **Safe-Write** | No | `AccessOperator` | Displays or sets the logging level used by commissioning. | `seawolf / SeawolfConsoleCommandHelper` |
| `ConfigUpgTestSupport` | **Safe-Write** | Yes | `AccessAdministrator` | Enable or disable configuration upgrade reporting | `seawolf / ConfigurationUpgradeTestSupport` |
| `Core3XpanelWeb` | **Safe-Write** | No | `AccessProgrammer` | Configure the core3 XPanel Flash policy server | `Series3Core / FlashPolicyServerLogic` |
| `cphget` | **RO** | No | `AccessOperator` | cphget | `Series3Core / CphSetup` |
| `cphgetraw` | **RO** | No | `AccessOperator` | cphgetraw | `Series3Core / CphSetup` |
| `cphset` | **Destructive/Dangerous** | No | `AccessOperator` | cphset | `Series3Core / CphSetup` |
| `cphsetraw` | **Destructive/Dangerous** | No | `AccessOperator` | cphsetraw | `Series3Core / CphSetup` |
| `cphsub` | **Safe-Write** | No | `AccessOperator` | cphsub | `Series3Core / CphSetup` |
| `CreateCircadianScene` | **Safe-Write** | Yes | `AccessProgrammer` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `CreateLightingScene` | **Safe-Write** | Yes | `AccessProgrammer` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `CreateLutronLScene` | **Safe-Write** | Yes | `AccessProgrammer` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `CreateShadeScene` | **Safe-Write** | Yes | `AccessProgrammer` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `CreateSolarSyncScene` | **Safe-Write** | Yes | `AccessProgrammer` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `CreateSystemSetupFile` | **Safe-Write** | Yes | `AccessProgrammer` | Creates a new system setup file for developer use only. | `seawolf / FirstTimeSetupPage` |
| `CrpcConStats` | **RO** | No | `AccessOperator` | (undocumented internal) | `Crestron.SecureCrpc.ConnectionHelper / CrpcConnectionHandler` |
| `crpcdebugBroad` | **Safe-Write** | No | `AccessOperator` |  | `seawolf / PeerSystemConnection` |
| `crpcdebugFilter` | **Safe-Write** | No | `AccessOperator` |  | `seawolf / PeerSystemConnection` |
| `CrpcHBM` | **Safe-Write** | No | `AccessOperator` | (undocumented internal) | `Crestron.SecureCrpc.CipDirectTransport / CipServerTransport` |
| `CrpcPktTrace` | **Safe-Write** | No | `AccessOperator` |  | `Crestron.SecureCrpc.CipDirectTransport / CrpcRequestHandler` |
| `CrpcPlogDebugs` | **Safe-Write** | No | `AccessOperator` |  | `Crestron.SecureCrpc.CipDirectTransport / CrpcRequestHandler` |
| `crpcSendPollEvent` | **Safe-Write** | No | `AccessOperator` |  | `seawolf / PeerSystemConnection` |
| `CrpcUnsecuredPort` | **Destructive/Dangerous** | Yes | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `debugger` | **RO** | No | `AccessOperator` | Print debugger state | `Series3Core / Debugger` |
| `debuggerdisable` | **RO** | No | `AccessOperator` | Disable debugger | `Series3Core / Debugger` |
| `debuggerenable` | **RO** | No | `AccessOperator` | Enable debugger | `Series3Core / Debugger` |
| `DebugPyng` | **Safe-Write** | Yes | `AccessOperator` | Lists all legacy loggers; Use the newer command "CH Logger" instead. | `seawolf / RuntimeLoggerFactory` |
| `DeleteAllScenes` | **Destructive/Dangerous** | Yes | `AccessProgrammer` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `DeleteAllUserImages` | **Destructive/Dangerous** | Yes | `AccessProgrammer` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `DeleteImage` | **Destructive/Dangerous** | Yes | `AccessProgrammer` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `DeleteRoom` | **Destructive/Dangerous** | No | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `DeleteRoomGroup` | **Destructive/Dangerous** | No | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `DeleteSceneById` | **Destructive/Dangerous** | Yes | `AccessProgrammer` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `DeleteSceneByName` | **Destructive/Dangerous** | Yes | `AccessProgrammer` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `DeploymentCode` | **Safe-Write** | Yes | `AccessProgrammer` | Usage: DeploymentCode deployCode | `seawolf / ConfigurationFileDownloadManager` |
| `DeploymentType` | **Safe-Write** | No | `AccessAdministrator` | Set or Get deployment type | `Crestron.Tools.Runtime.Rpc / RpcHouseManager` |
| `DeviceUpdateCmd` | **Safe-Write** | Yes | `AccessOperator` |  | `seawolf / DeviceUpdateManager` |
| `DisableBacnetPoll` | **Safe-Write** | Yes | `AccessOperator` |  | `seawolf / ClimateManager` |
| `DisassocDev` | **Destructive/Dangerous** | No | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `DiscoverDevices` | **Safe-Write** | No | `AccessOperator` | Runs ethernet default discovery workflow. | `seawolf / SeawolfConsoleCommandHelper` |
| `DiscoverEnet` | **Safe-Write** | Yes | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `doorlocktest` | **Safe-Write** | No | `AccessOperator` | Doorlock Manager tests | `seawolf / DoorLockManager` |
| `DownloadConfigFile` | **Safe-Write** | Yes | `AccessProgrammer` | Usage: DownloadConfigFile deployCode [localFilename] | `seawolf / ConfigurationFileDownloadManager` |
| `DumpManagedDeviceMap` | **RO** | No | `AccessOperator` |  | `seawolf / EthernetManagedDeviceManager` |
| `ExpireCode` | **Destructive/Dangerous** | Yes | `AccessProgrammer` |  | `seawolf / DeploymentCodeValidator` |
| `FlushLog` | **Safe-Write** | No | `AccessOperator` | Writes any pending log entries to disk. | `Crestron.Seawolf.Utilities / SeawolfLogger` |
| `FwUpgradePageCmd` | **Safe-Write** | Yes | `AccessOperator` |  | `seawolf / FwUpgradePage` |
| `GetAvailableIrCommands` | **RO** | Yes | `AccessOperator` | [deviceId] [loadId] [driverId] | `seawolf / IrPortLoad` |
| `GetComPortCap` | **RO** | Yes | `AccessOperator` | [deviceId] [loadId] | `seawolf / ComPortLoad` |
| `GetComPortSpec` | **RO** | Yes | `AccessOperator` | [deviceId] [loadId] | `seawolf / ComPortLoad` |
| `GetHomeKitSetupCode` | **RO** | Yes | `AccessAdministrator` | Execute infield provisioning | `seawolf / AppleHomeKitConsole` |
| `GetIrDriverId` | **RO** | Yes | `AccessOperator` | [deviceId] [loadId] [irFilePath] | `seawolf / IrPortLoad` |
| `GetMaximumRadSdkVersion` | **RO** | Yes | `AccessOperator` |  | `seawolf / ThirdPartyDriverManager` |
| `GetPathToIrDriver` | **RO** | Yes | `AccessOperator` | [deviceId] [loadId] [driverId] | `seawolf / IrPortLoad` |
| `GetRadCloudUrl` | **RO** | Yes | `AccessOperator` |  | `seawolf / RadCloudUrlCommandHelper` |
| `GetStandardIrCommands` | **RO** | Yes | `AccessOperator` | [deviceId] [loadId] [driverId] | `seawolf / IrPortLoad` |
| `GetStndCmdFrmIrCmd` | **RO** | Yes | `AccessOperator` | [deviceId] [loadId] [driverId] [command] | `seawolf / IrPortLoad` |
| `GetSystemInfo` | **RO** | No | `AccessProgrammer` |  | `seawolf / RestoreFailedHub` |
| `GetTvWebUrl` | **RO** | Yes | `AccessOperator` |  | `seawolf / TvProviderWebUrlCommandHelper` |
| `GracefulReboot` | **Destructive/Dangerous** | Yes | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `HdmdDisableMuteAux` | **Safe-Write** | Yes | `AccessOperator` | HdmdDisableMuteAux | `seawolf / HdMdBase` |
| `HEAPSHOT` | **RO** | Yes | `AccessOperator` | (undocumented internal) | `seawolf / DiagnosticProfiler` |
| `HeapShotOnReboot` | **Destructive/Dangerous** | No | `AccessOperator` | Toggles the nightly reboot to execute a HEAPSHOT. | `seawolf / EventManager` |
| `hkbridgelog` | **Safe-Write** | Yes | `AccessProgrammer` | Enable logging on the Bridge | `seawolf / AppleHomeKitConsole` |
| `hkcheckprovisiontype` | **RO** | Yes | `AccessAdministrator` | Checks how the unit is provisioned | `seawolf / AppleHomeKitConsole` |
| `hkdisable` | **Destructive/Dangerous** | Yes | `AccessAdministrator` | Disable HomeKit | `seawolf / AppleHomeKitConsole` |
| `hkenable` | **Safe-Write** | Yes | `AccessAdministrator` | Enable HomeKit | `seawolf / AppleHomeKitConsole` |
| `hkfactoryprovision` | **Destructive/Dangerous** | Yes | `AccessAdministrator` | Execute factory provisioning | `seawolf / AppleHomeKitConsole` |
| `hklist` | **RO** | Yes | `AccessProgrammer` | List HomeKit devices | `seawolf / AppleHomeKitConsole` |
| `HKRestore` | **Destructive/Dangerous** | Yes | `AccessAdministrator` | Restore bridge to default and remove all registered devices | `seawolf / AppleHomeKitConsole` |
| `hktargets` | **RO** | Yes | `AccessProgrammer` | Show remote target list | `seawolf / AppleHomeKitConsole` |
| `hkwipefactory` | **Destructive/Dangerous** | Yes | `AccessAdministrator` | WARNING!!! Wipes all HomeKit factory provisioning | `seawolf / AppleHomeKitConsole` |
| `ImportConfigFile` | **Destructive/Dangerous** | Yes | `AccessProgrammer` | Usage: ImportConfigFile [filename] | `seawolf / ConfigurationFileImporter` |
| `IsIrCommandAvailable` | **RO** | Yes | `AccessOperator` | [deviceId] [loadId] [driverId] [command] | `seawolf / IrPortLoad` |
| `LegacyCameraDiscovery` | **Safe-Write** | Yes | `AccessOperator` | Allow enabling or disable of Legacy ONVIF Camera Discovery | `seawolf / PyngDeviceManager` |
| `LightingRoomSceneOrder` | **Safe-Write** | Yes | `AccessProgrammer` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `ListImages` | **RO** | Yes | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `ListKeypadProg` | **RO** | Yes | `AccessOperator` | List keypads and retrieve programming summaries | `seawolf / SystemManager` |
| `ListMulticast` | **RO** | No | `AccessAdministrator` | Lists all multicast addresses used by this system. | `seawolf / MulticastAddressManager` |
| `LoadIrDriver` | **Destructive/Dangerous** | Yes | `AccessOperator` | [deviceId] [loadId] [irFilePath] | `seawolf / IrPortLoad` |
| `LoggerStats` | **RO** | Yes | `AccessOperator` |  | `Crestron.Seawolf.Utilities / SeawolfLogger` |
| `LoggingStatus` | **RO** | No | `AccessOperator` | Outputs logging control flags status | `Crestron.Seawolf.Utilities / SeawolfLogger` |
| `LogSize` | **RO** | No | `AccessOperator` | Gets the current size of the Log | `Crestron.Seawolf.Utilities / SeawolfLogger` |
| `LogSizeLimit` | **RO** | No | `AccessOperator` | LogSizeLimit <limit> sets the Log Size Limit to the value specified in MB. | `Crestron.Seawolf.Utilities / SeawolfLogger` |
| `MainThreadEntry` | **Safe-Write** | Yes | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `ManuallyDiscoverDevices` | **Safe-Write** | No | `AccessOperator` | Runs ethernet manual discovery workflow.Enter comma separated IP Addresses. | `seawolf / SeawolfConsoleCommandHelper` |
| `mediarouter` | **Safe-Write** | No | `AccessProgrammer` | Debugging commands for the media router | `media_subsystem / MediaRouter` |
| `MSO` | **Safe-Write** | Yes | `AccessOperator` | [subcommand] [parameters] | `seawolf / MediaSmartObjectManagerBase` |
| `MyCrestron` | **Safe-Write** | No | `AccessProgrammer` | Setup MyCrestron Domain & Password, and attempt to register system | `seawolf / MyCrestron` |
| `PollForModules` | **Safe-Write** | No | `AccessOperator` |  | `seawolf / SeawolfConsoleCommandHelper` |
| `Press` | **Safe-Write** | Yes | `AccessOperator` | [deviceId] [loadId] [driverId] [command] | `seawolf / IrPortLoad` |
| `PrintAuxScenes` | **RO** | No | `AccessOperator` |  | `seawolf / AuxiliaryDeviceManager` |
| `PrintDevicePrompts` | **RO** | Yes | `AccessProgrammer` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `PrintDevs` | **RO** | No | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `PrintTstatInfo` | **RO** | No | `AccessOperator` |  | `seawolf / ClimateManager` |
| `PrintTstatSensorsInfo` | **RO** | No | `AccessOperator` |  | `seawolf / ClimateManager` |
| `RadUiUpdate` | **Safe-Write** | Yes | `AccessOperator` |  | `seawolf / ThirdPartyDriverViewModel` |
| `RapTestFlagOff` | **Safe-Write** | Yes | `AccessProgrammer` | No Test Report file generated on import. | `seawolf / ConfigurationFileImporter` |
| `RapTestFlagOn` | **Safe-Write** | Yes | `AccessProgrammer` | Generates Test Report file on import. | `seawolf / ConfigurationFileImporter` |
| `RecallAuxScene` | **Safe-Write** | No | `AccessOperator` |  | `seawolf / AuxiliaryDeviceManager` |
| `RefreshSignals` | **Safe-Write** | No | `AccessOperator` |  | `seawolf / SeawolfConsoleCommandHelper` |
| `REGEXCACHECLEANUP` | **Safe-Write** | Yes | `AccessOperator` | (undocumented internal) | `seawolf / DiagnosticProfiler` |
| `Release` | **Safe-Write** | Yes | `AccessOperator` | [deviceId] [loadId] [driverId] | `seawolf / IrPortLoad` |
| `RemoteService` | **Safe-Write** | No | `AccessProgrammer` | Commands intended for the voice control interface | `seawolf / SessionManagerPyng` |
| `RemoveLoadFromRoom` | **Destructive/Dangerous** | Yes | `AccessProgrammer` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `RemoveRoomFromGroup` | **Destructive/Dangerous** | No | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `RenameRoom` | **Destructive/Dangerous** | No | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `RenameRoomGroup` | **Destructive/Dangerous** | No | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `RenameScene` | **Destructive/Dangerous** | Yes | `AccessProgrammer` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `ReRegisterDevice` | **Destructive/Dangerous** | Yes | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `ResetToFactoryDefaults` | **Destructive/Dangerous** | Yes | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `routediagnostic` | **RO** | No | `AccessProgrammer` | Turns on routing diagnostics | `media_subsystem / RouteDiagnostics` |
| `RunGC` | **Safe-Write** | Yes | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `ScheduleLogUpload` | **Safe-Write** | No | `AccessOperator` | Schedules a nightly log upload at midnight. | `seawolf / EventManager` |
| `ScheduleReboot` | **Destructive/Dangerous** | No | `AccessOperator` | Schedules a nightly reboot at a time specified using military time | `seawolf / EventManager` |
| `ScheduleTimes` | **RO** | No | `AccessOperator` |  | `seawolf / SystemManager` |
| `SeawolfLogger` | **Safe-Write** | No | `AccessProgrammer` | Turn SeawolfLogger on or off | `Crestron.Seawolf.Utilities / SeawolfLogger` |
| `SecurityDataDebug` | **Safe-Write** | Yes | `AccessProgrammer` | Enable or Disable Security System TX/RX console debugging | `seawolf / SeawolfConsoleCommandHelper` |
| `SecuritySystemEmulator` | **Safe-Write** | Yes | `AccessProgrammer` | Security System Emulator Commands | `seawolf / SecuritySystemDeviceConsole` |
| `SeeLights` | **RO** | No | `AccessOperator` |  | `seawolf / LightingManager` |
| `SendClaimReq` | **Safe-Write** | No | `AccessOperator` |  | `seawolf / NewCloud` |
| `SendComPortMessage` | **Safe-Write** | Yes | `AccessOperator` | [deviceId] [loadId] [message] | `seawolf / ComPortLoad` |
| `ServicePointInfo` | **RO** | Yes | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `SetCloudTimeout` | **Safe-Write** | Yes | `AccessProgrammer` |  | `seawolf / SeawolfConsoleCommandHelper` |
| `SetComPortSpec` | **Safe-Write** | Yes | `AccessOperator` | [deviceId] [loadId] | `seawolf / ComPortLoad` |
| `SetDealerEmail` | **Safe-Write** | No | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `SetDealerName` | **Safe-Write** | No | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `SetDealerPhone` | **Safe-Write** | No | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `SetHorizonCircadianMode` | **Safe-Write** | No | `AccessOperator` | Set all Horizon keypad backlight to circadian | `seawolf / SeawolfConsoleCommandHelper` |
| `SetHostName` | **Safe-Write** | No | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `SetHouseInformation` | **Destructive/Dangerous** | No | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `SetLatitude` | **Safe-Write** | No | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `SetLightRaiseLowerTime` | **Safe-Write** | No | `AccessOperator` | Adjust global raise/lower transition time | `seawolf / LightingManager` |
| `SetLoadCommand` | **Safe-Write** | No | `AccessAdministrator` | (undocumented internal) | `seawolf / SonosMediaDevice` |
| `SetLongitude` | **Safe-Write** | No | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `SetMaximumRadSdkVersion` | **Safe-Write** | Yes | `AccessOperator` |  | `seawolf / ThirdPartyDriverManager` |
| `SetNativeDaliMode` | **Safe-Write** | No | `AccessOperator` | Set Dali devices to use their native fade rates and times | `seawolf / SeawolfConsoleCommandHelper` |
| `SetRadCloudUrl` | **Safe-Write** | Yes | `AccessOperator` |  | `seawolf / RadCloudUrlCommandHelper` |
| `SetRebootThreshold` | **Destructive/Dangerous** | No | `AccessOperator` | Sets the nightly reboot threshold to the percentage specified. | `seawolf / EventManager` |
| `SetSecurePortNumber` | **Safe-Write** | Yes | `AccessOperator` | Sets port number for secure connections, returns current value if omitted. | `seawolf / SystemManager` |
| `SetShadeDirection` | **Safe-Write** | Yes | `AccessProgrammer` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `SetShadeTiltPosition` | **Safe-Write** | Yes | `AccessProgrammer` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `SetSystemName` | **Safe-Write** | No | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `SetTvWebUrl` | **Safe-Write** | Yes | `AccessOperator` |  | `seawolf / TvProviderWebUrlCommandHelper` |
| `SetUpdater` | **Safe-Write** | Yes | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `SkipFirmwareCheck` | **Safe-Write** | Yes | `AccessProgrammer` | Execute to skip the firmware check during system import. | `seawolf / FirstTimeSetupPage` |
| `SkipImportFwCheck` | **Safe-Write** | Yes | `AccessProgrammer` | Execute to skip the firmware before clearing the system for import. | `seawolf / InstallerSettingsHomePage` |
| `Sonos` | **Safe-Write** | No | `AccessProgrammer` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `SSLVerifyCrestronUser` | **Safe-Write** | No | `AccessOperator` |  | `seawolf / SeawolfConsoleCommandHelper` |
| `SSLVerifyUser` | **Safe-Write** | No | `AccessOperator` |  | `seawolf / SeawolfConsoleCommandHelper` |
| `StartProgAfterRouter` | **Safe-Write** | No | `AccessProgrammer` | Delay starting programs until Control Subnet router has been initialized | `Series3Extended / HardwareExtended` |
| `StartSystemRestore` | **Destructive/Dangerous** | No | `AccessProgrammer` |  | `seawolf / RestoreFailedHub` |
| `SubscribeToRx` | **Safe-Write** | Yes | `AccessOperator` | [deviceId] [loadId] | `seawolf / ComPortLoad` |
| `TestDevice` | **Safe-Write** | Yes | `AccessOperator` |  | `seawolf / SeawolfConsoleCommandHelper` |
| `TestFtp` | **Safe-Write** | Yes | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `TestGenericMessage` | **Safe-Write** | Yes | `AccessProgrammer` |  | `seawolf / DeploymentCodeValidator` |
| `TestTvProvider` | **Safe-Write** | Yes | `AccessOperator` |  | `seawolf / TvProviderWebClientTests` |
| `TestWatchdogFault` | **Destructive/Dangerous** | Yes | `AccessOperator` | (undocumented internal) | `seawolf / DiagnosticProfiler` |
| `TestWriteTime` | **Safe-Write** | Yes | `AccessOperator` |  | `seawolf / UIConfigurationManager` |
| `THREADSHOT` | **RO** | Yes | `AccessOperator` | (undocumented internal) | `seawolf / DiagnosticProfiler` |
| `Timing` | **Safe-Write** | Yes | `AccessProgrammer` |  | `seawolf / SeawolfConsoleCommandHelper` |
| `ToggleIntesis` | **Safe-Write** | No | `AccessAdministrator` | ToggleIntesis | `seawolf / BACnetClimateManager` |
| `UnloadAllIrDrivers` | **Destructive/Dangerous** | Yes | `AccessOperator` | [deviceId] [loadId] | `seawolf / IrPortLoad` |
| `UnloadIrDriver` | **Destructive/Dangerous** | Yes | `AccessOperator` | [deviceId] [loadId] [driverId] | `seawolf / IrPortLoad` |
| `UpdateReleaseLevel` | **Safe-Write** | No | `AccessOperator` | Modify the Update Release Level | `seawolf / SeawolfConsoleCommandHelper` |
| `UseBetaDashboard` | **Destructive/Dangerous** | Yes | `AccessOperator` | Set the system to use the Beta Dashboard | `seawolf / SeawolfConsoleCommandHelper` |
| `UserAccountManager` | **Safe-Write** | Yes | `AccessAdministrator` | (undocumented internal) | `seawolf / UserAccountManager` |
| `UserComment` | **Safe-Write** | Yes | `AccessOperator` | Add a user comment to the Activity log. | `seawolf / RuntimeLoggerFactory` |
| `UseReleasedDashboard` | **Safe-Write** | Yes | `AccessOperator` | Set the system to use the Released Dashboard | `seawolf / SeawolfConsoleCommandHelper` |
| `ValidateCode` | **RO** | Yes | `AccessProgrammer` |  | `seawolf / DeploymentCodeValidator` |
| `ValidateConfigFile` | **RO** | Yes | `AccessProgrammer` | Usage: ValidateConfigFile [filename] | `seawolf / ConfigurationFileValidator` |
| `VerboseLocalRad` | **RO** | Yes | `AccessOperator` |  | `seawolf / LocalRadProvider` |
| `WriteAllConfigFiles` | **Safe-Write** | No | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |
| `WritePendingConfigFiles` | **Safe-Write** | No | `AccessOperator` | (undocumented internal) | `seawolf / SeawolfConsoleCommandHelper` |

---

## 6. Hidden Legacy Debug Logger Toggles (`CH Logger 1stGen <Name>` — 102 Commands)

> Every `ConsoleDebugStoredState` & `DebugDataStoreConsoleCommandManager.CreateLogger(...)` registers a **hidden** (`bIsCommandHidden: true`) top-level console command that also mounts under `CH Logger 1stGen <Name>` (`GetLevel` / `SetLevel`).
> Safety: **`RO`** with no args (prints current level), **`Safe-Write`** with `<Off|Error|Warning|Info|Debug|Trace>` arg (persists to CrestronDataStore).

| Command | Description | Provenance |
|---|---|---|
| `ActionStep` | Programming step logging | `seawolf / ActionStep` |
| `AdvancedScene` | Debugging for advanced scene button programming | `seawolf / AdvancedSceneButton` |
| `AssignDevicesPage` | Debugging assign devices page | `seawolf / AssignDevicesPage` |
| `AtcAudioNetCard` | Information specific to debugging | `seawolf / AtcAudioNetCard` |
| `AuthenticationTimer` | Authentication of currently user logged in and timer tracking. | `seawolf / MainUiLogic` |
| `AutoModeScene` | Debugging of AutoModeScene | `seawolf / AutoModeScene` |
| `BACnetUIMultistate` | Behind the scenes logging for BACnet | `seawolf / BacnetThermostatModeMultistate` |
| `BuildHouse` | Logging for the Build House page where rooms are added and configured | `seawolf / BuildHousePage` |
| `Button` | Debugging of Button | `seawolf / Button` |
| `ButtonProgram` | Logger for Button Program Model | `seawolf / ButtonProgram` |
| `ButtonProgrammingUILog` | Logger for Button Programming UI | `seawolf / ButtonProgrammingUILogic` |
| `CachedViewModels` | Media config view models | `seawolf / ViewModelCacheBase` |
| `CentrackAMFMBase` | Information specific to debugging | `seawolf / CentrackAMFMBase` |
| `CenTrackAMTuner` | Information specific to debugging | `seawolf / CenTrackAMTuner` |
| `CenTrackAudioNetTunerBa` | Information specific to debugging | `seawolf / CenTrackAudioNetTunerBase` |
| `CenTrackFMTuner` | Information specific to debugging | `seawolf / CenTrackFMTuner` |
| `CenTrackMediaTunerBase` | Information specific to debugging | `seawolf / CenTrackMediaTunerBase` |
| `CenTrackSourceBase` | Information specific to debugging | `seawolf / CenTrackSourceBase` |
| `CenTrackXMTuner` | Information specific to debugging | `seawolf / CenTrackXMTuner` |
| `CircadianModeLogger` | Information specific to debugging the Circadian Mode Bridge & Circadian Mode Monitor | `seawolf / CircadianModeBridge` |
| `ClimateLogger` | Information specific to debugging Climate Subsystem | `seawolf / ClimateDevice` |
| `CloudInterface` | Debug cloud interface | `seawolf / CloudInterface` |
| `CloudPage` | Debugging of MyCrestron Services page | `seawolf / CloudPage` |
| `crpcClientDebug` | Prints debugs relating to outgoing CRPC connections | `seawolf / DebugDataStoreConsoleCommandManager` |
| `crpcDebug` | Prints debugs relating to CRPC | `seawolf / DebugDataStoreConsoleCommandManager` |
| `debugaudio` | Prints debugs relating to audio devices, like which provider was selected on a source | `seawolf / DebugDataStoreConsoleCommandManager` |
| `debugaudioroutes` | Prints audio routing information when MediaRoomProvider changes | `seawolf / DebugDataStoreConsoleCommandManager` |
| `debugaudiotransports` | Prints debugs relating to audio transports | `seawolf / DebugDataStoreConsoleCommandManager` |
| `debugautoupdate` | Prints Device Firmware AutoUpdate related debugs | `seawolf / DebugDataStoreConsoleCommandManager` |
| `debugClwDimuex` | Information specific to CLW-DIMUEX debugging. | `seawolf / DimuexLightingLoad` |
| `debugCm2Keypad` | Information specific to Cm2 keypad debugging. | `seawolf / Cm2AuxKeypad` |
| `debugcrpcerrorlog` | Turns on the loggings of CRPC errors | `seawolf / DebugDataStoreConsoleCommandManager` |
| `debugcrpcrouting` | Prints audio CRPC routing information | `seawolf / DebugDataStoreConsoleCommandManager` |
| `debugEthernetManager` | Prints debugs as Ethernet devices are being added to system | `seawolf / DebugDataStoreConsoleCommandManager` |
| `debugHorizonKeypad` | Information specific to Horizon keypad debugging. | `seawolf / HZ_DimmerSwitch` |
| `debugsystemconfig` | Prints all the system level configuration changes and user/installer activities | `seawolf / DebugDataStoreConsoleCommandManager` |
| `debugsystemimport` | Prints debugs relating to deployment code verification and POT import | `seawolf / DebugDataStoreConsoleCommandManager` |
| `DeviceCommissioning` | Information about device discovery and connection configuration. | `seawolf / DeviceCommissioningLogger` |
| `DeviceUpdateManager` | Logging for DeviceUpdateManager | `seawolf / DeviceUpdateManager` |
| `DiagnosticsPage` | Logging for diagnostics page functionality. | `seawolf / DiagnosticsPage` |
| `DIN-DALI-2` | Logging for the DIN-DALI-2 device. | `seawolf / DinDali2Gateway` |
| `DmMdBaseDevice` | Information specific to debugging | `seawolf / DmMdBaseDevice` |
| `DoorLockLogger` | Information specific to debugging DoorLock Subsystem | `seawolf / DoorLockDevice` |
| `DoorsLogger` | Information specific to debugging doors Subsystem | `seawolf / HouseAccessControlDevice` |
| `FanButton` | Debugging of FanButton | `seawolf / FanButton` |
| `FileDeleteData` | Structure supporting file deletes | `seawolf / FileDeleteData` |
| `FinalizerDebugLogger` | Debugging for instance finalizers | `seawolf / SystemManager` |
| `FirstTimeSetupPage` | Debugging relating to FirstTimeSetupPage | `seawolf / FirstTimeSetupPage` |
| `INET_IOEX_IRCOM` | Debugging log for INET_IOEX_IRCOM devices. | `seawolf / INET_IOEX_IRCOM` |
| `INETS-IOEX-DOOR-BATT` | Debugging log for INETS-IOEX-DOOR-BATT devices. | `seawolf / INETS_IOEX_DOOR_BATT` |
| `InterruptsLogger` | Information specific to debugging the Interrupts Bridge & Interrupts Monitor | `seawolf / InterruptsBridge` |
| `Keypad` | Logger for Keypads | `seawolf / Keypad` |
| `KeypadCapabilitySetting` | Logger for KeypadCapabilitySettings | `seawolf / KeypadCapabilitySettings` |
| `LightFixture` | Debugging of LightFixture | `seawolf / LightFixture` |
| `LightGroup` | Debugging of LightGroup | `seawolf / LightGroup` |
| `LightingLoad` | Debugging of LightingLoad | `seawolf / LightingLoad` |
| `LightingLoadButton` | Debugging of LightingLoadButton | `seawolf / LightingLoadButton` |
| `LightingRoom` | LightingRoom debugging information | `seawolf / LightingRoom` |
| `LightingScene` | Debugging of LightingScene | `seawolf / LightingScene` |
| `LightsLogger` | Information specific to debugging Lights Subsystem | `seawolf / LightingDevice` |
| `LutronDeviceManager` | Prints debugs relating to Lutron | `seawolf / LutronDeviceManager` |
| `LutronLightingScene` | Debugging of LutronLightingScene | `seawolf / LutronLightingScene` |
| `LutronShadeScene` | Debugging of LutronShadeScene | `seawolf / LutronShadeScene` |
| `MediaConfigViewModels` | Media config view models | `seawolf / DisposableViewModelBase` |
| `MediaConVMCache` | Media connector config view models | `seawolf / MediaConnectorViewModelCache` |
| `MediaProgrammingFunc` | Debugging log for Media programming Function. | `seawolf / MediaProgrammingFunction` |
| `MediaSmartObjectLog` | Debugging log for all Media Smart Objects and Media Smart Object Managers. | `seawolf / MediaSmartObjectFoundation` |
| `MediaSmartObjectSrcUpd` | Debug MediaSmartObjectSourceUpdate | `seawolf / MediaSmartObjectSourceUpdate` |
| `MediaSourceCmdCtrl` | Information specific to the sending of SourceCommands to a media source. | `seawolf / MediaSourceCommandController` |
| `MediaZoneFuncCtrl` | Debugging log for all Media Zone Function Controller. | `seawolf / MediaZoneFunctionController` |
| `MergedLightingScene` | Debugging of MergedLightingScene | `seawolf / MergedLightingScene` |
| `MergedScene` | Debugging of MergedScene | `seawolf / MergedScene` |
| `MotorControllerLoadBase` | Information specific to debugging MotorControllerLoadBase | `seawolf / MotorControllerLoadBase` |
| `NVXLogger` | Information specific to DM-NVX device debugging. | `seawolf / DmNvx350CDevice` |
| `PairDevices` | Debugging for discovering and pairing devices | `seawolf / PairDevicesViewModelBase` |
| `PairDigitalLightingDevi` | Debugging for discovering and pairing digital lighting devices | `seawolf / DigitalLightingGatewayUnassignedElementsViewModel` |
| `PhoenixDevMgrLogger` | Information specific to debugging PhoenixDeviceManager | `seawolf / PhoenixDeviceManager` |
| `PrintDebugCameras` | Prints debugs relating to ONVIF cameras | `seawolf / DebugDataStoreConsoleCommandManager` |
| `PrintDebugSSHClient` | Prints debugs relating to TCPClientForCommandsOnly class | `seawolf / DebugDataStoreConsoleCommandManager` |
| `PrintDebugTCPClient` | Prints debugs relating to TCPClientForCommandsOnly class | `seawolf / DebugDataStoreConsoleCommandManager` |
| `PrintDebugTswPanels` | Prints TSW panel device extender events and AutoUpdate related events | `seawolf / DebugDataStoreConsoleCommandManager` |
| `PrintDebugUtilitiesTCP` | Prints debugs relating to TCPClientConnection class | `seawolf / DebugDataStoreConsoleCommandManager` |
| `ProgramUpdater` | Debug new Pyng program downloads | `seawolf / ProgramUpdaterBase` |
| `PyngInfoProvider` | PyngInfoProvider logging | `seawolf / PyngInfoProvider` |
| `RadDeviceCloudConfigVie` | RAD Cloud Device log | `seawolf / RadDeviceCloudConfigViewModel` |
| `RadDeviceCrestronConnec` | RAD Crestron Connected Device log | `seawolf / RadDeviceCrestronConnectedConfigViewModel` |
| `RadDeviceIPServerConfig` | RAD TCP/IP Server Device log | `seawolf / RadDeviceIPServerConfigViewModel` |
| `RadDeviceTcpClientConfi` | RAD TCP/IP Client Device log | `seawolf / RadDeviceTcpClientConfigViewModel` |
| `RpcClimateHelperMethods` | Information specific to debugging RpcClimateHelperMethods | `seawolf / RpcClimateHelperMethods` |
| `ShadeLoadButton` | Debugging of ShadeLoadButton | `seawolf / ShadeLoadButton` |
| `ShadeRoom` | ShadeRoom debugging information | `seawolf / ShadeRoom` |
| `ShadeScene` | Debugging of ShadeScene | `seawolf / ShadeScene` |
| `ShadeSceneBase` | Debugging of ShadeSceneBase | `seawolf / ShadeSceneBase` |
| `sonosdebug` | Prints debugs relating to Sonos | `seawolf / SonosDeviceManager` |
| `StandaloneUpgrade` | Logger for all standalone upgrades | `seawolf / UpgradeManager` |
| `text` | Information specific to debugging | `seawolf / MediaDeviceUtilities` |
| `ThirdPartyCresnetDevice` | Logger for ThirdPartyCresnetDeviceLibrary and C2N_CONNECTED_CHIP keypads | `seawolf / ThirdPartyCresnetDeviceLibrary` |
| `TSRRemote` | Information about remote buttons and voice commands. | `seawolf / TsrRemote` |
| `TunableLightingConfigur` | Debugging of TunableLightingConfigurationSettingsManagerAggregator | `seawolf / TunableLightingConfigurationSettingsManagerAggregator` |
| `UnassignedEthernetList` | Debugging devices in the unassigned ethernet list | `seawolf / UnassignedEthernetList` |
| `UserManagement` | Information specific to debugging | `seawolf / UserAccountManager` |
| `ValidateAdminAccess` | Validates Administrator access logger. | `seawolf / InputValidationWithAdminAccess` |

---

---

## 7. High-Risk Hidden / Destructive Commands & Non-Console Equivalents

### Critical Hidden / Destructive C-Wolf Commands (Never Run Casually)

- **System & Factory:** `ResetToFactoryDefaults`, `GracefulReboot`, `CH ControlSystem Shutdown`, `TestWatchdogFault`, `StartSystemRestore`, `CancelReboot`, `ScheduleReboot`, `SetRebootThreshold`, `HeapShotOnReboot`, `UseBetaDashboard`
- **Config / Database Erasure:** `CH Import ClearDevices`, `CH Import EraseConfig`, `CH Import ImportConfigFile`, `DeleteAllScenes`, `DeleteAllUserImages`, `DeleteRoom`, `DeleteRoomGroup`, `CH Schedule DeleteAll`
- **HomeKit / Security:** `hkwipefactory`, `HKRestore`, `hkdisable`, `hkfactoryprovision`, `CrpcUnsecuredPort`, `CH RPC House ClearGlobalPincode`
- **Gateways / Drivers / Hardware:** `CH Gateway Cresnet Reboot`, `PowerCycleBranch`, `RebootChildDevice`, `CH Gateway Wireless Reboot`, `CH Devices ColdSwap Add`, `CH Devices ColdSwap Revert`, `CH Power RebootableDevices RebootDevice`, `CH Features <DevSwitch>`

### Non-Console Equivalents & Verified Myths

- **Backups / Restore:** Managed via CWS v2 (`cp.processorBackupRestore:*`), Configure Pro, or myCrestron RMS (there is no `CH Backup` command — live `CH Backup -help` returns `Error: Invalid command: Backup`).
- **Bare-Metal Factory Reset / OOBE Re-entry (CP4-R / MC4-R):** No `oobe` console command exists; press physical **HW-R**, then press **SW-R 5 times** (<1s apart) within ~1s to reimage back to OOBE (5–15 min).
- **Non-existent top-level commands:** `CWOLF`, `CHDIAG`, `OOBE`, `WEBDRIVER`, `APP00`, `CH Backup`, `CH Climate`, `CH Discovery`, `CH Lights`, `CH Network`, `CH Rooms`, `CH Scenes`, `CH Shades` all fail as invalid commands.
- **Live `CH Features` additions observed on CP4-R `4.012.0194`:** `ChomeMcpServer`, `CycleWindowingAudio`, `EntitySchemaSupport`, `MicrophoneSupport`, `UpdateCommonUsername` (in addition to the 70 decompiled switches above).
