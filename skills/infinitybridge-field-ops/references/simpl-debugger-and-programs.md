# SIMPL Signals, Debugger & Programs (`ib_simpl_read`, `ib_simpl_write`)

Covers **non-Home `SIMPLAccess` processors only** (Crestron Home processors are rejected with `409 simplaccess_required` / `debugger_unsupported_processor`).

> **Scope boundary:** SIMPL Windows `.smw` authoring, symbol libraries (`.umc`/`.cmc`), `.usp`/`.ush`/`.clz` builds, and program compilation live in companion skill `crestron-simpl-engineering` (`Infinity-Bridge/skills`). `ib_simpl_read` / `ib_simpl_write` operate **already-compiled** programs (`.lpz`/`.cpz` + `.sig`/`.zig`) on live `SIMPLAccess` processors.

---

## 1. Signal Inventory & Writes (`ib_simpl_read` `signals`, `ib_simpl_write` `signal_write`)

Backed by `GET/POST /api/processors/{pid}/signals`.

### `ib_simpl_read(action="signals")` (`GET /api/processors/{pid}/signals[?refresh=1]`)
- Requires `product === "simplaccess"`; rejects Crestron Home with `409 simplaccess_required`.
- Response fields:
  - `connectionEpoch` (`"<instanceId>:<connectedAt>"` or `null`)
  - `revision`, `receivedAt`, `online`, `presenceStatus`, `fresh`
  - `signals[]` (empty if `connectionEpoch` does not match the cached snapshot)
- Passing `?refresh=1` (or reading when stale) triggers a manual `simplaccess.signals.request` frame over WSS — no periodic polling.

### `ib_simpl_write(action="signal_write")` (`POST /api/processors/{pid}/signals`)
- Requires `control_command` authorization and `projects.ai_read_only = false` (`403 project_ai_read_only` for `ibk_` API-key / AI clients otherwise).
- For `signalType === "digital"`, `value` must be numeric `0` or `1` (`400 invalid_signal_value` otherwise).
- **Strict epoch & writability contract:**
  1. Processor must be online (`503 processor_offline` / `presence_unverified` otherwise).
  2. Snapshot must be **fresh** (`409 signal_inventory_stale` if stale).
  3. Signal must exist in the snapshot with matching `id` + `type` and `writable === true` (`403 signal_not_writable` otherwise).
  4. `connectionEpoch` is rechecked before dispatch (`409 processor_connection_changed` on reconnect).
- Returns **`202 Accepted`** `{ requestId, status: "queued" }` — never auto-retry a `202` write.

---

## 2. Compiled Symbol Tables (`.sig` / `.zig`)

Backed by `GET /api/processors/{pid}/debugger/symbols?slot=<1..10>&name=<base>&epoch=<connectionEpoch>` and parsed client-side by the Cloud `.sig` binary parser.

- Fetches the matching `.sig` or `.zig` from `/programXX/` (1–10) via Cloud's **Persistent SFTP Session Pool (`120s` idle TTL**, strict per-`(pid, targetId)` FIFO `maxConcurrent = 1`), avoiding repeated SSH/SFTP handshakes across consecutive `.lpz`/`.zig` operations.
- MCP auto-resolves `connectionEpoch` from `/api/processors/{pid}/detail` when omitted, and auto-discovers the unique `.zig`/`.sig` basename in `/programXX/` when `symbolName` is omitted (still rejects absent/ambiguous results).
- Verifies `connectionEpoch` before and after download (`409 processor_connection_changed` if changed).
- Limits & headers: max `DEBUGGER_SYMBOLS_LIMIT` (`16 MiB` in browser transport); response header `x-debugger-filename` carries URL-encoded filename (`\.(sig|zig)$/i`).
- Error codes: `400 invalid_symbols_request`, `404 symbols_not_found`, `409 symbols_ambiguous` / `symbols_file_invalid` / `processor_connection_changed`, `503 processor_offline`.
- **Binary format (`parseSigBytes`):**
  - `[LOGOSSIG001.000]` → UTF-16LE labels
  - `[RLSIG0001]` → UTF-8 labels
  - Consumes at most **one** header separator (`CRLF`, `CR`, `LF`, or `NUL`) carefully because little-endian record lengths can start with `0x0A`/`0x0D`/`0x00`.
  - Record layout: `uint16le recordLen` → `(recordLen - 8)` label bytes (null-trimmed, `::` double-colon hex address normalized) → `int32le signalNum` → `uint8 typeByte` (`0=digital`, `1=analog`, `2=serial`, `153=trace`, `160=flag`) → `uint8 flags`.
  - `.zig` files are ZIP-compressed `.sig` archives — decompress with `fflate` before passing bytes to `parseSigBytes()`.

---

## 3. Live Debugger WSS (`ib_simpl_read` `debugger_watch`, `ib_simpl_write` `debugger_set_signal`)

