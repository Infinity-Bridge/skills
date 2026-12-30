---
name: networking
version: 1.2.2
license: MIT
compatibility: "100% standalone (cross-platform Markdown references + Python 3.10+ stdlib CLI tools for Ubiquiti UniFi Network 8.x/9.x/10.x Local Integration API, Site Manager Cloud API, and Local Controller REST API)."
description: "Configure, audit, and troubleshoot Ubiquiti UniFi networks (UDM/UCG/UXG, USW Pro/Pro Max/Enterprise/HD, U6/U7 APs) for AV & home/building automation — VLANs, switch port profiles and per-port VLAN/PoE assignments, DHCP fixed-IP reservations, Zone-Based Firewall, WiFi RF/roaming, Crestron (4-Series, Crestron Home, Control Subnet, DM NAX, DM NVX), Lutron (HomeWorks QSX, RadioRA 3, Athena, LEAP/LIP, multicast), DoorBird (video intercoms, A1101/A1081, DHCP-only), SIP/VoIP IP phones (Yealink/Grandstream/PBX/Rava/LLDP-MED/SIP ALG), AES67/Dante Pro AV QoS, and L1-L7 diagnostics."
---

# AV & Automation Networking Engineering (Ubiquiti UniFi + Crestron + Lutron)

> **100% standalone:** All references, protocol catalogs, audit rules, and Python 3.10+ stdlib scripts work locally without InfinityBridge Cloud MCP. Designed as an extensible Ethernet networking base for Ubiquiti UniFi plus Crestron, Lutron, AES67/Dante, and future AV/control equipment profiles.

Use this skill to design, configure, automate, audit, and troubleshoot Ethernet & WiFi networks running **Ubiquiti UniFi (Network 8.x / 9.x / 10.x)** carrying **Crestron** (4-Series, Crestron Home, DM NAX, DM NVX), **Lutron** (HomeWorks QSX, RadioRA 3, Athena, legacy QS/RA2), and **AES67 / Dante** AV-over-IP. Pairs with `crestron-home-engineering` (Home OS `4.12+` CWS v2 & Lutron WebDriver), `crestron-simpl-engineering` (`.smw` & `IPT -P:<slot>`), `crestron-construct-engineering` (`TSW`/`TST-1080`/CH5), and `infinitybridge-field-ops` (live processor fleet & `lan_diagnostics` — all in `Infinity-Bridge/skills`).

## Core Safety & Change Guardrails

1. **Zero-leak credentials (API Key first, OS Vault or env only — NEVER in AI chat)**:
   - **Always prefer `UNIFI_API_KEY` over username/password** (*Control Plane → Integrations* for Local Integration API v1, or `unifi.ui.com/settings/api-keys` for Site Manager Cloud).
   - **Recommended for Antigravity / Codex / Claude Code / OpenCode:** Run `python scripts/unifi_tool.py auth-save --profile <name> --host https://<ip>` **once in your own local terminal** (hidden prompt → encrypted via **Windows DPAPI** at `%USERPROFILE%\.unifi-skill\profiles\<name>.json` or **macOS Keychain**). The agent then calls `unifi_tool.py --profile <name> ...` and secrets are decrypted in memory only — **the LLM never sees API keys or passwords**.
   - **Fallback only (when an operation is unsupported by Integration API v1, e.g. `set-port` / `port_overrides`, `port-profiles`, `poe-cycle`):** Ask for a **Local-Only Admin** (*Admins & Users → Add Admin → Restrict to Local Access Only*, Site/Super Admin) stored via `auth-save` — **UI.com Cloud SSO accounts with 2FA/MFA will fail API login**.
   - **SSH Diagnostics:** USW switches/APs use *Settings → System → Advanced → Device Authentication*; UDM/UCG gateways use **`root`** + password from *Control Plane → Console → SSH*.
   - Never pass API keys/passwords as CLI arguments, never print or log credentials, and never commit secrets or customer IPs/configs.
