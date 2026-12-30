# RustDeskV roadmap

## Victorious Continuity

Planned under the [shared fleet roadmap](https://github.com/Victorious93/fleet-manifest/blob/main/ROADMAP.md#victorious-continuity). Phase numbers follow the fleet plan.

- [ ] **Phase 4.** Reuse the RustDeskV display and input services for VictorLinux. Start with view-only mirroring. Test true Android extended display support separately on Wayland and X11 and report unsupported modes clearly.
- [ ] Require a distinct grant for mouse and keyboard control. Show a persistent local disconnect action. Keep file transfer and clipboard grants independent.
- [ ] Verify view-only rejects input, disconnect releases held keys and buttons, and a revoked controller cannot regain access on reconnect. Confirm the second display can show a different window before marking extension supported.
