# CH5 Components, `CrComLib` & 70/80-Series Performance Best Practices

## 1. All 58 CH5 Elements (SDK `2.21.0` `schema.json`)

- **Actions & Buttons**: `<ch5-button>`, `<ch5-advanced-button>`, `<ch5-advanced-button-label>`, `<ch5-advanced-button-mode>`, `<ch5-advanced-button-mode-state>`, `<ch5-toggle>`, `<ch5-tab-button>`, `<ch5-tab-button-label>`, `<ch5-tab-button-individual-button>`, `<ch5-dpad>`, `<ch5-dpad-button>`, `<ch5-keypad>`, `<ch5-keypad-button>`
- **Lists & Dynamic Containers**: `<ch5-button-list>`, `<ch5-button-list-mode>`, `<ch5-button-list-mode-state>`, `<ch5-button-list-label>`, `<ch5-button-list-individual-button>`, `<ch5-list>`, `<ch5-subpage-reference-list>`, `<ch5-select>`, `<ch5-select-option>`, `<ch5-template>`
- **Sliders, Gauges & Inputs**: `<ch5-slider>`, `<ch5-slider-button>`, `<ch5-slider-button-label>`, `<ch5-slider-title-label>`, `<ch5-spinner>`, `<ch5-segmented-gauge>`, `<ch5-signal-level-gauge>`, `<ch5-wifi-signal-level-gauge>`, `<ch5-textinput>`, `<ch5-form>`, `<ch5-color-chip>`, `<ch5-color-picker>`
- **Layout, Views & Overlays**: `<ch5-background>`, `<ch5-html-div>`, `<ch5-import-htmlsnippet>`, `<ch5-triggerview>`, `<ch5-triggerview-child>`, `<ch5-modal-dialog>`, `<ch5-overlay-panel>`
- **Text, Media, Images & Utilities**: `<ch5-text>`, `<ch5-datetime>`, `<ch5-image>`, `<ch5-image-mode>`, `<ch5-animation>`, `<ch5-qrcode>`, `<ch5-jointotext-boolean>`, `<ch5-jointotext-numeric>`, `<ch5-jointotext-string>`, `<ch5-media-player>`, `<ch5-video>`, `<ch5-video-switcher>`, `<ch5-video-switcher-screen>`, `<ch5-video-switcher-screen-label>`, `<ch5-video-switcher-source>`, `<ch5-video-switcher-source-label>`

## 2. Core Join & HTML Attributes

| Attribute | Direction | Usage |
|---|---|---|
| `sendeventonclick` | UI -> CS | Digital event on click/tap/press (`ch5-button`, `ch5-toggle`, `ch5-slider`, etc.). For custom press-and-hold ramping, attach `pointerdown`/`pointerup` handlers calling `CrComLib.publishEvent('b', signal, true/false)`. |
| `sendeventonchange` | UI -> CS | Analog/string value change (`ch5-slider`, `ch5-textinput`, `ch5-select`). |
| `receivestateselected` | CS -> UI | Active/feedback highlight on `<ch5-button>` / tabs / lists (use `receivestatevalue` on `<ch5-toggle>`). |
| `receivestateshow` | CS -> UI | Visibility controlled by boolean state. |
| `receivestateshowpulse` / `receivestatehidepulse` | CS -> UI | Rising-edge show/hide triggers for modals/popups. |
| `receivestateenable` | CS -> UI | Inverse of `disabled` (`true` = enabled). |
| `receivestatelabel` / `receivestatevalue` | CS -> UI | Dynamic text/analog feedback. |
| `data-ch5-show` | CS -> UI | Boolean visibility on standard HTML elements. |
| `data-ch5-noshow-type` | Local | `"visibility"` (keeps layout), `"display"` (`display:none`), or `"remove"` (detaches DOM — best for heavy hidden views). |
| `data-ch5-i18n` | Local | Translation key `-+namespace.key+-` resolved from `assets/data/translation/<lang>.json`. |

## 3. `CrComLib` JavaScript API & Reserved Joins

Always use **Contract Extender names** (`Comp.Signal`) for project controls and **`Csig.*` Reserved Joins** for panel hardware/connectivity (see [contracts-and-simpl-integration.md](contracts-and-simpl-integration.md) for the full `Csig.*` table and mandatory `offline-overlay` widget driven by `Csig.Control_Systems_Offline_fb` / `Csig.All_Control_Systems_Online_fb`). Always unsubscribe when tearing down dynamic views to avoid listener leaks on long-running panels:

```js
// Types: 'b' (boolean), 'n' (number/analog 0..65535), 's' (string), 'o' (object)
CrComLib.publishEvent('b', 'TP1.Lighting.SceneEvening_Press', true);
CrComLib.publishEvent('b', 'TP1.Lighting.SceneEvening_Press', false);
CrComLib.publishEvent('n', 'TP1.Audio.Volume_Set', 32768);
CrComLib.publishEvent('s', 'TP1.Search.Query', 'Jazz');

const subId = CrComLib.subscribeState('b', 'TP1.Lighting.SceneEvening_Fb', (val) => {
  el.classList.toggle('is-active', Boolean(val));
});
// On view destroy:
CrComLib.unsubscribeState('b', 'TP1.Lighting.SceneEvening_Fb', subId);
```

