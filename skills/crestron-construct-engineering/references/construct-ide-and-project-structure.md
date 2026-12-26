# Crestron Construct IDE & Project Structure

Reference grounded in **Crestron Construct** with **CH5 SDK `2.21.0`** (`releaseType: rc`, `minimumAppVersion: 2.2100.0001`).

## 1. Windows Installation & SDK Layout

| Asset | Typical Path |
|---|---|
| Electron app binary | `%LOCALAPPDATA%\Programs\Crestron Construct\Crestron Construct.exe` |
| Bundled app server DLLs | `%LOCALAPPDATA%\Programs\Crestron Construct\resources\bin\Crestron.IDE.*.dll` |
| Default device specs & resolutions | `%LOCALAPPDATA%\Programs\Crestron Construct\resources\bin\AppStorage\data\ui\resolution\resolutionData.json` |
| User AppStorage root | `%APPDATA%\crestron-construct\AppStorage\` |
| UiEditor server plugin | `%APPDATA%\crestron-construct\AppStorage\Plugins\Server\UiEditor\` (`Crestron.IDE.Projects.UiEditor.Server.dll`, `ccide.manifest.json`, `uieditor.appsettings.json`) |
| Bundled Node.js runtimes | `%APPDATA%\crestron-construct\AppStorage\data\ui\node\v24.18.0\node-v24.18.0-win-x64\` (SDK `2.21.0` requires `24.18.0` / npm `11.16.0`; legacy `v20.4.0` also present) |
| Staged CH5 SDK archive | `%APPDATA%\crestron-construct\AppStorage\data\ui\sdk\staging\2.21.0.zip` |
| Default Construct solutions dir | `%USERPROFILE%\Documents\Crestron\Construct\Solutions\` |

### Inside `2.21.0.zip` (835 entries)
- `2.21.0/data/schema.json` — canonical schema for all **58 CH5 elements**, common HTML attributes (`data-ch5-show`, `data-ch5-noshow-type`, etc.), and join attributes.
- `2.21.0/data/component-context.json` — property categories and friendly names used by Construct Inspector.
- `2.21.0/data/sass-schema.json` — themeable style selectors per CH5 element.
- `2.21.0/data/icon-library.json` — bundled Font Awesome (`7.2.0`) & Crestron icons.
- `2.21.0/scripts/cr-com-lib.js` — runtime bridge library (`CrComLib`).
- `2.21.0/templates/crestron-template.zip` — canonical Shell Template (`shell-template` `2.21.0`) used by Construct when compiling `.ch5z`.
- `2.21.0/templates/zrc-template.zip` — Zoom Rooms Control template.
- `2.21.0/themes/` — `light-theme.css`, `dark-theme.css`, `ch5-theme.css`, Material Icons & SVG icon sets.

## 2. File Extensions Reference

| Extension | Scope | Purpose |
|---|---|---|
| `.csln` | Construct Solution | Top-level solution container referencing one or more `.cuip` UI projects. |
| `.cuip` | Construct Project | Individual UI project metadata, target devices, pages, widgets, themes. |
| `.cuig` | Construct Page | Page definition inside a Construct project. |
| `.cuiw` | Construct Widget | Reusable widget component definition. |
| `.cuia` | Construct Asset | Tracked asset metadata under `/assets`. |
| `.cca` | Construct Archive | Single-file export/backup of an editable Construct project (pages, widgets, assets). |
| `.cce` | Contract Editor | Source specification for Contract Editor (components + attributes + states/events). |
| `.cse2j` | CH5 Runtime Contract | Compiled JSON contract mapping named signals to numeric/boolean/string join numbers (`config/contract.cse2j`). |
| `.chd` | SIMPL GUI Extender | Compiled contract definition imported into SIMPL Windows (*Manage GUI Extenders*). |
| `.g.cs` | SIMPL# Pro Contract | Generated C# contract classes (`Contract.g.cs`, `ComponentMediator.g.cs`, `UIEventArgs.g.cs`). |
| `.ch5z` | Deployable Archive | Production ZIP container (HTML, CSS, JS, assets, `project-config.json`, `contract.cse2j`, `app.manifest.json`) loaded onto touch screens or processors. |

## 3. Canonical Shell Template Anatomy (`crestron-template.zip`)

```text
<project>/
├── package.json                  # npm scripts + @crestron/ch5-* deps (2.21.0)
├── app.config.js                 # appName ('Shell'), distPath, globs for crLib/webXPanel/JS/CSS
├── webpack.common.js             # Copies assets, project-config.json, hard-buttons.json, config/*.cse2j
├── webpack.dev.js                # Local dev server (browser-sync http://localhost:3000)
├── webpack.prod.js               # Bundles libraries/component.*.js + cr-com-lib.*.js + app.manifest.json
├── config/
│   └── contract.cse2j            # CH5 Contract schema_version 1
├── .vscode/
│   ├── project-config-schema.json
│   └── emulator-schema.json
└── app/
    ├── index.html                # Root entry importing template-page.html
    ├── project-config.json       # Pages, widgets, themes, defaultView, WebXPanel toggle
    ├── hard-buttons.json         # Csig.Hard_Button_1..5.Press mappings per project/page/device
    ├── template/                 # Crestron shell chrome + libraries:
    │   ├── libraries/
    │   │   ├── construct-auto-scaling.js   # Breakpoint scaling (MQ_SLOP_PX = 1)
    │   │   ├── hard-buttons.js
    │   │   ├── navigation.js               # navigationModule.goToPage(name) + lazy HTML snippet loading
    │   │   ├── project-config.js
    │   │   ├── translate.js
    │   │   ├── utils.js
    │   │   └── webxpanel.js                # WebXPanel WSS :49200 bootstrap
    │   └── components/           # template-page, template-app-loader, template-logs, etc.
    └── project/                  # Custom project code:
        ├── assets/
        │   ├── data/translation/en.json
        │   └── scss/ (_main.scss, _variables.scss, _variables-custom.scss)
        └── components/
            ├── pages/<page-name>/ (<page>.html, <page>.js, <page>.scss)
            └── widgets/<widget-name>/