2. **Dry-run before every mutation**: `scripts/unifi_tool.py` defaults to `--dry-run` for `create-vlan`, `set-port`, and `poe-cycle`. Inspect the planned diff and take a read-only `export-snapshot` backup before passing `--apply`. Always verify with a readback.
3. **Never cut off your own branch / management path**:
   - Never strip the Management VLAN (`VLAN 1` or custom Mgmt VLAN) from an active switch-to-switch or AP uplink port (`set-port` blocks uplink mutations unless `--allow-uplink` is explicitly confirmed).
   - Never move UniFi Device Management Network to a new VLAN until every intermediate trunk passes that VLAN.
4. **Never pass AVoIP VLAN (`VLAN 30`) to Access Point trunks**: tagging NVX/NAX/Dante VLANs onto AP switch ports causes multicast WiFi collapse. `set-port` rejects AVoIP VLANs on AP ports unless `--allow-avoip-on-ap` is explicitly passed.
5. **Hardware & protocol hard rules**:
   - **Never** use the UDM Pro/SE/Pro Max built-in 8-port RJ45 switch for Core/AVoIP (1 Gbps shared CPU uplink, no LACP/enterprise STP); always uplink the Core USW via 10G SFP+.
   - **Never** deploy `USW-Flex-Mini` in AV racks, trunks, or loop-risk zones (no STP/RSTP, no LACP, no custom multi-VLAN trunks).
   - **Always** disable **IEEE 802.3az EEE (Green Ethernet)** on ports serving Crestron and AVoIP gear.
   - **Never** assign **`10.10.10.0/24`** (or any overlapping subnet) on a Crestron DM NAX network — DM NAX reserves `10.10.10.xxx` for internal bridging.
   - **Always** preserve existing `port_overrides` and strip orphaned `excluded_networkconf_ids` before `PUT /rest/device/{_id}` to prevent `api.err.InvalidExcludedNetworkConf`.
6. **SSH/CLI is ephemeral**: `swctrl` and `iptables` mutations on switches/gateways are wiped on reprovision/reboot. Use SSH for read-only diagnostics (`swctrl`, `mca-dump`, `tcpdump`) and Controller/Integration APIs for persistent changes.
7. **Single persistent SSH session / batched diagnostics & zero auth-retry (anti-lockout)**:
   - Always run multiple read-only diagnostics on a switch, gateway, AP, or AV device in **one single persistent SSH session / batched command** (e.g. semicolon-chained read-only commands in one SSH invocation or `ib_diagnostics(action="console", commands=[...])`) — **never** open *N* rapid sequential or parallel SSH connections against embedded `sshd` daemons.
   - **Never retry failed SSH, HTTPS, or API credentials in a loop**: on `401`/`403`, `Permission denied`, or any auth failure, **STOP immediately** and ask the operator to verify/update the credential in the OS vault or controller — UniFi controllers/gateways, Crestron DM NAX/NVX & 4-Series PAM/sshd, Lutron QSX LEAP (3-min lockout), DoorBird, and AV web UIs lock out the account or client IP after 3–5 failed logins.

## Reference Minimal VLAN Architecture (Default: 3 VLANs — or 2 Without AVoIP)

| VLAN | Name | Key Gear | IGMP Snooping | mDNS Proxy | AP Trunks |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1** *(Default)* | **Main / Control** | UniFi, Crestron (`CP4-R`/`TSW`/`TST-1080`), Lutron (`HQP7`/`RR-PROC3`/`Q-POE-PNL`), DM NAX `Adapter 1` (Control/AirPlay/Spotify), DoorBird *(DHCP fixed IP + outdoor port MAC Allowlist)*, cameras, owner WiFi/iPads, Apple TV/Sonos | **Off** *(required for Lutron `224.0.37.42`, mDNS, AirPlay, DoorBird)* | **On** *(w/ Guest `70`)* | **Native** |
| **30** *(only if AVoIP)* | **AVoIP** *(wired only)* | Crestron DM NVX, DM NAX `Adapter 2` (AoIP/AES67), Dante, Q-SYS | **On** + 1 manual Querier + Fast Leave | **Off** | **NEVER** |
| **70** | **Guest** | Visitor WiFi (blocked from LAN/Crestron/Lutron/cameras, **AirPlay 2 & Spotify Connect allowed ONLY to `NAX_Streaming_Targets`**) | Off | **On** *(w/ `VLAN 1`)* | **Tagged** |

