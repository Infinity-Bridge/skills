# Crestron DM NAX Audio-over-IP Networking Guide (Ubiquiti UniFi Edition)

Dedicated deep-dive for designing, commissioning, integrating (Crestron Home, SIMPL, DM NVX, Dante/AES67), and debugging **Crestron DM NAX** on **Ubiquiti UniFi** networks.

---

## 1. DM NAX Hardware Matrix (NICs, Traffic Isolation & PoE)

> **No Native 802.1Q Tagging:** DM NAX endpoints do **NOT** support 802.1Q VLAN tagging on a single Ethernet port. Physical dual-NIC **Traffic Isolation** (two untagged switch access ports on separate VLANs) is the only supported onboard VLAN separation method.

| Model | Role | Ethernet Ports | Traffic Isolation (`Adapter 2`) | Power / PoE Spec | Streaming Services (AirPlay 2 / Spotify) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`DM-NAX-8ZSA`** | 8-Zone Streaming Amp (150W/ch @ 8Ω) | **2× RJ45** (100/1000) | **Yes** (`Ethernet 1` / `Ethernet 2`) | AC Mains (No PoE) | **Yes** (per-zone media players) |
| **`DM-NAX-4ZSP`** | 4-Zone Streaming Preamp | **2× RJ45** (100/1000) | **Yes** (`Adapter 1` / `Adapter 2`) | AC Mains (No PoE) | **Yes** (per-zone media players) |
| **`DM-NAX-16AIN`** | 16-Channel Analog Audio Encoder | **2× RJ45** (100/1000) | **Yes** (`Adapter 1` / `Adapter 2`) | AC Mains (No PoE) | No (encoder) |
| **`DM-NAX-AMP-X300`** | Multi-Ch LoZ/70V/100V Amp (4×75W / 300W) | **2× RJ45** (100/1000) | **Yes** (`Adapter 1` / `Adapter 2`) | AC Mains (No PoE) | No |
| **`DM-NAX-XSP`** | 8K Smart Display eARC/Atmos NAX Bridge | **2× RJ45** | **Yes** (`Adapter 1` / `Adapter 2`) | **PoE+ 802.3at Class 4** (14 W max; 25.5 W PSE) | No |
| **`DM-NAX-4ZSA-50`** | 4+1 Zone Compact GaN Amp (50W/ch) | **1× RJ45** | No (single NIC) | AC Mains (No PoE) | **Yes** |
| **`DM-NAX-AUD-IO`** | Compact 2-in/2-out Analog NAX Interface | **1× RJ45** (100/1000) | No (single NIC) | **PoE 802.3af Class 0** (~5 W typ, 12.95 W max) | No |
| **`DM-NAX-BTIO-100-1G`** | 1-Gang Wall-Plate Bluetooth + 3.5mm NAX | **1× RJ45** | No (single NIC) | **PoE 802.3af** | Local Bluetooth |
| **`DM-NVX-360`/`363`/`384`** | Video + Secondary AES67/DM NAX Audio | 1× or 2× RJ45 *(SKU dependent)* | Dual-NIC SKUs only | PoE+ / UPOE / AC *(by SKU)* | No |

---

## 2. Mandatory Subnet & Topology Rules on UniFi

### A. CRITICAL: Never Use `10.10.10.0/24`
DM NAX firmware reserves **`10.10.10.xxx` internally for internal bridging**. Assigning `10.10.10.0/24` (or any supernet overlapping it, e.g., `10.10.0.0/16`) to LAN, Control, AVoIP, Adapter 1, or Adapter 2 causes internal routing loops and drop failures. Use clean non-overlapping `/24` subnets (e.g., `10.20.0.0/24` Control, `10.30.0.0/24` AVoIP, `10.50.0.0/24` Main).

