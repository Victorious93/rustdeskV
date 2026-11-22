# Victorious remote control with rustdeskV (owner guide + audit)

Work by Victorious. Status words are literal: **Implemented**, **Built**, **Host-tested**, **Emulator-tested**, **Physically verified**.
**Nothing in this document has been built or run.** This checkout has no Flutter/vcpkg/NDK build, an **empty `libs/hbb_common` submodule**, and no phone. Everything below marked "verified in source" was read from this checkout; everything marked [Likely] comes from general RustDesk knowledge and was not checked here.

## What the code already provides (verified in source)
| Scenario | Support in this tree | Where |
|---|---|---|
| Phone -> PC | The Flutter mobile app is a viewer/controller for desktop peers. | `flutter/lib/mobile/pages/remote_page.dart` |
| Phone -> phone | An Android peer is a first-class remote: touch mode, pointer pan events sent as `PointerDeviceEvent`, injected by the host's Accessibility service. | `remote_page.dart` (touch mode), `src/server/connection.rs` (Android arms), `InputService.kt` |
| Across two networks, direct or relay | Not in this tree's readable source: rendezvous/relay and NAT punching live in `hbb_common` (empty submodule). [Likely] RustDesk tries a direct/punched path through the ID server and falls back to the relay server. Not tested. | `src/rendezvous_mediator.rs` |

## Consent and grants on a phone that is being viewed (verified in source)
Seeing the screen and driving it are **separate** grants:
1. **Screen capture** = Android's own `MediaProjection` consent when the service starts (`MainService.kt` `requestMediaProjection`), plus a per-connection **Accept / Dismiss** dialog (`ServerModel.showLoginDialog`, honouring `approve-mode`).
2. **Input** = the **Input Control** switch, which means the Accessibility service (`InputService`) is running and `enable-keyboard` is `Y`. The app sets `enable-keyboard=N` at startup on mobile (`server_model.dart:194`), so a phone starts **view-only** until the owner turns Input Control on.
3. **Revoke from the phone owner:** Disconnect (one viewer), Stop (ends capture), turn Input Control off (`stop_input` stops the Accessibility service), or revoke the system consent.
4. **Viewer side:** close the session; the view-only toggle (`kOptionToggleViewOnly`, enforced client-side in `ui_session_interface.rs`) stops it sending input.

## Two gaps found, and what was changed (Implemented, **not built**, not tested)
**G1: per-connection keyboard permission was not enforced on an Android host.** In `src/server/connection.rs` the desktop arms for `MouseEvent`/`PointerDeviceEvent` check `peer_keyboard_enabled()`; the Android/iOS arms called `call_main_service_pointer_input` / `call_main_service_key_event` without it, and `MainService.rustPointerInput` / `rustKeyEventInput` forward straight to `InputService`. Even the screen-wake ran before any check. So the only barrier was whether the Accessibility service happened to be running, for every connected viewer alike. **Change:** an early `if !self.peer_keyboard_enabled() { return true; }` in those three arms (18 added lines, no other edits). Effect: a connection made while Input Control was off stays view-only even if the owner turns Input Control on later, which matches the app's own warning that existing clients are not changed; that viewer reconnects to get control.
**G2: no per-viewer control switch on the phone.** `cmSwitchPermission` was only used by the desktop connection manager. **Change:** `ServerModel.setClientKeyboard` and an "Enable keyboard/mouse" switch on each authorised viewer's card in `flutter/lib/mobile/pages/server_page.dart`, disabled while Input Control is off. The Rust side already allows this on Android (`ui_cm_interface.rs`, `is_keyboard_permission`).
**Verification actually done:** `rustfmt --check` parses `connection.rs` (0 errors; its 4 formatting diffs were there before the change). The Dart was **not** analysed or compiled. To verify: build the Android APK, connect a viewer, turn the new switch off, and confirm taps/keys do nothing while the picture continues; then on. A malicious-peer test needs a patched viewer that ignores the permission message.

## Keeping ADB and admin interfaces off the public internet
* Never forward 5555 (adb) or 5037 (adb server) from a router, and never bind them to `0.0.0.0` or a public address. Use USB, or adb over a VPN address.
* Do not use RustDesk's **direct IP access** (`direct-server`, `direct-access-port`) on a public address; on the PC side `whitelist`/`id-whitelist` restrict who may connect. [Likely default direct port 21118, not verified here.]
* If you self-host the ID/relay server, only the ID and relay ports need to be reachable; keep its API/admin console (`allow-https-21114` is the option name) behind the VPN.
* Check a Linux machine with `victor-exposure` (VictorLinux): it lists adb, VictorInput admin, security backend, RustDesk direct and server-console listeners bound to a wildcard or public address. It cannot see your router, so confirm port-forwards separately.

## Owner steps (to be confirmed on real devices)
1. **Phone -> PC:** on the PC, set approve-mode so every connection needs a click. On the phone connect by ID. Control from the phone works only if the PC allows keyboard/mouse.
2. **Phone -> phone:** on the phone being viewed: open the app, **Start service** (system capture consent), leave Input Control **off** for view-only, switch it on only when you want control, then per viewer use **Enable keyboard/mouse**. On the viewing phone connect by ID and **Accept** on the first.
3. **Two networks:** prefer a self-hosted ID/relay server with its key, or a VPN, over a public direct port. Expect relay when direct punching fails; relayed sessions are slower.
4. **Revoke:** Disconnect on the viewed phone, or Stop service, or Input Control off; from the viewer, close the session.