> **Why minimum is 3 VLANs (2 without AVoIP):** Lutron (`224.0.37.42`) + AirPlay/mDNS need **IGMP Snooping OFF** on `VLAN 1`, whereas DM NVX / DM NAX Media / Dante need **IGMP Snooping ON + manual Querier + Pro AV QoS** and must never touch AP trunks (`VLAN 30`). Guests (`VLAN 70`) stay isolated (`Client Isolation = ON`, `Multicast & Broadcast Control = OFF`, mDNS Proxy `1↔70`, ZBF blocks NAX `22/80/443/41794-41796/50001` and allows AirPlay 2 + Spotify Connect ports ONLY to `NAX_Streaming_Targets`). Use `--preset enterprise` only when corporate IT mandates 7 VLANs.

## End-to-End Workflows

### 1. Plan & Design a New Network
- Generate the default minimal 3-VLAN (or 2-VLAN `--preset small`, or 7-VLAN `--preset enterprise`) blueprint:
  ```powershell
  python scripts/network_audit.py plan --preset minimal --out .\network-plan.json
  ```
- Look up verified ports, multicast groups, DSCP values, and PoE classes for any Crestron, Lutron, NAX, NVX, Dante, or AES67 subsystem, or validate DM NAX multicast IPs for `32:1` MAC aliasing and bandwidth:
  ```powershell
  python scripts/network_audit.py lookup --vendor lutron
  python scripts/network_audit.py lookup --port 8081
  python scripts/network_audit.py lookup --query "PTPv2"
  python scripts/network_audit.py nax-check --ips 239.8.0.1,239.8.0.3,239.69.1.10 --channels 2
  ```
- Review vendor rules in [references/unifi-architecture-and-vlans.md](references/unifi-architecture-and-vlans.md), [references/crestron-networking.md](references/crestron-networking.md), [references/crestron-nax-networking.md](references/crestron-nax-networking.md), [references/crestron-nax-nvx-avoip.md](references/crestron-nax-nvx-avoip.md), and [references/lutron-networking.md](references/lutron-networking.md).

### 2. Discover, Inspect & Audit an Existing UniFi Site
- **Discover Ubiquiti gear on the LAN** (UDP `10001` L2 broadcast + ARP Ubiquiti OUI match — zero credentials needed) or list remote consoles via Cloud (`--cloud` with `UNIFI_API_KEY`):
  ```powershell
  python scripts/unifi_tool.py discover
  python scripts/unifi_tool.py discover --cloud
  ```
- Export a sanitized read-only snapshot (VLANs, devices, port overrides, port profiles, WLANs, firewall zones/policies) via local Controller REST API or Official Integration API v1:
  ```powershell
  python scripts/unifi_tool.py --host https://192.168.1.1 export-snapshot --out .\site-snapshot.json
  ```
- Run the automated 12-check AV/Automation compliance audit against the snapshot:
  ```powershell
  python scripts/network_audit.py audit --snapshot .\site-snapshot.json
  ```
- Inspect individual switches, port VLAN assignments, LLDP neighbors, PoE draw, and active clients:
  ```powershell
  python scripts/unifi_tool.py --host https://192.168.1.1 vlans
  python scripts/unifi_tool.py --host https://192.168.1.1 devices
  python scripts/unifi_tool.py --host https://192.168.1.1 ports --switch "USW-Pro-Max-48"
  python scripts/unifi_tool.py --host https://192.168.1.1 clients --vlan 20
  ```

