#!/usr/bin/env python3
# SPDX-License-Identifier: MIT OR Apache-2.0
# Copyright (c) 2026 Thox.ai LLC
"""Report the newest glibc an ELF binary needs and compare it with a ceiling.

Usage: check-glibc.py <elf-file> <max-glibc, e.g. 2.35>

Reads the file itself (no objdump or readelf, which print nothing and exit 0
for an architecture they cannot handle). It scans the dynamic string table for
GLIBC_x.y version names. Zero names found is an error, not a pass: a static
or unreadable file must not look like a portable one.

Exit codes: 0 within the ceiling, 1 too new, 2 bad input or nothing to check.
"""
from __future__ import annotations

import re
import struct
import sys

VERSION_RE = re.compile(rb"GLIBC_(\d+)\.(\d+)(?:\.(\d+))?\x00")


def parse_version(text: str) -> tuple[int, int]:
    match = re.fullmatch(r"(\d+)\.(\d+)", text)
    if not match:
        raise ValueError(f"not a glibc version: {text!r}")
    return int(match.group(1)), int(match.group(2))


def elf_summary(data: bytes) -> str:
    if len(data) < 20 or data[:4] != b"\x7fELF":
        raise ValueError("not an ELF file")
    bits = {1: "32-bit", 2: "64-bit"}.get(data[4], "unknown class")
    endian = "<" if data[5] == 1 else ">"
    machine = struct.unpack_from(endian + "H", data, 18)[0]
    names = {0x3E: "x86_64", 0xB7: "aarch64", 0x28: "arm", 0xF3: "riscv"}
    return f"{bits} {names.get(machine, hex(machine))}"


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    path, ceiling_text = argv[1], argv[2]
    try:
        ceiling = parse_version(ceiling_text)
        with open(path, "rb") as handle:
            data = handle.read()
        summary = elf_summary(data)
    except (OSError, ValueError) as exc:
        print(f"check-glibc: {exc}", file=sys.stderr)
        return 2

    found = sorted({(int(m.group(1)), int(m.group(2))) for m in VERSION_RE.finditer(data)})
    if not found:
        print(f"check-glibc: {path}: no GLIBC_x.y version names found ({summary}); nothing was checked", file=sys.stderr)
        return 2
    newest = found[-1]
    listing = ", ".join(f"{a}.{b}" for a, b in found)
    print(f"check-glibc: {summary}; needs glibc versions {listing}")
    print(f"check-glibc: newest needed {newest[0]}.{newest[1]}, ceiling {ceiling[0]}.{ceiling[1]}")
    if newest > ceiling:
        print(f"check-glibc: FAIL: this binary will not start on glibc {ceiling[0]}.{ceiling[1]}", file=sys.stderr)
        return 1
    print("check-glibc: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
