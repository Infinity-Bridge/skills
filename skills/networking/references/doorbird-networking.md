# DoorBird IP Video Door Stations & Indoor Monitors Networking Guide (Crestron + UniFi)

Primary sources: DoorBird LAN API (`/bha-api/`), ControlWorks *DoorBird Crestron Home Driver v1.0.8* (`DoorBirdCH`), Crestron Rava SIP Intercom guidelines, and Ubiquiti UniFi Network 8.x–10.x.

---

## 1. Hardware, OUI & PoE Specifications

- **IEEE MAC OUI:** **`1c:ca:e3`** (*Bird Home Automation GmbH*) — printed on each unit's physical **Digital Passport**. Dual Ethernet/WiFi units have separate Ethernet and WiFi MACs.
- **DHCP-Only Architecture (CRITICAL):** DoorBird units **do NOT support configuring a static IP on the device**. You **MUST create a DHCP Reservation (Fixed IP)** on the UniFi gateway/router mapped to the unit's `1c:ca:e3:...` MAC so Crestron Home, SIP touchscreens, and ONVIF never lose connectivity after a reboot or lease expiry.

| Model Series | Role | Power / PoE | Notes |
| :--- | :--- | :--- | :--- |
| **`D11xx` / `D1812`** (`D1101V`, `D1101KV`, `D1102FV`, `D1812`) | IP Video Door Stations | **IEEE `802.3af` Mode A PoE** (or 15 VDC) | Supports **DoorBird Connect / Crestron Rava Group Calling** (up to 8 touch panels) + manual P2P SIP + LAN API. |
| **`D21xx` / `D10x` / `D20x`** (`D2101V`, `D2101KV`, `D21DKV`, etc.) | IP Video Door Stations (Residential / MDU) | **IEEE `802.3af` Mode A PoE** (or 15 VDC) | Manual P2P SIP calling to Crestron TSW panels + LAN API + ONVIF/RTSP. |
| **`A1101`** | IP Video Indoor Station (Touch Monitor) | **IEEE `802.3af` PoE** (or 15 VDC) | Also DHCP-only; reserve Fixed IP on same VLAN as door station. |
| **`A1121`** | IP Access Control Keypad / RFID | **IEEE `802.3af` PoE** (or 15 VDC) | Supported by Crestron Home DoorBird driver for RFID/keypad events. |
| **`A1081`** | IP I/O Door Controller (External Relays) | 15 VDC / PoE *(check SKU)* | Pairs over LAN with DoorBird station (same L2 VLAN recommended); exposed automatically to Crestron Home driver after processor reboot. |

---

## 2. Complete DoorBird Port & Protocol Table

| Port | Proto | Direction | Service / Protocol | Notes |
| :--- | :--- | :--- | :--- | :--- |
| **80** | TCP | Crestron / Client → DoorBird | **DoorBird LAN API (`/bha-api/`) & ONVIF** | Default port for ControlWorks Crestron Home driver (`secure: false`). Relay triggers (`relay.cgi`), snapshots, schedules, status. Requires dedicated DoorBird user with **`API-Operator` / all permissions** (not `xxxx0000` admin). |
| **443** | TCP | Crestron / Client → DoorBird & DoorBird → WAN | **HTTPS LAN API & DoorBird Cloud** | Local HTTPS API; outbound WAN for DoorBird mobile app push, cloud recording, firmware, and **Party Mode (Hold Open)** (cloud-dependent). |
| **554** | TCP | Crestron / NVR → DoorBird | **RTSP Video/Audio Stream** | `rtsp://<ip>:554/mpeg/media.amp` (H.264 stream; used for ONVIF camera tile in Crestron Home & NVRs). |
| **8557** | TCP | Client → DoorBird | **RTSP-over-HTTP (Alternate)** | Alternate DoorBird/BirdGuard streaming port. |
| **5060** | UDP / TCP | Bidirectional (DoorBird ↔ TSW / PBX) | **SIP Signaling (P2P / Rava)** | Call setup/teardown between DoorBird and Crestron TSW-x70/x80 touchpanels (`5061` if SIP-TLS). **Max 1 concurrent SIP call** across all devices (including DoorBird App); `180 s` auto-hangup. |
| **RTP Dynamic** | UDP | Bidirectional (DoorBird ↔ TSW) | **SIP Audio/Video Media (RTP)** | High-numbered UDP media stream ports during active SIP/Rava intercom calls. |
| **9783** *(unique per unit)* | TCP | **DoorBird → Crestron Home Processor** | **ControlWorks Event Notification Webhook** | Unsolicited HTTP callbacks for Doorbell, Motion, RFID, Fingerprint, Keypad, Generic events. **MUST be unique per DoorBird on the same processor** (e.g. `9783`, `9784`, `9785`). |
| **6524 / 35344** | UDP | DoorBird → Local Broadcast | **Local Event & Keep-Alive Broadcasts** | Keep-alive every ~7 s + encrypted local event pushes (`doorbell`, `motion`). Local L2 subnet only (does not cross VLANs without a broadcast relay). |
| **3702** | UDP | Local Multicast (`239.255.255.250`) | **ONVIF WS-Discovery** | Local ONVIF camera auto-discovery (bypassable with static DHCP IP). |
| **5353** | UDP | Local Multicast (`224.0.0.251`) | **mDNS / Bonjour** | Local DoorBird App discovery. |
| **53 / 123 / 80 / 443** | UDP/TCP | DoorBird → WAN | **DNS, NTP & DoorBird Cloud** | Required for app remote answering, push notifications, and firmware. **Zero inbound WAN port forwards.** |

---

## 3. Finding DoorBird & Assigning UniFi Fixed IP via CLI

