# CrestronSkills

Open collection of **AI Agent Skills** for Crestron engineering and field operations. Compatible with Claude Code, Codex CLI, OpenCode, Cursor, Antigravity, and any host implementing the [Agent Skills](https://agentskills.io) standard (`SKILL.md` + `references/` + `scripts/`).

> **Standalone without InfinityBridge:** The Crestron engineering skills — especially **`crestron-simplplus-simplsharp`** and the local workflow of **`crestron-simpl-engineering`** — work **100% locally without an InfinityBridge account, Cloud MCP, or Proxy GPUI**. Only live remote processor operations use InfinityBridge MCP.

## Skill Catalog

| Skill | Version | Works without InfinityBridge? | Requirements | Included CLI scripts (stdlib Python) |
|---|---|---|---|---|
| [`crestron-simplplus-simplsharp`](skills/crestron-simplplus-simplsharp/SKILL.md) | `1.1.0` | **Yes — 100% standalone** | Windows, Crestron SIMPL/SPlusCC, .NET Framework 3.5, Python 3.10+ | `new_simplsharp_project.py`, `build_simplsharp_clz.py`, `build_simplplus.py` |
| [`crestron-simpl-engineering`](skills/crestron-simpl-engineering/SKILL.md) | `1.2.0` | **Yes — local `.smw` authoring, editing, validation, compilation, error triage & `.umc`/`.cmc` libraries work 100% standalone.** *(Live `SIMPLAccess` ops optionally use InfinityBridge MCP `?profile=simpl`.)* | Windows + SIMPL Windows / SPlusCC / `CmSmplLt` + Python 3.10+ (for local builds) | `smw_tool.py`, `compile_simpl.py`, `mcp_simpl_lab.py` |
| [`crestron-home-engineering`](skills/crestron-home-engineering/SKILL.md) | `1.1.0` | **Reference usable standalone** (Crestron Home OS 4.12+ CWS v2 DTOs, confirmation gates & WebDriver `:4490` architecture). *(Live remote commissioning requires InfinityBridge MCP `?profile=home`.)* | Any OS (Markdown reference); InfinityBridge MCP for live control | — |
| [`infinitybridge-field-ops`](skills/infinitybridge-field-ops/SKILL.md) | `1.2.0` | **No — requires InfinityBridge** | InfinityBridge Cloud MCP (`/mcp`) + API key (`INFINITY_API_KEY`) + optional Proxy GPUI | — |

## Quick Install & Update

### Option 1: Recommended (`npx skills`)

Install all 4 skills into your agent(s):

```bash
npx skills add Infinity-Bridge/CrestronSkills
```

Install only the standalone SIMPL+ / SIMPL# and SIMPL Windows engineering skills (no InfinityBridge needed):

```bash
npx skills add Infinity-Bridge/CrestronSkills --skill crestron-simplplus-simplsharp --skill crestron-simpl-engineering
```

Update installed skills later:

```bash
npx skills update
```

### Option 2: Direct GitHub Download / No Node or Git (`sync_skills.py`)

If you are on a workstation without Node/Git (or want SHA-256-verified updates that remove orphaned files automatically), use the bundled stdlib updater pulling directly from GitHub:

```powershell
# Download the standalone updater
Invoke-WebRequest -Uri "https://raw.githubusercontent.com/Infinity-Bridge/CrestronSkills/main/scripts/sync_skills.py" -OutFile sync_skills.py

# Check for updates without modifying local files (exit 1 if outdated)
python sync_skills.py --check

# Install or update all skills from main (or pin a release with --ref v1.2.0 --tag)
python sync_skills.py

# Install only the standalone SIMPL engineering skills
python sync_skills.py --skill crestron-simplplus-simplsharp --skill crestron-simpl-engineering
```

## What Each Skill Covers

### `crestron-simplplus-simplsharp` *(100% standalone)*
- Scaffolds CF 3.5 SIMPL# solutions (`.sln`, `.csproj`, `AssemblyInfo.cs`, optional `.usp` wrapper).
- Compiles, metadata-patches, signs (`VerifyAssembly`), and packages deterministic 3-Series `.clz` libraries **without Visual Studio 2008**.
- Compiles SIMPL+ (`.usp` → `.ush`) in a single dual-target (`series3 series4`) `SPlusCC.exe` pass and handles `SPlusCC` quirk exit code `116` safely.
- Documents `.usp` ↔ `.clz` thread-safety, `_SKIP_` layout, CF 3.5 restrictions (no Roslyn IL, no `using` on `HMACSHA256`), and Series 4 `net472` patterns.

### `crestron-simpl-engineering` *(local standalone + optional live SIMPLAccess)*
- Inspects, validates, and deterministically edits SIMPL Windows `.smw` programs (`ObjTp` blocks, `Sm`/`Sg`/`Cm`, `//__serial_reserved__`).
- Compiles `.usp` and `.smw` (via `CmSmplLt.SmpWinLt` COM x86 STA) and inspects `.lpz` artifacts (`boot.bt`, embedded `.sig`, `DeviceDBVersion`).
- Provides a closed compile → log → fix triage loop for `SPlusCC`, `CmSmplLt`, `MSBuild`/signer, and `.lpz` errors.
- Covers user symbol macros (`.umc`/`.cmc`) and `UserMacro`/`UsrSplus`/`UserDB` layouts.
- When paired with InfinityBridge MCP (`?profile=simpl`), also drives live `SIMPLAccess` signals, `.sig`/`.zig` symbols, bounded WSS debugger watch, `.lpz`/`.cpz` upload, and `PROGLOAD`.

### `crestron-home-engineering` *(reference standalone + live commissioning via MCP)*
- Complete Crestron Home OS `4.12+` CWS v2 API & DTO reference across Domains A–F, verified `ProgramVersion` quirks, and WSS `:49000` event semantics.
- Confirmation-gate & hard-deny policy guide for high-impact operations.
- WebDriver `:4490` logic blocks, Lutron/IR workflows, SFTP/FileOps protected paths, and local driver lifecycle.

### `infinitybridge-field-ops` *(requires InfinityBridge)*
- Operating rules and exact tool contracts for the 17-tool InfinityBridge Cloud MCP (`/mcp`), optional URL scoping (`?profile=`, `?readonly=1`, `?pid=`, `?lock=1`), `projects.ai_read_only`, Proxy GPUI LAN operations, Lutron/IR thermostats, SFTP/FileOps, and operational console commands.

## Prerequisites

- **Markdown skills & MCP references:** cross-platform (Windows, macOS, Linux).
- **Local Python compiler/editor scripts:** Python **3.10+** (standard library only — **zero `pip install` dependencies**) on **Windows** with Crestron tools installed (`SIMPL Windows`, `SPlusCC.exe`, `.NET Framework 3.5` for CF 3.5 `.clz` builds).

## Safety & Security

- **Zero hardcoded secrets:** remote scripts read `INFINITY_API_KEY` from the environment (or local Windows DPAPI file `%USERPROFILE%\.infinitybridge\agent-api-key.dpapi`) in memory only.
- **No fabricated hardware checks:** a green local `.smw`/`.usp`/`.clz` compile validates artifact integrity only — always verify loading, signals, and `ERRLOG` on physical Crestron hardware.
- **No customer/internal data:** this repository contains only generic engineering documentation and reusable tooling.

## Repository Layout

```text
CrestronSkills/
├── README.md
├── LICENSE
├── scripts/
│   └── sync_skills.py            # Stdlib mirror updater (SHA-256 + orphan cleanup)
└── skills/
    ├── crestron-simplplus-simplsharp/
    ├── crestron-simpl-engineering/
    ├── crestron-home-engineering/
    └── infinitybridge-field-ops/
```

## Versioning & Source of Truth

This repository (`Infinity-Bridge/CrestronSkills`) is the **single source of truth** for all four skills. Each skill carries its own semantic version in `SKILL.md` frontmatter (`version: x.y.z`), and repository releases are published as immutable Git tags on GitHub.
