# Crestron Home OOBE & Initial Commissioning Contract

Sanitized, generic reference for Crestron Home OS `4.12+` / Configure Pro `4.12+` out-of-box setup (OOBE) and initial device provisioning. Includes exact endpoint paths, `CommandName` values, call order, DTO schemas, validation rules, and post-setup readbacks.

> **Security boundary:** This document contains only generic placeholder values. Never store or log real passwords, `Crestron-RestAPI-AuthKey` headers, `WebApiSettings.AuthenticationToken`, `MyCrestronRegistrationKey`, or `securityToken` values. All mutating `cp.userAccounts:*` commands, `cp.processorOperations:beginFactoryReset`, `cp.processorSystemControl:updateWebAuthenticationToken`, and `cp.processorKeypadEngravingOrdering:submitOrder` are **permanently forbidden** via InfinityBridge MCP (`403 cws_permanently_forbidden`). Apply OOBE account/password defaults only via desktop Configure Pro, InfinityBridge Proxy (authenticated human `owner`/`admin` session), or audited org provisioning workflows.

## 1. Exact OOBE Call Order

1. **Initial Administrator Account (SSH `:22`, pre-CWS)** — only on a factory-fresh processor where no local admin exists.
2. **Authenticate CWS v2 & WSS `:49000`** — `POST /cws/api/v2/login` -> `Crestron-RestAPI-AuthKey` header; WSS `:49000` auth frame -> `RestV2Token`.
3. **Discover `controlSystem` Device ID** — `GET /cws/api/v2/Devices?UxCategories=cp.deviceUxCategory:controlSystem&IncludeProperties=true&IncludeCommands=true`. Always discover dynamically (commonly `52001`).
4. **Timezone / Date & Region (optional, executed first by Configure Pro)** — `cp.processorDateAndRegion:getTimeZoneInfo` -> `cp.processorDateAndRegion:setProperties`.
5. **Privacy Agreement & System / Dealer Information** (exact Configure Pro wizard order):
   1. `cp.processorInformation:setAgreementAccepted`
   2. `cp.processorInformation:setSystemName`
   3. `cp.processorInformation:setDealerName`
   4. `cp.processorInformation:setDealerEmailAddress`
   5. `cp.processorInformation:setDealerPhoneNumber`
   - Optional privacy setting: `cp.processorInformation:setMyCrestronCollectionState`
6. **Common Device Password (`chdevice`)**:
   1. `cp.userAccounts:createAccount` (when `chdevice` is absent from `cp.userAccounts:users`) OR `cp.userAccounts:setAccountPassword` (when present; returns `Result: "<securityToken>"`).
   2. `cp.userAccounts:beginSetPasswordOnDevices` with the returned `securityToken` to propagate to attached devices (monitor WSS `cp.userAccounts:setCommonDevicePasswordStatusChanged`).
7. **User Interface Password (`clientdevice`)** (and optional `advanceduser` / `globalPincode`):
   - `cp.userAccounts:createAccount` or `cp.userAccounts:setAccountPassword` with `userName: "clientdevice"`.
   - Optional: `cp.userAccounts:setGlobalPincode` / `clearGlobalPincode`.
8. **Network Properties (optional; triggers reboot)** — `cp.processorNetwork:beginUpdateNetworkProperties`.
9. **Post-Setup Readback** — `GET /cws/api/v2/Devices/{controlSystemId}?IncludeProperties=true&IncludeCommands=true`.

> **Critical path rule:** Always use singular **`/cws/api/v2/Devices/{controlSystemId}/Command`** — plural `/Commands` silently falls through to HTTP `200` with `ServerVersionInfo`.

## 2. Endpoint, Command & DTO Reference

