# ThoxDive product artwork

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="logo-on-dark.svg">
  <img src="logo-on-light.svg" width="352" alt="ThoxDive">
</picture>

The open D and pointer identify ThoxDive in the applications folder, on the desktop and in Quick Controls. The pointer enters the opening without touching either edge. Preserve that gap. Use the symbol alone when space is tight. The product mark carries no permission or connection state.

| Surface | Source | Use |
|---|---|---|
| Application icon | [Square master](AppIcon.svg) · [1024 px](AppIcon-1024.png) | Opaque RGB, full bleed. Supply the unmasked square to the build. |
| Horizontal signature | [Light background](logo-on-light.svg) · [Dark background](logo-on-dark.svg) | Outlined Xolonium Regular lettering. Keep the symbol and name together. |
| Product symbol | [Light background](mark-on-light.svg) · [Dark background](mark-on-dark.svg) | Place on a plain contrast field. Keep a quarter of the symbol width clear on all sides. |
| Menu extra | [Template](template.svg) · [Runtime paths](../../src/tray/glyph.rs) | One alpha mask on macOS. The system supplies the tint. The Windows and Linux trays add a graphite edge and green pointer. |

## Source and scope

THOX.ai product artwork for the ThoxDive engineering preview, December 2026. A generated D and pointer study informed the design. The shipped paths are a geometric drawing on a 32-unit grid. The shared Rust renderer widens the opening and adjusts the spine below 24 px. The original DeskDive materials in the parent directory remain attributed to their creators.

The name uses [Xolonium](https://fontlibrary.org/en/font/xolonium) Regular 4.3 by Severin Meyer, copyright 2011–2020, SIL Open Font License 1.1. The lettering is outlined. No font installation is needed. Native controls use system fonts. The graphite field is `#0A0A0A`, the light shape is `#FAFAFA` and the pointer is THOX green `#05A451`. Use the [existing corporate masters](../../thoxmini/app/brand/PROVENANCE.md) wherever THOX.ai is the speaker. The ThoxOS symbol and the optional companion keep their own artwork. No brand rights are granted by the engine's code license.

## Reproduce the preview

Inkscape 1.4 produced the distribution PNG. Run from the repository root. The preview command needs a new output directory. It renders synthetic session states with the production drawing code, without reading the desktop or contacting a model.

```sh
inkscape assets/thoxdive/AppIcon.svg --export-png-color-mode=RGB_8 \
  --export-filename=assets/thoxdive/AppIcon-1024.png
cargo run --locked --example status_preview -- target/status-preview
```

Inspect at 16, 18, 32 and 36 px. Check both light and dark menu bars. The D counter and gap around the pointer must remain visible. On the panel, check the written status without using color. The clock means review, the two bars mean pause and the square means stopped. The physical review card continues to own approval.
