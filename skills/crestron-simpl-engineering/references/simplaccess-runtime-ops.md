# SIMPLAccess Live Operations (`?profile=simpl`)

Endpoint: `https://infinity.homecontrol.cl/mcp?profile=simpl` (`13` tools; add `&readonly=1` for `6` RO tools, `&pid=<uuid>`, `&lock=1` as needed).
Auth: `Authorization: Bearer <ibk_...>` resolved in memory from `INFINITY_API_KEY` or `%USERPROFILE%\.infinitybridge\agent-api-key.dpapi` (PowerShell `ConvertTo-SecureString`). Never print or log keys.

## Tool Contracts & Pitfalls
1. **`ib_simpl_read(action="signals", refresh=true)`**: always pass `refresh=true` before writes; writes fail with `409 signal_inventory_stale` if snapshot is stale.
2. **`ib_simpl_write(action="signal_write")`**: requires `projects.ai_read_only = false` (`403 project_ai_read_only` otherwise), `signalId`, `signalType` (`digital`|`analog`|`serial`), and **numeric** `0|1` for digital (`400 invalid_signal_value` for non-`0|1`). Returns **`202 Accepted`** (`retrySafe: false`); poll `signals(refresh=true)` instead of retrying.
3. **`ib_simpl_read(action="symbols")`**: MCP auto-resolves `connectionEpoch` from `/detail` and auto-discovers the unique `.zig`/`.sig` basename in `/programXX/` when omitted. Parses `LOGOSSIG001.000` (UTF-16LE) and `RLSIG0001` (UTF-8), inflating `.zig` via `fflate`.
4. **`ib_simpl_read` inventory & snapshot actions (MCP v1.2.0)**:
   - `programs`: aggregates `simpl-snapshot`, `program-backups` (project-scoped), and optional `simpl-captures`.
   - `targets` / `target_snapshot`: inspect SIMPL targets and per-target runtime snapshots.
   - `simpl_snapshot` / `simpl_captures`: read the live SIMPL runtime snapshot and stored debugger/signal captures.
   - `programs_proof`: inspect loaded program proof / slot verification metadata.
   - `program_backups` / `project_storage`: list project program backup archives and storage usage.
   - Guided MCP prompts: `triage_simpl_slot` (`pid?`, `slot?`, `symptom?`) and `diagnose_network_and_ipt` (`pid?`, `slot?`).
5. **`ib_simpl_read(action="debugger_watch")`**: bounded `1000–10000 ms` (use `>= 6000 ms` over Cloud so SSH handshake completes before the timer fires — shorter windows may finish with `stopResult: "not-needed"`). WSS protocol order:
   - Client sends `{ type: "init" }` on WS open.
   - Server connects SSH and sends `{ type: "status", status: "connected" }`.
   - **Only then** client sends `{ type: "monitor" }` -> server sends `DBGSIGNAL:<slot> RESET/TIME ON/ALL SYNC/ALL ON` and `{ type: "monitoring" }`.
   - Teardown: client sends `{ type: "stop" }` -> server sends `DBGSIGNAL:<slot> RESET/TIME OFF/ALL OFF`, drains SSH, emits `{ type: "debugger_stopped", stopResult }`, and closes.
