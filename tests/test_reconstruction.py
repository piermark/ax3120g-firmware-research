#!/usr/bin/env python3
"""Integration checks; require locally supplied original and reference RC1 archives."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from build_rc1 import (apply_delta, build, read_source, read_region, DELTA,
                       PREFIX, sha, SIZES)

def run(original, reference):
    original = Path(original)
    reference = Path(reference)
    source_hash = sha(original.read_bytes())
    delta = json.loads(DELTA.read_text())
    source_images = read_source(original)
    with zipfile.ZipFile(reference) as archive:
        reference_images = read_region(archive, "Update_file(For_other_region)")
    assert apply_delta(source_images["system.ubi"], delta) == reference_images["system.ubi"]
    print("PASS: reconstructed system.ubi equals reference byte-for-byte")
    def must_refuse(fn, label):
        try:
            fn()
        except (ValueError, OSError):
            print("PASS: " + label)
        else:
            raise AssertionError("Unexpected acceptance: " + label)

    bad = copy.deepcopy(delta)
    bad["ranges"][0]["xor_b64"] = "AA=="
    must_refuse(lambda: apply_delta(source_images["system.ubi"], bad), "tampered delta rejected")
    bad = copy.deepcopy(delta)
    bad["ranges"][1]["offset"] = bad["ranges"][0]["offset"]
    must_refuse(lambda: apply_delta(source_images["system.ubi"], bad), "overlapping delta rejected")
    wrong = bytearray(source_images["system.ubi"])
    wrong[0] ^= 1
    must_refuse(lambda: apply_delta(wrong, delta), "wrong original rejected")
    with zipfile.ZipFile(original) as archive:
        if any("For US, Canada" in n for n in archive.namelist()):
            us = read_region(archive, "Update_file(For US, Canada, Mexico, and the UK)")
            must_refuse(lambda: apply_delta(us["system.ubi"], delta), "other region rejected")
    with tempfile.TemporaryDirectory() as directory:
        output = Path(directory) / "output.zip"
        build(original, output)
        with zipfile.ZipFile(output) as archive:
            assert set(archive.namelist()) == {PREFIX + f for f in SIZES}
            assert all(archive.read(PREFIX + f) == reference_images[f] for f in SIZES)
        print("PASS: all four output images equal reference byte-for-byte")
        must_refuse(lambda: build(original, output), "existing output protected")
    assert sha(original.read_bytes()) == source_hash
    print("PASS: source archive unchanged")

if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: test_reconstruction.py ORIGINAL.zip REFERENCE_RC1.zip")
    run(*sys.argv[1:])