### B. Dual-NIC Traffic Isolation Topology (Recommended for `8ZSA`, `4ZSP`, `16AIN`, `AMP-X300`, `XSP`)
Enable **Traffic Isolation** in the device Web UI (*Settings → Port Selection / Port Configuration*), which activates **Adapter 2**:
1. **Control / Media Services NIC (Untagged Access Port on `VLAN 20 Control`, `Tagged = Block All`):**
   - Carries: Crestron Home / SIMPL `SCIP (41796)` / `CIP (41794)`, HTTPS Web UI (`443`), SSH (`22`), XiO Cloud (`443`/`8883`), firmware updates, and **streaming services (AirPlay 2, Spotify Connect, Pandora, SiriusXM, TuneIn)**.
   - **AirPlay 2 & Spotify Connect Cross-VLAN Rules (`VLAN 50 Main WiFi` → `VLAN 20 Control`):**
     - Enable UniFi Gateway **mDNS Proxy = Custom** including `Main (50)` and `Control (20)` (and add ZBF `Allow UDP 5353` above block rules) so iPhones/iPads discover AirPlay 2 (`_airplay._tcp`, `_raop._tcp`) and Spotify Connect (`_spotify-connect._tcp`).
     - Allow `VLAN 50 → Control NIC IP` in ZBF (AirPlay/Spotify casting uses TCP `7000`, `5000`, `4070`, plus ephemeral RTSP/RTP ports; simplest clean ZBF rule is `Internal (50) → DM NAX Control IP Group: Allow` with **Auto Allow Return Traffic = ON**).
     - Allow `VLAN 20 → External (WAN)` outbound `TCP 443` and `TCP 80` (and DNS `53`, NTP `123`) for cloud music token auth and audio streams.
2. **AoIP / NAX Media NIC (Untagged Access Port on `VLAN 30 AVoIP`, `Tagged = Block All`):**
   - Carries ONLY: **PTPv2** (`224.0.1.129` UDP `319/320`), **SAP** (`224.2.127.254` UDP `9875`), and **AES67 RTP/RTCP** (`UDP 5004/5005`, `239.x.x.x`).
   - Completely air-gapped from WAN, Guest, and WiFi AP trunks. No gateway required on Adapter 2 if all AoIP devices are on `VLAN 30` (avoids dual-default-gateway confusion — configure default gateway ONLY on the Control/Media adapter!).

### C. Single-NIC NAX Devices (`DM-NAX-4ZSA-50`, `DM-NAX-AUD-IO`, `DM-NAX-BTIO`)
- Place untagged on **`VLAN 30 AVoIP`** (`Tagged = Block All`) because PTPv2 (`TTL = 1`) and AoIP multicast cannot route across VLANs.
- Allow Crestron processor (`VLAN 20`) → single-NIC NAX IPs (`VLAN 30`) via UniFi ZBF (`TCP 41796`, `41794`, `443`, `22` + Auto Allow Return ON).
- *(Special case — `DM-NAX-4ZSA-50` using AirPlay 2 / Spotify on single NIC: requires either placing `4ZSA-50` on a converged Control+Audio VLAN with strict IGMP Snooping+Querier+no-AP-trunk, or permitting targeted unicast/mDNS from `VLAN 50` and outbound WAN `443` ONLY for the `4ZSA-50` IP on `VLAN 30` while keeping `VLAN 30` pruned from AP trunks.)*

---

## 3. Protocol Mechanics, Bandwidth & Multicast Addressing

### A. Audio Format & Bandwidth Math
- **Format:** AES67 uncompressed **24-bit LPCM (`L24`)** at **48 kHz**.
- **Packet Time:** **`1 ms` (48 samples/packet)** — mandatory default for reliable Dante AES67 interoperability. *(Dante AES67 RX adds a ~2 ms transport latency buffer.)*
- **Per-Stream Bandwidth (Wire Rate @ 48 kHz, 24-bit, 1 ms = 1,000 pkt/s):**
  - Payload: `channels × 48 samples × 3 bytes = 144 × channels` bytes/packet.
  - Framing overhead (Ethernet 18 + IPv4 20 + UDP 8 + RTP 12 + IFG/Preamble 20 = 78 bytes/packet):
  - **2-ch Stereo:** `(288 + 78) × 8 × 1000 ≈ 2.93 Mbps` (~`2.7–3.0 Mbps`).
  - **8-ch Surround / Multi-Ch:** `(1152 + 78) × 8 × 1000 ≈ 9.84 Mbps` (~`10 Mbps`).
- **Key Engineering Insight:** Even 32 stereo DM NAX streams consume `< 95 Mbps` (a fraction of one DM NVX 4K60 stream at `750–950 Mbps`), **yet DM NAX is orders of magnitude more sensitive to microsecond jitter and PTPv2 clock drops than NVX**. Always prioritize PTPv2 + Audio queues above NVX video!

