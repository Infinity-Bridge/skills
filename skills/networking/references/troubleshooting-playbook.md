# UniFi + Crestron / Lutron / AVoIP Troubleshooting Playbook

## 1. L1–L7 Fast Triage Map

| Layer | Verify First | Tools / Commands |
| :--- | :--- | :--- |
| **L1 (Physical / PoE)** | Link speed/duplex, CRC/Rx errors, PoE class/wattage headroom, Cat6/6A pure copper (<100 m), SFP+ seating | `unifi_tool.py ports`, `swctrl port show`, `swctrl poe show` |
| **L2 (Switching / WiFi)** | Native VLAN, Tagged VLAN mode (`block_all`/`custom`/`auto`), RSTP state (Forwarding vs Discarding/Loop Blocked), IGMP Snooping/Querier/Fast Leave, Port Isolation, EEE, RF channel/DFS/RSSI | `unifi_tool.py ports`, `swctrl stp show`, `swctrl igmp show`, `swctrl mac show` |
| **L3 (IP / Routing)** | DHCP lease/pool, static IP conflict, mask/gateway, routing path (avoiding UDM 1G switch backplane), IPv6 for Lutron | `unifi_tool.py vlans`, `unifi_tool.py clients`, `ubnt-systool portstatus` |
| **L4–L7 (Firewall / Discovery / App)** | ZBF Zone Matrix rule order, Auto Allow Return Traffic, mDNS Proxy + `UDP 5353`, CIP/SCIP/LEAP/PTP ports, MTU/Jumbo parity | `unifi_tool.py firewall`, `tcpdump`, `iptables -L FORWARD -v -n` |

---

## 2. Field Runbooks (6 Common Failures)

### Runbook 1: Device Cannot Get IP or Lands on Wrong VLAN
1. **L1:** Verify link up, negotiated speed, and PoE draw (`unifi_tool.py ports --switch <name>`).
2. **L2 (Wired):** Check `Native VLAN` matches target VLAN and `Tagged VLAN Management = Block All` on access ports. Check **every upstream switch-to-switch trunk** passes that VLAN (`Allow All` or `Custom`). Check `swctrl stp show` for `Discarding` or Loop Protection block.
3. **L2 (WiFi):** Confirm SSID → Network VLAN mapping (or PPSK password → VLAN) and confirm the AP's switch port tags that VLAN (`Custom`).
4. **L3:** Confirm DHCP server enabled on target VLAN, pool not exhausted, `DHCP Guarding` allows gateway IP, and ZBF allows `Zone → Gateway` `UDP 67/68`. For Crestron Control Subnet (`CP4N`/`PRO4`/`AV4`), verify endpoint is set to DHCP (not static) and CS port is not looped to LAN.

### Runbook 2: Crestron / Lutron / Sonos / AirPlay Discovery Fails
1. **L2:** Confirm **Port Isolation = OFF** on switch ports, **Client Device Isolation = OFF** and **Multicast & Broadcast Control = OFF** on SSIDs.
2. **Lutron Multicast (`VLAN 20`):** Confirm **IGMP Snooping = OFF** on pure Control/Lutron VLAN (if Lutron Designer or inter-processor sync fails). Capture on gateway: `tcpdump -i br20 -nnvv 'udp port 2647 or host 224.0.37.42'`.
3. **Cross-VLAN mDNS (`VLAN 50` ↔ `VLAN 20`/`60`):**
   - Verify Gateway **mDNS Proxy** includes BOTH VLANs (`50` and `20`/`60`).
   - Verify ZBF has explicit **Allow `UDP 5353`** between zones and `Gateway` ordered **above** block rules.
   - Verify on gateway: `tcpdump -i br0 -nnvv 'udp port 5353'`.
4. **WiFi HomeKit/Lutron "No Response":** Test **Multicast Enhancement (IGMPv3) = OFF** on Trusted SSID.
5. **Crestron Bypass:** If mDNS fails across VLANs, point Crestron Home App directly to processor static IP on `TCP 50001` (or `41796`/`443`/`49200` for Crestron ONE / Web XPanel).
6. **Sonos Loop Check:** Ensure Core switch RSTP priority is `4096` and disable WiFi radio on wired Sonos speakers.

### Runbook 3: AVoIP (DM NAX / DM NVX / Dante) Audio Dropouts, Video Freezing or WiFi Collapse
1. **Multicast Flood / WiFi Collapse Check:** Inspect Port Manager Tx throughput. If non-AV ports or AP trunks show heavy multicast Tx, **IGMP Snooping is OFF on `VLAN 30`** or **`VLAN 30` is tagged on AP trunks**. Immediately enable IGMP Snooping on `VLAN 30` and prune `VLAN 30` from all AP port profiles.
2. **Stream Freeze After Seconds / Slow Switching:**
   - Verify **strictly ONE manual IGMP Querier** on the Core switch (`swctrl igmp show` and `tcpdump -i br30 -nnvv 'igmp'`).
   - Verify **Fast Leave = ON** on NVX/NAX endpoint ports, **Unknown Multicast = Multicast Router Ports**, and switch-to-switch uplinks are marked **Multicast Router Ports**.
   - Verify Switch Firmware **>= `7.2+`** (eliminates legacy strict IGMP Header Validation drops).
