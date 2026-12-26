# Deployment, Mandatory Backup & End-to-End Debugging

## 1. Productive PC-to-Processor Staging Gate (Test Before Physical Deploy)

Run and verify the **exact compiled `.ch5z` artifact** from your PC against the live control processor **before** touching any physical touch screen:

1. Build the archive (`python scripts/ch5_build_deploy.py build --project <dir> --install`).
2. Launch the local preview server (serves the unmodified `.ch5z` plus an in-memory `/__preview.html` shell):
   ```powershell
   python scripts/ch5_build_deploy.py preview `
     --ch5z .\dist\prod\shell-template.ch5z `
     --host <processor-ip> `
     --ipids 0x11,0x12 `
     --open
   ```
   *(Use `--project <dir>` instead of `--ch5z` to preview `dist/prod/Shell` or `dist/dev/Shell` during rapid iteration, or `--print-urls-only` in CI/scripts.)*
3. **Authenticated 3/4-Series processors (`/__token` loopback proxy)**: when Authentication + SSL are enabled, `@crestron/ch5-webxpanel` calls `GET https://<host>/cws/websocket/getWebSocketToken` before opening `wss://<host>:49200` (returning `401` on cross-origin browser requests). Pass `--user admin --password-env CRESTRON_PANEL_PASSWORD` (resolved in memory only) to `preview` so it serves a local loopback `/__token` proxy via `tokenurl=http://127.0.0.1:<port>/__token` (4-Series cookie login `userlogin.html` → `getWebSocketToken`, with 3-Series Basic Auth fallback) without exposing passwords to the browser.
4. **Trust the processor WSS certificate once**: open `https://<processor-ip>:49200` (linked in the preview banner) and accept the self-signed certificate so WebXPanel does not fail silently with `ERROR_WS`.
5. **Verify single-panel & dual-panel isolation live against the processor**:
   - Switch viewports in `/__preview.html` (`TSW-770 / 1070 / 880` 1280×800, `TSW-570` 640×360, `TSW-1580` 1920×1080, `Crestron ONE` iPhone Portrait 390×751 / Landscape 814×409, iPad Landscape 1180×776).
   - Switch to **Dual Panel Side-by-Side (`0x11` | `0x12`)** to drive two independent IP-IDs simultaneously and prove navigation, popups, and Crosspoint rooms stay isolated.
   - Confirm `IPT -P:<slot>` shows `ONLINE` for every previewed IP-ID and verify signal transitions in SIMPL Debugger.
   - Note: Construct's `webxpanel.js` reads lowercase URL params (`host`, `port`, `ipid`, `roomid`, `tokensource`, `tokenurl`, `authtoken`).
6. **Only after PC-to-processor verification passes**, proceed to mandatory backup and deploy the exact same verified `.ch5z` to physical touch screen(s).

## 2. Mandatory Backup-Before-Deploy Protocol

**Never deploy a `.ch5z` to an existing production or showroom touch screen without saving a verified backup first:**

```powershell
# Resolve panel password from env only (never pass plaintext passwords on CLI or commit to files)
$env:CRESTRON_PANEL_PASSWORD = "<secret-in-memory-only>"

python scripts/ch5_build_deploy.py backup-panel `
  --host <panel-ip> `
  --user admin `
  --password-env CRESTRON_PANEL_PASSWORD `
  --out .\backups\tsw770
```

What `backup-panel` captures:
1. `panel-state.json` — outputs of `VER`, `IPT`, `APPMODE`, `HOSTNAME`.
2. `display/` — complete recursive download of `/display/` (existing `.ch5z`/`.vtz` and active web project files).
3. `backup-manifest.json` — timestamp, host, file list, sizes, and **SHA-256** checksums.

### Rollback Procedure
Restore the saved `display/` files back to `/display/` via SFTP, then execute `PROJECTLOAD` over SSH and verify `APPMODE` + `IPT` match `panel-state.json`.

## 3. Touch Screen Prerequisites (70-Series & 80-Series)

- **App mode**: `APPMODE` must be `UserProject` (NOT `CrestronHome`, `Zoom`, or `Teams`). Verify via SSH console (`APPMODE`) or the panel's Web UI (`https://<panel-ip>`).
- **IP Table**: the panel must point to the control processor IP + unique hex IP-ID:
  ```text
  IPT                              # Inspect current table
  ADDMaster <ip-id-hex> <proc-ip>  # Set master processor IP (verify syntax on firmware via HELP ADDMaster)
  ```
- **SSL / Auth**: ensure SSH/SFTP (port `22`) credentials are valid and matches Toolbox/Web UI admin login.

## 4. Deploying `.ch5z` by Target Type

### A. Physical 70-Series / 80-Series Touch Screen (`TSW-570/770/1070`, `TSW-880/1080/1580`)
- **Via `scripts/ch5_build_deploy.py` (SFTP `/display/` + SSH `PROJECTLOAD`, enforces `--backup-dir`)**:
  ```powershell
  python scripts/ch5_build_deploy.py deploy `
    --ch5z .\dist\prod\shell-template.ch5z `
    --target touchscreen `
    --host <panel-ip> `
    --user admin `
    --backup-dir .\backups\tsw770\<host_timestamp> `
    --method sftp
  ```
