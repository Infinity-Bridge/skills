# Crestron DM NAX, DM NVX, AES67 & Dante on Ubiquiti UniFi Switches

> **Deep DM NAX Guide:** For the full Crestron DM NAX hardware matrix (dual-NIC vs single-NIC SKUs, PoE), `10.10.10.x` internal subnet conflict, AirPlay 2/Spotify Connect cross-VLAN rules, AES67 `1 ms` bandwidth math, `32:1` multicast MAC-aliasing math, Dante Controller interop checklist, and DM NAX console/`tcpdump` debugging, see [crestron-nax-networking.md](crestron-nax-networking.md).

## 1. Crestron DM NAX (Quick Summary)

- **Native Transport:** **AES67**. Interoperates with **Dante** only when Dante endpoints have **AES67 mode enabled** (with explicit AES67 RTP multicast flows created in Dante Controller / DDM). Native Dante uses proprietary transport + PTPv1; DM NAX / AES67 require **PTPv2**.
- **PTPv2 Clocking (IEEE 1588-2008):**
  - Ports & Multicast: **UDP `319`** (PTP Event) and **UDP `320`** (PTP General), multicast **`224.0.1.129`**, **Domain `0`**.
  - **`TTL = 1` Hard Rule:** DM NAX PTPv2 packets enforce `TTL = 1` — clock synchronization **cannot cross L3 routers** and MUST stay inside a single L2 VLAN (`VLAN 30`).
  - **Default Priority:** `254` (fallback Grandmaster only if no higher-priority AES67/Dante clock master exists).
- **Discovery, Media & Multicast Ranges:**
  - **SAP Discovery:** **`224.2.127.254`**, **UDP `9875`** (AES67 stream advertisement, shared with Dante AES67 mode).
  - **RTP Audio Media:** **UDP `5004`**.
  - **DM NAX Multicast Range:** **`239.8.0.0` – `239.127.255.255`**.
  - **Dante AES67 Default Range:** **`239.69.0.0/16`** (`239.69.x.x`). Assign non-overlapping sub-ranges when mixing DM NAX and Dante AES67.
- **Control vs. Media Separation (802.1Q VLAN Tagging & Dual-NIC Traffic Isolation):**
  - Modern DM NAX firmware (**FW 3.2+**) supports **IEEE 802.1Q VLAN Tagging** under *Settings → Port Configuration / Port Selection* (up to **10 virtual interfaces**, assigning `LAN 1`/`LAN 2`, `Tagged` + `VLAN ID`, and Traffic Types including Management, Control, AoIP/AES67, and individual media player zones) — enabling single-cable UniFi Custom Trunks (`Native = VLAN 1`, `Tagged = VLAN 30`) for `DM-NAX-XSP`, `4ZSA-50`, `8ZSA`, `4ZSP`, `16AIN`, and `AMP-X300`.
  - Dual-NIC units also support physical **Traffic Isolation (`Adapter 1` / `Adapter 2`)** wired to two separate untagged switch access ports (`VLAN 1` Control/Streaming + `VLAN 30` AoIP). Enabling Port Configuration disables Ethernet daisy-chaining.

---

## 2. Crestron DM NVX (Video-over-IP: 350 / 360 / 363 / 384 / E30 / D30)

- **Minimum Switch Spec:** 1 Gbps per endpoint, non-blocking backplane, Layer 3 managed switch capability.
- **Multicast Essentials:**
  - **IGMP Snooping:** **IGMPv2** (default; IGMPv3 also supported) **ON** on `VLAN 30`.
  - **IGMP Querier:** **Strictly ONE active IGMPv2 Querier per VLAN** — manually pin to the Core switch.
  - **IGMP Fast Leave (Immediate Leave):** **ON** on NVX/NAX access ports (prevents 10–15 s display blanking during source switches). Avoid blindly enabling Fast Leave on shared inter-switch trunks where it can prune downstream receivers prematurely.
  - **Unknown / Unregistered Multicast:** Set to **Multicast Router Ports** (or **Drop**) once IGMP Snooping + Querier are active so unsubscribed streams never flood ports. *(Link-local `224.0.0.0/24` stays flooded; verify PTP `224.0.1.129` and SAP `224.2.127.254` remain registered/forwarded.)*
  - **Jumbo Frames (MTU):** **NOT required** for DM NVX or DM NAX — standard **1500-byte MTU** is native.
- **Bandwidth & Uplink / LAG Sizing:**
  - Budget **1 Gbps per NVX encoder/decoder** on inter-switch uplinks (use 10G/25G SFP+/SFP28 uplinks).
  - Encoder modes: **VBR** (`<150 Mbps` up to **`750 Mbps` max**), **CBR** (**`200–950 Mbps`**, typical 4K60 4:4:4 ~`750–850+ Mbps`), **ABR** (e.g., `400 Mbps` at 1080p60).
  - **LAG (LACP) Hashing Rule:** Inter-switch LAGs MUST hash on **L3/L4 (IP + UDP ports)**, never MAC-only — MAC-only hashing pins multicast flows onto a single LAG link and drops frames.

