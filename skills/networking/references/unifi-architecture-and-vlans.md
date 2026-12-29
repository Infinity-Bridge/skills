# UniFi Architecture, VLANs, Switching & Zone-Based Firewall (Network 8.x–10.x)

## 1. Reference 7-VLAN AV & Automation Taxonomy

| VLAN ID | Name | Example Subnet | Endpoints | IGMP Snooping | mDNS Proxy | Passed to AP Trunks? |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1** *(or 10)* | **Management** | `10.10.0.0/24` | UniFi Gateways, USW switches, APs, WattBox/PDUs, monitoring probes | Off | Off | **Native (Untagged)** |
| **20** | **Control** | `10.20.0.0/24` | Crestron (`CP4`/`CP4N`/`CP4-R`/`MC4-R`/`TSW`), Lutron (`HQP7`/`RR-PROC3`/`QP5`/`Q-POE-PNL`), `TST-1080`, DSP control, BMS | **Off** *(pure Control/Lutron)* | **On** *(paired with Main 50)* | **Only** if dedicated Control WiFi SSID exists |
| **30** | **AVoIP** | `10.30.0.0/24` | Crestron DM NVX, DM NAX (media NIC), Audinate Dante, AES67, Q-SYS, NDI | **On** + 1 manual Querier + Fast Leave | **Off** | **NEVER** |
| **40** | **Security** | `10.40.0.0/24` | UniFi Protect cameras/NVRs, access control, door stations/intercoms | Off | Off | Off *(unless WiFi cams)* |
| **50** | **Main / LAN** | `10.50.0.0/24` | Owner/staff laptops, phones, iPads (`Crestron ONE`, `Crestron Home App`, `Lutron App`), AirPlay controllers | Optional | **On** | **Tagged** |
| **60** | **IoT / Media** | `10.60.0.0/24` | Sonos, Apple TVs, smart TVs, voice assistants, appliances | Optional | **On** | **Tagged** |
| **70** | **Guest** | `10.70.0.0/24` | Visitor WiFi / isolated guest jacks | Off | Off | **Tagged** |

### Management VLAN Adoption-Loop Guard
UniFi hardware defaults to management on **VLAN 1 (Default)**. If migrating management to a custom VLAN (e.g., `VLAN 10`), ensure every gateway/switch/AP uplink passes that VLAN **before** changing the per-device *Network Override* (Management Network), or downstream switches/APs will drop into adoption loops.

### Control (`VLAN 20`) vs. AVoIP (`VLAN 30`) Separation
- **Always separate** on medium/large residential and commercial sites:
  1. Lutron officially requires unregistered multicast (`224.0.37.42`, UDP `2647`) to flood locally (**IGMP Snooping OFF**), whereas DM NVX/NAX/Dante require **IGMP Snooping ON + Fast Leave + manual IGMP Querier + Drop/Mrouter Unknown Multicast**.
  2. Keeps high-bitrate NVX streams (`750–950 Mbps`/stream) and PTPv2 clocking strictly off AP trunks and away from control processors.
  3. Allows enabling Jumbo Frames strictly on AVoIP if required by non-Crestron AVoIP gear without breaking 1500-MTU control endpoints (note: DM NVX and DM NAX do **not** require Jumbo Frames).
- **Converge only** on small single-switch audio-only jobs where IGMP Snooping + manual Querier + forward-unknown-multicast are verified and no APs carry the converged VLAN.

---

## 2. UniFi Network 9.x / 10.x Zone-Based Firewall (ZBF)

Configured under **Settings → Security → Traffic & Firewall Rules** (Zone Matrix). Policies evaluate **top-down** — place explicit `Allow` rules **above** inter-zone `Block` rules.

