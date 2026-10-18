# Desktop builds and controller support

Same engine (plain JS + three.js in Electron), same gameplay. This adds desktop executables for Windows / Linux / macOS
and full controller support. What changed is listed in `docs/CONTROLLER_AUDIT.md` (the starting point) and the
`feat/desktop-controller` commits.

## Building

```bash
npm install            # Electron + electron-builder (devDependencies)
npm run package:linux  # dist/desktop/INKWAVE-<ver>-linux-x86_64.AppImage + INKWAVE-<ver>-linux-x64.tar.gz
npm run package:win    # dist/desktop/INKWAVE-<ver>-win-x64-setup.exe (NSIS) + INKWAVE-<ver>-win-x64.zip
npm run package:mac    # dist/desktop/INKWAVE-darwin-{arm64,x64}/INKWAVE.app (electron-packager, unsigned)
npm run package:all    # all three, one after another (never in parallel: each build wants ~1-2 GB RAM)
npm run package        # the original macOS command (writes to dist/)
```

Every `package:*` runs `npm run check` + the music manifest first. Only the app files are packed (`index.html`,
`electron/`, `src/`, `styles/`, `assets/`, `vendor/`, `songs/`, `package.json`); the MIT `LICENSE` ships next to the
executable as `LICENSE.txt` and the in-game Credits keep the "MIT License" line. Work folders (`concepts/`, `skins/`,
`docs/`, `tools/` …) never ship.

| Platform | Host it can be built on | Notes |
|---|---|---|
| Linux x64 AppImage / tar.gz | Linux, macOS | AppImage runs on most distros; run with `--no-sandbox` if the distro blocks unprivileged user namespaces. |
| Windows x64 zip | any | Unzip and run `INKWAVE.exe`. |
| Windows x64 NSIS installer | Windows, or Linux/macOS **with Wine** (`wine` + 32-bit `wine32` on Linux) | Assisted installer: per-user, choose folder, desktop + Start-menu shortcuts, uninstaller. Without Wine, electron-builder cannot make the NSIS uninstaller (and cannot stamp the icon into the .exe) — build the zip only, or build on Windows. |
| macOS arm64 + x64 | macOS (recommended); packaging from Linux is possible but untested | Unsigned, not notarised: Gatekeeper says "cannot be opened" — right-click → Open once, or `xattr -dr com.apple.quarantine INKWAVE.app`. |

The icon is the existing `build/icon.svg`: `build/icon.icns` (macOS) as before, and `build/icon.png` rendered from it by
`node build/make-icon-png.mjs` for Windows / Linux.

## Desktop shell (`electron/main.cjs`)

- **Fullscreen** = borderless fullscreen on Windows / Linux (no exclusive mode), native fullscreen space on macOS.
  Toggle: Settings › Video › Fullscreen, **F11**, **Alt+Enter** (Win/Linux), ⌃⌘F / ⌘↩ (macOS).
  `--fullscreen` / `--windowed` on the command line override it for one launch.
- Window size, position, maximised and fullscreen state are remembered (`<userData>/window-state.json`).
- No menu bar on Windows / Linux (`INKWAVE_DEVTOOLS=1` brings back a Debug menu with reload + dev tools).
- The window takes focus when it appears (Chromium only feeds gamepad input to the focused window) and is not
  throttled while another window overlaps it. One instance per profile; a second launch focuses the first.
- **Quit Game** in the main menu (desktop only), so a controller can exit too.

## Controller mapping

Standard Gamepad API mapping. Detection reads `Gamepad.id` (vendor 045e → Xbox, 054c → PlayStation, otherwise generic)
from whichever pad last sent input, and the prompts switch live between keyboard and controller (and between pad
types). Settings › Controls › **Controller** can force Xbox / PlayStation / generic prompts.

### In a match (defaults; ★ = remappable)

| Action | Xbox | PlayStation | Keyboard / mouse |
|---|---|---|---|
| Move | Left stick | Left stick | WASD |
| Aim / camera | Right stick | Right stick | Mouse |
| ★ Shoot | RT | R2 | Left click |
| ★ Swim · dive (hold) | LT | L2 | Shift |
| ★ Jump | A | ✕ | Space |
| ★ Sub weapon (hold to aim, release to throw) | RB | R1 | Right click / E |
| ★ Special | Y or R-stick click | △ or R3 | F / Q |
| ★ Map (hold) | View | Create | Tab / M |
| ★ "Yeah!" cheer (emote) | D-pad ↑ | D-pad ↑ | C |
| Super Jump while the map is held | D-pad ← ↑ → teammates, ↓ base; point with RS + A | same | 1-4 (5-0 beacons), click |
| Pause | Menu (fixed) | Options (fixed) | Esc / P |
| Practice: change loadout | the Map button (tap) | — | L |