### 3. Configure VLANs, Switch Ports & PoE Safely
- **Create a VLAN** (dry-run first, then `--apply`):
  ```powershell
  python scripts/unifi_tool.py --host https://192.168.1.1 create-vlan --name "Control" --vlan-id 20 --subnet 10.20.0.1/24 --igmp-snooping off --mdns on
  python scripts/unifi_tool.py --host https://192.168.1.1 create-vlan --name "Control" --vlan-id 20 --subnet 10.20.0.1/24 --igmp-snooping off --mdns on --apply
  ```
- **Assign native/tagged VLANs per switch port** (supports ranges `1-8,12`; auto-strips orphaned `excluded_networkconf_ids` and enforces uplink/AP-AVoIP guards):
  ```powershell
  # Access ports for Crestron/Lutron (Native VLAN 20, Block All tagged)
  python scripts/unifi_tool.py --host https://192.168.1.1 set-port --switch "USW-Pro-Max-48" --ports 1-8 --native-vlan 20 --tagged block_all --poe auto --apply

  # AP trunk ports (Native Mgmt VLAN 1, Custom tagged VLANs 50,60,70 — excludes AVoIP 30)
  python scripts/unifi_tool.py --host https://192.168.1.1 set-port --switch "USW-Pro-Max-48" --ports 25-32 --native-vlan 1 --tagged custom --allow-vlans 50,60,70 --poe auto --apply
  ```
- **Power-cycle a PoE port** (e.g., hung TSW panel, AP, DoorBird, or Lutron RR-PROC3):
  ```powershell
  python scripts/unifi_tool.py --host https://192.168.1.1 poe-cycle --switch "USW-Pro-Max-48" --port 4 --apply
  ```
- **Reserve a Fixed IP (DHCP Reservation)** (mandatory for **DoorBird** `1c:ca:e3:*` which has no static IP UI, and recommended for Crestron/Lutron):
  ```powershell
  python scripts/unifi_tool.py --profile <site> set-fixed-ip --mac 1c:ca:e3:aa:bb:cc --ip 10.20.0.41 --vlan 20 --name "DoorBird-Porton" --apply
  python scripts/unifi_tool.py --profile <site> fixed-ips
  ```

### 4. Debug & Triage L1–L7 Failures
- Follow the layer-by-layer runbooks (No IP/Wrong VLAN, Discovery Failure, AVoIP Dropouts/Flood, WiFi Roaming Drops, ZBF Blocks, PoE Brownouts) and SSH diagnostic commands (`swctrl`, `mca-dump`, `tcpdump`, `iptables`) in [references/troubleshooting-playbook.md](references/troubleshooting-playbook.md).

## Extending This Skill for New Equipment

To add Ethernet/networking specs for new devices (e.g., Q-SYS, Sonos, Biamp, Shure, Hikvision, Araknis/Netgear AV switches):
1. Append structured entries (ports, multicast groups, DSCP, PoE class, VLAN recommendation, pitfalls) to [data/equipment-protocols.json](data/equipment-protocols.json) — `network_audit.py lookup` picks them up automatically.
2. Add a concise vendor guide under `references/<vendor>-networking.md` and link it in the References section below.
3. If the equipment introduces deterministic UniFi misconfiguration risks, add a check function to `scripts/network_audit.py`.

## References, Data & Scripts

