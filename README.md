# AX3120G firmware research

An independent reverse-engineering study of the Hisense AX3120G (1000), MediaTek MTK-F soundbar, and a persistence fix for DTS audio preferences.

**Hardware result:** On 27 December 2026, the project owner reported a successful USB upgrade from factory TA033 to the modified TA034 RC1 on one Italian/EU unit. The display was independently read from a video as TA034; the owner confirmed that Virtual:X, Neural:X, DCL and DRC keep their values after power off. This is a single-device result, not manufacturer certification.

## Problem
The factory firmware resets DTS Virtual:X to ON and Dialog Control Level (DCL) to 0 at startup. Users should be able to choose their own settings once and retain them.

## Solution
Rather than hard-coding Virtual:X OFF, RC1 adds a small ARM preferences module to the main executable. It saves and reloads Virtual:X, Neural:X, DCL and DRC; it validates the record before using it and clears it at the existing reset hook. The original default remains the fallback. No new audio-processing algorithm is introduced.

| Component | Status |
| --- | --- |
| Virtual:X / Neural:X / DCL / DRC | Persistence after power off reported working on one physical unit |
| MAS comparison | Original ON/ON/ON vs patched OFF/ON/OFF in emulation |
| Kernel, bootloader, TEE | Byte-identical to the input TA034 package |
| Dolby Atmos / HDMI / surround | Not deliberately patched; full audio regression testing outstanding |
| TA033 backup / rollback | Not available or validated |

## Research map

- [USB update on AUX, settings, Hi-Concerto and experimental factory reset](docs/usb-update-and-reset.md)
- [Reverse engineering methodology and regional comparison](docs/reverse-engineering.md)
- [Reproduce RC1 with the offline patcher](docs/build.md)
- [Implementation and ARM hooks](docs/implementation.md)
- [USB update, service and Bluetooth research](docs/platform.md)
- [Validation timeline and limitations](docs/validation.md)
- [ARM preferences source](src/prefs.S)
- [Laboratory adapter](src/lab_adapter.S) and [test harness](src/lab_verify.c)
- [Read-only archive verifier](tools/verify_package.py)
- [Regional integration v1.1](README-INTEGRATION.md): unified entry point, US/CA/MX/UK offline-only port ([methodology](docs/regional-port-v1.1.md))
- [Post-update subwoofer re-pairing note](docs/subwoofer-repairing.md)

## Scope and use
This repository contains research documentation, custom source and verification tools only. It does **not** contain original or modified firmware images, vendor libraries, device dumps, private device identifiers or recordings. The supplied ARM source is the archived laboratory module, associated with the patched application used for the RC1 comparison. The offline patcher reconstructs the exact RC1 image contents from an independently obtained original archive. The full from-source firmware rebuild pipeline is not included. No firmware ZIP is distributed here.

Inspect, build and verify locally (Python 3.10+):
```bash
python3 tools/build_rc1.py inspect /path/to/original.zip
python3 tools/build_rc1.py build /path/to/original.zip /path/to/RC1.zip
python3 tools/verify_package.py /path/to/RC1.zip
```
The verifier never extracts or alters firmware. A matching hash establishes identity with the studied local sample, not a vendor signature or universal compatibility.

## Disclaimer
Independent research, not affiliated with Hisense, MediaTek, DTS or Dolby. Flashing unofficial firmware can permanently damage a device; the original TA033 recovery image has not been recovered. Do not apply these findings to other models, revisions or regions without independent verification.

## License
The custom source, tools, documentation and delta file in this repository are released under the [MIT License](LICENSE). Hisense firmware, vendor libraries and trademarks belong to their respective owners and are not covered by this license.