| Step | Transport / Path | Method | `CommandName` / Prompt | Payload / Fields | Notes |
|---|---|---|---|---|---|
| (a) Initial Admin | SSH `:22` (or HTTPS `:443` fallback) | Interactive shell / `POST /Device/Authentication` | Login `crestron` / `""` (SSH) or `GET /` (`TRACKID` cookie) -> `POST /Device/Authentication` (HTTPS) | SSH prompts: `Please create a local administrator account.`, `Username: `, `Password: `, `Verify password: ` -> `An administrator account was successfully created.` | Errors: `Passwords entered don't match.`, `not adhering to the password rules`. Skip if target `(user, pass)` already connects. Use HTTPS `:443` (`GET /` for `TRACKID` cookie -> `POST /Device/Authentication`) if SSH `:22` is rate-limited on a fresh factory-reset device. |
| Auth | `/cws/api/v2/login` | `POST` | — | `{ "Username": "<admin>", "Password": "<redacted>" }` | Returns `Crestron-RestAPI-AuthKey` header. `GET /cws/api/v2/login` rotates token (refresh at ~80% lifetime). |
| Discover | `/cws/api/v2/Devices?UxCategories=cp.deviceUxCategory:controlSystem&IncludeProperties=true&IncludeCommands=true` | `GET` | — | Query parameters | Returns dictionary keyed by stringified device ID (`Dictionary<int, DeviceDto>`). |
| (e-1a) Timezone list | `/cws/api/v2/Devices/{csId}/Command` | `POST` | `cp.processorDateAndRegion:getTimeZoneInfo` | `{}` | Returns `TimeZoneInfoDto[]` (`Id`, `Name`, `OffsetDescription`, `Offset`). |
| (e-1b) Date & Region | `/cws/api/v2/Devices/{csId}/Command` | `POST` | `cp.processorDateAndRegion:setProperties` | `{ "isoDate": "", "timeZoneId": 14, "latitude": 0.0, "longitude": 0.0, "startOfMorning": "07:00:00", "startOfDay": "00:00:00", "startOfEvening": "00:00:00", "startOfNight": "23:00:00" }` | `isoDate` is `""` when unchanged, else `" " + utcIso8601`. Resolve the project's IANA `timezone` dynamically against live `getTimeZoneInfo` `Offset` values (see pitfalls below). |
| (d-1) Legal/Privacy | `/cws/api/v2/Devices/{csId}/Command` | `POST` | `cp.processorInformation:setAgreementAccepted` | `{ "accepted": true }` | Required to complete OOBE wizard. |
| (d-2) System Name | `/cws/api/v2/Devices/{csId}/Command` | `POST` | `cp.processorInformation:setSystemName` | `{ "sysName": "Example Residence" }` | Required; max `32` chars, ASCII-only, no disallowed chars. |
| (d-3) Dealer Name | `/cws/api/v2/Devices/{csId}/Command` | `POST` | `cp.processorInformation:setDealerName` | `{ "dealerName": "Acme Integration Ltd" }` | Required; max `62` chars (trimmed). |
| (d-4) Dealer Email | `/cws/api/v2/Devices/{csId}/Command` | `POST` | `cp.processorInformation:setDealerEmailAddress` | `{ "dealerEmail": "support@example.com" }` | Required; max `62` chars, valid email, no disallowed chars. |
| (d-5) Dealer Phone | `/cws/api/v2/Devices/{csId}/Command` | `POST` | `cp.processorInformation:setDealerPhoneNumber` | `{ "dealerPhone": "+15550100123" }` | Required; max `32` chars, matches phone regex below. |
| (d-opt) Telemetry | `/cws/api/v2/Devices/{csId}/Command` | `POST` | `cp.processorInformation:setMyCrestronCollectionState` | `{ "enabled": true }` | Optional privacy setting. |
| (b-1) Create `chdevice` | `/cws/api/v2/Devices/{csId}/Command` | `POST` | `cp.userAccounts:createAccount` | `{ "adminName": "<admin>", "adminPassword": "<redacted>", "userName": "chdevice", "newUserPassword": "<redacted>" }` | When `chdevice` is absent from `cp.userAccounts:users`. |
| (b-2) Update `chdevice` | `/cws/api/v2/Devices/{csId}/Command` | `POST` | `cp.userAccounts:setAccountPassword` | `{ "adminName": "<admin>", "adminPassword": "<redacted>", "userName": "chdevice", "newUserPassword": "<redacted>" }` | Returns `Result: "<securityToken>"` for `beginSetPasswordOnDevices`. |
| (b-3) Push `chdevice` | `/cws/api/v2/Devices/{csId}/Command` | `POST` | `cp.userAccounts:beginSetPasswordOnDevices` | `{ "adminName": "<admin>", "adminPassword": "<redacted>", "newUserPassword": "<redacted>", "securityToken": "<redacted>" }` | Emits WSS `cp.userAccounts:setCommonDevicePasswordStatusChanged` (`ProcessStatus`: `Started(0)\|InProgress(1)\|Ended(2)`). |
| (c-1) UI Password | `/cws/api/v2/Devices/{csId}/Command` | `POST` | `cp.userAccounts:createAccount` / `setAccountPassword` | `{ "adminName": "<admin>", "adminPassword": "<redacted>", "userName": "clientdevice", "newUserPassword": "<redacted>" }` | Account name for User Interface password is `"clientdevice"`. Optional `"advanceduser"` uses the same signature. |
| (c-2) Global PIN (opt) | `/cws/api/v2/Devices/{csId}/Command` | `POST` | `cp.userAccounts:setGlobalPincode` | `{ "adminName": "<admin>", "adminPassword": "<redacted>", "pinCode": "<6-digits>" }` | Clear with `cp.userAccounts:clearGlobalPincode` (`adminName`, `adminPassword`). |
| (c-3) Delete Account | `/cws/api/v2/Devices/{csId}/Command` | `POST` | `cp.userAccounts:deleteAccount` | `{ "adminName": "<admin>", "adminPassword": "<redacted>", "userName": "<name>" }` | Used when disabling `advanceduser` / `clientdevice` / `chdevice`. |
| (e-2) Network | `/cws/api/v2/Devices/{csId}/Command` | `POST` | `cp.processorNetwork:beginUpdateNetworkProperties` | `{ "dhcpEnabled": true, "hostname": "CP4-R-000000000000", "domain": "localdomain", "useIpAddressInIpTable": false, "servicePorts": { "SecureWebPort": 443, "SecureChangeEventPort": 49000, "SecureLocalConnectionPort": 50001, "LegacyConnectionEnabled": false }, "initiateReboot": true, "staticIpv4Settings": null }` | For static IPv4, pass `{ "Ipv4Address", "SubnetMask", "DefaultRouter" }`. Triggers reboot; emits `cp.processorNetwork:networkSettingsApplied`. |

