---
name: crestron-construct-engineering
version: 1.3.0
license: MIT
compatibility: "Local Construct/CH5 scaffolding, validation, contract generation, and .ch5z compilation are standalone (Node 20/24 + Python 3.10+ stdlib; Crestron Construct IDE optional). Panel deploy uses ch5-cli or SFTP/SSH; live SIMPL Debugger E2E pairs with crestron-simpl-engineering and InfinityBridge MCP (?profile=simpl)."
description: "Build, validate, compile (.ch5z), deploy, and end-to-end debug Crestron Construct and CH5 HTML5 interfaces for 70-series+ touch screens (TSW-570/770/1070, TSW-880/1080/1580, TST-1080), Crestron ONE (iOS/Android), and HTML5 Web XPanel, paired with SIMPL Windows multi-panel isolation (CCROSS/ECROSS/ECCONNECT) and SIMPL Debugger verification."
---

# Crestron Construct & CH5 Engineering

> **Standalone local workflow:** Scaffolding CH5/Construct projects, generating `.cse2j`/`.chd` contracts, validating 70-series performance budgets, compiling `.ch5z` archives, and auditing `.smw` multi-panel isolation work **100% locally without InfinityBridge**. Live remote SIMPL Debugger sessions and processor uploads optionally pair with `crestron-simpl-engineering` and InfinityBridge MCP (`?profile=simpl`).

Use this skill to design, build, validate, package (`.ch5z`), deploy, and end-to-end verify Crestron Construct / CH5 interfaces across **70-series and 80-series touch screens** (`TSW-570`, `TSW-770`, `TSW-1070`, `TSW-880`, `TSW-1080`, `TSW-1580`, `TST-1080`), **Crestron ONE (iOS & Android)**, and **HTML5 Web XPanel**, alongside properly isolated **SIMPL Windows** logic (`CCROSS`/`ECROSS`/`ECCONNECT`). For `.smw`/`.lpz`/`.usp` editing and `SIMPLAccess` runtime ops, pair with `crestron-simpl-engineering`; for standalone `.usp`/`.clz` authoring use `crestron-simplplus-simplsharp`; for fleet/CWS/WebDriver operations use `infinitybridge-field-ops`; for `TSW` LLDP-MED PoE+, `TST-1080` 5 GHz WiFi roaming, HTML5 Web XPanel (`443`/`49200` WSS) cross-VLAN firewall rules, and Ubiquiti UniFi networking use `networking`.

## Safety & Hardware Guardrails

1. **Mandatory backup before any panel write**: always back up `/display/*`, `VER`, `IPT`, and `APPMODE` (with SHA-256 manifest) via `scripts/ch5_build_deploy.py backup-panel` before deploying a `.ch5z` to a physical touch screen. `deploy --target touchscreen` refuses to run without a verified `--backup-dir` (unless `--skip-backup` is explicitly passed for a factory-blank lab unit).
2. **Credentials from env/DPAPI only**: resolve panel SSH/SFTP passwords from an environment variable (`--password-env CRESTRON_PANEL_PASSWORD`, never passed on the CLI or written to disk/logs/git) and InfinityBridge keys from `INFINITY_API_KEY` or `%USERPROFILE%\.infinitybridge\agent-api-key.dpapi`.
3. **Multi-panel isolation by design**: never tie page navigation, subpage visibility, popups, modals, or room-selection latches directly to shared equipment signals. Every touch screen / mobile instance gets its own prefix (`TP1_`, `TP2_`, `MOB1_`), its own navigation `Interlock`, and its own `CCROSS`/`ECCONNECT` routing instance (`ControlID` unique per panel, `EquipmentID` unique per room/source).
4. **Unique IP-IDs across all program slots**: verify `IPT -P:1..10` before assigning an Ethernet IP-ID to any `TSW-*`, `Crestron App`, or `HTML5 Web XPanel` symbol.
5. **Contract Extender Mode default + Numeric Join legacy support**: new projects should use `.cse2j` + native `.chd` Contract Extenders (`--join-mode contract`, 1-based `smartObjectId` / `Control Join Id`) paired with Crestron Reserved Joins (`Csig.*`). Existing/legacy projects already using standard numeric join IDs (`1..16000`) or migrating incrementally are fully supported via `--join-mode numeric` or `--join-mode hybrid` (with `auto` detection in `validate`).
6. **Standardized Signal Naming Nomenclature**: follow lowercase role suffixes (`_press`, `_fb`, `_set`, `_lvl`, `_idx`, `_txt`, `_os`, `_il`, `_tog`, `_sr`, `_buf`, `_dly`, `_eq`, `_init`, `_not`, `_db`, `_ramp`, `_busy`, `_err`) and keep contracts panel-agnostic (apply `TP1_`, `TP2_`, `MOB1_` in SIMPL Windows). See `crestron-simpl-engineering` → `references/signal-naming-convention.md`.
7. **Mandatory Offline Page/Popup**: every Construct/CH5 project (contract, numeric, or hybrid) must keep a global blocking offline overlay bound to `Csig.Control_Systems_Offline_fb` (`18495`) and `Csig.All_Control_Systems_Online_fb` (`18494`) plus WebXPanel CIP/WS disconnect events.
8. **Never claim hardware acceptance from a green compile**: a clean `.ch5z` archive and `compileRc=0` `.lpz` prove artifact integrity only. Verify live on panel + processor via `PROJECTLOAD`, `PROGCOMMENTS:<slot>`, `IPT -P:<slot>`, and SIMPL Debugger (`DBGSIGNAL:<slot> RESET`, `TIME OFF`, `ALL OFF` teardown).