## 4. 70-Series / 80-Series Chromium Performance Best Practices

Touch panels (`TSW-570/770/1070`, `TSW-880/1080`) run embedded Chromium with constrained RAM/GPU:

- **Component weight budget** (keep pages **<= 120** weighted units where possible):
  - **Lightweight (cost 1–2)**: `ch5-button`, `ch5-toggle`, `ch5-slider`, `ch5-image`, `ch5-text`, `ch5-datetime`, `ch5-jointotext-*`.
  - **Moderate (cost 5–10)**: `ch5-advanced-button`, `ch5-tab-button`, `ch5-dpad`, `ch5-color-picker`, `ch5-modal-dialog`, `ch5-overlay-panel`, `ch5-media-player`.
  - **Heavyweight (cost 15–37)**: `ch5-keypad`, `ch5-list`, `ch5-select`, `ch5-subpage-reference-list`, `ch5-button-list`, `ch5-background`, `ch5-video-switcher`.
- **Never use `<ch5-background>` for solid colors or static wallpapers.** `<ch5-background>` reserves a heavy video punch-through layer. Use plain CSS `background` on `body`/page container unless streaming video requires punch-through.
- **Keep the DOM lean & lazy-load pages**: use `<ch5-import-htmlsnippet>` with `navigationModule.goToPage()` and avoid stacking dozens of hidden complex subpages inside one DOM tree. Use `data-ch5-noshow-type="remove"` for heavy optional overlays.
- **Prefer CSS GPU transitions** (`transform`, `opacity`) over JavaScript `setInterval`/`requestAnimationFrame` DOM mutation loops. Set `"disableAnimation": true` in `triggerViewProperties` for snappiest 70-series page swaps.
- **Throttle high-frequency analog feedback**: avoid sending continuous rapid slider drags without debounce/release handling if the processor or RS-485/Lutron bus saturates.
- **Optimize assets**: compress PNG/JPG, prefer SVG icons or bundled icon fonts (`MaterialIcons`, `Crestron` fonts), and avoid multi-megabyte full-bleed backgrounds.

## 5. Responsive Multi-Device Viewports (Construct `resolutionData.json`)

| Device | Orientation | Width × Height | Notes |
|---|---|---|---|
| `TSW-570` | Landscape | `640px × 360px` | Compact 5" 70-series wall panel |
| `TSW-770`, `TSW-1070`, `TSW-880`, `TSW-1080`, `TST-1080` | Landscape | `1280px × 800px` | Standard 7"/8"/10" baseline (`resolutionId: L-1280-800`) |
| `TSW-880`, `TSW-1080`, `TST-1080` | Portrait | `800px × 1280px` | Vertical mount |
| `TSW-1580` | Landscape / Portrait | `1920px × 1080px` / `1080px × 1920px` | Full HD 15" 80-series |
| `Crestron ONE` iPad Pro 12.9" | L / P | `1366×980` / `1024×1322` | Tablet |
| `Crestron ONE` iPad Pro 11" | L / P | `1194×790` / `834×1150` | Tablet |
| `Crestron ONE` iPad / iPad Air | L / P | `1180×776` / `820×1136` | Tablet |
| `Crestron ONE` iPhone 13–15 Pro Max | L / P | `814×409` / `430×839` | Phone (safe-area inset deducted) |
| `Crestron ONE` iPhone 13–15 / Pro | L / P | `726×369` / `390×751` | Phone |
| `Crestron ONE` iPhone SE 2022 | L / P | `667×375` / `375×647` | Small phone |

**Auto-scaling quirk (`construct-auto-scaling.js`)**: Construct writes breakpoint media queries `1px` wider than the device viewport (`MQ_SLOP_PX = 1`, e.g. `1280×800` -> `max-width: 1281px`). Design fluid CSS Grid/Flexbox layouts with `clamp()` typography and safe-area padding (`env(safe-area-inset-*)`) for iOS/Android notches.

### Crestron ONE (iOS/Android) & HTML5 Web XPanel
- **Crestron ONE** requires the **`SW-MOBILITY`** license on paired 70/80-series panels for peer-to-peer room control, or hosting the `.ch5z` on the 4-Series control system (`-t mobile`) for Wi-Fi/processor connection.
- **HTML5 Web XPanel** connects over **WSS port `49200`** (requires `"useWebXPanel": true` in `project-config.json`). Override connection parameters via URL query string when needed:
  `https://<processor-ip>/<project>/index.html?host=<processor-ip>&ipId=0x03&roomId=`
- Always enforce minimum `48×48px` touch targets on phones and wall panels.