### Ticket Admission (`GET /api/processors/{pid}/debugger/ticket?slot=<1..10>[&mode=desktop-signal-v1&projectId=&deviceId=]`)
- Rejects Crestron Home or non-debugger profiles with `409 debugger_unsupported_processor`.
- Returns `{ ticket (60s JWT), wssUrl, risk: { processorId, slot, product: "simplaccess", hostingSlot, connectionEpoch } }` (or `monitor` scope for `desktop-signal-v1`).
- `desktop-signal-v1` requires UUID `projectId` + `deviceId`, `routeSource === 'registry'`, `bindingRevision >= 1`, `routingRevision === 0`.

### WebSocket Framing (`wss://<host>/api/ws/processors/{pid}/debugger?ticket=<jwt>&slot=<1..10>`)
Client → Server JSON frames:
- `{ type: "init" }` (sent on `open`; retained bounded up to 96 KiB while program lease acquires)
- `{ type: "data", data: "<base64>" }` (raw console text, ≤ 8192 bytes, buffer ≤ 128 KiB)
- `{ type: "monitor" }` (starts `DBGSIGNAL:<slot>` stream)
- `{ type: "stop" }` (sends stop sequence and waits for `debugger_stopped`)
- `{ type: "ping" }` (heartbeat every ~20 s)

Server → Client JSON frames:
- `{ type: "status", status: "connected" | "timeout" | "closed", connectionEpoch, executionObservation? }`
- `{ type: "monitoring" }`
- `{ type: "data", data: "<base64>" }` (debugger packets & console output; prompt regex `/(?:^|[\r\n])[^\r\n]*>\s*$/`)
- `{ type: "debugger_execution", slot, connectionEpoch, executionPhase: "observer-ready" | "observer-ended" | "reloading" | "initialized" }`
- `{ type: "debugger_stopped", stopResult: "not-needed" | "commands-sent" | "unconfirmed" }`
- `{ type: "error" | "auth_required", error: "<code>" }`

### Start & **Mandatory Clean Shutdown** Commands
- **Strict frame ordering (critical):** wait for `{ type: "status", status: "connected" }` after `{ type: "init" }` **before** sending `{ type: "monitor" }`. Wait for `{ type: "monitoring" }` before sending a `desktop-signal-v1` `set_signal` frame. Sending `monitor` or raw `DBGSIGNAL` frames early causes the server to close the socket with `1008 invalid_debugger_input`.
- **Start (server-side on `{ type: "monitor" }`):** `DBGSIGNAL:<slot> RESET\r`, `TIME ON\r`, `ALL SYNC\r`, `ALL ON\r`
- **Stop (server-side on `{ type: "stop" }`, mandatory on every exit/timeout/error!):**
  ```text
  DBGSIGNAL:<slot> RESET\r
  DBGSIGNAL:<slot> TIME OFF\r
  DBGSIGNAL:<slot> ALL OFF\r
  ```
  Send `{ type: "stop" }` (do **not** send raw `DBGSIGNAL` `{ type: "data" }` frames over `web-debugger`, which rejects them with `1008`) and **wait for `{ type: "debugger_stopped" }` (web) or `{ type: "stopped" }` (`desktop-signal-v1`)** (bounded by `2.5 s`) **BEFORE** calling `ws.close()`, recording `stopResult` and `shutdownConfirmed: boolean` (`stopResult !== "unconfirmed"`).
- **Bounded watch:** keep `debugger_watch` bounded to **`1000–10000 ms`**.

### Forcing Signals (`ib_simpl_write` `debugger_set_signal` → `desktop-signal-v1`)
- `web-debugger` only accepts `\r`, `progcomments:<slot>\r`, and `progreset -p:<slot>\r` — raw `SetSignal` commands are rejected with `1008`.
- `ib_simpl_write(action="debugger_set_signal")` therefore requires `projectId` (or auto-resolved from processor detail) + `deviceId` UUIDs and uses `mode=desktop-signal-v1` with the exact 5-key frame `{ type: "set_signal", requestId (1..0xffffffff), signal (1..0x7fffffff), kind, value }`, waiting for `{ type: "signal_written", requestId }` then `{ type: "stop" }` → `{ type: "stopped" }`.
- Validated strictly against confirmed `.sig` metadata:
  - **Digital:** `"0"`, `"1"`, `"pulse"` (`p20`, 20 ms), `"invertPulse"` (`i20`)
  - **Analog:** unsigned integer `0..65535` (or percentage `0..100%` scaled via `round(p * 65535 / 100)`)
  - **Serial:** UTF-8 string ≤ 256 bytes, **no control chars** (`<= 0x1F`, `0x7F..0x9F`, `U+2028`, `U+2029`)

---

## 4. Program Inventory, Snapshots & Upload (`ib_simpl_read`, `ib_simpl_write`)

- **`ib_simpl_read` inventory & snapshot actions (MCP v1.2.0):**
  - `programs`: aggregates `simpl-snapshot`, `program-backups` (auto-scoped by `projectId`), and optional `simpl-captures`.
  - `targets` / `target_snapshot`: inspect SIMPL targets and per-target runtime snapshots.
  - `simpl_snapshot` / `simpl_captures`: read the current SIMPL runtime snapshot and stored debugger/signal captures directly.
  - `programs_proof`: inspect loaded program proof / slot verification metadata.
  - `program_backups` / `project_storage`: list project program backup archives and storage usage directly from `ib_simpl_read`.
  - Guided workflow prompt: `triage_simpl_slot` (`pid?`, `slot?`, `symptom?`) and `diagnose_network_and_ipt` (`pid?`, `slot?`).