### B. Multicast Ranges, NVX `+1` Offset & L2 MAC Aliasing Trap
- **DM NAX Native Range:** `239.8.0.0` – `239.127.255.255` (RTP `UDP 5004`, RTCP `UDP 5005`).
- **Dante AES67 Default Range:** `239.69.0.0/16`. Never assign DM NAX streams inside `239.69.0.0/16` when coexisting with Dante.
- **DM NVX → DM NAX Automatic Offset:** When a DM NVX endpoint transmits secondary AES67/DM NAX audio in Auto mode, it automatically assigns **`video_multicast_ip + 1`** (e.g., Video `239.8.0.0` → Audio `239.8.0.1`). Space NVX video addresses by at least `+2` (even numbers) so audio never collides with the next encoder's video!
- **Disable Unused NAX on Video-Only NVX:** On DM NVX endpoints not sending/receiving AES67 audio, set **Settings → DM NAX (AES67) Audio = Disabled** to eliminate unnecessary PTPv2 announcements.
- **32:1 IPv4-to-MAC Aliasing Trap (`01:00:5e:xx:xx:xx`):**
  - Ethernet switches map only the **lower 23 bits** of a multicast IPv4 address into `01:00:5e:xx:xx:xx`.
  - **Collision example:** `239.8.1.10` and `239.136.1.10` map to the exact same MAC (`01:00:5e:08:01:0a`) → switches cross-pollute both streams onto every subscriber!
  - **Link-Local CPU Flood Trap:** Any address matching `239.0.0.x` or `239.128.0.x` maps to `01:00:5e:00:00:xx` (same MAC range as `224.0.0.x` link-local routing/mDNS) → switches **flood it to all ports and CPU regardless of IGMP Snooping**!
  - **Validate before deploying:**
    ```powershell
    python scripts/network_audit.py nax-check --ips 239.8.0.1,239.8.0.3,239.69.1.10 --channels 2
    ```

---

## 4. PTPv2 Clocking & Dante Controller Interop Checklist

### A. PTPv2 Best Master Clock Algorithm (BMCA)
- **Multicast & Ports:** `224.0.1.129`, **UDP `319`** (Event) & **UDP `320`** (General), **Domain `0`**, **`TTL = 1`** (single L2 VLAN mandatory — cannot traverse L3 routers without a PTP Boundary Clock).
- **DM NAX Default Priority1 = `254`:** Intentionally low priority so NAX acts as a fallback Grandmaster only when no Dante Clock Leader or Q-SYS Core is present.
- **Mixed Fabric Rule (NAX + Dante + Q-SYS):** Let one dedicated Dante Brooklyn/HC device or Q-SYS Core win Grandmaster (Priority1 `< 128`, e.g., `100`), leave all DM NAX devices at default `254`, and keep switch hops minimal (`1–2` hops) since standard UniFi USW Pro/Pro Max/Enterprise switches are not hardware PTP Boundary/Transparent clocks (`EAV-Fiber` is the exception).

### B. Exact DM NAX ↔ Dante Controller Interop Steps
1. **Dante Controller → Device View → AES67 Config:** Enable **AES67 Mode** on the Dante device and reboot it.
2. **Verify Dante AES67 Settings:** PTP **Domain `0`**, multicast prefix **`239.69.x.x`**, packet time **`1 ms`** (`48 kHz` / `24-bit`).
3. **Create Multicast Flow in Dante:** Dante does **NOT** support unicast AES67 — create a **multicast** AES67 transmit flow in Dante Controller.
4. **Verify SAP Discovery (`224.2.127.254` UDP `9875`):** DM NAX streams advertise via SAP and appear as virtual AES67 devices in Dante Controller; Dante AES67 TX flows advertise via SAP and appear in DM NAX Web UI / Crestron Home / SIMPL for subscription.
5. **Align DSCP QoS on UniFi Switches:** Apply the UniFi **Pro AV (`Crestron` / `Dante`)** profile on **BOTH endpoint ports AND every inter-switch trunk** (`DSCP 56 CS7` PTP Event, `48 CS6` PTP General, `46 EF` Audio, `34 AF41` Signaling).

---

## 5. UniFi Switch Checklist Specifically for DM NAX

