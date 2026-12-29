# UniFi WiFi Engineering for AV & Automation (U6 / U7 / Network 8.x–10.x)

Keep **<= 3–4 SSIDs per AP radio** to avoid beacon airtime degradation. Always **disable Wireless Meshing globally** when APs are hardwired.

## 1. Reference 4-SSID Settings Matrix (`Settings → WiFi → [SSID] → Advanced`)

| Setting | Trusted (`VLAN 50`: iPads, iPhones, Crestron ONE, Crestron Home App, Lutron App, AirPlay) | Dedicated Control (`VLAN 20`: Crestron `TST-1080`, Wall iPads) | IoT / Media (`VLAN 60`: Sonos, Smart Home, Legacy WiFi) | Guest (`VLAN 70`) |
| :--- | :--- | :--- | :--- | :--- |
| **Bands** | `5 GHz + 6 GHz` *(or 2.4/5/6)* | **`5 GHz Only`** *(prevents 2.4 GHz band-bounce)* | **`2.4 GHz Only`** *(or 2.4/5 if needed)* | `2.4 + 5 GHz` |
| **Security / PMF** | **WPA2/WPA3 Transition** (PMF Optional) or **WPA3** (mandatory for 6 GHz) | **WPA2-Personal (AES)**, **PMF Disabled** | **WPA2-Personal (AES)**, **PMF Disabled** | WPA2 or Open + Portal |
| **Band Steering** | **ON** (uses 802.11v) | **OFF** (single-band) | **OFF** | **ON** |
| **Fast Roaming (802.11r)** | **ON** | **OFF** *(or test carefully; rely on clean RF + 802.11v)* | **OFF** *(breaks legacy IoT auth)* | **OFF** |
| **BSS Transition (802.11v)** | **ON** | **ON** *(disable only if heavy masonry causes ping-pong)* | **OFF** *(stationary IoT)* | **ON** |
| **UAPSD (WMM Power Save)** | **ON** *(mobile battery)* | **OFF** *(prevents CIP socket sleep drops)* | **OFF** *(prevents IoT drops)* | **ON** |
| **Multicast Enhancement (IGMPv3)** | **ON** in med/large AirPlay/Sonos sites *(requires switch IGMP Snooping+Querier)*; **test OFF** if Lutron App/HomeKit shows "No Response" | **OFF** | **ON** *(only if Sonos/mDNS + IGMP Querier active)* | **OFF** |
| **Multicast & Broadcast Control** | **OFF** *(ON breaks AirPlay/Sonos/Lutron/Crestron discovery unless MAC-whitelisted)* | **OFF** | **OFF** | **OFF** *(if Guests cast via AirPlay 2 / Spotify Connect to DM NAX; ON only for strictly isolated Guest)* |
| **Proxy ARP** | **ON** *(large/high-density)*; OFF small sites | **OFF** | **OFF** | **ON** |
| **Client Device Isolation** | **OFF** | **OFF** | **OFF** *(for Sonos/AirPlay; ON for isolated sensors)* | **ON** |
| **DTIM Period** | **Auto** *(or `3` on 5 GHz for Apple battery/wake)* | **Auto** *(or `1` if wake/push lag occurs)* | **Auto** *(or `1` for legacy IoT)* | **Auto (`3`)** |

---

## 2. RF Channel Planning, Power Ratios & Roaming Rules

### Channel Widths, Channels & Transmit Power
- **2.4 GHz:**
  - Width: **`20 MHz` ONLY** (never 40 MHz).
  - Channels: **`1`, `6`, `11`** only (non-overlapping).
  - Transmit Power: **`Low`** (~6–12 dBm) so 2.4 GHz cells do not out-shout 5 GHz and pull dual-band clients away.
- **5 GHz:**
  - Width: **`40 MHz`** (commercial / high AP density) or **`80 MHz`** (residential with low co-channel interference).
  - Channels: Prefer **non-DFS channels (`36–48`, `149–165` US)** for automation reliability. DFS radar hits trigger mandatory 60s+ channel vacates that drop touchpanels and control apps.
  - Transmit Power: **`Medium`** (~14–18 dBm — keep 5 GHz ~6–7 dB higher than 2.4 GHz for balanced cell edges).
- **6 GHz (U6-Enterprise / U7-Pro / U7-Pro Max):**
  - Width: **`80 MHz` or `160 MHz`** (avoid 320 MHz in multi-AP layouts).
  - Security: **WPA3 + PMF Required**.
  - Coverage: Design tighter AP spacing (`-65 dBm` overlap); modern Apple/WiFi 6E/7 clients cling aggressively to weak 6 GHz before falling back to 5 GHz.

### Minimum RSSI Caution
- **Keep Minimum RSSI = OFF by default.** Minimum RSSI sends forced de-authentication frames that cause reconnect loops, dropped Crestron CIP sockets, and AirPlay/Sonos stutters. Fix sticky clients via AP density, 2.4/5/6 GHz Tx power balance, and 802.11v BSS Transition.

### PPSK (Private Pre-Shared Keys) Limitation
- UniFi PPSK allows mapping multiple passwords to different VLANs on a single SSID, **but strictly requires WPA2 only** — it is **incompatible with WPA3 and cannot be enabled on 6 GHz**. Use separate SSIDs when 6 GHz / WPA3 is needed on Trusted WiFi.

---

## 3. Device-Specific WiFi Tuning (Crestron, Lutron, Sonos)

- **Crestron `TST-1080` Wireless Touch Screen (Doc 9338):**
  - Supports 802.11ac/ax on 2.4/5 GHz (WPA2-Enterprise requires initial onboarding on a non-802.1X network).
  - **Roaming Quirk:** Supports handoff across a **maximum of 4 predesignated APs** and behaves as a **sticky client** (holds the last AP until signal is lost, with a brief drop on handoff).
  - **Best Practice:** Dedicated `5 GHz`-only WPA2-Personal (PMF OFF, UAPSD OFF) SSID on `VLAN 20`; assign static IP or fixed DHCP reservation; use UniFi **Lock to AP** *only* for stationary docked/tabletop units (never for handheld roaming units).
- **Crestron ONE / Crestron Home App / Lutron App (iOS/Android on `VLAN 50`):**
  - Requires **Multicast & Broadcast Control = OFF** and **Client Device Isolation = OFF** on Trusted WiFi, plus UniFi **mDNS Proxy** between `VLAN 50` and `VLAN 20` and ZBF rules for `TCP 50001`, `41796`, `443`, `49200`, `8081`, `8083`, `UDP 5353`.
  - If Lutron App or Apple HomeKit reports "No Response" on WiFi while working on cellular/cloud, test disabling **Multicast Enhancement (IGMPv3)** on the Trusted SSID.
- **Sonos on UniFi:**
  - Never mix wired + SonosNet wireless loops on unmanaged/default-STP switches: either wire all speakers (and disable WiFi radio on each wired Sonos unit) or keep all speakers on WiFi (`VLAN 60`). Ensure UniFi Core switch RSTP priority is `4096` so Sonos never wins Root Bridge.