- **`ib_remote_read` / `ib_remote_write` & subordinate SSH/SFTP (MCP v1.3.0 / v1.4.0, unified across `SIMPLAccess` & Home):**
  - `ib_remote_read` (`action: discover_crestron | ip_scan | targets | http_get | tcp_probe`) works even on locked (`ai_read_only = true`) projects: runs read-only Ethernet/Cresnet/IP Table discovery (`POST /sftp/discover`), executes bounded RFC1918 IP-range TCP scans (`ip_scan` via `POST /network/ip-scan`, requires `"ipScan"` capability, mutually exclusive `cidr` or `{ startIp, endIp }` max `254` hosts `/24`, `1..8` ports default `[22, 80, 443, 4490, 41794, 41795]`, `perProbeTimeoutMs` `250..3000`, `totalTimeoutMs` `2000..30000`, concurrency `4` on 3-Series `CF 3.5` / `8` on 4-Series `.NET 4.7.2`, `48 KiB` result cap, `409 ip_scan_in_progress` / `501 ip_scan_unsupported`), inspects registered subordinate LAN targets (`GET /targets` or Resource `infinitybridge://processor/{pid}/targets`), performs TOFU TLS-pinned `GET`/`HEAD` requests (`tlsPinSha256`, `409 tls_cert_untrusted` returns observed SHA-256 fingerprint), and probes TCP reachability/banners.
  - `ib_remote_write` (`action: targets_put | http_request | tcp_exchange`, requires `ai_read_only = false`) chains cleanly from `ip_scan` / `discover_crestron` to update RFC1918 literal-IP subordinate targets (`expectedRevision`, `dryRun`), send mutating HTTP/HTTPS requests (`POST|PUT|PATCH|DELETE`), and run bounded TCP exchanges (`protocol="tcp"`, payload `<= 16 KiB`, response `<= 64 KiB`, `dryRun`).
  - Subordinate SSH/SFTP calls on `ib_diagnostics`, `ib_console_write`, `ib_files_read`, and `ib_files_write` support `targetId` + `credentialMode: "primary" | "org-chdevice" | "saved"` (+ `credentialId` UUID server-side, zero plaintext secrets).
- **`ib_simpl_write(action="program_upload")`**: uploads a compiled `.lpz`/`.cpz` into `/program01`..`/program10/` via `ib_files_write` SFTP upload. Setting `confirmLoad: true` automatically executes `PROGLOAD -P:<slot>` over the authenticated SSH terminal WebSocket when `projects.ai_read_only = false` and returns `progloadStatus: "executed" | "failed"` + `progloadOutput`. You can also invoke `ib_console_write(action="progload"|"progreset", slot=..., confirm=true)` directly.
- **Persistent SSH/SFTP pooling, batch console diagnostics & anti-lockout rules (MCP v1.5.0):**
  - **Batch multi-command console diagnostics:** whenever running multiple console checks on the same device, **always batch via `commands: [...]` (`1..16`)** in one `ib_diagnostics(action="console", commands=["PROGCOMMENTS:<slot>", "APPSTAT -P:<slot>", "IPT -P:<slot> -T", "ERRLOG"])` or `ib_console_write` call. Cloud executes them over a **Persistent SSH Shell Pool (`90s` idle TTL)** with strict per-`(pid, targetId)` FIFO serialization (`maxConcurrent = 1`), protecting 3-Series (`RMC3`/`CP3`) sockets and 4-Series `sshd` from parallel or iterative single-command storms.
  - **Pooled SFTP reuse:** `ib_files_read`, `ib_files_write`, `symbols`, and `program_upload` reuse Cloud's **Persistent SFTP Session Pool (`120s` idle TTL)** with FIFO `maxConcurrent = 1` per `(pid, targetId)`.
  - **Zero auth-retry & no `CTP -> SSH` double-auth fallback (`retrySafe: false`):** on `401 authentication_failed`, `409 credential_auth_locked`, `429 target_auth_cooldown`, `409 ssh_password_expired`, or target HTTP `401`/`403` on `ib_remote_*`, **STOP IMMEDIATELY**. Cloud never falls back `CTP -> SSH` on invalid password; never retry in a loop, never cycle `credentialMode` (`primary` -> `org-chdevice` -> `saved`), and never guess `credentialId` UUIDs. Escalate to the human operator to update/verify credentials in the Cloud Device Credentials Vault.
- **Safety rules:**
  - Always verify slot (`1..10`) and confirm existing program backup before overwriting or loading.
  - Bare `PROGLOAD` is excluded from safe read-only console commands — use `ib_console_write(action="progload", slot=..., confirm=true)` or `program_upload(confirmLoad=true)` when `projects.ai_read_only = false`.
  - Never run `PROGLOAD` on production processors without explicit operator confirmation.
  - Never leave a `DBGSIGNAL` watch running — always execute `RESET`, `TIME OFF`, `ALL OFF`.