### Verified OS `4.12+` Live Commissioning Pitfalls

1. **Dynamic IANA timezone resolution vs. corrupted `getTimeZoneInfo` entries**: Prefer a project-defined IANA timezone (with org default fallback) and match it dynamically against the live `Offset` returned by `cp.processorDateAndRegion:getTimeZoneInfo`. Do not rely solely on a hardcoded numeric `timeZoneId` — some firmware builds return a corrupted offset (e.g. `-12:00:00`) for certain Southern-Hemisphere DST zones, causing `422 ConflictingLocationInformation` when paired with real coordinates.
   - **Console fallback (preserves DST rules):** When the preferred zone has a corrupted live `Offset` (>90 min divergence from expected IANA UTC offset) or `setProperties` returns `422`, apply it over the processor console using strictly formatted `TIMEZONE <NNN>` (zero-padded 3-digit zone ID, e.g. `TIMEZONE 020`) followed by `LOCATION -LAT:<lat> -LON:<lon>` (invariant decimal bounds `lat -90..90`, `lon -180..180`), then read back `GET /cws/api/v2/Devices/{csId}?IncludeProperties=true` to confirm `CrestronTimeZoneId`, coordinates, local clock, and sunrise/sunset.
   - **CWS-only fallback (seasonal):** If console access is unavailable or fails, fall back to the closest live offset-matched CWS entry (<=90 min divergence) and note that non-DST substitutes drift by 1 hour across seasonal DST transitions.
