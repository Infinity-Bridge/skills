# UniFi Architecture, VLANs, Switching & Zone-Based Firewall (Network 8.x–10.x)

## 1. Recommended Minimal VLAN Architecture (Default: 3 VLANs — or 2 Without AVoIP)

Keep VLAN count as small as physics and security allow. Only **two boundaries** are technically non-negotiable:
1. **AVoIP (`VLAN 30`) MUST stay isolated** from Control/Main/WiFi (NVX/NAX/Dante require IGMP Snooping ON + Querier + Pro AV QoS and must NEVER reach AP trunks, whereas Lutron `224.0.37.42` + AirPlay/mDNS need IGMP Snooping OFF). *(Omit `VLAN 30` completely on projects without NVX/NAX/Dante → **2 VLANs total**.)*
2. **Guest (`VLAN 70`) MUST stay isolated** from LAN/Control/Admin, while optionally allowing **AirPlay 2 & Spotify Connect** strictly to a dedicated `NAX_Streaming_Targets` IP group.

| VLAN ID | Name | Example Subnet *(never `10.10.10.0/24`)* | Endpoints | IGMP Snooping | mDNS Proxy | Passed to AP Trunks? |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1** *(Default)* | **Main / Control** | `10.10.0.0/24` *(or `192.168.1.0/24`)* | UniFi (GW/USW/APs), **Crestron** (`CP4-R`/`TSW`/`TST-1080`), **Lutron** (`HQP7`/`RR-PROC3`/`Q-POE-PNL`), **DM NAX `Adapter 1`** (Control/AirPlay/Spotify), **DoorBird** *(fixed DHCP IP + MAC Allowlist on outdoor switch port)*, cameras/NVR, owner laptops/phones/iPads, Apple TV, Sonos | **Off** *(required for Lutron `224.0.37.42`, mDNS, AirPlay, DoorBird)* | **On** *(paired with Guest `70`)* | **Native (Untagged)** |
| **30** *(only if AVoIP)* | **AVoIP** *(wired only)* | `10.30.0.0/24` | **Crestron DM NVX**, **DM NAX `Adapter 2`** (AoIP/AES67), **Dante**, **Q-SYS**, NDI | **On** + 1 manual Querier + Fast Leave | **Off** | **NEVER** *(prevents WiFi collapse)* |
| **70** | **Guest** | `10.70.0.0/24` | Visitor WiFi (blocked from LAN/Crestron/Lutron/cameras, **allowed AirPlay 2 & Spotify Connect to `NAX_Streaming_Targets`**) | Off | **On** *(paired with `VLAN 1`)* | **Tagged** |

> **Why this works cleanly:** Crestron, Lutron, DoorBird (Rava SIP + `TCP 9783`), owner iPads (`Crestron Home App`, `Lutron App`, `AirPlay 2`), and DM NAX `Adapter 1` all share L2 on `VLAN 1` with **zero cross-VLAN discovery friction**, while `VLAN 30` keeps multicast AVoIP wired-only and air-gapped, and `VLAN 70` isolates guests.
> **DM NAX Subnet Guard:** Never use `10.10.10.0/24` (or `/16` overlapping it) — DM NAX reserves `10.10.10.xxx` for internal bridging.

---

## 2. UniFi Zone-Based Firewall (ZBF) — Minimal 3-VLAN + Guest AirPlay 2 / Spotify Connect to NAX

Configured under **Settings → Security → Traffic & Firewall Rules** (Zone Matrix, evaluated **top-down**).

### Zone Mapping
- `Internal` *(built-in)*: `VLAN 1` (Main / Control / Management)
- `AVoIP` *(custom)*: `VLAN 30` (wired NVX / NAX Adapter 2 / Dante)
- `Guest_Media` *(custom — preferred over rigid Hotspot auto-block so AirPlay/Spotify rules evaluate cleanly)*: `VLAN 70`
- `Gateway` *(built-in)*: UniFi Console router interfaces
- `External` *(built-in)*: WAN interfaces

