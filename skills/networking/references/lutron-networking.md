# Lutron Ethernet Networking Reference (HomeWorks QSX, RadioRA 3, Athena & Legacy)

Primary sources: Lutron *Residential Systems Networking Guide*, Lutron *Athena Commercial IT Implementation Guide (P/N 040453)*, Lutron App Note #760 (*HomeWorks 16.0+ / QSX*), Lutron App Note #731 (*RadioRA 2 / HomeWorks QS*).

## 1. Port, Protocol & Multicast Table

### A. Local LAN Protocols

| Protocol / Function | Transport & Port | Systems | Engineering Notes |
| :--- | :--- | :--- | :--- |
| **LEAP** (Lutron Extensible Application Protocol) | **TCP `8081`** (JSON-over-TLS / **mTLS**) | HomeWorks QSX (`HQP7-1`/`-2`), RadioRA 3 (`RR-PROC3`), Athena (`QP5`/`QP6`), Caséta / Caséta Pro | Primary local integration API (**Crestron Home, SIMPL, HA**) and local Lutron App control. Authenticated via 1-time physical button pairing (mTLS client cert), not password. |
| **LEAP Auxiliary / Commissioning** | **TCP `8083`** (mTLS, IPv4/IPv6) | QSX, RadioRA 3, Athena | Used alongside `8081` between Lutron Designer, processors, gateways, touchscreens, and local APIs. |
| **Lutron Designer (v25.4+)** | **TCP `8902`** (mTLS) | QSX, RadioRA 3, Athena | Startup/programming & mTLS services (replaces legacy port `51023`). |
| **Legacy LIP (Telnet)** | **TCP `23`** | HomeWorks QS, RadioRA 2, Caséta Pro (`L-BDGPRO2`) | Plaintext Telnet integration. **NOT supported on QSX or RadioRA 3.** |
| **SFTP / Maintenance** | **TCP `22`** | QSX, RadioRA 3, legacy | Local database/system maintenance. |
| **Local Inter-Device** | **TCP `4548`** | HomeWorks / RadioRA / Designer | Local processor & commissioning comms. |
| **mDNS / Bonjour** | **UDP `5353`** (`224.0.0.251`) | QSX, RA3, Athena, Caséta, Lutron App, Crestron, HomeKit | Advertises `_lutron._tcp.local` & `lutron-<SERIAL>.local` → TCP `8081`. |
| **SSDP / UPnP** | **UDP `1900`** (`239.255.255.250`) | RA3, QSX, legacy | Local multicast discovery. |
| **Lutron Inter-Processor Multicast** | **UDP `2647`** on **`224.0.37.42`** | HomeWorks (QS/QSX), RadioRA, Athena, Quantum | Hard-coded Lutron IPv4 multicast group for processor/repeater discovery, Designer commissioning, and inter-processor event sync. **Requires unregistered multicast to flood locally.** |
| **DHCP + IPv6** | UDP `67/68` + **IPv6** | QSX, RA3, Athena | Use **DHCP Reservations or Static IPs** for integration. **QSX / RA3 / Athena actively use IPv6 alongside IPv4** — broken partial IPv6 breaks Lutron Designer discovery. |

### B. Outbound WAN / Lutron Cloud (Zero Inbound Port Forwards)
> End-to-end TLS — TLS-intercepting/DPI proxies break cloud authentication.

| Function | Transport & Port | Direction | Verified Endpoints |
| :--- | :--- | :--- | :--- |
| **HTTPS / Cloud API / Firmware** | **TCP `443`** | Outbound | `device-login.lutron.com`, `updates.lutron.com`, `firmwareupdates.lutron.com`, `*.lutron.com` |
| **MQTTS (Real-Time Cloud / Remote App)** | **TCP `8883`** | Outbound | Lutron Cloud real-time telemetry & remote control |
| **Alternate Cloud / Ecosystem** | **TCP `7443`**, **TCP `80`** | Outbound | Listed in Residential Systems Networking Guide |
| **NTP (Time Sync)** | **UDP `123`** | Outbound | Required for astronomic timeclock and TLS certificate validity |

