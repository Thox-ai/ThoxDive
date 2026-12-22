# THOX.ai artwork for the Desk Guide application

The scope is `thox-corporate`. The four-pin chip identifies THOX.ai. Leave the ThoxOS system shell and its separate three-pin symbol unchanged. THOX.ai retains its branding rights. The DeskDive code license does not grant rights to the marks.

## Vector originals

All five source SVGs are byte-exact members of THOX Experience Fabric, the THOX design system, at revision 2571bf97. The chip matches catalog provenance. The remaining paths are relative to the official brand library.

| Local file | Upstream path | SHA-256 |
|---|---|---|
| thox-corporate.svg | /assets/brand/thox-corporate.svg | ddcfab21d16ef217c544248a4866a2c17874bf487d27d3a952298f993d3ca5c2 |
| wordmark-on-dark.svg | 01_full-color/svg/thox-wordmark.svg | b6efa24120bcee9ef14849583c7a558d01f0421ce3fad94564e11bd17c491f67 |
| wordmark-on-light.svg | 02_full-color-dark/svg/thox-wordmark.svg | f53249c4b3d2fdbd3447777cc203da6f470fca3940c42f5a74f441a536163660 |
| lockup-on-dark.svg | 01_full-color/svg/thox-horizontal.svg | 4a1d09ceffe4f53943336e21ccb3760511d1817cac79b84cf3b1be762c8d38ce |
| lockup-on-light.svg | 02_full-color-dark/svg/thox-horizontal.svg | 633df97b7fa7fb842bf1002ac8d5a50521bdbb9761212ed24d5067a24314fda1 |

Use the complete horizontal logo in the application header. For compact surfaces, use the mark alone. Keep clear space around each image when placing it. The catalog defines green as `#05A451`, light lettering as `#F9F9F9` and dark lettering as black. The vector paths contain the lettering. Preserve the color, proportions and outlines.

## Reproduce the transparent exports

Inkscape 1.4 rendered all PNGs directly from the originals. The export rectangles remove unused transparent margins while preserving uniform scale. Run in this directory.

```sh
for size in 24 32 48 128; do
    out=mark-$size
    if test "$size" -eq 128; then out=mark; fi
    inkscape thox-corporate.svg --export-area=198:197.5:748:747.5 -w "$size" --export-filename="$out.png"
done
for theme in dark light; do
    inkscape "wordmark-on-$theme.svg" --export-area=188:131:1724:515 -w 96 --export-filename="wordmark-on-$theme.png"
    inkscape "lockup-on-$theme.svg" --export-area=197:190:2213:638 -w 108 --export-filename="lockup-on-$theme.png"
done
```

## Type

[Original Inter 4.001 font and OFL](https://github.com/google/fonts/tree/ba5b6e57f9ba58c967fbe54dafb5eaa12fcc77c9/ofl/inter). Copyright 2020 The Inter Project Authors. The variable upright TTF, named `Inter[opsz,wght].ttf` upstream, was renamed to `InterVariable.ttf` without changing its bytes. Its SHA-256 is `29160a80ff49ddcab2c97711247e08b1fab27a484a329ce8b813d820dc559031`. Keep the included [SIL Open Font License 1.1](OFL.txt) with the font. The font license file's SHA-256 is `5b9321a4298cfeb6b34354164a1c3afc3db114569984c502b9b35d988fd58c57`.

Inter is the UI family. Use regular for body copy, semibold for labels when available, and bold for titles. Tk's normal and bold choices map to available faces. JetBrains Mono is the preferred technical family where installed. The optional Linux `fonts.conf` adds the bundled directory to the process's font search and includes system fallbacks. Set `FONTCONFIG_FILE` to its absolute path in the launching process before Tk initialises, preserving an operator's explicit configuration. A previously installed Inter may win font matching. No global installation or network font request is required.
