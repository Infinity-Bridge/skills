# SIP & VoIP IP Phone Networking Guide (Ubiquiti UniFi + DoorBird + Crestron Rava + PBX)

Covers deploying **IP desk phones** (Yealink, Grandstream, Poly, Cisco, UniFi Talk), **DoorBird** door stations / `A1101` indoor monitors, **Crestron `TSW-x70/x80` Rava SIP** touch screens, and **local or cloud PBXs** (FreePBX/Asterisk, 3CX, Grandstream UCM, hosted VoIP) on **Ubiquiti UniFi (Network 8.x–10.x)**.

---

## 1. Choosing the SIP Topology

| Topology | When to Use | Key Networking & Functional Characteristics |
| :--- | :--- | :--- |
| **A. Peer-to-Peer (P2P) Local SIP / Crestron Rava** | Small/residential sites with DoorBird + Crestron `TSW` panels / `A1101` only (no desk phones). | No PBX server required. DoorBird dials IP directly (`sip:<tsw-ip>`) or Rava Group (`D11xx`/`D1812`, up to 8 TSWs). Keep all endpoints on **`VLAN 1 Main/Control`**. DoorBird handles max **1 concurrent SIP call**. |
| **B. Local IP-PBX** *(FreePBX / Asterisk / 3CX Local / Grandstream UCM / UniFi Talk)* | Sites with **IP desk phones (Yealink/Grandstream/Poly) + DoorBird + Crestron TSWs**. | DoorBird, desk phones, and Crestron TSWs register as SIP extensions. Enables **Ring Groups** (ringing desk phones + TSWs simultaneously — bypasses DoorBird's 1-call P2P limit!), **DTMF door unlock**, call transfer, and intercom paging. |
| **C. Hosted / Cloud PBX** *(3CX Cloud, RingCentral, Zoom Phone, SIP Trunks)* | Multi-site / cloud-managed telephony. | Strictly requires **SIP ALG = OFF** (UniFi + ISP router), **3CX SBC** (recommended for 3CX) or STUN + `30–60 s` keep-alives, and WAN **Smart Queues** if internet upload is congested. **Zero inbound WAN port forwards.** |

---

## 2. SIP, RTP, Codec & QoS DSCP Reference Table

| Function | Transport & Ports | DSCP QoS | Engineering Notes |
| :--- | :--- | :--- | :--- |
| **SIP Signaling (Cleartext)** | **UDP / TCP `5060`** | **`CS3` (`24`)** | Call setup, `INVITE`, `REGISTER`, `BYE`, `ACK`. |
| **SIPS (Encrypted SIP-TLS)** | **TCP `5061`** | **`CS3` (`24`)** | Preferred for cloud PBX trunks (bypasses broken ISP SIP ALGs). |
| **RTP / SRTP Media (Audio + Video)** | **UDP `10000–20000`** *(Asterisk/FreePBX/general)*<br>**UDP `9000–10999`** *(3CX)*<br>**UDP `16384–32767`** *(Cisco/Poly)* | **`EF` (`46`)** | Actual two-way voice and H.264 intercom video packets. |
| **3CX Tunnel / SBC** | **TCP / UDP `5090`** | **`CS3` (`24`) / `EF` (`46`)** | Single encrypted tunnel from LAN 3CX SBC to Cloud 3CX (eliminates NAT/RTP issues). |
| **STUN / TURN** | **UDP `3478`** *(alt `5349` TLS)* | Best Effort | NAT public IP discovery when no local SBC exists. |
| **Auto-Provisioning** | **TCP `443` / `80`** *(legacy UDP `69` TFTP)* | Best Effort | Zero-touch phone config download from PBX/RPS. |

### Codec & DTMF Alignment (DoorBird + IP Phones + Crestron Rava)
- **Audio Codec:** **`G.711 µ-law (PCMU)`** or **`G.711 A-law (PCMA)`** — universally supported across DoorBird, Crestron Rava, Yealink, Grandstream, FreePBX, and 3CX with minimal CPU overhead. *(Use `G.722` HD only for desk-phone-to-desk-phone calls.)*
- **Video Codec:** **`H.264`** (Baseline profile; VGA/720p bitrate-capped for stable DoorBird → Yealink/Grandstream/TSW video). Enable **Early Media (`183 Session Progress`)** on PBX/phones to preview DoorBird camera video *before* answering the call!
- **DTMF Relay (Door/Gate Unlock During Call):** Set **`RFC 2833` / `RFC 4733`** consistently on DoorBird, PBX extension, and IP phones so pressing the relay PIN/key unlocks the gate reliably.

---

## 3. Ubiquiti UniFi Configuration for SIP & IP Phones

### A. Disable SIP ALG / Conntrack Module (MANDATORY #1 FIX)
SIP ALG (`nf_conntrack_sip`) rewrites SIP `Contact:` / SDP headers across NAT, causing one-way audio, 30-second call drops, and failed registrations.
1. **UniFi Network 8.x / 9.x / 10.x:** *Settings → Security / Firewall → Connection Tracking (Conntrack Modules)* → toggle **SIP = OFF**.
2. **Legacy USG / EdgeRouter:** `set system conntrack modules sip disable`.
3. **Upstream ISP Modem / Router (Double-NAT):** **Disable SIP ALG on the ISP router too** (or put ISP modem in Bridge Mode) — #1 hidden culprit on cloud VoIP.

### B. VLAN & LLDP-MED Strategy (Minimal vs. Commercial Voice VLAN)
- **Residential / Small Office (Minimal 3-VLAN Default):** Keep DoorBird, `A1101`, `TSW`, local PBX, and IP phones on **`VLAN 1 Main/Control`** with **UniFi DHCP Fixed-IP reservations** (`unifi_tool.py set-fixed-ip`) for DoorBird, PBX, and critical intercoms. Zero inter-VLAN SIP/RTP firewall friction.
- **Commercial Office (PCs Daisy-Chained Behind Desk IP Phones):**
  1. Create a dedicated **Voice VLAN** (e.g., `VLAN 45 Voice`, `IGMP Snooping = OFF`).
  2. Enable **LLDP-MED = ON** on UniFi switch ports.
  3. Assign a **Switch Port Profile** with `Native VLAN = Data/Main` and **`Voice Network = VLAN 45 Voice`**. The desk IP phone automatically discovers `VLAN 45` via LLDP-MED while the PC plugged into the phone's rear PC port stays untagged on the Data VLAN.
  4. *(Hardware caveat: `USW PoE Lite` switches have a known LLDP-MED daisy-chain reboot bug where a rebooted phone with a PC attached can fall back to the native VLAN; use `USW Pro`/`Pro Max`/`Enterprise` for commercial VoIP desks.)*
  5. If Voice VLAN (`45`) is separate from Control (`1`/`20`), add **bidirectional ZBF Allow** rules between PBX/Phones and DoorBird/TSWs for `UDP/TCP 5060`, `TCP 5061`, and RTP `UDP 10000–20000` (plus `TCP 80/443` if phones trigger DoorBird HTTP Action URLs).

### C. Switch & Gateway Quality Tuning
- **QoS DSCP:** Preserve **`EF (46)`** for RTP media and **`CS3 (24)`** for SIP signaling end-to-end.
- **Disable EEE (`802.3az`) & Flow Control (`802.3x`)** on ports carrying VoIP/intercoms (reduces jitter and prevents PoE phone dropouts).
- **PoE Budget:** Most desk IP phones draw `3–7 W` (`802.3af`), while color/video IP phones (Yealink T58W, Grandstream GXV3370/3480) draw `10–15 W+` (`802.3af`/`802.3at`) — maintain **20–30% switch PoE headroom**.
- **WAN Smart Queues:** Enable Smart Queues on the UniFi Gateway if WAN upload is `< 300 Mbps` or frequently saturated (prevents bufferbloat voice breakup).
- **NAT Keep-Alive:** Set SIP Registration Expiry / NAT Keep-Alive on IP phones & DoorBird to **`30–60 s`** so gateway UDP conntrack sessions never expire between calls.

---

## 4. PBX & Endpoint Integration Checklist

- **FreePBX / Asterisk:**
  - Create **PJSIP** extensions for DoorBird, each IP phone, and each Crestron TSW (if registering TSWs to PBX).
  - Set **`Direct Media = No`** on DoorBird/intercom extensions so RTP stays anchored through Asterisk (eliminates one-way audio across VLANs/NAT).
  - Allow codecs **`ulaw`**, **`alaw`**, and **`h264`**; set DTMF **`rfc4733`**; create a **Ring Group** containing desk phones + Crestron TSWs and point the DoorBird call button to that Ring Group extension.
- **3CX:**
  - Register DoorBird as a Generic SIP / Intercom extension.
  - For cloud-hosted 3CX, deploy a **3CX SBC** on the LAN (Raspberry Pi / Linux VM on `VLAN 1`) so all phones and DoorBird register locally to the SBC over LAN and tunnel cleanly out `TCP/UDP 5090`.
- **Yealink / Grandstream Video Phones:**
  - Enable `H.264` video + **Early Media** (`183`) for pre-answer video preview; configure a softkey for DTMF relay unlock (or DoorBird HTTP Action URL `http://<doorbird-ip>/bha-api/open-door.cgi`).
- **Crestron `TSW-x70/x80` (Rava SIP):**
  - Can run **P2P Rava** directly with DoorBird (`D11xx`/`D1812`) OR register as a **standard SIP extension** on FreePBX/3CX so DoorBird rings both IP desk phones and Crestron touch panels together.

---

## 5. SIP / VoIP Troubleshooting Matrix on UniFi

| Symptom | Most Likely Root Cause | Verification & Fix |
| :--- | :--- | :--- |
| **Call connects, but one-way audio or total silence** | **SIP ALG ON** (UniFi Conntrack or ISP router), **RTP `UDP 10000–20000` blocked** by ZBF, or `Direct Media = Yes` across NAT/VLANs. | Turn **SIP Conntrack = OFF** (UniFi + ISP router); open bidirectional RTP `UDP 10000–20000`; set PBX `Direct Media = No`; verify RTP flow with `tcpdump`. |
| **Calls drop after exactly 30–32 seconds** | Missing SIP `ACK` (NAT/ALG corrupted `Contact:` or `Via:` header). | Disable SIP ALG everywhere; capture `tcpdump -i any -nnvv 'port 5060'` and inspect `Contact:` IP in `200 OK` vs `ACK`. |
| **Phone or DoorBird randomly shows "Unregistered"** | Gateway UDP NAT timeout expired or DHCP IP changed. | Set SIP keep-alive / re-register to `30–60 s`; assign UniFi Fixed IP (`unifi_tool.py set-fixed-ip`); disable SIP ALG. |
| **Audio works, no video on Yealink/Grandstream/TSW** | `H.264` disabled on PBX/extension, bitrate/profile mismatch, or Early Media (`183`) disabled. | Enable `h264` on PBX global SIP settings + extension; check SDP `m=video` line in SIP `INVITE` capture. |
| **Pressing PIN/key on IP phone doesn't open DoorBird gate** | DTMF signaling mismatch (`RFC 2833/4733` vs `SIP INFO` vs `Inband`). | Match **`RFC 2833` / `RFC 4733`** across DoorBird, PBX, and IP phone, or bind a phone softkey to DoorBird's LAN API URL. |
| **Choppy/robotic voice during downloads/backups** | WAN bufferbloat or missing DSCP QoS / EEE enabled on switch. | Enable UniFi **Smart Queues** on WAN; verify DSCP `EF (46)` / `CS3 (24)`; disable **EEE** & **Flow Control** on VoIP ports. |

### UniFi Gateway Live SIP / RTP Packet Capture
```bash
# Capture SIP signaling (inspect REGISTER, INVITE, 200 OK, ACK, SDP media ports/codecs)
tcpdump -i any -nnvv 'port 5060 or port 5061' -w /tmp/sip_debug.pcap

# Verify bidirectional RTP audio/video packets are flowing
tcpdump -i br0 -nnvv 'udp portrange 10000-20000'
```