### C. PoE & Daisy-Chain Hardware Rules
- **`RR-PROC3` (RadioRA 3):** IEEE `802.3af` / `802.3at` / `802.3bt` PoE PD (or included injector `RR-PROC3-KIT`).
- **`HQP7-RF-2` / Clear Connect Type X Gateway:** IEEE `802.3af`/`at`/`bt` PD, rated **`48 V ⎓ 100 mA`** (~`4.8 W`).
- **`Q-POE-PNL`:** 8-port unmanaged IEEE **`802.3at` PSE** (up to `30 W`/port).
- **Daisy-Chain Limit:** Up to **4 QSX processors** may be Ethernet daisy-chained via their aux ports. **Clear Connect Type X (CCX) Gateways MUST NEVER be plugged into a processor's aux Ethernet port** — connect CCX gateways directly to the managed switch or `Q-POE-PNL`.

---

## 2. Multi-Processor Topology & Crestron Integration

### Mandatory Single L2 VLAN Rule
All Lutron processors (`HQP7-x`, `RR-PROC3`, `QP5`/`QP6`) and PoE Clear Connect Type X gateways in a project **MUST reside on the same L2 VLAN (`VLAN 20`)**. Splitting them across L3 subnets breaks `224.0.37.42` (`UDP 2647`) sync unless PIM-SM/DM multicast routing + mDNS repeater are deployed (strongly discouraged by Lutron).

### Crestron ↔ Lutron Integration
- **Same-VLAN (Recommended):** Place Crestron processor (`CP4`/`CP4-R`/`MC4-R`) and Lutron processor(s) together on `VLAN 20`. mDNS `_lutron._tcp.local` discovery and LEAP `TCP 8081` work directly with zero firewall friction.
- **Cross-VLAN:**
  1. Allow `Crestron IP → Lutron IP` on **TCP `8081`** (LEAP) or **TCP `23`** (legacy LIP) with stateful return traffic.
  2. Enable UniFi **mDNS Proxy** across both VLANs, **or** configure static IP / DHCP reservation directly on Crestron.
  3. **mTLS Pairing:** Crestron Home native LEAP driver (or SIMPL QSX Command Processor `Pairing_Start`) requires pressing the physical pairing button on the Lutron processor once to exchange and persist a client certificate. Factory-resetting or replacing either processor invalidates the cert and requires physical re-pairing.

### Lutron App (`VLAN 50` WiFi → `VLAN 20` Control)
- Local fast path requires **mDNS Proxy** (`VLAN 50` ↔ `VLAN 20`) + ZBF Allow **`VLAN 50 → VLAN 20` TCP `8081` & `8083`** (+ `UDP 5353`).
- If local mDNS or TCP `8081` is blocked, the Lutron App silently falls back to **Lutron Cloud** (higher latency, breaks during WAN outage).

---

## 3. Ubiquiti UniFi-Specific Fixes for Lutron

1. **IGMP Snooping (Top Lutron Pitfall on UniFi):**
   - **Pure Control/Lutron VLAN (`VLAN 20`, no AVoIP):** **DISABLE IGMP Snooping** so unregistered multicast `224.0.37.42` (`UDP 2647`) floods reliably between processors and Lutron Designer.
   - **If forced onto a VLAN with AVoIP (not recommended):** Enable a single manual **IGMP Querier** and ensure **Forward Unknown Multicast** is NOT dropping `224.0.37.42`.
2. **mDNS Proxy:** Enable Gateway **mDNS Proxy = Custom** selecting `Main (50)` and `Control (20)` (exclude `AVoIP 30` and `Guest 70`).
3. **WiFi Multicast Enhancement (IGMPv3):** If Lutron App or Apple HomeKit reports "No Response" on WiFi while local firewall rules are open, test toggling **Multicast Enhancement = OFF** on the Trusted SSID.
4. **Port Isolation & Client Isolation:** **OFF** on all switch ports serving Lutron processors, `Q-POE-PNL`, CCX gateways, and Crestron processors (blocks L2 peer comms within the same VLAN).
5. **RSTP with `Q-POE-PNL` & Daisy-Chained `HQP7`:** Set deterministic RSTP priorities (`4096` Core) and never loop a daisy-chained `HQP7` aux port back to a switch.
6. **UniFi ZBF Rules:** Allow `Internal (50) → Control (20)` TCP `8081`/`8083` (Auto Allow Return ON); allow `Admin → Control` TCP `8081`, `8083`, `8902`, `4548`, `22` (commissioning works best plugged directly into `VLAN 20`); allow `Control → External` TCP `443`, `8883`, `7443`, `80`, UDP `123`.