## Included CLI Tools (Python 3.10+, stdlib-first)

| Script | Purpose |
|---|---|
| [scripts/ch5_project_tool.py](scripts/ch5_project_tool.py) | `scaffold` a Construct/CH5 project (`--join-mode contract\|numeric`, mandatory `offline-overlay` widget), `generate-contract` (nested `.cse2j` + native SIMPL `.chd` + `join-map.json`), `create-theme` (custom CSS theme registered in `project-config.json`), and `validate` HTML/CH5 attributes against `schema.json`, supporting `--join-mode auto\|contract\|numeric\|hybrid`, nomenclature audit, `Csig.*` reserved joins, offline guard, 70-series weights & SPA health audit. |
| [scripts/ch5_build_deploy.py](scripts/ch5_build_deploy.py) | `env` check (Construct install, SDK, bundled Node, `ch5-cli`, SSH/SFTP), `build` (`.ch5z` via Construct's bundled Node `v24.18.0`/`v20.4.0`), `inspect-ch5z`, `preview` (local PC-to-processor WebXPanel staging with device viewport switcher & dual-panel side-by-side mode), `export-pc` (end-user standalone portable PC app or WebXPanel shortcut), `backup-panel`, and guarded `deploy` (`sftp` + `PROJECTLOAD` or `ch5-cli`). |
| [scripts/ch5_multipanel_check.py](scripts/ch5_multipanel_check.py) | `audit-smw` detects shared navigation/popup signal leaks across panel prefixes, verifies `CCROSS`/`ECROSS`/`ECCONNECT` presence and ID uniqueness, and checks panel IP-ID collisions in `.smw`. |

## End-to-End Workflow

1. **Scaffold project & multi-device viewports**:
   - Inspect local Construct install, SDK `2.21.0`, and bundled Node with `python scripts/ch5_build_deploy.py env`.
   - Follow [references/construct-ide-and-project-structure.md](references/construct-ide-and-project-structure.md).
   - Run `python scripts/ch5_project_tool.py scaffold --name <ProjectName> --out <dir> --devices TSW-770,TSW-1070,CrestronOne [--contract <spec.json>]`.
2. **Generate Contract Extenders (`.cse2j` + native `.chd`) & Reserved Joins**:
   - Follow [references/contracts-and-simpl-integration.md](references/contracts-and-simpl-integration.md).
   - Run `python scripts/ch5_project_tool.py generate-contract --spec <spec.json> --out <dir>` to emit `config/contract.cse2j` (nested `states[type][smartObjectId][joinId] -> "Comp.Signal"`), native `Cmiol32.dll::CheckChdIntegrity`-compliant `output/contract/programming/SIMPL/<name>.chd` (`Order*`/`Child*`/`MaxChildren`, unique `SmplCName`, `ParentChdFolder=1`), and `output/contract/join-map.json`. Before syncing into SIMPL Windows, pair with `crestron-simpl-engineering` → `scripts/extender_tool.py` (`diff-chd`, `snapshot-chd`, `verify-sync`).
   - Use Crestron Reserved Joins (`Csig.*`) for panel functions and keep the mandatory `app/project/components/widgets/offline-overlay/` widget bound to `Csig.Control_Systems_Offline_fb` (`18495`) & `Csig.All_Control_Systems_Online_fb` (`18494`).
3. **Author lean CH5 UI, custom theme & validate SPA health**:
   - Follow [references/ch5-components-and-best-practices.md](references/ch5-components-and-best-practices.md) and [references/spa-optimization-and-theming.md](references/spa-optimization-and-theming.md) (bundle pruning `< 5 MB`, `preloadPage` discipline, `CrComLib` listener cleanup, CSS GPU rules, custom themes & runtime SIMPL theme switching).
   - Optionally generate a custom theme: `python scripts/ch5_project_tool.py create-theme --project <dir> --name <theme> --base dark --accent "#0ea5e9" --set-default`.
   - Run `python scripts/ch5_project_tool.py validate --project <dir>` and fix any schema, contract, asset size, `backdrop-filter`, or leak warning.
4. **Compile & inspect `.ch5z` archive**:
   - Run `python scripts/ch5_build_deploy.py build --project <dir> --install` (prepends Construct's bundled Node `v24.18.0` automatically).
   - Run `python scripts/ch5_build_deploy.py inspect-ch5z <dir>/dist/prod/shell-template.ch5z` to verify embedded `project-config.json`, `contract.cse2j`, `app.manifest.json`, and WebXPanel bundle.
5. **Build & audit isolated SIMPL Windows logic**:
   - Follow [references/multi-panel-isolation-and-crosspoints.md](references/multi-panel-isolation-and-crosspoints.md) (Tier 1 per-panel nav `Interlock`, Tier 2 `CCROSS`/`ECROSS`/`ECCONNECT` depth-1 routing, unique `ControlID`/`EquipmentID`, disconnect-before-connect sequencing).
   - Run `python scripts/ch5_multipanel_check.py audit-smw <program.smw> --panels TP1_,TP2_` and compile/validate via `crestron-simpl-engineering` (`smw_tool.py validate` + `compile_simpl.py smw`).
6. **Stage locally on PC against the processor (productive pre-deploy gate)**:
   - Run `python scripts/ch5_build_deploy.py preview --ch5z <dir>/dist/prod/<name>.ch5z --host <processor-ip> --ipids 0x11,0x12 --open`.
   - Accept the processor's self-signed WSS cert once (`https://<processor-ip>:49200`), verify single-panel viewports (`TSW-770`, `TSW-570`, `Crestron ONE`) and **Dual Panel Side-by-Side** live against the processor, confirm `IPT -P:<slot>` shows `ONLINE`, and verify multi-panel isolation in SIMPL Debugger.
7. **Backup, deploy & verify end-to-end on physical panel**:
   - Follow [references/deployment-backup-and-e2e-debugging.md](references/deployment-backup-and-e2e-debugging.md).
   - **Only after Step 6 passes**, back up panel first: `python scripts/ch5_build_deploy.py backup-panel --host <ip> --user admin --out <backup_dir>`.
   - Deploy the exact same verified `.ch5z` to panel (`-t touchscreen`), Crestron ONE (`-t mobile`), or HTML5 Web XPanel (`-t controlsystem`).
   - Run live SIMPL Debugger assertions via `crestron-simpl-engineering` (`mcp_simpl_lab.py` / `ib_simpl_read(debugger_watch)` / `ib_simpl_write(signal_write|debugger_set_signal)`) confirming Panel 1 navigation and room actions never affect Panel 2, then tear down with `DBGSIGNAL:<slot> RESET`, `TIME OFF`, `ALL OFF`.
   - Optional: export an end-user PC desktop app package (`standalone` portable folder/zip or `webxpanel` shortcut) with `python scripts/ch5_build_deploy.py export-pc --ch5z <dir>/dist/prod/<name>.ch5z --host <processor-ip> --ipid 0x11 --out <dir>/dist/pc --zip`.

## References

- [references/construct-ide-and-project-structure.md](references/construct-ide-and-project-structure.md) — Construct IDE install layout, SDK `2.21.0`, file extensions (`.csln`/`.cuip`/`.cuig`/`.cuiw`/`.cca`/`.ch5z`/`.cce`/`.chd`/`.cse2j`), `project-config.json`, `webpack`, and `package.json` scripts.
- [references/ch5-components-and-best-practices.md](references/ch5-components-and-best-practices.md) — all 58 CH5 `2.21.0` elements, `CrComLib`, join attributes, 70/80-series performance budgets, responsive multi-device viewports (`TSW-570/770/1070/880/1080/1580`, `Crestron ONE` iOS/Android), WebXPanel params.
- [references/contracts-and-simpl-integration.md](references/contracts-and-simpl-integration.md) — Contract Extender mode (default) + numeric/hybrid legacy support, verified nested `.cse2j` v1 schema, native `.chd` GUI Extenders, signal naming nomenclature, `Csig.*` Reserved Joins catalog, mandatory Offline Overlay widget, IP-ID hygiene, `hard-buttons.json`.
- [references/multi-panel-isolation-and-crosspoints.md](references/multi-panel-isolation-and-crosspoints.md) — Tier 1 nav isolation, Tier 2 `CCROSS`/`ECROSS`/`ECCONNECT` routing, sequencing, dynamic list isolation, behavior matrix, debugger proof.
- [references/spa-optimization-and-theming.md](references/spa-optimization-and-theming.md) — SPA performance tuning (`.ch5z` pruning, DOM/page lifecycle, `CrComLib` leak hygiene, GPU compositing, reconnect resilience) and Construct `2.21.0` theming (CSS tokens, `custom-themes/*.css`, Theme Editor, SIMPL runtime switching).
- [references/deployment-backup-and-e2e-debugging.md](references/deployment-backup-and-e2e-debugging.md) — mandatory `/display/` backup & rollback, `APPMODE`, `ch5-cli` & SFTP+`PROJECTLOAD` deploy, mobile/WebXPanel URLs, end-user `export-pc` desktop packages, and live SIMPL Debugger E2E checklist.