### UniFi Setup for Guest (`VLAN 70`) → DM NAX (`Adapter 1`) AirPlay 2 & Spotify Connect
1. **Create Network Object / IP Group `NAX_Streaming_Targets`:** Add ONLY the fixed/reserved IPs of the **DM NAX `Adapter 1`** streaming units (`DM-NAX-8ZSA`, `4ZSP`, `4ZSA-50`) and any guest-castable Apple TV / Sonos targets.
2. **Gateway mDNS Proxy (`Settings → Networks → mDNS Proxy`):** Set to **Custom** selecting **`VLAN 1 (Main/Control)`** and **`VLAN 70 (Guest)`** *(exclude `VLAN 30 AVoIP`)*.
3. **Guest WiFi SSID (`VLAN 70`) Settings:**
   - **`Client Device Isolation` = ON** (guests cannot talk to other guest devices).
   - **`Multicast & Broadcast Control` = OFF** *(CRITICAL: turning this ON drops `_airplay._tcp`, `_raop._tcp`, and `_spotify-connect._tcp` mDNS announcements before guests see the NAX zones)*.
4. **Exact ZBF Policy Order (Place `Allow` / explicit `Block` rules ABOVE blanket inter-zone `Block`):**

| # | Source Zone | Destination Zone / Object | Action | Ports / Protocol | Purpose & Return Traffic |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `Guest_Media` (`70`) | `Gateway` | **Allow** then **Block** | Allow `UDP 67/68` (DHCP), `TCP/UDP 53` (DNS), **`UDP 5353`** (mDNS); **Block** `TCP 22, 80, 443` | Gives guests internet + mDNS while blocking UniFi Console admin UI/SSH. |
| 2 | `Guest_Media` (`70`) | `Internal` → `NAX_Streaming_Targets` | **Block** *(explicit deny)* | **`TCP 22, 80, 443, 41794–41796, 49000, 49200, 50001`** | Protects NAX Web UI (`80/443`), SSH (`22`), and Crestron CIP/SCIP even on the target IPs. |
| 3 | `Guest_Media` (`70`) | `Internal` → `NAX_Streaming_Targets` | **Allow** | **AirPlay 2 + Spotify Connect:** `TCP 4070, 5000, 7000, 7100, 57621, 49152–65535`; `UDP 5353, 6000–6005, 49152–65535` | Enables local AirPlay 2 & Spotify Connect casting (**Auto Allow Return Traffic = ON**). *(Spotify Connect also works via WAN cloud if NAX `Adapter 1` has outbound `443/4070`.)* |
| 4 | `Guest_Media` (`70`) | `Internal` (`1`) & `AVoIP` (`30`) | **Block** | Any | Blocks guests from Crestron processors, Lutron, DoorBird, cameras, switches, and owner devices. |
| 5 | `Guest_Media` (`70`) | `External` (WAN) | **Allow** | Any | Guest internet access. |
| 6 | `Internal` (`1`) | `AVoIP` (`30`) | **Allow** | `TCP 22, 443, 41794–41796`, Dante/AES67 control | Allows Crestron processor & installer laptop to manage single-NIC NAX/NVX/Dante endpoints (**Auto Allow Return = ON**). |
| 7 | `AVoIP` (`30`) | `External` / `Internal` / `Guest_Media` | **Block** | Any | Air-gaps AVoIP multicast fabric (stateful return handled by Rule #6). |

> **Optional Commercial / Strict-IT Expansion (7 VLANs):** Only when corporate IT mandates full segmentation, split `VLAN 1` into `Management (1/10)`, `Control (20)`, `Security (40)`, `Main (50)`, and `IoT (60)` (`python scripts/network_audit.py plan --preset enterprise`), adding explicit ZBF rules for Crestron (`443, 41796, 49000, 49200, 50001`), Lutron (`8081, 8083, 8902`), and DoorBird (`80, 443, 554, 5060+RTP, 9783+`).

---

## 3. Switch Port Profiles, RSTP & Advanced Switch Standards

### Native vs. Tagged VLAN Management (`Port Manager` / `rest/portconf`)
- **Main / Control Access Ports** (Crestron, Lutron, DM NAX `Adapter 1`, cameras, owner PCs):
  - `Native VLAN`: `VLAN 1` | `Tagged VLAN Management`: **`Block All`**
  - **Outdoor DoorBird Port Hardening:** On `VLAN 1`, enable **UniFi Port MAC Allowlist** pinned strictly to the DoorBird's `1c:ca:e3:...` MAC so the exposed exterior Cat6 cable cannot be hijacked.
- **AVoIP Access Ports** (DM NVX, DM NAX `Adapter 2`, single-NIC `AUD-IO`/`BTIO`, Dante):
  - `Native VLAN`: `VLAN 30` | `Tagged VLAN Management`: **`Block All`** + UniFi **Pro AV QoS Profile**
- **Single-Cable 802.1Q DM NAX Ports** (`DM-NAX-XSP` PoE+ behind TVs, `4ZSA-50`, `8ZSA`/`4ZSP`/`AMP-X300` FW 3.2+ using onboard 802.1Q VLAN Tagging):
  - `Native VLAN`: `VLAN 1` (Control/Management/Streaming untagged) | `Tagged VLAN Management`: **`Custom`** → **ONLY `VLAN 30 (AVoIP)`** + UniFi **Pro AV QoS Profile** + `PoE: Auto` (for `XSP`).
- **Access Point (AP) Trunk Ports:**
  - `Native VLAN`: `VLAN 1` | `Tagged VLAN Management`: **`Custom`** → select **ONLY `VLAN 70 (Guest)`** *(NEVER include `VLAN 30 AVoIP`!)*.
- **Switch-to-Switch & Gateway Uplinks:**
  - `Native VLAN`: `VLAN 1` | `Tagged VLAN Management`: **`Allow All`** (plus UniFi **Pro AV QoS Profile** on every trunk carrying `VLAN 30`).

### RSTP Priorities & Loop Hygiene
Never leave all switches at default `32768` (prevents Sonos / daisy-chained devices from winning Root Bridge).
- **Mode:** **RSTP**
- **Priority Hierarchy (multiples of `4096`):** Core/Agg **`4096`** → Distribution **`8192`** → Access **`16384`** / **`20480`** / **`32768`**.
- **Access Ports:** Enable **STP Edge** + **BPDU Guard**.
- **Wireless Meshing:** **OFF globally** when all APs are hardwired.

### Switch Feature Settings

| Feature | Recommended Setting | AV / Automation Rationale |
| :--- | :--- | :--- |
| **EEE (802.3az / Green Ethernet)** | **OFF** | Breaks Crestron static IP/wake (OLH 5764) and injects PTPv2 jitter on NAX/Dante. |
| **Flow Control (802.3x)** | **OFF** on AVoIP/Control | PAUSE frames add jitter to PTPv2/Dante/NVX. |
| **Jumbo Frames (MTU 9000/9216)** | **OFF (1500 MTU)** | Not required by DM NVX or DM NAX; MTU mismatch drops packets. |
| **Storm Control** | **OFF** on AVoIP/discovery ports | Throttles PTPv2 (`UDP 319/320`) and mDNS. |
| **Loop Protection** | **ON** on edge/wall jacks | Permanently disables looped ports until manually cleared. |
| **Port Isolation** | **OFF** on `VLAN 1`/`VLAN 30`/AP ports | Blocks L2 Lutron `224.0.37.42`, Crestron CIP, DoorBird, and WiFi roaming. |
| **LLDP-MED** | **ON** | Lets `TSW-x70/x80` negotiate `15 W`/`18 W` instead of reserving `30 W` PoE+ Class 4. |
| **PoE Budget Headroom** | Keep **20–30% spare wattage** | Prevents sequential shutdowns on cold boot. Use solid copper Cat6/6A (never CCA). |

---

## 4. Critical UniFi Hardware Caveats

1. **UDM-Pro / UDM-SE / UDM-Pro Max Built-In 8-Port Switch:** Shares a **single 1 Gbps uplink to CPU**, no LACP, limited STP. Connect Core/AVoIP USW via **10 GbE SFP+ LAN port**.
2. **USW-Flex-Mini:** **No STP/RSTP**, **no LACP**, **no custom multi-VLAN trunks**, **no 802.1X** — never deploy in AV racks or AP trunks.
3. **USW-Flex-2.5G-8:** Flow Control applies only within internal port groups (1–4 vs. 5–10).
4. **USW PoE Lite:** Daisy-chained PC behind VoIP phone can trigger LLDP-MED fallback on reboot.
5. **UCG-Max / UCG-Fiber:** Verify built-in switch backplane/STP specs before placing AVoIP on built-in ports; prefer an external USW Pro/Pro Max/Aggregation core switch.
