#!/usr/bin/env python3
"""Reproduce the four studied RC1 image payloads from the exact original regional ZIP.

No vendor images are bundled. Does not flash devices or access USB hardware.
"""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import tempfile
import zipfile
from verify_package import EXPECTED, SYSTEM

BASE = "86fb1cab6405ea955fdd94fba66a1b259520205a84f9ef44fdd39fe16b49c675"
TARGET = "f59077389f4dfe0468745a69a63f8341a9486134b79879e1d334d44979d05665"
US_BASE = "fb9f653931eefefa692697e96bc41164801c0d532706840b2ae48d58aeb5fe43"
US_BOOTLOADER = "0a0eb5e7ad6177e6755f6a3ebefe5671ec763e2bee8a71dd4dda941f4de24700"
PREFIX = "AX3120G(1000)_upgrade_file/Update_file(For_other_region)/"
DELTA = Path(__file__).resolve().parent.parent / "patches/ta034-other-region-rc1.json"
SIZES = {"boot.img": 8748554, "mbl2.img": 222676, "tee.img": 1298650,
         "system.ubi": 59244544}

def sha(data):
    return hashlib.sha256(data).hexdigest()

def apply_delta(original, delta):
    if (delta["format"] != "sparse-xor-v1" or
            delta["source_sha256"] != BASE or delta["target_sha256"] != TARGET or
            delta["size"] != SIZES["system.ubi"]):
        raise ValueError("Unexpected delta manifest")
    if len(original) != SIZES["system.ubi"] or sha(original) != BASE:
        raise ValueError("Source image differs from exact supported TA034")
    output = bytearray(original)
    end = 0
    for entry in delta["ranges"]:
        offset = entry["offset"]
        mask = base64.b64decode(entry["xor_b64"], validate=True)
        if type(offset) is not int or offset < end or not mask or offset + len(mask) > len(output):
            raise ValueError("Invalid or overlapping delta range")
        for i, value in enumerate(mask, offset):
            output[i] ^= value
        end = offset + len(mask)
    if sha(output) != TARGET:
        raise ValueError("Reconstructed image does not match the archived RC1")
    return bytes(output)

def read_region(archive, region):
    suffix = f"/{region}/"
    images = {}
    for name, size in SIZES.items():
        matches = [e for e in archive.infolist() if e.filename.endswith(suffix + name)]
        if len(matches) != 1 or matches[0].file_size != size:
            raise ValueError(f"Missing, duplicate or wrong-sized {region}/{name}")
        images[name] = archive.read(matches[0])
    return images

def read_source(source):
    with zipfile.ZipFile(source) as archive:
        images = read_region(archive, "Update_file(For_other_region)")
    for name, expected in EXPECTED.items():
        if sha(images[name]) != expected:
            raise ValueError(f"{name}: not the supported original regional image")
    if sha(images["system.ubi"]) != BASE:
        raise ValueError("system.ubi: not the supported original regional image")
    return images

def inspect(source):
    with zipfile.ZipFile(source) as archive:
        for region in ("Update_file(For_other_region)", "Update_file(For US, Canada, Mexico, and the UK)"):
            if not any("/" + region + "/" in e.filename for e in archive.infolist()):
                continue
            print(region)
            try:
                images = read_region(archive, region)
            except ValueError as exc:
                print("  UNKNOWN:", exc)
                continue
            hashes = {name: sha(data) for name, data in images.items()}
            if hashes["system.ubi"] == BASE and all(hashes[name] == expected for name, expected in EXPECTED.items()):
                print("  SUPPORTED: exact TA034 original")
            elif hashes["system.ubi"] == TARGET and all(hashes[name] == expected for name, expected in EXPECTED.items()):
                print("  ALREADY PATCHED: archived RC1")
            elif hashes["system.ubi"] == US_BASE and hashes["mbl2.img"] == US_BOOTLOADER and all(hashes[n] == EXPECTED[n] for n in ("boot.img", "tee.img")):
                print("  UNSUPPORTED: known US/Canada/Mexico/UK variant")
            else:
                print("  UNSUPPORTED: unknown/mismatched hashes")
            for name, digest in hashes.items():
                print(f"  {digest}  {name}")

def build(source, destination):
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(f"Will not overwrite {destination}")
    images = read_source(source)
    images["system.ubi"] = apply_delta(images["system.ubi"], json.loads(DELTA.read_text()))
    # Write to a temporary file in the destination directory, verify every payload,
    # then publish using an exclusive hard link (no overwrite). Never extract inputs.
    fd, name = tempfile.mkstemp(prefix=".rc1-", suffix=".zip", dir=destination.parent)
    os.close(fd)
    temporary = Path(name)
    try:
        with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for filename in ("boot.img", "mbl2.img", "system.ubi", "tee.img"):
                info = zipfile.ZipInfo(PREFIX + filename, (2024, 7, 25, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o100644 << 16
                archive.writestr(info, images[filename], compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
        with zipfile.ZipFile(temporary) as archive:
            if archive.testzip() is not None or len(archive.namelist()) != 4:
                raise ValueError("Archive integrity check failed")
            for filename, original in images.items():
                if sha(archive.read(PREFIX + filename)) != sha(original):
                    raise ValueError("Archive readback mismatch")
        os.link(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)
    print("RC1 reconstructed. All four payloads match the archived RC1 by SHA-256.")
    print("ZIP metadata/compression may differ. This is not vendor approval or a recovery guarantee.")
    print(destination)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    i = sub.add_parser("inspect", help="identify available variants; never writes")
    i.add_argument("source", type=Path)
    b = sub.add_parser("build", help="build the exact supported RC1 into a new local ZIP")
    b.add_argument("source", type=Path)
    b.add_argument("destination", type=Path)
    args = parser.parse_args()
    try:
        if args.action == "inspect":
            inspect(args.source)
        else:
            build(args.source, args.destination)
    except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile, RuntimeError) as exc:
        parser.exit(1, f"Refused: {exc}\n")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
