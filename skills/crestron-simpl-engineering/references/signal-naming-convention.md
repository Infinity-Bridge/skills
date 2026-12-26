# Signal Naming Convention (SIMPL Windows & CH5 Contracts)

Canonical nomenclature shared across SIMPL Windows (`.smw`), Crestron Construct / CH5 (`.cse2j` / `.chd`), and legacy numeric-join projects so every signal reveals its **scope, subsystem, data type, and logic role** at a glance.

## 1. Canonical Pattern

```text
<ScopePrefix>_<Subsystem>_<Target>[_<TypeClarifier>]_<RoleOrSymbolSuffix>
```

- **Contract Extenders (`.cse2j` / `.chd`) are panel-agnostic:** `<Component>.<Target>[_<TypeClarifier>]_<RoleSuffix>` (never embed `TP1_`, `MOB1_`, `WP1_`, or `XP1_` inside a contract!). Add the panel prefix on the SIMPL Windows side when wiring each panel's extender folder or numeric-join symbol.
- **Role / symbol suffixes are always lowercase** (`_press`, `_fb`, `_os`, `_lvl_set`, `_txt_fb`).

## 2. Scope Prefixes

| Prefix | Meaning | Example |
|---|---|---|
| `TP<n>_` | Physical touch screen instance (`TSW-770`, `TSW-1080`, etc.) | `TP1_Nav_Lighting_press` |
| `MOB<n>_` | Mobile app instance (`Crestron ONE` iOS/Android) | `MOB1_Room_Select_1_press` |
| `WP<n>_` / `XP<n>_` | Web XPanel / XPanel desktop instance | `WP1_Nav_Audio_fb` |
| `KP<n>_` | Physical keypad | `KP1_Btn1_press` |
| `Rm<n>_` / `Z<n>_` | Room or zone logic/hardware state | `Rm1_Lighting_Scene_On_fb` |
| `Src<n>_` / `Dev_<Name>_` | Shared source or controlled device | `Src1_AppleTV_Play_press` |
| `Sys_` | System-wide / boot / global house state | `Sys_Boot_os`, `Sys_All_Off_trig` |
| `XP_C<id>_` / `XP_E<id>_` | Crosspoint control/equipment routing signals | `XP_C101_Connect_dly`, `XP_E1001_Vol_lvl_fb` |
| `Csig.` | Crestron Reserved Joins (panel/WebXPanel only) | `Csig.Control_Systems_Offline_fb` |
| `//` | Commented / intentionally unused cue | `//__serial_reserved__` |

## 3. Direction / UI Suffixes (Lowercase)

| Suffix | Direction / Meaning | Valid In |
|---|---|---|
| `_press` | Momentary button press (UI → CS) | Contract events & SIMPL |
| `_rel` | Button release edge (UI → CS) | Contract events & SIMPL |
| `_hold` | Press-and-hold output (UI → CS / Press & Hold module) | Contract events & SIMPL |
| `_set` | Analog/value write command (UI → CS) | Contract events & SIMPL |
| `_cmd` | Discrete device/logic command | Contract events & SIMPL |
| `_tx` | Outgoing serial/network/COM transmit string | Contract events & SIMPL |
| `_rx` | Incoming serial/network/COM receive string | SIMPL |
| `_fb` | True state feedback (CS → UI / hardware) | Contract states & SIMPL |
| `_vis` / `_show` | Page, subpage, or popup visibility feedback | Contract states & SIMPL |
| `_en` / `_dis` | Enable / disable state or gate | Contract events/states & SIMPL |

## 4. Data-Type Clarifiers (Placed Before `_fb` / `_set`)

| Clarifier | Signal Type | Example |
|---|---|---|
| `_lvl` | Analog level (`0–65535`, e.g., dimmer/volume) | `Lighting.Zone1_lvl_set`, `Lighting.Zone1_lvl_fb` |
| `_idx` / `_mode` | Analog enum, room index, or mode value | `TP1_Room_Active_idx_fb`, `Rm1_HVAC_mode_set` |
| `_txt` / `_str` | Serial display string (`$` optional in legacy SIMPL/SIMPL+) | `Room.Active_Name_txt_fb`, `Audio.Source_Name_txt_fb` |

## 5. SIMPL Logic-Symbol Suffixes

| Suffix | SIMPL Symbol / Role | Example |
|---|---|---|
| `_os` | One Shot / Multiple One Shot (`OS`, `MOS`) | `TP1_Room_Switch_os`, `Sys_Boot_os` |
| `_trig` | Trigger / rising-edge event pulse | `Rm1_All_Off_trig` |
| `_il` | Interlock (`IL`) latched output | `TP1_Nav_Lighting_il` |
| `_tog` | Toggle (`TOGGLE`) button/state | `Lighting.Zone1_tog_press`, `Lighting.Zone1_tog_fb` |
| `_sr` | Set/Reset Latch (`SR`) | `TP1_Popup_Audio_sr` |
| `_buf` | Buffer (`BUF` / `ABUF` / `SBUF`) gated signal | `TP1_Audio_Vol_Up_buf` |
| `_dly` | Delay / Logic Wave Delay (`DELAY`, `WDELAY`) | `XP_C101_Connect_dly` |
| `_step` / `_step_busy` | Stepper (`STEP`) output / busy flag | `Sys_Boot_step_busy` |
| `_eq` | Analog Equate (`EQU`) match output | `TP1_Room_1_eq` |
| `_init` | Analog Initialize (`INIT`) trigger/output | `TP1_Room_1_init` |
| `_not` | NOT inverter output | `Sys_Online_not` |
| `_and` / `_or` | AND / OR gate output | `Rm1_Any_Light_On_or` |
| `_osc` | Oscillator (`OSC`) pulsed output | `Rm1_Alarm_Flash_osc` |
| `_db` | Debounce (`DEBOUNCE`) filtered signal | `Rm1_Occupancy_db` |
| `_ramp` | Analog Ramp (`RAMP`) output | `Rm1_Light_Zone1_ramp` |
| `_busy` | Active sequence / operation in progress | `Rm1_Proj_Power_busy` |
| `_err` | Error / fault / timeout state | `Dev_DSP1_Comm_err` |

## 6. End-to-End Signal Chain Example

```text
TP1_Room_Select_1_press    (from TP1 .chd extender or numeric join 10)
  -> TP1_Room_Switch_os    (One Shot disconnecting previous Crosspoint)
  -> XP_C101_DiscFromC_os  (disconnect ControlID 101d only)
  -> XP_C101_Connect_dly   (0.05s–0.1s delay before reconnect)
  -> TP1_Room_Select_1_il  (per-panel Interlock latch)
  -> TP1_Room_Select_1_fb  (back to TP1 .chd extender or numeric join 10)
```

Notice `TP2_*` mirrors the exact same chain independently — zero shared navigation or popup signals.
