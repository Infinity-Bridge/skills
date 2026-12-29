# Local Driver Install and Dev Deploy

Use this reference when updating drivers from Cloud Releases or sideloading a local `.pkg` to a **lab** processor.

## Critical Policy: Debug vs Release

- **Never** upload, catalog, or register Debug builds or dev versions (`zzzz != 0000`) in Cloud `driver_releases` or `storage/releases/`.
- Official Cloud updates (`ib_driver_deploy(mode="cloud_release")`) only target `Configuration=Release` packages on the `stable` channel.
- Local dev `.pkg` builds may **only** be sideloaded directly over LAN to a lab processor using `ib_driver_deploy(mode="proxy_sideload_dev")` when the project is unlocked by an interactive human `owner`/`admin` via the **Standalone AI Access Popup** (max `24h` / `1..1440` min, outside Project Settings) and Proxy GPUI (`0.2.21+`, current `0.2.25`) is connected (Proxy Kill Switch still halts everything).

## Cloud Update Flow (Release)

*(Tip: use the `plan_driver_upgrade` MCP prompt (`pid?`, `targetPackage?`) to walk through pre-flight checks, backup readiness, and upgrade steps.)*

1. Check installed versions via `ib_fleet_read(scope="processor", pid=...)`.
2. Call `ib_fleet_read(scope="driver_updates_check", pid=...)` to compare installed versions against available stable releases.
3. Verify compatibility matrix and `connectionEpoch` before applying.
4. Call `ib_driver_deploy(mode="cloud_release", pid=..., packageId=..., version=..., stageOnly=...)`:
   - Returns HTTP `202` with `commandId`, `operationId`, and `retrySafe: false`.
   - **DO NOT retry on 202.**
   - Poll with `ib_fleet_read(scope="driver_updates_status", pid=..., commandId=...)` until terminal state.

## Local Install & Sideload Flow (Writable Project Required)

1. Verify Proxy GPUI (`0.2.21+`, current `0.2.25`) is connected via `ib_proxy_read(action="status")` and target project is effectively writable. Optionally run `ib_proxy_read(action="lan_diagnostics", ...)` (`lan.diagnostics` on `@infinitybridge/contracts` `4.6.1`, introduced in `4.5.0`) to verify LAN ports `[22, 443, 4490, 49000]`, TLS cert SHA-256 fingerprints on `:443`/`:4490`, and read-only staged `.pkg` metadata.
2. Call `ib_proxy_read(action="driver_install_plan", pid=..., source="cloud"|"local_pkg", ...)` (read-only).
3. Review `steps`, `warnings`, and `requiresReboot` with the operator.
4. Call `ib_driver_deploy(mode="proxy_install" | "proxy_sideload_dev", pid=..., ...)`.
   - `proxy_sideload_dev` uploads the `.pkg` to `/user/ThirdPartyDrivers/Import`, triggers refresh/hot-swap/reload, and checks `ERRLOG` / bootstrap health.
5. Poll `ib_proxy_read(action="driver_install_status", taskId=...)` until `succeeded` or `failed`.
6. After install, verify with `ib_diagnostics(action="console", command="ERRLOG")` and `ib_fleet_read(scope="processor", pid=...)`.