- [references/unifi-architecture-and-vlans.md](references/unifi-architecture-and-vlans.md) — 7-VLAN taxonomy, UniFi Network 9.x/10.x Zone-Based Firewall matrix, switching/RSTP/port-profile standards, PoE/LLDP-MED, and UDM/Flex-Mini hardware caveats.
- [references/unifi-wifi-engineering.md](references/unifi-wifi-engineering.md) — 4-SSID settings matrix, RF channel/power planning, 802.11r/v/UAPSD/DTIM/PPSK rules, and Crestron TST-1080/iPad roaming tuning.
- [references/unifi-api-and-cli.md](references/unifi-api-and-cli.md) — Official Integration API v1, Site Manager Cloud Connector Proxy, Local Controller REST API schemas (`networkconf`, `portconf`, `port_overrides`, `devmgr`, ZBF v2), and SSH CLI (`swctrl`, `mca-dump`, `tcpdump`).
- [references/crestron-networking.md](references/crestron-networking.md) — 4-Series & Crestron Home ports, XiO Cloud FQDNs, Control Subnet vs Control VLAN, inter-VLAN matrix, EEE 802.3az & TSW LLDP PoE pitfalls.
- [references/crestron-nax-networking.md](references/crestron-nax-networking.md) — Deep Crestron DM NAX guide: full SKU matrix (`8ZSA`, `4ZSP`, `16AIN`, `AMP-X300`, `DM-NAX-XSP` 8K/eARC/Atmos PoE+, `4ZSA-50`, `AUD-IO`, `BTIO`), **IEEE 802.1Q VLAN Tagging (FW 3.2+, up to 10 virtual interfaces)** + physical Dual-NIC Traffic Isolation, `10.10.10.0/24` internal bridge conflict, Guest AirPlay 2/Spotify Connect cross-VLAN rules, AES67 `1 ms` bandwidth math, NVX `+1` multicast offset, `32:1` MAC-aliasing & link-local trap, PTPv2 BMCA, Dante Controller interop, and DM NAX troubleshooting/console commands.
- [references/crestron-nax-nvx-avoip.md](references/crestron-nax-nvx-avoip.md) — DM NVX (IGMPv2/Querier/Fast Leave/bitrates/LAG), DSCP conflict resolution (`56`/`48`/`46`/`34`), and UniFi Pro AV Switch Profiles & supported models.
- [references/lutron-networking.md](references/lutron-networking.md) — HomeWorks QSX, RadioRA 3, Athena & legacy LIP ports, LEAP mTLS, `224.0.37.42` UDP `2647` multicast, PoE/daisy-chain rules, Crestron ↔ Lutron integration, and UniFi IGMP/mDNS/ZBF fixes.
- [references/doorbird-networking.md](references/doorbird-networking.md) — DoorBird IP door stations (`D11xx`/`D21xx`/`D1812`), indoor stations (`A1101`), keypads (`A1121`), I/O controllers (`A1081`): DHCP-only fixed-IP reservations, OUI `1c:ca:e3` discovery, Crestron Home `DoorBirdCH` (`TCP 80` + `9783+` callbacks + ONVIF/RTSP `554` + SIP/Rava `5060`), outdoor port MAC allowlist vs `VLAN 40` ZBF isolation, and SIP ALG troubleshooting.
- [references/sip-voip-networking.md](references/sip-voip-networking.md) — SIP & VoIP IP phones (Yealink, Grandstream, Poly, Cisco, UniFi Talk, FreePBX/Asterisk, 3CX/SBC, Crestron Rava): P2P vs Local PBX Ring Groups vs Cloud PBX, SIP `5060/5061` + RTP `10000–20000`, `G.711`/`H.264`/`RFC 2833` DTMF, DSCP `EF 46`/`CS3 24`, UniFi SIP Conntrack/ALG OFF, LLDP-MED Voice VLAN, Smart Queues, and `tcpdump` SIP/RTP troubleshooting.
- [references/troubleshooting-playbook.md](references/troubleshooting-playbook.md) — L1–L7 triage map, 6 AV/automation field runbooks, and copy-paste UniFi SSH diagnostic commands.
- [data/equipment-protocols.json](data/equipment-protocols.json) — Extensible machine-readable catalog of Crestron, Lutron, DM NAX, DM NVX, Dante, AES67, and UniFi ports, multicast groups, DSCP mappings, and PoE classes.
- [scripts/unifi_tool.py](scripts/unifi_tool.py) — Stdlib Python CLI for UniFi Integration API v1 & Local Controller REST API (read inventory/ports/LLDP/clients/firewall, export snapshots, dry-run/apply VLANs, port VLAN/PoE overrides, PoE power-cycle).
- [scripts/network_audit.py](scripts/network_audit.py) — Stdlib Python offline/snapshot compliance auditor (12 AV/UniFi checks), VLAN/ZBF/WiFi blueprint generator, and `equipment-protocols.json` lookup CLI.
