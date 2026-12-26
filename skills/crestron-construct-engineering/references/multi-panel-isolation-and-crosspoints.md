# Multi-Panel Isolation & SIMPL Windows Crosspoints

When two or more touch screens (`TSW-770`, `TSW-1070`, `TSW-880`, `Crestron ONE` iOS/Android, Web XPanel) coexist in one project, **User A navigating pages, opening popups, or selecting a room must NEVER move or disturb User B's screen**.

## 1. Two-Tier Isolation Architecture

### Tier 1 — Navigation, Subpage & Popup Isolation (Mandatory for ALL multi-panel jobs)
- Give every UI instance a **unique IP-ID** and a **unique signal prefix**: `TP1_`, `TP2_`, `MOB1_`, `WP1_`.
- Give each UI instance its **own** `Interlock` (`il`) for active page selection, its **own** `Toggle` / `SR Latch` for modals/popups/drawers, and its **own** page feedback signals (`TP1_Nav_Home_fb`, `TP2_Nav_Home_fb`).
- **Golden rule:** NEVER connect a navigation button, subpage visibility, popup trigger, or room-selector feedback from two panels to the same signal name.

### Tier 2 — Equipment & Room Control Isolation via Crosspoints (`CCROSS` / `ECROSS` / `ECCONNECT`)
Use Crosspoints when multiple panels can dynamically control multiple rooms, zones, or shared sources:

```text
Panel 1 (TP1_, IP-ID 11) ─► Local Nav Interlock (TP1_Nav_*)
                         └─► CCROSS #101 (TP1_XP_*) ◄──┐
                                                       ├─ ECCONNECT (TP1_Conn)
Panel 2 (TP2_, IP-ID 12) ─► Local Nav Interlock (TP2_Nav_*)
                         └─► CCROSS #102 (TP2_XP_*) ◄──┼─ ECCONNECT (TP2_Conn)
                                                       │
Room 1 Logic/HW          ◄─► ECROSS #1001 (Rm1_*) ─────┤
Room 2 Logic/HW          ◄─► ECROSS #1002 (Rm2_*) ─────┘
```

#### Key Rules
1. **Unique IDs**:
   - `Control Crosspoint Routing` (`ccross`): one per panel — `ControlID = 101d, 102d, 103d, ...`
   - `Equipment Crosspoint Routing` (`ecross`): one per room/zone/source — `EquipmentID = 1001d, 1002d, 1003d, ...`
   - Never reuse a `ControlID` or `EquipmentID`.
2. **Disconnect-Before-Connect Sequencing**:
   - When `TP1` switches from Room 1 (`1001d`) to Room 2 (`1002d`), trigger `ECCONNECT` in strict sequence:
     1. Set `ControlID = 101d`
     2. Pulse `DiscFromC` (disconnect previous route from `TP1`'s `CCROSS` only — **never** `DiscFromE` or `DiscAll`, which would kick `TP2` off!)
     3. Wait `0.05s–0.1s` (e.g. `Stepper` or `Logic Wave Delay`)
     4. Set `EquipmentID = 1002d`
     5. Pulse `Connect`
   - **Never** pulse `Connect` while the previous equipment is still attached to the same `ControlID`.
3. **Depth = 1 Rule**:
   - Keep Crosspoint routing depth at **1** (`Panel -> CCROSS <-> ECROSS -> Equipment`). Never chain `CCROSS -> ECROSS -> CCROSS -> ECROSS`.
4. **Startup Initialization**:
   - Drive an initialization `Stepper` (triggered by `1` / `Sys_Boot_os`) that connects every panel to a valid default room (`TP1 -> Room 1`, `TP2 -> Room 2`) so no panel boots unrouted.
5. **Dynamic Lists & Serial Strings**:
   - Render list scrolling, pagination, and local filter state **inside each panel's own folder**. Route only the **selected item index** and active equipment feedback through `CCROSS`/`ECROSS`.
6. **Hardware/Feedback Sync Semantics (Expected Behavior Matrix)**:

| Scenario | Navigation / Popups | Room 1 Lights / Volume | Room 2 Lights / Volume |
|---|---|---|---|
| `TP1` on Room 1, `TP2` on Room 2 | **100% isolated** | Only `TP1` controls & sees Room 1 | Only `TP2` controls & sees Room 2 |
| `TP1` switches to Room 2 (while `TP2` is on Room 2) | **100% isolated** (pages/popups stay independent) | Unchanged | Both `TP1` & `TP2` see **live true state** of Room 2 |
| `TP1` opens Lighting popup | Only `TP1` opens popup (`TP2` unaffected) | Unchanged | Unchanged |

## 2. Common Anti-Patterns to Avoid

- **Shared `Page_Lights_fb` signal** wired to both `TSW-770 #1` and `TSW-770 #2`.
- **Single global `Current_Room_Analog`** read by both panels' `Analog Equate` + `ECCONNECT`.
- **Using `DiscFromE` or `DiscAll`** on room switch — drops other users currently viewing that room.
- **Routing `Nav_*` or `Popup_*` joins through `ECROSS`** — leaks UI navigation between users in the same room.
- **No `Buffer` / `Crosspoint` separation on shared source controls** (Apple TV Play/Pause accidentally pulsing a source currently unused by that panel).

## 3. Automated Audit + Debugger Verification

1. **Static `.smw` audit**:
   ```powershell
   python scripts/ch5_multipanel_check.py audit-smw path\to\Program.smw --panels TP1_,TP2_
   ```
   Verifies zero shared nav/popup signals across panel prefixes, checks `CCROSS`/`ECROSS`/`ECCONNECT` ID uniqueness, and flags panel IP-ID collisions.
2. **Live SIMPL Debugger proof**:
   - Assert `TP1_Nav_Lights_press = 1 -> 0` → expect `TP1_Nav_Lights_fb = 1`, `TP2_Nav_Lights_fb = 0`.
   - Assert `TP2_Nav_Audio_press = 1 -> 0` → expect `TP2_Nav_Audio_fb = 1`, `TP1_Nav_Lights_fb = 1` (still!).
   - With `TP1 -> Room 1 (1001)` and `TP2 -> Room 2 (1002)`, pulse `TP1_Light_tog_press` → expect `Rm1_Light_fb` flips, `Rm2_Light_fb` unchanged, `TP1_Light_fb` matches `Rm1_Light_fb`, `TP2_Light_fb` matches `Rm2_Light_fb`.
   - Switch `TP1 -> Room 2 (1002)` via sequenced `ECCONNECT` → expect `TP1_Light_fb` immediately reflects `Rm2_Light_fb` without altering `TP2`'s active page.