1. **Supported Pro AV Switch Hardware:** Use `USW-Pro`, `USW-Pro-Max`, `USW-Pro-HD`, `USW-Pro-XG`, `USW-Enterprise`, `ECS`, `EAV`, or `USW-Pro-Aggregation` running **Switch FW >= `7.2+`** and **UniFi Network >= `8.5+` / `9.x+`**.
2. **VLAN 30 Multicast Config:**
   - `IGMP Snooping` = **ON** (IGMPv2)
   - `IGMP Querier` = **Manual** on **strictly ONE Core switch** (lowest IP wins if multiple enabled; avoid edge switches that reboot)
   - `Fast Leave` = **ON** on NAX endpoint ports
   - `Forward Unknown Multicast Traffic` = **`Multicast Router Ports`** (verify `224.0.1.129` PTP and `224.2.127.254` SAP remain forwarded)
   - Mark switch-to-switch uplinks toward the Querier as **`Multicast Router Ports`**
3. **Apply Pro AV QoS Profile on ALL AVoIP Ports + ALL Inter-Switch Trunks.**
4. **Disable Interference Features:** **EEE (802.3az) = OFF**, **Flow Control = OFF**, **Storm Control = OFF**, **Jumbo Frames = OFF (1500 MTU)**, **mDNS Proxy = Exclude `VLAN 30`**.
5. **Prune `VLAN 30` from ALL Access Point Trunks** (prevents WiFi collapse).

---

## 6. DM NAX Troubleshooting Matrix (UniFi + Crestron Console)

| Symptom | Most Likely Root Cause | Verification & Fix |
| :--- | :--- | :--- |
| **Audio plays 3–5 min then cuts out silently** | Missing or flapping **IGMP Querier** on `VLAN 30` (membership tables age out), or legacy switch FW dropping IGMP reports via strict Header Validation. | Switch SSH: `swctrl igmp show`; Gateway: `tcpdump -i br30 -nnvv 'igmp'`. Pin **1 manual IGMP Querier** on Core switch; update USW FW `>= 7.2+`. |
| **Periodic clicks, pops, robotic distortion, or mute** | **PTPv2 clock unlock / jitter** caused by EEE (802.3az), Flow Control, Storm Control, DSCP QoS missing on an inter-switch trunk, or PTP crossing an L3 router (`TTL=1`). | Gateway/Switch: `tcpdump -i br30 -nnvv 'udp port 319 or udp port 320'`. Crestron Console: `err plogcurrent`. Disable EEE/Flow/Storm Control; apply Pro AV QoS to trunks; keep all AoIP on single L2 VLAN. |
| **Streams show in Web UI / SAP, but zero audio or wrong audio bleeds in** | **Multicast MAC aliasing (`32:1`)**, `239.0.0.x`/`239.128.0.x` link-local trap, NVX `+1` overlap, or Unknown Multicast dropping group. | Run `network_audit.py nax-check --ips ...`; verify `swctrl multicast show` and `swctrl igmp show`. |
| **DM NAX & Dante cannot see each other's streams** | Dante AES67 mode OFF, Dante unicast flow instead of multicast, PTP Domain mismatch (must be `0`), packet time mismatch (must be `1 ms`), or SAP `224.2.127.254:9875` blocked. | Capture `tcpdump -i br30 -nnvv 'udp port 9875'`; enable AES67 mode + reboot Dante device; create multicast AES67 flow in Dante Controller. |
| **AirPlay 2 / Spotify Connect missing on iPhones** | `Adapter 1` (Control/Media) on `VLAN 20` lacks Gateway **mDNS Proxy** to `VLAN 50`, ZBF blocks `UDP 5353` or casting TCP ports, or `Adapter 1` lacks outbound WAN `TCP 443/80`. | Enable mDNS Proxy (`50` + `20`); allow `VLAN 50 → NAX Control IP` + `UDP 5353` + outbound WAN `443/80`; check `tcpdump -i br0 -nnvv 'udp port 5353'`. |
| **Weird routing loops or Adapter 1/2 unreachable** | LAN/VLAN uses **`10.10.10.0/24`** (conflicts with DM NAX internal bridge) or **both** Adapter 1 and Adapter 2 have a Default Gateway configured. | Renumber away from `10.10.10.0/24`; configure Default Gateway ONLY on the Control/Media adapter (`ipconfig` in Crestron SSH/Toolbox). |

### Crestron DM NAX Text Console Diagnostics (SSHv2 / Toolbox)
```text
ipconfig           # Verify Adapter 1 / Adapter 2 IPs, masks, single default gateway, no 10.10.10.x conflict
netstat            # Verify active bindings on UDP 319, 320 (PTPv2), 5004 (RTP), 9875 (SAP)
listenstat         # Confirm listening sockets
err plogcurrent    # Inspect PTP clock lock failures, IGMP/multicast drops, and audio buffer errors
```
