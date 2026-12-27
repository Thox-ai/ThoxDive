# ThoxDive on Mac

This internal preview adds a native launch window to the existing Rust engine. Opening the window starts no session. **Open Terminal** hands one fixed script to Apple Terminal. The launcher then quits. Terminal owns the session and reports any startup errors. Cancel or close the window to leave without starting.

## Build and inspect

On a Mac with Xcode, build the engine for the current architecture. The packager accepts an existing ThoxDive 0.4.2 executable and requires an unused destination. Supply an alternate path as its second argument for another build.

```bash
cargo build --locked --bin thoxdive
bash macos/test-command.sh
bash macos/build-preview.sh target/debug/thoxdive
app="$PWD/dist/ThoxDive.app"
launcher="$app/Contents/MacOS/ThoxDive"
codesign --verify --deep --strict --verbose=2 "$app"
"$launcher" --self-check
captures="$(mktemp -d)"
"$launcher" --snapshot "$captures/light.png" light
"$launcher" --snapshot "$captures/dark.png" dark
```

The self-check verifies the bundled executable, icon, command and profile against hashes compiled into the launcher. It needs no model or desktop connection. Snapshots require a graphical Mac session. They render only the launcher's content view and refuse to overwrite files. Check the resulting images for clipped text and visible controls. Separately check keyboard navigation, VoiceOver, contrast, light and dark appearances, Cancel, and repeated activation in the actual window.

## Start a reviewed session

Follow the [quick start](../docs/QUICKSTART.md) to set up Ollama and `Thox-ai/thoxqwen3.8-2b-reason:thoxkey` on the Mac. Open the built app and choose **Open Terminal**. The fixed command supplies the [text profile](../presets/thoxkey-text.toml) and `run --text-only --dev` without a prompt. This disables audio, keeps step confirmation and refuses attachment to a resident daemon. The developer flag prints redacted diagnostics. Treat the Terminal transcript as private. Requests, window titles and tool results can reach local Ollama. The engine can still capture the desktop locally for safety checks.

Each launch uses a private, temporary copy of the profile. Session settings reset on the next launch. Changes made in the panel cannot rewrite the signed preset. The handoff test uses a stand-in engine to check arguments, settings writes, cleanup after failure and a second launch with spaces in the path.

Check [macOS permissions](../docs/macos.md) before testing in a disposable document. Verify focus and the proposed action before confirming. Leave the first request unapproved and verify no input occurs. Type `quit` in Terminal or press Escape twice to stop.

## Distribution boundary

The preview uses `ai.thox.ThoxDive.preview` and local ad hoc signatures. No Apple distribution identity, App Store entitlements, notarization or upload is involved. Review [the validation record](../VALIDATION.md) for the exact checks performed. The launcher does not install login items or register a URL scheme.

### App Store Connect preflight

Check [the Apple app record](https://developer.apple.com/help/app-store-connect/create-an-app-record/add-a-new-app/) by exact name, platform and bundle identifier before choosing a distribution target. Keep this preview identifier separate from other THOX products. The local wrapper hands an executable script to Terminal. A Mac App Store build needs a separate assessment of [App Sandbox](https://developer.apple.com/documentation/security/protecting-user-data-with-app-sandbox), including screen capture, Accessibility, automation, local model access and permission denial. The preview does not establish that the Terminal handoff can ship through the store.

For a store candidate, verify a signed and sandboxed build from a clean Mac account. Exercise startup with denied permissions and no running model, then confirm that canceling never performs an action. Check the [app icon](https://developer.apple.com/design/human-interface-guidelines/app-icons), [menu extra](https://developer.apple.com/design/human-interface-guidelines/the-menu-bar), keyboard order and [accessibility](https://developer.apple.com/design/human-interface-guidelines/accessibility) on that build. Take new screenshots from the exact candidate. Use the sample renderer only for development and design review.