- **Via `ch5-cli`** (official Crestron CLI; add `--slow-mode` if SFTP drops packets or returns `Permission denied` on `TSW-770`):
  ```bash
  npx ch5-cli deploy -H <panel-ip> -t touchscreen --slow-mode dist/prod/shell-template.ch5z
  ```

### B. Crestron ONE App (iOS & Android)
- Requires **`SW-MOBILITY`** license for room-paired mobile control on 70/80-series panels, or hosting the `.ch5z` on a 4-Series processor:
  ```bash
  npx ch5-cli deploy -H <processor-ip> -p -t mobile dist/prod/shell-template.ch5z
  ```
- Open **Crestron ONE** on iOS/Android, enter the processor IP/hostname + credentials, and select the deployed project.

### C. HTML5 Web XPanel (Desktop / Mobile Browsers)
- Ensure `"useWebXPanel": true` in `app/project-config.json` and deploy to the control system:
  ```bash
  npx ch5-cli deploy -H <processor-ip> -p -t controlsystem dist/prod/shell-template.ch5z
  ```
- Launch URL:
  `https://<processor-ip>/<project-name>/index.html?host=<processor-ip>&ipId=0x03&roomId=`

### D. End-User PC Desktop Export (`export-pc`)
Package the verified `.ch5z` for end users who want to run the interface directly from Windows or macOS:

- **Standalone portable bundle (`--mode standalone`, zero Node/Python required on Windows)**:
  ```powershell
  python scripts/ch5_build_deploy.py export-pc `
    --ch5z .\dist\prod\demoshowroomui.ch5z `
    --host <processor-ip> `
    --ipid 0x11 `
    --name DemoShowroomUI `
    --out .\dist\pc `
    --zip
  ```
  Produces `app/`, editable `pc-config.json`, `Launch-<Name>.ps1` (non-elevated `HttpListener` + Edge/Chrome `--app=` frameless window mode + `-NoBrowser`), `Launch-<Name>.bat`, `Launch-<Name>.command` (macOS), `Trust-Processor-Cert.bat`, `README-PC-User.txt`, and optional `.zip`.
- **Hosted WebXPanel shortcut (`--mode webxpanel`)**:
  ```powershell
  python scripts/ch5_build_deploy.py export-pc `
    --ch5z .\dist\prod\demoshowroomui.ch5z `
    --host <processor-ip> `
    --ipid 0x11 `
    --mode webxpanel `
    --out .\dist\pc
  ```
  Produces `Launch-<Name>-WebXPanel.bat`, `<Name>.url` (Windows), `<Name>.webloc` (macOS), `Trust-Processor-Cert.bat`, and `deploy-command.txt` (`npx ch5-cli deploy -H <host> -p -t controlsystem ...`).

## 5. End-to-End Debugging Checklist

1. **Local browser preview (no hardware)**:
   - Run `npm run start` (`http://localhost:3000`).
   - Verify layout across `1280×800` (`TSW-770`), `640×360` (`TSW-570`), `390×751` (iPhone portrait), and `814×409` (iPhone landscape).
   - Inspect Console for missing assets, `CrComLib` errors, or failed `project-config.json` validation.
2. **On-panel browser & console checks**:
   - Check panel firmware (`VER`), `APPMODE`, `IPT`, and `ERRLOG`.
   - Confirm `PROJECTLOAD` reports success and the UI renders without blank screen/JS exceptions.
3. **Live SIMPL Windows Debugger E2E (via `crestron-simpl-engineering` + InfinityBridge MCP)**:
   - Confirm lockstep contract/program sync before upload (`extender_tool.py verify-sync` + `compile_simpl.py smw`, `compileRc=0`, `highestSeverity=0`).
   - Compile & upload `.lpz` + re-upload sidecar `.zig` after `PROGLOAD -P:<slot>`.
   - Verify `PROGCOMMENTS:<slot>` and `IPT -P:<slot>` (`ONLINE` when panel connects; `Gway OFFLINE` when waiting, never `NOT REG`).
   - Confirm signals via `ib_simpl_read(action="symbols")` and `ib_simpl_read(action="signals", refresh=true)`.
   - Open a bounded watch session (`ib_simpl_read(action="debugger_watch", durationMs=8000)` — use `>= 6000 ms` over Cloud).
   - Drive button presses using `ib_simpl_write(action="signal_write")` (`0`/`1` numeric for digital; `202 Accepted`, do **not** auto-retry) or `ib_simpl_write(action="debugger_set_signal")` (`mode="desktop-signal-v1"`).
   - Verify multi-panel isolation (Panel 1 press changes ONLY Panel 1 nav/feedback and its currently connected Crosspoint room).
   - Always confirm clean debugger teardown: `DBGSIGNAL:<slot> RESET`, `TIME OFF`, `ALL OFF` (or `debugger_stopped` event from MCP).
