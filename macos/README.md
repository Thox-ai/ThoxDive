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