3. **Audio Clicks / PTPv2 Clock Unlock (DM NAX / Dante):**
   - Confirm **Pro AV QoS Profile** (`Crestron` / `Dante` / `AES67`) is applied to **BOTH endpoint ports AND every inter-switch trunk**.
   - Confirm **EEE (802.3az) = OFF**, **Flow Control = OFF**, and **Storm Control = OFF** on AVoIP ports.
   - Confirm all NAX/Dante endpoints share **one L2 VLAN** (`PTPv2 TTL=1` cannot traverse L3 routers) and verify no multicast IP overlap (`239.8.x.x` NAX vs `239.69.x.x` Dante AES67).
4. **Backplane / LAG / MTU Check:**
   - Confirm AVoIP is NOT traversing the UDM built-in 8-port switch (1 Gbps shared CPU uplink).
   - Confirm inter-switch LAGs hash on **L3/L4**, not MAC-only.
   - Confirm **Jumbo Frames = OFF (1500 MTU)** everywhere (or uniformly 9000+ end-to-end if explicitly needed).

### Runbook 4: WiFi Roaming Drops on iPads / Crestron `TST-1080`
1. **DFS Radar Kicks:** Check UniFi System Logs for DFS radar events; lock 5 GHz APs to **non-DFS channels (`36–48`, `149–165`)**.
2. **Tx Power & Minimum RSSI:** Set **Minimum RSSI = OFF**; set 2.4 GHz **`Low`** and 5 GHz **`Medium`** (~6–7 dB higher) with `-65 dBm` cell overlap.
3. **`TST-1080` Hardening:** Move to dedicated **`5 GHz`-only**, **WPA2-Personal (PMF OFF)**, **UAPSD = OFF**, **Fast Roaming (802.11r) = OFF**, **BSS Transition (802.11v) = ON** SSID on `VLAN 20`. Remember `TST-1080` supports max 4 predesignated APs and is sticky; use **Lock to AP** only for stationary docked panels.
4. **Loop/Isolation Check:** Confirm **Wireless Meshing = OFF** and **Port Isolation = OFF** on AP switch ports.

### Runbook 5: Cross-VLAN Zone-Based Firewall (ZBF) Blocks
1. Open *Settings → Security → Traffic & Firewall Rules* (Zone Matrix) or run `unifi_tool.py firewall`.
2. Inspect the exact `Source Zone → Destination Zone` cell and confirm specific `Allow` rules sit **above** blanket `Block` rules.
3. Confirm **Auto Allow Return Traffic = ON** for TCP control (`50001`, `41796`, `443`, `49200`, `49000`, `8081`, `8083`, `8902`).
4. Confirm stateless multicast (`UDP 5353`) has explicit bidirectional allow rules + `Gateway` zone allow.
5. Enable logging on the suspect block rule and check UniFi **Flows / System Logs** (or `iptables -L FORWARD -v -n` on gateway).

### Runbook 6: PoE Brownouts / Random Endpoint Reboots
1. **Budget Check:** Run `unifi_tool.py devices` or `swctrl poe show`. Keep total switch PoE draw **<= 80%** of PSU budget.
2. **LLDP-MED Check (TSW-770/1070/1080):** Verify **LLDP-MED = ON** so TSW panels negotiate `15 W`/`18 W` instead of reserving `30 W` Class 4. Verify USB accessories on TSW have true 802.3at PoE+ (`30 W`).
3. **Standard & Cabling:** Verify U7 APs / NVX / PTZ cameras are on PoE+ (`802.3at`) or PoE++ (`802.3bt`) ports with solid copper Cat6/6A (<100 m; replace CCA/thin patch cables). Verify `TST-1080` docks use **24 VDC** (not PoE).
4. **Remote Recovery:** Power-cycle a single hung PoE port without rebooting the switch: `python scripts/unifi_tool.py --host <url> poe-cycle --switch <name> --port <idx> --apply`.

---

## 3. Copy-Paste SSH Diagnostic Cheat Sheet

```bash
# --- UniFi Switch (USW Gen2/Pro/Pro Max/Enterprise) ---
swctrl port show                  # Speed, duplex, errors
swctrl poe show                   # PoE wattage, class, faults
swctrl stp show                   # RSTP root, priority, forwarding/discarding
swctrl igmp show                  # IGMP snooping groups & querier
swctrl multicast show             # Multicast table
swctrl mac show                   # MAC learning per VLAN/port
mca-dump | grep -i -E "stp|igmp"  # Provisioned state

# --- UniFi Gateway (UDM / UCG / UXG) ---
ubnt-device-info summary
ubnt-systool portstatus
tcpdump -i br20 -nnvv 'udp port 2647 or host 224.0.37.42' # Lutron multicast
tcpdump -i br30 -nnvv 'igmp or udp port 319 or udp port 320' # AVoIP IGMP + PTPv2
tcpdump -i br0  -nnvv 'udp port 5353'                     # mDNS
iptables -L FORWARD -v -n --line-numbers
```
