# CWS v2 Policy, Confirmations & Configure Pro Handoff

## 1. Access Model (Standalone AI Access Popup + 24h Sliding Auto-Relock)

InfinityBridge enforces `effectiveAiReadOnly = ai_read_only || ai_writable_until IS NULL || ai_writable_until <= NOW()` per project, scoped strictly to **`ibk_` API-key / MCP / Proxy AI clients** (human Cloud UI sessions remain unaffected):

- **Read-only (`true`)**: allows `ib_cws_read`, `ib_webdriver_read`, `ib_files_read`, `ib_remote_read`, `ib_diagnostics(action="console")` safe queries (incl. `IPT -P:<slot>`), and `ib_fleet_read`. Rejects every mutation (including `ib_remote_write`) with `403 project_ai_read_only`.
- **Writable (`false`)**: enables direct mutations and operational console commands for up to a **24h sliding window** (each successful MCP write slides `ai_writable_until` forward to `NOW() + 24h`, debounced 15 min; idle projects auto-relock). Cloud (`PATCH /api/projects/{id}`) blocks `ibk_` AI clients from modifying `ai_read_only` in **either** direction (`403 project_ai_read_only` — AI clients cannot lock or unlock); an interactive human `owner`/`admin` toggles AI access exclusively via the **Standalone AI Access Popup** (removed from Project Settings) in Cloud UI (project header pill / sidebar row) or Proxy GPUI `v0.2.25` (project header pill) for `1..1440` min (max `24h`).

## 2. Denylist Architecture

Instead of allowlisting individual endpoints, ~700 `cp.*` and `thermostat:*` commands are allowed by default when the project is effectively writable, subject to:
1. If `homeOsVersion` is explicitly passed for a gated command, it must satisfy `>= 4.12.0` (`403 home_os_version_unsupported` otherwise; `degradeToConfigurePro` defaults to `false`).
2. `body` must be a JSON object (stringified JSON rejected) and `command` vs `body.CommandName` must match (`400 cws_command_mismatch` if unequal; `400 cws_command_required` if neither supplied).
3. **17 confirmation-required commands** require explicit `confirm: true` + exact `confirmCommand` match (case-insensitive).
4. **4 permanently forbidden command categories** are hard-denied forever, even with `confirm: true`.

## 3. Confirmation-Required Commands (17 Total)

Authoritative source: InfinityBridge Cloud's server-side CWS policy catalog (`CWS_CONFIRMATION_REQUIRED`). Calling any of these without `confirm: true` and an exact `confirmCommand` returns `403 cws_confirmation_required` with `requiredConfirmCommand`.

| Command Key | Category | Pre-Execution Checklist |
|---|---|---|
| `cp.processorSoftwareUpdate:beginSoftwareDownload` | OS / firmware | Confirm user intent + target model/version |
| `cp.processorSoftwareUpdate:beginSoftwareUpdate` | OS / firmware | Take backup (`beginBackupOperation`) + user approval for downtime/reboot |
| `cp.processorAutoUpdate:beginUpdateConnectedDevices` | Connected FW | Confirm affected devices + user approval for outage window |
| `cp.processorAutoUpdate:beginUpdateManagedDevices` | Managed FW | Confirm affected devices + user approval for outage window |
| `cp.platformController:removeDevice` | Topology | Verify device ID & dependent scenes/programming + backup + user approval |
| `cp.processorBackupRestore:beginConfigurationRestore` | Restore | Confirm exact backup name + warn that current config is overwritten |
| `cp.processorNetwork:beginUpdateNetworkProperties` | Network | Confirm IP/DHCP/VLAN values to avoid processor lockout |
| `cp.processorDeploy:importDeployCode` | Deploy code | Confirm user intent + target project |
| `cp.processorSystemControl:beginAppleHomeKitPairing` | HomeKit | Confirm user ready for pairing flow |
| `cp.processorSystemControl:appleHomeKitRemovePairing` | HomeKit | Confirm removal breaks Apple Home automation |
| `cp.processorSystemControl:beginVoiceControlEnable` | Voice | Confirm target cloud account/service |
| `cp.processorSystemControl:beginVoiceControlDisable` | Voice | Confirm disabling voice control |
| `cp.processorSystemControl:beginVoiceControlUnregister` | Voice | Confirm unregistering processor from voice service |
| `cp.programming:deleteAllSequenceSteps` | Bulk delete | Confirm exact sequence ID + backup |
| `cp.scheduler:deleteAllEvents` | Bulk delete | Confirm wiping all scheduled events + backup |
| `cp.processorOperations:beginReboot` | Reboot | Confirm brief outage window |
| `rebootController:reboot` | Reboot | Confirm brief outage window (on `controlSystem` device, e.g. `52001`) |

### Confirmation Call Shape
```json
{
  "pid": "<processor-uuid>",
  "method": "POST",
  "path": "/cws/api/v2/Devices/52001/Command",
  "command": "rebootController:reboot",
  "confirm": true,
  "confirmCommand": "rebootController:reboot",
  "body": { "commandName": "rebootController:reboot", "parameters": {} }
}
```
Always obtain explicit user confirmation in the conversation **before** setting `confirm: true`.

## 4. Permanently Forbidden Commands (`403 cws_permanently_forbidden`)

Never allowed via MCP (even with `confirm: true`):
- `cp.processorOperations:beginFactoryReset`
- Any non-GET `cp.userAccounts:*` command (`createAccount`, `deleteAccount`, `setAccountPassword`, `setCommonDevicePassword`, `beginSetPasswordOnDevices`, `setGlobalPincode`, `clearGlobalPincode`, etc.)
- `cp.processorSystemControl:updateWebAuthenticationToken`
- `cp.processorKeypadEngravingOrdering:submitOrder` (paid engraving orders)

Console factory wipes (`RESTORE`, `INITIALIZE`, `FORMAT`, `BETACLEANUP`, `DEL`, password/SSL commands) are likewise permanently blocked on `ib_console_write`.

## 5. When to Handoff to Desktop Configure Pro

Call `ib_configure_pro_open(pid="<uuid>")` (opens loopback tunnel and reloads AddressBook `:43127`) when:
- A task requires a permanently forbidden CWS command (`userAccounts`, `updateWebAuthenticationToken`, `submitOrder`, factory reset).
- Target processor runs uncertified Home OS `< 4.12.0` and requires gated writes.
- A visual Configure Pro workflow (e.g. engraving layout, complex HomeKit QR setup, or undocumented binary upload) has no verified CWS DTO.
