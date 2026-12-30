# UniFi Network APIs, Credentials, Discovery & SSH/CLI Reference (Network 8.x–10.x)

## 0. Required Credentials & Account Types (Read Before Connecting)

UniFi uses **four distinct credential surfaces** — **always ask for `UNIFI_API_KEY` first** (and never a Cloud SSO account with 2FA):

| Priority / Purpose | Account / Token Type | Where to Create in UniFi UI | Env Var(s) | Works With MFA? |
| :--- | :--- | :--- | :--- | :--- |
| **1. Default — Official Integration API v1 (Local)** | **Local API Key** | *Control Plane → Integrations* (or *Settings → Integrations*) | `UNIFI_API_KEY` | **Yes** (key-based) |
| **2. Remote — Site Manager Cloud & Connector Proxy** | **UI.com API Key** | [`unifi.ui.com/settings/api-keys`](https://unifi.ui.com/settings/api-keys) | `UNIFI_API_KEY` + `--console-id` | **Yes** (key-based) |
| **3. Fallback only — Local Controller REST API** *(only when unsupported by Integration API v1: `port_overrides`, `portconf`, `poe-cycle`)* | **Local-Only Admin** (*Site Admin* or *Super Admin*) | *Admins & Users → Add Admin → **Restrict to Local Access Only*** | `UNIFI_USERNAME` + `UNIFI_PASSWORD` | **No — MUST be Local-Only (no UI.com Cloud 2FA)** |
| **4. Switch & AP SSH Diagnostics** (`swctrl`, `mca-dump`) | **Device SSH Auth** (user + pass or SSH pubkey) | *Settings → System → Advanced → Device Authentication* | SSH client | N/A |
| **5. Gateway SSH Diagnostics** (`UDM`/`UCG`: `tcpdump`, `iptables`, `ubnt-systool`) | **`root` + Console SSH Password** *(NOT the Site Admin password!)* | *Control Plane → Console → SSH* | SSH client (`ssh root@<gw-ip>`) | N/A |

### Secure Out-of-Band Entry for AI Agents (Antigravity, Codex CLI, Claude Code, OpenCode, Cursor)

> **Never type passwords or API keys into the AI chat.** Instead, save credentials **once** from your own local terminal into the OS-encrypted vault (**Windows DPAPI** / **macOS Keychain** / Linux `0600`). The agent invokes `--profile <name>` and `unifi_tool.py` decrypts secrets **in memory only** — the LLM never sees the password or key.

```powershell
# 1. Run ONCE in your own terminal (outside AI chat) — hidden prompt, zero echo:
python scripts/unifi_tool.py auth-save --profile casa-norte --host https://192.168.1.1 --insecure

# 2. Verify saved profile metadata (never prints secrets):
python scripts/unifi_tool.py auth-list

# 3. Any AI agent (Antigravity, Codex, Claude Code, OpenCode) can now run safely without secrets:
python scripts/unifi_tool.py --profile casa-norte vlans
python scripts/unifi_tool.py --profile casa-norte export-snapshot --out .\snapshot.json

# 4. Remove a profile when no longer needed:
python scripts/unifi_tool.py auth-delete --profile casa-norte
```

- **Storage locations:** Windows DPAPI blobs live at `%USERPROFILE%\.unifi-skill\profiles\<profile>.json` (encrypted strictly for the current Windows user, same pattern as `%USERPROFILE%\.infinitybridge\agent-api-key.dpapi`); macOS stores secrets in Keychain (`infinitybridge.unifi.<profile>.*`); Linux sets `chmod 0600`.
- **Resolution precedence:** Shell env vars (`UNIFI_API_KEY`, `UNIFI_USERNAME`, `UNIFI_PASSWORD`) → Encrypted OS profile (`--profile` / `UNIFI_PROFILE` / `default`) → interactive TTY prompt (`auth-save` refuses non-TTY execution so an agent cannot capture passwords via chat).

### Alternative: Ephemeral Session Env Vars (No Disk Storage)
```powershell
# PowerShell (ephemeral session only)
$env:UNIFI_API_KEY = "<api-key>"                  # Official Integration API v1 or Site Manager Cloud
$env:UNIFI_USERNAME = "unifi-automation"          # Local-Only Admin (no UI.com 2FA)
$env:UNIFI_PASSWORD = Read-Host -AsSecureString | ForEach-Object { [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($_)) }
```
```bash
# Bash / zsh
export UNIFI_API_KEY="<api-key>"
export UNIFI_USERNAME="unifi-automation"
read -rs UNIFI_PASSWORD && export UNIFI_PASSWORD
```

---

## 0.5 Discovering Ubiquiti UniFi Equipment on the Network

When the console/switch IP is unknown, use these four methods in order (or run `python scripts/unifi_tool.py discover`):

1. **Ubiquiti L2 Discovery Protocol (UDP `10001` Broadcast — Zero Credentials):**
   - Sends the standard 4-byte v1 discovery probe (`0x01 0x00 0x00 0x00`) to `255.255.255.255:10001`.
   - Every UniFi Gateway (`UDM`/`UCG`/`UXG`), Switch (`USW`), and AP (`U6`/`U7`/`UAP`) on the local L2 broadcast domain replies with TLV metadata: **Model, Hostname, IPv4, MAC, Firmware, Uptime**.
   - Works even on un-adopted or factory-default devices; requires the host running the script to be on the Management VLAN (or same L2 segment) and Windows Firewall not blocking UDP replies.
2. **ARP Table + Ubiquiti IEEE OUI Lookup (Fallback when UDP `10001` is blocked):**
   - `unifi_tool.py discover --arp` parses local `arp -a` entries and filters known Ubiquiti MAC prefixes (`fc:ec:da`, `74:83:c2`, `74:ac:b9`, `78:8a:20`, `80:2a:a8`, `24:5a:4c`, `68:d7:9a`, `d0:21:f9`, `e0:63:da`, `e4:38:83`, `f4:92:bf`, `b4:fb:e4`, `9c:05:d6`, `ac:8b:a9`, `60:22:32`, `28:70:4e`, `1c:0b:8b`, `94:2a:6f`, etc.).
3. **Gateway IP & Controller Port Probe:**
   - UniFi OS Consoles (`UDM`/`UCG`/`CKG2+`): default gateway IP (e.g., `https://192.168.1.1`) on **TCP `443`** (`/proxy/network/...`).
   - Standalone Self-Hosted Network Server: `https://<server-ip>:8443` (often resolves via DNS hostname `unifi`).
4. **Remote / Multi-Site Cloud Discovery (`api.ui.com` — Works Behind CGNAT):**
   - With `UNIFI_API_KEY` set: `python scripts/unifi_tool.py discover --cloud` calls `GET https://api.ui.com/v1/hosts` to list all UniFi consoles, their `consoleId`, WAN/LAN IPs, and firmware versions.

```powershell
# Local L2 UDP 10001 + ARP OUI discovery (no credentials needed)
python scripts/unifi_tool.py discover

# Remote fleet console discovery via Site Manager Cloud API (requires UNIFI_API_KEY)
python scripts/unifi_tool.py discover --cloud
```

---

## 1. Choosing the Right UniFi API Surface

| Surface | Base URL | Auth | Best For | Current Limitations |
| :--- | :--- | :--- | :--- | :--- |
| **Official Local Integration API v1** | `https://{console}/proxy/network/integration/v1/` | `X-API-Key: <key>` (generated in *Control Plane → Integrations*) | Reading sites, devices, clients; CRUD for `networks` (VLANs), `wifi-broadcasts`, `firewall/zones`, `firewall/policies`, `acl-rules`, `hotspot/vouchers`. | No site CRUD (`/sites` is RO). Switch port profiles (`portconf`) & fine-grained per-port `port_overrides` remain on Local Controller REST API. |
| **Site Manager Cloud API + Connector Proxy** | `https://api.ui.com/v1/` & `https://api.ui.com/v1/connector/consoles/{consoleId}/proxy/network/integration/v1/` | `X-API-Key: <key>` (`unifi.ui.com/settings/api-keys`) | Multi-site fleet inventory (`/hosts`, `/sites`, `/devices`, `/isp-metrics`, `/sd-wan`) and remote access to consoles behind CGNAT via Connector Proxy. | Native `/v1/*` endpoints are fleet-level RO. Connector Proxy into local `integration/v1` requires **UniFi OS Firmware >= 5.0.3**. |
| **Local Controller REST API (v1 & v2)** | UniFi OS: `https://{console}/proxy/network/api/s/{site}/...`<br>Standalone: `https://{host}:8443/api/s/{site}/...` | `X-API-Key: <key>` (works on UniFi Network 9.x/10.x for `stat/device`, `stat/sta`, `rest/networkconf`, `rest/portconf`, `rest/setting`, `PUT /rest/device/{_id}`) **or** cookie login (`/api/auth/login` + `X-CSRF-Token`) | **Full switch port management**: `rest/portconf`, `rest/device/{_id}` (`port_overrides`, `stp_priority`, `multicast_router_mode`), `cmd/devmgr` (`power-cycle`), `stat/device`, `rest/networkconf`, `rest/setting` (`igmp_snooping`, `mdns`). | Unofficial/controller-versioned schemas; always read existing object before `PUT`. Note `integration/v1/.../wifi-broadcasts` may return `404` on some FW versions. |

> **OpenAPI Spec:** Every UniFi Network 9.x/10.x console exposes its exact version-matched Integration API OpenAPI schema under **Control Plane → Integrations**.

---

## 2. Verified Local Controller REST API Payloads

*(Prefix `/proxy/network` on UniFi OS gateways UDM/UCG/CKG2+; omit on standalone self-hosted controllers.)*

### A. Create / Update VLAN (`rest/networkconf`)
- **Endpoints:** `GET`/`POST /proxy/network/api/s/{site}/rest/networkconf`, `PUT`/`DELETE .../rest/networkconf/{_id}`
```json
{
  "name": "Control",
  "purpose": "corporate",
  "vlan_enabled": true,
  "vlan": 20,
  "ip_subnet": "10.20.0.1/24",
  "dhcpd_enabled": true,
  "igmp_snooping": false,
  "mdns_enabled": true
}
```
- The returned `_id` (24-char hex) is referenced by `portconf` and `port_overrides` (`native_networkconf_id`, `excluded_networkconf_ids`).

### B. Switch Port Profiles (`rest/portconf`)
- **Endpoints:** `GET`/`POST`/`PUT`/`DELETE /proxy/network/api/s/{site}/rest/portconf[/{_id}]`

### C. Assign Native/Tagged VLANs & PoE to Switch Ports (`rest/device/{_id}`)
1. `GET /rest/networkconf` → map VLAN IDs to `_id`.
2. `GET /stat/device/{mac}` (or `GET /rest/device`) → obtain switch `_id` and current `port_overrides` array.
3. Merge/update entries by `port_idx` and **strip any `_id` from `excluded_networkconf_ids` that no longer exists in `rest/networkconf`** (prevents HTTP 400 `api.err.InvalidExcludedNetworkConf`).
4. `PUT /proxy/network/api/s/{site}/rest/device/{_id}` with the full `port_overrides` array:
```json
{
  "port_overrides": [
    {
      "port_idx": 3,
      "name": "Crestron CP4-R",
      "setting_preference": "manual",
      "poe_mode": "auto",
      "forward": "native",
      "native_networkconf_id": "632b69bf2bf3f01342ac7909",
      "tagged_vlan_mgmt": "block_all"
    },
    {
      "port_idx": 25,
      "name": "AP Living Room",
      "setting_preference": "manual",
      "poe_mode": "auto",
      "forward": "customize",
      "native_networkconf_id": "632b69bf2bf3f01342ac7901",
      "tagged_vlan_mgmt": "custom",
      "excluded_networkconf_ids": ["632b69bf2bf3f01342ac7930"]
    }
  ]
}
```
- **Verified Enums:**
  - `poe_mode`: `"auto"`, `"off"`, `"passthrough"`, `"pasv24"`
  - `forward`: `"all"` (Allow All), `"native"` (Block All tagged), `"customize"` (Custom tagged filter)
  - `tagged_vlan_mgmt`: `"auto"` (Allow All / Trunk), `"block_all"` (Access port), `"custom"` (uses `excluded_networkconf_ids` — VLANs NOT listed are allowed)

### D. PoE Port Power-Cycle (`cmd/devmgr`)
- **Endpoint:** `POST /proxy/network/api/s/{site}/cmd/devmgr`
```json
{
  "cmd": "power-cycle",
  "mac": "fc:ec:da:4b:b3:31",
  "port_idx": 5
}
```

### E. Read Telemetry & Zone-Based Firewall
- `GET /proxy/network/api/s/{site}/stat/device[/{mac}]` — live `port_table`, `port_overrides`, `lldp_table`, STP priorities, PoE wattage, firmware.
- `GET /proxy/network/api/s/{site}/stat/sta` — active clients (IP, MAC, VLAN/network, switch port or AP/RSSI).
- `GET /proxy/network/v2/api/site/{site}/firewall/zone` — ZBF zones and bound VLAN interfaces.
- `GET /proxy/network/v2/api/site/{site}/firewall-policies` — user-defined and `predefined` ZBF rules (`index`, `action`, `source.zone_id`, `destination.zone_id`, hit counters).

---

## 3. Read-Only SSH / CLI Diagnostics (Switches & Gateways)

> **Persistence Warning:** CLI changes (`swctrl`, `iptables`) are temporary overlays wiped on controller reprovision, firmware update, or reboot. Use SSH only for diagnostics/verification.

### A. Modern USW Switches (Gen2 / Gen3 / Pro / Pro Max / Enterprise / HD — BusyBox `swctrl`)
```bash
swctrl mac show                     # MAC address table per VLAN/port
swctrl igmp show                    # IGMP snooping groups & querier state
swctrl multicast show               # Multicast forwarding table
swctrl stp show                     # RSTP root bridge, priorities & per-port state
swctrl poe show                     # Per-port PoE class, wattage, voltage, status
swctrl port show                    # Link speed, duplex, Rx/Tx errors
mca-dump | grep -i -E "stp|igmp"    # Full provisioned controller JSON state
```
*(Emergency temporary PoE toggle: `swctrl poe set off id <port>` / `swctrl poe set auto id <port>`.)*

### B. Legacy Gen1 / EdgeSwitch-Derived USW Switches (FastPath CLI)
```text
telnet localhost
enable
show mac-addr-table
show mac-addr-table interface 0/5
show spanning-tree
show igmpsnooping
show igmpsnooping querier
```

### C. UniFi Gateways (UDM Pro / SE / Pro Max / UCG / UXG)
```bash
ubnt-device-info summary
ubnt-systool cputemp && ubnt-systool cpuload && ubnt-systool portstatus

# Live packet captures on bridge br0 or VLAN interface (e.g., br20, br30)
tcpdump -i br0 -nnvv 'udp port 5353'                      # mDNS
tcpdump -i br30 -nnvv 'igmp'                              # IGMP queries/reports
tcpdump -i br20 -nnvv 'udp port 2647 or host 224.0.37.42' # Lutron multicast
tcpdump -i br0 -nnvv -w /tmp/capture.pcap 'udp port 5353' # Export for Wireshark

# Firewall rule counters (note: modern UniFi OS uses nftables underneath)
iptables -L -v -n
iptables -L FORWARD -v -n --line-numbers
iptables -t nat -L -v -n
```
