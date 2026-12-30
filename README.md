# Infinity-Bridge/skills

Open collection of **AI Agent Skills** for Crestron engineering and field operations. Compatible with **Claude Code**, **Codex CLI**, **OpenCode**, **Cursor**, **Antigravity**, and any client supporting the [Agent Skills](https://agentskills.io) standard (`SKILL.md` + `references/` + `scripts/`).

> **Standalone without InfinityBridge:** The engineering skills — **`crestron-construct-engineering`**, **`crestron-simplplus-simplsharp`**, **`networking`**, and the local workflow of **`crestron-simpl-engineering`** — work **100% locally without an InfinityBridge account, Cloud MCP, or Proxy GPUI**. Only live remote processor operations use the InfinityBridge MCP server.

## Skill Ecosystem & End-to-End Nexus

```text
Crestron Construct / CH5 (.cuip -> .ch5z + .cse2j + .chd)
  [crestron-construct-engineering]
        │  lockstep .chd + Csig.* reserved joins + offline overlay (18494/18495)
        ▼
SIMPL Windows (.smw -> .lpz) + All 4 Extender Families (Device/Helpers6, .chd, .sgd, .dsj)
  [crestron-simpl-engineering]  ◄──  [crestron-simplplus-simplsharp] (.usp/.ush/.clz)
        │  live signals, IPT -P:<slot>, PROGLOAD, Debugger, Crestron Home CWS v2
        ▼
Live Processors & Fleet Operations (optional MCP / Cloud)
  [infinitybridge-field-ops]  ·  [crestron-home-engineering]
        │  VLANs, switch ports, ZBF, WiFi, Pro AV QoS, IGMP/mDNS, LEAP/CIP/PTPv2
        ▼
Ethernet & WiFi Network Infrastructure (Ubiquiti UniFi + Crestron + Lutron + AVoIP)
  [networking]
```

Use `crestron-simpl-engineering` → `references/signal-naming-convention.md` across both UI contracts (panel-agnostic) and SIMPL (`TP1_`, `TP2_`, `MOB1_` prefixes + `_press`, `_fb`, `_os`, `_lvl`, `_txt`).

## Skill Catalog

| Skill | Version | Works without InfinityBridge? | Requirements | Included CLI scripts (stdlib Python) |
|---|---|---|---|---|
| [`crestron-simplplus-simplsharp`](skills/crestron-simplplus-simplsharp/SKILL.md) | `1.2.1` | **Yes — 100% standalone** | Windows, Crestron SIMPL/SPlusCC, .NET Framework 3.5, Python 3.10+ | `new_simplsharp_project.py`, `build_simplsharp_clz.py`, `build_simplplus.py` |
| [`crestron-simpl-engineering`](skills/crestron-simpl-engineering/SKILL.md) | `1.6.0` | **Yes — local `.smw`, all 4 extender families (Device/`Helpers6`, `.chd`, `.sgd`, `.dsj`), compile, triage & `.umc`/`.cmc` libraries work 100% standalone.** *(Live `SIMPLAccess` ops optionally use InfinityBridge MCP `?profile=simpl`.)* | Windows + SIMPL Windows / SPlusCC / `CmSmplLt` + Python 3.10+ (for local builds) | `smw_tool.py`, `extender_tool.py`, `compile_simpl.py`, `mcp_simpl_lab.py` |
| [`crestron-construct-engineering`](skills/crestron-construct-engineering/SKILL.md) | `1.3.0` | **Yes — local scaffold, Contract Extenders (`.cse2j`/`CheckChdIntegrity`-compliant `.chd`) + numeric/hybrid legacy joins, signal nomenclature, `Csig.*` reserved joins, offline overlay, theming, `.ch5z` build, PC preview/export & `.smw` multi-panel audit work standalone.** | Node 20/24 (or Construct bundled Node) + Python 3.10+ | `ch5_project_tool.py`, `ch5_build_deploy.py`, `ch5_multipanel_check.py` |
| [`crestron-home-engineering`](skills/crestron-home-engineering/SKILL.md) | `1.4.0` | **Reference usable standalone** (Crestron Home OS 4.12+ CWS v2 DTOs, OOBE commissioning contract, JSON recipes, confirmation gates & WebDriver `:4490` architecture). *(Live commissioning requires InfinityBridge MCP `?profile=home`.)* | Any OS (Markdown reference); InfinityBridge MCP for live control | — |
| [`infinitybridge-field-ops`](skills/infinitybridge-field-ops/SKILL.md) | `1.8.0` | **No — requires InfinityBridge** | InfinityBridge Cloud MCP (`/mcp`) + `INFINITY_API_KEY` + optional Proxy GPUI | — |
| [`networking`](skills/networking/SKILL.md) | `1.2.2` | **Yes — 100% standalone** | Any OS + Python 3.10+ (stdlib only) + optional UniFi Network 8.x/9.x/10.x controller/API key | `unifi_tool.py`, `network_audit.py` |

---

## Installation

### Option 1: Recommended (`npx skills`)

Installs each skill directory complete with `SKILL.md`, `references/*.md`, and `scripts/*.py`:

```bash
# Install all 6 skills (auto-detects installed agents)
npx skills add Infinity-Bridge/skills

# Install only the standalone engineering skills (no InfinityBridge required)
npx skills add Infinity-Bridge/skills --skill crestron-construct-engineering --skill crestron-simplplus-simplsharp --skill crestron-simpl-engineering --skill networking

# Target specific agent(s) explicitly
npx skills add Infinity-Bridge/skills --agent antigravity --agent opencode
npx skills add Infinity-Bridge/skills --agent claude-code --agent codex
```

### Option 2: Direct GitHub Sync / No Node or Git (`sync_skills.py`)

Stdlib-only Python **3.10+** updater that pulls directly from GitHub, verifies SHA-256 checksums (32 MiB cap), validates `--repo`/`--ref`, and replaces files atomically with backup kept outside `TemporaryDirectory`:

```powershell
# Download the updater
Invoke-WebRequest -Uri "https://raw.githubusercontent.com/Infinity-Bridge/skills/main/scripts/sync_skills.py" -OutFile sync_skills.py

# Install all skills into ~/.agents/skills (override destination with --target <dir>)
python sync_skills.py

# Install only standalone engineering skills
python sync_skills.py --skill crestron-construct-engineering --skill crestron-simplplus-simplsharp --skill crestron-simpl-engineering --skill networking

# Pin an immutable release tag instead of main
python sync_skills.py --ref v1.8.1 --tag
```

---

## How to Use Each Skill

AI agents automatically load the matching skill when your prompt touches its domain. Example workflows and prompts:

### 1. `crestron-simplplus-simplsharp` *(100% standalone)*
- **Best for:** creating new `.usp`/`.ush` SIMPL+ modules and CF 3.5 / `net472` SIMPL# `.clz` libraries **without Visual Studio 2008**.
- **Direct CLI examples:**
  ```powershell
  python scripts/new_simplsharp_project.py --name Acme.Bridge --out .\Acme.Bridge --version 1.0.0.0 --with-usp
  python scripts/build_simplsharp_clz.py --csproj .\Acme.Bridge\Acme.Bridge\Acme.Bridge.csproj --configuration Debug --out .\Acme.Bridge\dist
  python scripts/build_simplplus.py .\Acme.Bridge\SIMPL\Acme.Bridge_Example_v1.0.usp --clz .\Acme.Bridge\dist\Acme.Bridge.clz
  ```
- **Example prompt:** *"Create a new SIMPL# CF 3.5 library with a matching SIMPL+ wrapper that parses JSON over TCP, compile it dual-target, and fix any SPlusCC or signing errors."*

### 2. `crestron-simpl-engineering` *(local standalone + optional live `SIMPLAccess`)*
- **Best for:** inspecting/editing `.smw` programs, managing **all 4 extender families** (Device Extenders via `symlib2.tio` `Helpers6`, CH5 `.chd` Contract Extenders via zero-loss `diff-chd` → `snapshot-chd` → `ALT + U` → `verify-sync`, Smart Graphics `.sgd`/`.ced`, DSP `.dsj`), canonical signal nomenclature (`signal-naming-convention.md`), `.umc`/`.cmc` libraries, headless compilation via `CmSmplLt.SmpWinLt`, `.lpz` artifact inspection, closed-loop compile error triage, and complete **3-Series** (`console-commands-3series.md`) & **4-Series** (`console-commands-4series.md`) console command references (incl. `HIDHELP`, hidden OS commands, Toolbox templates, and 3-Series vs 4-Series diff). Pair with InfinityBridge MCP (`?profile=simpl`, `SIMPLAccess 0.8.0.0+`) for live signals, debugger watch, uploads, remote LAN `ip_scan`, and `PROGLOAD`.
- **Direct CLI examples:**
  ```powershell
  python scripts/smw_tool.py inspect .\MyProgram.smw
  python scripts/smw_tool.py validate .\MyProgram.smw
  python scripts/extender_tool.py catalog --device "TSW-770"
  python scripts/extender_tool.py diff-chd --smw .\MyProgram.smw --chd .\MyUI.chd
  python scripts/compile_simpl.py smw .\MyProgram.smw
  python scripts/compile_simpl.py inspect-lpz .\MyProgram.lpz
  ```
- **Example prompts:**
  - *(Local)* *"Validate `Main.smw`, inspect its extenders, add Ethernet Offline Manager (`633`) to XPanel 2.0 using `extender_tool.py`, compile it, and diagnose any warnings."*
  - *(Construct handoff)* *"Run `diff-chd` and `snapshot-chd` on `Main.smw` before I sync `MyUI.chd` in SIMPL Windows (`ALT + U`), then verify zero signal loss and recompile."*
  - *(Live with MCP)* *"Check `IPT -P:2` and active signals on the lab CP3N, upload the new `.lpz` + `.zig` to slot 3 with `confirmLoad: true`, and run a 3s debugger watch."*

### 3. `crestron-construct-engineering` *(standalone local + live PC/panel staging)*
- **Best for:** scaffolding, theming, validating, and compiling Crestron Construct / CH5 `.ch5z` interfaces for 70/80-series touch screens, Crestron ONE (iOS/Android), and Web XPanel — defaulting to Contract Extenders (`.cse2j` + `CheckChdIntegrity`-compliant `.chd`) while supporting legacy numeric/hybrid joins (`--join-mode`), standardized signal nomenclature (`_press`, `_fb`, `_os`, `_lvl`, `_txt`), `Csig.*` reserved joins, mandatory offline overlay (`18494`/`18495`), local PC-to-processor preview, end-user PC export, and SIMPL multi-panel isolation (`CCROSS`/`ECROSS`/`ECCONNECT`).
- **Direct CLI examples:**
  ```powershell
  python scripts/ch5_project_tool.py scaffold --name MyUI --out .\MyUI --devices TSW-770,TSW-1070,CrestronOne
  python scripts/ch5_project_tool.py validate --project .\MyUI
  python scripts/ch5_build_deploy.py build --project .\MyUI --install
  python scripts/ch5_build_deploy.py preview --ch5z .\MyUI\dist\prod\myui.ch5z --host <ip> --ipids 0x11,0x12 --open
  ```
- **Example prompts:**
  - *(Greenfield)* *"Scaffold a dark-themed Construct/CH5 interface for TSW-770 and Crestron ONE using Contract Extenders, keep the mandatory offline overlay, validate, compile `.ch5z`, and stage it locally on PC against the processor."*
  - *(Legacy numeric)* *"Validate my existing numeric-join CH5 project with `--join-mode numeric`, add a custom brand theme, and export a standalone PC desktop package."*

### 4. `crestron-home-engineering` *(standalone reference + live commissioning via MCP)*
- **Best for:** Crestron Home OS `4.12+` CWS v2 DTOs (Domains A–F), JSON recipes (rooms, device assignment, scenes, sequences, keypads), confirmation-gate rules, WebDriver `:4490` logic blocks wired to Crestron Home Sequences, driver lifecycle (`InfinityBridge.Main 0.0087.0000`, `Remote 0.0037.0000`), and the dedicated **Crestron Home (`CH` / `PYNG` / C-Wolf) Console Command Reference** (`console-commands-crestron-home.md` — `ENABLEPROGRAMCMD` gate, 36 live `CH` subsystems, 9 live `CH API` nodes, 652 `CH` tree commands, 199 direct commands, and 102 hidden legacy debug loggers).
- **Example prompts:**
  - *(Reference)* *"Draft the exact CWS v2 payload to create a room, assign a keypad, and configure button actions on Home OS 4.12+."*
  - *(Live with MCP)* *"Audit the target CP4-R using `ib_cws_read(preset='audit', summaryOnly=true)`, then wire a toggle logic block to the Welcome sequence with `expectedRevision`."*

### 5. `infinitybridge-field-ops` *(requires InfinityBridge MCP `v1.5.0` / `@infinitybridge/contracts 4.6.1`)*
- **Best for:** safe day-to-day fleet and processor operations across the **19 MCP tools (8 RO / 2 Safe-Write / 9 Destructive), 6 Resources, and 6 Prompts** — projects (governed by the **Standalone AI Access Popup**, max 24h sliding auto-relock, licenses, telemetry policy, alarms & bounded SSE event snapshots), inventory, batched console diagnostics (`commands: [...]` `1..16` over the **Persistent SSH Shell Pool `90s` idle TTL**, `IPT -P:<slot>`, `lan_diagnostics`), remote LAN relay & **Unified Remote Discovery** (`ib_remote_read`/`ib_remote_write`: Crestron Ethernet/Cresnet/IP Table discovery, RFC1918 IP-range TCP `ip_scan` via `capabilities.ipScan` on `Remote 0.0037.0000+` / `SIMPLAccess 0.8.0.0+`, unified subordinate targets, TOFU TLS-pinned HTTP/HTTPS, bounded TCP probe/exchange; UI counterparts in Cloud `ProcessorRemoteIpScanPanel` + 1-click Target Registration and Proxy GPUI `v0.2.25` `RemotePage` + Private LAN Browser quick open), WebDriver/Lutron/IR thermostats (`.ir` sideload), CWS v2 presets & `dryRun`/`preSnapshot`/`readback` mutations, protected **Persistent SFTP Session Pool (`120s` idle TTL)** FileOps & subordinate SSH (`primary`/`org-chdevice`/`saved` server-side credentials, FIFO `maxConcurrent = 1` per `(pid, targetId)`), **zero auth-retry anti-lockout circuit-breaker** (`409 credential_auth_locked` / `429 target_auth_cooldown`, `retrySafe: false`, no `CTP -> SSH` double-auth on invalid password), SIMPLAccess, local driver deploy, and operational console (`PROGRESET`, `PROGLOAD`, `REBOOT`).
- **Example prompt:** *"List online processors, bind the Main Controller as session target, check Lutron and IR overview, upload `tv.ir`, and verify with a readback."*

### 6. `networking` *(100% standalone — Ubiquiti UniFi + Crestron + Lutron + DoorBird + SIP/VoIP + AVoIP)*
- **Best for:** designing, configuring, auditing, and troubleshooting Ubiquiti UniFi networks (Network 8.x–10.x, UDM/UCG/USW/U6/U7) carrying Crestron (4-Series, Crestron Home, Control Subnet, DM NAX/802.1Q/`DM-NAX-XSP`, DM NVX), Lutron (HomeWorks QSX, RadioRA 3, Athena, LEAP/LIP, `224.0.37.42` multicast), DoorBird (IP door stations, `A1101`/`A1081`, DHCP-only reservations), SIP/VoIP IP phones (Yealink/Grandstream/FreePBX/3CX/Crestron Rava, LLDP-MED Voice VLAN, SIP ALG OFF, DSCP `EF 46`/`CS3 24`), and AES67/Dante AV-over-IP — including minimal 3-VLAN + Guest AirPlay/Spotify to NAX architecture, Zone-Based Firewall, Pro AV QoS, WiFi RF/roaming, encrypted OS vault (`auth-save`), LAN/Cloud discovery (`discover`), and UniFi API automation (`set-port`, `set-fixed-ip`, `poe-cycle`, offline snapshot audits).
- **Direct CLI examples:**
  ```powershell
  python scripts/network_audit.py plan --preset residential --out .\network-plan.json
  python scripts/network_audit.py lookup --vendor lutron
  python scripts/unifi_tool.py --host https://192.168.1.1 export-snapshot --out .\site-snapshot.json
  python scripts/network_audit.py audit --snapshot .\site-snapshot.json
  python scripts/unifi_tool.py --host https://192.168.1.1 set-port --switch "USW-Pro-Max-48" --ports 1-8 --native-vlan 20 --tagged block_all --poe auto
  ```
- **Example prompts:**
  - *"Audit this exported UniFi site snapshot for Crestron DM NAX, Lutron QSX, and AP VLAN leakage issues."*
  - *"Create VLAN 20 (Control, IGMP Snooping OFF) and VLAN 30 (AVoIP, IGMP Snooping ON), then assign ports 1-8 on USW-Pro-Max-48 as Control access ports and ports 25-28 as AP trunks excluding VLAN 30."*

---

## Updating Skills

### With `npx skills`
```bash
npx skills update
```

### With `sync_skills.py`
```bash
# Check for drift without modifying files (exit 0 = up to date, exit 1 = outdated)
python sync_skills.py --check

# Update all skills to latest main (removes orphaned files atomically)
python sync_skills.py

# Update to a specific tagged release
python sync_skills.py --ref v1.8.1 --tag
```

---

## Configuring the InfinityBridge MCP Server

Only needed for **`infinitybridge-field-ops`** and live processor workflows in **`crestron-home-engineering`** / **`crestron-simpl-engineering`**. You can also use the interactive setup wizard in InfinityBridge Cloud at **`https://infinity.homecontrol.cl/mcp-skills`** (`/<workspace>/mcp-skills`).

### 1. Create & Export Your API Key
Generate a Personal API Key (`ibk_...`) in your InfinityBridge Cloud organization settings and store it in the environment variable `INFINITY_API_KEY`. **Never hardcode keys in config files, chat messages, or Git.**

### 2. Endpoint & Optional Query Scoping

Base Streamable HTTP endpoint: **`https://infinity.homecontrol.cl/mcp`**

| Query param | Values | Effect |
|---|---|---|
| `?profile=` | `all` *(default)* \| `home` \| `simpl` | Exposes `19`, `17`, or `13` tools |
| `?readonly=` | `1`\|`true` | Exposes read-only tools only (`all`=`8`, `home`=`7`, `simpl`=`6`) |
| `?pid=` | `<processorId>` | Sets default target processor for that connection |
| `?lock=` | `1`\|`true` *(requires `pid`)* | Locks connection to `?pid=` (`403 target_locked` on cross-`pid` calls) |

> **Per-project AI write lock (max 24h sliding auto-relock, human-only):** Each project defaults to read-only for `ibk_` AI clients (`403 project_ai_read_only`). Cloud (`PATCH /api/projects/{id}`) blocks `ibk_` AI clients from changing `ai_read_only` in **either** direction (cannot lock or unlock); an interactive human **`owner`/`admin`** toggles AI access exclusively via the **Standalone AI Access Popup** (removed from Project Settings) in Cloud UI (project header pill / sidebar row) or Proxy GPUI `v0.2.25` (project header pill) for `1..1440` min (max `24h`). Each successful MCP write slides the window forward by up to 24h; idle projects auto-relock.

### 3. Client Configuration

#### OpenCode (`opencode.json`)
```json
{
  "mcp": {
    "infinitybridge": {
      "type": "remote",
      "url": "https://infinity.homecontrol.cl/mcp",
      "enabled": true,
      "headers": {
        "Authorization": "Bearer {env:INFINITY_API_KEY}"
      }
    }
  }
}
```

#### Codex CLI (`~/.codex/config.toml`)
```toml
[mcp_servers.infinitybridge]
url = "https://infinity.homecontrol.cl/mcp"
bearer_token_env_var = "INFINITY_API_KEY"
```

#### Claude Code (CLI or `.mcp.json`)
Keep the env var unexpanded inside `.mcp.json` or pass it via your shell environment without echoing plaintext secrets into logs or history:

**Bash / zsh (do not commit expanded keys):**
```bash
# Reads $INFINITY_API_KEY from env at invocation; avoid enabling shell xtrace (`set -x`)
claude mcp add --transport http infinitybridge "https://infinity.homecontrol.cl/mcp" \
  --header "Authorization: Bearer ${INFINITY_API_KEY}"
```

**PowerShell (avoid printing or saving expanded keys in transcript logs):**
```powershell
# Preferred: use .mcp.json below so Claude Code reads the key without CLI arg expansion.
# If adding via CLI, pass from env only in an ephemeral session without logging:
claude mcp add --transport http infinitybridge "https://infinity.homecontrol.cl/mcp" `
  --header "Authorization: Bearer $env:INFINITY_API_KEY"
```

**`.mcp.json` (recommended cross-platform config — zero plaintext key expansion):**
```json
{
  "mcpServers": {
    "infinitybridge": {
      "type": "http",
      "url": "https://infinity.homecontrol.cl/mcp",
      "headers": {
        "Authorization": "Bearer ${INFINITY_API_KEY}"
      }
    }
  }
}
```

#### Antigravity (`~/.gemini/config/mcp_config.json`)
```json
{
  "mcpServers": {
    "infinitybridge": {
      "serverUrl": "https://infinity.homecontrol.cl/mcp",
      "headers": {
        "Authorization": "Bearer ${INFINITY_API_KEY}"
      }
    }
  }
}
```

After reloading your client, verify connectivity by calling `ib_fleet_read(scope="session")`.

---

## Prerequisites

- **Markdown skills & MCP references:** cross-platform (Windows, macOS, Linux).
- **Local Python compiler/editor scripts:** Python **3.10+** (standard library only — **zero `pip install` dependencies**) on **Windows** with Crestron tools installed (`SIMPL Windows`, `SPlusCC.exe`, `.NET Framework 3.5` for CF 3.5 `.clz` builds).

## Safety & Security

- **Zero hardcoded secrets:** remote scripts read `INFINITY_API_KEY` from the environment (or local Windows DPAPI file `%USERPROFILE%\.infinitybridge\agent-api-key.dpapi`) in memory only.
- **Anti-lockout & connection pooling:** live processor/network skills enforce **zero auth-retry** (`retrySafe: false` on `401 authentication_failed`, `409 credential_auth_locked`, `429 target_auth_cooldown`, `409 ssh_password_expired`, or target HTTP `401`/`403`; no `CTP -> SSH` double-auth on invalid password) plus **Persistent SSH Shell (`90s`) / SFTP (`120s`) pooling** (`maxConcurrent = 1` FIFO per `(pid, targetId)`) and mandatory `commands: [...]` (`1..16`) batching to protect 3-Series/4-Series Crestron, Lutron, DoorBird, and UniFi devices from lockout and SSH storms.
- **No fabricated hardware checks:** a green local `.smw`/`.usp`/`.clz` compile validates artifact integrity only — always verify loading, signals, and `ERRLOG` on physical Crestron hardware.
- **No customer/internal data:** this repository contains only generic engineering documentation and reusable tooling.

## Repository Layout

```text
skills/
├── README.md
├── LICENSE
├── scripts/
│   └── sync_skills.py            # Stdlib GitHub updater (SHA-256 + 32 MiB cap)
└── skills/
    ├── crestron-construct-engineering/
    ├── crestron-simplplus-simplsharp/
    ├── crestron-simpl-engineering/
    ├── crestron-home-engineering/
    ├── infinitybridge-field-ops/
    └── networking/
```

## Complementary Official Ecosystem (`Crestron/CrestronAISkills`)

Crestron's official plugin marketplace at [`Crestron/CrestronAISkills`](https://github.com/Crestron/CrestronAISkills) complements `Infinity-Bridge/skills` (it does not replace the standalone SIMPL/Construct/CF 3.5 build tooling or InfinityBridge MCP workflows in this repo). You can install both side-by-side:

```bash
claude plugin marketplace add Crestron/CrestronAISkills
copilot plugin marketplace add Crestron/CrestronAISkills
```

## Versioning & Source of Truth

This repository (`Infinity-Bridge/skills`) is the **single source of truth** for all 6 skills. Each skill carries its own semantic version in `SKILL.md` frontmatter (`version: x.y.z`), and releases are published as immutable Git tags on GitHub.
