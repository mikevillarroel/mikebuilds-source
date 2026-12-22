#!/usr/bin/env python3
"""Guard: every MikeBuildsApps public IPA must ship UNSIGNED.

Usage: verify-unsigned.py <file.ipa> [...]
Fails (exit 1) if an IPA carries an embedded.mobileprovision, a
_CodeSignature outside Frameworks/, or an LC_CODE_SIGNATURE in the
app/appex executable. Run before publishing any release asset and
before updating source.json sizes. (2026-12-22: TendieMaker 1.1.0,
1.1.1 and TunnelBox 1.0.8 shipped signed with Miguel's Apple
Development certificate; never again.)
"""
import struct
import sys
import zipfile


def check(path):
    z = zipfile.ZipFile(path)
    names = z.namelist()
    problems = []
    for n in names:
        if n.endswith("embedded.mobileprovision"):
            problems.append(f"embedded profile: {n}")
        if "/_CodeSignature/" in n and ".framework/" not in n:
            problems.append(f"code signature files: {n}")
    for n in names:
        parts = n.split("/")
        is_app_exec = len(parts) == 3 and parts[1].endswith(".app")
        is_appex_exec = len(parts) == 5 and parts[3].endswith(".appex")
        if not (is_app_exec or is_appex_exec) or n.endswith("/"):
            continue
        data = z.read(n)
        if len(data) < 32 or data[:4] != b"\xcf\xfa\xed\xfe":
            continue
        ncmds = struct.unpack("<I", data[16:20])[0]
        off = 32
        for _ in range(ncmds):
            cmd, cmdsize = struct.unpack("<II", data[off:off + 8])
            if cmd == 0x1D:  # LC_CODE_SIGNATURE
                problems.append(f"LC_CODE_SIGNATURE in {n}")
            off += cmdsize
    return problems


def main():
    failed = False
    for path in sys.argv[1:]:
        problems = check(path)
        if problems:
            failed = True
            print(f"SIGNED - DO NOT PUBLISH: {path}")
            for p in problems:
                print(f"  {p}")
        else:
            print(f"unsigned OK: {path}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