2. **Clock jump invalidates CWS JWT (`401` -> mandatory re-login)**: Updating `isoDate` on a fresh device whose clock starts at epoch (`1970-01-01` -> current UTC) immediately expires the active CWS session token. Re-authenticate via `POST /cws/api/v2/login` immediately whenever the next CWS request returns HTTP `401` after `setProperties`.
3. **HTTPS `:443` first-boot admin fallback when SSH `:22` is rate-limited**: Freshly factory-reset devices may temporarily rate-limit SSH `:22`. Complete first-boot admin creation over HTTPS `:443` by fetching `GET /` (capturing the `TRACKID` cookie) and submitting `POST /Device/Authentication`.
4. **Driver commissioning room & `name` requirements**: `cp.platformDriverController:commissionDevice` requires an explicit `name` field and rejects `Whole House` (`locationId: 1001`). Always assign commissioned utility drivers to a dedicated room (for example, a hidden room such as `Infinity Settings`).

### Important DTO Caveats

- **No `support_website` field on processor**: `ContactInformationDto` (`cp.processorInformation:properties.DealerInformation`) holds only `{ Name, PhoneNumber, EmailAddress }`. Keep any dealer/support website strictly in Cloud/Proxy metadata; never send it to Crestron Home.
- **Do not rely on `cp.userAccounts:setCommonDevicePassword`**: Configure Pro uses `createAccount` / `setAccountPassword` (`userName: "chdevice"`) followed by `beginSetPasswordOnDevices` with the returned `securityToken`.
- **Cloud vault coexistence (`IBAdmin` primary + `chdevice` / `clientdevice` / `advanceduser` fallback)**: When org defaults or optional per-project overrides are applied, Cloud merges project overrides over org defaults (non-null project values win) and persists applied accounts (`chdevice`, `clientdevice`, `advanceduser`) into `device_credentials` (`source: "org-default-provisioned"`), keeping `IBAdmin` as `primary_credential_id` on the processor. Managed/child devices authenticate server-side with `credentialSelection: { mode: "org-chdevice" }` (project `chdevice` override wins over org default, with automatic non-self fallback when no primary credential exists), and zero plaintext is exposed to AI/MCP.
- **Org defaults + optional project overrides (scope matrix)**:
  - **Dealer / Support**: `dealerName`, `dealerPhone`, `dealerEmail` (pushed to processor), plus Cloud/Proxy-only `supportWebsite`.
  - **Accounts & PIN**: `chdevice` (Common Device Password), `clientdevice` (User Interface Password; optional `uiPasswordSameAsChdevice`), optional `advanceduser`, and optional 6-digit `globalPincode` (applied via `setGlobalPincode`).
  - **Region & Telemetry**: optional `timezoneId`, `latitude`, `longitude` (applied via `cp.processorDateAndRegion:setProperties`), and `myCrestronCollectionEnabled` (`setMyCrestronCollectionState`).
  - **Human-only reveal**: Both org (`/api/organizations/provisioning-defaults/reveal`) and project override (`/api/projects/{id}/provisioning-defaults/reveal`) reveal endpoints require an authenticated human session with `Cache-Control: no-store` and audit logging; AI/MCP clients are permanently hard-denied (`403 forbidden_reveal`).

## 3. Validation Rules

- **Disallowed characters (12):** `{`, `}`, `"`, `:`, `;`, `<`, `>`, `^`, `,`, `|`, `”`, `“`
- **`sysName`**: required, max `32`, ASCII-only, no disallowed chars.
- **`dealerName`**: required, max `62` (trimmed).
- **`dealerEmail`**: required, max `62` (trimmed), valid email (`MailAddress`), no disallowed chars.
- **`dealerPhone`**: required, max `32` (trimmed), no disallowed chars, regex:
  `^[\+]?[(]?[0-9]{3}[)]?[-\s\.]?[0-9]{3}[-\s\.]?[0-9]{4,6}$`
