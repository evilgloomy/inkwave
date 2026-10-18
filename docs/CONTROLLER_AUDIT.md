# Controller audit (before `feat/desktop-controller`)

Snapshot of the gamepad handling on `main` @ `7c970e6`, read from the source. "Pad" = a browser Gamepad API device.
Button numbers are the W3C *standard* mapping (0 = A/Cross … 16 = Guide).

## What already works

| Area | File | State |
|---|---|---|
| Polling | `src/core/input.js` `pollPad()` | Once per frame. Picks the **first** connected `mapping === 'standard'` pad, else the first pad. Builds `padPressed` (edges) and flips `lastDevice` to `'pad'` on a press or a stick past 0.3. |
| Sticks | `input.js` `padStick()` | Radial inner dead zone, outer dead zone, optional exponent. Good quality. `padAxis()` (per-axis, fixed 0.14 dead zone) is used for menu stick and the map cursor. |
| Rumble | `input.js` `rumble()`; callers in `actor.js` (hit taken, splatted, landing, special start/end), `weapons.js` (every weapon's shot / charge / roll), `specials.js`, `kits/shaker.js` | `vibrationActuator.playEffect('dual-rumble')`, scaled by `settings.rumble` (0..1 slider, 0 = off), only while the pad is the last-used device, weaker pulses never pre-empt stronger ones. |
| Move / look | `src/game/player.js` | LS move (dz 0.14), RS look (dz 0.11) with a two-stage response curve, edge boost, ~16 ms low-pass, `padSensitivity`, `invertY`. |
| Aim assist | `player.js` `_assistTarget()` | Exists already (friction + tracking + bullet magnetism), strength `settings.aimAssist`, on for pad by default. Left as is. |
| Actions | `player.js` | A jump · LT swim/dive (value > 0.3) · RT fire (value > 0.3) · RB sub · Y **or** R3 special · View hold = map · D-pad ↑ = "Yeah!" cheer · in the map D-pad ←↑→ = super-jump to ally 1–3, ↓ = base. Vortex Strike targeting: either stick + RT. |
| Map cursor | `src/ui/diorama.js` | RS steers the cursor, A jumps to the snapped pin. |
| Shaker kit | `src/game/kits/shaker.js` | Stick waggles (axes 0/1 past ±0.6) shake faster — reads `pad.axes` directly. |
| Showcase | `src/game/showcase.js` | RS spins the pedestal character. |
| Menu nav | `src/main.js` `_padMenus()` → `src/ui/menus.js` `nav()` | D-pad + left stick (repeat 0.22 s) → spatial focus nav with an animated focus ring; A accept, B back, X/Y "alt", LB/RB tabs, Start resumes from pause; Start pauses a match, View opens the practice loadout. Every screen in `SCREENS` (title, main, mode, loadout, setup, locker, settings, how-to, credits, pause, practice pause, results, online hub incl. a pad-driven room-code entry, lobby incl. an emote wheel) plus modals and the What's New cards uses the same `_bind` focus graph, so they are pad-navigable. |
| Prompts | `src/ui/ui-icons.js` `padGlyph()`, `menus.js` `_hint()` | Menus carry both keyboard and pad hints and swap live (`.is-pad` on the root: pointer move → kbm, pad nav → pad). Pad glyphs are **Xbox-only** (A/B/X/Y coloured faces, LB/RB/LT/RT, View/Start). |
| Settings | `menus.js` `SETTINGS_TABS` | Controller sensitivity, invert Y, aim assist (pad + mouse), vibration slider, controls reference (kbm / pad). |
| Desktop | `electron/main.cjs` | Fullscreen toggle (F11 / ⌃⌘F / ⌘↩, setting in Video), window size + fullscreen remembered, App Nap blocker. macOS-only packaging (`npm run package`). |

## Gaps

1. **No controller-type detection.** PlayStation and generic pads get Xbox letters; nothing reads `gamepad.id`.
2. **No remapping.** Button indices are hard-coded in `player.js`, `main.js`, `diorama.js`; nothing persisted.
3. **No dead-zone setting.** Dead zones are constants (0.14 move / 0.11 look).
4. **No hot-plug handling.** No `gamepadconnected` / `gamepaddisconnected` listeners; pulling the pad mid-round keeps the
   match running with no prompt (the last stick values simply stop arriving).
5. **One pad only.** `pollPad()` takes the first pad; a second controller cannot drive the menus, and a pad that is not
   first in the list is ignored entirely.
6. **Text entry needs a keyboard.** The locker / online-hub **NAME** field focuses a real `<input>`; with a pad you can
   open it but not type. (The room-code entry already has pad cycling.)
7. **In-game prompts are keyboard-only.** HUD hints ("Press F", "Hold SHIFT", "press C to cheer", practice "L … ESC"),
   the TAB-map legend ("Press [1]–[4] … release [TAB]") and the Vortex Strike legend ("Move the mouse") never show pad
   glyphs. The map diorama footer does, but as plain text ("A or D-pad … release VIEW").
8. **Controls reference is static.** `_controlsList()` shows fixed Xbox glyphs; it would lie after a remap.
9. **Rumble has no on/off test feedback** (only the 0..1 slider; 0 = off). Works where Chromium supports
   `vibrationActuator` (XInput on Windows, most pads on Linux/macOS via the OS driver); DualSense haptics / WebHID are
   not used.
10. **Desktop shell is macOS-first.** `use-angle=metal` is forced on every OS, the app menu is a macOS app menu (on
    Windows/Linux it shows as a menu bar), no Alt+Enter, and there is no Windows / Linux packaging.
11. **Splatoon-flavoured strings** in the touched UI: emote label "BOOYAH!", "Swim · squid form", "squidkid" wording.

## Not gaps (deliberately unchanged)

- Gameplay numbers (`src/config.js` weapon / special / player tables), stick curves, aim-assist strengths and the
  action set. The new work only re-routes *which button* drives an existing action.