### Zone Mapping
- `Internal` *(built-in)*: `VLAN 50` (Main/Trusted) + `VLAN 1/10` (or place Management in a dedicated `Management` custom zone for stricter admin isolation)
- `Control` *(custom)*: `VLAN 20`
- `AVoIP` *(custom)*: `VLAN 30`
- `Security` *(custom)*: `VLAN 40`
- `IoT` *(custom or DMZ)*: `VLAN 60`
- `Hotspot` *(built-in)*: `VLAN 70` (Guest)
- `Gateway` *(built-in)*: UniFi Console router interfaces (DNS, DHCP, mDNS proxy, Web UI/SSH)
- `External` *(built-in)*: WAN interfaces

### Required Policy Matrix

| # | Source Zone | Destination Zone | Action | Ports / Protocol | Return Traffic / Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `Internal` (`50`) | `Control` (`20`) | **Allow** | TCP `443`, `41796` (SCIP), `49200` (CH5 WSS / Mobility), `50001` (Crestron Home App), `8081`, `8083` (Lutron LEAP) | **Auto Allow Return Traffic = ON** |
| 2 | `Management/Admin` | `Control` (`20`) | **Allow** | TCP `22` (SSH/SFTP), `443`, `41796`, `49000` (Configure Pro WSS), `8081`, `8083`, `8902` (Lutron Designer 25.4+), `4548` | **Auto Allow Return Traffic = ON** |
| 3 | `Control` (`20`) | `AVoIP` (`30`) | **Allow** | TCP `443`, `22`, `41794–41796`, Dante/AES67 control | **Auto Allow Return Traffic = ON** |
| 4 | `Control` (`20`) | `IoT` (`60`) | **Allow** | Scoped per device IP/port (Sonos, Apple TV, TVs, legacy LIP TCP `23` if on IoT) | **Auto Allow Return Traffic = ON** |
| 5 | `Internal`/`Control`/`IoT` | `Gateway` & Peer Zones | **Allow** | **UDP `5353`** (mDNS) | Required above block rules because stateless multicast bypasses stateful return tracking. Pair with Gateway **mDNS Proxy = Custom** (`50`, `20`, `60` only). |
| 6 | `Control`/`IoT`/`Security`/`Hotspot` | `Gateway` | **Allow** then **Block** | Allow UDP `67/68` (DHCP), TCP/UDP `53` (DNS), UDP `123` (NTP); **Block** TCP `22`, `80`, `443` | Hardens UniFi Console admin plane from non-admin VLANs. |
| 7 | `Control` (`20`) | `External` (WAN) | **Allow** | TCP `443`, `8883` (XiO Cloud & Lutron Cloud MQTTS), `7443`, `80`, UDP `123` | **Zero inbound WAN port forwards.** |
| 8 | `AVoIP` (`30`) | `External`/`Internal`/`IoT`/`Hotspot` | **Block** | Any | Air-gaps AVoIP multicast fabric. |
| 9 | `Security` (`40`) | `Internal`/`Control`/`AVoIP`/`IoT` | **Block** | Any *(except explicit SIP/RTSP intercom ports to TSW if needed)* | Isolates cameras/intercoms. |
| 10 | `Control`/`IoT` | `Internal` (`50`) | **Block** | Unsolicited New | Return traffic handled automatically by Policy #1. |

---

## 3. Switch Port Profiles, RSTP & Advanced Switch Standards

### Native vs. Tagged VLAN Management (`Port Manager` / `rest/portconf`)
- **Access Ports** (Crestron, Lutron, NVX, NAX, Dante, cameras, workstations):
  - `Native VLAN`: Target VLAN (`20`, `30`, `40`, `50`, `60`)
  - `Tagged VLAN Management`: **`Block All`** (`tagged_vlan_mgmt: "block_all"`, `forward: "native"`)
- **Access Point (AP) Trunk Ports**:
  - `Native VLAN`: Management (`1` or `10`)
  - `Tagged VLAN Management`: **`Custom`** — ONLY wireless SSID VLANs (`50`, `60`, `70`, and `20` *only* if a Control WiFi SSID exists). **NEVER include `VLAN 30 AVoIP`.**
