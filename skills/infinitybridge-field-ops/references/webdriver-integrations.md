# WebDriver Integrations (`:4490`)

Use this reference when reading or modifying InfinityBridge Main's local WebDriver API (`:4490`) via Cloud proxy (`/api/proxy/{pid}/...`) or Proxy GPUI LAN forwarding (`webdriver.forward`).

## Transport & Queue Guarantees

The MCP `processor-queue.ts` automatically enforces:

- **Max 2 concurrent requests per `pid`** to protect Crestron 4-series HTTP threads.
- **Auto-pagination anti-413**: keeps responses comfortably below the Cloud proxy gzip ceiling (`< 184 KiB`).
- **No automatic retry on `202` / `retrySafe: false`**.
- **`X-IB-Strict-Revision: 1`** on mutating requests (sent even when `body` is omitted), and `expectedRevision` injected into plain-object bodies so missing or stale revisions are rejected with HTTP `409` instead of silently overwriting concurrent changes.
- **Hard-deny on `/reveal` and non-safe `/console`** (`COMMAND_RISK_LEVELS === "safe"` enforced against `@infinitybridge/contracts`).

## Read Workflow (`ib_webdriver_read`)

- Always read component state and current `revision` before mutating.
- Supported path prefixes: `/api/...` (excluding `/api/auth/crestron-login`, `/api/auth/initialize`, `/api/auth/infinity-adm/handoff`, and any `/reveal` path).
- Presets: `config_export`, `entities_export`, `lutron_overview` (default `/api/lutron/state` + `/api/lutron/commissioning/processors`; pass `includeDetails: true` for extra detail routes), and `ir_overview`.
- Integration read routes are `/api/integrations/programming` and `/api/<integration>/state` (e.g. `/api/lutron/state`, `/api/dsc/state`, `/api/rainbird/state`, `/api/doorbird/state`, `/api/dahua/state`, `/api/hikvision/state`, `/api/powerview/state`, `/api/bond/state`, `/api/irthermostat/state`) — there is no monolithic `/api/integrations` route.
- When reading large exports (`/api/system/config/export`), pass `section=config|entities`, `offset`, and `limit` (or let auto-pagination iterate via `paginate`).

## Mutate Workflow (`ib_webdriver_mutate`)

1. Read the target component (`ib_webdriver_read`) and record its current `revision`.
2. Send `ib_webdriver_mutate` with `method` (`POST` | `PUT` | `PATCH` | `DELETE`), `path`, optional `body` / `bodyBase64` / `contentType` (used for `.ir` binary uploads via `/api/irthermostat/files?fileName=<name>.ir`), optional `expectedRevision` (injected into plain-object `body`; `X-IB-Strict-Revision: 1` is always sent even when `body` is omitted), and optional `route` / `pid`. Covers logic blocks (`PUT /api/components/{id}/configuration`, not `PATCH` `name`), `.ir` sideload/inspect, IR thermostat CRUD, `/api/organizer/*` room assignment, and Lutron writes. Cloud `/api/proxy` forwards `X-IB-Strict-Revision: 1` when its exact value is `"1"`.
3. After a cold-swap driver restart (`Native`/`DSC`), allow a 2–3 minute boot window before resuming reads/mutations.
4. Handle responses accurately:
   - **`200`/`201`**: verify updated fields and new `revision` from response (or follow-up read).
   - **`202`**: asynchronous operation (`retrySafe: false`) — do not re-submit; poll status.
   - **`400` (`invalid_field`)**: fix field type/schema mismatch and re-send once.
   - **`409`**: revision conflict — re-read the component, merge intended changes cleanly, and retry with the latest `revision`.
   - **`403`**: denied by `projects.ai_read_only = true` (`403 project_ai_read_only`), `?lock=1` mismatch (`403 target_locked`), or hard-deny rule.