1. **Discover DoorBird on the local LAN** (matches OUI `1c:ca:e3` in ARP table alongside UniFi UDP `10001`):
   ```powershell
   python scripts/unifi_tool.py discover
   ```
   Or query active clients on your UniFi controller:
   ```powershell
   python scripts/unifi_tool.py --profile <site> clients --query 1c:ca:e3
   ```
   *(Initial setup in the DoorBird mobile app: Settings → Administration → Magnifying Glass requires your phone to be on the **same L2 VLAN** as the DoorBird.)*
2. **Reserve a Fixed IP (DHCP Reservation) on UniFi** (dry-run first, then `--apply`):
   ```powershell
   python scripts/unifi_tool.py --profile <site> set-fixed-ip --mac 1c:ca:e3:aa:bb:cc --ip 10.20.0.41 --vlan 20 --name "DoorBird-Porton"
   python scripts/unifi_tool.py --profile <site> set-fixed-ip --mac 1c:ca:e3:aa:bb:cc --ip 10.20.0.41 --vlan 20 --name "DoorBird-Porton" --apply
   ```
   Then power-cycle the DoorBird's PoE switch port so it immediately pulls the new reserved IP:
   ```powershell
   python scripts/unifi_tool.py --profile <site> poe-cycle --switch "<switch-name>" --port <idx> --apply
   ```

---

## 4. VLAN Placement & UniFi Security Hardening (Outdoor Cable Risk!)

Because a DoorBird sits **physically outside the building**, its Cat6 cable is an exposed attack surface. Choose one of two engineered options:

### Option A: `VLAN 20 Control` + Outdoor Switch Port MAC Allowlist *(Simplest for Rava Group Calling)*
- **Pros:** Same L2 domain as Crestron Home (`CP4-R`/`MC4-R`), `TSW-x70/x80` panels, `A1101` indoor monitors, and `A1081` I/O controllers — **DoorBird Connect / Rava Group Calling (`D11xx`/`D1812`)**, ONVIF WS-Discovery, and `UDP 6524` local events work natively with zero firewall rules.
- **Mandatory Outdoor Port Hardening:** On the UniFi switch port feeding the outdoor DoorBird, enable **MAC Address Allowlist / Port Security (802.1X or UniFi Port Manager MAC Restrict)** pinned strictly to the DoorBird's `1c:ca:e3:...` MAC address so plugging an external laptop into the outdoor cable drops immediately.

### Option B: `VLAN 40 Security` + Explicit UniFi Zone-Based Firewall (ZBF) Rules *(Maximum Physical Isolation)*
Use when strict IT/security policy forbids placing outdoor drops on `VLAN 20`. Configure these ZBF rules above inter-zone blocks:
1. **`Control (20)` → `DoorBird IP Group (40)`:** `Allow` `TCP 80, 443, 554, 8557`, `UDP/TCP 5060` + RTP UDP ports (**Auto Allow Return = ON**).
2. **`DoorBird IP Group (40)` → `Crestron Home Processor IP (20)`:** `Allow` **`TCP 9783`** *(plus `9784`, `9785`, etc. if multiple DoorBirds — required for unsolicited webhook callbacks!)*.
3. **`DoorBird IP Group (40)` → `Crestron TSW Panel IP Group (20)`:** `Allow` **`UDP/TCP 5060` + RTP UDP ports** *(required for DoorBird-initiated P2P SIP intercom calls)*.
4. **`Security (40)` → `External (WAN)`:** `Allow` `TCP 443, 80`, `UDP 53, 123` (DoorBird Cloud + NTP).
5. *Caveat:* **Rava Group Calling** and **DoorBird App local discovery** require same-L2 broadcast/multicast; use Manual P2P SIP + Fixed IP + ONVIF static IP when isolating on `VLAN 40`.

---

## 5. Crestron Home Integration & UniFi Troubleshooting Gotchas

1. **Dedicated DoorBird API User:** In DoorBird App (*Settings → Administration → User → Settings → Add*), create a dedicated user (e.g. `Crestron`) with **all permissions (`API-Operator`) checked**. Do **not** use the `xxxx0000` admin account for normal driver polling (admin credentials are only needed for cloud **Party Mode / Hold Open**).
2. **Doorbell Button Doesn't Trigger Crestron Home / NAX Chime:**
   - Verify **DoorBird → Crestron Home `TCP 9783`** (or assigned unique port) is allowed in ZBF and does not collide with another DoorBird driver instance.
   - Note: In Crestron Home (`DoorBirdCH` v1.0.8), triggering native Touch Screen / **DM NAX** doorbell chimes from an extension driver event uses a Crestron processor Relay Output wired to a Digital Input configured as a Crestron Home Doorbell device.
3. **One-Way Audio / Dropped SIP Calls on TSW Panels or IP Phones:**
   - Ensure **SIP ALG / SIP conntrack** is disabled in UniFi (*Settings → Security → Connection Tracking → SIP = OFF*) AND on any upstream ISP router.
   - Confirm bidirectional **UDP/TCP `5060`** + RTP UDP ports (`10000–20000`) are open, and verify no other device already holds DoorBird's **single concurrent P2P SIP call slot** (use a local PBX Ring Group for simultaneous ringing across desk IP phones + TSWs — see [sip-voip-networking.md](sip-voip-networking.md)).
4. **DoorBird Goes "OFFLINE" After Power Outage:**
   - Almost always a DHCP lease IP change because no UniFi Fixed IP reservation was set, or ControlWorks 30-minute trial expired without outbound WAN access during license activation (`[CWCOMMAND RETRYAUTH]` in Toolbox Text Console).
5. **Port Isolation = OFF:** Keep Switch **Port Isolation = OFF** on ports serving DoorBird, `A1101`, `A1081`, and Crestron gear.