---

## 3. DSCP QoS Conflict & Unified Mapping

| Traffic Class | Audinate Dante *(hardcoded)* | Strict AES67 *(AES67-2013/2018)* | Crestron DM NAX *(Dante-aligned)* |
| :--- | :--- | :--- | :--- |
| **PTP Clock Event (`UDP 319`)** | **DSCP `56` (CS7)** | **DSCP `46` (EF)** | **DSCP `56` (CS7)** |
| **PTP General (`UDP 320`)** | **DSCP `56` (CS7)** *(or `48`/CS6)* | **DSCP `46` (EF)** | **DSCP `48` (CS6)** |
| **Audio Media (`UDP 5004`)** | **DSCP `46` (EF)** | **DSCP `34` (AF41)** | **DSCP `46` (EF)** |
| **Signaling / Control / Video** | **DSCP `8` (CS1)** / **`0` (BE)** | **DSCP `0` (BE)** | **DSCP `34` (AF41)** (SAP/sig) / **`0–32`** |

- **The Conflict:** Dante hardware hardcodes `56` (PTP) and `46` (Audio). Applying a strict AES67-only map (`46` highest, `34` audio) drops Dante PTP `56` to Best Effort (clock unlock) and collides Dante Audio `46` with AES67 PTP `46`.
- **Resolution:** Crestron DM NAX aligns with Dante (`56`/`48` PTP, `46` Audio, `34` Signaling). On mixed switches, map `DSCP 56` (+`48`) and `DSCP 46` to top strict-priority queue(s), `DSCP 34` to high priority, and `DSCP 0` to Best Effort.

---

## 4. Ubiquiti UniFi Pro AV Profiles & Hardware Matrix

- **Minimum Versions:** **UniFi Network `8.4.59+`** (GUI multicast controls expanded in **`8.5+` / `9.0+`**) and **USW Switch Firmware `7.1.26+`** (**`7.2+`** recommended for relaxed IGMP header handling).
- **Supported Pro AV Switch Models:**
  - `EAV-XG-24-PoE`, `EAV-Fiber` *(adds hardware PTP clock configuration)*
  - `USW-EnterpriseXG-24`, `USW-Enterprise-24-PoE`, `USW-Enterprise-48-PoE`, `ECS-24-PoE`, `ECS-48-PoE`
  - `USW-Pro-24` / `24-PoE`, `USW-Pro-48` / `48-PoE`, `USW-Pro-Max-16` / `16-PoE` / `24` / `24-PoE` / `48` / `48-PoE`
  - `USW-Pro-HD-24` / `24-PoE`, `USW-Pro-XG-8-PoE` / `10-PoE` / `24-PoE` / `48-PoE`, `USW-Pro-Aggregation`
- **NOT Supported:** Standard (non-Pro), Lite, Flex, Ultra, non-Pro `USW-Aggregation`.
- **Built-In Profiles:** `Crestron` (NVX/NAX), `Dante`, `AES67`, `Q-SYS`, `Shure`, `SDVoE`, `NDI`.

### Mandatory UniFi Pro AV Checklist
1. **Apply Pro AV QoS Profile to BOTH endpoint ports AND every inter-switch trunk/uplink port** carrying `VLAN 30`. Edge-only application loses QoS queueing across hops.
2. **Per-VLAN Multicast (`VLAN 30`):**
   - `IGMP Snooping` = **ON**
   - `IGMP Querier` = **Manual** (pin to **1 single Core switch**; prevents random election or internal `198.18.x.x` binding)
   - `Fast Leave` = **ON**
   - `Forward Unknown Multicast Traffic` = **`Multicast Router Ports`** (or `Drop`)
   - Explicitly designate uplink ports toward the Querier switch as **`Multicast Router Ports`**.
3. **Disable Interference Features on `VLAN 30` Ports:**
   - **EEE (802.3az)** = **OFF** (microsecond wake latency breaks PTPv2 lock)
   - **Flow Control** = **OFF** (PAUSE frames cause audio/clock jitter)
   - **Storm Control** = **OFF** (throttles PTPv2 `UDP 319/320` & L2 `0x88F7`)
   - **mDNS Proxy** = **Exclude `VLAN 30`** (prevents cross-VLAN bleed)
4. **Prevent WiFi Collapse:** **NEVER tag `VLAN 30` on AP switch ports.**
5. **Switch Firmware >= `7.2+`:** Legacy strict IGMP Header Validation (requiring IP Router Alert option) caused AV streams to freeze after seconds; modern `7.2+` firmware mitigates this — always verify active group joins with `swctrl igmp show`.
6. **Non-PTP-Aware Switch Jitter:** Standard USW Pro/Pro Max/Enterprise lack hardware PTP Boundary/Transparent Clocking (unlike `EAV-Fiber`); keep AVoIP switch hop count minimal (ideally core-and-access, 1–2 hops max).
