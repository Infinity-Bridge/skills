# Crestron Control & Crestron Home Ethernet Networking Reference

Primary sources: Crestron Doc 9063 (*4-Series Security Reference Guide*), Doc 4579 (*Plan a Network*), Doc 8525 (*Ports Used by Crestron Home*), Doc 8559 (*4-Series Control Subnet Reference*), Doc 8214 / 9478 (*XiO Cloud*), Doc 8550 (*TSW-1070*), Doc 9338 (*TST-1080*), OLH 5764 (*EEE / 802.3az*).

## 1. Port & Protocol Reference

### A. 4-Series Control Processors (`CP4`, `CP4N`, `PRO4`, `AV4`, `RMC4`, `DIN-AP4`) & Touchpanels

| Port | Proto | Direction (vs Processor) | Service / Protocol | Guidance |
| :--- | :--- | :--- | :--- | :--- |
| **22** | TCP | Inbound | SSH / SFTP | Admin console & Toolbox file transfer. Restrict to Management VLAN. |
| **53** | UDP/TCP | Outbound | DNS | Hostname resolution, NTP pools, XiO Cloud FQDNs. |
| **67 / 68** | UDP | Bidirectional | DHCP / BOOTP | Local VLAN or DHCP Relay only (never bridge across VLANs). |
| **80** | TCP | In/Out | HTTP | Legacy setup / Smart Graphics XPanel. Disabled when SSL enforced; avoid cross-VLAN. |
| **123** | UDP | Outbound | NTP | Critical for TLS cert validation and XiO Cloud. |
| **161 / 162** | UDP | 161 In/Out; 162 Out | SNMP / Traps | IPv4 only (not supported over IPv6). |
| **443** | TCP | In/Out | HTTPS (TLS) | Web UI, CH5/HTML5 Web XPanel assets (`securewebport`), Crestron Home Setup/CWS, outbound XiO Cloud. |
| **514** | UDP/TCP | Outbound | Syslog | Audit/event logging to SIEM/collector. |
| **1900** | UDP | Local Multicast | SSDP / UPnP | Local discovery only. |
| **5353** | UDP | Local Multicast (`224.0.0.251`) | mDNS / Bonjour | Zero-conf discovery; requires Gateway mDNS Proxy across VLANs. |
| **41794** | TCP | In/Out | CIP (Unencrypted) | Legacy cleartext control. Avoid across VLANs; 4-Series enforces `FORCED_AUTH_MODE=true` & `SSL=SELF/CA` by default. |
| **41794** | UDP | Local Broadcast / Unicast | Crestron AutoDiscovery | Toolbox / Setup discovery. Local subnet only; disable via `autodiscovery off` on hardened networks. |
| **41795** | TCP | Inbound | CTP (Legacy Console) | Legacy Toolbox console. Do **not** expose across VLANs; use SSH (`22`). |
| **41796** | TCP | In/Out | **SCIP (Secure CIP / TLS)** | Encrypted control for 4-Series, TSW touchpanels, gateways, Crestron ONE, Setup App. **Recommended cross-VLAN.** |
| **49200** | TCP | Inbound | **CH5 Secure WebSocket (WSS)** | Default HTML5 Web XPanel CIP-over-WSS (`securewebsocketport`). Browsers load UI on `443` + open WSS on `49200`. External web host requires `webserver allowsharedsession on`. |
| **64000–64299** *(or 64399)* | TCP | Inbound (LAN→CS) | Control Subnet Dynamic PAT | Toolbox forwarding to CS devices; blocked in Isolation Mode. *(Doc 8559 cites `64299`; Doc 4579 cites `64399`.)* |

### B. Crestron Home Specific Ports (`CP4-R`, `MC4-R`, `PC4-R` — Doc 8525)

| Port | Proto | Service | Cross-VLAN Recommendation |
| :--- | :--- | :--- | :--- |
| **443** | TCP (TLS) | Crestron Home Setup App & CWS web/API | **Recommended** |
| **41796** | TCP (TLS) | Crestron Home Setup App Secure CIP (SCIP) | **Recommended** |
| **49000** | TCP (TLS/WSS) | **Configure Pro** WebSocket | **Recommended** (Admin/Installer VLAN) |
| **49200** | TCP (TLS) | Mobility services *(Doc 8525 notes `CP4-R`)* | **Recommended** when mobility used |
| **50001** | TCP (TLS/CRPC) | **Crestron Home App** (iOS/Android/TSW control) | **Recommended** (Client WiFi → Control) |
| **22, 80, 41794, 67/68** | TCP/UDP | SSH, legacy HTTP, CIP/AutoDiscovery, DHCP | Restrict to local/admin VLAN only |