Triggers count from 30 % of their travel, every other button by its pressed state, exactly as before.

### Menus (fixed)

| | Xbox | PlayStation |
|---|---|---|
| Move focus | D-pad / left stick (repeats) | D-pad / left stick |
| Confirm | A | ✕ |
| Back / cancel | B | ○ |
| Previous / next tab | LB / RB | L1 / R1 |
| Screen extra (shuffle, clear, delete …) | X / Y | □ / △ |
| Resume from pause | Menu | Options |

Text entry (the NAME field) opens an on-screen keyboard with a controller: A types, X deletes, B cancels, DONE saves.
The room-code entry keeps its own pad input (up/down cycles a character). Any connected controller can drive the menus.

## Settings

| Where | Setting | Default |
|---|---|---|
| Settings › Controls | Controller sensitivity, invert vertical look, aim assist (controller, existing), aim assist for mouse | 1.00×, off, 100 %, off |
| Settings › Controls › Controller | Button prompts (Auto / Xbox / PlayStation / Generic) | Auto |
| | Look sensitivity · invert (same values as above) | |
| | Stick dead zone 4-30 % (look uses −1 %, move +2 %) | 12 % = the game's original 0.11 / 0.14 |
| | Vibration 0-100 % (0 = OFF) + Test vibration | 100 % |
| | Button remap (press A, then the new button; a button another action uses swaps over; Start/Esc cancels; times out after 6 s) and **Reset buttons** | defaults above |
| Settings › Gameplay | Vibration (same setting) | 100 % |

Bindings are stored in `localStorage['inkwave.padBindings']`; the other values in `inkwave.settings`. Settings ›
"Reset to defaults" resets settings but not the button map (it has its own reset).

**Rumble** uses `gamepad.vibrationActuator.playEffect('dual-rumble')` for hits taken, splats, shots, bombs, landing and
specials (the existing calls), only while the pad is the device in use.

**Hot-plug:** unplugging the controller being played with pauses a local round (online keeps running, as with Esc) and
shows "CONTROLLER DISCONNECTED"; plugging it back closes the prompt and Start resumes. Connect / disconnect toasts
otherwise.

## Tests

- `npm run check` — syntax gate.
- `npm run smoke` — boots a bot match in headless Chrome (needs `npm run serve`).
- `npm run pad-test` — simulated gamepads in headless Chrome (needs `npm run serve`): menu navigation by D-pad and
  stick, confirm/back, bumper tabs, the controller screen (remap + swap + cancel + reset, saved to localStorage), Xbox /
  PlayStation / generic glyphs switching live, a second pad driving the menus, the on-screen keyboard, in-match
  bindings, pause/resume, rumble on/off, and unplug → pause → reconnect. `SHOTS=shots/pad` saves screenshots.

## Known limits / later

- **Code signing:** none. Windows SmartScreen will warn ("unknown publisher") until the .exe/installer is signed with an
  OV/EV certificate (`CSC_LINK` / `CSC_KEY_PASSWORD` for electron-builder). macOS needs a Developer ID + notarisation.
- **Steam:** no Steamworks yet. Steam Input would present every pad as an Xbox pad to the game (the glyph detection then
  shows Xbox); for proper per-pad glyphs, achievements and the overlay, a Steamworks bridge (e.g. steamworks.js) is a
  later step. The Steam overlay with Electron needs extra work (in-process GPU / offscreen tricks).
- Browser Gamepad API limits: no gyro, no DualSense adaptive triggers / HD haptics / light bar, no touchpad; Switch Pro
  and other pads are "generic" (positional glyphs). Rumble depends on the OS driver (XInput on Windows works; DualSense
  over Bluetooth may not rumble).
- Only one local player: several pads can all drive the menus, but there is no split-screen.
- Remapping covers controller buttons only (keyboard keys are fixed), and Pause / menu buttons are fixed.
- No auto-update (`publish` is off).