```

## 4. `app/project-config.json` Essentials

```json
{
  "projectName": "my-room-ui",
  "projectType": "shell-template",
  "version": "1.0.0",
  "faviconPath": "favicon.ico",
  "menuOrientation": "horizontal",
  "selectedTheme": "dark-theme",
  "defaultLanguage": "en",
  "useWebXPanel": true,
  "forceDeviceXPanel": false,
  "config": {
    "controlSystem": { "host": "", "port": 49200, "roomId": "", "ipId": "0x03" },
    "cleanProject": true
  },
  "customSignals": {
    "receiveStateTheme": "templateTheme",
    "sendEventTheme": "templateTheme",
    "receiveStateLanguage": "templateLanguage",
    "sendEventLanguage": "templateLanguage"
  },
  "content": {
    "$defaultView": "home",
    "triggerViewProperties": { "gestureable": false, "disableAnimation": true },
    "pages": [],
    "widgets": []
  }
}
```

## 5. Build Pipeline & `package.json` Scripts

Construct invokes Node (`v24.18.0` for SDK `2.21.0`) against `package.json`:

- `npm run val:pc` -> `npx ch5-shell-cli validate:project-config`
- `npm run gen:p` / `npm run gen:w` -> scaffold page / widget folder and update `project-config.json`
- `npm run start` -> validate + `webpack --config webpack.dev.js` (serves `http://localhost:3000`)
- `npm run build:prod` -> validate + `rimraf dist/prod` + `webpack --config webpack.prod.js` + `cleanjs:prod`
- `npm run build:archive` -> `build:prod` + `npx ch5-cli archive -P samplesource=Shell -d dist/prod/Shell -o dist/prod -c config/contract.cse2j` *(includes `-c config/contract.cse2j` in Contract Mode; omitted automatically in legacy `--join-mode numeric`)*
- `npm run build:deploy` -> `npx ch5-cli deploy -p -H <ip> -t touchscreen dist/prod/shell-template.ch5z`
- `npm run clean:project` -> run inside `dist/prod/Shell` by `webpack.prod.js` when `config.cleanProject !== false`

