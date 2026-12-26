# SPA Performance Optimization & Crestron Construct Theming

## 1. SPA Performance Optimization (70/80-Series Chromium & Crestron ONE)

Embedded Chromium on `TSW-570/770/1070`, `TSW-880/1080`, and mobile WebViews has limited RAM, CPU, and GPU tile memory. Apply these rules on every CH5 / Construct SPA:

### A. Bundle & `.ch5z` Size Reduction
- Stock `crestron-template.zip` compiles to **~22 MB `.ch5z`** because it bundles full Roboto weights, Font Awesome, and Material Icon font families.
- Prune unused icon packs, font weights, and themes to keep production `.ch5z` archives **`< 5 MB`** for faster `PROJECTLOAD` and lower RAM pressure.
- Keep `"cleanProject": true` inside `app/project-config.json` `config` so `ch5-shell-cli clean:project` strips unused template artifacts inside `dist/prod/Shell`.
- Compress raster assets (WebP / optimized PNG / SVG); avoid assets `> 512 KiB` and never inline large images as `data:` base64 blobs inside HTML/CSS/JS.

### B. DOM Depth & Page Lifecycle
- Set `"preloadPage": true` **only** on `$defaultView`; leave secondary pages `preloadPage: false` so startup time stays fast.
- Balance `"cachePage"` on large projects (`10+` pages): caching keeps instant swaps but holds DOM + media in RAM; disable `cachePage` on rarely used heavy pages (`settings`, diagnostics, camera grids).
- Use `data-ch5-noshow-type="remove"` on heavy modals/overlays instead of `visibility: hidden` so hidden trees do not bloat layout/paint.
- Keep active DOM **`< 500–800` nodes** and per-page CH5 component weight **`<= 120`** (see [ch5-components-and-best-practices.md](ch5-components-and-best-practices.md)).
- Paginate or limit long `<ch5-list>` / `<ch5-subpage-reference-list>` containers instead of rendering `100+` simultaneous rows.
- Never use `<ch5-background>` for solid colors or static images — reserve it strictly for video punch-through layers.

### C. `CrComLib` & Join Traffic Hygiene
- **Zero listener leaks**: pair every `CrComLib.subscribeState(...)` with `CrComLib.unsubscribeState(...)` when a dynamic view or widget tears down. Panels run 24/7 for months.
- Deduplicate identical signal subscriptions inside a shared module instead of attaching 10 listeners to the same feedback join.
- Throttle or debounce continuous slider writes (`ch5-slider` drag) so CIP / RS-485 / Lutron / DSP buses are not flooded.
- Batch repeated DOM mutations inside `requestAnimationFrame()` to avoid synchronous layout thrashing.

### D. CSS & GPU Compositing
- Animate **only** `transform` and `opacity` (never `top`/`left`/`width`/`height`).
- Set `"disableAnimation": true` inside `content.triggerViewProperties` for the snappiest transitions on 70-series panels.
- Use `contain: layout paint style` or `content-visibility: auto` on isolated panels and offscreen sections.
- Avoid `backdrop-filter: blur()` and large `box-shadow` spreads — software blur is a common source of jank on 70-series GPUs.
- Apply `will-change: transform` sparingly (only during active animation) to avoid GPU tile OOM.

### E. Reconnect Resilience
- Listen to `CONNECT_CIP`, `DISCONNECT_CIP`, `ERROR_WS`, and `AUTHENTICATION_FAILED` in `webxpanel.js`; pause polling/background timers while offline so reconnects recover cleanly without piling up stale events.

---

## 2. Crestron Construct & CH5 Theming (`2.21.0`)

Construct bundles `light-theme.css`, `dark-theme.css`, and `ch5-theme.css` (selected via `app/project-config.json` `selectedTheme`).

### Core CSS Custom Property Tokens (`2.21.0`)
Defined under `.<theme-name>, [data-theme=<theme-name>]`:

| Token Group | Keys |
|---|---|
| Global surface & text | `--theme-colors--theme-body-font-color`, `--theme-colors--theme-header-font-color`, `--theme-colors--theme-background-color`, `--theme-colors--theme-border-color` |
| Typography & misc | `--theme-fonts--font-size`, `--theme-fonts--font-style`, `--theme-fonts--font-weight`, `--theme-others--disabled-opacity`, `--theme-others--scrollbar-{width|border-radius|track-color|thumb-color}` |
| Semantic button states | `--theme-colors--{default|primary|secondary|info|success|warning|danger|text}-{background|border|font}-color` plus `-{pressed|selected}-{background|border|font}-color` |

### Three Supported Customization Layers
1. **Project SCSS Overrides** (`app/project/assets/scss/`):
   - `_variables.scss` — override Bootstrap/template variables before `main.scss` compiles.
   - `_variables-custom.scss` — declare new project design tokens.
   - `_main.scss` — project-wide CSS rules, layout, and component styling.
2. **Custom Theme Files** (`app/project/assets/scss/custom-themes/<name>.css`):
   - `webpack.common.js` automatically detects and bundles every `*.css` inside `app/project/assets/scss/custom-themes/` into the `customThemes` entry (and skips duplicating it in `projectAssetsCss`).
   - Scope selectors as `.<name>, [data-theme=<name>] { ... }` and register the theme in `app/project-config.json` `themes[]`.
   - Generate cleanly via CLI:
     ```powershell
     python scripts/ch5_project_tool.py create-theme `
       --project .\MyUI `
       --name midnight-pro `
       --base dark `
       --bg "#0b1120" `
       --surface "#111827" `
       --accent "#0ea5e9" `
       --text "#f8fafc" `
       --border "#334155" `
       --set-default
     ```
3. **Official Crestron Theme Editor**:
   - Construct integrates `https://sdkcon78221.crestron.com/downloads/ShowcaseApp/index.html?showThemeEditor=true` (`uieditor.appsettings.json`) to visually tune CH5 theme tokens and export a drop-in CSS theme file.

### Runtime Theme Switching (UI + SIMPL Windows)
- `app/project-config.json` wires runtime switching via:
  ```json
  "customSignals": {
    "receiveStateTheme": "templateTheme",
    "sendEventTheme": "templateTheme"
  }
  ```
- **From UI (`template-set-theme`)**: publishing `CrComLib.publishEvent('s', 'templateTheme', 'midnight-pro')` switches the active theme immediately.
- **From SIMPL Windows**: send the exact theme name string (e.g. `"dark-theme"` at dusk, `"light-theme"` at sunrise from an Astronomical Clock) on the serial join mapped to `templateTheme`.
- **Per-theme brand logos & fonts**: configure `themes[].brandLogo.url` (or dynamic `receiveStateUrl`) so light/dark logos swap automatically with the theme. Load custom webfonts locally under `app/project/assets/fonts/` (never rely on external CDNs on air-gapped AV VLANs).