- **Latitude / Longitude**: decimal in `[-90, 90]` / `[-180, 180]`.
- **Password rules** (check live `cp.userAccounts:passwordRules`): typically `MinPasswordLength: 8`, `MaxPasswordLength: 0`.
- **Global PIN rules** (check live `cp.userAccounts:globalPincodeRules`): all-numeric, exact length `6`.

## 4. Post-Setup Readback (`GET /cws/api/v2/Devices/{csId}?IncludeProperties=true`)

Sanitized structural shape (placeholder values only):

```json
{
  "Id": 52001,
  "Model": "CP4-R",
  "UxCategory": "cp.deviceUxCategory:controlSystem",
  "FirmwareVersion": "4.12.194",
  "PropertyValues": {
    "cp.processorInformation:properties": {
      "DealerInformation": {
        "Name": "Acme Integration Ltd",
        "PhoneNumber": "+15550100123",
        "EmailAddress": "support@example.com"
      },
      "DeploymentType": "Residential",
      "ProcessorDescription": {
        "SystemName": "Example Residence",
        "Hostname": "CP4-R-000000000000",
        "Ip": "192.0.2.10",
        "MacAddress": "00-00-00-00-00-00"
      },
      "VersionInformation": { "CrestronHomeVersion": "4.12.194" },
      "RegisteredWithMyCrestron": false,
      "LegalPrivacyTermsAccepted": true,
      "MyCrestronCollectionEnabled": true,
      "FirstTimeSetup": false
    },
    "cp.processorNetwork:properties": {
      "DhcpEnabled": true,
      "Domain": "localdomain",
      "UseIpInIpTable": false,
      "NetworkPorts": {
        "SecureWebPort": 443,
        "SecureChangeEventPort": 49000,
        "SecureLocalConnectionPort": 50001,
        "LegacyConnectionEnabled": false
      }
    },
    "cp.processorDateAndRegion:properties": {
      "CrestronTimeZoneId": 14,
      "Latitude": 0.0,
      "Longitude": 0.0,
      "Morning": "07:00:00",
      "Day": "00:00:00",
      "Evening": "00:00:00",
      "Night": "23:00:00"
    },
    "cp.userAccounts:users": [
      { "Name": "admin", "AccessLevel": "Administrator" },
      { "Name": "IBAdmin", "AccessLevel": "Administrator" },
      { "Name": "chdevice", "AccessLevel": 3 },
      { "Name": "clientdevice", "AccessLevel": 3 }
    ],
    "cp.userAccounts:globalPincodeEnabled": false
  }
}
```

## 5. MCP Policy Alignment

| Category | Commands | MCP Policy |
|---|---|---|
| **Permanently forbidden** | `cp.userAccounts:*` (non-GET), `cp.processorOperations:beginFactoryReset`, `cp.processorSystemControl:updateWebAuthenticationToken`, `cp.processorKeypadEngravingOrdering:submitOrder` | Hard-denied (`403 cws_permanently_forbidden`) even with `confirm=true` |
| **Confirmation-required** | `cp.processorNetwork:beginUpdateNetworkProperties`, `cp.processorBackupRestore:beginConfigurationRestore` (plus software/FW updates, `removeDevice`, HomeKit/Voice, bulk deletes, reboot) | Requires `confirm: true` + exact `confirmCommand` (`403 cws_confirmation_required` otherwise) |
| **Read-only inspection** | `ib_cws_read(preset="oobe_readiness")`, `ib_cws_read(preset="system_health")`, `ib_cws_read(preset="backups")`, `GET /cws/api/v2/Devices/{csId}?IncludeProperties=true` | Allowed on read-only projects (secret-bearing keys scrubbed server-side) |