**Important Node version note:** System Node (`v26+` or older `v18`) can break older `webpack`/`sass-loader`/`ch5-shell-cli` expectations. Always prepend Construct's bundled Node directory (`%APPDATA%\crestron-construct\AppStorage\data\ui\node\v24.18.0\node-v24.18.0-win-x64`) to `PATH` when building headlessly (`scripts/ch5_build_deploy.py build` handles this automatically).

**Output archive name quirk:** `ch5-cli archive -P samplesource=Shell ...` writes `dist/prod/shell-template.ch5z` (derived from `package.json` `"name"` unless `-p <projectName>` is passed). Keep `build:archive` aligned with `package.json` `"name"` or pass `-p <projectName>` explicitly.

## 6. Construct IDE Usage & Handoff to SIMPL Windows

1. **Create or open a Solution (`.csln`) & Project (`.cuip`):** select target device resolutions (`TSW-770`, `TSW-1070`, `TSW-1080`, `Crestron ONE` iOS/Android). Use `L-1280-800` as the shared baseline for 7"/8"/10" wall panels.
2. **Design pages, widgets & themes:** keep pages lean (`<= 120` weighted CH5 units, `preloadPage: true` only on `$defaultView`, zero `backdrop-filter`). Bind branding via Theme Editor or `app/project/assets/scss/custom-themes/<name>.css` (see [spa-optimization-and-theming.md](spa-optimization-and-theming.md)).
3. **Assign joins using the Contract Generator (`C`) or Reserved Joins (`R`):**
   - Click the **`C`** smart icon on controls/pages for panel-agnostic contract paths (`Nav.Lighting_press`, `Lighting.Zone1_lvl_set`, `Room.Active_Name_txt_fb`) — follow `crestron-simpl-engineering` → `references/signal-naming-convention.md`.
   - Click the **`R`** smart icon for device/system Reserved Joins (`Csig.*`). On **Button, Slider, and TextInput**, set **`Link Send & Receive = False`** before assigning a Reserved Join to linked properties.
   - Keep a global **Offline Overlay** widget bound to `Csig.Control_Systems_Offline_fb` (`18495`) & `Csig.All_Control_Systems_Online_fb` (`18494`) plus WebXPanel CIP/WS events.
   - *(Legacy numeric-join projects remain supported when migrating existing `.smw` programs — see [contracts-and-simpl-integration.md](contracts-and-simpl-integration.md).)*
4. **Build Solution:** Construct compiles the `.ch5z` archive and updates all contract outputs simultaneously:
   - `output/contract/mapping/contract.cse2j` (archived into `.ch5z` as `config/contract.cse2j`)
   - `output/contract/programming/SIMPL/<ProjectName>.chd`
   - `output/contract/programming/SIMPLSharp/ContractSupport/*.g.cs`
5. **Hand off `.chd` to SIMPL Windows (`crestron-simpl-engineering`):**
   - Validate & diff: `extender_tool.py diff-chd --smw <prog.smw> --chd <ProjectName>.chd`
   - Snapshot existing wiring: `extender_tool.py snapshot-chd --smw <prog.smw> --out pre_sync.json`
   - Import/sync natively in SIMPL Windows (**`ALT + U`** *Manage GUI Extenders* / *Sync GUI Extenders*) via `Cmiol32.dll`, wiring each panel extender under its own `TP1_`/`TP2_`/`MOB1_` prefix + `CCROSS`/`ECROSS`/`ECCONNECT`.
   - Verify zero signal loss: `extender_tool.py verify-sync --smw <prog.smw> --snapshot pre_sync.json --chd <ProjectName>.chd`
   - Compile `.lpz` (`compile_simpl.py smw <prog.smw> --save`) and stage `.ch5z` + `.lpz` together via `ch5_build_deploy.py preview` before backing up and deploying to physical panels.