### C. XiO Cloud Outbound Requirements (Zero Inbound Ports)
- **Ports:** Outbound **TCP `443`** (HTTPS / AMQP-over-WSS primary), **TCP `8883`** (MQTTS where required by model/Doc 9478), optional **TCP `5671`** (AMQPS), plus **UDP/TCP `53`** (DNS) and **UDP `123`** (NTP).
- **FQDN Allowlist Patterns (Azure US East & West):** `*.crestron.io` (`portal.crestron.io`, `fc.crestron.io`, `api.crestron.io`, `manifest.crestron.io`), `*.crestron.com` (`api.my.crestron.com`), `*.azure-devices.net`, `*.azurewebsites.net`, `*.blob.core.windows.net`. *(Master live list: Crestron OLH 1000074.)*

---

## 2. Control Subnet (CS) vs. Dedicated Control VLAN

### Dual-NIC Control Subnet (`CP4N`, `PRO4`, `AV4`)
- **Router Mode (`CSRouterPrefix` / `CSINAutoMode`):** Auto mode selects a non-overlapping private prefix (`10.0.0.0/8` or `172.22.0.0/16`). Switching to Manual erases existing DHCP reservations and disables conflict checks.
- **Isolation Mode (`isolatenetworks ON|OFF`):**
  - `ON` (corporate hardened): LAN → CPU allows only `22`, `80/443`, `41794/41796`, `49200`; blocks all LAN → CS (`64000–64299` & NAT) and blocks CS → Internet (breaks XiO Cloud / NTP for CS devices).
  - `OFF` (default NAT/PAT): CS devices get outbound NAT to LAN/WAN and manual/Toolbox NAT forwarding inbound.
- **Mandatory DHCP on CS:** All CS devices **must stay in DHCP mode** (static IPs unsupported). Pin addresses via `RESERVEDLeases ADD <MAC> <IP> <Desc>`.
- **Loop / Rogue-DHCP Guard:** Connecting a CS port to the main LAN or another CS port detects an external DHCP server and shuts down the CS port.

### When to Use Which
- **Use Control Subnet** only when IT restricts the AV rack to **1 corporate IP** for a self-contained single-room Crestron-only island.
- **Use a Dedicated Control VLAN (`VLAN 20`) on UniFi Switches** for **Crestron Home (`CP4-R`/`MC4-R`/`PC4-R`)**, multi-room residential/campus sites, distributed touchpanels/APs, XiO Cloud management, or whenever Lutron/third-party IP devices must share L2 or clean L3 routing without double-NAT.

---

## 3. Switch, PoE & WiFi Pitfalls

1. **IEEE 802.3az Energy Efficient Ethernet (EEE / Green Ethernet) — CRITICAL (OLH 5764):**
   - **Disable EEE globally AND per-port** on switches serving Crestron gear. EEE causes static IPs to revert to DHCP after reboot, panels failing to wake from touch/standby, random reboots, and PoE drops.
2. **TSW-770 / TSW-1070 / TSW-1080 PoE+ & LLDP-MED (Doc 8550):**
   - Ethernet NIC is `100BASE-TX` (`100 Mbps`) IEEE **802.3at Type 2 (PoE+)**.
   - With **LLDP-MED ON**, requests `15 W` (`18 W` with USB accessories). **With LLDP-MED OFF, requests full `30 W` Class 4** — rapidly exhausting PoE budgets! USB accessories strictly require 802.3at PoE+ (802.3af 15.4 W fallback disables USB).
3. **TST-1080 Wireless Touch Screen (Doc 9338):**
   - Docks (`TST-1080-DS` / `-DSW`) are **24 VDC (1.25 A) — NOT PoE**.
   - WiFi is sticky and supports handoff across a **maximum of 4 predesignated APs** (see `references/unifi-wifi-engineering.md`).
4. **CEN-GWEXER:** IEEE `802.3af` or `802.3at` PoE (or 24 VDC / `PWE-4803RU`).
5. **IGMP Snooping Without Querier:** Enabling IGMP Snooping on the Control VLAN without an active IGMP Querier breaks multicast aging and drops mDNS (`224.0.0.251`). Keep IGMP Snooping OFF on a pure Control/Lutron VLAN, or pair with an explicit manual IGMP Querier if converged.
6. **IP Addressing:** Use **Static IPs or DHCP Reservations** on `VLAN 20` for all processors, touchpanels, and gateways so Crestron IP Tables (`IPT`) and mobile apps never drift.