- **Switch-to-Switch & Gateway Uplinks**:
  - `Native VLAN`: Management (`1` or `10`)
  - `Tagged VLAN Management`: **`Allow All`** (or `Custom` with all required downstream VLANs).

### RSTP Priorities & Loop Hygiene
Never leave all switches at default `32768` (causes random root bridge elections and drops if a Sonos speaker or daisy-chained device advertises a lower bridge ID).
- **Mode:** **RSTP**
- **Priority Hierarchy (multiples of `4096`):**
  - Core / Aggregation Switch (Root Bridge): **`4096`** *(reserves `0` for future upstream core)*
  - Distribution / MDF–IDF Switches: **`8192`**
  - Access / Edge Switches: **`16384`**, **`20480`**, **`32768`** (+`4096` per hop)
- **Access Ports:** Enable **STP Edge** + **BPDU Guard**.
- **Wireless Meshing:** **OFF globally** when all APs are hardwired (eliminates wired-to-wireless bridge loops).

### Switch Feature Settings

| Feature | Recommended Setting | AV / Automation Rationale |
| :--- | :--- | :--- |
| **EEE (802.3az / Green Ethernet)** | **OFF** | Breaks Crestron static IP/wake (OLH 5764) and injects PTPv2 jitter on NAX/Dante. |
| **Flow Control (802.3x)** | **OFF** on AVoIP/Control | PAUSE frames add jitter to PTPv2/Dante/NVX; use selectively only for non-realtime 10G→1G bulk transfers. |
| **Jumbo Frames (MTU 9000/9216)** | **OFF (1500 MTU)** default | Not required by DM NVX or DM NAX; mismatched MTU across hops causes silent frame drops. Enable only if every switch + NIC on a dedicated VLAN requires it. |
| **Storm Control** | **OFF** on AVoIP/discovery ports; tuned PPS on user ports | Aggressive multicast PPS limits throttle PTPv2 (`UDP 319/320`), NVX, and mDNS. |
| **Loop Protection** | **ON** on edge/wall jacks | Permanently disables a looped port until manually re-enabled in UI (protects against unmanaged mini-switches). |
| **Port Isolation** | **OFF** on Control/AVoIP/LAN/APs; **ON** only on Guest/untrusted CCTV | Blocks same-switch L2 east-west comms (`224.0.37.42`, CIP, LEAP, roaming). |
| **LLDP-MED** | **ON** | Required for TSW-x70/x80 to negotiate `15 W`/`18 W` instead of reserving full `30 W` PoE+ Class 4. |
| **PoE Budget Headroom** | Keep **20–30% spare wattage** | Prevents sequential port shutdowns during cold boot / thermal peak. Use solid pure copper Cat6/6A (never CCA). |

---

## 4. Critical UniFi Hardware Caveats

1. **UDM-Pro / UDM-SE / UDM-Pro Max Built-In 8-Port Switch:** All 8 RJ45 ports share a **single 1 Gbps uplink to the CPU**, lack LACP/LAG, and lack full enterprise STP root controls. **Rule:** Connect the Core/Aggregation USW switch to the UDM's **10 GbE SFP+ LAN port**; reserve built-in RJ45 ports only for low-bandwidth management/IoT.
2. **USW-Flex-Mini:** **No STP/RSTP**, **no LACP/LAG**, **no custom multi-VLAN trunks**, **no 802.1X**. **Rule:** Never use in AV racks, AP uplinks, or anywhere a loop or AVoIP can occur.
3. **USW-Flex-2.5G-8:** Flow Control operates only within internal port groups (ports 1–4 vs. 5–10).
4. **USW PoE Lite:** Rebooting a VoIP phone with a daisy-chained PC can trigger an LLDP-MED failure dropping the phone onto the native VLAN.
5. **UCG-Max / UCG-Fiber:** Verify exact built-in switch backplane/STP datasheet specs before routing AVoIP through built-in ports; prefer an external USW Pro/Pro Max/Aggregation core switch.
