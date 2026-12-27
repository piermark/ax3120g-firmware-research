"""Read-only identification of the studied AX3120G EU archive."""
import argparse
import hashlib
import zipfile

EXPECTED = {
    "boot.img": "8bed32cde5ac24ca8fa87b1f6ab9bd394d93f1e2b45bf176a5097fc95366c09c",
    "mbl2.img": "94d3373daae93915af7b9f8ea6513e60b64700705718c2d2d2762468c372d39c",
    "tee.img": "7fe637915956fec10141a91df4793c39631db7fb3fde70b36288c42c44e01199",
}
SYSTEM = {
    "86fb1cab6405ea955fdd94fba66a1b259520205a84f9ef44fdd39fe16b49c675": "TA034 local original",
    "f59077389f4dfe0468745a69a63f8341a9486134b79879e1d334d44979d05665": "TA034 RC1",
}

def verify(path):
    hashes = {}
    with zipfile.ZipFile(path) as archive:
        for filename in (*EXPECTED, "system.ubi"):
            matches = [item for item in archive.infolist()
                       if item.filename.endswith("/Update_file(For_other_region)/" + filename)]
            if len(matches) != 1:
                raise ValueError(f"Expected one regional entry for {filename}; got {len(matches)}")
            digest = hashlib.sha256()
            with archive.open(matches[0]) as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(block)
            hashes[filename] = digest.hexdigest()
    label = SYSTEM.get(hashes["system.ubi"])
    valid = label is not None and all(hashes[k] == v for k, v in EXPECTED.items())
    return valid, label, hashes

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive")
    args = parser.parse_args()
    try:
        valid, label, hashes = verify(args.archive)
    except (OSError, ValueError, zipfile.BadZipFile, RuntimeError) as exc:
        parser.exit(2, f"Cannot identify archive: {exc}\n")
    for filename, digest in hashes.items():
        print(f"{digest}  {filename}")
    print(label if valid else "Unknown or mismatched package")
    print("Hash match is not signature verification or installation approval.")
    return 0 if valid else 1

if __name__ == "__main__":
    raise SystemExit(main())
