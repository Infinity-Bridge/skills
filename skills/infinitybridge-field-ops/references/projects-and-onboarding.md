# Projects and Onboarding

Use this reference when creating/updating projects, auditing fleet readiness, or onboarding Crestron Home / SIMPL processors.

## Listing & Creating Projects

1. Call `ib_fleet_read(scope="projects")` to inspect existing projects, category IDs, processor counts, and equipment counts.
2. Call `ib_fleet_read(scope="project", projectId=...)` to verify assigned processors before modifying metadata.
3. Call `ib_projects_write(action="create", name=..., categoryId=..., ...)` with optional `contacts`, `address`, `notes`, and an `idempotencyKey` to avoid duplicates on retry.
4. Call `ib_projects_write(action="update", projectId=..., ...)` to edit `address`, `notes`, or `contacts` only (`PATCH /api/projects/{id}` rejects `name` and `categoryId`).
5. For destructive removal, call `ib_project_delete` **only after explicit user confirmation** with `confirm: true` **and** exact `confirmName` (plus optional `deleteProgramBackups` / `expectedProcessorCount`).

## Processor Discovery & Target Selection

- **Cloud fleet**: call `ib_fleet_read(scope="processors")` or `ib_fleet_read(scope="processor", pid=...)`. Check:
  - `presenceStatus`: `"online" | "offline" | "unverified"`
  - `product`: `"home-driver" | "simplaccess"`
  - `cloudEligible`, `canUseConfigureProxy`, `driverVersion`, `firmwareVersion`
  - `connectionEpoch`: required when dispatching diagnostic console or driver updates.
- **Local LAN discovery**: call `ib_proxy_read(action="lan_discover")` or `ib_proxy_read(action="lan_probe", ip=...)`. This routes through the user's connected InfinityBridge Proxy GPUI over `/api/ws/proxy-agent`.
- Always confirm target identity (project name, processor name, MAC, model, IP) before switching write targets with `ib_session_target(action="set", pid=...)` (note: if the connection uses `?lock=1&pid=<id>`, switching targets returns `403 target_locked`).
- When present in Cloud API responses, `ib_fleet_read(scope="processor")` / `ib_fleet_read(scope="project")` surface non-secret `ibAdminStatus` (with sensitive keys stripped) and boolean `provisioningDefaultsConfigured`. If absent from the API payload, MCP omits those keys rather than synthesizing defaults.

## Health & Onboarding Verification

1. **CWS v2 system health (1 tunnel session)**: call `ib_cws_read(preset="system_health")` to read `ServerVersionInfo`, `controlSystem` property groups (`cp.processorInformation*`, `cp.processorNetwork*`, `cp.processorSoftwareUpdate*`, sanitized non-secret `cp.userAccounts*`), and `cp.processorOperations:getAvailableLogs`. Alternatively request `ib_cws_read(auditDomains=["system_info", "logs"])`.
2. **WebDriver integrations snapshot**: call `ib_webdriver_read(preset="integrations_overview")` (`summaryOnly=true` by default) to inspect status/counts across all 11 integrations (Lutron, DSC, RainBird, DoorBird, Hikvision, Dahua, PowerView, Bond, IR, Native Shades, and discovered `mode.vacation` components) in one bounded call.
3. **Backup readiness**: call `ib_cws_read(preset="backups")` before any firmware, network, or topology change.

## Sanitized Configuration Export & Inventory

- Use `ib_fleet_read(scope="project_inventory", projectId=...)` to inspect Cloud project inventory.
- Use `ib_webdriver_read(preset="config_export")` or `ib_webdriver_read(preset="entities_export")` to pull a sanitized processor export (`GET /api/system/config/export?section=config|entities&offset=&limit=`).
- Each export page stays strictly under the Cloud proxy gzip ceiling (`< 184 KiB`). Use the queue's auto-pagination rather than requesting monolithic payloads.
- Credential reveal endpoints (including device `/reveal`, `/api/organizations/provisioning-defaults/reveal`, and `/api/projects/{id}/provisioning-defaults/reveal`) are permanently blocked by MCP and Cloud policy (`403 forbidden_reveal`).

## Org Provisioning Defaults & Project Overrides

- Organizations can configure default Crestron Home OOBE settings (dealer/support metadata, `chdevice` common device password, `clientdevice` UI password, optional `advanceduser` password, 6-digit `globalPincode`, `timezoneId`, `latitude`/`longitude`, and `myCrestronCollectionEnabled`).
- Individual projects may define optional nullable **project overrides**; non-null project values take precedence over org defaults when resolving effective settings or authenticating managed/child devices via server-side `credentialMode="org-chdevice"`.
- Applied account credentials (`chdevice`, `clientdevice`, `advanceduser`) are stored in Cloud's encrypted vault alongside `IBAdmin` without replacing `IBAdmin` as the processor's primary credential.
- MCP/AI clients can never call `/reveal` on org defaults or project overrides; human `owner`/`admin`/`member` sessions use audited `Cache-Control: no-store` reveal in Cloud UI or Proxy GPUI.