6. **`ib_simpl_write(action="debugger_set_signal")`**: `web-debugger` rejects raw `SetSignal` with `1008`. Must use `mode=desktop-signal-v1` with `projectId` + `deviceId` UUIDs and exact 5-key frame `{ type: "set_signal", requestId, signal, kind, value }`, waiting for `signal_written` then `stop` -> `stopped`.
7. **`ib_diagnostics(action="console")`**: REST `/console` is `home-driver`-only (`409 processor_runtime_action_unavailable` on SIMPLAccess). Cloud MCP routes `SIMPLAccess` `ib_diagnostics(action="console")` via SSH even when `connectionEpoch` is passed (and falls back on `409 processor_runtime_action_unavailable` or `CTP authentication failed`). Bare `PROGLOAD` is excluded from the `56` safe read-only console commands — use `ib_console_write` or `program_upload(confirmLoad=true)`.
8. **`ib_simpl_write(action="program_upload")`**: uploads `.lpz`/`.cpz` to `/programXX/` via SFTP FileOps (`<= 16 MiB`). When `confirmLoad: true` runs `PROGLOAD -P:<slot>` over SSH (or invoke `ib_console_write(action="progload", slot=<slot>, confirm=true)`), wait for a **new** `runtimeInstanceId`, **re-upload the `.zig` sidecar** (loading wipes sidecars), and verify `PROGCOMMENTS:<slot>` (`DeviceDB`, `Friendly Name`, compile timestamp) and `IPT -P:<slot>`. Never auto-retry after a mid-load disconnect.
9. **`ib_console_write`**: operational console tool (`action: console | reboot | progreset | progload`; `confirm: true` required for `reboot`/`progreset`/`progload`) enabled when `projects.ai_read_only = false`. Factory wipes (`RESTORE`, `INITIALIZE`, `FORMAT`, `BETACLEANUP`, `DEL`, password/SSL commands) are permanently hard-denied. Subordinate SSH/SFTP targets on `ib_diagnostics`, `ib_console_write`, `ib_files_read`, and `ib_files_write` support `targetId` + `credentialMode: "primary" | "org-chdevice" | "saved"` (+ `credentialId` UUID server-side, zero plaintext secrets).
10. **`ib_remote_read` / `ib_remote_write` (MCP v1.3.0 / v1.4.0, unified across `SIMPLAccess` & Home)**:
    - `ib_remote_read`: `discover_crestron` (`POST /sftp/discover` — Ethernet Crestron, Cresnet, IP Table), `ip_scan` (`POST /api/processors/{pid}/network/ip-scan`, requires `"ipScan"` capability, mutually exclusive RFC1918 literal `cidr` or `{ startIp, endIp }` max `254` hosts `/24`, `1..8` ports default `[22, 80, 443, 4490, 41794, 41795]`, `perProbeTimeoutMs` `250..3000`, `totalTimeoutMs` `2000..30000`, 1 concurrent scan/pid `409 ip_scan_in_progress`, platform concurrency `4` on 3-Series `CF 3.5` / `8` on 4-Series `.NET 4.7.2`, `48 KiB` cap `truncated: true`, `501 ip_scan_unsupported` on older firmware), `targets` (`GET /targets`; also Resource `infinitybridge://processor/{pid}/targets`), `http_get` (`GET|HEAD` via `/targets/{targetId}/request`, optional `tlsPinSha256` TOFU pin; `409 tls_cert_untrusted` returns observed SHA-256 fingerprint), and `tcp_probe` (connect latency + optional passive banner). Works when `ai_read_only = true`.
    - `ib_remote_write` (`ai_read_only = false`): `targets_put` (`PUT /targets`, RFC1918 literal IPs only, `expectedRevision`, `dryRun`), `http_request` (`POST|PUT|PATCH|DELETE` with optional `tlsPinSha256`, `dryRun`), and `tcp_exchange` (`protocol="tcp"`, payload `<= 16 KiB`, response `<= 64 KiB`, `dryRun`). Chain `ip_scan` -> `targets_put` -> `http_get`/`tcp_probe`/SSH/SFTP.

## Safety Reminders
- Check `IPT -P:1..10` across all slots before changing Ethernet device IP-IDs.
- Use `DBGSIGNAL:<slot> RESET`, `TIME OFF`, `ALL OFF` before closing interactive SSH debugger sessions.
- Keep production and read-only processor UUIDs configured externally via `INFINITY_FORBIDDEN_PIDS` / `INFINITY_READONLY_PIDS` when calling `scripts/mcp_simpl_lab.py`.
